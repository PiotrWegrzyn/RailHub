"""Scenes of many things built as models in metres and lit as a whole, the way a layout looks in a
photograph: one sun from the upper left, shadows that fall from one thing onto the next, corners
and feet darker where less of the sky reaches them, and every face covered in what it is made of
(Stuff): courses of brick, rows of tiles, boards with their grain, setts, ribbed steel, water.

A scene (Scene) is faces in metres, each in a paint (Paint); things are put together in metres of
their own and set down anywhere turned any way (Scene.placed). It is drawn (drawn) with the map's
own projection: at every pixel the nearest face is found, where on that face the pixel lies says
what its stuff looks like there, and whether the sun sees that spot says how bright it is. It is
worked out SUPERSAMPLED times finer than it is drawn and averaged, so edges and thin ropes are
smooth.

A scene's picture comes in parts (Part) that make it up whole when laid over one another. What
lies on the ground is drawn apart from what stands on it (Scene.lying), with the shadows everything
casts on it, so a cell's ground can lie under its fences and what stands over them; a shadow
falling past the scene's own ground falls on the map's. What stands past a line across the scene
(Scene.parted) is drawn apart from the rest too, so a bridge over the water before a harbour can
pass before its ships and cranes but behind nothing else."""

import itertools
import math
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, replace
from enum import Enum, IntEnum, auto

import numpy as np
import numpy.typing as npt
from PIL import Image

from railroads.ui.iso_camera import PIXEL_CELL_WIDTH, TILT
from railroads.ui.pixel.art.painter import RGB, Sprite, fineness
from railroads.ui.pixel.art.parts import METRE, SCALE
from railroads.ui.pixel.noise import noise, table_hash

type Floats = npt.NDArray[np.float32]
type Ints = npt.NDArray[np.int64]
type Bools = npt.NDArray[np.bool_]
type Vec = tuple[float, float, float]
type Flat = tuple[float, float]

# How many metres a cell is across: the house's 8 m wall runs at 45 degrees over the ground and
# takes 8 * METRE units of SCALE art pixels both ways.
CELL_METRES = PIXEL_CELL_WIDTH / (SCALE * METRE * math.sqrt(2))
# How many times finer a scene is worked out than it is drawn.
SUPERSAMPLED = 2
# How many pixels the faces of a scene may take in all, counted as boxes, for them to be found all
# at once (_nearest_at_once) rather than one by one, which needs less memory.
AT_ONCE = 24_000_000
# How much nearer the viewer than what faces them the back of a face has to be to show, in metres, so
# that of the two sides of a thin thing, such as a ship's bulwark, the one facing the viewer does;
# and how squarely it has to lie across the view.
BACKED, SQUARELY = 0.3, 0.05

# The way the map is seen: how a point in metres on the plane, x across, y down towards the viewer
# and z up, moves across and down the picture and towards the viewer.
_RISE = math.sqrt(1 - TILT**2)
_VIEW = np.array([[1.0, 0.0, 0.0], [0.0, TILT, -_RISE], [0.0, _RISE, TILT]])


def _unit(x: float, y: float, z: float) -> npt.NDArray[np.float64]:
    way = np.array([x, y, z], dtype=np.float64)
    return way / np.linalg.norm(way)


# Where the sun stands: to the left, a little towards the viewer and high; and what fills the
# shadows, light off the sky and the ground, a little more from the right and the viewer.
SUN = _unit(-0.62, 0.34, 0.80)
FILL = _unit(0.45, 0.75, 0.48)
AMBIENT, AMBIENT_UP, AMBIENT_FILL, SUNLIGHT = 0.585, 0.075, 0.115, 0.55
# The sun is warm and the shade cool.
SUN_TINT = np.array((1.035, 1.0, 0.94), dtype=np.float32)
SHADE_TINT = np.array((0.955, 0.985, 1.05), dtype=np.float32)
# How many pixels a metre takes where what the sun sees is worked out, how far off the face a spot
# is looked at so a face does not shade itself, and how soft a shadow's edge is, in metres.
SUN_PIXELS = 9.0
SUN_BIAS = 0.16
SUN_SOFT = 0.16
# How dark a shadow falling on the map's own ground is, the same as on the scene's.
CAST = 0.36
# How bright a mirror is at least: it gives back the sky, so no shadow falls on it. And how much
# of its own colour still water keeps where it gives back what stands round it, which has to
# stand at least STANDS_OUT metres out of the water.
MIRRORED = 0.97
OWN_COLOUR = 0.24
STANDS_OUT = 0.5
# How bright what stands in lamplight is at least.
LAMPLIGHT = 0.84
# How much darker corners and feet are for what stands within this many metres round them.
HOLLOWS = ((0.9, 0.17), (3.2, 0.15))
# The dark line round what stands out before something further off, and the softer one where two
# faces of one thing meet.
OUTLINE: RGB = (24, 20, 20)
OUTLINED, CREASED = 0.62, 0.80
# How much further off what is behind has to be, in metres, for a line to run between.
STEP_BACK = 0.55


class Stuff(IntEnum):
    """What a face is made of: how it looks close up."""

    PLAIN = 0
    BRICK = auto()
    TILES = auto()
    SLATES = auto()
    SHINGLES = auto()
    BOARDS = auto()
    PLANKS = auto()
    TIMBER = auto()
    PLASTER = auto()
    SETTS = auto()
    ASHLAR = auto()
    QUAY = auto()
    COPING = auto()
    CONCRETE = auto()
    ASPHALT = auto()
    EARTH = auto()
    STEEL = auto()
    RIBBED = auto()
    CONTAINER = auto()
    HULL = auto()
    COPPER = auto()
    CANVAS = auto()
    WINDOW = auto()
    WATER = auto()
    LEAVES = auto()
    COAL = auto()
    CLAPBOARD = auto()
    SEAMED = auto()
    GLAZED = auto()
    LATTICE = auto()
    LETTERS = auto()
    FLOWERS = auto()
    GRAVEL = auto()
    YARD = auto()
    RUBBLE = auto()
    MIRROR = auto()
    POOL = auto()
    PLATES = auto()
    PAINTED = auto()
    HAY = auto()
    PANE = auto()


@dataclass(frozen=True, slots=True)
class Paint:
    """What a face shows: its colour and its stuff. `wide` and `high` are what the stuff is
    measured by: a window's panes across and up, the width of a board or a plate."""

    colour: RGB
    stuff: Stuff = Stuff.PLAIN
    wide: float = 0.0
    high: float = 0.0

    def toned(self, factor: float) -> Paint:
        r, g, b = self.colour
        tone = (
            min(255, round(r * factor)),
            min(255, round(g * factor)),
            min(255, round(b * factor)),
        )
        return Paint(tone, self.stuff, self.wide, self.high)


# How a face is drawn: lying on the ground; too thin for lines round it; casting no shadow, as
# water and what is painted on the ground do not; standing for the map's own ground, which is not
# drawn but hides what lies lower behind it, as a quay's edge hides the foot of a ship; of clear
# glass, which what stands behind it shows through; and in lamplight, as what stands in a hall.
LYING, THIN, SHADELESS, UNSEEN, CLEAR, LAMPLIT = 1, 2, 4, 8, 16, 32


@dataclass
class _Frame:
    """Where a thing's own metres lie in the scene: turned and scaled by `m`, then moved."""

    m: tuple[Vec, Vec, Vec]
    at: Vec

    def point(self, p: Sequence[float]) -> Vec:
        (a, b, c), (d, e, f), (g, h, i) = self.m
        u, v, z = p
        x, y, w = self.at
        return (
            a * u + b * v + c * z + x,
            d * u + e * v + f * z + y,
            g * u + h * v + i * z + w,
        )

    def way(self, p: Sequence[float]) -> Vec:
        (a, b, c), (d, e, f), (g, h, i) = self.m
        u, v, z = p
        x, y, w = a * u + b * v + c * z, d * u + e * v + f * z, g * u + h * v + i * z
        length = math.sqrt(x * x + y * y + w * w) or 1.0
        return (x / length, y / length, w / length)


_HERE = _Frame(((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)), (0.0, 0.0, 0.0))


