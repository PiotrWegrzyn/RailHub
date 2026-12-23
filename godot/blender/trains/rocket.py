"""Stephenson's Rocket as she won the Rainhill Trials of 1829, yellow with a white chimney, with her tender and its water cask.

A first pass: shape, sizes and colours are the old game's drawing's (`Rocket` in `trains.py`), measured off the working replica
of 1979, as solid parts. The wooden wheels with their iron tyres, the springs and the coal are drawn anew. x is forward, y to
her left and z up from the rails.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from old_drawing import Old
from train_kit import COAL, REST, Paint, Train
from train_parts import leaf_spring, side

YELLOW = Paint((246, 196, 24), "gloss")
IRON = Paint((62, 60, 62), "iron")
TREAD = Paint((132, 129, 126), "iron")


def engine() -> Train:
    """The Rocket, her cylinders slanting down to the big wheels in front."""
    t, old = Train(), Old("eng_rocket")
    old.draw(t)
    t.wheels(
        0.782,
        0.718,
        YELLOW,
        12,
        TREAD,
        IRON,
        spoke=(0.085, 0.06),
        boss=0.16,
        sides=64,
        thick=0.05,
        flare=0.012,
    )
    t.wheels(
        -1.398, 0.381, YELLOW, 12, TREAD, IRON, spoke=(0.05, 0.034), boss=0.09, sides=44, thick=0.04
    )
    for s in (-1, 1):
        with side(t, s):
            leaf_spring(
                t, 0.782, (0.55, 0.61), 0.98, 0.42, (0.78, 0.95), IRON, leaves=8, eyes=False
            )
    t.grime(0.2, 0.8, soot=0.05, chimney=1.289)
    t.drop_hidden(20.0)
    return t


def tender() -> Train:
    """Her tender: a cart with a cask of water over the coke."""
    t, old = Train(), Old("tnd_rocket")
    old.draw(t, made={"_heap"})
    for x in (0.75, -0.39):
        t.wheels(
            x,
            0.41,
            YELLOW,
            10,
            TREAD,
            IRON,
            spoke=(0.052, 0.036),
            boss=0.095,
            sides=44,
            thick=0.045,
        )

    def heap(x: float, y: float) -> float:
        return (
            1.08
            + 0.36
            * max(0.0, 1 - ((x - 0.45) / 1.1) ** 2) ** 0.6
            * max(0.0, 1 - (y / 0.85) ** 2) ** 0.7
        )

    t.coal((-0.2, 1.24), (-0.74, 0.74), heap, 61, (0.05, 0.1), COAL)
    t.grime(0.2, 0.8)
    t.drop_hidden(20.0)
    return t


for name, make in (("eng_rocket", engine), ("tnd_rocket", tender)):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
