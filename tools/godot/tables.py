"""Writes every number and list the Python game's rules are made of into godot/data/tables/, a file
for each module of railroads.sim and for those of railroads that set up a game and make its land
(BESIDE_SIM): its constants in capitals, and its enums in their order. The enums of railroads.sim also
go into godot/core/src/names.gen.hpp, for the core to name goods, kinds and needs by. What the streets
of towns go by is a file of its own (street_tables.py).

    uv run python tools/godot/tables.py

The core reads these files, so no number is ever typed twice; run it again after merging staging."""

import ast
import importlib
import inspect
import json
import pkgutil
import sys
from collections.abc import Callable
from enum import Enum, IntEnum
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(Path(__file__).parent)]

import street_tables  # noqa: E402
from parts.land import land_part  # noqa: E402
from plain import NotPlain, plain  # noqa: E402
from true_lengths import APART, model_ends  # noqa: E402

import railroads.sim  # noqa: E402
from railroads.mapgen import noise, start, strategies, terrain_tiles  # noqa: E402
from railroads.sim.novelties import NOVELTIES, ByTown, Novelty  # noqa: E402
from railroads.sim.track_rules import BRIDGES  # noqa: E402
from railroads.sim.trains import COACH_LENGTHS, ENGINE_LENGTHS, ENGINES, Train  # noqa: E402
from railroads.tutorial.place import place_map  # noqa: E402
from railroads.ui.pixel.art.lit_scene import CELL_METRES  # noqa: E402
from railroads.ui.pixel.train_scale import COUPLING, MODEL_METRES  # noqa: E402

OUT = ROOT / "godot" / "data" / "tables"
NAMES = ROOT / "godot" / "core" / "src" / "names.gen.hpp"
BESIDE_SIM = [
    *("land", "places", "maps", "newgame"),
    *("mapgen.area", "mapgen.garrisons", "mapgen.noise", "mapgen.place_map", "mapgen.presets"),
    *("mapgen.seeding", "mapgen.start", "mapgen.strategies", "mapgen.streams"),
    *("mapgen.terrain_tiles", "mapgen.world", "mapgen.world_files"),
]


def own_names(module: object) -> set[str]:
    """What a module sets itself, not what it takes from others."""
    names: set[str] = set()
    for part in ast.parse(inspect.getsource(module)).body:
        targets = part.targets if isinstance(part, ast.Assign) else [getattr(part, "target", None)]
        names |= {t.id for t in targets if isinstance(t, ast.Name)}
    return names


def novelties() -> list[dict[str, object]]:
    """The one-off buildings a game may get: from when, until when if they ever stop, where in words, and
    how many people the biggest town has around it for those that go up by it. The core has the rules of the
    others."""
    always = Novelty.__dataclass_fields__["until_year"].default
    return [
        {
            "kind": plain(one.kind),
            "from_year": one.from_year,
            "until_year": None if one.until_year == always else one.until_year,
            "where": one.where,
            "least": int(one.place.least) if isinstance(one.place, ByTown) else None,
        }
        for one in NOVELTIES
    ]


def defaults(*calls: Callable[..., object]) -> dict[str, object]:
    """What each of these classes and functions takes when it is told nothing else, by its name."""
    return {
        call.__name__: {
            name: plain(one.default)
            for name, one in inspect.signature(call).parameters.items()
            if one.default is not one.empty
        }
        for call in calls
    }


# What Python works out as it is asked or has as defaults, put with the constants of its module.
WORKED_OUT = {
    "noise": defaults(noise.fractal_noise),
    "novelties": {"NOVELTIES": novelties()},
    "start": defaults(start.pick_start_bounds),
    "strategies": defaults(
        strategies.WaterFromShapes,
        strategies.ReliefFromSlopes,
        strategies.TemperatureFromClimate,
        strategies.VegetationPlaceholder,
    ),
    "terrain_tiles": defaults(terrain_tiles.elevation_from_tiles),
    "track_rules": {"BRIDGE_RULES": plain({kind: each.rules for kind, each in BRIDGES.items()})},
}


