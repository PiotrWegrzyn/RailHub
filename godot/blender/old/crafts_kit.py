"""What the works of food, drink and crafts share when their old drawings are taken apart (`../old_art.py`): real words on
their signs, heaps, wheels and sidings that stand as they do in the world, and round windows that lie flat on their walls.

    from old import crafts_kit as kit
"""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Iterable, Sequence
from functools import wraps
from itertools import pairwise

import numpy as np
import old_art as o

from railroads.ui.pixel.art.parts import METRE

M = METRE
X, Y, Z = np.eye(3)


if not hasattr(o, "TAKES_MADE"):
    _parts_of = o.parts_of

    def _with_made(op: dict) -> list[o.Part]:
        if op["op"] != "made":
            return _parts_of(op)
        return [
            o.Part(q.at.copy(), q.rgb, q.finish, q.fine, q.soft, q.uv, q.n) for q in op["parts"]
        ]

    o.parts_of, o.TAKES_MADE = _with_made, True


def made(parts: Iterable[o.Part], still: bool = False) -> None:
    """Notes down faces ready made, as one thing, which nothing drawn before it brings forward if it stands `still`."""
    parts = list(parts)
    if parts:
        o.note("made", parts=parts, rgb=[0, 0, 0], still=still)


def spot(x: float, y: float) -> np.ndarray:
    """The place in metres of a point of the old picture."""
    return np.array(o.place(x, y)[0])


def ground(x: float, y: float) -> np.ndarray:
    """The place on the ground of a point of the old picture."""
    return np.array(o.place(x, y, upright=False)[0])


def shade(colour: Sequence[float], k: float) -> list[float]:
    return [min(255.0, c * k) for c in colour[:3]]


# Where things stand ---------------------------------------------------------------------------------


def sloping(*originals: Callable) -> None:
    """Has what these functions draw stand in the plane of the front walls, or of the side ones if their `slope` falls."""

    def standing(original: Callable) -> Callable:
        @wraps(original)
        def drawn(*args: object, **kwargs: object) -> object:
            given = [a for a in args if isinstance(a, float) and abs(abs(a) - 0.5) < 1e-9]
            slope = kwargs.get("slope", given[-1] if given else 0.5)
            o.PLANES.append("front" if slope > 0 else "side")
            try:
                return original(*args, **kwargs)
            finally:
                o.PLANES.pop()

        return drawn

    for original in originals:
        o.CAUGHT[original] = standing(original)


def pinned(*originals: Callable) -> None:
    """Has what these functions draw at a point (x, y) given in the picture's bare numbers stand on the ground there."""

    def standing(original: Callable) -> Callable:
        @wraps(original)
        def drawn(p: object, x: float, y: float, *args: object, **kwargs: object) -> object:
            return original(p, *o.pinned(o.place(x, y, upright=False)[0]), *args, **kwargs)

        return drawn

    for original in originals:
        o.CAUGHT[original] = standing(original)


# Words ----------------------------------------------------------------------------------------------

