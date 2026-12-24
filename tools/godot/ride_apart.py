"""Stands every part of every train on the rails in the Python game (railroads.ui.pixel.lanes) and in
the core, from the same save after the same frames, and says how far apart the two are, how many
trains stand in one another in each and how many couplings are bent sharply.

    uv run python tools/godot/ride_apart.py SAVE.save [--looks 20] [--every 25] [--frames 300]

Track bends a little otherwise in the two, so parts within METRES of each other are the same. Where a
train turns back on its way the core lets no car stand across the tracks, so there they part."""

import argparse
import itertools
import json
import math
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE.parents[1] / "src"), str(HERE)]

from compare import RAILCORE, run
from mended import mend
from start import opened
from true_lengths import mend_drawn

from railroads.sim import trains as sim_trains
from railroads.sim.railway import Railway
from railroads.sim.signals import blocks_of
from railroads.ui.pixel.lanes import Lanes, stand
from railroads.ui.pixel.projection import PixelProjection
from railroads.ui.pixel.track_art import TrackArt
from railroads.ui.pixel.train_layer import TrainLayer, _halves

CELL_METRES = 73.0
METRES = 5.0
WIDE = 2.6
BENT = 50.0
SHOWN = 12

# Where a part stands ahead of its middle and behind it, whether it is out of its stop, half its length.
Part = tuple[float, float, float, float, bool, float]


class Python:
    """Where the Python game stands the parts of its trains."""

    def __init__(self, railway: Railway) -> None:
        self.railway = railway
        built = railway.constructions
        projection = PixelProjection.of(built.tile_map.grid, 0.0, 1.0)
        track = TrackArt(built.tile_map, built, projection)
        self.lanes = {False: Lanes(track), True: Lanes(track.guideways())}

    def parts(self) -> dict[str, list[Part]]:
        found: dict[str, list[Part]] = {}
        for train in self.railway.trains:
            if self.railway.position(train) is None or train.shed == sim_trains.IN_SHED:
                continue
            guided = sim_trains.ENGINES[train.engine].maglev
            lanes = self.lanes[guided]
            held = lanes.of(train, blocks_of(self.railway.constructions, guided).lane_cells)
            middles = [middle for _, middle in TrainLayer._parts(train)]
            halves = _halves(middles)
            stood = stand([lanes.line(train, held)], [train.along], [middles], [halves])
            found[train.name] = [
                (
                    *(float(at) * CELL_METRES for at in (*ahead[:2], *behind[:2])),
                    bool(out),
                    half * CELL_METRES,
                )
                for ahead, behind, out, half in zip(
                    stood.ahead.T, stood.behind.T, stood.out, halves, strict=True
                )
            ]
        return found


