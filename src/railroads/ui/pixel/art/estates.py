"""Estates at the head of their groves (railroads.ui.building_spots), their wings along the
edges of the hex (railroads.ui.pixel.art.yards), built like models on a layout and measured in
metres by the house (parts.METRE): a fruit farm with a red-roofed farmhouse, a pear trained flat
on its gable, a tarred fruit store, a brick dovecote, a cider press and crates of apples; a
coffee estate with its planter's house, pulping house and drying terraces; and a rubber estate
with its tapper's shed and smokehouse."""

import math
import random

from railroads.ui.pixel.art import grounds
from railroads.ui.pixel.art.farms import _floored
from railroads.ui.pixel.art.furs_and_cocoa import (
    _cast,
    _disc,
    _end_on_roof,
    _foliage,
    _gable_roof,
    _oval_glaze,
)
from railroads.ui.pixel.art.homes import (
    Face,
    Frame,
    Slope,
    Wall,
    _boarding,
    _brickwork,
    _caps,
    _casement,
    _door,
    _hall,
    _hood,
    _ledge,
    _pane,
    _rod,
    _roof_plane,
    _rubble,
    _shadow,
    _stack,
)
from railroads.ui.pixel.art.painter import RGB, Painter, Sprite, shade
from railroads.ui.pixel.art.parts import METRE, _bar, _turned
from railroads.ui.pixel.art.yards import (
    INSET,
    LEFT_WING,
    RIGHT_WING,
    SITE,
    by_left,
    by_right,
    clear_of,
    left_wing,
    right_wing,
    standing,
    yard,
)

M = METRE
CAST: RGB = (24, 22, 30)
WHITE: RGB = (242, 240, 232)
OAK: RGB = (112, 82, 54)
IRON: RGB = (64, 62, 62)

CREAM: RGB = (238, 226, 198)
ROOF_RED: RGB = (178, 72, 52)
STORE_RED: RGB = (164, 76, 58)
ORCHARD_GREEN: RGB = (88, 132, 66)
TAR: RGB = (60, 58, 56)
PLINTH_BRICK: RGB = (156, 80, 60)
CRATE: RGB = (182, 146, 98)
WICKER: RGB = (178, 136, 80)
APPLES: tuple[RGB, ...] = ((196, 44, 38), (216, 72, 46), (150, 184, 68), (178, 38, 40))
PEAR: RGB = (214, 198, 86)
APPLE_LEAVES: tuple[RGB, RGB, RGB] = ((42, 80, 38), (66, 112, 50), (110, 152, 72))
POMACE: RGB = (132, 94, 52)
STRAW: RGB = (226, 202, 128)
CIDER: RGB = (206, 146, 52)


def _worn(p: Painter, outline: list[tuple[float, float]], seed: int) -> None:
    """Earth trodden bare over the ground inside `outline` (u, v), frayed into the grass."""
    grounds.lay_ground(p, SITE, outline, "earth", fray=0.7, seed=seed)


def _crate(p: Painter, f: Frame, u: float, v: float, z: float, fruit: RGB) -> None:
    """A slatted crate 0.6 by 0.45 m and a third of a metre high with its left corner at (u, v),
    standing `z` up, heaped with `fruit`."""
    long, deep, high = 0.6, 0.45, 0.32
    lit, side = _hall(p, f, (u, u + long, v, v + deep), z, z + high, CRATE, shade(fruit, 0.7))
    for face, width in ((lit, long), (side, deep)):
        _rod(
            p, face, (0.02, z + high * 0.5), (width - 0.02, z + high * 0.5), 0.04, shade(CRATE, 0.6)
        )
    for du, dv, k in ((0.15, 0.12, 1.0), (0.42, 0.14, 0.86), (0.28, 0.3, 1.18), (0.12, 0.34, 0.9)):
        x, y = f.at(u + du, v + dv, z + high + 0.06)
        r = 0.11 * M
        p.blob(x - r, y - r * 0.8, x + r, y + r * 0.8, shade(fruit, k))


def _crates(
    p: Painter, f: Frame, stacks: list[tuple[float, float, int]], rng: random.Random
) -> None:
    """Stacks of crates of apples and pears, `count` high at each (u, v, count), back to front."""
    for u, v, count in sorted(stacks, key=lambda s: s[0] - s[1]):
        for k in range(count):
            fruit = rng.choice((*APPLES, PEAR))
            _crate(p, f, u + rng.uniform(-0.04, 0.04), v, k * 0.33, fruit)


def _basket(p: Painter, f: Frame, u: float, v: float, fruit: RGB) -> None:
    """A round picking basket 0.6 m across with a bow handle, heaped with `fruit`."""
    x, y = f.at(u, v)
    _turned(p, x, y, [(0, 0.24 * M), (0.36 * M, 0.3 * M)], WICKER)
    for dx, dy, k in ((-0.12, -0.42, 1.0), (0.1, -0.44, 0.85), (0.0, -0.5, 1.2)):
        r = 0.12 * M
        p.blob(x + dx * M - r, y + dy * M - r, x + dx * M + r, y + dy * M + r, shade(fruit, k))
    p.line(
        [(x - 0.28 * M, y - 0.4 * M), (x, y - 0.78 * M), (x + 0.28 * M, y - 0.4 * M)],
        shade(WICKER, 0.7),
    )


def _orchard_ladder(p: Painter, face: Face, s: float, tall: float, out: float) -> None:
    """A tall picking ladder leant on a wall at `s` along it, splayed wide at its foot `out`
    from the wall and narrowing to its top `tall` up, with a rung every 0.3 m."""
    wood = (196, 162, 108)
    feet = [face.at(s - 0.35, 0, out), face.at(s + 0.35, 0, out)]
    heads = [face.at(s - 0.1, tall, 0.12), face.at(s + 0.1, tall, 0.12)]
    for foot, head in zip(feet, heads, strict=True):
        _bar(p, foot, head, 0.07 * M, face.tone(wood))
    rungs = int(tall / 0.32)
    for k in range(1, rungs):
        t = k / rungs
        a = feet[0][0] + (heads[0][0] - feet[0][0]) * t, feet[0][1] + (heads[0][1] - feet[0][1]) * t
        b = feet[1][0] + (heads[1][0] - feet[1][0]) * t, feet[1][1] + (heads[1][1] - feet[1][1]) * t
        _bar(p, a, b, 0.04 * M, face.tone(wood, 0.8))


def _espalier(
    p: Painter, face: Face, s: float, width: float, tiers: int, rng: random.Random
) -> None:
    """A pear tree trained flat against a wall at `s` along it: a straight stem and `tiers` of
    level arms `width` across, each in leaf and hung with ripe pears."""
    bark, o = (92, 70, 50), 0.1
    top = 0.9 + 0.7 * (tiers - 1)
    _rod(p, face, (s, 0), (s, top + 0.3), 0.12, bark, o)
    for k in range(tiers):
        z = 0.9 + 0.7 * k
        for side in (-1, 1):
            end = s + side * width / 2
            _rod(p, face, (s, z - 0.1), (s + side * 0.25, z), 0.08, bark, o)
            _rod(p, face, (s + side * 0.25, z), (end, z), 0.07, bark, o)
            steps = int(width / 2 / 0.16)
            for i in range(steps + 1):
                ls = s + side * (0.2 + i * 0.16)
                if abs(ls - s) > width / 2:
                    break
                x, y = face.at(ls, z + rng.uniform(0.04, 0.16), o + 0.06)
                tone = rng.choice(APPLE_LEAVES)
                r = 0.13 * M
                p.blob(x - r, y - r * 0.7, x + r, y + r * 0.7, face.tone(tone, 1.05))
            for i in range(2):
                ps = s + side * (0.5 + i * 0.6 + rng.uniform(0, 0.2))
                if abs(ps - s) < width / 2:
                    x, y = face.at(ps, z - 0.16, o + 0.1)
                    p.blob(
                        x - 0.1 * M, y - 0.14 * M, x + 0.1 * M, y + 0.1 * M, face.tone(PEAR, 1.1)
                    )
    x, y = face.at(s, top + 0.45, o + 0.06)
    p.blob(x - 0.2 * M, y - 0.2 * M, x + 0.2 * M, y + 0.1 * M, face.tone(APPLE_LEAVES[1]))


