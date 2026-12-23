"""Writes down the old game's drawing of an engine and its tender as solid parts in metres, for `old_drawing.py`.

Each helper of the old drawing that made something round, square or bent is kept as that: a lathe's outline, a box, a pipe,
a row of rivets, words. What was laid face by face by hand is kept as those faces. y runs to the left, as in the kit. From
the repository's root: `uv run python godot/blender/record_old.py godot/blender/old gcr_8b`
"""

import functools
import inspect
import json
import math
import sys
from contextlib import contextmanager
from pathlib import Path

from railroads.ui.pixel import models as M
from railroads.ui.pixel import train_parts as P
from railroads.ui.pixel import trains as T

K = 14.4
R = lambda x: round(x * K, 4)
prims, stack, depth, quiet = [], [], 0, 0


def P3(p):
    return [R(p[0]), R(-p[1]), R(p[2])]


def col(c, i=0, j=0):
    if callable(c):
        try:
            c = c(i, j)
        except TypeError:
            c = c(i)
    return [int(x) for x in c]


def put(kind, start, end, **k):
    prims.append(dict(k=kind, at=list(stack), i=(start, end), off=[0.0, 0.0], **k))


def box(u, v, z, c, **k):
    return (
        "box",
        dict(
            x=[R(min(u)), R(max(u))],
            y=[R(-max(v)), R(-min(v))],
            z=[R(min(z)), R(max(z))],
            c=col(c),
            **k,
        ),
    )


def flat(points, n, c):
    return ("flat", {"p": [P3(p) for p in points], "n": n, "c": col(c)})


def lathe(a, d, line, c, **k):
    return (
        "lathe",
        dict(a=P3(a), d=[d[0], -d[1], d[2]], l=[[R(x), R(abs(r))] for x, r in line], c=col(c), **k),
    )


AX = ((1, 0, 0), (0, 1, 0), (0, 0, 1))


def H(name):
    def deco(f):
        HANDLE[name] = f
        return f

    return deco


HANDLE = {}
sgn = lambda v: 1 if v > 0 else -1


@H("box")
def _(b):
    return [box(b.u, b.v, b.z, b.color)]


@H("body")
def _(b):
    return [box(b.u, b.v, b.z, b.color, r=R(b.round))]


@H("_boxes_along")
def _(b):
    return [box(b.u, b.v, b.z, b.color)]


@H("_hung")
def _(b):
    return [box(b.u, b.v, b.z, b.color)]


@H("_iron")
def _(b):
    return [box(b.u, b.v, b.z, b.color)]


@H("_dull_topped")
def _(b):
    return [box(b.u, b.v, b.z, b.color, top=col(b.top))]


@H("_girder")
def _(b):
    return [box(b.u, b.v, b.z, b.color, **({"top": col(b.top)} if b.top else {}))]


@H("_crossbeam")
def _(b):
    return [box(b.u, (-b.half, b.half), b.z, b.color)]


@H("_flanks")
def _(b):
    return [box(b.u, sorted((s * b.half, s * (b.half - 0.0016))), b.z, b.color) for s in (1, -1)]


@H("_dark_fill")
def _(b):
    return [box(b.u, (-b.half, b.half), b.z, b.color)]


@H("_plating")
def _(b):
    return [box(b.u, b.v, (b.z - 0.0012, b.z), b.color)]


@H("_buffer_plank")
def _(b):
    return [box(sorted((b.u, b.u - b.end * 0.0035)), (-b.half, b.half), b.z, b.color)]


@H("_coin")
def _(b):
    d = [c * sgn(b.out) for c in AX[b.axis]]
    return [lathe(b.at, d, [(0.0, b.radius), (0.0, 0.0)], b.color)]


@H("_spun")
def _(b):
    return [lathe(b.at, AX[b.axis], list(b.outline), b.color)]


@H("_paired")
def _(b):
    line = list(b.outline)
    got = [lathe((b.u, 0.0, b.z), (0, s, 0), line, b.color) for s in (1, -1)]
    if b.cap:
        got += [
            lathe((b.u, s * line[-1][0], b.z), (0, s, 0), [(0.0, line[-1][1]), (0.0, 0.0)], b.cap)
            for s in (1, -1)
        ]
    return got


