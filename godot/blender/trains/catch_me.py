"""Trevithick's Catch Me Who Can of 1808, which ran round a ring of rails in London and took passengers at a shilling a ride: one
upright cylinder let into her boiler and no cog wheels.

A first pass: shape, sizes, colours and lettering are the old game's drawing's (`CatchMeWhoCan` in `trains.py`), as solid
parts. The cast wheels are drawn anew. x is forward, y to her left and z up from the rails.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from old_drawing import Old
from train_kit import REST, Paint, Train

CAST = Paint((72, 70, 74), "iron")
TREAD = Paint((142, 128, 114), "iron")


def engine() -> Train:
    t, old = Train(), Old("eng_catch_me")
    old.draw(t)
    for x in (0.514, -1.065):
        t.wheels(
            x,
            0.61,
            CAST,
            8,
            TREAD,
            CAST,
            spoke=(0.092, 0.08),
            boss=0.145,
            sides=56,
            thick=0.045,
            flare=0.02,
        )
    t.grime(0.28, 0.9, soot=0.06, chimney=1.1)
    t.drop_hidden(20.0)
    return t


for name, make in (("eng_catch_me", engine),):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
