"""The towns and big cities among the example districts of the Godot trial: blocks between kerbs, with a square, a garden or a boulevard."""

from __future__ import annotations

import math

from district_kit import (
    BLOCKS,
    LOWER_LEFT,
    LOWER_RIGHT,
    UPPER_LEFT,
    UPPER_RIGHT,
    VIEWER,
    District,
    Spot,
)
from district_towns import BUSHES, garden

LEFT, TOP, NEAR, RIGHT = (0, 0), (1, 0), (0, 1), (1, 1)
"""The four blocks of a district as they lie on the screen."""
TOWNSFOLK = "gentleman gentleman lady lady lady couple couple mother_and_child boy girl"
STREETFOLK = "gentleman gentleman lady lady couple workman mother_and_child boy girl constable"
OF_1900 = "stroller stroller belle belle belle edwardian edwardian nursemaid newsboy postman"
OF_1930 = "flapper flapper dandy dandy housewife sailor_suit citizen"


def corners(block: tuple[int, int]) -> tuple[Spot, Spot]:
    """The two outer corners of a block between its kerbs."""
    (x0, x1), (y0, y1) = BLOCKS[block[0]], BLOCKS[block[1]]
    return (x0, y0), (x1, y1)


def lay_block(
    d: District, block: tuple[int, int], ground: str = "lawn", walk: float = 3.2
) -> tuple[Spot, Spot]:
    """Lays a block's pavement and what is inside it, and gives the corners of the line its houses stand on."""
    low, high = corners(block)
    d.block(low, high, walk=walk)
    inner = (low[0] + 2.0, low[1] + 2.0), (high[0] - 2.0, high[1] - 2.0)
    d.ground.box(ground, inner[0], inner[1], 1.2)
    return inner


def yards(
    d: District, low: Spot, high: Spot, kinds: tuple[tuple[str, ...], ...], fence: str = "pickets"
) -> None:
    """The ground behind the houses, shared out among those who live there: rows of gardens with fences between."""
    (x0, y0), (x1, y1) = low, high
    down, across = len(kinds), len(kinds[0])
    wide, deep = (x1 - x0) / across, (y1 - y0) / down
    for j, row in enumerate(kinds):
        for i, kind in enumerate(row):
            spot = (x0 + i * wide + 0.8, y0 + j * deep + 0.8)
            garden(d, kind, spot, (spot[0] + wide - 1.6, spot[1] + deep - 1.6))
    for i in range(across + 1):
        d.fence(
            fence,
            (x0 + i * wide, y0),
            (x0 + i * wide, y1),
            (deep / 2, y1 - y0 - deep / 2) if 0 < i < across else (),
            LOWER_LEFT,
        )
    for j in range(down + 1):
        d.fence(
            fence, (x0, y0 + j * deep), (x1, y0 + j * deep), (wide / 2,) if j else (), LOWER_RIGHT
        )


def passage(
    d: District, front: float, line: float, a: float, b: float, deep: float = 16.0, tree: str = ""
) -> None:
    """A gap between two houses paved through to the yard behind them, with a railing and a gate at the street."""
    level = front in (LOWER_RIGHT, UPPER_LEFT)
    inward = -1 if front in (LOWER_RIGHT, UPPER_RIGHT) else 1

    def at(along: float, back: float) -> Spot:
        return (along, line + inward * back) if level else (line + inward * back, along)

    low, high = at(a, 0), at(b, deep)
    d.ground.box(
        "arches",
        tuple(map(min, low, high, strict=False)),
        tuple(map(max, low, high, strict=False)),
        0.2,
    )
    d.fence("railings", at(a, 0.2), at(b, 0.2), [(b - a) / 2], front)
    if tree:
        d.tree(tree, *at((a + b) / 2, deep - 3.0), 0.75)