_ROUND_O = (
    (0.2, 0, 0.8, 0), (0.8, 0, 1, 0.2), (1, 0.2, 1, 0.8), (1, 0.8, 0.8, 1),
    (0.8, 1, 0.2, 1), (0.2, 1, 0, 0.8), (0, 0.8, 0, 0.2), (0, 0.2, 0.2, 0),
)  # fmt: skip
_C = (
    (1, 0.17, 0.8, 0), (0.8, 0, 0.2, 0), (0.2, 0, 0, 0.2), (0, 0.2, 0, 0.8),
    (0, 0.8, 0.2, 1), (0.2, 1, 0.8, 1), (0.8, 1, 1, 0.83),
)  # fmt: skip
_P = (
    (0, 0, 0, 1), (0, 0, 0.78, 0), (0.78, 0, 1, 0.16), (1, 0.16, 1, 0.38),
    (1, 0.38, 0.78, 0.54), (0.78, 0.54, 0, 0.54),
)  # fmt: skip
_S = (
    (1, 0.15, 0.8, 0), (0.8, 0, 0.2, 0), (0.2, 0, 0, 0.17), (0, 0.17, 0, 0.33),
    (0, 0.33, 0.2, 0.47), (0.2, 0.47, 0.8, 0.53), (0.8, 0.53, 1, 0.67), (1, 0.67, 1, 0.83),
    (1, 0.83, 0.8, 1), (0.8, 1, 0.2, 1), (0.2, 1, 0, 0.85),
)  # fmt: skip
STROKES: dict[str, tuple[tuple[float, float, float, float], ...]] = {
    "A": ((0, 1, 0.5, 0), (0.5, 0, 1, 1), (0.2, 0.66, 0.8, 0.66)),
    "B": (*_P, (0.78, 0.54, 1, 0.68), (1, 0.68, 1, 0.84), (1, 0.84, 0.78, 1), (0.78, 1, 0, 1)),
    "C": _C,
    "D": (
        (0, 0, 0, 1), (0, 0, 0.65, 0), (0.65, 0, 1, 0.28), (1, 0.28, 1, 0.72),
        (1, 0.72, 0.65, 1), (0.65, 1, 0, 1),
    ),
    "E": ((0, 0, 0, 1), (0, 0, 1, 0), (0, 0.48, 0.8, 0.48), (0, 1, 1, 1)),
    "F": ((0, 0, 0, 1), (0, 0, 1, 0), (0, 0.48, 0.8, 0.48)),
    "G": (*_C, (1, 0.83, 1, 0.55), (1, 0.55, 0.6, 0.55)),
    "H": ((0, 0, 0, 1), (1, 0, 1, 1), (0, 0.48, 1, 0.48)),
    "I": ((0.5, 0, 0.5, 1),),
    "J": ((0.8, 0, 0.8, 0.8), (0.8, 0.8, 0.6, 1), (0.6, 1, 0.2, 1), (0.2, 1, 0, 0.8)),
    "K": ((0, 0, 0, 1), (1, 0, 0, 0.6), (0.38, 0.38, 1, 1)),
    "L": ((0, 0, 0, 1), (0, 1, 1, 1)),
    "M": ((0, 0, 0, 1), (0, 0, 0.5, 0.65), (0.5, 0.65, 1, 0), (1, 0, 1, 1)),
    "N": ((0, 0, 0, 1), (0, 0, 1, 1), (1, 0, 1, 1)),
    "O": _ROUND_O,
    "P": _P,
    "Q": (*_ROUND_O, (0.6, 0.7, 1, 1.05)),
    "R": (*_P, (0.5, 0.54, 1, 1)),
    "S": _S,
    "T": ((0, 0, 1, 0), (0.5, 0, 0.5, 1)),
    "U": ((0, 0, 0, 0.8), (0, 0.8, 0.2, 1), (0.2, 1, 0.8, 1), (0.8, 1, 1, 0.8), (1, 0.8, 1, 0)),
    "V": ((0, 0, 0.5, 1), (0.5, 1, 1, 0)),
    "W": ((0, 0, 0.25, 1), (0.25, 1, 0.5, 0.35), (0.5, 0.35, 0.75, 1), (0.75, 1, 1, 0)),
    "X": ((0, 0, 1, 1), (1, 0, 0, 1)),
    "Y": ((0, 0, 0.5, 0.5), (1, 0, 0.5, 0.5), (0.5, 0.5, 0.5, 1)),
    "Z": ((0, 0, 1, 0), (1, 0, 0, 1), (0, 1, 1, 1)),
    "0": _ROUND_O,
    "1": ((0.25, 0.2, 0.55, 0), (0.55, 0, 0.55, 1)),
    "5": (
        (0.95, 0, 0.1, 0), (0.1, 0, 0.05, 0.45), (0.05, 0.45, 0.75, 0.42), (0.75, 0.42, 1, 0.6),
        (1, 0.6, 1, 0.82), (1, 0.82, 0.75, 1), (0.75, 1, 0.05, 0.95),
    ),
    "8": (
        *_S, (1, 0.15, 1, 0.33), (1, 0.33, 0.8, 0.47), (0.8, 0.47, 0.2, 0.53),
        (0.2, 0.53, 0, 0.67), (0, 0.67, 0, 0.85),
    ),
    "&": (
        (1, 1, 0.22, 0.25), (0.22, 0.25, 0.35, 0), (0.35, 0, 0.62, 0), (0.62, 0, 0.7, 0.22),
        (0.7, 0.22, 0, 0.68), (0, 0.68, 0.1, 0.94), (0.1, 0.94, 0.5, 1), (0.5, 1, 1, 0.6),
    ),
    "-": ((0.1, 0.5, 0.9, 0.5),),
}  # fmt: skip
"""Each letter as strokes from (across, down) to (across, down), both 0 to 1."""


