"""Refineries, oil wells, chemical, plastics and nitrogen works: flares that burn, heaps of salt, the kilns' mouths, ground that is
trodden rather than cut out, and a nitrogen works drawn again on its old plan."""

import math

import numpy as np
import old_art as o
from old import crafts_kit
from old import works_kit as kit

from railroads.ui.pixel.art import chemical, oil_crackers, oil_field, plastics
from railroads.ui.pixel.art.painter import shade

KILNS = chemical._chem_lime_kilns
FLARE = plastics._pl_flare


@o.catches(chemical._chem_mound)
def _mound(p, f, centre, radii, tall, colour, rng, lumps=0, lump=0.32, grain=None) -> None:
    at, dark = kit.spot(*f.at(*centre, 0.0)), max(colour) < 100
    finish = "coal" if dark else "gravel"
    lighter = (
        shade(colour, 1.1) if dark else (250, 248, 244) if min(colour) > 190 else shade(colour, 1.1)
    )
    found = kit.heap(
        at, radii[0] * 1.04, tall, colour, finish, round(centre[0] * 7 + centre[1]), 10 if lumps else 0, lighter,
        deep=radii[1] * 1.04,
    )  # fmt: skip
    kit.made(found)


@o.catches(chemical._chem_lime_kilns)
def _lime_kilns(p, f, u, v, count, rng) -> None:
    """The kilns with their draw eyes standing before the leaning wall, lime spilt white before each."""
    KILNS(p, f, u, v, count, rng)
    for k in range(count):
        at = kit.spot(*f.at(u + 4.6 * k + 2.3, v, 0.0))
        out = np.array([0.0, -1.0, 0.0])
        found = kit.mouth(at, out, shade(chemical.CHEM_STONE, 1.08), 1.05, 1.9, 0.9, 0.22)
        dark = [q for q in found if q.finish == "glow"]
        ring = [(math.cos(t), math.sin(t)) for t in np.linspace(0, math.pi, 11)]
        hole = [(0.85, 0.0), *((0.85 * c, 1.9 + 0.85 * s) for c, s in ring), (-0.85, 0.0)]
        plate = [at + (s, -0.24, z) for s, z in hole]
        for q in dark:
            q.at = q.at * (1, 1, 0.5) + (0, -0.03, 0)
        found.insert(0, o.Part(plate, chemical.CHEM_DARK, out=out))
        found += kit.heap(
            at + (0.0, -1.3, 0.0), 1.25, 0.4, chemical.CHEM_LIME, "gravel", k, deep=0.85
        )
        kit.made(found)


@o.catches(plastics._pl_flare)
def _flare(p, f, u, v, tall) -> None:
    FLARE(p, f, u, v, tall)
    kit.made(kit.flame(kit.spot(*f.at(u, v, tall + 2.8)), 2.8, 0.62, (0.5, 0.15)))


@o.mends("mega_refinery")
def _burning(name: str, parts: list) -> list:
    u, v = oil_crackers.FLARE_AT
    return kit.slim(parts) + kit.flame((u, -v, oil_crackers.FLARE_HIGH + 3.2), 9.0, 1.5, (2.6, 0.9))


@o.mends("refinery", "big_refinery")
def _stills(name: str, parts: list) -> list:
    return kit.slim(kit.glow(parts, (252, 164, 62), (216, 88, 26)))


@o.mends(
    "plastics_works", "big_plastics_works", "mega_plastics_works", "mega_chemical_works", "mega_porcelain_works",
)  # fmt: skip
def _great(name: str, parts: list) -> list:
    return kit.slim(parts)


@o.mends("oil_well")
def _well(name: str, parts: list) -> list:
    """Its ground in rounds that run into each other, darker where crude soaked in."""
    soaked = (64, 51, 42)
    parts = kit.without(parts, lambda q: q.at[:, 2].max() < 0.2 and kit.near(q.rgb, soaked))
    turns = np.linspace(0, 2 * math.pi, 25)[:-1]

    def round_(u: float, v: float, a: float, b: float, colour, z: float) -> o.Part:
        rim = [(u + a * math.cos(t), -v + b * math.sin(t), 0.0) for t in turns]
        rim = kit.wavy(rim, round(u * 9 + v), 0.8, 0.3)
        return o.Part([(x, y, z) for x, y, _ in rim], colour, "earth", out=kit.Z)

    laid = [
        round_(u, v, r * 1.15, r * 1.15, (142, 118, 84), 0.04 + 0.002 * k)
        for k, (u, v, r) in enumerate(oil_field.TRODDEN)
    ]
    laid += [
        round_(u, v, long * 0.5, wide * 0.5, (92, 72, 50), 0.062 + 0.002 * k)
        for k, (u, v, long, wide) in enumerate(oil_field.SOAKED_AT)
    ]
    kit.glow(parts, (244, 128, 40), (255, 226, 130))
    return laid + parts


