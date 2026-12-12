"""What people, carriages and cars on the streets (railroads.ui.pixel.art.street_life) are built of,
in metres as lit models (railroads.ui.pixel.art.lit_scene): smooth skins through cross sections,
limbs, spoked wheels and tyres, painted matte or with the sheen of lacquer and enamel.

Each thing builds round its own middle on the ground, facing along u, v running to its right, and
is set down by Scene.placed."""

import itertools
import math
from collections.abc import Callable, Iterable, Sequence

from railroads.ui.pixel.art.lit_scene import _VIEW, GLYPHS, SUN, Flat, Paint, Scene, Vec
from railroads.ui.pixel.art.painter import RGB

# How many times their true size things on the streets are drawn, in the metres of buildings:
# people, what they push and small animals, so that they read from afar; horses and what they draw;
# and cars, as big as the trains that bring them are beside a house
# (railroads.ui.pixel.track_ribbons.METRE).
FOLK = 1.65
DRAWN = 1.5
MOTOR = 1.37

SKY: RGB = (214, 226, 238)
# Half way between the sun and the viewer, where lacquer shines brightest.
_HALF = (SUN + _VIEW[2]) / math.sqrt(sum(x * x for x in SUN + _VIEW[2]))

type Coat = Paint | Callable[[int, int, Vec], Paint]


def ring(
    middle: Vec, across: Flat, sides: int = 12, start: float = 0.0, squared: float = 0.0
) -> list[Vec]:
    """A level oval round `middle`, `across` metres out along u and along v, its corners filled
    out towards a square's by `squared`, from 0 for a plain oval to 1."""
    out = []
    for k in range(sides):
        a = 2 * math.pi * (k + start) / sides
        c, n = math.cos(a), math.sin(a)
        fill = 1 + squared * (1 / max(abs(c), abs(n)) - 1)
        out.append((middle[0] + across[0] * c * fill, middle[1] + across[1] * n * fill, middle[2]))
    return out


def loft(
    s: Scene,
    sections: Sequence[Sequence[Vec]],
    coat: Coat,
    ends: tuple[Paint | None, Paint | None] = (None, None),
    closed: bool = True,
) -> None:
    """A skin through cross sections of as many points each, every section running right round
    the thing (or, not `closed`, from one edge of it to the other), seen from outside, with its
    first and last sections closed in `ends` if given."""
    for i, (one, two) in enumerate(itertools.pairwise(sections)):
        middle = [sum(p[k] for p in (*one, *two)) / (2 * len(one)) for k in range(3)]
        for j in range(len(one) if closed else len(one) - 1):
            n = (j + 1) % len(one)
            a, b, c, d = one[j], two[j], two[n], one[n]
            for corners in ((a, b, c), (a, c, d)):
                normal = across(corners)
                size = math.sqrt(sum(x * x for x in normal))
                if size < 1e-9:
                    continue
                out = sum(
                    x * (sum(p[k] for p in corners) / 3 - middle[k]) for k, x in enumerate(normal)
                )
                size = math.copysign(size, out)
                way = (normal[0] / size, normal[1] / size, normal[2] / size)
                paint = coat(i, j, way) if callable(coat) else coat
                s.face(corners, paint, way, (b[0] - a[0], b[1] - a[1], b[2] - a[2]))
    for section, paint, inner in (
        (sections[0], ends[0], sections[1]),
        (sections[-1], ends[1], sections[-2]),
    ):
        if paint is None:
            continue
        normal = across(section)
        into = [sum(q[k] - p[k] for p, q in zip(section, inner, strict=True)) for k in range(3)]
        if sum(x * y for x, y in zip(normal, into, strict=True)) > 0:
            normal = (-normal[0], -normal[1], -normal[2])
        s.face(section, paint, normal)


