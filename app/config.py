"""Versioned YAML config, validated with Pydantic at startup (PRD 3.5, 5)."""

from decimal import Decimal
from enum import StrEnum
from pathlib import Path
from typing import Annotated

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.types import (
    Category,
    MustHave,
    OptionSize,
    PermitLevel,
    ProjectType,
    Quantity,
    Tier,
    Timing,
)

CONFIG_DIR = Path(__file__).resolve().parent.parent / "config"

NonNegative = Annotated[Decimal, Field(ge=0)]
Positive = Annotated[Decimal, Field(gt=0)]
Share = Annotated[Decimal, Field(ge=0, le=1)]


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Amounts(Model):
    low: NonNegative
    likely: NonNegative
    high: NonNegative

    @model_validator(mode="after")
    def _ordered(self):
        if not self.low <= self.likely <= self.high:
            raise ValueError("expected low <= likely <= high")
        return self


class Basis(StrEnum):
    PER_UNIT = "per_unit"
    FIXED = "fixed"
    PERCENT = "percent"


class LineItem(Model):
    id: str
    name: str
    basis: Basis
    phase: str
    timing: Timing
    droppable: bool = False
    # per_unit: dollars per unit; fixed: dollars; percent: percent of construction subtotal
    rate: Amounts
    quantity: Quantity | None = None
    minimum: NonNegative = Decimal(0)
    # Construction items are either split by labor_share or carry one category.
    labor_share: Share | None = None
    category: Category | None = None
    fee: bool = False  # fees skip the regional multiplier and the construction subtotal
    permit_fee: bool = False  # $0 at permit level "none"
    regional: bool = False  # a fee that still varies by region (professional services)
    include_when: tuple[str, ...] = ()  # any of these spec features; empty = always

    @model_validator(mode="after")
    def _consistent(self):
        if (self.basis is Basis.PER_UNIT) != (self.quantity is not None):
            raise ValueError(f"{self.id}: quantity is required for per_unit items only")
        if (self.labor_share is None) == (self.category is None):
            raise ValueError(f"{self.id}: set exactly one of labor_share or category")
        if self.category is Category.CONTINGENCY:
            raise ValueError(f"{self.id}: contingency is computed, not configured")
        designish = self.basis is Basis.PERCENT or self.fee
        if designish != (self.category is Category.DESIGN_PERMITS):
            raise ValueError(f"{self.id}: percent and fee items are design_permits, others aren't")
        if self.regional and not (self.fee and self.basis is Basis.FIXED):
            raise ValueError(f"{self.id}: regional applies to fixed fee items only")
        return self


class Duration(Model):
    """Weeks = base + per_100_sqft * footprint / 100, rounded half up."""

    base: Amounts
    per_100_sqft: Amounts


class Phase(Model):
    id: str
    name: str
    duration: Duration | None = None  # None: weeks come from the permit level
    needs_permit: bool = False  # removed at permit level "none"

    @model_validator(mode="after")
    def _has_weeks(self):
        if self.duration is None and not self.needs_permit:
            raise ValueError(f"{self.id}: a phase timed by permit level must set needs_permit")
        return self


class ProjectConfig(Model):
    name: str
    contingency_percent: NonNegative
    minimum_permit_level: PermitLevel = PermitLevel.NONE
    phases: tuple[Phase, ...]
    items: tuple[LineItem, ...]

    @model_validator(mode="after")
    def _references(self):
        phase_ids = [p.id for p in self.phases]
        item_ids = [i.id for i in self.items]
        if len(set(phase_ids)) != len(phase_ids) or len(set(item_ids)) != len(item_ids):
            raise ValueError(f"{self.name}: duplicate phase or item id")
        unknown = {i.phase for i in self.items} - set(phase_ids)
        if unknown:
            raise ValueError(f"{self.name}: items use unknown phases {sorted(unknown)}")
        return self


class PaymentSplit(Model):
    deposit: Annotated[int, Field(ge=0)]
    progress: Annotated[int, Field(ge=0)]
    final: Annotated[int, Field(ge=0)]

    @model_validator(mode="after")
    def _whole(self):
        if self.deposit + self.progress + self.final != 100:
            raise ValueError("payment split must sum to 100")
        return self


class Regional(Model):
    default_labor: Positive
    materials: Positive
    labor_by_zip3: dict[str, Positive] = {}


class WeekRange(Model):
    low: Annotated[int, Field(ge=1)]
    likely: Annotated[int, Field(ge=1)]
    high: Annotated[int, Field(ge=1)]

    @model_validator(mode="after")
    def _ordered(self):
        if not self.low <= self.likely <= self.high:
            raise ValueError("expected low <= likely <= high")
        return self


class SizeLimit(Model):
    min: Positive
    max: Positive


class SpecLimits(Model):
    footprint_sqft: dict[ProjectType, SizeLimit]
    min_room_dimension_ft: Positive
    min_windows: Annotated[int, Field(ge=0)]
    min_doors_detached: Annotated[int, Field(ge=0)]
    opening_width_ft: Positive
    max_opening_share: Share
    max_flat_pitch: NonNegative
    min_sloped_pitch: NonNegative


class Config(Model):
    version: str
    last_reviewed: str | None
    placeholder: bool
    tier_factors: dict[Tier, Positive]
    option_size_factors: dict[OptionSize, Positive]
    size_tolerance: Share
    payment_split: PaymentSplit
    spec_limits: SpecLimits
    regional: Regional
    permit_weeks: dict[PermitLevel, WeekRange]
    must_haves: dict[MustHave, tuple[str, ...]]
    projects: dict[ProjectType, ProjectConfig]

    @model_validator(mode="after")
    def _complete(self):
        if set(self.tier_factors) != set(Tier):
            raise ValueError("tier_factors must cover every tier")
        if set(self.permit_weeks) != set(PermitLevel) - {PermitLevel.NONE}:
            raise ValueError("permit_weeks must cover every level except none")
        if set(self.projects) != set(ProjectType):
            raise ValueError("projects must cover A, B and C")
        known = {i.id for p in self.projects.values() for i in p.items}
        mapped = {i for ids in self.must_haves.values() for i in ids}
        if set(self.must_haves) != set(MustHave) or mapped - known:
            raise ValueError("must_haves must map every must-have to existing line items")
        return self


def load_config(directory: Path = CONFIG_DIR) -> Config:
    data: dict = {"projects": {}}
    data.update(yaml.safe_load((directory / "rules.yaml").read_text(encoding="utf-8")))
    for project_type in ProjectType:
        path = directory / f"project_{project_type.value.lower()}.yaml"
        data["projects"][project_type] = yaml.safe_load(path.read_text(encoding="utf-8"))
    return Config.model_validate(data)