WALL, ROOF, SIGN = (210, 190, 146), (140, 124, 92), (238, 232, 214)
GLASS, BRICK = (58, 76, 100), (134, 69, 48)


def _window(at, along, wide: float, high: float, cols: int = 3, rows: int = 3) -> list:
    """A works window: a pale frame, small panes and a sill, on a wall that runs `along`."""
    up = kit.Z
    middle = np.asarray(at, dtype=float) + up * high / 2
    found = [
        kit.quad(middle, along, up, wide + 0.3, high + 0.3, SIGN, off=0.03),
        kit.quad(middle, along, up, wide, high, GLASS, "glass", off=0.05),
    ]
    for k in range(1, cols):
        found.append(
            kit.quad(
                middle + along * wide * (k / cols - 0.5), along, up, 0.07, high, SIGN, off=0.07
            )
        )
    for k in range(1, rows):
        found.append(
            kit.quad(middle + up * high * (k / rows - 0.5), along, up, wide, 0.07, SIGN, off=0.07)
        )
    out = np.cross(along, up)
    sill = np.asarray(at, dtype=float) - up * 0.22
    foot = np.array([sill - along * (wide / 2 + 0.25), sill + along * (wide / 2 + 0.25)])
    foot = np.array([foot[0] + out * 0.28, foot[1] + out * 0.28, foot[1], foot[0]])
    return found + o.hexahedron(foot, foot + up * 0.16, shade(WALL, 1.16), None)


