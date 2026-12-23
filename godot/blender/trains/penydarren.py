"""Trevithick's Penydarren engine of 1804, the first steam engine to pull a load on rails, with a flywheel taller than a man, cog
wheels down one side and her tender, after the working replica in Swansea.

A first pass: shape, sizes and colours are the old game's drawing's (`Penydarren` in `trains.py`), as solid parts. The cast
wheels and the coal are drawn anew. x is forward, y to her left and z up from the rails.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from old_drawing import Old
from train_kit import COAL, REST, Paint, Train

CAST = Paint((76, 79, 79), "iron")
TREAD = Paint((150, 142, 130), "iron")


def engine() -> Train:
    t, old = Train(), Old("eng_penydarren")
    old.draw(t)
    for x in (-0.088, -1.41):
        t.wheels(
            x,
            0.438,
            CAST,
            12,
            TREAD,
            CAST,
            spoke=(0.052, 0.038),
            boss=0.09,
            sides=48,
            thick=0.045,
            flare=0.012,
        )
    t.grime(0.28, 0.9, soot=0.06, chimney=-2.1)
    t.drop_hidden(20.0)
    return t


def tender() -> Train:
    t, old = Train(), Old("tnd_penydarren")
    old.draw(t, made={"_heap"})
    for x in (0.444, -0.399):
        t.wheels(
            x, 0.343, CAST, 10, TREAD, CAST, spoke=(0.045, 0.034), boss=0.08, sides=40, thick=0.04
        )

    def heap(x: float, y: float) -> float:
        return (
            0.74
            + 0.3
            * max(0.0, 1 - ((x + 0.17) / 0.95) ** 2) ** 0.6
            * max(0.0, 1 - (y / 0.62) ** 2) ** 0.7
        )

    t.coal((-0.92, 0.6), (-0.49, 0.49), heap, 64, (0.05, 0.1), COAL)
    t.grime(0.28, 0.9)
    t.drop_hidden(20.0)
    return t


for name, make in (("eng_penydarren", engine), ("tnd_penydarren", tender)):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
