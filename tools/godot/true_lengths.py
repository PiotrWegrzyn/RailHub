"""How long engines are in the new game: as long as their models, which stand at their true lengths, while the Python game
draws many of the later ones shorter. Both games are compared with the new one's lengths."""

import importlib
import json
from dataclasses import replace
from pathlib import Path

from railroads.sim.trains import ENGINE_LENGTHS, Train

DATA = Path(__file__).resolve().parents[2] / "godot" / "data"
# Between the buffers of an engine's parts and of what runs behind it, in metres, as in the look trial.
APART = 0.1

_reckoned = Train.length.fget


def model_ends() -> dict[str, list[float]]:
    """How far each model reaches ahead of its origin and behind it, in metres (train_ends.gd)."""
    return json.loads((DATA / "train_ends.json").read_text())


def cars_length(train: Train) -> float:
    """How long the cars behind a train's engine are, as they were reckoned when they were coupled."""
    assert _reckoned is not None
    return _reckoned(train) - ENGINE_LENGTHS[train.engine]


def mend() -> None:
    """Has the trains of the Python game as long as the new one's."""
    lengths = json.loads((DATA / "tables" / "trains.json").read_text())["ENGINE_LENGTHS"]
    Train.length = property(lambda train: lengths[train.engine] + cars_length(train))


def mend_drawn() -> None:
    """The same for where the Python game draws the parts of an engine."""
    drawn = importlib.import_module("railroads.ui.pixel.trains").ENGINES
    metres = importlib.import_module("railroads.ui.pixel.train_scale").MODEL_METRES
    made = json.loads((DATA / "tables" / "windows.json").read_text())["TRAIN_PARTS"]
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
