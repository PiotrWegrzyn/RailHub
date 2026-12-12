"""What carriages and carts (railroads.ui.pixel.art.carriages, carts) are put together from, as lit
models in metres: axles and springs, shafts and poles, horses in harness, lamps, bodies and
seats."""

import itertools
import math
from collections.abc import Sequence

from railroads.ui.pixel.art.horses import harness, horse
from railroads.ui.pixel.art.lit_scene import Flat, Paint, Scene, Stuff, Vec
from railroads.ui.pixel.art.painter import RGB
from railroads.ui.pixel.art.street_parts import Coat, limb, loft, panel, spoked, unit

OAK = Paint((128, 92, 60), Stuff.TIMBER)
ASH = Paint((176, 138, 92), Stuff.TIMBER)
BOARDS = Paint((162, 122, 78), Stuff.PLANKS, 0.22)
IRONWORK = Paint((52, 50, 52))
LACQUER: RGB = (50, 49, 58)
BRASS = Paint((220, 186, 104))
GILT = Paint((226, 192, 104))
LEATHER = Paint((58, 52, 52))
PANE = Paint((86, 104, 122))
CURTAIN = Paint((158, 44, 48))
HAY = Paint((200, 176, 108), Stuff.HAY)
DARK_SOOT = Paint((42, 40, 40))


def axle(
    s: Scene,
    u: float,
    radius: float,
    track: float,
    paint: Paint,
    spokes: int,
    tyre: Paint | None = None,
) -> None:
    """A pair of wheels on their axle, `track` metres apart."""
    s.bar((u, -track / 2, radius), (u, track / 2, radius), 0.07, IRONWORK)
    for side in (-1.0, 1.0):
        spoked(s, (u, side * track / 2, radius), radius, paint, spokes, tyre)


def spring(s: Scene, u: float, v: float, z: float, long: float) -> None:
    """An elliptic spring along u between an axle and the body over it."""
    with s.thin():
        for way in (-1.0, 1.0):
            points = [
                (u + long * (k / 6 - 0.5), v, z + way * 0.085 * math.sin(math.pi * k / 6))
                for k in range(7)
            ]
            for a, b in itertools.pairwise(points):
                s.bar(a, b, 0.03, IRONWORK, 0.045)


def shafts(s: Scene, u: Flat, out: float, z: Flat, paint: Paint) -> None:
    """Two shafts from the carriage at `u[0]` to the horse's shoulders at `u[1]`."""
    (u0, u1), (z0, z1) = u, z
    for side in (-1.0, 1.0):
        limb(
            s,
            (
                (u0, side * out * 0.92, z0),
                (u0 + (u1 - u0) * 0.4, side * out, (z0 + z1) / 2 + 0.03),
                (u1, side * out * 0.9, z1),
            ),
            (0.042, 0.036, 0.028),
            paint,
            6,
            ends=True,
        )


def pole(s: Scene, u: Flat, z: Flat, paint: Paint) -> None:
    """The pole between a pair, with its crossbar and traces."""
    (u0, u1), (z0, z1) = u, z
    limb(s, ((u0, 0.0, z0), (u1, 0.0, z1)), (0.05, 0.035), paint, 6, ends=True)
    s.bar((u0 + 0.12, -0.62, z0 + 0.05), (u0 + 0.12, 0.62, z0 + 0.05), 0.05, paint)
    with s.thin():
        for side in (-0.86, -0.22, 0.22, 0.86):
            s.bar((u0 + 0.12, side * 0.72, z0 + 0.05), (u1 - 0.5, side, 1.14), 0.03, LEATHER)


def reins(s: Scene, hands: Vec, bits: Sequence[Vec]) -> None:
    for u, v, z in bits:
        s.rope(hands, (u, v, z), 0.022, LEATHER)


def pair(
    s: Scene, u: float, names: tuple[str, str], heavy: bool = False, apart: float = 0.46
) -> list[Vec]:
    """Two horses side by side in harness at `u`; returns where the reins meet their bits."""
    bits = []
    for side, name, nod in ((-1.0, names[0], 0.0), (1.0, names[1], 0.06)):
        with s.placed(u, side * apart, 0.0, 0.0, mirrored=side > 0):
            horse(s, name, True, heavy, nod)
            harness(s, heavy=heavy, nod=nod)
        bits.append((u + 1.2, side * apart, 1.72 - nod))
    return bits