def across(corners: Sequence[Sequence[float]]) -> Vec:
    """Which way a flat face lies across, as long as twice its size."""
    nx = ny = nz = 0.0
    for (ax, ay, az), (bx, by, bz) in zip(corners, [*corners[1:], corners[0]], strict=True):
        nx += (ay - by) * (az + bz)
        ny += (az - bz) * (ax + bx)
        nz += (ax - bx) * (ay + by)
    return nx, ny, nz


def panel(
    s: Scene, corners: Sequence[Sequence[float]], paint: Paint, towards: Sequence[float]
) -> None:
    """A flat piece of something thin, seen from the side that looks `towards` there."""
    normal = across(corners)
    if sum(a * b for a, b in zip(normal, towards, strict=True)) < 0:
        normal = (-normal[0], -normal[1], -normal[2])
    s.face(corners, paint, normal)


def sheet(s: Scene, corners: Sequence[Sequence[float]], paint: Paint) -> None:
    """A flat piece of something thin, such as cloth, seen from both sides."""
    up = across(corners)
    panel(s, corners, paint, up)
    panel(s, corners, paint.toned(0.86), (-up[0], -up[1], -up[2]))


def oval(
    s: Scene,
    levels: Sequence[tuple[float, float, float, float]],
    coat: Coat,
    sides: int = 12,
    caps: tuple[Paint | None, Paint | None] = (None, None),
    aside: float = 0.0,
    squared: float = 0.0,
) -> None:
    """Something upright and rounded through levels (z, u, how far out along u, along v), `aside`
    metres to the right."""
    rings = [
        ring((u, aside, z), (max(du, 1e-3), max(dv, 1e-3)), sides, 0.5, squared)
        for z, u, du, dv in levels
    ]
    loft(s, rings, coat, caps)


def egg(s: Scene, middle: Vec, half: Vec, coat: Coat, sides: int = 10, steps: int = 6) -> None:
    """A rounded lump `half` metres from its middle to its sides each way."""
    u, v, z = middle
    levels = []
    for k in range(steps + 1):
        a = math.pi * k / steps
        levels.append((z - half[2] * math.cos(a), u, half[0] * math.sin(a), half[1] * math.sin(a)))
    oval(s, levels, coat, sides, aside=v)


def limb(
    s: Scene,
    points: Sequence[Vec],
    thick: Sequence[float],
    coat: Coat,
    sides: int = 7,
    ends: bool = False,
) -> None:
    """A round limb, rope or pole through `points`, `thick` metres out from its middle at each."""
    ways = [tuple(q - p for p, q in zip(a, b, strict=True)) for a, b in itertools.pairwise(points)]
    rings = []
    for k, (point, out) in enumerate(zip(points, thick, strict=True)):
        before, after = ways[max(k - 1, 0)], ways[min(k, len(ways) - 1)]
        way = unit([p + q for p, q in zip(unit(before), unit(after), strict=True)])
        side = unit(cross(way, (0.0, 0.0, 1.0) if abs(way[2]) < 0.92 else (1.0, 0.0, 0.0)))
        up = cross(side, way)
        rings.append(
            [_moved(point, side, up, out, 2 * math.pi * (n + 0.5) / sides) for n in range(sides)]
        )
    paint = coat if isinstance(coat, Paint) else coat(0, 0, (0.0, 0.0, 1.0))
    loft(s, rings, coat, (paint, paint) if ends else (None, None))


def barrel(
    stations: Sequence[tuple[float, float, float, float]], tilt: float = 0.0, sides: int = 12
) -> list[list[Vec]]:
    """Cross sections through something lying along u, such as the body of an animal: how far
    along each is, how high its middle lies, how far out it reaches to either side and how far up
    and down, leaning `tilt` degrees off upright, as those of a neck do."""
    c, n = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    turns = [2 * math.pi * (k + 0.5) / sides for k in range(sides)]
    return [
        [
            (u - high * math.sin(a) * n, wide * math.cos(a), z + high * math.sin(a) * c)
            for a in turns
        ]
        for u, z, wide, high in stations
    ]


