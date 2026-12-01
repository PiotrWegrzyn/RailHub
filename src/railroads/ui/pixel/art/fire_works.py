"""Works of fire taking half a cell, modelled in metres round their anchor so they can lie on
either half or stand turned (railroads.ui.pixel.art.half_works): the iron foundry, its casting
hall glowing through an open door where a ladle pours, a cupola furnace beside it and a yard of
castings, and the tile works, an open drying shed of raw tiles, a vaulted kiln under its
chimney, an office roofed in green glazed tiles and pallets of tiles in the yard."""

import random

from railroads.ui.pixel.art.arms_and_rails import _rod3
from railroads.ui.pixel.art.commerce import _lamp_post
from railroads.ui.pixel.art.crafts import (
    BLACK_SAND,
    CELADON,
    CLAY,
    COBALT,
    CREAM_CLAY,
    CREAM_GLAZE,
    FURNACE_GLOW,
    MOULDING_SAND,
    OFFICE_WALL,
    PLANK,
    ROOF_TILE,
    SOOTED_BRICK,
    STOVE_GREEN,
    TILE_WHITE,
    _craft_bell,
    _craft_bottle_kiln,
    _craft_casement,
    _craft_cogwheel,
    _craft_cupola,
    _craft_drying_board,
    _craft_flasks,
    _craft_hack,
    _craft_kiln_block,
    _craft_log_pile,
    _craft_mound,
    _craft_open_shed,
    _craft_pipes,
    _craft_pot,
    _craft_pour,
    _craft_pug_mill,
    _craft_tile_panel,
    _craft_tile_stack,
    _craft_ware_stall,
    _craft_wheelset,
)
from railroads.ui.pixel.art.grand_fire import (
    GLAZE_AMBER,
    KILN_COAL,
    _fire_brick_wagon,
    _fire_casting_hall,
    _fire_clay_pit,
    _fire_crane_rail,
    _fire_crates,
    _fire_dome_kiln,
    _fire_gantry,
    _fire_gantry_leg,
    _fire_glazed_roof,
    _fire_glazing_shop,
    _fire_hack_shed,
    _fire_hung_bell,
    _fire_narrow_gauge,
    _fire_pot_range,
    _fire_ring_kiln,
    _fire_saggars,
    _fire_siding,
    _fire_square_stack,
    _fire_tile_rack,
    _fire_tiled_house,
)
from railroads.ui.pixel.art.half_works import girders, in_depth, lay_yard, site, stack
from railroads.ui.pixel.art.homes import Face, Frame, _hall, _pane, _rod
from railroads.ui.pixel.art.industry import (
    BRICK_FIRED,
    BRICK_ORANGE,
    DRESSING,
    GLASS_AMBER,
    GLASS_AQUA,
    GLASS_COBALT,
    GLASS_GREEN,
    GLASS_SEA,
    TIMBER,
    _brick_pallet,
    _brick_tub,
    _glass_baskets,
    _glass_carboys,
    _glass_cone,
    _glass_crates,
    _glass_cullet,
    _glass_house,
    _glass_lehr,
    _glass_packing,
    _glass_panes,
)
from railroads.ui.pixel.art.mega_fire import (
    FOUNDRY_ROOF,
    _foundry_pig_iron,
    _mfire_astride,
    _mfire_door,
    _mfire_man,
    _mfire_roof,
    _mfire_walls,
    _mfire_window,
)
from railroads.ui.pixel.art.painter import Painter, Point, Sprite, shade
from railroads.ui.pixel.art.parts import METRE

M = METRE

type Block = tuple[float, float, float, float]


