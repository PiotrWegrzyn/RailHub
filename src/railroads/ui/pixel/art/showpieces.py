"""Big and mega clock makers, mirror makers and steel mills, each drawn as a building of its own:
a clock manufactory with a domed clock tower and a great Gothic clock works whose tower rises over
everything round it, halls of mirrors under a glass dome, and steelworks of blast furnaces and
converters throwing fire."""

import math
import random
from itertools import pairwise

from railroads.ui.pixel.art import grounds
from railroads.ui.pixel.art.arms_and_rails import (
    _block,
    _face,
    _straight,
)
from railroads.ui.pixel.art.clocks_and_yard import (
    CLOCK_COPPER,
    CLOCK_DARK,
    CLOCK_GILT,
    CLOCK_GILT_DARK,
    CLOCK_GILT_LIGHT,
    CLOCK_GLASS,
    CLOCK_PLINTH,
    CLOCK_SASH,
    Facet,
    Ground,
    Side,
    _clock_arc,
    _clock_arch,
    _clock_ashlar,
    _clock_cart,
    _clock_dial,
    _clock_dome,
    _clock_lamp,
    _clock_on,
    _clock_opening,
    _clock_prism,
    _clock_ring,
    _clock_rooflight,
    _clock_spire,
    _clock_window,
    _cy_frame,
    _cy_gable,
    _cy_person,
    _cy_shadow,
    _cy_wheel,
    _mirror_carried,
    _mirror_crate,
    _mirror_flash,
    _mirror_framed,
    _mirror_rack,
)
from railroads.ui.pixel.art.homes import (
    Face,
    Frame,
    Slope,
    Wall,
    _casement,
    _hall,
    _ledge,
    _pane,
    _rod,
    _roof_plane,
    _shadow,
    _steps,
)
from railroads.ui.pixel.art.industry import (
    STEEL_COKE,
    STEEL_LIME,
    STEEL_ORE,
    _door,
    _footing,
    _ring,
    _roof_rows,
    _steel_bessemer,
    _steel_bins,
    _steel_cooling_bed,
    _steel_dust_catcher,
    _steel_flat,
    _steel_furnace,
    _steel_hopper,
    _steel_hot_blast,
    _steel_hot_car,
    _steel_incline,
    _steel_ingots,
    _steel_shed,
    _steel_siding,
    _steel_slag,
    _steel_stack,
    _steel_stock,
    _steel_stove,
    _steel_teeming,
    _steel_trestle,
    _tall_chimney,
)
from railroads.ui.pixel.art.painter import (
    RGB,
    SLATE,
    Painter,
    Point,
    Sprite,
    Top,
    shade,
)
from railroads.ui.pixel.art.parts import (
    METRE,
    _band,
    _bands,
    _bar,
    _iso,
    _on_wall,
    _patch,
    _plinth,
    _turned,
)

MIRROR_WALL: RGB = (234, 228, 216)
GILT: RGB = (214, 170, 60)
MIRROR: RGB = (176, 214, 238)
GLINT: RGB = (252, 254, 255)
GLASSHOUSE: RGB = (196, 226, 240)


def _show_ground(
    p: Painter,
    foot: Top,
    surface: str,
    reach: tuple[float, float, float],
    kerb: bool = False,
    seed: int = 0,
) -> None:
    """Lays `surface` round a block's foot, drawn before the block: `reach` gives how far it runs
    out past the lit wall, past the shaded wall and past the two back walls."""
    left, front, right, _ = foot
    lit, shaded, back = reach
    length, depth = front[0] - left[0], right[0] - front[0]
    corners = [(-back, -lit), (length + shaded, -lit), (length + shaded, depth + back)]
    corners.append((-back, depth + back))
    grounds.lay(p, [_iso(*left, u, v) for u, v in corners], surface, kerb=kerb, seed=seed)


M = METRE

GRAND_STONE: RGB = (224, 196, 144)
GRAND_DRESSED: RGB = (238, 222, 184)
GRAND_RUSTIC: RGB = (206, 176, 124)
GRAND_GREEN: RGB = (38, 84, 58)
GRAND_SLATE: RGB = (76, 82, 96)

# The big clock maker's hall (u0, u1, v0, v1), its walls' height and roof's rise, the clock tower
# before its middle, and where its floors begin.
BIG_HALL: Ground = (2.0, 30.0, 7.0, 17.0)
BIG_HIGH, BIG_RISE = 11.4, 4.0
BIG_TOWER: Ground = (13.4, 18.6, 2.4, 7.0)
BIG_FLOORS = (0.0, 4.0, 7.6)

GOTHIC_STONE: RGB = (226, 200, 150)
GOTHIC_DRESSED: RGB = (240, 224, 186)
GOTHIC_SHADE: RGB = (176, 148, 104)
GOTHIC_IRON: RGB = (60, 68, 86)
GOTHIC_SLATE: RGB = (70, 78, 96)
GOTHIC_BLUE: RGB = (34, 52, 96)
GOTHIC_LEAD: RGB = (118, 128, 140)

# The mega clock maker's tower and hall (u0, u1, v0, v1), the hall's walls' height and roof's
# rise, the tops of the tower's shaft, clock stage and belfry and the point of its spire, and how
# wide its corner shafts are.
MEGA_TOWER: Ground = (3.0, 12.0, 4.0, 13.0)
MEGA_HALL: Ground = (12.0, 46.0, 6.0, 18.0)
MEGA_WALL, MEGA_RISE = 12.6, 7.2
MEGA_SHAFT, MEGA_STAGE, MEGA_BELFRY, MEGA_SPIRE = 40.0, 54.0, 61.6, 77.0
MEGA_CORNER = 1.3


def _clock_balusters(
    p: Painter, face: Side, s0: float, s1: float, z: float, high: float, stone: RGB
) -> None:
    """A stone balustrade along a wall from `s0` to `s1`, standing `z` up: a plinth, turned
    balusters and a capping rail."""
    _ledge(p, face, s0, s1, z + 0.18, 0.2, 0.18, stone)
    s = s0 + 0.18
    while s < s1 - 0.1:
        _rod(p, face, (s, z + 0.18), (s, z + high - 0.16), 0.1, shade(stone, 0.92), 0.12)
        x, y = face.at(s, z + high * 0.45, 0.12)
        p.blob(x - 0.09 * M, y - 0.12 * M, x + 0.09 * M, y + 0.12 * M, face.tone(stone))
        s += 0.3
    _ledge(p, face, s0, s1, z + high, 0.24, 0.16, stone)


def _clock_obelisk(
    p: Painter, f: Frame, u: float, v: float, z: float, tall: float, stone: RGB
) -> None:
    """A stone pinnacle on a little plinth at (u, v, z): a tapering shaft with a gilt ball."""
    _block(
        p, f, _straight(u, v, z), (-0.32, 0.32), (-0.32, 0.32), (0, 0.45), stone, shade(stone, 1.08)
    )
    foot = z + 0.45
    reach = 0.22
    apex = (u, v, foot + tall)
    corners = [
        (u - reach, v - reach, foot),
        (u + reach, v - reach, foot),
        (u + reach, v + reach, foot),
    ]
    _face(p, f, [corners[0], corners[1], apex], stone)
    _face(p, f, [corners[1], corners[2], apex], stone)
    x, y = f.at(u, v, foot + tall + 0.12)
    p.blob(x - 0.2 * M, y - 0.2 * M, x + 0.2 * M, y + 0.2 * M, CLOCK_GILT)
    p.blob(x - 0.14 * M, y - 0.15 * M, x - 0.02 * M, y - 0.03 * M, CLOCK_GILT_LIGHT)


def _clock_rustic(
    p: Painter,
    face: Side,
    width: float,
    z0: float,
    z1: float,
    stone: RGB,
    rng: random.Random,
    course: float = 0.5,
) -> None:
    """Banded rustication on a wall's ground storey from `z0` to `z1`: deep channelled joints
    between long courses of stone, each course a touch lighter or darker."""
    z = z0
    while z < z1 - 0.1:
        top = min(z + course, z1)
        _pane(p, face, 0, width, z + 0.04, top - 0.04, stone, k=rng.choice((0.95, 1.0, 1.04)))
        _rod(p, face, (0, top), (width, top), 0.08, shade(stone, 0.62))
        _rod(p, face, (0, top - 0.07), (width, top - 0.07), 0.03, shade(stone, 1.12))
        z = top


