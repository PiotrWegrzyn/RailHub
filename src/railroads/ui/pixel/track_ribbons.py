"""The track as the graphics card draws it: a model of it in metres (SHAPE), laid out as a few long
strips along each track, its ribbons (Ribbons), from which the shader works out every sleeper, rail
and stone itself (railroads.ui.pixel.track_glsl)."""

import itertools
import math
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

from railroads.ui.iso_camera import PIXEL_CELL_WIDTH, TILT
from railroads.ui.pixel.art.lit_scene import CELL_METRES
from railroads.ui.pixel.projection import RGB

type Floats = npt.NDArray[np.float64]

# How many cells a metre of track takes: as many as one of the houses, the stations and the trains.
METRE = 1 / CELL_METRES
# How many sleepers lie under a cell of straight track, and so how many metres apart they lie: as
# close as on real lines, and a whole number of pixels apart at every zoom, two or four drawn as one,
# on track running across the picture. Pieces of other lengths hold as many as come nearest that, SLEEPERS_BY at a time, so
# that drawn two or four as one from afar they still fill a piece.
SLEEPERS_A_CELL = 128
APART = 1 / (SLEEPERS_A_CELL * METRE)
SLEEPERS_BY = 4


@dataclass(frozen=True)
class Shape:
    """What track is like, in metres: how far apart the middles of its rails lie; how long, wide
    and high over the ballast its sleepers are; how wide a rail's foot and its head are and how
    high it stands on the sleepers; how high the ballast is heaped, how far from the middle of the
    track its flat top and its foot reach, and how far out stones lie strewn and the ground is
    trodden beside it."""

    gauge: float
    sleeper_long: float
    sleeper_wide: float
    sleeper_high: float
    rail_foot: float
    rail_head: float
    rail_high: float
    bank_high: float
    bank_top: float
    bank_foot: float
    apron: float


SHAPE = Shape(
    gauge=1.7,
    sleeper_long=2.86,
    sleeper_wide=0.27,
    sleeper_high=0.07,
    rail_foot=0.15,
    rail_head=0.078,
    rail_high=0.17,
    bank_high=0.45,
    bank_top=1.82,
    bank_foot=2.66,
    apron=3.6,
)


@dataclass(frozen=True)
class Colours:
    """What the track is painted: its ballast, what that is toned by where oil drips between the
    rails, the earth trodden beside it, its sleepers, the rusty sides of its rails and their
    bright tops."""

    ballast: RGB
    crib: tuple[float, float, float]
    dirt: RGB
    sleeper: RGB
    rust: RGB
    shine: RGB


COLOURS = Colours(
    ballast=(98, 90, 77),
    crib=(0.80, 0.75, 0.69),
    dirt=(136, 120, 90),
    sleeper=(66, 50, 38),
    rust=(98, 62, 44),
    shine=(226, 228, 230),
)
# How dark the shadows of rails and sleepers are, as a thing's in the light of the stations.
SHADED = 0.37
# How many pixels shown sleepers lie apart at the least, and how wide the top of a rail shows and
# how bright it stays at the least, however far off.
LEAST_RUNGS = 2.9
# How much wider sleepers drawn two as one are than the two, and four as one than four, as a share
# of them: what takes the place of many is made a little darker from afar, as a ladder.
THICKER = 0.3
LEAST_HEAD = 0.95
FAINTEST_HEAD = 0.42

# What the ribbons are made of, after the materials of everything else
# (railroads.ui.pixel.track_art.MATERIALS): the flat top of the ballast, its sides with the ground
# strewn with stones at their foot, the sleepers with their shadows, the shadows of the rails and
# the rails.
BED, BANK, SLEEPERS, RAIL_SHADE, RAILS = range(10, 15)
# And where a town's road crosses the track (railroads.ui.pixel.crossings): the road rising to the
# rails over the sides of the ballast and between two tracks, and what lies between the rails.
ROADWAY, PAVED = 15, 16
# How many floats each vertex holds, as railroads.ui.pixel.track_art.TRIANGLE_FLOATS.
VERTEX = 9

