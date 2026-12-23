"""The last two of the example districts of the Godot trial, where people live in blocks of flats: the middle of a city of the 1950s, and
an estate of the 1970s with its blocks standing free among lawns, playgrounds and parked cars."""

from __future__ import annotations

import math
from collections.abc import Iterator

from district_cities import LEFT, NEAR, RIGHT, TOP, corners, lay_block, passage
from district_kit import (
    CELL,
    LOWER_LEFT,
    LOWER_RIGHT,
    UPPER_LEFT,
    UPPER_RIGHT,
    VIEWER,
    District,
    Spot,
)
from district_towns import BUSHES

OF_1958 = (
    "clerk clerk clerk clerk shopper shopper shopper shopper pair schoolchild mechanic postman"
)
OF_1975 = "in_denim in_denim in_denim in_shoulder_pads in_shoulder_pads schoolchild schoolchild"
CARS = {"tiny": 6, "hatch": 6, "boxy": 5, "estate": 2, "square_van": 3}
"""What stands parked before the blocks of the 1970s, and in how many looks: all of them come before any comes again."""
BAY = 2.5
"""How wide a car's place is, in metres."""


def city_flats() -> District:
    """The middle of a city about 1958: blocks of flats of white render and of brick over the shops, older tenements among them, and in
    the sun between them a square with a fountain, lawns and a cafe."""
    d = District("city_flats", 59)
    d.asphalt = True
    d.streets()
    _open_square(d)

    lay_block(d, LEFT, "arches")
    d.row(LOWER_RIGHT, 71.6, 9.4, "flats_2", "flats", 6.7, "flats_brown")
    d.row(LOWER_LEFT, 9.4, 9.4, "flats_cream", "tenement_rose")
    d.row(UPPER_LEFT, 9.4, 23.4, "tenement", 4.0, "tenement_brown")
    d.row(UPPER_RIGHT, 71.6, 21.8, "tenement_green", "tenement_buff")
    passage(d, LOWER_RIGHT, 71.6, 46.4, 53.1, 16.0)
    _gap(d, (9.4, 46.1), 12.1, "maple")
    _back_court(d, (9.4, 9.4), "chestnut")

    lay_block(d, TOP, "arches")
    d.row(LOWER_RIGHT, 71.6, 81.4, "flats_cream", "flats_2", 6.7, "flats")
    d.row(LOWER_LEFT, 81.4, 9.4, "flats_brown", "flats")
    d.row(UPPER_LEFT, 9.4, 95.4, "tenement_2", "tenement_buff")
    d.row(UPPER_RIGHT, 143.6, 21.8, "tenement_rose", "tenement")
    passage(d, LOWER_RIGHT, 71.6, 118.4, 125.1, 16.0)
    _gap(d, (81.4, 46.4), 11.8, "lime_tall")
    _back_court(d, (81.4, 9.4), "maple")

    lay_block(d, RIGHT, "arches")
    d.row(LOWER_RIGHT, 143.6, 81.4, "flats", "flats_2", 6.7, "flats_cream")
    d.row(LOWER_LEFT, 81.4, 81.4, "tenement_buff", 4.0, "flats_brown")
    d.row(UPPER_LEFT, 81.4, 95.4, "tenement_green", "tenement_rose")
    d.row(UPPER_RIGHT, 143.6, 93.8, "tenement", "tenement_brown")
    passage(d, LOWER_RIGHT, 143.6, 118.4, 125.1, 16.0)
    _gap(d, (81.4, 122.1), 8.1, "birch")
    _back_court(d, (81.4, 81.4), "lime_tall")

    for block in (LEFT, TOP, NEAR, RIGHT):
        d.lamps("arc", *corners(block), 21.0)
        d.walkers(OF_1958 + " pram constable nuns", *corners(block), 34)
    for kind, lane, line, at, on in (
        ("decker", "x", 76.5, 20.0, True),
        ("small", "x", 76.5, 31.0, True),
        ("finned", "x", 76.5, 42.0, False),
        ("saloon", "x", 76.5, 53.0, True),
        ("taxi", "x", 76.5, 63.0, False),
        ("roundback", "x", 76.5, 90.0, True),
        ("decker", "x", 76.5, 104.0, False),
        ("van", "x", 76.5, 119.0, True),
        ("scooter", "x", 76.5, 128.0, False),
        ("small", "x", 76.5, 136.0, True),
        ("saloon", "y", 76.5, 88.0, True),
        ("taxi", "y", 76.5, 98.0, False),
        ("decker", "y", 76.5, 113.0, True),
        ("scooter", "y", 76.5, 125.0, True),
        ("finned", "y", 76.5, 137.0, False),
        ("lorry", "y", 76.5, 58.0, True),
        ("small", "y", 76.5, 40.0, False),
        ("coach", "x", 148.5, 22.0, True),
        ("small", "x", 148.5, 33.0, False),
        ("packed_saloon", "x", 148.5, 44.0, True),
        ("cyclist", "x", 148.5, 53.0, True),
        ("finned", "x", 148.5, 64.0, False),
        ("van", "x", 148.5, 88.0, True),
        ("saloon", "x", 148.5, 99.0, False),
        ("roundback", "x", 148.5, 110.0, True),
        ("errand_boy", "x", 148.5, 118.0, False),
        ("taxi", "x", 148.5, 129.0, True),
        ("small", "y", 4.5, 22.0, True),
        ("lorry", "y", 4.5, 38.0, False),
        ("saloon", "y", 4.5, 52.0, True),
        ("roundback", "y", 4.5, 66.0, False),
        ("high_cab", "y", 4.5, 88.0, True),
        ("taxi", "y", 4.5, 100.0, False),
        ("small", "y", 4.5, 112.0, True),
        ("corrugated_van", "y", 4.5, 126.0, False),
        ("scooter", "y", 4.5, 136.0, True),
        ("van", "y", 148.5, 66.0, True),
        ("saloon", "y", 148.5, 112.0, False),
        ("small", "x", 4.5, 60.0, True),
    ):
        d.going(kind, lane, line, at, on, 1.45)
    return d


