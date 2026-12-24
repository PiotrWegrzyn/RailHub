"""The rules of the streets of towns, for godot/data/tables/streets.json: what the gardens, squares, markets
and parks are laid out like (railroads.ui.pixel.plot_layouts), what everything on them is, what goes along
the roads and stands beside them (kerbside), what closes them where track crosses (crossings), and every
number these go by, each module's under its name. tools/godot/tables.py writes it with the rest."""

import importlib
import json

import numpy as np
from plain import plain

from railroads.sim.constructions import BuildingKind
from railroads.ui.pixel.art.fences import STYLES
from railroads.ui.pixel.art.plot_things import PLOT_THINGS
from railroads.ui.pixel.art.street_life import PASSERS
from railroads.ui.pixel.plot_layouts import (
    FENCES,
    FOLK_OF,
    LAYOUTS,
    NATURE,
    PARTINGS,
    WHEELS_OF,
    Layout,
    Put,
)
from railroads.ui.pixel.scenery import UNFENCED, fence_style
from railroads.ui.pixel.sheet import SHEET_INDEX, SpriteSheet
from railroads.ui.pixel.town_fillers import people_of

# The numbers and lists taken from each module as they stand there.
NUMBERS: dict[str, tuple[str, ...]] = {
    "town_roads": ("JOIN_STEPS",),
    "road_surfaces": ("SETTS_FROM", "STREETS_FROM", "AGES_FROM"),
    "town_fillers": (
        *("DENSE_NEIGHBOURHOOD", "PARK_FROM", "SQUARE_FROM", "MARKET_FROM"),
        *("VEGETABLE_SHARE", "VEGETABLE_SEED", "OWN_GROUND"),
    ),
    "plots": (
        *("APART", "CELLS_APART", "MIDDLE_REACH", "MIDDLE_SIXTHS", "FEET_OUT", "HIDES"),
        *("PARTED", "PARTED_CELLS", "PARTED_SIDES"),
    ),
    "kerbside": (
        *("DRIVING", "WAITING", "WALKING", "QUEUEING", "LAMPS", "DRIVEN", "WAITED", "WALKED"),
        *("LANE", "KERB", "GAP", "PATH", "LAMP_OUT", "CLEAR", "APART", "SPOTS", "STRAYS"),
        *("APART_MIX", "MIX_CHANCE", "STOPS_SHORT", "QUEUE_GAP", "BEHIND_POSTS", "CORNER"),
        *("QUEUED", "ROOMS"),
    ),
    "crossings": (
        *("LOOKS", "CROSSED_FROM", "PAVINGS", "HALVES", "CLOSED_AT", "HUT_ALONG", "HUT_ASIDE"),
        "ROOM_IN_ROAD",
    ),
    "scenery": ("PLOT_GROUND", "BEYOND", "FENCE_STRAYS", "BED_STRAIGHT", "HUT_ROOM"),
    "track_art": ("BANK", "DOUBLE_SPACING", "QUADRUPLE_OUTER", "ISLAND_TRACKS"),
    "ground_palette": ("GROWN_FROM_LAND",),
    "art.lit_scene": ("CELL_METRES",),
    "art.layouts": ("HEX_TURN",),
    "art.fences": ("FENCE_INSET",),
    "art.garden_fences": ("LENGTH",),
    "art.stations": ("REACHES",),
}


def layout(one: Layout) -> dict[str, object]:
    """A layout, its things as lists in the order of Put's fields."""
    return {
        "often": one.often,
        "sixths": one.sixths,
        "ages": one.ages,
        "gate": one.gate,
        "star": one.star,
        "middle": one.middle,
        "puts": [put(each) for each in one.puts],
    }


def put(one: Put) -> list[object]:
    return [
        *(one.what, one.out, one.across, one.turn),
        *(one.often, one.strays, one.down, one.like),
    ]


def nature() -> dict[str, object]:
    """How many looks each tree and bush of the map has on plots, and whether it rises high."""
    names = list(json.loads(SHEET_INDEX.read_text()))
    sheet = SpriteSheet(names, [], np.zeros((0, 2), dtype=np.int64))
    return {
        name: {"looks": len(some) or len(sheet.variants(family)), "tall": high}
        for name, (family, some, high) in NATURE.items()
    }


def things() -> dict[str, object]:
    asked = ("looks", "ages", "ways", "flat", "front", "tall")
    return {
        name: {field: getattr(one, field) for field in asked} for name, one in PLOT_THINGS.items()
    }


def streets() -> dict[str, dict[str, object]]:
    found = {
        name.rpartition(".")[2]: {
            each: getattr(importlib.import_module(f"railroads.ui.pixel.{name}"), each)
            for each in wanted
        }
        for name, wanted in NUMBERS.items()
    }
    found["town_fillers"]["PEOPLE"] = {kind: people_of(kind) for kind in BuildingKind}
    found["fences"]["STYLES"] = list(STYLES)
    found["scenery"]["FENCES"] = {
        kind: fence_style(kind) for kind in BuildingKind if kind not in UNFENCED
    }
    found["plot_layouts"] = {
        "LAYOUTS": {name: layout(one) for name, one in LAYOUTS.items()},
        "FENCES": {name: layout(one) for name, one in FENCES.items()},
        "PARTINGS": {name: layout(one) for name, one in PARTINGS.items()},
        "THINGS": things(),
        "NATURE": nature(),
        "FOLK_OF": {
            name: {"roads": roads, "only": only, "but": but}
            for name, (roads, only, but) in FOLK_OF.items()
        },
        "WHEELS_OF": WHEELS_OF,
        "PASSERS": {
            name: {"looks": one.looks, "ahead": one.ahead, "aside": one.aside}
            for name, one in PASSERS.items()
        },
    }
    return {name: plain(each) for name, each in found.items()}


def written(value: object, spread: int = 2) -> str:
    """JSON with a line for each constant, and for each entry of those that hold many of a kind, so that a
    change shows in git as what changed."""
    of_dicts = isinstance(value, dict) and all(isinstance(one, dict) for one in value.values())
    if value and (spread > 0 or of_dicts):
        lines = (f"{json.dumps(k)}:{written(v, spread - 1)}" for k, v in value.items())
        return "{\n" + ",\n".join(lines) + "\n}"
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def text() -> str:
    return written(streets()) + "\n"