@H("_turned_part")
def _(b):
    prof = [(z, r) for r, z in b.profile]
    got = []
    bands = b.bands or {}
    start = 0
    for i in range(len(prof) - 1):
        if i in bands:
            if i > start:
                got.append(lathe((b.u, b.v, 0), AX[2], prof[start : i + 1], b.color))
            got.append(lathe((b.u, b.v, 0), AX[2], prof[i : i + 2], bands[i]))
            start = i + 1
    got.append(lathe((b.u, b.v, 0), AX[2], prof[start:], b.color))
    return got


@H("_lathed")
def _(b):
    return [lathe((b.at[0], b.at[1], 0), AX[2], [(z, r) for r, z in b.profile], b.color)]


@H("_slanted_part")
def _(b):
    w = [q - p for p, q in zip(b.a, b.b, strict=False)]
    n = math.sqrt(sum(c * c for c in w)) or 1
    return [lathe(b.a, [c / n for c in w], [(x, r) for x, r in b.outline], b.color)]


@H("cylinder_along")
def _(b):
    u0, u1 = b.u
    r = b.radius
    got = [lathe((0, 0, b.z), AX[0], [(u0, 0), (u0, r), (u1, r), (u1, 0)], b.color)]
    if b.cap and tuple(b.cap) != tuple(b.color):
        got += [
            lathe((u1, 0, b.z), AX[0], [(0.0002, r), (0.0002, 0)], b.cap),
            lathe((u0, 0, b.z), (-1, 0, 0), [(0.0002, r), (0.0002, 0)], b.cap),
        ]
    return got


@H("cylinder_across")
def _(b):
    v0, v1 = sorted(b.v)
    r = b.radius
    return [
        lathe((b.u, 0, b.z), AX[1], [(v0, 0), (v0, r), (v1, r), (v1, 0)], b.cap or b.color),
        lathe((b.u, 0, b.z), AX[1], [(v0, r * 1.002), (v1, r * 1.002)], b.color),
    ]


@H("cylinder_up")
def _(b):
    return [
        lathe(
            (b.u, 0, 0),
            AX[2],
            [(b.z[0], 0), (b.z[0], b.radius), (b.z[1], b.radius), (b.z[1], 0)],
            b.color,
        )
    ]


@H("_boiler_skin")
def _(b):
    got, bands, rings = [], b.bands or {}, b.rings
    if len({round(q[2], 5) for q in rings}) > 1:
        return None
    start = 0
    at = (0, b.v, rings[0][2])
    line = [(x, r) for x, r, _ in rings]
    flip = line[-1][0] < line[0][0]
    if flip:
        line = line[::-1]
        bands = {len(line) - 2 - i: c for i, c in bands.items()}
    for i in range(len(line) - 1):
        if i in bands:
            if i > start:
                got.append(lathe(at, AX[0], line[start : i + 1], b.color))
            got.append(lathe(at, AX[0], line[i : i + 2], bands[i]))
            start = i + 1
    got.append(lathe(at, AX[0], line[start:], b.color))
    return got


@H("_smooth_skin")
def _(b):
    return [
        lathe((0, 0, b.middle), AX[0], [(u[0], r[0]), (u[1], r[1])], color)
        for u, r, color, _down in b.lengths
    ]


@H("_banded_barrel")
def _(b):
    z, r = b.barrel
    u0, u1 = sorted(b.u)
    tap = b.taper or (lambda u: r)
    n = 1 if not b.taper else 8
    line = [(u0 + (u1 - u0) * i / n, tap(u0 + (u1 - u0) * i / n)) for i in range(n + 1)]
    got = [lathe((0, 0, z), AX[0], line, b.color)]
    whole = sum(w for w, _ in b.stripes)
    for u in b.bands:
        x = u - whole / 2
        for w, c in b.stripes:
            got.append(
                lathe(
                    (0, 0, z),
                    AX[0],
                    [(x, tap(x) + 0.0002), (x + w, tap(x + w) + 0.0002)],
                    c,
                    band=True,
                )
            )
            x += w
    return got


@H("_round_end")
def _(b):
    return [lathe((b.u, b.v, b.z), (sgn(b.out), 0, 0), [(0, b.radius), (0, 0)], b.color)]


@H("_disc_up")
def _(b):
    return [lathe((b.u, 0, b.z), AX[2], [(0, b.radius), (0, 0)], b.color)]


@H("_ring_up")
def _(b):
    return [lathe((b.u, 0, b.z), AX[2], [(0, max(b.radii)), (0, min(b.radii))], b.color)]


@H("_cone_up")
def _(b):
    line = list(zip(b.z, b.radii, strict=False))
    return [lathe((b.u, 0, 0), AX[2], line[::-1] if b.inside else line, b.color)]