# What the windows count as too little to show, which the answers for them leave out, and what they
# call the land.
SHOWN = {
    "station_stock": ("SHOWN_AMOUNT",),
    "route_map": ("LEAST_MADE", "LEAST_WANTED"),
    "trains_window": ("WANTED_LEFT",),
    "biomes": ("WATER_BIOMES", "LAND_BIOMES"),
}


def shown() -> dict[str, object]:
    return {
        name: plain(getattr(importlib.import_module(f"railroads.ui.{module}"), name))
        for module, names in SHOWN.items()
        for name in names
    } | {
        "COACHES": coaches(),
        "COACHES_FROM": importlib.import_module(
            "railroads.ui.pixel.trains"
        ).COACH_GENERATIONS.start,
        "LIVERIES": liveries(),
        "TRAIN_COUPLING": COUPLING * MODEL_METRES,
        "TRAIN_PARTS": train_parts(),
    }


def train_parts() -> dict[str, dict[str, Any]]:
    """What each engine is made of, front first, each part with its length in metres, and where its
    chimney's mouth is: ahead of the middle of its front part and over the rails. A part is as long as
    its model, or as the Python game draws it while it has none."""
    drawn = importlib.import_module("railroads.ui.pixel.train_layer")
    ends = model_ends()
    found = {}
    for name in ENGINES:
        parts = drawn.TrainLayer._parts(Train("", engine=name))
        halves = drawn._halves([middle for _, middle in parts])
        chimney = drawn.ENGINES[name].chimney
        lengths = []
        for (look, _), half in zip(parts, halves, strict=True):
            kind = look[0].name.lower()
            called = {
                "tender": f"tnd_{name}",
                "unit": f"unit_{name}_{look[-1]}",
                "tail": f"tail_{name}",
            }
            model = called.get(kind, f"eng_{name}")
            if kind == "tail" and model not in ends:
                model = f"eng_{name}"
            length = 2 * half * CELL_METRES
            if model in ends:
                front, back = ends[model]
                length = front - back + APART - COUPLING * MODEL_METRES
            lengths.append([kind, round(length, 3)])
        found[name] = {
            "parts": lengths,
            "chimney": chimney and [round(each * MODEL_METRES, 3) for each in chimney],
        }
    return found


def ordinary_coach_lengths() -> list[float]:
    """How long the coaches of each generation are on the map, in cells, those for mail and dining cars too."""
    ends = model_ends()
    reach = [ends[f"car_passengers_{age + 1}"] for age in range(len(COACH_LENGTHS))]
    return [round((front - back + APART) / CELL_METRES, 4) for front, back in reach]


def engine_lengths() -> dict[str, float]:
    """How long each engine is on the map, in cells, all its parts coupled."""
    parts = train_parts()
    found = {}
    for name in ENGINE_LENGTHS:
        lengths = [length for _, length in parts[name]["parts"]]
        metres = sum(lengths) + COUPLING * MODEL_METRES * (len(lengths) - 1)
        found[name] = round(metres / CELL_METRES, 4)
    return found


def coaches() -> list[str]:
    """The engines whose cars for passengers and mail, and dining cars, run in their look."""
    drawn = importlib.import_module("railroads.ui.pixel.trains")
    return list(dict.fromkeys(name for name, _ in drawn.COACHES))


def coach_lengths() -> dict[str, list[float]]:
    """How long the cars in the look of the engine ahead of them are on the map, in cells, where they have
    models: the first of a train, those in the middle and the last."""
    ends = model_ends()
    found = {}
    for name in ENGINES:
        if (name in coaches() or ENGINES[name].maglev) and f"unit_{name}_0" in ends:
            cars = [f"unit_{name}_{place}" for place in (1, 0, 2)]
            reach = [ends.get(car, ends[f"unit_{name}_0"]) for car in cars]
            found[name] = [round((front - back + APART) / CELL_METRES, 4) for front, back in reach]
    return found


