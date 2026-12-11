"""What stands and floats in a mega port (railroads.ui.pixel.art.ports), a container terminal built
in metres as lit models (railroads.ui.pixel.art.lit_scene) after real ones: ship-to-shore gantry
cranes of the size that loads feeder ships, 18 m between their rails and 46 m to the peak, a
feeder ship, containers of 40 and 20 feet, straddle carriers, lorries, masts of floodlights, a
control tower and a gatehouse.

Each builds round its own middle on the ground, its length along u, and is set down by
Scene.placed. Ships float with their waterline at z = 0."""

import math
import random
from collections.abc import Sequence

from railroads.ui.pixel.art.harbour import GLASS, IRON, WIRE, Hull, ball, walls_of
from railroads.ui.pixel.art.lit_scene import Paint, Scene, Stuff
from railroads.ui.pixel.art.steam_harbour import _railing, _wheel

# A container's length, 40 feet, half that, its width and its height, in metres.
FORTY, TWENTY, WIDE, HIGH = 12.19, 6.06, 2.44, 2.59
BOXES = tuple(
    Paint(colour, Stuff.CONTAINER)
    for colour in (
        (164, 62, 48),
        (46, 92, 150),
        (58, 122, 88),
        (212, 122, 48),
        (126, 46, 48),
        (156, 160, 160),
        (226, 224, 214),
        (44, 128, 136),
        (212, 172, 62),
        (74, 82, 104),
    )
)
LEGS = Paint((44, 104, 160), Stuff.STEEL)
LEGS_DARK = Paint((32, 74, 118), Stuff.STEEL)
BOOM = Paint((206, 70, 48), Stuff.STEEL)
HOUSE = Paint((232, 230, 222), Stuff.STEEL)
WARNING = Paint((232, 186, 48), Stuff.STEEL)
TYRE = Paint((42, 42, 44))
CONCRETE = Paint((190, 188, 180), Stuff.CONCRETE, 3.0)
NAVY = Paint((40, 62, 104), Stuff.HULL)
BOTTOM = Paint((152, 54, 44), Stuff.HULL)
SHIP_WHITE = Paint((238, 236, 228), Stuff.STEEL)
SHIP_DECK = Paint((122, 74, 60), Stuff.STEEL)


def container(s: Scene, colour: int, long: float = FORTY) -> None:
    """A container standing along u, its doors at one end."""
    paint = BOXES[colour % len(BOXES)]
    s.box((-long / 2, long / 2), (-WIDE / 2, WIDE / 2), (0.0, HIGH), paint, paint.toned(1.06))


def stack(s: Scene, rows: Sequence[int], seed: int, long: float = FORTY, gap: float = 0.28) -> None:
    """A block of containers side by side along v, each row as many high as `rows` says."""
    rng = random.Random(seed)
    for n, tiers in enumerate(rows):
        v = (n - (len(rows) - 1) / 2) * (WIDE + gap)
        for tier in range(tiers):
            with s.placed(rng.uniform(-0.06, 0.06), v, tier * (HIGH + 0.02)):
                if long == FORTY and rng.random() < 0.22:
                    for at in (-TWENTY / 2 - 0.04, TWENTY / 2 + 0.04):
                        with s.placed(at):
                            container(s, rng.randrange(len(BOXES)), TWENTY)
                else:
                    container(s, rng.randrange(len(BOXES)), long)


