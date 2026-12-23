"""Plays the core's own game twice from one start with the same random orders to build, clear and run
trains: once without a break, once saving and opening it again after every order and every so many frames.
Says where the two first part, in any note of tools/godot/notes, or whether one of them breaks down.

    uv run python tools/godot/saves_apart.py START.json [--steps 60] [--seed 1] [--rolls 40] [--months 10]

START is a start (godot/data/starts) or what the game saved. Every --months steps a month turns."""

import argparse
import json
import random
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE.parents[1] / "src"), str(HERE)]

from compare import RAILCORE, parted

# The core's own, too: where signals stand, which it works out again only near what changed.
NOTES = [*sorted(f"note_{path.stem}" for path in (HERE / "notes").glob("*.py")), "note_signals"]
# What buildings got and made last month is only shown, and saved in half as many digits.
ROUNDED = {"note_works": 1e-4, "note_ports": 1e-4}
FRAMES = 300
SHOWN = 12

type Call = list[Any]


def railcore(start: Path, *args: object) -> list[Any]:
    done = subprocess.run(
        [RAILCORE, start, "--frames", str(FRAMES), *map(str, args)],
        capture_output=True,
        text=True,
        check=False,
    )
    if done.returncode < 0:
        raise BrokenPipeError(f"broke down on {start.name}: signal {-done.returncode}")
    return [json.loads(line) for line in done.stdout.splitlines()]


class Orders:
    """Picks what to do next from what the core tells of the game as it stands."""

    def __init__(self, seed: int) -> None:
        self.rng = random.Random(seed)

    def next(self, start: Path) -> Call:
        rng = self.rng
        stations, listed, schedules, sale = railcore(
            start, "--ask", "stations", "--ask", "trains", "--ask", "schedules", "--ask", "engines"
        )
        trains = listed["trains"]
        cells = [one["cell"] for one in stations]
        served = [cell for train in trains for cell in train["calls_cells"]] or cells

        def near(cell: list[int], most: int) -> list[int]:
            return [cell[0] + rng.randint(-most, most), cell[1] + rng.randint(-most, most)]

        def schedule() -> str:
            return rng.choice(schedules)["id"]

        orders: dict[str, Any] = {
            "bulldoze": lambda: {
                "cell": rng.choice([rng.choice(served), near(rng.choice(served), 3)])
            },
            "move_station": lambda: {
                "station": rng.choice(served),
                "cell": near(rng.choice(served), 4),
                "ends": None,
            },
            "build_station": lambda: {"cell": near(rng.choice(served), 4), "ends": None},
            "upgrade_station": lambda: {"station": rng.choice(served)},
            "add_facility": lambda: {
                "station": (by := rng.choice(served)),
                "cell": near(by, 2),
                "facility": "engine shed",
                "ends": None,
            },
            "lay_track": lambda: {
                "from": (end := rng.choice(served)),
                "to": near(end, 7),
                "electric": rng.random() < 0.2,
                "width": rng.choice(["single", "double", "quadruple"]),
                "maglev": False,
                "bridge": None,
            },
            "sell_trains": lambda: {"trains": [rng.choice(trains)["id"]]},
            "buy_train": lambda: {"engine": rng.choice(sale["on_sale"]), "schedule": schedule()},
            "swap_engine": lambda: {
                "trains": [rng.choice(trains)["id"]],
                "engine": rng.choice(sale["on_sale"]),
            },
            "join_schedule": lambda: {"train": rng.choice(trains)["id"], "schedule": schedule()},
            "add_stop": lambda: {"schedule": schedule(), "cell": rng.choice(cells)},
            "remove_stop": lambda: {"schedule": schedule(), "stop": rng.randint(0, 2)},
            "clear_cars": lambda: {"schedule": schedule(), "stop": rng.randint(0, 1)},
            "wait_for_all": lambda: {
                "schedule": schedule(),
                "stop": rng.randint(0, 1),
                "on": rng.random() < 0.5,
            },
            "go_first": lambda: {"train": rng.choice(trains)["id"]},
        }
        name = rng.choices(list(orders), [4, 4, 1, 1, 6, 3, 1, 1, 1, 1, 1, 1, 1, 1, 1])[0]
        return ["act", name, orders[name]()]


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("start", type=Path)
    args.add_argument("--steps", type=int, default=60)
    args.add_argument("--seed", type=int, default=1)
    args.add_argument("--rolls", type=int, default=40)
    args.add_argument("--months", type=int, default=10)
    asked = args.parse_args()
    asks = [["ask", name, {}] for name in NOTES]
    with tempfile.TemporaryDirectory() as folder:
        first, now, calls = (
            Path(folder) / "0.json",
            Path(folder) / "now.json",
            Path(folder) / "calls",
        )
        begun = json.loads(asked.start.read_text())
        begun["money"]["cash"] = 1e9
        begun["waiting"] = []
        # High enough for engine sheds.
        for one in begun["building"]["stations"]:
            one["level"] = max(one["level"], 3)
        first.write_text(json.dumps(begun))
        now.write_text(first.read_text())
        orders, whole, notes, done = Orders(asked.seed), [], [], []
        for step in range(asked.steps):
            order = orders.next(now)
            rolls = orders.rng.randint(0, asked.rolls)
            after = Path(folder) / f"{step}.calls"
            lines = [order, ["roll", rolls]]
            after.write_text("".join(json.dumps(line) + "\n" for line in lines))
            month = ["--months", "1"] if step % asked.months == asked.months - 1 else []
            calls.write_text("".join(json.dumps(line) + "\n" for line in asks))
            told = railcore(now, "--each", after, *month, "--each", calls, "--save", now)
            done.append((order, told[0]["ok"], rolls, bool(month)))
            notes.append(told[1:])
            whole += ["--each", after, *month, "--each", calls]
        told = railcore(first, *whole)
    for step in range(asked.steps):
        here = told[step * (1 + len(NOTES)) + 1 : (step + 1) * (1 + len(NOTES))]
        found = [
            one
            for name, a, b in zip(NOTES, here, notes[step], strict=True)
            for one in parted(a, b, name, close=ROUNDED.get(name, 0.0))
        ]
        if found:
            print(f"after step {step + 1} they part in {len(found)} places")
            for at, one, other in found[:SHOWN]:
                print(f"    {at}: {str(one)[:110]} without a break, {str(other)[:110]} from saves")
            for number, one in enumerate(done[max(0, step - 5) : step + 1], max(0, step - 5) + 1):
                print("   ", number, *one)
            sys.exit(1)
    ok = sum(one[1] for one in done)
    print(f"{asked.steps} orders ({ok} done), as many saves: the same")


if __name__ == "__main__":
    main()