def _casting_hall(p: Painter, f: Frame, block: Block, door: float, rng: random.Random) -> None:
    """The casting hall of soot-stained red brick under slate: round-headed windows glowing dimly
    from within, a great open door `door` along its lit wall where a ladle hung from the crane
    pours a white-hot stream into the moulds on the sand floor, its light spilling out over the
    yard, and a louvred monitor along its ridge letting the heat out."""
    u0, u1, v0, v1 = block
    high, rise = 7.0, 3.2
    lit, side = _mfire_walls(
        p, f, block, high, SOOTED_BRICK, rng, courses=(2.8,), dressing=shade(CREAM_GLAZE, 0.88)
    )
    soot = shade(SOOTED_BRICK, 0.58)
    width, deep = u1 - u0, v1 - v0
    for face, length in ((lit, width), (side, deep)):
        _pane(p, face, 0, length, 0.6, 1.3, soot)
        s = 1.6
        while s < length - 1.0:
            if not face.lit or abs(s - door) > 2.6:
                glow = FURNACE_GLOW if face.lit else shade(FURNACE_GLOW, 0.75)
                _mfire_window(p, face, s, 1.3, 2.0, 5.8, glow, CREAM_GLAZE)
            s += 2.6
    _mfire_door(p, lit, door, 4.2, 5.6, dressing=DRESSING, glow=(120, 52, 30))
    _craft_pour(p, f.at(u0, v0, high), f.at(u1, v0, high), width * M, door / width, high * M)
    x, y = lit.at(door, 0.2, 0.4)
    p.soft([(x - 3.4 * M, y - 0.6 * M, x + 2.2 * M, y + 2.2 * M)], (255, 166, 76), 0.4, 0.8)
    _mfire_roof(p, f, block, high, rise, FOUNDRY_ROOF, SOOTED_BRICK, rng)
    mid = (v0 + v1) / 2
    vent = (u0 + 2.5, u1 - 2.5, mid - 0.9, mid + 0.9)
    base = _mfire_astride(high, rise, deep / 2, 0.9)
    vlit, vside = _hall(p, f, vent, base, high + rise + 0.9, shade(SOOTED_BRICK, 0.8), None)
    for face, length in ((vlit, vent[1] - vent[0]), (vside, 1.8)):
        for k in range(3):
            z = high + rise - 0.25 + 0.34 * k
            _rod(p, face, (0.05, z), (length - 0.05, z), 0.12, (40, 34, 34))
    _mfire_roof(p, f, vent, high + rise + 0.9, 0.6, FOUNDRY_ROOF, SOOTED_BRICK, rng)


def _sand_bin(p: Painter, f: Frame, u: float, v: float, sand: tuple[int, int, int]) -> None:
    """A bay of planks 2.6 by 2.2 m, open to the front, heaped with moulding sand."""
    wood = shade(TIMBER, 0.85)
    _hall(p, f, (u, u + 2.6, v + 2.0, v + 2.2), 0, 1.0, wood, shade(wood, 1.15))
    _hall(p, f, (u, u + 0.2, v, v + 2.0), 0, 1.0, wood, shade(wood, 1.15))
    _craft_mound(p, *f.at(u + 1.4, v + 1.0), 1.2 * M, 1.3 * M, sand)
    _hall(p, f, (u + 2.4, u + 2.6, v, v + 2.0), 0, 1.0, wood, shade(wood, 1.15))


