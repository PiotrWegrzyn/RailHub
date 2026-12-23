"""The small towns among the example districts of the Godot trial: one round its market, one round its park."""

from __future__ import annotations

import math

from district_kit import (
    LANES,
    LOWER_LEFT,
    LOWER_RIGHT,
    UPPER_LEFT,
    UPPER_RIGHT,
    District,
    Spot,
)

FRUIT = "apple_1 apple_2 apple_3 pear plum cherry"
BUSHES = "lilac lilac_white hazel shrub"
MARKETGOERS = "countrywoman countrywoman farmer farmer lady gentleman couple workman boy girl mother_and_child"
TOWNSFOLK = "gentleman gentleman lady lady lady couple couple mother_and_child boy girl"


def garden(d: District, kind: str, low: Spot, high: Spot) -> None:
    """Fills an oblong behind the houses: beds side by side, fruit trees in rows, a place for the washing, flowers, or a yard."""
    (x0, y0), (x1, y1) = low, high
    wide, deep, mx, my = x1 - x0, y1 - y0, (x0 + x1) / 2, (y0 + y1) / 2
    if kind == "beds":
        level = wide >= deep
        many = int((wide if level else deep) / 3.3)
        shift = -(many - 1) / 2 * 3.3
        for k in range(many):
            spot = (mx + shift + 3.3 * k, my) if level else (mx, my + shift + 3.3 * k)
            d.put(
                "bed",
                *spot,
                UPPER_RIGHT if level else LOWER_RIGHT,
                look=d.rng.choice((0, 1, 2, 3, 4, 5, 7)),
                worn=False,
            )
        d.put(
            d.rng.choice(("hoeing", "watering", "digging", "planting")),
            mx + 1.65,
            my + 0.4,
            d.rng.uniform(0, 360),
        )
    elif kind == "orchard":
        across, down = max(1, round(wide / 6.6)), max(1, round(deep / 6.6))
        for i in range(across):
            for j in range(down):
                d.tree(
                    FRUIT, x0 + (i + 0.5) * wide / across, y0 + (j + 0.5) * deep / down, 0.95, 0.5
                )
    elif kind == "washing":
        d.put("washing", mx, my, LOWER_LEFT)
        d.put("hanging_out", mx - 1.6, my + 0.8, UPPER_RIGHT)
        if wide > 9:
            d.put("washing", mx + 4.2, my - 1.0, LOWER_LEFT)
        d.tree(FRUIT, x1 - 2.4, y0 + 2.4, 0.9)
    elif kind == "flowers":
        d.put("round_bed", mx, my, worn=False)
        d.put("border", x1 - 1.2, my, LOWER_LEFT, worn=False)
        d.put("on_a_bench", mx, y0 + 1.4, LOWER_RIGHT)
        d.tree(BUSHES, x1 - 1.8, y0 + 1.8, 0.8)
        d.tree(BUSHES, x0 + 1.6, y0 + 1.8, 0.75)
    elif kind == "yard":
        d.ground.box("earth", (x0 + 0.8, y0 + 0.8), (x1 - 0.8, y1 - 0.8), 1.6)
        d.put("shed", x0 + 3.0, y0 + 3.0, LOWER_RIGHT)
        d.put("woodpile", x0 + 8.4, y0 + 1.8, LOWER_RIGHT) if wide > 11 else None
        d.put("chopping_block", mx + 1.6, my + 0.8)
        d.put("barrow", x1 - 2.4, y1 - 2.0, LOWER_LEFT)
    elif kind == "hens":
        d.put("hen_house", x0 + 2.6, y0 + 2.4, LOWER_RIGHT)
        d.put("feeding_hens", mx, my, 150)
        d.put("hens", mx + 1.4, my + 2.4, 20)
        d.tree(FRUIT, x1 - 2.6, y0 + 2.6, 0.9)
    elif kind == "green":
        d.tree("maple birch lime_tall", mx, my, 0.8)
        d.tree(BUSHES, x1 - 1.6, y1 - 1.6, 0.9)


