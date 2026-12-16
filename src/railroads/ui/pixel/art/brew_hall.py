"""The hall the kettles of a brewery stand in, in metres as a lit model
(railroads.ui.pixel.art.lit_scene): walls of red brick opened between their piers into great windows
of clear glass in green iron, pale tiles on the walls and the floor inside, and the kettles seen
through it all, with the sun falling in on them.

A wall is built along u from nought, its outer face at v = 0 looking towards v, and set down by
Scene.placed."""

from collections.abc import Sequence
from dataclasses import dataclass

from railroads.ui.pixel.art.brew_parts import (
    EMBERS,
    FIRE,
    IRON_GREEN,
    RED_BRICK,
    STONE_TRIM,
)
from railroads.ui.pixel.art.harbour import Wall
from railroads.ui.pixel.art.lit_scene import Flat, Paint, Scene, Stuff
from railroads.ui.pixel.art.pit_parts import SOOT
from railroads.ui.pixel.art.station_parts import dentils, lay, opening

CLEAR_GLASS = Paint((176, 198, 210), Stuff.PANE, 0.24)
WALL_TILES = Paint((236, 226, 200))
GREEN_TILES = Paint((96, 138, 104))
FLOOR_TILES = Paint((216, 202, 172), Stuff.PLASTER)
# How thick the walls are, how far in from their outer face the glass stands and after how many panes
# a thicker post parts them.
THICK, SET_BACK, POSTS = 0.5, 0.28, 2


@dataclass(frozen=True)
class Window:
    """One of the great windows in a wall: from where to where along it, how high its sill and its
    head are, and how many panes across and up it has."""

    along: Flat
    z: Flat
    panes: tuple[int, int]


def great_wall(
    s: Scene, long: float, z: Flat, windows: Sequence[Window], fires: Sequence[float] = ()
) -> None:
    """A wall of the hall `long` metres along and from `z[0]` to `z[1]` high, all window but for its
    piers, the brick under its sills, where a stoke hole glows at each of `fires`, and a deep frieze
    of brick over the heads."""
    low, high = z
    wall = Wall(s, (0.0, 0.0), (long, 0.0))
    edges = [0.0, *(edge for one in windows for edge in one.along), long]
    s.thing()
    for a, b in zip(edges[::2], edges[1::2], strict=True):
        s.box((a, b), (-THICK, 0.0), (low, high), RED_BRICK)
    for one in windows:
        (a, b), (sill, head) = one.along, one.z
        s.box((a, b), (-THICK, 0.0), (low, sill - 0.2), RED_BRICK)
        s.box((a - 0.12, b + 0.12), (-THICK, 0.14), (sill - 0.2, sill), STONE_TRIM)
        s.box((a, b), (-THICK, 0.0), (head + 0.34, high), RED_BRICK)
        s.box((a, b), (-THICK, 0.04), (head, head + 0.34), IRON_GREEN)
        with s.placed(a, -SET_BACK):
            _glazing(s, b - a, one.z, one.panes)
    for at in fires:
        _stoke_hole(wall, at, low)
    wall.block((-0.06, long + 0.06), (high - 0.28, high), 0.26, STONE_TRIM)
    dentils(wall, (high - 0.5, high - 0.28), 0.16, RED_BRICK.toned(1.1), 0.55)


def _glazing(s: Scene, long: float, z: Flat, panes: tuple[int, int]) -> None:
    """Clear panes in a net of iron bars along u, with posts between some of them and a transom under
    the topmost row."""
    (low, high), (across, up) = z, panes
    wall = Wall(s, (0.0, 0.0), (long, 0.0))
    wide, tall = long / across, (high - low) / up
    with s.clear():
        for i in range(across):
            for j in range(up):
                span = wide * i, wide * (i + 1)
                wall.patch(span, (low + tall * j, low + tall * (j + 1)), CLEAR_GLASS, 0.0)
    with s.thin():
        for i in range(across + 1):
            thick = i in (0, across) or i % POSTS == 0
            half, deep = (0.085, 0.20) if thick else (0.035, 0.08)
            at = min(max(wide * i, half), long - half)
            wall.block((at - half, at + half), (low, high), deep, IRON_GREEN)
        for j in range(up + 1):
            thick = j in (0, up - 1, up)
            half, deep = (0.07, 0.16) if thick else (0.035, 0.08)
            at = min(max(low + tall * j, low + half), high - half)
            wall.block((0.0, long), (at - half, at + half), deep, IRON_GREEN)


def _stoke_hole(wall: Wall, at: float, low: float) -> None:
    """An arched hole in the foot of a wall with a fire behind it, its iron leaves thrown open."""
    for grow, paint, out in ((0.24, STONE_TRIM, 0.04), (0.0, SOOT, 0.06)):
        lay(wall, opening(at, low, 1.1, 1.12, 0.5, grow), paint, out)
    with wall.s.lamplit():
        lay(wall, opening(at, low + 0.08, 0.84, 0.92, 0.4), EMBERS, 0.08)
        lay(wall, opening(at, low + 0.08, 0.56, 0.62, 0.27), FIRE, 0.10)
    for side in (-0.74, 0.74):
        wall.patch(
            (at + side - 0.17, at + side + 0.17), (low + 0.1, low + 1.0), SOOT.toned(1.6), 0.1
        )


def inside(s: Scene, u: Flat, v: Flat, floor: float, high: float) -> None:
    """The inside of a hall over `u` by `v`: its floor, and the walls at its back and its left, tiled
    pale with a band of green, the rest being what it is looked into through."""
    (u0, u1), (v0, v1) = u, v
    s.thing()
    with s.shadeless(), s.lamplit():
        s.face(
            [(u0, v1, floor), (u1, v1, floor), (u1, v0, floor), (u0, v0, floor)],
            FLOOR_TILES,
            (0, 0, 1),
        )
        back = Wall(s, (u0, v0 + THICK), (u1, v0 + THICK))
        left = Wall(s, (u0 + THICK, v1), (u0 + THICK, v0))
        for wall in (back, left):
            wall.patch((0.0, wall.long), (floor, high), WALL_TILES, 0.0)
            for a, b in ((0.0, 0.3), (1.7, 2.0)):
                wall.patch((0.0, wall.long), (floor + a, floor + b), GREEN_TILES, 0.02)
