"""Design spec: dimensions and choices only. Never quantities, prices, or totals (PRD 3.4)."""

from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.types import MustHave, OptionSize, ProjectType

Feet = Annotated[Decimal, Field(gt=0, le=500)]
Count = Annotated[int, Field(ge=0, le=100)]


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Rect(Model):
    length_ft: Feet
    width_ft: Feet

    @property
    def area(self) -> Decimal:
        return self.length_ft * self.width_ft


class SurfaceKind(StrEnum):
    PATIO = "patio"
    DECK = "deck"
    TURF = "turf"
    PLANTING = "planting"


class Surface(Rect):
    kind: SurfaceKind
    material: str = ""


class RoofStyle(StrEnum):
    GABLE = "gable"
    HIP = "hip"
    FLAT = "flat"
    SHED = "shed"


class BaseSpec(Model):
    option: OptionSize
    placement: str = Field(min_length=1)
    finishes: tuple[str, ...] = ()
    landscaping: tuple[str, ...] = ()


class HardscapeSpec(BaseSpec):
    project_type: Literal[ProjectType.HARDSCAPE]
    surfaces: tuple[Surface, ...] = Field(min_length=1)
    pergola: Rect | None = None
    irrigation: bool = False
    drainage_run_ft: Annotated[Decimal, Field(ge=0, le=1000)] = Decimal(0)
    light_fixtures: Count = 0

    @property
    def footprint_sqft(self) -> Decimal:
        return sum((s.area for s in self.surfaces), Decimal(0))

    @property
    def lot_coverage_sqft(self) -> Decimal:
        return self.footprint_sqft

    @property
    def features(self) -> frozenset[str]:
        built = {"pergola": self.pergola, "deck": self._has(SurfaceKind.DECK)}
        return frozenset(name for name, present in built.items() if present)

    def _has(self, kind: SurfaceKind) -> bool:
        return any(s.kind is kind for s in self.surfaces)


class BuildingSpec(BaseSpec):
    width_ft: Feet
    depth_ft: Feet
    wall_height_ft: Annotated[Decimal, Field(ge=7, le=20)]
    roof_style: RoofStyle
    roof_pitch_rise_per_12: Annotated[Decimal, Field(ge=0, le=18)]
    roof_overhang_ft: Annotated[Decimal, Field(ge=0, le=4)] = Decimal(1)
    windows: Count
    exterior_doors: Count
    siding: str = ""
    bathroom: bool = False
    kitchenette: bool = False
    hvac: bool = False
    porch: Rect | None = None
    utility_run_ft: Annotated[Decimal, Field(ge=0, le=1000)] = Decimal(0)

    @property
    def footprint_sqft(self) -> Decimal:
        """Enclosed floor area; a porch doesn't count toward the size target."""
        return self.width_ft * self.depth_ft

    @property
    def lot_coverage_sqft(self) -> Decimal:
        return self.footprint_sqft + (self.porch.area if self.porch else Decimal(0))

    @property
    def features(self) -> frozenset[str]:
        return frozenset(m.value for m in MustHave if getattr(self, m.value))


class StudioSpec(BuildingSpec):
    project_type: Literal[ProjectType.STUDIO]


class AdditionSpec(BuildingSpec):
    """`width_ft` is the side attached to the existing house."""

    project_type: Literal[ProjectType.ADDITION]
    wall_opening_width_ft: Feet
    match_existing_exterior: bool = True
    panel_upgrade: bool = False

    @property
    def features(self) -> frozenset[str]:
        extra = {
            name for name in ("match_existing_exterior", "panel_upgrade") if getattr(self, name)
        }
        return super().features | extra


DesignSpec = Annotated[
    HardscapeSpec | StudioSpec | AdditionSpec, Field(discriminator="project_type")
]