def town_square() -> District:
    """A town round its great square: a fountain inside two rings of pale stone, limes along two sides, a cafe under them and cabs at the
    kerb, blocks of tenements about it with gardens inside."""
    d = District("town_square", 41)
    d.streets()
    _square(d)

    # Left: a block nearly closed, its yard a garden.
    lay_block(d, LEFT)
    d.row(LOWER_RIGHT, 71.6, 9.4, "tenement_2", "tenement", 7.6, "tenement_green")
    d.row(LOWER_LEFT, 9.4, 9.4, "tenement_rose", 4.2, "house_white", "tenement_buff")
    d.row(UPPER_RIGHT, 71.6, 9.4, "tenement_brown")
    d.row(UPPER_LEFT, 9.4, 36.0, "house_yellow", "house")
    passage(d, LOWER_RIGHT, 71.6, 45.8, 53.4, 20.0)
    passage(d, LOWER_LEFT, 9.4, 27.6, 31.8, 13.0)
    d.ground.box("arches", (22.4, 46.0), (58.6, 58.8), 1.0)
    d.ground.line("gravel", [(49.6, 48.0), (49.6, 24.0), (30.0, 24.0), (30.0, 48.0)], 0.7)
    d.ground.disc("gravel", (40.0, 36.0), 3.4)
    d.ground.line("gravel", [(30.0, 36.0), (49.6, 36.0)], 0.7)
    d.tree("chestnut", 40.0, 36.0, 0.85)
    for x, y, kind in (
        (26.0, 20.0, "maple"),
        (54.6, 27.0, "birch"),
        (55.0, 40.0, "lilac"),
        (34.6, 29.8, "lilac_white"),
        (45.0, 42.0, "hazel"),
    ):
        d.tree(kind, x, y, 0.85)
    d.put("round_bench", 40.0, 38.4, LOWER_RIGHT, worn=False)
    for x, y, kind, facing in (
        (45.0, 29.6, "bed", 0),
        (34.6, 42.0, "bed", 90),
        (63.0, 40.0, "bed", 90),
        (66.6, 40.0, "bed", 90),
        (63.6, 50.0, "washing", 180),
    ):
        d.put(kind, x, y, facing, worn=False)
    d.put("washing", 26.6, 40.0, LOWER_LEFT)
    d.put("washing", 26.6, 30.6, LOWER_LEFT)
    d.put("swing", 58.0, 33.6, 160)
    d.put("woodpile", 25.0, 57.0, LOWER_RIGHT, worn=False)
    d.put("coal_cart", 37.0, 52.0, 20, worn=False)
    d.crowd("workman boy girl lady", (24.0, 26.0), (58.0, 57.0), 9)

    # Top: tenements to the square's corner, houses in their gardens further off.
    lay_block(d, TOP)
    d.row(LOWER_RIGHT, 71.6, 81.4, "tenement_buff", "tenement_rose", 7.6, "tenement_2")
    d.row(LOWER_LEFT, 81.4, 9.4, "house_ochre", "house_blue", 13.2, "tenement_green")
    d.row(UPPER_RIGHT, 143.6, 9.4, "tenement_buff", 4.0, "tenement")
    d.row(UPPER_LEFT, 9.4, 93.0, "house_2", 4.0, "house_white", "house_yellow")
    passage(d, LOWER_RIGHT, 71.6, 117.8, 125.4, 14.0)
    d.fence("railings", (81.6, 27.8), (81.6, 41.0), (6.0,), LOWER_LEFT)
    d.ground.line("gravel", [(81.4, 34.4), (95.0, 34.4)], 0.9)
    d.tree("chestnut", 88.0, 31.0, 0.85)
    d.tree(BUSHES, 85.0, 38.4, 0.9)
    d.tree(BUSHES, 92.0, 39.0, 0.9)
    yards(
        d,
        (95.4, 21.0),
        (130.4, 57.4),
        (("orchard", "beds"), ("beds", "flowers"), ("yard", "washing")),
    )
    d.tree("lime_tall", 92.6, 24.6, 0.8)
    d.tree("maple", 133.0, 55.0, 0.8)

    # Right: the sunny side of the square, a garden behind.
    lay_block(d, RIGHT)
    d.row(LOWER_LEFT, 81.4, 81.4, "tenement_rose", "tenement_brown", 7.6, "tenement")
    d.row(LOWER_RIGHT, 143.6, 93.8, "house_2", "house_yellow", 13.2, "tenement_2")
    d.row(UPPER_LEFT, 81.4, 97.0, "tenement_green", "house_blue", 3.0, "house_ochre")
    d.row(UPPER_RIGHT, 143.6, 82.0, "tenement_buff", 9.0, "house")
    passage(d, LOWER_LEFT, 81.4, 117.8, 125.4, 14.0)
    d.fence("railings", (112.4, 143.4), (125.2, 143.4), (6.0,), LOWER_RIGHT)
    d.ground.line("gravel", [(118.6, 143.6), (118.6, 130.8)], 0.9)
    d.tree("maple", 122.0, 137.0, 0.85)
    d.tree(BUSHES, 114.6, 139.0, 0.9)
    yards(
        d,
        (95.4, 94.0),
        (130.4, 130.8),
        (("yard", "washing"), ("orchard", "beds"), ("beds", "flowers")),
        "wattle",
    )
    d.tree("chestnut", 136.0, 128.0, 0.8)
    d.tree("birch", 134.6, 105.0, 0.9)

    _town_life(d)
    return d