def _moved(point: Vec, side: Vec, up: Vec, out: float, turn: float) -> Vec:
    c, n = math.cos(turn) * out, math.sin(turn) * out
    u, v, z = (p + a * c + b * n for p, a, b in zip(point, side, up, strict=True))
    return u, v, z


def unit(way: Sequence[float]) -> Vec:
    long = math.sqrt(sum(x * x for x in way)) or 1.0
    u, v, z = (x / long for x in way)
    return u, v, z


def cross(a: Sequence[float], b: Sequence[float]) -> Vec:
    return a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]


# What shines.

# Which way u runs on the map in the scene being drawn (heading), in degrees.
_headings = [0.0]


def facing(heading: float) -> None:
    """Tells what shines which way the scene now being put together will be seen."""
    _headings[0] = heading


def sheen(s: Scene, colour: RGB, shine: float = 0.5) -> Callable[[int, int, Vec], Paint]:
    """The paint of something lacquered or enamelled, facet by facet by the way each looks: a
    soft streak of the sun, and the pale sky in what looks up, `shine` of each."""
    turn = math.radians(_headings[0])
    c, n = math.cos(turn), math.sin(turn)
    frame = s._frames[-1]

    def of(_i: int, _j: int, normal: Vec) -> Paint:
        u, v, z = frame.way(normal)
        x, y = u * c - v * n, u * n + v * c
        sun = max(0.0, x * _HALF[0] + y * _HALF[1] + z * _HALF[2]) ** 26
        sky = max(0.0, z) ** 2 * 0.28 + max(0.0, 1 - abs(z) * 3) * 0.05
        share = min(0.85, shine * (0.75 * sun + sky))
        r, g, b = (round(a + (w - a) * share) for a, w in zip(colour, SKY, strict=True))
        return Paint((r, g, b))

    return of


# Lettering.


def lettered(
    s: Scene,
    word: str,
    middle: Vec,
    along: Vec,
    up: Vec,
    size: Flat,
    paint: Paint,
    out: float = 0.012,
) -> None:
    """A word painted on a flat side round `middle`, its letters `size` wide and high, running
    `along` it and standing `up`, both of length one, `out` metres off it so it shows."""
    wide, high = size
    way = cross(up, along)
    pitch = wide * 1.28
    start = -pitch * (len(word) - 1) / 2 - wide / 2
    with s.thin():
        for number, letter in enumerate(word):
            if letter == " ":
                continue
            left = start + number * pitch
            for row, dots in enumerate(GLYPHS[letter]):
                high_at = high * (0.5 - row / 7)
                for first, last in _runs(dots):
                    corners = [
                        _vec(
                            m + a * x + b * z + w * out
                            for m, a, b, w in zip(middle, along, up, way, strict=True)
                        )
                        for x, z in (
                            (left + wide * first / 5, high_at - high / 7),
                            (left + wide * last / 5, high_at - high / 7),
                            (left + wide * last / 5, high_at),
                            (left + wide * first / 5, high_at),
                        )
                    ]
                    s.face(corners, paint, way)


def _vec(values: Iterable[float]) -> Vec:
    u, v, z = values
    return u, v, z


def _runs(dots: str) -> list[tuple[int, int]]:
    """The stretches of a row of a letter that are inked, each from its first dot to past its
    last."""
    runs, start = [], None
    for k, dot in enumerate(dots + "."):
        if dot == "#" and start is None:
            start = k
        elif dot != "#" and start is not None:
            runs.append((start, k))
            start = None
    return runs


# Wheels.


