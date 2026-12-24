"""What the works of heavy and modern industry share when their old drawings are taken apart (`../old_art.py`): heaps that
are heaps, fire that glows, dials that tell the time and walls covered by the colour they were drawn in.

    from old import works_kit as kit
"""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Iterable, Sequence
from itertools import pairwise

import numpy as np
import old_art as o

from railroads.ui.pixel.art.parts import METRE

M = METRE
X, Y, Z = np.eye(3)
SPANS = {
    "brick": (4.0, 4.0),
    "tiles": (4.2, 4.2),
    "slates": (4.2, 4.2),
    "seams": (4.2, 4.2),
    "shingles": (4.2, 4.2),
    "boards": (4.0, 4.0),
    "planks": (4.0, 4.0),
    "ashlar": (4.0, 4.0),
    "rubble": (4.0, 4.0),
    "ribbed": (3.2, 3.2),
    "concrete": (8.0, 8.0),
}
"""How many metres a covering's picture takes across and up, as in `build_old.py`."""
FIRE = ((255, 246, 214), (255, 206, 92), (240, 122, 34), (186, 58, 30))
"""White-hot, yellow, orange and red-hot."""


if not hasattr(o, "TAKES_MADE"):
    _parts_of = o.parts_of

    def _with_made(op: dict) -> list[o.Part]:
        if op["op"] != "made":
            return _parts_of(op)
        return [
            o.Part(q.at.copy(), q.rgb, q.finish, q.fine, q.soft, q.uv, q.n) for q in op["parts"]
        ]

    o.parts_of, o.TAKES_MADE = _with_made, True


def made(parts: Iterable[o.Part], still: bool | float | None = None) -> None:
    """Notes down faces ready made, as one thing, which stays where it stands if `still`, whatever was drawn before it."""
    o.note("made", parts=list(parts), rgb=[0, 0, 0], still=still)


def spot(x: float, y: float) -> np.ndarray:
    """The place in metres of a point of the old picture."""
    return np.array(o.place(x, y)[0])


def ground(x: float, y: float) -> np.ndarray:
    """The place on the ground of a point of the old picture that was moved over the ground from where it was known."""
    return np.array(o.place(x, y, upright=False)[0])


# Shapes ---------------------------------------------------------------------------------------------


def lathe(
    at: Sequence[float],
    profile: Sequence[tuple[float, float]],
    colour: Sequence[float],
    finish: str = "matte",
    sides: int | None = None,
    cap: Sequence[float] | None = None,
    turn: float = 0.0,
    soft: bool = True,
) -> list[o.Part]:
    """A round thing on an upright axis over `at` through (height, radius), each ring of it covered with `finish`."""
    at = np.asarray(at, dtype=float)
    big = max(r for _, r in profile)
    sides = sides or max(8, min(32, round(9 + 5 * big)))
    turns = turn + np.linspace(0, 2 * math.pi, sides + 1)
    rim = np.c_[np.cos(turns), np.sin(turns), np.zeros(sides + 1)]
    wide, high = SPANS.get(finish, (1.0, 1.0))
    found = []
    up = 0.0
    for (h0, r0), (h1, r1) in pairwise(profile):
        slant = math.hypot(h1 - h0, r1 - r0)
        for k in range(sides):
            corners = [
                at + r0 * rim[k] + Z * h0,
                at + r0 * rim[k + 1] + Z * h0,
                at + r1 * rim[k + 1] + Z * h1,
                at + r1 * rim[k] + Z * h1,
            ]
            around = [turns[k] * big / wide, turns[k + 1] * big / wide]
            uv = [
                (around[0], up / high),
                (around[1], up / high),
                (around[1], (up + slant) / high),
                (around[0], (up + slant) / high),
            ]
            if r1 < 1e-6:
                corners, uv = corners[:3], uv[:3]
            elif r0 < 1e-6:
                corners, uv = [corners[0], *corners[2:]], [uv[0], *uv[2:]]
            middle = (rim[k] + rim[k + 1]) * (h1 - h0) + Z * 2 * (r0 - r1)
            found.append(
                o.Part(
                    corners,
                    colour,
                    finish,
                    soft=soft,
                    uv=uv if finish in SPANS else None,
                    out=middle,
                )
            )
        up += slant
    h, r = profile[-1]
    if r > 1e-6 and cap is not None:
        found.append(o.Part([at + r * q + Z * h for q in rim[:-1]], cap, out=Z))
    return found


