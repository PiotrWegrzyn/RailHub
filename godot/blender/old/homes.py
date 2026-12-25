"""The tenements: the names of their shops in real letters and the signs hung out over them, the wall of the baroque gable, the plinths of
those of brick, the vents and the bougainvillea of the half-timbered one, and the gilt rays of the two of the Art Nouveau."""

import math
import random
from itertools import pairwise

import numpy as np
import old_art as o
from old import crafts_kit as kit

from railroads.ui.pixel.art import homes

SHOPS = (
    ("BAKERY", "CAKES", "BREAD"),
    ("TOYS", "GAMES", "DOLLS"),
    ("CLOCKS", "RINGS", ""),
    ("COFFEE", "TEA ROOM", "TEAS"),
    ("DAIRY", "CHEESES", "WINES"),
    ("FLORIST", "CHOCOLATE", "SWEETS"),
    ("GROCER", "TEA SHOP", "FRUIT"),
    ("SOAPS", "PERFUMES", "SCENTS"),
    ("HATS", "GLOVES", "BONNETS"),
    ("BOOKS", "PRINTS", "MAPS"),
    ("SHOES", "BOOTS", ""),
    ("TAILOR", "FINE SUITS", "SHIRTS"),
)
"""What the shops of each look are called: the two along its front, or the one there and the one at its corner, and the one round the
side, which a turret hides."""
FROM, HIGH = 3.12, 0.36
"""How far up the letters stand and how tall they are."""
SLOT = (52, 56, 74)


def _gilt(kind: str, what: dict) -> bool:
    r, g, b = what.get("rgb", (0, 0, 0))[:3]
    return r > 150 and 0.7 < g / r < 0.92 and b / r < 0.45


def _names(p, face, s0, s1, plan, rng) -> None:
    first, second, side = SHOPS[homes.TENEMENT_LOOKS.index(plan)]
    middle = (s0 + s1) / 2
    if isinstance(face, homes.Slant):
        # on both sides of the column before it
        before, after = second.split()
        told = ((before, s0, middle - 0.1), (after, middle + 0.1, s1))
    elif not face.lit:
        told = ((side, s0, s1),)
    elif s1 - s0 > 6:
        # clear of the balcony over the door
        told = ((first, s0, middle - 1.9), (second, middle + 0.5, s1 if side else middle + 2.0))
    else:
        # and between the bays
        told = ((first, s0 + 1.3, s0 + 2.95),)
    for text, a, b in told:
        left, right = kit.spot(*face.at(a, FROM, 0.09)), kit.spot(*face.at(b, FROM, 0.09))
        kit.made(kit.word(left, right, kit.Z * HIGH, text, homes.GILT, 0.19))


kit.changed(homes._fascia, leave=_gilt, add=_names)


def _rays(p, f, face, plane, plan, wall, tiles, rng) -> None:
    """A fan of nine, each wider the further out it reaches."""
    high = homes.TENEMENT_HIGH
    middle = homes.SIDE / 2
    top, reach = high + 3.3, middle - 1.25 - 0.8 - 0.12
    found = []
    for k in range(9):
        t = math.pi * (k + 0.5) / 9
        at = []
        for turned, far in ((-0.045, 0), (-0.075, 1), (0.075, 1), (0.045, 0)):
            c, s = math.cos(t + turned), math.sin(t + turned)
            spot = (
                (middle + reach * c, top + reach * s)
                if far
                else (middle + 1.27 * c, high + 2.4 + 1.27 * s)
            )
            at.append(kit.spot(*face.at(*spot, 0.05)))
        found.append(o.Part(at, homes.GILT, "matte", out=-kit.Y))
    kit.made(found)


kit.changed(
    homes._secession_gable,
    leave=lambda kind, what: kind == "strip" and _gilt(kind, what),
    add=_rays,
)


@o.catches(homes._eyelid)
def _vent(p, f, slope, a, b, tiles) -> None:
    """Tiles lifted over a slot in a low curve, laid back down into the roof above it."""
    turns = [math.pi * k / 6 for k in range(7)]

    def spot(along: float, up: float, lift: float):
        u, v, z = slope.spot(a + along, b + up)
        return kit.spot(*f.at(u, v, z + lift))

    rim = [spot(0.4 * math.cos(t), 0.0, 0.05 + 0.17 * math.sin(t)) for t in turns]
    back = [spot(0.45 * math.cos(t), 0.5, 0.05) for t in turns]
    foot = [spot(0.4, 0.0, 0.04), spot(-0.4, 0.0, 0.04)]
    found = [o.Part([*rim, foot[1], foot[0]], SLOT, "matte", out=foot[0] - back[3])]
    for (r0, b0), (r1, b1) in pairwise(zip(rim, back, strict=True)):
        found.append(o.Part([r0, r1, b1, b0], homes.shade(tiles, 0.9), "matte", out=kit.Z))
    kit.made(found)