def word(
    left: Sequence[float],
    right: Sequence[float],
    up: Sequence[float],
    text: str,
    colour: Sequence[float],
    weight: float = 0.17,
    off: float = 0.03,
    finish: str = "matte",
) -> list[o.Part]:
    """`text` in block capitals between the foot of its first letter's room at `left` and of its last one's at `right`, as high as
    `up` is long, its strokes `weight` of that thick."""
    left, up = np.asarray(left, dtype=float), np.asarray(up, dtype=float)
    along = np.asarray(right, dtype=float) - left
    long, high = np.linalg.norm(along), np.linalg.norm(up)
    along, up = along / long, up / high
    out = np.cross(along, up)
    out = out if out @ o.TOWARDS > 0 else -out
    gap, space = 0.42, 0.75
    share = {" ": space, "I": 0.35, "1": 0.5}
    units = sum(share.get(c, 1.0) for c in text) + gap * (len(text) - 1)
    wide = min(0.66 * high, long / units)
    at = (long - wide * units) / 2
    thick = weight * high
    found = []
    for c in text:
        room = share.get(c, 1.0) * wide
        for x0, y0, x1, y1 in STROKES.get(c, ()):
            if c in "I1":
                a = np.array([at + room / 2 + (x0 - 0.5) * wide, high * (1 - y0)])
                b = np.array([at + room / 2 + (x1 - 0.5) * wide, high * (1 - y1)])
            else:
                a = np.array([at + x0 * wide, high * (1 - y0)])
                b = np.array([at + x1 * wide, high * (1 - y1)])
            way = (b - a) / (np.linalg.norm(b - a) or 1.0)
            side = np.array([-way[1], way[0]]) * thick / 2
            a, b = a - way * thick * 0.4, b + way * thick * 0.4
            quad = [
                left + along * q[0] + up * q[1] + out * off
                for q in (a - side, b - side, b + side, a + side)
            ]
            found.append(o.Part(quad, colour, finish, fine=thick < 0.05, out=out))
        at += room + gap * wide
    return found


def word_on(
    at: Callable[[float, float], tuple[float, float]],
    span: tuple[float, float],
    drop: tuple[float, float],
    text: str,
    colour: Sequence[float],
    weight: float = 0.17,
    off: float = 0.03,
) -> None:
    """`text` painted where `at(s, d)` gives the point of the picture `s` along a wall and `d` down it, from `span[0]` to `span[1]`
    and between `drop[0]` and `drop[1]`."""
    left, right = spot(*at(span[0], drop[1])), spot(*at(span[1], drop[1]))
    made(word(left, right, spot(*at(span[0], drop[0])) - left, text, colour, weight, off))


# Round things ---------------------------------------------------------------------------------------