def hoop(at, h: float, r: float, wide: float, colour, sides: int | None = None) -> list[o.Part]:
    """A band `wide` high lying round something round, `h` up."""
    r += 0.03
    return lathe(
        at, [(h - wide / 2, r - 0.02), (h - wide / 2, r), (h + wide / 2, r), (h + wide / 2, r - 0.02)],
        colour, sides=sides or max(12, min(32, round(9 + 5 * r))),
    )  # fmt: skip


def heap(
    at: Sequence[float],
    r: float,
    high: float,
    colour: Sequence[float],
    finish: str = "gravel",
    seed: int = 0,
    lumps: int = 0,
    lump: Sequence[float] | None = None,
    deep: float | None = None,
) -> list[o.Part]:
    """A heap of loose stuff: a cone worn round at its top whose foot wanders, with a few lumps lying on it. `deep` is how
    far it reaches along y if not as far as along x."""
    rng = random.Random(seed)
    at = np.asarray(at, dtype=float)
    sides = max(9, min(18, round(8 + 3 * r)))
    out = [rng.uniform(0.86, 1.08) for _ in range(sides)]
    turns = [2 * math.pi * k / sides for k in range(sides)]
    lie = (deep or r) / r
    loops = []
    for h, share in ((0.0, 1.0), (0.28, 0.74), (0.6, 0.45), (0.87, 0.2), (1.0, 0.0)):
        loops.append(
            [
                at
                + np.array(
                    [
                        r * share * (1 + (w - 1) * (1 - h)) * math.cos(t),
                        r * lie * share * (1 + (w - 1) * (1 - h)) * math.sin(t),
                        high * h * (1 + (rng.uniform(-0.05, 0.05) if 0 < h < 1 else 0)),
                    ]
                )
                for w, t in zip(out, turns, strict=True)
            ]
        )
    found = []
    for low, top in pairwise(loops):
        for k in range(sides):
            j = (k + 1) % sides
            for tri in ((low[k], low[j], top[j]), (low[k], top[j], top[k])):
                if np.linalg.norm(np.cross(tri[1] - tri[0], tri[2] - tri[0])) > 1e-6:
                    found.append(o.Part(list(tri), colour, finish, soft=True, out=Z))
    for _ in range(lumps):
        t, share = rng.uniform(0, 2 * math.pi), rng.uniform(0.25, 0.95)
        h = np.interp(share, (0.0, 0.2, 0.45, 0.74, 1.0), (1.0, 0.87, 0.6, 0.28, 0.0))
        q = at + np.array([r * share * math.cos(t), r * lie * share * math.sin(t), high * h])
        size = rng.uniform(0.07, 0.15) * min(1.0, 0.5 + r / 4)
        tone = rng.uniform(0.82, 1.2)
        found += stone(q, size, [min(255, c * tone) for c in lump or colour], rng)
    return found


def stone(at, size: float, colour, rng: random.Random) -> list[o.Part]:
    """A lump of anything: a crooked eight-sided thing."""
    ends = [
        np.asarray(at, dtype=float) + size * rng.uniform(0.75, 1.25) * way
        for way in (X, Y, -X, -Y, Z * 0.8)
    ]
    return [
        o.Part([ends[k], ends[(k + 1) % 4], ends[4]], colour, out=Z + (ends[k] - at) * 2)
        for k in range(4)
    ]


def flame(at, high: float, r: float, lean: Sequence[float] = (0.0, 0.0), blue: bool = False):
    """A flame standing on `at`: a drop of red-hot orange round one of orange and one of yellow, which show on the viewer's side."""
    at = np.asarray(at, dtype=float)
    lean = np.array([*lean, 0.0])
    found = []
    burning = ((206, 84, 30), (244, 132, 40), (255, 206, 92))
    paints = ((92, 160, 250), (164, 212, 255), (238, 248, 255)) if blue else burning
    for k, colour in enumerate(paints):
        size = 1.0 - 0.3 * k
        foot = at + o.TOWARDS * r * 0.75 * k + Z * high * 0.03 * k
        drop = [(0.0, 0.42), (0.16, 0.86), (0.34, 1.0), (0.6, 0.62), (0.82, 0.24), (1.0, 0.0)]
        for part in lathe(
            foot, [(h * high * size, w * r * size) for h, w in drop], colour, "glow", 9
        ):
            rise = (part.at[:, 2] - foot[2]) / max(high, 1e-6)
            part.at = part.at + lean * rise[:, None] ** 2
            found.append(part)
    return found