def _square(d: District) -> None:
    """The square itself."""
    low, high = corners(NEAR)
    lay_block(d, NEAR, "arches")
    middle = (40.5, 112.5)
    for radius, half in ((10.6, 0.34), (22.0, 0.42)):
        d.ground.ring("flags", middle, radius, half)
    for k in range(8):
        a = math.radians(45.0 * k)
        c, s = math.cos(a), math.sin(a)
        d.ground.line(
            "flags",
            [
                (middle[0] + 10.6 * c, middle[1] + 10.6 * s),
                (middle[0] + 22.0 * c, middle[1] + 22.0 * s),
            ],
            0.3,
        )
    for a, b in (
        ((9.4, 112.5), (18.5, 112.5)),
        ((62.5, 112.5), (71.6, 112.5)),
        ((40.5, 81.4), (40.5, 90.5)),
        ((40.5, 134.5), (40.5, 143.6)),
    ):
        d.ground.line("flags", [a, b], 0.75)
    d.put("fountain", *middle, VIEWER)
    for a in (45, 135, 225, 315):
        x, y = (
            middle[0] + 16.4 * math.cos(math.radians(a)),
            middle[1] + 16.4 * math.sin(math.radians(a)),
        )
        d.put("candelabra", x, y, LOWER_LEFT, worn=False)
    for k in range(8):
        a = 22.5 + 45.0 * k
        x, y = (
            middle[0] + 12.4 * math.cos(math.radians(a)),
            middle[1] + 12.4 * math.sin(math.radians(a)),
        )
        d.put("on_a_bench", x, y, a + 180.0, worn=False)

    # Limes along the two far sides, lawns with chestnuts at the ends.
    d.trees_along("lime_1 lime_2", (20.6, 84.0), (66.6, 84.0), 8, pits=True)
    d.trees_along("lime_1 lime_2", (69.0, 91.4), (69.0, 130.6), 7, pits=True)
    d.island((10.4, 82.4), (17.0, 100.0), 1.6)
    d.island((56.0, 134.0), (70.6, 142.6), 1.6)
    for x, y, kind, size in (
        (13.4, 86.6, "chestnut", 0.85),
        (13.8, 95.6, "maple", 0.8),
        (66.0, 138.4, "chestnut", 0.85),
        (59.6, 138.6, "lilac_white", 0.9),
    ):
        d.tree(kind, x, y, size)

    # The cafe before the lit shops, the kiosk and the columns with the bills.
    for k, (x, y) in enumerate(
        ((26.0, 89.6), (31.4, 90.4), (36.0, 88.6), (28.4, 95.0), (46.6, 89.2), (51.6, 90.8))
    ):
        d.put("cafe_table", x, y, 90, k, worn=False)
    d.put("waiter", 34.0, 93.0, 120)
    d.put("kiosk", 62.4, 91.2, LOWER_LEFT, worn=False)
    d.put("bill_column", 12.4, 105.4, LOWER_LEFT, worn=False)
    d.put("bill_column", 63.6, 130.0, LOWER_LEFT, worn=False)
    d.put("flower_seller", 62.8, 104.0, LOWER_LEFT, worn=False)
    d.put("organ_grinder", 60.0, 121.4, LOWER_LEFT, worn=False)
    d.put("balloon_seller", 26.0, 126.4, 160)
    # Flowers towards the viewer.
    d.put("parterre", 22.0, 137.4, LOWER_RIGHT, 0, worn=False)
    d.put("parterre", 15.4, 130.6, LOWER_LEFT, 0, worn=False)
    d.put("round_bed", 15.0, 138.0, worn=False)
    d.island((20.0, 134.8), (28.0, 141.2), 0.8)
    d.island((12.0, 126.6), (18.6, 141.2), 0.8)
    for spot in ((33.0, 142.0), (48.0, 142.0), (11.0, 119.0), (11.0, 122.6)):
        d.put("tub", *spot, worn=False)
    for x, y in ((49.0, 124.6), (30.0, 104.0), (52.0, 101.0)):
        d.put("pigeons", x, y, d.rng.uniform(0, 360), worn=False)
    for a, b, gate in (((9.8, 102.0), (9.8, 125.0), 10.5), ((29.6, 143.2), (55.0, 143.2), 11.0)):
        d.fence("chains", a, b, (gate,), LOWER_LEFT if a[0] == b[0] else LOWER_RIGHT)
    d.crowd(TOWNSFOLK, (14.0, 88.0), (68.0, 141.0), 62, 0.4)
    d.lamps("gas", low, high, 17.0)


def _town_life(d: District) -> None:
    """Lamps, people on the pavements and what drives in the streets."""
    for block in (LEFT, TOP, RIGHT):
        d.lamps("gas", *corners(block), 17.0)
        d.walkers(STREETFOLK, *corners(block), 26)
    d.walkers(STREETFOLK, *corners(NEAR), 12)
    for kind, lane, line, at, on in (
        ("omnibus", "x", 76.5, 22.0, True),
        ("hansom", "x", 76.5, 44.0, False),
        ("landau", "x", 76.5, 62.0, True),
        ("dray", "x", 76.5, 104.0, True),
        ("gig", "x", 76.5, 126.0, False),
        ("landau", "y", 76.5, 96.0, False),
        ("omnibus", "y", 76.5, 122.0, True),
        ("hansom", "y", 76.5, 140.0, False),
        ("brougham", "y", 76.5, 52.0, True),
        ("tradesmans_van", "y", 76.5, 26.0, False),
        ("milk_float", "x", 148.5, 28.0, True),
        ("coal_cart", "x", 148.5, 66.0, False),
        ("brougham", "x", 148.5, 112.0, True),
        ("mail_coach", "y", 4.5, 44.0, True),
        ("handcart", "y", 4.5, 84.0, False),
        ("landau", "y", 4.5, 116.0, True),
        ("farm_cart", "y", 148.5, 60.0, False),
        ("rider", "y", 148.5, 110.0, True),
        ("gig", "x", 4.5, 80.0, False),
    ):
        d.going(kind, lane, line, at, on, 1.45)


