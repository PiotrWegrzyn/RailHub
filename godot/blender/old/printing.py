"""The printing works: the paper's name in real letters, and a clock tower that goes into the front behind it."""

from __future__ import annotations

import random

import numpy as np
import old_art as o
from old import crafts_kit as kit

from railroads.ui.pixel.art import printing
from railroads.ui.pixel.art.homes import Face

NAMES = ((9.0, "THE DAILY NEWS - PRINTING WORKS"), (0.0, "DAILY NEWS PRINTERS"))
"""What is written on a band at least so many metres long."""

_board, _title = printing._print_sky_sign, printing._print_title


@o.catches(_title)
def _band(p, face, s0, s1, z0, z1, _) -> None:
    if s0 == 16.0:
        return
    printing._pane(p, face, s0, s1, z0, z1, printing.PRINT_INK, 0.03)
    text = next(name for long, name in NAMES if s1 - s0 >= long)
    kit.word_on(
        lambda s, d: face.at(s, -d, 0.05),
        (s0 + 0.15, s1 - 0.15),
        (-z1 + 0.06, -z0 - 0.06),
        text,
        printing.PRINT_GILT,
    )


def _strokes(kind: str, what: dict) -> bool:
    gilt = kit.shade(printing.PRINT_GILT, 0.92)
    return kind == "poly" and (
        kit.like(what["rgb"], gilt, 2) or kit.like(what["rgb"], (255, 236, 176), 2)
    )


def _name(p, f, u, v, feet, board, rng, lit=False) -> None:
    (u0, u1), (z0, z1) = u, board
    face, long = Face(f, u0, v, True), u1 - u0
    colour = (255, 236, 176) if lit else printing.PRINT_GILT
    text = "NEWS" if long < 5.5 else "DAILY NEWS" if long < 9.0 else "THE DAILY NEWS"
    edge = 0.24 * (z1 - z0)
    kit.word_on(
        lambda s, d: face.at(s, -d, 0.04), (0.3, long - 0.3), (-z1 + edge, -z0 - edge), text, colour
    )


kit.changed(_board, leave=_strokes, add=_name)

BAYS, BESIDE = [16.4, 19.3], (15.0, 21.15)
"""The bays of the great front right of its tower that the old picture painted the tower's side over, and how far they reach."""
_storeys = printing._print_grand_storeys


def _covered(kind: str, what: dict) -> bool:
    """What the old picture painted the tower's side over, which goes into the front in truth."""
    if kind not in ("poly", "strip"):
        return False
    at = np.asarray(what["at"], dtype=float)
    return at[:, 0].min() > -3.6 and at[:, 0].max() < 2.2 and np.abs(at[:, 1] + 19.0).max() < 0.6


def _beside_the_tower(p, f, _) -> None:
    u0, _, v0, _ = printing.PRINT_MEGA_FRONT
    front, high = Face(f, u0, v0, True), printing.PRINT_MEGA_ENTABLATURE
    _storeys(p, f, front, BAYS, *BESIDE, random.Random(1))
    _band(p, front, 15.7, 20.3, high + 0.52, high + 0.88, None)


def _in_the_front(kind: str, what: dict) -> None:
    what.setdefault("still", 0.4)


kit.changed(_storeys, leave=_covered)
kit.changed(printing._print_mega_tower, turn=_in_the_front, add=_beside_the_tower)