def quad(at, along, up, w: float, h: float, colour, finish="matte", fine=False, off=0.0) -> o.Part:
    """An upright or lying oblong `w` by `h` about its middle `at`, facing along x up."""
    at, along, up = (np.asarray(q, dtype=float) for q in (at, along, up))
    out = np.cross(along, up)
    corners = [
        at + along * a * w / 2 + up * b * h / 2 + out * off
        for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))
    ]
    return o.Part(corners, colour, finish, fine=fine, out=out)


def box(low, high, colour, top=None, finish="matte", roof="matte") -> list[o.Part]:
    """A box between two corners."""
    (x0, y0, z0), (x1, y1, z1) = low, high
    foot = np.array([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], dtype=float)
    found = o.hexahedron(foot, foot + Z * (z1 - z0), colour, top)
    for part in found:
        part.finish = roof if part.n[2] > 0.9 else finish
    return found


def rod(a, b, r: float, colour, finish="matte", sides: int = 6, cap=None) -> list[o.Part]:
    """A round rod from `a` to `b`."""
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    axis = (b - a) / (np.linalg.norm(b - a) or 1.0)
    found = o.round_body([(a, r), (b, r)], axis, colour, cap, sides)
    for part in found:
        part.finish = finish
    return found


def cogwheel(at, out, r: float, colour, teeth: int = 16, thick: float = 0.3, spokes: int = 6):
    """A cast wheel standing on edge about its middle `at`, facing `out`: teeth round a rim, spokes and a boss."""
    at, out = np.asarray(at, dtype=float), np.asarray(out, dtype=float)
    along = np.cross(Z, out)

    def on(t: float, k: float, off: float) -> np.ndarray:
        return at + r * k * (along * math.cos(t) + Z * math.sin(t)) + out * off

    found = []
    near = thick / 2
    step = 2 * math.pi / teeth
    dark = [c * 0.8 for c in colour]
    for k in range(teeth):
        a, b, m0, m1 = k * step, (k + 1) * step, (k + 0.25) * step, (k + 0.75) * step
        found.append(
            o.Part(
                [on(q, w, near) for q, w in ((a, 0.72), (b, 0.72), (b, 0.9), (a, 0.9))],
                colour,
                out=out,
            )
        )
        found.append(
            o.Part(
                [on(q, 0.9, z) for q, z in ((a, near), (b, near), (b, -near), (a, -near))],
                dark,
                soft=True,
                out=on((a + b) / 2, 1, 0) - at,
            )
        )
        found.append(
            o.Part(
                [on(q, 0.72, z) for q, z in ((a, near), (b, near), (b, -near), (a, -near))],
                dark,
                soft=True,
                out=at - on((a + b) / 2, 1, 0),
            )
        )
        found.append(
            o.Part(
                [on(m0, 0.9, near), on(m1, 0.9, near), on(m1, 1.0, near), on(m0, 1.0, near)],
                colour,
                out=out,
            )
        )
        found.append(
            o.Part(
                [on(m0, 1.0, near), on(m1, 1.0, near), on(m1, 1.0, -near), on(m0, 1.0, -near)],
                dark,
                out=on((a + b) / 2, 1, 0) - at,
            )
        )
    for k in range(spokes):
        t = 2 * math.pi * k / spokes + 0.3
        side = (-along * math.sin(t) + Z * math.cos(t)) * 0.07 * r
        a, b = on(t, 0.1, near * 0.5), on(t, 0.76, near * 0.5)
        found.append(o.Part([a - side, b - side, b + side, a + side], colour, out=out))
    found += o.round_body(
        [(at - out * near, 0.2 * r), (at + out * near * 1.3, 0.18 * r)], out, colour, dark, 10
    )
    return found