def villa(
    d: District,
    model: str,
    front: float,
    line: float,
    a: float,
    b: float,
    fence: str,
    house: float | None = None,
    back: float = 9.0,
) -> None:
    """A house in a garden of its own, from `a` to `b` along a street: a fence at the street, flowers and bushes before the house."""
    level = front in (LOWER_RIGHT, UPPER_LEFT)
    inward = -1 if front in (LOWER_RIGHT, UPPER_RIGHT) else 1
    u = house if house is not None else (a + b) / 2

    def at(along: float, deep: float) -> Spot:
        return (along, line + inward * deep) if level else (line + inward * deep, along)

    d.home(model, *at(u, back), front)
    d.fence(fence, at(a, 0), at(b, 0), [u - a], front)
    step = max(1, round((b - a) / 4.5))
    gate = a + (math.floor((u - a) / (b - a) * step) + 0.5) * (b - a) / step
    d.ground.line("gravel", [at(gate, -0.8), at(gate, 1.4), at(u, back - 5.4)], 0.75)
    for side in (a + 2.0, b - 2.0):
        if abs(side - u) > 5.6:
            d.tree(BUSHES, *at(side, 2.2), 0.8)
    if u - a > 9.5:
        d.put("round_bed", *at(a + 5.0, 5.6), worn=False)
    if b - u > 9.5:
        d.put("border", *at(b - 4.0, 3.6), LOWER_LEFT if level else LOWER_RIGHT, worn=False)


def _streets(d: District) -> None:
    """The two streets through the middle laid with setts, lanes of earth round the outside."""
    a, b = LANES[0], LANES[-1]
    for line in (a, b):
        d.dirt_lane((a, line), (b, line))
        d.dirt_lane((line, a), (line, b))
    d.street((LANES[1], 5.6), (LANES[1], 147.4), 3.5)
    d.street((5.6, LANES[1]), (147.4, LANES[1]), 3.5)