def single(s: Scene, u: float, name: str, heavy: bool = False) -> list[Vec]:
    with s.placed(u):
        horse(s, name, True, heavy)
        harness(s, heavy=heavy)
    return [(u + 1.2, side * 0.08, 1.72) for side in (-1.0, 1.0)]


def carriage_lamp(s: Scene, u: float, v: float, z: float) -> None:
    """A carriage lamp: a black case with a brass rim and a bevelled glass."""
    s.box(
        (u - 0.07, u + 0.07), (v - 0.06, v + 0.06), (z, z + 0.17), Paint((250, 232, 170)), LEATHER
    )
    s.box((u - 0.085, u + 0.085), (v - 0.075, v + 0.075), (z + 0.17, z + 0.2), BRASS)
    s.box((u - 0.04, u + 0.04), (v - 0.035, v + 0.035), (z + 0.2, z + 0.28), BRASS.toned(0.8))
    s.post(u, v, (z - 0.12, z), 0.035, LEATHER, sides=6)


def hull(
    s: Scene,
    stations: Sequence[tuple[float, Sequence[Flat]]],
    coat: Coat,
    inside: Paint | None = None,
    ends: bool = True,
) -> None:
    """A carriage's body through `stations`, how far along each lies and the outline of its right
    half there, (v, z) from the middle of its floor up, the left half its mirror image; open on
    top, its lining `inside` if given."""
    sections = []
    for u, half in stations:
        right = [(u, v, z) for v, z in half]
        left = [(u, -v, z) for v, z in reversed(half)]
        sections.append([*left, *right])
    loft(s, sections, coat, closed=False)
    paint = coat if isinstance(coat, Paint) else None
    if ends:
        for section, way in ((sections[0], (-1, 0, 0)), (sections[-1], (1, 0, 0))):
            panel(s, section, paint or first(coat, way), way)
    if inside is not None:
        inner = [
            [(u, v * 0.93, z + (0.05 if abs(v) < 0.3 else 0.0)) for u, v, z in section]
            for section in sections
        ]
        for one, two in itertools.pairwise(inner):
            for j in range(len(one) - 1):
                middle = [(one[j][k] + two[j + 1][k]) / 2 for k in range(3)]
                panel(
                    s,
                    [one[j], two[j], two[j + 1]],
                    inside,
                    (0.0, -middle[1], 1.4 - middle[2]),
                )
                panel(
                    s,
                    [one[j], two[j + 1], one[j + 1]],
                    inside,
                    (0.0, -middle[1], 1.4 - middle[2]),
                )


def first(coat: Coat, way: Sequence[float]) -> Paint:
    if isinstance(coat, Paint):
        return coat
    return coat(0, 0, (float(way[0]), float(way[1]), float(way[2])))


def cushion(s: Scene, u: Flat, v: Flat, z: Flat, paint: Paint) -> None:
    """A buttoned seat or back, rounded along its edges."""
    (u0, u1), (v0, v1), (z0, z1) = u, v, z
    s.box(u, v, (z0, z1 - 0.04), paint)
    s.box((u0 + 0.03, u1 - 0.03), (v0 + 0.03, v1 - 0.03), (z1 - 0.04, z1), paint.toned(1.08))


def cabin_side(s: Scene, outline: Sequence[Flat], half: float, coat: Coat) -> None:
    """Both sides of a body `half` metres out: a convex outline along it and up it."""
    for side in (-1.0, 1.0):
        panel(s, [(u, side * half, z) for u, z in outline], first(coat, (0, side, 0)), (0, side, 0))


def wrapped(s: Scene, path: Sequence[Flat], half: float, coat: Coat) -> None:
    """The skin of a body from one of its sides to the other along `path`, along it and up it, its
    outside to the left of the way the path runs."""
    for (u0, z0), (u1, z1) in itertools.pairwise(path):
        way = (z0 - z1, 0.0, u1 - u0)
        corners = [(u0, -half, z0), (u1, -half, z1), (u1, half, z1), (u0, half, z0)]
        panel(s, corners, first(coat, unit(way)), way)
