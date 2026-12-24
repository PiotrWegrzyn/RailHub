"""The steel mills: their slag tip, their stock heaps, their sidings, what glows in them, and the mill chimney."""

import math

import numpy as np
import old_art as o
from old import works_kit as kit

from railroads.ui.pixel.art import industry

M = kit.M
HOT = (*kit.FIRE, (96, 36, 24))
SLAG = (84, 80, 78)
COKE = ((72, 72, 78), (84, 80, 78), (36, 34, 36))
RUN = ((0.0, 1.0), (0.2, 0.87), (0.45, 0.6), (0.74, 0.28), (1.0, 0.0))


@o.catches(industry._steel_pile)
def _pile(p, x, y, half, high, colour, seed=0) -> None:
    dark = any(kit.near(colour, c) for c in COKE)
    kit.made(
        kit.heap(
            kit.spot(x, y),
            half / (o.ROUND * M),
            high / M,
            o.rgb(colour),
            "coal" if dark else "gravel",
            seed,
            lumps=7,
        )
    )


@o.catches(industry._steel_slag)
def _slag(p, x, y, half, high) -> None:
    """The tip with a pot tilted at its crest and the slag running down from it, bright at the pot and red at the foot."""
    at, r, tall = kit.spot(x, y), half / (o.ROUND * M) * 1.12, high / M
    parts = kit.heap(at, r, tall, SLAG, "cinders", 23, lumps=16, lump=(108, 102, 98))
    way, side = np.array([0.1, -1.0, 0.0]), np.array([1.0, 0.1, 0.0])

    def on(share: float, off: float, lift: float) -> np.ndarray:
        h = np.interp(share, [s for s, _ in RUN], [z for _, z in RUN])
        return at + way * r * share * 1.06 + side * off + kit.Z * (tall * h + lift)

    for wide, lift, tones in (
        (1.0, 0.08, (kit.FIRE[2], kit.FIRE[3], kit.FIRE[3], (118, 26, 12))),
        (0.5, 0.12, (kit.FIRE[1], kit.FIRE[1], kit.FIRE[2], kit.FIRE[3])),
    ):
        spots = (0.12, 0.34, 0.58, 0.82, 1.06)
        widths = (0.16, 0.24, 0.34, 0.5, 0.72)
        for k, tone in enumerate(tones):
            a, b = spots[k], spots[k + 1]
            wa, wb = widths[k] * wide, widths[k + 1] * wide
            corners = [on(a, -wa, lift), on(b, -wb, lift), on(b, wb, lift), on(a, wa, lift)]
            for tri in (corners[:3], [corners[0], *corners[2:]]):
                parts.append(o.Part(tri, tone, "glow", out=o.TOWARDS))
    crest = at + kit.Z * tall
    iron = (62, 58, 60)
    parts += kit.box(crest + (-0.9, -0.1, -0.5), crest + (0.9, 1.5, -0.15), (44, 42, 44))
    low, lip = crest + (0.05, 0.95, 0.45), crest + (-0.02, -0.12, 0.85)
    axis = (lip - low) / np.linalg.norm(lip - low)
    parts += o.round_body([(low - axis * 0.2, 0.36), (low, 0.5), (lip, 0.66)], axis, iron, iron, 14)
    parts[-1].finish, parts[-1].rgb = "glow", kit.FIRE[3]
    parts += [o.Part([on(0.0, -0.2, 0.5), on(0.14, -0.2, 0.1), on(0.14, 0.2, 0.1), on(0.0, 0.2, 0.5)],
                     kit.FIRE[1], "glow", out=o.TOWARDS)]  # fmt: skip
    kit.made(parts)


@o.catches(industry._steel_siding)
def _siding(p, x, y, length) -> None:
    at = kit.spot(x, y)
    kit.track(at, at + kit.X * length)


@o.catches(industry._tall_chimney)
def _tall_chimney(p, x, y, tall, girth=1.0) -> None:
    high = tall * industry.CHIMNEY_SHARE / M
    kit.made(
        kit.chimney(
            kit.spot(x, y),
            high + 1.3,
            1.5 * girth / math.sqrt(2) * 1.12,
            0.95 * girth / math.sqrt(2) * 1.12,
            industry.MILL_BRICK,
            industry.DRESSING,
            square=3.2 * girth,
        )
    )


@o.catches(industry._steel_incline)
def _incline(p, foot, under, rise, side) -> None:
    """The skip incline: two lattice girders on trestles from the bins up to the furnace's top, and a skip on its way."""
    low, base = kit.spot(*foot), kit.ground(*under)
    head = base + kit.Z * float(rise) / M
    apart = np.array([float(side[0]) / M, 0.0, 0.0])
    frame = industry.STEEL_FRAME

    def on(t: float, off: float, down: float = 0.0) -> np.ndarray:
        return low + (head - low) * t + apart * off - kit.Z * down * min(1.0, t * 5)

    def bar(a, b, wide: float, tone: float) -> None:
        found.extend(
            q
            for q in kit.rod(a, b, wide * 0.42, [c * tone for c in frame], sides=4)
            if q.n @ o.TOWARDS > -0.05
        )

    found = []
    for off, tone in ((-1, 0.85), (0, 1.0)):
        bar(on(0, off), on(1, off), 0.32, tone)
        bar(on(0, off, 1.4), on(1, off, 1.4), 0.22, tone)
        for t in (0.3, 0.55, 0.8):
            post = on(t, off, 1.4)
            bar(post, post * (1, 1, 0), 0.3, tone * 0.9)
        for k in range(10):
            bar(on(k / 10, off), on((k + 1) / 10, off, 1.4), 0.13, tone)
            bar(on((k + 1) / 10, off, 1.4), on((k + 1) / 10, off), 0.13, tone)
    for k in range(11):
        bar(on(k / 10, -1), on(k / 10, 0), 0.18, 0.92)
    a, b = on(0.6, -1), on(0.67, 0)
    corner, far = np.minimum(a, b), np.maximum(a, b)
    foot_ = np.array(
        [
            (corner[0], corner[1], a[2]),
            (far[0], corner[1], a[2]),
            (far[0], far[1], b[2]),
            (corner[0], far[1], b[2]),
        ]
    )
    found += o.hexahedron(foot_, foot_ + kit.Z * 1.0, [c * 1.2 for c in frame], industry.STEEL_ORE)
    kit.made(found)


@o.mends("steel_mill", "big_steel_mill", "mega_steel_mill")
def _steel(name: str, parts: list) -> list:
    kit.glow(parts, *HOT)
    kit.cover(parts, "seams", industry.STEEL_ROOF, upright=False)
    kit.cover(parts, "ribbed", industry.STEEL_CLAD)
    return kit.slim(parts)