def _gap(d: District, at: Spot, long: float, tree: str) -> None:
    """What is left free between two blocks along a street that faces the sun: a lawn with a tree behind a railing."""
    x, y = at
    d.fence("railings", (x + 0.2, y + 0.2), (x + 0.2, y + long - 0.2), (), LOWER_LEFT)
    d.island((x + 0.8, y + 0.6), (x + 12.6, y + long - 0.6), 0.6)
    d.tree(tree, x + 5.6, y + long / 2, 0.8)
    d.tree(BUSHES, x + 2.4, y + 2.4, 0.8)
    d.tree(BUSHES, x + 9.6, y + long - 2.4, 0.8)


def _back_court(d: District, corner: Spot, tree: str) -> None:
    """The yard behind the blocks: a green with a sandpit and a swing, washing, sheds, bins and what its people drive."""
    x, y = corner
    d.island((x + 18.0, y + 16.0), (x + 44.0, y + 38.0), 1.6)
    d.tree(tree, x + 31.0, y + 20.4, 0.85)
    d.tree("birch", x + 40.6, y + 19.4, 0.85)
    d.tree(BUSHES, x + 20.6, y + 18.6, 0.9)
    d.tree(BUSHES, x + 41.8, y + 26.0, 0.85)
    d.put("sandpit", x + 24.4, y + 26.6, LOWER_RIGHT, 0, worn=False)
    d.put("swing", x + 33.6, y + 28.4, LOWER_LEFT)
    d.put("estate_bench", x + 27.4, y + 20.2, LOWER_RIGHT, 2, worn=False)
    d.put("estate_bench", x + 36.4, y + 22.6, LOWER_RIGHT, 1, worn=False)
    d.put("round_bed", x + 39.4, y + 33.6, worn=False)
    for u, v, kind, facing in (
        (47.0, 22.0, "washing", LOWER_LEFT),
        (47.0, 31.6, "washing", LOWER_LEFT),
        (22.6, 13.6, "shed", LOWER_RIGHT),
        (33.6, 14.2, "bins", LOWER_RIGHT),
        (24.0, 41.4, "small", UPPER_RIGHT),
        (30.6, 41.6, "van", LOWER_LEFT),
        (37.6, 41.4, "small", UPPER_RIGHT),
        (16.0, 26.0, "roundback", LOWER_RIGHT),
        (16.0, 33.0, "small", UPPER_LEFT),
    ):
        d.put(kind, x + u, y + v, facing, worn=False)
    d.crowd(
        "mechanic schoolchild schoolchild shopper", (x + 15.0, y + 14.0), (x + 48.0, y + 44.0), 7
    )