@H("_air_tank")
def _(b):
    u0, u1 = b.u
    r = b.radius
    e = min(r * 0.45, (u1 - u0) / 4)
    return [
        lathe(
            (0, b.at[0], b.at[1]),
            AX[0],
            [
                (u0, 0),
                (u0 + e * 0.2, r * 0.6),
                (u0 + e, r),
                (u1 - e, r),
                (u1 - e * 0.2, r * 0.6),
                (u1, 0),
            ],
            b.color,
        )
    ]


@H("ring")
def _(b):
    if b.squash != 1.0:
        return None
    return [lathe((b.u, b.v, b.z), (0, sgn(b.v), 0), [(0, b.radius), (0, 0)], b.color)]


@H("_hub")
def _(b):
    return [
        lathe(
            (b.u, b.v, b.z),
            (0, sgn(b.v), 0),
            [(-0.0015, b.radius), (0, b.radius * 0.92), (0, 0)],
            b.color,
        )
    ]


@H("_side_disc")
def _(b):
    return [
        lathe((b.u, s * b.v, b.z), (0, s, 0), [(0, b.radius), (0, 0)], b.color) for s in (1, -1)
    ]


@H("front_ring")
def _(b):
    return [
        lathe(
            (b.u, b.v, b.z),
            (b.out if b.out is not None else sgn(b.u), 0, 0),
            [(0, b.radius), (0, 0)],
            b.color,
        )
    ]


@H("_post")
def _(b):
    return [
        lathe((b.at[0], b.at[1], 0), AX[2], [(a, 0), (a, r), (c, r), (c, 0)], q)
        for r, a, c, q in b.stages
    ]


@H("plate")
def _(b):
    (a, c), (d, e) = b.u, b.z
    return [flat([(a, b.v, d), (c, b.v, d), (c, b.v, e), (a, b.v, e)], [0, -sgn(b.v), 0], b.color)]


@H("panel")
def _(b):
    (a, c), (d, e) = b.u, b.z
    return [
        flat([(a, v, d), (c, v, d), (c, v, e), (a, v, e)], [0, -sgn(v), 0], b.color)
        for v in (b.v, -b.v)
    ]


@H("front_plate")
def _(b):
    (a, c), (d, e) = b.v, b.z
    o = b.out if b.out is not None else sgn(b.u)
    return [flat([(b.u, a, d), (b.u, c, d), (b.u, c, e), (b.u, a, e)], [sgn(o), 0, 0], b.color)]


@H("roof_plate")
def _(b):
    (a, c), (d, e) = b.u, b.v
    return [flat([(a, d, b.z), (c, d, b.z), (c, e, b.z), (a, e, b.z)], [0, 0, 1], b.color)]


@H("_flat")
def _(b):
    pts = list(b.points)
    if len(pts) > 40 or not convexish(pts):
        return None
    if b.end:
        return [flat([(b.at, v, z) for v, z in pts], [sgn(b.end), 0, 0], b.color)]
    return [flat([(u, b.at, z) for u, z in pts], [0, -sgn(b.at), 0], b.color)]


def convexish(p):
    s = 0
    for i in range(len(p)):
        (a, b), (c, d), (e, f) = p[i], p[(i + 1) % len(p)], p[(i + 2) % len(p)]
        x = (c - a) * (f - d) - (d - b) * (e - c)
        if abs(x) > 1e-12:
            if s and (x > 0) != (s > 0):
                return False
            s = x
    return True


@H("_sheen")
def _(b):
    return []


@H("_glint")
def _(b):
    return []


def pipes(b):
    return [("pipe", {"p": [P3(p) for p in b.points], "r": R(b.radius), "c": col(b.color)})]


for n in ("pipe", "_tube", "_bent_pipe"):
    HANDLE[n] = pipes


@H("bar")
def _(b):
    s = sgn(b.v)
    return [
        (
            "bar",
            {
                "p": [
                    P3((b.a[0], b.v - s * 0.0009, b.a[1])),
                    P3((b.b[0], b.v - s * 0.0009, b.b[1])),
                ],
                "w": 0.026,
                "h": R(b.thick),
                "c": col(b.color),
            },
        )
    ]


