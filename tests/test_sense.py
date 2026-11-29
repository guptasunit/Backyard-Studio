"""Common-sense checks a homeowner or contractor would expect."""

from decimal import Decimal

import pytest
from conftest import addition, full_addition, full_studio, hardscape, studio, tiny_patio

from app.config import Phase, WeekRange
from app.estimate import build_estimate
from app.options import validate_spec
from app.types import Category, PermitLevel, Tier, Timing

PROFESSIONALS = {"design", "structural_engineer", "energy_calcs", "survey", "soils_report"}


def problems(spec, config):
    return validate_spec(spec, config, target_sqft=spec.footprint_sqft)


def estimate(spec, config, **kwargs):
    kwargs.setdefault("zip_code", "94110")
    return build_estimate(
        spec, config, tier=Tier.MID, permit_level=PermitLevel.STANDARD_REVIEW, **kwargs
    )


@pytest.mark.parametrize(
    "make", [hardscape, tiny_patio, studio, addition, full_studio, full_addition]
)
def test_reasonable_designs_pass(make, config):
    assert problems(make(), config) == []


@pytest.mark.parametrize(
    ("spec", "reason"),
    [
        (addition(windows=0), "window"),
        (studio(windows=0), "window"),
        (studio(exterior_doors=0), "exterior door"),
        (studio(windows=100), "too many windows"),
        (studio(width_ft=6, depth_ft=20), "at least 7 ft"),
        (studio(width_ft=500, depth_ft=500), "footprint must be"),
        (studio(roof_style="flat", roof_pitch_rise_per_12=18), "flat roof"),
        (studio(roof_pitch_rise_per_12=0), "sloped roof"),
        (studio(utility_run_ft=0), "utility run"),
        (addition(wall_opening_width_ft=13), "wall opening"),
        (hardscape(pergola={"length_ft": 40, "width_ft": 40}), "pergola"),
    ],
)
def test_implausible_designs_are_rejected(spec, reason, config):
    assert any(reason in p for p in problems(spec, config))


def test_addition_needs_no_exterior_door_or_utility_run(config):
    assert problems(addition(exterior_doors=0, utility_run_ft=0), config) == []


@pytest.mark.parametrize("zip_code", ["", "abc", "9411", "941100", "94110-1234"])
def test_malformed_zip_is_rejected(zip_code, config):
    with pytest.raises(ValueError, match="5 digits"):
        estimate(studio(), config, zip_code=zip_code)


@pytest.mark.parametrize("make", [studio, addition])
def test_buildings_include_each_design_professional(make, config):
    lines = {x.item_id: x for x in estimate(make(), config).lines}
    assert PROFESSIONALS <= set(lines)
    for item_id in PROFESSIONALS:
        assert lines[item_id].category is Category.DESIGN_PERMITS
        assert lines[item_id].phase == "design"
        assert lines[item_id].amount.likely > 0


def test_engineer_cannot_be_dropped_from_a_building_but_survey_can(config):
    with pytest.raises(ValueError, match="cannot drop"):
        estimate(addition(), config, dropped=frozenset({"structural_engineer"}))
    estimate(addition(), config, dropped=frozenset({"survey", "soils_report"}))


def test_patio_needs_no_engineer_unless_it_has_a_structure(config):
    plain = {x.item_id for x in estimate(tiny_patio(), config).lines}
    built = {x.item_id for x in estimate(hardscape(), config).lines}
    assert "structural_engineer" not in plain
    assert "structural_engineer" in built


def test_professional_fees_do_not_raise_permit_fees(config):
    def permit(result):
        return next(x.amount for x in result.lines if x.item_id == "permit_fees")

    full = estimate(addition(), config)
    fewer = estimate(addition(), config, dropped=frozenset({"survey", "soils_report"}))
    assert permit(full) == permit(fewer)


@pytest.mark.parametrize("make", [hardscape, studio, addition])
def test_more_or_better_never_costs_less(make, config):
    spec = make()

    def likely(spec, tier):
        return build_estimate(
            spec, config, zip_code="94110", tier=tier, permit_level=PermitLevel.STANDARD_REVIEW
        ).total.likely

    assert likely(spec, Tier.BUDGET) < likely(spec, Tier.MID) < likely(spec, Tier.PREMIUM)
    bigger = (
        hardscape(drainage_run_ft=Decimal(80)) if spec.project_type == "A" else make(depth_ft=20)
    )
    assert likely(bigger, Tier.MID) > likely(spec, Tier.MID)


def test_amounts_are_ordered_and_never_negative(config):
    for line in estimate(full_addition(), config).lines:
        assert 0 <= line.amount.low <= line.amount.likely <= line.amount.high


def test_config_rejects_bad_week_ranges_and_untimed_phases():
    with pytest.raises(ValueError):
        WeekRange(low=5, likely=2, high=9)
    with pytest.raises(ValueError, match="needs_permit"):
        Phase(id="x", name="X")


def test_architect_is_paid_in_stages_and_others_upfront(config):
    lines = {x.item_id: x for x in estimate(addition(), config).lines}
    assert lines["design"].timing is Timing.PROGRESS
    assert all(lines[i].timing is Timing.UPFRONT for i in PROFESSIONALS - {"design"})


def test_regional_multiplier_applies_to_professionals_but_not_impact_fees(config):
    regional = config.regional.model_copy(update={"labor_by_zip3": {"941": Decimal("1.5")}})
    local = config.model_copy(update={"regional": regional})
    before = {x.item_id: x.amount.likely for x in estimate(addition(), config).lines}
    after = {x.item_id: x.amount.likely for x in estimate(addition(), local).lines}
    for item_id in PROFESSIONALS - {"design"}:
        assert after[item_id] == before[item_id] * 3 // 2
    assert after["impact_fees"] == before["impact_fees"]
