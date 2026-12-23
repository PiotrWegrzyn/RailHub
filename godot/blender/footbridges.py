"""Footbridges under a roof for the trial's stations with two platforms, in metres: boarded to the waist, glazed over it, on timber
trestles or on piers of brick."""

import math
import random
from typing import NamedTuple

from building_kit import Paint
from masonry_kit import AHEAD, FLOOR, Masonry, Opening
from mathutils import Vector
from station_kit import between


class Covered(NamedTuple):
    """What a covered footbridge is made of. With `brick` it stands on piers of that, else on trestles of its boards' timber."""

    boards: Paint
    trim: Paint
    deck: Paint
    slate: Paint
    stone: Paint
    brick: Paint | None = None


def covered_bridge(
    b: Masonry,
    x: float,
    look: Covered,
    y: tuple[float, float] = (-17.1, -2.1),
    deck: float = 5.5,
) -> None:
    """A footbridge across the tracks, its middle at x, with steps running down along both platforms towards -x."""
    (y0, y1), half = y, 1.1
    waist, head = deck + 1.05, deck + 2.15
    for turn in (270, 90):
        with b.side((x - half, x + half), y, turn) as reach:
            ways = ((-reach + 0.12, -reach + 1.78), (reach - 1.78, reach - 0.12))
            ways = ways if turn == 270 else ()
            for run in between(-reach, reach, ways):
                _side(b, run, deck, waist, head, look, 21 + turn)
            b.box((-reach, reach), (-0.06, 0.02), (head, head + 0.16), look.trim, 0.012)
            beam = (deck - 0.52, deck - 0.08)
            b.box((-reach, reach), (-0.08, 0.1), beam, look.boards.shaded(0.72), 0.02)
            for a, c in ways:
                _way_in(b, a, c, deck, head, look)
    for turn in (0, 180):
        with b.side((x - half, x + half), y, turn):
            shape = [(-half, deck - 0.5), (half, deck - 0.5), (half, waist), (-half, waist)]
            b.upright_boards(shape, look.boards, (), 31 + turn, 0.16)
            b._pane((-half + 0.1, half - 0.1), (waist + 0.07, head), 0.0, None)
            b.box((-half, half), (-0.05, 0.0), (waist - 0.05, waist + 0.07), look.trim)
            for u in (-half + 0.05, 0.0, half - 0.05):
                b.box((u - 0.05, u + 0.05), (-0.04, 0.0), (waist, head), look.trim)
            low, top = head + 0.16, head + 0.16 + 0.55 * half
            gable = [(-half, head), (half, head), (half, low), (0.0, top), (-half, low)]
            b.upright_boards(gable, look.trim, (), 33 + turn, 0.16)
    _roof(b, x, half, y, head + 0.16, look)
    for at in (y1 - 0.9, y0 + 0.9):
        if look.brick:
            _pier(b, x, at, deck - 0.5, look)
        else:
            _trestle(b, x, at, deck - 0.5, look)
        _flight(b, x - half, at, deck, look)


def _side(b, run, deck, waist, head, look, seed) -> None:
    """A length of one side: boards to the waist, a rail, and lights of two panes between posts."""
    u0, u1 = run
    seen = seed > 250
    shape = [(u0, deck - 0.1), (u1, deck - 0.1), (u1, waist), (u0, waist)]
    b.upright_boards(shape, look.boards, (), seed, 0.16 if seen else 0.4)
    rail = (waist - 0.05, waist + 0.07)
    b.box(run, (-0.05, 0.03), rail, look.trim, 0.012, look.trim.shaded(1.05))
    n = max(1, round((u1 - u0) / 1.22))
    step = (u1 - u0) / n
    for k in range(n):
        a, c = u0 + step * k, u0 + step * (k + 1)
        b._pane((a + 0.05, c - 0.05), (waist + 0.07, head), 0.0, None)
        with b.slight():
            u = (a + c) / 2
            b.box((u - 0.02, u + 0.02), (-0.02, 0.0), (waist, head), look.trim)
            b.box((a, c), (-0.02, 0.0), (waist + 0.66, waist + 0.7), look.trim)
    for k in range(n + 1):
        u = u0 + step * k
        b.box((u - 0.06, u + 0.06), (-0.04, 0.02), (waist, head), look.trim)