def dial(at, along, up, r: float, hands=(10.17, 0.0), rim=(214, 172, 66), face=(244, 240, 226)):
    """A clock on a wall: a gilt rim, a white face, a mark for each hour and two black hands. `hands` is the hour, and how
    many minutes past it if not told by its fraction."""
    at, along, up = (np.asarray(q, dtype=float) for q in (at, along, up))
    out = np.cross(along, up)
    ring = [(math.cos(t), math.sin(t)) for t in np.linspace(0, 2 * math.pi, 25)[:-1]]

    def disc(size: float, off: float, colour) -> o.Part:
        return o.Part(
            [at + (along * a + up * b) * size + out * off for a, b in ring], colour, out=out
        )

    def mark(angle: float, r0: float, r1: float, wide: float, off: float, colour) -> o.Part:
        way = along * math.sin(angle) + up * math.cos(angle)
        side = np.cross(way, out)
        spots = [way * r0 - side * wide, way * r0 + side * wide]
        spots += [way * r1 + side * wide * 0.6, way * r1 - side * wide * 0.6]
        return o.Part([at + q + out * off for q in spots], colour, out=out)

    dark = (38, 34, 36)
    found = [disc(r * 1.13, 0.05, rim), disc(r, 0.07, face)]
    for k in range(12):
        long = 0.24 if k % 3 == 0 else 0.15
        found.append(mark(k * math.pi / 6, r * (0.94 - long), r * 0.94, r * 0.035, 0.08, dark))
    hour, minute = hands[0], hands[1] or (hands[0] % 1) * 60
    found.append(mark(hour * math.pi / 6, -r * 0.12, r * 0.52, r * 0.055, 0.09, dark))
    found.append(mark(minute * math.pi / 30, -r * 0.14, r * 0.78, r * 0.04, 0.1, dark))
    return found


# What is put right once everything lies in order -------------------------------------------------------


def near(a: Sequence[float], b: Sequence[float], by: float = 5.0) -> bool:
    return max(abs(p - q) for p, q in zip(a, b, strict=True)) <= by


def glow(parts: list[o.Part], *colours: Sequence[float], by: float = 5.0) -> list[o.Part]:
    """Has everything in these colours glow of itself."""
    for part in parts:
        if any(near(part.rgb, colour, by) for colour in colours):
            part.finish = "glow"
    return parts


def cover(
    parts: list[o.Part],
    finish: str,
    *colours: Sequence[float],
    least: float = 1.5,
    upright: bool | None = True,
    rgb: Sequence[float] | None = None,
    by: float = 5.0,
) -> list[o.Part]:
    """Covers faces of these colours bigger than `least` square metres, only the `upright` ones or only the rest if said
    so, in `rgb` if they are to have another colour."""
    for part in parts:
        if part.finish not in ("matte", "brick", "tiles", "slates") or part.fine:
            continue
        if upright is not None and (abs(part.n[2]) < 0.35) != upright:
            continue
        if any(near(part.rgb, colour, by) for colour in colours) and o._area(part.at) > least:
            part.finish, part.uv = finish, None
            if rgb is not None:
                part.rgb = rgb
    return parts


def paint(parts: list[o.Part], old: Sequence[float], new: Sequence[float], by: float = 5.0):
    """Changes one colour for another."""
    for part in parts:
        if near(part.rgb, old, by):
            part.rgb = list(new)
    return parts


def without(parts: list[o.Part], unwanted: Callable[[o.Part], bool]) -> list[o.Part]:
    return [part for part in parts if not unwanted(part)]


def back_to_ground(parts: list[o.Part], chosen: Callable[[o.Part], bool]) -> list[o.Part]:
    """Things drawn over what stands before them, set back on the ground along the way to the viewer."""
    some = [part for part in parts if chosen(part)]
    if some:
        low = min(part.at[:, 2].min() for part in some)
        for part in some:
            part.at = part.at - o.TOWARDS * low / o.TOWARDS[2]
    return parts


def slim(parts: list[o.Part], least: float = 0.006) -> list[o.Part]:
    """A great works without what nobody ever sees: the far sides of things, as the map is looked at from one side alone, and
    specks smaller than `least` square metres. Its rails and posts are left whole rather than cut up for their shade."""
    found = []
    for part in parts:
        if part.n @ o.TOWARDS < -0.05 or (not part.fine and o._area(part.at) < least):
            continue
        if len(part.at) == 4:
            a, b, c, _ = part.at
            if min(np.linalg.norm(b - a), np.linalg.norm(c - b)) < 0.5:
                part.soft = True
        found.append(part)
    return found


# Things several works have ----------------------------------------------------------------------------

SLEEPER, RAIL = (82, 64, 50), (150, 152, 158)


