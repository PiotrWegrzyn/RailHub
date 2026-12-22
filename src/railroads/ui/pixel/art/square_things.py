"""What stands on the squares of towns as lit models in metres (railroads.ui.pixel.art.lit_scene):
fountains and monuments, cafe tables under their parasols, kiosks, columns pasted with bills,
flower sellers, an organ grinder, a puppet booth and pigeons.

Each stands round its own middle facing along u, v running to its right, at its true size."""

import itertools
import math
import random
from dataclasses import replace
from functools import partial

from railroads.ui.pixel.art.figures import (
    CLASPED,
    HANGING,
    HIP,
    Man,
    Woman,
    child,
    man,
    parasol,
    woman,
)
from railroads.ui.pixel.art.harbour import ball
from railroads.ui.pixel.art.lit_scene import GLYPHS, Paint, Scene, Stuff, Vec
from railroads.ui.pixel.art.market_things import BLOOMS, SELLERS
from railroads.ui.pixel.art.painter import RGB
from railroads.ui.pixel.art.plot_benches import GENTLEMAN, LADY, ON_LAP, SITTERS
from railroads.ui.pixel.art.street_parts import (
    barrel,
    egg,
    lettered,
    limb,
    loft,
    oval,
    panel,
    ring,
    sheet,
    spoked,
)

STONE = Paint((204, 196, 178), Stuff.ASHLAR)
PALE = Paint((212, 206, 190))
GRANITE = Paint((158, 152, 146))
BRONZE = Paint((96, 132, 112), Stuff.COPPER)
IRON = Paint((52, 58, 56))
GREEN = Paint((58, 92, 74))
GOLD = Paint((218, 178, 88))
WATER = Paint((104, 146, 158), Stuff.POOL, 0.35)
JET = Paint((236, 244, 248))
WHITE = Paint((238, 234, 224))
CREAM: RGB = (240, 232, 212)


# Fountains and monuments.


def fountain(s: Scene, look: int = 0) -> None:
    """A fountain of three bowls in a round basin of stone, water running from each into the next."""
    basin = 2.9
    s.lathe([(0.0, basin + 0.75), (0.14, basin + 0.75)], PALE.toned(0.92), PALE, sides=32)
    s.lathe([(0.14, basin + 0.36), (0.28, basin + 0.36)], PALE.toned(0.95), PALE, sides=32)
    s.lathe(
        [(0.28, basin), (0.36, basin + 0.1), (0.72, basin + 0.04), (0.82, basin + 0.16)],
        STONE,
        sides=32,
    )
    rim, inner = (
        ring((0, 0, 0.82), (basin + 0.16,) * 2, 32),
        ring((0, 0, 0.82), (basin - 0.14,) * 2, 32),
    )
    loft(s, [rim, inner], PALE)
    loft(s, [inner, ring((0, 0, 0.6), (basin - 0.14,) * 2, 32)], STONE.toned(0.7))
    with s.shadeless():
        s.face(ring((0, 0, 0.66), (basin - 0.12,) * 2, 32), WATER, (0, 0, 1))
    metal = (BRONZE, Paint((70, 76, 74)))[look % 2]
    s.lathe([(0.6, 0.62), (0.9, 0.5), (1.1, 0.3), (1.7, 0.24), (1.85, 0.5)], STONE, sides=14)
    for z, r, up in ((1.85, 1.35, 2.75), (2.75, 0.82, 3.5), (3.5, 0.44, 4.0)):
        s.lathe([(z - 0.06, 0.2), (z + 0.1, r * 0.8), (z + 0.26, r)], metal, sides=22)
        bowl = ring((0, 0, z + 0.26), (r, r), 22)
        loft(s, [bowl, ring((0, 0, z + 0.26), (r - 0.08, r - 0.08), 22)], metal.toned(1.15))
        with s.shadeless():
            s.face(ring((0, 0, z + 0.22), (r - 0.07, r - 0.07), 22), WATER, (0, 0, 1))
        s.lathe([(z + 0.2, 0.13), (up - 0.05, 0.1)], metal, sides=10)
    _cherub(s, metal, 3.72)
    with s.thin(), s.shadeless():
        for (z, r), (low, far), count in (
            ((2.1, 1.35), (0.68, 1.85), 18),
            ((3.0, 0.82), (2.12, 1.15), 12),
            ((3.74, 0.44), (3.0, 0.68), 8),
        ):
            for k in range(count):
                a = math.tau * k / count + z
                c, n = math.cos(a), math.sin(a)
                middle = (r + (far - r) * 0.7, (z + low) / 2 + 0.12)
                limb(
                    s,
                    (
                        (r * c, r * n, z),
                        (middle[0] * c, middle[0] * n, middle[1]),
                        (far * c, far * n, low),
                    ),
                    (0.022, 0.026, 0.034),
                    JET,
                    4,
                )
                ball(s, far * c, far * n, low, 0.07, JET, 5)
        for k in range(9):
            a = math.tau * k / 9
            limb(
                s,
                (
                    (0, 0, 4.4),
                    (0.12 * math.cos(a), 0.12 * math.sin(a), 5.1),
                    (0.34 * math.cos(a), 0.34 * math.sin(a), 4.1),
                ),
                (0.03, 0.026, 0.02),
                JET,
                4,
            )


def _cherub(s: Scene, metal: Paint, z: float) -> None:
    """A small figure holding up the jet."""
    with s.thin():
        oval(s, [(z, 0, 0.1, 0.12), (z + 0.2, 0, 0.12, 0.14), (z + 0.36, 0, 0.08, 0.1)], metal, 9)
        ball(s, 0, 0, z + 0.46, 0.085, metal, 8)
        for side in (-1, 1):
            limb(
                s,
                ((0, side * 0.1, z + 0.3), (0, side * 0.16, z + 0.5), (0, side * 0.04, z + 0.68)),
                (0.04, 0.035, 0.03),
                metal,
                6,
            )