def heap(
    at: Sequence[float],
    r: float,
    high: float,
    colour: Sequence[float],
    lumps: Sequence[Sequence[float]] = (),
    size: float = 0.2,
    many: int = 40,
    seed: int = 0,
    finish: str = "matte",
    long: float = 0.0,
) -> list[o.Part]:
    """A heap of loose stuff `r` round and `high` tall whose foot wanders, with `many` lumps in the colours of `lumps` lying
    on the side it shows, drawn out by `long` metres along the front walls."""
    rng = random.Random(seed)
    at = np.asarray(at, dtype=float)
    sides = max(10, min(20, round(8 + 3 * r + long)))
    far = [rng.uniform(0.88, 1.08) for _ in range(sides)]
    steps = ((0.0, 1.0), (0.32, 0.78), (0.66, 0.5), (0.9, 0.24), (1.0, 0.02))

    def spot_(t: float, share: float, h: float) -> np.ndarray:
        out = long / 2 * max(-1.0, min(1.0, 3 * math.cos(t)))
        return at + X * (r * share * math.cos(t) + out) + Y * r * share * math.sin(t) + Z * h * high

    turns = [2 * math.pi * (k + 0.5) / sides for k in range(sides)]
    loops = [
        [spot_(t, share * (far[k] * (1 - h) + h), h) for k, t in enumerate(turns)]
        for h, share in steps
    ]
    found = []
    middle = at + Z * high * 0.2
    for low, top in pairwise(loops):
        for k in range(sides):
            j = (k + 1) % sides
            quad = np.array([low[k], low[j], top[j], top[k]])
            tone = 0.94 + 0.1 * rng.random()
            way = quad.mean(axis=0) - middle
            way[0] = way[0] if abs(way[0]) > long / 2 else 0.0
            found.append(o.Part(quad, shade(colour, tone), finish, soft=True, out=way))
    found.append(o.Part(loops[-1], colour, finish, soft=True, out=Z))
    for k in range(many if lumps else 0):
        t = -math.pi / 4 + rng.uniform(-1.9, 1.9)
        share = math.sqrt(rng.random())
        h = float(
            np.interp(share, [q for _, q in reversed(steps)], [q for q, _ in reversed(steps)])
        )
        place = spot_(t, share, h)
        if long and abs(3 * math.cos(t)) < 2.0:
            place = place * (0, 1, 1) + X * (at[0] + rng.uniform(-0.5, 0.5) * long)
        found += lump(place, size * rng.uniform(0.85, 1.1), lumps[k % len(lumps)])
    return found


def lump(at: Sequence[float], r: float, colour: Sequence[float], flat: float = 1.0) -> list[o.Part]:
    """A ball `r` round, squashed to `flat` of its height."""
    rise = math.sqrt((flat * r) ** 2 + r * r / 2)
    return o.ball(np.asarray(at, dtype=float), r, rise, colour, fine=r < 0.09)


def lathe(
    at: Sequence[float],
    profile: Sequence[tuple[float, float]],
    colour: Sequence[float],
    cap: Sequence[float] | None = None,
    finish: str = "matte",
    sides: int | None = None,
    soft: bool = True,
) -> list[o.Part]:
    """A round thing on an upright axis over `at` through (height, radius)."""
    at = np.asarray(at, dtype=float)
    big = max(r for _, r in profile)
    rings = [(at + Z * h, max(0.0, r)) for h, r in profile]
    found = o.round_body(rings, Z, colour, cap, sides or max(8, min(30, round(9 + 5 * big))))
    for part in found:
        part.soft = part.soft and soft
        if abs(part.n[2]) < 0.9:
            part.finish = finish
    return found


def cask(
    at: Sequence[float],
    out: Sequence[float],
    wood: Sequence[float],
    head: Sequence[float],
    hoop: Sequence[float],
    long: float = 1.2,
    ends: float = 0.34,
    belly: float = 0.42,
    sides: int = 10,
) -> list[o.Part]:
    """A cask round `at`, its middle, with its head facing `out`: bellied staves, two iron hoops painted round them and a pale
    head set in its chime."""
    at, out = np.asarray(at, dtype=float), np.asarray(out, dtype=float)
    half = long / 2

    def r(s: float) -> float:
        return ends + (belly - ends) * math.cos(math.pi * s / long)

    found = []
    steps = (-half, -0.62 * half, -0.46 * half, 0.46 * half, 0.62 * half, half)
    for (a, b), colour in zip(pairwise(steps), (wood, hoop, wood, hoop, wood), strict=True):
        stops = (a, 0.0, b) if b - a > 0.8 * half else (a, b)
        body = o.round_body([(at + out * q, r(q)) for q in stops], out, colour, None, sides)
        found += [part for part in body if part.soft]
    found += disc(at + out * half, ends, shade(wood, 0.85), out, 0.0, sides)
    found += disc(at + out * half, 0.84 * ends, head, out, 0.012, sides)
    return found