def track(
    a: Sequence[float],
    b: Sequence[float],
    gauge: float = 1.44,
    bed: Sequence[float] | None = (108, 100, 90),
    every: float = 0.72,
    sleeper: Sequence[float] = SLEEPER,
) -> None:
    """A siding on the ground from `a` to `b`: a low bed of ballast, sleepers and two rails."""
    a, b = np.array([*a[:2], 0.0]), np.array([*b[:2], 0.0])
    long = np.linalg.norm(b - a)
    way = (b - a) / long
    side = np.array([-way[1], way[0], 0.0])
    if bed is not None:
        far = gauge * 0.92
        rim = [a - side * far, b - side * far, b + side * far, a + side * far]
        o.note(
            "ground",
            at=[tuple(q) for q in rim],
            surface="",
            finish="gravel",
            rgb=list(bed),
            kerb=True,
        )
    found = []
    for k in range(int((long - 0.3) / every) + 1):
        middle = a + way * (0.3 + k * every)
        ends = [middle - side * gauge * 0.88, middle + side * gauge * 0.88]
        found += [
            q for q in slab(ends[0], ends[1], 0.24, 0.05, 0.09, sleeper) if q.n @ o.TOWARDS > 0
        ]
    for off in (-gauge / 2, gauge / 2):
        found += [
            q
            for q in slab(a + side * off, b + side * off, 0.09, 0.09, 0.2, RAIL, "metal")
            if q.n @ o.TOWARDS > 0
        ]
    made(found)


def slab(a, b, wide: float, z0: float, z1: float, colour, finish="matte") -> list[o.Part]:
    """A straight bar with square edges lying from `a` to `b`, from `z0` up to `z1`."""
    a, b = np.array([*a[:2], 0.0]), np.array([*b[:2], 0.0])
    way = (b - a) / np.linalg.norm(b - a)
    side = np.array([-way[1], way[0], 0.0]) * wide / 2
    foot = np.array([a - side, b - side, b + side, a + side])
    found = o.hexahedron(foot + Z * z0, foot + Z * z1, colour, None)
    for part in found:
        part.finish = finish
    return found


def chimney(
    at,
    tall: float,
    foot: float,
    head: float,
    brick: Sequence[float],
    band: Sequence[float] | None = None,
    crown: Sequence[float] = (66, 48, 44),
    hoops: Sequence[float] = (0.3, 0.55, 0.78),
    square: float = 0.0,
    soot: bool = True,
    half: float | None = None,
    hoop_paint: Sequence[float] = (58, 50, 50),
    hoop_wide: float = 0.14,
) -> list[o.Part]:
    """A round brick stack `tall` metres from `at`, `foot` and `head` round at its ends, sootier the higher: hoops at these
    shares of its height, a band under a corbelled crown, and if `square` a plinth so high to stand on, `half` metres
    either side."""
    at = np.asarray(at, dtype=float)
    found = []
    if square:
        half = half or foot * 1.15
        found += box(at + (-half, -half, 0), at + (half, half, square), brick, finish="brick")
        rim = half + 0.12
        lid = band or brick
        found += box(at + (-rim, -rim, square - 0.35), at + (rim, rim, square), lid)
    shaft = tall - square
    up = at + Z * square

    def girth(h: float) -> float:
        return foot + (head - foot) * h / (shaft - 1.3)

    tones = (1.0, 0.95, 0.87, 0.76) if soot else (1.0,)
    levels = [(shaft - 1.3) * k / len(tones) for k in range(len(tones) + 1)]
    for low, high, tone in zip(levels, levels[1:], tones, strict=False):
        paint_ = [c * tone for c in brick]
        found += lathe(up, [(low, girth(low)), (high, girth(high))], paint_, "brick", 18)
    for share in hoops:
        found += hoop(up, shaft * share, girth(shaft * share), hoop_wide, hoop_paint, 18)
    if band is not None:
        found += hoop(up, shaft - 2.3, girth(shaft - 2.3) + 0.02, 0.55, band, 18)
    top = shaft - 1.3
    crown = [(top, head), (top + 0.45, head * 1.26), (top + 1.3, head * 1.26), (top + 1.3, head)]
    found += lathe(up, [*crown, (top + 0.7, head * 0.9)], crown_colour(brick, soot), sides=18)
    found.append(disc(up + Z * (top + 0.75), head * 0.92, (22, 20, 20), 18))
    return found


def crown_colour(brick: Sequence[float], soot: bool) -> list[float]:
    return [c * 0.42 + 6 for c in brick] if soot else list(brick)


def disc(at, r: float, colour, sides: int = 16, finish: str = "matte") -> o.Part:
    ring = [(math.cos(t), math.sin(t), 0.0) for t in np.linspace(0, 2 * math.pi, sides + 1)[:-1]]
    return o.Part(
        [np.asarray(at, dtype=float) + r * np.array(q) for q in ring], colour, finish, out=Z
    )


