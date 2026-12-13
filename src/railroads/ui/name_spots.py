"""Where names go on a map: each beside the mark it names, clear of the other names and marks and of
the lines running over the map, with room by it for what the map shows there at times. One with no
room by its mark stands further off, tied to it by a thin line, and one with no room there either
is left out unless it must show."""

import math
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from railroads.ui.iso_camera import Vec2

# A box on the screen: its left, top, right and bottom.
type Box = tuple[float, float, float, float]

# How far from its mark a name stands, how much further it may go, how far apart names on one line
# keep, and how far from a name its note stands, in points.
GAP = 5.0
FURTHER = (13.0, 26.0, 42.0)
APART = 6.0
NOTE_GAP = 2.0
# How far a name may stand from its mark before a line ties them, and how far apart the points are
# at which a tie is looked at for what it runs over.
TIED_FROM = 10.0
TIE_STEP = 4.0
# How many times the names choose their spots at most.
ROUNDS = 3
# What a spot costs a name: a little for each one better liked, more for every point of a line
# under it, for leaving no room for a note or taking another's, for being so far off that it needs a
# tie and for lying over another's, a lot for running into another name or mark, besides the area
# they share, and most for standing off the map. A name costing UNCLEAR has no room there.
LIKING, LINE, ROOM, FAR, TIE, UNCLEAR, OFF = 0.8, 5.0, 9.0, 12.0, 40.0, 60.0, 400.0


@dataclass(frozen=True)
class Name:
    """A name to place: the middle of its mark, how far the mark reaches to a side and up, how wide
    and tall the name is, whether it must show, and how big a note the map shows by it at times."""

    at: Vec2
    reach: Vec2
    size: Vec2
    must: bool = False
    note: Vec2 = (0.0, 0.0)


@dataclass(frozen=True)
class Spot:
    """Where a name goes: its top left corner, the line tying it to its mark, if it needs one, and
    where its note does: under it or over it, and how far along it, from flush with the name's
    start at 0 to flush with its end at 1."""

    corner: Vec2
    tie: tuple[Vec2, Vec2] | None = None
    under: bool = True
    along: float = 0.0

    def moved(self, x: float, y: float) -> Spot:
        """The same spot so much further right and down."""
        tie = None
        if self.tie is not None:
            (ax, ay), (bx, by) = self.tie
            tie = (ax + x, ay + y), (bx + x, by + y)
        return Spot((self.corner[0] + x, self.corner[1] + y), tie, self.under, self.along)

    def note_corners(self, name: Vec2, note: Vec2) -> list[Vec2]:
        """The top left corners a note may have by a name, the place kept for it first."""
        (left, top), (wide, tall), (width, height) = self.corner, name, note
        spare = wide - width
        ends = {True: top + tall + NOTE_GAP, False: top - height - NOTE_GAP}
        sides = [(self.under, self.along)]
        sides += [(self.under, along) for along in (0.0, 0.5, 1.0) if along != self.along]
        sides += [(not self.under, along) for along in (0.0, 0.5, 1.0)]
        corners = [(left + spare * along, ends[under]) for under, along in sides]
        beside = top + (tall - height) / 2
        after, before = left + wide + 2 * NOTE_GAP, left - width - 2 * NOTE_GAP
        return [*corners, (after, beside), (before, beside)]


@dataclass(frozen=True)
class _Placed:
    """A name in its spot: the box other names keep out of, points along its tie, and the room it
    keeps for its note."""

    spot: Spot
    box: Box
    tie: np.ndarray
    note: Box | None


def name_spots(
    names: Sequence[Name], taken: Sequence[Box], lines: np.ndarray, bounds: Box
) -> list[Spot | None]:
    """Where each name goes within `bounds`, or None for one with no room: clear of the boxes
    `taken`, as by the marks, and off the points `lines` run through. The first ones choose first,
    then each chooses again, ROUNDS times in all, now that it knows where the others went."""
    placed: list[_Placed | None] = [None] * len(names)
    for _ in range(ROUNDS):
        before = [None if one is None else one.box for one in placed]
        for index, name in enumerate(names):
            others = [one for at, one in enumerate(placed) if one is not None and at != index]
            placed[index] = _placed(name, others, taken, lines, bounds)
        if before == [None if one is None else one.box for one in placed]:
            break
    return [None if one is None else one.spot for one in placed]


def _placed(
    name: Name, others: Sequence[_Placed], taken: Sequence[Box], lines: np.ndarray, bounds: Box
) -> _Placed | None:
    """A name in the spot costing it the least among the others, or None if it has no room."""
    spots = _around(name)
    corners = np.array([spot.corner for spot in spots])
    notes = np.array([spot.note_corners(name.size, name.note)[0] for spot in spots])
    ties = np.concatenate([np.zeros((0, 2)), *(one.tie for one in others)])
    kept = [one.note for one in others if one.note is not None]
    boxes = [*taken, *(one.box for one in others)]
    at = _cheapest(corners, name, boxes, lines, bounds, ties, notes, kept)
    if at is None:
        return None
    spot = spots[at]
    left, top, right, bottom = box = _box(spot.corner, name.size)
    tie = _tie(name, box)
    note = _box((float(notes[at, 0]), float(notes[at, 1])), name.note) if any(name.note) else None
    return _Placed(
        Spot(spot.corner, tie, spot.under, spot.along),
        (left - APART, top, right + APART, bottom),
        np.zeros((0, 2)) if tie is None else _along(tie),
        note,
    )