# How far from the middle of the track the strips of its sleepers and of its rails reach, in
# metres: past all they draw there, how far a rail leans up the picture too.
SLEEPERS_REACH = 1.82
RAILS_REACH = 1.5


def mitres(path: Floats) -> Floats:
    """For each point of a path on the ground, a row of x and y each, where a line a unit to its
    left passes from it, joined at each bend where the moved stretches meet
    (railroads.ui.pixel.track_art._moved)."""
    run = np.diff(path, axis=0)
    length = np.hypot(run[:, 0], run[:, 1])
    length[length == 0] = 1.0
    normal = np.stack([-run[:, 1], run[:, 0]], axis=-1) / length[:, None]
    before = np.concatenate([normal[:1], normal])
    after = np.concatenate([normal, normal[-1:]])
    both = before + after
    dot = (both * before).sum(axis=1)
    dot = np.where(dot == 0, 1.0, np.maximum(0.5, dot))
    return both / dot[:, None]


@dataclass(frozen=True, eq=False)
class Lane:
    """One track of a piece of track on the picture: the points of its middle flat on it, a row
    each, how far each is lifted to the top of the ballast and to the ground under it, how many
    sleepers lie before it, and how far a point a metre to its left lies from it on the picture;
    and a number of its own from 0 to 1."""

    points: Floats
    raised: Floats
    ground: Floats
    sleepers: Floats
    out: Floats
    seed: float

    def at(self, metres: float | Floats, lifted: Floats) -> Floats:
        """The line `metres` to the left of the middle, lifted."""
        moved = self.points + self.out * np.asarray(metres)[..., None]
        moved[:, 1] -= lifted
        return moved


def lane(
    points: Floats, raised: Floats, ground: Floats, metre: float, sleepers: Floats, seed: float
) -> Lane:
    """A track along these points of the picture, `metre` pixels to a metre."""
    out = mitres(points / (1.0, TILT)) * (metre, metre * TILT)
    return Lane(points, raised, ground, sleepers, out, seed)


def strip(
    one: Floats,
    other: Floats,
    across: tuple[float | Floats, float | Floats],
    along: Floats | tuple[Floats, Floats],
    material: int,
    seed: float,
) -> Floats:
    """The vertices of the triangles between two lines of as many points, `across` metres from
    the middle of the track each, `along` sleepers along it at each point, or at each point of
    each line."""
    count = len(one) - 1
    rows = np.empty((2, len(one), VERTEX))
    ways = along if isinstance(along, tuple) else (along, along)
    for row, line, side, at in ((0, one, across[0], ways[0]), (1, other, across[1], ways[1])):
        rows[row, :, :2] = line
        rows[row, :, 2] = at
        rows[row, :, 3] = side
    rows[..., 4] = 0.0
    rows[..., 5] = 1.0
    rows[..., 6] = 0.0
    rows[..., 7] = seed
    rows[..., 8] = material
    a, b = rows[0], rows[1]
    quads = np.stack([a[:-1], a[1:], b[1:], a[:-1], b[1:], b[:-1]], axis=1)
    return quads.reshape(count * 6, VERTEX)


def fan(corners: Floats, material: int) -> Floats:
    """The vertices of the triangles filling a convex piece of a strip, its corners a row each, x, y,
    how many sleepers along the track and how many metres to its left they lie."""
    rows = np.zeros((len(corners), VERTEX))
    rows[:, :4] = corners
    rows[:, 5] = 1.0
    rows[:, 7] = 0.5
    rows[:, 8] = material
    places = [(0, k, k + 1) for k in range(1, len(corners) - 1)]
    return rows[np.array(places).reshape(-1)]


def outline(made: Floats) -> Floats:
    """The outline of a strip (strip): along its first line, then back along its other."""
    quads = made.reshape(-1, 6, VERTEX)[..., :2]
    one = np.concatenate([quads[:, 0], quads[-1:, 1]])
    other = np.concatenate([quads[:, 5], quads[-1:, 2]])
    return np.concatenate([one, other[::-1]])


