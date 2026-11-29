"""Shared enumerations."""

from enum import StrEnum


class ProjectType(StrEnum):
    HARDSCAPE = "A"
    STUDIO = "B"
    ADDITION = "C"


class Tier(StrEnum):
    BUDGET = "budget"
    MID = "mid"
    PREMIUM = "premium"


class PermitLevel(StrEnum):
    """Ordered from least to most review."""

    NONE = "none"
    OVER_THE_COUNTER = "over_the_counter"
    STANDARD_REVIEW = "standard_review"
    DESIGN_REVIEW_HOA = "design_review_hoa"


class MustHave(StrEnum):
    BATHROOM = "bathroom"
    KITCHENETTE = "kitchenette"
    HVAC = "hvac"


class OptionSize(StrEnum):
    COMPACT = "compact"
    TARGET = "target"
    EXPANDED = "expanded"


class Category(StrEnum):
    LABOR = "labor"
    MATERIALS = "materials"
    DESIGN_PERMITS = "design_permits"
    CONTINGENCY = "contingency"


class Timing(StrEnum):
    UPFRONT = "upfront"
    PROGRESS = "progress"  # deposit + progress + final


class Quantity(StrEnum):
    """Quantities Python derives from a design spec (app/quantities.py)."""

    FOOTPRINT_SQFT = "footprint_sqft"
    PATIO_SQFT = "patio_sqft"
    DECK_SQFT = "deck_sqft"
    TURF_SQFT = "turf_sqft"
    PLANTING_SQFT = "planting_sqft"
    PERGOLA_SQFT = "pergola_sqft"
    PORCH_SQFT = "porch_sqft"
    IRRIGATED_SQFT = "irrigated_sqft"
    DRAINAGE_LF = "drainage_lf"
    LIGHT_FIXTURES = "light_fixtures"
    WALL_SQFT = "wall_sqft"
    ROOF_SQFT = "roof_sqft"
    WINDOWS = "windows"
    DOORS = "doors"
    TRENCH_LF = "trench_lf"
    WALL_OPENING_LF = "wall_opening_lf"