def mouth(at, out, brick, half: float, spring: float, deep: float = 1.6, jut: float = 0.35) -> list:
    """A firing mouth: an arch of brick standing a little out of a round wall at `at`, and the fire in it."""
    along = np.cross(Z, out)

    def arch(half: float, spring: float, off: float) -> list[np.ndarray]:
        spots = [(-half, 0.0), (half, 0.0)]
        spots += [
            (half * math.cos(t), spring + half * math.sin(t))
            for t in np.linspace(0, math.pi, 9)[1:-1]
        ]
        spots = [(-half, 0.0), (half, 0.0), (half, spring), *spots[2:], (-half, spring)]
        return [at + along * s + out * off + Z * z for s, z in spots]

    front, back = arch(half, spring, jut), arch(half, spring, -deep)
    light = [min(255, c * 1.14) for c in brick]
    found = [o.Part(front, light, "brick", out=out)]
    middle = at + Z * spring / 2
    for k in range(1, len(front) - 1):
        side = [front[k], front[k + 1], back[k + 1], back[k]]
        found.append(
            o.Part(side, light, soft=k > 1, out=sum(side) / 4 - middle - out * (jut - deep) / 2)
        )
    for share, colour in ((0.68, (238, 112, 30)), (0.42, (255, 206, 92)), (0.24, (255, 240, 200))):
        low = share * 0.95 if share > 0.6 else share
        fire = arch(half * share, spring * low, jut + 0.05 - 0.04 * share)
        found.append(o.Part(fire, colour, "glow", out=out))
    return found


# Drawings that lay layers over the rest themselves -----------------------------------------------------


def shade_of(rgb: Sequence[float], base: Sequence[float], by: float = 9.0) -> bool:
    """Whether a colour is another one lit or shaded."""
    k = sum(a * b for a, b in zip(rgb, base, strict=True)) / sum(b * b for b in base)
    return 0.45 < k < 1.35 and max(abs(a - k * b) for a, b in zip(rgb, base, strict=True)) <= by


def clad(parts: list[o.Part], finish: str, *bases: Sequence[float], least=0.4, upright=True):
    """Covers every upright (or every other) face painted in a shade of these colours."""
    for part in parts:
        if (
            part.finish == "matte"
            and (abs(part.n[2]) < 0.35) == upright
            and any(shade_of(part.rgb, base) for base in bases)
            and o._area(part.at) > least
        ):
            part.finish, part.uv = finish, None
    return parts


def merged(layer: o.Recorder, clip: list | None, open_: bool) -> None:
    """A layer laid over the rest through an outline, which is an opening in a wall if `open_`: then the first thing on it is
    the dark of the room behind, which gets a floor and a back wall."""
    if clip is None or len(o.OPS) == layer.since:
        return
    if open_:
        mouth = np.array([spot(*q) for q in clip])
        plate = o.OPS[layer.since]
        n = o.newell(mouth)
        n = n if n @ o.TOWARDS > 0 else -n
        way = (mouth[1] - mouth[0]) / np.linalg.norm(mouth[1] - mouth[0]) * 13
        a, b, up = mouth[0] - way, mouth[1] + way, Z * 16
        back = -n * 13
        about = {"calls": plate["calls"], "known": True, "op": "poly"}
        o.OPS[layer.since : layer.since + 1] = [
            {"op": "hole", "calls": plate["calls"], "at": mouth.tolist(), "rgb": [0, 0, 0]},
            about | {"at": [a + back, b + back, b + back + up, a + back + up], "rgb": plate["rgb"]},
            about | {"at": [a, b, b + back, a + back], "rgb": [c * 1.3 for c in plate["rgb"]]},
        ]
    o.cut_to(layer, clip)
    if open_:
        o.OPS[layer.since].pop("inside", None)


def wavy(at: Sequence[Sequence[float]], seed: int, step: float = 0.9, far: float = 0.3) -> list:
    """An outline on the ground whose edge wanders, for ground with a hole in it."""
    rng = random.Random(seed)
    found = []
    for a, b in pairwise([*at, at[0]]):
        a, b = np.array(a[:2], dtype=float), np.array(b[:2], dtype=float)
        long = np.linalg.norm(b - a)
        if long < 1e-6:
            continue
        side = np.array([a[1] - b[1], b[0] - a[0]]) / long
        n = max(1, round(long / step))
        for k in range(n):
            q = a + (b - a) * k / n + side * rng.uniform(-far, far)
            found.append((float(q[0]), float(q[1]), 0.0))
    return found