class Scene:
    """Faces in metres: u and v over the ground and z up, from wherever the thing being built
    stands (placed)."""

    def __init__(self) -> None:
        self._frames = [_HERE]
        self._flags = 0
        # Where the land ends out along u and how high the water beyond it lies, if it does.
        self.water: tuple[float, float] | None = None
        # How far out along u what stands is parted in two drawn apart (Part), if it is.
        self.parted: float | None = None
        # How much light the ground throws back up on upright faces, over what fills the shade.
        self.bounce = 0.0
        # From where to where across v the map lays something over the scene's ground, such as
        # track: the shadows falling there are drawn with what stands, over it.
        self.covered: tuple[float, float] | None = None
        # How many pixels a metre takes where what the sun sees is worked out: more for a scene of
        # small things, such as people, whose hats and arms cast shadows of their own.
        self.sun_pixels = SUN_PIXELS
        self._thing = 0
        self.corners: list[Vec] = []
        self.counts: list[int] = []
        self.normals: list[Vec] = []
        self.sided: list[bool] = []
        self.along: list[Vec] = []
        self.up: list[Vec] = []
        self.origins: list[Vec] = []
        self.sizes: list[Flat] = []
        self.paints: list[Paint] = []
        self.flags: list[int] = []
        self.things: list[int] = []

    # Putting things together.

    @contextmanager
    def placed(
        self,
        u: float = 0.0,
        v: float = 0.0,
        z: float = 0.0,
        turn: float = 0.0,
        scale: float = 1.0,
        lean: float = 0.0,
        roll: float = 0.0,
        mirrored: bool = False,
    ) -> Iterator[None]:
        """What is built within stands at (u, v, z), turned `turn` degrees on the ground from u
        towards v, `scale` times its size, its nose raised `lean` degrees and rolled `roll`, and
        `mirrored` across its own length if asked."""
        outer = self._frames[-1]
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        cl, sl = math.cos(math.radians(lean)), math.sin(math.radians(lean))
        cr, sr = math.cos(math.radians(roll)), math.sin(math.radians(roll))
        flip = -1.0 if mirrored else 1.0
        yaw = np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])
        pitch = np.array([[cl, 0.0, -sl], [0.0, 1.0, 0.0], [sl, 0.0, cl]])
        bank = np.array([[1.0, 0.0, 0.0], [0.0, cr, -sr], [0.0, sr, cr]])
        own = yaw @ pitch @ bank @ np.diag([1.0, flip, 1.0]) * scale
        m = np.array(outer.m) @ own
        frame = _Frame(
            tuple(tuple(float(x) for x in row) for row in m),  # type: ignore[arg-type]
            outer.point((u, v, z)),
        )
        self._frames.append(frame)
        self._thing += 1
        try:
            yield
        finally:
            self._frames.pop()
            self._thing += 1

    @contextmanager
    def lying(self) -> Iterator[None]:
        """What is laid within lies on the ground and is drawn with it."""
        with self._flagged(LYING):
            yield

    @contextmanager
    def thin(self) -> Iterator[None]:
        """What is built within is too thin for a line round it: ropes, rails, masts' stays."""
        with self._flagged(THIN):
            yield

    @contextmanager
    def shadeless(self) -> Iterator[None]:
        """What is built within casts no shadow."""
        with self._flagged(SHADELESS):
            yield

    @contextmanager
    def clear(self) -> Iterator[None]:
        """What is built within, in Stuff.PANE, is clear glass: what stands behind it shows through
        what it gives back of the sky, and it casts no shadow."""
        with self._flagged(CLEAR | SHADELESS | THIN):
            yield

    @contextmanager
    def lamplit(self) -> Iterator[None]:
        """What is built within stands in lamplight, so no shade dims it further than LAMPLIGHT."""
        with self._flagged(LAMPLIT):
            yield

    @contextmanager
    def unseen(self) -> Iterator[None]:
        """What is laid within is the map's own ground: not drawn, but hiding what is behind."""
        with self._flagged(LYING | SHADELESS | UNSEEN):
            yield

    @contextmanager
    def _flagged(self, flag: int) -> Iterator[None]:
        before, self._flags = self._flags, self._flags | flag
        try:
            yield
        finally:
            self._flags = before

    def thing(self) -> None:
        """Parts the next faces from those before with a line where they meet."""
        self._thing += 1

    # Faces and simple solids.

    def face(
        self,
        corners: Sequence[Sequence[float]],
        paint: Paint,
        normal: Sequence[float] | None = None,
        along: Sequence[float] | None = None,
    ) -> None:
        """A flat convex face through `corners`, its stuff laid from the first of them `along`
        the way to the second unless told another way. It is seen from the side `normal` points
        to, or from both if none is given."""
        a, b = corners[0], corners[1]
        if along is None:
            along = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        length = math.sqrt(along[0] ** 2 + along[1] ** 2 + along[2] ** 2) or 1.0
        s = (along[0] / length, along[1] / length, along[2] / length)
        if normal is None:
            n = _across(corners)
        else:
            n = (normal[0], normal[1], normal[2])
        size = math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2)
        if size < 1e-12:
            return
        n = (n[0] / size, n[1] / size, n[2] / size)
        t = (n[1] * s[2] - n[2] * s[1], n[2] * s[0] - n[0] * s[2], n[0] * s[1] - n[1] * s[0])
        reach_s = reach_t = low_s = low_t = 0.0
        for p in corners:
            d = (p[0] - a[0], p[1] - a[1], p[2] - a[2])
            along_s = d[0] * s[0] + d[1] * s[1] + d[2] * s[2]
            along_t = d[0] * t[0] + d[1] * t[1] + d[2] * t[2]
            reach_s, low_s = max(reach_s, along_s), min(low_s, along_s)
            reach_t, low_t = max(reach_t, along_t), min(low_t, along_t)
        if -low_t > reach_t:
            t = (-t[0], -t[1], -t[2])
            reach_t, low_t = -low_t, -reach_t
        frame = self._frames[-1]
        start = (
            a[0] + s[0] * low_s + t[0] * low_t,
            a[1] + s[1] * low_s + t[1] * low_t,
            a[2] + s[2] * low_s + t[2] * low_t,
        )
        self.corners += [frame.point(p) for p in corners]
        self.counts.append(len(corners))
        self.normals.append(frame.way(n))
        self.sided.append(normal is not None)
        self.along.append(frame.way(s))
        self.up.append(frame.way(t))
        self.origins.append(frame.point(start))
        self.sizes.append((reach_s - low_s, reach_t - low_t))
        self.paints.append(paint)
        self.flags.append(self._flags)
        self.things.append(self._thing)

    def box(
        self,
        u: Flat,
        v: Flat,
        z: Flat,
        paint: Paint,
        top: Paint | None = None,
        ends: Paint | None = None,
    ) -> None:
        """A block over `u` by `v` from `z[0]` to `z[1]`, its top and its two ends along u in
        paints of their own if given."""
        (u0, u1), (v0, v1), (z0, z1) = u, v, z
        top, ends = top or paint, ends or paint
        self.face([(u0, v0, z1), (u1, v0, z1), (u1, v1, z1), (u0, v1, z1)], top, (0, 0, 1))
        self.face([(u0, v1, z0), (u1, v1, z0), (u1, v1, z1), (u0, v1, z1)], paint, (0, 1, 0))
        self.face([(u0, v0, z0), (u1, v0, z0), (u1, v0, z1), (u0, v0, z1)], paint, (0, -1, 0))
        self.face([(u1, v0, z0), (u1, v1, z0), (u1, v1, z1), (u1, v0, z1)], ends, (1, 0, 0))
        self.face([(u0, v0, z0), (u0, v1, z0), (u0, v1, z1), (u0, v0, z1)], ends, (-1, 0, 0))

    def prism(self, points: Sequence[Flat], z: Flat, side: Paint, top: Paint | None = None) -> None:
        """A block standing on the convex outline `points` from `z[0]` to `z[1]`."""
        z0, z1 = z
        mid_u = sum(p[0] for p in points) / len(points)
        mid_v = sum(p[1] for p in points) / len(points)
        self.face([(a, b, z1) for a, b in points], top or side, (0, 0, 1), (1, 0, 0))
        for (a, b), (c, d) in zip(points, [*points[1:], points[0]], strict=True):
            nu, nv = d - b, a - c
            if (a + c) / 2 * nu + (b + d) / 2 * nv < mid_u * nu + mid_v * nv:
                nu, nv = -nu, -nv
            self.face([(a, b, z0), (c, d, z0), (c, d, z1), (a, b, z1)], side, (nu, nv, 0))

    def gable(
        self,
        u: Flat,
        v: Flat,
        z: Flat,
        roof: Paint,
        wall: Paint,
        over: float = 0.35,
        ends: float | None = None,
        thick: float = 0.16,
    ) -> None:
        """A pitched roof over `u` by `v`, its ridge along u, from eaves at `z[0]` to the ridge at
        `z[1]`, out past the walls by `over` along the eaves and `ends` at the gables, which are
        `wall`."""
        (u0, u1), (v0, v1), (eaves, ridge) = u, v, z
        ends = over if ends is None else ends
        mid, half = (v0 + v1) / 2, (v1 - v0) / 2
        fall = (ridge - eaves) / half
        for at, way in ((u0, -1.0), (u1, 1.0)):
            self.face([(at, v0, eaves), (at, v1, eaves), (at, mid, ridge)], wall, (way, 0, 0))
        low = eaves - over * fall
        a, b = u0 - ends, u1 + ends
        for side in (-1.0, 1.0):
            out = mid + side * (half + over)
            slope = (0.0, side * fall, 1.0)
            self.face([(a, out, low), (b, out, low), (b, mid, ridge), (a, mid, ridge)], roof, slope)
            self.face(
                [(a, out, low - thick), (b, out, low - thick), (b, out, low), (a, out, low)],
                roof.toned(0.62),
                (0, side, 0),
            )
            for at, way in ((a, -1.0), (b, 1.0)):
                self.face(
                    [
                        (at, out, low - thick),
                        (at, mid, ridge - thick),
                        (at, mid, ridge),
                        (at, out, low),
                    ],
                    roof.toned(0.7),
                    (way, 0, 0),
                )

    def hip(self, u: Flat, v: Flat, z: Flat, roof: Paint, over: float = 0.35) -> None:
        """A hipped roof over `u` by `v` from eaves at `z[0]` to its ridge at `z[1]`, sloping on
        all four sides."""
        (u0, u1), (v0, v1), (eaves, ridge) = u, v, z
        u0, u1, v0, v1 = u0 - over, u1 + over, v0 - over, v1 + over
        if u1 - u0 >= v1 - v0:
            half = (v1 - v0) / 2
            a, b = (u0 + half, (v0 + v1) / 2, ridge), (u1 - half, (v0 + v1) / 2, ridge)
        else:
            half = (u1 - u0) / 2
            a, b = ((u0 + u1) / 2, v0 + half, ridge), ((u0 + u1) / 2, v1 - half, ridge)
        rise = (ridge - eaves) / half
        c = [(u0, v0, eaves), (u1, v0, eaves), (u1, v1, eaves), (u0, v1, eaves)]
        if u1 - u0 >= v1 - v0:
            sides = [
                ([c[0], c[1], b, a], (0, -rise, 1)),
                ([c[1], c[2], b], (rise, 0, 1)),
                ([c[2], c[3], a, b], (0, rise, 1)),
                ([c[3], c[0], a], (-rise, 0, 1)),
            ]
        else:
            sides = [
                ([c[0], c[1], a], (0, -rise, 1)),
                ([c[1], c[2], b, a], (rise, 0, 1)),
                ([c[2], c[3], b], (0, rise, 1)),
                ([c[3], c[0], a, b], (-rise, 0, 1)),
            ]
        for corners, normal in sides:
            self.face(corners, roof, normal)
        edge = roof.toned(0.6)
        for (p, q), way in zip(
            ((c[0], c[1]), (c[1], c[2]), (c[2], c[3]), (c[3], c[0])),
            ((0, -1, 0), (1, 0, 0), (0, 1, 0), (-1, 0, 0)),
            strict=True,
        ):
            low = eaves - 0.16
            self.face([(p[0], p[1], low), (q[0], q[1], low), q, p], edge, way)

    def lathe(
        self,
        profile: Sequence[Flat],
        paint: Paint,
        cap: Paint | None = None,
        at: Flat = (0.0, 0.0),
        sides: int = 16,
    ) -> None:
        """A round thing on an upright axis: `profile` gives its radius at each height, (z, r),
        from its foot up; closed on top in `cap` if given."""
        cu, cv = at
        ring = [
            (math.cos(2 * math.pi * k / sides), math.sin(2 * math.pi * k / sides))
            for k in range(sides + 1)
        ]
        for (z0, r0), (z1, r1) in itertools.pairwise(profile):
            lift = (r0 - r1) / ((z1 - z0) or 1e-9) if z1 != z0 else 1e9
            for k in range(sides):
                (c0, s0), (c1, s1) = ring[k], ring[k + 1]
                mid_c, mid_s = (c0 + c1) / 2, (s0 + s1) / 2
                corners = [
                    (cu + r0 * c0, cv + r0 * s0, z0),
                    (cu + r0 * c1, cv + r0 * s1, z0),
                    (cu + r1 * c1, cv + r1 * s1, z1),
                    (cu + r1 * c0, cv + r1 * s0, z1),
                ]
                if r1 < 1e-6:
                    corners = corners[:3]
                elif r0 < 1e-6:
                    corners = [corners[0], corners[2], corners[3]]
                normal = (mid_c, mid_s, lift) if abs(lift) < 1e8 else (0, 0, math.copysign(1, lift))
                self.face(corners, paint, normal, (-mid_s, mid_c, 0.0))
        if cap is not None:
            z, r = profile[-1]
            self.face(
                [(cu + r * c, cv + r * s, z) for c, s in ring[:-1]], cap, (0, 0, 1), (1, 0, 0)
            )

    def post(
        self,
        u: float,
        v: float,
        z: Flat,
        radius: float,
        paint: Paint,
        cap: Paint | None = None,
        sides: int = 8,
    ) -> None:
        """A round upright at (u, v)."""
        self.lathe([(z[0], radius), (z[1], radius)], paint, cap or paint, (u, v), sides)

    def bar(
        self,
        a: Sequence[float],
        b: Sequence[float],
        wide: float,
        paint: Paint,
        high: float | None = None,
    ) -> None:
        """A square beam from `a` to `b`, `wide` across and `high` deep (as wide if not given),
        leaning any way."""
        high = wide if high is None else high
        d = [q - p for p, q in zip(a, b, strict=True)]
        length = math.sqrt(sum(x * x for x in d)) or 1.0
        d = [x / length for x in d]
        ref = (0.0, 0.0, 1.0) if abs(d[2]) < 0.95 else (1.0, 0.0, 0.0)
        p = [
            d[1] * ref[2] - d[2] * ref[1],
            d[2] * ref[0] - d[0] * ref[2],
            d[0] * ref[1] - d[1] * ref[0],
        ]
        size = math.sqrt(sum(x * x for x in p))
        p = [x / size for x in p]
        q = [d[1] * p[2] - d[2] * p[1], d[2] * p[0] - d[0] * p[2], d[0] * p[1] - d[1] * p[0]]
        signs = ((1, 1), (1, -1), (-1, -1), (-1, 1))

        def corner(end: Sequence[float], sign: tuple[int, int]) -> Vec:
            i, j = sign
            return tuple(
                e + (i * x * wide + j * y * high) / 2 for e, x, y in zip(end, p, q, strict=True)
            )  # type: ignore[return-value]

        for one, two in zip(signs, (*signs[1:], signs[0]), strict=True):
            way = [
                (one[0] + two[0]) / 2 * x + (one[1] + two[1]) / 2 * y
                for x, y in zip(p, q, strict=True)
            ]
            self.face([corner(a, one), corner(b, one), corner(b, two), corner(a, two)], paint, way)
        self.face([corner(b, sign) for sign in signs], paint, d)
        self.face([corner(a, sign) for sign in signs], paint, [-x for x in d])

    def rope(self, a: Sequence[float], b: Sequence[float], wide: float, paint: Paint) -> None:
        """A rope, wire or thin rail from `a` to `b`: a strip turned to face the viewer whichever
        way the scene is seen, with no line round it."""
        self._strips.append((self._frames[-1].point(a), self._frames[-1].point(b), wide, paint))

    @property
    def _strips(self) -> list[tuple[Vec, Vec, float, Paint]]:
        return self.__dict__.setdefault("strips", [])

    def skin(
        self,
        sections: Sequence[Sequence[Vec]],
        paint: Paint | Callable[[int, int], Paint],
        inside: Sequence[float] | None = None,
    ) -> None:
        """A skin through cross sections of as many points each, such as a ship's sides; `paint`
        may tell it by section and point. Seen from both sides, or only from outside of the line
        through `inside`, a (v, z) point the sections run round."""
        for i, (one, two) in enumerate(itertools.pairwise(sections)):
            for j in range(len(one) - 1):
                a, b, c, d = one[j], two[j], two[j + 1], one[j + 1]
                here = paint(i, j) if callable(paint) else paint
                for corners in ([a, b, c], [a, c, d]):
                    n = _across(corners)
                    if n[0] ** 2 + n[1] ** 2 + n[2] ** 2 < 1e-14:
                        continue
                    if inside is not None:
                        mid = [sum(p[k] for p in corners) / 3 for k in range(3)]
                        if n[1] * (mid[1] - inside[0]) + n[2] * (mid[2] - inside[1]) < 0:
                            n = (-n[0], -n[1], -n[2])
                        self.face(corners, here, n, (b[0] - a[0], b[1] - a[1], b[2] - a[2]))
                    else:
                        self.face(corners, here, None, (b[0] - a[0], b[1] - a[1], b[2] - a[2]))


def _across(corners: Sequence[Sequence[float]]) -> Vec:
    """Which way a flat face lies across (either side of it)."""
    nx = ny = nz = 0.0
    for (ax, ay, az), (bx, by, bz) in zip(corners, [*corners[1:], corners[0]], strict=True):
        nx += (ay - by) * (az + bz)
        ny += (az - bz) * (ax + bx)
        nz += (ax - bx) * (ay + by)
    return nx, ny, nz


# Finding the nearest face at every pixel.


@dataclass
class _Faces:
    """A scene's faces turned to the way it is drawn, in arrays."""

    points: npt.NDArray[np.float64]
    starts: Ints
    counts: Ints
    normal: npt.NDArray[np.float64]
    sided: Bools
    along: npt.NDArray[np.float64]
    up: npt.NDArray[np.float64]
    origin: npt.NDArray[np.float64]
    size: Floats
    colour: Floats
    stuff: npt.NDArray[np.int64]
    measure: Floats
    flags: npt.NDArray[np.int64]
    thing: npt.NDArray[np.int64]


def _turned(scene: Scene, heading: float, mirrored: bool) -> _Faces:
    """The scene turned `heading` degrees on the map, u running that way from the map's x axis
    towards its y, and mirrored across u first if asked."""
    c, s = math.cos(math.radians(heading)), math.sin(math.radians(heading))
    flip = -1.0 if mirrored else 1.0
    turn = np.array([[c, -s * flip, 0.0], [s, c * flip, 0.0], [0.0, 0.0, 1.0]])
    strips = scene._strips
    _face_strips(scene, strips, turn)

    def turned(points: list[Vec]) -> npt.NDArray[np.float64]:
        x, y, z = np.array(points, dtype=np.float64).T
        return np.stack(
            [turn[0, 0] * x + turn[0, 1] * y, turn[1, 0] * x + turn[1, 1] * y, z], axis=1
        )

    counts = np.array(scene.counts, dtype=np.int64)
    return _Faces(
        turned(scene.corners),
        np.cumsum(counts) - counts,
        counts,
        turned(scene.normals),
        np.array(scene.sided),
        turned(scene.along),
        turned(scene.up),
        turned(scene.origins),
        np.array(scene.sizes, dtype=np.float32),
        np.array([paint.colour for paint in scene.paints], dtype=np.float32),
        np.array([int(paint.stuff) for paint in scene.paints], dtype=np.int64),
        np.array([(paint.wide, paint.high) for paint in scene.paints], dtype=np.float32),
        np.array(scene.flags, dtype=np.int64),
        np.array(scene.things, dtype=np.int64),
    )


def _face_strips(scene: Scene, strips: list, turn: npt.NDArray[np.float64]) -> None:
    """Adds each rope as a strip facing the viewer, seen with the scene turned by `turn`."""
    back = np.linalg.inv(turn)
    view = [float(x) for x in back @ _VIEW[2]]
    flags, frames, thing = scene._flags, scene._frames, scene._thing
    scene._flags, scene._frames = THIN, [_HERE]
    for a, b, wide, paint in strips:
        d = [q - p for p, q in zip(a, b, strict=True)]
        p = (
            d[1] * view[2] - d[2] * view[1],
            d[2] * view[0] - d[0] * view[2],
            d[0] * view[1] - d[1] * view[0],
        )
        size = math.sqrt(sum(x * x for x in p))
        if size < 1e-9:
            continue
        o = [x / size * wide / 2 for x in p]
        scene._thing += 1
        scene.face(
            [
                tuple(x - y for x, y in zip(a, o, strict=True)),
                tuple(x - y for x, y in zip(b, o, strict=True)),
                tuple(x + y for x, y in zip(b, o, strict=True)),
                tuple(x + y for x, y in zip(a, o, strict=True)),
            ],
            paint,
        )
    strips.clear()
    scene._flags, scene._frames, scene._thing = flags, frames, thing