def town_garden() -> District:
    """A quiet quarter of a town about its garden: a palm house at the end of a walk between beds of flowers, clipped trees and
    hedges inside the railings, villas and tenements in turn along the streets and a cab rank at the corner."""
    d = District("town_garden", 43)
    d.streets()
    _garden_square(d)

    # Left: villas between two tenements look down on the garden.
    lay_block(d, LEFT)
    d.row(
        LOWER_RIGHT,
        71.6,
        9.4,
        "tenement_buff",
        3.6,
        "house_white",
        "house_2",
        3.8,
        "tenement_green",
    )
    d.row(LOWER_LEFT, 9.4, 9.4, "house_ochre", 5.0, "house_blue", 8.2, "tenement_2")
    d.row(UPPER_RIGHT, 71.6, 9.4, "tenement")
    d.row(UPPER_LEFT, 9.4, 24.0, "house_yellow", 6.0, "house")
    d.fence("railings", (9.6, 32.8), (9.6, 41.0), (4.0,), LOWER_LEFT)
    d.tree("maple", 14.6, 36.8, 0.85)
    d.tree(BUSHES, 12.0, 21.2, 0.9)
    yards(
        d,
        (22.6, 22.0),
        (57.6, 58.4),
        (("orchard", "flowers"), ("beds", "orchard"), ("washing", "beds")),
        "wattle",
    )
    d.tree("birch", 63.0, 34.0, 0.9)
    d.tree("chestnut", 65.0, 50.0, 0.85)
    d.tree("lilac", 62.0, 42.0, 0.9)

    # Top: a corner of tenements, then houses with their gardens.
    lay_block(d, TOP)
    d.row(
        LOWER_RIGHT,
        71.6,
        81.4,
        "tenement_rose",
        7.6,
        "house_yellow",
        "house_ochre",
        "tenement_brown",
    )
    d.row(LOWER_LEFT, 81.4, 9.4, "tenement", 13.0, "tenement_2")
    d.row(UPPER_RIGHT, 143.6, 14.0, "house_white", 7.0, "house_blue", 7.0, "house_2")
    d.row(UPPER_LEFT, 9.4, 99.6, "tenement_green", 4.0, "house")
    passage(d, LOWER_RIGHT, 71.6, 99.6, 107.2, 14.0)
    d.fence("railings", (81.6, 27.8), (81.6, 40.6), (6.0,), LOWER_LEFT)
    d.ground.line("gravel", [(81.4, 34.2), (95.0, 34.2)], 0.9)
    d.tree("copper_beech", 88.4, 31.2, 0.8)
    d.tree(BUSHES, 85.0, 38.0, 0.9)
    yards(
        d,
        (95.4, 21.8),
        (131.0, 57.4),
        (("beds", "orchard"), ("orchard", "beds"), ("yard", "flowers")),
    )

    # Right: the sunny side, a tenement in the middle and villas in front gardens to either side of it.
    lay_block(d, RIGHT)
    d.row(
        LOWER_LEFT,
        81.4,
        81.4,
        "tenement_brown",
        4.0,
        "house_blue",
        "house_yellow",
        3.4,
        "tenement_rose",
    )
    d.row(LOWER_RIGHT, 143.6, 93.8, "house_white", 7.6, "tenement_buff", 5.6, "house_ochre")
    d.row(UPPER_LEFT, 81.4, 101.0, "house", 6.0, "house_2", 6.0, "tenement")
    d.row(UPPER_RIGHT, 143.6, 96.0, "tenement_2")
    d.fence("railings", (103.2, 143.4), (110.4, 143.4), (4.0,), LOWER_RIGHT)
    d.tree("lilac_white", 106.8, 137.0, 0.95)
    d.fence("railings", (129.0, 143.4), (134.2, 143.4), (), LOWER_RIGHT)
    d.tree("lilac", 131.6, 138.6, 0.9)
    yards(
        d,
        (95.4, 94.0),
        (130.4, 130.8),
        (("washing", "yard"), ("beds", "orchard"), ("flowers", "beds")),
    )
    d.tree("maple", 136.6, 122.0, 0.85)

    for k in range(3):
        d.put("hansom", 75.0, 84.0 + 6.6 * k, 90.0, k, worn=False)
    for block in (LEFT, TOP, RIGHT):
        d.lamps("gas", *corners(block), 17.0)
        d.walkers(STREETFOLK, *corners(block), 20)
    d.walkers(STREETFOLK, *corners(NEAR), 16)
    for kind, lane, line, at, on in (
        ("landau", "x", 76.5, 30.0, True),
        ("omnibus", "x", 76.5, 56.0, False),
        ("brougham", "x", 76.5, 112.0, True),
        ("tradesmans_van", "x", 76.5, 134.0, False),
        ("gig", "y", 76.5, 124.0, False),
        ("landau", "y", 76.5, 60.0, True),
        ("milk_float", "y", 76.5, 30.0, False),
        ("mail_coach", "x", 148.5, 44.0, True),
        ("dray", "x", 148.5, 120.0, False),
        ("omnibus", "y", 4.5, 60.0, True),
        ("handcart", "y", 4.5, 102.0, False),
        ("gig", "y", 4.5, 130.0, True),
        ("brougham", "y", 148.5, 84.0, False),
        ("rider", "x", 148.5, 82.0, True),
    ):
        d.going(kind, lane, line, at, on, 1.45)
    return d