def _big_hall(p: Painter, f: Frame, rng: random.Random) -> None:
    """The workshop hall: three storeys of honey ashlar over a rusticated ground floor, string
    courses and a dentilled cornice, round-arched windows below and tall sashes above lighting
    the benches all along it, a slate roof with a row of roof lights and green copper cresting."""
    u0, u1, v0, v1 = BIG_HALL
    long, deep = u1 - u0, v1 - v0
    lit, side = _hall(p, f, BIG_HALL, 0, BIG_HIGH, GRAND_STONE, None)
    tu0, tu1 = BIG_TOWER[0] - u0, BIG_TOWER[1] - u0
    for face, width in ((lit, long), (side, deep)):
        _pane(p, face, 0, width, 0, 0.5, CLOCK_PLINTH)
        _clock_rustic(p, face, width, 0.5, BIG_FLOORS[1], GRAND_RUSTIC, rng)
        _clock_ashlar(
            p,
            face,
            width,
            BIG_FLOORS[1],
            BIG_HIGH - 0.6,
            rng,
            GRAND_STONE,
            course=0.42,
            quoins=GRAND_DRESSED,
        )
        _ledge(p, face, -0.05, width + 0.05, BIG_FLOORS[1] + 0.1, 0.18, 0.22, GRAND_DRESSED)
        _ledge(p, face, -0.05, width + 0.05, BIG_FLOORS[2] + 0.05, 0.12, 0.14, GRAND_DRESSED)
        _pane(p, face, 0, width, BIG_HIGH - 0.6, BIG_HIGH, GRAND_DRESSED)
        bays = max(3, round(width / 2.6))
        step = width / bays
        for k in range(bays):
            s = step * (k + 0.5)
            if face.lit and tu0 - 0.6 < s < tu1 + 0.6:
                continue
            _clock_window(p, face, s - 0.55, s + 0.55, 1.1, 3.4, surround=GRAND_DRESSED)
            _casement(
                p,
                face,
                s,
                BIG_FLOORS[1] + 0.55,
                BIG_FLOORS[2] - 0.45,
                1.15,
                GRAND_STONE,
                CLOCK_SASH,
                glass=CLOCK_GLASS,
                bars="sash",
                surround=GRAND_DRESSED,
            )
            _casement(
                p,
                face,
                s,
                BIG_FLOORS[2] + 0.5,
                BIG_HIGH - 0.95,
                1.15,
                GRAND_STONE,
                CLOCK_SASH,
                glass=CLOCK_GLASS,
                bars="sash",
                surround=GRAND_DRESSED,
            )
        s = 0.25
        while s < width - 0.1:
            _pane(p, face, s, s + 0.14, BIG_HIGH - 0.5, BIG_HIGH - 0.32, GRAND_DRESSED, 0.12, 0.92)
            s += 0.32
        _ledge(p, face, -0.2, width + 0.2, BIG_HIGH + 0.05, 0.36, 0.22, GRAND_DRESSED)
    _shadow(p, lit, 0, long, BIG_HIGH - 0.5, BIG_HIGH, 0.25)

    def gable(wall: Wall) -> None:
        face = wall.face
        cs = wall.width / 2
        cz = wall.base + (wall.apex - wall.base) * 0.38
        p.polygon(_clock_on(face, _clock_ring(cs, cz, 0.95), 0.0), face.tone(GRAND_DRESSED))
        p.polygon(_clock_on(face, _clock_ring(cs, cz, 0.72), 0.01), face.tone(CLOCK_GLASS))
        p.polygon(
            _clock_on(face, _clock_arc(cs, cz, 0.3, 0.68, 110, 170), 0.02),
            face.tone(shade(CLOCK_GLASS, 1.5)),
        )
        for t in (0, 45, 90, 135):
            a = math.radians(t)
            _rod(
                p,
                face,
                (cs - 0.72 * math.cos(a), cz - 0.72 * math.sin(a)),
                (cs + 0.72 * math.cos(a), cz + 0.72 * math.sin(a)),
                0.05,
                CLOCK_SASH,
                0.02,
            )

    front, _ = _cy_gable(
        p,
        f,
        BIG_HALL,
        BIG_HIGH + 0.05,
        BIG_RISE,
        GRAND_SLATE,
        GRAND_STONE,
        rng,
        dress=gable,
        barge=GRAND_DRESSED,
        eave=0.45,
        verge=0.25,
    )
    for a in (2.2, 5.2, 8.2, 11.2, 19.2, 22.2, 25.2):
        _clock_rooflight(p, f, front, a, 2.2)
    ridge = BIG_HIGH + 0.05 + BIG_RISE
    vm = (v0 + v1) / 2
    _bar(
        p,
        f.at(u0 - 0.2, vm, ridge + 0.1),
        f.at(u1 + 0.2, vm, ridge + 0.1),
        0.12 * M,
        shade(CLOCK_COPPER, 0.8),
    )
    u = u0
    while u <= u1 + 0.1:
        _bar(p, f.at(u, vm, ridge + 0.1), f.at(u, vm, ridge + 0.75), 0.07 * M, CLOCK_COPPER)
        x, y = f.at(u, vm, ridge + 0.82)
        p.blob(x - 0.09 * M, y - 0.09 * M, x + 0.09 * M, y + 0.09 * M, shade(CLOCK_COPPER, 1.2))
        u += 0.9
    _bar(
        p,
        f.at(u0 - 0.2, vm, ridge + 0.55),
        f.at(u1 + 0.2, vm, ridge + 0.55),
        0.06 * M,
        CLOCK_COPPER,
    )


def _big_tower(p: Painter, f: Frame, rng: random.Random) -> None:
    """The clock tower before the hall's middle: a rusticated foot with the great arched
    doorway, an arched window over it on a balconette and a round one over that, a clock stage
    with pilastered corners and a gilt-rimmed dial in a stone roundel on both faces, a cornice
    and balustrade with stone pinnacles at the corners, an arcaded octagonal drum, a gilded dome
    and a lantern with a gilt finial."""
    u0, u1, v0, v1 = BIG_TOWER
    wide, deep = u1 - u0, v1 - v0
    body = BIG_HIGH + 4.0
    lit, side = _hall(p, f, BIG_TOWER, 0, body, GRAND_STONE, None)
    for face, width in ((lit, wide), (side, deep)):
        _pane(p, face, 0, width, 0, 0.5, CLOCK_PLINTH)
        _clock_rustic(p, face, width, 0.5, BIG_FLOORS[1], GRAND_RUSTIC, rng)
        _clock_ashlar(
            p, face, width, BIG_FLOORS[1], body, rng, GRAND_STONE, course=0.42, quoins=GRAND_DRESSED
        )
        _ledge(p, face, -0.08, width + 0.08, BIG_FLOORS[1] + 0.1, 0.22, 0.24, GRAND_DRESSED)
        _ledge(p, face, -0.08, width + 0.08, BIG_FLOORS[2] + 0.05, 0.16, 0.16, GRAND_DRESSED)
    door = wide / 2
    _clock_window(
        p,
        lit,
        door - 1.0,
        door + 1.0,
        0.0,
        3.7,
        surround=GRAND_DRESSED,
        glass=shade(CLOCK_GLASS, 1.1),
    )
    _pane(p, lit, door - 0.92, door + 0.92, 0.0, 2.65, GRAND_GREEN, 0.01)
    for z0, z1 in ((0.2, 1.2), (1.4, 2.45)):
        for a, b in ((door - 0.8, door - 0.1), (door + 0.1, door + 0.8)):
            _pane(p, lit, a, b, z0, z1, GRAND_GREEN, 0.02, 0.8)
    _rod(p, lit, (door, 0.0), (door, 2.65), 0.05, shade(GRAND_GREEN, 0.6), 0.02)
    _casement(
        p,
        lit,
        door,
        BIG_FLOORS[1] + 0.5,
        BIG_FLOORS[2] - 0.3,
        1.4,
        GRAND_STONE,
        CLOCK_SASH,
        glass=CLOCK_GLASS,
        bars="sash",
        surround=GRAND_DRESSED,
    )
    _clock_balusters(p, lit, door - 1.2, door + 1.2, BIG_FLOORS[1] + 0.1, 0.8, GRAND_DRESSED)
    p.polygon(_clock_on(lit, _clock_ring(door, BIG_FLOORS[2] + 1.9, 0.85)), lit.tone(GRAND_DRESSED))
    p.polygon(
        _clock_on(lit, _clock_ring(door, BIG_FLOORS[2] + 1.9, 0.62), 0.01), lit.tone(CLOCK_GLASS)
    )
    p.polygon(
        _clock_on(lit, _clock_arc(door, BIG_FLOORS[2] + 1.9, 0.25, 0.58, 110, 170), 0.02),
        lit.tone(shade(CLOCK_GLASS, 1.5)),
    )
    _casement(
        p,
        side,
        deep / 2,
        BIG_FLOORS[1] + 0.6,
        BIG_FLOORS[2] - 0.4,
        1.0,
        GRAND_STONE,
        CLOCK_SASH,
        glass=CLOCK_GLASS,
        bars="sash",
        surround=GRAND_DRESSED,
    )
    _casement(
        p,
        side,
        deep / 2,
        BIG_FLOORS[2] + 0.6,
        BIG_HIGH - 0.9,
        1.0,
        GRAND_STONE,
        CLOCK_SASH,
        glass=CLOCK_GLASS,
        bars="sash",
        surround=GRAND_DRESSED,
    )
    for face, width in ((lit, wide), (side, deep)):
        _ledge(p, face, -0.08, width + 0.08, BIG_HIGH + 0.05, 0.2, 0.22, GRAND_DRESSED)
        _clock_window(
            p,
            face,
            width / 2 - 0.45,
            width / 2 + 0.45,
            BIG_HIGH + 0.8,
            body - 0.6,
            surround=GRAND_DRESSED,
        )
    _ledge(p, lit, -0.12, wide + 0.12, body, 0.22, 0.3, GRAND_DRESSED)
    _ledge(p, side, -0.12, deep + 0.12, body, 0.22, 0.3, GRAND_DRESSED)
    stage = body + 4.8
    lit, side = _hall(p, f, BIG_TOWER, body, stage, GRAND_STONE, None)
    for face, width in ((lit, wide), (side, deep)):
        _clock_ashlar(p, face, width, body, stage, rng, GRAND_STONE, course=0.42, quoins=None)
        for s0, s1 in ((0, 0.55), (width - 0.55, width)):
            _pane(p, face, s0, s1, body, stage, GRAND_DRESSED, 0.06)
            _rod(
                p,
                face,
                (s0 + 0.08, body + 0.2),
                (s0 + 0.08, stage - 0.2),
                0.05,
                shade(GRAND_DRESSED, 0.85),
                0.07,
            )
        cz = (body + stage) / 2 + 0.1
        cs = width / 2
        p.polygon(_clock_on(face, _clock_ring(cs, cz, 2.0), 0.02), face.tone(GRAND_DRESSED))
        p.polygon(
            _clock_on(face, _clock_arc(cs, cz, 1.9, 2.0, 0, 360), 0.03),
            face.tone(shade(GRAND_DRESSED, 0.8)),
        )
        _clock_dial(p, face, cs, cz, 1.62, 0.05, time=(10, 8))
    _ledge(p, lit, -0.3, wide + 0.3, stage + 0.35, 0.45, 0.5, GRAND_DRESSED)
    _ledge(p, side, -0.3, deep + 0.3, stage + 0.35, 0.45, 0.5, GRAND_DRESSED)
    top = stage + 0.35
    _hall(
        p,
        f,
        (u0 - 0.3, u1 + 0.3, v0 - 0.3, v1 + 0.3),
        stage,
        top,
        GRAND_DRESSED,
        shade(GRAND_DRESSED, 1.06),
    )
    uc, vc = (u0 + u1) / 2, (v0 + v1) / 2
    drum_half = 1.75
    drum_top = top + 2.9

    def drum(facet: Facet, width: float) -> None:
        _pane(p, facet, 0, 0.18, top, drum_top, GRAND_DRESSED, 0.02)
        opening = _clock_arch(width * 0.28, width * 0.72, top + 0.6, drum_top - 0.55, False)
        p.polygon(_clock_on(facet, opening, 0.01), facet.tone(CLOCK_DARK))
        p.polygon(
            _clock_on(
                facet,
                [
                    (width * 0.3, top + 0.7),
                    (width * 0.45, top + 0.7),
                    (width * 0.45, drum_top - 0.9),
                    (width * 0.3, drum_top - 1.1),
                ],
                0.02,
            ),
            facet.tone(shade(CLOCK_GLASS, 1.3)),
        )

    for face, width in (
        (Face(f, u0 - 0.3, v0 - 0.3, True), wide + 0.6),
        (Face(f, u1 + 0.3, v0 - 0.3, False), deep + 0.6),
    ):
        _clock_balusters(p, face, 0.2, width - 0.2, top, 0.85, GRAND_DRESSED)
    _clock_prism(p, f, uc, vc, drum_half, top, drum_top, GRAND_STONE, 8, drum)
    reach = drum_half / math.cos(math.pi / 8) + 0.2
    ring = [
        (
            uc + reach * math.cos(2 * math.pi * k / 24),
            vc + reach * math.sin(2 * math.pi * k / 24),
            drum_top,
        )
        for k in range(24)
    ]
    p.polygon([f.at(*q) for q in ring], shade(GRAND_DRESSED, 1.04), shade(GRAND_DRESSED, 0.7))
    _clock_dome(p, f, uc, vc, drum_top + 0.1, drum_half + 0.15, 2.6, CLOCK_GILT)
    lantern = drum_top + 2.5
    _clock_prism(p, f, uc, vc, 0.5, lantern, lantern + 1.0, GRAND_DRESSED, 8)
    _clock_dome(p, f, uc, vc, lantern + 1.0, 0.6, 0.6, CLOCK_GILT, ribs=0)
    tip = f.at(uc, vc, lantern + 1.55)
    end = f.at(uc, vc, lantern + 2.8)
    _bar(p, tip, end, 0.1 * M, CLOCK_GILT)
    p.blob(
        end[0] - 0.18 * M, end[1] - 0.18 * M, end[0] + 0.18 * M, end[1] + 0.18 * M, CLOCK_GILT_LIGHT
    )
    for du, dv in ((-1, -1), (1, 1), (1, -1)):
        _clock_obelisk(
            p,
            f,
            uc + du * (wide / 2 + 0.05),
            vc + dv * (deep / 2 + 0.05),
            top + 0.85,
            2.1,
            GRAND_DRESSED,
        )