def foundry() -> Sprite:
    """An iron foundry: a casting hall 18 by 9 m of soot-stained red brick with a louvred
    monitor along its slate ridge, round-headed windows glowing dimly and a great open door
    through which a ladle hung from a crane pours a thin white-hot stream into moulds on the sand
    floor, its light spilling out over the yard; beside it a riveted cupola furnace on legs with
    a charging floor and ladder, its tap glowing into a ladle and sparks at its top, and pig iron
    stacked for it; bays of tan and black moulding sand and stacked moulding boxes; and a yard of
    grey castings: a cogwheel, pipes, a bell in its frame, street lamps and railway wheels."""
    rng = random.Random(1709)
    p, f = site(60, 22)
    lay_yard(
        p, f, [(-19, -12), (14, -12), (20, -4), (20, 12), (8, 12), (8, 1), (-19, 1)], "cinders", 4
    )
    hall = (-10.0, 8.0, 1.5, 10.5)
    door = 11.5
    in_depth(
        [
            (-1.0, 6.0, lambda: _casting_hall(p, f, hall, door, rng)),
            (15.8, 6.4, lambda: _foundry_pig_iron(p, f, 15.8, 6.4, 4)),
            (12.0, 8.6, lambda: _craft_cupola(p, *f.at(12.0, 8.6))),
            (-15.0, -3.0, lambda: _sand_bin(p, f, -16.0, -4.0, MOULDING_SAND)),
            (-12.0, -6.0, lambda: _sand_bin(p, f, -13.0, -7.2, BLACK_SAND)),
            (-6.0, -4.0, lambda: _craft_flasks(p, *f.at(-6.0, -4.0), 3)),
            (-4.0, -7.0, lambda: _craft_flasks(p, *f.at(-4.0, -7.0), 2)),
            (5.0, -5.0, lambda: _craft_bell(p, *f.at(5.0, -5.0))),
            (9.5, -3.0, lambda: _craft_cogwheel(p, *f.at(9.5, -3.0), 1.5 * M)),
            (8.0, -7.6, lambda: _craft_pipes(p, *f.at(8.0, -7.6), 4)),
            (14.5, -3.5, lambda: _craft_wheelset(p, *f.at(14.5, -3.5))),
            (13.0, -8.0, lambda: _lamp_post(p, *f.at(13.0, -8.0), 4.2)),
            (16.5, -5.5, lambda: _lamp_post(p, *f.at(16.5, -5.5), 4.2)),
            (1.0, -3.0, lambda: _mfire_man(p, f, 1.0, -3.0, (60, 58, 62))),
        ]
    )
    return p.sprite()


def _tile_office(p: Painter, f: Frame, block: Block, rng: random.Random) -> None:
    """The tile works' office of cream render on a stone plinth under a roof of green glazed
    tiles, a panel of blue-and-white glazed tiles set in its front, a door and casements."""
    u0, u1, v0, v1 = block
    high = 4.6
    lit, side = _hall(p, f, block, 0, high, OFFICE_WALL, None)
    for face, length in ((lit, u1 - u0), (side, v1 - v0)):
        _pane(p, face, 0, length, 0, 0.5, (176, 168, 150))
    width = u1 - u0
    _craft_tile_panel(
        p, f.at(u0, v0, high), f.at(u1, v0, high), width * M, (0.08, 0.5), (0.9 * M, 3.6 * M)
    )
    _pane(p, lit, width * 0.62, width * 0.8, 0, high - 1.6, (104, 66, 44))
    _craft_casement(
        p,
        f.at(u1, v0, high),
        f.at(u1, v1, high),
        (v1 - v0) * M,
        0.5,
        1.3 * M,
        (1.2 * M, 2.8 * M),
        (52, 62, 80),
    )
    _mfire_roof(p, f, block, high, 2.4, STOVE_GREEN, OFFICE_WALL, rng, cover="pantile")