@dataclass
class _Sight:
    """A way of looking at the scene along parallel lines: `axes` across, down and towards the
    eye, `k` pixels to a metre, its picture's corner at (left, top) and its size."""

    axes: npt.NDArray[np.float64]
    k: float
    left: int
    top: int
    width: int
    height: int


def _seen(
    faces: _Faces, which: Ints, sight: _Sight, both_sides: bool, least: float = 0.0
) -> tuple[Floats, Ints]:
    """How near the eye the nearest of the faces `which` is at each pixel, and which it is: -1
    where there is none. Faces less than `least` pixels across and down are left out."""
    near = np.full((sight.height, sight.width), -np.inf, dtype=np.float32)
    found = np.full((sight.height, sight.width), -1, dtype=np.int32)
    across, down, towards = sight.axes
    xs = _dot(faces.points, across) * sight.k - sight.left
    ys = _dot(faces.points, down) * sight.k - sight.top
    boxes = [
        edge.reduceat(line, faces.starts)[which]
        for line in (xs, ys)
        for edge in (np.minimum, np.maximum)
    ]
    n = faces.normal[which]
    n_across, n_down, n_towards = _dot(n, across), _dot(n, down), _dot(n, towards)
    seen = np.abs(n_towards) > 2e-3
    if not both_sides:
        seen &= (n_towards > 0) | ~faces.sided[which]
    seen &= (boxes[1] > 0) & (boxes[0] < sight.width) & (boxes[3] > 0) & (boxes[2] < sight.height)
    if least:
        seen &= (boxes[1] - boxes[0] >= least) | (boxes[3] - boxes[2] >= least)
    kept = np.flatnonzero(seen)
    first = faces.starts[which[kept]]
    plane = _dot(faces.points[first], n[kept].T) / n_towards[kept]
    a, b = -n_across[kept] / sight.k / n_towards[kept], -n_down[kept] / sight.k / n_towards[kept]
    c = plane + a * sight.left + b * sight.top
    x0 = np.maximum(np.floor(boxes[0][kept]), 0).astype(np.int64).tolist()
    x1 = np.minimum(np.ceil(boxes[1][kept]) + 1, sight.width).astype(np.int64).tolist()
    y0 = np.maximum(np.floor(boxes[2][kept]), 0).astype(np.int64).tolist()
    y1 = np.minimum(np.ceil(boxes[3][kept]) + 1, sight.height).astype(np.int64).tolist()
    indices = which[kept]
    starts, counts = first, faces.counts[indices]
    flat = [line.astype(np.float32) for line in (a, b, c)]
    corners = np.array([x0, x1, y0, y1], dtype=np.int64).reshape(4, -1)
    if int(((corners[1] - corners[0]) * (corners[3] - corners[2])).sum()) <= AT_ONCE:
        _nearest_at_once(near, found, indices, corners, (xs, ys), (starts, counts), flat)
        return near, found
    right = np.arange(sight.width, dtype=np.float32) + np.float32(0.5)
    below = (np.arange(sight.height, dtype=np.float32) + np.float32(0.5))[:, None]
    starts, counts = first.tolist(), counts.tolist()
    x_list, y_list = xs.tolist(), ys.tolist()
    for number, index in enumerate(indices.tolist()):
        start = starts[number]
        end = start + counts[number]
        rows, cols = slice(y0[number], y1[number]), slice(x0[number], x1[number])
        px, py = right[cols], below[rows]
        inside = _inside(x_list[start:end], y_list[start:end], px, py)
        if inside is None:
            continue
        depth = px * np.float32(a[number]) + (py * np.float32(b[number]) + np.float32(c[number]))
        here = near[rows, cols]
        inside &= depth > here - np.float32(1e-4)
        np.copyto(here, depth, where=inside)
        np.copyto(found[rows, cols], index, where=inside)
    return near, found


