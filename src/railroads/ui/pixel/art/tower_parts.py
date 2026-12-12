"""What the slender towers (railroads.ui.pixel.art.slim_towers, deco_towers) are put together from:
walls facing any way, rows of windows set into them, arched or square, piers and fins standing out
from them, ledges, flat roofs behind a coping and the green on their terraces. Everything is in
metres and lit as a whole (railroads.ui.pixel.art.lit_scene)."""

import math
import random
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from itertools import pairwise

import numpy as np

from railroads.ui.pixel.art.lit_scene import Flat, Paint, Part, Scene, Stuff, Vec, drawn, lit
from railroads.ui.pixel.art.mirror_works import heading, kept_in
from railroads.ui.pixel.art.painter import RGB, Sprite

# What is behind a window, asked for anew for every one.
type Glass = Callable[[], Paint]

# How far from the middle of its half of a hex a tower's shadow may reach, across and along.
SHADOW_ROOM: Flat = (13.0, 17.0)

# Windows with the light on behind them, and how much brighter than anything lit by day alone they
# are: a room with the light on does not darken in the shade.
WARM: tuple[RGB, ...] = ((255, 206, 118), (255, 182, 92), (255, 224, 152))
GLOWING = 1.35
GOLD: RGB = (226, 180, 84)
LEAF = Paint((74, 112, 52), Stuff.LEAVES)
TUB = Paint((134, 124, 112))
SOIL = Paint((86, 66, 48))


@dataclass(frozen=True)
class Side:
    """An upright wall of a tower. `at` is where its left end stands on the ground, as whoever
    faces it sees it, and `along` which way it runs from there: (1, 0) for the front, facing out
    along v, (0, -1) for the side on its right, facing out along u, and anything between for a
    corner cut off. `s` runs along it, `z` up and `out` before it."""

    scene: Scene
    at: Flat
    along: Flat = (1.0, 0.0)

    @property
    def facing(self) -> Vec:
        return (-self.along[1], self.along[0], 0.0)

    @property
    def from_right(self) -> bool:
        """Whether the viewer stands to the right of the wall, so of what stands out from it or
        is cut into it the right ends show."""
        turn = math.radians(heading())
        return math.sin(turn) * self.along[0] + math.cos(turn) * self.along[1] > 0

    def point(self, s: float, z: float, out: float = 0.0) -> Vec:
        (u, v), (a, b) = self.at, self.along
        return (u + s * a - out * b, v + s * b + out * a, z)

    def moved(self, out: float) -> Side:
        """The same wall `out` further out."""
        u, v, _ = self.point(0.0, 0.0, out)
        return replace(self, at=(u, v))

    def shape(self, outline: Sequence[Flat], paint: Paint, out: float = 0.0) -> None:
        """A flat convex piece of wall through (s, z) points, `out` before the wall."""
        self.scene.face([self.point(s, z, out) for s, z in outline], paint, self.facing)

    def patch(self, s: Flat, z: Flat, paint: Paint, out: float = 0.0) -> None:
        (s0, s1), (z0, z1) = s, z
        self.shape([(s0, z0), (s1, z0), (s1, z1), (s0, z1)], paint, out)

    def shelf(self, s: Flat, z: float, out: Flat, paint: Paint) -> None:
        """A flat top `z` up, from `out[0]` to `out[1]` before the wall."""
        (s0, s1), (o0, o1) = s, out
        corners = [self.point(s0, z, o0), self.point(s1, z, o0)]
        corners += [self.point(s1, z, o1), self.point(s0, z, o1)]
        self.scene.face(corners, paint, (0, 0, 1))

    def cheek(self, s: float, z: Flat, out: Flat, paint: Paint) -> None:
        """A strip of wall standing square to this one at `s`, from `out[0]` to `out[1]` before
        it, seen from the viewer's side."""
        (z0, z1), (o0, o1) = z, out
        corners = [self.point(s, z0, o0), self.point(s, z0, o1)]
        corners += [self.point(s, z1, o1), self.point(s, z1, o0)]
        way = 1.0 if self.from_right else -1.0
        self.scene.face(corners, paint, (way * self.along[0], way * self.along[1], 0.0))

    def slab(self, s: Flat, z: Flat, paint: Paint, out: Flat) -> None:
        """A block standing out from the wall, from `out[0]` to `out[1]` before it."""
        self.patch(s, z, paint, out[1])
        self.cheek(s[1] if self.from_right else s[0], z, out, paint)
        self.shelf(s, z[1], out, paint)

    def strut(self, a: Flat, b: Flat, wide: float, paint: Paint, out: Flat) -> None:
        """A flat bar laid on the wall from (s, z) `a` to `b`, leaning any way, from `out[0]` to
        `out[1]` before it."""
        ds, dz = b[0] - a[0], b[1] - a[1]
        half = wide / 2 / math.hypot(ds, dz)
        across, up = -dz * half, ds * half
        one = (a[0] - across, a[1] - up), (b[0] - across, b[1] - up)
        other = (a[0] + across, a[1] + up), (b[0] + across, b[1] + up)
        self.shape([*one, *reversed(other)], paint, out[1])
        # Of its two long edges the one turned up shows.
        (s0, z0), (s1, z1) = other if up > 0 else one
        corners = [self.point(s0, z0, out[0]), self.point(s1, z1, out[0])]
        corners += [self.point(s1, z1, out[1]), self.point(s0, z0, out[1])]
        self.scene.face(corners, paint)