def gantry(
    s: Scene,
    reach: float,
    trolley: float,
    hung: float | None = 11.0,
    gauge: float = 15.0,
    colour: int = 1,
) -> None:
    """A ship-to-shore crane: its waterside legs at u = 0 and its landside ones `gauge` behind,
    12 m apart along v, sill beams on bogies, a portal 12 m up for the lorries to pass, twin
    girders 25 m up reaching `reach` metres out over the ship, stays from an A-frame 44 m high,
    the machinery house over the landside legs, stairs up one of them, and a trolley with its
    cabin `trolley` metres out, a container hanging `hung` metres up under it."""
    half, portal, girder = 6.2, 12.4, 25.4
    back = -gauge - 3.4
    for u in (0.0, -gauge):
        s.box((u - 0.55, u + 0.55), (-half - 2.2, half + 2.2), (1.15, 2.5), LEGS_DARK)
        for v in (-half - 1.5, -half + 1.3, half - 1.3, half + 1.5):
            s.box((u - 0.42, u + 0.42), (v - 1.1, v + 1.1), (0.45, 1.2), WARNING)
            for dv in (-0.6, 0.6):
                with s.placed(u, v + dv, 0.42, 90):
                    _wheel(s, 0.42)
        for v in (-half, half):
            s.box((u - 0.6, u + 0.6), (v - 0.55, v + 0.55), (2.5, girder), LEGS)
        s.box((u - 0.5, u + 0.5), (-half, half), (portal, portal + 1.3), LEGS)
        s.box((u - 0.55, u + 0.55), (-half - 0.5, half + 0.5), (girder, girder + 1.4), LEGS)
    for v in (-half, half):
        s.box((-gauge, 0.0), (v - 0.45, v + 0.45), (portal, portal + 1.3), LEGS)
        s.bar((-gauge, v, portal + 1.0), (-0.4, v, girder - 0.6), 0.55, LEGS)
    s.thing()
    for v in (-1.7, 1.7):
        s.box((back, 1.2), (v - 0.42, v + 0.42), (girder + 1.4, girder + 3.1), BOOM)
        s.box((1.2, reach), (v - 0.42, v + 0.42), (girder + 1.4, girder + 2.9), BOOM)
    for k in range(round((reach - back) / 3.4) + 1):
        u = min(reach - 0.3, back + 0.3 + 3.4 * k)
        s.box((u - 0.16, u + 0.16), (-1.4, 1.4), (girder + 2.2, girder + 2.6), BOOM.toned(0.8))
    s.box((reach - 0.5, reach + 0.1), (-2.1, 2.1), (girder + 1.4, girder + 2.9), WARNING)
    for v in (-2.35, 2.35):
        _railing(s, [(back, v), (reach, v)], girder + 2.9, 1.0, closed=False)
    # The A-frame and its stays.
    peak = (-3.0, 44.5)
    for v in (-half * 0.55, half * 0.55):
        s.bar((0.0, v * 1.75, girder + 1.4), (peak[0], v * 0.42, peak[1]), 0.8, LEGS)
        s.bar((-gauge, v * 1.5, girder + 1.4), (peak[0], v * 0.42, peak[1] - 0.6), 0.6, LEGS)
    s.box((peak[0] - 0.6, peak[0] + 0.6), (-1.9, 1.9), (peak[1] - 0.5, peak[1] + 0.5), LEGS)
    s.box((-2.1, -1.5), (-3.6, 3.6), (35.0, 35.6), LEGS)
    for v in (-1.6, 1.6):
        for u in (reach * 0.46, reach * 0.9):
            s.bar((peak[0], v * 0.9, peak[1]), (u, v, girder + 3.0), 0.22, LEGS)
        s.bar((peak[0], v * 0.9, peak[1]), (back + 1.2, v, girder + 3.1), 0.2, LEGS)
    with s.thin():
        ball(s, peak[0], 0.0, peak[1] + 1.0, 0.3, Paint((226, 60, 48)), 8)
    # The machinery house at the back of the girders.
    s.thing()
    s.box((back + 1.6, back + 9.6), (-2.9, 2.9), (girder + 3.1, girder + 7.0), HOUSE)
    s.box((back + 1.4, back + 9.8), (-3.1, 3.1), (girder + 7.0, girder + 7.2), HOUSE.toned(0.82))
    for side in (-1.0, 1.0):
        for u in (back + 3.2, back + 5.6, back + 8.0):
            s.face(
                [
                    (u - 0.8, side * 2.93, girder + 4.6),
                    (u + 0.8, side * 2.93, girder + 4.6),
                    (u + 0.8, side * 2.93, girder + 5.8),
                    (u - 0.8, side * 2.93, girder + 5.8),
                ],
                HOUSE.toned(0.55),
                (0, side, 0),
            )
    # Stairs zigzagging up a landside leg.
    flights = 8
    for k in range(flights):
        z0, z1 = 2.5 + (girder - 2.5) * k / flights, 2.5 + (girder - 2.5) * (k + 1) / flights
        a, b = (-gauge + 1.2, -gauge + 3.5) if k % 2 else (-gauge + 3.5, -gauge + 1.2)
        s.bar((a, half + 1.1, z0), (b, half + 1.1, z1), 0.7, HOUSE.toned(0.78), 0.14)
        s.box(
            (-gauge + 0.6, -gauge + 3.9),
            (half + 0.55, half + 1.65),
            (z1 - 0.08, z1),
            HOUSE.toned(0.7),
        )
        s.rope((a, half + 1.5, z0 + 1.0), (b, half + 1.5, z1 + 1.0), 0.07, IRON)
    s.bar(
        (-gauge + 3.8, half + 1.1, 2.5), (-gauge + 3.8, half + 1.1, girder), 0.16, HOUSE.toned(0.7)
    )
    # The trolley, its cabin and what it carries.
    s.box((trolley - 1.9, trolley + 1.9), (-2.3, 2.3), (girder + 0.55, girder + 1.35), WARNING)
    s.box((trolley - 4.3, trolley - 2.2), (1.4, 3.3), (girder - 1.7, girder + 0.6), HOUSE)
    for at, way in ((trolley - 2.17, 1.0), (trolley - 4.33, -1.0)):
        s.face(
            [
                (at, 1.55, girder - 1.5),
                (at, 3.15, girder - 1.5),
                (at, 3.15, girder + 0.2),
                (at, 1.55, girder + 0.2),
            ],
            GLASS,
            (way, 0, 0),
        )
    s.face(
        [
            (trolley - 4.1, 3.33, girder - 1.5),
            (trolley - 2.4, 3.33, girder - 1.5),
            (trolley - 2.4, 3.33, girder + 0.2),
            (trolley - 4.1, 3.33, girder + 0.2),
        ],
        GLASS,
        (0, 1, 0),
    )
    if hung is not None:
        top = hung + HIGH
        with s.placed(trolley, 0.0, hung, 90):
            container(s, colour)
        s.box(
            (trolley - 0.9, trolley + 0.9),
            (-FORTY / 2, FORTY / 2),
            (top + 0.1, top + 0.55),
            WARNING,
        )
        s.box(
            (trolley - 0.8, trolley + 0.8), (-1.6, 1.6), (top + 0.55, top + 1.2), WARNING.toned(0.8)
        )
        for du in (-0.7, 0.7):
            for dv in (-1.4, 1.4):
                s.rope((trolley + du, dv, top + 1.2), (trolley + du, dv, girder + 0.6), 0.09, WIRE)


