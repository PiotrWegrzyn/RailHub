"""Salamanca, which Matthew Murray built in 1812 for the Middleton Railway: the first steam engine to earn its keep, pulling
itself along by a cog wheel on a toothed rail.

A first pass: shape, sizes and colours are the old game's drawing's (`Salamanca` in `trains.py`), as solid parts. The cast
wheels are drawn anew. x is forward, y to her left and z up from the rails.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from old_drawing import Old
from train_kit import REST, Paint, Train

CAST = Paint((72, 71, 76), "iron")
TREAD = Paint((150, 146, 140), "iron")


def engine() -> Train:
    t, old = Train(), Old("eng_salamanca")
    old.draw(t)
    for x in (1.001, -1.228):
        t.wheels(
            x,
            0.45,
            CAST,
            6,
            TREAD,
            CAST,
            spoke=(0.08, 0.055),
            boss=0.095,
            sides=48,
            thick=0.045,
            flare=0.015,
        )
    t.grime(0.28, 0.9, soot=0.06, chimney=1.86)
    t.drop_hidden(20.0)
    return t


for name, make in (("eng_salamanca", engine),):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
