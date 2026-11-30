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
    _clip,
    _face,
    _straight,
)
from railroads.ui.pixel.art.clocks_and_yard import (
    CLOCK_BRASS,
    CLOCK_COPPER,
    CLOCK_DARK,
    CLOCK_DARK_WALNUT,
    CLOCK_GILT,
    CLOCK_GILT_DARK,
    CLOCK_GILT_LIGHT,
    CLOCK_GLASS,
    CLOCK_PLINTH,
    CLOCK_SASH,
    CLOCK_WALNUT,
    CY_SPARK,
    MIRROR_CREAM,
    MIRROR_DOME,
    MIRROR_DRESSED,
    MIRROR_SKY_LOW,
    MIRROR_SKY_TOP,
    MIRROR_SLATE,
    MIRROR_STONE,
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
    _clock_tub,
    _clock_window,
    _cy_cut_box,
    _cy_frame,
    _cy_gable,
    _cy_glazing,
    _cy_person,
    _cy_shadow,
    _cy_wheel,
    _mirror_carried,
    _mirror_crate,
    _mirror_door,
    _mirror_flash,
    _mirror_framed,
    _mirror_glass,
    _mirror_mix,
    _mirror_pediment,
    _mirror_pilaster,
    _mirror_rack,
    _yard_barrow,
)
from railroads.ui.pixel.art.clocks_and_yard import _mirror_window as _cy_mirror_window
from railroads.ui.pixel.art.homes import (
    Face,
    Frame,
    Roof,
    Slope,
    Wall,
    _bed,
    _casement,
    _hall,
    _hedge,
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
    LEAVES,
    RGB,
    SLATE,
    TRUNK,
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


# How far out from its middle a whole-cell works may stand, in units of the sprite: half the width
# of the cell's hexagon at the line its feet must stay inside (scenery.FOOT_REACH).
MEGA_HEX_HALF = 31.0
# Where in the clock works' own metres the middle of its cell falls; the showroom and the brass
# foundry (u0, u1, v0, v1) and the floral clock in metres round that middle.
MEGA_MIDDLE = (27.0, -2.0)
MEGA_SHOWROOM: Ground = (6.0, 20.0, -15.0, -6.0)
MEGA_FOUNDRY: Ground = (21.0, 27.0, 0.5, 8.5)
MEGA_FLORAL = (-6.5, -16.5)
MEGA_FLOWERS: tuple[RGB, ...] = ((214, 40, 52), (240, 176, 48), (232, 128, 184), (246, 244, 236))


def _mega_hexagon(half: float = MEGA_HEX_HALF) -> list[tuple[float, float]]:
    """The cell's hexagon `half` units out from its middle, as corners (u, v) in metres."""
    top = half / math.sqrt(3)
    corners = (
        (0, -top),
        (half, -top / 2),
        (half, top / 2),
        (0, top),
        (-half, top / 2),
        (-half, -top / 2),
    )
    out = []
    for x, y in corners:
        a, b = x / M, 2 * y / M
        out.append(((a + b) / 2, (a - b) / 2))
    return out


def _mega_yard(
    p: Painter,
    g: Frame,
    corners: list[tuple[float, float]],
    surface: str,
    seed: int,
    *,
    kerb: bool = False,
    fray: float = 0.6,
    half: float = 28.6,
) -> None:
    """Lays `surface` over `corners` (u, v round the cell's middle) cut to the cell's hexagon
    `half` units out, so it ends parallel to the roads round the cell."""
    cut = _clip(list(corners), _mega_hexagon(half))
    if len(cut) > 2:
        grounds.lay_ground(p, g, cut, surface, kerb=kerb, fray=fray, seed=seed)


def _mega_cast(p: Painter, g: Frame, ground: Ground, reach: float, k: float = 0.26) -> None:
    """The shadow a block on `ground` (round the cell's middle) casts `reach` metres beyond its
    shaded wall, cut where the cell ends."""
    u0, u1, v0, v1 = ground
    corners = [
        (u0, v0),
        (u1, v0),
        (u1 + reach, v0 + reach * 0.5),
        (u1 + reach, v1 + reach * 0.5),
        (u0 + reach, v1 + reach * 0.5),
        (u0, v1),
    ]
    cut = _clip(corners, _mega_hexagon(30.4))
    if len(cut) > 2:
        p.glaze([g.at(u, v) for u, v in cut], (20, 18, 30), k)


def _mega_shifted(ground: Ground) -> Ground:
    """A ground in the clock works' own metres moved to round the middle of its cell."""
    u0, u1, v0, v1 = ground
    mu, mv = MEGA_MIDDLE
    return u0 - mu, u1 - mu, v0 - mv, v1 - mv


def _mega_tree(p: Painter, g: Frame, u: float, v: float, high: float, rng: random.Random) -> None:
    """A lime tree `high` metres tall at (u, v): a grey-brown trunk forking into a tall rounded
    crown of clumped leaves lit from the top left, its shadow thrown on the grass."""
    dark, mid, light = LEAVES[rng.randrange(len(LEAVES))]
    x, y = g.at(u, v)
    r = high * 0.3 * M
    p.soft([(x - r * 0.5, y - r * 0.3, x + r * 1.6, y + r * 0.45)], (20, 30, 20), 0.35, 0.3)
    _bar(p, (x, y), (x, y - high * 0.5 * M), 0.26 * M, TRUNK)
    _bar(p, (x, y - high * 0.35 * M), (x - 0.5 * M, y - high * 0.55 * M), 0.14 * M, TRUNK)
    cy = y - high * 0.66 * M
    p.blob(x - r, cy - r * 1.2, x + r, cy + r * 0.95, dark)
    for _ in range(7):
        dx, dy = rng.uniform(-0.6, 0.4) * r, rng.uniform(-0.95, 0.25) * r
        s = rng.uniform(0.4, 0.58) * r
        p.blob(x + dx - s, cy + dy - s, x + dx + s, cy + dy + s * 0.9, mid)
    for _ in range(4):
        dx, dy = rng.uniform(-0.65, 0.05) * r, rng.uniform(-1.05, -0.35) * r
        s = rng.uniform(0.22, 0.34) * r
        p.blob(x + dx - s, cy + dy - s, x + dx + s, cy + dy + s * 0.8, light)


def _mega_floral_clock(p: Painter, g: Frame, u: float, v: float, r: float) -> None:
    """A floral clock laid out in the garden `r` metres round at (u, v): a kerb of honey stone, a
    border of red begonias, a face of silver-green carpet bedding with the hours marked in white
    and gold flowers, and two iron hands painted black and tipped in gilt standing over it."""
    rng = random.Random(1903)
    right, up = (1 / math.sqrt(2), 1 / math.sqrt(2)), (-1 / math.sqrt(2), 1 / math.sqrt(2))

    def at(rr: float, hour: float, z: float) -> Point:
        t = math.radians(90 - 30 * hour)
        a, b = rr * math.cos(t), rr * math.sin(t)
        return g.at(u + a * right[0] + b * up[0], v + a * right[1] + b * up[1], z)

    def ring(rr: float, z: float) -> list[Point]:
        return [at(rr, k / 4, z) for k in range(48)]

    p.polygon(ring(r + 0.35, 0.0), shade(GOTHIC_DRESSED, 0.8))
    p.polygon(ring(r + 0.25, 0.16), GOTHIC_DRESSED)
    p.polygon(ring(r, 0.18), (60, 92, 48))
    for k in range(70):
        x, y = at(r - 0.35 + rng.uniform(-0.2, 0.2), k * 12 / 70, 0.3)
        s = rng.uniform(0.12, 0.2) * M
        tone = shade(MEGA_FLOWERS[0], rng.uniform(0.85, 1.15))
        p.blob(x - s, y - s * 0.7, x + s, y + s * 0.5, tone)
    carpet = (126, 160, 112)
    p.polygon(ring(r - 0.75, 0.2), carpet)
    for _ in range(90):
        x, y = at(rng.uniform(0.0, r - 0.9), rng.uniform(0, 12), 0.22)
        s = 0.1 * M
        p.blob(x - s, y - s * 0.6, x + s, y + s * 0.6, shade(carpet, rng.choice((0.85, 1.12))))
    for h in range(12):
        big = h % 3 == 0
        colour = CLOCK_GILT_LIGHT if big else (248, 246, 238)
        for dr in (-0.25, 0.0, 0.25) if big else (-0.15, 0.15):
            x, y = at(r - 1.25 + dr, h, 0.26)
            s = 0.18 * M
            p.blob(x - s, y - s * 0.7, x + s, y + s * 0.6, colour)
    for hour, reach, wide in ((10.2, r - 2.0, 0.28), (2.0, r - 1.2, 0.2)):
        tip = at(reach, hour, 0.5)
        _bar(p, at(0, 0, 0.5), tip, wide * M, CLOCK_DARK)
        p.blob(tip[0] - 0.14 * M, tip[1] - 0.1 * M, tip[0] + 0.14 * M, tip[1] + 0.1 * M, CLOCK_GILT)
    x, y = at(0, 0, 0.55)
    p.blob(x - 0.3 * M, y - 0.2 * M, x + 0.3 * M, y + 0.15 * M, CLOCK_GILT)
    p.blob(x - 0.15 * M, y - 0.16 * M, x + 0.05 * M, y - 0.02 * M, CLOCK_GILT_LIGHT)


def _mega_bench(p: Painter, g: Frame, u: float, v: float) -> None:
    """A garden bench of green-painted slats on iron ends along u at (u, v)."""
    green, iron = (54, 92, 64), (40, 42, 44)
    for du in (-0.65, 0.65):
        _bar(p, g.at(u + du, v - 0.2, 0.0), g.at(u + du, v - 0.2, 0.45), 0.06 * M, iron)
        _bar(p, g.at(u + du, v + 0.2, 0.0), g.at(u + du, v + 0.25, 0.9), 0.06 * M, iron)
    for dv, z in ((-0.2, 0.45), (-0.05, 0.45), (0.1, 0.45), (0.22, 0.65), (0.24, 0.82)):
        _bar(p, g.at(u - 0.75, v + dv, z), g.at(u + 0.75, v + dv, z), 0.08 * M, green)


def _mega_quarter(p: Painter, g: Frame, qu: int, qv: int, rng: random.Random) -> None:
    """A quarter of the garden on the side `qu`, `qv` of its middle: a lawn framed on its two
    outer sides by a low hedge of box with a border of flowers inside it."""
    cu, cv = MEGA_FLORAL
    a0, a1 = sorted((cu + qu * 1.8, cu + qu * 7.6))
    b0, b1 = sorted((cv + qv * 1.8, cv + qv * 7.6))
    hedge_u = (a1 - 0.6, a1) if qu > 0 else (a0, a0 + 0.6)
    hedge_v = (b1 - 0.6, b1) if qv > 0 else (b0, b0 + 0.6)
    bed_u = (a1 - 1.9, a1 - 0.8) if qu > 0 else (a0 + 0.8, a0 + 1.9)
    bed_v = (b1 - 1.9, b1 - 0.8) if qv > 0 else (b0 + 0.8, b0 + 1.9)
    flower = MEGA_FLOWERS[(qu + 1 + qv + 1) % len(MEGA_FLOWERS)]
    hedges = [(*hedge_u, b0, b1), (a0, a1, *hedge_v)]
    beds = [(*bed_u, b0 + 0.8, b1 - 0.8), (a0 + 0.8, a1 - 0.8, *bed_v)]
    if qv > 0 or qu < 0:
        for ground in hedges:
            _hedge(p, g, ground, 0.7, rng)
        for ground in beds:
            _bed(p, g, ground, flower, rng)
    else:
        for ground in beds:
            _bed(p, g, ground, flower, rng)
        for ground in hedges:
            _hedge(p, g, ground, 0.7, rng)


def _mega_garden(p: Painter, g: Frame, rng: random.Random) -> None:
    """The works' garden before the tower: gravel walks crossing at a floral clock, lawns framed
    by low box hedges and borders of flowers in its four quarters, benches along the walks, lime
    trees at its edges, a couple strolling and the gardener at his barrow."""
    cu, cv = MEGA_FLORAL
    walks = (
        [
            (cu - 13.0, cv - 0.8),
            (cu + 14.0, cv - 0.8),
            (cu + 14.0, cv + 0.8),
            (cu - 13.0, cv + 0.8),
        ],
        [
            (cu - 0.8, cv - 13.0),
            (cu + 0.8, cv - 13.0),
            (cu + 0.8, -1.8),
            (cu - 0.8, -1.8),
        ],
        [
            (cu + 5.0 * math.cos(k * math.pi / 16), cv + 5.0 * math.sin(k * math.pi / 16))
            for k in range(32)
        ],
    )
    a, b = 8.3, 9.7
    border = (
        [(cu - b, cv - b), (cu + b, cv - b), (cu + b, cv - a), (cu - b, cv - a)],
        [(cu - b, cv + a), (cu + b, cv + a), (cu + b, cv + b), (cu - b, cv + b)],
        [(cu - b, cv - b), (cu - a, cv - b), (cu - a, cv + b), (cu - b, cv + b)],
        [(cu + a, cv - b), (cu + b, cv - b), (cu + b, cv + b), (cu + a, cv + b)],
    )
    for k, walk in enumerate((*walks, *border)):
        _mega_yard(p, g, walk, "gravel", 41 + k, fray=0.4)
    trees = ((cu - 11.2, cv + 8.6, 8.5), (cu - 12.4, cv + 1.6, 7.5), (cu - 3.0, cv - 11.2, 7.0))
    for tu, tv, high in trees[:2]:
        _mega_tree(p, g, tu, tv, high, rng)
    for qu, qv in ((-1, 1), (-1, -1), (1, 1)):
        _mega_quarter(p, g, qu, qv, rng)
    _mega_floral_clock(p, g, cu, cv, 3.6)
    _mega_quarter(p, g, 1, -1, rng)
    _mega_bench(p, g, cu - 3.2, cv + 6.0)
    _mega_bench(p, g, cu + 3.2, cv + 6.0)
    _cy_person(
        p, g, cu + 1.8, cv - 3.6, (40, 40, 48), hat="bowler", hat_colour=(30, 30, 34), facing=-1
    )
    _cy_person(
        p,
        g,
        cu + 2.6,
        cv - 4.0,
        (96, 52, 92),
        skirt=(70, 54, 110),
        hat="bonnet",
        hat_colour=(236, 226, 200),
        facing=-1,
    )
    _yard_barrow(p, g, cu - 6.0, cv - 1.2, (120, 92, 60))
    _cy_person(
        p,
        g,
        cu - 7.6,
        cv - 1.4,
        (88, 96, 70),
        apron=(150, 130, 96),
        facing=1,
        hands=((0.3, 0.7), (0.4, 0.7)),
    )
    for tu, tv, high in trees[2:]:
        _mega_tree(p, g, tu, tv, high, rng)


def _mega_showroom(p: Painter, g: Frame, rng: random.Random) -> None:
    """The showroom: one lofty storey of honey stone between buttresses, tall pointed windows
    full of clocks on show (longcase clocks of walnut and bracket clocks on a shelf), a gabled
    porch with steps up to its door, a pierced parapet, a steep slate roof with lucarnes and a
    lead fleche, and a traceried window under a rose in its gable end."""
    u0, u1, v0, v1 = MEGA_SHOWROOM
    long, deep = u1 - u0, v1 - v0
    wall, rise = 7.6, 4.8
    _mega_cast(p, g, MEGA_SHOWROOM, 5.0)
    lit, side = _hall(p, g, MEGA_SHOWROOM, 0, wall, GOTHIC_STONE, None)
    for face, width in ((lit, long), (side, deep)):
        _pane(p, face, 0, width, 0, 0.9, GOTHIC_SHADE)
        _clock_ashlar(p, face, width, 0.9, wall, rng, GOTHIC_STONE, course=0.5, quoins=None)
        _ledge(p, face, 0, width, 0.9, 0.12, 0.16, GOTHIC_DRESSED)
    bays, door = 4, 1
    step = long / bays
    for k in range(bays):
        s = step * (k + 0.5)
        if k == door:
            continue
        _gothic_window(p, lit, s - 1.15, s + 1.15, 1.3, 6.8, lights=2, glass=(70, 62, 58))
        for j, ds in enumerate((-0.55, 0.55)):
            _pane(p, lit, s + ds - 0.24, s + ds + 0.24, 1.3, 3.9 - 0.3 * j, CLOCK_WALNUT, 0.01)
            _clock_dial(p, lit, s + ds, 3.4 - 0.3 * j, 0.2, 0.02, time=(10 - 3 * j, 10))
        _rod(p, lit, (s - 1.0, 4.4), (s + 1.0, 4.4), 0.08, CLOCK_DARK_WALNUT, 0.01)
        for ds in (-0.6, 0.05, 0.65):
            _clock_dial(p, lit, s + ds, 4.75, 0.24, 0.02, time=(rng.randrange(12), 50))
        glare = [(s - 1.0, 1.4), (s - 0.6, 1.4), (s + 0.5, 6.0), (s + 0.1, 6.0)]
        p.glaze(_clock_on(lit, glare, 0.02), CY_SPARK, 0.18)
    for k in range(1, bays):
        _gothic_buttress(p, g, lit, step * k, wall - 0.2, GOTHIC_STONE)
    ds = deep / 2
    _gothic_window(p, side, ds - 2.0, ds + 2.0, 1.6, 7.0, lights=3)
    _shadow(p, lit, 0, long, wall - 0.4, wall, 0.25)
    apex = wall + rise + 0.5
    gable = [side.at(-0.1, wall - 0.05), side.at(deep + 0.1, wall - 0.05), side.at(ds, apex)]
    front = Slope((u0, v0, wall), (1, 0), (0, 1), rise / ds, long, ((0.0, ds), (long, ds)))
    back = Slope((u1, v1, wall), (-1, 0), (0, -1), rise / ds, long, ((0.0, ds), (long, ds)))
    _roof_plane(p, g, back, shade(GOTHIC_SLATE, 0.62), "slate", rng)
    p.polygon(gable, side.tone(GOTHIC_STONE))
    _clock_ashlar_triangle(p, side, deep, wall, apex, rng)
    rz = wall + 1.9
    p.polygon(_clock_on(side, _clock_ring(ds, rz, 0.9), 0.02), side.tone(GOTHIC_DRESSED))
    p.polygon(_clock_on(side, _clock_ring(ds, rz, 0.7), 0.03), side.tone(CLOCK_GLASS))
    _roof_plane(p, g, front, GOTHIC_SLATE, "slate", rng)
    for q0, q1 in (((-0.3, wall), (ds, apex)), ((ds, apex), (deep + 0.3, wall))):
        _rod(p, side, q0, q1, 0.45, GOTHIC_DRESSED, 0.0)
    for a in (2.5, long - 2.5):
        _gothic_lucarne(p, g, front, a, 2.0)
    um, vm = (u0 + u1) / 2, (v0 + v1) / 2
    ridge = wall + rise
    _clock_prism(p, g, um, vm, 0.7, ridge - 0.3, ridge + 1.6, GOTHIC_LEAD, 8)
    _clock_spire(p, g, um, vm, 0.8, ridge + 1.6, ridge + 5.2, GOTHIC_LEAD, ribs=CLOCK_GILT)
    x, y = g.at(um, vm, ridge + 5.2)
    _bar(p, (x, y), (x, y - 0.8 * M), 0.08 * M, CLOCK_GILT)
    face = Face(g, u0, v0 - 0.1, True)
    _gothic_parapet(p, face, 0, long, wall, 0.8, GOTHIC_DRESSED, shade(GOTHIC_SLATE, 0.9))
    _mega_porch(p, g, lit, step * door + 0.6, step * (door + 1) - 0.6, rng)


def _mega_porch(p: Painter, g: Frame, lit: Face, s0: float, s1: float, rng: random.Random) -> None:
    """A gabled porch of honey stone jutting from the showroom's front from `s0` to `s1` along
    it: a pointed doorway with green doors, a steep slate gablet edged in gilt, and steps."""
    pu0, pv0 = lit.ground(s0, 2.0)
    pu1, _ = lit.ground(s1)
    v0 = lit.v
    plit, pside = _hall(p, g, (pu0, pu1, pv0, v0), 0, 4.4, GOTHIC_STONE, None)
    pw = pu1 - pu0
    for fc, width in ((plit, pw), (pside, 2.0)):
        _clock_ashlar(p, fc, width, 0.0, 4.4, rng, GOTHIC_STONE, course=0.5, quoins=None)
    doorway = _clock_arch(pw / 2 - 0.85, pw / 2 + 0.85, 0.0, 3.4, True)
    p.polygon(_clock_on(plit, doorway), plit.tone(shade(GOTHIC_STONE, 0.45)))
    _pane(p, plit, pw / 2 - 0.6, pw / 2 + 0.6, 0.4, 2.6, GRAND_GREEN, 0.01)
    pz = 4.3 + pw * 0.7
    for edge, tone in ((pu0 - 0.15, 1.1), (pu1 + 0.15, 0.78)):
        plane = [
            g.at(edge, pv0 - 0.15, 4.3),
            g.at(pu0 + pw / 2, pv0 - 0.15, pz),
            g.at(pu0 + pw / 2, v0 + 0.5, pz),
            g.at(edge, v0 + 0.5, 4.3),
        ]
        p.polygon(plane, shade(GOTHIC_SLATE, tone))
    gable = [plit.at(-0.15, 4.3), plit.at(pw + 0.15, 4.3), plit.at(pw / 2, pz)]
    p.polygon(gable, plit.tone(GOTHIC_DRESSED))
    for q0, q1 in (((-0.15, 4.3), (pw / 2, pz)), ((pw / 2, pz), (pw + 0.15, 4.3))):
        _rod(p, plit, q0, q1, 0.3, CLOCK_GILT, 0.02)
    _steps(p, g, plit, pw / 2 - 1.0, pw / 2 + 1.0, 0.45, 0.8, GOTHIC_DRESSED)


def _mega_foundry(p: Painter, g: Frame, rng: random.Random) -> None:
    """The brass foundry behind the forecourt where wheels, bells and bezels are cast: a low
    shed of honey stone under slates, its wide door open on the glow of the furnace, a square
    stone chimney with a wisp of smoke, and brass ingots and a moulder by its door."""
    u0, u1, v0, v1 = MEGA_FOUNDRY
    long, deep = u1 - u0, v1 - v0
    wall = 4.4
    _mega_cast(p, g, MEGA_FOUNDRY, 3.0)
    lit, side = _hall(p, g, MEGA_FOUNDRY, 0, wall, GOTHIC_STONE, None)
    for face, width in ((lit, long), (side, deep)):
        _pane(p, face, 0, width, 0, 0.6, GOTHIC_SHADE)
        _clock_ashlar(
            p, face, width, 0.6, wall, rng, GOTHIC_STONE, course=0.5, quoins=GOTHIC_DRESSED
        )
    door = _clock_arch(long / 2 - 1.3, long / 2 + 1.3, 0.0, 3.4, False)
    p.polygon(_clock_on(lit, door), lit.tone((60, 40, 30)))
    x, y = lit.at(long / 2, 1.0)
    p.soft([(x - 1.0 * M, y - 1.2 * M, x + 1.0 * M, y + 0.6 * M)], (255, 170, 70), 0.55, 0.4)
    for s in (0.9, long - 0.9):
        _gothic_window(p, lit, s - 0.4, s + 0.4, 1.4, 3.4, lights=1)
    for s in (2.0, 6.0):
        _gothic_window(p, side, s - 0.45, s + 0.45, 1.4, 3.5, lights=1)
    _cy_gable(
        p,
        g,
        MEGA_FOUNDRY,
        wall,
        2.6,
        GOTHIC_SLATE,
        GOTHIC_STONE,
        rng,
        eave=0.3,
        verge=0.25,
        barge=GOTHIC_DRESSED,
    )
    cu, cv = u0 + 1.4, v1 - 1.6
    stack = _straight(cu, cv)
    _block(p, g, stack, (-0.55, 0.55), (-0.55, 0.55), (0.0, 11.0), GOTHIC_STONE, GOTHIC_DRESSED)
    _block(p, g, stack, (-0.7, 0.7), (-0.7, 0.7), (10.4, 10.9), GOTHIC_DRESSED, GOTHIC_DRESSED)
    _block(p, g, stack, (-0.45, 0.45), (-0.45, 0.45), (10.9, 11.1), CLOCK_DARK, (30, 26, 26))
    x, y = g.at(cu, cv, 11.2)
    p.soft(
        [
            (x - 0.5 * M, y - 1.4 * M, x + 0.6 * M, y),
            (x + 0.2 * M, y - 2.8 * M, x + 1.6 * M, y - 1.2 * M),
        ],
        (200, 196, 198),
        0.7,
        0.3,
    )
    for k in range(4):
        _block(
            p,
            g,
            _straight(u0 + 1.0 + 0.5 * k, v0 - 1.4),
            (-0.2, 0.2),
            (-0.35, 0.35),
            (0.0, 0.25),
            CLOCK_BRASS,
            shade(CLOCK_BRASS, 1.15),
        )
    _cy_person(p, g, u0 + 4.6, v0 - 1.2, (70, 64, 58), apron=(110, 84, 60), facing=-1)


def mega_clock_maker() -> Sprite:
    """A great clock works in Victorian Gothic filling its cell: a clock tower of honey stone
    75 m to the point of its spire, panelled in tiers of blind arches between corner shafts, a
    great dial on both its faces in a square gilt frame, an open belfry of pointed arches and a
    steep cast-iron spire with gilt crockets; beside it a long Gothic workshop hall of buttressed
    bays with a pierced parapet, a steep slate roof with iron cresting and a lead fleche, and a
    gable end with a rose window. Before them a flagstone forecourt with gas lamps, people, and a
    dray carrying out a new tower dial; at its side the showroom, a lofty Gothic hall with
    clocks in its pointed windows, a gabled porch and a lead fleche; beyond the hall's end the
    brass foundry with its stone chimney; and before the tower the works' garden of gravel
    walks and box hedges round a floral clock, with lime trees, benches and people strolling."""
    rng = random.Random(1733)
    p = Painter(74, 110, (37, 88))
    f = _cy_frame(*MEGA_MIDDLE)
    g = _cy_frame(0.0, 0.0)
    tower, hall = _mega_shifted(MEGA_TOWER), _mega_shifted(MEGA_HALL)
    su0, su1, sv0, sv1 = MEGA_SHOWROOM
    fu0, fu1, fv0, fv1 = MEGA_FOUNDRY
    cu, _ = MEGA_FLORAL
    _mega_yard(
        p,
        g,
        [
            (tower[0] - 1.6, tower[2]),
            (hall[0], tower[2]),
            (hall[0], hall[2]),
            (hall[1] + 1.2, hall[2]),
            (hall[1] + 1.2, -1.6),
            (su0 - 1.0, -1.6),
            (su0 - 1.0, sv1 + 0.8),
            (cu + 1.4, sv1 + 0.8),
            (cu + 1.4, -2.4),
            (tower[0] - 1.6, -2.4),
        ],
        "flagstones",
        31,
        kerb=True,
    )
    _mega_yard(
        p,
        g,
        [
            (su0 - 1.0, sv1 + 0.8),
            (su0 + 1.0, sv1 + 0.8),
            (su0 + 1.0, sv0 - 3.6),
            (su1 + 1.0, sv0 - 3.6),
            (su1 + 1.0, sv0),
            (su0 - 1.0, sv0),
        ],
        "flagstones",
        32,
        kerb=True,
    )
    _mega_yard(
        p,
        g,
        [
            (fu0 - 1.0, fv0 - 2.6),
            (fu1 + 1.0, fv0 - 2.6),
            (fu1 + 1.0, fv1 + 0.8),
            (fu0 - 1.0, fv1 + 0.8),
        ],
        "setts",
        33,
    )
    _mega_cast(p, g, tower, 9.0, 0.24)
    _mega_tower(p, f, rng)
    _mega_tower_corners(p, f, rng)
    _mega_cast(p, g, hall, 7.0)
    _mega_hall(p, f, rng)
    _mega_foundry(p, g, rng)
    u0, _, _, _ = MEGA_HALL
    _, tu1, _, _ = MEGA_TOWER
    for u in (tu1 + 1.2, u0 + 12.0, u0 + 23.0, u0 + 33.0):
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
    _mega_garden(p, g, rng)
    _mega_showroom(p, g, rng)
    for u, flower in ((su0 + 1.2, MEGA_FLOWERS[0]), (su1 - 1.2, MEGA_FLOWERS[1])):
        _clock_tub(p, g, u, sv0 - 1.2, flower, rng)
    _cy_person(
        p,
        g,
        su0 + 6.0,
        sv0 - 2.6,
        (52, 60, 92),
        skirt=(40, 46, 80),
        hat="bonnet",
        hat_colour=(236, 226, 200),
        facing=1,
    )
    _cy_person(
        p, g, su0 + 7.0, sv0 - 2.2, (36, 36, 40), hat="bowler", hat_colour=(26, 26, 30), facing=-1
    )
    _cy_person(p, g, su0 + 10.5, sv0 - 2.8, (120, 96, 70), facing=1)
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


# The great mirror works' palace, glass hall and silvering sheds (u0, u1, v0, v1), in metres round
# the middle of its cell, with the palace's walls' height and roof's rise and the glass hall's.
MIRROR_PALACE: Ground = (-16.0, 12.0, 10.0, 20.0)
PALACE_HIGH, PALACE_RISE = 11.6, 3.6
MIRROR_VAULT: Ground = (-27.0, -5.0, -8.0, 2.0)
VAULT_WALL = 4.2
MIRROR_SHEDS: Ground = (7.0, 25.0, -11.0, 3.0)
SHED_HIGH, SHED_RISE = 4.8, 2.6
VAULT_FRAME: RGB = (236, 236, 228)
VAULT_GLASS: RGB = (170, 206, 226)


def _mega_palace_front(
    p: Painter, face: Face, width: float, count: int, skip: tuple[int, ...] = ()
) -> None:
    """A front of the palace `width` across in `count` bays: a stone plinth, rusticated cream
    render, a tall round-headed window of mirror glass in every bay but those in `skip` with a
    shorter one over it, a gilt pilaster of the giant order between every two bays, a string
    course banded in gilt, and a frieze with a gilt band under the cornice."""
    high = PALACE_HIGH
    top = high - 1.1
    _pane(p, face, 0, width, 0, 0.7, MIRROR_STONE)
    _ledge(p, face, -0.04, width + 0.04, 0.7, 0.1, 0.1, MIRROR_DRESSED)
    z = 1.1
    while z < 6.4:
        _rod(p, face, (0, z), (width, z), 0.025, shade(MIRROR_CREAM, 0.9))
        z += 0.45
    step = width / count
    for k in range(count):
        if k in skip:
            continue
        s = step * (k + 0.5)
        wide = min(1.6, step - 1.1)
        _cy_mirror_window(p, face, s, wide, 1.4, 6.0)
        _cy_mirror_window(p, face, s, wide * 0.8, 7.4, top - 0.4)
    _ledge(p, face, -0.04, width + 0.04, 6.75, 0.16, 0.2, MIRROR_DRESSED)
    _rod(p, face, (0, 6.62), (width, 6.62), 0.1, CLOCK_GILT, 0.17)
    for k in range(count + 1):
        _mirror_pilaster(p, face, min(max(step * k, 0.2), width - 0.2), 0.7, top)
    _pane(p, face, 0, width, top, high, MIRROR_DRESSED)
    _rod(p, face, (0, top + 0.35), (width, top + 0.35), 0.16, CLOCK_GILT, 0.02)
    _ledge(p, face, -0.2, width + 0.2, high + 0.05, 0.34, 0.26, MIRROR_DRESSED)


def _mega_palace(p: Painter, g: Frame, rng: random.Random) -> None:
    """The palace of the works, where mirrors are silvered, framed and shown: a cream hall 28 m
    long and 12 m high on a stone plinth, two tiers of round-headed windows glazed with mirror
    glass shining with the sky between gilt pilasters of the giant order, a frieze with a gilt
    band under a cornice, a frontispiece of three bays standing forward in its middle with
    gilt-panelled doors up steps under a pediment holding a round mirror window, a slate roof
    with a pediment over its end, and a great glazed dome banded in gold on its ridge."""
    u0, u1, v0, v1 = MIRROR_PALACE
    long, deep = u1 - u0, v1 - v0
    high = PALACE_HIGH
    bays, door = 9, 4
    step = long / bays
    _mega_cast(p, g, MIRROR_PALACE, 7.0)
    lit, side = _hall(p, g, MIRROR_PALACE, 0, high, MIRROR_CREAM, None)
    _mega_palace_front(p, lit, long, bays, (door - 1, door, door + 1))
    _mega_palace_front(p, side, deep, 3)
    _shadow(p, lit, 0, long, high - 0.45, high, 0.25)
    out = 0.9
    a, b = u0 + step * (door - 1), u0 + step * (door + 2)
    plit, pside = _hall(p, g, (a, b, v0 - out, v0), 0, high, MIRROR_CREAM, None)
    _mega_palace_front(p, plit, b - a, 3, (1,))
    _mega_palace_front(p, pside, out, 1, (0,))
    _shadow(p, plit, 0, b - a, high - 0.45, high, 0.25)
    _mirror_door(p, g, plit, (b - a) / 2)
    _cy_mirror_window(p, plit, (b - a) / 2, 1.3, 7.4, high - 1.5)
    eave, verge = 0.35, 0.3
    front, back = _cy_gable(
        p,
        g,
        MIRROR_PALACE,
        high + 0.05,
        PALACE_RISE,
        MIRROR_SLATE,
        MIRROR_CREAM,
        rng,
        dress=lambda wall: _mirror_pediment(p, wall),
        barge=MIRROR_DRESSED,
        eave=eave,
        verge=verge,
    )
    roof = Roof((front, back))
    um, rise = (a + b) / 2, 2.4
    base = high + 0.3
    apex = base + rise
    meet = v0 - eave + (apex + 0.1 - front.origin[2]) / front.pitch
    foot = v0 - eave + (base - front.origin[2]) / front.pitch
    for edge, tone in ((a - 0.25, 1.0), (b + 0.25, 0.7)):
        plane = [
            g.at(edge, v0 - out - 0.3, base),
            g.at(um, v0 - out - 0.3, apex + 0.1),
            g.at(um, meet, apex + 0.1),
            g.at(edge, foot, base),
        ]
        p.polygon(plane, shade(MIRROR_SLATE, tone), shade(MIRROR_SLATE, 0.6))
    pface = Face(g, a, v0 - out, True)
    w = b - a
    p.polygon(
        [pface.at(0, base - 0.25), pface.at(w, base - 0.25), pface.at(w / 2, apex)],
        pface.tone(MIRROR_CREAM),
    )
    _rod(p, pface, (0.3, base), (w - 0.3, base), 0.14, CLOCK_GILT, 0.02)
    for q0, q1 in (
        ((-0.3, base - 0.1), (w / 2, apex + 0.05)),
        ((w / 2, apex + 0.05), (w + 0.3, base - 0.1)),
    ):
        _rod(p, pface, q0, q1, 0.34, MIRROR_DRESSED, 0.05)
        _rod(p, pface, (q0[0], q0[1] + 0.14), (q1[0], q1[1] + 0.14), 0.08, CLOCK_GILT, 0.08)
    cz = base + rise * 0.38
    p.polygon(_clock_on(pface, _clock_ring(w / 2, cz, 0.72), 0.02), pface.tone(CLOCK_GILT))
    _mirror_glass(p, pface, _clock_ring(w / 2, cz, 0.56, 20), 0.03, flash=1.4)
    x, y = pface.at(w / 2, apex + 0.1)
    _bar(p, (x, y), (x, y - 0.8 * M), 0.1 * M, CLOCK_GILT)
    p.blob(x - 0.2 * M, y - 1.05 * M, x + 0.2 * M, y - 0.7 * M, CLOCK_GILT_LIGHT)
    uc, vc = (u0 + u1) / 2, (v0 + v1) / 2
    base = high + PALACE_RISE + 0.05
    _cy_cut_box(
        p,
        g,
        (uc - 2.7, uc + 2.7, vc - 2.7, vc + 2.7),
        base,
        shade(MIRROR_SLATE, 1.1),
        roof,
        shade(MIRROR_DRESSED, 1.05),
    )

    def drum(facet: Facet, width: float) -> None:
        glass = [(0.15, base + 0.3), (width - 0.15, base + 0.3)]
        glass += [(width - 0.15, base + 2.1), (0.15, base + 2.1)]
        _mirror_glass(p, facet, glass, 0.01)
        _rod(p, facet, (0.05, base), (0.05, base + 2.4), 0.12, CLOCK_GILT, 0.02)

    _clock_prism(p, g, uc, vc, 2.6, base, base + 2.4, MIRROR_DRESSED, 8, drum)
    _clock_prism(p, g, uc, vc, 2.8, base + 2.4, base + 2.75, CLOCK_GILT, 8)
    _clock_dome(p, g, uc, vc, base + 2.75, 2.7, 3.1, MIRROR_DOME, rib=CLOCK_GILT)
    x, y = g.at(uc - 1.0, vc - 1.0, base + 4.4)
    p.glaze(
        [
            (x - 0.25 * M, y - 0.6 * M),
            (x + 0.1 * M, y - 0.65 * M),
            (x + 0.45 * M, y + 0.9 * M),
            (x + 0.1 * M, y + 0.92 * M),
        ],
        CY_SPARK,
        0.7,
    )
    _clock_prism(p, g, uc, vc, 0.55, base + 5.7, base + 6.5, MIRROR_DRESSED, 8)
    _clock_dome(p, g, uc, vc, base + 6.5, 0.6, 0.6, CLOCK_GILT)
    tip = g.at(uc, vc, base + 7.1)
    _bar(p, tip, (tip[0], tip[1] - 1.1 * M), 0.09 * M, CLOCK_GILT)
    _mirror_flash(p, tip[0], tip[1] - 1.2 * M, 1.3)


def _mega_vault(p: Painter, g: Frame, rng: random.Random) -> None:
    """The grinding and polishing hall, built like a crystal palace: walls of glass in white
    cast-iron frames on a stone plinth, and over them a barrel vault of glass on white iron
    ribs, the sky shining in it and its end closed by a great fan of glass; its doors open on
    the benches where the plates are ground."""
    u0, u1, v0, v1 = MIRROR_VAULT
    long, deep = u1 - u0, v1 - v0
    wall, r = VAULT_WALL, (v1 - v0) / 2
    vc = (v0 + v1) / 2
    _mega_cast(p, g, MIRROR_VAULT, 6.0)
    steps = 12

    def at(t: float) -> tuple[float, float]:
        return vc - r * math.cos(t), wall + r * math.sin(t)

    turns = [math.pi * k / steps for k in range(steps + 1)]
    for t0, t1 in pairwise(turns[steps // 2 :]):
        (a0, z0), (a1, z1) = at(t0), at(t1)
        p.polygon(
            [g.at(u0, a0, z0), g.at(u1, a0, z0), g.at(u1, a1, z1), g.at(u0, a1, z1)],
            shade(VAULT_GLASS, 0.74),
        )
    lit, side = _hall(p, g, MIRROR_VAULT, 0, wall, VAULT_FRAME, None)
    for face, width, bay in ((lit, long, 2.75), (side, deep, 2.5)):
        _pane(p, face, 0, width, 0, 0.7, MIRROR_STONE)
        _ledge(p, face, -0.04, width + 0.04, 0.7, 0.1, 0.1, MIRROR_DRESSED)
        count = round(width / bay)
        step = width / count
        for k in range(count):
            a = step * k
            if face.lit and k in (3, 4):
                continue
            _cy_glazing(
                p, face, a + 0.12, a + step - 0.12, 0.8, wall - 0.15, VAULT_GLASS, VAULT_FRAME, 2, 3
            )
        for k in range(count + 1):
            _rod(p, face, (step * k, 0.7), (step * k, wall), 0.18, VAULT_FRAME)
        _rod(p, face, (0, wall - 0.08), (width, wall - 0.08), 0.2, VAULT_FRAME)
    step = long / round(long / 2.75)
    _pane(p, lit, step * 3 + 0.2, step * 5 - 0.2, 0.0, 3.4, (70, 78, 84))
    _pane(p, lit, step * 3 + 0.3, step * 5 - 0.3, 0.0, 3.3, (96, 104, 108))
    for k in range(5):
        x, y = lit.at(step * 3 + 0.8 + 0.85 * k, 1.0, 0.0)
        p.blob(x - 0.25 * M, y - 0.1 * M, x + 0.25 * M, y + 0.08 * M, (196, 212, 220))
    for s, leaf in ((step * 3 + 0.2, -1), (step * 5 - 0.2, 1)):
        door = [lit.at(s, 0.0), lit.at(s, 3.4), lit.at(s + leaf * 0.6, 3.4, 1.0)]
        door.append(lit.at(s + leaf * 0.6, 0.0, 1.0))
        p.polygon(door, lit.tone(VAULT_FRAME, 0.9))
        _rod(p, lit, (s + leaf * 0.3, 0.2), (s + leaf * 0.3, 3.2), 0.05, (150, 156, 160), 0.5)
    lunette = [(deep / 2 - r * math.cos(t), wall + r * math.sin(t)) for t in turns]
    p.polygon(_clock_on(side, lunette), side.tone(VAULT_FRAME))
    inner = [(deep / 2 - (r - 0.25) * math.cos(t), wall + (r - 0.25) * math.sin(t)) for t in turns]
    bands = 6
    for k in range(bands):
        z0, z1 = wall + r * k / bands, wall + r * (k + 1.1) / bands
        band = _clip(
            _clock_on(side, [(0, z0), (deep, z0), (deep, z1), (0, z1)]), _clock_on(side, inner)
        )
        if len(band) > 2:
            colour = _mirror_mix(MIRROR_SKY_LOW, MIRROR_SKY_TOP, (k + 0.5) / bands)
            p.polygon(band, side.tone(colour))
    for t in turns[1:-1:2]:
        _rod(
            p,
            side,
            (deep / 2, wall),
            (deep / 2 - r * math.cos(t), wall + r * math.sin(t)),
            0.08,
            VAULT_FRAME,
        )
    for rr in (r * 0.45, r - 0.12):
        ring = [(deep / 2 - rr * math.cos(t), wall + rr * math.sin(t)) for t in turns]
        for q0, q1 in pairwise(ring):
            _rod(p, side, q0, q1, 0.1, VAULT_FRAME)
    for k, (t0, t1) in enumerate(pairwise(turns[: steps // 2 + 1])):
        (a0, z0), (a1, z1) = at(t0), at(t1)
        mid = (t0 + t1) / 2
        light = 0.9 + 0.3 * math.sin(mid) + 0.12 * math.cos(mid)
        colour = shade(_mirror_mix(MIRROR_SKY_LOW, VAULT_GLASS, 0.3 + 0.5 * k / steps), light)
        p.polygon([g.at(u0, a0, z0), g.at(u1, a0, z0), g.at(u1, a1, z1), g.at(u0, a1, z1)], colour)
        _bar(p, g.at(u0, a0, z0), g.at(u1, a0, z0), 0.06 * M, VAULT_FRAME)
    for k in range(int(long / 1.4) + 1):
        u = u0 + min(long, 1.4 * k)
        rib = [g.at(u, *at(t)) for t in turns[: steps // 2 + 1]]
        for a, b in pairwise(rib):
            _bar(p, a, b, (0.12 if k % 2 == 0 else 0.06) * M, VAULT_FRAME)
    glare = [g.at(u0 + 3.0, *at(0.5)), g.at(u0 + 6.0, *at(0.5)), g.at(u0 + 9.5, *at(1.3))]
    glare.append(g.at(u0 + 6.5, *at(1.3)))
    p.glaze(glare, CY_SPARK, 0.4)
    _bar(p, g.at(u0, vc, wall + r), g.at(u1, vc, wall + r), 0.14 * M, VAULT_FRAME)
    x, y = g.at(u1, vc, wall + r)
    _bar(p, (x, y), (x, y - 1.2 * M), 0.08 * M, CLOCK_GILT)
    p.blob(x - 0.18 * M, y - 1.4 * M, x + 0.18 * M, y - 1.05 * M, CLOCK_GILT_LIGHT)


def _mega_lantern(p: Painter, g: Frame, u0: float, u1: float, v: float, z: float) -> None:
    """A louvred vent along a ridge from `u0` to `u1` at `v`, `z` up, letting the silvering
    rooms' warm air out: slatted cream sides under a little slate roof."""
    lit, _ = _hall(p, g, (u0, u1, v - 0.55, v + 0.55), z, z + 0.75, MIRROR_DRESSED, None)
    s = 0.15
    while s < u1 - u0:
        _rod(p, lit, (s - 0.08, z + 0.1), (s + 0.08, z + 0.65), 0.05, shade(MIRROR_STONE, 0.8))
        s += 0.22
    _face(
        p,
        g,
        [(u0 - 0.15, v - 0.75, z + 0.75), (u1 + 0.15, v - 0.75, z + 0.75)]
        + [(u1 + 0.15, v, z + 1.15), (u0 - 0.15, v, z + 1.15)],
        MIRROR_SLATE,
        0.6,
    )
    _face(
        p,
        g,
        [
            (u1 + 0.15, v - 0.75, z + 0.75),
            (u1 + 0.15, v, z + 1.15),
            (u1 + 0.15, v + 0.75, z + 0.75),
        ],
        MIRROR_SLATE,
        0.6,
    )


def _mega_silvering(p: Painter, g: Frame, rng: random.Random) -> None:
    """The silvering sheds, two spans under twin slate roofs: cream walls on a stone plinth, tall
    windows and wide doors along their front, a round window in each gable, louvred vents along
    both ridges and the iron flue of the stove that warms the silvering tables smoking."""
    u0, u1, v0, v1 = MIRROR_SHEDS
    long, deep = u1 - u0, v1 - v0
    mid = (v0 + v1) / 2
    high, rise = SHED_HIGH, SHED_RISE
    _mega_cast(p, g, MIRROR_SHEDS, 4.0)
    lit, side = _hall(p, g, MIRROR_SHEDS, 0, high, MIRROR_CREAM, None)
    for face, width in ((lit, long), (side, deep)):
        _pane(p, face, 0, width, 0, 0.6, MIRROR_STONE)
        _ledge(p, face, -0.04, width + 0.04, 0.6, 0.1, 0.1, MIRROR_DRESSED)
        _pane(p, face, 0, width, high - 0.5, high, MIRROR_DRESSED)
    doors = (4.5, 13.5)
    for k in range(9):
        s = 1.0 + 2.0 * k
        if any(abs(s - d) < 1.2 for d in doors):
            continue
        _casement(p, lit, s, 1.2, 3.6, 1.0, MIRROR_CREAM, MIRROR_DRESSED, bars="sash", rng=rng)
    for d in doors:
        _pane(p, lit, d - 1.2, d + 1.2, 0.0, 3.4, shade(MIRROR_CREAM, 0.6))
        _pane(p, lit, d - 1.05, d + 1.05, 0.0, 3.3, (82, 74, 66))
        x, y = lit.at(d, 0.9, 0.0)
        p.soft([(x - 0.9 * M, y - 0.9 * M, x + 0.9 * M, y + 0.5 * M)], (250, 222, 160), 0.3, 0.4)
        _pane(p, lit, d - 0.8, d + 0.8, 0.9, 1.0, (196, 204, 210))
        _rod(p, lit, (d - 1.2, 3.4), (d + 1.2, 3.4), 0.18, MIRROR_DRESSED)
    for s in (1.6, 5.4, 8.6, 12.4):
        _casement(p, side, s, 1.2, 3.6, 0.9, MIRROR_CREAM, MIRROR_DRESSED, bars="sash", rng=rng)
    _shadow(p, lit, 0, long, high - 0.4, high, 0.22)

    def gable(wall: Wall) -> None:
        face = wall.face
        cs, cz = wall.width / 2, wall.base + (wall.apex - wall.base) * 0.42
        p.polygon(_clock_on(face, _clock_ring(cs, cz, 0.5), 0.02), face.tone(CLOCK_GILT))
        _mirror_glass(p, face, _clock_ring(cs, cz, 0.38, 16), 0.03)

    for span in ((u0, u1, mid, v1), (u0, u1, v0, mid)):
        _cy_gable(
            p,
            g,
            span,
            high + 0.05,
            rise,
            MIRROR_SLATE,
            MIRROR_CREAM,
            rng,
            dress=gable,
            barge=MIRROR_DRESSED,
            eave=0.3,
            verge=0.25,
        )
        vm = (span[2] + span[3]) / 2
        for a in (3.0, 10.5):
            _mega_lantern(p, g, u0 + a, u0 + a + 4.0, vm, high + rise - 0.15)
    fu, fv = u0 + 16.0, v1 - 1.6
    z = high + rise * 0.4
    _bar(p, g.at(fu, fv, z), g.at(fu, fv, high + rise + 2.6), 0.32 * M, (58, 60, 64))
    _bar(p, g.at(fu, fv, high + rise + 2.6), g.at(fu, fv, high + rise + 2.8), 0.5 * M, (40, 42, 46))
    x, y = g.at(fu, fv, high + rise + 2.9)
    p.soft(
        [
            (x - 0.4 * M, y - 1.2 * M, x + 0.5 * M, y),
            (x + 0.1 * M, y - 2.4 * M, x + 1.4 * M, y - 1.0 * M),
        ],
        (214, 212, 214),
        0.65,
        0.3,
    )


def _mega_pane_dray(p: Painter, g: Frame, u: float, v: float, rng: random.Random) -> None:
    """A flat dray at (u, v) along u with an A-frame rack of plates of mirror glass roped on it,
    its shafts down on the setts."""
    wood = (150, 112, 74)
    _cy_wheel(p, g, u - 1.4, v + 0.85, 0.55, shade(wood, 0.85))
    _cy_wheel(p, g, u + 1.4, v + 0.85, 0.55, shade(wood, 0.85))
    _block(
        p, g, _straight(u, v, 0.7), (-2.1, 2.1), (-0.85, 0.85), (0, 0.16), wood, shade(wood, 1.1)
    )
    for dv in (-0.5, 0.5):
        _bar(
            p, g.at(u + 2.1, v + dv, 0.78), g.at(u + 4.4, v + dv, 0.05), 0.08 * M, shade(wood, 0.8)
        )
    _mirror_rack(
        p,
        g,
        lambda a, s, h: (u - 1.9 + a, v - s * 0.5, 0.86 + h * 0.8),
        3.8,
        [(0.2, 1.1, 1.8), (1.4, 1.1, 1.9), (2.6, 1.0, 1.7)],
        0.98,
    )
    _cy_wheel(p, g, u - 1.4, v - 0.9, 0.55, wood)
    _cy_wheel(p, g, u + 1.4, v - 0.9, 0.55, wood)


def _mega_sand(p: Painter, g: Frame, u: float, v: float, r: float, rng: random.Random) -> None:
    """A heap of grinding sand `r` round at (u, v), lit on its left, with a shovel in it."""
    sand = (222, 198, 140)
    for k in range(5, 0, -1):
        rr = r * k / 5
        x, y = g.at(u, v, (5 - k) * 0.28)
        tone = shade(sand, 0.86 + 0.05 * (5 - k))
        p.blob(x - rr * M, y - rr * 0.5 * M, x + rr * M, y + rr * 0.5 * M, tone)
    x, y = g.at(u - r * 0.3, v - r * 0.2, 1.1)
    p.blob(x - 0.4 * r * M, y - 0.2 * r * M, x + 0.1 * r * M, y + 0.1 * r * M, shade(sand, 1.12))
    _bar(p, g.at(u + 0.3, v - 0.2, 1.0), g.at(u + 0.9, v - 0.5, 2.1), 0.07 * M, (120, 90, 60))


def mega_mirror_maker() -> Sprite:
    """A great mirror works filling its cell, built like a crystal palace: at its back the
    palace where plates are silvered, framed and shown, a cream hall 28 m long with tall
    round-headed windows of mirror glass between gilt pilasters, a pediment with a round mirror
    window flashing the sun and a great glazed dome banded in gold on its ridge; to one side the
    grinding hall, glass walls in white iron under a barrel vault of glass with a fan of glass
    closing its end and heaps of grinding sand by its doors; to the other the silvering sheds
    under twin roofs with louvred vents and a smoking stove flue. Before them a forecourt of
    flagstones where two men carry a big pane and a gilt-framed mirror flashes, and a stock yard
    of setts with racks of plates catching the sky, crates packed in straw and a dray loaded
    with panes."""
    rng = random.Random(2205)
    p = Painter(74, 50, (37, 30))
    g = _cy_frame(0.0, 0.0)
    pu0, pu1, pv0, _ = MIRROR_PALACE
    vu0, vu1, vv0, vv1 = MIRROR_VAULT
    su0, su1, sv0, sv1 = MIRROR_SHEDS
    _mega_yard(
        p,
        g,
        [(vu0 + 1.4, vv1 + 0.6), (vu0 + 1.4, pv0), (pu1 + 1.0, pv0), (pu1 + 1.0, sv1 + 0.6)]
        + [(su0 - 0.6, sv1 + 0.6), (su0 - 0.6, vv1 + 0.6)],
        "flagstones",
        51,
        kerb=True,
    )
    _mega_yard(
        p,
        g,
        [(vu1 + 0.6, vv1 + 0.6), (su0 - 0.6, vv1 + 0.6), (su0 - 0.6, sv0 - 0.6)]
        + [(su1 + 0.6, sv0 - 0.6), (su1 + 0.6, sv0 - 6.4), (14.0, -20.6), (-2.0, -22.0)]
        + [(-12.0, -22.4), (-22.0, -15.6), (vu0 + 2.0, vv0 - 0.6), (vu1 + 0.6, vv0 - 0.6)],
        "setts",
        52,
    )
    _mega_palace(p, g, rng)
    _mega_vault(p, g, rng)
    _mega_silvering(p, g, rng)
    _mirror_framed(p, g, pu0 + 17.6, pv0 - 1.6, 1.1, 2.4)
    _mirror_carried(p, g, pu0 + 9.0, pv0 - 3.4)
    _cy_person(
        p, g, pu0 + 13.0, pv0 - 2.4, (40, 40, 48), hat="bowler", hat_colour=(30, 30, 34), facing=1
    )
    _cy_person(
        p,
        g,
        pu0 + 13.8,
        pv0 - 2.8,
        (96, 60, 110),
        skirt=(60, 50, 96),
        hat="bonnet",
        hat_colour=(236, 226, 200),
        facing=-1,
    )
    for u, v in ((-1.5, -6.0), (-2.3, -6.8), (-0.7, -7.2)):
        _mirror_crate(p, g, u, v, rng)
    _mega_sand(p, g, vu0 + 4.0, vv0 - 2.6, 1.8, rng)
    _mega_sand(p, g, vu0 + 7.4, vv0 - 2.2, 1.3, rng)
    _cy_person(
        p,
        g,
        vu0 + 10.0,
        vv0 - 1.6,
        (70, 74, 86),
        sleeves=(232, 230, 222),
        apron=(236, 234, 226),
        facing=1,
    )
    racks = ((-18.0, -12.4), (-11.5, -12.4), (-5.0, -12.4), (-14.0, -17.8), (-7.5, -17.8))
    for k, (u, v) in enumerate(racks):
        _mirror_rack(
            p,
            g,
            lambda a, s, h, u=u, v=v: (u + a, v - s, h),
            5.2,
            [(0.2, 1.2, 2.0), (1.5, 1.4, 2.25), (3.0, 1.2, 1.9), (4.2, 0.9, 2.1)][: 3 + k % 2],
            0.96 + 0.02 * k,
        )
    for u, v in ((5.0, -15.4), (5.8, -16.2), (6.6, -15.2)):
        _mirror_crate(p, g, u, v, rng)
    for k, u in enumerate((su0 + 2.2, su0 + 11.2)):
        _mirror_rack(
            p,
            g,
            lambda a, s, h, u=u: (u + a, sv0 - 1.7 - s, h),
            3.0,
            [(0.2, 1.2, 2.0), (1.6, 1.2, 2.1)],
            1.02 - 0.03 * k,
        )
    _mega_pane_dray(p, g, 12.0, -17.2, rng)
    _cy_person(
        p, g, 9.0, -18.0, (88, 70, 58), sleeves=(232, 230, 222), apron=(236, 234, 226), facing=1
    )
    _mirror_carried(p, g, 1.4, -18.6)
    _mirror_flash(p, *g.at(pu0 + 17.9, pv0 - 1.8, 1.8), 1.6)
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