def _open_square(d: District) -> None:
    """The square under its two rows of blocks: broad ways of flagstones to a fountain, a lawn with flowers in every corner of it, limes
    before the shops and a cafe under the awning of the white block."""
    lay_block(d, NEAR, "arches")
    d.row(LOWER_RIGHT, 95.0, 9.4, "flats", "flats_2", walk=3.2)
    d.row(LOWER_LEFT, 57.8, 81.4, "flats_brown", "flats_cream", 6.7, "flats_2", walk=3.2)
    passage(d, LOWER_LEFT, 57.8, 118.4, 125.1, 12.0)
    d.island((47.4, 82.4), (56.8, 91.6), 1.0)
    d.tree("chestnut", 52.0, 87.0, 0.9)
    d.fence("railings", (46.8, 81.6), (57.4, 81.6), (), UPPER_LEFT)

    middle = (32.0, 121.0)
    d.ground.box("flags", (9.4, middle[1] - 3.4), (55.0, middle[1] + 3.4))
    d.ground.box("flags", (middle[0] - 3.4, 98.0), (middle[0] + 3.4, 143.6))
    d.ground.disc("flags", middle, 11.4)
    d.ground.disc("arches", middle, 8.6)
    d.ground.disc("flags", middle, 8.6, off=True)
    d.ground.ring("flags", middle, 6.4, 0.3)
    d.put("fountain", *middle, VIEWER, worn=False)
    for k in range(8):
        a = 22.5 + 45.0 * k
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        d.put("bench", middle[0] + 9.8 * c, middle[1] + 9.8 * s, a + 180.0, worn=False)
    lawns = [
        ((x0, y0), (x1, y1))
        for x0, x1 in ((12.0, 24.0), (40.0, 52.0))
        for y0, y1 in ((101.6, 111.6), (130.4, 140.4))
    ]
    for low, high in lawns:
        _green(d, low, high)

    # Under the awning of the white block, and what a square lives on.
    for k, (x, y) in enumerate(((12.6, 98.0), (17.0, 98.6), (21.4, 97.8), (25.6, 98.6))):
        d.put("empty_table", x, y, 90, k, worn=False)
    d.put("waiter", 19.0, 96.6, 120)
    d.put("kiosk", 51.6, 114.6, LOWER_LEFT, worn=False)
    d.put("bill_column", 13.0, 115.4, LOWER_LEFT, worn=False)
    d.put("bill_column", 51.6, 127.6, LOWER_LEFT, worn=False)
    d.put("flower_seller", 37.4, 100.2, LOWER_RIGHT, worn=False)
    for x, y, look in (
        (26.6, 142.0, 0),
        (37.4, 142.0, 2),
        (11.2, 115.6, 1),
        (11.2, 126.4, 0),
        (26.8, 113.4, 2),
        (37.2, 128.6, 1),
    ):
        d.put("bowl", x, y, look=look, worn=False)
    for x, y in ((40.0, 118.0), (22.0, 125.0), (33.0, 135.0)):
        d.put("pigeons", x, y, d.rng.uniform(0, 360), worn=False)
    d.crowd(OF_1958 + " pram dog_of_1950", (10.6, 96.6), (54.6, 143.0), 78, 0.4, lawns)


def _green(d: District, low: Spot, high: Spot) -> None:
    """A lawn of the square: flowers in its middle and a young tree in each corner away from the viewer."""
    (x0, y0), (x1, y1) = low, high
    d.island(low, high, 1.4, 0.6)
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    d.put("parterre", mx, my + 0.6, LOWER_LEFT, worn=False)
    for u, v, kind in (
        (x0 + 2.2, y0 + 2.0, "lime_1"),
        (x1 - 2.2, y0 + 2.0, "birch"),
        (x1 - 2.0, y1 - 2.2, "lilac"),
    ):
        d.tree(kind, u, v, 0.8)
    d.tree("box_ball", x0 + 1.8, y1 - 1.8, 1.1)