def _fruit_farmhouse(
    p: Painter, f: Frame, u: float, v: float, rng: random.Random, turn: float = 0.0
) -> None:
    """The fruit grower's house 6.5 by 9 m, two storeys of cream limewash on a brick plinth, its
    front with white sashes and an orchard-green door under a tiled hood turned to the yard, a
    steep roof of red plain tiles running back from its gable, a brick stack at each end of its
    ridge, and a pear trained flat over the gable."""
    long, deep, high, rise = 6.5, 9.0, 5.6, 3.4
    g = Frame(*f.at(u, v), f.turn + turn)
    _cast(p, g, (0, long, 0, deep), high + rise * 0.6)
    gable, front = _hall(p, g, (0, long, 0, deep), 0, high, CREAM)
    for face, width in ((gable, long), (front, deep)):
        _pane(p, face, 0, width, 0, 0.6, PLINTH_BRICK)
        _brickwork(p, Wall(face, width, 0.6), 0, 0.6, PLINTH_BRICK, rng)
        _ledge(p, face, 0, width, 0.62, 0.06, 0.06, WHITE)
        for _ in range(int(width * 1.6)):
            s, z = rng.uniform(0.3, width - 0.4), rng.uniform(1.4, high - 0.3)
            _pane(p, face, s, s + 0.06, z - rng.uniform(0.4, 1.0), z, CREAM, k=0.93)
    door = 4.5
    for s in (1.4, 3.0, 6.0, 7.6):
        _casement(p, front, s, 1.2, 2.7, 0.85, CREAM, WHITE, bars="sash")
    for s in (1.4, 3.0, door, 6.0, 7.6):
        _casement(p, front, s, 3.6, 4.95, 0.85, CREAM, WHITE, bars="sash")
    _door(p, front, door, 1.0, 0.62, 2.1, CREAM, ORCHARD_GREEN, WHITE)
    _hood(p, front, door, 2.95, ROOF_RED, WHITE)
    _casement(p, gable, 1.3, 3.6, 4.95, 0.85, CREAM, WHITE, bars="sash")
    _espalier(p, gable, 3.7, 4.2, 4, rng)

    def loft(wall: Wall) -> None:
        _casement(p, wall.face, long / 2, high + 0.6, high + 1.7, 0.7, CREAM, WHITE, bars="cross")

    roof = _end_on_roof(
        p,
        g,
        long,
        deep,
        high,
        rise,
        ROOF_RED,
        "plain",
        CREAM,
        rng,
        eave=0.4,
        verge=0.3,
        dress_gable=loft,
        board=WHITE,
    )
    _shadow(p, front, 0, deep, high - 0.5, high, 0.28)
    for v0 in (0.6, deep - 1.3):
        _stack(
            p,
            g,
            roof,
            (long / 2 - 0.35, long / 2 + 0.35, v0, v0 + 0.7),
            high + rise + 1.0,
            PLINTH_BRICK,
            pots=2,
        )


def _fruit_store(
    p: Painter, f: Frame, u: float, v: float, rng: random.Random, turn: float = 0.0
) -> None:
    """The fruit store 11 by 6 m: tarred weatherboards on a brick plinth, louvred vents to keep
    the apples cool, its wide doors folded back white on a floor stacked with crates, a loft
    door and hoist beam in its gable, under a weathered roof of red tiles."""
    long, deep, high, rise = 11.0, 6.0, 3.8, 3.4
    g = Frame(*f.at(u, v), f.turn + turn)
    _cast(p, g, (0, long, 0, deep), high + rise * 0.6)
    lit, side = _hall(p, g, (0, long, 0, deep), 0, high, TAR)
    for face, width in ((lit, long), (side, deep)):
        _pane(p, face, 0, width, 0, 0.45, PLINTH_BRICK)
        _brickwork(p, Wall(face, width, 0.45), 0, 0.45, PLINTH_BRICK, rng)
        _boarding(p, Wall(face, width, high), 0.45, high, TAR, rng)
        for s0, s1 in ((0, 0.14), (width - 0.14, width)):
            _pane(p, face, s0, s1, 0.45, high, WHITE, k=0.9)
    d0, d1 = 4.0, 6.8
    _pane(p, lit, d0, d1, 0, 3.0, (40, 32, 28))
    _pane(p, lit, d0, d1, 0, 0.04, (88, 70, 52))
    inside = Face(g, d0, 1.2, True)
    for s, k in ((0.3, 3), (0.95, 4), (1.6, 3), (2.25, 2)):
        for level in range(k):
            x0 = inside.at(s, level * 0.34)
            x1 = inside.at(s + 0.55, level * 0.34 + 0.3)
            p.rect(x0[0], x1[1], x1[0], x0[1], shade(CRATE, 0.55))
            p.blob(
                x0[0] + 0.1, x1[1] - 0.1, x1[0] - 0.1, x1[1] + 0.12, shade(APPLES[level % 3], 0.6)
            )
    for edge, sign in ((d0, -1), (d1, 1)):
        a, b = (edge + sign * 1.4, edge) if sign < 0 else (edge, edge + 1.4)
        _pane(p, lit, a, b, 0.1, 3.0, WHITE, 0.05)
        _rod(p, lit, (a + 0.08, 0.5), (b - 0.08, 2.6), 0.1, shade(WHITE, 0.78), 0.06)
        for z in (0.5, 2.6):
            _rod(p, lit, (a + 0.05, z), (b - 0.05, z), 0.12, shade(WHITE, 0.84), 0.06)
    _rod(p, lit, (d0 - 0.1, 3.05), (d1 + 0.1, 3.05), 0.16, WHITE)
    for s in (1.4, 9.4):
        _pane(p, lit, s - 0.5, s + 0.5, 2.2, 3.2, WHITE)
        for k in range(5):
            z = 2.3 + k * 0.18
            _rod(p, lit, (s - 0.42, z), (s + 0.42, z + 0.04), 0.07, shade(WHITE, 0.62))
    _pane(p, side, 2.4, 3.6, 0.9, 2.0, WHITE)
    for k in range(5):
        _rod(p, side, (2.48, 1.0 + k * 0.2), (3.52, 1.04 + k * 0.2), 0.07, shade(WHITE, 0.6))

    def hayloft(wall: Wall) -> None:
        face = wall.face
        _pane(p, face, deep / 2 - 0.6, deep / 2 + 0.6, high + 0.2, high + 1.6, WHITE)
        _pane(p, face, deep / 2 - 0.5, deep / 2 + 0.5, high + 0.25, high + 1.5, (44, 36, 30))
        _rod(p, face, (deep / 2, high + 2.2), (deep / 2, high + 2.2), 0.2, OAK, 0.9)
        _bar(
            p,
            face.at(deep / 2, high + 2.2),
            face.at(deep / 2, high + 2.2, 1.0),
            0.16 * M,
            face.tone(OAK),
        )
        _bar(
            p,
            face.at(deep / 2, high + 2.15, 0.9),
            face.at(deep / 2, high + 0.8, 0.9),
            0.03 * M,
            (70, 66, 60),
        )

    _gable_roof(
        p,
        g,
        long,
        deep,
        high,
        rise,
        STORE_RED,
        "plain",
        TAR,
        rng,
        eave=0.35,
        verge=0.25,
        dress_gable=hayloft,
        board=WHITE,
    )
    _shadow(p, lit, 0, long, high - 0.45, high, 0.3)
    for s, tall in ((8.2, 3.6), (9.6, 3.2)):
        _orchard_ladder(p, lit, s, tall, 1.1)


def _front_garden(
    p: Painter, face: Face, s0: float, s1: float, out: float, gate: float, rng: random.Random
) -> None:
    """A front garden along a wall from `s0` to `s1` along it: beds of flowers at its foot and
    a white picket fence `out` from it, turning back to the wall at both ends, with a gap for the
    path at `gate` along it."""
    flowers = ((214, 52, 60), (238, 186, 60), (236, 232, 222), (178, 102, 184), (232, 120, 150))
    leaf = APPLE_LEAVES
    for s in [s0 + 0.2 + 0.28 * k for k in range(int((s1 - s0 - 0.4) / 0.28) + 1)]:
        if abs(s - gate) < 0.7:
            continue
        for o in (0.35, out - 0.35):
            x, y = face.at(s + rng.uniform(-0.08, 0.08), 0, o)
            r = 0.22 * M
            p.blob(x - r, y - r * 1.2, x + r, y + r * 0.3, face.tone(rng.choice(leaf)))
            if rng.random() < 0.8:
                c = rng.choice(flowers)
                p.blob(x - r * 0.5, y - r * 1.1, x + r * 0.4, y - r * 0.3, c)
    for a, b in ((s0, gate - 0.55), (gate + 0.55, s1)):
        s = a
        while s <= b + 0.01:
            _rod(p, face, (s, 0), (s, 0.85), 0.045, WHITE, out)
            s += 0.24
        for z in (0.25, 0.65):
            _rod(p, face, (a, z), (b, z), 0.04, shade(WHITE, 0.86), out)
    for end in (s0, s1):
        if face.lit:
            side = Face(face.frame, *face.ground(end, out), False)
        else:
            side = Face(face.frame, *face.ground(end, 0), True)
        o = 0.0
        while o <= out - 0.1:
            _rod(p, side, (o, 0), (o, 0.85), 0.045, WHITE)
            o += 0.24
        for z in (0.25, 0.65):
            _rod(p, side, (0, z), (out, z), 0.04, shade(WHITE, 0.86))