def spoked(
    s: Scene,
    at: Vec,
    radius: float,
    paint: Paint,
    spokes: int = 12,
    tyre: Paint | None = None,
    rim: float = 0.055,
    wide: float = 0.05,
    dish: float = 0.04,
) -> None:
    """A carriage's wheel standing along u with its hub at `at`: felloes `rim` metres deep shod
    with an iron or rubber tyre, spokes leaning out `dish` metres from the hub, and its hub cap."""
    u, v, z = at
    out = math.copysign(1.0, v)
    iron = tyre or Paint((62, 58, 56))
    sides = 22
    turns = [2 * math.pi * k / sides for k in range(sides + 1)]

    def spot(far: float, turn: float, aside: float) -> Vec:
        return u + far * math.cos(turn), v + aside, z + far * math.sin(turn)

    with s.thin():
        for a, b in itertools.pairwise(turns):
            c, n = math.cos((a + b) / 2), math.sin((a + b) / 2)
            for side in (-1.0, 1.0):
                half = side * wide / 2
                inner, outer = radius - rim - 0.02, radius - 0.02
                s.face(
                    [spot(inner, a, half), spot(outer, a, half), spot(outer, b, half)]
                    + [spot(inner, b, half)],
                    paint,
                    (0, side, 0),
                )
                s.face(
                    [spot(outer, a, half), spot(radius, a, half), spot(radius, b, half)]
                    + [spot(outer, b, half)],
                    iron,
                    (0, side, 0),
                )
            s.face(
                [spot(radius, a, -wide / 2), spot(radius, b, -wide / 2)]
                + [spot(radius, b, wide / 2), spot(radius, a, wide / 2)],
                iron,
                (c, 0, n),
            )
            inner = radius - rim - 0.02
            s.face(
                [spot(inner, a, -wide / 2), spot(inner, b, -wide / 2)]
                + [spot(inner, b, wide / 2), spot(inner, a, wide / 2)],
                paint.toned(0.8),
                (-c, 0, -n),
            )
        for k in range(spokes):
            turn = 2 * math.pi * (k + 0.5) / spokes
            s.bar(spot(0.06, turn, out * dish), spot(radius - rim, turn, 0.0), 0.034, paint)
        hub = [
            [spot(far, 2 * math.pi * k / 8, aside) for k in range(8)]
            for far, aside in (
                (0.085, -out * 0.09),
                (0.095, out * 0.02),
                (0.07, out * 0.10),
                (0.045, out * 0.15),
            )
        ]
        loft(s, hub, paint.toned(0.9), (None, iron))


def tyred(
    s: Scene,
    at: Vec,
    radius: float,
    wide: float,
    rim: Paint,
    cap: Paint | None = None,
    share: float = 0.62,
    tyre: Paint | None = None,
    wall: Paint | None = None,
) -> None:
    """A motor wheel standing along u with its middle at `at`: a round-shouldered tyre, its side
    `wall` of its own colour if given, a disc `share` of it across and a hub `cap`."""
    u, v, z = at
    out = math.copysign(1.0, v)
    rubber = tyre or Paint((38, 37, 38))
    sides = 18

    def round_at(far: float, aside: float) -> list[Vec]:
        turns = [2 * math.pi * k / sides for k in range(sides)]
        return [(u + far * math.cos(a), v + aside, z + far * math.sin(a)) for a in turns]

    half = wide / 2
    with s.thin():
        loft(
            s,
            [
                round_at(radius * 0.9, -half),
                round_at(radius, -half * 0.6),
                round_at(radius, half * 0.6),
                round_at(radius * 0.9, half),
            ],
            rubber,
            (rubber, rubber),
        )
        side = out * (half + 0.004)
        s.face(round_at(radius * 0.88, side), rubber.toned(1.35), (0, out, 0))
        if wall is not None:
            s.face(round_at(radius * 0.82, side + out * 0.002), wall, (0, out, 0))
            s.face(round_at(radius * 0.66, side + out * 0.003), rubber.toned(1.2), (0, out, 0))
        s.face(round_at(radius * share, side + out * 0.004), rim, (0, out, 0))
        s.face(round_at(radius * share * 0.72, side + out * 0.008), rim.toned(0.78), (0, out, 0))
        s.face(
            round_at(radius * share * 0.36, side + out * 0.014), cap or rim.toned(1.2), (0, out, 0)
        )