def wheel(
    at: Sequence[float],
    r: float,
    tyre: Sequence[float],
    wood: Sequence[float],
    spokes: int = 10,
    out: Sequence[float] = (0.0, -1.0, 0.0),
    thick: float = 0.09,
) -> list[o.Part]:
    """A spoked cart wheel round `at` facing `out`: an iron tyre on a wooden rim, spokes and a hub, open between them."""
    at, out = np.asarray(at, dtype=float), np.asarray(out, dtype=float)
    along = np.cross(Z, out)
    sides = 16 if r > 0.35 else 12
    turns = [2 * math.pi * k / sides for k in range(sides + 1)]

    def rim(t: float, k: float, o_: float = 0.0) -> np.ndarray:
        return at + r * k * (along * math.cos(t) + Z * math.sin(t)) + out * o_

    found = []
    for a, b in pairwise(turns):
        for near, far, colour, off in ((0.88, 1.0, tyre, thick), (0.74, 0.88, wood, thick * 0.8)):
            found.append(
                o.Part([rim(a, near, off), rim(b, near, off), rim(b, far, off), rim(a, far, off)],
                       colour, out=out)
            )  # fmt: skip
        edge = [rim(a, 1.0, -thick), rim(b, 1.0, -thick), rim(b, 1.0, thick), rim(a, 1.0, thick)]
        found.append(o.Part(edge, tyre, soft=True, out=rim((a + b) / 2, 1.0) - at))
        inner = [
            rim(a, 0.74, -thick),
            rim(b, 0.74, -thick),
            rim(b, 0.74, thick),
            rim(a, 0.74, thick),
        ]
        found.append(o.Part(inner, shade(wood, 0.8), soft=True, out=at - rim((a + b) / 2, 1.0)))
    for k in range(spokes):
        t = 2 * math.pi * k / spokes
        side = (-along * math.sin(t) + Z * math.cos(t)) * 0.055 * r
        a, b = rim(t, 0.12, thick * 0.4), rim(t, 0.78, thick * 0.4)
        found.append(o.Part([a - side, b - side, b + side, a + side], wood, out=out))
    hub = [(at - out * thick, 0.18 * r), (at + out * thick * 1.8, 0.15 * r)]
    found += o.round_body(hub, out, wood, shade(wood, 0.7), 8)
    return found


def disc(
    at: Sequence[float],
    r: float,
    colour: Sequence[float],
    out: Sequence[float] = (0.0, -1.0, 0.0),
    off: float = 0.02,
    sides: int = 20,
    finish: str = "matte",
    inner: float = 0.0,
) -> list[o.Part]:
    """A flat round thing facing `out`, or a ring from `inner` out."""
    out = np.asarray(out, dtype=float)
    at = np.asarray(at, dtype=float) + out * off
    along = np.cross(Z, out) if abs(out[2]) < 0.9 else X
    up = np.cross(out, along)
    rim = [
        along * math.cos(2 * math.pi * k / sides) + up * math.sin(2 * math.pi * k / sides)
        for k in range(sides)
    ]
    if not inner:
        return [o.Part([at + r * q for q in rim], colour, finish, out=out)]
    return [
        o.Part([at + inner * p, at + inner * q, at + r * q, at + r * p], colour, finish, out=out)
        for p, q in zip(rim, rim[1:] + rim[:1], strict=True)
    ]


def clock(at: Sequence[float], r: float, out: Sequence[float], rim, face, hand) -> list[o.Part]:
    """A clock's face on a wall facing `out`, ten to two."""
    out = np.asarray(out, dtype=float)
    found = disc(at, r, rim, out, 0.03) + disc(at, r * 0.84, face, out, 0.045)
    along = np.cross(Z, out)
    along = along if along @ o.ACROSS > 0 else -along
    middle = np.asarray(at, dtype=float) + out * 0.06
    for turn, long, wide in ((60, 0.7, 0.07), (-60, 0.5, 0.1)):
        a = math.radians(turn)
        way = along * math.sin(a) + Z * math.cos(a)
        side = np.cross(way, out) * wide * r
        end = middle + way * long * r
        found.append(o.Part([middle - side, middle + side, end + side, end - side], hand, out=out))
    return found


