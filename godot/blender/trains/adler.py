"""The Adler, which Stephenson built in 1835 for the first railway in Germany, from Nuremberg to Furth, green and red with a brass
crown on her chimney, with her tender.

A first pass: shape, sizes, colours and lettering are the old game's drawing's (`Adler` in `trains.py`), measured off the
museum's working replica, as solid parts. The wheels with their round iron spokes, the springs and the coal are drawn anew. x
is forward, y to her left and z up from the rails.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from old_drawing import Old
from train_kit import COAL, REST, Paint, Train
from train_parts import leaf_spring, side

RED = Paint((230, 54, 38), "gloss")
YELLOW = Paint((246, 206, 106))
BLACK = Paint((44, 44, 49), "iron")
TREAD = Paint((132, 129, 126), "iron")


def engine() -> Train:
    t, old = Train(), Old("eng_adler")
    old.draw(t, made={"_red_spring"})
    for x, r, n in ((0.93, 0.458, 14), (-0.314, 0.686, 20), (-1.592, 0.458, 14)):
        t.wheels(
            x, r, RED, n, TREAD, BLACK, spoke=(0.034, 0.034), boss=0.13 if r > 0.5 else 0.1, sides=60 if r > 0.5 else 48,
            thick=0.045, ferrule=0.026,
        )  # fmt: skip
    for s in (-1, 1):
        with side(t, s):
            leaf_spring(t, -0.314, (0.895, 0.965), 1.24, 0.325, (1.1, 1.22), RED, YELLOW, leaves=7)
    t.grime(0.18, 0.8, soot=0.06, chimney=1.337)
    t.drop_hidden(20.0)
    return t


def tender() -> Train:
    t, old = Train(), Old("tnd_adler")
    old.draw(t, made={"_red_spring", "_heap"})
    for x in (0.781, -0.641):
        t.wheels(
            x,
            0.458,
            RED,
            14,
            TREAD,
            BLACK,
            spoke=(0.034, 0.034),
            boss=0.1,
            sides=48,
            thick=0.045,
            ferrule=0.024,
        )
        for s in (-1, 1):
            with side(t, s):
                leaf_spring(t, x, (0.865, 0.928), 0.99, 0.305, (0.88, 0.98), RED, YELLOW, leaves=6)

    def heap(x: float, y: float) -> float:
        return (
            1.45
            + 0.5
            * max(0.0, 1 - ((x + 0.2) / 1.4) ** 2) ** 0.6
            * max(0.0, 1 - (y / 0.9) ** 2) ** 0.7
        )

    t.coal((-1.36, 0.96), (-0.76, 0.76), heap, 65, (0.05, 0.11), COAL)
    t.grime(0.18, 0.8)
    t.drop_hidden(20.0)
    return t


for name, make in (("eng_adler", engine), ("tnd_adler", tender)):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