def tile_works() -> Sprite:
    """A roof-tile and stove-tile works: a long drying shed 16 by 5.5 m open to the wind under a
    roof of its own red tiles, with racks of raw tiles drying on its shelves; a brick kiln with
    a glowing firing mouth under an earthed vault and a tall round chimney smoking; an office of
    cream render under a roof of green glazed tiles with a panel of blue-and-white glazed tiles
    set in its wall; a heap of cream clay, a horse-turned pug mill, two hacks of raw tiles
    drying under caps of boards, and pallets of finished roof tiles and green stove tiles stacked
    in the yard."""
    rng = random.Random(1880)
    p, f = site(60, 22)
    lay_yard(p, f, [(-20, -12), (14, -12), (20, -4), (20, 12), (-16, 12), (-20, 4)], "earth", 6)
    stacks = (
        (-3.0, -5.6, ROOF_TILE, 1.2),
        (-0.5, -7.0, ROOF_TILE, 1.5),
        (2.0, -7.0, ROOF_TILE, 1.0),
        (4.5, -7.0, STOVE_GREEN, 0.9),
        (-2.0, -8.0, ROOF_TILE, 0.9),
        (0.5, -8.0, STOVE_GREEN, 1.2),
        (3.0, -8.0, ROOF_TILE, 1.4),
    )
    in_depth(
        [
            (15.4, 9.2, lambda: stack(p, f, 15.4, 9.2, 24.0, (166, 80, 56), DRESSING, rng, 0.8)),
            (
                -6.0,
                8.6,
                lambda: _craft_open_shed(p, *f.at(-6.0, 8.0), 16 * M, 5.5 * M, 3.2 * M, 2.2 * M),
            ),
            (9.0, 6.0, lambda: _craft_kiln_block(p, *f.at(9.0, 6.0))),
            (
                -15.5,
                -1.0,
                lambda: _craft_mound(p, *f.at(-15.5, -1.0), 3.0 * M, 2.4 * M, CREAM_CLAY),
            ),
            (-6.0, 2.4, lambda: _craft_hack(p, *f.at(-6.0, 2.4), 7 * M)),
            (-6.0, 0.4, lambda: _craft_hack(p, *f.at(-6.0, 0.4), 7 * M)),
            (-12.0, -5.4, lambda: _craft_pug_mill(p, *f.at(-12.0, -5.4))),
            (12.0, -3.5, lambda: _tile_office(p, f, (9.0, 15.0, -6.0, -1.0), rng)),
            *(
                (u, v, lambda u=u, v=v, c=c, h=h: _craft_tile_stack(p, *f.at(u, v), c, h * M))
                for u, v, c, h in stacks
            ),
            (6.0, -2.4, lambda: _mfire_man(p, f, 6.0, -2.4, (96, 74, 56))),
        ]
    )
    return p.sprite()


def _yard_lay(p: Painter, f: Frame, boxes: list[Block], surface: str, seed: int) -> None:
    """Lays `surface` over each of `boxes` (u0, u1, v0, v1)."""
    for k, (u0, u1, v0, v1) in enumerate(boxes):
        lay_yard(p, f, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], surface, seed + k)