def cells_to_pixels(s: float, widened: float = 1.0) -> float:
    """How many pixels a metre of track takes, `s` pixels to an art pixel."""
    return METRE * PIXEL_CELL_WIDTH * s * widened


def banks(lanes: list[Lane]) -> list[Floats]:
    """The sides of the ballast of these tracks, down from its top to the ground, with the ground
    strewn and trodden beside them."""
    shape = SHAPE
    found = []
    for each in lanes:
        for side in (-1.0, 1.0):
            top = each.at(side * shape.bank_top, each.raised)
            foot = each.at(side * shape.bank_foot, each.ground)
            edge = each.at(side * shape.apron, each.ground)
            out = (side * shape.bank_top, side * shape.bank_foot)
            found.append(strip(top, foot, out, each.sleepers, BANK, each.seed))
            out = (side * shape.bank_foot, side * shape.apron)
            found.append(strip(foot, edge, out, each.sleepers, BANK, each.seed))
    return found


def beds(lanes: list[Lane]) -> list[Floats]:
    """The flat tops of the ballast of these tracks."""
    reach = SHAPE.bank_top
    return [_level(each, reach, BED) for each in lanes]


def between(one: Lane, other: Lane) -> Floats:
    """The ballast filling the gap between two tracks side by side."""
    reach = SHAPE.bank_top
    a, b = one.at(reach - 0.1, one.raised), other.at(0.1 - reach, other.raised)
    gap = np.hypot(*((b - a) / (1.0, TILT)).T) / np.hypot(*(one.out / (1.0, TILT)).T)
    return strip(a, b, (reach, reach + gap), one.sleepers, BED, one.seed)


def _level(each: Lane, reach: float, material: int) -> Floats:
    a, b = each.at(reach, each.raised), each.at(-reach, each.raised)
    return strip(a, b, (reach, -reach), each.sleepers, material, each.seed)


def sleepers(lanes: list[Lane], plans: list[Sleepered]) -> list[Floats]:
    """The sleepers of these tracks, where each lies (Sleepered): as many strips as stretches
    of them, the sleepers' ends lying further along or back where they lie askew."""
    found = []
    for each, plan in zip(lanes, plans, strict=True):
        for start, stop in plan.kept:
            start, stop = max(start, float(plan.along[0])), min(stop, float(plan.along[-1]))
            if stop - start < 0.5:
                continue
            points, raised, left, right = cut(
                [each.points, each.raised, plan.left, plan.right], plan.along, start, stop
            )
            out = cut([each.out], plan.along, start, stop)[0]
            a = points + out * SLEEPERS_REACH
            b = points - out * SLEEPERS_REACH
            a[:, 1] -= raised
            b[:, 1] -= raised
            reach = (SLEEPERS_REACH, -SLEEPERS_REACH)
            found.append(strip(a, b, reach, (left, right), SLEEPERS, each.seed))
    return found


def rail_shades(lanes: list[Lane]) -> list[Floats]:
    return [_level(each, RAILS_REACH, RAIL_SHADE) for each in lanes]


def rails(lanes: list[Lane]) -> list[Floats]:
    return [_level(each, RAILS_REACH, RAILS) for each in lanes]


def sleeper_count(metres: float) -> int:
    """How many sleepers lie under a track this long."""
    return max(SLEEPERS_BY, SLEEPERS_BY * round(metres / APART / SLEEPERS_BY))


# How far from the middle of a track what lies between and beside its rails reaches where a road
# crosses it, in metres, and how far on from there the road rises to it.
PAVED_REACH = 1.62
RAMP = 2.9
# What lies there is made of: old sleepers laid along the rails, slabs of concrete, or rubber; and
# how much that counts in the number its vertices carry beside how far back along the track it
# reaches.
PLANKS, SLABS, RUBBER = range(3)
MADE_OF = 100.0