def monument(s: Scene, look: int = 0) -> None:
    """A monument within a ring of posts and chains: a king on horseback, or a column with a figure
    of victory."""
    reach = 3.0
    s.lathe([(0.0, reach), (0.12, reach)], PALE.toned(0.9), PALE, sides=8)
    posts = [(reach - 0.25, math.tau * (k + 0.5) / 8) for k in range(8)]
    spots = [(r * math.cos(a), r * math.sin(a)) for r, a in posts]
    for u, v in spots:
        s.lathe([(0.12, 0.13), (0.7, 0.1), (0.76, 0.14), (0.92, 0.04)], IRON, sides=8)
        s.lathe([(0.12, 0.13), (0.7, 0.1), (0.76, 0.14), (0.92, 0.04)], IRON, at=(u, v), sides=8)
    with s.thin():
        for (u0, v0), (u1, v1) in itertools.pairwise([*spots, spots[0]]):
            points = [
                (u0 + (u1 - u0) * t, v0 + (v1 - v0) * t, 0.68 - 0.95 * t * (1 - t))
                for t in (0, 0.2, 0.4, 0.6, 0.8, 1)
            ]
            for a, b in itertools.pairwise(points):
                s.bar(a, b, 0.05, IRON)
    if look % 2:
        for half, z0, z1 in ((1.3, 0.12, 0.34), (1.0, 0.34, 0.56)):
            s.box((-half, half), (-half, half), (z0, z1), PALE)
        s.box((-0.75, 0.75), (-0.75, 0.75), (0.56, 1.9), STONE)
        s.box((-0.88, 0.88), (-0.88, 0.88), (1.9, 2.08), PALE)
        s.lathe(
            [(2.08, 0.52), (2.3, 0.4), (6.1, 0.33), (6.3, 0.52), (6.5, 0.55)], PALE, PALE, sides=16
        )
        _victory(s, 6.5)
        return
    for half_u, half_v, z0, z1 in ((1.75, 1.15, 0.12, 0.34), (1.45, 0.88, 0.34, 0.56)):
        s.box((-half_u, half_u), (-half_v, half_v), (z0, z1), PALE)
    s.box((-1.15, 1.15), (-0.6, 0.6), (0.56, 2.5), STONE)
    s.box((-1.3, 1.3), (-0.74, 0.74), (2.5, 2.7), PALE)
    s.box((1.15, 1.18), (-0.36, 0.36), (1.2, 2.0), GOLD.toned(0.75))
    with s.placed(0, 0, 2.7, scale=1.12):
        _rider(s)


def _rider(s: Scene) -> None:
    """A king in bronze on a horse stepping out."""
    body = barrel(
        (
            (-0.75, 1.18, 0.1, 0.16),
            (-0.6, 1.16, 0.26, 0.3),
            (0.0, 1.08, 0.27, 0.31),
            (0.5, 1.14, 0.25, 0.31),
            (0.72, 1.22, 0.14, 0.2),
        ),
        sides=12,
    )
    loft(s, body, BRONZE, (BRONZE, BRONZE))
    with s.thin():
        for u, v, knee, foot in (
            (0.5, 0.14, (0.86, 0.14, 0.82), (0.74, 0.14, 0.48)),
            (0.5, -0.14, (0.52, -0.14, 0.56), (0.5, -0.14, 0.0)),
            (-0.55, 0.14, (-0.5, 0.14, 0.55), (-0.62, 0.14, 0.0)),
            (-0.55, -0.14, (-0.74, -0.14, 0.55), (-0.9, -0.14, 0.04)),
        ):
            limb(s, ((u, v, 1.02), knee, foot), (0.15, 0.075, 0.06), BRONZE, 8, True)
        limb(s, ((0.6, 0, 1.26), (0.86, 0, 1.66), (0.94, 0, 1.82)), (0.21, 0.15, 0.1), BRONZE, 9)
        limb(s, ((0.92, 0, 1.84), (1.2, 0, 1.6)), (0.11, 0.065), BRONZE, 8, True)
        limb(
            s,
            ((-0.75, 0, 1.28), (-0.95, 0, 1.1), (-1.0, 0, 0.6)),
            (0.07, 0.09, 0.03),
            BRONZE,
            7,
            True,
        )
        king = Man(
            BRONZE.colour,
            BRONZE.colour,
            right=(0.42, 0.1, 0.12),
            left=(0.36, -0.12, -0.32),
            seated=True,
            skirts=0.0,
        )
        oval(
            s,
            [
                (1.3, -0.05, 0.2, 0.26),
                (1.66, -0.02, 0.15, 0.2),
                (1.96, -0.03, 0.12, 0.22),
                (2.08, -0.03, 0.06, 0.08),
            ],
            BRONZE,
            11,
            (BRONZE, BRONZE),
        )
        egg(s, (0.0, 0, 2.24), (0.1, 0.085, 0.13), BRONZE, 9, 6)
        s.lathe([(2.3, 0.12), (2.4, 0.13)], BRONZE, BRONZE, sides=9)
        for side in (-1, 1):
            limb(
                s,
                ((0.02, side * 0.2, 1.38), (0.32, side * 0.3, 1.1), (0.2, side * 0.3, 0.7)),
                (0.11, 0.085, 0.06),
                BRONZE,
                8,
                True,
            )
        limb(
            s,
            ((0, 0.2, 1.98), (0.2, 0.3, 1.9), (0.52, 0.26, 2.2)),
            (0.075, 0.06, 0.05),
            BRONZE,
            7,
            True,
        )
        limb(
            s,
            ((0, -0.2, 1.98), (0.1, -0.3, 1.7), (0.42, -0.12, 1.66)),
            (0.075, 0.06, 0.05),
            BRONZE,
            7,
            True,
        )
        cloak = [
            [(-0.1, -0.24, 2.0), (-0.1, 0.24, 2.0)],
            [(-0.4, -0.32, 1.6), (-0.4, 0.32, 1.6)],
            [(-0.66, -0.3, 1.28), (-0.66, 0.3, 1.28)],
        ]
        for (a, b), (c, d) in itertools.pairwise(cloak):
            sheet(s, [a, b, d, c], BRONZE.toned(0.92))
        del king