def _nearest_at_once(
    near: Floats,
    found: Ints,
    indices: Ints,
    corners: Ints,
    points: tuple[npt.NDArray[np.float64], npt.NDArray[np.float64]],
    runs: tuple[Ints, Ints],
    planes: list[Floats],
) -> None:
    """What _seen does face by face for all the faces `indices` at once, many times quicker where
    they are many and small, and the same to the last bit: every pixel within each face is found,
    and then one face after another is taken at all the pixels, in the order they come."""
    x0, x1, y0, y1 = corners
    starts, counts = runs
    wide, high = x1 - x0, y1 - y0
    # Faces as big as one another, with as many corners, are looked at together.
    sizes = [
        np.exp2(np.ceil(np.log2(np.maximum(side, 2)))).astype(np.int64) for side in (wide, high)
    ]
    kinds = (sizes[0] * 100_000 + sizes[1]) * 100 + np.minimum(counts, 99)
    pixels, depths, orders = [], [], []
    for kind in np.unique(kinds).tolist():
        same = np.flatnonzero(kinds == kind)
        across, down = int(sizes[0][same[0]]), int(sizes[1][same[0]])
        step = max(1, 4_000_000 // (across * down))
        for count in np.unique(counts[same]).tolist():
            alike = same[counts[same] == count]
            for part in range(0, len(alike), step):
                here = alike[part : part + step]
                place = starts[here][:, None] + np.arange(count)
                px = (x0[here][:, None] + np.arange(across)).astype(np.float32) + np.float32(0.5)
                py = (y0[here][:, None] + np.arange(down)).astype(np.float32) + np.float32(0.5)
                inside = _all_inside(points[0][place], points[1][place], px, py)
                inside &= (np.arange(across) < wide[here][:, None])[:, None, :]
                inside &= (np.arange(down) < high[here][:, None])[:, :, None]
                face, row, col = np.nonzero(inside)
                a, b, c = (plane[here][face] for plane in planes)
                depths.append(px[face, col] * a + (py[face, row] * b + c))
                pixels.append((y0[here][face] + row) * near.shape[1] + x0[here][face] + col)
                orders.append(here[face])
    if not pixels:
        return
    pixel, depth, order = (np.concatenate(part) for part in (pixels, depths, orders))
    sorting = np.argsort(pixel * len(indices) + order, kind="stable")
    pixel, depth, order = pixel[sorting], depth[sorting], order[sorting]
    places = np.arange(len(pixel))
    new = np.append(True, pixel[1:] != pixel[:-1]) if len(pixel) else np.zeros(0, dtype=bool)
    turn = places - np.maximum.accumulate(np.where(new, places, 0))
    by_turn = np.argsort(turn, kind="stable")
    ends = np.cumsum(np.bincount(turn)).tolist()
    nearest, whose = near.reshape(-1), found.reshape(-1)
    for start, end in zip([0, *ends], ends, strict=False):
        at = by_turn[start:end]
        spot, far = pixel[at], depth[at]
        wins = far > nearest[spot] - np.float32(1e-4)
        nearest[spot[wins]] = far[wins]
        whose[spot[wins]] = indices[order[at[wins]]]


def _all_inside(
    x: npt.NDArray[np.float64], y: npt.NDArray[np.float64], px: Floats, py: Floats
) -> Bools:
    """What _inside says for many outlines at once, each with its own pixels: a picture for each."""
    nx, ny = np.roll(x, -1, axis=1), np.roll(y, -1, axis=1)
    area = np.zeros(len(x))
    for corner in range(x.shape[1]):
        area = area + (x[:, corner] * ny[:, corner] - nx[:, corner] * y[:, corner])
    sign = np.where(area > 0, 1.0, -1.0)
    inside = np.broadcast_to(
        (np.abs(area) >= 1e-9)[:, None, None], (len(x), py.shape[1], px.shape[1])
    ).copy()
    for corner in range(x.shape[1]):
        ax, ay = x[:, corner], y[:, corner]
        ex, ey = (nx[:, corner] - ax) * sign, (ny[:, corner] - ay) * sign
        along = (
            py * ex.astype(np.float32)[:, None] + (ey * ax - ex * ay).astype(np.float32)[:, None]
        )
        side = along[:, :, None] - (px * ey.astype(np.float32)[:, None])[:, None, :]
        inside &= side >= np.float32(-2e-3)
    return inside


def _visible(faces: _Faces, which: Ints, sight: _Sight) -> tuple[Floats, Ints]:
    """How near the eye what shows at each pixel is and which of the faces `which` it is, as _seen:
    the nearest of those turned to the viewer, or the back of one turned away where it stands well
    before them. So one looks up at the underside of a roof running out past its gable, not through
    it, though a roof is laid as faces seen from above."""
    near, found = _seen(faces, which, sight, both_sides=False)
    lying = replace(faces, normal=_true_normals(faces))
    towards = sight.axes[2]
    away = faces.sided[which] & (_dot(faces.normal[which], towards) <= 0)
    away &= _dot(lying.normal[which], towards) < -SQUARELY
    shows = ((faces.flags[which] & UNSEEN) == 0) & (faces.stuff[which] != Stuff.MIRROR)
    back, behind = _seen(lying, which[away & shows], sight, both_sides=True)
    rows, cols = np.nonzero(back > near + np.float32(BACKED))
    fronts = _depth_of(lying, found[rows, cols], sight, rows, cols)
    through = back[rows, cols] > fronts + BACKED
    rows, cols = rows[through], cols[through]
    near[rows, cols], found[rows, cols] = back[rows, cols], behind[rows, cols]
    return near, found


def _depth_of(
    faces: _Faces, which: Ints, sight: _Sight, rows: Ints, cols: Ints
) -> npt.NDArray[np.float64]:
    """How near the eye the faces `which` lie, one at each of the pixels: endlessly far where it is
    none."""
    across, down, towards = sight.axes
    normal, corner = faces.normal[which], faces.points[faces.starts[which]]
    x, y = (cols + sight.left + 0.5) / sight.k, (rows + sight.top + 0.5) / sight.k
    aside = x * _dot(normal, across) + y * _dot(normal, down)
    facing = _dot(normal, towards)
    facing = np.where(np.abs(facing) < SQUARELY, np.copysign(SQUARELY, facing), facing)
    return np.where(which >= 0, ((corner * normal).sum(axis=1) - aside) / facing, -np.inf)


def _true_normals(faces: _Faces) -> npt.NDArray[np.float64]:
    """Which way each face lies by its corners, on the side it is seen from: what it is told, for its
    light, may be rounder than it is."""
    following = np.arange(1, len(faces.points) + 1)
    following[faces.starts + faces.counts - 1] = faces.starts
    (ax, ay, az), (bx, by, bz) = faces.points.T, faces.points[following].T
    turns = np.stack([ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx], axis=1)
    normal = np.add.reduceat(turns, faces.starts)
    along = normal[:, 0] * faces.normal[:, 0] + normal[:, 1] * faces.normal[:, 1]
    along += normal[:, 2] * faces.normal[:, 2]
    size = np.sqrt((normal**2).sum(axis=1))
    return normal * (np.where(along < 0, -1.0, 1.0) / np.maximum(size, 1e-12))[:, None]


def _inside(x: list[float], y: list[float], px: Floats, py: Floats) -> Bools | None:
    """Which of the pixels at `px` across and `py` down lie within the convex outline (x, y)."""
    nx, ny = [*x[1:], x[0]], [*y[1:], y[0]]
    area = sum(ax * by - bx * ay for ax, ay, bx, by in zip(x, y, nx, ny, strict=True))
    if abs(area) < 1e-9:
        return None
    sign = 1.0 if area > 0 else -1.0
    inside = None
    for ax, ay, bx, by in zip(x, y, nx, ny, strict=True):
        ex, ey = (bx - ax) * sign, (by - ay) * sign
        if ex == 0 and ey == 0:
            continue
        side = (py * np.float32(ex) + np.float32(ey * ax - ex * ay)) - px * np.float32(ey)
        within = side >= np.float32(-2e-3)
        if inside is None:
            inside = within
        else:
            inside &= within
    return inside


def _dot(points: npt.NDArray[np.float64], way: npt.NDArray[np.float64]) -> npt.NDArray[np.float64]:
    """How far each point lies along `way`, summed the same on every processor (BLAS is not)."""
    return points[..., 0] * way[0] + points[..., 1] * way[1] + points[..., 2] * way[2]


# What each stuff looks like, at spots `s` along a face and `t` up it, in metres.


@dataclass
class _Spots:
    """The spots of the picture showing one stuff: where on their faces, where in the scene, their
    faces' size and measures, a number of their face's own and its colour."""

    s: Floats
    t: Floats
    x: Floats
    y: Floats
    z: Floats
    size: Floats
    measure: Floats
    face: Ints
    colour: Floats


def _tint(colour: Floats, factor: npt.ArrayLike) -> Floats:
    return colour * np.asarray(factor, dtype=np.float32)[:, None]


def _like(colour: Floats, one: RGB) -> Floats:
    """`one` colour at as many spots as `colour` has."""
    return np.broadcast_to(np.array(one, dtype=np.float32), colour.shape)


def _mixed(colour: Floats, other: npt.ArrayLike, share: npt.ArrayLike) -> Floats:
    share = np.clip(np.asarray(share, dtype=np.float32), 0, 1)[:, None]
    return colour + (np.asarray(other, dtype=np.float32) - colour) * share


def _line(distance: npt.ArrayLike, half: float, soft: float = 0.05) -> Floats:
    """1 within `half` metres of a line, fading to 0 over `soft` more."""
    return np.clip(
        (half + soft - np.abs(np.asarray(distance, dtype=np.float32))) / soft, 0, 1
    ).astype(np.float32)


def _laid(s: Floats, t: Floats, long: float, high: float, seed: int, bond: float = 0.5):
    """Bricks, slates, tiles or planks `long` by `high`, each row `bond` of one along from the
    last: the distance from each spot to the nearest joint along and up, and a random number for
    each brick."""
    row = np.floor(t / high)
    along = s / long + bond * (row % 2)
    one = np.floor(along)
    to_side = np.minimum(along - one, one + 1 - along) * long
    up = t - row * high
    to_row = np.minimum(up, high - up)
    tone = table_hash(one.astype(np.int64), row.astype(np.int64), seed)
    return to_side, to_row, up / high, tone


def _blotches(p: _Spots, scale: float, seed: int) -> Floats:
    """Slow changes over the whole scene, from -0.5 to 0.5: damp, sun and dirt."""
    return noise(p.x + p.z * 0.7, p.y - p.z * 0.9, scale, seed) - np.float32(0.5)


def _grain(p: _Spots, scale: float, seed: int) -> Floats:
    return noise(p.s + p.face * 1.7, p.t + p.face * 0.9, scale, seed) - np.float32(0.5)


def _plain(p: _Spots) -> Floats:
    return _tint(p.colour, 1 + 0.10 * _blotches(p, 1.3, 3) + 0.05 * _grain(p, 0.16, 5))


def _brick(p: _Spots) -> Floats:
    side, row, _, tone = _laid(p.s, p.t, 0.62, 0.27, 11)
    out = _tint(p.colour, 0.84 + 0.30 * tone + 0.16 * _blotches(p, 3.5, 12))
    burnt = tone > 0.93
    out[burnt] *= np.float32(0.74)
    joint = np.maximum(_line(side, 0.012, 0.05), _line(row, 0.012, 0.05))
    out = _mixed(out, np.array((188, 172, 152), dtype=np.float32) * 0.86, joint * 0.42)
    streak = np.clip(noise(p.s + p.face, p.t * 0.12, 0.7, 14) - 0.62, 0, 1)
    return _tint(out, 1 - 0.75 * streak)


def _tiles(p: _Spots) -> Floats:
    side, _, up, tone = _laid(p.s, p.t, 0.34, 0.42, 21, 0.0)
    round_ = np.clip(side / 0.17, 0, 1)
    out = _tint(p.colour, 0.80 + 0.26 * tone + 0.24 * _blotches(p, 3.0, 22))
    out = _tint(out, 0.72 + 0.34 * np.sqrt(round_))
    out = _tint(out, np.where(up < 0.2, 0.66, 1.0 + 0.10 * up))
    moss = np.clip(noise(p.s + p.face * 3.1, p.t, 1.1, 24) - 0.70, 0, 1) * 2.2
    return _mixed(out, (94, 100, 62), moss * 0.6)


def _slates(p: _Spots) -> Floats:
    side, _, up, tone = _laid(p.s, p.t, 0.46, 0.36, 31)
    out = _tint(p.colour, 0.84 + 0.30 * tone + 0.20 * _blotches(p, 3.2, 32))
    out = _tint(out, np.where(up < 0.2, 0.68, 1.03))
    out = _tint(out, 1 - 0.28 * _line(side, 0.01, 0.05))
    lichen = np.clip(noise(p.s + p.face * 2.3, p.t, 0.8, 34) - 0.74, 0, 1) * 2.0
    return _mixed(out, (150, 152, 124), lichen * 0.5)


def _shingles(p: _Spots) -> Floats:
    side, _, up, tone = _laid(p.s, p.t, 0.30, 0.44, 41, 0.37)
    out = _tint(p.colour, 0.79 + 0.36 * tone + 0.18 * _blotches(p, 2.4, 42))
    out = _tint(out, np.where(up < 0.2, 0.62, 1.0))
    return _tint(out, 1 - 0.35 * _line(side, 0.012, 0.045))


def _boards(p: _Spots) -> Floats:
    """Boards standing on end side by side."""
    wide = np.where(p.measure[:, 0] > 0, p.measure[:, 0], np.float32(0.30))
    along = p.s / wide
    one = np.floor(along)
    tone = table_hash(one.astype(np.int64) + p.face * 7, p.face, 51)
    gap = np.minimum(along - one, one + 1 - along) * wide
    grain = noise(p.s * 9 + p.face, p.t * 0.9, 1.0, 52) - 0.5
    out = _tint(p.colour, 0.80 + 0.34 * tone + 0.22 * grain + 0.12 * _blotches(p, 2.2, 53))
    out = _tint(out, 1 - 0.52 * _line(gap, 0.012, 0.045))
    low = np.clip(1 - p.t / 0.9, 0, 1)
    return _tint(out, 1 - 0.22 * low)


def _planks(p: _Spots) -> Floats:
    """Planks lying across, such as a deck: rows along s, butted end to end."""
    wide = np.where(p.measure[:, 0] > 0, p.measure[:, 0], np.float32(0.32))
    up = p.t / wide
    row = np.floor(up)
    shift = table_hash(row.astype(np.int64), p.face, 60) * 4
    along = (p.s + shift) / 4.2
    one = np.floor(along)
    tone = table_hash(one.astype(np.int64) + 31 * row.astype(np.int64), p.face, 61)
    gap = np.minimum(up - row, row + 1 - up) * wide
    butt = np.minimum(along - one, one + 1 - along) * 4.2
    grain = noise(p.s * 0.9, p.t * 9 + p.face, 1.0, 62) - 0.5
    out = _tint(p.colour, 0.80 + 0.32 * tone + 0.24 * grain + 0.20 * _blotches(p, 2.6, 63))
    out = _tint(out, 1 - 0.55 * _line(gap, 0.014, 0.045))
    return _tint(out, 1 - 0.40 * _line(butt, 0.012, 0.04))


def _timber(p: _Spots) -> Floats:
    """A squared beam, its grain running the longer way."""
    longer = p.size[:, 0] >= p.size[:, 1]
    along = np.where(longer, p.s, p.t)
    across = np.where(longer, p.t, p.s)
    grain = noise(along * 0.8 + p.face, across * 10 + p.face * 3, 1.0, 71) - 0.5
    return _tint(p.colour, 0.96 + 0.36 * grain + 0.10 * _blotches(p, 1.6, 72))


def _plaster(p: _Spots) -> Floats:
    out = _tint(p.colour, 0.97 + 0.12 * _blotches(p, 2.4, 81) + 0.07 * _grain(p, 0.25, 82))
    streak = np.clip(noise(p.s * 1.6 + p.face, p.t * 0.16, 0.8, 83) - 0.6, 0, 1)
    out = _tint(out, 1 - 0.55 * streak)
    low = np.clip(1 - p.t / 1.1, 0, 1)
    return _mixed(out, (150, 138, 116), low * 0.35)


def _setts(p: _Spots) -> Floats:
    """Setts in rows across the view, as in the ground of the towns round (fillers), each domed
    and lit from the upper left, with moss and dirt in the joints, `high` telling how much they
    stand out from one another if it is given: less where they are worn smooth."""
    long, deep = 0.71, 0.99
    rough = np.where(p.measure[:, 1] > 0, p.measure[:, 1], np.float32(1))
    row = np.floor(p.y / deep)
    along = p.x / long + 0.5 * (row % 2) + 0.3 * (table_hash(row.astype(np.int64), 3, 91) - 0.5)
    one = np.floor(along)
    fu, fv = along - one - 0.5, p.y / deep - row - 0.5
    edge = np.maximum(np.abs(fu), np.abs(fv)) * 2
    sideways = np.abs(fu) >= np.abs(fv)
    facing = -np.where(sideways, np.sign(fu) * 0.6, np.sign(fv) * 0.8)
    bevel = np.clip((edge - 0.45) / 0.35, 0, 1)
    tone = table_hash(one.astype(np.int64), row.astype(np.int64), 92)
    warm = table_hash(one.astype(np.int64), row.astype(np.int64), 93) - np.float32(0.5)
    level = 0.83 + 0.25 * tone
    level = level + (0.955 - level) * (1 - rough)
    lit = level * (1 + bevel * facing * 0.26 * rough + (1 - edge) * 0.05 * rough)
    worn = noise(p.x, p.y, 5.5, 94) - 0.5
    out = _tint(p.colour, lit * (1 + 0.20 * worn))
    out[:, 0] *= 1 + 0.08 * warm
    out[:, 2] *= 1 - 0.08 * warm
    joint = np.clip((edge - 0.80) / 0.08, 0, 1)
    moss = np.clip(noise(p.x, p.y, 3.0, 95) * 2.2 - 1.05, 0, 1)
    between = _mixed(_tint(p.colour, np.full(len(p.s), 0.5)), (84, 92, 56), moss)
    out = _mixed(out, between, joint * rough)
    worn_out = p.measure[:, 0]
    if not worn_out.any():
        return out
    # Where `wide` asks for it, setts lost under trodden earth in patches, frayed stone by stone.
    earth = _earth(replace(p, colour=_like(p.colour, (158, 138, 106))))
    lost = noise(p.x * 0.8, p.y, 6.5, 96) + 0.30 * (tone - 0.5) - (1 - worn_out)
    return _mixed(out, earth, np.clip(lost / 0.10, 0, 1) * 0.92)


def _ashlar(p: _Spots) -> Floats:
    """Blocks of cut stone, `high` telling how much they differ from one another if it is given:
    less for the finest."""
    side, row, _, tone = _laid(p.s, p.t, 1.35, 0.55, 101)
    rough = np.where(p.measure[:, 1] > 0, p.measure[:, 1], np.float32(1))
    varied = 0.24 * (tone - 0.5) + 0.20 * _blotches(p, 2.6, 102) + 0.08 * _grain(p, 0.2, 103)
    out = _tint(p.colour, 0.98 + varied * rough)
    joint = np.maximum(_line(side, 0.015, 0.05), _line(row, 0.015, 0.05))
    return _tint(out, 1 - 0.36 * joint * rough)


def _rubble(p: _Spots) -> Floats:
    """Rough stones of every size bedded in lime, in courses that hardly run true: some pale, some
    dark, the joints between them in shade."""
    course = 0.30
    wavering = 0.12 * (noise(p.s * 1.1 + p.face * 3.1, p.t * 0.6, 0.9, 291) - 0.5)
    row = np.floor((p.t + wavering) / course)
    up = p.t + wavering - row * course
    long = 0.34 + 0.34 * table_hash(row.astype(np.int64), p.face, 292)
    along = p.s / long + 7 * table_hash(row.astype(np.int64), p.face, 293)
    along += 0.35 * noise(p.s * 2.0 + p.face, row * 3.7, 0.5, 294)
    one = np.floor(along)
    side = np.minimum(along - one, one + 1 - along) * long
    tone = table_hash(one.astype(np.int64) + 31 * p.face, row.astype(np.int64), 295)
    out = _tint(p.colour, 0.80 + 0.34 * tone + 0.16 * _blotches(p, 2.2, 296))
    out = _tint(out, 1 + 0.10 * np.where(up > course * 0.55, 1.0, -1.0))
    joint = np.maximum(_line(side, 0.012, 0.05), _line(np.minimum(up, course - up), 0.012, 0.05))
    return _tint(out, 1 - 0.40 * joint)


def _quay_wall(p: _Spots) -> Floats:
    """Blocks of a quay's wall down to the water: wet, dark and green with weed below, stained
    down from the top, its foot lost in the water."""
    out = _ashlar(p)
    up = p.t / np.maximum(p.size[:, 1], 0.1)
    ragged = 0.46 + 0.22 * (noise(p.s, p.t * 0.3, 0.9, 112) - 0.5)
    wet = np.clip((ragged - up) / 0.10, 0, 1)
    out = _mixed(out, (62, 70, 48), wet * 0.80)
    streak = np.clip(noise(p.s * 1.5, p.t * 0.1, 0.8, 113) - 0.55, 0, 1)
    out = _tint(out, 1 - 0.8 * streak)
    return _mixed(out, (34, 62, 70), np.clip((0.12 - up) / 0.12, 0, 1) * 0.75)


def _coping(p: _Spots) -> Floats:
    """The long stones along the edge of a quay, worn light and rounded."""
    side, _, _, tone = _laid(p.s, p.t, 1.9, 50.0, 121, 0.0)
    out = _tint(
        p.colour, 0.90 + 0.18 * tone + 0.16 * _blotches(p, 2.0, 122) + 0.08 * _grain(p, 0.2, 123)
    )
    out = _tint(out, 1 - 0.42 * _line(side, 0.015, 0.05))
    edge = np.minimum(p.t, p.size[:, 1] - p.t)
    return _tint(out, 1 - 0.24 * _line(edge, 0.03, 0.06))


def _concrete(p: _Spots) -> Floats:
    """Slabs of concrete, each poured its own shade, with sealed joints, oil and tyre marks."""
    long = np.where(p.measure[:, 0] > 0, p.measure[:, 0], np.float32(5.0))
    i, j = np.floor(p.s / long), np.floor(p.t / long)
    tone = table_hash(i.astype(np.int64) + 5 * p.face, j.astype(np.int64), 131)
    to_s = np.minimum(p.s - i * long, (i + 1) * long - p.s)
    to_t = np.minimum(p.t - j * long, (j + 1) * long - p.t)
    out = _tint(
        p.colour, 0.93 + 0.11 * tone + 0.16 * _blotches(p, 4.0, 132) + 0.06 * _grain(p, 0.22, 133)
    )
    out = _tint(out, 1 - 0.34 * np.maximum(_line(to_s, 0.02, 0.06), _line(to_t, 0.02, 0.06)))
    oil = np.clip(noise(p.x, p.y, 1.6, 134) - 0.74, 0, 1) * 3
    return _tint(out, 1 - 0.30 * np.clip(oil, 0, 1))


def _asphalt(p: _Spots) -> Floats:
    grit = table_hash(np.floor(p.x * 9).astype(np.int64), np.floor(p.y * 9).astype(np.int64), 141)
    out = _tint(p.colour, 0.93 + 0.12 * grit + 0.22 * _blotches(p, 4.5, 142))
    patch = np.clip(noise(p.x * 0.8, p.y, 3.4, 143) - 0.70, 0, 1) * 4
    return _tint(out, 1 - 0.16 * np.clip(patch, 0, 1))


def _earth(p: _Spots) -> Floats:
    """Trodden earth, grained, patched darker where it is damp, with chips of stone."""
    grit = table_hash(np.floor(p.x * 7).astype(np.int64), np.floor(p.y * 5).astype(np.int64), 151)
    out = _tint(
        p.colour, 0.90 + 0.16 * grit + 0.34 * _blotches(p, 3.2, 152) + 0.16 * _blotches(p, 0.7, 153)
    )
    damp = np.clip(noise(p.x, p.y, 2.2, 154) - 0.68, 0, 1) * 3
    out = _mixed(out, (104, 88, 66), np.clip(damp, 0, 1) * 0.6)
    return np.where((grit > 0.965)[:, None], out * np.float32(1.22), out)


def _steel(p: _Spots) -> Floats:
    """Painted steel, faded, with rust creeping from its edges and running down."""
    out = _tint(p.colour, 0.98 + 0.12 * _blotches(p, 1.8, 161) + 0.05 * _grain(p, 0.18, 162))
    edge = np.minimum(np.minimum(p.s, p.size[:, 0] - p.s), np.minimum(p.t, p.size[:, 1] - p.t))
    rust = np.clip(
        noise(p.s * 2 + p.face, p.t * 0.5, 0.8, 163) - 0.60 - 0.5 * np.clip(edge, 0, 0.4), 0, 1
    )
    return _mixed(out, (116, 66, 40), np.clip(rust * 4, 0, 1) * 0.55)


def _ribbed(p: _Spots) -> Floats:
    """Sheets of corrugated steel, their ribs standing up."""
    wide = np.where(p.measure[:, 0] > 0, p.measure[:, 0], np.float32(0.42))
    wave = np.sin(p.s / wide * 2 * np.pi)
    out = _steel(p)
    out = _tint(out, 1 + 0.11 * wave)
    sheet = np.floor(p.s / 2.6)
    tone = table_hash(sheet.astype(np.int64), np.floor(p.t / 3.2).astype(np.int64) + p.face, 171)
    out = _tint(out, 0.95 + 0.10 * tone)
    lap = np.minimum(p.t % 3.2, 3.2 - p.t % 3.2)
    return _tint(out, 1 - 0.20 * _line(lap, 0.015, 0.05))


def _container(p: _Spots) -> Floats:
    """A container's long side or roof: pressed ribs within a smooth frame, scratched and patched
    with rust, some with a pale plate of figures by the doors."""
    w, h = p.size[:, 0], p.size[:, 1]
    edge = np.minimum(np.minimum(p.s, w - p.s), np.minimum(p.t, h - p.t))
    long = w > 4.0
    wave = np.where(long, np.sin(p.s / 0.56 * 2 * np.pi), np.float32(0))
    frame = edge < 0.16
    out = _steel(p)
    out = _tint(out, np.where(frame, 0.86, 1 + 0.15 * wave))
    doors = ~long & (edge >= 0.16)
    bars = _line(np.abs(p.s - w / 2) - 0.42, 0.03, 0.05) + _line(p.s - w / 2, 0.02, 0.04)
    out = _tint(out, np.where(doors, 1 - 0.30 * np.clip(bars, 0, 1), 1.0))
    dent = np.clip(noise(p.s + p.face * 5, p.t, 1.5, 181) - 0.72, 0, 1)
    out = _mixed(out, (128, 78, 50), np.clip(dent * 3, 0, 1) * 0.45)
    lucky = table_hash(p.face, 7, 182) > 0.45
    plate = long & lucky & (np.abs(p.s - w + 1.5) < 0.95) & (np.abs(p.t - h * 0.72) < 0.22)
    figures = table_hash(np.floor(p.s * 6).astype(np.int64), p.face, 183) > 0.35
    return np.where((plate & figures)[:, None], out * 0.35 + 232 * np.float32(0.65), out)


def _hull(p: _Spots) -> Floats:
    """A ship's plates, in strakes with the ends of plates staggered, streaked with rust and
    salt."""
    side, row, _, tone = _laid(p.x * 0.7 + p.y * 0.7, p.z, 4.5, 1.1, 191)
    out = _tint(p.colour, 0.94 + 0.12 * tone + 0.12 * _blotches(p, 2.4, 192))
    out = _tint(out, 1 - 0.20 * np.maximum(_line(side, 0.01, 0.05), _line(row, 0.01, 0.05)))
    streak = np.clip(noise((p.x + p.y) * 1.3, p.z * 0.12, 0.7, 193) - 0.64, 0, 1) * 3
    return _mixed(out, (124, 74, 46), np.clip(streak, 0, 1) * 0.38)


def _copper(p: _Spots) -> Floats:
    """Sheets of copper gone green, with standing seams and brown left where rain runs."""
    wide = np.float32(0.6)
    along = p.s / wide
    one = np.floor(along)
    seam = np.minimum(along - one, one + 1 - along) * wide
    tone = table_hash(one.astype(np.int64), np.floor(p.t / 1.9).astype(np.int64), 201)
    out = _tint(p.colour, 0.90 + 0.16 * tone + 0.22 * _blotches(p, 2.6, 202))
    brown = np.clip(noise(p.s * 1.4 + p.face, p.t * 0.3, 1.0, 203) - 0.62, 0, 1) * 2.6
    out = _mixed(out, (112, 88, 64), np.clip(brown, 0, 1) * 0.6)
    lap = np.minimum(p.t % 1.9, 1.9 - p.t % 1.9)
    return _tint(out, 1 - 0.30 * np.maximum(_line(seam, 0.015, 0.05), 0.6 * _line(lap, 0.01, 0.05)))


def _canvas(p: _Spots) -> Floats:
    fold = noise(p.s * 0.7 + p.face, p.t * 2.2, 0.8, 211) - 0.5
    return _tint(p.colour, 0.98 + 0.30 * fold + 0.12 * _blotches(p, 1.5, 212))


def _window(p: _Spots) -> Floats:
    """Panes in a frame of the face's colour, `measure` of them across and up, each reflecting the
    sky a little its own way."""
    w, h = p.size[:, 0], p.size[:, 1]
    across = np.maximum(p.measure[:, 0], 1)
    up = np.maximum(p.measure[:, 1], 1)
    i, j = np.floor(p.s / w * across), np.floor(p.t / h * up)
    to_s = np.minimum(p.s - i * w / across, (i + 1) * w / across - p.s)
    to_t = np.minimum(p.t - j * h / up, (j + 1) * h / up - p.t)
    edge = np.minimum(np.minimum(p.s, w - p.s), np.minimum(p.t, h - p.t))
    frame = np.maximum(_line(edge, 0.07, 0.04), _line(np.minimum(to_s, to_t), 0.028, 0.035))
    glint = table_hash(i.astype(np.int64) + 3 * p.face, j.astype(np.int64), 221)
    glass = np.empty_like(p.colour)
    glass[:] = (52, 66, 84)
    glass = _tint(glass, 0.80 + 0.36 * glint + 0.34 * p.t / h)
    glass = _mixed(glass, (150, 176, 192), np.clip(glint - 0.78, 0, 1) * 2.4)
    return _mixed(glass, p.colour, frame)


def _water(p: _Spots) -> Floats:
    """Water in a dock, as the map's own is: long low ripples across the view catching the
    light over slow darker patches."""
    deep = noise(p.x * 0.7, p.y, 5.0, 231) - 0.5
    out = _tint(p.colour, 1 + 0.26 * deep)
    ripple = noise(p.x * 0.32, p.y * 1.9, 1.5, 232)
    out = _mixed(out, (116, 172, 192), np.clip(ripple - 0.69, 0, 1) * 3.2 * 0.55)
    return _tint(out, 1 - 0.5 * np.clip(0.30 - ripple, 0, 1))


def _leaves(p: _Spots) -> Floats:
    """Clumps of leaves, light where they stand out and dark between."""
    clump = noise(p.s + p.face * 0.37, p.t + p.face * 0.71, 0.55, 241)
    leaf = table_hash(
        np.floor(p.x * 6).astype(np.int64), np.floor((p.y - 2 * p.z) * 5).astype(np.int64), 242
    )
    return _tint(p.colour, 0.62 + 0.56 * clump + 0.30 * leaf)


def _hay(p: _Spots) -> Floats:
    """Loose hay or straw: short stalks, most of them hanging down and some lying across, each its
    own shade, paler where an armful stands out and darker in the hollows between."""
    along, down = p.x + 0.55 * p.y, p.z + 0.8 * p.y
    lean = 0.6 * (noise(along, down, 0.7, 245) - 0.5)
    one = np.floor((along + lean * down) * 19).astype(np.int64)
    part = np.floor(down * 3.2 + 4 * table_hash(one, one * 0, 246)).astype(np.int64)
    other = np.floor((down + 0.5 * along) * 15).astype(np.int64)
    piece = np.floor(along * 2.6 + 4 * table_hash(other, other * 0, 247)).astype(np.int64)
    stalk, across = table_hash(one, part, 248), table_hash(other, piece, 249)
    armful = noise(along, down * 1.4, 0.5, 250)
    return _tint(p.colour, 0.62 + 0.30 * stalk + 0.16 * across + 0.26 * armful)


def _coal(p: _Spots) -> Floats:
    lump = table_hash(
        np.floor(p.s * 4.5).astype(np.int64), np.floor(p.t * 4.5).astype(np.int64) + p.face, 251
    )
    fine = table_hash(np.floor(p.s * 10).astype(np.int64), np.floor(p.t * 10).astype(np.int64), 252)
    out = _tint(p.colour, 0.70 + 0.62 * lump)
    return np.where(((lump > 0.8) & (fine > 0.6))[:, None], out + np.float32(46), out)


def _clapboard(p: _Spots) -> Floats:
    """Weatherboards laid one over the next, each casting a line of shade on the one below, worn
    to bare grey wood in patches as `high` asks for."""
    wide = np.where(p.measure[:, 0] > 0, p.measure[:, 0], np.float32(0.26))
    up = p.t / wide
    row = np.floor(up)
    part = up - row
    shift = table_hash(row.astype(np.int64), p.face, 261) * 5
    along = (p.s + shift) / 5.0
    one = np.floor(along)
    tone = table_hash(one.astype(np.int64) + 17 * row.astype(np.int64), p.face, 262)
    butt = np.minimum(along - one, one + 1 - along) * 5.0
    out = _tint(p.colour, 0.95 + 0.09 * tone + 0.10 * _blotches(p, 2.4, 263))
    out = _tint(out, np.where(part > 0.70, 0.80, 1.0 + 0.05 * (1 - part)))
    out = _tint(out, 1 - 0.20 * _line(butt, 0.01, 0.04))
    worn = p.measure[:, 1]
    if worn.any():
        peel = noise(p.s * 0.9 + p.face, p.t * 2.4, 0.8, 264) + 0.35 * (tone - 0.5)
        bare = _tint(_like(p.colour, (150, 140, 124)), 0.86 + 0.28 * tone)
        out = _mixed(out, bare, np.clip((peel - (1 - worn)) / 0.12, 0, 1) * 0.8)
    low = np.clip(1 - p.t / 0.7, 0, 1)
    return _tint(out, 1 - 0.16 * low)


def _seamed(p: _Spots) -> Floats:
    """Sheets of painted metal running down a roof between standing seams `wide` apart."""
    wide = np.where(p.measure[:, 0] > 0, p.measure[:, 0], np.float32(0.62))
    along = p.s / wide
    one = np.floor(along)
    aside = (along - one) * wide
    tone = table_hash(one.astype(np.int64), p.face, 271)
    out = _tint(p.colour, 0.94 + 0.10 * tone + 0.18 * _blotches(p, 2.8, 272))
    streak = np.clip(noise(p.s * 1.8 + p.face, p.t * 0.14, 0.8, 273) - 0.58, 0, 1)
    out = _tint(out, 1 - 0.5 * streak)
    out = _tint(out, 1 + 0.16 * _line(aside - 0.05, 0.02, 0.04))
    return _tint(out, 1 - 0.34 * _line(aside - wide + 0.04, 0.02, 0.05))


def _glazed(p: _Spots) -> Floats:
    """A roof of glass: panes `wide` by `high` between bars of the face's colour, each giving
    back a little more or less of the sky, smoked along the ridge."""
    wide = np.where(p.measure[:, 0] > 0, p.measure[:, 0], np.float32(0.62))
    high = np.where(p.measure[:, 1] > 0, p.measure[:, 1], np.float32(1.7))
    i, j = np.floor(p.s / wide), np.floor(p.t / high)
    to_s = np.minimum(p.s - i * wide, (i + 1) * wide - p.s)
    to_t = np.minimum(p.t - j * high, (j + 1) * high - p.t)
    sky = table_hash(i.astype(np.int64) + 5 * p.face, j.astype(np.int64), 281)
    glass = _tint(
        _like(p.colour, (150, 178, 188)), 0.78 + 0.30 * sky + 0.24 * _blotches(p, 4.0, 282)
    )
    glass = _mixed(glass, (214, 230, 234), np.clip(sky - 0.80, 0, 1) * 2.6)
    soot = np.clip(p.t / np.maximum(p.size[:, 1], 0.1) - 0.55, 0, 1)
    glass = _mixed(glass, (104, 112, 112), soot * 0.55)
    bars = np.maximum(_line(to_s, 0.025, 0.045), _line(to_t, 0.015, 0.04))
    return _mixed(glass, p.colour, bars)


def _lattice(p: _Spots) -> Floats:
    """A window of small diamond panes `wide` across, leaded in the face's colour."""
    wide = np.where(p.measure[:, 0] > 0, p.measure[:, 0], np.float32(0.30))
    w, h = p.size[:, 0], p.size[:, 1]
    edge = np.minimum(np.minimum(p.s, w - p.s), np.minimum(p.t, h - p.t))
    a, b = (p.s + p.t * 0.62) / wide, (p.s - p.t * 0.62) / wide
    to_a, to_b = (np.abs(x - np.floor(x) - 0.5) for x in (a, b))
    bars = np.maximum(
        _line((0.5 - to_a) * wide, 0.02, 0.04), _line((0.5 - to_b) * wide, 0.02, 0.04)
    )
    glint = table_hash(np.floor(a).astype(np.int64), np.floor(b).astype(np.int64) + p.face, 291)
    glass = _tint(_like(p.colour, (54, 66, 80)), 0.82 + 0.40 * glint)
    return _mixed(glass, p.colour, np.maximum(_line(edge, 0.06, 0.04), 0.85 * bars))


# The letters painted on boards, five strokes wide and seven high, and the words they spell, by how
# many letters they take. Boards carry real words: strokes that only look like writing read as some
# other alphabet's.
GLYPHS = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#..##", "#...#", "#...#", ".####"),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
}
WORDS = ("DEPOT", "STATION", "RAILHUB")
# How much of a letter's room it takes itself, and how much wider than it was asked for a letter
# may be drawn to fill its board.
LETTER_SHARE, LETTERS_STRETCHED = 0.80, 1.7