def feeder_ship(s: Scene, bays: int = 4) -> None:
    """A container feeder 78 m long and 14 m across: a navy hull with a red bottom, a flared bow
    with a raised forecastle and its anchors, `bays` of containers five across stowed two to
    four high over the hatches with lashing bridges between, and aft a white deckhouse of five
    floors with its bridge wings, funnel, mast and orange lifeboat."""
    long, wide, deck = 78.0, 14.4, 4.3
    hull = Hull(long, wide, deck, (0.0, 2.3), 1.0, (0.8, 4.2), (0.86, 0.10, 2.0), (0.24, 1.9), 0.94)
    hull.sides(
        s,
        [(0.0, 0.2, BOTTOM), (0.2, 0.96, NAVY), (0.96, 1.0, Paint((232, 230, 222)))],
        Paint((198, 200, 196)),
    )
    hull.decked(s, SHIP_DECK)
    rng = random.Random(21)
    first = -18.6
    for bay in range(bays):
        u = first + bay * 12.95
        coaming = min(6.2, hull.point((u + FORTY + long / 2) / long, 0.8)[1] - 0.4)
        s.box(
            (u - 0.1, u + FORTY + 0.1),
            (-coaming, coaming),
            (deck, deck + 1.5),
            Paint((104, 108, 108), Stuff.STEEL),
        )
        heights = [rng.choice((2, 3, 3, 4)) for _ in range(5)]
        if bay == 1:
            heights = [3, 2, 1, 2, 3]
        ahead = hull.point((u + FORTY + long / 2) / long, 0.8)[1]
        for row, tiers in enumerate(heights):
            v = (row - 2) * 2.5
            if abs(v) + WIDE / 2 > ahead - 0.2:
                continue
            for tier in range(tiers):
                with s.placed(u + FORTY / 2, v, deck + 1.55 + tier * HIGH):
                    if rng.random() < 0.2:
                        for at in (-TWENTY / 2 - 0.04, TWENTY / 2 + 0.04):
                            with s.placed(at):
                                container(s, rng.randrange(len(BOXES)), TWENTY)
                    else:
                        container(s, rng.randrange(len(BOXES)))
        if bay == bays - 1:
            continue
        at = u + FORTY + 0.38
        reach = min(6.4, ahead - 0.3)
        for share in (-1.0, -0.34, 0.34, 1.0):
            v = reach * share
            s.bar((at, v, deck), (at, v, deck + 6.6), 0.3, Paint((176, 178, 174), Stuff.STEEL))
        for z in (deck + 4.1, deck + 6.6):
            s.box(
                (at - 0.25, at + 0.25),
                (-reach, reach),
                (z - 0.14, z),
                Paint((176, 178, 174), Stuff.STEEL),
            )
    # The deckhouse.
    back, front = -33.4, -20.2
    floors = 5
    for k in range(floors):
        inset = 0.0 if k < 2 else 0.5
        z = deck + 0.1 + k * 2.7
        s.box(
            (back + inset, front - inset * 0.4),
            (-6.0 + inset, 6.0 - inset),
            (z, z + 2.7),
            SHIP_WHITE,
        )
        s.box(
            (back + inset - 0.35, front - inset * 0.4 + 0.2),
            (-6.3 + inset, 6.3 - inset),
            (z + 2.6, z + 2.76),
            SHIP_WHITE.toned(0.8),
        )
        for side in (-1.0, 1.0):
            at = side * (6.03 - inset)
            for n in range(6):
                u = back + 1.7 + n * 2.0
                s.face(
                    [
                        (u - 0.36, at, z + 1.15),
                        (u + 0.36, at, z + 1.15),
                        (u + 0.36, at, z + 1.85),
                        (u - 0.36, at, z + 1.85),
                    ],
                    GLASS,
                    (0, side, 0),
                )
        for at, way in ((front - inset * 0.4 + 0.03, 1.0), (back + inset - 0.03, -1.0)):
            for n in range(5):
                v = (n - 2) * 2.1
                s.face(
                    [
                        (at, v - 0.36, z + 1.15),
                        (at, v + 0.36, z + 1.15),
                        (at, v + 0.36, z + 1.85),
                        (at, v - 0.36, z + 1.85),
                    ],
                    GLASS,
                    (way, 0, 0),
                )
    bridge = deck + 0.1 + floors * 2.7
    s.thing()
    s.box((front - 5.6, front + 0.5), (-5.4, 5.4), (bridge, bridge + 2.8), SHIP_WHITE)
    s.box((front - 3.4, front + 0.3), (-7.7, 7.7), (bridge, bridge + 1.2), SHIP_WHITE)
    s.face(
        [
            (front + 0.53, -5.2, bridge + 1.2),
            (front + 0.53, 5.2, bridge + 1.2),
            (front + 0.53, 5.2, bridge + 2.3),
            (front + 0.53, -5.2, bridge + 2.3),
        ],
        Paint((206, 210, 208), Stuff.WINDOW, 9, 1),
        (1, 0, 0),
    )
    for side in (-1.0, 1.0):
        at = side * 5.43
        s.face(
            [
                (front - 5.2, at, bridge + 1.2),
                (front + 0.3, at, bridge + 1.2),
                (front + 0.3, at, bridge + 2.3),
                (front - 5.2, at, bridge + 2.3),
            ],
            Paint((206, 210, 208), Stuff.WINDOW, 5, 1),
            (0, side, 0),
        )
    s.box(
        (front - 5.9, front + 0.9),
        (-5.7, 5.7),
        (bridge + 2.8, bridge + 3.0),
        SHIP_WHITE.toned(0.86),
    )
    s.bar((front - 2.6, 0.0, bridge + 3.0), (front - 2.9, 0.0, bridge + 9.0), 0.4, SHIP_WHITE)
    s.box((front - 3.4, front - 2.0), (-1.9, 1.9), (bridge + 5.6, bridge + 5.9), SHIP_WHITE)
    s.box((front - 2.5, front - 2.2), (-1.5, 1.5), (bridge + 6.6, bridge + 7.0), HOUSE)
    ball(s, front - 4.4, 3.4, bridge + 3.8, 0.8, SHIP_WHITE, 10)
    s.box((back + 1.4, back + 5.6), (-2.1, 2.1), (bridge, bridge + 4.6), NAVY)
    s.box(
        (back + 1.36, back + 5.64),
        (-2.14, 2.14),
        (bridge + 2.2, bridge + 3.5),
        Paint((226, 132, 48), Stuff.STEEL),
    )
    for v in (-0.8, 0.8):
        s.lathe(
            [(bridge + 4.6, 0.42), (bridge + 5.9, 0.38)],
            Paint((48, 46, 48)),
            at=(back + 3.2, v),
            sides=10,
        )
    # The lifeboat on its slip over the stern and the gear on the forecastle.
    for v in (-1.5, 1.5):
        s.bar(
            (back - 0.2, v + 3.2, deck + 8.8), (back - 4.4, v + 3.2, deck + 4.6), 0.24, SHIP_WHITE
        )
    with s.placed(back - 2.2, 3.2, deck + 7.6, 180, lean=-38):
        _capsule(s, 6.0, 1.25, Paint((234, 104, 40)))
    fore = hull.sheer_at(0.93)
    for v in (-1.8, 1.8):
        s.box(
            (29.0, 31.0), (v - 0.7, v + 0.7), (fore, fore + 1.2), Paint((86, 110, 100), Stuff.STEEL)
        )
    s.bar((32.2, 0.0, fore), (32.2, 0.0, fore + 7.0), 0.3, SHIP_WHITE)
    s.box((31.8, 32.6), (-0.9, 0.9), (fore + 5.6, fore + 5.8), SHIP_WHITE)
    _railing(s, [(34.6, -1.6), (33.0, -3.4), (30.0, -5.1)], fore + 0.9, 0.9, closed=False)
    _railing(s, [(34.6, 1.6), (33.0, 3.4), (30.0, 5.1)], fore + 0.9, 0.9, closed=False)
    for side in (-1.0, 1.0):
        u, v, z = hull.point(0.90, 0.72)
        s.box((u - 0.5, u + 0.5), (side * v - 0.2, side * v + 0.2), (z - 0.9, z + 0.4), IRON)