def round_hole(at: Sequence[Sequence[float]], hole: Sequence[Sequence[float]]) -> list[list]:
    """The two halves of an outline round a hole."""
    rim, gap = [np.array(q[:2]) for q in at], [np.array(q[:2]) for q in hole]

    def area(loop) -> float:
        return sum(a[0] * b[1] - a[1] * b[0] for a, b in pairwise([*loop, loop[0]]))

    if area(rim) * area(gap) < 0:
        gap = gap[::-1]

    def clear(p, q) -> bool:
        def side(a, b, c) -> float:
            return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

        return not any(
            side(p, q, a) * side(p, q, b) < 0 and side(a, b, p) * side(a, b, q) < 0
            for a, b in pairwise([*gap, gap[0]])
        )

    def nearest(q) -> int:
        """The nearest corner outside that can be reached without crossing the hole."""
        order = sorted(range(len(rim)), key=lambda i: np.linalg.norm(rim[i] - q))
        return next((i for i in order if clear(rim[i], q)), order[0])

    def along(loop: list, i: int, j: int) -> list:
        return loop[i : j + 1] if i <= j else [*loop[i:], *loop[: j + 1]]

    half = len(gap) // 2
    first, other = nearest(gap[0]), nearest(gap[half])
    halves = (
        [*along(rim, first, other), *along(gap, 0, half)[::-1]],
        [*along(rim, other, first), *along(gap, half, 0)[::-1]],
    )
    return [[(float(q[0]), float(q[1]), 0.0) for q in loop] for loop in halves]


def inside_of(at: Sequence[Sequence[float]], q: Sequence[float]) -> bool:
    odd = False
    for a, b in pairwise([*at, at[0]]):
        if (a[1] > q[1]) != (b[1] > q[1]):
            odd ^= q[0] < a[0] + (b[0] - a[0]) * (q[1] - a[1]) / (b[1] - a[1])
    return odd