@H("_link_rod")
def _(b):
    return [
        (
            "bar",
            {
                "p": [
                    P3((b.a[0], s * sum(b.v) / 2, b.a[1])),
                    P3((b.b[0], s * sum(b.v) / 2, b.b[1])),
                ],
                "w": R(abs(b.v[1] - b.v[0])),
                "h": R(sum(b.widths) / 2),
                "c": col(b.color),
                "rod": 1,
            },
        )
        for s in (1, -1)
    ]


@H("_drive_rod")
def _(b):
    return [
        (
            "bar",
            {
                "p": [
                    P3((b.a[0], s * sum(b.v) / 2, b.a[1])),
                    P3((b.b[0], s * sum(b.v) / 2, b.b[1])),
                ],
                "w": R(abs(b.v[1] - b.v[0])),
                "h": R(b.tall),
                "c": col(b.color),
                "rod": 1,
            },
        )
        for s in (1, -1)
    ]


@H("_squared_timber")
def _(b):
    return [
        (
            "beam",
            dict(
                p=[P3(b.a), P3(b.b)],
                w=R(b.wide),
                h=R(b.thick),
                c=col(b.color),
                **({"top": col(b.top)} if b.top else {}),
            ),
        )
    ]


@H("_square_bolt")
def _(b):
    return [("heads", {"p": [P3(b.at)], "n": [[b.out[0], -b.out[1], b.out[2]]], "c": col(b.color)})]


@H("_ring_rivets")
def _(b):
    z, r = b.barrel
    pts, ns = [], []
    for i in range(b.count):
        a = math.radians(b.arc[0] + (b.arc[1] - b.arc[0]) * i / max(1, b.count - 1))
        c, s = math.cos(a), math.sin(a)
        pts.append(P3((b.u, r * c, z + r * s)))
        ns.append([0, -c, s])
    return [("heads", {"p": pts, "n": ns, "c": col(b.color)})]


@H("rivets")
def _(b):
    pts, ns = [], []
    for s in (1, -1):
        for i in range(b.count):
            pts.append(P3((b.u[0] + (b.u[1] - b.u[0]) * (i + 0.5) / b.count, s * b.v, b.z)))
            ns.append([0, -s, 0])
    return [("heads", {"p": pts, "n": ns, "c": col(b.color)})]


WHEELS = {
    "_cast_wheels",
    "_open_wheels",
    "wheels",
    "spoked_wheel",
    "disc_wheel",
    "_crank_wheel",
    "_boxpok_wheel",
    "_wheelsets",
    "_half_wheels",
    "_adler_wheels",
}


def plain(v):
    if isinstance(v, bool) or v is None or isinstance(v, (int, str)):
        return v
    if isinstance(v, float):
        return round(v, 6)
    if isinstance(v, (list, tuple)):
        return [plain(x) for x in v]
    if hasattr(v, "item"):
        return round(float(v), 6)
    return str(type(v).__name__)


def letters(b, where):
    return [
        (
            "text",
            {
                "t": b.text,
                "w": w,
                "on": R(on),
                "m": [R(m[0]), R(m[1])],
                "h": R(b.dot * 7),
                "c": col(b.color),
                **({"sh": col(b.shadow)} if getattr(b, "shadow", None) else {}),
            },
        )
        for w, on, m in where
    ]


@H("_letters")
def _(b):
    return letters(b, [("left", abs(b.v), b.at), ("right", -abs(b.v), b.at)])


@H("_one_side")
def _(b):
    s = -sgn(b.side)
    return letters(b, [("left" if s > 0 else "right", s * abs(b.v), b.at)])


@H("_end_letters")
def _(b):
    return letters(
        b, [("front" if b.u > 0 else "back", b.u, (b.at[0] * (1 if b.u > 0 else -1), b.at[1]))]
    )


HANDLE["_front_letters"] = HANDLE["_end_letters"]


class Bag:
    def __init__(s, d):
        s.__dict__.update(d)