def _garden_square(d: District) -> None:
    """The garden: a broad walk up to the palm house, crossed by another, flowers along them and old trees along the far sides."""
    low, high = corners(NEAR)
    lay_block(d, NEAR)
    d.ground.box("arches", (57.6, 81.4), (71.6, 95.4), 0.6)
    d.ground.line("gravel", [(9.4, 112.5), (55.0, 112.5)], 2.1)
    d.ground.line("gravel", [(30.0, 81.4), (30.0, 143.6)], 1.5)
    d.ground.disc("gravel", (30.0, 112.5), 7.4)
    d.ground.box("gravel", (50.6, 101.0), (68.6, 124.0), 1.6)
    d.put("palm_house", 60.6, 112.5, LOWER_LEFT, worn=False)
    d.ground.disc("lawn", (30.0, 112.5), 3.6)
    d.ground.disc("gravel", (30.0, 112.5), 3.6, off=True)
    d.ground.ring("flags", (30.0, 112.5), 3.7, 0.22)
    d.put("statue", 30.0, 112.5, LOWER_LEFT, worn=False)
    for x in (17.6, 43.4):
        for y, facing in ((106.9, UPPER_LEFT), (118.1, LOWER_RIGHT)):
            d.put("parterre", x, y, facing, worn=False)
    for x in (12.2, 23.0, 38.0, 48.8):
        for y in (109.4, 115.6):
            d.tree("box_ball", x, y, 1.0)
    for y, facing in ((97.0, LOWER_LEFT), (128.0, LOWER_LEFT)):
        d.put("rose_bed", 27.0, y, facing, worn=False)
        d.put("rose_bed", 33.0, y, facing + 180, worn=False)
    for k in range(6):
        a = 30.0 + 60.0 * k
        x, y = 30.0 + 6.4 * math.cos(math.radians(a)), 112.5 + 6.4 * math.sin(math.radians(a))
        d.put("on_a_bench", x, y, a + 180.0, worn=False)
    for x, y in ((51.8, 102.4), (51.8, 122.6), (55.4, 103.4), (55.4, 121.6)):
        d.put("tub", x, y, worn=False)

    # Railings, hedges behind them where they do not hide the garden, and the corner left for the kiosk.
    d.fence("railings", (9.6, 81.6), (57.4, 81.6), (20.4,), UPPER_LEFT)
    d.fence("railings", (57.4, 81.6), (57.4, 95.6), (7.0,), UPPER_RIGHT)
    d.fence("railings", (57.4, 95.6), (71.4, 95.6), (), UPPER_LEFT)
    d.fence("railings", (71.4, 95.6), (71.4, 143.4), (), UPPER_RIGHT)
    d.fence("railings", (9.6, 143.4), (71.4, 143.4), (20.4,), LOWER_RIGHT)
    d.fence("railings", (9.6, 81.6), (9.6, 143.4), (30.9,), LOWER_LEFT)
    d.put("kiosk", 65.4, 88.6, LOWER_LEFT, worn=False)
    d.put("bill_column", 60.4, 92.4, LOWER_LEFT, worn=False)
    d.put("candelabra", 69.4, 83.6, worn=False)
    for x, y, kind, size in (
        (14.6, 87.0, "chestnut", 0.9),
        (22.0, 89.0, "maple", 0.85),
        (38.6, 87.0, "copper_beech", 0.9),
        (47.4, 88.6, "lime_tall", 0.85),
        (52.0, 95.4, "birch", 0.95),
        (13.6, 98.0, "birch", 0.95),
        (66.6, 100.4, "lilac", 0.95),
        (67.6, 127.6, "oak", 0.8),
        (66.0, 137.6, "chestnut", 0.85),
        (56.0, 138.0, "maple", 0.8),
        (44.6, 98.6, "hazel", 0.9),
        (18.6, 98.4, "lilac_white", 0.95),
        (58.0, 129.0, "lilac_white", 0.9),
        (12.6, 137.6, "hazel", 0.9),
        (14.0, 124.6, "lilac", 0.85),
    ):
        d.tree(kind, x, y, size)
    d.put("croquet", 45.0, 131.0, 200)
    d.put("picnic", 20.6, 131.6, 160)
    d.put("mowing", 47.0, 125.0, 180)
    d.put("raking", 40.0, 94.0, 200)
    d.put("strolling_pair", 40.0, 113.0, 180)
    d.put("balloon_seller", 24.6, 118.0, 200)
    d.crowd(TOWNSFOLK, (11.0, 110.6), (54.0, 114.4), 12, 0.3)
    d.crowd(TOWNSFOLK, (28.6, 84.0), (31.4, 142.0), 9, 0.2)
    d.crowd(TOWNSFOLK, (58.4, 82.4), (71.0, 95.0), 9, 0.4)
    d.crowd(TOWNSFOLK, (11.0, 84.0), (70.0, 142.0), 12, 1.0)
    d.lamps("gas", low, high, 17.0)


def closed_block(
    d: District, block: tuple[int, int], near: tuple, far: tuple, left: tuple, right: tuple
) -> None:
    """Tenements all round a yard: along the two sides that face up and down the screen from corner to corner, between them along the
    others."""
    (x0, y0), (x1, y1) = lay_block(d, block, "arches")
    d.row(LOWER_RIGHT, y1, x0, *near)
    d.row(UPPER_LEFT, y0, x0, *far)
    d.row(LOWER_LEFT, x0, y0 + 12.9, *left)
    d.row(UPPER_RIGHT, x1, y0 + 12.9, *right)


