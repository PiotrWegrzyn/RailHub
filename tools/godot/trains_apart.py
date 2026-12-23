"""Rolls the trains of the same save in the Python game and in the core, a few frames at a time, and
says where they first part: without months turning, and without the buildings around stations taking
anything at once.

    uv run python tools/godot/trains_apart.py SAVE.save [--looks 100] [--every 3] [--frames 300]"""

import argparse
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE.parents[1] / "src"), str(HERE)]

from compare import RAILCORE, parted, run  # noqa: E402
from notes.trains import note  # noqa: E402
from plain import plain  # noqa: E402
from start import opened  # noqa: E402

SHOWN = 25


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("save", type=Path)
    args.add_argument("--looks", type=int, default=100)
    args.add_argument("--every", type=int, default=3)
    args.add_argument("--frames", type=int, default=300)
    asked = args.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        start = Path(folder) / "start.json"
        run(sys.executable, HERE / "start.py", asked.save, start)
        look = ["--rolls", str(asked.every), "--ask", "note_trains"]
        core = subprocess.Popen(
            [RAILCORE, start, "--frames", str(asked.frames), *look * asked.looks],
            stdout=subprocess.PIPE,
            text=True,
        )
        saved = opened(asked.save)
        railway = saved.game.railway
        towns = {station: railway.town_of(station) for station in railway.stations()}
        railway.town_of = towns.__getitem__
        railway.station_trade = None
        spent = 0.0
        assert core.stdout is not None
        for number in range(1, asked.looks + 1):
            began = time.perf_counter()
            for _ in range(asked.every):
                railway.run(1 / asked.frames)
            spent += time.perf_counter() - began
            ours = json.loads(json.dumps(plain(note(saved))))
            found = list(parted(ours, json.loads(core.stdout.readline())))
            if found:
                print(f"after {number * asked.every} frames they part in {len(found)} places")
                for at, one, other in found[:SHOWN]:
                    print(f"    {at}: {one} in Python, {other} in the core")
                core.kill()
                sys.exit(1)
    count = len(railway.trains)
    print(f"{count} trains the same for {asked.looks * asked.every} frames; Python took {spent:.1f} s")


if __name__ == "__main__":
    main()