def _clock_pillar(p: Painter, f: Frame, u: float, v: float) -> None:
    """A street clock on a fluted cast-iron column at (u, v): a stepped base, the column, and a
    drum head with a dial on both its faces under a little gilt ball."""
    iron = (40, 62, 50)
    x, y = f.at(u, v)
    p.blob(x - 0.4 * M, y - 0.14 * M, x + 0.55 * M, y + 0.18 * M, (30, 30, 30), 70)
    _block(p, f, _straight(u, v), (-0.35, 0.35), (-0.35, 0.35), (0, 0.5), iron, shade(iron, 1.2))
    _bar(p, f.at(u, v, 0.5), f.at(u, v, 3.3), 0.24 * M, iron)
    _bar(
        p, f.at(u - 0.05, v + 0.05, 0.5), f.at(u - 0.05, v + 0.05, 3.3), 0.06 * M, shade(iron, 1.5)
    )
    _block(
        p, f, _straight(u, v, 3.3), (-0.45, 0.45), (-0.45, 0.45), (0, 1.15), iron, shade(iron, 1.2)
    )
    for face in (Face(f, u - 0.45, v - 0.45, True), Face(f, u + 0.45, v - 0.45, False)):
        _clock_dial(p, face, 0.45, 3.88, 0.36, 0.02)
    x, y = f.at(u, v, 4.65)
    p.blob(x - 0.14 * M, y - 0.14 * M, x + 0.14 * M, y + 0.14 * M, CLOCK_GILT)


def big_clock_maker() -> Sprite:
    """A clock manufactory 26 by 10 m: a long hall of honey ashlar over a rusticated ground floor,
    three storeys of windows lighting the benches all along it, under slates with roof lights and
    copper cresting; before its middle a clock tower with the great arched doorway, big gilt
    dials on both its faces in stone roundels, a balustrade with pinnacles, and a gilded dome on
    an arcaded drum. A flagstone forecourt before it with a street clock on an iron column, gas
    lamps, a handcart of crated clocks and people coming and going."""
    rng = random.Random(1732)
    p = Painter(54, 70, (26, 50))
    U, V = 32.0, 19.0
    f = _cy_frame(U / 2, V / 2)
    u0, u1, v0, v1 = BIG_HALL
    tu0, tu1, tv0, _ = BIG_TOWER
    grounds.lay_ground(
        p,
        f,
        [(u0 - 0.6, v0 - 1.4), (u1 + 0.8, v0 - 1.4), (u1 + 0.8, v1 + 0.6), (u1 - 1, v1 + 0.6)],
        "gravel",
        seed=21,
    )
    grounds.lay_ground(
        p,
        f,
        [(tu0 - 3.4, 0.4), (tu1 + 3.4, 0.4), (tu1 + 3.4, tv0 + 1.0), (tu0 - 3.4, tv0 + 1.0)],
        "flagstones",
        kerb=True,
        seed=22,
    )
    _cy_shadow(p, f, BIG_HALL, 5.0, 0.28)
    _big_hall(p, f, rng)
    _cy_shadow(p, f, BIG_TOWER, 5.0, 0.2)
    _big_tower(p, f, rng)
    door = (tu0 + tu1) / 2
    _steps(
        p, f, Face(f, tu0, tv0, True), door - tu0 - 1.3, door - tu0 + 1.3, 0.36, 0.9, GRAND_DRESSED
    )
    for u in (tu0 - 0.9, tu1 + 0.9):
        _clock_lamp(p, f, u, tv0 - 0.4)
    _clock_pillar(p, f, tu0 - 5.2, 2.0)
    _cy_person(p, f, door - 2.6, 1.6, (40, 40, 48), hat="bowler", hat_colour=(30, 30, 34), facing=1)
    _cy_person(
        p,
        f,
        door - 1.9,
        1.9,
        (96, 48, 86),
        skirt=(60, 70, 110),
        hat="bonnet",
        hat_colour=(230, 220, 190),
        facing=1,
    )
    _clock_cart(p, f, u1 - 3.0, v0 - 2.4)
    _cy_person(
        p,
        f,
        u1 - 5.4,
        v0 - 2.6,
        (70, 64, 58),
        apron=(128, 90, 58),
        hands=((0.36, 0.92), (0.5, 0.95)),
        facing=1,
    )
    _cy_person(p, f, tu1 + 3.0, 1.2, (60, 74, 110), hat="cap", facing=-1)
    return p.sprite()


def _gothic_window(
    p: Painter,
    face: Side,
    s0: float,
    s1: float,
    z0: float,
    z1: float,
    *,
    lights: int = 2,
    o: float = 0.0,
    stone: RGB = GOTHIC_DRESSED,
    glass: RGB = CLOCK_GLASS,
) -> None:
    """A pointed window from `s0` to `s1` along a wall and `z0` up to its crown at `z1`: a hood
    mould over it, its reveal in shadow, `lights` lights parted by stone mullions up to the
    springing, a roundel of tracery in its head, and the sky shining in its glass."""
    w = s1 - s0
    hood = _clock_arch(s0 - 0.2, s1 + 0.2, z0 - 0.1, z1 + 0.22, True)
    p.polygon(_clock_on(face, hood, o), face.tone(stone))
    p.polygon(_clock_on(face, _clock_arch(s0, s1, z0, z1, True), o), face.tone(shade(stone, 0.5)))
    p.polygon(
        _clock_on(face, _clock_arch(s0 + 0.08, s1 - 0.03, z0 + 0.05, z1 - 0.08, True), o),
        face.tone(glass),
    )
    spring = z1 - w * math.sqrt(3) / 2
    h = z1 - z0
    p.polygon(
        _clock_on(
            face,
            [(s0 + 0.08, spring), (s0 + w * 0.5, spring + h * 0.06), (s0 + 0.08, z0 + h * 0.35)],
            o,
        ),
        face.tone(shade(glass, 1.45)),
    )
    bar = max(0.07, w * 0.06)
    for k in range(1, lights):
        sk = s0 + w * k / lights
        _rod(p, face, (sk, z0), (sk, spring), bar, stone, o)
    for k in range(lights):
        a, b = s0 + w * k / lights, s0 + w * (k + 1) / lights
        head = _clock_arch(a + bar / 2, b - bar / 2, spring - 0.01, spring + (b - a) * 0.75, True)[
            1:-1
        ]
        for q0, q1 in pairwise(head):
            _rod(p, face, q0, q1, bar * 0.8, stone, o)
    if w > 1.2:
        cz = spring + (z1 - spring) * 0.55
        r = w * 0.17
        p.polygon(
            _clock_on(face, _clock_arc(0 + s0 + w / 2, cz, r - bar * 0.7, r, 0, 360), o),
            face.tone(stone),
        )
    _ledge(p, face, s0 - 0.12, s1 + 0.12, z0 + 0.02, 0.16, 0.12, stone)