def sides_of(scene: Scene, u: Flat, v: Flat) -> tuple[tuple[Side, float], tuple[Side, float]]:
    """The front and the right side of a block over `u` by `v`, each with how long it is."""
    front, flank = Side(scene, (u[0], v[1])), Side(scene, (u[1], v[1]), (0.0, -1.0))
    return (front, u[1] - u[0]), (flank, v[1] - v[0])


def narrowed(span: Flat, by: float) -> Flat:
    """A span with `by` taken off both its ends."""
    return (span[0] + by, span[1] - by)


def spans(long: float, count: int) -> list[Flat]:
    """Where each of the `count` equal parts of a wall `long` metres long begins and ends."""
    wide = long / count
    return [(k * wide, (k + 1) * wide) for k in range(count)]


def marks(long: float, count: int) -> list[float]:
    """Where the `count` equal parts of a wall `long` metres long meet, and its two ends."""
    wide = long / count
    return [k * wide for k in range(count + 1)]


def cut_corners(u: Flat, v: Flat, cut: float) -> list[Flat]:
    """The outline of a block over `u` by `v` with each of its corners cut off `cut` metres."""
    (u0, u1), (v0, v1), c = u, v, cut
    return [
        (u0 + c, v1),
        (u1 - c, v1),
        (u1, v1 - c),
        (u1, v0 + c),
        (u1 - c, v0),
        (u0 + c, v0),
        (u0, v0 + c),
        (u0, v1 - c),
    ]


def cut_sides(scene: Scene, u: Flat, v: Flat, cut: float) -> list[tuple[Side, float]]:
    """The walls a block with its corners cut off shows the viewer, each with how long it is: the
    cut corner on its left, its front, the cut corner on its right and its right side."""
    (u0, u1), (v0, v1), c, d = u, v, cut, math.sqrt(0.5)
    return [
        (Side(scene, (u0, v1 - c), (d, d)), c / d),
        (Side(scene, (u0 + c, v1)), u1 - u0 - 2 * c),
        (Side(scene, (u1 - c, v1), (d, -d)), c / d),
        (Side(scene, (u1, v1 - c), (0.0, -1.0)), v1 - v0 - 2 * c),
    ]


def arch(middle: float, half: float, spring: float, rise: float, steps: int = 8) -> list[Flat]:
    """The points (s, z) of an arch from its right foot over its crown to its left one, `half`
    either side of `middle` and rising `rise` from `spring`."""
    turns = [math.pi * k / steps for k in range(steps + 1)]
    return [(middle + half * math.cos(t), spring + rise * math.sin(t)) for t in turns]


def opening(
    side: Side, s: Flat, z: Flat, rise: float, wall: Paint, glass: Paint, deep: float = 0.22
) -> None:
    """An opening cut into a wall over `s` from its sill at `z[0]` to its crown at `z[1]`, its
    head an arch rising `rise` or square, its glass `deep` metres back. What of the wall stands
    round it has to be drawn already."""
    (s0, s1), (z0, z1) = s, z
    side.patch(s, (z0 - 0.02, z1 + 0.02), glass, -deep)
    side.shelf(s, z0, (-deep, 0.0), wall)
    side.cheek(s0 if side.from_right else s1, z, (-deep, 0.0), wall)
    if rise <= 0:
        return
    points = arch((s0 + s1) / 2, (s1 - s0) / 2, z1 - rise, rise)
    crown = len(points) // 2
    for corner, part in (((s1, z1), points[: crown + 1]), ((s0, z1), points[crown:])):
        for one, two in pairwise(part):
            side.shape([corner, two, one], wall)