# The estate


def estate() -> District:
    """An estate of about 1975: long blocks of concrete panels with balconies in one colour each, a road with parked cars before every
    one, a playground, a football pitch and a pond on the lawns between, and a market by the bus stop."""
    d = District("estate", 61)
    d.asphalt = True
    d.streets()
    cars = _cars(d)
    _playground_block(d, cars)
    _pitch_block(d, cars)
    _pond_block(d, cars)
    _market_block(d)

    for block in (LEFT, TOP, NEAR, RIGHT):
        d.lamps("arc", *corners(block), 21.0)
        d.walkers(OF_1975 + " pushchair dog_of_today", *corners(block), 17)
    for kind, lane, line, at, on in (
        ("square_bus", "x", 148.5, 49.6, False),
        ("hatch", "x", 148.5, 24.0, True),
        ("tiny", "x", 148.5, 36.0, True),
        ("boxy_taxi", "x", 148.5, 64.0, True),
        ("tiny", "x", 148.5, 88.0, False),
        ("box_lorry", "x", 148.5, 104.0, True),
        ("racer", "x", 148.5, 114.0, True),
        ("hatch", "x", 148.5, 132.0, False),
        ("estate", "x", 76.5, 22.0, True),
        ("tiny", "x", 76.5, 34.0, False),
        ("bmx", "x", 76.5, 41.0, True),
        ("hatch", "x", 76.5, 60.0, True),
        ("square_bus", "x", 76.5, 100.0, True),
        ("tiny", "x", 76.5, 116.0, False),
        ("boxy", "x", 76.5, 130.0, True),
        ("tiny", "y", 76.5, 92.0, True),
        ("square_van", "y", 76.5, 108.0, False),
        ("hatch", "y", 76.5, 124.0, True),
        ("racer", "y", 76.5, 134.0, False),
        ("boxy", "y", 76.5, 54.0, True),
        ("hatch", "y", 76.5, 20.0, False),
        ("tiny", "y", 4.5, 24.0, True),
        ("boxy", "y", 4.5, 40.0, False),
        ("ice_cream_van", "y", 4.5, 52.0, True),
        ("hatch", "y", 4.5, 66.0, False),
        ("tiny", "y", 4.5, 90.0, True),
        ("square_van", "y", 4.5, 108.0, True),
        ("bmx", "y", 4.5, 118.0, False),
        ("tiny", "y", 4.5, 132.0, False),
        ("hatch", "y", 148.5, 66.0, True),
        ("tiny", "y", 148.5, 104.0, False),
        ("boxy", "x", 4.5, 62.0, True),
        ("tiny", "x", 4.5, 100.0, False),
    ):
        d.going(kind, lane, line, at, on, 1.45)
    return d


def _slab(d: District, front: float, line: float, start: float, *models: str) -> None:
    """A long block put together of lengths, with a walk of flagstones along it, a way to each of its doors, and between them bushes,
    roses and a bench for the old women."""
    spots = d.row(front, line, start, *models)
    level = front == LOWER_RIGHT
    out = 1 if level else -1

    def at(along: float, off: float) -> Spot:
        return (along, line + out * off) if level else (line + out * off, along)

    edge = 9.4 if start < CELL else 9.4 + CELL
    d.ground.line("flags", [at(edge - 0.4, 3.8), at(edge + 62.6, 3.8)], 1.1)
    for k, spot in enumerate(spots):
        door = spot[0] if level else spot[1]
        d.ground.line("flags", [at(door, -0.6), at(door, 3.8)], 1.4)
        for side in (-1, 1):
            d.put("bowl", *at(door + side * 2.2, 1.7), look=k, worn=False)
            for step in (3.9, 5.3, 6.9):
                d.tree(
                    "shrub hazel lilac" if step > 5 else "shrub",
                    *at(door + side * step, 0.6 + 0.7 * (step > 5)),
                    0.62,
                )
        d.put("estate_bench", *at(door + 3.6, 2.0), front, (0, 1, 2)[k % 3], worn=False)


