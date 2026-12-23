"""Puffing Billy, which William Hedley built for Wylam colliery in 1813 and which still stands in London: an upright cylinder on
either side of her boiler, beams nodding over it and cog wheels between her axles, with her tender.

A first pass: shape, sizes and colours are the old game's drawing's (`PuffingBilly` in `trains.py`), as solid parts. The cast
wheels and the coal are drawn anew. x is forward, y to her left and z up from the rails.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from old_drawing import Old
from train_kit import COAL, REST, Paint, Train

RUSTY = Paint((96, 84, 78), "iron")
TREAD = Paint((140, 130, 122), "iron")


def engine() -> Train:
    t, old = Train(), Old("eng_puffing_billy")
    old.draw(t)
    for x in (0.274, -1.446):
        t.wheels(
            x,
            0.496,
            RUSTY,
            10,
            TREAD,
            RUSTY,
            spoke=(0.068, 0.045),
            boss=0.15,
            sides=52,
            thick=0.045,
            flare=0.012,
        )
    t.grime(0.3, 0.9, soot=0.06, chimney=-2.1)
    t.drop_hidden(20.0)
    return t


def tender() -> Train:
    t, old = Train(), Old("tnd_puffing_billy")
    old.draw(t, made={"_heap"})
    for x in (0.36, -0.91):
        t.wheels(
            x, 0.45, RUSTY, 12, TREAD, RUSTY, spoke=(0.045, 0.032), boss=0.09, sides=48, thick=0.045
        )

    def heap(x: float, y: float) -> float:
        return (
            0.93
            + 0.32
            * max(0.0, 1 - ((x - 0.6) / 0.95) ** 2) ** 0.6
            * max(0.0, 1 - (y / 0.66) ** 2) ** 0.7
        )

    t.coal((-0.15, 1.34), (-0.52, 0.52), heap, 63, (0.05, 0.1), COAL)
    t.grime(0.3, 0.9)
    t.drop_hidden(20.0)
    return t


for name, make in (("eng_puffing_billy", engine), ("tnd_puffing_billy", tender)):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