def helper(name, f):
    sig = inspect.signature(f)

    @functools.wraps(f)
    def run(*a, **k):
        global depth
        if depth or quiet or not a:
            return f(*a, **k)
        m = a[0]
        if not isinstance(m, M.Model):
            return f(*a, **k)
        n = len(m.faces)
        bound = sig.bind(*a, **k)
        bound.apply_defaults()
        args = {
            q: (list(v) if hasattr(v, "__next__") or isinstance(v, (map, filter, zip)) else v)
            for q, v in bound.arguments.items()
        }
        for q in list(args)[1:]:
            if inspect.isgenerator(args[q]):
                args[q] = list(args[q])
        first = next(iter(args))
        [v for q, v in args.items()]
        depth += 1
        try:
            got = (
                f(**{q: v for q, v in args.items()})
                if all(p.kind != p.VAR_POSITIONAL for p in sig.parameters.values())
                else f(*a, **k)
            )
        finally:
            depth -= 1
        e = len(m.faces)
        if name == "_half_turned":
            return got
        if name in WHEELS:
            sizes = {q: plain(v) for q, v in args.items() if q != first}
            put("wheels", n, e, f=name, v=sizes, model=m, own=m.faces[n:e])
            return got
        made = None
        if name in HANDLE:
            try:
                made = HANDLE[name](Bag(args))
            except (AttributeError, TypeError, ValueError, IndexError) as x:
                print("  handler", name, type(x).__name__, x, file=sys.stderr)
        if made is None:
            if e > n:
                put("faces", n, e, f=name, model=m, own=m.faces[n:e])
        else:
            for kind, q in made:
                own = m.faces[n:e]
                if kind == "text" and q["w"] in ("left", "right"):
                    own = [x for x in own if (x.normal[1] > 0) == (q["w"] == "right")]
                put(kind, n, e, f=name, model=m, own=own, **q)
        return got

    return run


def gather(m, n, before, here):
    """Ends a method: finds the parts drawn on a model of their own that ended up on this one and those that stand on it once
    more turned half round, and keeps what is left of its faces from `n` on as laid by hand."""
    where = {}
    for i in range(n, len(m.faces)):
        where.setdefault(_spot(m.faces[i], 1.0), []).append(i)
    for p in prims[before:]:
        if p["k"] == "text" and p["model"] is m and not any(p["off"]):
            # Some drawings keep only one side's words, and what follows moves up into their place.
            at = [i for x in p["own"] for i in where.get(_spot(x, 1.0), ())]
            if at:
                p["i"] = (min(at), max(at) + 1)
            else:
                p["gone"] = 1
    prims[before:] = [p for p in prims[before:] if "gone" not in p]
    inside = set()
    for p in prims[before:]:
        if p["model"] is m:
            inside.update(range(*p["i"]))
    left = {}
    for i in range(n, len(m.faces)):
        if i not in inside:
            left.setdefault(_spot(m.faces[i], 1.0), []).append(i)
    for p in prims[before:]:
        if p["model"] is not m:
            spots = [_spot(x, 1.0) for x in p["own"]]
            if spots and all(q in left for q in spots):
                at = [left.pop(q)[0] for q in dict.fromkeys(spots)]
                p["model"], p["i"] = m, (min(at), max(at) + 1)
            else:
                p["gone"] = 1
    for p in prims[before:]:
        if "gone" not in p:
            spots = [_spot(x, -1.0) for x in p["own"]]
            if "both" in p or spots and all(q in left for q in spots):
                p["both"] = 1
                for q in spots:
                    left.pop(q, None)
    prims[before:] = [p for p in prims[before:] if "gone" not in p]
    runs = []
    for i in sorted(i for some in left.values() for i in some):
        if runs and i == runs[-1][1]:
            runs[-1][1] = i + 1
        else:
            runs.append([i, i + 1])
    for a, b in runs:
        prims.append(
            {
                "k": "faces",
                "at": here,
                "i": (a, b),
                "off": [0.0, 0.0],
                "f": "by hand",
                "model": m,
                "own": m.faces[a:b],
            }
        )


def method(name, f):
    @functools.wraps(f)
    def run(self, *a, **k):
        m = next((x for x in a if isinstance(x, M.Model)), None)
        if m is None or depth:
            return f(self, *a, **k)
        stack.append(name)
        n = len(m.faces)
        before = len(prims)
        try:
            got = f(self, *a, **k)
        finally:
            here = list(stack)
            stack.pop()
        gather(m, n, before, here)
        return got

    return run


old_coarse, old_move = M.Model.coarse, M.Model.move


@contextmanager
def coarse(self):
    global quiet
    quiet += 1
    try:
        with old_coarse(self):
            yield
    finally:
        quiet -= 1


def move(self, start, u, v):
    old_move(self, start, u, v)
    for p in prims:
        if p["model"] is self and p["i"][0] >= start:
            p["off"][0] += R(u)
            p["off"][1] -= R(v)


M.Model.coarse, M.Model.move = coarse, move
for n in [
    "box",
    "body",
    "panel",
    "cylinder_along",
    "cylinder_across",
    "cylinder_up",
    "slope",
    "nose",
    "wheels",
    "roof",
    "loft",
    "cap",
    "vault",
    "spire",
    "snout",
]:
    setattr(M.Model, n, helper(n, getattr(M.Model, n)))