def _victory(s: Scene, z: float) -> None:
    """A winged figure in gilt bronze holding up a wreath."""
    gilt = Paint((206, 168, 88))
    with s.thin():
        oval(
            s,
            [
                (z, 0, 0.34, 0.34),
                (z + 0.5, 0.02, 0.24, 0.26),
                (z + 0.95, 0, 0.14, 0.17),
                (z + 1.3, 0, 0.14, 0.2),
                (z + 1.42, 0, 0.06, 0.08),
            ],
            gilt,
            11,
        )
        egg(s, (0.02, 0, z + 1.56), (0.09, 0.08, 0.12), gilt, 8, 6)
        limb(
            s,
            ((0, 0.18, z + 1.32), (0.12, 0.3, z + 1.55), (0.24, 0.26, z + 1.9)),
            (0.06, 0.05, 0.04),
            gilt,
            6,
            True,
        )
        limb(
            s,
            ((0, -0.18, z + 1.32), (0.1, -0.32, z + 1.1), (0.24, -0.3, z + 0.95)),
            (0.06, 0.05, 0.04),
            gilt,
            6,
            True,
        )
        wreath = [
            (0.24 + 0.14 * math.cos(a), 0.26, z + 2.04 + 0.14 * math.sin(a))
            for a in (math.tau * k / 10 for k in range(11))
        ]
        limb(s, wreath, [0.035] * 11, gilt.toned(0.9), 5)
        for side in (-1, 1):
            wing = [
                (-0.1, side * 0.08, z + 1.34),
                (-0.34, side * 0.42, z + 1.95),
                (-0.3, side * 0.62, z + 1.5),
                (-0.2, side * 0.4, z + 0.8),
            ]
            sheet(s, wing, gilt.toned(0.95))


# Cafe tables.

PARASOLS: tuple[tuple[RGB, RGB], ...] = (
    ((192, 66, 58), CREAM),
    ((70, 112, 88), CREAM),
    ((66, 98, 146), CREAM),
    ((226, 174, 86), CREAM),
)


def cafe_table(s: Scene, look: int = 0) -> None:
    """A round iron table under a parasol, a lady and a gentleman at it over their coffee, or the
    chairs waiting."""
    _table(s, PARASOLS[look % len(PARASOLS)])
    kind = look % 3
    for side, turn in ((-1, 90), (1, -90)):
        with s.placed(0.0, side * 0.78, 0, turn):
            _chair(s)
            if kind == 2:
                continue
            with s.placed(0.02, 0, 0.46):
                if side < 0:
                    man(
                        s,
                        replace(
                            GENTLEMAN,
                            coat=((66, 72, 92), (116, 88, 64))[kind],
                            hat=("top", "bowler")[kind],
                            right=(0.34, 0.0, -0.2),
                        ),
                    )
                else:
                    dress: RGB = ((196, 118, 138), (126, 152, 190))[kind]
                    woman(s, replace(LADY, dress=dress, right=(0.32, -0.02, -0.18), left=ON_LAP))


def empty_table(s: Scene, look: int = 0) -> None:
    """A cafe table under its parasol with nobody at it."""
    _table(s, PARASOLS[look % len(PARASOLS)])
    for side, turn in ((-1, 90), (1, -90)):
        with s.placed(0.0, side * 0.78, 0, turn):
            _chair(s)


def _of(years: str, s: Scene, look: int = 0) -> None:
    """A cafe table of later years, a man and a woman at it or two women."""
    his, hers, reader, other = SITTERS[years]
    _table(s, PARASOLS[look % len(PARASOLS)])
    pairs: tuple[tuple[Man | Woman, Woman], ...] = ((his, hers), (reader, other), (other, hers))
    for side, turn, who in zip((-1, 1), (90, -90), pairs[look % len(pairs)], strict=True):
        with s.placed(0.0, side * 0.78, 0, turn):
            _chair(s)
            with s.placed(0.02, 0, 0.46):
                if isinstance(who, Man):
                    man(s, replace(who, right=(0.34, 0.0, -0.2), left=ON_LAP))
                else:
                    woman(s, replace(who, right=(0.32, -0.02, -0.18), left=ON_LAP))


table_of_1930 = partial(_of, "1930")
table_of_1970 = partial(_of, "1970")
table_of_today = partial(_of, "today")


def _table(s: Scene, cloth: tuple[RGB, RGB]) -> None:
    s.lathe([(0.0, 0.26), (0.05, 0.05), (0.7, 0.04)], IRON, sides=8)
    s.lathe([(0.7, 0.44), (0.75, 0.44)], WHITE, WHITE, sides=14)
    with s.thin():
        for u, v in ((0.16, 0.2), (-0.1, -0.22)):
            s.lathe([(0.75, 0.07), (0.765, 0.08)], WHITE.toned(0.95), WHITE, at=(u, v), sides=8)
            s.lathe([(0.765, 0.035), (0.83, 0.045)], WHITE, Paint((92, 60, 44)), at=(u, v), sides=7)
        s.bar((0, 0, 0.75), (0, 0, 2.5), 0.045, Paint((214, 196, 158)))
        _parasol(s, (0, 0), 2.1, 2.52, 1.22, cloth)


