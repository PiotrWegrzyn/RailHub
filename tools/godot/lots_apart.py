"""Buys the same lots one after another in the Python game and in the core, plays each game on and says where they
part. The land bought grows in both by the same luck.

    uv run python tools/godot/lots_apart.py SAVE.save -- 1,1 2,0 [--months 6] [--between 2] [--frames 20]
    uv run python tools/godot/lots_apart.py --new poland --year 1900 --seed 7 -- 1,1

--between plays so many months before each lot after the first. Before every purchase the lots for sale are compared
too."""

import argparse
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(Path(__file__).parent)]

from compare import RAILCORE, run, tell_apart
from mended import mend, mend_buying, renew
from plain import plain
from play import month, notes
from start import opened, start_of

from railroads.land import buy_lot_steps, offered_lots
from railroads.newgame import make_game
from railroads.saves import SavedGame
from railroads.settings import MapChoice, Settings
from railroads.sim.steps import finish

PLENTY = 1e12
# A game goes on from its own save on the bigger map, which keeps last month's trade in numbers half as long.
SAVED = 2e-6


def begun(asked: argparse.Namespace) -> SavedGame:
    if not asked.new:
        return opened(Path(asked.first[0]))
    choices = {choice.start_map.key: choice for choice in MapChoice if choice.start_map}
    settings = Settings(
        map=choices.get(asked.new, MapChoice.WORLD), seed=asked.seed, start_year=asked.year
    )
    return make_game(settings, report=lambda text: None)


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("first", nargs="*")
    args.add_argument("--new")
    args.add_argument("--year", type=int, default=1850)
    args.add_argument("--seed", type=int, default=7)
    args.add_argument("--months", type=int, default=6)
    args.add_argument("--between", type=int, default=0)
    args.add_argument("--frames", type=int, default=20)
    at = sys.argv.index("--")
    asked = args.parse_args([one for one in sys.argv[1:at]])
    lots = [tuple(int(part) for part in one.split(",")) for one in sys.argv[at + 1 :]]
    mend()
    mend_buying()
    saved = begun(asked)
    renew(saved.game.growth)
    for turned in saved.waiting:
        month(saved, turned)
    saved.waiting = ()
    saved.game.growth.towns.sending[:] = saved.game.growth.sending()
    saved.game.finances.cash += PLENTY
    writers = notes()
    names = list(writers)
    questions = [part for name in names for part in ("--ask", f"note_{name}")]
    begin = json.dumps(plain(start_of(saved)))
    orders: list[str] = ["--frames", str(asked.frames)]
    seen: list[tuple[str, object]] = []

    def look(when: str) -> None:
        noted = {name: note(saved) for name, note in writers.items()}
        seen.append((when, json.loads(json.dumps(plain(noted)))))
        orders.extend(questions)

    def play(months: int) -> None:
        saved.clock.seconds = 0.0
        for _ in range(months):
            for _ in range(asked.frames):
                saved.game.time_passed(1 / asked.frames)
            saved.clock.months += 1
            month(saved, saved.clock.months)
            orders.extend(["--months", "1"])
            look(saved.clock.date)

    for number, lot in enumerate(lots):
        if number:
            play(asked.between)
        seen.append((f"For sale before {lot}", sorted(offered_lots(saved))))
        saved = finish(buy_lot_steps(saved, lot, report=lambda text: None))
        orders += ["--ask", "land_offers", "--act", "buy_land", json.dumps({"lot": lot})]
        look(f"{lot} bought, {saved.clock.date}")
    play(asked.months)

    with tempfile.TemporaryDirectory() as folder:
        start = Path(folder) / "start.json"
        start.write_text(begin)
        told = iter([json.loads(line) for line in run(RAILCORE, start, *orders).splitlines()])
    for when, ours in seen:
        if isinstance(ours, list):
            offered = sorted(tuple(one["lot"]) for one in next(told)["lots"] if one["offered"])
            answer = next(told)
            if offered != ours or not answer["ok"]:
                sys.exit(f"{when}: {ours} in Python, {offered} in the core. {answer['message']}")
        elif tell_apart(when, ours, [next(told) for _ in names], names, SAVED):
            sys.exit(1)
    standing = sum(saved.game.growth._built.values())
    print(f"{lots} the same, and for {asked.months} months after: {standing} buildings")


if __name__ == "__main__":
    main()