def city_square() -> District:
    """The middle of a big city about 1905: blocks of tenements closed all round their yards, and among them a square with a monument
    before the shops, limes, kiosks, omnibuses and the first motor cars."""
    d = District("city_square", 47)
    d.streets()
    closed_block(
        d,
        LEFT,
        ("tenement_buff", "tenement_green", 7.6, "tenement_2"),
        ("tenement", 7.6, "tenement_brown", "tenement_rose"),
        ("tenement_2", "tenement"),
        ("tenement_brown", "tenement_buff"),
    )
    passage(d, LOWER_RIGHT, 71.6, 45.8, 53.4, 14.0)
    closed_block(
        d,
        TOP,
        ("tenement_2", "tenement", "tenement_buff", 7.6),
        ("tenement_rose", "tenement_buff", 7.6, "tenement_green"),
        ("tenement_green", "tenement_brown"),
        ("tenement", "tenement_2"),
    )
    d.fence("railings", (136.2, 71.4), (143.4, 71.4), (4.0,), LOWER_RIGHT)
    closed_block(
        d,
        RIGHT,
        (7.6, "tenement_rose", "tenement_buff", "tenement"),
        ("tenement_green", "tenement_2", 7.6, "tenement_brown"),
        ("tenement", "tenement_2"),
        ("tenement_buff", "tenement_rose"),
    )
    d.fence("railings", (81.6, 143.4), (88.8, 143.4), (4.0,), LOWER_RIGHT)
    d.fence("railings", (81.6, 131.4), (81.6, 143.4), (), LOWER_LEFT)
    d.tree("maple", 85.4, 138.4, 0.8)
    for x0, y0, kinds in ((9.4, 9.4, "chestnut"), (81.4, 9.4, "maple"), (81.4, 81.4, "lime_tall")):
        _court(d, (x0, y0), kinds)
    _inner_square(d)

    for block in (LEFT, TOP, NEAR, RIGHT):
        d.lamps("swan", *corners(block), 17.0)
        d.walkers(OF_1900, *corners(block), 34)
    for kind, lane, line, at, on in (
        ("garden_seat", "x", 76.5, 20.0, True),
        ("tourer", "x", 76.5, 34.0, True),
        ("hansom", "x", 76.5, 52.0, False),
        ("garden_seat", "x", 76.5, 108.0, False),
        ("brougham", "x", 76.5, 124.0, True),
        ("motor_cab", "y", 76.5, 92.0, True),
        ("garden_seat", "y", 76.5, 112.0, True),
        ("tradesmans_van", "y", 76.5, 132.0, False),
        ("landau", "y", 76.5, 60.0, True),
        ("hansom", "y", 76.5, 40.0, False),
        ("tourer", "x", 148.5, 20.0, True),
        ("garden_seat", "x", 148.5, 38.0, True),
        ("dray", "x", 148.5, 62.0, False),
        ("safety", "x", 148.5, 92.0, True),
        ("motor_cab", "x", 148.5, 106.0, False),
        ("landau", "x", 148.5, 126.0, True),
        ("garden_seat", "y", 4.5, 30.0, True),
        ("milk_float", "y", 4.5, 46.0, False),
        ("fire_engine", "y", 4.5, 62.0, True),
        ("brougham", "y", 4.5, 96.0, False),
        ("tourer", "y", 4.5, 112.0, True),
        ("safety", "y", 4.5, 124.0, True),
        ("coal_cart", "y", 4.5, 136.0, False),
        ("tradesmans_van", "y", 148.5, 58.0, True),
        ("landau", "y", 148.5, 104.0, False),
        ("hansom", "x", 4.5, 66.0, True),
    ):
        d.going(kind, lane, line, at, on, 1.45)
    return d


def _court(d: District, corner: Spot, tree: str) -> None:
    """The yard of a closed block: a green in its middle, washing, coal and woodpiles round it."""
    x, y = corner
    d.island((x + 21.0, y + 19.0), (x + 43.0, y + 37.0), 1.4)
    d.tree(tree, x + 32.0, y + 25.0, 0.85)
    d.tree("birch", x + 40.0, y + 22.0, 0.85)
    d.tree(BUSHES, x + 25.0, y + 22.0, 0.9)
    d.put("round_bench", x + 32.0, y + 28.0, LOWER_RIGHT, worn=False)
    d.put("bed", x + 38.6, y + 31.0, LOWER_RIGHT, worn=False)
    d.put("swing", x + 26.0, y + 32.0, LOWER_LEFT)
    for u, v, kind, facing in (
        (46.6, 22.0, "washing", LOWER_LEFT),
        (46.6, 32.0, "washing", LOWER_LEFT),
        (24.0, 15.4, "woodpile", LOWER_RIGHT),
        (35.6, 15.0, "shed", LOWER_RIGHT),
        (17.4, 27.0, "coal_cart", 100.0),
        (30.0, 42.0, "handcart", 30.0),
        (43.6, 41.0, "pump", LOWER_LEFT),
        (47.0, 15.6, "privy", LOWER_RIGHT),
    ):
        d.put(kind, x + u, y + v, facing, worn=False)
    d.crowd("workman workman girl boy nursemaid", (x + 15.0, y + 14.0), (x + 48.0, y + 46.0), 8)


