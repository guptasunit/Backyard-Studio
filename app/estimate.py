"""Itemized cost model (PRD 3.5). Outputs are lump sums only: no quantities or unit rates."""

import re
from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal

from app.config import Basis, Config, LineItem, ProjectConfig
from app.money import ZERO, Range, allocate, round_half_up, to_cents, total
from app.quantities import derive_quantities
from app.spec import DesignSpec
from app.types import Category, MustHave, PermitLevel, Tier, Timing


@dataclass(frozen=True)
class Line:
    item_id: str  # dropping applies to this id, so labor and materials halves go together
    name: str
    category: Category
    phase: str
    timing: Timing
    droppable: bool
    amount: Range


@dataclass(frozen=True)
class Estimate:
    lines: tuple[Line, ...]
    subtotal: Range
    contingency_percent: Decimal
    contingency: Range
    total: Range
    permit_level: PermitLevel
    tier_sensitive_phases: frozenset[str]
    dropped: frozenset[str]

    def category_totals(self) -> dict[Category, Range]:
        result = {
            category: total(x.amount for x in self.lines if x.category is category)
            for category in Category
        }
        result[Category.CONTINGENCY] = self.contingency
        return result

    def category_shares(self) -> dict[Category, tuple[int, int, int]]:
        """Shares in tenths of a percent; each column sums to 1000 (or 0 if free)."""
        totals = self.category_totals()
        columns = [
            allocate(1000, [t[i] for t in totals.values()]) if self.total[i] else [0] * len(totals)
            for i in range(3)
        ]
        return dict(zip(totals, zip(*columns, strict=True), strict=True))

    def over_budget(self, ceiling_cents: int) -> bool:
        return self.total.likely > ceiling_cents


def regional_multiplier(config: Config, zip_code: str, category: Category) -> Decimal:
    if category is Category.MATERIALS:
        return config.regional.materials
    return config.regional.labor_by_zip3.get(zip_code[:3], config.regional.default_labor)


def _construction_lines(
    item: LineItem, base: tuple[Decimal, ...], config: Config, zip_code: str, droppable: bool
) -> list[Line]:
    """`base` is the low/likely/high dollar amount before the regional multiplier."""
    if item.labor_share is None:
        parts = [(item.category, Decimal(1), item.name)]
    else:
        parts = [
            (Category.LABOR, item.labor_share, f"{item.name} — labor"),
            (Category.MATERIALS, 1 - item.labor_share, f"{item.name} — materials"),
        ]
    lines = []
    for category, share, name in parts:
        if not share:
            continue
        multiplier = regional_multiplier(config, zip_code, category)
        amount = Range(*(to_cents(value * share * multiplier) for value in base))
        lines.append(Line(item.id, name, category, item.phase, item.timing, droppable, amount))
    return lines


def _applicable(project: ProjectConfig, spec: DesignSpec, quantities: Mapping) -> list[LineItem]:
    return [
        item
        for item in project.items
        if (not item.include_when or spec.features.intersection(item.include_when))
        and (item.quantity is None or quantities[item.quantity] > 0)
    ]


def build_estimate(
    spec: DesignSpec,
    config: Config,
    *,
    zip_code: str,
    tier: Tier,
    permit_level: PermitLevel,
    must_haves: frozenset[MustHave] = frozenset(),
    dropped: frozenset[str] = frozenset(),
    tier_by_phase: Mapping[str, Tier] | None = None,
) -> Estimate:
    if not re.fullmatch(r"[0-9]{5}", zip_code):
        raise ValueError("zip_code must be 5 digits")
    project = config.projects[spec.project_type]
    levels = list(PermitLevel)
    if levels.index(permit_level) < levels.index(project.minimum_permit_level):
        raise ValueError(f"{project.name} needs at least {project.minimum_permit_level.value}")

    missing = {m.value for m in must_haves} - spec.features
    if missing:
        raise ValueError(f"spec is missing must-haves: {sorted(missing)}")

    tier_by_phase = dict(tier_by_phase or {})
    unknown_phases = set(tier_by_phase) - {p.id for p in project.phases}
    if unknown_phases:
        raise ValueError(f"unknown phases: {sorted(unknown_phases)}")

    quantities = derive_quantities(spec)
    items = _applicable(project, spec, quantities)

    required = {item_id for m in must_haves for item_id in config.must_haves[m]}
    absent = required & {i.id for i in project.items} - {i.id for i in items}
    if absent:
        raise ValueError(f"must-have line items not produced by spec: {sorted(absent)}")
    droppable = {i.id: i.droppable and i.id not in required for i in items}
    refused = {d for d in dropped if not droppable.get(d, False)}
    if refused:
        raise ValueError(f"cannot drop: {sorted(refused)}")
    items = [i for i in items if i.id not in dropped]

    construction: list[Line] = []
    for item in items:
        if item.fee or item.basis is Basis.PERCENT:
            continue
        factor = Decimal(1)
        if item.basis is Basis.PER_UNIT:
            tier_here = tier_by_phase.get(item.phase, tier)
            factor = quantities[item.quantity] * config.tier_factors[tier_here]
        base = tuple(rate * factor for rate in (item.rate.low, item.rate.likely, item.rate.high))
        construction += _construction_lines(item, base, config, zip_code, droppable[item.id])
    construction_subtotal = total(x.amount for x in construction)

    design_and_fees: list[Line] = []
    # Percent items first, then fixed fees (PRD 3.5 order of computation).
    for item in sorted(items, key=lambda i: i.basis is not Basis.PERCENT):
        if not (item.fee or item.basis is Basis.PERCENT):
            continue
        rates = (item.rate.low, item.rate.likely, item.rate.high)
        if item.permit_fee and permit_level is PermitLevel.NONE:
            amount = ZERO
        elif item.basis is Basis.PERCENT:
            minimum = to_cents(item.minimum)
            amount = Range(
                *(
                    max(round_half_up(sub * rate / 100), minimum)
                    for sub, rate in zip(construction_subtotal, rates, strict=True)
                )
            )
        else:
            multiplier = (
                regional_multiplier(config, zip_code, item.category)
                if item.regional
                else Decimal(1)
            )
            amount = Range(*(to_cents(rate * multiplier) for rate in rates))
        design_and_fees.append(
            Line(
                item.id,
                item.name,
                item.category,
                item.phase,
                item.timing,
                droppable[item.id],
                amount,
            )
        )

    lines = tuple(construction + design_and_fees)
    subtotal = total(x.amount for x in lines)
    contingency = Range(
        *(round_half_up(value * project.contingency_percent / 100) for value in subtotal)
    )
    return Estimate(
        lines=lines,
        subtotal=subtotal,
        contingency_percent=project.contingency_percent,
        contingency=contingency,
        total=subtotal.plus(contingency),
        permit_level=permit_level,
        tier_sensitive_phases=frozenset(i.phase for i in items if i.basis is Basis.PER_UNIT),
        dropped=frozenset(dropped),
    )
