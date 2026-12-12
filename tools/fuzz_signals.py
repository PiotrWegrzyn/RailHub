"""Looks for gridlocks in the block signalling (railroads.sim.signals): builds random small maps
of 3 to 6 stations joined by single, double and quadruple track, some of it through a cell
between them, runs trains round random stops among them and reports every map where trains stood
still waiting on each other in a ring to the end.

The plain maps are those of the 0.5.200 playtest: 3 to 10 trains of 1850 with one coach each.
With --harsh a map is of a random year from 1850 to 1990, with 3 to 14 trains of its engines but
electric and maglev ones, as many coaches as each pulls, and now and then Go first pressed on a
train waiting at a signal.

For each seed it prints a line of JSON: the arrivals at stops over the run, the trains in a ring
that stood still for the last STUCK months, those that stood still as long only waiting their turn,
and how many times a train gave way to break a ring. A summary follows.

    uv run python tools/fuzz_signals.py 0 1500
    uv run python tools/fuzz_signals.py 0 2000 --harsh --months 12
"""

import argparse
import json
import multiprocessing
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tests"))

from builders import flat_map
from railroads.sim.constructions import Constructions, TrackWidth
from railroads.sim.game import Game
from railroads.sim.goods import Good
from railroads.sim.grids import HexGrid
from railroads.sim.railway import Railway
from railroads.sim.signals import Signals
from railroads.sim.trains import ENGINES, Stop

# How long a train must stand still at the end, in months, to count as stuck.
STUCK = 3
YEARS = (1850, 1885, 1915, 1950, 1990)
STEPS = 240
WAITING = ("Waiting at a signal", "Following", "Gave way")


# The trains that gave way to break a ring on the map being run.
GAVE: list[str] = []
_untie = Signals.untie


def _counted(signals: Signals) -> list:
    trains = _untie(signals)
    GAVE.extend(train.name for train in trains)
    return trains


Signals.untie = _counted  # type: ignore[method-assign]
Railway.quadruple_open = property(lambda _: True)  # type: ignore[method-assign]


def build(seed: int, harsh: bool) -> tuple[Game, random.Random]:
    rnd = random.Random(seed * 7919 + 1 if harsh else seed)
    game = Game(Constructions(flat_map(grid=HexGrid(rows=14, cols=18, km_per_cell=2.0))))
    game.finances.cash = 1e12
    railway = game.railway
    if harsh:
        railway.year = rnd.choice(YEARS)
    stations: list[tuple[int, int]] = []
    while len(stations) < rnd.randint(3, 6):
        cell = (rnd.randrange(1, 13), rnd.randrange(1, 17))
        far = all(abs(cell[0] - s[0]) + abs(cell[1] - s[1]) > 3 for s in stations)
        if far and game.build_station(cell).ok:
            stations.append(cell)
    widths = [TrackWidth.SINGLE, TrackWidth.DOUBLE, TrackWidth.QUADRUPLE]
    for _ in range(rnd.randint(len(stations), len(stations) + (4 if harsh else 3))):
        a, b = rnd.sample(stations, 2)
        width = rnd.choice(widths)
        if rnd.random() < 0.4:
            between = (rnd.randrange(1, 13), rnd.randrange(1, 17))
            game.lay_track(a, between, width)
            game.lay_track(between, b, rnd.choice(widths))
        else:
            game.lay_track(a, b, width)
    engines = ["planet", "novelty"]
    if harsh:
        engines = [
            name
            for name in railway.engines()
            if not (ENGINES[name].electric or ENGINES[name].maglev)
        ]
    for _ in range(rnd.randint(3, 14 if harsh else 10)):
        stops = rnd.sample(stations, rnd.randint(2, min(4, len(stations))))
        engine = rnd.choice(engines)
        train = railway.buy(engine)
        assert train is not None
        cars = rnd.randint(1, ENGINES[engine].cars) if harsh else 1
        for cell in stops:
            stop = Stop(cell)
            train.stops.append(stop)
            for _ in range(cars):
                railway.add_car(train, stop, Good.PASSENGERS)
    return game, rnd


def run(task: tuple[int, int, bool]) -> dict[str, object]:
    seed, months, harsh = task
    GAVE.clear()
    game, rnd = build(seed, harsh)
    railway = game.railway
    last: dict[str, tuple] = {}
    still: dict[str, int] = {}
    for _ in range(months):
        for step in range(STEPS):
            railway.run(1 / STEPS)
            if harsh and step % 60 == 0 and rnd.random() < 0.1:
                waiting = [t for t in railway.trains if t.status.startswith(WAITING[0])]
                if waiting:
                    rnd.choice(waiting).first = True
        for train in railway.trains:
            state = (train.arrivals, round(train.along, 4), len(train.path))
            waits = bool(train.path) and train.status.startswith(WAITING)
            still[train.name] = (
                still.get(train.name, 0) + 1 if waits and last.get(train.name) == state else 0
            )
            last[train.name] = state
    named = {train.name: train for train in railway.trains}
    stuck = {name for name, months in still.items() if months >= STUCK}
    locked = set()
    for name in stuck:
        seen = [name]
        other = named[name].giving_way
        while other in stuck and other not in seen:
            seen.append(other)
            other = named[other].giving_way
        if other in seen:
            locked.add(name)
    return {
        "seed": seed,
        "arrivals": sum(train.arrivals for train in railway.trains),
        "locked": sorted(locked),
        "waiting": sorted(stuck - locked),
        "gave_way": len(GAVE),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("first", type=int)
    parser.add_argument("count", type=int)
    parser.add_argument("--months", type=int, default=8)
    parser.add_argument("--harsh", action="store_true")
    parser.add_argument("--jobs", type=int, default=max(1, (multiprocessing.cpu_count() or 2) - 1))
    args = parser.parse_args()
    tasks = [(seed, args.months, args.harsh) for seed in range(args.first, args.first + args.count)]
    results = []
    with multiprocessing.Pool(args.jobs) as pool:
        for result in pool.imap(run, tasks):
            print(json.dumps(result), flush=True)
            results.append(result)
    locked = [r["seed"] for r in results if r.get("locked")]
    arrivals = sum(int(r.get("arrivals", 0)) for r in results)
    gave = sum(int(r.get("gave_way", 0)) for r in results)
    print(f"{len(results)} maps, {arrivals} arrivals, rings broken {gave} times")
    print(f"locked: {locked or 'none'}")


if __name__ == "__main__":
    main()