def note_spot(
    spot: Spot, name: Vec2, note: Vec2, taken: Sequence[Box], lines: np.ndarray, bounds: Box
) -> Vec2:
    """Where a note goes by a name of this size at its `spot`: the top left corner costing least."""
    corners = spot.note_corners(name, note)
    middle = spot.corner[0] + name[0] / 2, spot.corner[1] + name[1] / 2
    reach = name[0] / 2 + note[0], name[1] / 2 + note[1]
    best = _cheapest(np.array(corners), Name(middle, reach, note, must=True), taken, lines, bounds)
    return corners[best or 0]


def _cheapest(
    corners: np.ndarray,
    name: Name,
    taken: Sequence[Box],
    lines: np.ndarray,
    bounds: Box,
    ties: np.ndarray | None = None,
    notes: np.ndarray | None = None,
    kept: Sequence[Box] = (),
) -> int | None:
    """Which of the `corners` a name may stand with its top left corner at, the best liked first,
    costs it the least, its note going to that of `notes` and other names having `kept` room for
    theirs; None if even that has no room and the name need not show."""
    boxes = np.concatenate([corners, corners + name.size], axis=1)
    cost = LIKING * np.arange(len(corners))
    off = (boxes[:, :2] < bounds[:2]).any(axis=1) | (boxes[:, 2:] > bounds[2:]).any(axis=1)
    cost += OFF * off
    others = np.array(taken).reshape(-1, 4)
    shared = _shared(boxes, others)
    cost += np.where(shared > 0, UNCLEAR + shared, 0.0).sum(axis=1)
    cost += LINE * _inside(lines, boxes).sum(axis=1)
    cost += ROOM * (_shared(boxes, np.array(kept).reshape(-1, 4)) > 0).sum(axis=1)
    if notes is not None and any(name.note):
        rooms = np.concatenate([notes, notes + name.note], axis=1)
        cost += ROOM * (_shared(rooms, others) > 0).sum(axis=1)
    if ties is None:
        return int(cost.argmin())
    cost += TIE * _inside(ties, boxes).any(axis=1)
    x, y = name.at
    own = (others[:, 0] <= x) & (others[:, 2] >= x) & (others[:, 1] <= y) & (others[:, 3] >= y)
    for index, box in enumerate(boxes.tolist()):
        tie = _tie(name, tuple(box))
        if tie is not None and cost[index] < cost.min() + UNCLEAR:
            crossed = _inside(_along(tie), others).any(axis=1)
            cost[index] += FAR + UNCLEAR * (crossed & ~own).sum()
    best = int(cost.argmin())
    return best if name.must or cost[best] < UNCLEAR else None


def _around(name: Name) -> list[Spot]:
    """The spots a name may have round its mark, the best liked first: beside it, over and under
    it, at its corners, then further off. Its note goes away from the mark."""
    (x, y), (width, height) = name.at, name.size
    across, up = name.reach[0] + GAP, name.reach[1] + GAP * 0.6
    over, under = y - up - height, y + up
    spots = [
        Spot((x + across, y - height / 2)),
        Spot((x - across - width, y - height / 2), along=1.0),
        Spot((x - width / 2, over), under=False, along=0.5),
        Spot((x - width / 2, under), along=0.5),
    ]
    near_x, near_y = across * 0.75, up * 0.55
    right, left = x + near_x, x - near_x - width
    spots += [Spot((right, y - near_y - height), under=False), Spot((right, y + near_y))]
    spots += [Spot((left, y - near_y - height), under=False, along=1.0)]
    spots += [Spot((left, y + near_y), along=1.0)]
    for far, shares in (
        (0.0, (0.2, 0.8)),
        *((far, (0.5, 0.1, 0.9, -0.25, 1.25, -0.6, 1.6)) for far in FURTHER),
    ):
        for share in shares:
            spots += [Spot((x - width * share, over - far), under=False, along=0.5)]
            spots += [Spot((x - width * share, under + far), along=0.5)]
    return spots


def _box(corner: Vec2, size: Vec2) -> Box:
    return corner[0], corner[1], corner[0] + size[0], corner[1] + size[1]


def _shared(boxes: np.ndarray, others: np.ndarray) -> np.ndarray:
    """The area each box shares with each of the others."""
    wide = np.minimum(boxes[:, None, 2], others[:, 2]) - np.maximum(boxes[:, None, 0], others[:, 0])
    tall = np.minimum(boxes[:, None, 3], others[:, 3]) - np.maximum(boxes[:, None, 1], others[:, 1])
    return np.maximum(wide, 0.0) * np.maximum(tall, 0.0)


def _tie(name: Name, box: Box) -> tuple[Vec2, Vec2] | None:
    """The line from a mark's edge to a name in `box`, or None where the name stands by it."""
    (x, y), (left, top, right, bottom) = name.at, box
    inset = min(6.0, (right - left) / 2)
    to_x, to_y = min(max(x, left + inset), right - inset), min(max(y, top), bottom)
    away = math.hypot(to_x - x, to_y - y)
    if away <= max(name.reach) + GAP + TIED_FROM:
        return None
    dx, dy = (to_x - x) / away, (to_y - y) / away
    reach = min(name.reach) + 1
    return (x + dx * reach, y + dy * reach), (to_x - dx * 1.5, to_y - dy * 1.5)


def _along(tie: tuple[Vec2, Vec2]) -> np.ndarray:
    """Points along a tie, TIE_STEP apart or closer."""
    start, end = np.array(tie[0]), np.array(tie[1])
    count = max(2, math.ceil(math.dist(*tie) / TIE_STEP) + 1)
    return start + (end - start) * np.linspace(0.0, 1.0, count)[:, None]


def _inside(points: np.ndarray, boxes: np.ndarray) -> np.ndarray:
    """Which of the points lie in each box: a row for every box."""
    x, y = points[:, 0], points[:, 1]
    return (
        (x > boxes[:, 0, None])
        & (x < boxes[:, 2, None])
        & (y > boxes[:, 1, None])
        & (y < boxes[:, 3, None])
    )