def _capsule(s: Scene, long: float, half: float, paint: Paint) -> None:
    """A closed boat with round ends."""
    ring = [(math.cos(2 * math.pi * k / 10), math.sin(2 * math.pi * k / 10)) for k in range(11)]
    sections = []
    for t, r in (
        (0.0, 0.05),
        (0.06, 0.5),
        (0.2, 0.9),
        (0.5, 1.0),
        (0.8, 0.9),
        (0.94, 0.5),
        (1.0, 0.05),
    ):
        sections.append([(-long / 2 + long * t, half * r * c, half * r * z) for c, z in ring])
    s.skin(sections, paint, (0.0, 0.0))


def straddle_carrier(s: Scene, colour: int | None = 2) -> None:
    """A straddle carrier: a tall frame on two rows of wheels with its engine and cabin on top,
    carrying a container between its legs along u."""
    frame = Paint((226, 170, 44), Stuff.STEEL)
    half, wide, top = 4.6, 2.15, 9.2
    for side in (-1.0, 1.0):
        v = side * wide
        s.box((-half, half), (v - 0.3, v + 0.3), (1.0, 1.6), frame)
        for u in (-3.6, -1.2, 1.2, 3.6):
            with s.placed(u, v, 0.68):
                _wheel(s, 0.68)
        for u in (-half + 0.4, half - 0.4):
            s.box((u - 0.28, u + 0.28), (v - 0.25, v + 0.25), (1.6, top), frame)
        s.box((-half, half), (v - 0.28, v + 0.28), (top - 0.6, top), frame)
        s.bar((-half + 0.5, v, 1.7), (half - 0.5, v, top - 0.8), 0.18, frame)
    for u in (-half + 0.4, half - 0.4):
        s.box((u - 0.3, u + 0.3), (-wide, wide), (top - 0.6, top), frame)
    s.box((-2.6, 1.6), (-1.5, 1.5), (top, top + 1.5), HOUSE)
    s.box((half - 0.6, half + 1.0), (0.4, 2.2), (top - 2.5, top - 0.6), HOUSE)
    s.face(
        [
            (half + 1.03, 0.5, top - 2.1),
            (half + 1.03, 2.1, top - 2.1),
            (half + 1.03, 2.1, top - 0.9),
            (half + 1.03, 0.5, top - 0.9),
        ],
        GLASS,
        (1, 0, 0),
    )
    s.face(
        [
            (half - 0.4, 2.23, top - 2.1),
            (half + 0.8, 2.23, top - 2.1),
            (half + 0.8, 2.23, top - 0.9),
            (half - 0.4, 2.23, top - 0.9),
        ],
        GLASS,
        (0, 1, 0),
    )
    s.box((-3.4, 3.4), (-0.9, 0.9), (5.3, 5.7), WARNING)
    for u in (-2.6, 2.6):
        for v in (-0.6, 0.6):
            s.rope((u, v, 5.7), (u, v, top - 0.3), 0.08, WIRE)
    if colour is not None:
        with s.placed(0.0, 0.0, 2.65):
            container(s, colour)


