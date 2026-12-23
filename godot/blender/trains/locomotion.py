"""George Stephenson's Locomotion No. 1, which opened the Stockton and Darlington Railway in 1825, with her tender and its iron
tank: two upright cylinders sunk in her boiler and a forest of rods over it.

A first pass: shape, sizes, colours and lettering are the old game's drawing's (`Locomotion` in `trains.py`), as solid parts.
The cast wheels and the coal are drawn anew. x is forward, y to her left and z up from the rails.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from old_drawing import Old
from train_kit import COAL, REST, Paint, Train

CAST = Paint((78, 76, 81), "iron")
TREAD = Paint((132, 129, 126), "iron")


def engine() -> Train:
    t, old = Train(), Old("eng_locomotion")
    old.draw(t)
    for x in (0.443, -1.129):
        t.wheels(
            x,
            0.61,
            CAST,
            12,
            TREAD,
            CAST,
            spoke=(0.055, 0.045),
            boss=0.13,
            sides=56,
            thick=0.05,
            flare=0.015,
        )
    t.grime(0.25, 0.9, soot=0.06, chimney=1.45)
    t.drop_hidden(20.0)
    return t


def tender() -> Train:
    t, old = Train(), Old("tnd_locomotion")
    old.draw(t, made={"_heap"})
    for x in (0.724, -0.724):
        t.wheels(
            x, 0.381, CAST, 10, TREAD, CAST, spoke=(0.045, 0.034), boss=0.09, sides=44, thick=0.045
        )

    def heap(x: float, y: float) -> float:
        return (
            0.86 + 0.32 * max(0.0, 1 - (x / 1.5) ** 2) ** 0.6 * max(0.0, 1 - (y / 0.62) ** 2) ** 0.7
        )

    t.coal((-1.36, 1.36), (-0.47, 0.47), heap, 62, (0.05, 0.1), COAL)
    t.grime(0.25, 0.9)
    t.drop_hidden(20.0)
    return t


for name, make in (("eng_locomotion", engine), ("tnd_locomotion", tender)):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
