"""The wooden bridge of the trial's double line, in metres: an American timber trestle of the 1850s, whose bents of leaning posts
stand five metres apart and are braced across and along. It is measured and placed as `bridges.py` says.
"""

from __future__ import annotations

import math
import random
from collections.abc import Sequence
from itertools import pairwise

from bridges import ASIDE, DECK, SUNK, Bridge, deck, rise
from building_kit import Paint
from train_kit import grain

POST = Paint((182, 132, 82), "matte")
BRACE = Paint((166, 122, 78), "matte")
PLANK = Paint((134, 106, 74), "matte")
RAIL = Paint((158, 116, 74), "matte")
BOLT = Paint((58, 50, 44), "matte")
FIELDSTONE = Paint((168, 150, 120), "matte")
DRESSED = Paint((182, 164, 132), "matte")
CAP = Paint((190, 172, 138), "matte")

BAY = 4.9
END = 76.0
LEGS = ((0.0, 0.0), (2.5, 0.09), (4.7, 0.24))
"""Where the posts of a bent stand under its cap on either side of its middle, and how far each leans out for a metre down."""
CAP_TOP = DECK - 0.62
EDGE = 5.35
GUARDS = (-ASIDE - 1.16, -ASIDE + 1.16)
GUARD = (0.31, 0.46)
"""Where the guard timbers lie on the ends of the sleepers, below the heads of the rails."""
STREAM = 17.5
"""How far from the bridge's middle the river comes, with a little of its banks."""


def timber_trestle(quick: bool = False) -> None:
    b = Bridge()
    spots = [BAY * (k + 0.5) for k in range(-16, 16)]
    spots = [x for x in spots if abs(x) < END - 1.2]
    for k, x in enumerate(spots):
        bent(b, x, k)
    with b.both_sides():
        bracing(b, spots)
        railing(b)
        for k, x in enumerate((-51.45, -17.15, 17.15, 51.45)):
            barrels(b, x, k)
    planks(b)
    for way in (1, -1):
        b.low_walls(way, END, FIELDSTONE, DRESSED, CAP, 900)
    if not quick:
        b.drop_hidden()
    b.save("bridge_wood")


def levels(x: float) -> tuple[float, float, float | None]:
    """The foot of a bent's posts, their head and, where they are tall, the girt halfway up."""
    foot = 1.0 if abs(x) < STREAM else 0.36
    head = rise(x) + CAP_TOP - 0.36
    return foot, head, (foot + head) / 2 if head - foot > 4.6 else None


def out(x: float, z: float) -> float:
    """How far from the middle the outer post of a bent stands at a height."""
    y, lean = LEGS[-1]
    return y + lean * (levels(x)[1] - z)


def stick(
    b: Bridge,
    a: Sequence[float],
    c: Sequence[float],
    wide: float,
    thick: float,
    paint: Paint,
    rng: random.Random,
    up: tuple[float, float, float] = (0, 0, 1),
) -> None:
    """A squared timber from a to c, a shade of its own, its light changing along it."""
    long = math.dist(a, c)
    n = max(1, round(long / 1.7))
    line = [tuple(p + (q - p) * i / n for p, q in zip(a, c, strict=True)) for i in range(n + 1)]
    b.bar(line, thick, wide, paint.varied(rng, 0.12), up)


def bent(b: Bridge, x: float, k: int) -> None:
    """A row of posts across the track between a cap and a sill, with planks bolted crosswise over them."""
    rng = random.Random(100 + k)
    foot, head, girt = levels(x)
    if head - foot < 0.3:
        return
    for y, lean in LEGS:
        for side in (-1, 1) if y else (1,):
            top, low = (x, side * y, head), (x, side * (y + lean * (head - foot)), foot)
            stick(b, low, top, 0.33, 0.33, POST, rng, (1, 0, 0))
    b.box(
        (x - 0.19, x + 0.19),
        (-EDGE - 0.05, EDGE + 0.05),
        (head, head + 0.36),
        POST.varied(rng, 0.08),
        0.02,
    )
    reach = out(x, foot) + 0.55
    b.box((x - 0.21, x + 0.21), (-reach, reach), (foot - 0.36, foot), POST.varied(rng, 0.1), 0.02)
    if abs(x) < STREAM:
        for i in range(7):
            y = -reach + 0.45 + (2 * reach - 0.9) * i / 6
            b.turned(
                (x, y, SUNK),
                (x, y, foot - 0.36),
                [(0.0, 0.2), (foot - 0.36 - SUNK, 0.19)],
                POST.shaded(0.72),
                8,
                caps=False,
            )
    else:
        spots = [(x - rng.uniform(0.24, 0.6), rng.uniform(-reach, reach)) for _ in range(14)]
        spots += [(x + rng.uniform(-0.4, 0.4), -reach - rng.uniform(0.03, 0.3)) for _ in range(3)]
        b.grass(spots, 140 + k)
    stages = [foot, girt, head] if girt else [foot, head]
    if girt:
        wide = out(x, girt) + 0.42
        for off in (-0.23, 0.23):
            b.box(
                (x + off - 0.06, x + off + 0.06),
                (-wide, wide),
                (girt - 0.15, girt + 0.15),
                BRACE.varied(rng, 0.1),
            )
    if head - foot < 1.5:
        return
    for low, high in pairwise(stages):
        for off, way in ((-0.23, 1), (0.23, -1)):
            y0, y1 = out(x, low) + 0.1, out(x, high) + 0.1
            stick(
                b,
                (x + off, -way * y0, low + 0.12),
                (x + off, way * y1, high - 0.12),
                0.28,
                0.1,
                BRACE,
                rng,
            )
        with b.fine():
            for y, lean in LEGS:
                for side in (-1, 1) if y else (1,):
                    for z in (low + 0.12, high - 0.12):
                        at = side * (y + lean * (head - z))
                        b.nut((x - 0.29, at, z), (x - 0.35, at, z), 0.05, BOLT)