def liveries() -> dict[str, list[tuple[str, float]]]:
    """The looks but its own an engine comes in, each with the chance a train wears it."""
    drawn = importlib.import_module("railroads.ui.pixel.trains")
    looks = {name: drawn.liveries_of(name)[1:] for name in ENGINES}
    return {name: others for name, others in looks.items() if others}


def table(module: object, name: str) -> dict[str, object]:
    own = own_names(module)
    worked_out = WORKED_OUT.get(name, {})
    found: dict[str, object] = {}
    for title, value in vars(module).items():
        if inspect.isclass(value) and value.__module__ == module.__name__:
            if issubclass(value, Enum):
                members = [[m.name, plain(m), m.value] for m in value]
                found[title] = members
            continue
        if title not in own or not title.isupper() or title.startswith("_") or len(title) == 1:
            continue
        try:
            found[title] = plain(value)
        except NotPlain as problem:
            if title not in worked_out:
                print(f"{name}.{title} left out: {problem}")
    return found | worked_out


def enums() -> list[type[Enum]]:
    found = []
    for info in pkgutil.iter_modules(railroads.sim.__path__):
        module = importlib.import_module(f"railroads.sim.{info.name}")
        for value in vars(module).values():
            is_enum = inspect.isclass(value) and issubclass(value, Enum)
            own = is_enum and value.__module__ == module.__name__ and len(value)
            if own and value not in found:
                found.append(value)
    return found


# Enums whose name says too little outside their module.
RENAMED = {"Kind": "EngineKind", "Tile": "GoodsTile"}


def write_names() -> None:
    """The enums as C++ ones: those of whole numbers keep them, the others count from 0."""
    lines = [
        "// Written by tools/godot/tables.py from the enums of railroads.sim: don't edit it.",
        "#pragma once",
        "",
        '#include "names.hpp"',
        "",
        "namespace rail {",
    ]
    for one in enums():
        numbered = issubclass(one, IntEnum)
        values = [int(m) if numbered else i for i, m in enumerate(one)]
        members = ", ".join(f"{m.name} = {v}" for m, v in zip(one, values, strict=True))
        texts = ", ".join(json.dumps(plain(m), ensure_ascii=False) for m in one)
        name = RENAMED.get(one.__name__, one.__name__)
        lines += [
            "",
            f"enum class {name} : int {{ {members} }};",
            "template <>",
            f"struct Names<{name}> {{",
            f"    static constexpr int VALUES[] = {{{', '.join(map(str, values))}}};",
            f"    static constexpr const char* TEXTS[] = {{{texts}}};",
            "};",
        ]
    NAMES.write_text("\n".join([*lines, "", "}  // namespace rail", ""]))


def main() -> None:
    write_names()
    WORKED_OUT["trains"] = {
        "ENGINE_LENGTHS": engine_lengths(),
        "COACH_LENGTHS": ordinary_coach_lengths(),
        "OWN_COACH_LENGTHS": coach_lengths(),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.json"):
        old.unlink()
    names = [f"railroads.sim.{info.name}" for info in pkgutil.iter_modules(railroads.sim.__path__)]
    for name in sorted([*names, *(f"railroads.{name}" for name in BESIDE_SIM)]):
        found = table(importlib.import_module(name), name.rpartition(".")[2])
        if found:
            # A line for each constant, so that a change shows in git as what changed.
            text = (
                "{\n"
                + ",\n".join(
                    f"{json.dumps(k)}:{json.dumps(v, ensure_ascii=False, separators=(',', ':'))}"
                    for k, v in found.items()
                )
                + "\n}\n"
            )
            (OUT / f"{name.rpartition('.')[2]}.json").write_text(text)
    (OUT / "windows.json").write_text(json.dumps(shown(), indent=0) + "\n")
    (OUT / "streets.json").write_text(street_tables.text())
    (OUT / "tutorial.json").write_text(
        json.dumps({"PLACE": plain(land_part(place_map()))}, separators=(",", ":")) + "\n"
    )
    sizes = {p.stem: p.stat().st_size for p in OUT.glob("*.json")}
    print(f"{len(sizes)} tables, {sum(sizes.values()) / 1e3:.0f} KB:", sizes)


if __name__ == "__main__":
    main()
