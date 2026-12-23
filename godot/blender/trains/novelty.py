"""Novelty, the light engine Braithwaite and Ericsson brought to the Rainhill Trials of 1829, blue and copper with her boiler
standing upright at one end and her bellows at the other, a pennant flying over her.

A first pass: shape, sizes and colours are the old game's drawing's (`Novelty` in `trains.py`), as solid parts. The wire-spoked
wheels are drawn anew. x is forward, y to her left and z up from the rails.
"""

import math
import sys
from itertools import pairwise
from pathlib import Path

from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from old_drawing import Old
from train_kit import REST, Paint, Train

CLOTH = Paint((240, 238, 228), "matte")
INK = Paint((38, 58, 140))
IRON = Paint((150, 146, 142), "iron")

AXLES, R = (-0.62, 1.229), 0.634


def _pennant(t: Train) -> None:
    """The pennant on its staff, her name on both sides of it."""
    out = 0.982
    spots = []
    for k in range(17):
        share = k / 16
        half = 0.24 - 0.215 * share
        spots.append(
            (2.095 - 1.49 * share, out + 0.006 * math.sin(7.0 * share), 3.0 - 0.06 * share, half)
        )
    for (x0, y0, z0, h0), (x1, y1, z1, h1) in pairwise(spots):
        for way in (1, -1):
            corners = [(x0, y0, z0 - h0), (x1, y1, z1 - h1), (x1, y1, z1 + h1), (x0, y0, z0 + h0)]
            t.face([(x, y + way * 0.002, z) for x, y, z in corners], CLOTH, (0, way, 0))
    for name, way in (("left", 1), ("right", -1)):
        t.lettering(
            "NOVELTY",
            name,
            out + way * 0.012,
            (1.6, 2.985),
            0.15,
            INK,
            "roman",
            length=0.88,
            depth=0.001,
        )


def _wheels(t: Train, old: Old) -> None:
    """Her four wheels on their wire spokes, moved in over the rails from where the old drawing had them, with flanges."""

    def inwards(p: Vector) -> tuple[float, float, float]:
        return (p.x, p.y - math.copysign(0.065, p.y) if abs(p.y) > 0.4 else p.y, p.z)

    with t.bent(inwards):
        old.draw(t, only={"_wheels"})
    line = [
        (0.0, R - 0.05),
        (0.0, R + 0.012),
        (0.008, R + 0.028),
        (0.022, R + 0.028),
        (0.034, R + 0.004),
    ]
    for x in AXLES:
        for s in (-1, 1):
            t.turned((x, s * 0.68, R), (x, s * 9, R), line, IRON, 60, caps=False)


def engine() -> Train:
    t, old = Train(), Old("eng_novelty")
    _wheels(t, old)
    old.draw(
        t,
        skip={"_wheels"},
        where=lambda low, high: not (low.y > 0.93 and low.z > 2.5 and high.x < 2.1),
    )
    _pennant(t)
    t.grime(0.18, 0.8)
    t.drop_hidden(20.0)
    return t


for name, make in (("eng_novelty", engine),):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