def big_foundry() -> Sprite:
    """An iron foundry grown large: a long casting hall of soot-stained red brick with a louvred
    monitor along its slate ridge and arched windows glowing, two great doors open on ladles
    pouring white-hot iron into the moulds, their light spilling over the yard; two riveted
    cupola furnaces side by side, tapping into ladles and throwing sparks; bays of tan and black
    moulding sand by stacked moulding boxes; and a crane yard where an iron travelling crane on
    rails carries a new bell over castings set out to be fetched: bells in their frames, railway
    wheels, a cogwheel, girders and pipes."""
    p, f = site(62, 24)
    _yard_lay(p, f, [(-21, -3, -10, 2), (-15, 18, -12, 3), (11, 19, 2, 13)], "cinders", 3)
    rails = (-8.0, -1.2)
    gantry: list[Point] = []

    def crane() -> None:
        for v in rails:
            _fire_crane_rail(p, f.at(-2.0, v), f.at(16.0, v))
        gantry.append(_fire_gantry(p, f.at(7.0, rails[1]), f.at(7.0, rails[0]), 7.5 * M, 0.55))

    in_depth(
        [
            (
                -2.0,
                7.0,
                lambda: _fire_casting_hall(
                    p, *f.at(-2.0, 6.2), 26 * M, 8.4 * M, 8 * M, (0.28, 0.62)
                ),
            ),
            (14.6, 8.6, lambda: _craft_cupola(p, *f.at(14.6, 8.6))),
            (14.6, 4.0, lambda: _craft_cupola(p, *f.at(14.6, 4.0))),
            (-18.5, -2.0, lambda: _sand_bin(p, f, -19.5, -3.0, MOULDING_SAND)),
            (-15.5, -5.5, lambda: _sand_bin(p, f, -16.5, -6.6, BLACK_SAND)),
            (-11.0, -1.0, lambda: _craft_flasks(p, *f.at(-11.0, -1.0), 3)),
            (-9.5, -3.4, lambda: _craft_flasks(p, *f.at(-9.5, -3.4), 2)),
            (-12.0, -8.0, lambda: _craft_flasks(p, *f.at(-12.0, -8.0), 2)),
            (6.0, -6.0, crane),
            (1.0, -5.0, lambda: _craft_bell(p, *f.at(1.0, -5.0))),
            (4.5, -3.4, lambda: _craft_cogwheel(p, *f.at(4.5, -3.4), 1.4 * M)),
            (10.5, -6.6, lambda: _craft_wheelset(p, *f.at(10.5, -6.6))),
            (12.5, -7.0, lambda: _craft_wheelset(p, *f.at(12.5, -7.0))),
            (14.0, -3.5, lambda: girders(p, f, 12.0, -4.6, 5.5, 3, (84, 90, 96))),
            (2.0, -7.4, lambda: _craft_pipes(p, *f.at(2.0, -7.4), 4)),
            (
                7.0,
                -6.0,
                lambda: (
                    _fire_hung_bell(p, *gantry[0], 2.0 * M),
                    _fire_gantry_leg(p, *f.at(7.0, rails[1]), 7.5 * M),
                ),
            ),
            (-4.0, -4.0, lambda: _mfire_man(p, f, -4.0, -4.0, (60, 58, 62))),
        ]
    )
    return p.sprite()


def big_glassworks() -> Sprite:
    """A big glassworks round two English glass cones of brick, hooped with iron and sooted at
    their smoking tops, their furnace mouths glowing with gathers of molten glass drawn out on
    blowpipes; a long brick glasshouse joining them, its arched windows glowing under a roof
    glazed in aqua with a glass lantern; a long lehr shed with amber windows and an aqua
    skylight; a packing house with a show window of coloured glass; and a yard of racks of window
    panes glinting aqua and sea green, crates and baskets of bottles in green, amber and cobalt,
    carboys in wicker, and heaps of coloured cullet."""
    p, f = site(62, 26)
    _yard_lay(p, f, [(-22, 20, -12, 0), (-20, -8, 0, 10), (7, 19, -1, 12)], "gravel", 5)
    in_depth(
        [
            (-14.5, 5.0, lambda: _glass_cone(p, *f.at(-14.5, 5.0), 5.0 * M, 24 * M)),
            (13.0, 6.2, lambda: _glass_cone(p, *f.at(13.0, 6.2), 4.4 * M, 20 * M)),
            (-1.0, 6.0, lambda: _glass_house(p, *f.at(-1.0, 6.0), (15 * M, 8 * M, 7 * M))),
            (13.5, -3.6, lambda: _glass_lehr(p, *f.at(13.0, -3.6), 11 * M, 4.5 * M)),
            (-3.0, -5.4, lambda: _glass_packing(p, *f.at(-3.0, -5.4), 8 * M, 4.5 * M)),
            (
                -18.0,
                -4.0,
                lambda: _glass_cullet(
                    p, *f.at(-18.0, -4.0), 2.6 * M, 2.2 * M, (GLASS_AQUA, GLASS_SEA, GLASS_GREEN)
                ),
            ),
            (
                -14.5,
                -7.5,
                lambda: _glass_cullet(
                    p, *f.at(-14.5, -7.5), 2.0 * M, 1.7 * M, (GLASS_COBALT, GLASS_AMBER, GLASS_AQUA)
                ),
            ),
            (-10.0, -1.6, lambda: _glass_panes(p, *f.at(-10.0, -1.6), 4.5, 2.8)),
            (-5.0, -1.8, lambda: _glass_panes(p, *f.at(-5.0, -1.8), 4.5, 2.8)),
            (
                4.0,
                -3.0,
                lambda: _glass_crates(
                    p, *f.at(4.0, -3.0), (GLASS_GREEN, GLASS_AMBER, GLASS_COBALT, GLASS_GREEN)
                ),
            ),
            (
                4.6,
                -4.8,
                lambda: _glass_crates(
                    p, *f.at(4.6, -4.8), (GLASS_COBALT, GLASS_GREEN, GLASS_AMBER)
                ),
            ),
            (
                5.5,
                -8.4,
                lambda: _glass_carboys(
                    p, *f.at(5.5, -8.4), (GLASS_GREEN, GLASS_AMBER, GLASS_GREEN, GLASS_COBALT)
                ),
            ),
            (
                10.0,
                -9.6,
                lambda: _glass_baskets(
                    p, *f.at(10.0, -8.2), (GLASS_AMBER, GLASS_GREEN, GLASS_COBALT)
                ),
            ),
        ]
    )
    return p.sprite()