def _parasol(
    s: Scene,
    at: tuple[float, float],
    rim: float,
    top: float,
    reach: float,
    cloth: tuple[RGB, RGB],
    ribs: int = 12,
) -> None:
    """A parasol standing open, its gores in two colours and its edge hanging in scallops."""
    cu, cv = at

    def spot(far: float, turn: float, z: float) -> Vec:
        return cu + far * math.cos(turn), cv + far * math.sin(turn), z

    for k in range(ribs):
        a, b = math.tau * k / ribs, math.tau * (k + 1) / ribs
        paint = Paint(cloth[k % 2])
        sheet(
            s,
            [spot(0, a, top), spot(reach * 0.6, a, top - 0.17), spot(reach * 0.6, b, top - 0.17)],
            paint,
        )
        sheet(
            s,
            [
                spot(reach * 0.6, a, top - 0.17),
                spot(reach, a, rim),
                spot(reach, b, rim),
                spot(reach * 0.6, b, top - 0.17),
            ],
            paint,
        )
        low = [
            spot(reach, a, rim),
            spot(reach, b, rim),
            spot(reach, b, rim - 0.1),
            spot(reach, (a + b) / 2, rim - 0.16),
            spot(reach, a, rim - 0.1),
        ]
        sheet(s, low, paint.toned(0.93))
    ball(s, cu, cv, top + 0.05, 0.05, GOLD, 6)


def _chair(s: Scene) -> None:
    """A bentwood chair, its front along u."""
    wood = Paint((122, 78, 52))
    with s.thin():
        s.lathe([(0.43, 0.2), (0.46, 0.2)], wood, Paint((206, 172, 120)), sides=10)
        for u, v in itertools.product((-0.15, 0.15), (-0.14, 0.14)):
            s.bar((u, v, 0.43), (u * 1.25, v * 1.25, 0), 0.035, wood)
        bow = [
            (-0.2, 0.18 * math.cos(a), 0.46 + 0.46 * max(math.sin(a), 0) ** 0.6)
            for a in (math.pi * k / 8 for k in range(9))
        ]
        limb(s, bow, [0.018] * 9, wood, 5)


def waiter(s: Scene, look: int = 0) -> None:
    """A waiter in a long white apron with a tray."""
    who = Man(
        (44, 42, 48),
        (40, 38, 44),
        apron=(242, 240, 232),
        waistcoat=(44, 42, 48),
        sleeves=(240, 238, 230),
        right=(0.30, 0.06, 0.10),
        left=HIP,
        hair="black",
        stride=0.16,
    )
    hands = man(s, who)
    u, v, z = hands["right"]
    with s.thin():
        s.lathe(
            [(z + 0.05, 0.2), (z + 0.07, 0.2)],
            Paint((196, 200, 204)),
            Paint((214, 218, 220)),
            at=(u, v),
            sides=11,
        )
        for du, dv, high in ((0.06, 0.05, 0.2), (-0.08, -0.02, 0.12), (0.02, -0.1, 0.1)):
            s.lathe(
                [(z + 0.07, 0.035), (z + 0.07 + high, 0.03)],
                Paint((118, 58, 52) if high > 0.15 else (242, 240, 232)),
                at=(u + du, v + dv),
                sides=6,
            )


# Kiosks and columns.


def kiosk(s: Scene, look: int = 0) -> None:
    """An eight-sided kiosk for newspapers under a fish-scaled roof, its shutters hung with
    papers."""
    paint = (GREEN, Paint((132, 52, 48)), Paint((66, 88, 120)))[look % 3]
    radius, eaves = 1.15, 2.3
    s.lathe([(0, radius + 0.12), (0.18, radius + 0.12)], PALE, PALE, sides=8)
    s.lathe([(0.18, radius), (1.0, radius)], paint, sides=8)
    s.lathe([(1.0, radius - 0.02), (2.0, radius - 0.02)], Paint((92, 112, 122)), sides=8)
    s.lathe([(2.0, radius), (eaves, radius)], paint.toned(1.12), sides=8)
    for k in range(8):
        a = math.tau * k / 8
        u, v = radius * math.cos(a), radius * math.sin(a)
        s.bar((u, v, 0.18), (u, v, eaves), 0.1, paint.toned(0.85))
        b = a + math.pi / 8
        c, n = math.cos(b), math.sin(b)
        far = radius * math.cos(math.pi / 8) + 0.03
        for row, z in enumerate((1.12, 1.5)):
            for side in (-0.2, 0.2):
                sheet_paint = Paint(
                    ((238, 234, 222), (232, 214, 150), (206, 110, 92))[(k + row) % 3]
                )
                corners = [
                    (far * c - (side + w) * n, far * n + (side + w) * c, z + h)
                    for w, h in ((-0.14, 0), (0.14, 0), (0.14, 0.32), (-0.14, 0.32))
                ]
                s.face(corners, sheet_paint, (c, n, 0))
    s.lathe(
        [(eaves, radius + 0.42), (eaves + 0.1, radius + 0.42)], paint.toned(0.9), paint, sides=8
    )
    roof = [
        (eaves + 0.1, radius + 0.36),
        (eaves + 0.45, radius * 0.86),
        (eaves + 0.95, radius * 0.62),
        (eaves + 1.25, 0.2),
        (eaves + 1.75, 0.05),
    ]
    s.lathe(roof, Paint((112, 120, 124), Stuff.SHINGLES), sides=8)
    ball(s, 0, 0, eaves + 1.85, 0.13, GOLD, 8)