def lorry(s: Scene, colour: int | None, cab: Paint) -> None:
    """A terminal lorry with a container on its trailer, driving along u."""
    chassis = Paint((62, 64, 68), Stuff.STEEL)
    s.box((-8.4, 5.6), (-0.55, 0.55), (0.95, 1.25), chassis)
    s.box((-8.6, 4.2), (-1.15, 1.15), (1.25, 1.42), chassis)
    for u in (-7.4, -6.2, -5.0, 2.0, 3.3, 6.4):
        for side in (-0.95, 0.95):
            with s.placed(u, side, 0.5):
                _wheel(s, 0.5)
    s.box((5.2, 7.5), (-1.2, 1.2), (0.7, 1.5), cab.toned(0.8))
    s.box((5.2, 7.3), (-1.2, 1.2), (1.5, 3.2), cab)
    s.face(
        [(7.33, -1.05, 1.9), (7.33, 1.05, 1.9), (7.33, 1.05, 2.95), (7.33, -1.05, 2.95)],
        GLASS,
        (1, 0, 0),
    )
    for side in (-1.0, 1.0):
        s.face(
            [
                (5.7, side * 1.23, 1.95),
                (6.9, side * 1.23, 1.95),
                (6.9, side * 1.23, 2.9),
                (5.7, side * 1.23, 2.9),
            ],
            GLASS,
            (0, side, 0),
        )
    s.box((5.3, 7.1), (-1.1, 1.1), (3.2, 3.36), cab.toned(1.1))
    if colour is not None:
        with s.placed(-2.1, 0.0, 1.42):
            container(s, colour)