def big_tile_works() -> Sprite:
    """A roof-tile and stove-tile works grown large: two long drying sheds open to the wind
    under roofs of the works' own red tiles with racks of raw tiles on their shelves, two brick
    kilns under ribbed vaults glowing at their firing mouths and a square brick stack between
    them, a glazing shop with its doors open on tubs of blue, green and white glaze and racks of
    glazed tiles drying before it, a heap of cream clay by a horse-turned pug mill, hacks and
    pallets of red roof tiles and green stove tiles, and an office of two storeys faced all over
    in blue-and-white tiles under a green glazed roof laid with amber diamonds."""
    p, f = site(62, 24)
    _yard_lay(p, f, [(-22, 20, -12, 4), (-13, 19, 4, 13)], "earth", 7)
    pallets = (
        (3.0, -6.4, ROOF_TILE, 1.2),
        (5.5, -6.4, ROOF_TILE, 1.5),
        (8.0, -6.4, STOVE_GREEN, 1.0),
        (10.5, -6.4, ROOF_TILE, 1.1),
        (4.0, -8.0, STOVE_GREEN, 1.3),
        (6.5, -8.0, ROOF_TILE, 0.9),
        (9.0, -8.0, ROOF_TILE, 1.4),
    )

    def office() -> None:
        top = _fire_tiled_house(p, *f.at(14.0, -2.4), 9 * M, 6 * M, 2, False)
        _fire_glazed_roof(p, top, 3.2 * M, STOVE_GREEN, GLAZE_AMBER)

    in_depth(
        [
            (
                -6.5,
                9.5,
                lambda: _craft_open_shed(p, *f.at(-7.0, 8.2), 14 * M, 5 * M, 3.2 * M, 2.2 * M),
            ),
            (10.4, 8.4, lambda: _fire_square_stack(p, *f.at(10.4, 8.4), 30 * M)),
            (4.4, 7.6, lambda: _craft_kiln_block(p, *f.at(4.4, 7.6))),
            (14.5, 3.8, lambda: _craft_kiln_block(p, *f.at(14.5, 3.8))),
            (
                -12.5,
                2.5,
                lambda: _craft_open_shed(p, *f.at(-13.0, 1.8), 14 * M, 5 * M, 3.2 * M, 2.2 * M),
            ),
            (0.5, 1.8, lambda: _fire_glazing_shop(p, *f.at(0.5, 1.8), 9 * M, 5 * M)),
            (
                -3.0,
                -2.2,
                lambda: _fire_tile_rack(
                    p, *f.at(-3.0, -2.2), 4.5 * M, (COBALT, TILE_WHITE, STOVE_GREEN, GLAZE_AMBER)
                ),
            ),
            (
                2.6,
                -2.2,
                lambda: _fire_tile_rack(
                    p, *f.at(2.6, -2.2), 4.5 * M, (STOVE_GREEN, TILE_WHITE, COBALT, TILE_WHITE)
                ),
            ),
            (14.0, -2.4, office),
            (
                -17.0,
                -5.0,
                lambda: _craft_mound(p, *f.at(-17.0, -5.0), 2.2 * M, 1.8 * M, CREAM_CLAY),
            ),
            (-11.5, -5.6, lambda: _craft_pug_mill(p, *f.at(-11.5, -5.6))),
            (-5.0, -6.2, lambda: _craft_hack(p, *f.at(-4.0, -6.2), 7 * M)),
            (-5.0, -8.2, lambda: _craft_hack(p, *f.at(-4.0, -8.2), 7 * M)),
            *(
                (u, v, lambda u=u, v=v, c=c, h=h: _craft_tile_stack(p, *f.at(u, v), c, h * M))
                for u, v, c, h in pallets
            ),
        ]
    )
    return p.sprite()