@o.mends("nitrogen_works")
def _nitrogen(name: str, parts: list) -> list:
    """The old plan with real parts: a rendered hall behind a parapet, roof lights, a vent, a brick stack, windows in two rows, a
    loading door under a canopy, the name on a board and crates of fertiliser."""
    a, high = 6.65, 8.4
    dark, pale = shade(WALL, 0.62), shade(WALL, 1.14)
    x, y = kit.X, kit.Y
    found = [q for q in kit.box((-a, -a, 0), (a, a, high), WALL, None, "concrete") if q.n[2] < 0.5]
    found.append(kit.quad((0, 0, high - 0.55), x, y, 2 * a - 0.6, 2 * a - 0.6, ROOF, "concrete"))
    for low, top in (
        ((-a, -a), (a, -a + 0.35)), ((-a, a - 0.35), (a, a)), ((-a, -a), (-a + 0.35, a)), ((a - 0.35, -a), (a, a)),
    ):  # fmt: skip
        found += kit.box((*low, high - 0.6), (*top, high), shade(WALL, 0.96), pale)
    ledge = a + 0.12
    found += [
        q
        for q in kit.box((-ledge, -ledge, 0), (ledge, ledge, 0.9), dark, dark)
        if abs(q.n[2]) < 0.5 or q.n[2] > 0.5
    ]
    found += kit.box((-ledge, -ledge, high - 1.15), (ledge, ledge, high - 0.85), pale, pale)[:4]
    for k in range(5):
        s = -a + 0.3 + (2 * a - 0.6) * k / 4
        found += kit.box(
            (s - 0.3, -a - 0.14, 0.9), (s + 0.3, -a, high - 1.15), WALL, None, "concrete"
        )
        found += kit.box(
            (a, s - 0.3, 0.9), (a + 0.14, s + 0.3, high - 1.15), WALL, None, "concrete"
        )
    bay = (2 * a - 0.6) / 4
    middles = [-a + 0.3 + bay * (k + 0.5) for k in range(4)]
    for k, s in enumerate(middles):
        found += _window((s, -a, 1.55), x, 1.7, 2.0)
        if k > 1:
            found += _window((s, -a, 4.5), x, 1.7, 2.2)
            found += _window((a, s, 1.55), y, 1.7, 2.0)
            found += _window((a, s, 4.5), y, 1.7, 2.2)
    board = np.array([(middles[0] + middles[1]) / 2, -a - 0.16, 5.55])
    found += kit.box(
        board - (2.75, 0.1, 1.0), board + (2.75, 0.0, 1.0), shade(SIGN, 0.6), shade(SIGN, 0.7)
    )
    found.append(kit.quad(board - (0, 0.1, 0), x, kit.Z, 5.2, 1.7, SIGN, off=0.02))
    left = board + (-2.4, -0.13, -0.42)
    found += crafts_kit.word(left, left + (4.8, 0, 0), kit.Z * 0.84, "NITROGEN", (62, 74, 92))
    door, wide = (middles[0] + middles[1]) / 2, 3.8
    found.append(kit.quad((a, door, 2.3), y, kit.Z, wide + 0.5, 4.85, pale, off=0.15))
    found.append(kit.quad((a, door, 2.2), y, kit.Z, wide, 4.4, (54, 48, 52), "boards", off=0.18))
    found.append(kit.quad((a, door, 2.2), y, kit.Z, 0.1, 4.4, (30, 26, 28), off=0.2))
    found += kit.box(
        (a, door - wide / 2 - 0.5, 4.75), (a + 1.5, door + wide / 2 + 0.5, 4.95), dark, ROOF
    )
    found.append(kit.quad((a, door, 5.95), y, kit.Z, wide - 0.6, 1.2, GLASS, "glass", off=0.05))
    for k in range(5):
        found.append(kit.quad((a, door - 1.6 + 0.8 * k, 5.95), y, kit.Z, 0.08, 1.2, SIGN, off=0.07))
    for near, far in ((-5.6, -0.4), (0.2, 5.4)):
        low, rise = high - 0.55, 1.25
        ridge = [np.array([s, -2.8, low + rise]) for s in (near, far)]
        rims = [[np.array([s, -2.8 + d, low + 0.45]) for s in (near, far)] for d in (-1.35, 1.35)]
        found += kit.box((near, -4.15, low), (far, -1.45, low + 0.45), shade(ROOF, 0.8), None)
        found.append(
            o.Part([*rims[0], ridge[1], ridge[0]], (150, 190, 214), "glass", out=(0, -1, 1))
        )
        found.append(
            o.Part([*rims[1], ridge[1], ridge[0]], (150, 190, 214), "glass", out=(0, 1, 1))
        )
        for end, way in ((0, -1), (1, 1)):
            found.append(
                o.Part([rims[0][end], rims[1][end], ridge[end]], shade(ROOF, 0.9), out=(way, 0, 0))
            )
        for k in range(1, 7):
            t = k / 7
            foot, head = (
                rims[0][0] + (rims[0][1] - rims[0][0]) * t,
                ridge[0] + (ridge[1] - ridge[0]) * t,
            )
            side = x * 0.04
            lift = np.array([0, -0.02, 0.02])
            found.append(
                o.Part(
                    [
                        foot - side + lift,
                        foot + side + lift,
                        head + side + lift,
                        head - side + lift,
                    ],
                    SIGN,
                    out=(0, -1, 1),
                )
            )
    found += kit.box(
        (3.6, 1.6, high - 0.55), (5.0, 3.2, high + 1.1), shade(ROOF, 0.85), shade(ROOF, 1.1)
    )
    for k in range(4):
        found.append(
            kit.quad(
                (4.3, 1.6, high + 0.05 + 0.28 * k), x, kit.Z, 1.1, 0.09, (60, 54, 42), off=0.03
            )
        )
    found += kit.chimney(
        (0.6, 2.6, high - 0.55),
        14.4,
        1.35,
        0.85,
        BRICK,
        (220, 220, 214),
        hoops=(0.35, 0.62),
        square=1.7,
        half=1.6,
    )
    for at, size in (((8.9, -5.2), 1.05), ((8.6, -2.6), 1.05), ((8.75, -3.9), 0.9)):
        low = 0.0 if size > 1 else 2.1
        corner, far = (
            np.array([at[0] - size, at[1] - size, low]),
            np.array([at[0] + size, at[1] + size, low + 2 * size]),
        )
        found += kit.box(corner, far, (176, 112, 70), (190, 126, 82), "planks", "planks")
        for s in (-size * 0.92, size * 0.92):
            for z in (0.12, 2 * size - 0.12):
                found.append(
                    kit.quad(
                        (at[0], at[1] - size, low + z),
                        x,
                        kit.Z,
                        2 * size,
                        0.2,
                        (150, 92, 56),
                        off=0.03,
                    )
                )
                found.append(
                    kit.quad(
                        (at[0] + size, at[1], low + z),
                        y,
                        kit.Z,
                        2 * size,
                        0.2,
                        (150, 92, 56),
                        off=0.03,
                    )
                )
            found.append(
                kit.quad(
                    (at[0] + s, at[1] - size, low + size),
                    x,
                    kit.Z,
                    0.2,
                    2 * size,
                    (150, 92, 56),
                    off=0.04,
                )
            )
            found.append(
                kit.quad(
                    (at[0] + size, at[1] + s, low + size),
                    y,
                    kit.Z,
                    0.2,
                    2 * size,
                    (150, 92, 56),
                    off=0.04,
                )
            )
    for part in found:
        part.uv = part.uv if part.finish == "brick" else None
    return found
