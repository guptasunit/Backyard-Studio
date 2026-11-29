"""Option size targets and design-spec validation (PRD 3.3, 3.4 step 3)."""

from decimal import Decimal

from app.config import Config
from app.spec import AdditionSpec, DesignSpec, HardscapeSpec, RoofStyle
from app.types import MustHave, OptionSize


def size_targets(
    config: Config, target_sqft: Decimal, lot_sqft: Decimal | None = None
) -> dict[OptionSize, Decimal]:
    """Sizes to request; options larger than a user-entered lot are left out."""
    sizes = {size: target_sqft * factor for size, factor in config.option_size_factors.items()}
    return {size: sqft for size, sqft in sizes.items() if lot_sqft is None or sqft <= lot_sqft}


def _common_sense(spec: DesignSpec, config: Config) -> list[str]:
    """Reject designs that are impossible or clearly wrong, whatever size was asked for."""
    limits = config.spec_limits
    problems = []
    size = limits.footprint_sqft[spec.project_type]
    if not size.min <= spec.footprint_sqft <= size.max:
        problems.append(f"footprint must be {size.min} to {size.max} sq. ft. for this project")

    if isinstance(spec, HardscapeSpec):
        if spec.pergola and spec.pergola.area > spec.footprint_sqft:
            problems.append("pergola is larger than the whole project area")
        return problems

    attached = isinstance(spec, AdditionSpec)
    if min(spec.width_ft, spec.depth_ft) < limits.min_room_dimension_ft:
        problems.append(f"a room must be at least {limits.min_room_dimension_ft} ft each way")
    if spec.windows < limits.min_windows:
        problems.append(f"a room needs at least {limits.min_windows} window")
    if not attached and spec.exterior_doors < limits.min_doors_detached:
        problems.append("a detached building needs an exterior door")

    wall_length = 2 * spec.depth_ft + (1 if attached else 2) * spec.width_ft
    openings = (spec.windows + spec.exterior_doors) * limits.opening_width_ft
    if openings > wall_length * limits.max_opening_share:
        problems.append("too many windows and doors for the wall length")

    if spec.roof_style is RoofStyle.FLAT:
        if spec.roof_pitch_rise_per_12 > limits.max_flat_pitch:
            problems.append("a flat roof can't have a steep pitch")
    elif spec.roof_pitch_rise_per_12 < limits.min_sloped_pitch:
        problems.append("a sloped roof needs a pitch")

    if attached and spec.wall_opening_width_ft > spec.width_ft:
        problems.append("the wall opening is wider than the attached wall")
    if not attached and spec.utility_run_ft == 0:
        problems.append("a detached building needs a utility run for power")
    return problems


def validate_spec(
    spec: DesignSpec,
    config: Config,
    *,
    target_sqft: Decimal,
    lot_sqft: Decimal | None = None,
    must_haves: frozenset[MustHave] = frozenset(),
) -> list[str]:
    """Return the reasons a spec is rejected; an empty list means it passes."""
    problems = _common_sense(spec, config)
    wanted = target_sqft * config.option_size_factors[spec.option]
    if abs(spec.footprint_sqft - wanted) > wanted * config.size_tolerance:
        problems.append(
            f"footprint {spec.footprint_sqft:.0f} sq. ft. is outside "
            f"±{config.size_tolerance:.0%} of {wanted:.0f} sq. ft."
        )
    if lot_sqft is not None and spec.lot_coverage_sqft > lot_sqft:
        problems.append("footprint is larger than the lot")
    for must_have in sorted(must_haves):
        if must_have.value not in spec.features:
            problems.append(f"missing must-have: {must_have.value}")
    return problems