def crossing(
    lanes: list[Lane],
    plans: list[Sleepered],
    forward: bool,
    back: tuple[float, float],
    made: int,
) -> tuple[list[Floats], list[Floats]]:
    """Where a road crosses these tracks side by side from so many metres `back` from their last
    point, if `forward`, or their first, to so many: the road rising to the outer ones and lying
    between them, and what lies between and beside the rails of each, level with their tops. Their
    vertices carry how far along the track each lies from that end and, in one number, of what it is
    `made` (MADE_OF) and how far back it reaches."""
    laid = [_stretch(lane, plan, forward, back) for lane, plan in zip(lanes, plans, strict=True)]
    roads, paved = [], []
    for each, from_end, tops in laid:
        one, other = each.at(PAVED_REACH, tops), each.at(-PAVED_REACH, tops)
        level = strip(one, other, (PAVED_REACH, -PAVED_REACH), each.sleepers, PAVED, each.seed)
        paved.append(_marked(level, from_end, made * MADE_OF + back[1]))
    foot = PAVED_REACH + RAMP
    for (each, from_end, tops), side in ((laid[0], -1.0), (laid[-1], 1.0)):
        one, other = each.at(side * PAVED_REACH, tops), each.at(side * foot, each.ground)
        across = (side * PAVED_REACH, side * foot)
        ramp = strip(one, other, across, each.sleepers, ROADWAY, each.seed)
        roads.append(_marked(ramp, from_end, back[1]))
    for (a, from_end, tops), (b, others_end, others) in itertools.pairwise(laid):
        one, other = a.at(PAVED_REACH - 0.02, tops), b.at(0.02 - PAVED_REACH, others)
        ways = np.union1d(from_end, others_end)
        along = np.interp(ways, from_end, a.sleepers)
        level = strip(
            *(_points_at(ways, from_end, one), _points_at(ways, others_end, other)),
            *((0.0, 0.0), along, ROADWAY, a.seed),
        )
        roads.append(_marked(level, ways, back[1]))
    return roads, paved


def _points_at(ways: Floats, along: Floats, line: Floats) -> Floats:
    """The points of a line, a row each, lying `along` it, found anew at other `ways` along it, so
    that two lines bending at other places can be joined into one strip."""
    return np.stack([np.interp(ways, along, line[:, n]) for n in range(line.shape[1])], axis=-1)