def _letters(p: _Spots) -> Floats:
    """A painted board with a word on it (WORDS), its letters `wide` across or as much wider as the
    board has room for, dark on a pale board and pale on a dark one, within a border."""
    least = np.where(p.measure[:, 0] > 0, p.measure[:, 0], np.float32(0.34))
    w, h = p.size[:, 0], p.size[:, 1]
    out = _tint(p.colour, 0.98 + 0.08 * _blotches(p, 1.4, 301))
    pale = p.colour.mean(axis=1) > 130
    ink = np.where(pale[:, None], np.float32(38), np.float32(238)).astype(np.float32)
    ink = np.repeat(ink, 3, axis=1)
    edge = np.minimum(np.minimum(p.s, w - p.s), np.minimum(p.t, h - p.t))
    stroke = np.zeros(len(p.s), dtype=bool)
    for face in np.unique(p.face).tolist():
        at = np.flatnonzero(p.face == face)
        long, high, wide = float(w[at[0]]), float(h[at[0]]), float(least[at[0]])
        fitting = [word for word in WORDS if len(word) * wide <= long - 0.3] or [WORDS[0]]
        word = fitting[-1 - (face % 2 if len(fitting) == len(WORDS) else 0)]
        pitch = min((long - 0.3) / len(word), LETTERS_STRETCHED * wide)
        tall = min(0.70 * high, 1.25 * pitch)
        along = (p.s[at] - (long - pitch * (len(word) - 1 + LETTER_SHARE)) / 2) / pitch
        down = (high / 2 + tall / 2 - p.t[at]) / tall * 7
        one = np.floor(along)
        across = (along - one) / LETTER_SHARE * 5
        on = (one >= 0) & (one < len(word)) & (across < 5) & (down >= 0) & (down < 7)
        shapes = np.array([[[c == "#" for c in row] for row in GLYPHS[letter]] for letter in word])
        kept = np.flatnonzero(on)
        stroke[at[kept]] = shapes[
            one[kept].astype(np.int64), down[kept].astype(np.int64), across[kept].astype(np.int64)
        ]
    out = _mixed(out, ink, stroke * 0.92)
    return _mixed(out, ink, _line(edge - 0.07, 0.012, 0.03) * 0.5)