def _cider_press(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A cider press of oak with its left corner at (u, v): a heavy bed 1.6 m square with a lip
    and a spout, a cheese of pomace and straw stacked on it under a pressing board, two posts
    and a head beam holding the iron screw with its bar, a tub catching the cider at the spout
    and a heap of spent pomace."""
    g = f.moved(u, v)
    _cast(p, g, (0, 1.6, 0, 1.6), 2.6)
    _hall(p, g, (0, 1.6, 0, 1.6), 0, 0.7, OAK, shade(OAK, 1.12))
    _hall(p, g, (0.05, 1.55, 0.05, 1.55), 0.7, 0.78, shade(OAK, 0.9), shade(CIDER, 0.72))
    z = 0.78
    for k in range(6):
        straw = k % 2 == 0
        grow = 0.12 if straw else 0.0
        top = z + (0.08 if straw else 0.12)
        _hall(
            p,
            g,
            (0.25 - grow, 1.35 + grow, 0.25 - grow, 1.35 + grow),
            z,
            top,
            STRAW if straw else POMACE,
            shade(STRAW if straw else POMACE, 1.12),
        )
        z = top
    _hall(p, g, (0.15, 1.45, 0.15, 1.45), z, z + 0.14, shade(OAK, 1.1), shade(OAK, 1.25))
    for v0 in (-0.05, 1.5):
        _hall(p, g, (0.65, 0.95, v0, v0 + 0.3), 0, 2.7, OAK, shade(OAK, 1.15))
    _hall(p, g, (0.6, 1.0, -0.15, 1.95), 2.45, 2.8, shade(OAK, 1.05), shade(OAK, 1.2))
    sx, sy = g.at(0.8, 0.8, 2.45)
    bx, by = g.at(0.8, 0.8, z + 0.14)
    _bar(p, (sx, sy), (bx, by), 0.12 * M, IRON)
    for k in range(5):
        y = sy + (by - sy) * (k + 0.5) / 5
        p.line([(sx - 0.08 * M, y), (sx + 0.08 * M, y + 0.06 * M)], shade(IRON, 1.5))
    cx, cy = g.at(0.8, 0.8, z + 0.6)
    _bar(p, (cx - 0.9 * M, cy + 0.3 * M), (cx + 0.9 * M, cy - 0.3 * M), 0.08 * M, shade(OAK, 1.2))
    spout = g.at(0.8, -0.05, 0.62)
    p.line([spout, (spout[0] - 0.15 * M, spout[1] + 0.25 * M)], shade(CIDER, 0.8))
    tx, ty = g.at(0.6, -0.75)
    _turned(p, tx, ty, [(0, 0.34 * M), (0.42 * M, 0.38 * M)], OAK)
    p.ellipse(
        tx - 0.32 * M, ty - 0.42 * M - 0.14 * M, tx + 0.32 * M, ty - 0.42 * M + 0.14 * M, CIDER
    )
    hx, hy = g.at(2.2, 0.6)
    p.blob(hx - 0.7 * M, hy - 0.45 * M, hx + 0.8 * M, hy + 0.2 * M, shade(POMACE, 0.85))
    p.blob(hx - 0.55 * M, hy - 0.55 * M, hx + 0.3 * M, hy - 0.05 * M, POMACE)
    for _ in range(5):
        x, y = hx + rng.uniform(-0.5, 0.5) * M, hy + rng.uniform(-0.4, 0.05) * M
        p.blob(x - 0.06 * M, y - 0.03 * M, x + 0.06 * M, y + 0.03 * M, shade(STRAW, 0.9))


def _handcart(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A two-wheeled handcart with its left corner at (u, v), its shafts down on the ground
    to the front, loaded with crates of apples."""
    g = f.moved(u, v)
    green = (72, 112, 64)
    bed = (0, 1.8, 0, 1.1)
    _hall(p, g, bed, 0.55, 0.75, green, shade(CRATE, 0.9))
    lit = Face(g, 0, 0, True)
    for s in (0.05, 1.75):
        _rod(p, lit, (s, 0.75), (s, 1.05), 0.06, green)
    _rod(p, lit, (0.05, 1.05), (1.75, 1.05), 0.06, green)
    for k, (du, dv) in enumerate(((0.15, 0.2), (0.85, 0.2), (0.5, 0.55), (0.15, 0.6))):
        _crate(p, g, du, dv, 0.75 + (0.33 if k == 2 else 0), APPLES[k % len(APPLES)])
    for dv in (0.1, 1.0):
        a, b = g.at(-0.1, dv, 0.65), g.at(-1.6, dv, 0.02)
        _bar(p, a, b, 0.07 * M, shade(green, 0.9))
    _disc(p, lit, 0.9, 0.55, 0.55, (96, 70, 48), -0.08)
    _disc(p, lit, 0.9, 0.55, 0.42, shade((96, 70, 48), 1.25), -0.1)
    for k in range(6):
        t = math.pi * k / 6
        _rod(
            p,
            lit,
            (0.9 - 0.42 * math.cos(t), 0.55 - 0.42 * math.sin(t)),
            (0.9 + 0.42 * math.cos(t), 0.55 + 0.42 * math.sin(t)),
            0.04,
            (78, 56, 40),
            -0.12,
        )


def _apple_tree(p: Painter, x: float, y: float, tall: float, rng: random.Random) -> None:
    """An old apple tree `tall` metres high on (x, y): a short leaning trunk forking into a
    broad rounded crown hung all over with red and green apples."""
    m = M
    _oval_glaze(
        p,
        x - 0.45 * tall * m,
        y - 0.15 * tall * m,
        x + 0.6 * tall * m,
        y + 0.18 * tall * m,
        CAST,
        0.26,
    )
    bark = (98, 78, 60)
    fork = 0.32 * tall * m
    _bar(p, (x, y), (x + 0.12 * m, y - fork), 0.32 * m, bark)
    _bar(p, (x - 0.1 * m, y), (x + 0.02 * m, y - fork), 0.1 * m, shade(bark, 1.25))
    for dx in (-0.3, 0.05, 0.3):
        _bar(p, (x + 0.12 * m, y - fork), (x + dx * tall * m, y - 0.55 * tall * m), 0.14 * m, bark)
    cx, cy = x + 0.05 * tall * m, y - 0.64 * tall * m
    rx, ry = 0.56 * tall * m, 0.36 * tall * m
    _foliage(p, cx, cy, rx, ry, APPLE_LEAVES, 0.36 * m, rng, int(tall * 18))
    for _ in range(int(tall * 5)):
        t = rng.uniform(0.1, math.pi - 0.1)
        r = math.sqrt(rng.uniform(0.15, 1.0))
        ax, ay = (
            cx + rx * 0.9 * r * math.cos(t) * rng.choice((-1, 1)),
            cy + ry * 0.85 * r * math.sin(t) * rng.choice((1, 1, -0.6)),
        )
        colour = rng.choice(APPLES)
        s = 0.17 * m
        p.blob(ax - s, ay - s, ax + s, ay + s, colour)
        p.blob(ax - s * 0.7, ay - s * 0.8, ax - s * 0.1, ay - s * 0.2, shade(colour, 1.4))


DOVE: RGB = (236, 236, 228)


def _dovecote(
    p: Painter, f: Frame, u: float, v: float, rng: random.Random, turn: float = 0.0
) -> None:
    """A dovecote 2.6 m square and 5 m to its eaves, of the red brick of the house's plinth under
    a pyramid of red plain tiles crowned by a little white lantern where the doves fly in, rows
    of nesting holes up its walls with a stone ledge under each, and white doves sitting on the
    ledges."""
    side, high, rise, eave = 2.6, 5.0, 1.7, 0.3
    g = Frame(*f.at(u, v), f.turn + turn)
    _cast(p, g, (0, side, 0, side), high + rise)
    lit, shaded = _hall(p, g, (0, side, 0, side), 0, high, PLINTH_BRICK)
    for face in (lit, shaded):
        _brickwork(p, Wall(face, side, high), 0, high, PLINTH_BRICK, rng)
        for z in (3.1, 4.0):
            for s in (0.5, 1.1, 1.7, 2.3):
                _pane(p, face, s - 0.12, s + 0.12, z, z + 0.32, (34, 28, 26))
            _ledge(p, face, 0.2, side - 0.2, z - 0.04, 0.05, 0.1, (176, 160, 140))
    _pane(p, lit, 0.9, 1.7, 0, 1.7, OAK)
    _pane(p, lit, 0.95, 1.65, 0.05, 1.62, shade(OAK, 1.12))
    k = rise / (side / 2)
    ze = high - eave * k
    run, reach = side + 2 * eave, side / 2 + eave
    hips = ((0.0, 0.0), (reach, reach), (run - reach, reach), (run, 0.0))
    ends = ((0.0, 0.0), (reach, reach), (run, 0.0))
    front = Slope((-eave, -eave, ze), (1, 0), (0, 1), k, run, hips)
    right = Slope((side + eave, -eave, ze), (0, 1), (-1, 0), k, run, ends)
    _roof_plane(p, g, right, shade(ROOF_RED, 0.8), "plain", rng)
    _roof_plane(p, g, front, ROOF_RED, "plain", rng)
    _caps(p, g, front, shade(ROOF_RED, 0.9))
    _caps(p, g, right, shade(ROOF_RED, 0.72))
    c0, c1, base = side / 2 - 0.3, side / 2 + 0.3, high + rise - 0.5
    lantern, _ = _hall(p, g, (c0, c1, c0, c1), base, base + 0.55, WHITE)
    _pane(p, lantern, 0.15, 0.45, base + 0.12, base + 0.42, (34, 28, 26))
    tip = g.at(side / 2, side / 2, base + 1.0)
    p.polygon(
        [g.at(c0 - 0.1, c0 - 0.1, base + 0.55), g.at(c1 + 0.1, c0 - 0.1, base + 0.55), tip],
        ROOF_RED,
    )
    p.polygon(
        [g.at(c1 + 0.1, c0 - 0.1, base + 0.55), g.at(c1 + 0.1, c1 + 0.1, base + 0.55), tip],
        shade(ROOF_RED, 0.8),
    )
    for face, s, z in ((lit, 0.7, 3.1), (lit, 1.9, 4.0), (shaded, 1.2, 3.1), (shaded, 2.0, 4.0)):
        x, y = face.at(s, z - 0.02, 0.12)
        p.blob(x - 0.15 * M, y - 0.17 * M, x + 0.11 * M, y, DOVE)
        p.blob(x + 0.04 * M, y - 0.27 * M, x + 0.16 * M, y - 0.13 * M, DOVE)
        p.blob(x - 0.15 * M, y - 0.08 * M, x - 0.02 * M, y, shade(DOVE, 0.8))


def orchard() -> Sprite:
    """A fruit farm round a yard open to its orchard: in the corner the farmhouse, two storeys
    of cream limewash under a steep roof of red tiles with a pear trained flat over its gable
    and a front garden behind a white picket fence, and a brick dovecote beyond it with doves
    on its ledges; along the other edge a long fruit store of tarred
    weatherboards with its white doors folded back on stacked crates and picking ladders leant
    on it; in the yard a cider press with a cheese of pomace and straw under its screw and a
    tub of cider at its spout, stacks of crates of red and green apples and yellow pears, a
    handcart of them and baskets, and an old apple tree in fruit at either end."""
    rng = random.Random(1850)
    p = Painter(64, 46, (32, 30))
    f = SITE
    trodden = ((-1, 9), (1.5, 9), (9.5, 11.5), (10, 13.5), (3, 15.3), (-0.5, 15.3), (-2, 11))
    _worn(p, [yard(x, y) for x, y in trodden], 3)
    _apple_tree(p, *f.at(*by_left(16.0, 2.5)), 5.5, rng)
    _dovecote(p, standing(by_left(13.6, 0.8), LEFT_WING), 0, 0, rng)
    house = standing(left_wing(9.0), LEFT_WING)
    _fruit_farmhouse(p, house, 0, 0, rng)
    _front_garden(p, Face(house, 6.5, 0, False), 0.4, 6.8, 1.6, 4.5, rng)
    _fruit_store(p, f, *right_wing(6.0, clear_of(6.5) + 1.0), rng, RIGHT_WING)
    _crates(
        p,
        standing(by_right(10.0, 6.0), RIGHT_WING),
        [
            (0.0, -0.9, 3),
            (0.7, -0.9, 3),
            (1.4, -0.9, 2),
            (0.0, -1.5, 2),
            (0.7, -1.5, 3),
            (0.3, -2.2, 1),
            (6.4, -1.1, 2),
            (7.1, -1.1, 1),
        ],
        rng,
    )
    _cider_press(p, standing(yard(-7.0, 11.5), LEFT_WING), 0, 0, rng)
    _handcart(p, standing(yard(4.5, 13.0), RIGHT_WING), 0, 0, rng)
    for (x, y), fruit in zip(
        ((-4.4, 13.2), (-3.8, 13.6), (7.5, 14.0)), (APPLES[0], PEAR, APPLES[2]), strict=True
    ):
        _basket(p, f, *yard(x, y), fruit)
    _apple_tree(p, *f.at(*by_right(22.0, 3.0)), 6.0, rng)
    return p.sprite()


LIMEWASH: RGB = (244, 240, 230)
COFFEE: RGB = (84, 54, 38)
PANTILE: RGB = (180, 88, 58)
TERRACE_BRICK: RGB = (172, 96, 66)
CHERRY: RGB = (178, 40, 38)
DRYING: RGB = (116, 56, 42)
DRIED: RGB = (62, 42, 34)
PARCHMENT: RGB = (218, 198, 150)
JUTE: RGB = (196, 170, 122)
TARP: RGB = (70, 78, 70)
FLUME: RGB = (124, 96, 66)
WATER: RGB = (110, 160, 196)
PULPER: RGB = (58, 88, 72)
PALM_TRUNK: RGB = (176, 172, 160)
CROWNSHAFT: RGB = (92, 140, 70)
PALM_FROND: tuple[RGB, RGB] = ((60, 112, 52), (112, 162, 78))


def _planters_house(
    p: Painter, f: Frame, u: float, v: float, rng: random.Random, turn: float = 0.0
) -> None:
    """The planter's house 12 by 7 m, two storeys limewashed white on a fieldstone plinth,
    every window and door framed in coffee brown, tall windows upstairs opening onto little iron
    balconies, a double door up two steps under a balcony, a cornice under the eaves and a roof
    of red pantiles with a round window in its gable."""
    long, deep, high, rise = 12.0, 7.0, 6.6, 3.0
    g = Frame(*f.at(u, v), f.turn + turn)
    _cast(p, g, (0, long, 0, deep), high + rise * 0.6)
    lit, side = _hall(p, g, (0, long, 0, deep), 0, high, LIMEWASH)
    for face, width in ((lit, long), (side, deep)):
        _pane(p, face, 0, width, 0, 0.7, (150, 142, 128))
        for _ in range(int(width * 2.5)):
            s, z = rng.uniform(0.1, width - 0.5), rng.uniform(0.05, 0.5)
            _pane(
                p,
                face,
                s,
                s + rng.uniform(0.25, 0.5),
                z,
                z + 0.16,
                (150, 142, 128),
                k=rng.choice((0.85, 1.1)),
            )
        _ledge(p, face, 0, width, 0.72, 0.08, 0.08, LIMEWASH)
        for s0, s1 in ((0, 0.35), (width - 0.35, width)):
            _pane(p, face, s0, s1, 0.7, high, LIMEWASH, k=0.94)
        _ledge(p, face, -0.05, width + 0.05, 3.55, 0.08, 0.12, LIMEWASH)
        _ledge(p, face, -0.1, width + 0.1, high, 0.2, 0.3, LIMEWASH)
        _pane(p, face, 0, width, high - 0.3, high - 0.26, COFFEE, k=0.8)
    door = 6.0
    for s in (1.5, 3.6, 8.4, 10.5):
        _casement(p, lit, s, 1.3, 2.9, 1.0, LIMEWASH, COFFEE, bars="transom", shutters=COFFEE)
    for s in (1.5, 3.6, door, 8.4, 10.5):
        _casement(p, lit, s, 3.9, 5.9, 1.0, LIMEWASH, COFFEE, bars="transom", sill=None)
        _balcony(p, lit, s, 3.9, 1.5)
    _door(p, lit, door, 1.5, 0.7, 2.5, LIMEWASH, COFFEE, LIMEWASH, planks=True)
    for k in range(2):
        out = 0.9 - 0.4 * k
        _hall(
            p,
            g,
            lit.jut(door - 1.1, door + 1.1, out),
            0,
            0.35 * (k + 1),
            (176, 170, 156),
            (196, 190, 176),
        )
    for s in (1.6, 5.4):
        _casement(p, side, s, 1.3, 2.9, 1.0, LIMEWASH, COFFEE, bars="transom", shutters=COFFEE)
        _casement(p, side, s, 3.9, 5.9, 1.0, LIMEWASH, COFFEE, bars="transom")

    def oculus(wall: Wall) -> None:
        _disc(p, wall.face, deep / 2, high + 1.1, 0.5, COFFEE)
        _disc(p, wall.face, deep / 2, high + 1.1, 0.36, shade((58, 70, 92), 1.2))

    _gable_roof(
        p,
        g,
        long,
        deep,
        high + 0.1,
        rise,
        PANTILE,
        "pantile",
        LIMEWASH,
        rng,
        eave=0.6,
        verge=0.35,
        dress_gable=oculus,
        board=LIMEWASH,
    )
    _shadow(p, lit, 0, long, high - 0.9, high - 0.3, 0.3)


def _balcony(p: Painter, face: Face, s: float, z: float, wide: float) -> None:
    """A little iron balcony 0.6 m deep under a window `wide` across at `s` along a wall, its
    slab `z` up, railed in black on its three sides."""
    s0, s1, out = s - wide / 2, s + wide / 2, 0.6
    _ledge(p, face, s0, s1, z, out, 0.12, (196, 190, 178))
    iron = (46, 44, 44)
    for k in range(7):
        x = s0 + (s1 - s0) * k / 6
        _rod(p, face, (x, z), (x, z + 0.8), 0.03, iron, out)
    _rod(p, face, (s0, z + 0.8), (s1, z + 0.8), 0.05, iron, out)
    _rod(p, face, (s0, z + 0.4), (s1, z + 0.4), 0.03, iron, out)
    end = s1 if face.lit else s0
    for o in (0.2, 0.4):
        _rod(p, face, (end, z), (end, z + 0.8), 0.03, iron, o)
    _bar(p, face.at(end, z + 0.8, 0), face.at(end, z + 0.8, out), 0.05 * M, iron)


def _terrace(
    p: Painter,
    f: Frame,
    ground: tuple[float, float, float, float],
    rows: tuple[RGB, ...],
    rng: random.Random,
) -> None:
    """A terreiro, a drying terrace of pale paving on `ground` (u0, u1, v0, v1) inside a low
    brick kerb, with the coffee raked out over it in long ridges of `rows`, back to front, each
    with a thin spread of it beside it furrowed by the rake."""
    u0, u1, v0, v1 = ground
    a = f.at
    _floored(p, [a(u0, v0), a(u1, v0), a(u1, v1), a(u0, v1)], "flagstones", seed=7)
    kerb, high, brick = 0.18, 0.12, (186, 132, 104)
    _hall(p, f, (u0, u1, v1 - kerb, v1), 0, high, brick, shade(brick, 1.1))
    _hall(p, f, (u0, u0 + kerb, v0, v1), 0, high, brick, shade(brick, 1.1))
    count = len(rows)
    step = (v1 - v0 - 2 * kerb) / count
    w0, w1 = u0 + kerb + 0.35, u1 - kerb - 0.35
    for k, colour in enumerate(reversed(rows)):
        vc = v1 - kerb - step * (k + 0.5)
        p.glaze(
            [a(w0, vc - step * 0.36), a(w1, vc - step * 0.36), a(w1, vc + 0.05), a(w0, vc + 0.05)],
            colour,
            0.55,
        )
        for t in (-0.26, -0.14):
            _bar(
                p,
                a(w0 + 0.1, vc + t * step, 0.01),
                a(w1 - 0.1, vc + t * step, 0.01),
                0.03 * M,
                shade(colour, 0.72),
            )
        _bar(p, a(w0, vc, 0.05), a(w1, vc, 0.05), 0.3 * M, shade(colour, 0.86))
        _bar(p, a(w0, vc + 0.05, 0.1), a(w1, vc + 0.05, 0.1), 0.12 * M, shade(colour, 1.2))
        for _ in range(int((u1 - u0) * 2)):
            x, y = a(rng.uniform(w0, w1), vc - rng.uniform(0.05, 0.35) * step, 0.03)
            r = 0.05 * M
            p.blob(x - r, y - r * 0.6, x + r, y + r * 0.6, shade(colour, rng.choice((0.7, 1.3))))
    _hall(p, f, (u0, u1, v0, v0 + kerb), 0, high, brick, shade(brick, 1.1))
    _hall(p, f, (u1 - kerb, u1, v0, v1), 0, high, brick, shade(brick, 1.1))


def _covered_heap(p: Painter, f: Frame, u: float, v: float) -> None:
    """A heap of coffee pulled together on a terrace and covered with a tarpaulin for the
    night, weighted with stones round its hem."""
    x, y = f.at(u, v, 0.2)
    w, h = 1.1 * M, 0.9 * M
    p.polygon(
        [
            (x - w, y),
            (x - w * 0.2, y - h),
            (x + w * 0.25, y - h * 0.95),
            (x + w, y),
            (x, y + w * 0.35),
        ],
        TARP,
        shade(TARP, 0.6),
    )
    p.polygon(
        [(x + w * 0.25, y - h * 0.95), (x + w, y), (x, y + w * 0.35), (x - w * 0.1, y - h * 0.6)],
        shade(TARP, 0.78),
    )
    for t in (-0.8, -0.3, 0.3, 0.8):
        sx, sy = x + w * t, y + w * 0.3 * (1 - abs(t)) + 0.05
        p.blob(sx - 0.12 * M, sy - 0.1 * M, sx + 0.12 * M, sy + 0.06 * M, (150, 146, 136))


def _rodo(p: Painter, f: Frame, u: float, v: float) -> None:
    """A rodo, the long-handled wooden rake that turns the drying coffee, lying on a terrace."""
    wood = (198, 164, 110)
    _bar(p, f.at(u, v - 0.6, 0.25), f.at(u, v + 0.6, 0.25), 0.12 * M, wood)
    _bar(p, f.at(u, v, 0.27), f.at(u + 2.6, v + 0.4, 0.3), 0.06 * M, shade(wood, 0.9))


def _coffee_sacks(p: Painter, f: Frame, u: float, v: float, layers: tuple[int, ...]) -> None:
    """A pile of plump jute sacks of coffee lying in layers of `layers` sacks, each stencilled
    with a coffee-brown band, its left corner at (u, v)."""
    long, high = 0.9, 0.34
    for level, count in enumerate(layers):
        for k in range(count):
            su = u + level * 0.45 + k * (long + 0.02)
            z = level * (high - 0.04)
            x0, y0 = f.at(su, v + 0.3 + level * 0.1, z + high / 2)
            x1, y1 = f.at(su + long, v + 0.3 + level * 0.1, z + high / 2)
            h = high / 2 * M
            body = [
                (x0, y0 - h),
                (x1, y1 - h),
                (x1 + 0.12 * M, y1),
                (x1, y1 + h),
                (x0, y0 + h),
                (x0 - 0.12 * M, y0),
            ]
            p.polygon(body, JUTE, shade(JUTE, 0.62))
            p.polygon(
                [(x0, y0 - h), (x1, y1 - h), (x1, y1 - h * 0.2), (x0, y0 - h * 0.2)],
                shade(JUTE, 1.12),
            )
            mx0, my0 = x0 + (x1 - x0) * 0.38, y0 + (y1 - y0) * 0.38
            mx1, my1 = x0 + (x1 - x0) * 0.62, y0 + (y1 - y0) * 0.62
            p.polygon(
                [
                    (mx0, my0 - h * 0.5),
                    (mx1, my1 - h * 0.5),
                    (mx1, my1 + h * 0.5),
                    (mx0, my0 + h * 0.5),
                ],
                shade(COFFEE, 1.3),
            )


def _water_wheel(p: Painter, face: Face, s: float, z: float, radius: float, o: float) -> None:
    """An overshot water wheel `radius` across turning in a plane `o` out from a wall, its axle
    `s` along it and `z` up: a dark rim of buckets on eight spokes, water spilling off its
    front."""
    wood = (96, 74, 54)
    rim = [
        face.at(s + radius * math.cos(t), z + radius * math.sin(t), o)
        for t in [2 * math.pi * k / 24 for k in range(24)]
    ]
    inner = [
        face.at(s + radius * 0.8 * math.cos(t), z + radius * 0.8 * math.sin(t), o)
        for t in [2 * math.pi * k / 24 for k in range(24)]
    ]
    p.polygon(rim, face.tone(wood, 0.8), face.tone(wood, 0.5))
    p.polygon(inner, face.tone((40, 46, 40)))
    for k in range(8):
        t = 2 * math.pi * k / 8 + 0.2
        _rod(
            p,
            face,
            (s, z),
            (s + radius * 0.82 * math.cos(t), z + radius * 0.82 * math.sin(t)),
            0.1,
            wood,
            o,
        )
    for k in range(16):
        t = 2 * math.pi * k / 16
        _rod(
            p,
            face,
            (s + radius * 0.82 * math.cos(t), z + radius * 0.82 * math.sin(t)),
            (s + radius * math.cos(t + 0.15), z + radius * math.sin(t + 0.15)),
            0.08,
            shade(wood, 1.3),
            o,
        )
    _disc(p, face, s, z, 0.18, (60, 58, 56), o + 0.05)
    lip = -1 if face.lit else 1
    for k in range(4):
        t = 0.3 + 0.35 * k
        x, y = face.at(s + lip * radius * math.sin(t) * 1.02, z + radius * math.cos(t), o + 0.1)
        x1, y1 = face.at(
            s + lip * radius * math.sin(t + 0.3) * 1.05,
            z + radius * math.cos(t + 0.3) - 0.2,
            o + 0.1,
        )
        p.line([(x, y), (x1, y1)], shade(WATER, 1.3))


def _pulping_house(
    p: Painter, f: Frame, u: float, v: float, rng: random.Random, turn: float = 0.0
) -> None:
    """The pulping house 5 by 7 m under a roof of red pantiles, open along its side to the yard
    on coffee-brown posts over the green iron pulper and its hopper heaped with red cherries; on
    its gable an overshot water wheel turned by a wooden flume on trestles from a stone pier the
    water rises in, and a channel carrying the water off under it."""
    long, deep, high, rise = 5.0, 7.0, 3.6, 2.0
    g = Frame(*f.at(u, v), f.turn + turn)
    _cast(p, g, (0, long, 0, deep), high + rise)
    back = Face(g, 0, 0, False)
    _pane(p, back, 0, deep, 0, high, shade(COFFEE, 1.2))
    _boarding(p, Wall(back, deep, high), 0.1, high, shade(COFFEE, 1.2), rng)
    _shadow(p, back, 0, deep, 0, high, 0.4)
    _hall(p, g, (0.6, 2.2, 1.0, 2.4), 0, 1.2, PULPER, shade(PULPER, 1.15))
    _hall(p, g, (0.9, 1.9, 1.3, 2.1), 1.2, 1.55, shade(PULPER, 0.9), shade(PULPER, 1.2))
    hx, hy = g.at(1.4, 1.7, 1.55)
    p.polygon(
        [
            (hx - 0.9 * M, hy - 0.9 * M),
            (hx + 0.9 * M, hy - 0.9 * M),
            (hx + 0.3 * M, hy),
            (hx - 0.3 * M, hy),
        ],
        FLUME,
        shade(FLUME, 0.6),
    )
    p.ellipse(hx - 0.85 * M, hy - 1.15 * M, hx + 0.85 * M, hy - 0.7 * M, CHERRY)
    _disc(p, Face(g, 2.2, 0, False), 1.7, 0.75, 0.5, (70, 68, 66), 0.05)
    _bar(p, g.at(2.0, 2.6, 0.7), g.at(3.6, 4.0, 0.15), 0.2 * M, FLUME)
    _hall(p, g, (2.6, 4.4, 3.8, 5.4), 0, 0.5, shade(FLUME, 0.9), PARCHMENT)
    _hall(p, g, (0.4, 1.6, 4.6, 6.4), 0, 0.9, shade(FLUME, 0.8), shade(PARCHMENT, 0.9))
    gable, _ = _hall(p, g, (0, long, 0, 0.15), 0, high, shade(COFFEE, 1.2))
    _pane(p, gable, 0, long, 0, 1.0, TERRACE_BRICK)
    _boarding(p, Wall(gable, long, high), 1.0, high, shade(COFFEE, 1.2), rng)
    front = Face(g, long, 0, False)
    for s in (0.1, deep / 2, deep - 0.1):
        _rod(p, front, (s, 0), (s, high), 0.2, COFFEE)
    _rod(p, front, (0, high - 0.1), (deep, high - 0.1), 0.2, COFFEE)

    def boards(wall: Wall) -> None:
        _boarding(p, wall, high, wall.apex or high, shade(COFFEE, 1.2), rng)

    _end_on_roof(
        p,
        g,
        long,
        deep,
        high,
        rise,
        shade(PANTILE, 0.94),
        "pantile",
        shade(COFFEE, 1.2),
        rng,
        eave=0.35,
        verge=0.3,
        dress_gable=boards,
        board=COFFEE,
    )
    wheel_s, wheel_o, radius = long / 2, 1.0, 1.6
    race = [
        g.at(wheel_s - 0.5, -wheel_o - 0.6),
        g.at(long + 1.0, -wheel_o - 0.6),
        g.at(long + 1.0, -wheel_o + 0.6),
        g.at(wheel_s - 0.5, -wheel_o + 0.6),
    ]
    p.polygon(race, (150, 144, 132), shade((150, 144, 132), 0.6))
    p.polygon(
        [
            g.at(wheel_s - 0.3, -wheel_o - 0.4),
            g.at(long + 0.9, -wheel_o - 0.4),
            g.at(long + 0.9, -wheel_o + 0.4),
            g.at(wheel_s - 0.3, -wheel_o + 0.4),
        ],
        shade(WATER, 0.85),
    )
    _bar(p, g.at(wheel_s, -wheel_o), g.at(long + 0.8, -wheel_o), 0.08 * M, shade(WATER, 1.3))
    _water_wheel(p, gable, wheel_s, 1.8, radius, wheel_o)
    for tu in (-2.0, -0.4):
        foot = g.at(tu, -wheel_o)
        top = g.at(tu, -wheel_o, 3.6)
        _bar(p, (foot[0] - 0.3 * M, foot[1] + 0.15 * M), top, 0.1 * M, shade(FLUME, 0.8))
        _bar(p, (foot[0] + 0.3 * M, foot[1] - 0.15 * M), top, 0.1 * M, shade(FLUME, 0.7))
    pier = (-3.9, -3.0, -wheel_o - 0.45, -wheel_o + 0.45)
    lit, side = _hall(p, g, pier, 0, 3.9, (150, 144, 132))
    for face, width in ((lit, 0.9), (side, 0.9)):
        _rubble(p, Wall(face, width, 3.9), 0, 3.9, rng)
    _bar(p, g.at(-3.3, -wheel_o, 3.75), g.at(wheel_s - 0.2, -wheel_o, 3.75), 0.5 * M, FLUME)
    _bar(
        p,
        g.at(-3.3, -wheel_o + 0.15, 3.85),
        g.at(wheel_s - 0.3, -wheel_o + 0.15, 3.85),
        0.2 * M,
        shade(WATER, 0.95),
    )
    for k in range(3):
        sx, sy = g.at(wheel_s - 0.1 + 0.1 * k, -wheel_o, 3.6)
        p.line([(sx, sy), (sx + 0.15 * M * k, sy + 0.8 * M)], shade(WATER, 1.35))


def _royal_palm(p: Painter, x: float, y: float, tall: float, rng: random.Random) -> None:
    """A royal palm `tall` metres high on (x, y), the kind planted in pairs before a planter's
    house: a smooth pale grey trunk swelling a little near its foot and its middle, a glossy
    green crownshaft at its top and a crown of long arching fronds hung with fine leaflets."""
    m = M
    _oval_glaze(p, x - 0.8 * m, y - 0.25 * m, x + 1.4 * m, y + 0.3 * m, CAST, 0.22)
    shaft = 0.8 * tall
    steps = 10
    pts = []
    for i in range(steps + 1):
        t = i / steps
        w = 0.2 + 0.05 * math.sin(math.pi * t) + 0.1 * (1 - t) ** 4
        pts.append((x + 0.15 * t * m, y - shaft * t * m, w * m))
    p.polygon(
        [(cx - w, cy) for cx, cy, w in pts] + [(cx + w * 0.2, cy) for cx, cy, w in reversed(pts)],
        PALM_TRUNK,
    )
    p.polygon(
        [(cx + w * 0.2, cy) for cx, cy, w in pts] + [(cx + w, cy) for cx, cy, w in reversed(pts)],
        shade(PALM_TRUNK, 0.72),
    )
    tx, ty = x + 0.15 * m, y - shaft * m
    p.polygon(
        [
            (tx - 0.22 * m, ty),
            (tx - 0.18 * m, ty - 1.6 * m),
            (tx + 0.2 * m, ty - 1.6 * m),
            (tx + 0.24 * m, ty),
        ],
        CROWNSHAFT,
        shade(CROWNSHAFT, 0.6),
    )
    p.line([(tx - 0.1 * m, ty), (tx - 0.08 * m, ty - 1.6 * m)], shade(CROWNSHAFT, 1.4))
    cx, cy = tx, ty - 1.7 * m
    fronds = [
        (-3.2, 1.8),
        (3.4, 1.6),
        (-2.4, -0.4),
        (2.6, -0.6),
        (-0.4, -1.6),
        (1.0, 2.6),
        (-1.4, 2.8),
        (0.6, -1.2),
        (-3.0, 0.6),
        (3.0, 0.4),
    ]
    for dx, dy in sorted(fronds, key=lambda d: d[1]):
        dx *= rng.uniform(0.9, 1.1)
        end = (cx + dx * m, cy + dy * m * 0.5 + 1.6 * m)
        mid = (cx + dx * 0.6 * m, cy + dy * 0.25 * m - 0.7 * m)
        rib = [_quad((cx, cy), mid, end, t / 10) for t in range(11)]
        tone = PALM_FROND[1] if dy < 0.8 else PALM_FROND[0]
        for i in range(1, 11):
            px, py = rib[i]
            ln = 0.6 * m * math.sin(math.pi * (i + 1) / 12)
            for side in (-1, 1):
                p.line([(px, py), (px + side * 0.12 * m, py + ln)], shade(tone, 0.8 + 0.12 * side))
        p.line(rib, shade(tone, 1.2))


def _quad(
    a: tuple[float, float], b: tuple[float, float], c: tuple[float, float], t: float
) -> tuple[float, float]:
    """The point `t` along the curve from `a` bowed towards `b` to `c`."""
    return (
        (1 - t) ** 2 * a[0] + 2 * (1 - t) * t * b[0] + t**2 * c[0],
        (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * b[1] + t**2 * c[1],
    )


def coffee_plantation() -> Sprite:
    """A coffee fazenda round a yard open to its coffee: in the corner the planter's house, two
    storeys of white limewash framed in coffee brown with iron balconies and a roof of red
    pantiles; along the other edge the pulping house, open to the yard over the pulper and its
    hopper of cherries, with a water wheel on its gable turned by a flume on trestles; two brick
    terreiros where the coffee dries in the sun, raked out in long ridges, one before the house
    with the red cherries just picked and half-dried, one beyond it with black and pale hulled
    parchment, a heap covered against the night and a rake on them; sacks of coffee piled by the
    pulping house, and a royal palm at either end."""
    rng = random.Random(1727)
    p = Painter(64, 50, (32, 32))
    f = SITE
    trodden = ((-7, 10), (-4, 9.5), (-2.5, 12), (-3, 15.3), (-6, 15.3), (-8, 13))
    _worn(p, [yard(x, y) for x, y in trodden], 11)
    _planters_house(p, f, *right_wing(7.0), rng, RIGHT_WING)
    drying = standing(by_right(13.0, 1.0), RIGHT_WING)
    _terrace(p, drying, (0, 4.0, -4.0, 0), (DRIED, PARCHMENT, DRIED, PARCHMENT), rng)
    _covered_heap(p, drying, 2.4, -1.8)
    _pulping_house(p, f, *left_wing(7.0, clear_of(7.0) + 0.5, inset=INSET + 1.5), rng, LEFT_WING)
    _royal_palm(p, *f.at(*by_left(18.5, 2.5)), 15.0, rng)
    fresh = standing(by_right(1.0, 8.0), RIGHT_WING)
    _terrace(p, fresh, (0, 5.0, -4.5, 0), (CHERRY, DRYING, CHERRY, DRYING, CHERRY), rng)
    _rodo(p, fresh, 1.0, -2.6)
    _coffee_sacks(p, standing(yard(-8.0, 11.5), RIGHT_WING), 0, 0, (3, 2, 1))
    _royal_palm(p, *f.at(*by_right(19.5, 2.5)), 14.0, rng)
    return p.sprite()


SOOT: RGB = (70, 58, 50)
RUST_IRON: RGB = (150, 92, 64)
LATEX: RGB = (242, 238, 224)
FRESH_SHEET: RGB = (234, 226, 198)
SMOKED_SHEET: RGB = (176, 108, 44)
GALVANISED: RGB = (178, 182, 184)
BAMBOO: RGB = (190, 170, 104)
RUBBER_BARK: RGB = (112, 106, 94)
RUBBER_LEAVES: tuple[RGB, RGB, RGB] = ((34, 70, 38), (56, 100, 50), (98, 140, 70))
FIREWOOD: RGB = (150, 112, 74)
SMOKE: RGB = (214, 214, 216)


def _smoke(p: Painter, x: float, y: float, rng: random.Random) -> None:
    """Pale wood smoke rising from (x, y) and drifting off to the right, thinning as it goes."""
    for k in range(7):
        t = k / 6
        cx, cy = x + (0.3 + 2.2 * t**1.4) * M, y - (0.4 + 3.2 * t) * M
        r = (0.35 + 0.5 * t) * M
        p.glaze(
            [
                (cx + r * math.cos(a) * rng.uniform(0.85, 1.1), cy + r * 0.7 * math.sin(a))
                for a in [2 * math.pi * i / 10 for i in range(10)]
            ],
            SMOKE,
            0.5 * (1 - t) + 0.08,
        )


def _smokehouse(
    p: Painter, f: Frame, u: float, v: float, rng: random.Random, turn: float = 0.0
) -> None:
    """The smokehouse 5 by 4.5 m where the sheets cure: walls of planks blackened by years of
    smoke on a brick foot, a firebox door glowing at its foot, a shuttered door over a ramp, a
    steep roof of rusty iron and along its ridge a louvred vent leaking smoke."""
    long, deep, high, rise = 5.0, 4.5, 4.6, 2.4
    g = Frame(*f.at(u, v), f.turn + turn)
    _cast(p, g, (0, long, 0, deep), high + rise)
    lit, side = _hall(p, g, (0, long, 0, deep), 0, high, SOOT)
    for face, width in ((lit, long), (side, deep)):
        _pane(p, face, 0, width, 0, 1.0, TERRACE_BRICK, k=0.8)
        _brickwork(p, Wall(face, width, 1.0), 0, 1.0, shade(TERRACE_BRICK, 0.8), rng)
        s = 0.25
        while s < width - 0.1:
            _rod(p, face, (s, 1.0), (s, high), 0.04, shade(SOOT, 0.7))
            s += 0.32
        for _ in range(6):
            s0 = rng.uniform(0.2, width - 0.8)
            _pane(
                p,
                face,
                s0,
                s0 + rng.uniform(0.3, 0.6),
                high - rng.uniform(0.8, 1.8),
                high,
                (40, 34, 30),
                k=1.0,
            )
    _pane(p, lit, 1.2, 2.0, 0.15, 0.8, (34, 28, 26))
    _pane(p, lit, 1.3, 1.9, 0.2, 0.55, (226, 120, 40))
    _pane(p, lit, 1.35, 1.85, 0.2, 0.35, (250, 196, 90))
    _pane(p, lit, 2.8, 4.2, 1.0, 3.2, shade(RUST_IRON, 0.7))
    _rod(p, lit, (3.5, 1.0), (3.5, 3.2), 0.05, shade(RUST_IRON, 0.45))
    for z in (1.6, 2.6):
        _rod(p, lit, (2.85, z), (4.15, z), 0.06, shade(RUST_IRON, 0.5))
    ramp = [g.at(2.8, -1.6), g.at(4.2, -1.6), g.at(4.2, 0, 1.0), g.at(2.8, 0, 1.0)]
    p.polygon(ramp, shade(FIREWOOD, 0.9), shade(FIREWOOD, 0.55))
    for k in range(1, 5):
        t = k / 5
        _bar(
            p,
            g.at(2.8, -1.6 * (1 - t), t),
            g.at(4.2, -1.6 * (1 - t), t),
            0.04 * M,
            shade(FIREWOOD, 0.62),
        )
    _pane(p, side, 1.6, 2.9, 1.8, 2.8, (34, 28, 26))
    _pane(p, side, 1.7, 2.8, 1.9, 2.7, shade(SMOKED_SHEET, 0.75))
    _gable_roof(
        p,
        g,
        long,
        deep,
        high,
        rise,
        RUST_IRON,
        "seam",
        SOOT,
        rng,
        eave=0.4,
        verge=0.3,
    )
    zt = high + rise
    vent = (0.6, long - 0.6, deep / 2 - 0.5, deep / 2 + 0.5)
    lit_v, _ = _hall(p, g, vent, zt - 0.2, zt + 0.5, SOOT)
    for k in range(5):
        _rod(
            p,
            lit_v,
            (0.2, zt - 0.05 + k * 0.12),
            (vent[1] - vent[0] - 0.2, zt + k * 0.12),
            0.06,
            shade(SOOT, 1.4),
        )
    cap = [
        g.at(vent[0] - 0.3, vent[2] - 0.3, zt + 0.5),
        g.at(vent[1] + 0.3, vent[2] - 0.3, zt + 0.5),
        g.at(vent[1] + 0.3, deep / 2, zt + 0.95),
        g.at(vent[0] - 0.3, deep / 2, zt + 0.95),
    ]
    p.polygon(cap, RUST_IRON, shade(RUST_IRON, 0.6))
    end = [
        g.at(vent[1] + 0.3, vent[2] - 0.3, zt + 0.5),
        g.at(vent[1] + 0.3, deep / 2, zt + 0.95),
        g.at(vent[1] + 0.3, vent[3] + 0.3, zt + 0.5),
    ]
    p.polygon(end, shade(RUST_IRON, 0.7))
    for s in (1.4, 3.0):
        _smoke(p, *g.at(s, deep / 2, zt + 0.8), rng)


def _firewood(p: Painter, f: Frame, u: float, v: float, long: float, rows: int) -> None:
    """A stack of split rubberwood for the smokehouse fire, `long` metres along v from (u, v),
    `rows` logs high, their cut ends to the front."""
    g = f.moved(u, v)
    high = rows * 0.24
    _, side = _hall(p, g, (0, 0.9, 0, long), 0, high, shade(FIREWOOD, 0.8), shade(FIREWOOD, 0.9))
    for row in range(rows):
        for k in range(int(long / 0.26)):
            s = 0.15 + k * 0.26 + (0.13 if row % 2 else 0)
            if s > long - 0.12:
                continue
            x, y = side.at(s, 0.12 + row * 0.24, 0.02)
            r = 0.12 * M
            p.blob(x - r, y - r, x + r, y + r, side.tone(shade(FIREWOOD, 1.25), 1.15))
            p.blob(x - r * 0.4, y - r * 0.4, x + r * 0.3, y + r * 0.3, side.tone(FIREWOOD, 0.9))


def _sheet_rack(
    p: Painter, f: Frame, u: float, v: float, long: float, sheet: RGB, rng: random.Random
) -> None:
    """A rack of bamboo poles `long` metres along u from (u, v), two bars deep, with sheets of
    rubber folded over each bar to dry a hand apart, their lower edges ragged and ribbed by the
    mangle."""
    g = f.moved(u, v)
    face = Face(g, 0, 0, True)
    for o in (-0.9, 0.0):
        for s in (0.0, long):
            _rod(p, face, (s, 0), (s, 2.2), 0.08, BAMBOO, o)
            _rod(p, face, (s, 2.2), (s, 2.35), 0.06, shade(BAMBOO, 1.2), o)
    count = max(2, int(long / 0.7))
    for row, o in ((0, -0.9), (1, 0.0)):
        _rod(p, face, (-0.1, 2.1), (long + 0.1, 2.1), 0.07, shade(BAMBOO, 1.1), o)
        for k in range(count):
            mid = (k + 0.5) * long / count + rng.uniform(-0.05, 0.05)
            s0, s1 = mid - 0.24, mid + 0.24
            drop = rng.uniform(0.85, 1.05)
            tone = shade(sheet, rng.uniform(0.92, 1.06) * (0.84 if row == 0 else 1.0))
            a = face.at
            hem = [
                a(s1, 2.1 - drop + 0.06, o + 0.05),
                a((s0 + s1) / 2, 2.1 - drop - 0.04, o + 0.05),
                a(s0, 2.1 - drop + 0.02, o + 0.05),
            ]
            p.polygon([a(s0, 2.12, o + 0.05), a(s1, 2.12, o + 0.05), *hem], face.tone(tone))
            _pane(p, face, s0, s1, 2.0, 2.14, sheet, o + 0.06, 0.78)
            for z in (2.1 - drop * 0.35, 2.1 - drop * 0.7):
                _rod(p, face, (s0 + 0.04, z), (s1 - 0.04, z), 0.025, shade(tone, 0.84), o + 0.06)
            _rod(
                p,
                face,
                (s1 - 0.02, 2.1),
                (s1 - 0.02, 2.1 - drop + 0.06),
                0.03,
                shade(tone, 0.7),
                o + 0.06,
            )


def _latex_pail(p: Painter, f: Frame, u: float, v: float) -> None:
    """A galvanised pail of fresh white latex standing at (u, v)."""
    x, y = f.at(u, v)
    _turned(p, x, y, [(0, 0.2 * M), (0.38 * M, 0.25 * M)], GALVANISED)
    p.ellipse(x - 0.23 * M, y - 0.38 * M - 0.1 * M, x + 0.23 * M, y - 0.38 * M + 0.1 * M, LATEX)
    p.line(
        [(x - 0.25 * M, y - 0.38 * M), (x, y - 0.68 * M), (x + 0.25 * M, y - 0.38 * M)],
        shade(GALVANISED, 0.6),
    )


def _mangle(p: Painter, f: Frame, u: float, v: float) -> None:
    """The hand mangle that presses the curdled latex into sheets: two iron rollers in a cast
    iron frame on a timber bench, a spoked flywheel and its crank at the side."""
    g = f.moved(u, v)
    _hall(p, g, (0, 1.4, 0, 0.8), 0, 0.8, shade(FIREWOOD, 0.85), shade(FIREWOOD, 1.05))
    _hall(p, g, (0.4, 1.0, 0.1, 0.7), 0.8, 1.35, IRON, shade(IRON, 1.3))
    for z in (0.95, 1.2):
        _bar(p, g.at(0.3, 0.2, z), g.at(0.3, 0.6, z), 0.16 * M, shade(IRON, 1.6))
    face = Face(g, 0, 0, True)
    _disc(p, face, -0.15, 1.05, 0.55, shade(IRON, 0.9), 0.1)
    _disc(p, face, -0.15, 1.05, 0.44, (52, 44, 40), 0.11)
    for k in range(6):
        t = math.pi * k / 6
        _rod(
            p,
            face,
            (-0.15 - 0.44 * math.cos(t), 1.05 - 0.44 * math.sin(t)),
            (-0.15 + 0.44 * math.cos(t), 1.05 + 0.44 * math.sin(t)),
            0.05,
            IRON,
            0.12,
        )
    _rod(p, face, (-0.15, 1.05), (-0.55, 1.5), 0.06, IRON, 0.2)
    sheet = [
        g.at(1.0, 0.25, 0.85),
        g.at(1.0, 0.55, 0.85),
        g.at(1.9, 0.55, 0.3),
        g.at(1.9, 0.25, 0.3),
    ]
    p.polygon(sheet, FRESH_SHEET, shade(FRESH_SHEET, 0.7))


def _tappers_shed(
    p: Painter, f: Frame, u: float, v: float, rng: random.Random, turn: float = 0.0
) -> None:
    """The tappers' shed 5 by 9 m under a low gable of rusty iron, open along its side to the
    yard on timber posts, boarded at its back and its gable: a long bench of aluminium pans
    where the latex sets white, and jars of acid on the floor."""
    long, deep, high, rise = 5.0, 9.0, 3.4, 1.4
    timber = (122, 96, 70)
    g = Frame(*f.at(u, v), f.turn + turn)
    _cast(p, g, (0, long, 0, deep), high + rise * 0.6)
    back = Face(g, 0, 0, False)
    _pane(p, back, 0, deep, 0, high, timber)
    _boarding(p, Wall(back, deep, high), 0.1, high, timber, rng)
    _shadow(p, back, 0, deep, 0, high, 0.38)
    bench = (0.5, 1.7, 0.8, deep - 0.8)
    _hall(p, g, bench, 0, 0.85, shade(FIREWOOD, 0.75), shade(FIREWOOD, 0.95))
    pv = bench[2] + 0.1
    while pv + 0.5 < bench[3]:
        for pu in (0.6, 1.15):
            _hall(p, g, (pu, pu + 0.45, pv, pv + 0.5), 0.85, 0.97, GALVANISED, LATEX)
        pv += 0.58
    for t in (2.4, 2.9, 3.4):
        x, y = g.at(2.6, t)
        p.ellipse(x - 0.14 * M, y - 0.5 * M, x + 0.14 * M, y, (120, 150, 120))
    gable, _ = _hall(p, g, (0, long, 0, 0.12), 0, high, timber)
    _boarding(p, Wall(gable, long, high), 0.1, high, timber, rng)
    front = Face(g, long, 0, False)
    for s in (0.1, deep / 3, 2 * deep / 3, deep - 0.1):
        _rod(p, front, (s, 0), (s, high), 0.18, (110, 84, 60))
    _rod(p, front, (0, high - 0.1), (deep, high - 0.1), 0.18, (110, 84, 60))

    def boards(wall: Wall) -> None:
        _boarding(p, wall, high, wall.apex or high, timber, rng)

    _end_on_roof(
        p,
        g,
        long,
        deep,
        high,
        rise,
        shade(RUST_IRON, 1.06),
        "seam",
        timber,
        rng,
        eave=0.45,
        verge=0.3,
        dress_gable=boards,
    )


def _rubber_tree(p: Painter, x: float, y: float, tall: float, rng: random.Random) -> None:
    """A rubber tree `tall` metres high on (x, y): a straight smooth grey trunk mottled pale,
    its tapping panel cut in a slant groove down to a little cup catching the white latex, and
    a high open crown of glossy three-fingered leaves."""
    m = M
    _oval_glaze(
        p,
        x - 0.35 * tall * m,
        y - 0.12 * tall * m,
        x + 0.5 * tall * m,
        y + 0.14 * tall * m,
        CAST,
        0.24,
    )
    fork = 0.55 * tall * m
    _bar(p, (x, y), (x + 0.1 * m, y - fork), 0.3 * m, RUBBER_BARK)
    _bar(p, (x - 0.1 * m, y), (x - 0.02 * m, y - fork), 0.1 * m, shade(RUBBER_BARK, 1.14))
    for _ in range(5):
        ly = y - rng.uniform(0.15, 0.95) * fork
        p.blob(x - 0.14 * m, ly - 0.08 * m, x + 0.06 * m, ly + 0.1 * m, shade(RUBBER_BARK, 1.22))
    panel_top, panel_foot = y - 1.6 * m, y - 0.7 * m
    for k in range(4):
        yy = panel_top + k * 0.18 * m
        p.line([(x - 0.15 * m, yy), (x + 0.12 * m, yy + 0.2 * m)], (206, 192, 160))
    p.line([(x + 0.12 * m, panel_top + 0.74 * m), (x + 0.05 * m, panel_foot)], LATEX)
    p.blob(x - 0.05 * m, panel_foot - 0.02 * m, x + 0.25 * m, panel_foot + 0.2 * m, (150, 112, 70))
    p.blob(x - 0.02 * m, panel_foot - 0.01 * m, x + 0.2 * m, panel_foot + 0.07 * m, LATEX)
    for dx in (-0.25, 0.0, 0.28):
        _bar(
            p,
            (x + 0.1 * m, y - fork),
            (x + dx * tall * m, y - 0.8 * tall * m),
            0.12 * m,
            RUBBER_BARK,
        )
    _foliage(
        p,
        x + 0.05 * tall * m,
        y - 0.8 * tall * m,
        0.42 * tall * m,
        0.26 * tall * m,
        RUBBER_LEAVES,
        0.4 * m,
        rng,
        int(tall * 16),
    )


def rubber_plantation() -> Sprite:
    """A rubber estate round a yard open to its trees: in the corner the tappers' shed, open to
    the yard over a bench of pans where the latex sets white, pails of latex lined up before it
    and the mangle that presses the sheets; on the other the smokehouse, blackened planks on a
    brick foot under a rusty iron roof, its firebox glowing and smoke leaking from the vent
    along its ridge, firewood stacked beyond the tappers' shed; racks of fresh cream sheets and of cured
    amber ones hung to dry in the yard, and rubber trees tapped down to the cups catching their
    latex."""
    rng = random.Random(1876)
    p = Painter(64, 50, (32, 34))
    f = SITE
    trodden = ((-4, 8.5), (0, 7.5), (5, 9.5), (6, 12.5), (2, 15.3), (-1.5, 15.3), (-4.5, 12))
    _worn(p, [yard(x, y) for x, y in trodden], 13)
    _tappers_shed(p, f, *left_wing(9.0), rng, LEFT_WING)
    _firewood(p, standing(by_left(14.0, 1.0), LEFT_WING), 0, 0, 3.4, 5)
    _smokehouse(p, f, *right_wing(4.5, clear_of(5.0) + 1.0), rng, RIGHT_WING)
    _rubber_tree(p, *f.at(*by_right(15.0, 3.0)), 8.5, rng)
    _rubber_tree(p, *f.at(*by_left(16.5, 3.0)), 9.0, rng)
    _mangle(p, standing(by_left(7.5, 6.2), LEFT_WING), 0, 0)
    for k in range(5):
        _latex_pail(p, f, *by_left(5.3 - 0.7 * k, 6.0))
    _sheet_rack(p, standing(by_right(7.0, 6.5), RIGHT_WING), 0, 0, 3.6, SMOKED_SHEET, rng)
    _sheet_rack(p, standing(by_right(2.0, 8.0), RIGHT_WING), 0, 0, 4.2, FRESH_SHEET, rng)
    return p.sprite()
