"""The mines and quarries: hills that are land, pits that show in ground which cannot be opened, and roofs as high as they were
drawn."""

import math
from itertools import pairwise

import numpy as np
import old_art as o
from old import works_kit as kit

from railroads.ui.pixel.art import collieries, mines
from railroads.ui.pixel.art.painter import PINES, TRUNK, shade

M = kit.M


def _p(u: float, v: float, z: float = 0.0):
    return o.pinned((float(u), float(v), float(z)))


kit.replaced(collieries._p, _p, collieries, mines)


def _grid(a: float, b: float, step: float) -> np.ndarray:
    return np.linspace(a, b, max(2, round((b - a) / step) + 1))


def _benches(height, u: float, v: float, far: float) -> list[tuple[float, float]] | None:
    """How deep a round pit is at so far from its middle, only where that bends; none if the land is no round pit."""
    way = (0.6, 0.8)
    line = [(r, height(u + way[0] * r, v + way[1] * r)) for r in np.arange(0, far, 0.05)]
    if height(u, v) > -1 or any(
        abs(height(u - r, v) - z) > 0.4 for r, z in line[:: max(1, len(line) // 9)]
    ):
        return None
    kept = [line[0]]
    for a, b, c in zip(line, line[1:], line[2:], strict=False):
        if abs((b[1] - a[1]) - (c[1] - b[1])) > 0.02 and b[0] - kept[-1][0] > 0.18:
            kept.append(b)
    return [*kept, (far, 0.0)]


@o.catches(collieries._land)
def _land(p, area, height, paint, step=1.0) -> None:
    u0, u1, v0, v1 = area
    middle, far = ((u0 + u1) / 2, (v0 + v1) / 2), (u1 - u0) / 2
    rings = _benches(height, *middle, far) if abs((u1 - u0) - (v1 - v0)) < 1e-6 else None
    if rings is None:
        kit.made(kit.land(_grid(u0, u1, 0.55), _grid(v0, v1, 0.55), height, paint))
        return
    found = []
    turns = np.linspace(0, 2 * math.pi, 49)
    for (r0, h0), (r1, h1) in pairwise(rings):
        for a, b in pairwise(turns):
            if r1 - r0 < 1e-6:
                continue
            mid, t = (r0 + r1) / 2, (a + b) / 2
            u, v = middle[0] + mid * math.cos(t), middle[1] + mid * math.sin(t)
            colour = paint(u, v, (h0 + h1) / 2, abs(h1 - h0) / (r1 - r0))
            corners = [
                (middle[0] + r * math.cos(q), middle[1] + r * math.sin(q), h)
                for r, h, q in ((r0, h0, a), (r1, h1, a), (r1, h1, b), (r0, h0, b))
            ]
            found.append(
                o.Part(corners[1:] if r0 < 1e-6 else corners, colour or (90, 80, 70), out=kit.Z)
            )
    kit.made(found)


@o.catches(collieries._sunk)
def _sunk(p, opening, dig) -> None:
    since = len(o.OPS)
    dig(p.layer())
    dug = o.OPS[since:]
    del o.OPS[since:]
    parts = [part for op in dug for part in o.parts_of(op)]
    kit.made(kit.in_the_ground(parts, [kit.ground(*q) for q in opening[:-1]]))


@o.catches(mines._dug)
def _dug(p, rims, depths, slopes, colours, ground) -> None:
    """A pit dug in steps, laid stage by stage on the ground as it was painted."""
    face, bench = colours
    rim = [kit.ground(*q)[:2] for q in rims[0]]
    middle = np.mean(rim, axis=0)
    yard = [middle + (q - middle) * 1.22 for q in rim]
    o.note("ground", at=[(*q, 0.0) for q in yard], surface=ground, kerb=False)
    edge = np.array([(*q, 0.0) for q in rim])
    found = []

    def lay(corners, colour, stage: float) -> None:
        for part in o.in_pieces(o.Part(corners, colour, out=kit.Z)):
            for piece in o.seen_inside(part, edge):
                at = piece.at - o.TOWARDS * piece.at[:, 2:3] / o.TOWARDS[2]
                found.append(o.Part(at + kit.Z * (0.075 + 0.025 * stage), colour, out=kit.Z))

    drop = 0.0
    for step, (outline, depth, slope) in enumerate(zip(rims, depths, slopes, strict=True)):
        top = [kit.ground(*q) - kit.Z * drop for q in outline]
        drop += depth / M
        low = [kit.ground(*q) - kit.Z * drop for q in mines._shrunk(outline, slope)]
        heart = np.mean(top, axis=0)
        for a, b, c, d in zip(top, top[1:] + top[:1], low, low[1:] + low[:1], strict=True):
            n = np.cross(b - a, kit.Z)
            n = n if n @ (heart - a) > 0 else -n
            n /= np.linalg.norm(n) or 1.0
            if n @ o.TOWARDS <= 0:
                continue
            tone = 0.9 + 0.26 * float(n @ (-0.71, -0.71, 0.0))
            lay([a, b, d, c], shade(face, tone), 3 * step)
            for f in (0.35, 0.7):
                line = [a + (c - a) * f, b + (d - b) * f]
                line += [line[1] - kit.Z * 0.08, line[0] - kit.Z * 0.08]
                lay(line, shade(face, tone * 0.86), 3 * step + 1)
        lay(low, bench, 3 * step + 1.5)
    kit.made(found)


@o.catches(collieries._fir)
def _fir(p, u, v, z, high) -> None:
    """A fir of four tiers of boughs, round, darker the lower they hang."""
    at = np.array([u, v, z], dtype=float)
    dark, mid, _ = PINES[0]
    found = kit.lathe(at, [(-0.4, 0.11), (0.25 * high, 0.09)], TRUNK, sides=6)
    for k in range(4):
        foot = (0.15 + 0.2 * k) * high
        half = (0.3 - 0.06 * k) * high * 0.72
        tier = [
            (foot + 0.05 * high, half * 0.35),
            (foot, half),
            (foot + (0.42 - 0.04 * k) * high, 0.0),
        ]
        found += kit.lathe(
            at,
            tier,
            mid if k % 2 else [(a + b) / 2 for a, b in zip(dark, mid, strict=True)],
            sides=9,
        )
    kit.made(part for part in found if part.n @ o.TOWARDS > -0.4)


@o.catches(collieries._cone)
def _cone(p, u, v, half, high, colour, lumps=None, power=1.25) -> None:
    seed, many = round(u * 7 + v), 8 if lumps else 0
    kit.made(
        kit.heap((u, v, 0.0), half / o.ROUND * 1.08, high, colour, "gravel", seed, many, lumps)
    )


@o.catches(collieries._stack)
def _stack(p, u, v, tall, brick, band, smoke) -> None:
    tall *= collieries.CHIMNEY_SHARE
    kit.made(kit.chimney((u, v, 0.0), tall + 1.2, 1.08, 0.7, brick, band, square=3.2, half=1.7))


@o.catches(collieries._kiln)
def _kiln(p, u, v, high, stone, ore) -> None:
    """A round stone kiln bound with hoops, its mouth heaped with ore and its draw-hole glowing."""
    at = np.array([u, v, 0.0], dtype=float)
    body = [(0, 2.2), (1.2, 2.12), (high, 1.5)]
    found = kit.lathe(at, body, stone, "rubble", 18, shade(ore, 0.8))
    for share in (0.3, 0.55, 0.8):
        found += kit.hoop(at, high * share, 2.2 - 0.7 * share, 0.16, (70, 60, 56), 18)
    found += kit.heap(at + kit.Z * high, 1.25, 0.6, ore, "gravel", 3)
    out = np.array([-0.3, -0.954, 0.0])
    found += kit.mouth(at + out * 2.12, out, (238, 220, 186), 0.7, 1.1, 0.8, 0.2)
    kit.made(found, still=True)


@o.catches(mines._mound)
def _mound(p, x, y, half, tall, colour) -> None:
    r = half / (o.ROUND * M) * 1.1
    kit.made(kit.heap(kit.spot(x, y), r, tall / M, colour, "earth", round(r * 9), 6))


@o.catches(mines._salt_heap)
def _salt_heap(p, x, y, r, tall) -> None:
    size = r / (o.ROUND * M)
    kit.made(kit.heap(kit.spot(x, y), size, tall / M, mines.SALT, "gravel", 5, 16, mines.PINK_SALT))


FIRES = ((240, 136, 52), (240, 140, 50), (255, 210, 110), (255, 214, 120))


@o.mends(
    "iron_mine",
    "copper_mine",
    "gold_mine",
    "diamond_mine",
    "limestone_quarry",
    "clay_pit",
    "sand_pit",
)
def _mended(name: str, parts: list) -> list:
    if name in ("iron_mine", "copper_mine"):
        kit.glow(parts, *FIRES)
        kit.clad(parts, "brick", collieries.MILL_BRICK)
    if name == "iron_mine":
        kit.clad(parts, "ribbed", (98, 102, 110), least=2)
        kit.clad(parts, "boards", (118, 70, 58), collieries.PLANKS, least=2)
    if name == "gold_mine":
        kit.clad(parts, "boards", (150, 116, 80), (132, 120, 104), (178, 150, 110), least=2)
        kit.clad(parts, "shingles", (214, 164, 58), (232, 182, 58), upright=False, least=1.5)
        kit.glow(parts, (250, 196, 84), (188, 147, 63))
    return parts


@o.mends("salt_works")
def _salt(name: str, parts: list) -> list:
    """Without the steam, which was drawn as balls."""
    return kit.without(parts, lambda q: q.at[:, 2].min() > 6.5 and min(q.rgb) > 205)