def light_mast(s: Scene, high: float = 24.0) -> None:
    """A tall mast with a crown of floodlights."""
    steel = Paint((176, 180, 180), Stuff.STEEL)
    s.box((-0.7, 0.7), (-0.7, 0.7), (0.0, 0.5), CONCRETE)
    s.lathe([(0.5, 0.32), (high, 0.14)], steel, sides=8)
    s.lathe([(high - 0.3, 1.1), (high, 1.1)], steel.toned(0.8), steel, sides=10)
    for k in range(6):
        a = math.radians(60 * k + 20)
        c, n = math.cos(a), math.sin(a)
        with s.placed(1.3 * c, 1.3 * n, high - 0.2, 60 * k + 20):
            s.box((-0.2, 0.25), (-0.4, 0.4), (-0.5, 0.35), Paint((72, 76, 80)))
            s.face(
                [(0.28, -0.34, -0.44), (0.28, 0.34, -0.44), (0.28, 0.34, 0.3), (0.28, -0.34, 0.3)],
                Paint((252, 246, 214)),
                (1, 0, -0.2),
            )


def control_tower(s: Scene) -> None:
    """The harbour's control tower: a slim shaft of pale concrete with a lift and stairs, a ring of
    raked glass at its top under a wide roof, radars and aerials turning over it, and a low
    office at its foot."""
    pale = Paint((226, 224, 214), Stuff.CONCRETE, 2.7)
    s.box((-5.6, 5.6), (-3.8, 3.8), (0.0, 3.9), pale)
    for number, wall in enumerate(walls_of(s, 5.6, 3.8)):
        wall.patch(
            (0.5, wall.long - 0.5),
            (1.5, 3.0),
            Paint((190, 198, 200), Stuff.WINDOW, round(wall.long / 1.4), 1),
            0.05,
        )
        if number == 0:
            wall.patch((4.6, 6.4), (0.0, 2.8), GLASS, 0.08)
            wall.block((4.0, 7.0), (2.9, 3.1), 1.4, Paint((206, 70, 48), Stuff.STEEL))
    s.box((-5.9, 5.9), (-4.1, 4.1), (3.9, 4.2), pale.toned(0.85))
    s.box((-4.4, -2.2), (-2.4, 0.2), (4.2, 5.3), HOUSE.toned(0.85))
    s.thing()
    s.lathe([(4.0, 1.75), (20.2, 1.55)], pale, sides=16)
    for z in (7.0, 10.5, 14.0, 17.5):
        s.lathe([(z, 1.76), (z + 0.2, 1.75)], pale.toned(0.78), sides=16)
    s.thing()
    s.lathe([(19.4, 1.6), (20.6, 3.9), (21.0, 3.9)], pale.toned(0.94), sides=16)
    s.lathe([(21.0, 3.75), (23.4, 4.35)], Paint((206, 214, 214), Stuff.WINDOW, 1, 1), sides=16)
    s.lathe(
        [(23.4, 4.8), (23.9, 4.8), (24.3, 2.4)],
        Paint((206, 70, 48), Stuff.STEEL),
        Paint((206, 70, 48), Stuff.STEEL),
        sides=16,
    )
    s.lathe([(24.3, 0.9), (25.4, 0.9)], HOUSE, HOUSE, sides=10)
    s.bar((0.0, 0.0, 25.4), (0.0, 0.0, 28.6), 0.22, HOUSE)
    with s.placed(0.0, 0.0, 26.7, 34):
        s.box((-0.14, 0.14), (-2.0, 2.0), (0.0, 0.5), HOUSE)
    for u, v, high in ((1.4, 1.1, 3.6), (-1.5, 0.8, 2.7)):
        s.rope((u, v, 24.2), (u, v, 24.2 + high), 0.12, IRON)