def meeting(parts: dict[str, list[Part]]) -> set[tuple[str, str]]:
    """The pairs of trains with parts standing in one another."""
    near: dict[tuple[int, int], list[tuple[str, Part]]] = defaultdict(list)
    for name, each in parts.items():
        for part in each:
            if part[4]:
                x, y = (part[0] + part[2]) / 2, (part[1] + part[3]) / 2
                near[int(x // 40), int(y // 40)].append((name, part))
    found = set()
    for (col, row), here in near.items():
        around = [
            one
            for i, j in itertools.product((-1, 0, 1), repeat=2)
            for one in near.get((col + i, row + j), ())
        ]
        for (name, part), (other, beside) in itertools.product(here, around):
            if name < other and crossing(part, beside):
                found.add((name, other))
    return found


def bent(parts: dict[str, list[Part]]) -> int:
    """How many couplings between parts that both show are bent more than BENT degrees, but for
    those of trains turning back."""
    found = 0
    for each in parts.values():
        for one, other in itertools.pairwise(each):
            if one[4] and other[4]:
                ways = [math.atan2(part[1] - part[3], part[0] - part[2]) for part in (one, other)]
                turn = abs(math.degrees(math.remainder(ways[0] - ways[1], math.tau)))
                found += BENT < turn < 180 - BENT
    return found


def crossing(one: Part, other: Part) -> bool:
    """Whether some of the middle line of one part lies inside the other."""
    ax, ay, bx, by, _, half = one
    cx, cy, dx, dy, _, room = other
    far = math.hypot(ax - bx, ay - by) or 1.0
    ux, uy = (ax - bx) / far, (ay - by) / far
    long = math.hypot(cx - dx, cy - dy) or 1.0
    vx, vy = (cx - dx) / long, (cy - dy) / long
    mx, my = (ax + bx - cx - dx) / 2, (ay + by - cy - dy) / 2
    for share in (-0.9, -0.45, 0.0, 0.45, 0.9):
        x, y = mx + ux * half * share, my + uy * half * share
        if abs(x * vx + y * vy) < room and abs(x * vy - y * vx) < WIDE:
            return True
    return False


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("save", type=Path)
    args.add_argument("--looks", type=int, default=20)
    args.add_argument("--every", type=int, default=25)
    args.add_argument("--frames", type=int, default=300)
    asked = args.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        start = Path(folder) / "start.json"
        run(sys.executable, HERE / "start.py", asked.save, start)
        look = ["--rolls", str(asked.every), "--ask", "note_riding"]
        core = subprocess.Popen(
            [RAILCORE, start, "--frames", str(asked.frames), *look * asked.looks],
            stdout=subprocess.PIPE,
            text=True,
        )
        saved = opened(asked.save)
        mend()
        mend_drawn()
        railway = saved.game.railway
        towns = {station: railway.town_of(station) for station in railway.stations()}
        railway.town_of = towns.__getitem__
        python = Python(railway)
        gaps: Counter[int] = Counter()
        far: list[tuple[float, int, str, int, Part, list[float]]] = []
        hidden = 0
        bends = [0, 0]
        ours_met: Counter[tuple[str, str]] = Counter()
        theirs_met: Counter[tuple[str, str]] = Counter()
        assert core.stdout is not None
        for number in range(1, asked.looks + 1):
            for _ in range(asked.every):
                railway.run(1 / asked.frames)
            ours, theirs = python.parts(), json.loads(core.stdout.readline())
            assert ours.keys() == theirs.keys(), ours.keys() ^ theirs.keys()
            stood = {}
            for name, parts in ours.items():
                assert len(parts) == len(theirs[name]), name
                stood[name] = [
                    (*other, part[5]) for part, other in zip(parts, theirs[name], strict=True)
                ]
                for index, (part, other) in enumerate(zip(parts, theirs[name], strict=True)):
                    if part[4] != other[4]:
                        hidden += 1
                    if not part[4] or not other[4]:
                        continue
                    gap = max(math.dist(part[:2], other[:2]), math.dist(part[2:4], other[2:4]))
                    gaps[int(gap)] += 1
                    if gap > METRES:
                        far.append((gap, number, name, index, part, other))
            ours_met.update(meeting(ours))
            theirs_met.update(meeting(stood))
            bends = [bends[0] + bent(ours), bends[1] + bent(stood)]
    print("parts by how many metres apart:", dict(sorted(gaps.items())))
    print(f"{hidden} parts in their stop in one game and out of it in the other")
    print(
        f"trains standing in one another: {ours_met.total()} in Python, {theirs_met.total()} in the core"
    )
    print(f"couplings bent: {bends[0]} in Python, {bends[1]} in the core")
    for pair in sorted(theirs_met.keys() ^ ours_met.keys())[:SHOWN]:
        print(f"    {pair}: {ours_met[pair]} looks in Python, {theirs_met[pair]} in the core")
    for gap, number, name, index, part, other in sorted(far, reverse=True)[:SHOWN]:
        ours_at, theirs_at = ([round(at) for at in each[:4]] for each in (part, other))
        print(
            f"    {gap:.1f} m: {name}, part {index}, look {number}: {ours_at}, {theirs_at} in the core"
        )


if __name__ == "__main__":
    main()