def bracing(b: Bridge, spots: Sequence[float]) -> None:
    """What ties one bent to the next along a side of the trestle: beams at half its height and planks zigzagging between."""
    rng = random.Random(77)
    for k, (x0, x1) in enumerate(pairwise(spots)):
        (f0, h0, g0), (f1, h1, g1) = levels(x0), levels(x1)
        if h0 - f0 < 2.2 or h1 - f1 < 2.2:
            continue
        middle = [
            (x, -out(x, z) - 0.26, z)
            for x, z in ((x0, g0 or (f0 + h0) / 2), (x1, g1 or (f1 + h1) / 2))
        ]
        if g0 or g1:
            stick(b, *middle, 0.26, 0.22, POST, rng)
        feet = [(x, -out(x, z) - 0.24, z) for x, z in ((x0, f0 + 0.15), (x1, f1 + 0.15))]
        heads = [(x, -out(x, z) - 0.24, z) for x, z in ((x0, h0 - 0.1), (x1, h1 - 0.1))]
        stages = [(feet, middle), (middle, heads)] if g0 and g1 else [(feet, heads)]
        for i, (low, high) in enumerate(stages):
            rising = (k + i) % 2
            stick(b, low[1 - rising], high[rising], 0.26, 0.1, BRACE, rng)
    with b.following():
        marks = [-END, *spots, END]
        for a, c in pairwise(marks):
            m = (a + c) / 2
            for p, q in ((a, m), (m, c)):
                b.box(
                    (p, q),
                    (-EDGE + 0.35, -EDGE + 0.68),
                    (DECK - 0.62, DECK - 0.09),
                    POST.varied(rng, 0.07),
                )
                for y in GUARDS:
                    b.box((p, q), (y - 0.1, y + 0.1), GUARD, RAIL.varied(rng, 0.07))


def planks(b: Bridge) -> None:
    """The deck: planks across the whole bridge, each a shade of its own, with the gaps between them up close."""
    rng = random.Random(5)
    x = -END
    with b.following(), b.tinted(grain((0, 1, 0), 0.16, 4.0)):
        while x < END - 1e-6:
            end = min(x + rng.uniform(0.25, 0.33), END)
            wood = PLANK.varied(rng, 0.14)
            y0, y1 = -EDGE - rng.uniform(0.0, 0.1), EDGE + rng.uniform(0.0, 0.1)
            for a, c in pairwise((y0, -3.7, -1.5, -0.65, 0.65, 1.5, 3.7, y1)):
                b.face(
                    [(x, a, DECK), (end, a, DECK), (end, c, DECK), (x, c, DECK)], wood, (0, 0, 1)
                )
            low = DECK - 0.09
            b.face(
                [(x, y0, low), (end, y0, low), (end, y0, DECK), (x, y0, DECK)],
                wood.shaded(1.1),
                (0, -1, 0),
            )
            with b.fine():
                gap = [(end - 0.02, y0), (end + 0.02, y0), (end + 0.02, y1), (end - 0.02, y1)]
                b.face([(*p, DECK + 0.003) for p in gap], PLANK.shaded(0.6), (0, 0, 1))
            x = end


def railing(b: Bridge) -> None:
    """A post and two rails along the edge, every other post held up by a strut from a plank that sticks out."""
    rng = random.Random(9)
    n = round(2 * END / 2.45)
    posts = [-END + 2 * END * i / n for i in range(n + 1)]
    y = -EDGE + 0.1
    with b.following(), b.slight():
        for i, x in enumerate(posts):
            b.box(
                (x - 0.075, x + 0.075),
                (y - 0.075, y + 0.075),
                (DECK, DECK + 1.2),
                RAIL.varied(rng, 0.1),
                0.0,
            )
            if i % 2:
                b.box(
                    (x - 0.13, x + 0.13),
                    (y - 0.8, y),
                    (DECK - 0.1, DECK - 0.01),
                    PLANK.varied(rng, 0.1),
                )
                stick(b, (x, y - 0.7, DECK), (x, y - 0.06, DECK + 0.95), 0.1, 0.1, RAIL, rng)
        for a, c in pairwise(posts):
            b.box((a, c), (y - 0.1, y + 0.1), (DECK + 1.2, DECK + 1.29), RAIL.varied(rng, 0.08))
            b.box((a, c), (y + 0.075, y + 0.12), (DECK + 0.58, DECK + 0.72), RAIL.varied(rng, 0.08))


def barrels(b: Bridge, x: float, k: int) -> None:
    """A stand outside the railing with casks of water against the sparks of the engines."""
    rng = random.Random(30 + k)
    z = deck(x)
    b.box((x - 1.0, x + 1.0), (-EDGE - 1.15, -EDGE + 0.05), (z - 0.16, z - 0.04), PLANK, 0.0)
    for u in (x - 0.85, x + 0.85):
        b.box((u - 0.09, u + 0.09), (-EDGE - 1.1, -EDGE + 0.4), (z - 0.34, z - 0.16), POST)
        stick(b, (u, -EDGE - 1.0, z - 0.3), (u, -EDGE + 0.45, z - 1.5), 0.14, 0.14, POST, rng)
    for u in (x - 0.45, x + 0.45):
        with b.moved(u, -EDGE - 0.6, z - 0.04):
            b.barrel(rng, 0.38, 1.0)


BUILDS = {"bridge_wood": timber_trestle}