def gatehouse(s: Scene) -> None:
    """The gate's booth between its barriers, along u."""
    s.box((-1.8, 1.8), (-1.2, 1.2), (0.0, 0.9), HOUSE)
    for number, wall in enumerate(walls_of(s, 1.75, 1.15)):
        wall.patch(
            (0.0, wall.long),
            (0.9, 2.3),
            Paint((206, 214, 214), Stuff.WINDOW, 4 if number % 2 == 0 else 2, 1),
            0.05,
        )
    s.box((-2.2, 2.2), (-1.6, 1.6), (2.3, 2.6), Paint((206, 70, 48), Stuff.STEEL))
    for side in (-1.0, 1.0):
        s.box((2.5, 3.0), (side * 1.6 - 0.25, side * 1.6 + 0.25), (0.0, 1.1), WARNING)
        stripes = (Paint((214, 58, 46)), Paint((240, 238, 230)))
        for k in range(4):
            s.box(
                (2.65, 2.85),
                tuple(sorted((side * (1.8 + 0.6 * k), side * (2.4 + 0.6 * k)))),
                (0.95, 1.15),
                stripes[k % 2],
            )  # type: ignore[arg-type]


def van(s: Scene, paint: Paint) -> None:
    """A small van or car of the port's."""
    s.box((-2.1, 2.1), (-0.9, 0.9), (0.4, 1.15), paint)
    s.box((-1.9, 0.9), (-0.82, 0.82), (1.15, 1.85), paint)
    for side in (-1.0, 1.0):
        s.face(
            [
                (-0.5, side * 0.85, 1.2),
                (0.8, side * 0.85, 1.2),
                (0.6, side * 0.85, 1.75),
                (-0.5, side * 0.85, 1.75),
            ],
            GLASS,
            (0, side, 0),
        )
        for u in (-1.35, 1.35):
            with s.placed(u, side * 0.85, 0.36):
                _wheel(s, 0.36)
    s.face(
        [(0.93, -0.75, 1.2), (0.93, 0.75, 1.2), (0.93, 0.75, 1.78), (0.93, -0.75, 1.78)],
        GLASS,
        (1, 0, 0),
    )


def big_bollard(s: Scene) -> None:
    """A bollard for big ships, its head painted yellow."""
    s.lathe([(0.0, 0.62), (0.16, 0.58), (0.7, 0.36)], IRON, sides=10)
    s.lathe([(0.7, 0.6), (1.0, 0.58), (1.1, 0.3)], WARNING, WARNING, sides=10)