def _parking(
    d: District,
    front: float,
    line: float,
    start: float,
    bays: int,
    end: float,
    cars: Iterator[tuple[str, int]],
) -> None:
    """A road along a block, `line` its side further from it, with places for cars to stand across it. It runs from `start` on to `end`,
    over the pavement and out into the street."""
    level = front == LOWER_RIGHT
    out = 1 if level else -1
    lane = "setts_x" if level else "setts_y"

    def box(stuff: str, along: Spot, off: Spot, corner: float = 0.0, cut: bool = False) -> None:
        lo, hi = sorted(line + out * v for v in off)
        a, b = sorted(along)
        spots = ((a, lo), (b, hi)) if level else ((lo, a), (hi, b))
        d.ground.box(stuff, *spots, corner, cut)

    side = 1 if end > start else -1
    first = start + side * 2.0
    last = first + side * BAY * bays
    box("flags", (start - side * 0.35, end), (-5.35, 0.35), 0.8)
    box("flags", (first - side * 0.35, last + side * 0.35), (-0.4, 5.55), 0.5)
    box("flags", (start, end + side * 2.0), (-5.0, 0.0), 0.8, True)
    box("flags", (first, last), (-0.5, 5.2), 0.3, True)
    box(lane, (start, end + side * 2.0), (-5.0, 0.0), 0.8)
    box(lane, (first, last), (-0.5, 5.2), 0.3)
    for k in range(1, bays):
        u = first + side * BAY * k
        box("flags", (u - 0.12, u + 0.12), (0.4, 5.2))
    for k in range(bays):
        if d.rng.random() < 0.24:
            continue
        kind, look = next(cars)
        along = first + side * BAY * (k + 0.5)
        spot = line + out * d.rng.uniform(2.5, 2.8)
        facing = front + (180.0 if d.rng.random() < 0.6 else 0.0)
        d.put(
            kind,
            *((along, spot) if level else (spot, along)),
            facing,
            look,
            worn=False,
        )


def _cars(d: District) -> Iterator[tuple[str, int]]:
    """The cars of those who live here, one after another: every look of every kind once, then all of them again in another order."""
    every = [(kind, look) for kind, many in CARS.items() for look in range(many)]
    while True:
        d.rng.shuffle(every)
        yield from every


def _trodden(d: District, *points: Spot) -> None:
    """A short cut people wore across a lawn."""
    d.ground.line("earth", points, 0.9)
    d.ground.line("lawn", points, 0.5, True, 0.5)


def _worn(d: District, at: Spot, reach: float) -> None:
    """Turf the players' boots wore through, tufts of it still standing."""
    d.ground.disc("earth", at, 2.2 * reach, long=1.4, turn=90.0)
    for k in range(16):
        r, a = reach * math.sqrt((k + 0.5) / 16), 2.399963 * k
        spot = at[0] + 0.7 * r * math.cos(a), at[1] + 1.25 * r * math.sin(a)
        d.ground.disc(
            "lawn", spot, d.rng.uniform(0.28, 0.5) * reach * (1.15 - 0.5 * r / reach), off=True
        )


