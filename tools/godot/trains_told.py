"""Does the same things at random to the trains and schedules of a save in the Python game and in the
core, lets the trains run a while after each, and says where they first part: without months turning,
and without the buildings around stations taking anything at once.

    uv run python tools/godot/trains_told.py SAVE.save [--acts 200] [--seed 1] [--rolls 20] [--cash 5e6]"""

import argparse
import json
import random
import subprocess
import sys
import tempfile
from collections import Counter
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE.parents[1] / "src"), str(HERE)]

from compare import RAILCORE, parted, run  # noqa: E402
from notes import schedules as noted_schedules  # noqa: E402
from notes import trains as noted_trains  # noqa: E402
from plain import plain  # noqa: E402
from start import opened  # noqa: E402

from railroads.sim.goods import Good, Mix, without_good  # noqa: E402
from railroads.sim.schedules import MOST_CARS  # noqa: E402
from railroads.sim.trains import Stop, Train  # noqa: E402

SHOWN = 25
FRAMES = 300

type Act = tuple[str, dict[str, Any], Callable[[], object]]


class Player:
    """Picks what to do next and how the Python game does it, as its windows do."""

    def __init__(self, railway: Any, seed: int) -> None:
        self.railway, self.every = railway, railway.schedules
        self.dice = random.Random(seed)
        self.stations = sorted(railway.stations())

    def acts(self) -> Iterator[Act]:
        makers = [
            self.new, self.buy, self.buy, self.sell, self.join, self.refuelling, self.add_stop,
            self.add_stop, self.remove_stop, self.move_stop, self.refuel_only, self.add_car,
            self.add_car, self.copy_car, self.remove_car, self.move_car, self.clear, self.take_too,
            self.take_off, self.wait, self.wait_all, self.first, self.swap, self.swap_all, self.hold,
        ]  # fmt: skip
        while True:
            found = self.dice.choice(makers)()
            if found is not None:
                yield found

    def settled(self, schedule: Any, change: Callable[[], object]) -> Callable[[], object]:
        def do() -> None:
            change()
            self.every.settle(schedule)

        return do

    def schedule(self) -> Any:
        return self.dice.choice(self.every.all)

    def stop(self, cars: int = 0) -> tuple[Any, int, Stop] | None:
        found = [
            (one, k, stop)
            for one in self.every.all
            for k, stop in enumerate(one.stops)
            if len(stop.cars) >= cars
        ]
        return self.dice.choice(found) if found else None

    def view(self, schedule: Any) -> Train:
        return Train("", engine=self.every.biggest_engine(schedule), stops=schedule.stops)

    def by_hand(self, schedule: Any, *stops: Stop) -> None:
        if any(stop.auto for stop in stops):
            self.every.set_manual(schedule, True)

    def new(self) -> Act:
        return "new_schedule", {}, self.every.new

    def buy(self) -> Act:
        engine, schedule = self.dice.choice(self.railway.engines()), self.schedule()
        args = {"engine": engine, "schedule": schedule.name}
        return "buy_train", args, lambda: self.railway.buy(engine, schedule)

    def sell(self) -> Act:
        train = self.dice.choice(self.railway.trains)
        return "sell_trains", {"trains": [train.name]}, lambda: self.railway.sell(train)

    def join(self) -> Act:
        train, schedule = self.dice.choice(self.railway.trains), self.schedule()
        args = {"train": train.name, "schedule": schedule.name}
        return "join_schedule", args, lambda: self.every.join(train, schedule)

    def refuelling(self) -> Act:
        schedule = self.schedule()
        manual = not schedule.manual
        args = {"schedule": schedule.name, "by_hand": manual}
        return "set_refuelling", args, lambda: self.every.set_manual(schedule, manual)

    def hold(self) -> Act:
        name = self.dice.choice(["", self.schedule().name])
        return "hold_schedule", {"schedule": name}, lambda: setattr(self.every, "held", name)

    def add_stop(self) -> Act | None:
        schedule, cell = self.schedule(), self.dice.choice(self.stations)
        if schedule.stops and schedule.stops[-1].cell == cell:
            return None
        args = {"schedule": schedule.name, "cell": [int(part) for part in cell]}
        return "add_stop", args, self.settled(schedule, lambda: schedule.stops.append(Stop(cell)))

    def remove_stop(self) -> Act | None:
        if (found := self.stop()) is None:
            return None
        schedule, at, stop = found

        def change() -> None:
            self.by_hand(schedule, stop)
            schedule.stops.pop(at)

        return "remove_stop", self.args(found), self.settled(schedule, change)

    def move_stop(self) -> Act | None:
        if (found := self.stop()) is None or found[1] == 0:
            return None
        schedule, at, stop = found

        def change() -> None:
            self.by_hand(schedule, stop, schedule.stops[at - 1])
            stops = schedule.stops
            stops[at - 1], stops[at] = stops[at], stops[at - 1]

        args = {"schedule": schedule.name, "from": at, "to": at - 1}
        return "move_stop", args, self.settled(schedule, change)

    def refuel_only(self) -> Act | None:
        if (found := self.stop()) is None:
            return None
        schedule, _, stop = found
        on = not stop.refuel_only

        def change() -> None:
            self.by_hand(schedule, stop)
            stop.refuel_only = on

        return "set_refuel_only", self.args(found) | {"on": on}, self.settled(schedule, change)

    @staticmethod
    def args(found: tuple[Any, int, Stop]) -> dict[str, Any]:
        return {"schedule": found[0].name, "stop": found[1]}

    def add_car(self) -> Act | None:
        if (found := self.stop()) is None:
            return None
        schedule, _, stop = found
        good, generation = self.dice.choice(list(Good)), self.dice.choice([0, 0, 1, 2])
        view = self.view(schedule)
        return (
            "add_car",
            self.args(found) | {"good": good.value, "generation": generation},
            self.settled(schedule, lambda: self.every.add_car(view, stop, good, generation)),
        )

    def car(self) -> tuple[tuple[Any, int, Stop], int] | None:
        found = self.stop(cars=1)
        return None if found is None else (found, self.dice.randrange(len(found[2].cars)))

    def copy_car(self) -> Act | None:
        if (picked := self.car()) is None:
            return None
        found, at = picked
        change = self.settled(found[0], lambda: found[2].copy_car(at, MOST_CARS))
        return "copy_car", self.args(found) | {"car": at}, change

    def remove_car(self) -> Act | None:
        if (picked := self.car()) is None:
            return None
        found, at = picked
        change = self.settled(found[0], lambda: found[2].remove_car(at))
        return "remove_car", self.args(found) | {"car": at}, change

    def move_car(self) -> Act | None:
        if (picked := self.car()) is None:
            return None
        found, at = picked
        to = self.dice.randrange(len(found[2].cars))
        change = self.settled(found[0], lambda: found[2].move_car(at, to))
        return "move_car", self.args(found) | {"from": at, "to": to}, change

    def clear(self) -> Act | None:
        if self.dice.random() < 0.7 or (found := self.stop()) is None:
            return None
        return "clear_cars", self.args(found), self.settled(found[0], found[2].clear_cars)

    def take_too(self) -> Act | None:
        if (picked := self.car()) is None:
            return None
        found, at = picked
        good, view = self.dice.choice(list(Good)), self.view(found[0])
        change = self.settled(
            found[0], lambda: self.railway.take_too(view, found[2], at, good, weighed=False)
        )
        return "take_too", self.args(found) | {"car": at, "good": good.value}, change

    def take_off(self) -> Act | None:
        if (picked := self.car()) is None or not isinstance(picked[0][2].cars[picked[1]], Mix):
            return None
        found, at = picked
        cars = found[2].cars
        good = self.dice.choice(cars[at].goods)

        def change() -> None:
            cars[at] = without_good(cars[at], good)

        args = self.args(found) | {"car": at, "good": good.value}
        return "take_off", args, self.settled(found[0], change)

    def wait(self) -> Act | None:
        if (picked := self.car()) is None:
            return None
        found, at = picked
        on = not found[2].waits_for(at)
        change = self.settled(found[0], lambda: found[2].set_wait(at, on))
        return "wait_for_car", self.args(found) | {"car": at, "on": on}, change

    def wait_all(self) -> Act | None:
        if (found := self.stop(cars=1)) is None:
            return None
        on = self.dice.random() < 0.5
        change = self.settled(found[0], lambda: setattr(found[2], "wait_for_load", on))
        return "wait_for_all", self.args(found) | {"on": on}, change

    def first(self) -> Act | None:
        train = self.dice.choice(self.railway.trains)
        if not train.path:
            return None
        return "go_first", {"train": train.name}, lambda: setattr(train, "first", True)

    def swap(self) -> Act | None:
        train = self.dice.choice(self.railway.trains)
        if not (open_to := self.railway.engine_upgrades(train)):
            return None
        engine = self.dice.choice(open_to)
        args = {"trains": [train.name], "engine": engine}
        return "swap_engine", args, lambda: self.railway.swap_engine(train, engine)

    def swap_all(self) -> Act | None:
        if self.dice.random() < 0.9:
            return None
        engine = self.dice.choice(self.railway.engines())
        return "swap_all_engines", {"engine": engine}, lambda: self.railway.swap_all_engines(engine)


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("save", type=Path)
    args.add_argument("--acts", type=int, default=200)
    args.add_argument("--seed", type=int, default=1)
    args.add_argument("--rolls", type=int, default=20)
    args.add_argument("--cash", type=float, default=5e6)
    asked = args.parse_args()
    saved = opened(asked.save)
    railway = saved.game.railway
    towns = {station: railway.town_of(station) for station in railway.stations()}
    railway.town_of = towns.__getitem__
    railway.station_trade = None
    railway.finances.cash = asked.cash

    def noted() -> Any:
        told = {
            "schedules": noted_schedules.note(saved),
            "trains": noted_trains.note(saved),
        }
        return json.loads(json.dumps(plain(told)))

    with tempfile.TemporaryDirectory() as folder:
        start, each = Path(folder) / "start.json", Path(folder) / "each.jsonl"
        run(sys.executable, HERE / "start.py", asked.save, start)
        begun = json.loads(start.read_text())
        begun["money"]["cash"] = asked.cash
        start.write_text(json.dumps(begun))
        lines, done, ours = [], [], []
        acts = Player(railway, asked.seed).acts()
        for _ in range(asked.acts):
            name, given, do = next(acts)
            do()
            for rolls in (0, asked.rolls):
                for _ in range(rolls):
                    railway.run(1 / FRAMES)
                ours.append(noted())
            asks = [["ask", "note_schedules", {}], ["ask", "note_trains", {}]]
            lines += [["act", name, given], *asks, ["roll", asked.rolls], *asks]
            done.append((name, given))
        each.write_text("".join(json.dumps(line) + "\n" for line in lines))
        told = subprocess.run(
            [RAILCORE, start, "--frames", str(FRAMES), "--each", each],
            stdout=subprocess.PIPE,
            text=True,
        ).stdout.splitlines()
    for number, (name, given) in enumerate(done):
        answer, *notes = [json.loads(line) for line in told[number * 5 : number * 5 + 5]]
        for late in (0, 1):
            theirs = {"schedules": notes[late * 2], "trains": notes[late * 2 + 1]}
            found = list(parted(ours[number * 2 + late], theirs))
            if found:
                when = "at once" if late == 0 else f"{asked.rolls} frames later"
                print(f"act {number + 1}, {name} {given}: {answer}; {when} they part in {len(found)}")
                for at, one, other in found[:SHOWN]:
                    print(f"    {at}: {one} in Python, {other} in the core")
                sys.exit(1)
    counts = Counter(name for name, _ in done)
    print(f"{asked.acts} acts, {len(railway.trains)} trains left, all the same: {dict(counts)}")


if __name__ == "__main__":
    main()