def _way_in(b, a, c, deck, head, look) -> None:
    """The opening at the head of a flight of steps, dark inside."""
    dark = look.boards.shaded(0.6)
    b.face([(a, 1.9, deck), (c, 1.9, deck), (c, 1.9, head), (a, 1.9, head)], dark, AHEAD)
    floor = [(a, 0.0, deck), (c, 0.0, deck), (c, 1.9, deck), (a, 1.9, deck)]
    b.face(floor, look.deck.shaded(0.8), (0, 0, 1))
    for u, way in ((a, 1), (c, -1)):
        b.box((u - 0.06, u + 0.06), (-0.05, 0.05), (deck, head), look.trim)
        cheek = [(u, 0.0, deck), (u, 1.9, deck), (u, 1.9, head), (u, 0.0, head)]
        b.face(cheek, look.boards.shaded(0.7), (way, 0, 0))


def _roof(b, x, half, y, eaves, look) -> None:
    pitch, over, out = 0.55, 0.34, 0.4
    y0, y1 = y[0] - out, y[1] + out
    reach, low, top = half + over, eaves - over * pitch + 0.06, eaves + half * pitch + 0.06
    long, deep = reach * math.hypot(1.0, pitch), y1 - y0
    shape = [(0.0, 0.0), (deep, 0.0), (deep, long), (0.0, long)]
    for facing, way, corner in ((270, -1, y1), (90, 1, y0)):
        with b.on_slope((x + way * reach, corner, low), facing, pitch):
            b.slates(shape, look.slate, 140 + facing, run=3 if way < 0 else 6)
        line = [(x + way * reach, y1, low), (x + way * reach, y0, low)]
        b.board(line if way < 0 else line[::-1], 0.14, look.trim, (way, 0, 0), 0.05)
    b.capping((x, y0, top), (x, y1, top), look.slate.shaded(0.72), 143, 0.09, 0.5)
    for end, way in ((y0 - 0.02, -1), (y1 + 0.02, 1)):
        for side in (-1, 1):
            foot = Vector((x + side * (reach + 0.02), end, low))
            b.scallops(foot, (x, end, top + 0.02), 5, 0.12, 0.1, look.trim, (0, way, 0), 0.05)
        b.finial((x, end, top), 0.7, look.trim, 0.045)


def _trestle(b: Masonry, x: float, y: float, top: float, look: Covered) -> None:
    """Four posts braced crosswise under one end."""
    dark, ground = look.boards.shaded(0.8), FLOOR
    spots = [(x - 0.95, y - 0.72), (x + 0.95, y - 0.72), (x + 0.95, y + 0.72), (x - 0.95, y + 0.72)]
    for u, v in spots:
        post = (u - 0.11, u + 0.11), (v - 0.11, v + 0.11), (ground, top)
        b.box(*post, dark, 0.02, dark.shaded(1.3))
        foot = (u - 0.2, u + 0.2), (v - 0.2, v + 0.2), (ground - 0.05, ground + 0.16)
        b.box(*foot, look.stone, 0.03)
    for (u0, v0), (u1, v1) in zip(spots, spots[1:] + spots[:1], strict=True):
        side = Vector((0, 1, 0) if abs(u1 - u0) > 0.1 else (1, 0, 0))
        for a, c in ((ground + 0.4, top - 0.35), (top - 0.35, ground + 0.4)):
            up = side.cross(Vector((u1 - u0, v1 - v0, c - a)))
            b.bar([(u0, v0, a), (u1, v1, c)], 0.09, 0.13, dark.shaded(1.1), up)
        b.bar([(u0, v0, top - 0.1), (u1, v1, top - 0.1)], 0.12, 0.2, dark)


