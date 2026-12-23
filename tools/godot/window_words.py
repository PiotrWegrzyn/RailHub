"""Writes the words of the windows that never change during a game into
godot/game/windows/data/words.json: the maps, difficulties and tutorial chapters a new game picks
from and what each era brings.

    uv run python tools/godot/window_words.py"""

import json
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from railroads.newgame import EARLIEST_START_YEAR  # noqa: E402
from railroads.settings import MapChoice  # noqa: E402
from railroads.sim.clock import END_YEAR, HISTORY_START, START_YEAR  # noqa: E402
from railroads.sim.company import START_CASHES, TARGETS, Difficulty  # noqa: E402
from railroads.sim.level_perks import era_brings  # noqa: E402
from railroads.sim.tiles import ERAS  # noqa: E402
from railroads.tutorial.steps import CHAPTERS  # noqa: E402
from railroads.ui.main_menu import (  # noqa: E402
    BANKRUPTCY_NOTE,
    MOST_CASH,
    SEEDS,
    difficulty_figures,
    map_note,
    maps_by_level,
)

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


def main() -> None:
    told = {
        "version": tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"],
        "new_game": new_game(),
        "chapters": [
            {"title": chapter.title, "about": chapter.about, "minutes": chapter.minutes}
            for chapter in CHAPTERS
        ],
        "eras": [
            {"level": era.level, "brings": era_brings(number)}
            for number, era in enumerate(ERAS, start=1)
        ],
    }
    OUT.write_text(json.dumps(told, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
