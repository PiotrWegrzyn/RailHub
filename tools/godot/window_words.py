"""Writes the words of the windows that never change during a game into
godot/game/windows/data/words.json: the maps, difficulties and tutorial chapters a new game picks
from and what each era brings.

    uv run python tools/godot/window_words.py"""

import json
import sys
import tomllib
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(Path(__file__).parent)]

from window_map_words import build, lenses

from railroads.newgame import EARLIEST_START_YEAR
from railroads.settings import MapChoice
from railroads.sim.calls import NEARLY_FULL
from railroads.sim.clock import END_YEAR, HISTORY_START, START_YEAR
from railroads.sim.company import PRICE_FACTORS, START_CASHES, TARGETS, Difficulty
from railroads.sim.facilities import (
    BY_SHED,
    LEVEL,
    PLACED,
    REACH,
    SHED_LEVELS,
    SHED_STALLS,
    USES,
)
from railroads.sim.finance import TRAIN_RESALE
from railroads.sim.goods import MIX_MOST
from railroads.sim.ladders import POINTS, Points, gives
from railroads.sim.level_perks import era_brings
from railroads.sim.railway import MAX_LEVEL, PLATFORM_REACH, REACH_LEVEL
from railroads.sim.rarity import RARITY
from railroads.sim.station_goods import LEVEL_CARS, STORAGE_CARS, STORAGE_STEP
from railroads.sim.tilemap import Relief, Temperature, Terrain, Tile, Vegetation
from railroads.sim.tiles import ERAS, MOST_APART
from railroads.tutorial.steps import CHAPTERS
from railroads.ui.biomes import biome_of
from railroads.ui.main_menu import (
    BANKRUPTCY_NOTE,
    MOST_CASH,
    SEEDS,
    difficulty_figures,
    map_note,
    maps_by_level,
)
from railroads.ui.station_stock import CATEGORIES
from railroads.ui.station_window import FACILITIES_HELP, FACILITY_EFFECTS
from railroads.ui.waiting_screen import (
    JOKE_SECONDS,
    RANDOM_JOKES,
    TIP_SECONDS,
    TIPS,
    WORK,
    WORK_SECONDS,
)
from railroads.words import share_of

OUT = ROOT / "godot" / "game" / "windows" / "data" / "words.json"


def new_game() -> dict[str, object]:
    return {
        "maps": [
            {
                "level": level,
                "maps": [
                    {
                        "title": choice.value,
                        "key": choice.start_map.key if choice.start_map else "world",
                        "note": map_note(choice),
                    }
                    for choice in choices
                ],
            }
            for level, choices in maps_by_level()
        ],
        "random_map": MapChoice.WORLD.value,
        "difficulties": [
            {
                "name": difficulty.value,
                "cash": START_CASHES[difficulty],
                "price_factor": PRICE_FACTORS[difficulty],
                "target": TARGETS[difficulty],
                "figures": [
                    {"label": label, "value": value, "what": what}
                    for _, label, value, what in difficulty_figures(difficulty)
                ],
            }
            for difficulty in Difficulty
        ],
        "bankruptcy": BANKRUPTCY_NOTE,
        "years": {
            "history": HISTORY_START,
            "earliest": EARLIEST_START_YEAR,
            "start": START_YEAR,
            "end": END_YEAR,
        },
        "seeds": SEEDS,
        "most_cash": MOST_CASH,
    }


def facilities() -> list[dict[str, object]]:
    return [
        {
            "name": facility.value,
            "good": good.value,
            "amount": amount,
            "level": LEVEL[facility],
            "effect": FACILITY_EFFECTS[facility],
            "placed": facility in PLACED,
            "by_shed": facility in BY_SHED,
        }
        for facility, (good, amount) in USES.items()
    ]


def paper() -> dict[str, object]:
    """What the paper maps need: the biome of every terrain, relief, temperature and vegetation, and
    how many people live in every kind of building."""
    kinds = ((Terrain, Relief, Temperature), Vegetation)
    biomes = [
        int(biome_of(Tile(terrain, vegetation, temperature, height_m=0, relief=relief)))
        for terrain, relief, temperature in product(*kinds[0])
        for vegetation in kinds[1]
    ]
    people = {
        kind.value: value
        for kind in POINTS
        for given, value in gives(kind)
        if given == Points.POPULATION
    }
    return {"biomes": biomes, "people": people}


def main() -> None:
    told = {
        "version": tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"],
        "new_game": new_game(),
        "chapters": [
            {"title": chapter.title, "about": chapter.about, "minutes": chapter.minutes}
            for chapter in CHAPTERS
        ],
        "facilities": facilities(),
        "facilities_help": FACILITIES_HELP,
        "paper": paper(),
        "categories": CATEGORIES,
        "build": build(),
        "rarity": {
            kind.value: RARITY[kind].value for kind in sorted(RARITY, key=lambda one: one.value)
        },
        "most_apart": MOST_APART,
        "lenses": lenses(),
        "station": {
            "most_level": MAX_LEVEL,
            "level_cars": LEVEL_CARS,
            "storage_cars": STORAGE_CARS,
            "storage_step": STORAGE_STEP,
            "reach_level": REACH_LEVEL,
            "platform_reach": PLATFORM_REACH,
            "facility_reach": REACH,
            "shed_levels": SHED_LEVELS,
            "shed_stalls": SHED_STALLS,
        },
        "trains": {
            "resale": share_of(TRAIN_RESALE),
            "mix_most": MIX_MOST,
            "nearly_full": f"{NEARLY_FULL:.0%}",
        },
        "waiting": {
            "jokes": RANDOM_JOKES,
            "work": WORK,
            "tips": TIPS,
            "joke_seconds": JOKE_SECONDS,
            "work_seconds": WORK_SECONDS,
            "tip_seconds": TIP_SECONDS,
        },
        "eras": [
            {"level": era.level, "brings": era_brings(number)}
            for number, era in enumerate(ERAS, start=1)
        ],
    }
    OUT.write_text(json.dumps(told, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