for mod in (P, T):
    for n, f in list(vars(mod).items()):
        if inspect.isfunction(f) and f.__module__ == mod.__name__:
            ps = list(inspect.signature(f).parameters)
            if ps and ps[0] == "m":
                setattr(mod, n, helper(n, f))
done = {}


def _spot(face, way):
    """Where a face lies, whichever corner it begins with, or where it would lie turned half round (`way` -1)."""
    return tuple(
        sorted(
            (round(way * x, 4) + 0.0, round(way * y, 4) + 0.0, round(z, 4))
            for x, y, z in face.corners
        )
    )


def whole(f):
    @functools.wraps(f)
    def run(self, *a, **k):
        if stack:
            return f(self, *a, **k)
        keep = list(prims)
        prims.clear()
        stack.append("model")
        try:
            m = f(self, *a, **k)
        finally:
            stack.pop()
        gather(m, 0, 0, ["model"])
        there = {_spot(x, 1.0) for x in m.faces}
        prims[:] = [
            p
            for p in prims
            if p["k"] != "text" or any(p["off"]) or any(_spot(x, 1.0) in there for x in p["own"])
        ]
        out = []
        for p in prims:
            own = p["own"] if p["k"] in ("faces", "text") else m.faces[p["i"][0] : p["i"][1]]
            faces = [x for x in own if not x.coarse]
            if not faces and p["k"] != "wheels":
                continue
            q = {a_: b_ for a_, b_ in p.items() if a_ not in ("i", "off", "model", "own")}
            q["at"] = "/".join(x for x in p["at"] if x != "model")
            if faces:
                pol = [x.polish for x in faces]
                q["s"] = round(sum(pol) / len(pol), 2)
            if p["k"] == "faces":
                aside = [*p["off"], 0.0]
                q["g"] = [
                    [
                        [round(R(-c if j == 1 else c) + aside[j], 4) for j, c in enumerate(pt)]
                        for pt in x.corners
                    ]
                    for x in faces
                ]
                q["cs"] = [[int(c) for c in x.color] for x in faces]
                q["ns"] = [
                    [round(x.normal[0], 3), round(-x.normal[1], 3), round(x.normal[2], 3)]
                    for x in faces
                ]
            elif any(p["off"]):
                q["off"] = [round(c, 4) for c in p["off"]]
            out.append(q)
        done[type(self).__name__] = out
        prims.clear()
        prims.extend(keep)
        return m

    return run


for c in list(vars(T).values()):
    if inspect.isclass(c) and c.__module__ == T.__name__:
        for q, f in list(vars(c).items()):
            if inspect.isfunction(f) and q == "model":
                setattr(c, q, whole(f))
            elif (
                inspect.isfunction(f) and q != "__init__" and "m" in inspect.signature(f).parameters
            ):
                setattr(c, q, method(q, f))


def bound(f, deep=0):
    """The vehicle whose model() a finished look makes: it hides in the look's closure."""
    if inspect.ismethod(f):
        return f.__self__
    if deep > 4:
        return None
    for cell in list(getattr(f, "__closure__", None) or ()) + [
        getattr(f, "func", None),
        getattr(f, "__wrapped__", None),
    ]:
        inner = getattr(cell, "cell_contents", cell)
        if callable(inner):
            got = bound(inner, deep + 1)
            if got is not None:
                return got
    return None


KINDS = {T.Look.ENGINE: "eng", T.Look.TENDER: "tnd", T.Look.UNIT: "unit", T.Look.TAIL: "tail"}
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
for key in sys.argv[2:]:
    for look in T.MODELS:
        if look[0] in KINDS and look[1] == key:
            done.clear()
            own = bound(T.MODELS[look])
            own.model()
            tag = "_".join([KINDS[look[0]], key, *map(str, look[2:])])
            for cls, got in done.items():
                (out / f"{tag}.json").write_text(json.dumps(got, separators=(",", ":")))
                kinds = {}
                for p in got:
                    kinds[p["k"]] = kinds.get(p["k"], 0) + 1
                print(
                    tag,
                    cls,
                    len(got),
                    kinds,
                    sum(len(p.get("g", ())) for p in got),
                    "loose faces",
                    (out / f"{tag}.json").stat().st_size // 1000,
                    "kB",
                )