def small_town_market() -> District:
    """A small town on market day: the market hall among rows of stalls, carts come in from the villages, gables and the first
    tenements round it and gardens behind them."""
    d = District("small_town_market", 31)
    _streets(d)
    _market(d)

    # Left: the row that looks down on the market, houses with front gardens round the corner.
    d.row(LOWER_RIGHT, 71.6, 10.6, "tenement_2", "house_yellow", "house", 4.4, "tenement", walk=1.7)
    for model, a, b, fence in (
        ("house_white", 42.0, 57.6, "pickets"),
        ("house_2", 26.0, 42.0, "hedge"),
        ("house_ochre", 9.0, 26.0, "wattle"),
    ):
        villa(d, model, LOWER_LEFT, 9.0, a, b, fence)
    for y in (26.0, 42.0, 57.6):
        d.fence("rails", (9.0, y), (44.0, y), out=LOWER_RIGHT)
    garden(d, "beds", (24.0, 44.0), (43.0, 56.0))
    garden(d, "washing", (24.0, 28.0), (33.0, 40.0))
    garden(d, "orchard", (32.0, 27.6), (44.0, 41.0))
    garden(d, "beds", (24.0, 11.0), (44.0, 24.0))
    d.fence("wattle", (44.0, 9.0), (44.0, 57.6), (20.0, 40.0), out=LOWER_LEFT)
    garden(d, "yard", (46.0, 46.0), (60.0, 57.6))
    garden(d, "washing", (60.0, 46.0), (71.0, 57.6))
    garden(d, "hens", (46.0, 32.0), (57.0, 44.0))
    garden(d, "beds", (58.0, 32.0), (71.0, 44.0))
    garden(d, "orchard", (46.0, 10.0), (71.0, 30.0))
    d.fence("rails", (44.0, 9.0), (72.0, 9.0), (12.0,))
    d.fence("rails", (72.0, 9.0), (72.0, 57.0), (20.0,))
    d.ground.line("earth", [(48.6, 72.0), (48.6, 56.0)], 1.7)
    d.tree("maple", 48.8, 52.4, 0.8)

    # Top: round the corner of the crossing, an orchard behind.
    d.row(
        LOWER_RIGHT,
        71.6,
        82.0,
        "tenement_buff",
        "house_blue",
        "house_ochre",
        4.4,
        "tenement_green",
        walk=1.7,
    )
    for model, a, b, fence in (
        ("house_yellow", 42.0, 57.6, "pickets"),
        ("house", 25.0, 42.0, "wattle"),
    ):
        villa(d, model, LOWER_LEFT, 81.0, a, b, fence)
    d.fence("rails", (81.0, 42.0), (112.0, 42.0), out=LOWER_RIGHT)
    d.fence("rails", (81.0, 25.0), (112.0, 25.0), out=LOWER_RIGHT)
    garden(d, "beds", (96.0, 44.0), (111.0, 56.0))
    garden(d, "flowers", (96.0, 28.0), (105.0, 40.0))
    garden(d, "beds", (105.0, 28.0), (111.6, 40.0))
    garden(d, "orchard", (83.0, 10.0), (112.0, 24.0))
    d.fence("wattle", (112.0, 9.0), (112.0, 57.6), (20.0, 40.0), out=LOWER_LEFT)
    garden(d, "yard", (114.0, 46.0), (129.0, 57.6))
    garden(d, "washing", (130.0, 46.0), (142.0, 57.6))
    garden(d, "beds", (114.0, 30.0), (142.0, 43.0))
    garden(d, "orchard", (114.0, 10.0), (142.0, 28.0))
    d.fence("rails", (81.0, 9.0), (144.0, 9.0), (15.0, 47.0))
    d.fence("rails", (144.0, 9.0), (144.0, 72.0))
    d.fence("rails", (81.0, 9.0), (81.0, 25.0), out=LOWER_LEFT)
    d.ground.line("earth", [(120.6, 72.0), (120.6, 56.0)], 1.7)

    # Right: the sunny side of the market, houses with gardens towards the lane out of town.
    d.row(
        LOWER_LEFT,
        81.4,
        82.2,
        "tenement_rose",
        "house_ochre",
        4.4,
        "house_white",
        "tenement_brown",
        walk=1.7,
    )
    for model, a, b, fence in (
        ("house_blue", 95.4, 111.0, "pickets"),
        ("house_yellow", 111.0, 127.0, "hedge"),
        ("house_2", 127.0, 144.0, "pickets"),
    ):
        villa(d, model, LOWER_RIGHT, 144.0, a, b, fence)
    for x in (111.0, 127.0):
        d.fence("rails", (x, 144.0), (x, 104.0), out=LOWER_LEFT)
    garden(d, "beds", (97.0, 116.0), (110.0, 129.0))
    garden(d, "washing", (97.0, 105.0), (108.0, 115.0))
    garden(d, "beds", (113.0, 106.0), (126.0, 128.0))
    garden(d, "flowers", (129.0, 116.0), (142.0, 129.0))
    garden(d, "orchard", (128.6, 105.0), (143.0, 115.0))
    d.fence("wattle", (95.4, 104.0), (144.0, 104.0), (8.0, 36.0), out=LOWER_RIGHT)
    garden(d, "yard", (96.0, 90.0), (110.0, 102.6))
    garden(d, "hens", (110.6, 90.0), (120.0, 102.6))
    garden(d, "beds", (121.0, 90.0), (142.0, 102.0))
    garden(d, "orchard", (96.0, 82.0), (143.0, 88.6))
    d.fence("rails", (95.0, 81.0), (144.0, 81.0), (20.0,), out=UPPER_LEFT)
    d.fence("rails", (144.0, 81.0), (144.0, 144.0), (24.0,))
    d.ground.line("earth", [(81.0, 111.8), (96.0, 111.8)], 1.7)

    for kind, lane, line, at, on in (
        ("dray", "x", 76.5, 24.0, True),
        ("gig", "x", 76.5, 60.0, False),
        ("farm_cart", "x", 76.5, 112.0, False),
        ("landau", "y", 76.5, 60.0, True),
        ("hay_wagon", "y", 76.5, 128.0, False),
        ("mail_coach", "y", 76.5, 26.0, True),
        ("coal_cart", "x", 76.5, 134.0, True),
        ("rider", "y", 76.5, 100.0, True),
        ("farm_cart", "x", 148.5, 52.0, True),
        ("cowherd", "y", 4.5, 100.0, False),
        ("farmer", "y", 4.5, 40.0, True),
    ):
        d.going(kind, lane, line, at, on, 1.5)
    d.crowd(TOWNSFOLK, (10.0, 72.6), (143.0, 80.4), 22)
    d.crowd(TOWNSFOLK, (72.6, 12.0), (80.4, 143.0), 14)
    return d


