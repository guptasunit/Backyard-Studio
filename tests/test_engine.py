"""Acceptance criteria from PRD section 6, checked over many input combinations."""

from decimal import Decimal
from itertools import product

import pytest
from conftest import (
    addition,
    full_addition,
    full_studio,
    hardscape,
    studio,
    tiny_patio,
)

from app.config import load_config
from app.estimate import build_estimate
from app.money import ZERO, total
from app.options import size_targets, validate_spec
from app.quantities import derive_quantities
from app.schedule import build_schedule
from app.types import Category, MustHave, OptionSize, PermitLevel, Quantity, Tier


def run(spec, config, level=PermitLevel.STANDARD_REVIEW, **kwargs):
    kwargs.setdefault("zip_code", "94110")
    kwargs.setdefault("tier", Tier.MID)
    estimate = build_estimate(spec, config, permit_level=level, **kwargs)
    return estimate, build_schedule(spec, estimate, config)


def assert_exact(estimate, schedule):
    assert estimate.subtotal == total(x.amount for x in estimate.lines)
    assert estimate.total == estimate.subtotal.plus(estimate.contingency)
    assert total(estimate.category_totals().values()) == estimate.total
    assert total(row.cost for row in schedule.phases) == estimate.total
    assert total(row.contingency for row in schedule.phases) == estimate.contingency
    assert total(week.amount for week in schedule.weeks) == estimate.total
    assert schedule.weeks[-1].cumulative == estimate.total
    assert schedule.total_weeks.likely == len(schedule.weeks)
    for row in schedule.phases:
        weeks = [w for w in schedule.weeks if w.phase_id == row.phase_id]
        assert total(w.amount for w in weeks) == row.cost
        assert row.cumulative == weeks[-1].cumulative
        own = total(line.amount for line in row.lines)
        for column in range(3):
            exact = Decimal(estimate.contingency[column]) * own[column] / estimate.subtotal[column]
            assert abs(row.contingency[column] - exact) < 1
    assert schedule.peak_week.amount.likely == max(w.amount.likely for w in schedule.weeks)


@pytest.mark.parametrize("make", [hardscape, tiny_patio, full_studio, full_addition])
def test_sums_are_exact_for_every_tier_level_and_zip(make, config):
    spec = make()
    minimum = config.projects[spec.project_type].minimum_permit_level
    levels = list(PermitLevel)[list(PermitLevel).index(minimum) :]
    for level, tier, zip_code in product(levels, Tier, ["94110", "39201"]):
        assert_exact(*run(spec, config, level, tier=tier, zip_code=zip_code))


def test_hand_calculated_patio(config):
    estimate, schedule = run(tiny_patio(), config, PermitLevel.NONE)
    assert estimate.subtotal == (160_000, 250_000, 390_000)
    assert estimate.contingency == (16_000, 25_000, 39_000)
    assert estimate.total == (176_000, 275_000, 429_000)
    assert [w.amount.likely for w in schedule.weeks] == [55_000, 22_000, 99_000, 99_000, 0]
    assert schedule.peak_week.number == 3


def test_deposit_progress_final_over_three_weeks(config):
    estimate, schedule = run(
        tiny_patio().model_copy(
            update={
                "surfaces": (
                    tiny_patio().surfaces[0].model_copy(update={"length_ft": Decimal(40)}),
                )
            }
        ),
        config,
        PermitLevel.NONE,
    )
    build = [w.amount.likely for w in schedule.weeks if w.phase_id == "build"]
    paving = sum(x.amount.likely for x in estimate.lines if x.item_id == "paving") * 11 // 10
    assert len(build) == 3
    # 10% + 80%/3, 80%/3, 80%/3 + 10%
    assert build == pytest.approx([paving * 11 / 30, paving * 8 / 30, paving * 11 / 30], abs=2)


def test_quantities_for_gable_studio_and_attached_addition(config):
    detached = derive_quantities(studio())
    attached = derive_quantities(addition())
    assert detached[Quantity.FOOTPRINT_SQFT] == 192
    assert detached[Quantity.WALL_SQFT] == 56 * 9 + 36  # two gable ends of 18 sq. ft.
    assert attached[Quantity.WALL_SQFT] == 44 * 9 + 18
    assert detached[Quantity.ROOF_SQFT] == Decimal("281.74")  # 14 * 18 * sqrt(180) / 12
    assert attached[Quantity.ROOF_SQFT] == Decimal("266.09")  # 14 * 17 * sqrt(180) / 12


def test_regional_multiplier_skips_fees(config):
    pricier = config.model_copy(
        update={
            "regional": config.regional.model_copy(
                update={"labor_by_zip3": {"941": Decimal("1.5")}}
            )
        }
    )
    base, _ = run(full_studio(), config)
    local, _ = run(full_studio(), pricier)
    for before, after in zip(base.lines, local.lines, strict=True):
        if before.category is Category.LABOR:
            assert after.amount.likely == round(before.amount.likely * 1.5)
        elif before.category is Category.MATERIALS or before.item_id == "impact_fees":
            assert after.amount == before.amount


def test_permit_level_none_removes_fees_and_permit_phases(config):
    estimate, schedule = run(hardscape(), config, PermitLevel.NONE)
    fees = [x.amount for x in estimate.lines if x.item_id == "permit_fees"]
    assert fees == [ZERO]
    assert {"permitting", "closeout"}.isdisjoint(r.phase_id for r in schedule.phases)