def _playground_block(d: District, cars: Iterator[tuple[str, int]]) -> None:
    """The block in orange: its lawn has the playground, the frame for beating carpets and the washing."""
    lay_block(d, LEFT)
    _slab(d, LOWER_LEFT, 58.2, 13.0, "flats_3", "flats_3", "flats_3")
    _parking(d, LOWER_LEFT, 46.6, 14.125, 20, 73.6, cars)
    d.put("bins", 49.2, 11.4, LOWER_RIGHT, worn=False)

    low, high = (13.0, 24.0), (37.6, 46.4)
    d.ground.band("flags", (low[0] - 0.4, low[1] - 0.4), (high[0] + 0.4, high[1] + 0.4), 3.4, 0.5)
    d.ground.box("gravel", low, high, 3.0)
    d.ground.line("flags", [(9.4, 50.4), (41.0, 50.4)], 0.9)
    d.ground.line("flags", [(25.0, 50.4), (25.0, 46.0)], 0.9)
    _trodden(d, (41.0, 62.0), (30.0, 60.4), (17.0, 66.8), (9.6, 72.6))
    for kind, x, y, facing, look in (
        ("climbing", 17.4, 29.0, 20.0, 1),
        ("slide", 27.0, 29.0, LOWER_LEFT + 20.0, 0),
        ("roundabout", 33.6, 31.0, 0.0, 0),
        ("climbing", 33.6, 39.4, LOWER_RIGHT, 0),
        ("sandpit", 18.4, 39.6, LOWER_RIGHT, 0),
        ("seesaw", 26.2, 37.0, 30.0, 0),
        ("swing", 26.4, 42.6, LOWER_RIGHT, 0),
    ):
        d.put(kind, x, y, facing, look, worn=False)
    for x, y, facing, look in (
        (22.4, 25.2, LOWER_RIGHT, 2),
        (36.4, 35.2, LOWER_LEFT, 1),
        (13.6, 34.4, UPPER_RIGHT, 3),
    ):
        d.put("estate_bench", x, y, facing, look, worn=False)
    d.put("carpet_frame", 33.6, 55.4, LOWER_RIGHT, 0, worn=False)
    d.put("carpet_frame", 24.6, 55.8, LOWER_RIGHT, 1, worn=False)
    for x, y in ((15.6, 57.0), (19.4, 57.0)):
        d.put("washing", x, y, LOWER_LEFT, worn=False)
    d.crowd("schoolchild schoolchild in_shoulder_pads pushchair", low, high, 8, 0.7)
    for x, y, kind, size in (
        (12.4, 13.0, "birch", 1.0),
        (17.6, 11.8, "birch", 0.92),
        (22.8, 14.0, "maple", 0.9),
        (30.4, 12.2, "poplar", 0.9),
        (36.0, 13.4, "poplar", 0.94),
        (28.0, 19.2, "lilac", 1.0),
        (12.6, 20.4, "hazel", 1.0),
        (39.0, 22.0, "lilac_white", 0.95),
        (30.4, 67.4, "lime_tall", 0.86),
        (36.8, 68.4, "birch", 0.9),
        (12.2, 66.6, "shrub", 1.0),
        (22.0, 69.8, "lilac", 0.9),
        (68.0, 11.0, "maple", 0.8),
        (68.0, 69.6, "birch", 0.8),
    ):
        d.tree(kind, x, y, size)


def _pitch_block(d: District, cars: Iterator[tuple[str, int]]) -> None:
    """The block in yellow at the back, and before it a football pitch worn bare before the goals, a table for table tennis and a grove."""
    lay_block(d, TOP)
    _slab(d, LOWER_RIGHT, 22.6, 85.5, "flats_yellow", "flats_yellow", "flats_yellow")
    _parking(d, LOWER_RIGHT, 34.6, 137.875, 20, 79.4, cars)
    d.put("bins", 141.4, 32.0, LOWER_LEFT, worn=False)

    low, high = (87.0, 46.0), (117.0, 65.0)
    middle = (low[0] + high[0]) / 2, (low[1] + high[1]) / 2
    for x, reach in ((low[0] + 1.7, 2.3), (high[0] - 1.7, 2.3), (middle[0], 1.0)):
        _worn(d, (x, middle[1]), reach)
    d.ground.band("flags", low, high, 0.0, 0.25)
    halfway = middle[0] + 0.125
    d.ground.line("flags", [(halfway, low[1]), (halfway, high[1])], 0.13)
    d.ground.ring("flags", middle, 3.6, 0.13)
    d.put("goal", low[0], middle[1], UPPER_RIGHT, 0, worn=False)
    d.put("goal", high[0], middle[1], LOWER_LEFT, 0, worn=False)
    for x, y, kind, facing in (
        (90.0, 55.0, "in_denim", 0.0),
        (114.0, 56.2, "schoolchild", 180.0),
        (98.0, 52.0, "schoolchild", 20.0),
        (100.6, 58.8, "in_denim", 330.0),
        (105.4, 54.4, "schoolchild", 170.0),
        (107.0, 60.4, "in_denim", 200.0),
        (96.0, 60.0, "schoolchild", 350.0),
        (109.6, 50.8, "schoolchild", 150.0),
    ):
        d.put(kind, x, y, facing, stray=0.3, worn=False)
    d.put("estate_bench", 96.0, 44.4, LOWER_RIGHT, 2, worn=False)
    d.put("estate_bench", 107.0, 44.4, LOWER_RIGHT, 1, worn=False)
    d.ground.line("flags", [(121.6, 40.4), (121.6, 73.6)], 0.9)
    d.ground.box("gravel", (125.6, 45.6), (134.4, 52.4), 1.2)
    d.put("tennis_table", 130.0, 49.0, LOWER_LEFT + 6.0, 0, worn=False)
    _trodden(d, (121.6, 58.0), (131.0, 61.6), (143.4, 60.4))
    for x, y, kind, size in (
        (126.4, 56.4, "birch", 0.95),
        (133.4, 57.0, "birch", 1.0),
        (139.6, 53.0, "maple", 0.9),
        (140.4, 44.2, "poplar", 0.92),
        (128.4, 66.6, "oak", 0.85),
        (136.8, 67.6, "birch", 0.92),
        (141.0, 69.6, "hazel", 0.95),
        (84.0, 43.6, "lilac_white", 0.95),
        (82.8, 68.0, "maple", 0.85),
        (90.0, 69.8, "shrub", 1.0),
        (104.0, 70.0, "lilac", 0.9),
        (114.8, 69.4, "shrub", 1.0),
        (82.4, 12.4, "birch", 0.8),
        (142.4, 12.0, "maple", 0.8),
    ):
        d.tree(kind, x, y, size)
    d.crowd(OF_1975, (122.6, 42.0), (142.0, 70.0), 7, 0.8)