def _market(d: District) -> None:
    """The market place: the hall, two rows of stalls to either side, carts and beasts where the lanes come in, limes round it."""
    d.ground.box("arches", (8.2, 77.0), (76.0, 144.8), 1.0)
    d.ground.line("flags", [(9.0, 80.9), (72.2, 80.9), (72.2, 144.0)], 0.34)
    d.ground.box("flags", (39.0, 98.0), (57.0, 113.0), 0.5)
    d.put("market_hall", 48.0, 105.5, LOWER_RIGHT)
    for k in range(6):
        d.put("stall", 16.6, 94.0 + 5.6 * k, LOWER_LEFT, stray=0.15)
        d.put("stall", 26.4, 94.0 + 5.6 * k, LOWER_LEFT, stray=0.15)
    for k in range(6):
        d.put("stall", 35.0 + 5.6 * k, 122.4, LOWER_RIGHT, stray=0.15)
    for k in range(7):
        d.put("stall", 28.6 + 5.6 * k, 131.8, LOWER_RIGHT, stray=0.15)
    d.put("market_cross", 65.6, 137.4, LOWER_LEFT)
    d.put("pump", 13.6, 86.4, LOWER_LEFT)
    d.put("trough", 17.0, 86.0, LOWER_RIGHT)
    for kind, x, y, facing in (
        ("market_cart", 14.0, 131.6, 200),
        ("market_cart", 20.4, 139.4, 100),
        ("market_cart", 33.0, 139.8, 80),
        ("crocks", 41.6, 139.0, LOWER_RIGHT),
        ("poultry", 47.6, 139.6, LOWER_RIGHT),
        ("pumpkins", 53.6, 139.0, LOWER_RIGHT),
        ("sacks", 58.6, 139.6, LOWER_RIGHT),
        ("barrels", 60.6, 116.0, LOWER_LEFT),
        ("pen", 13.0, 138.4, LOWER_LEFT),
        ("sacks", 21.6, 132.0, LOWER_LEFT),
        ("barrels", 38.4, 116.4, LOWER_LEFT),
        ("hawker", 32.4, 114.0, 200),
        ("hawker", 34.6, 98.0, 150),
        ("hawker", 62.0, 127.0, 100),
        ("organ_grinder", 61.4, 95.6, LOWER_LEFT),
        ("puppet_booth", 33.6, 89.0, LOWER_LEFT),
        ("flower_seller", 58.4, 108.6, LOWER_RIGHT),
        ("constable", 43.0, 116.6, 200),
        ("on_a_bench", 40.0, 87.4, LOWER_RIGHT),
        ("on_a_bench", 52.0, 87.4, LOWER_RIGHT),
        ("goat", 9.8, 128.0, 200),
    ):
        d.put(kind, x, y, facing, worn=False)
    d.trees_along("lime_1 lime_2", (23.0, 84.4), (65.0, 84.4), 7, pits=True)
    d.trees_along("lime_1 lime_2", (69.0, 91.0), (69.0, 127.0), 6, pits=True)
    d.crowd(MARKETGOERS, (10.0, 83.0), (71.0, 142.0), 84, 0.35)