def lift_ground(hole: Sequence[Sequence[float]], seed: int = 0) -> None:
    """Takes all ground laid so far away inside an outline, so that the grass of the map shows there."""
    gap = wavy(hole, seed, far=0.12)
    round_ = np.array([(q[0], q[1], 0.0) for q in hole[:: max(1, len(hole) // 12)]])
    found = []
    for op in o.OPS:
        if op["op"] != "ground":
            found.append(op)
            continue
        within = [inside_of(op["at"], q) for q in gap]
        if all(within):
            rim = op["at"] if op.get("kerb") else wavy(op["at"], seed + 1)
            found += [op | {"at": half, "kerb": True} for half in round_hole(rim, gap)]
        elif any(within):
            rest = o.outside(o.Part(op["at"], (0, 0, 0), out=Z), round_, Z)
            found += [op | {"at": [tuple(q) for q in piece.at]} for piece in rest]
        else:
            found.append(op)
    o.OPS[:] = found


# Land ------------------------------------------------------------------------------------------------

TURF = (124, 142, 86)
"""The grass of the map on a hill a building brings along."""
SUN = np.array((-0.3, -0.6, 1.0)) / np.linalg.norm((-0.3, -0.6, 1.0))


def replaced(old: Callable, new: Callable, *modules) -> None:
    """Puts one function of the old art in the place of another in modules that took it."""
    for module in modules:
        for name, value in list(vars(module).items()):
            if value is old:
                setattr(module, name, new)


def land(us, vs, height: Callable, paint: Callable, turf=TURF) -> list[o.Part]:
    """Land over a grid of places, as high as `height` has it, each cell in its paint, or in turf where that is no colour."""
    z = [[height(u, v) for v in vs] for u in us]
    found = []
    for i in range(len(us) - 1):
        for j in range(len(vs) - 1):
            du, dv = us[i + 1] - us[i], vs[j + 1] - vs[j]
            z00, z10, z01, z11 = z[i][j], z[i + 1][j], z[i][j + 1], z[i + 1][j + 1]
            slope = math.hypot(z10 - z00 + z11 - z01, (z01 - z00 + z11 - z10) * du / dv) / (2 * du)
            middle = us[i] + du / 2, vs[j] + dv / 2, (z00 + z10 + z01 + z11) / 4
            colour = paint(*middle, slope)
            if colour is None:
                continue
            bare = isinstance(colour, str)
            corners = [
                np.array(q)
                for q in (
                    (us[i], vs[j], z00),
                    (us[i + 1], vs[j], z10),
                    (us[i + 1], vs[j + 1], z11),
                    (us[i], vs[j + 1], z01),
                )
            ]
            cut = abs(z00 - z11) > abs(z10 - z01)
            for tri in ((1, 2, 3), (3, 0, 1)) if cut else ((0, 1, 2), (0, 2, 3)):
                found.append(
                    o.Part(
                        [corners[k] for k in tri],
                        turf if bare else colour,
                        "earth",
                        soft=bare,
                        out=Z,
                    )
                )
    return found


def in_the_ground(
    parts: list[o.Part], rim: Sequence[Sequence[float]], base: float = 0.07, most: float = 0.4
) -> list[o.Part]:
    """What lies in a pit, which the ground of the map would hide: pressed along the view into a layer just over the ground,
    where it looks as it would down there, shaded as it was, and only what shows through the pit's `rim`."""
    rim = np.array([(q[0], q[1], 0.0) for q in rim])
    seen = []
    for part in parts:
        if part.n @ o.TOWARDS > 0.02:
            seen += o.seen_inside(part, rim)
    if not seen:
        return []
    low = min(part.at[:, 2].min() for part in seen)
    found = []
    for part in seen:
        light = (0.6 + 0.45 * float(part.n @ SUN)) / (0.6 + 0.45 * SUN[2])
        depth = -float(part.at[:, 2].mean()) / max(-low, 1e-6)
        rgb = [min(255, c * light * (1 - 0.22 * depth)) for c in part.rgb]
        far = part.at[:, 2:3] / o.TOWARDS[2]
        at = part.at - o.TOWARDS * far
        at = at + o.TOWARDS * (base + most * (1 - far * o.TOWARDS[2] / low))
        finish = part.finish if part.finish == "glow" else "matte"
        found.append(o.Part(at, rgb, finish, fine=part.fine, out=o.TOWARDS))
    return found


# Trees ---------------------------------------------------------------------------------------------

BARK, NEEDLES, NEEDLES_LIT = (92, 72, 52), (34, 62, 46), (50, 84, 60)
LEAVES = ((62, 92, 44), (80, 112, 52), (98, 130, 60))


def fir(at, high: float) -> list[o.Part]:
    """A fir of five tiers of boughs, each darker underneath, its foot a little in the ground."""
    at = np.asarray(at, dtype=float)
    found = lathe(at, [(-0.4, 0.016 * high + 0.04), (0.24 * high, 0.05)], BARK, sides=6)
    for k in range(5):
        foot = (0.12 + 0.165 * k) * high
        half = (0.235 - 0.04 * k) * high
        tier = [
            (foot + 0.05 * high, half * 0.4),
            (foot, half),
            (foot + (0.33 - 0.025 * k) * high, 0.0),
        ]
        paint_ = NEEDLES_LIT if k % 2 else NEEDLES
        found += lathe(at, tier, paint_, "leaves", 9, turn=0.35 * k)
    return [part for part in found if part.n @ o.TOWARDS > -0.45]


def leafy(at, high: float, trunk: float, seed: int = 0) -> list[o.Part]:
    """A broadleaved tree, or a bush if it has no `trunk`: tufts of leaves heaped into a crown."""
    at, rng = np.asarray(at, dtype=float), random.Random(seed)
    found = (
        lathe(at, [(-0.3, 0.04 * high), (trunk + 0.3 * high, 0.02 * high)], BARK, sides=7)
        if trunk
        else []
    )
    r = (high - trunk) / 2
    heart = at + Z * (trunk + r * 0.96)
    tufts = [(0.0, 0.0, 0.15, 0.78)]
    for k in range(9):
        t, lift = 2.4 * k + rng.uniform(-0.3, 0.3), rng.uniform(-0.45, 0.6)
        out = 0.62 * math.sqrt(1 - lift * lift * 0.8)
        tufts.append((out * math.cos(t), out * math.sin(t), lift, rng.uniform(0.4, 0.52)))
    for k, (x, y, z, size) in enumerate(tufts):
        middle = heart + np.array([x, y, z]) * r
        shape = [
            (size * r * math.sin(t), max(0.0, size * r * math.cos(t)))
            for t in np.linspace(-1.35, math.pi / 2, 6)
        ]
        tone = LEAVES[min(2, max(0, round(1 + z * 1.6 + rng.uniform(-0.3, 0.3))))]
        found += lathe(middle, shape, tone, "leaves", 9, turn=k)
    return [part for part in found if part.n @ o.TOWARDS > -0.3]