# Boxes and rails --------------------------------------------------------------------------------------


def block(
    low: Sequence[float],
    high: Sequence[float],
    colour,
    top=None,
    finish: str = "matte",
    top_finish=None,
) -> list[o.Part]:
    """A box from its lowest corner to its highest one, along the walls."""
    (x0, y0, z0), (x1, y1, z1) = low, high
    foot = np.array([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], dtype=float)
    found = o.hexahedron(foot, foot + Z * (z1 - z0), colour, top)
    for part in found:
        part.finish = (top_finish or finish) if abs(part.n[2]) > 0.9 else finish
    return found


def siding(
    a: Sequence[float],
    b: Sequence[float],
    sleeper=(86, 66, 50),
    rail=(150, 152, 158),
    bed: bool = True,
) -> None:
    """A standard-gauge siding from `a` to `b` on the ground, along the walls: a bed of gravel, sleepers and two rails."""
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    a, b = a * (1, 1, 0), b * (1, 1, 0)
    along = (b - a) / np.linalg.norm(b - a)
    side = np.cross(Z, along)
    if bed:
        o.note(
            "ground",
            at=[tuple(q) for q in (a - 1.5 * side, b - 1.5 * side, b + 1.5 * side, a + 1.5 * side)],
            surface="gravel",
            kerb=False,
        )
    long = float(np.linalg.norm(b - a))
    found = []

    def lay(p0, p1, half: float, low: float, high: float, colour, fine: bool = False) -> None:
        way = (p1 - p0) / np.linalg.norm(p1 - p0)
        wide = np.cross(Z, way) * half
        foot = np.array([p0 - wide, p1 - wide, p1 + wide, p0 + wide]) + Z * low
        found.extend(o.hexahedron(foot, foot + Z * (high - low), colour, None, fine=fine))

    for k in range(round(long / 0.75)):
        middle = a + along * (k + 0.5) * long / round(long / 0.75)
        lay(middle - 1.25 * side, middle + 1.25 * side, 0.12, 0.0, 0.07, sleeper)
    for s in (-0.72, 0.72):
        lay(a + side * s, b + side * s, 0.05, 0.07, 0.2, rail)
    made([part for part in found if part.n @ o.TOWARDS > 0], still=True)


# Putting right what was caught --------------------------------------------------------------------------


def instead(original: Callable) -> Callable:
    """Marks what builds a thing of a lit scene, or draws one, in the place of `original`."""

    def mark(built: Callable) -> Callable:
        o.CAUGHT[original] = built
        return built

    return mark


def changed(
    *originals: Callable,
    leave: Callable[[str, dict], bool] | None = None,
    turn: Callable[[str, dict], None] | None = None,
    add: Callable[..., None] | None = None,
) -> None:
    """Has these functions noted down as they draw, but for what `leave` says to leave out, each thing first put right by
    `turn`, and with what `add` notes down afterwards."""

    def noting(original: Callable) -> Callable:
        @wraps(original)
        def drawn(*args: object, **kwargs: object) -> object:
            before = o.note

            def chosen(kind: str, **what: object) -> None:
                if leave is None or not leave(kind, what):
                    if turn is not None:
                        turn(kind, what)
                    before(kind, **what)

            o.note = chosen
            try:
                got = original(*args, **kwargs)
            finally:
                o.note = before
            if add is not None and not o.MUTED[-1]:
                add(*args, **kwargs)
            return got

        return drawn

    for original in originals:
        o.CAUGHT[original] = noting(original)


def near(most: float, *originals: Callable) -> None:
    """Has nothing of what these functions draw be brought forward by more than `most` metres: what the old picture painted over
    something that stands before it goes behind that instead."""

    def turn(kind: str, what: dict) -> None:
        what.setdefault("still", most or True)

    changed(*originals, turn=turn)