def test_permit_level_changes_weeks(config):
    _, quick = run(hardscape(), config, PermitLevel.OVER_THE_COUNTER)
    _, slow = run(hardscape(), config, PermitLevel.DESIGN_REVIEW_HOA)
    assert slow.total_weeks.likely > quick.total_weeks.likely


def test_addition_requires_standard_review(config):
    with pytest.raises(ValueError, match="at least standard_review"):
        run(addition(), config, PermitLevel.OVER_THE_COUNTER)


def test_dropping_a_scope_item_drops_both_halves(config):
    before, _ = run(hardscape(), config)
    after, schedule = run(hardscape(), config, dropped=frozenset({"pergola"}))
    assert [x.item_id for x in before.lines].count("pergola") == 2
    assert "pergola" not in [x.item_id for x in after.lines]
    assert after.total.likely < before.total.likely
    assert_exact(after, schedule)


def test_weeks_change_only_when_a_whole_phase_is_dropped(config):
    spec = hardscape()
    _, base = run(spec, config)
    _, partial = run(spec, config, dropped=frozenset({"turf"}))
    estimate, emptied = run(spec, config, dropped=frozenset({"paving", "decking", "pergola"}))
    assert partial.total_weeks == base.total_weeks
    assert "build" not in [r.phase_id for r in emptied.phases]
    assert emptied.total_weeks.likely < base.total_weeks.likely
    assert_exact(estimate, emptied)


def test_tier_switch_applies_to_one_phase(config):
    before, _ = run(full_studio(), config)
    after, schedule = run(full_studio(), config, tier_by_phase={"finishes": Tier.PREMIUM})
    assert "finishes" in before.tier_sensitive_phases
    assert "permitting" not in before.tier_sensitive_phases
    changed = {a.item_id for a, b in zip(after.lines, before.lines, strict=True) if a != b}
    assert changed == {"interior", "design", "permit_fees"}
    assert schedule.total_weeks == run(full_studio(), config)[1].total_weeks
    assert_exact(after, schedule)


@pytest.mark.parametrize("item_id", ["hvac", "plumbing", "bathroom_allowance"])
def test_must_have_items_cannot_be_dropped(item_id, config):
    with pytest.raises(ValueError, match="cannot drop"):
        run(
            full_studio(),
            config,
            must_haves=frozenset(MustHave),
            dropped=frozenset({item_id}),
        )


def test_must_haves_are_present_and_hvac_is_otherwise_droppable(config):
    estimate, _ = run(full_studio(), config, must_haves=frozenset(MustHave))
    ids = {x.item_id for x in estimate.lines}
    assert {i for items in config.must_haves.values() for i in items} <= ids
    run(full_studio(), config, dropped=frozenset({"hvac"}))
    with pytest.raises(ValueError, match="missing must-haves"):
        run(studio(), config, must_haves=frozenset({MustHave.BATHROOM}))


def test_zero_week_phase_with_cost_is_paid_in_the_next_phase(config):
    project = config.projects["A"]
    zero = {"low": 0, "likely": 0, "high": 0}
    for phase_id, receiver, week in [("site_prep", "build", 0), ("finishes", "build", -1)]:
        phases = tuple(
            p.model_copy(
                update={
                    "duration": type(p.duration).model_validate(
                        {"base": zero, "per_100_sqft": zero}
                    )
                }
            )
            if p.id == phase_id
            else p
            for p in project.phases
            if p.id != "closeout"
        )
        changed = config.model_copy(
            update={
                "projects": config.projects | {"A": project.model_copy(update={"phases": phases})}
            }
        )
        estimate, schedule = run(hardscape(), changed, PermitLevel.NONE)
        rows = {r.phase_id: r for r in schedule.phases}
        assert phase_id not in rows
        assert any(x.phase == phase_id for x in rows[receiver].lines)
        weeks = [w for w in schedule.weeks if w.phase_id == receiver]
        assert weeks[week].amount.likely > weeks[1].amount.likely
        assert_exact(estimate, schedule)


def test_outputs_expose_lump_sums_only(config):
    estimate, _ = run(full_addition(), config)
    assert set(vars(estimate.lines[0])) == {
        "item_id",
        "name",
        "category",
        "phase",
        "timing",
        "droppable",
        "amount",
    }


def test_category_shares_sum_to_100_percent(config):
    estimate, _ = run(full_addition(), config)
    for column in range(3):
        assert sum(s[column] for s in estimate.category_shares().values()) == 1000
    assert estimate.over_budget(estimate.total.likely - 1)
    assert not estimate.over_budget(estimate.total.likely)


def test_spec_validation(config):
    spec = studio()  # 192 sq. ft.
    assert validate_spec(spec, config, target_sqft=Decimal(200)) == []
    problems = validate_spec(
        spec,
        config,
        target_sqft=Decimal(300),
        lot_sqft=Decimal(100),
        must_haves=frozenset({MustHave.HVAC}),
    )
    assert len(problems) == 3


def test_options_larger_than_the_lot_are_left_out(config):
    sizes = size_targets(config, Decimal(200), lot_sqft=Decimal(220))
    assert list(sizes) == [OptionSize.COMPACT, OptionSize.TARGET]


def test_spec_rejects_prices(config):
    with pytest.raises(ValueError):
        studio(total_cost=1000)


def test_config_is_marked_as_placeholder():
    assert load_config().placeholder