@dataclass(frozen=True)
class Grid:
    """How windows stand in a wall: how high each storey is, how wide the wall stands between
    them, where in its storey the sill and the crown of each lies, how much of half its width its
    head rises in an arch, and how deep its glass lies."""

    storey: float
    jamb: float = 0.26
    sill: float = 0.14
    crown: float = 0.84
    rise: float = 0.5
    deep: float = 0.22


def windows(
    side: Side,
    s: Flat,
    z: float,
    rows: int,
    bays: int,
    grid: Grid,
    wall: Paint,
    glass: Glass,
    joint: Paint | None = None,
    spandrel: Paint | None = None,
) -> float:
    """Rows of windows over `s` from `z` up; returns how high they reach. `joint` draws a fine
    line between one bay and the next, and `spandrel` is what fills the wall between the storeys
    if not more of the wall."""
    s0, s1 = s
    half, top = grid.jamb / 2, z + rows * grid.storey
    between = spandrel or wall
    for k, mark in enumerate(marks(s1 - s0, bays)):
        at = s0 + mark
        side.patch((max(s0, at - half), min(s1, at + half)), (z, top), wall)
        if joint is not None and 0 < k < bays:
            side.patch((at - 0.035, at + 0.035), (z, top), joint, 0.01)
    for row in range(rows):
        low = z + row * grid.storey
        sill, crown = low + grid.sill * grid.storey, low + grid.crown * grid.storey
        for a, b in spans(s1 - s0, bays):
            bay = s0 + a + half, s0 + b - half
            rise = grid.rise * (bay[1] - bay[0]) / 2
            side.patch(bay, (low, sill), between)
            opening(side, bay, (sill, crown), rise, wall, glass(), grid.deep)
            side.patch(bay, (crown, low + grid.storey), between)
    return top


def glow(colour: RGB, k: float = GLOWING) -> Paint:
    """What gives light of its own, in the shade as bright as in the sun."""
    r, g, b = colour
    return Paint((round(r * k), round(g * k), round(b * k)))


def panes(rng: random.Random, frame: RGB, warm: float) -> Glass:
    """What is behind each window of a tower: glass in a frame giving back the sky, or, a `warm`
    part of the time, a room with the light on."""

    def pane() -> Paint:
        if rng.random() < warm:
            return glow(rng.choice(WARM), rng.uniform(1.0, GLOWING))
        return Paint(frame, Stuff.WINDOW, 2, 1)

    return pane


def greenery(scene: Scene, u: Flat, v: Flat, z: float, rng: random.Random) -> None:
    """Shrubs in a long tub on a terrace, over `u` by `v`."""
    scene.box(u, v, (z, z + 0.35), TUB, SOIL)
    wide, deep, low = u[1] - u[0], v[1] - v[0], z + 0.3
    for a, b in spans(1.0, round(max(wide, deep) / 0.8)):
        t = (a + b) / 2
        along, back = (t, 0.5) if wide >= deep else (0.5, t)
        r = rng.uniform(0.34, 0.5)
        profile = [(low, r * 0.6), (low + r * 0.7, r), (low + r * 1.5, r * 0.7), (low + r * 2, 0.0)]
        leaves = LEAF.toned(rng.uniform(0.85, 1.2))
        scene.lathe(profile, leaves, None, (u[0] + along * wide, v[0] + back * deep), 7)


def tower(build: Callable[[Scene], None]) -> Sprite:
    """The picture of a tower built by `build`, its shadow kept on its own half of its hex, cut to
    what shows."""
    scene = Scene()
    build(scene)
    sprite = kept_in(drawn(lit(scene, heading()), Part.WHOLE), SHADOW_ROOM)
    shown = np.asarray(sprite.image)[..., 3] > 0
    rows, cols = (np.flatnonzero(shown.any(axis=axis)) for axis in (1, 0))
    left, top = int(cols[0]), int(rows[0])
    cut = sprite.image.crop((left, top, int(cols[-1]) + 1, int(rows[-1]) + 1))
    return Sprite(cut, (sprite.anchor[0] - left, sprite.anchor[1] - top))