def big_potter() -> Sprite:
    """A pottery works round its yard, a potbank: a long throwing shed washed cream under
    terracotta pantiles with skylights for the throwers, three brick bottle kilns of different
    sizes bound with iron hoops, glowing at their mouths and smoking, bungs of fireclay saggars
    and a heap of coal by them, rows of boards of unfired pots drying in the yard by a heap of
    clay, and a two-storey ware warehouse with blue doors, taking-in doors under a hoist, crates
    of packed ware and a stall of finished ware glazed cobalt, green and cream."""
    p, f = site(62, 24)
    _yard_lay(p, f, [(-22, 20, -12, 4), (-14, 19, 4, 13)], "earth", 9)

    def store() -> None:
        _fire_pot_range(p, *f.at(9.0, -4.6), 14 * M, 6 * M, 7.6 * M, 3.4 * M, (0.2,))
        _taking_in(p, f, Face(f, 2.0, -7.6, True), 10.1, 7.6, 2)

    in_depth(
        [
            (
                -5.5,
                8.0,
                lambda: _fire_pot_range(
                    p, *f.at(-5.0, 7.6), 17 * M, 6 * M, 4.6 * M, 3.2 * M, (0.3, 0.7), True
                ),
            ),
            (8.5, 7.5, lambda: _craft_bottle_kiln(p, *f.at(8.5, 7.5), 1.1)),
            (15.5, 6.5, lambda: _craft_bottle_kiln(p, *f.at(15.5, 6.5), 0.85)),
            (16.0, 10.0, lambda: _craft_mound(p, *f.at(16.0, 10.0), 1.3 * M, 1.0 * M, KILN_COAL)),
            (12.5, 1.0, lambda: _craft_bottle_kiln(p, *f.at(12.5, 1.0), 1.0)),
            (4.0, 2.6, lambda: _fire_saggars(p, *f.at(4.0, 2.6), 5)),
            (5.2, 1.6, lambda: _fire_saggars(p, *f.at(5.2, 1.6), 4)),
            (18.0, 1.0, lambda: _craft_log_pile(p, *f.at(18.0, 1.0), 2.4 * M, 1.3 * M)),
            (-18.0, -1.0, lambda: _craft_mound(p, *f.at(-18.0, -1.0), 2.0 * M, 1.6 * M, CLAY)),
            *(
                (-9.0, v, lambda v=v: _craft_drying_board(p, *f.at(-9.0, v), 9 * M, 13))
                for v in (1.0, -1.0, -3.0, -5.0, -7.0)
            ),
            (9.0, -4.6, store),
            (-1.0, -7.8, lambda: _fire_crates(p, *f.at(-1.0, -7.8), (3, 2, 1))),
            (-6.5, -8.6, lambda: _craft_ware_stall(p, *f.at(-6.5, -8.6))),
            *(
                (u, v, lambda u=u, v=v, t=t, c=c: _craft_pot(p, *f.at(u, v), t * M, c, True))
                for u, v, t, c in (
                    (17.4, -3.6, 1.3, COBALT),
                    (18.2, -4.6, 1.0, CELADON),
                    (17.0, -5.8, 1.2, CREAM_GLAZE),
                )
            ),
        ]
    )
    return p.sprite()


