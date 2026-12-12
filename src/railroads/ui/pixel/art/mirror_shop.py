"""The mirror maker, built as a lit model in metres (railroads.ui.pixel.art.lit_scene) after the
workshops of Murano, where mirrors of glass were first silvered: a house of two floors in cream
stucco and white stone, mirrors in its shop windows and its row of round-headed windows above,
round mirrors set in its front as the coloured discs of the Venetian houses are, a curved gable
with the works' sign as the big mirror works has (railroads.ui.pixel.art.mirror_works) and a
little dome of glass on its roof. Beside it the furnace glows under a roof of tiles, its smoke
let out through a chimney shaped like a bell, as Venice's are. u runs along the front and v out
from it towards the viewer, from the middle of the works' two sixths of its hex."""

import math

from railroads.ui.pixel.art.harbour import GOLD, Wall, handcart
from railroads.ui.pixel.art.lit_scene import Flat, Paint, Part, Scene, Stuff, drawn, lit
from railroads.ui.pixel.art.mirror_works import (
    BOUNCE,
    CREAM,
    DRESSED,
    FLAGS,
    KERB,
    SILVER,
    SLATES,
    SMOOTH,
    SOOTY_BRICK,
    STONE,
    carried_mirror,
    crest,
    curved_gable,
    dome,
    heading,
    kept_in,
    mirror_window,
    orange_tree,
    plates,
    plum_door,
    ring_of,
    round_mirror,
    standing_mirror,
)
from railroads.ui.pixel.art.painter import Sprite
from railroads.ui.pixel.art.station_parts import (
    LEAD,
    band,
    gabled,
    gentleman,
    hipped,
    lady,
    lantern,
    lay,
    opening,
    walls,
)

TILES = Paint((176, 96, 64), Stuff.TILES)
WHITEWASH = Paint((244, 236, 216), Stuff.PLASTER)
SHOP_GLASS = Paint((96, 70, 52))
GLOW = (Paint((255, 150, 60)), Paint((255, 208, 124)))
SOOT = Paint((58, 46, 42))

# How far from the middle of its two sixths the works' ground may reach towards each edge of its
# hex, in metres (railroads.ui.building_spots.SLOT_RADIUS), and its corners along u.
ROOM = 12.2
ROOM_CORNER = ROOM / math.cos(math.pi / 6)
# The house and the furnace beside it: from where to where along u and across v they stand, and
# how high their walls are.
HOUSE: Flat = (-9.0, 3.4)
HOUSE_DEEP: Flat = (-8.0, 0.0)
HOUSE_HIGH, GROUND_FLOOR = 9.4, 4.4
FURNACE: Flat = (3.4, 9.4)
FURNACE_DEEP: Flat = (-7.4, -1.8)
FURNACE_HIGH = 5.2
# Which way round faces the viewer, in degrees from u towards v.
TO_VIEWER = 60.0


def _house(s: Scene) -> None:
    """The house: a shop below behind round-headed windows full of mirrors in gilt frames and a
    plum door, a row of round-headed mirror windows above over a balcony, round mirrors in the
    walls, a curved gable with the works' sign, slates and a little dome of glass."""
    s.thing()
    u, v = HOUSE, HOUSE_DEEP
    s.box(u, v, (0.0, GROUND_FLOOR), DRESSED)
    s.box(u, v, (GROUND_FLOOR, HOUSE_HIGH), CREAM)
    front, end = walls(s, u, v)[:2]
    band([front, end], (GROUND_FLOOR - 0.2, GROUND_FLOOR + 0.1), 0.14, SMOOTH)
    band([front, end], (HOUSE_HIGH - 0.55, HOUSE_HIGH - 0.42), 0.12, GOLD)
    band([front, end], (HOUSE_HIGH - 0.42, HOUSE_HIGH), 0.3, SMOOTH)
    middle = front.long / 2
    plum_door(front, middle, 0.0, 1.5, 3.3)
    for side in (-1.0, 1.0):
        _shop_window(front, middle + side * 3.3)
        mirror_window(front, middle + side * 5.2, 5.2, 1.0, 2.6)
        round_mirror(front, middle + side * 5.2, 8.25, 0.34)
    _balcony(s, front, middle)
    for k in range(4):
        mirror_window(front, middle + (k - 1.5) * 1.3, 5.0, 0.95, 2.9)
    for at in (middle - 2.6, middle + 2.6):
        round_mirror(front, at, 8.25, 0.34)
    mirror_window(end, end.long / 2, 5.2, 1.0, 2.6)
    _shop_window(end, end.long / 2)
    for at in (1.6, end.long - 1.6):
        round_mirror(end, at, 6.5, 0.4)
    hipped(s, u, v, (HOUSE_HIGH, HOUSE_HIGH + 3.0), SLATES, 0.35, LEAD)
    gable = Wall(s, (u[0] + middle - 3.5, v[1]), (u[0] + middle + 3.5, v[1]))
    curved_gable(s, gable, HOUSE_HIGH)
    crest(gable, gable.long / 2, HOUSE_HIGH + 1.42)
    with s.placed(u[0] + middle, -4.4, 0.0, scale=0.62):
        dome(s, 0.0, 0.0, (HOUSE_HIGH + 2.2) / 0.62)