def brought(
    by: float,
    *originals: Callable,
    most: float = 0.3,
    leave: Callable[[str, dict], bool] | None = None,
    add: Callable[..., None] | None = None,
) -> None:
    """Has all that these functions draw stand `by` metres nearer to the viewer, as one thing: what the old picture painted over
    all that stands round it. Nothing of it is brought further forward on its own by more than `most`."""
    move = o.TOWARDS * by

    def turn(kind: str, what: dict) -> None:
        what.setdefault("still", most)
        for key in ("a", "b", "at", "foot"):
            if what.get(key) is not None:
                what[key] = (np.asarray(what[key], dtype=float) + move).tolist()

    changed(*originals, leave=leave, turn=turn, add=add)


def room(
    at: Callable[[float, float, float], tuple[float, float]],
    u: tuple[float, float],
    v: tuple[float, float],
    z: tuple[float, float],
    walls: Sequence[float],
    floor: Sequence[float],
) -> list[o.Part]:
    """The inside of a room as it is seen through a door in its front wall: its floor, the wall at its back and the one on its
    left, `at(u, v, z)` giving where a place in it lies on the picture."""
    (u0, u1), (v0, v1), (z0, z1) = u, v, z
    seen = (
        (((u0, v0, z0), (u1, v0, z0), (u1, v1, z0), (u0, v1, z0)), floor, Z),
        (((u0, v1, z0), (u1, v1, z0), (u1, v1, z1), (u0, v1, z1)), walls, -Y),
        (((u0, v0, z0), (u0, v1, z0), (u0, v1, z1), (u0, v0, z1)), shade(walls, 0.8), X),
    )
    return [o.Part([spot(*at(*q)) for q in q4], colour, out=out) for q4, colour, out in seen]


def like(colour: Sequence[float], other: Sequence[float], by: float = 3.0) -> bool:
    return max(abs(a - b) for a, b in zip(colour[:3], other[:3], strict=True)) <= by


def painted(colour: Sequence[float]) -> Callable[[str, dict], bool]:
    """Whether a thing noted down is of this colour."""
    return lambda kind, what: like(what.get("rgb") or (0, 0, 0), colour)


WALLS = {"front": (X, -Y), "side": (Y, X)}


def reworded(
    parts: list[o.Part],
    colour: Sequence[float],
    text: str,
    wall: str = "front",
    taller: float = 1.5,
    wider: float = 1.0,
    where: Callable[[np.ndarray], bool] | None = None,
    weight: float = 0.17,
    ink: Sequence[float] | None = None,
    raised: float = 0.0,
    small: float = 1.4,
) -> list[o.Part]:
    """The faces with the strokes of `colour` that only look like writing, those no bigger than `small` whose middle `where`
    takes, made one row of real words as long as they were and `taller` times as high."""
    along, out = WALLS[wall]
    old = [
        part
        for part in parts
        if like(part.rgb, colour)
        and np.ptp(part.at, axis=0).max() < small
        and (where is None or where(part.at.mean(axis=0)))
    ]
    if not old:
        print("      no strokes for", text)
        return parts
    spots = np.concatenate([part.at for part in old])
    s, z, near = spots @ along, spots[:, 2], (spots @ out).max()
    middle, half = (s.min() + s.max()) / 2, (s.max() - s.min()) / 2 * wider
    level, tall = (z.min() + z.max()) / 2 + raised, (z.max() - z.min()) / 2 * taller
    left = along * (middle - half) + out * near + Z * (level - tall)
    right = along * (middle + half) + out * near + Z * (level - tall)
    gone = {id(part) for part in old}
    kept = [part for part in parts if id(part) not in gone]
    return kept + word(left, right, Z * 2 * tall, text, ink or colour, weight, 0.012)


def box_of(*ranges: tuple[float, float]) -> Callable[[np.ndarray], bool]:
    """Whether a place lies between these bounds along x, y and z."""
    return lambda q: all(lo <= c <= hi for c, (lo, hi) in zip(q, ranges, strict=False))
