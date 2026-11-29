from decimal import Decimal

import pytest

from app.config import load_config
from app.spec import AdditionSpec, HardscapeSpec, StudioSpec


@pytest.fixture(scope="session")
def config():
    return load_config()


def hardscape(**changes):
    data = {
        "project_type": "A",
        "option": "target",
        "placement": "rear yard",
        "surfaces": [
            {"kind": "patio", "length_ft": "15", "width_ft": "12"},
            {"kind": "deck", "length_ft": "10", "width_ft": "8"},
            {"kind": "turf", "length_ft": "11", "width_ft": "7"},
            {"kind": "planting", "length_ft": "9", "width_ft": "3"},
        ],
        "pergola": {"length_ft": "10", "width_ft": "10"},
        "irrigation": True,
        "drainage_run_ft": "23",
        "light_fixtures": 7,
    }
    return HardscapeSpec.model_validate(data | changes)


_BUILDING = {
    "option": "target",
    "placement": "rear yard",
    "width_ft": "12",
    "depth_ft": "16",
    "wall_height_ft": "9",
    "roof_style": "gable",
    "roof_pitch_rise_per_12": "6",
    "windows": 3,
    "exterior_doors": 1,
    "utility_run_ft": "37",
}


def studio(**changes):
    return StudioSpec.model_validate({"project_type": "B"} | _BUILDING | changes)


def addition(**changes):
    data = {"project_type": "C", "wall_opening_width_ft": "6"} | _BUILDING
    return AdditionSpec.model_validate(data | changes)


def full_studio():
    return studio(
        bathroom=True, kitchenette=True, hvac=True, porch={"length_ft": "12", "width_ft": "6"}
    )


def full_addition():
    return addition(bathroom=True, kitchenette=True, hvac=True, panel_upgrade=True)


def tiny_patio():
    return hardscape(
        surfaces=[{"kind": "patio", "length_ft": Decimal(10), "width_ft": Decimal(10)}],
        pergola=None,
        irrigation=False,
        drainage_run_ft=0,
        light_fixtures=0,
    )