def _gothic_blind(
    p: Painter, face: Side, s0: float, s1: float, z0: float, z1: float, stone: RGB, o: float = 0.0
) -> None:
    """A blind arch sunk into a wall: a pointed panel a shade darker than the stone, the shadow of
    its edge thrown in along its left side and its head."""
    outline = _clock_arch(s0, s1, z0, z1, True)
    p.polygon(_clock_on(face, outline, o), face.tone(stone, 0.86))
    w = s1 - s0
    strip = [(s0, z0), (s0 + w * 0.16, z0), (s0 + w * 0.16, z1 - w * 0.9)] + [
        (a, b) for a, b in outline[1:9]
    ]
    p.glaze(_clock_on(face, strip, o), (20, 18, 30), 0.25)
    _ledge(p, face, s0 - 0.06, s1 + 0.06, z0 + 0.04, 0.1, 0.1, stone)


def _gothic_pinnacle(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    z: float,
    half: float,
    shaft: float,
    spire: float,
    stone: RGB,
) -> None:
    """A pinnacle at (u, v, z): a square shaft `half` either side of its axis with a little
    gablet on each face, a pyramid `spire` high with crockets up its hips, and a gilt finial."""
    _block(
        p,
        f,
        _straight(u, v, z),
        (-half, half),
        (-half, half),
        (0, shaft),
        stone,
        shade(stone, 1.06),
    )
    lit = Face(f, u - half, v - half, True)
    side = Face(f, u + half, v - half, False)
    for face in (lit, side):
        _gothic_blind(
            p, face, half * 0.5, half * 1.5, z + shaft * 0.25, z + shaft * 0.9, stone, 0.01
        )
    foot = z + shaft
    apex = (u, v, foot + spire)
    reach = half * 1.08
    c = [(u - reach, v - reach, foot), (u + reach, v - reach, foot), (u + reach, v + reach, foot)]
    _face(p, f, [c[0], c[1], apex], stone)
    _face(p, f, [c[1], c[2], apex], stone)
    for corner in c:
        for k in range(1, 4):
            t = k / 4.2
            x, y = f.at(
                corner[0] + (u - corner[0]) * t, corner[1] + (v - corner[1]) * t, foot + spire * t
            )
            r = 0.09 * M
            p.blob(x - r, y - r, x + r, y + r, shade(stone, 1.06))
    x, y = f.at(u, v, foot + spire)
    _bar(p, (x, y), (x, y - 0.6 * M), 0.07 * M, CLOCK_GILT)
    r = 0.13 * M
    p.blob(x - r, y - 0.7 * M - r, x + r, y - 0.7 * M + r, CLOCK_GILT_LIGHT)


def _gothic_parapet(
    p: Painter, face: Side, s0: float, s1: float, z: float, high: float, stone: RGB, back: RGB
) -> None:
    """A pierced parapet along a wall from `s0` to `s1` on its top `z` up: a band of stone `high`
    with a row of quatrefoils cut through it showing `back`, under a coping."""
    _pane(p, face, s0, s1, z, z + high, stone, 0.05)
    s = s0 + 0.5
    while s < s1 - 0.3:
        cz = z + high * 0.48
        for ds, dz in ((-0.13, 0), (0.13, 0), (0, -0.13), (0, 0.13)):
            p.polygon(
                _clock_on(face, _clock_ring(s + ds, cz + dz, 0.12, 10), 0.06), face.tone(back)
            )
        s += 0.75
    _ledge(p, face, s0 - 0.05, s1 + 0.05, z + high + 0.12, 0.2, 0.16, stone)


def _gothic_buttress(p: Painter, f: Frame, face, s: float, z1: float, stone: RGB) -> None:
    """A buttress against a wall at `s` along it, stepping in twice under sloped weatherings, its
    pinnacle rising over the parapet."""
    tiers = ((0.0, z1 * 0.42, 0.9), (z1 * 0.42, z1 * 0.74, 0.65), (z1 * 0.74, z1, 0.4))
    for z0, z_top, out in tiers:
        ground = face.jut(s - 0.4, s + 0.4, out)
        lit, _ = _hall(p, f, ground, z0, z_top, stone, None)
        if face.lit:
            _pane(p, lit, 0, 0.8, z0, z_top, stone, 0, 0.98)
        top = [
            face.at(s - 0.4, z_top, out),
            face.at(s + 0.4, z_top, out),
            face.at(s + 0.4, z_top + 0.4, out - 0.35),
            face.at(s - 0.4, z_top + 0.4, out - 0.35),
        ]
        p.polygon(top, shade(stone, 1.1))


def _gothic_spire(
    p: Painter, f: Frame, uc: float, vc: float, half: float, z0: float, z1: float
) -> None:
    """The steep cast-iron spire over the belfry: a pyramid painted dark blue-grey, gilt bands
    across it, gilt crockets up its hips, two tiers of little gabled lucarnes with gilt gablets
    on each face turned to the viewer, and a gilt orb and finial on its point."""
    hips = _clock_spire(p, f, uc, vc, half, z0, z1, GOTHIC_IRON, sides=4)
    for frac in (0.12, 0.34, 0.6):
        z = z0 + (z1 - z0) * frac
        r = half * (1 - frac)
        band = [(uc - r, vc - r, z), (uc + r, vc - r, z), (uc + r, vc + r, z)]
        for a, b in pairwise(band):
            _bar(p, f.at(*a), f.at(*b), 0.14 * M, CLOCK_GILT)
    for foot, point in hips:
        _bar(p, f.at(*foot), f.at(*point), 0.12 * M, CLOCK_GILT_DARK)
        steps = 12
        for k in range(1, steps):
            t = k / steps
            q = (
                foot[0] + (point[0] - foot[0]) * t,
                foot[1] + (point[1] - foot[1]) * t,
                foot[2] + (point[2] - foot[2]) * t,
            )
            x, y = f.at(*q)
            out_u, out_v = foot[0] - uc, foot[1] - vc
            norm = math.hypot(out_u, out_v) or 1
            ox, oy = f.at(q[0] + out_u / norm * 0.25, q[1] + out_v / norm * 0.25, q[2] + 0.2)
            r = 0.16 * M
            p.blob(ox - r, oy - r, ox + r, oy + r, CLOCK_GILT)
            p.blob(ox - r * 0.6, oy - r * 0.7, ox, oy - r * 0.1, CLOCK_GILT_LIGHT)
    for frac, wide, tall in ((0.16, 1.5, 2.6), (0.44, 1.0, 1.8)):
        z = z0 + (z1 - z0) * frac
        r = half * (1 - frac)
        for face in (
            Face(f, uc - wide / 2, vc - r - 0.3, True),
            Face(f, uc + r + 0.3, vc - wide / 2, False),
        ):
            _pane(p, face, 0, wide, z, z + tall, GOTHIC_IRON, 0, 1.15)
            p.polygon(
                _clock_on(
                    face, [(0, z + tall), (wide, z + tall), (wide / 2, z + tall + wide * 0.75)]
                ),
                face.tone(CLOCK_GILT),
            )
            p.polygon(
                _clock_on(
                    face, _clock_arch(wide * 0.22, wide * 0.78, z + 0.2, z + tall - 0.1, True), 0.01
                ),
                face.tone(CLOCK_DARK),
            )
            x, y = face.at(wide / 2, z + tall + wide * 0.75 + 0.2)
            p.blob(x - 0.12 * M, y - 0.12 * M, x + 0.12 * M, y + 0.12 * M, CLOCK_GILT_LIGHT)
    x, y = f.at(uc, vc, z1)
    _bar(p, (x, y), (x, y - 3.2 * M), 0.16 * M, CLOCK_GILT)
    r = 0.42 * M
    p.blob(x - r, y - 0.9 * M - r, x + r, y - 0.9 * M + r, CLOCK_GILT)
    p.blob(
        x - r * 0.7, y - 0.9 * M - r * 0.8, x - r * 0.05, y - 0.9 * M - r * 0.1, CLOCK_GILT_LIGHT
    )
    for dx in (-1, 1):
        _bar(p, (x, y - 2.0 * M), (x + dx * 0.42 * M, y - 2.3 * M), 0.1 * M, CLOCK_GILT)
        _bar(
            p,
            (x + dx * 0.42 * M, y - 2.3 * M),
            (x + dx * 0.36 * M, y - 2.85 * M),
            0.1 * M,
            CLOCK_GILT,
        )
    p.blob(x - 0.14 * M, y - 3.4 * M, x + 0.14 * M, y - 3.1 * M, CLOCK_GILT_LIGHT)


def _gothic_lucarne(p: Painter, f: Frame, slope: Slope, a: float, b: float) -> None:
    """A little gabled lucarne on a plane of roof `a` along its eave and `b` up it: a stone front
    with a pointed light, a steep gablet with a gilt knob, and its cheek."""
    u, v, z = slope.spot(a, b)
    wide, tall = 1.2, 1.4
    face = Face(f, u - wide / 2, v, True)
    rise = wide * 0.9
    eave, ridge = tall / slope.pitch, (tall + rise) / slope.pitch
    cheek = Face(f, u + wide / 2, v, False)
    p.polygon(
        [cheek.at(0, z), cheek.at(0, z + tall), cheek.at(eave, z + tall)],
        cheek.tone(GOTHIC_DRESSED),
    )
    for side, tone in ((-1, 1.12), (1, 0.78)):
        edge = u + side * (wide / 2 + 0.12)
        plane = [
            f.at(edge, v - 0.12, z + tall - 0.05),
            f.at(u, v - 0.12, z + tall + rise),
            f.at(u, v + ridge, z + tall + rise),
            f.at(edge, v + eave, z + tall - 0.05),
        ]
        p.polygon(plane, shade(GOTHIC_SLATE, tone))
    _pane(p, face, 0, wide, z - 0.2, z + tall, GOTHIC_DRESSED)
    p.polygon(
        _clock_on(
            face, [(-0.1, z + tall), (wide + 0.1, z + tall), (wide / 2, z + tall + wide * 0.9)]
        ),
        face.tone(GOTHIC_DRESSED),
    )
    p.polygon(
        _clock_on(face, _clock_arch(0.3, wide - 0.3, z + 0.1, z + tall + 0.3, True), 0.01),
        face.tone(CLOCK_GLASS),
    )
    x, y = face.at(wide / 2, z + tall + wide * 0.9 + 0.15)
    p.blob(x - 0.12 * M, y - 0.12 * M, x + 0.12 * M, y + 0.12 * M, CLOCK_GILT)