def _flowers(p: _Spots) -> Floats:
    """Low leaves thick with blossom of the face's colour."""
    i, j = np.floor(p.x * 5.5).astype(np.int64), np.floor((p.y - 1.7 * p.z) * 4.5).astype(np.int64)
    bloom, leaf = table_hash(i, j, 311), table_hash(i, j, 312)
    green = _tint(_like(p.colour, (84, 118, 56)), 0.66 + 0.62 * leaf)
    blossom = _tint(p.colour, 0.84 + 0.30 * leaf)
    return np.where((bloom > 0.50)[:, None], blossom, green)


def _gravel(p: _Spots) -> Floats:
    """Loose stones trodden into the ground, raked lighter and darker in patches."""
    i, j = np.floor(p.x * 8.0).astype(np.int64), np.floor(p.y * 6.0).astype(np.int64)
    stone = table_hash(i, j, 321)
    out = _tint(p.colour, 0.91 + 0.17 * stone + 0.24 * _blotches(p, 3.4, 322))
    out = _tint(out, 1 + 0.12 * _blotches(p, 0.6, 323))
    out = np.where((stone > 0.95)[:, None], out * np.float32(1.10), out)
    return np.where((stone < 0.05)[:, None], out * np.float32(0.80), out)


def _mirror(p: _Spots) -> Floats:
    """Silvered glass giving back the sky: the face's colour at its top paling towards its foot, a
    soft cloud across it and a slanting gleam; or, where `wide` and `high` are given, plates of
    that size with fine joints between them, each giving back its own patch of sky."""
    w, h = p.size[:, 0], np.maximum(p.size[:, 1], 0.1)
    plates = p.measure[:, 0] > 0
    up = np.where(plates, np.float32(0.62), p.t / h)
    pale = _like(p.colour, (238, 244, 248))
    sky = _mixed(pale, p.colour, 0.12 + 0.95 * up)
    cloud = noise(p.s * 0.55 + p.face * 1.3, p.t * 1.2 + p.face * 0.7, 1.15, 351)
    sky = _mixed(sky, (250, 252, 254), np.clip(cloud - 0.60, 0, 1) * np.where(plates, 1.0, 2.2))
    # The gleam runs from the lower left to the upper right, a broad streak with a thin one by it.
    slant = (p.s - 0.42 * (p.t - h / 2)) / np.maximum(w, 0.1)
    for at, half in ((0.40, 0.055), (0.57, 0.018)):
        gleam = np.where(plates, np.float32(0), _line(slant - np.float32(at), half, 0.035))
        sky = _mixed(sky, (255, 255, 255), gleam * np.float32(0.85))
    if not plates.any():
        return sky
    wide, high = (np.where(plates, np.maximum(p.measure[:, k], 0.1), 1e6) for k in (0, 1))
    i, j = np.floor(p.s / wide), np.floor(p.t / high)
    to_s = np.minimum(p.s - i * wide, (i + 1) * wide - p.s)
    to_t = np.minimum(p.t - j * high, (j + 1) * high - p.t)
    tone = table_hash(i.astype(np.int64) + 5 * p.face, j.astype(np.int64), 352)
    sky = np.where(plates[:, None], _tint(sky, 0.90 + 0.20 * tone), sky)
    joint = np.maximum(_line(to_s, 0.02, 0.05), _line(to_t, 0.02, 0.05))
    return np.where(plates[:, None], _tint(sky, 1 - 0.22 * joint), sky).astype(np.float32)


def _pool(p: _Spots) -> Floats:
    """Still water in a basin, giving back the sky with its clouds, or oil, which keeps more of its
    own colour as `wide` says (_own_share); what stands round it is given back over that
    (_given_back)."""
    cloud = noise(p.x * 0.30, p.y * 0.75, 1.6, 361) + 0.4 * noise(p.x * 0.8, p.y * 1.9, 1.1, 362)
    own = _own_share(p.measure[:, 0])
    sky = (1 - own) / np.float32(1 - OWN_COLOUR)
    out = _mixed(p.colour, (244, 248, 251), np.clip(cloud - 0.74, 0, 1) * 1.9 * sky)
    # Oil lies deep and dark under the rim of what holds it.
    half = np.maximum(p.size / 2, 0.1)
    rim = np.hypot(p.s / half[:, 0] - 1, p.t / half[:, 1] - 1)
    return _tint(
        out, np.where(p.measure[:, 0] > 0, 1 - 0.34 * np.clip((rim - 0.62) / 0.36, 0, 1), 1)
    )


def _own_share(wide: Floats) -> Floats:
    """How much of its own colour a still surface keeps where it gives back what stands round it:
    as much as it is told, or as water does."""
    return np.where(wide > 0, wide, np.float32(OWN_COLOUR))


def _plates(p: _Spots) -> Floats:
    """Iron plates riveted in rings round a tank, each a little its own shade, the laps between
    them catching the light over a line of shade, streaked by rain and oil from the top. `wide` is
    how far round the tank the face starts, so the rings run on from face to face, and `high` how
    high each ring is."""
    high = np.where(p.measure[:, 1] > 0, p.measure[:, 1], np.float32(1.5))
    round_ = p.s + p.measure[:, 0]
    side, row, up, tone = _laid(round_, p.t, 2.9, high, 371)
    out = _tint(p.colour, 0.90 + 0.18 * tone + 0.14 * _blotches(p, 2.8, 372))
    streak = np.clip(noise(round_ * 1.5, p.t * 0.10, 0.8, 373) - 0.60, 0, 1)
    out = _mixed(out, (84, 58, 42), streak * 0.9)
    out = _tint(out, 1 - 0.38 * np.maximum(_line(side, 0.02, 0.05), _line(row, 0.02, 0.05)))
    lap = (up * high > 0.07) & (up * high < 0.19)
    return _mixed(out, (214, 216, 216), np.where(lap, 0.15, 0.0))


def _painted_boards(p: _Spots) -> Floats:
    """Painted boards standing side by side, `wide` across, the paint a little sunned, each board
    its own shade, and flaked off down the grain to the bare wood as far as `high` asks."""
    wide = np.where(p.measure[:, 0] > 0, p.measure[:, 0], np.float32(0.28))
    along = p.s / wide + p.face * np.float32(0.37)
    one = np.floor(along)
    tone = table_hash(one.astype(np.int64), p.face, 401)
    gap = np.minimum(along - one, one + 1 - along) * wide
    grain = noise(p.s * 7 + p.face, p.t * 0.7, 1.0, 402) - 0.5
    out = _tint(p.colour, 0.93 + 0.15 * tone + 0.12 * grain + 0.12 * _blotches(p, 2.6, 403))
    flaked = noise(p.s * 4.5 + p.face * 1.3, p.t * 0.55, 1.0, 404) + 0.30 * (tone - 0.5)
    flaked += 0.35 * (noise(p.s * 1.1 + p.face, p.t * 0.6, 1.6, 405) - 0.5)
    bare = _tint(_like(p.colour, (198, 180, 154)), 0.90 + 0.25 * grain)
    worn = p.measure[:, 1]
    out = _mixed(out, bare, np.clip((flaked - (1 - worn)) / 0.14, 0, 1) * 0.72 * (worn > 0))
    return _tint(out, 1 - 0.34 * _line(gap, 0.012, 0.045))


def _pane(p: _Spots) -> Floats:
    """The sky a pane of clear glass gives back, paler towards its top."""
    up = p.t / np.maximum(p.size[:, 1], 0.1)
    return _mixed(_like(p.colour, (166, 190, 204)), (232, 240, 244), 0.25 + 0.6 * up)