BILLS: tuple[tuple[str, RGB, RGB], ...] = (
    ("OPERA", (224, 196, 110), (120, 40, 44)),
    ("CIRCUS", (206, 74, 60), (244, 236, 210)),
    ("POLKA", (238, 232, 216), (44, 74, 120)),
    ("SOAP", (116, 156, 176), (244, 240, 226)),
    ("TEA", (102, 140, 96), (244, 236, 206)),
    ("BALL", (240, 222, 190), (150, 50, 88)),
)


def bill_column(s: Scene, look: int = 0) -> None:
    """A column pasted with bills under a green cap."""
    radius, low, high = 0.62, 0.42, 2.75
    s.lathe([(0, radius + 0.16), (0.3, radius + 0.14), (low, radius + 0.04)], GREEN, sides=16)
    s.lathe([(low, radius), (high, radius)], Paint((226, 218, 198)), sides=16)
    sides, seen = 8, 0
    for k in range(sides):
        for row, (z0, z1) in enumerate(((0.5, 1.5), (1.58, 2.66))):
            word, paper, ink = BILLS[(k * 2 + row * 3 + look) % len(BILLS)]
            a0, a1 = (
                math.tau * (k + 0.06 + 0.2 * row) / sides,
                math.tau * (k + 0.94 + 0.2 * row) / sides,
            )
            for n in range(2):
                a, b = a0 + (a1 - a0) * n / 2, a0 + (a1 - a0) * (n + 1) / 2
                out = radius + 0.012
                corners = [
                    (out * math.cos(a), out * math.sin(a), z0),
                    (out * math.cos(b), out * math.sin(b), z0),
                    (out * math.cos(b), out * math.sin(b), z1),
                    (out * math.cos(a), out * math.sin(a), z1),
                ]
                s.face(corners, Paint(paper), (math.cos((a + b) / 2), math.sin((a + b) / 2), 0))
            m = (a0 + a1) / 2
            c, n_ = math.cos(m), math.sin(m)
            if all(letter in GLYPHS for letter in word):
                middle = ((radius + 0.016) * c, (radius + 0.016) * n_, z1 - 0.26)
                lettered(
                    s,
                    word,
                    middle,
                    (-n_, c, 0),
                    (0, 0, 1),
                    (0.36 / (len(word) * 1.28), 0.2),
                    Paint(ink),
                    0.004,
                )
                seen += 1
            band = [
                ((radius + 0.016) * c - w * n_, (radius + 0.016) * n_ + w * c, z)
                for w, z in (
                    (-0.15, z0 + 0.16),
                    (0.15, z0 + 0.16),
                    (0.15, z0 + 0.46),
                    (-0.15, z0 + 0.46),
                )
            ]
            s.face(band, Paint(ink).toned(1.2), (c, n_, 0))
    s.lathe([(high, radius + 0.2), (high + 0.14, radius + 0.2)], GREEN.toned(0.9), GREEN, sides=16)
    s.lathe(
        [
            (high + 0.14, radius + 0.1),
            (high + 0.4, radius * 0.75),
            (high + 0.62, 0.16),
            (high + 0.9, 0.04),
        ],
        GREEN,
        sides=16,
    )
    ball(s, 0, 0, high + 0.96, 0.09, GOLD, 8)


# Who earns a living on a square.