def _shop_window(wall: Wall, at: float) -> None:
    """A round-headed shop window in a surround of stone, mirrors in gilt frames on show in it."""
    lay(wall, opening(at, 0.45, 2.1, 3.3, 1.05, 0.3), SMOOTH, 0.05)
    lay(wall, opening(at, 0.45, 2.1, 3.3, 1.05, 0.08), GOLD, 0.07)
    lay(wall, opening(at, 0.45, 2.1, 3.3, 1.05), SHOP_GLASS, 0.08)
    lay(wall, opening(at, 0.75, 0.86, 2.3, 0.43, 0.1), GOLD, 0.1)
    lay(wall, opening(at, 0.75, 0.86, 2.3, 0.43), SILVER, 0.11)
    for side in (-1.0, 1.0):
        lay(wall, ring_of(at + side * 0.66, 2.35, 0.22, 0.3, 14), GOLD, 0.1)
        lay(wall, ring_of(at + side * 0.66, 2.35, 0.15, 0.22, 14), SILVER, 0.11)
    wall.block((at - 1.3, at + 1.3), (0.2, 0.45), 0.3, SMOOTH)


def _balcony(s: Scene, front: Wall, middle: float) -> None:
    """The stone balcony under the row of windows, its balusters gilt at their heads."""
    s.thing()
    reach, out = 3.0, 0.9
    front.block(
        (middle - reach, middle + reach), (GROUND_FLOOR + 0.1, GROUND_FLOOR + 0.35), out, SMOOTH
    )
    rail = GROUND_FLOOR + 1.35
    front.block((middle - reach, middle + reach), (rail - 0.12, rail), out, SMOOTH)
    with s.thin():
        for k in range(17):
            a = middle - reach + 0.15 + (2 * reach - 0.3) * k / 16
            u, v, _ = front.spot(a, 0.0, out - 0.12)
            s.box(
                (u - 0.06, u + 0.06),
                (v - 0.06, v + 0.06),
                (GROUND_FLOOR + 0.35, rail - 0.12),
                DRESSED,
            )
            s.box((u - 0.08, u + 0.08), (v - 0.08, v + 0.08), (rail - 0.24, rail - 0.12), GOLD)


def _furnace(s: Scene) -> None:
    """The furnace: whitewashed brick under a roof of tiles, the fire glowing in the arch of its
    front, and its chimney with a head like a bell."""
    s.thing()
    u, v = FURNACE, FURNACE_DEEP
    s.box(u, v, (0.0, 0.6), STONE)
    s.box(u, v, (0.6, FURNACE_HIGH), WHITEWASH)
    front, end = walls(s, u, v)[:2]
    band([front, end], (FURNACE_HIGH - 0.3, FURNACE_HIGH), 0.16, SMOOTH)
    middle = front.long / 2
    lay(front, opening(middle, 0.0, 2.4, 3.4, 1.2, 0.34), SOOTY_BRICK, 0.05)
    lay(front, opening(middle, 0.0, 2.4, 3.4, 1.2), SOOT, 0.07)
    lay(front, opening(middle, 0.5, 1.5, 2.2, 0.75), GLOW[0], 0.09)
    lay(front, opening(middle, 0.7, 0.9, 1.5, 0.45), GLOW[1], 0.11)
    lay(end, opening(end.long / 2, 0.0, 1.5, 2.6, 0.75, 0.3), SOOTY_BRICK, 0.05)
    lay(end, opening(end.long / 2, 0.0, 1.5, 2.6, 0.75), SOOT, 0.07)
    lay(end, opening(end.long / 2, 0.4, 0.9, 1.6, 0.45), GLOW[0], 0.09)
    gabled(
        s, u, v, (FURNACE_HIGH, FURNACE_HIGH + 2.4), TILES, WHITEWASH, 0.45, 0.35, TILES.toned(0.85)
    )
    _bell_chimney(s, u[1] - 2.2, (v[0] + v[1]) / 2, (FURNACE_HIGH + 1.2, 12.4))