def small_town_park() -> District:
    """A small town round its park: a gravel walk round the bandstand, beds and a swans' pond inside railings, houses in their gardens
    and a few tenements looking on."""
    d = District("small_town_park", 37)
    _streets(d)
    _park(d)

    # Left: gardens along the park, a tenement at the crossing.
    d.row(LOWER_RIGHT, 71.6, 52.8, "tenement_green", walk=1.7)
    villa(d, "house_2", LOWER_RIGHT, 72.0, 9.0, 30.0, "pickets")
    villa(d, "house_blue", LOWER_RIGHT, 72.0, 30.0, 51.0, "hedge")
    d.fence("rails", (30.0, 72.0), (30.0, 30.0), out=LOWER_LEFT)
    d.fence("rails", (51.0, 72.0), (51.0, 30.0), out=LOWER_LEFT)
    garden(d, "beds", (11.0, 45.0), (29.0, 57.0))
    garden(d, "flowers", (32.0, 47.0), (41.0, 57.0))
    garden(d, "washing", (41.0, 46.0), (50.0, 57.0))
    garden(d, "yard", (53.0, 46.0), (70.0, 58.0))
    garden(d, "orchard", (10.0, 31.0), (29.0, 44.0))
    garden(d, "beds", (32.0, 33.0), (50.0, 45.0))
    garden(d, "beds", (53.0, 33.0), (71.0, 44.4))
    d.fence("wattle", (9.0, 30.0), (72.0, 30.0), (10.0, 32.0), out=LOWER_RIGHT)
    for model, a, b, fence in (("house_ochre", 9.0, 30.0, "wattle"),):
        villa(d, model, LOWER_LEFT, 9.0, a, b, fence, a + 12.0)
    garden(d, "orchard", (26.0, 10.0), (71.0, 28.6))
    d.fence("rails", (9.0, 30.0), (9.0, 72.0), (22.0,), out=LOWER_LEFT)
    d.fence("rails", (9.0, 9.0), (72.0, 9.0), (34.0,))
    d.fence("rails", (72.0, 9.0), (72.0, 58.0), (24.0,))

    # Top: tenements round the corner, the back gardens of a school of houses behind.
    d.row(
        LOWER_RIGHT,
        71.6,
        82.0,
        "tenement",
        "house_white",
        4.4,
        "house_ochre",
        "tenement_2",
        walk=1.7,
    )
    d.row(LOWER_LEFT, 81.4, 41.0, "tenement_brown", walk=1.7)
    villa(d, "house_yellow", LOWER_LEFT, 81.0, 22.0, 39.6, "pickets")
    d.fence("rails", (81.0, 22.0), (112.0, 22.0), out=LOWER_RIGHT)
    d.fence("rails", (95.0, 40.0), (112.0, 40.0), out=LOWER_RIGHT)
    d.fence("wattle", (112.0, 9.0), (112.0, 57.6), (20.0, 40.0), out=LOWER_LEFT)
    garden(d, "yard", (95.4, 45.0), (111.0, 58.0))
    garden(d, "beds", (96.0, 24.0), (111.0, 38.0))
    garden(d, "orchard", (82.0, 10.0), (111.0, 21.0))
    garden(d, "washing", (114.0, 46.0), (125.0, 58.0))
    garden(d, "hens", (126.0, 46.0), (142.0, 58.0))
    garden(d, "beds", (114.0, 31.0), (142.0, 44.0))
    garden(d, "orchard", (114.0, 10.0), (142.0, 29.0))
    d.fence("rails", (81.0, 9.0), (144.0, 9.0), (15.0, 47.0))
    d.fence("rails", (144.0, 9.0), (144.0, 72.0))
    d.fence("rails", (81.0, 9.0), (81.0, 22.0), out=LOWER_LEFT)

    # Right: the sunny side, villas behind hedges between two tenements.
    d.row(LOWER_LEFT, 81.4, 81.8, "tenement_buff", walk=1.7)
    d.row(LOWER_LEFT, 81.4, 125.4, "tenement_rose", walk=1.7)
    villa(d, "house_white", LOWER_LEFT, 81.0, 101.4, 125.0, "hedge")
    for model, a, b, fence in (
        ("house", 95.4, 112.0, "pickets"),
        ("house_yellow", 112.0, 128.0, "wattle"),
        ("house_blue", 128.0, 144.0, "pickets"),
    ):
        villa(d, model, LOWER_RIGHT, 144.0, a, b, fence)
    for x in (112.0, 128.0):
        d.fence("rails", (x, 144.0), (x, 106.0), out=LOWER_LEFT)
    garden(d, "beds", (97.0, 116.0), (111.0, 129.0))
    garden(d, "beds", (114.0, 117.0), (127.0, 129.0))
    garden(d, "flowers", (130.0, 117.0), (142.0, 129.0))
    garden(d, "washing", (98.0, 107.0), (109.0, 116.0))
    garden(d, "orchard", (113.0, 107.0), (143.0, 116.0))
    d.fence("wattle", (96.0, 106.0), (144.0, 106.0), (8.0, 36.0), out=LOWER_RIGHT)
    garden(d, "yard", (95.4, 92.0), (110.0, 104.6))
    garden(d, "beds", (112.0, 92.0), (142.0, 104.0))
    garden(d, "orchard", (96.0, 82.0), (143.0, 90.6))
    d.fence("rails", (95.0, 81.0), (144.0, 81.0), (20.0,), out=UPPER_LEFT)
    d.fence("rails", (144.0, 81.0), (144.0, 144.0), (24.0,))

    for kind, lane, line, at, on in (
        ("landau", "x", 76.5, 30.0, True),
        ("gig", "x", 76.5, 122.0, False),
        ("omnibus", "y", 76.5, 116.0, False),
        ("farm_cart", "y", 76.5, 34.0, True),
        ("dray", "x", 76.5, 60.0, False),
        ("rider", "y", 76.5, 96.0, True),
        ("hay_wagon", "x", 148.5, 84.0, False),
        ("farmer", "y", 4.5, 60.0, True),
        ("farm_cart", "y", 4.5, 112.0, False),
        ("milkmaid", "x", 76.5, 104.0, True),
    ):
        d.going(kind, lane, line, at, on, 1.5)
    d.crowd(TOWNSFOLK, (10.0, 72.6), (143.0, 80.4), 20)
    d.crowd(TOWNSFOLK, (72.6, 12.0), (80.4, 143.0), 14)
    return d