def _gothic_turret(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """An octagonal stair turret at a corner of the hall: lancets up it, an arcaded lantern over
    the parapet and a stone spirelet with crockets and a gilt finial."""
    high = MEGA_WALL + 1.6
    half = 0.85

    def dress(facet: Facet, width: float) -> None:
        for z in (2.0, 7.2):
            p.polygon(
                _clock_on(
                    facet, _clock_arch(width * 0.28, width * 0.72, z - 0.1, z + 1.5, True), 0.01
                ),
                facet.tone(GOTHIC_DRESSED),
            )
            p.polygon(
                _clock_on(facet, _clock_arch(width * 0.36, width * 0.64, z, z + 1.35, True), 0.02),
                facet.tone(shade(CLOCK_GLASS, 0.85)),
            )
        for z in (1.0, 5.4, MEGA_WALL - 0.2):
            _ledge(p, facet, -0.02, width + 0.02, z, 0.12, 0.2, GOTHIC_DRESSED)

    def lantern(facet: Facet, width: float) -> None:
        _clock_opening(
            p, facet, width * 0.2, width * 0.8, high + 0.5, high + 1.9, True, sill=GOTHIC_DRESSED
        )

    _clock_prism(p, f, u, v, half, 0, high, GOTHIC_STONE, 8, dress)
    _clock_prism(p, f, u, v, half + 0.12, high, high + 0.3, GOTHIC_DRESSED, 8)
    _clock_prism(p, f, u, v, half - 0.05, high + 0.3, high + 2.2, GOTHIC_STONE, 8, lantern)
    _clock_prism(p, f, u, v, half + 0.12, high + 2.2, high + 2.5, GOTHIC_DRESSED, 8)
    hips = _clock_spire(
        p, f, u, v, half, high + 2.5, high + 6.4, GOTHIC_DRESSED, ribs=shade(GOTHIC_DRESSED, 0.85)
    )
    for foot, point in hips:
        for k in range(1, 5):
            t = k / 5.2
            x, y = f.at(
                foot[0] + (point[0] - foot[0]) * t,
                foot[1] + (point[1] - foot[1]) * t,
                foot[2] + (point[2] - foot[2]) * t + 0.12,
            )
            p.blob(x - 0.1 * M, y - 0.1 * M, x + 0.1 * M, y + 0.1 * M, shade(GOTHIC_DRESSED, 1.06))
    x, y = f.at(u, v, high + 6.4)
    _bar(p, (x, y), (x, y - 0.8 * M), 0.08 * M, CLOCK_GILT)
    p.blob(x - 0.15 * M, y - 0.95 * M, x + 0.15 * M, y - 0.65 * M, CLOCK_GILT_LIGHT)


def _clock_ashlar_triangle(
    p: Painter, face: Side, width: float, z0: float, z1: float, rng: random.Random
) -> None:
    """Courses of ashlar across the triangle of a gable from `z0` at its foot to its apex `z1`."""
    z = z0
    while z < z1 - 0.6:
        inset = width / 2 * (z + 0.5 - z0) / (z1 - z0)
        _rod(p, face, (inset, z + 0.5), (width - inset, z + 0.5), 0.03, shade(GOTHIC_STONE, 0.84))
        z += 0.5


def _mega_tower(p: Painter, f: Frame, rng: random.Random) -> None:
    """The great clock tower: a shaft of honey stone panelled in tiers of blind arches and
    lancets between corner shafts, a clock stage jutting over a corbel table with a great dial
    on both its faces in a square gilt frame, a gilt band under it and a gilt-edged gable over
    it, a pierced parapet, an open belfry of pointed arches set back over it, pinnacles at its
    corners, and a steep cast-iron spire with gilt crockets and lucarnes."""
    u0, u1, v0, v1 = MEGA_TOWER
    wide = u1 - u0
    c = MEGA_CORNER
    lit, side = _hall(p, f, MEGA_TOWER, 0, MEGA_SHAFT, GOTHIC_STONE, None)
    storeys = (1.2, 7.6, 14.0, 20.4, 26.8, 33.4, MEGA_SHAFT)
    for face in (lit, side):
        _pane(p, face, 0, wide, 0, 1.2, GOTHIC_SHADE)
        _clock_ashlar(p, face, wide, 1.2, MEGA_SHAFT, rng, GOTHIC_STONE, course=0.55, quoins=None)
        panel = (wide - 2 * c) / 3
        for k, (z0, z1) in enumerate(pairwise(storeys)):
            _ledge(p, face, 0, wide, z0 + 0.12, 0.18, 0.24, GOTHIC_DRESSED)
            for j in range(3):
                a = c + panel * j + 0.25
                b = a + panel - 0.5
                if k == 0 and j == 1 and face.lit:
                    continue
                if j == 1 and k % 2 == 1:
                    _gothic_window(p, face, a + 0.35, b - 0.35, z0 + 1.1, z1 - 0.8, lights=1)
                else:
                    _gothic_blind(p, face, a, b, z0 + 0.6, z1 - 0.5, GOTHIC_STONE)
            for j in range(1, 3):
                sj = c + panel * j
                _rod(p, face, (sj, z0 + 0.2), (sj, z1), 0.16, GOTHIC_DRESSED, 0.04)
    _gothic_window(
        p, lit, wide / 2 - 1.2, wide / 2 + 1.2, 0.0, 5.6, lights=2, glass=shade(CLOCK_GLASS, 0.9)
    )
    _pane(p, lit, wide / 2 - 1.05, wide / 2 + 1.05, 0.0, 3.4, GRAND_GREEN, 0.02)
    _rod(p, lit, (wide / 2, 0), (wide / 2, 3.4), 0.06, shade(GRAND_GREEN, 0.6), 0.03)
    for a in (wide / 2 - 0.9, wide / 2 + 0.15):
        for z0, z1 in ((0.3, 1.5), (1.7, 3.1)):
            _pane(p, lit, a, a + 0.75, z0, z1, GRAND_GREEN, 0.03, 0.8)
    for face in (lit, side):
        _shadow(p, face, 0, wide, MEGA_SHAFT - 1.0, MEGA_SHAFT, 0.3)
    j = 0.35
    stage = (u0 - j, u1 + j, v0 - j, v1 + j)
    lit, side = _hall(p, f, stage, MEGA_SHAFT, MEGA_STAGE, GOTHIC_STONE, None)
    for face in (lit, side):
        width = wide + 2 * j
        _clock_ashlar(
            p, face, width, MEGA_SHAFT, MEGA_STAGE, rng, GOTHIC_STONE, course=0.55, quoins=None
        )
        s = 0.2
        while s < width:
            _pane(p, face, s, s + 0.3, MEGA_SHAFT, MEGA_SHAFT + 0.5, GOTHIC_DRESSED, 0.05)
            s += 0.55
        _ledge(p, face, -0.05, width + 0.05, MEGA_SHAFT + 0.7, 0.25, 0.2, GOTHIC_DRESSED)
        cz = MEGA_SHAFT + 7.2
        _pane(
            p, face, c + 0.2, width - c - 0.2, MEGA_SHAFT + 1.3, MEGA_SHAFT + 2.1, CLOCK_GILT, 0.03
        )
        s = c + 0.5
        while s < width - c - 0.5:
            _pane(p, face, s, s + 0.16, MEGA_SHAFT + 1.5, MEGA_SHAFT + 1.9, GOTHIC_BLUE, 0.04)
            s += rng.choice((0.3, 0.34, 0.42))
        _clock_dial(p, face, width / 2, cz, 2.55, 0.06, time=(10, 9), frame=GOTHIC_BLUE)
        gable = [(c + 0.2, cz + 3.5), (width - c - 0.2, cz + 3.5), (width / 2, MEGA_STAGE - 0.4)]
        p.polygon(_clock_on(face, gable, 0.04), face.tone(GOTHIC_DRESSED), face.tone(CLOCK_GILT))
        _gothic_blind(
            p,
            face,
            width / 2 - 0.9,
            width / 2 + 0.9,
            cz + 3.7,
            MEGA_STAGE - 1.0,
            GOTHIC_DRESSED,
            0.05,
        )
        for q0, q1 in ((gable[0], gable[2]), (gable[2], gable[1])):
            _rod(p, face, q0, q1, 0.14, CLOCK_GILT, 0.06)
    for face in (lit, side):
        _ledge(p, face, -0.2, wide + 2 * j + 0.2, MEGA_STAGE + 0.3, 0.3, 0.3, GOTHIC_DRESSED)
    _hall(
        p,
        f,
        (u0 - j - 0.2, u1 + j + 0.2, v0 - j - 0.2, v1 + j + 0.2),
        MEGA_STAGE,
        MEGA_STAGE + 0.3,
        GOTHIC_DRESSED,
        shade(GOTHIC_DRESSED, 1.06),
    )
    k = 1.0
    bel = (u0 + k, u1 - k, v0 + k, v1 - k)
    bwide = wide - 2 * k
    lit, side = _hall(p, f, bel, MEGA_STAGE + 0.3, MEGA_BELFRY, GOTHIC_STONE, None)
    for face in (lit, side):
        _clock_ashlar(
            p,
            face,
            bwide,
            MEGA_STAGE + 0.3,
            MEGA_BELFRY,
            rng,
            GOTHIC_STONE,
            course=0.55,
            quoins=GOTHIC_DRESSED,
        )
        span = bwide / 3
        for jj in range(3):
            a = span * jj + 0.3
            _clock_opening(
                p,
                face,
                a,
                a + span - 0.6,
                MEGA_STAGE + 1.0,
                MEGA_BELFRY - 0.7,
                True,
                sill=GOTHIC_DRESSED,
            )
        for jj in range(1, 3):
            _rod(
                p,
                face,
                (span * jj, MEGA_STAGE + 0.4),
                (span * jj, MEGA_BELFRY - 0.4),
                0.22,
                GOTHIC_DRESSED,
                0.03,
            )
        _ledge(p, face, -0.1, bwide + 0.1, MEGA_BELFRY, 0.25, 0.3, GOTHIC_DRESSED)
    lit_face = Face(f, u0 - j - 0.2, v0 - j - 0.2, True)
    side_face = Face(f, u1 + j + 0.2, v0 - j - 0.2, False)
    for face in (lit_face, side_face):
        _gothic_parapet(
            p, face, c, wide + 2 * j + 0.4 - c, MEGA_STAGE + 0.3, 1.0, GOTHIC_DRESSED, CLOCK_DARK
        )
    uc, vc = (u0 + u1) / 2, (v0 + v1) / 2
    _hall(
        p,
        f,
        (bel[0] - 0.25, bel[1] + 0.25, bel[2] - 0.25, bel[3] + 0.25),
        MEGA_BELFRY,
        MEGA_BELFRY + 0.35,
        GOTHIC_DRESSED,
        shade(GOTHIC_DRESSED, 1.06),
    )
    _gothic_spire(p, f, uc, vc, bwide / 2 + 0.1, MEGA_BELFRY + 0.35, MEGA_SPIRE)
    for du, dv in ((-1, -1), (1, 1), (1, -1)):
        cu = uc + du * (wide / 2 + j - c / 2 + 0.2)
        cv = vc + dv * (wide / 2 + j - c / 2 + 0.2)
        _gothic_pinnacle(p, f, cu, cv, MEGA_STAGE + 0.3, c / 2, 3.0, 3.6, GOTHIC_DRESSED)


def _mega_tower_corners(p: Painter, f: Frame, rng: random.Random) -> None:
    """The tower's corner shafts, standing proud of its faces from the ground to the clock stage,
    each panelled with a slim blind arch to every storey."""
    u0, u1, v0, v1 = MEGA_TOWER
    c = MEGA_CORNER
    out = 0.35
    for cu, cv in ((u0, v0), (u1, v1), (u1, v0)):
        a0 = cu - out if cu == u0 else cu - c + out
        b0 = cv - out if cv == v0 else cv - c + out
        ground = (a0, a0 + c, b0, b0 + c)
        lit, side = _hall(p, f, ground, 0, MEGA_SHAFT, GOTHIC_STONE, None)
        for face in (lit, side):
            _pane(p, face, 0, c, 0, 1.4, GOTHIC_SHADE)
            _clock_ashlar(
                p, face, c, 1.4, MEGA_SHAFT, rng, GOTHIC_DRESSED, course=0.55, quoins=None
            )
            for z in (1.4, 7.6, 14.0, 20.4, 26.8, 33.4):
                _ledge(p, face, -0.04, c + 0.04, z + 0.12, 0.2, 0.26, GOTHIC_DRESSED)
                _gothic_blind(p, face, 0.3, c - 0.3, z + 1.0, z + 5.6, GOTHIC_DRESSED, 0.01)


def _mega_hall(p: Painter, f: Frame, rng: random.Random) -> None:
    """The long Gothic workshop hall: bays of honey stone between stepped buttresses, two-light
    pointed windows over the benches on both floors, a pierced parapet with a pinnacle on every
    buttress, a steep slate roof with gilt-tipped iron cresting, lucarnes and a lead fleche, and
    a gable end with a great traceried window, a rose and turrets at its corners."""
    u0, u1, v0, v1 = MEGA_HALL
    long, deep = u1 - u0, v1 - v0
    half = deep / 2
    pitch = MEGA_RISE / half
    top = ((0.0, half), (long, half))
    front = Slope((u0, v0, MEGA_WALL), (1, 0), (0, 1), pitch, long, top)
    back = Slope((u1, v1, MEGA_WALL), (-1, 0), (0, -1), pitch, long, top)
    _roof_plane(p, f, back, shade(GOTHIC_SLATE, 0.62), "slate", rng)
    lit, side = _hall(p, f, MEGA_HALL, 0, MEGA_WALL, GOTHIC_STONE, None)
    bays = 6
    step = long / bays
    for face, width in ((lit, long), (side, deep)):
        _pane(p, face, 0, width, 0, 1.0, GOTHIC_SHADE)
        _clock_ashlar(p, face, width, 1.0, MEGA_WALL, rng, GOTHIC_STONE, course=0.5, quoins=None)
        _ledge(p, face, 0, width, 1.0, 0.12, 0.16, GOTHIC_DRESSED)
        _ledge(p, face, 0, width, 5.4, 0.18, 0.24, GOTHIC_DRESSED)
    for k in range(bays):
        s = step * (k + 0.5)
        _gothic_window(p, lit, s - 1.1, s + 1.1, 1.6, 4.7, lights=2)
        _gothic_window(p, lit, s - 1.3, s + 1.3, 6.3, 11.6, lights=2)
    _shadow(p, lit, 0, long, MEGA_WALL - 0.4, MEGA_WALL, 0.25)
    ds = deep / 2
    _gothic_window(p, side, ds - 2.2, ds + 2.2, 6.0, 13.2, lights=3)
    _gothic_window(p, side, ds - 0.9, ds + 0.9, 0.0, 3.9, lights=1, glass=shade(CLOCK_GLASS, 0.9))
    _pane(p, side, ds - 0.8, ds + 0.8, 0.0, 2.7, GRAND_GREEN, 0.02)
    for s in (ds - 3.6, ds + 3.6):
        _gothic_window(p, side, s - 0.7, s + 0.7, 1.6, 4.7, lights=1)
    apex = MEGA_WALL + MEGA_RISE + 0.6
    gable = [
        side.at(-0.1, MEGA_WALL - 0.05),
        side.at(deep + 0.1, MEGA_WALL - 0.05),
        side.at(ds, apex),
    ]
    p.polygon(gable, side.tone(GOTHIC_STONE))
    _clock_ashlar_triangle(p, side, deep, MEGA_WALL, apex, rng)
    rz = MEGA_WALL + 2.8
    p.polygon(_clock_on(side, _clock_ring(ds, rz, 1.5), 0.02), side.tone(GOTHIC_DRESSED))
    p.polygon(_clock_on(side, _clock_ring(ds, rz, 1.25), 0.03), side.tone(CLOCK_GLASS))
    for t in range(0, 180, 30):
        a = math.radians(t)
        _rod(
            p,
            side,
            (ds - 1.25 * math.cos(a), rz - 1.25 * math.sin(a)),
            (ds + 1.25 * math.cos(a), rz + 1.25 * math.sin(a)),
            0.08,
            GOTHIC_DRESSED,
            0.04,
        )
    p.polygon(_clock_on(side, _clock_ring(ds, rz, 0.35), 0.05), side.tone(GOTHIC_DRESSED))
    _roof_plane(p, f, front, GOTHIC_SLATE, "slate", rng)
    for q0, q1 in (((-0.3, MEGA_WALL), (ds, apex)), ((ds, apex), (deep + 0.3, MEGA_WALL))):
        _rod(p, side, q0, (q1[0], q1[1]), 0.5, GOTHIC_DRESSED, 0.0)
        _rod(
            p,
            side,
            (q0[0], q0[1] + 0.2),
            (q1[0], q1[1] + 0.2),
            0.16,
            shade(GOTHIC_DRESSED, 1.08),
            0.05,
        )
    ridge = MEGA_WALL + MEGA_RISE
    vm = (v0 + v1) / 2
    for a in (4.5, 10.5, 23.5, 29.5):
        _gothic_lucarne(p, f, front, a, 2.4)
    um = (u0 + u1) / 2
    _clock_prism(
        p,
        f,
        um,
        vm,
        0.9,
        ridge - 0.4,
        ridge + 2.2,
        GOTHIC_LEAD,
        8,
        lambda facet, width: p.polygon(
            _clock_on(
                facet, _clock_arch(width * 0.25, width * 0.75, ridge + 0.4, ridge + 1.9, True), 0.01
            ),
            facet.tone(CLOCK_DARK),
        ),
    )
    _clock_spire(p, f, um, vm, 1.0, ridge + 2.2, ridge + 7.6, GOTHIC_LEAD, ribs=CLOCK_GILT)
    x, y = f.at(um, vm, ridge + 7.6)
    _bar(p, (x, y), (x, y - 1.0 * M), 0.08 * M, CLOCK_GILT)
    p.blob(x - 0.16 * M, y - 1.1 * M, x + 0.16 * M, y - 0.8 * M, CLOCK_GILT_LIGHT)
    u = u0 + 0.4
    _bar(p, f.at(u0, vm, ridge + 0.1), f.at(um - 1.1, vm, ridge + 0.1), 0.1 * M, GOTHIC_IRON)
    _bar(p, f.at(um + 1.1, vm, ridge + 0.1), f.at(u1, vm, ridge + 0.1), 0.1 * M, GOTHIC_IRON)
    while u < u1:
        if abs(u - um) > 1.2:
            _bar(p, f.at(u, vm, ridge + 0.1), f.at(u, vm, ridge + 0.9), 0.07 * M, GOTHIC_IRON)
            x, y = f.at(u, vm, ridge + 1.0)
            p.blob(x - 0.1 * M, y - 0.12 * M, x + 0.1 * M, y + 0.08 * M, CLOCK_GILT)
        u += 0.7
    lit = Face(f, u0, v0 - 0.1, True)
    _gothic_parapet(p, lit, 0, long, MEGA_WALL, 1.0, GOTHIC_DRESSED, shade(GOTHIC_SLATE, 0.9))
    face = Face(f, u0, v0, True)
    for k in range(1, bays):
        _gothic_buttress(p, f, face, step * k, MEGA_WALL - 0.2, GOTHIC_STONE)
        cu, cv = face.ground(step * k, 0.25)
        _gothic_pinnacle(p, f, cu, cv, MEGA_WALL + 1.0, 0.32, 1.2, 2.4, GOTHIC_DRESSED)
    for cu, cv in ((u1, v1), (u1, v0)):
        _gothic_turret(p, f, cu, cv, rng)


def _mega_dray(p: Painter, f: Frame, u: float, v: float) -> None:
    """A flat dray at (u, v) carrying a new tower dial out to its tower: the great round dial
    stood upright in a timber cradle and roped down."""
    wood = (150, 112, 74)
    _cy_wheel(p, f, u - 1.2, v + 0.8, 0.5, shade(wood, 0.85))
    _cy_wheel(p, f, u + 1.2, v + 0.8, 0.5, shade(wood, 0.85))
    _block(p, f, _straight(u, v, 0.62), (-1.9, 1.9), (-0.8, 0.8), (0, 0.16), wood, shade(wood, 1.1))
    _bar(p, f.at(u - 1.9, v, 0.7), f.at(u - 3.8, v, 0.9), 0.08 * M, shade(wood, 0.8))
    dial = Face(f, u - 1.6, v, True)
    _block(p, f, _straight(u, v, 0.78), (-1.7, 1.7), (-0.2, 0.2), (0, 0.4), shade(wood, 0.9), wood)
    p.polygon(_clock_on(dial, _clock_ring(1.6, 2.3, 1.45), -0.05), shade(GOTHIC_IRON, 0.9))
    _clock_dial(p, dial, 1.6, 2.3, 1.3, 0.0, time=(0, 0))
    _bar(p, f.at(u - 1.7, v - 0.3, 0.8), f.at(u - 0.3, v - 0.3, 3.7), 0.05 * M, (196, 172, 128))
    _bar(p, f.at(u + 1.7, v - 0.3, 0.8), f.at(u + 0.3, v - 0.3, 3.7), 0.05 * M, (196, 172, 128))
    _cy_wheel(p, f, u - 1.2, v - 0.8, 0.5, wood)
    _cy_wheel(p, f, u + 1.2, v - 0.8, 0.5, wood)


def mega_clock_maker() -> Sprite:
    """A great clock works in Victorian Gothic: a clock tower of honey stone 75 m to the point
    of its spire, panelled in tiers of blind arches between corner shafts, a great dial on both
    its faces in a square gilt frame, an open belfry of pointed arches and a steep cast-iron
    spire with gilt crockets; beside it a long Gothic workshop hall of buttressed bays with
    pointed windows, a pierced parapet with pinnacles, a steep slate roof with iron cresting and
    a lead fleche, and a gable end with a rose window. Before them a flagstone forecourt with
    gas lamps, people, and a dray carrying out a new tower dial."""
    rng = random.Random(1733)
    p = Painter(60, 86, (30, 70))
    U, V = 50.0, 21.0
    f = _cy_frame(U / 2, V / 2)
    u0, u1, v0, v1 = MEGA_HALL
    tu0, tu1, tv0, _ = MEGA_TOWER
    grounds.lay_ground(
        p,
        f,
        [
            (tu0 - 1.4, 0.6),
            (u1 + 1.2, 0.6),
            (u1 + 1.2, v1 + 0.8),
            (u1 - 1.0, v1 + 0.8),
            (u0, v0),
            (tu1, tv0 - 0.5),
            (tu0 - 1.4, tv0 - 0.5),
        ],
        "flagstones",
        kerb=True,
        seed=31,
    )
    _cy_shadow(p, f, MEGA_TOWER, 9.0, 0.24)
    _mega_tower(p, f, rng)
    _mega_tower_corners(p, f, rng)
    _cy_shadow(p, f, MEGA_HALL, 7.0, 0.26)
    _mega_hall(p, f, rng)
    for u in (tu1 + 1.2, u0 + 12.0, u0 + 23.0):
        _clock_lamp(p, f, u, 1.4)
    _cy_person(p, f, tu1 - 1.5, 2.2, (40, 40, 48), hat="bowler", hat_colour=(30, 30, 34), facing=1)
    _cy_person(
        p,
        f,
        tu1 - 0.6,
        2.6,
        (110, 40, 60),
        skirt=(52, 60, 100),
        hat="bonnet",
        hat_colour=(230, 220, 190),
        facing=1,
    )
    _mega_dray(p, f, u0 + 17.0, 2.4)
    _cy_person(
        p,
        f,
        u0 + 12.6,
        2.2,
        (70, 64, 58),
        apron=(128, 90, 58),
        hands=((0.36, 0.92), (0.5, 0.95)),
        facing=1,
    )
    _cy_person(p, f, u0 + 21.0, 1.6, (60, 74, 110), facing=-1)
    return p.sprite()


def _mirror_window(
    p: Painter, a: Point, b: Point, t: float, half: float, drops: tuple[float, float]
) -> None:
    """A tall arched mirror in a gilt frame on the wall under the edge from `a` to `b`, glinting."""
    d0, d1 = drops
    _patch(p, a, b, (t - half - 0.02, t + half + 0.02), (d0 - 0.6, d1 + 0.4), GILT)
    _patch(p, a, b, (t - half, t + half), (d0, d1), MIRROR)
    p.point(*_on_wall(a, b, t, d0 - 1), GILT)
    p.line(
        [_on_wall(a, b, t - half * 0.6, d1 - 1), _on_wall(a, b, t + half * 0.5, d0 + 0.8)], GLINT
    )


def _leaning_mirror(p: Painter, x: float, y: float, tall: float = 6) -> None:
    """A tall mirror in a gilt frame leant on the ground at (x, y), the sky glinting in it."""
    p.rect(x - 1.6, y - tall, x + 1.6, y, GILT)
    p.rect(x - 0.8, y - tall + 0.8, x + 0.8, y - 0.8, MIRROR)
    p.line([(x - 0.6, y - 2), (x + 0.6, y - tall + 1.6)], GLINT)


def _glasshouse(p: Painter, x: float, y: float, length: float, depth: float, height: float) -> None:
    """A glazed workshop: pale glass walls with white glazing bars under a ridged glass roof."""
    top = p.hall(x, y, length, depth, height, GLASSHOUSE, None)
    left, front, right, _ = top
    for t in (0.2, 0.4, 0.6, 0.8):
        p.line([_on_wall(left, front, t, 0), _on_wall(left, front, t, height)], GLINT)
    for t in (0.33, 0.66):
        p.line([_on_wall(front, right, t, 0), _on_wall(front, right, t, height)], GLINT)
    p.gable(top, 2.5, shade(GLASSHOUSE, 1.05), GLASSHOUSE)
    _band(p, left, front, height - 0.6, shade(GILT, 0.8))


def big_mirror_maker() -> Sprite:
    """A pale mirror works with a row of tall arched mirrors in gilt frames for a front, a gilded
    cornice, a glasshouse workshop beside it, mirrors leant outside glinting in the sun, crates
    packed in straw and two men carrying a big pane between them."""
    p = Painter(38, 36, (18, 26))
    foot = _footing(-1, 1, 14, 7)
    _show_ground(p, foot, "flagstones", (6.8, 2.4, 0.4), True, 103)
    p.shadow(14, 3.5)
    _glasshouse(p, 10, -3, 7, 6, 5)
    top = p.hall(-1, 1, 14, 7, 9, MIRROR_WALL, None)
    left, front, right, _ = top
    _plinth(p, top, 9, MIRROR_WALL)
    for t in (0.14, 0.34, 0.54, 0.74):
        _mirror_window(p, left, front, t, 0.06, (2, 7.2))
    _door(p, left, front, (0.86, 0.96), 4.5, 9, GILT)
    _mirror_window(p, front, right, 0.5, 0.15, (2, 6.5))
    _bands(p, left, front, right, 0.6, GILT, shade(GILT, 0.8))
    p.gable(top, 4, SLATE, MIRROR_WALL)
    _roof_rows(p, top, 4, SLATE)
    f = Frame(*foot[0])
    rng = random.Random(2204)
    for u, v in ((2.0, -1.6), (3.0, -2.4)):
        _mirror_crate(p, f, u, v, rng)
    _mirror_carried(p, f, 15.6, -6.6)
    for x, y in ((-12, 5), (-9, 6.5), (2, 8)):
        _leaning_mirror(p, x, y)
    for x, y in ((-12.3, 0.2), (1.7, 3.6), (-6.0, -2.0)):
        _mirror_flash(p, x, y, 1.4)
    return p.sprite()


def mega_mirror_maker() -> Sprite:
    """A hall of mirrors: a long pale palace of a works whose front is a row of tall arched mirrors
    between gilt pilasters, under a slate roof crowned with a glass dome banded in gold, with a
    glasshouse wing behind and glints all over it; before it crates of panes packed in straw, a
    rack of plain panes catching the sky, a gilt-framed mirror flashing the sun and two men
    carrying a big pane between them."""
    p = Painter(52, 50, (26, 37))
    foot = _footing(-2, 1, 24, 9)
    _show_ground(p, foot, "flagstones", (5.2, 2.2, 0.4), True, 104)
    p.shadow(20, 5)
    _glasshouse(p, 12, -6, 10, 7, 6)
    top = p.hall(-2, 1, 24, 9, 12, MIRROR_WALL, None)
    left, front, right, _ = top
    _plinth(p, top, 12, MIRROR_WALL)
    steps = 7
    for k in range(steps):
        t = (k + 0.5) / steps
        _mirror_window(p, left, front, t, 0.042, (2.4, 10))
        if k:
            p.line(
                [_on_wall(left, front, k / steps, 1), _on_wall(left, front, k / steps, 11)], GILT
            )
    for t in (0.3, 0.7):
        _mirror_window(p, front, right, t, 0.1, (2.4, 9.5))
    _bands(p, left, front, right, 0.6, GILT, shade(GILT, 0.8))
    p.gable(top, 5, SLATE, MIRROR_WALL)
    _roof_rows(p, top, 5, SLATE, (0.25, 0.5, 0.75))
    dx, dy = _on_wall(left, right, 0.5, -3.5)
    _turned(
        p, dx, dy, [(0, 4.5), (2.5, 4.3), (5, 3), (6.5, 1.2)], GLASSHOUSE, shade(GLASSHOUSE, 1.1)
    )
    for h in (0.5, 2.5):
        _ring(p, dx, dy - h, 4.4, GILT)
    p.line([(dx, dy - 7), (dx, dy - 10)], GILT)
    _mirror_flash(p, dx, dy - 10.5, 1.2)
    p.line([(dx - 2.5, dy - 2), (dx - 1, dy - 5)], GLINT)
    for x, y in ((10, -16), (20, -6), (-12, -6)):
        _mirror_flash(p, x, y, 1.4)
    f = Frame(*foot[0])
    rng = random.Random(2205)
    _mirror_rack(
        p,
        f,
        lambda a, s, h: (19.0 + a, -4.4 - s, h),
        5.6,
        [(0.2, 1.2, 2.0), (1.5, 1.4, 2.25), (3.0, 1.2, 1.9), (4.3, 1.2, 2.1)],
    )
    for u, v in ((3.2, -2.6), (4.0, -3.4), (5.6, -2.4)):
        _mirror_crate(p, f, u, v, rng)
    _mirror_carried(p, f, 10.5, -3.6)
    _mirror_framed(p, f, 28.4, -2.2, 1.0, 2.3)
    return p.sprite()


def big_steel_mill() -> Sprite:
    """A steelworks grown from the ironworks: two blast furnaces of light riveted steel with their
    headgears and arching uptakes, each fed by a skip incline from a grid of stock bins heaped
    with ore, coke and limestone where hopper wagons stand on the siding behind, a downcomer
    falling to the dust catcher, four domed hot-blast stoves on their main and three steel stacks
    smoking, two red brick Bessemer sheds open on a converter blowing fire and sparks and another
    pouring its steel into a ladle, a long rolling mill under a rust-red roof with a glazed
    clerestory, its door glowing over a bogie of red-hot ingots, and on the siding in front a
    hot-metal car, ingots teemed from a ladle, a wagon of rails and stacks of blue-grey beams."""
    m = METRE
    p = Painter(58, 70, (29, 42))

    def at(u: float, v: float) -> Point:
        return _iso(0, 0, (u - 26) * m, (v - 9) * m)

    def up(u: float, v: float, z: float) -> Point:
        x, y = at(u, v)
        return x, y - z * m

    ground = [(-2, 1), (8, -7.5), (60, -7.5), (58, 12), (44, 28), (10, 28), (-6, 14)]
    grounds.lay(p, [at(u, v) for u, v in ground], "cinders", seed=105)
    p.soft([(*at(-4, 10), *at(16, 0))], shade(STEEL_ORE, 0.9), 0.35, 1.5)
    p.shadow(22, 6, 2)
    for u in (21, 28, 35):
        _steel_stack(p, *at(u, 26.5), 48 * m)
    dust = _steel_dust_catcher(p, *at(21.5, 21))
    heads = []
    for u in (4.5, 15.5):
        fx, fy = at(u, 17.5)
        heads.append((fy, _steel_furnace(p, fx, fy, 19 * m, 4.6 * m, dust)))
    for u in (27, 32.5, 38, 43.5):
        _steel_stove(p, *at(u, 19.5), 15 * m, 2.9 * m)
    _steel_hot_blast(p, [up(44, 16, 7), up(18.5, 16, 7), up(17, 16, 8.2)])
    _steel_siding(p, *at(-6, 13.5), 24)
    for u, load in ((-1, STEEL_ORE), (6, STEEL_COKE), (13, STEEL_ORE)):
        _steel_hopper(p, *at(u, 13.5), load)
    for (fy, head), u in zip(heads, (3.5, 13), strict=True):
        under = (head[0], fy - 1.5 * m)
        _steel_incline(p, at(u, 10.6), under, under[1] - head[1], _iso(0, 0, 1.7 * m, 0))
    _steel_bins(
        p,
        *at(-1.5, 10.6),
        (
            (STEEL_ORE, STEEL_COKE, STEEL_ORE, STEEL_LIME),
            (STEEL_COKE, STEEL_ORE, STEEL_LIME, STEEL_COKE),
        ),
    )
    _steel_bessemer(p, *at(20.5, 5), 7 * m, 10 * m, 10 * m, 4)
    _steel_bessemer(p, *at(27.5, 5), 7 * m, 10 * m, 10 * m, 5, pouring=True)
    _steel_shed(p, *at(44.5, 5.5), 25 * m, 11 * m, 9 * m, 3.3 * m, 0.72)
    for u in (38, 46.5):
        _steel_stock(p, *at(u, -1.8), 7.5, 2.2, 3)
    _steel_siding(p, *at(7, -5.5), 55)
    _steel_hot_car(p, *at(12, -5.5))
    _steel_teeming(p, *at(24, -5.5))
    _steel_ingots(p, *at(50.5, -5.5), 3)
    _steel_flat(p, *at(57, -5.5))
    return p.sprite()


def mega_steel_mill() -> Sprite:
    """A great integrated steelworks: a row of three blast furnaces of light riveted steel with
    their headgears and arching uptakes, six domed hot-blast stoves and four steel stacks smoking
    behind them, each furnace fed by a skip incline from a grid of stock bins under a high-line
    trestle where hopper wagons tip their ore and coke, a slag tip glowing where a pot is
    tipped down it, a Bessemer shop of three red brick bays open on converters blowing fire and
    showering sparks or pouring into a ladle, a long rolling mill under a rust-red roof with a
    glazed clerestory and its tall brick chimney, its door glowing over red-hot ingots and a
    cooling bed of fresh rails, and a busy siding in front: hot-metal cars, ingots teemed from a
    ladle, a wagon of rails and a stack of blue-grey beams."""
    m = METRE
    p = Painter(64, 80, (33, 46))

    def at(u: float, v: float) -> Point:
        return _iso(0, 0, (u - 28) * m, (v - 10) * m)

    ground = [(-6, 4), (6, -8), (64, -8), (62, 12), (40, 32), (0, 32), (-9, 18)]
    grounds.lay(p, [at(u, v) for u, v in ground], "cinders", seed=106)
    p.soft([(*at(-6, 12), *at(12, 2))], shade(STEEL_ORE, 0.9), 0.35, 1.5)
    p.shadow(25, 7, 1)
    for u in (12, 18, 24, 30):
        _steel_stack(p, *at(u, 30), 50 * m)
    for u in (16, 21, 26, 31, 36, 41):
        _steel_stove(p, *at(u, 25), 15 * m, 2.8 * m)
    dusts = [_steel_dust_catcher(p, *at(u, 22)) for u in (5.5, 16, 26.5)]
    heads = []
    for u, dust in zip((0, 10.5, 21), dusts, strict=True):
        fx, fy = at(u, 18.5)
        heads.append((fy, _steel_furnace(p, fx, fy, 19 * m, 4.6 * m, dust)))
    for (fy, head), u in zip(heads, (0, 9.5, 19), strict=True):
        under = (head[0], fy - 1.5 * m)
        _steel_incline(p, at(u, 12.4), under, under[1] - head[1], _iso(0, 0, 1.7 * m, 0))
    deck = _steel_trestle(p, *at(-4, 14.2), 24, 6)
    for k, load in enumerate((STEEL_ORE, STEEL_COKE, STEEL_ORE)):
        _steel_hopper(p, *_iso(deck[0], deck[1], (k - 1) * 7 * m, 0), load)
    _steel_slag(p, *at(-6, 9), 4.5 * m, 5.5 * m)
    _steel_bins(
        p,
        *at(-2.5, 12.4),
        (
            (STEEL_ORE, STEEL_COKE, STEEL_ORE, STEEL_LIME, STEEL_ORE),
            (STEEL_COKE, STEEL_ORE, STEEL_LIME, STEEL_COKE, STEEL_ORE),
        ),
    )
    for k, u in enumerate((24, 30, 36)):
        _steel_bessemer(p, *at(u, 5), 6 * m, 10 * m, 10.5 * m, 6 + k, pouring=k == 1)
    sx, sy = at(56, 15)
    _tall_chimney(p, sx, sy, 52 * m)
    _steel_shed(p, *at(51, 5.5), 24 * m, 11 * m, 9.5 * m, 3.4 * m, 0.7)
    _steel_stock(p, *at(41.5, -1.8), 5, 2.2, 3)
    _steel_cooling_bed(p, *at(49.5, -2.1), 9, 6)
    _steel_siding(p, *at(5, -5.5), 60)
    for u in (9.5, 15):
        _steel_hot_car(p, *at(u, -5.5))
    _steel_teeming(p, *at(28, -5.5))
    _steel_flat(p, *at(46, -5.5))
    _steel_ingots(p, *at(56, -5.5), 3)
    return p.sprite()