@o.catches(homes._bloom_heap)
def _blooms(p, x, y, size, rng) -> None:
    """Lumps a little bigger than the picture's, which it could draw no smaller than a point: they close up as they did there."""
    at = kit.spot(x, y)
    own = random.Random(round(float(at @ (37.0, 11.0, 91.0)) * 100))
    for many, tones, r, out in (
        (2, homes.BOUGAINVILLEA_LEAF, (0.18, 0.25), 0.0),
        (6, homes.BOUGAINVILLEA[:4], (0.14, 0.21), 0.14),
        (1, homes.BOUGAINVILLEA[2:3], (0.08, 0.11), 0.3),
    ):
        for _ in range(round(many * max(1.0, size))):
            aside, up = own.uniform(-0.34, 0.34), own.uniform(-0.26, 0.3)
            spot = at + (kit.X * aside + kit.Z * up - kit.Y * out) * size
            wide = own.uniform(*r)
            o.note("ball", at=spot, r=wide, rise=wide, rgb=own.choice(tones))


def _board(p, face, s, z, plan) -> None:
    """An oval board in the paint of the shop with a gilt rim, square to the wall it hangs from."""
    at = kit.spot(*face.at(s, z + 0.1, 0.75))
    turns = [2 * math.pi * k / 14 for k in range(14)]
    found = []
    for k, (wide, high, rgb) in enumerate(
        ((0.36, 0.32, homes.GILT), (0.28, 0.25, plan.shop), (0.12, 0.1, plan.goods[0]))
    ):
        rim = [
            at + kit.X * wide * math.cos(t) + kit.Z * high * math.sin(t) - kit.Y * 0.03 * k
            for t in turns
        ]
        found.append(o.Part(rim, rgb, "matte", out=-kit.Y))
    kit.made(found)


kit.changed(homes._hanging_sign, leave=lambda kind, what: kind == "ball", add=_board)


@o.mends("tenement_3")
def _gable_wall(name, parts):
    """The wall between the scrolls of its gable, which the roof behind that had taken a piece out of."""
    front = max(
        (part for part in parts if part.n[1] < -0.9), key=lambda part: np.ptp(part.at, axis=0).sum()
    )
    left, y = front.at[:, 0].min(), front.at[:, 1].min() - 0.002
    high, middle = homes.TENEMENT_HIGH, homes.SIDE / 2
    z1, z2 = high + 2.0, high + 4.2
    rise = homes._volute((0.3, high), (1.7, z1), True)
    rise += homes._volute((2.05, z1 + 0.25), (2.75, z2), True)
    rise += [(2.95, z2 + 0.55), (middle, z2 + 1.5)]
    rise += [(2 * middle - s, z) for s, z in reversed(rise[:-1])]
    for (s0, h0), (s1, h1) in pairwise(rise):
        if s1 - s0 > 0.01:
            at = [(left + s, y, z) for s, z in ((s0, high), (s1, high), (s1, h1), (s0, h0))]
            parts.append(o.Part(at, front.rgb, front.finish, out=-kit.Y))
    return parts


@o.mends("tenement_1", "tenement_9")
def _plinths(name, parts):
    """Their plinths lie on a wall that reaches down to the ground."""
    for part in parts:
        low, top = part.at[:, 2].min(), part.at[:, 2].max()
        if top < 0.4 and top - low > 0.2 and abs(part.n[2]) < 0.1:
            part.at = part.at + part.n * 0.05
    return parts


@o.mends("tenement_6", "tenement_11")
def _small_gables(name, parts):
    """Their little gables are narrower than the gauged arches over their windows."""
    return [
        part
        for part in parts
        if not (
            14.8 < part.at[:, 2].mean() < 15.9
            and part.at[:, 1].max() < -4.6
            and np.ptp(part.at, axis=0).max() < 0.5
            and max(part.rgb) - min(part.rgb) > 25
        )
    ]