def _pond_block(d: District, cars: Iterator[tuple[str, int]]) -> None:
    """The block in blue: the lawn before it goes round a pond with ducks, benches in the sun and a willow."""
    lay_block(d, RIGHT)
    _slab(d, LOWER_LEFT, 130.2, 84.0, "flats_blue", "flats_blue", "flats_blue")
    _parking(d, LOWER_LEFT, 118.6, 86.125, 20, 145.6, cars)
    d.put("bins", 121.2, 83.0, LOWER_RIGHT, worn=False)

    middle = (97.0, 109.0)
    d.ground.shape(
        "gravel",
        [
            (middle[0] + 14.0 * math.cos(a), middle[1] + 15.6 * math.sin(a))
            for a in (math.tau * k / 48 for k in range(48))
        ],
    )
    d.ground.shape(
        "gravel",
        [
            (middle[0] + 12.0 * math.cos(a), middle[1] + 13.6 * math.sin(a))
            for a in (math.tau * k / 48 for k in range(48))
        ],
        off=True,
    )
    d.ground.line("gravel", [(81.4, 109.0), (84.0, 109.0)], 1.0)
    d.ground.line("gravel", [(110.4, 112.0), (113.0, 112.0)], 1.0)
    d.ground.line("gravel", [(97.0, 124.0), (97.0, 143.6)], 1.0)
    ring = d.pond((97.6, 108.6), (7.4, 9.4), 20.0)
    mx, my = 97.6, 108.6
    d.ground.shape(
        "lawn", [(mx + (x - mx) * 1.05, my + (y - my) * 1.05) for x, y in ring], off=True
    )
    for k in (4, 6, 15, 17, 18, 29, 31):
        d.put("reeds", *ring[k], stray=0.2, worn=False)
    for x, y, facing in ((95.6, 106.0, 40.0), (100.6, 111.4, 200.0)):
        d.put("ducks", x, y, facing, worn=False)
    for x, y, facing, look in (
        (97.0, 92.6, LOWER_RIGHT, 0),
        (109.4, 103.0, LOWER_LEFT + 8.0, 1),
        (108.6, 118.0, LOWER_LEFT - 20.0, 2),
        (88.0, 95.4, 60.0, 3),
        (93.4, 131.0, UPPER_RIGHT, 1),
    ):
        d.put("estate_bench", x, y, facing, look, worn=False)
    for x, y, kind, size in (
        (103.4, 97.0, "willow", 0.95),
        (86.0, 86.4, "birch", 0.95),
        (92.0, 84.6, "birch", 1.0),
        (101.0, 85.0, "maple", 0.9),
        (108.8, 87.6, "copper_beech", 0.85),
        (83.6, 98.0, "hazel", 0.95),
        (106.6, 129.6, "chestnut", 0.85),
        (109.0, 138.6, "birch", 0.9),
        (85.4, 134.0, "lime_tall", 0.8),
        (86.6, 141.0, "lilac", 0.9),
        (103.0, 139.6, "shrub", 1.0),
        (84.0, 122.6, "lilac_white", 0.9),
        (140.4, 141.4, "maple", 0.8),
    ):
        d.tree(kind, x, y, size)
    d.put("round_bed", 91.0, 138.0, worn=False)
    d.crowd(OF_1975 + " pushchair jogger dog_of_today", (83.0, 91.0), (112.0, 126.0), 12, 0.7)
    d.crowd(OF_1975 + " jogger", (95.8, 126.0), (98.2, 142.0), 3, 0.3)