def _sheen(p: _Spots) -> Floats:
    """How much of what is behind a pane of clear glass the sky it gives back covers: a little all
    over, and more along streaks of light that run slanting from pane to pane, each hung a little
    its own way; `wide` is how much at most."""
    most = np.where(p.measure[:, 0] > 0, p.measure[:, 0], np.float32(0.4))
    hung = table_hash(p.face, p.face // 7, 431)
    across = 0.80 * p.x + 0.60 * p.z + 0.9 * hung
    streak = noise(across, 0.10 * (p.z - p.x), 1.5, 432)
    bright = np.clip((streak - 0.60) / 0.14, 0, 1) * (0.45 + 0.55 * hung)
    return most * (0.10 + 0.12 * hung + 0.78 * bright)


_LOOKS: dict[Stuff, Callable[[_Spots], Floats]] = {
    Stuff.PLAIN: _plain,
    Stuff.BRICK: _brick,
    Stuff.TILES: _tiles,
    Stuff.SLATES: _slates,
    Stuff.SHINGLES: _shingles,
    Stuff.BOARDS: _boards,
    Stuff.PLANKS: _planks,
    Stuff.TIMBER: _timber,
    Stuff.PLASTER: _plaster,
    Stuff.SETTS: _setts,
    Stuff.ASHLAR: _ashlar,
    Stuff.QUAY: _quay_wall,
    Stuff.COPING: _coping,
    Stuff.CONCRETE: _concrete,
    Stuff.ASPHALT: _asphalt,
    Stuff.EARTH: _earth,
    Stuff.STEEL: _steel,
    Stuff.RIBBED: _ribbed,
    Stuff.CONTAINER: _container,
    Stuff.HULL: _hull,
    Stuff.COPPER: _copper,
    Stuff.CANVAS: _canvas,
    Stuff.WINDOW: _window,
    Stuff.WATER: _water,
    Stuff.LEAVES: _leaves,
    Stuff.COAL: _coal,
    Stuff.CLAPBOARD: _clapboard,
    Stuff.SEAMED: _seamed,
    Stuff.GLAZED: _glazed,
    Stuff.LATTICE: _lattice,
    Stuff.LETTERS: _letters,
    Stuff.FLOWERS: _flowers,
    Stuff.GRAVEL: _gravel,
    Stuff.YARD: _gravel,
    Stuff.RUBBLE: _rubble,
    Stuff.MIRROR: _mirror,
    Stuff.POOL: _pool,
    Stuff.PLATES: _plates,
    Stuff.PAINTED: _painted_boards,
    Stuff.HAY: _hay,
    Stuff.PANE: _pane,
}


# Lighting the picture.


def _corners_of(faces: _Faces, which: Ints) -> npt.NDArray[np.float64]:
    """The corners of some of the faces."""
    wanted = np.zeros(len(faces.counts), dtype=bool)
    wanted[which] = True
    return faces.points[np.repeat(wanted, faces.counts)]


def _sun_sight(faces: _Faces, which: Ints, k: float) -> _Sight:
    """The scene as the sun sees it, `k` pixels to a metre."""
    across = np.cross(np.array([0.0, 0.0, 1.0]), SUN)
    across = across / np.linalg.norm(across)
    down = np.cross(SUN, across)
    axes = np.stack([across, down, SUN])
    points = _corners_of(faces, which)
    x, y = _dot(points, across) * k, _dot(points, down) * k
    left, top = math.floor(x.min()) - 3, math.floor(y.min()) - 3
    return _Sight(
        axes,
        k,
        left,
        top,
        math.ceil(x.max()) + 3 - left,
        math.ceil(y.max()) + 3 - top,
    )


def _sunlit(
    near: Floats, sight: _Sight, x: Floats, y: Floats, z: Floats, bias: float | None = None
) -> Floats:
    """How much of the sun each spot sees, from 0 to 1: softly where a shadow ends. It is looked at
    `bias` metres off its face, by default SUN_BIAS or as much less as the sun's picture is finer
    than SUN_PIXELS."""
    if bias is None:
        bias = SUN_BIAS * SUN_PIXELS / sight.k
    across, down, towards = sight.axes.astype(np.float32)
    u = (x * across[0] + y * across[1] + z * across[2]) * np.float32(sight.k) - sight.left
    v = (x * down[0] + y * down[1] + z * down[2]) * np.float32(sight.k) - sight.top
    depth = x * towards[0] + y * towards[1] + z * towards[2] + np.float32(bias)
    soft = SUN_SOFT * sight.k
    flat = near.ravel()
    seen = np.zeros(len(x), dtype=np.float32)
    taps = ((0.0, 0.0), (soft, 0.0), (-soft, 0.0), (0.0, soft), (0.0, -soft))
    for du, dv in taps:
        # Past its edges the sun's picture is empty, so a spot there reads nothing before it.
        i = np.clip(np.floor(u + np.float32(du)), 0, sight.width - 1).astype(np.int32)
        j = np.clip(np.floor(v + np.float32(dv)), 0, sight.height - 1).astype(np.int32)
        seen += flat.take(j * sight.width + i) <= depth
    return seen / np.float32(len(taps))


def _averaged(values: Floats, reach: int) -> Floats:
    """Each pixel the average of those within `reach` of it, twice over, so it falls off softly."""
    out = values.astype(np.float64)
    for _ in range(2):
        for axis in (0, 1):
            padded = np.concatenate(
                [
                    np.repeat(np.take(out, [0], axis=axis), reach + 1, axis=axis),
                    out,
                    np.repeat(np.take(out, [-1], axis=axis), reach, axis=axis),
                ],
                axis=axis,
            )
            total = np.cumsum(padded, axis=axis)
            high = np.take(total, np.arange(2 * reach + 1, total.shape[axis]), axis=axis)
            low = np.take(total, np.arange(0, total.shape[axis] - 2 * reach - 1), axis=axis)
            out = (high - low) / (2 * reach + 1)
    return out.astype(np.float32)


def _open_to_sky(near: Floats, k: float) -> Floats:
    """How much of the sky each spot sees, from its neighbours in the picture: less where what
    stands round it comes nearer the viewer."""
    light = np.ones_like(near)
    for reach, dark in HOLLOWS:
        ahead = _averaged(near, max(1, round(reach * k))) - near
        light -= dark * np.clip(ahead / np.float32(reach * 0.55), 0, 1)
    return light


@dataclass
class Lighting:
    """What a scene's picture is drawn with: the faces and what the sun sees of them, how high
    the water lies beyond the edge of the land, if the scene has any (Scene.water), which faces
    lie past the line it is parted along (Scene.parted), by their middles, how much light its
    ground throws back up (Scene.bounce), and the strip of it the map lays something over
    (Scene.covered), as which way across it runs and from where to where."""

    faces: _Faces
    sun: _Sight
    sunny: Floats
    water: tuple[float, float, float, float] | None
    past: Bools
    bounce: float = 0.0
    covered: tuple[float, float, float, float] | None = None
    over_ground: tuple[_Sight, Floats] | None = None

    def level(self, x: Floats, y: Floats) -> Floats:
        """How high the map's own ground lies at points of the plane: the land at nought and the
        water beyond its edge lower."""
        if self.water is None:
            return np.zeros(len(x), dtype=np.float32)
        nx, ny, far, deep = self.water
        return np.where(
            x * np.float32(nx) + y * np.float32(ny) > far, np.float32(deep), np.float32(0)
        )


def lit(scene: Scene, heading: float, mirrored: bool = False) -> Lighting:
    """The scene turned `heading` degrees on the map and its shadows worked out."""
    faces = _turned(scene, heading, mirrored)
    nx, ny = math.cos(math.radians(heading)), math.sin(math.radians(heading))
    water = None if scene.water is None else (nx, ny, *scene.water)
    out = faces.points[:, 0] * nx + faces.points[:, 1] * ny
    line = math.inf if scene.parted is None else scene.parted
    past = np.add.reduceat(out, faces.starts) / faces.counts > line
    flip = -1.0 if mirrored else 1.0
    covered = None if scene.covered is None else (-ny * flip, nx * flip, *scene.covered)
    casting = np.flatnonzero((faces.flags & (SHADELESS | LYING)) == 0)
    if not len(casting):
        # Nothing stands here to cast a shadow: the sun sees every spot.
        sight = _Sight(np.eye(3), SUN_PIXELS, 0, 0, 1, 1)
        dark = np.full((1, 1), -np.inf, dtype=np.float32)
        return Lighting(faces, sight, dark, water, past, scene.bounce, covered)
    sight = _sun_sight(faces, casting, scene.sun_pixels)
    near, _ = _seen(faces, casting, sight, both_sides=True, least=1.2)
    return Lighting(faces, sight, near, water, past, scene.bounce, covered)


class Part(Enum):
    """What of a scene a picture shows: what lies on its ground, with the shadows everything casts
    on it and past it on the map's own ground and water; what stands on it, short of the line it
    is parted along (Scene.parted) or past it; or the whole scene at once."""

    GROUND = auto()
    SHORT = auto()
    PAST = auto()
    WHOLE = auto()


def drawn(lighting: Lighting, part: Part, stand: tuple[int, int] = (0, 0)) -> Sprite:
    """The picture of a part of the scene, anchored `stand` art pixels across and down the map
    from the scene's middle."""
    lying, whole = part is Part.GROUND, part is Part.WHOLE
    pixels = fineness()
    times = SUPERSAMPLED if pixels >= 8 else 2 * SUPERSAMPLED
    k = pixels * PIXEL_CELL_WIDTH / CELL_METRES * times
    faces = lighting.faces
    on_ground, clear = (faces.flags & LYING) != 0, (faces.flags & CLEAR) != 0
    shown = np.flatnonzero(on_ground if lying else ~clear)
    ax, ay = round(stand[0] * pixels) * times, round(stand[1] * pixels) * times
    shadows = lying or whole or lighting.covered is not None
    sight = _picture(faces, shown, k, times, shadows, (ax, ay))
    near, found = _visible(faces, shown, sight)
    found[np.append((faces.flags & UNSEEN) != 0, False)[found]] = -1
    rows, cols = np.nonzero(found >= 0)
    face = found[rows, cols].astype(np.int64)
    x, y, z = _spots_at(sight, rows, cols, near[rows, cols])
    colour, alpha = _painted(faces, face, x, y, z)
    sunlit = _sunlit(lighting.sunny, lighting.sun, x, y, z)
    still = np.flatnonzero(faces.stuff[face] == Stuff.POOL)
    shining = np.flatnonzero(
        (faces.stuff[face] == Stuff.MIRROR) | (faces.stuff[face] == Stuff.POOL)
    )
    sunlit[shining] = 1.0
    if lying:
        sky = _sky_over_ground(lighting, x, y)
        behind = near
    else:
        behind = _with_ground(near, sight, lighting)
        sky = _open_to_sky(behind, k)[rows, cols]
    normal = faces.normal[face].astype(np.float32)
    leafy = np.flatnonzero(faces.stuff[face] == Stuff.LEAVES)
    if len(leafy):
        normal[leafy] = _ruffled(normal[leafy], x[leafy], y[leafy], z[leafy])
    light = _light(normal, sunlit, sky, lighting.bounce)
    light[shining] = np.maximum(light[shining], MIRRORED)
    lamplit = np.flatnonzero((faces.flags[face] & LAMPLIT) != 0)
    light[lamplit] = np.maximum(light[lamplit], LAMPLIGHT)
    colour *= light
    for level in np.unique(faces.origin[face[still], 2]).tolist():
        at = still[faces.origin[face[still], 2] == level]
        shows, given = _given_back(lighting, sight, rows[at], cols[at], level)
        own = _own_share(faces.measure[face[at[shows]], 0])
        colour[at[shows]] = _mixed(given, colour[at[shows]], own)
    picture = np.zeros((sight.height, sight.width, 4), dtype=np.float32)
    picture[rows, cols, :3] = colour
    picture[rows, cols, 3] = alpha
    if not lying:
        _line_edges(picture, faces, found, behind, times)
    if lying or whole:
        _cast_past(picture, lighting, sight)
    else:
        picture[~_parted(found, ~on_ground, lighting.past, part, times)] = 0.0
        if part is Part.SHORT and lighting.covered is not None:
            _cast_past(picture, lighting, sight, lighting.covered)
    if whole and clear.any():
        _glaze(picture, faces, np.flatnonzero(clear), near, sight)
    return _shrunk(picture, times, (ax - sight.left, ay - sight.top))


def _glaze(picture: Floats, faces: _Faces, panes: Ints, near: Floats, sight: _Sight) -> None:
    """Lays the sky each of the clear `panes` gives back over what shows through it, where nothing
    stands `near` before it."""
    ahead, found = _seen(faces, panes, sight, both_sides=False)
    rows, cols = np.nonzero(ahead > near)
    face = found[rows, cols].astype(np.int64)
    colour, share = _painted(faces, face, *_spots_at(sight, rows, cols, ahead[rows, cols]))
    behind = picture[rows, cols]
    kept = behind[:, 3] * (1 - share)
    total = share + kept
    mixed = colour * share[:, None] + behind[:, :3] * kept[:, None]
    picture[rows, cols, :3] = mixed / np.maximum(total, 1e-6)[:, None]
    picture[rows, cols, 3] = total


def _given_back(
    lighting: Lighting, sight: _Sight, rows: Ints, cols: Ints, level: float
) -> tuple[Ints, Floats]:
    """What still water `level` high gives back at pixels showing it: which of them show anything
    of the scene, seen standing on its head in the water, and its colour there, in the light it
    has where it stands."""
    faces = lighting.faces
    upside_down = np.array([1.0, 1.0, -1.0])
    turned = replace(
        faces,
        points=faces.points * upside_down + np.array([0.0, 0.0, 2 * level]),
        normal=faces.normal * upside_down,
    )
    tall = np.maximum.reduceat(faces.points[:, 2], faces.starts) > level + STANDS_OUT
    top, left = int(rows.min()), int(cols.min())
    rows, cols = rows - top, cols - left
    window = replace(
        sight,
        left=sight.left + left,
        top=sight.top + top,
        width=int(cols.max()) + 1,
        height=int(rows.max()) + 1,
    )
    standing = np.flatnonzero(tall & ((faces.flags & LYING) == 0))
    near, found = _visible(turned, standing, window)
    shows = np.flatnonzero(found[rows, cols] >= 0)
    rows, cols = rows[shows], cols[shows]
    face = found[rows, cols].astype(np.int64)
    x, y, z = _spots_at(window, rows, cols, near[rows, cols])
    z = np.float32(2 * level) - z
    colour, _ = _painted(faces, face, x, y, z)
    sunlit = _sunlit(lighting.sunny, lighting.sun, x, y, z)
    shining = np.flatnonzero(faces.stuff[face] == Stuff.MIRROR)
    sunlit[shining] = 1.0
    normal = faces.normal[face].astype(np.float32)
    light = _light(normal, sunlit, np.ones_like(sunlit), lighting.bounce)
    light[shining] = np.maximum(light[shining], MIRRORED)
    return shows, colour * light


def _ruffled(normal: Floats, x: Floats, y: Floats, z: Floats) -> Floats:
    """Which way leaves face, each clump its own way about the one its face does, so a crown made
    of flat faces looks round and full of leaves."""
    along, down = x + 0.6 * z, y - 0.8 * z
    ways = [
        noise(along, down, 0.55, seed) + 0.5 * noise(along, down, 0.22, seed + 5)
        for seed in (341, 342, 343)
    ]
    out = normal + np.float32(1.15) * (np.stack(ways, axis=1).astype(np.float32) - np.float32(0.75))
    return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-6)