def _bell_chimney(s: Scene, u: float, v: float, z: Flat) -> None:
    """A Venetian chimney: a round shaft of brick widening at its top into a head like a bell,
    plastered white, its mouth black with soot."""
    (low, top), head = z, 1.9
    s.thing()
    s.box((u - 0.55, u + 0.55), (v - 0.55, v + 0.55), (low - 1.0, low + 0.4), SOOTY_BRICK)
    s.lathe([(low + 0.4, 0.42), (top - head, 0.36)], SOOTY_BRICK, sides=12, at=(u, v))
    bell = [
        (top - head, 0.40),
        (top - head + 0.3, 0.52),
        (top - head + 0.9, 0.86),
        (top - head + 1.5, 1.22),
        (top - 0.2, 1.34),
        (top, 1.34),
    ]
    s.lathe(bell, WHITEWASH, sides=16, at=(u, v))
    s.lathe([(top, 1.34), (top + 0.14, 1.42), (top + 0.14, 0.95)], SMOOTH, sides=16, at=(u, v))
    s.lathe([(top + 0.1, 0.95), (top + 0.12, 0.0)], SOOT, sides=16, at=(u, v))


def _yard(s: Scene) -> None:
    """The yard before the works, of flagstones within a kerb, cut off where its two sixths end."""
    for grow, paint, z in ((0.3, KERB, 0.02), (0.0, FLAGS, 0.03)):
        reach = ROOM - 0.4 + grow
        corner = reach / math.cos(math.pi / 6)
        points = [(corner, 0.0), (corner / 2, reach), (-corner / 2, reach), (-corner, 0.0)]
        with s.lying():
            s.face([(a, b, z) for a, b in points], paint, (0, 0, 1), (1, 0, 0))


def _life(s: Scene) -> None:
    """Who and what is about the yard: a mirror out on show and a lady looking into it, two men
    carrying another out, plates in their rack, a handcart, orange trees and a lamp."""
    with s.placed(-7.0, 3.4, 0.03, TO_VIEWER):
        standing_mirror(s, 1.7, 2.8)
    with s.placed(-5.2, 5.0, 0.03, 200.0):
        lady(s, 3, True)
    with s.placed(-0.4, 7.4, 0.03, 180.0):
        carried_mirror(s)
    with s.placed(4.6, 2.6, 0.03, TO_VIEWER - 20.0):
        plates(s, 3.4, 3)
    with s.placed(7.4, 5.6, 0.03, 150.0):
        handcart(s, _rack_along)
    with s.placed(3.4, 8.6, 0.03, 120.0):
        gentleman(s, 1)
    for at in (-4.7, 1.3):
        with s.placed(HOUSE[0] + at + 4.0, 1.4, 0.03):
            orange_tree(s)
    with s.placed(-9.6, 6.4, 0.03):
        lantern(s, 3.6)


def _rack_along(s: Scene) -> None:
    """A small rack of plates along the bed of a cart, their faces to its side."""
    with s.placed(turn=-90.0, scale=0.62):
        plates(s, 2.6, 2)


def works(s: Scene) -> None:
    """The mirror maker."""
    _yard(s)
    _furnace(s)
    _house(s)
    _life(s)


def mirror_maker() -> Sprite:
    """The mirror maker (works), lit, its shadow kept on its two sixths of the hex."""
    s = Scene()
    s.bounce = BOUNCE
    works(s)
    return kept_in(drawn(lit(s, heading()), Part.WHOLE), (ROOM, ROOM_CORNER))