def _inner_square(d: District) -> None:
    """The square before two rows of shops: the monument in its middle, flowers beside it and limes before the houses."""
    lay_block(d, NEAR, "arches")
    d.row(LOWER_RIGHT, 93.8, 9.4, "tenement_green", "tenement_brown", walk=3.0)
    d.row(LOWER_LEFT, 59.2, 81.4, "tenement_buff", "tenement_rose", 7.6, "tenement_2", walk=3.0)
    passage(d, LOWER_LEFT, 59.2, 117.8, 125.4, 12.0)
    middle = (33.0, 119.6)
    d.ground.ring("flags", middle, 7.4, 0.4)
    d.ground.ring("flags", middle, 17.0, 0.4)
    for k in range(8):
        a = math.radians(45.0 * k)
        c, s = math.cos(a), math.sin(a)
        d.ground.line(
            "flags",
            [
                (middle[0] + 7.4 * c, middle[1] + 7.4 * s),
                (middle[0] + 17.0 * c, middle[1] + 17.0 * s),
            ],
            0.3,
        )
    d.put("monument", *middle, LOWER_LEFT, 0, worn=False)
    for x, y, facing in (
        (33.0, 131.6, LOWER_RIGHT),
        (21.0, 119.6, LOWER_LEFT),
        (33.0, 107.8, LOWER_RIGHT),
        (44.8, 119.6, LOWER_LEFT),
    ):
        d.put("parterre", x, y, facing, worn=False)
    for a in (45, 135, 225, 315):
        x, y = (
            middle[0] + 13.0 * math.cos(math.radians(a)),
            middle[1] + 13.0 * math.sin(math.radians(a)),
        )
        d.put("candelabra", x, y, LOWER_LEFT, worn=False)
    for k in range(8):
        a = 22.5 + 45.0 * k
        x, y = (
            middle[0] + 15.6 * math.cos(math.radians(a)),
            middle[1] + 15.6 * math.sin(math.radians(a)),
        )
        d.put("bench" if k % 2 else "on_a_bench", x, y, a + 180.0, worn=False)
    d.trees_along("lime_1 lime_2", (13.4, 101.4), (41.4, 101.4), 5, pits=True)
    d.trees_along("lime_1 lime_2", (52.0, 108.4), (52.0, 140.0), 6, pits=True)
    # A cafe in the corner where the two rows meet.
    d.island((47.0, 82.4), (58.0, 87.4), 1.0)
    d.tree("chestnut", 52.6, 85.0, 0.9)
    for k, (x, y) in enumerate(((48.6, 90.6), (53.6, 91.4), (49.0, 96.0), (54.0, 97.2))):
        d.put("cafe_table" if k % 2 else "empty_table", x, y, 90, k, worn=False)
    d.put("waiter", 51.4, 93.6, 120)
    d.fence("railings", (46.2, 81.6), (59.0, 81.6), (), UPPER_LEFT)
    d.put("kiosk", 14.2, 108.8, LOWER_LEFT, worn=False)
    d.put("bill_column", 13.0, 127.6, LOWER_LEFT, worn=False)
    d.put("bill_column", 46.8, 137.6, LOWER_LEFT, worn=False)
    d.put("flower_seller", 43.6, 104.6, LOWER_RIGHT, worn=False)
    d.put("sandwich_man", 22.0, 110.0, 200)
    d.put("balloon_seller", 25.0, 134.0, 160)
    d.island((10.4, 133.0), (22.0, 142.6), 1.4)
    d.put("round_bed", 13.6, 139.6, worn=False)
    d.put("round_bed", 18.8, 135.8, worn=False)
    d.tree("lilac", 18.6, 140.2, 0.7)
    for x, y in (
        (24.0, 142.0),
        (30.0, 142.0),
        (36.0, 142.0),
        (42.0, 142.0),
        (11.0, 114.0),
        (11.0, 121.0),
    ):
        d.put("tub", x, y, worn=False)
    for x, y in ((38.0, 127.0), (26.6, 112.0)):
        d.put("pigeons", x, y, d.rng.uniform(0, 360), worn=False)
    d.crowd(OF_1900 + " nuns dog_of_1900 high_wheeler", (11.0, 97.0), (57.0, 142.0), 70, 0.35)


def city_avenue() -> District:
    """The same city in the 1930s: asphalt, motor cars and slender skyscrapers about a square laid out in lawns and flagstones."""
    d = District("city_avenue", 53)
    d.asphalt = True
    d.streets()
    _grand_square(d)

    # Left: a black and gold tower at the corner, tenements beside it.
    lay_block(d, LEFT, "arches")
    d.tower("radiator", 9.4, 71.6)
    d.row(LOWER_RIGHT, 71.6, 35.2, "tenement_buff", "tenement_2")
    passage(d, LOWER_RIGHT, 71.6, 31.2, 35.0, 14.0)
    d.row(LOWER_LEFT, 9.4, 22.2, "tenement_brown")
    passage(d, LOWER_LEFT, 9.4, 40.6, 44.8, 14.0)
    d.row(UPPER_LEFT, 9.4, 9.4, "tenement", 6.0, "tenement_2")
    d.row(UPPER_RIGHT, 71.6, 22.4, "tenement_green", "tenement_rose")
    _court(d, (9.4, 9.4), "maple")

    # Top: the highest tower at the crossing, another further up the street and a tenement left between the two.
    lay_block(d, TOP, "arches")
    d.tower("fifth", 81.4, 71.6)
    d.row(LOWER_LEFT, 81.4, 31.9, "tenement_2")
    d.tower("rose", 81.4, 31.8)
    d.row(LOWER_RIGHT, 71.6, 107.2, "tenement_rose", "tenement_brown")
    passage(d, LOWER_RIGHT, 71.6, 100.8, 107.0, 14.0)
    d.row(UPPER_LEFT, 9.4, 103.2, "tenement_buff", 4.0, "tenement")
    d.row(UPPER_RIGHT, 143.6, 22.4, "tenement_2", "tenement_green")
    _court(d, (81.4, 9.4), "chestnut")

    # Right: a hall with a tiled crown on the axis of the square, the ends of two rows of tenements to either side of it.
    lay_block(d, RIGHT, "arches")
    d.tower("city_hall", 82.4, 129.6)
    d.ground.box("flags", (79.6, 94.6), (93.4, 130.4))
    for side in (-1, 1):
        d.tree("lime_tall", 87.8, 112.5 + 14.2 * side, 0.72)
        d.put("candelabra", 83.6, 112.5 + 11.6 * side, LOWER_LEFT, worn=False)
    d.row(LOWER_RIGHT, 143.6, 81.4, "tenement_buff", 7.6, "tenement_rose", "tenement_2")
    passage(d, LOWER_RIGHT, 143.6, 99.8, 107.0, 14.0)
    d.row(UPPER_LEFT, 81.4, 81.4, "tenement_brown", 6.0, "tenement", 1.6, "tenement_buff")
    d.row(UPPER_RIGHT, 143.6, 94.4, "tenement_green", "tenement_brown")
    d.island((111.6, 98.0), (127.6, 127.0), 1.4)
    d.tree("lime_tall", 119.6, 105.0, 0.85)
    d.tree("birch", 124.0, 119.0, 0.85)
    d.tree(BUSHES, 114.4, 122.0, 0.9)
    d.put("bed", 119.6, 113.0, LOWER_RIGHT, worn=False)
    d.put("washing", 129.4, 122.0, LOWER_LEFT, worn=False)

    for block in (LEFT, TOP, NEAR, RIGHT):
        d.lamps("arc", *corners(block), 21.0)
        d.walkers(OF_1930, *corners(block), 34)
    for kind, lane, line, at, on in (
        ("open_top", "x", 76.5, 20.0, True),
        ("upright_saloon", "x", 76.5, 30.0, True),
        ("streamliner", "x", 76.5, 42.0, False),
        ("roundback", "x", 76.5, 56.0, True),
        ("motor_cab", "x", 76.5, 64.0, False),
        ("upright_saloon", "x", 76.5, 104.0, True),
        ("lorry", "x", 76.5, 118.0, False),
        ("roundback", "x", 76.5, 134.0, True),
        ("streamliner", "y", 76.5, 90.0, True),
        ("open_top", "y", 76.5, 102.0, True),
        ("upright_saloon", "y", 76.5, 116.0, False),
        ("motor_cab", "y", 76.5, 126.0, True),
        ("roundback", "y", 76.5, 138.0, False),
        ("upright_saloon", "y", 76.5, 56.0, True),
        ("streamliner", "y", 76.5, 38.0, False),
        ("coach", "x", 148.5, 24.0, True),
        ("upright_saloon", "x", 148.5, 36.0, True),
        ("roundback", "x", 148.5, 50.0, False),
        ("old_lorry", "x", 148.5, 66.0, False),
        ("streamliner", "x", 148.5, 84.0, True),
        ("upright_saloon", "x", 148.5, 104.0, False),
        ("cyclist", "x", 148.5, 116.0, True),
        ("open_top", "x", 148.5, 130.0, True),
        ("roundback", "y", 4.5, 28.0, True),
        ("open_top", "y", 4.5, 42.0, False),
        ("streamliner", "y", 4.5, 60.0, True),
        ("upright_saloon", "y", 4.5, 90.0, False),
        ("cyclist", "y", 4.5, 98.0, True),
        ("motor_cab", "y", 4.5, 110.0, True),
        ("corrugated_van", "y", 4.5, 124.0, False),
        ("upright_saloon", "y", 4.5, 138.0, True),
        ("old_lorry", "y", 148.5, 60.0, True),
        ("upright_saloon", "y", 148.5, 104.0, False),
        ("roundback", "x", 4.5, 66.0, True),
    ):
        d.going(kind, lane, line, at, on, 1.45)
    return d