def flower_seller(s: Scene, look: int = 0) -> None:
    """A woman selling flowers from baskets and a stepped stand."""
    rng = random.Random(300 + look)
    wood, wicker = (
        Paint((112, 140, 112), Stuff.PLANKS, 0.16),
        Paint((188, 148, 92), Stuff.PLANKS, 0.07),
    )
    for row, (u, z) in enumerate(((-0.35, 0.8), (0.0, 0.5), (0.35, 0.22))):
        s.box((u - 0.17, u + 0.17), (-0.95, 0.95), (z - 0.05, z), wood)
        for v in (-0.85, 0.85):
            s.bar((u, v, 0), (u, v, z - 0.05), 0.05, wood.toned(0.8))
        for k in range(5):
            v = -0.78 + 0.39 * k
            s.lathe(
                [(z, 0.09), (z + 0.15, 0.12)],
                Paint((176, 104, 74)),
                Paint((70, 96, 60)),
                at=(u, v),
                sides=8,
            )
            _posy(s, rng, (u, v, z + 0.24), BLOOMS[(k + 2 * row + look) % 6])
    for u, v in ((0.85, -0.55), (0.9, 0.25)):
        oval(s, [(0, u, 0.2, 0.24), (0.22, u, 0.28, 0.32)], wicker, 11, (None, wicker), aside=v)
        _posy(s, rng, (u - 0.08, v - 0.1, 0.3), BLOOMS[rng.randrange(6)])
        _posy(s, rng, (u + 0.1, v + 0.1, 0.3), BLOOMS[rng.randrange(6)])
    with s.placed(0.45, 1.35, 0, -15):
        woman(s, replace(SELLERS[(look * 2) % 5 // 2 * 2], right=(0.36, 0.0, -0.16), left=CLASPED))
        _posy(s, rng, (0.4, 0.2, 1.24), BLOOMS[(look + 3) % 6])


def _posy(s: Scene, rng: random.Random, at: Vec, bloom: RGB) -> None:
    u, v, z = at
    ball(s, u, v, z, 0.12, Paint((92, 136, 70)), 7)
    for n in range(8):
        a, far = 2.4 * n, 0.042 * math.sqrt(n + 0.4)
        spot = (u + far * math.cos(a), v + far * math.sin(a), z + 0.13 - far * 0.5)
        ball(s, *spot, 0.048, Paint(bloom).toned(rng.uniform(0.9, 1.1)), 5)


def organ_grinder(s: Scene, look: int = 0) -> None:
    """An organ grinder turning his barrel organ on its cart, a monkey in a red coat on top."""
    s.box((-0.35, 0.35), (-0.5, 0.5), (0.55, 1.25), Paint((132, 64, 50)))
    s.box((-0.38, 0.38), (-0.54, 0.54), (1.25, 1.31), GOLD.toned(0.85))
    s.box((0.35, 0.365), (-0.42, 0.42), (0.62, 1.18), Paint((232, 206, 150)))
    for k in range(7):
        v = -0.33 + 0.11 * k
        s.box(
            (0.365, 0.385),
            (v - 0.035, v + 0.035),
            (0.68, 0.84 + 0.26 * (1 - abs(k - 3) / 4)),
            Paint((196, 202, 206)),
        )
    for v in (-0.56, 0.56):
        spoked(s, (0.0, v, 0.34), 0.34, Paint((206, 160, 80)), 8)
    for v in (-0.4, 0.4):
        s.bar((-0.35, v, 0.58), (-0.95, v, 0.84), 0.05, Paint((112, 76, 52)))
    who = Man(
        (88, 104, 76),
        (92, 78, 66),
        hat="fedora",
        hat_colour=(84, 66, 54),
        waistcoat=(150, 58, 50),
        beard=True,
        hair="black",
        scarf=(206, 60, 48),
        right=(0.34, 0.16, -0.32),
        left=(0.3, 0.04, -0.36),
    )
    with s.placed(-0.95, 0.05, 0, 0):
        hands = man(s, who)
    u, v, z = hands["right"]
    s.bar((-0.95 + u, v + 0.05, z), (-0.35, 0.3, 0.95), 0.03, IRON)
    with s.placed(0.02, -0.1, 1.31, 20), s.thin():
        fur, coat = Paint((112, 78, 54)), Paint((196, 48, 44))
        egg(s, (0, 0, 0.14), (0.1, 0.09, 0.15), coat, 8, 5)
        egg(s, (0.02, 0, 0.35), (0.075, 0.07, 0.08), fur, 8, 5)
        s.lathe([(0.41, 0.06), (0.49, 0.05)], coat, coat, at=(0.02, 0), sides=8)
        limb(
            s,
            ((-0.08, 0, 0.05), (-0.25, 0.05, 0.1), (-0.28, 0.1, 0.32)),
            (0.02, 0.018, 0.012),
            fur,
            5,
        )
        for side in (-1, 1):
            limb(
                s,
                ((0.02, side * 0.08, 0.22), (0.14, side * 0.1, 0.16)),
                (0.03, 0.02),
                coat,
                5,
                True,
            )


def puppet_booth(s: Scene, look: int = 0) -> None:
    """A puppet booth in striped cloth, two puppets quarrelling over its ledge, children sitting
    before it."""
    one, two = (((196, 58, 52), CREAM), ((62, 96, 146), CREAM))[look % 2]
    half, low, high = 0.62, 1.45, 2.65
    for k in range(6):
        v0, v1 = -half + 2 * half * k / 6, -half + 2 * half * (k + 1) / 6
        paint = Paint((one, two)[k % 2])
        s.box((half - 0.02, half), (v0, v1), (0, low), paint)
        s.box((-half, -half + 0.02), (v0, v1), (0, high), paint)
        s.box((v0, v1), (half - 0.02, half), (0, high), paint)
        s.box((v0, v1), (-half, -half + 0.02), (0, high), paint)
        s.box(
            (half - 0.02, half + 0.02),
            (v0, v1),
            (high - 0.32, high),
            Paint((one, two)[(k + 1) % 2]),
        )
    s.box(
        (half - 0.3, half - 0.28),
        (-half + 0.03, half - 0.03),
        (low, high - 0.3),
        Paint((74, 112, 124)),
    )
    s.box((half - 0.05, half + 0.2), (-half, half), (low - 0.05, low), GOLD)
    for v in (-half, half):
        s.box((half - 0.05, half + 0.04), (v - 0.06, v + 0.06), (low, high), GOLD)
    sheet(
        s,
        [
            (half, -half - 0.05, high),
            (half, half + 0.05, high),
            (0, half + 0.05, high + 0.3),
            (0, -half - 0.05, high + 0.3),
        ],
        Paint(one),
    )
    sheet(
        s,
        [
            (-half, -half - 0.05, high),
            (-half, half + 0.05, high),
            (0, half + 0.05, high + 0.3),
            (0, -half - 0.05, high + 0.3),
        ],
        Paint(one),
    )
    with s.thin():
        for v, coat, cap in (
            (-0.22, (206, 46, 44), (240, 200, 80)),
            (0.24, (90, 134, 92), (240, 236, 226)),
        ):
            egg(s, (half + 0.02, v, low + 0.16), (0.08, 0.1, 0.17), Paint(coat), 8, 5)
            egg(s, (half + 0.05, v, low + 0.4), (0.085, 0.08, 0.1), Paint((232, 178, 146)), 8, 5)
            s.lathe(
                [(low + 0.46, 0.085), (low + 0.68, 0.01)], Paint(cap), at=(half + 0.03, v), sides=7
            )
        s.bar((half + 0.1, -0.2, low + 0.3), (half + 0.12, 0.2, low + 0.52), 0.04, GOLD)
    looks = (
        Woman(
            (226, 178, 96),
            "full",
            hair="fair",
            locks="plaits",
            seated=True,
            stockings=(240, 236, 226),
        ),
        Man(
            (86, 108, 140),
            (110, 98, 84),
            hat="cap",
            hat_colour=(90, 84, 92),
            seated=True,
            hair="brown",
        ),
        Woman(
            (150, 182, 206),
            "full",
            hair="red",
            locks="long",
            seated=True,
            stockings=(240, 236, 226),
        ),
        Man((150, 92, 66), (84, 88, 100), hat="straw", seated=True, hair="fair"),
        Woman(
            (214, 120, 132),
            "full",
            hair="black",
            locks="plaits",
            seated=True,
            stockings=(240, 236, 226),
        ),
    )
    for k, (u, v) in enumerate(((1.7, -0.75), (1.75, 0.0), (1.65, 0.75), (2.4, -0.4), (2.4, 0.45))):
        with s.placed(u, v, 0.02, 180 - 8 * v):
            child(
                s,
                lambda one_, who=looks[(k + look) % 5]: (
                    man(one_, who) if isinstance(who, Man) else woman(one_, who)
                ),
                0.62,
            )


def balloon_seller(s: Scene, look: int = 0) -> None:
    """A man with a bunch of balloons over his head and a child reaching for one."""
    who = Man(
        (132, 88, 70),
        (84, 78, 74),
        hat="bowler",
        hat_colour=(64, 54, 50),
        right=(0.22, 0.04, 0.02),
        left=HANGING,
        waistcoat=(206, 170, 92),
    )
    hands = man(s, who)
    u, v, z = hands["right"]
    colours: tuple[RGB, ...] = (
        (206, 52, 52),
        (240, 198, 70),
        (74, 122, 176),
        (118, 166, 92),
        (232, 132, 160),
        (238, 234, 224),
    )
    rng = random.Random(320 + look)
    with s.thin():
        for k in range(11):
            a, far = 2.4 * k, 0.17 * math.sqrt(k)
            top = (
                u + far * math.cos(a),
                v + far * math.sin(a),
                2.62 - 0.12 * far + rng.uniform(-0.12, 0.16),
            )
            s.bar((u, v, z), (top[0], top[1], top[2] - 0.18), 0.01, Paint((120, 112, 104)))
            egg(s, top, (0.15, 0.15, 0.18), Paint(colours[(k + look) % 6]), 9, 6)
    with s.placed(0.95, 0.15, 0, 180):
        girl = Woman(
            (152, 182, 208),
            "full",
            hair="fair",
            locks="plaits",
            hat="straw",
            stockings=(240, 236, 226),
            right=(0.2, 0.02, 0.34),
            left=HANGING,
        )
        child(s, lambda one: woman(one, girl), 0.66)


def pigeons(s: Scene, look: int = 0) -> None:
    """Pigeons pecking about on the stones, two of them fluttering up."""
    rng = random.Random(340 + look)
    for k in range(15):
        a, far = 2.4 * k, 0.34 * math.sqrt(k) + rng.uniform(0, 0.12)
        grey = Paint(
            ((136, 142, 156), (112, 118, 134), (206, 204, 204), (150, 112, 92))[rng.randrange(4)]
        )
        lift = rng.uniform(0.3, 0.8) if k in (4, 9) else 0.0
        with (
            s.placed(far * math.cos(a), far * math.sin(a), lift, rng.uniform(0, 360), scale=1.15),
            s.thin(),
        ):
            egg(s, (0, 0, 0.13), (0.14, 0.075, 0.075), grey, 8, 4)
            egg(s, (-0.15, 0, 0.12), (0.08, 0.04, 0.02), grey.toned(0.8), 6, 3)
            down = k % 3 == 0 and not lift
            head = (0.15, 0.0, 0.06) if down else (0.12, 0.0, 0.25)
            limb(s, ((0.08, 0, 0.16), head), (0.045, 0.035), Paint((92, 118, 116)), 6, True)
            if lift:
                for side in (-1, 1):
                    sheet(
                        s,
                        [
                            (0.07, side * 0.05, 0.17),
                            (-0.07, side * 0.05, 0.17),
                            (-0.1, side * 0.34, 0.3),
                            (0.05, side * 0.36, 0.32),
                        ],
                        grey.toned(1.1),
                    )


def strolling_pair(s: Scene, look: int = 0) -> None:
    """A lady with her parasol and a friend stopped to talk."""
    hands = woman(s, replace(LADY, seated=False, dress=(150, 128, 182), right=CLASPED))
    parasol(s, hands["right"], (236, 226, 210), (160, 136, 190))
    with s.placed(1.15, 0.1, 0, 178):
        woman(
            s,
            replace(
                LADY,
                seated=False,
                dress=(122, 156, 136),
                hat_colour=(240, 232, 214),
                ribbon=(84, 122, 92),
                right=HANGING,
                left=CLASPED,
            ),
        )


# Planting.


def tub(s: Scene, look: int = 0) -> None:
    """A laurel clipped to a ball in a white box, or oleanders in flower."""
    white = Paint((232, 228, 216), Stuff.BOARDS, 0.12)
    s.box((-0.34, 0.34), (-0.34, 0.34), (0.06, 0.66), white, Paint((86, 66, 48)))
    for u, v in itertools.product((-0.32, 0.32), (-0.32, 0.32)):
        s.box((u - 0.05, u + 0.05), (v - 0.05, v + 0.05), (0, 0.74), WHITE)
        ball(s, u, v, 0.79, 0.06, WHITE, 6)
    leaves = Paint((76, 112, 60), Stuff.LEAVES)
    s.bar((0, 0, 0.6), (0, 0, 1.3), 0.06, Paint((104, 82, 60)))
    egg(s, (0, 0, 1.62), (0.5, 0.5, 0.48), leaves, 14, 9)
    if look % 3:
        rng = random.Random(360 + look)
        bloom = Paint(((232, 120, 150), (240, 232, 226))[look % 2])
        for _ in range(26):
            a, t = rng.uniform(0, math.tau), rng.uniform(-0.4, 1.3)
            spot = (
                0.48 * math.cos(a) * math.cos(t),
                0.48 * math.sin(a) * math.cos(t),
                1.62 + 0.46 * math.sin(t),
            )
            ball(s, *spot, 0.065, bloom.toned(rng.uniform(0.92, 1.08)), 5)


def parterre(s: Scene, look: int = 0) -> None:
    """A flower bed on a square: a pattern of blossom inside clipped box, behind iron hoops, a palm
    or a stone urn in its middle."""
    rng = random.Random(380 + look)
    a, b = 1.5, 2.5
    s.box((-a, a), (-b, b), (0, 0.16), PALE, Paint((92, 70, 50), Stuff.EARTH))
    box = Paint((62, 98, 52), Stuff.LEAVES)
    for u0, u1, v0, v1 in (
        (-a + 0.12, a - 0.12, -b + 0.12, -b + 0.34),
        (-a + 0.12, a - 0.12, b - 0.34, b - 0.12),
        (-a + 0.12, -a + 0.34, -b + 0.12, b - 0.12),
        (a - 0.34, a - 0.12, -b + 0.12, b - 0.12),
    ):
        s.box((u0, u1), (v0, v1), (0.16, 0.42), box, box.toned(1.15))
    one, two = (
        ((222, 74, 92), (240, 232, 222)),
        ((246, 206, 84), (166, 104, 182)),
        ((232, 120, 54), (246, 222, 120)),
    )[look % 3]
    green = Paint((86, 126, 62))
    with s.thin():
        for i, j in itertools.product(range(7), range(13)):
            u, v = -a + 0.5 + 0.335 * i, -b + 0.5 + 0.335 * j
            far = math.hypot(u / a, v / b)
            if far < 0.3:
                continue
            bloom = Paint(one if (abs(u) / a + abs(v) / b) % 0.5 < 0.25 else two)
            ball(s, u, v, 0.24, 0.17, green.toned(rng.uniform(0.85, 1.1)), 6)
            for _ in range(3):
                ball(
                    s,
                    u + rng.uniform(-0.12, 0.12),
                    v + rng.uniform(-0.12, 0.12),
                    0.4,
                    0.062,
                    bloom.toned(rng.uniform(0.92, 1.08)),
                    5,
                )
    s.lathe(
        [(0.16, 0.34), (0.3, 0.34), (0.34, 0.18), (0.7, 0.13), (0.86, 0.34), (1.14, 0.44)],
        PALE,
        Paint((92, 136, 70)),
        sides=14,
    )
    for k in range(14):
        c, far = 2.4 * k, 0.09 * math.sqrt(k)
        ball(
            s,
            far * math.cos(c),
            far * math.sin(c),
            1.3 - far * 0.3,
            0.11,
            Paint(one).toned(rng.uniform(0.9, 1.1)),
            6,
        )


def grate(s: Scene, look: int = 0) -> None:
    """The iron grate round the foot of a tree in the paving."""
    with s.lying():
        s.face(
            [
                (-0.75, -0.75, 0.004),
                (0.75, -0.75, 0.004),
                (0.75, 0.75, 0.004),
                (-0.75, 0.75, 0.004),
            ],
            Paint((74, 76, 74)),
            (0, 0, 1),
        )
        for far in (0.6, 0.45, 0.3):
            loft(
                s,
                [
                    ring((0, 0, 0.008), (far, far), 16),
                    ring((0, 0, 0.008), (far - 0.05, far - 0.05), 16),
                ],
                Paint((40, 42, 40)),
            )
        s.face(ring((0, 0, 0.012), (0.24, 0.24), 10), Paint((98, 76, 54)), (0, 0, 1))


def trough(s: Scene, look: int = 0) -> None:
    """A granite drinking trough for horses with a lamp over its post."""
    s.box((-0.45, 0.45), (-1.5, 1.5), (0.0, 0.12), GRANITE.toned(0.85))
    s.box((-0.36, 0.36), (-1.35, 1.35), (0.12, 0.72), GRANITE, GRANITE.toned(1.12))
    s.face(
        [(-0.26, -1.24, 0.725), (0.26, -1.24, 0.725), (0.26, 1.24, 0.725), (-0.26, 1.24, 0.725)],
        Paint((108, 142, 156)),
        (0, 0, 1),
    )
    panel(
        s,
        [(0.361, -0.7, 0.3), (0.361, 0.7, 0.3), (0.361, 0.7, 0.58), (0.361, -0.7, 0.58)],
        GRANITE.toned(1.2),
        (1, 0, 0),
    )


def candelabra(s: Scene, look: int = 0) -> None:
    """A tall cast-iron lamp with four lanterns round a fifth, on a stone foot."""
    glass = Paint((250, 232, 172))
    s.lathe([(0, 0.7), (0.16, 0.7)], PALE.toned(0.92), PALE, sides=8)
    s.lathe(
        [
            (0.16, 0.46),
            (0.5, 0.42),
            (0.6, 0.24),
            (1.2, 0.16),
            (1.3, 0.22),
            (1.4, 0.11),
            (4.0, 0.075),
        ],
        GREEN.toned(0.8),
        sides=10,
    )
    with s.thin():
        for k in range(5):
            a = math.tau * k / 4
            far, foot = (0.95, 3.95) if k < 4 else (0.0, 4.35)
            u, v = far * math.cos(a), far * math.sin(a)
            if far:
                limb(
                    s,
                    ((0, 0, 3.3), (u * 0.6, v * 0.6, 3.25), (u, v, foot)),
                    (0.04, 0.035, 0.03),
                    GREEN.toned(0.8),
                    6,
                )
            s.lathe([(foot, 0.11), (foot + 0.42, 0.2)], glass, at=(u, v), sides=6)
            s.lathe(
                [(foot + 0.42, 0.25), (foot + 0.58, 0.1), (foot + 0.7, 0.03)],
                GREEN.toned(0.75),
                at=(u, v),
                sides=6,
            )
