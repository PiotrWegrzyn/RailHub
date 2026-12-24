"""Writes the tutorial for the Godot version: its chapters and steps in words, with the cells and
numbers their rules go by, into godot/game/windows/data/tutorial.json, the games its chapters
start from into godot/data/starts/tutorial-*.json and the land round them into
godot/data/places/tutorial.json. What each step asks for and when it is done is in
godot/game/windows/tutorial/steps.gd, by the step's title.

    uv run python tools/godot/window_tutorial.py"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(Path(__file__).parent)]

from places import place_of
from start import PLACES, start_of

from railroads.sim.grids import Cell
from railroads.sim.ownership import LOT, PAYBACK_YEARS, SHARES
from railroads.sim.trains import FIRST_ENGINE
from railroads.tutorial import place, steps
from railroads.tutorial.game import make_tutorial
from railroads.tutorial.steps import BOARDS, CHAPTERS, Step

OUT = ROOT / "godot" / "game" / "windows" / "data" / "tutorial.json"
OUR_WORDS = {
    "Production is its supply, how much of it is made; Consumption is its demand, how much of it "
    "buildings want.": "Supply is how much of it is made, Demand how much of it buildings want.",
}
STARTS = ROOT / "godot" / "data" / "starts"
PLACE = "tutorial"
CELLS = {
    "ashford": place.ASHFORD_STATION,
    "brookby": place.BROOKBY_STATION,
    "coalbrook": place.COALBROOK_STATION,
    "elmwood": place.ELMWOOD_STATION,
    "farm": place.SHOWN_FARM,
    "brewery": place.BREWERY,
    "orchard": place.SHOWN_ORCHARD,
    "furniture": place.FURNITURE_WORKS,
    "sawmills": place.SAWMILLS,
}


def cell_of(cell: Cell | None) -> list[int] | None:
    return None if cell is None else [cell[1], cell[0]]


def in_our_words(text: str) -> str:
    """A text of the Python game with what is called otherwise in this one: here supply and demand everywhere."""
    for theirs, ours in OUR_WORDS.items():
        text = text.replace(theirs, ours)
    return text


def told(step: Step) -> dict[str, object]:
    return {
        "title": step.title,
        "text": [in_our_words(line) for line in step.text],
        "task": step.task,
        "station": cell_of(step.station),
        "place": step.place,
        "needs": step.needs,
        "looks": step.looks,
        "drags": step.drags,
        "in_windows": step.in_windows,
        "opens_card": step.opens_card,
        "on_left": step.on_left,
        "free": step.free,
        "runs": step.runs,
        "cards": step.cards,
    }


def start_name(chapter: int) -> str:
    """The game a chapter starts from: nothing built, or the first chapter's railway a few months
    on, further on where the new year is near."""
    if chapter == 0:
        return "tutorial-1"
    return "tutorial-3" if CHAPTERS[chapter].steps is BOARDS else "tutorial-2"


def written(path: Path, value: dict[str, object]) -> None:
    lines = (
        f"{json.dumps(key)}:{json.dumps(each, ensure_ascii=False, separators=(',', ':'))}"
        for key, each in value.items()
    )
    path.write_text("{\n" + ",\n".join(lines) + "\n}\n")
    print(f"{path.relative_to(ROOT)}: {path.stat().st_size / 1000:.0f} kB")


def main() -> None:
    written(PLACES / f"{PLACE}.json", place_of(make_tutorial()))
    names = {start_name(number): number for number in reversed(range(len(CHAPTERS)))}
    for name, number in names.items():
        start = start_of(make_tutorial(number), PLACE)
        # Unlike a new game, the tutorial runs from its first step.
        start["clock"] |= {"paused": False}
        written(STARTS / f"{name}.json", start)
    written(
        OUT,
        {
            "chapters": [
                {"title": chapter.title, "start": start_name(number), "steps": len(chapter.steps)}
                for number, chapter in enumerate(CHAPTERS)
            ],
            "steps": [told(step) for step in steps.STEPS],
            "cells": {name: cell_of(cell) for name, cell in CELLS.items()},
            "opening": cell_of(place.ASHFORD),
            "near": steps.NEAR,
            "waiting_speed": steps.WAITING_SPEED,
            "round_speed": steps.ROUND_SPEED,
            "schedules_tab": steps.SCHEDULES_TAB,
            "first_engine": FIRST_ENGINE,
            "sharing": [good.value for good in steps.SHARING],
            "mix_most": steps.MIX_MOST,
            "coal_cars": steps.COAL_CARS,
            "full": steps.FULL,
            "hops_a_beer": steps.HOPS_A_BEER,
            "planks_a_piece": steps.PLANKS_A_PIECE,
            "control_lot": steps.CONTROL_LOT,
            "lot": LOT,
            "shares": SHARES,
            "payback_years": PAYBACK_YEARS,
            "second_track": steps.LINE_CELLS // 2,
            "suggested": {
                board.name.lower(): [tile.value for tile in tiles]
                for board, tiles in steps.SUGGESTED.items()
            },
            "done_seconds": steps.DONE_SECONDS,
            "read_letters": steps.READ_LETTERS,
        },
    )


if __name__ == "__main__":
    main()