def _grand_square(d: District) -> None:
    """The square before the hall: a broad way of flagstones up to its steps, four lawns with flowers to either side and a column where
    the ways cross."""
    lay_block(d, NEAR, "arches")
    middle = (40.5, 112.5)
    d.ground.box("flags", (9.4, 107.5), (73.6, 117.5))
    d.ground.box("flags", (36.0, 81.0), (45.0, 144.0))
    d.ground.disc("flags", middle, 11.0)
    d.put("monument", *middle, LOWER_LEFT, 1, worn=False)
    for a in (45, 135, 225, 315):
        x, y = (
            middle[0] + 8.6 * math.cos(math.radians(a)),
            middle[1] + 8.6 * math.sin(math.radians(a)),
        )
        d.put("candelabra", x, y, LOWER_LEFT, worn=False)
    for x0, x1 in ((12.6, 32.6), (48.4, 68.4)):
        for y0, y1 in ((84.6, 104.2), (120.8, 140.4)):
            d.island((x0, y0), (x1, y1), 2.0, 0.6)
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2
            d.put("parterre", mx, my, LOWER_LEFT, worn=False)
            for u in (x0 + 2.6, x1 - 2.6):
                for v in (y0 + 2.6, y1 - 2.6):
                    d.tree("box_ball", u, v, 1.1)
            for u, facing in ((x0 + 2.4, 180.0), (x1 - 2.4, 0.0)):
                d.put("rose_bed" if y0 < 100 else "border", u, my, facing, worn=False)
            near = y0 > 100
            for u in (mx - 5.4, mx + 5.4):
                if not near:
                    d.tree("lime_1 lime_2", u, y0 + 3.0, 0.9)
            for u in (mx - 4.0, mx + 4.0):
                d.put(
                    "bench",
                    u,
                    y1 + 1.4 if y0 < 100 else y0 - 1.4,
                    LOWER_RIGHT if y0 < 100 else UPPER_LEFT,
                    worn=False,
                )
    for y in (92.0, 98.0, 127.0, 133.0):
        for x, facing in ((35.2, 0.0), (45.8, 180.0)):
            d.put("bench", x, y, facing, worn=False)
    d.put("kiosk", 69.0, 109.0, LOWER_LEFT, worn=False)
    d.put("bill_column", 13.0, 118.6, LOWER_LEFT, worn=False)
    d.put("flower_seller", 57.0, 109.6, LOWER_LEFT, worn=False)
    d.put("balloon_seller", 27.0, 114.6, 160)
    for x, y in ((24.0, 110.0), (50.6, 115.0)):
        d.put("pigeons", x, y, d.rng.uniform(0, 360), worn=False)
    d.crowd(OF_1930 + " housewife in_shorts", (11.0, 108.0), (72.0, 117.0), 42, 0.35)
    d.crowd(OF_1930 + " housewife in_shorts", (36.6, 83.0), (44.4, 142.0), 30, 0.35)
    d.crowd(OF_1930, (11.0, 83.0), (71.0, 142.0), 8, 1.0)