def made_of(between: Floats) -> int:
    """What lies between the rails is made of where a road crosses them (crossing)."""
    return int(between[0, 6] // MADE_OF)


def _stretch(
    lane: Lane, plan: Sleepered, forward: bool, back: tuple[float, float]
) -> tuple[Lane, Floats, Floats]:
    """The stretch of a track from so many metres `back` from its last point, or its first unless
    `forward`, to so many; how far along it from that end each of its points lies, in metres; and
    how far each is lifted to the tops of the rails."""
    along = plan.along
    end = float(along[-1] if forward else along[0])
    near, far = (metres / APART for metres in back)
    start, stop = (end - far, end - near) if forward else (end + near, end + far)
    values = [lane.points, lane.raised, lane.ground, along, lane.out]
    points, raised, ground, at, out = cut(values, along, start, stop)
    metre = float(np.hypot(*(out[0] / (1.0, TILT))))
    tops = raised + (SHAPE.sleeper_high + SHAPE.rail_high) * metre * math.sqrt(1 - TILT**2)
    return Lane(points, raised, ground, at, out, lane.seed), (at - end) * APART, tops


def _marked(made: Floats, from_end: Floats, told: float) -> Floats:
    """A strip whose vertices carry how far along the track from its end each lies, and `told`."""
    a, b = from_end[:-1], from_end[1:]
    made[:, 5] = np.stack([a, b, b, a, b, a], axis=1).reshape(-1)
    made[:, 6] = told
    return made


# How far past the end of its rails the flat top of the ballast reaches where track ends, in
# metres, rounded off; its foot and the ground strewn past it reach as much further past the end
# as they lie further out to its sides, so ROUNDED_PAST in all.
CREST_PAST = 0.36
ROUNDED_PAST = CREST_PAST + SHAPE.apron - SHAPE.bank_top
# How many steps round the rounded end of the ballast.
ROUND_STEPS = 12


def rounded(each: Lane, forward: bool) -> list[Floats]:
    """The ballast rounded off past the end of a track, its last point if `forward` and else its
    first: its flat top, and its side down to the ground with the ground strewn past it."""
    shape = SHAPE
    k = -1 if forward else 0
    toward = -2 if forward else 1
    point, before = each.points[k], each.points[toward]
    way = (point - before) / (1.0, TILT)
    way /= max(float(np.hypot(*way)), 1e-9)
    metre = float(np.hypot(*(each.out[k] / (1.0, TILT))))
    turns = np.linspace(-np.pi / 2, np.pi / 2, ROUND_STEPS + 1)

    def rim(along: float, across: float, lift: float) -> Floats:
        ahead = np.cos(turns)[:, None] * along * metre * way * (1.0, TILT)
        aside = np.sin(turns)[:, None] * across * each.out[k]
        found = point + ahead + aside
        found[:, 1] -= lift
        return found

    raised, ground = float(each.raised[k]), float(each.ground[k])
    crest = rim(CREST_PAST, shape.bank_top, raised)
    reach = CREST_PAST + shape.bank_foot - shape.bank_top
    foot = rim(reach, shape.bank_foot, ground)
    edge = rim(ROUNDED_PAST, shape.apron, ground)
    along = np.full(len(turns), each.sleepers[k])
    middle = np.repeat([[point[0], point[1] - raised]], len(turns), axis=0)
    top = strip(middle, crest, (0.0, shape.bank_top), along, BED, each.seed)
    side = strip(crest, foot, (shape.bank_top, shape.bank_foot), along, BANK, each.seed)
    past = (shape.bank_foot, shape.apron)
    return [side, strip(foot, edge, past, along, BANK, each.seed), top]


# Where tracks part at a turnout, the sleepers of the one turning out lie square to the track it
# leaves, as long timbers under both, until the two lie SHARED_UNTIL metres apart, beyond which
# they come round to lie square to it over the next TURNING metres.
SHARED_UNTIL = SHAPE.sleeper_long
TURNING = 3.5
# Where a track crosses another, its sleepers are left out as far as these lie under the other,
# within CROSSED metres of its middle, unless they lie as those do, square to the same way within
# SQUARE_WITHIN degrees.
CROSSED = 0.5 * SHAPE.sleeper_long + 0.15
SQUARE_WITHIN = 6.0


@dataclass(frozen=True, eq=False)
class Sleepered:
    """Where the sleepers under a track lie: how many sleepers along it each point of its middle
    lies, and the left and the right end of the sleeper through it, which lie further along or
    back where it lies askew, and the stretches of it, in sleepers along, they are laid on."""

    along: Floats
    left: Floats
    right: Floats
    kept: tuple[tuple[float, float], ...]


def lengths(points: Floats) -> Floats:
    """How far along a path each of its points lies."""
    steps = np.hypot(*np.diff(points, axis=0).T)
    return np.concatenate([[0.0], np.cumsum(steps)])


def laid_along(ground: Floats) -> tuple[Floats, int]:
    """How many sleepers along a track each point of its middle lies, on the ground in metres, and
    how many sleepers lie under it."""
    far = lengths(ground)
    count = sleeper_count(float(far[-1]))
    return far / max(float(far[-1]), 1e-9) * count, count


def askew(
    ground: Floats, along: Floats, count: int, shared: list[tuple[int, float]]
) -> tuple[Floats, Floats]:
    """How many sleepers along the left and the right end of the sleeper through each point of a
    track lie, on the ground in metres, its sleepers square to it but where it turns out of
    another at an end in `shared` (0 its first, 1 its last), with that track's sleepers this many
    metres apart: there square to the way in, until it has parted from it."""
    out = mitres(ground)
    left, right = along.copy(), along.copy()
    for end, apart in shared:
        k, inward = (0, 1) if end == 0 else (-1, -2)
        start = ground[k]
        way = ground[inward] - start
        way /= max(float(np.hypot(*way)), 1e-9)
        lateral = np.abs((ground - start) @ np.array([-way[1], way[0]]))
        weight = 1.0 - _smooth(SHARED_UNTIL, SHARED_UNTIL + TURNING, lateral)
        for edge, side in ((left, 1.0), (right, -1.0)):
            reach = ground + out * side * SLEEPERS_REACH
            seen = (reach - start) @ way / apart
            square = seen if end == 0 else count - seen
            edge[:] = weight * square + (1.0 - weight) * edge
    return left, right


def _smooth(low: float, high: float, at: Floats) -> Floats:
    share = np.clip((at - low) / (high - low), 0.0, 1.0)
    return share * share * (3.0 - 2.0 * share)


def rung_ways(ground: Floats, left: Floats, right: Floats, along: Floats) -> Floats:
    """Which way the sleeper through each point of a track lies over the ground, as a unit
    vector from its right end to its left."""
    tangent = np.gradient(ground, axis=0)
    tangent /= np.maximum(np.hypot(*tangent.T), 1e-9)[:, None]
    per = np.gradient(along) / np.maximum(np.hypot(*np.gradient(ground, axis=0).T), 1e-9)
    tilt = (left - right) / np.maximum(per, 1e-9)
    way = mitres(ground) * 2 * SLEEPERS_REACH - tangent * tilt[:, None]
    return way / np.maximum(np.hypot(*way.T), 1e-9)[:, None]


# How finely a track is followed to find where it crosses another, in metres.
CROSSING_STEP = 0.25


def crossed(
    ground: Floats, along: Floats, ways: Floats, other: Floats, other_ways: Floats
) -> list[tuple[float, float]]:
    """The stretches of a track, in sleepers along it, lying over the sleepers of another that do
    not lie as its own do: within CROSSED metres of that one's middle, their sleepers turned more
    than SQUARE_WITHIN degrees from one another."""
    far = lengths(ground)
    count = max(2, math.ceil(float(far[-1]) / CROSSING_STEP) + 1)
    at = np.linspace(0.0, float(far[-1]), count)
    points = np.stack([np.interp(at, far, ground[:, n]) for n in (0, 1)], axis=-1)
    spots = np.interp(at, far, along)
    turned_ways = np.stack([np.interp(at, far, ways[:, n]) for n in (0, 1)], axis=-1)
    starts, run = other[:-1], np.diff(other, axis=0)
    long = np.maximum((run**2).sum(axis=1), 1e-12)
    share = np.clip(((points[:, None] - starts[None]) * run[None]).sum(axis=2) / long, 0.0, 1.0)
    nearest = starts[None] + run[None] * share[..., None]
    gaps = np.hypot(*(points[:, None] - nearest).transpose(2, 0, 1))
    closest = np.argmin(gaps, axis=1)
    rows = np.arange(len(points))
    near = gaps[rows, closest] < CROSSED
    theirs = other_ways[closest] * (1 - share[rows, closest])[:, None]
    theirs += other_ways[closest + 1] * share[rows, closest][:, None]
    theirs /= np.maximum(np.hypot(*theirs.T), 1e-9)[:, None]
    turned = np.abs((turned_ways * theirs).sum(axis=1)) < np.cos(np.radians(SQUARE_WITHIN))
    out = near & turned
    found = []
    k = 0
    while k < len(out):
        if out[k]:
            first = k
            while k < len(out) and out[k]:
                k += 1
            found.append((float(spots[first]), float(spots[k - 1])))
        else:
            k += 1
    return found


def stretches(count: float, out: list[tuple[float, float]]) -> tuple[tuple[float, float], ...]:
    """The stretches of a track `count` sleepers long, in sleepers along it, but for those `out`,
    whole sleepers left out each."""
    kept: list[tuple[float, float]] = []
    start = 0.0
    for low, high in sorted(out):
        stop = float(math.floor(low))
        if stop > start:
            kept.append((start, stop))
        start = max(start, float(math.ceil(high)))
    if start < count:
        kept.append((start, count))
    return tuple(kept)


def cut(values: list[Floats], along: Floats, start: float, stop: float) -> list[Floats]:
    """Each series of values at the points of a track cut to the stretch from `start` to `stop`
    sleepers along it, its ends found between the points."""
    inside = np.flatnonzero((along > start) & (along < stop))
    found = []
    for value in values:
        ends = [
            np.array([np.interp(at, along, value[:, n]) for n in range(value.shape[1])])
            if value.ndim > 1
            else np.array(np.interp(at, along, value))
            for at in (start, stop)
        ]
        found.append(np.concatenate([ends[0][None], value[inside], ends[1][None]]))
    return found


# The same track drawn as flat shapes of its own colours, where no graphics card draws it, such as
# track not laid yet: how far from its middle the sides of its ballast reach, in metres, as far as
# the graphics card's ragged foot is half solid on grass; the colours of those sides, of its top,
# of the ground trodden beside it and how solid that is, of its sleepers and of the sides and tops
# of its rails, as lit.
FLAT_FOOT = SHAPE.bank_foot - 0.14
FLAT_SIDE: RGB = (118, 109, 95)
FLAT_TOP: RGB = (124, 114, 97)
FLAT_DIRT: tuple[int, int, int, int] = (104, 90, 64, 110)
FLAT_SLEEPER: RGB = (70, 54, 41)
FLAT_PAVED: dict[int, RGB] = {
    PLANKS: (112, 101, 88),
    SLABS: (164, 160, 150),
    RUBBER: (58, 58, 61),
}
FLAT_RUST: RGB = (82, 54, 40)
FLAT_SHINE: RGB = (226, 228, 230)


def edge(each: Lane, metres: float, lifted: Floats) -> Floats:
    """The line `metres` to the left of a track's middle, lifted."""
    return each.at(metres, lifted)


def rungs(each: Lane, plan: Sleepered) -> list[Floats]:
    """The outline of each sleeper under a track on the picture, where it lies (Sleepered), its
    four corners a row each."""
    shape = SHAPE
    left = each.at(SLEEPERS_REACH, each.raised)
    right = each.at(-SLEEPERS_REACH, each.raised)
    found = []
    share = 0.5 * shape.sleeper_long / SLEEPERS_REACH
    for start, stop in plan.kept:
        first, last = max(start, float(plan.along[0])), min(stop, float(plan.along[-1]))
        for k in range(math.ceil(first - 0.5), math.floor(last - 0.5) + 1):
            middle = k + 0.5
            if not first <= middle <= last:
                continue
            a = np.array([np.interp(middle, plan.left, left[:, n]) for n in (0, 1)])
            b = np.array([np.interp(middle, plan.right, right[:, n]) for n in (0, 1)])
            centre = np.array([np.interp(middle, plan.along, each.points[:, n]) for n in (0, 1)])
            centre[1] -= np.interp(middle, plan.along, each.raised)
            half = (a - b) / 2 * share
            ahead = (half[1] / TILT, -half[0] * TILT)
            ahead = np.array(ahead) / max(float(np.hypot(*half / (1.0, TILT))), 1e-9)
            metre = float(np.hypot(*(each.out[0] / (1.0, TILT))))
            wide = ahead * metre * shape.sleeper_wide / 2
            middle_point = (a + b) / 2
            centre = middle_point if np.isfinite(middle_point).all() else centre
            found.append(
                np.array(
                    [
                        centre + half + wide,
                        centre + half - wide,
                        centre - half - wide,
                        centre - half + wide,
                    ]
                )
            )
    return found


def rail_lines(each: Lane) -> list[Floats]:
    """The tops of the two rails of a track on the picture."""
    rise = (
        (SHAPE.sleeper_high + SHAPE.rail_high)
        * float(np.hypot(*(each.out[0] / (1.0, TILT))))
        * math.sqrt(1 - TILT**2)
    )
    return [each.at(side * SHAPE.gauge / 2, each.raised + rise) for side in (-1.0, 1.0)]
