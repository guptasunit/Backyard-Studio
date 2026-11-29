"""Deterministic quantities derived from a design spec (PRD 3.4 step 3)."""

from decimal import ROUND_HALF_UP, Decimal

from app.spec import AdditionSpec, DesignSpec, HardscapeSpec, RoofStyle, SurfaceKind
from app.types import Quantity

_HUNDREDTH = Decimal("0.01")


def _surface_area(spec: HardscapeSpec, *kinds: SurfaceKind) -> Decimal:
    return sum((s.area for s in spec.surfaces if s.kind in kinds), Decimal(0))


def _hardscape(spec: HardscapeSpec) -> dict[Quantity, Decimal]:
    return {
        Quantity.PATIO_SQFT: _surface_area(spec, SurfaceKind.PATIO),
        Quantity.DECK_SQFT: _surface_area(spec, SurfaceKind.DECK),
        Quantity.TURF_SQFT: _surface_area(spec, SurfaceKind.TURF),
        Quantity.PLANTING_SQFT: _surface_area(spec, SurfaceKind.PLANTING),
        Quantity.PERGOLA_SQFT: spec.pergola.area if spec.pergola else Decimal(0),
        Quantity.IRRIGATED_SQFT: (
            _surface_area(spec, SurfaceKind.TURF, SurfaceKind.PLANTING)
            if spec.irrigation
            else Decimal(0)
        ),
        Quantity.DRAINAGE_LF: spec.drainage_run_ft,
        Quantity.LIGHT_FIXTURES: Decimal(spec.light_fixtures),
    }


def _building(spec) -> dict[Quantity, Decimal]:
    attached = isinstance(spec, AdditionSpec)
    sloped = spec.roof_style is not RoofStyle.FLAT
    pitch = spec.roof_pitch_rise_per_12 if sloped else Decimal(0)

    # An addition shares one `width_ft` wall with the house.
    wall_run = 2 * spec.depth_ft + (1 if attached else 2) * spec.width_ft
    wall_area = wall_run * spec.wall_height_ft
    if spec.roof_style is RoofStyle.GABLE:
        # Gable ends sit on the `width_ft` sides; each triangle is width^2 * pitch / 48.
        ends = 1 if attached else 2
        wall_area += ends * spec.width_ft**2 * pitch / 48

    # An addition has no overhang on the attached side.
    roof_plan = (spec.width_ft + 2 * spec.roof_overhang_ft) * (
        spec.depth_ft + (1 if attached else 2) * spec.roof_overhang_ft
    )
    slope_factor = (pitch**2 + 144).sqrt() / 12

    quantities = {
        Quantity.PORCH_SQFT: spec.porch.area if spec.porch else Decimal(0),
        Quantity.WALL_SQFT: wall_area,
        Quantity.ROOF_SQFT: roof_plan * slope_factor,
        Quantity.WINDOWS: Decimal(spec.windows),
        Quantity.DOORS: Decimal(spec.exterior_doors),
        Quantity.TRENCH_LF: spec.utility_run_ft,
    }
    if attached:
        quantities[Quantity.WALL_OPENING_LF] = spec.wall_opening_width_ft
    return quantities


def derive_quantities(spec: DesignSpec) -> dict[Quantity, Decimal]:
    derived = _hardscape(spec) if isinstance(spec, HardscapeSpec) else _building(spec)
    derived[Quantity.FOOTPRINT_SQFT] = spec.footprint_sqft
    return {
        q: derived.get(q, Decimal(0)).quantize(_HUNDREDTH, rounding=ROUND_HALF_UP) for q in Quantity
    }
