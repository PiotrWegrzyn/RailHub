"""How long engines are in the new game: as long as their models, which stand at their true lengths, while the Python game
draws many of the later ones shorter. Both games are compared with the new one's lengths."""

import importlib
import json
from dataclasses import replace
from functools import cache
from pathlib import Path
from typing import Any

from railroads.sim.goods import Good
from railroads.sim.trains import ENGINE_LENGTHS, ENGINES, Car, Train, car_length

DATA = Path(__file__).resolve().parents[2] / "godot" / "data"
# Between the buffers of an engine's parts and of what runs behind it, in metres, as in the look trial.
APART = 0.1
CELL_METRES = 73.0

_reckoned = Train.length.fget


def model_ends() -> dict[str, list[float]]:
    """How far each model reaches ahead of its origin and behind it, in metres (train_ends.gd)."""
    return json.loads((DATA / "train_ends.json").read_text())


@cache
def table(module: str, name: str) -> Any:
    return json.loads((DATA / "tables" / f"{module}.json").read_text())[name]


def in_its_look(train: Train, car: Car) -> bool:
    """Whether a car runs in the look of its train's engine, as those of high-speed trains do."""
    engine = ENGINES[train.engine]
    if not car.dining and car.good not in (Good.PASSENGERS, Good.MAIL):
        return False
    return engine.maglev or (
        train.engine in table("windows", "COACHES")
        and car.built_as(engine) >= table("windows", "COACHES_FROM")
    )


def coach_lengths(train: Train) -> list[float | None]:
    """How long each car behind a train's engine is, in cells, as long as its model: one in the engine's look, or an
    ordinary coach, car for mail or dining car; none for wagons, which keep the Python game's length."""
    engine = ENGINES[train.engine]
    own = table("trains", "OWN_COACH_LENGTHS").get(train.engine)
    ordinary = table("trains", "COACH_LENGTHS")
    behind = train.behind
    found: list[float | None] = []
    for k, car in enumerate(behind):
        if own is not None and in_its_look(train, car):
            found.append(own[0 if k == 0 else 2 if k + 1 == len(behind) else 1])
        elif car.good in (Good.PASSENGERS, Good.MAIL) and not engine.maglev:
            found.append(ordinary[car.built_as(engine) - 1])
        else:
            found.append(None)
    return found


def cars_length(train: Train) -> float:
    """How long the cars behind a train's engine are, as they were reckoned when they were coupled, but for coaches,
    which are as long as their models."""
    assert _reckoned is not None
    engine = ENGINES[train.engine]
    longer = sum(
        own - car_length(car.good, car.built_as(engine), engine.maglev)
        for car, own in zip(train.behind, coach_lengths(train), strict=True)
        if own is not None
    )
    return _reckoned(train) - ENGINE_LENGTHS[train.engine] + longer


def mend() -> None:
    """Has the trains of the Python game as long as the new one's."""
    lengths = table("trains", "ENGINE_LENGTHS")

    def length(train: Train) -> float:
        # asked for in every frame, so kept as Python keeps its own
        assert _reckoned is not None
        reckoned = _reckoned(train)
        kept = vars(train).get("true_length")
        if kept is None or kept[:2] != (train.engine, reckoned) or kept[2] is not train.cars:
            found = lengths[train.engine] + cars_length(train)
            kept = vars(train)["true_length"] = (train.engine, reckoned, train.cars, found)
        return kept[3]

    Train.length = property(length)


def mend_drawn() -> None:
    """The same for where the Python game draws the parts of an engine."""
    drawn = importlib.import_module("railroads.ui.pixel.trains").ENGINES
    metres = importlib.import_module("railroads.ui.pixel.train_scale").MODEL_METRES
    made = table("windows", "TRAIN_PARTS")
    for name, model in drawn.items():
        halves = [length / metres / 2 for _, length in made[name]["parts"]]
        coupled = halves[1 + (model.tender is not None) :]
        drawn[name] = replace(
            model,
            half=halves[0],
            tender_half=halves[1] if model.tender is not None else model.tender_half,
            tail_half=halves[0] if model.tail is not None else model.tail_half,
            sections=tuple(
                (make, half) for (make, _), half in zip(model.sections, coupled, strict=False)
            ),
        )
    layer = importlib.import_module("railroads.ui.pixel.train_layer")
    coupling = table("windows", "TRAIN_COUPLING") / CELL_METRES
    stood = layer.TrainLayer._parts

    def parts(train: Train, pulled: Any = None) -> list[tuple[Any, float]]:
        """Those of a train, the cars in its engine's look as long as their models."""
        found = stood(train, pulled)
        halves = layer._halves([middle for _, middle in found])
        before = len(found) - len(train.behind) - (drawn[train.engine].tail is not None)
        for k, length in enumerate(coach_lengths(train)):
            if length is not None:
                halves[before + k] = (length - coupling) / 2
        back = 0.0
        again = []
        for (look, _), half in zip(found, halves, strict=True):
            again.append((look, back + half))
            back += 2 * half + coupling
        return again

    layer.TrainLayer._parts = staticmethod(parts)