def _market_block(d: District) -> None:
    """A shorter block, and before it the estate's market: rows of stalls on flagstones, flowers in bowls, a fountain and the bus stop."""
    lay_block(d, NEAR)
    _slab(d, LOWER_RIGHT, 95.2, 29.0, "flats_green", "flats_green")
    low, high = (9.0, 102.4), (72.0, 144.0)
    d.ground.box("arches", low, high, 1.2)
    d.ground.band("flags", low, high, 1.2, 0.6)
    for x in (24.0, 38.0, 52.0):
        d.ground.line("flags", [(x, low[1]), (x, high[1])], 0.3)
    for y in (112.6, 122.8, 133.0):
        d.ground.line("flags", [(low[0], y), (high[0], y)], 0.3)
    d.ground.line("flags", [(38.0, 98.8), (38.0, 103.0)], 1.4)

    d.put("fountain", 58.6, 114.0, VIEWER, worn=False)
    d.ground.ring("flags", (58.6, 114.0), 6.6, 0.4)
    for a in (0.0, 90.0, 180.0, 270.0):
        c, s = math.cos(math.radians(a + 45)), math.sin(math.radians(a + 45))
        d.put("estate_bench", 58.6 + 8.0 * c, 114.0 + 8.0 * s, a + 225.0, worn=False)
    for k, x in enumerate((17.0, 23.4, 29.8, 36.2, 42.6)):
        d.put("stall", x, 109.0, LOWER_RIGHT, k, worn=False)
        d.put("stall", x, 120.6, LOWER_RIGHT, k + 2, worn=False)
    for k, (kind, x, y) in enumerate(
        (
            ("crocks", 18.4, 129.4),
            ("sacks", 24.4, 130.0),
            ("poultry", 30.0, 129.4),
            ("barrels", 35.6, 130.0),
            ("pumpkins", 41.6, 129.6),
        )
    ):
        d.put(kind, x, y, LOWER_RIGHT, k, worn=False)
    d.put("kiosk", 64.6, 128.4, LOWER_LEFT, 2, worn=False)
    d.put("bill_column", 53.4, 128.6, LOWER_LEFT, worn=False)
    d.put("bus_stop", 48.0, 141.6, LOWER_RIGHT, 0, worn=False)
    for k, (x, y) in enumerate(
        (
            (13.6, 105.0),
            (13.6, 117.6),
            (13.6, 130.0),
            (30.0, 141.4),
            (24.6, 141.4),
            (60.0, 141.4),
            (67.4, 104.8),
        )
    ):
        d.put("bowl", x, y, look=k, worn=False)
    for x, y in ((67.0, 119.6), (67.0, 137.6), (19.0, 137.4), (36.6, 137.8)):
        d.pit(x, y)
        d.tree("lime_1 lime_2", x, y, 0.85)
    for x, y in ((50.6, 121.0), (30.0, 114.8)):
        d.put("pigeons", x, y, d.rng.uniform(0, 360), worn=False)
    d.crowd(OF_1975 + " in_shoulder_pads in_shoulder_pads pushchair", low, high, 58, 0.4)
    for x, y, kind, size in (
        (12.0, 86.4, "birch", 1.0),
        (17.0, 90.0, "maple", 0.9),
        (22.6, 85.6, "poplar", 0.9),
        (12.4, 95.4, "lilac", 0.95),
        (67.8, 86.0, "chestnut", 0.85),
        (69.0, 95.0, "hazel", 0.9),
    ):
        d.tree(kind, x, y, size)
    d.put("skater", 26.0, 135.4, 160.0, worn=False)