def _pier(b: Masonry, x: float, y: float, top: float, look: Covered) -> None:
    """A pier of brick on a foot of stone, a blind arch in each side and a cap of stone under the bridge."""
    half, deep, ground = 1.02, 0.8, FLOOR
    for turn in (0, 90, 180, 270):
        with b.side((x - half, x + half), (y - deep, y + deep), turn) as reach:
            at = Opening(0.0, ground + 0.75, 1.1, top - ground - 1.5, 0.55)
            wall = [(-reach, ground), (reach, ground), (reach, top - 0.3), (-reach, top - 0.3)]
            b.panel(wall, look.brick, [at.hole], step=1.3)
            b._reveal(at, 0.12, look.brick.shaded(0.85), 0.0, 8)
            b.spandrels(at, look.brick, 8)
            back = [(u, 0.12, v) for u, v in at.outline(0.0, 8)]
            b.face(back, look.brick.shaded(0.9), AHEAD)
            b.ring(at, 0.2, look.stone, 71 + turn, 0.03, 0.3, spread=0.04)
    for out, low, high in ((0.09, ground - 0.02, ground + 0.42), (0.1, top - 0.32, top)):
        across = (x - half - out, x + half + out), (y - deep - out, y + deep + out)
        b.box(*across, (low, high), look.stone, 0.03)


def _flight(b: Masonry, x: float, y: float, deck: float, look: Covered) -> None:
    """Steps from the bridge down along the platform towards -x, between boarded sides."""
    ground = FLOOR
    n = round((deck - ground) / 0.2)
    tall, tread, wide = (deck - ground) / n, 0.3, 0.8
    rng = random.Random(round(y * 7))
    for k in range(n - 1):
        u, z = x - k * tread, deck - (k + 1) * tall
        wood = look.deck.varied(rng, 0.1)
        b.box((u - tread - 0.03, u + 0.02), (y - wide, y + wide), (z - 0.05, z), wood)
        riser = [(y - wide, z - tall), (y + wide, z - tall), (y + wide, z - 0.05)]
        riser.append((y - wide, z - 0.05))
        with b.slight():
            b.face([(u - tread, v, w) for v, w in riser], wood.shaded(0.62), (-1, 0, 0))
        with b.fine():
            nose = (u - tread - 0.036, u - tread), (y - wide, y + wide), (z - 0.05, z + 0.003)
            b.box(*nose, wood.shaded(1.3))
    run = (n - 1) * tread
    for side in (-1, 1):
        at = y + side * (wide + 0.04)

        def climb(p: Vector, at: float = at) -> Vector:
            up = ground + 0.1 + tall / tread * p.x + p.z
            return Vector((x - run + p.x, at + p.y, up))

        with b.bent(climb), b.moved(run / 2, -0.035, 0.0):
            shape = [(-run / 2, -0.2), (run / 2, -0.2), (run / 2, 0.98), (-run / 2, 0.98)]
            b.upright_boards(shape, look.boards, (), 51 + side, 0.16)
        with b.bent(climb):
            back = [(0.0, 0.035, -0.2), (run, 0.035, -0.2), (run, 0.035, 0.98), (0.0, 0.035, 0.98)]
            b.face(back, look.boards, (0, 1, 0))
            b.box((-0.05, run), (-0.07, 0.07), (0.98, 1.07), look.trim, 0.015)
            b.box((-0.02, run), (-0.055, 0.055), (-0.26, -0.12), look.boards.shaded(0.72))
        newel = (x - run - 0.12, x - run + 0.06), (at - 0.09, at + 0.09), (ground, ground + 1.3)
        b.box(*newel, look.trim, 0.02)
        b.ball((x - run - 0.03, at, ground + 1.37), 0.1, look.trim, 8)
    for share in (0.42, 0.8):
        u, z = x - run * share, deck - (deck - ground) * share
        if z - ground > 0.8:
            for v in (y - wide - 0.02, y + wide + 0.02):
                post = (u - 0.08, u + 0.08), (v - 0.07, v + 0.07), (ground, z - 0.15)
                b.box(*post, look.boards.shaded(0.8))