def _taking_in(p: Painter, f: Frame, face: Face, s: float, high: float, floors: int) -> None:
    """A column of blue taking-in doors one over another `s` along `face`, one to each upper
    floor of a building `high` to its eaves, under a hoist beam with its rope and hook."""
    storey = high / floors
    for k in range(1, floors):
        z = k * storey + 0.3
        _pane(p, face, s - 0.9, s + 0.9, z - 0.1, z + 2.3, PLANK, o=0.02)
        _pane(p, face, s - 0.8, s + 0.8, z, z + 2.2, COBALT, o=0.04)
        _rod(p, face, (s, z), (s, z + 2.2), 0.06, shade(COBALT, 0.6), 0.05)
    u, v = face.ground(s, 0)
    _rod3(p, f, (u, v, high - 0.2), (u, v - 1.4, high - 0.2), 0.25, (70, 60, 52))
    _rod3(p, f, (u, v - 1.3, high - 0.2), (u, v - 1.3, high - 2.8), 0.05, (60, 56, 52))


def big_brickworks() -> Sprite:
    """A brickworks grown large round a Hoffmann ring kiln: its sooty oval pierced by arched
    wickets, one glowing, its feeding floor under a pantiled roof on posts and its tall chimney
    smoking from the middle; beside it a round downdraught kiln banded in iron under its dome,
    smoking; a clay pit dug in benches with tipping tubs on a narrow-gauge tramway at its rim;
    two long open sheds over hacks of cream green bricks; pallets of fired red bricks; and a
    siding where open wagons stand loaded with bricks."""
    p, f = site(62, 26)
    _yard_lay(p, f, [(-22, 20, -9, 3), (-9, 19, 3, 13)], "earth", 15)
    pallets = [
        (u, v, BRICK_FIRED if (k + j) % 3 else BRICK_ORANGE)
        for k, u in enumerate((10.0, 12.2, 14.4))
        for j, v in enumerate((-3.0, -5.4))
    ]

    def siding() -> None:
        _fire_siding(p, f.at(-15.0, -7.4), f.at(9.0, -7.4))

    in_depth(
        [
            (-14.0, 3.0, lambda: _fire_clay_pit(p, *f.at(-11.5, -1.0), 8, 8)),
            (3.0, 3.8, lambda: _fire_ring_kiln(p, *f.at(3.0, 3.8), 22, 40 * M)),
            (-13.0, -2.6, lambda: _fire_narrow_gauge(p, f.at(-17.5, -2.6), f.at(-8.5, -2.6))),
            (-14.0, -2.6, lambda: _brick_tub(p, *f.at(-14.0, -2.6))),
            (-12.0, -2.6, lambda: _brick_tub(p, *f.at(-12.0, -2.6))),
            (17.0, 3.5, lambda: _fire_dome_kiln(p, *f.at(17.0, 3.5))),
            (-1.0, -3.4, lambda: _fire_hack_shed(p, *f.at(-1.0, -3.4), 15)),
            *(
                (u, v, lambda u=u, v=v, c=c: _brick_pallet(p, *f.at(u, v), c))
                for u, v, c in pallets
            ),
            (-3.0, -7.4, siding),
            (-9.0, -7.4, lambda: _fire_brick_wagon(p, *f.at(-9.0, -7.4))),
            (-1.0, -7.4, lambda: _fire_brick_wagon(p, *f.at(-1.0, -7.4))),
        ]
    )
    return p.sprite()
