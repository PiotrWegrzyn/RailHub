"""Says where the chances of buildings coming up part between the Python game and the core, cell by cell, for every
line of buildings in one game as it opens: how the land weighs, the chance of a turn, the chance of a first building
coming up, and the turn's again with what the line needs around it and what the player owns there.

    uv run python tools/godot/odds_apart.py SAVE.save [--only bakery house]
    uv run python tools/godot/odds_apart.py --new poland --year 1850 --seed 7

The core answers `note_odds` for each line, by its first kind, with `land`, `chance`, `coming_up` and `turn`, a number
for every cell of the map, row by row. Numbers are the same to one part in a thousand million of themselves."""

import argparse
import json
import subprocess
import sys
import tempfile
import time
from collections.abc import Iterator
from pathlib import Path

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE.parents[1] / "src"), str(HERE)]

import numpy as np
import numpy.typing as npt
from compare import CLOSE, RAILCORE
from mended import mend, renew
from start import opened, start_of, written

from railroads.newgame import make_game
from railroads.saves import SavedGame
from railroads.settings import MapChoice, Settings
from railroads.sim.growth import Growth

SHOWN = 5


def odds(growth: Growth) -> Iterator[tuple[str, dict[str, npt.NDArray[np.float64]]]]:
    """Every line by its first kind, with its chances in all cells."""
    everywhere = np.arange(growth.grid.rows * growth.grid.cols)
    for place in growth._places:
        yield (
            place.ladder.kinds[0].value,
            {
                "land": place.land,
                "chance": place.chances,
                "coming_up": growth._coming_up(place, everywhere),
                "turn": growth.chances(place.ladder).ravel(),
            },
        )


def told(start: Path, lines: list[str]) -> Iterator[dict[str, list[float]]]:
    """What the core answers for each of these lines, one after another."""
    calls = start.with_suffix(".calls")
    calls.write_text(
        "".join(json.dumps(["ask", "note_odds", {"line": one}]) + "\n" for one in lines)
    )
    with subprocess.Popen(
        [RAILCORE, start, "--each", calls], stdout=subprocess.PIPE, text=True
    ) as core:
        assert core.stdout is not None
        for line in core.stdout:
            yield json.loads(line)


def game() -> tuple[SavedGame, list[str]]:
    args = argparse.ArgumentParser()
    args.add_argument("save", nargs="?", type=Path)
    args.add_argument("--new", choices=[one.name.lower() for one in MapChoice])
    args.add_argument("--year", type=int, default=1850)
    args.add_argument("--seed", type=int, default=7)
    args.add_argument("--only", nargs="*", default=[])
    asked = args.parse_args()
    if asked.save is not None:
        return opened(asked.save), asked.only
    if asked.new is None:
        args.error("a save, or --new and a map")
    choice = MapChoice[asked.new.upper()]
    settings = Settings(map=choice, seed=asked.seed, start_year=asked.year)
    return make_game(settings, report=lambda text: None), asked.only


def main() -> None:
    saved, only = game()
    growth = saved.game.growth
    renew(growth)
    mend()
    began, wrong, cells = time.time(), 0, growth.grid.rows * growth.grid.cols
    ours = [(line, found) for line, found in odds(growth) if not only or line in only]
    with tempfile.TemporaryDirectory() as folder:
        start = Path(folder) / "start.json"
        written(start, start_of(saved))
        answers = told(start, [line for line, _ in ours])
        for (line, found), theirs in zip(ours, answers, strict=True):
            for name, here in found.items():
                there = np.array(theirs.get(name, []), dtype=np.float64)
                if there.size != cells:
                    raise SystemExit(f"{line}: {there.size} numbers of {name} for {cells} cells")
                most = np.maximum(np.abs(here), np.abs(there))
                apart = np.flatnonzero(np.abs(here - there) > CLOSE * most)
                wrong += apart.size
                if not apart.size:
                    continue
                print(f"{line}: {name} parts in {apart.size} cells")
                for flat in apart[:SHOWN].tolist():
                    row, col = divmod(flat, growth.grid.cols)
                    print(
                        f"    {row}|{col}: {here[flat]:.17g} in Python, {there[flat]:.17g} in the core"
                    )
    if wrong:
        sys.exit(1)
    print(f"{len(ours)} lines the same in {cells} cells, {time.time() - began:.0f} s")


if __name__ == "__main__":
    main()