def _parted(found: Ints, standing: Bools, past: Bools, part: Part, times: int) -> Bools:
    """Which pixels, each showing the face `found` there, go to the picture of what is `standing`
    short of the line the scene is parted along or `past` it. What is short of it takes the
    other's pixels too wherever the two meet within one pixel as drawn, so nothing behind them
    shows between the two."""
    beyond, short = (np.append(standing & side, False)[found] for side in (past, ~past))
    if part is Part.PAST:
        return beyond
    height, width = found.shape
    meeting = short.reshape(height // times, times, width // times, times).any(axis=(1, 3))
    return short | (beyond & meeting.repeat(times, axis=0).repeat(times, axis=1))


def _light(normal: Floats, sunlit: Floats, sky: Floats, bounce: float = 0.0) -> Floats:
    """How bright faces turned each way are, by how much of the sun and the sky each spot sees and
    how much light the ground throws back, in red, green and blue."""
    towards = _VIEW[2].astype(np.float32)
    faced = np.sign(normal[:, 1] * towards[1] + normal[:, 2] * towards[2])
    normal = normal * np.where(faced == 0, 1, faced)[:, None]
    sun, fill = SUN.astype(np.float32), FILL.astype(np.float32)
    facing = np.clip(normal[:, 0] * sun[0] + normal[:, 1] * sun[1] + normal[:, 2] * sun[2], 0, 1)
    filled = np.clip(normal[:, 0] * fill[0] + normal[:, 1] * fill[1] + normal[:, 2] * fill[2], 0, 1)
    shade = (AMBIENT + AMBIENT_UP * normal[:, 2] + AMBIENT_FILL * filled) * sky
    direct = SUNLIGHT * facing * sunlit * (0.55 + 0.45 * sky)
    if bounce:
        direct = direct + np.float32(bounce) * np.clip(1 - np.abs(normal[:, 2]) * 1.6, 0, 1)
    return shade[:, None] * SHADE_TINT + direct[:, None] * SUN_TINT


def _spots_at(
    sight: _Sight, rows: Ints, cols: Ints, depth: Floats
) -> tuple[Floats, Floats, Floats]:
    """The points of the scene seen at pixels, `depth` towards the viewer."""
    x = ((cols + sight.left + 0.5) / sight.k).astype(np.float32)
    b = ((rows + sight.top + 0.5) / sight.k).astype(np.float32)
    down, towards = _VIEW[1].astype(np.float32), _VIEW[2].astype(np.float32)
    return x, b * down[1] + depth * towards[1], b * down[2] + depth * towards[2]


def _picture(
    faces: _Faces, shown: Ints, k: float, times: int, shadows: bool, stand: tuple[int, int]
) -> _Sight:
    """How big the picture is: round everything shown and the pixel it is to `stand` on, and the
    shadows on the ground if they are part of it, its corner on a whole pixel of the drawing."""
    points = _corners_of(faces, shown)
    xs, ys = [_dot(points, _VIEW[0])], [_dot(points, _VIEW[1])]
    if shadows:
        casting = np.flatnonzero((faces.flags & (SHADELESS | LYING)) == 0)
        if len(casting):
            high = _corners_of(faces, casting)
            up = np.maximum(high[:, 2], 0) + 1.0
            xs.append(high[:, 0] - SUN[0] / SUN[2] * up)
            ys.append((high[:, 1] - SUN[1] / SUN[2] * up) * TILT)
            foot = high[high[:, 2] < SKY_LOW]
            round_ = 2 * HOLLOWS[-1][0] + 0.5
            for way in (-round_, round_) if len(foot) else ():
                xs.append(foot[:, 0] + way)
                ys.append((foot[:, 1] + way) * TILT)
    x, y = np.concatenate(xs), np.concatenate(ys)
    (ax, ay), room = stand, 2 * times
    left = math.floor(min(float(x.min()) * k, ax) / times) * times - room
    top = math.floor(min(float(y.min()) * k, ay) / times) * times - room
    right = math.ceil(max(float(x.max()) * k, ax) / times) * times + room
    bottom = math.ceil(max(float(y.max()) * k, ay) / times) * times + room
    return _Sight(_VIEW, k, left, top, right - left, bottom - top)


def _painted(faces: _Faces, face: Ints, x: Floats, y: Floats, z: Floats) -> tuple[Floats, Floats]:
    """The colour of the stuff at each spot, before any light, and how solid it is: all of it but
    water told to run out into the map's own over its last `wide` metres along and over the first
    `high` metres across, from the side its first corner is on, and the ground of a yard, which
    frays into the map's own round its edges."""
    colour = faces.colour[face]
    alpha = np.ones(len(face), dtype=np.float32)
    stuff = faces.stuff[face]
    for kind in np.unique(stuff).tolist():
        at = np.flatnonzero(stuff == kind)
        which = face[at]
        origin, along, up = (
            part[which].astype(np.float32) for part in (faces.origin, faces.along, faces.up)
        )
        dx, dy, dz = x[at] - origin[:, 0], y[at] - origin[:, 1], z[at] - origin[:, 2]
        spots = _Spots(
            dx * along[:, 0] + dy * along[:, 1] + dz * along[:, 2],
            dx * up[:, 0] + dy * up[:, 1] + dz * up[:, 2],
            x[at],
            y[at],
            z[at],
            faces.size[which],
            faces.measure[which],
            which,
            colour[at],
        )
        colour[at] = _LOOKS[Stuff(kind)](spots)
        if kind == Stuff.WATER:
            (out, aside), long = spots.measure.T, spots.size[:, 0]
            ahead = (long - spots.s) / np.maximum(out, 1e-3)
            beside = spots.t / np.maximum(aside, 1e-3)
            # Its edge wavers with the ripples, so it shows nowhere as a line.
            waver = noise(spots.x * 0.4, spots.y * 1.5, 2.4, 301) - np.float32(0.5)
            ahead += 0.7 * waver * np.clip(ahead, 0, 1)
            beside += 0.7 * waver * np.clip(beside, 0, 1)
            alpha[at] = np.where(out > 0, np.clip(ahead, 0, 1), 1)
            alpha[at] *= np.where(aside > 0, np.clip(beside, 0, 1), 1)
        elif kind == Stuff.YARD:
            alpha[at] = _frayed(spots)
        elif kind == Stuff.PANE:
            alpha[at] = _sheen(spots)
    return colour, alpha


def _frayed(p: _Spots) -> Floats:
    """How solid the ground of a yard is: worn bare in the middle of its face and broken into
    patches by the grass over its outer `wide` metres, stone by stone."""
    w, h = p.size.T
    edge = np.maximum(p.measure[:, 0], np.float32(0.5))
    # How far each spot lies within the face, its corners rounded off.
    a = np.clip(1 - np.minimum(p.s, w - p.s) / edge, 0, 1)
    b = np.clip(1 - np.minimum(p.t, h - p.t) / edge, 0, 1)
    inside = 1 - np.sqrt(a * a + b * b)
    tufts = 0.6 * noise(p.x, p.y, 1.5, 331) + 0.4 * noise(p.x, p.y, 0.45, 332)
    grit = table_hash(np.floor(p.x * 6.5).astype(np.int64), np.floor(p.y * 5).astype(np.int64), 333)
    return np.clip(
        (inside - 0.15 - 0.75 * (tufts - 0.18) + 0.16 * (grit - 0.5)) / 0.18, 0, 1
    ).astype(np.float32)


def _flat_depth(sight: _Sight, level: Floats | float) -> Floats:
    """How near the viewer flat ground `level` high is at each pixel."""
    b = (np.arange(sight.height, dtype=np.float32) + sight.top + 0.5) / np.float32(sight.k)
    down, towards = _VIEW[1], _VIEW[2]
    # Where z is `level`: b * down[2] + depth * towards[2] = level.
    return (np.asarray(level, dtype=np.float32) - (b * np.float32(down[2]))[:, None]) / np.float32(
        towards[2]
    )


def _levels(sight: _Sight, lighting: Lighting) -> Floats | float:
    """How high the map's own ground is at each pixel."""
    if lighting.water is None:
        return 0.0
    x = (np.arange(sight.width, dtype=np.float32) + sight.left + 0.5) / np.float32(sight.k)
    b = (np.arange(sight.height, dtype=np.float32) + sight.top + 0.5) / np.float32(sight.k)
    nx, ny, far, deep = lighting.water
    # The water is seen where its own plane lies past the edge; the land in front hides the rest.
    y = (b + np.float32(deep * _RISE)) / np.float32(TILT)
    return np.where(
        (x * np.float32(nx))[None, :] + (y * np.float32(ny))[:, None] > far,
        np.float32(deep),
        np.float32(0),
    )


def _with_ground(near: Floats, sight: _Sight, lighting: Lighting) -> Floats:
    """How near the viewer each pixel is, the map's own ground where there is nothing."""
    flat = np.broadcast_to(_flat_depth(sight, _levels(sight, lighting)), near.shape)
    return np.where(np.isfinite(near), near, flat)


# How many pixels a metre takes where how much of the sky the ground sees is worked out, and how
# low a thing has to reach to take any of it: a crane's boom high over the ground takes none.
SKY_PIXELS = 5.0
SKY_LOW = 4.0


def _ground_sky(lighting: Lighting) -> tuple[_Sight, Floats]:
    """How much of the sky the ground sees at each spot of it, seen from straight above: less the
    nearer it lies to the foot of something and the higher that stands. Worked out once for a
    scene, coarsely, as it changes slowly."""
    if lighting.over_ground is None:
        faces = lighting.faces
        low = np.minimum.reduceat(faces.points[:, 2], faces.starts)
        standing = np.flatnonzero(((faces.flags & LYING) == 0) & (low < SKY_LOW))
        points = _corners_of(faces, standing) if len(standing) else np.zeros((1, 3))
        x, y = points[:, 0] * SKY_PIXELS, points[:, 1] * SKY_PIXELS
        room = math.ceil(2 * HOLLOWS[-1][0] * SKY_PIXELS) + 2
        left, top = math.floor(x.min()) - room, math.floor(y.min()) - room
        sight = _Sight(
            np.eye(3),
            SKY_PIXELS,
            left,
            top,
            math.ceil(x.max()) + room - left,
            math.ceil(y.max()) + room - top,
        )
        if len(standing):
            high, _ = _seen(faces, standing, sight, both_sides=True, least=1.0)
        else:
            high = np.full((sight.height, sight.width), -np.inf, dtype=np.float32)
        over = np.where(np.isfinite(high), np.maximum(high, 0), 0).astype(np.float32)
        light = np.ones_like(over)
        for reach, dark in HOLLOWS:
            round_ = _averaged(np.minimum(over, 2 * reach), max(1, round(reach * SKY_PIXELS)))
            light -= np.float32(dark) * np.clip(round_ / np.float32(reach), 0, 1)
        lighting.over_ground = (sight, light)
    return lighting.over_ground


def _sky_over_ground(lighting: Lighting, x: Floats, y: Floats) -> Floats:
    """_ground_sky at points of the ground, smoothly between its pixels."""
    sight, light = _ground_sky(lighting)
    a = x * np.float32(sight.k) - np.float32(sight.left + 0.5)
    b = y * np.float32(sight.k) - np.float32(sight.top + 0.5)
    a, b = np.clip(a, 0, sight.width - 2), np.clip(b, 0, sight.height - 2)
    i, j = np.floor(a).astype(np.int64), np.floor(b).astype(np.int64)
    s, t = a - i, b - j
    flat, corner = light.ravel(), j * sight.width + i
    top = flat.take(corner) * (1 - s) + flat.take(corner + 1) * s
    corner += sight.width
    bottom = flat.take(corner) * (1 - s) + flat.take(corner + 1) * s
    return top * (1 - t) + bottom * t


def _line_edges(picture: Floats, faces: _Faces, found: Ints, near: Floats, times: int) -> None:
    """Draws a thin dark line inside the edges of things standing before what is further off, and
    a softer one where two faces of a thing meet at an angle."""
    thin = np.append((faces.flags & THIN) != 0, False)
    lying = np.append((faces.flags & LYING) != 0, True)
    thing = np.append(faces.thing, -1)
    normal = np.concatenate([faces.normal, np.zeros((1, 3))]).astype(np.float32)
    reach = max(1, times // 2)
    width = found.shape[1]
    of, depth = found.ravel(), near.ravel()
    line = np.zeros(of.shape, dtype=np.float32)
    for down, across in ((0, reach), (reach, 0)):
        here = found[: found.shape[0] - down, : width - across]
        there = found[down:, across:]
        rows, cols = np.nonzero(here != there)
        one = rows * width + cols
        two = one + down * width + across
        for p, q in ((one, two), (two, one)):
            mine, other = of[p], of[q]
            solid = (mine >= 0) & ~thin[mine] & ~lying[mine] & ~thin[other]
            p, q, mine, other = p[solid], q[solid], mine[solid], other[solid]
            back = depth[p] - depth[q]
            edge = back > STEP_BACK
            turn = np.abs(_dot(normal[mine], normal[other].T))
            crease = ~edge & (turn < 0.86) & (back > -STEP_BACK)
            crease &= (thing[mine] == thing[other]) | (back > 0)
            drawn_at = p[crease]
            line[drawn_at] = np.maximum(line[drawn_at], 1 - CREASED)
            line[p[edge]] = 1 - OUTLINED
    at = np.flatnonzero(line)
    share = line[at]
    colours = picture.reshape(-1, 4)
    toned = colours[at, :3] * (1 - share)[:, None]
    strong = share > (1 - CREASED) + 1e-3
    toned[strong] += np.array(OUTLINE, dtype=np.float32) * np.float32(1 - OUTLINED)
    colours[at, :3] = toned


def _cast_past(
    picture: Floats,
    lighting: Lighting,
    sight: _Sight,
    strip: tuple[float, float, float, float] | None = None,
) -> None:
    """Darkens the map's own ground and water where the scene's shadows fall past its own, and
    softly round the feet of what stands there: all of it, or only a `strip` of it, as which way
    across it runs and from where to where (Lighting.covered)."""
    rows, cols = np.nonzero(picture[..., 3] < 1)
    if not len(rows):
        return
    level = np.broadcast_to(_levels(sight, lighting), picture.shape[:2])[rows, cols]
    x = ((cols + sight.left + 0.5) / sight.k).astype(np.float32)
    b = ((rows + sight.top + 0.5) / sight.k).astype(np.float32)
    y = (b + level.astype(np.float32) * np.float32(_RISE)) / np.float32(TILT)
    if strip is not None:
        nx, ny, low, high = strip
        across = x * np.float32(nx) + y * np.float32(ny)
        kept = (across > low) & (across < high)
        rows, cols, level, x, y = (part[kept] for part in (rows, cols, level, x, y))
        if not len(rows):
            return
    z = level.astype(np.float32)
    sunlit = _sunlit(lighting.sunny, lighting.sun, x, y, z, 0.05)
    hidden = 1 - _sky_over_ground(lighting, x, y)
    dark = np.clip(np.float32(CAST) * (1 - sunlit) + hidden * np.float32(1.15), 0, 0.62)
    own = picture[rows, cols, 3]
    total = own + dark * (1 - own)
    picture[rows, cols, :3] *= (own / np.maximum(total, 1e-6))[:, None]
    picture[rows, cols, 3] = total


def _shrunk(picture: Floats, times: int, anchor: tuple[int, int]) -> Sprite:
    """The picture averaged to the size it is drawn at and cut to what it shows, its anchor on
    it."""
    height, width = picture.shape[0] // times, picture.shape[1] // times
    weighted = picture.copy()
    weighted[..., :3] *= picture[..., 3:]
    small = weighted.reshape(height, times, width, times, 4).mean(axis=(1, 3))
    alpha = small[..., 3]
    small[..., :3] /= np.maximum(alpha, 1e-6)[..., None]
    out = np.zeros((height, width, 4), dtype=np.uint8)
    out[..., :3] = np.clip(np.rint(small[..., :3]), 0, 255)
    out[..., 3] = np.rint(alpha * 255)
    ax, ay = anchor[0] // times, anchor[1] // times
    shown = out[..., 3] > 3
    out[~shown] = 0
    shown_rows, shown_cols = np.flatnonzero(shown.any(axis=1)), np.flatnonzero(shown.any(axis=0))
    if not len(shown_rows):
        return Sprite(Image.fromarray(out[:1, :1]), (0, 0))
    r0, r1 = min(int(shown_rows[0]), ay), max(int(shown_rows[-1]) + 1, ay + 1)
    c0, c1 = min(int(shown_cols[0]), ax), max(int(shown_cols[-1]) + 1, ax + 1)
    cut = out[r0:r1, c0:c1]
    return Sprite(Image.fromarray(np.ascontiguousarray(cut)), (ax - c0, ay - r0))


# How many colours a lit scene's picture is kept in, and how few of them at least go to its
# shadows and soft edges, which show what is under them. From how opaque a spot counts as solid.
COLOURS, VEIL_LEAST = 255, 72
SOLID = 250


def few_colours(sprite: Sprite) -> Sprite:
    """The sprite in no more colours than a PNG's palette holds. A lit scene's picture is grained
    all over, so in its own colours it would be several times as much to download; in the nearest
    of so many it looks the same."""
    pixels = np.asarray(sprite.image)
    out = np.zeros_like(pixels)
    solid = pixels[..., 3] >= SOLID
    veil = (pixels[..., 3] > 0) & ~solid
    share = float(veil.sum()) / max(1, int(veil.sum() + solid.sum()))
    veils = max(VEIL_LEAST, min(COLOURS - VEIL_LEAST, round(COLOURS * share)))
    if solid.any():
        colours = Image.fromarray(np.ascontiguousarray(pixels[solid][None, :, :3]))
        few = colours.quantize(
            COLOURS - veils, Image.Quantize.MEDIANCUT, kmeans=2, dither=Image.Dither.NONE
        )
        out[solid, :3] = np.asarray(few.convert("RGB"))[0]
        out[solid, 3] = 255
    if veil.any():
        out[veil] = _few_veils(pixels[veil], veils, *np.nonzero(veil))
    return Sprite(Image.fromarray(out), sprite.anchor)


# How unlike two see-through colours may look and still be strewn among each other where one passes
# into the other.
STREWN = 40.0


def _few_veils(
    pixels: npt.NDArray[np.uint8], most: int, rows: Ints, cols: Ints
) -> npt.NDArray[np.uint8]:
    """See-through pixels, at `rows` down and `cols` across, in no more than `most` colours, parted
    again and again where they look the most unlike one another over what is under them. A pixel
    between two of those takes either, by how near it is to each, so a shadow's edge, smoke and
    steam fade without steps."""
    colours, which, many = np.unique(pixels, axis=0, return_inverse=True, return_counts=True)
    which = which.ravel()
    alpha = colours[:, 3:].astype(np.int64)
    looks = np.concatenate([colours[:, :3] * alpha // 255, alpha], axis=1)

    def parted(box: Ints) -> tuple[float, int, float]:
        """How unlike one another the colours of a box look at most, along which of red, green,
        blue and cover, and where along it their middle lies."""
        weights, values = many[box][:, None], looks[box]
        count, total = int(weights.sum()), (weights * values).sum(axis=0)
        unlike = (weights * values * values).sum(axis=0) - total * total / count
        axis = int(unlike.argmax())
        return float(unlike[axis]), axis, float(total[axis] / count)

    boxes = [np.arange(len(colours))]
    parts = [parted(boxes[0])]
    while len(boxes) < most:
        widest = max(range(len(boxes)), key=lambda k: parts[k][0])
        unlike, axis, middle = parts[widest]
        if unlike <= 0:
            break
        box = boxes[widest]
        low = looks[box, axis] <= middle
        boxes[widest], parts[widest] = box[low], parted(box[low])
        boxes.append(box[~low])
        parts.append(parted(box[~low]))
    means = np.array(
        [(many[box][:, None] * looks[box]).sum(axis=0) / many[box].sum() for box in boxes]
    )
    few = np.empty((len(boxes), 4), dtype=np.uint8)
    few[:, :3] = np.clip(np.rint(means[:, :3] * 255 / np.maximum(means[:, 3:], 1)), 0, 255)
    few[:, 3] = np.maximum(1, np.rint(means[:, 3]))
    if len(boxes) == 1:
        return few[np.zeros(len(pixels), dtype=np.int64)]
    far = np.stack([((looks - mean) ** 2).sum(axis=1) for mean in means], axis=1)
    near = np.argsort(far, axis=1, kind="stable")[:, :2]
    one, two = means[near[:, 0]], means[near[:, 1]]
    apart = ((two - one) ** 2).sum(axis=1)
    share = ((looks - one) * (two - one)).sum(axis=1) / np.maximum(apart, 1e-9)
    share = np.where(apart < STREWN**2, np.clip(share, 0, 1), 0)
    second = table_hash(cols, rows, 411) < share[which]
    return few[np.where(second, near[which, 1], near[which, 0])]