def _park(d: District) -> None:
    """The park: railings with a gate in every side, walks from them to the round one, the bandstand in its middle."""
    middle = (42.0, 110.0)
    d.ground.box("lawn", (8.6, 80.6), (72.4, 144.4), 0.4)
    for a, b, gate in (
        ((9.0, 81.0), (72.0, 81.0), 33.0),
        ((72.0, 81.0), (72.0, 144.0), 29.0),
        ((9.0, 144.0), (72.0, 144.0), 33.0),
        ((9.0, 81.0), (9.0, 144.0), 29.0),
    ):
        level = a[1] == b[1]
        d.fence(
            "railings",
            a,
            b,
            (gate,),
            (LOWER_RIGHT if a[1] > 100 else UPPER_LEFT)
            if level
            else (UPPER_RIGHT if a[0] > 50 else LOWER_LEFT),
        )
    for spot in ((42.75, 79.4), (42.75, 146.0), (7.4, 110.25), (73.6, 110.25)):
        d.ground.line("gravel", [spot, middle], 1.5)
    d.ground.ring("gravel", middle, 19.0, 1.5)
    d.ground.disc("gravel", middle, 8.4)
    d.put("bandstand", *middle, LOWER_LEFT)
    # Beds in the four quarters between the bandstand and the round walk.
    for a, look in ((45.0, 0), (135.0, 1), (225.0, 2), (315.0, 0)):
        x, y = (
            middle[0] + 13.6 * math.cos(math.radians(a)),
            middle[1] + 13.6 * math.sin(math.radians(a)),
        )
        d.put("parterre" if look != 1 else "round_bed", x, y, a, look, worn=False)
    for k in range(8):
        a = 22.5 + 45.0 * k
        x, y = (
            middle[0] + 16.4 * math.cos(math.radians(a)),
            middle[1] + 16.4 * math.sin(math.radians(a)),
        )
        d.put("on_a_bench" if k % 2 else "village_bench", x, y, a, worn=False)
    # The swans' pond in the corner nearest to the viewer.
    pond = (22.6, 131.0)
    ring = d.pond(pond, (10.4, 6.4), 42)
    d.put("swans", 23.6, 131.6, 230)
    d.put("ducks", 18.6, 127.6)
    for k in (4, 6, 17, 19, 21, 33):
        d.put("reeds", *ring[k], stray=0.3)
    d.put("rowing_boat", 28.0, 135.4, 60)
    d.tree("willow", 13.0, 120.6, 0.95)
    d.put("angler", 30.8, 129.6, 180)
    d.put("village_bench", 24.0, 121.6, LOWER_RIGHT, worn=False)
    # Old trees at the back and the sides, thinner towards the viewer.
    for x, y, kind, size in (
        (66.6, 86.4, "copper_beech", 0.95),
        (55.0, 86.4, "chestnut", 0.95),
        (67.0, 98.4, "lime_tall", 0.95),
        (30.0, 86.6, "maple", 1.0),
        (19.0, 88.0, "oak", 0.8),
        (13.6, 99.6, "birch", 1.0),
        (66.4, 122.6, "maple", 0.95),
        (67.4, 136.4, "chestnut", 0.9),
        (56.6, 138.0, "birch", 0.95),
        (50.6, 90.4, "lilac", 1.0),
        (60.8, 91.4, "lilac_white", 1.0),
        (24.0, 94.6, "hazel", 0.95),
        (12.6, 137.8, "hazel", 0.9),
        (37.0, 139.6, "lilac", 0.9),
        (62.0, 129.6, "hazel", 0.9),
        (12.4, 106.0, "shrub", 1.1),
    ):
        d.tree(kind, x, y, size)
    d.put("rose_bed", 48.6, 136.4, 0, worn=False)
    d.put("rose_bed", 36.4, 136.4, 180, worn=False)
    d.put("picnic", 56.6, 127.6, 200)
    d.put("croquet", 61.6, 104.4, 100)
    d.put("statue", 42.6, 87.0, LOWER_RIGHT, worn=False)
    d.put("sundial", 18.2, 103.4)
    d.put("balloon_seller", 37.6, 123.4, 160)
    d.put("strolling_pair", 26.0, 116.4, 120)
    d.crowd(
        "lady lady couple couple gentleman mother_and_child boy girl",
        (30.0, 97.0),
        (56.0, 124.0),
        24,
        0.4,
    )
    d.crowd("lady couple gentleman mother_and_child boy girl", (11.0, 83.0), (70.0, 142.0), 18, 0.8)
