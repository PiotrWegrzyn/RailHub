"""What stands where on the plots of town cells (railroads.ui.pixel.plots): the layouts of gardens,
the banks of rivers through them, parks, squares and markets, and the fences round them.

A layout is drawn up on one sixth of a cell, the wedge between the cell's middle and one of its
edges, or on two beside each other, in metres: so far out from the middle of the cell towards the
middle of that edge, and so far across from there, to the right as it is seen from the middle. The
road runs FENCE_OUT out; a wedge is as wide there as it is long, and narrows to nothing at the
middle of the cell."""

import math
from collections.abc import Sequence
from dataclasses import dataclass, field, replace

from railroads.ui.pixel.road_surfaces import ASPHALT, DIRT, SETTS, STREET

# How far out from the middle of a cell the fence along its road stands.
FENCE_OUT = 29.9
TODAY = 6


@dataclass(frozen=True)
class Put:
    """Something standing in a layout: one of the things named, picked by chance, `out` metres from
    the middle of its cell and `across` metres aside, `turn` sixths of a turn round from facing
    out, or any way by chance if none is given; how often it is there, how far it may stray from
    its spot, and how many metres further down the map than its spot it stands, whichever sixth
    the layout lies on, as a ladder does before its tree. Who comes from the roads is turned half
    a sixth further. Those of a layout with the same number for `like` look alike, as cabbages in a
    row do."""

    what: tuple[str, ...]
    out: float
    across: float
    turn: int | None = 0
    often: float = 1.0
    strays: float = 0.0
    down: float = 0.0
    like: int | None = None

    @property
    def turning(self) -> int:
        return -1 if self.turn is None else self.turn


@dataclass(frozen=True)
class Layout:
    """What stands on one sixth of a cell, or on two beside each other (`sixths`), the second to
    the right of the first as seen from the middle; how often each kind of plot takes it beside
    others, the ages of the streets it belongs to, whether the fence along its first sixth has a
    gate, whether it is so grand that a cell takes one such at most, and whether it lies in the
    very middle of a cell with room for it instead, drawn up on the sixth in the middle of the
    free ones."""

    puts: tuple[Put, ...]
    often: dict[str, float] = field(hash=False)
    sixths: int = 1
    ages: tuple[int, int] = (0, TODAY)
    gate: bool = False
    star: bool = False
    middle: bool = False


def put(what: str, out: float, across: float, turn: int | None = 0, **more: float) -> Put:
    """A Put of one of the things named in `what`, parted by spaces."""
    return Put(tuple(what.split()), out, across, turn, **more)


def beyond(one: Put) -> Put:
    """The same on the second sixth of a layout, where it was drawn up on the first."""
    c, n = math.cos(math.pi / 3), math.sin(math.pi / 3)
    out, across = one.out * c - one.across * n, one.out * n + one.across * c
    turn = None if one.turn is None else one.turn + 1
    return replace(one, out=out, across=across, turn=turn)


# How much wider a sixth grows to either side with every metre further out.
WEDGE = math.tan(math.pi / 6)


def rows(
    what: str,
    outs: Sequence[float],
    apart: float,
    turn: int | None = 0,
    room: float = 1.0,
    alike: str = "",
    **more: float,
) -> tuple[Put, ...]:
    """Rows of something across a sixth, so far `outs`, `apart` metres from one to the next and at
    least `room` metres in from its sides, as many as it has room for there; all of them alike, or
    each "row" of them, or none."""
    found = []
    for n, out in enumerate(outs):
        count = int(2 * (out * WEDGE - room) / apart) + 1
        for k in range(count):
            one = put(what, out, (k - (count - 1) / 2) * apart, turn, **more)
            found.append(replace(one, like={"row": n, "all": 0}.get(alike)))
    return tuple(found)


# Who of the people on the roads is about on plots, by the name a layout calls them: from which
# roads, only these if any are named, and none of those.
FOLK_OF: dict[str, tuple[frozenset[int], tuple[str, ...], tuple[str, ...]]] = {
    "hens": (frozenset((DIRT,)), ("hens",), ()),
    "villagers": (
        frozenset((DIRT, SETTS)),
        (),
        ("hens", "shepherd", "cowherd", "goose_girl", "lamplighter", "sweep", "constable"),
    ),
    "children": (
        frozenset((DIRT, SETTS, STREET, ASPHALT)),
        ("boy", "girl", "sailor_suit", "in_shorts", "schoolchild", "skater"),
        (),
    ),
    "townsfolk": (frozenset((STREET, ASPHALT)), (), ("lamplighter", "sweep", "milkmaid")),
    "marketgoers": (
        frozenset((DIRT, SETTS, STREET, ASPHALT)),
        (),
        ("hens", "shepherd", "cowherd", "goose_girl", "lamplighter", "sweep", "wheelbarrow"),
    ),
}
# What goes on wheels and stands about on plots, by the name a layout calls it: the kinds of it on the
# roads (railroads.ui.pixel.kerbside), of which it takes those of the age.
WHEELS_OF: dict[str, tuple[str, ...]] = {
    "motor_cars": (
        *("tourer", "upright_saloon", "streamliner", "roundback", "small", "saloon", "finned"),
        *("hatch", "tiny", "boxy", "estate", "modern", "suv", "electric"),
    ),
    "taxis": ("motor_cab", "high_cab", "taxi", "boxy_taxi", "modern_taxi"),
    "vans": ("tradesmans_van", "corrugated_van", "van", "square_van", "parcel_van"),
    "buses": ("coach", "square_bus", "low_floor"),
}
# The trees and bushes of the map that stand on plots too: the family of their sprites, which of
# its looks, and whether they rise high.
NATURE: dict[str, tuple[str, tuple[int, ...], bool]] = {
    "tree": ("leafy", (4, 5, 6, 7), True),
    "great_tree": ("leafy", (8, 9, 10, 11), True),
    "young_tree": ("leafy", (0, 1, 2, 3), False),
    **{
        name: (name, (), True)
        for name in (
            *("apple_tree", "pear_tree", "plum_tree", "cherry_tree"),
            *("willow", "birch", "poplar", "copper_beech", "chestnut", "lime"),
        )
    },
    **{name: (name, (), False) for name in ("hawthorn", "hazel", "blackthorn", "lilac")},
}
FRUIT = "apple_tree pear_tree plum_tree cherry_tree"
SHADE = "tree birch chestnut"
BUSH = "hawthorn hazel lilac"
BENCH = "on_a_bench bench bench_of_1930 bench_of_1970 bench_of_today"
TABLE = "cafe_table empty_table table_of_1930 table_of_1970 table_of_today"
VILLAGE = "villagers"
TOWN = "townsfolk"
CROWD = "marketgoers"
WORK = "digging hoeing watering"

CAR = "car_of_1910 car_of_1940 car_of_1960 car_of_1980 car_of_2010"
DRIVE = "gravel_drive paved_drive"

_BEDS = (
    put("bed", 25.5, -6.6),
    put("bed", 25.5, 6.6),
    put("bed", 21.6, -5.9),
    put("bed", 21.6, 5.9),
)


def _garden(garden: float, vegetables: float = 0.0) -> dict[str, float]:
    return {"garden": garden, "vegetables": vegetables}


def _limes(out: float, across: tuple[float, ...], tree: str = "lime") -> tuple[Put, ...]:
    """Trees in a row in the paving, clipped limes unless told otherwise, each in its grate."""
    return tuple(put(what, out, v) for v in across for what in ("grate", tree))


def _orchard(tree: str) -> Layout:
    """Fruit trees of one kind in rows, someone picking among them now and then."""
    return Layout(
        (
            *rows(tree, (26.0, 20.4, 14.8), 5.8, room=2.6, strays=0.5, often=0.94),
            put("fruit_basket", 23.2, 2.4, often=0.6, strays=0.8),
            put("picking", 22.8, -2.6, None, often=0.4, strays=0.6),
        ),
        _garden(0.7, 0.4),
    )


# The gardens of villages and towns: first the plain ones.
GARDENS: dict[str, Layout] = {
    # Grass left to grow long, wild flowers in it.
    "rough_grass": Layout(
        (
            put("wild_flowers", 24.4, -6.4, None, strays=2.0),
            put("wild_flowers", 20.6, 4.6, None, strays=2.0),
            put("wild_flowers", 26.4, 9.2, None, often=0.7, strays=1.5),
            put("wild_flowers", 16.4, -1.4, None, often=0.6, strays=1.8),
            put(BUSH, 26.4, -12.2, often=0.7, strays=0.8),
            put("young_tree", 19.4, -2.8, often=0.4, strays=1.5),
        ),
        _garden(1.8, 0.5),
    ),
    "two_trees": Layout(
        (
            put(f"{SHADE} {FRUIT}", 24.6, -6.2, strays=0.9),
            put(f"{SHADE} {FRUIT}", 23.6, 5.6, strays=0.9),
            put("village_bench", 22.4, -0.2, 3, often=0.8, strays=0.4),
            put(f"{VILLAGE} children", 18.4, 2.0, None, often=0.5, strays=1.0),
        ),
        _garden(2.0, 0.5),
    ),
    "lone_tree": Layout(
        (
            put("great_tree chestnut copper_beech", 22.4, 0.0, strays=2.4),
            put("stump", 17.2, -4.6, None, often=0.5, strays=0.8),
            put(VILLAGE, 18.0, 5.0, None, often=0.4, strays=1.0),
        ),
        _garden(1.7, 0.3),
    ),
    "clipped_hedge": Layout(
        (
            *(put("low_hedge", 27.0, 5.2 * (k - 2), often=0.96) for k in range(5)),
            put("village_bench bench", 25.4, -4.6, 3),
            put("village_bench bench", 25.4, 4.8, 3, often=0.5),
            put("lilac", 21.0, 6.4, strays=0.8),
            put("lilac young_tree", 20.4, -6.2, often=0.6, strays=0.8),
        ),
        _garden(1.4, 0.3),
    ),
    "thicket": Layout(
        (
            put(BUSH, 26.6, -11.0, strays=0.8),
            put(f"{BUSH} blackthorn", 27.0, -6.4, strays=0.8),
            put(f"{BUSH} blackthorn", 23.6, -8.4, strays=0.8),
            put(BUSH, 24.0, -3.8, often=0.7, strays=0.8),
            put(BUSH, 26.6, -1.4, often=0.6, strays=0.8),
            put("stump", 20.6, -5.8, None, often=0.5, strays=0.6),
            put("wild_flowers", 21.8, 5.8, None, often=0.7, strays=1.6),
        ),
        _garden(1.4, 0.3),
    ),
    "saplings": Layout(
        (
            *rows("sapling", (26.6, 22.6, 18.6), 4.2, room=1.6, strays=0.25, often=0.92),
            put("digging watering", 20.6, 0.4, None, often=0.7),
            put("barrow", 24.6, -4.2, None, often=0.4),
        ),
        _garden(0.9, 0.8),
    ),
    "birches": Layout(
        (
            put("birch", 26.0, -8.2, strays=0.8),
            put("birch", 22.8, -4.6, strays=0.8),
            put("birch", 26.4, 0.8, strays=0.8),
            put("birch", 21.8, 5.6, often=0.7, strays=0.9),
            put("hazel", 27.0, 9.8, often=0.5, strays=0.8),
        ),
        _garden(1.1, 0.2),
    ),
    "poplar_row": Layout(
        (
            *(put("poplar", 26.8, 4.4 * (k - 2.5), often=0.95, strays=0.2) for k in range(6)),
            put("wild_flowers", 20.4, 1.0, None, often=0.6, strays=2.0),
        ),
        _garden(0.8, 0.3),
    ),
    # Hazels for their nuts.
    "nut_walk": Layout(
        (
            *rows("hazel", (26.4, 20.6), 4.8, room=1.8, strays=0.5, often=0.92),
            put("village_bench", 23.4, 0.0, 3, often=0.5),
        ),
        _garden(0.7, 0.4),
    ),
    # Flowers along the fence and grass before them.
    "flower_strip": Layout(
        (
            *(put("border", 28.0, 9.9 * (k - 1), 3) for k in range(3)),
            put("village_bench bench", 23.8, -3.4, 3, often=0.6),
            put("round_bed", 20.6, 4.4, often=0.5),
            put("watering planting", 25.6, 2.6, None, often=0.5),
        ),
        _garden(1.3, 0.4),
    ),
    # Stones cleared off the land, under a hawthorn.
    "field_stones": Layout(
        (
            put("stump", 25.4, -4.4, None, strays=0.8),
            put("stump", 22.6, -7.0, None, strays=0.6),
            put("hawthorn", 26.8, -7.6, strays=0.4),
            put("hawthorn blackthorn", 25.8, 6.8, often=0.7, strays=1.0),
            put("wild_flowers", 20.0, 2.8, None, often=0.6, strays=1.6),
        ),
        _garden(0.9, 0.3),
    ),
    "dug_over": Layout(
        (
            *(put("dug_patch", out, v, like=0) for out in (25.6, 20.9) for v in (-4.2, 4.2)),
            put("dug_patch", 16.2, 0.0, like=0),
            put("digging", 23.2, -1.2, None),
            put("digging raking", 18.6, 3.4, None, often=0.5),
            put("barrow", 22.0, 10.4, None, often=0.7),
            put(BUSH, 27.2, 13.4, often=0.6),
        ),
        _garden(0.7, 1.8),
    ),
    # One thing grown from end to end.
    "one_crop": Layout(
        (
            *rows("bed", (27.4, 23.9, 20.4, 16.9), 10.2, room=5.3, alike="all"),
            put(WORK, 25.6, -1.6, None, often=0.8),
            put(WORK, 18.6, 2.6, None, often=0.5),
        ),
        _garden(0.5, 1.8),
    ),
    # Rows of vegetables, each of another kind.
    "long_rows": Layout(
        (
            *rows("bed", (27.4, 23.8, 20.2, 16.6), 10.2, room=5.3, alike="row"),
            put("scarecrow", 25.6, 5.2, None),
            put(WORK, 25.6, -4.4, None),
            put("planting", 18.4, 3.0, None, often=0.6),
            put("barrow", 13.4, -1.0, None, often=0.6),
        ),
        _garden(0.5, 1.8),
    ),
    "currant_rows": Layout(
        (
            *rows("currants", (27.0, 24.0, 21.0, 18.0), 6.4, room=3.0, alike="row", often=0.95),
            put("fruit_basket", 22.4, 1.8, often=0.8),
            put("picking hoeing", 22.6, -1.4, None, often=0.7),
        ),
        _garden(0.6, 1.3),
    ),
    "apple_orchard": _orchard("apple_tree"),
    "pear_orchard": _orchard("pear_tree"),
    "plum_orchard": _orchard("plum_tree"),
    "cherry_orchard": _orchard("cherry_tree"),
    # Hay raked into rows, and heaped.
    "hay_drying": Layout(
        (
            put("hay_rows", 23.8, -5.8),
            put("hay_rows", 23.8, 5.8),
            put("raking", 21.0, -0.6, None),
            put("raking", 26.8, 0.4, None, often=0.6),
            put("hay_cock", 17.4, 0.2, often=0.7),
        ),
        _garden(0.9, 0.2),
        ages=(0, 4),
    ),
    "haycocks": Layout(
        (
            *rows("hay_cock", (26.4, 22.0, 17.6), 5.0, room=1.8, strays=0.5, often=0.9),
            put("raking", 24.2, 2.2, None, often=0.7, strays=0.4),
        ),
        _garden(0.9, 0.3),
        ages=(0, 4),
    ),
    # A yard with nothing in it but a cart and hens.
    "bare_yard": Layout(
        (
            put("trodden", 24.6, -3.8),
            put("trodden", 21.6, 4.0),
            put("empty_cart", 24.8, -4.2, None),
            put("hens", 20.6, 3.0, None),
            put("water_butt", 26.4, 9.0, often=0.7),
            put("woodpile", 27.0, 4.0, 3, often=0.5),
            put(VILLAGE, 22.4, 6.6, None, often=0.6, strays=0.8),
        ),
        _garden(1.2, 0.7),
        ages=(0, 3),
    ),
    # Planks, poles and bricks put by.
    "timber_yard": Layout(
        (
            put("trodden", 24.0, -4.6),
            put("trodden", 22.0, 2.6),
            put("timber", 25.4, -8.0),
            put("timber", 25.4, -3.8),
            put("timber", 25.4, 0.4, often=0.8),
            put(VILLAGE, 21.0, -1.4, None, often=0.6, strays=0.5),
            put("shed", 24.6, 6.8, 3, often=0.6),
        ),
        _garden(0.8, 0.4),
    ),
    "wood_store": Layout(
        (
            put("trodden", 21.8, -1.0),
            *(put("woodpile", 27.0, 6.3 * (k - 1.5), 3, often=0.9) for k in range(4)),
            put("chopping_block", 22.4, -2.6),
            put("chopping", 22.2, 0.2, 5),
            put("stump", 20.2, 5.0, None, often=0.7),
            put(BUSH, 22.6, 9.4, often=0.6, strays=0.5),
        ),
        _garden(0.9, 0.5),
        ages=(0, 4),
    ),
    # Beasts at grass.
    "paddock": Layout(
        (
            put("horse_at_grass", 23.6, -4.2, None, strays=1.8),
            put("horse_at_grass", 20.0, 4.4, None, often=0.5, strays=1.4),
            put("water_butt", 27.4, 3.0),
            put("haystack hay_cock", 25.4, 9.0, often=0.5),
            put(BUSH, 26.6, -12.4, often=0.6, strays=0.6),
        ),
        _garden(0.9, 0.2),
        ages=(0, 5),
    ),
    "cow_in_grass": Layout(
        (
            put("cow_at_grass", 22.8, -3.4, None, strays=1.8),
            put("cow_at_grass", 19.2, 4.4, None, often=0.5, strays=1.4),
            put(f"{FRUIT} tree", 26.0, 6.8, strays=0.8),
            put("hazel hawthorn", 26.8, -11.4, often=0.6, strays=0.6),
        ),
        _garden(0.9, 0.2),
        ages=(0, 5),
    ),
    "sheep_corner": Layout(
        (
            put("sheep_at_grass", 23.8, -3.8, None, strays=1.4),
            put("sheep_at_grass", 20.0, 4.6, None, strays=1.4),
            put("sheep_at_grass", 25.8, 7.8, None, often=0.5, strays=1.0),
            put("hawthorn tree", 26.8, 1.6, strays=0.8),
        ),
        _garden(0.8, 0.2),
    ),
    # Hens behind netting.
    "hen_run": Layout(
        (
            put("chicken_run", 24.8, -5.8),
            put("hen_house", 25.6, 1.6, 3),
            put("compost", 26.0, 7.0, 3, often=0.6),
            put(FRUIT, 20.4, 5.6, strays=0.6),
            put(VILLAGE, 21.6, -2.2, None, often=0.7),
        ),
        _garden(0.8, 0.8),
    ),
    "washing_line": Layout(
        (
            put("washing", 25.2, -5.2, 0),
            put("washing", 25.2, 4.6, 0, often=0.6),
            put("washing", 21.4, -1.4, 0, often=0.4),
            put("hanging_out", 23.2, -0.2, 3, often=0.7),
            put(f"{FRUIT} lilac", 25.6, 11.6, often=0.7, strays=0.6),
        ),
        _garden(1.1, 0.3),
        ages=(0, 5),
    ),
    "compost_corner": Layout(
        (
            put("compost", 26.2, -9.0, 3),
            put("compost", 26.2, -5.2, 3, often=0.7),
            put("water_butt", 26.6, -1.8),
            put("barrow", 22.6, -7.0, None),
            put("bed", 26.0, 6.4),
            put("bed", 22.6, 5.8),
            put("cold_frame", 19.6, -2.0, 3, often=0.7),
            put("digging", 24.2, 1.8, None, often=0.6),
        ),
        _garden(0.6, 1.2),
    ),
    "tool_shed": Layout(
        (
            put("shed", 25.4, -5.6, 3),
            put("water_butt", 26.0, -1.8),
            put("barrow", 21.8, -7.4, None, often=0.6),
            put(FRUIT, 23.8, 5.6, strays=1.0),
            put("wild_flowers", 19.4, -0.4, None, often=0.6, strays=1.4),
        ),
        _garden(1.3, 0.9),
    ),
    # Then the ones with more in them: beds either side of a path in from the gate.
    "kitchen_garden": Layout(
        (
            put("path", 24.2, 0.0),
            *_BEDS,
            put(WORK, 23.6, 3.4, None),
            put(f"{WORK} planting", 19.0, -4.4, None),
            put("cold_frame", 17.0, 4.8, 3),
            put("water_butt", 17.2, -7.4),
            put("barrow", 15.6, -1.6, None),
            put("scarecrow", 23.5, -10.6, 3, often=0.6),
            put(BUSH, 27.0, 14.2, often=0.8),
        ),
        _garden(0.4, 1.3),
        gate=True,
    ),
    # Beds by the tool shed.
    "bean_rows": Layout(
        (
            *_BEDS,
            put("bed", 17.6, 3.6),
            put("shed privy", 16.4, -5.6, 1),
            put("planting watering", 19.6, 0.6, None),
            put("digging", 14.6, 1.4, None, often=0.7),
            put("fruit_basket", 17.6, -2.2, often=0.7),
            put("water_butt", 19.2, -10.4, often=0.6),
            put(BUSH, 27.2, -14.0, often=0.8),
        ),
        _garden(0.4, 1.3),
    ),
    # Beds between currant bushes and fruit trees.
    "mixed_beds": Layout(
        (
            put("border", 28.0, -6.0, 3),
            put("bed", 24.4, -5.8),
            put("bed", 20.6, -5.2),
            put(FRUIT, 25.0, 4.2, strays=0.5),
            put(FRUIT, 24.6, 12.2, strays=0.5),
            put(FRUIT, 18.4, 5.4, strays=0.5),
            put("hoeing planting", 22.6, -0.6, None),
            put("fruit_basket", 21.4, 5.4, strays=0.6),
            put("barrow", 16.0, -1.6, None, often=0.7),
            put(BUSH, 17.0, -6.6, strays=0.4),
        ),
        _garden(0.8, 1.2),
    ),
    # Fruit trees with someone up among them.
    "orchard": Layout(
        (
            put(FRUIT, 25.2, -10.6, strays=0.7),
            put(FRUIT, 25.2, -2.2, strays=0.7),
            put(FRUIT, 24.8, 7.0, strays=0.7),
            put(FRUIT, 18.0, -6.0, strays=0.7),
            put("apple_tree cherry_tree", 17.6, 3.4),
            put("ladder", 17.6, 3.4, down=2.8),
            put("picking", 17.6, 6.0, None, down=2.4),
            put("fruit_basket", 21.4, -3.4, strays=1.0),
            put("fruit_basket", 21.6, 2.4, often=0.6, strays=1.0),
            put("feeding_hens", 13.6, -0.8, None, often=0.5),
            put("skeps hives", 26.8, 12.6, 3, often=0.5),
        ),
        _garden(0.8, 0.3),
    ),
    # Beehives among flowers.
    "bee_garden": Layout(
        (
            put("border", 28.0, -8.6, 3),
            put("border", 28.0, 3.6, 3),
            put("skeps hives", 24.4, -6.0, 3),
            put("skeps hives", 24.4, 2.2, 3),
            put(FRUIT, 20.0, 8.2),
            put("border", 18.0, -3.6, 3),
            put("village_bench bench", 16.0, 3.2, 3),
            put("lilac", 26.4, 11.8, strays=0.8),
            put("watering planting", 20.6, -0.4, None),
        ),
        _garden(0.6, 0.2),
    ),
    # The well, the woodpile and the washing.
    "yard": Layout(
        (
            put("trodden", 20.8, 0.0),
            put("woodpile", 27.2, -8.6, 3),
            put("chopping_block", 23.4, -7.6),
            put("chopping", 23.2, -4.8, 5),
            put("well pump", 20.6, 1.4, 2),
            put(VILLAGE, 20.4, 4.4, None),
            put("washing", 24.8, 9.0, 1),
            put("hanging_out", 22.0, 10.4, 0),
            put("shed privy", 15.4, -3.0, 1),
            put(BUSH, 27.6, 2.0, strays=0.8),
        ),
        _garden(0.9, 0.4),
    ),
    # A green for the washing under the trees.
    "washing_green": Layout(
        (
            put("washing", 25.6, -5.0, 0),
            put("washing", 21.4, -4.4, 0),
            put("hanging_out", 23.4, 1.6, 4),
            put(SHADE, 24.4, 8.8, strays=0.6),
            put("village_bench bench", 19.6, 6.2, 3),
            put("children", 17.8, 1.0, None),
            put("border", 28.0, 10.8, 3, often=0.7),
            put("lilac", 16.4, -5.2, strays=0.5),
        ),
        _garden(0.6, 0.2),
    ),
    # Hens, their house and a haystack.
    "poultry_yard": Layout(
        (
            put("trodden", 21.4, 2.2),
            put("hen_house", 26.0, 8.6, 3),
            put("feeding_hens", 21.6, 2.6, 0),
            put("haystack", 24.8, -8.0),
            put("raking", 20.4, -5.8, None),
            put("kennel", 17.4, 6.0, 2),
            put(FRUIT, 15.6, -1.8),
            put("barrow", 26.6, -1.6, None, often=0.7),
            put(BUSH, 26.8, 14.4, often=0.8),
        ),
        _garden(0.7, 0.3),
        ages=(0, 4),
    ),
    # Flowers round a path from the gate.
    "flower_garden": Layout(
        (
            put("path", 24.4, 0.0),
            put("arch", 28.4, 0.0),
            put("border", 28.0, -8.6, 3),
            put("border", 28.0, 8.6, 3),
            put("round_bed", 19.0, 0.0),
            put("round_bed", 22.6, -8.0),
            put("round_bed", 22.6, 8.0),
            put("village_bench bench", 15.4, -4.2, 3),
            put("sundial", 15.0, 3.4),
            put("watering planting", 21.2, 3.8, None),
            put(VILLAGE, 25.0, 1.6, None),
            put("lilac", 18.4, 7.6, strays=0.5),
        ),
        _garden(0.6, 0.2),
        gate=True,
    ),
    # A swing under the trees.
    "play_green": Layout(
        (
            put("great_tree chestnut", 23.4, -6.6),
            put("swing", 21.6, 3.8, 1),
            put("children", 18.0, -0.6, None),
            put("children", 25.2, 8.6, None),
            put("children", 16.0, 5.0, None, often=0.6),
            put("village_bench bench", 17.6, -5.8, 3, down=1.5),
            put("border", 28.0, 8.4, 3),
            put(BUSH, 27.0, -13.6, strays=0.6),
        ),
        _garden(0.6, 0.2),
    ),
    # The pigs' corner.
    "pigsty": Layout(
        (
            put("sty", 24.0, -5.8, 3),
            put("shed", 24.4, 6.6, 3),
            put("trodden", 20.0, 1.4),
            put("barrow", 20.4, 1.2, None),
            put(VILLAGE, 18.8, -2.6, None),
            put("haystack", 16.6, 6.2, often=0.7),
            put(FRUIT, 15.2, -3.0),
            put(BUSH, 27.2, 0.6, strays=0.6),
            put(BUSH, 27.0, 13.6, strays=0.6, often=0.7),
        ),
        _garden(0.6, 0.3),
        ages=(0, 4),
    ),
    # A goat and an old tree.
    "goat_corner": Layout(
        (
            put("goat", 20.4, -3.0, 1),
            put("great_tree tree", 24.6, 6.4, strays=0.5),
            put("village_bench", 19.6, 6.4, 3, down=1.5),
            put(BUSH, 26.8, -11.6, strays=0.8),
            put(BUSH, 25.6, -5.6, strays=0.8),
            put(FRUIT, 16.4, 1.6, often=0.7),
            put("water_butt", 27.4, -1.6, often=0.5),
        ),
        _garden(0.7, 0.2),
        ages=(0, 4),
    ),
    # A pond with ducks under a willow.
    "pond": Layout(
        (
            put("pond", 18.4, 10.6, 1),
            put("ducks", 17.4, 11.6),
            put("reeds", 23.8, 16.6),
            put("reeds", 12.8, 4.8),
            put("reeds", 21.6, 3.8, often=0.7),
            put("jetty", 12.8, 12.4, 5),
            put("willow", 25.8, 4.6),
            put("children", 25.0, 10.6, None),
            put("birch tree", 24.4, -7.0, strays=0.6),
            put(BUSH, 17.6, -3.4, strays=0.6),
            put(VILLAGE, 19.6, -0.6, None, often=0.6),
            beyond(put(SHADE, 25.4, 5.2, strays=0.5)),
            beyond(put("village_bench bench", 19.0, 5.8, 3, down=1.0)),
            beyond(put(FRUIT, 25.0, 12.4, strays=0.5)),
            beyond(put(BUSH, 27.2, -2.4, strays=0.6)),
        ),
        _garden(0.8, 0.3),
        sixths=2,
        star=True,
    ),
    # What came with the 1900s: a greenhouse, a garage, a terrace behind the house.
    "glasshouse": Layout(
        (
            put("greenhouse", 25.0, -5.8, 3),
            put("water_butt", 26.4, 0.0),
            put("bed", 26.0, 7.4),
            put("bed", 22.6, 6.4),
            put("cold_frame", 20.0, -3.6, 3),
            put("watering digging", 24.2, 3.2, None, often=0.7),
        ),
        _garden(0.7, 1.3),
        ages=(2, TODAY),
    ),
    "garage_by_the_gate": Layout(
        (
            put(DRIVE, 23.8, 0.0),
            put("garage panel_garage", 17.6, 0.0, 0),
            put(CAR, 25.0, 0.0, 0, often=0.7),
            put("border", 28.0, 7.6, 3, often=0.7),
            put(f"{FRUIT} lilac", 23.8, 7.8, often=0.7, strays=0.8),
            put("low_hedge", 27.0, -5.8, often=0.6),
        ),
        _garden(1.3, 0.5),
        gate=True,
        ages=(2, TODAY),
    ),
    "car_on_the_drive": Layout(
        (
            put(DRIVE, 23.8, -5.2),
            put(CAR, 23.4, -5.2, 0, often=0.85),
            put("low_hedge", 26.8, 1.2),
            put("low_hedge", 26.8, 6.4),
            put(f"{SHADE} {FRUIT}", 22.4, 4.4, strays=1.0),
        ),
        _garden(1.1, 0.3),
        ages=(2, TODAY),
    ),
    "terrace": Layout(
        (
            put("terrace", 21.4, -3.0),
            put("garden_set", 21.4, -3.0),
            put("border", 28.0, -5.2, 3),
            put("border", 28.0, 4.8, 3),
            put(f"{FRUIT} birch", 23.6, 6.8, strays=0.8),
            put(VILLAGE, 25.4, -1.4, None, often=0.6, strays=0.6),
        ),
        _garden(1.1, 0.2),
        ages=(3, TODAY),
    ),
    "mown_grass": Layout(
        (
            put("mown_lawn", 22.0, 0.0),
            put("border", 28.0, -5.0, 3),
            put("border", 28.0, 5.0, 3, often=0.7),
            put("motor_mower", 21.6, 1.4, None, often=0.6),
            put("lilac hazel", 24.0, -9.4, strays=0.8),
            put(f"{FRUIT} birch", 23.8, 9.6, often=0.7, strays=0.8),
        ),
        _garden(1.4, 0.3),
        ages=(3, TODAY),
    ),
    "turning_line": Layout(
        (
            put("mown_lawn", 22.4, 0.0),
            put("rotary_dryer", 23.0, -1.8, strays=0.8),
            put("shed", 25.6, 8.0, 3, often=0.7),
            put("low_hedge", 27.0, -8.4),
            put("low_hedge", 27.0, -3.2, often=0.7),
            put("children", 19.8, 3.2, None, often=0.6, strays=0.8),
        ),
        _garden(1.0, 0.2),
        ages=(4, TODAY),
    ),
    "in_the_sun": Layout(
        (
            put("mown_lawn", 22.4, 0.0),
            put("loungers", 24.0, -4.6, 5),
            put("paddling_pool", 21.4, 3.0),
            put("children", 18.8, 0.6, None, strays=0.5),
            put("children", 24.2, 5.2, None, often=0.6, strays=0.5),
            put("lilac hazel", 26.4, 10.0, strays=0.6),
            put("low_hedge", 27.2, 2.6),
        ),
        _garden(0.8, 0.1),
        ages=(4, TODAY),
    ),
    "swings": Layout(
        (
            put("trodden", 22.8, -4.4),
            put("swing", 23.4, -4.6, 1),
            put("sandpit", 22.8, 3.4),
            put("slide", 25.6, 9.0, 3, often=0.6),
            put("children", 19.8, -0.4, None, strays=0.6),
            put("village_bench bench", 26.8, 1.4, 3),
            put(BUSH, 26.8, -12.0, often=0.7, strays=0.6),
        ),
        _garden(0.7, 0.1),
        ages=(3, TODAY),
    ),
    "trampoline": Layout(
        (
            put("mown_lawn", 22.4, 0.0),
            put("trampoline", 23.6, -3.6, strays=0.6),
            put("garden_set", 21.4, 4.4, often=0.6),
            put("children", 19.0, -0.8, None, strays=0.6),
            put("shed", 25.8, 9.2, 3, often=0.6),
        ),
        _garden(0.9, 0.1),
        ages=(6, TODAY),
    ),
    "ball_games": Layout(
        (
            put("goal", 26.4, 0.0, 3),
            put("trodden", 23.6, 0.0),
            put("children", 22.0, -1.8, None, strays=0.6),
            put("children", 20.2, 2.4, None, strays=0.6),
            put("children", 18.0, -0.6, None, often=0.7, strays=0.6),
            put(f"{FRUIT} tree", 24.6, 9.6, often=0.6, strays=0.8),
        ),
        _garden(0.7, 0.1),
        ages=(3, TODAY),
    ),
    "caravan": Layout(
        (
            put(DRIVE, 23.8, -4.4),
            put("caravan", 23.4, -4.4, 0),
            put("bins", 26.6, 1.4, 3, often=0.7),
            put("low_hedge", 27.0, 7.0),
            put(f"{FRUIT} lilac", 21.8, 5.6, strays=0.8),
        ),
        _garden(0.5, 0.1),
        ages=(4, TODAY),
    ),
    "shed_and_bins": Layout(
        (
            put("mown_lawn", 20.8, 0.0, often=0.7),
            put("shed", 25.8, -5.6, 3),
            put("bins", 26.6, 0.0, 3),
            put("compost", 26.2, 5.0, 3, often=0.6),
            put("rotary_dryer", 20.6, 1.6, often=0.5),
            put(f"{BUSH} young_tree", 23.0, 9.4, strays=0.6),
        ),
        _garden(0.8, 0.3),
        ages=(5, TODAY),
    ),
    # What lies in the middle of a garden with room for it, if anything does.
    "open_middle": Layout(
        (
            put("wild_flowers", 5.0, -3.0, None, often=0.5, strays=2.5),
            put("wild_flowers", 0.6, 4.0, None, often=0.4, strays=2.5),
        ),
        _garden(2.4, 1.2),
        middle=True,
    ),
    "middle_tree": Layout(
        (
            put(f"great_tree {SHADE}", 3.0, 0.0, strays=2.0),
            put(VILLAGE, 7.8, 3.8, None, often=0.4, strays=1.0),
        ),
        _garden(1.6, 0.4),
        middle=True,
    ),
    "middle_bushes": Layout(
        (
            put(BUSH, 5.2, -3.4, strays=0.8),
            put(BUSH, 2.0, -5.6, often=0.7, strays=0.8),
            put(f"{BUSH} blackthorn", 1.4, -1.8, strays=0.8),
            put("young_tree", 4.8, 4.2, often=0.6, strays=1.2),
        ),
        _garden(1.1, 0.2),
        middle=True,
    ),
    "middle_orchard": Layout(
        (
            *(
                put(FRUIT, out, v, strays=0.4, often=0.92)
                for out in (8.4, 2.6)
                for v in (-5.6, 0.0, 5.6)
            ),
            put("fruit_basket", 5.4, 2.6, often=0.6),
        ),
        _garden(0.8, 0.4),
        middle=True,
    ),
    "middle_dug": Layout(
        (
            put("dug_patch", 7.2, 0.0, like=0),
            put("dug_patch", 2.4, 0.0, like=0),
            put("digging hoeing", 4.8, 1.8, None),
            put("barrow", 5.0, 5.4, None, often=0.6),
        ),
        _garden(0.3, 1.4),
        middle=True,
    ),
    "middle_well": Layout(
        (
            put("trodden", 3.6, 0.0),
            put("well pump", 3.6, 0.0, 2),
            put(VILLAGE, 6.2, 2.4, None, often=0.8),
            put("hens", 0.4, -4.4, None, often=0.5),
        ),
        _garden(0.9, 0.5),
        middle=True,
        ages=(0, 4),
    ),
    "village_oak": Layout(
        (
            put("trodden", 3.0, 0.0, down=1.0),
            put("great_tree", 3.0, 0.0),
            put("round_bench", 3.0, 0.0, down=0.6),
            put(VILLAGE, 8.6, 3.4, None, strays=0.8),
            put("children", 0.6, -6.6, None, strays=0.8),
            put("hens", 8.2, -5.0, None, often=0.6),
        ),
        _garden(0.7, 0.2),
        middle=True,
    ),
    "pasture": Layout(
        (
            put("cow_at_grass horse_at_grass", 5.4, -4.2, None, strays=1.0),
            put("cow_at_grass", 2.6, 4.4, None, strays=1.0),
            put(FRUIT, 10.0, 3.2),
            put("haystack", -3.6, -2.2, often=0.6),
        ),
        _garden(0.8, 0.2),
        middle=True,
    ),
    "flock": Layout(
        (
            put("sheep_at_grass", 5.2, -4.0, None, strays=1.0),
            put("sheep_at_grass", 3.2, 4.6, None, strays=1.0),
            put("tree birch", 9.6, 1.2),
            put(BUSH, -3.4, -1.0, strays=1.0),
        ),
        _garden(0.7, 0.2),
        middle=True,
    ),
    "hay_meadow": Layout(
        (
            put("haystack", 5.0, -4.4, strays=0.8),
            put("haystack hay_cock", 3.4, 4.8, strays=0.8),
            put("raking", 8.8, 1.0, None, strays=0.8),
            put("raking", -1.4, 0.4, None, strays=0.8),
        ),
        _garden(0.7, 0.2),
        middle=True,
        ages=(0, 4),
    ),
    "middle_beds": Layout(
        (
            put("bed", 8.0, 0.4),
            put("bed", 4.2, -0.4),
            put("bed", 0.4, 0.4),
            put(WORK, 6.2, 6.6, None),
            put("planting", 2.2, -6.8, None),
            put("fruit_basket", 5.8, -6.4),
        ),
        {"vegetables": 1.4},
        middle=True,
    ),
    "cherry_ring": Layout(
        (
            put("cherry_tree plum_tree", 7.2, -4.6),
            put("cherry_tree plum_tree", 6.6, 5.0),
            put("cherry_tree plum_tree", -1.2, 0.2),
            put("ladder", 6.6, 5.0, down=2.8),
            put("picking", 5.4, 0.4, None),
            put("fruit_basket", 3.4, 2.6),
        ),
        _garden(0.5, 0.4),
        middle=True,
        ages=(0, 4),
    ),
    "middle_lawn": Layout(
        (
            put("mown_lawn", 3.4, 0.0),
            put("round_bed", 3.4, 0.0, often=0.5),
            put("garden_set", 7.2, 4.4, often=0.4),
            put("motor_mower", 0.4, -3.4, None, often=0.3),
        ),
        _garden(1.6, 0.3),
        middle=True,
        ages=(3, TODAY),
    ),
    "middle_play": Layout(
        (
            put("trodden", 4.6, -3.6),
            put("climbing_frame", 5.0, -4.0),
            put("sandpit", 4.4, 4.2),
            put("seesaw", -1.6, 0.4, None),
            put("children", 8.6, 0.2, None, strays=0.6),
            put("children", 1.0, 5.4, None, strays=0.6),
            put("bench", 10.0, 3.6, 3),
        ),
        _garden(0.7, 0.1),
        middle=True,
        ages=(3, TODAY),
    ),
}
# The squares of towns.
SQUARES: dict[str, Layout] = {
    # Nothing but paving, people crossing it and pigeons.
    "open_paving": Layout(
        (
            put("pigeons", 20.6, -3.4, often=0.7, strays=2.0),
            put(TOWN, 24.4, -6.0, None, strays=2.0),
            put(TOWN, 22.0, 4.4, None, strays=2.0),
            put(TOWN, 16.6, 0.4, None, often=0.7, strays=1.6),
        ),
        {"square": 0.3},
    ),
    "limes_along": Layout(
        (
            *_limes(26.4, (-12.0, -6.0, 0.0, 6.0, 12.0)),
            put(TOWN, 22.4, -5.0, None, strays=1.6),
            put(TOWN, 20.8, 4.4, None, strays=1.6),
        ),
        {"square": 1.5, "market": 0.8},
    ),
    "lime_grove": Layout(
        (
            *_limes(26.0, (-9.3, -3.1, 3.1, 9.3)),
            *_limes(20.4, (-6.2, 0.0, 6.2)),
            *_limes(14.8, (-3.1, 3.1)),
            put(BENCH, 23.2, 0.0, 3, often=0.7),
            put(TOWN, 22.8, -5.4, None, strays=0.8),
            put(TOWN, 17.8, 2.8, None, often=0.7, strays=0.8),
        ),
        {"square": 1.3},
    ),
    "chestnut_row": Layout(
        (
            *_limes(25.2, (-9.0, 0.0, 9.0), "chestnut"),
            put(BENCH, 23.0, -4.5, 3),
            put(BENCH, 23.0, 4.5, 3, often=0.6),
            put(TOWN, 18.6, 1.0, None, strays=1.6),
        ),
        {"square": 1.1, "market": 0.6},
    ),
    "two_chestnuts": Layout(
        (
            *_limes(23.6, (-6.4, 6.2), "chestnut great_tree"),
            put(BENCH, 24.6, 0.0, 3),
            put("pigeons", 20.4, 0.4, often=0.7, strays=1.0),
            put(TOWN, 18.4, -3.0, None, strays=1.0),
        ),
        {"square": 1.2, "market": 0.8},
    ),
    # A strip of grass along the road, with trees, flowers or a hedge in it and benches before it.
    "two_benches": Layout(
        (
            put("verge", 26.8, 0.0),
            put("birch young_tree", 26.8, -9.0, strays=0.5),
            put("birch young_tree", 26.8, 9.0, strays=0.5),
            put("candelabra", 26.6, 0.0),
            put(BENCH, 24.2, -4.4, 3),
            put(BENCH, 24.2, 4.4, 3),
            put(TOWN, 20.6, -4.6, None, strays=1.4),
            put(TOWN, 19.4, 4.0, None, often=0.7, strays=1.4),
        ),
        {"square": 1.0},
    ),
    "verge_and_limes": Layout(
        (
            put("verge", 26.8, 0.0),
            *(put("lime", 26.8, 5.6 * (k - 1.5)) for k in range(4)),
            put(BENCH, 24.2, 0.0, 3),
            put(BENCH, 24.2, 5.6, 3, often=0.5),
            put(TOWN, 20.8, -4.0, None, strays=1.4),
            put(TOWN, 19.6, 3.4, None, often=0.6, strays=1.4),
        ),
        {"square": 1.2, "market": 0.6},
    ),
    "verge_and_beds": Layout(
        (
            put("verge", 26.8, 0.0),
            *(put("long_bed", 26.8, 7.6 * (k - 1), like=0) for k in range(3)),
            put(BENCH, 24.2, -3.3, 3, often=0.8),
            put(BENCH, 24.2, 3.3, 3, often=0.8),
            put("chestnut lime", 19.4, 0.0, often=0.6),
            put(TOWN, 21.0, 5.6, None, strays=1.4),
        ),
        {"square": 1.0},
    ),
    "verge_and_bushes": Layout(
        (
            put("verge", 26.8, 0.0),
            put(BUSH, 26.8, -8.6, strays=0.5),
            put(BUSH, 26.8, -2.8, strays=0.5),
            put(f"tree {BUSH}", 26.8, 4.0, strays=0.5),
            put(BUSH, 26.8, 9.4, often=0.7, strays=0.5),
            put(TOWN, 21.6, -4.0, None, strays=1.6),
            put(TOWN, 19.6, 3.0, None, often=0.6, strays=1.4),
        ),
        {"square": 1.0},
    ),
    # Lawns let into the paving.
    "two_greens": Layout(
        (
            put("small_green", 22.6, -5.7),
            put("small_green", 22.6, 5.7),
            put(SHADE, 23.0, -5.7, strays=0.8),
            put(SHADE, 23.0, 5.7, strays=0.8),
            put(TOWN, 21.6, 0.0, None, strays=0.5),
            put(BENCH, 17.4, 3.4, 0, often=0.7),
        ),
        {"square": 1.3},
    ),
    "greens_and_flowers": Layout(
        (
            put("small_green", 22.6, -5.7),
            put("small_green", 22.6, 5.7),
            *(put("flower_bed", 22.6, v, like=0) for v in (-5.7, 5.7)),
            put("candelabra", 26.8, 0.0),
            put(BENCH, 17.4, -3.4, 0, often=0.7),
            put(TOWN, 21.0, 0.0, None, strays=0.5),
        ),
        {"square": 1.0},
    ),
    "greens_and_bushes": Layout(
        (
            put("small_green", 22.6, -5.7),
            put("small_green", 22.6, 5.7),
            put(BUSH, 24.2, -6.6, strays=0.5),
            put(BUSH, 21.4, -4.6, often=0.7, strays=0.5),
            put(BUSH, 23.6, 5.0, strays=0.5),
            put("young_tree lilac", 21.6, 7.0, often=0.6, strays=0.4),
            put(TOWN, 20.4, 0.0, None, often=0.8, strays=0.5),
        ),
        {"square": 0.9},
    ),
    "green_and_tree": Layout(
        (
            put("green", 22.0, 0.0),
            put(f"great_tree {SHADE}", 23.0, 0.0, strays=2.4),
            put(TOWN, 14.2, -3.6, None, strays=0.6),
        ),
        {"square": 1.3},
    ),
    "green_and_birches": Layout(
        (
            put("green", 22.0, 0.0),
            put("birch", 24.4, -6.6, strays=0.6),
            put("birch", 22.4, -3.4, strays=0.6),
            put("birch", 24.0, 5.6, often=0.7, strays=0.8),
            put("lilac", 20.4, 4.2, often=0.6, strays=0.8),
        ),
        {"square": 1.0},
    ),
    "green_and_hedge": Layout(
        (
            put("green", 22.0, 0.0),
            *(put("low_hedge", 26.2, 5.2 * (k - 1.5)) for k in range(4)),
            put("flower_bed", 21.4, -4.6),
            put("flower_bed", 21.4, 4.6),
            put("hawthorn lilac", 21.4, 0.0, often=0.8, strays=0.4),
        ),
        {"square": 0.9},
    ),
    "round_beds": Layout(
        (
            put("green", 22.0, 0.0),
            put("flower_bed", 23.6, -5.2, like=0),
            put("flower_bed", 23.6, 0.0, like=0),
            put("flower_bed", 23.6, 5.2, like=0),
            put(BENCH, 14.6, 0.0, 0, often=0.7),
        ),
        {"square": 0.9},
    ),
    "bare_green": Layout(
        (
            put("green", 22.0, 0.0),
            put("children", 21.0, -2.0, None, often=0.7, strays=2.4),
            put("children", 23.4, 4.0, None, often=0.5, strays=2.0),
            put(BENCH, 14.6, 1.6, 3, often=0.6),
        ),
        {"square": 0.5},
    ),
    # Boxes of flowers in a row.
    "planters": Layout(
        (
            *(put("planter", 26.4, 5.8 * (k - 2), like=0) for k in range(5)),
            put(BENCH, 25.6, -2.9, 3, often=0.7),
            put(BENCH, 25.6, 8.7, 3, often=0.7),
            *_limes(21.0, (-4.8, 4.8)),
            put(TOWN, 22.4, 0.4, None, strays=1.4),
            put(TOWN, 17.6, 2.2, None, strays=1.4),
        ),
        {"square": 1.1},
    ),
    "tree_and_seat": Layout(
        (
            put("grate", 22.4, 0.0),
            put("chestnut great_tree", 22.4, 0.0),
            put("round_bench", 22.4, 0.0, down=0.6),
            put(TOWN, 19.2, 4.8, None, strays=1.0),
            put("pigeons", 24.6, -6.2, often=0.6, strays=1.0),
        ),
        {"square": 0.9, "market": 0.7},
    ),
    "lamp_and_tubs": Layout(
        (
            put("small_green", 22.4, 0.0),
            put("candelabra", 22.4, 0.0),
            *(put("tub", 22.4 + a, b) for a in (-4.8, 4.8) for b in (-4.4, 4.4)),
            put(BENCH, 22.4, -6.4, 4, often=0.8),
            put(BENCH, 22.4, 6.4, 1, often=0.8),
            put(TOWN, 24.6, -9.4, None, strays=0.8),
            put(TOWN, 15.8, 1.0, None, often=0.7, strays=1.0),
        ),
        {"square": 0.8},
    ),
    "hedged_benches": Layout(
        (
            put("verge", 26.8, 0.0),
            *(put("low_hedge", 26.8, 5.3 * (k - 1.5)) for k in range(4)),
            *(put(BENCH, 24.2, 5.2 * (k - 1), 3, often=0.85) for k in range(3)),
            put(TOWN, 20.6, -4.6, None, strays=1.4),
            put(TOWN, 19.0, 3.6, None, often=0.7, strays=1.4),
        ),
        {"square": 1.0},
    ),
    "sitting_out": Layout(
        (
            put("verge", 26.8, 0.0),
            put("lime", 26.8, -5.8),
            put("lime", 26.8, 5.8),
            *(put(BENCH, 24.2, v, 3, often=0.9) for v in (-4.3, 0.0, 4.3)),
            *(put(BENCH, 20.4, v, 0, often=0.8) for v in (-4.3, 0.0, 4.3)),
            put("pigeons", 22.3, 0.4),
        ),
        {"square": 0.7},
    ),
    "town_pump": Layout(
        (
            put("grate", 25.2, -4.8),
            put("chestnut great_tree", 25.2, -4.8),
            put("pump", 23.2, 1.6, 3),
            put("trough", 23.2, 6.0, often=0.6),
            put("pigeons", 19.6, 3.0, often=0.6),
            put(CROWD, 21.4, 0.6, None, strays=0.4),
            put(TOWN, 19.6, -5.4, None, often=0.7, strays=1.2),
        ),
        {"square": 0.7},
        ages=(1, 3),
    ),
    # Barrows and handcarts waiting for work.
    "barrows": Layout(
        (
            *_limes(26.4, (-9.0, -3.0, 3.0, 9.0)),
            put("barrow handcart", 23.4, -6.0, 1),
            put("barrow handcart", 23.4, -1.8, 1),
            put("barrow handcart", 23.4, 3.0, 4),
            put("workman", 21.4, -3.4, None, strays=0.6),
            put("workman", 21.8, 5.4, None, often=0.7, strays=0.6),
        ),
        {"square": 0.4},
        ages=(0, 2),
    ),
    "bill_column": Layout(
        (
            put("bill_column", 23.4, 0.0, 3),
            *_limes(26.2, (-8.4, 8.4), "chestnut lime"),
            put(TOWN, 21.0, 1.2, None, strays=0.4),
            put(BENCH, 23.6, -5.0, 3, often=0.7),
            put(TOWN, 18.6, -3.6, None, often=0.7, strays=1.2),
        ),
        {"square": 0.7},
    ),
    "one_parterre": Layout(
        (
            put("parterre", 23.2, 0.0, 0),
            put("tub", 23.2, -6.2),
            put("tub", 23.2, 6.2),
            put(BENCH, 19.2, 0.0, 0),
            *_limes(26.2, (-11.4, 11.4)),
            put(TOWN, 18.2, 4.4, None, strays=1.0),
        ),
        {"square": 1.3},
    ),
    "few_tables": Layout(
        (
            *_limes(26.4, (-10.8, 10.8)),
            put(TABLE, 24.8, -4.6, None),
            put(TABLE, 24.6, 1.4, None),
            put(TABLE, 19.8, -2.2, None),
            put("waiter", 22.6, 4.2, None, strays=0.4),
            put("tub", 27.8, -1.6),
            put("tub", 27.8, 4.6),
            put(TOWN, 17.4, 2.6, None, strays=0.8),
        ),
        {"square": 1.2},
    ),
    # A promenade under clipped limes.
    "lime_walk": Layout(
        (
            *_limes(26.2, (-10.8, -5.4, 0.0, 5.4, 10.8)),
            *_limes(18.2, (-5.4, 0.0, 5.4)),
            put(BENCH, 23.0, -8.1, 3),
            put(BENCH, 23.0, -2.7, 3),
            put(BENCH, 23.0, 2.7, 3),
            put(BENCH, 23.0, 8.1, 3),
            put(TOWN, 21.4, -5.4, None, strays=0.8),
            put(TOWN, 21.2, 0.4, None, strays=0.8),
            put(TOWN, 21.4, 6.0, None, strays=0.8),
            put(TOWN, 15.0, 2.0, None, strays=0.8),
        ),
        {"square": 1.2},
    ),
    # Tables before a cafe.
    "cafe": Layout(
        (
            *_limes(26.4, (-11.0, 11.0)),
            put("tub", 27.4, -6.6),
            put("tub", 27.4, -2.2),
            put("tub", 27.4, 2.2),
            put("tub", 27.4, 6.6),
            put(TABLE, 23.8, -7.4, None),
            put(TABLE, 23.6, -1.4, None),
            put(TABLE, 23.8, 4.6, None),
            put(TABLE, 18.8, -3.8, None),
            put(TABLE, 18.6, 2.4, None),
            put("waiter", 21.2, 1.6, None, strays=0.5),
            put("waiter", 16.2, -1.0, None, often=0.6),
            put(TOWN, 20.6, 8.4, None, strays=0.6),
            put(TOWN, 14.6, 3.0, None, strays=0.6),
        ),
        {"square": 1.5},
    ),
    # Flower sellers round a bed of flowers.
    "flower_market": Layout(
        (
            *_limes(26.4, (-10.6, 10.6)),
            put("flower_seller", 25.6, -5.0, 3),
            put("flower_seller", 25.6, 4.4, 3),
            put("parterre", 18.8, 0.0, 0),
            put(BENCH, 21.0, -7.6, 4),
            put(BENCH, 21.0, 7.6, 2),
            put("strolling_pair", 22.6, 0.6, None, strays=0.4),
            put(TOWN, 22.4, -3.0, None, strays=0.5),
            put(TOWN, 15.0, -4.4, None, strays=0.5),
            put(TOWN, 14.6, 3.8, None, strays=0.5, often=0.7),
        ),
        {"square": 1.0},
    ),
    # A puppet booth, an organ grinder and balloons.
    "showmen": Layout(
        (
            *_limes(26.4, (-11.0, 11.4)),
            put("puppet_booth", 24.6, -4.4, 3),
            put("organ_grinder", 24.6, 5.4, 3),
            put("balloon_seller", 19.6, 6.2, None),
            put("mother_and_child lady couple", 19.0, -6.2, None, strays=0.4),
            put(TOWN, 21.0, 3.0, None, strays=0.4),
            put(TOWN, 17.2, 2.2, None, strays=0.6),
            put("children", 16.2, -2.4, None, strays=0.6),
            put("pigeons", 13.6, 0.4),
        ),
        {"square": 0.8},
        ages=(0, 2),
    ),
    # The newspaper kiosk and the column of bills.
    "newsstand": Layout(
        (
            put("kiosk", 24.4, -5.6, 3),
            put("bill_column", 25.0, 4.6, 3),
            *_limes(26.4, (-11.6, 11.4)),
            put(BENCH, 20.0, 6.6, 2),
            put("tub", 27.4, -0.6),
            put(TOWN, 22.2, 4.0, None, strays=0.4),
            put(TOWN, 19.4, -5.4, None, strays=0.6),
            put(TOWN, 18.2, 0.8, None, strays=0.8),
            put("pigeons", 15.6, -2.4),
        ),
        {"square": 1.3},
    ),
    # Cabs waiting by the trough.
    "cab_rank": Layout(
        (
            put("hansom landau gig", 24.8, -6.4, 1),
            put("hansom landau gig", 24.8, 6.0, 1),
            put("trough", 20.2, 0.0, 0),
            put("candelabra", 20.2, -5.4),
            put("gentleman workman", 21.6, -2.6, None, strays=0.3),
            put("gentleman workman", 22.0, 2.6, None, strays=0.3),
            put("bill_column", 17.0, 5.6, 3, often=0.6),
            put(TOWN, 15.4, -1.8, None, strays=0.8),
        ),
        {"square": 1.1},
        ages=(0, 1),
    ),
    # Beds of flowers between benches.
    "parterres": Layout(
        (
            put("parterre", 24.6, -5.6, 0),
            put("parterre", 24.6, 5.6, 0),
            put("parterre", 17.4, 0.0, 0),
            put(BENCH, 21.0, -5.2, 0),
            put(BENCH, 21.0, 5.2, 0),
            put("tub", 27.2, 0.0),
            put("tub", 26.6, -12.4),
            put("tub", 26.6, 12.4),
            put(TOWN, 21.2, 0.2, None, strays=0.4),
            put(TOWN, 22.0, -10.0, None, strays=0.5),
            put(TOWN, 13.8, -2.6, None, strays=0.6),
        ),
        {"square": 1.3},
    ),
    # What the 1900s brought: a clock, telephones, buses and motor cars.
    "clock_corner": Layout(
        (
            put("street_clock", 23.6, 0.0),
            put(BENCH, 23.6, -3.4, 3),
            put(BENCH, 23.6, 3.4, 3),
            *_limes(26.2, (-9.8, 9.8)),
            put(TOWN, 20.8, -1.6, None, strays=0.8),
            put(TOWN, 19.2, 4.0, None, strays=1.0),
        ),
        {"square": 0.8},
        ages=(2, TODAY),
    ),
    "taxi_rank": Layout(
        (
            *(put("taxis", 26.6, 6.0 * (k - 1), 1, often=0.85) for k in range(3)),
            *_limes(22.4, (-6.2, 0.0, 6.2)),
            put(TOWN, 24.4, -3.0, None, strays=0.4),
            put(TOWN, 19.6, 3.4, None, often=0.7, strays=0.8),
        ),
        {"square": 0.7},
        ages=(2, TODAY),
    ),
    "car_park": Layout(
        (
            put("bays", 21.4, -5.8),
            put("bays", 21.4, 5.8),
            *(put("motor_cars", 16.4 + 2.5 * k, -5.8, 1, often=0.8) for k in range(5)),
            *(put("motor_cars", 16.4 + 2.5 * k, 5.8, 4, often=0.8) for k in range(5)),
            put(TOWN, 20.2, 0.4, None, often=0.7, strays=1.2),
        ),
        {"square": 1.4},
        ages=(3, TODAY),
    ),
    "cars_along": Layout(
        (
            *(put("motor_cars", 27.0, 5.6 * (k - 2), 1, often=0.85) for k in range(5)),
            *_limes(23.2, (-8.4, -2.8, 2.8, 8.4)),
            put(TOWN, 19.4, -3.0, None, strays=1.2),
            put(TOWN, 18.4, 3.4, None, often=0.6, strays=1.2),
        ),
        {"square": 1.1},
        ages=(3, TODAY),
    ),
    "bus_stop": Layout(
        (
            put("bus_shelter steel_shelter", 26.0, -4.0, 0),
            put("bus_shelter steel_shelter", 26.0, 4.0, 0, often=0.4),
            put(TOWN, 26.6, -8.6, None, strays=0.4),
            put(TOWN, 24.2, -3.4, None, strays=0.6),
            put(TOWN, 23.6, 1.0, None, strays=0.8),
            *_limes(20.8, (-6.6, 0.0, 6.6)),
        ),
        {"square": 1.0},
        ages=(3, TODAY),
    ),
    "bus_station": Layout(
        (
            put("buses", 27.2, -4.0, 1),
            put("buses", 20.8, 1.8, 1, often=0.8),
            put("bus_shelter steel_shelter", 24.0, 5.4, 0),
            put("bus_shelter steel_shelter", 17.4, 0.0, 0, often=0.7),
            put(TOWN, 23.6, -2.4, None, strays=0.6),
            put(TOWN, 24.4, 10.0, None, strays=0.6),
            put(TOWN, 17.4, -4.6, None, strays=0.6),
        ),
        {"square": 0.4},
        ages=(3, TODAY),
        star=True,
    ),
    "phone_boxes": Layout(
        (
            put("phone_box", 25.6, -7.0),
            put("phone_box", 25.6, -5.0),
            put("phone_box", 25.6, -3.0, often=0.5),
            put("grate", 23.8, 4.4),
            put("chestnut tree", 23.8, 4.4),
            put(BENCH, 24.6, 0.4, 3, often=0.7),
            put(TOWN, 22.8, -5.6, None, strays=0.5),
            put(TOWN, 18.8, 0.4, None, strays=1.2),
        ),
        {"square": 0.8},
        ages=(3, 5),
    ),
    "bike_racks": Layout(
        (
            put("bike_rack", 25.2, -5.0),
            put("bike_rack", 25.2, 1.4, often=0.7),
            *_limes(24.0, (-10.2, 7.4)),
            put(TOWN, 22.0, -3.0, None, strays=0.8),
            put(TOWN, 19.2, 3.0, None, often=0.7, strays=1.2),
        ),
        {"square": 0.8},
        ages=(3, TODAY),
    ),
    "concrete_garden": Layout(
        (
            put("concrete_box", 25.4, -8.0),
            put("concrete_box", 25.4, 0.0),
            put("concrete_box", 25.4, 8.0),
            put(SHADE, 20.0, -4.0, strays=0.3),
            put(BENCH, 25.0, -4.0, 3),
            put(BENCH, 25.0, 4.0, 3, often=0.7),
            put(TOWN, 21.6, 1.0, None, strays=0.8),
            put(TOWN, 18.4, 4.0, None, strays=0.8),
        ),
        {"square": 1.0},
        ages=(4, TODAY),
    ),
    "playing_water": Layout(
        (
            put("wet_stones", 21.0, 0.0),
            put("jets", 21.0, 0.0, down=0.2),
            put("children", 22.4, 3.0, None, strays=0.5),
            put("children", 19.6, -2.6, None, strays=0.5),
            put("bench", 26.8, -4.4, 3),
            put("bench", 26.8, 4.4, 3),
            put(TOWN, 24.6, 7.6, None, strays=0.8),
        ),
        {"square": 0.4},
        ages=(6, TODAY),
        star=True,
    ),
    # A fountain for a square with less room.
    "fountain_court": Layout(
        (
            put("fountain", 18.2, 10.5),
            *_limes(26.6, (-12.0, -6.6, 5.8)),
            *(beyond(one) for one in _limes(26.6, (-5.8, 6.6, 12.0))),
            put(BENCH, 24.4, 10.0, 3),
            beyond(put(BENCH, 24.4, -10.0, 3)),
            put(BENCH, 14.6, 4.0, 1),
            put("candelabra", 23.6, 3.2),
            beyond(put("candelabra", 23.6, -3.2)),
            put(TOWN, 20.8, -4.0, None, strays=0.8),
            put(TOWN, 15.2, -1.0, None, strays=0.8),
            put("pigeons", 12.0, 5.4),
            beyond(put(TOWN, 20.8, 4.0, None, strays=0.8)),
        ),
        {"square": 0.9},
        sixths=2,
        star=True,
    ),
    # What a square is built round, if anything.
    "open_place": Layout(
        (
            put(TOWN, 7.0, -4.0, None, strays=2.0),
            put(TOWN, 1.0, 3.6, None, often=0.7, strays=2.0),
            put("pigeons", 4.0, 1.0, often=0.7, strays=2.0),
        ),
        {"square": 0.4},
        middle=True,
    ),
    "middle_green": Layout(
        (
            put("round_green", 3.4, 0.0),
            put(f"great_tree {SHADE}", 3.4, 0.0),
            put(TOWN, 10.6, -2.4, None, strays=0.6),
            put(BENCH, 10.2, 2.4, 3, often=0.7),
        ),
        {"square": 1.4},
        middle=True,
    ),
    "middle_grove": Layout(
        (
            put("round_green", 3.4, 0.0),
            *(
                put("birch", 3.4 + 2.7 * math.cos(a), 2.7 * math.sin(a), strays=0.5)
                for a in (math.tau * k / 3 for k in range(3))
            ),
            put(BENCH, 10.2, -2.0, 3, often=0.7),
            put(TOWN, 10.4, 2.6, None, strays=0.8),
        ),
        {"square": 1.0},
        middle=True,
    ),
    "middle_chestnut": Layout(
        (
            put("grate", 3.2, 0.0),
            put("chestnut great_tree", 3.2, 0.0),
            put("round_bench", 3.2, 0.0, down=0.6),
            put(TOWN, 9.0, 2.6, None, strays=1.2),
            put(TOWN, -2.6, -4.0, None, often=0.6, strays=1.0),
        ),
        {"square": 0.9, "market": 0.6},
        middle=True,
    ),
    "beds_round": Layout(
        (
            put("round_green", 3.4, 0.0),
            *(
                put("flower_bed", 3.4 + 3.0 * math.cos(a), 3.0 * math.sin(a), like=0)
                for a in (math.tau * k / 3 for k in range(3))
            ),
            put(BENCH, 10.4, -1.6, 3),
            put(TOWN, 10.4, 3.4, None, strays=0.6),
        ),
        {"square": 0.9},
        middle=True,
    ),
    "middle_lamp": Layout(
        (
            put("round_green", 3.4, 0.0),
            put("flower_bed", 3.4, 0.0),
            put("candelabra", 3.4, 0.0),
            *(
                put(BENCH, 3.4 + 6.8 * math.cos(a), 6.8 * math.sin(a), k * 2 + 3)
                for k, a in enumerate(math.tau * k / 3 for k in range(3))
            ),
            put(TOWN, 9.6, 4.4, None, strays=0.8),
            put(TOWN, -2.8, -4.8, None, often=0.7, strays=0.8),
        ),
        {"square": 1.0},
        middle=True,
    ),
    "middle_statue": Layout(
        (
            put("round_green", 3.4, 0.0),
            put("statue", 3.4, 0.0, 0),
            put(BENCH, 10.4, -1.8, 3, often=0.7),
            put(TOWN, 10.4, 2.4, None, strays=0.8),
        ),
        {"square": 1.0},
        middle=True,
    ),
    "middle_clock": Layout(
        (
            put("street_clock", 3.2, 0.0),
            put("planter", 7.0, 0.0, 0, like=0),
            put("planter", -0.6, 0.0, 0, like=0),
            put("tub", 3.2, -4.6),
            put("tub", 3.2, 4.6),
            put(TOWN, 9.6, 3.4, None, strays=1.0),
            put(TOWN, 1.0, -6.4, None, strays=0.8),
        ),
        {"square": 0.6},
        middle=True,
        ages=(2, TODAY),
    ),
    "middle_jets": Layout(
        (
            put("wet_stones", 3.4, 0.0),
            put("jets", 3.4, 0.0, down=0.2),
            put("children", 5.4, 3.0, None, strays=0.5),
            put("children", 1.4, -2.8, None, strays=0.5),
            put(TOWN, 10.6, 1.2, None, strays=0.8),
        ),
        {"square": 0.5},
        middle=True,
        star=True,
        ages=(6, TODAY),
    ),
    "great_fountain": Layout(
        (
            put("fountain", 3.4, 0.0),
            put(BENCH, 11.0, -2.6, 3),
            put(BENCH, 7.6, 7.2, 5),
            put(BENCH, -2.6, 6.0, 0, often=0.8),
            put(BENCH, 4.6, -8.2, 1),
            put("candelabra", 9.6, -6.4),
            put("candelabra", 9.6, 4.4),
            put("pigeons", 11.2, 2.0),
            put("children", 9.8, 0.0, None, strays=0.5),
            put(TOWN, -3.0, -3.6, None, strays=0.6),
            put(TOWN, 3.4, 8.8, None, strays=0.6),
        ),
        {"square": 0.9},
        middle=True,
        star=True,
    ),
    "great_monument": Layout(
        (
            put("monument", 3.4, 0.0, 0),
            put("parterre", 2.4, -8.8, 1),
            put("parterre", 2.4, 8.8, 2),
            put("candelabra", 9.8, -4.6),
            put("candelabra", 9.8, 4.6),
            put(BENCH, 10.4, 0.0, 3),
            put("pigeons", -3.0, -1.0),
            put(TOWN, 8.2, -1.8, None, strays=0.5),
            put(TOWN, -3.4, 2.8, None, strays=0.5),
        ),
        {"square": 0.9},
        middle=True,
        star=True,
    ),
    "lime_ring": Layout(
        (
            *(
                put(what, 3.0 + 7.2 * math.cos(a), 7.2 * math.sin(a))
                for a in (math.tau * k / 8 for k in range(8))
                for what in ("grate", "lime")
            ),
            put("statue", 3.0, 0.0, 0),
            put(BENCH, 6.4, 2.4, 0),
            put(BENCH, 6.4, -2.4, 0),
            put(BENCH, -0.4, 2.4, 3),
            put(BENCH, -0.4, -2.4, 3),
            put(TOWN, 12.0, 2.8, None, strays=0.5),
            put(TOWN, 3.0, -4.0, None, strays=0.5),
            put("pigeons", 3.0, 4.4),
        ),
        {"square": 0.9},
        middle=True,
        star=True,
    ),
    "flower_star": Layout(
        (
            put("candelabra", 3.0, 0.0),
            put("parterre", 8.2, 0.0, 0),
            put("parterre", 0.4, -5.2, 1),
            put("parterre", 0.4, 5.2, 2),
            put("tub", 5.2, -4.6),
            put("tub", 5.2, 4.6),
            put(BENCH, 5.2, 1.8, 3),
            put(BENCH, 5.2, -1.8, 3),
            put(TOWN, 11.2, -4.0, None, strays=0.5),
            put(TOWN, 11.0, 4.4, None, strays=0.5),
            put("strolling_pair", -4.2, 0.0, None),
        ),
        {"square": 1.0},
        middle=True,
        star=True,
    ),
}
# The market squares.
MARKETS: dict[str, Layout] = {
    "few_stalls": Layout(
        (
            put("stall", 25.2, -7.0, 3, strays=0.6),
            put("stall", 25.4, -1.4, 3, strays=0.5),
            put("stall", 25.2, 5.0, 3, often=0.8, strays=0.8),
            put("sacks barrels", 25.6, 10.0, None, often=0.7, strays=0.5),
            put(CROWD, 21.6, -4.2, None, strays=0.8),
            put(CROWD, 21.2, 2.4, None, strays=0.8),
        ),
        {"market": 1.3},
    ),
    # The market over: bare tables, trampled straw.
    "packed_up": Layout(
        (
            put("loose_straw", 23.0, -4.6),
            put("loose_straw", 20.8, 3.4),
            put("trestles", 26.0, -8.0),
            put("trestles", 26.0, -2.8),
            put("trestles", 26.0, 2.8, often=0.7),
            put("trestles", 20.6, 6.0, 1, often=0.6),
            put("barrels sacks", 25.8, 8.4, None, often=0.7),
            put(CROWD, 22.4, -0.4, None, often=0.7, strays=0.8),
        ),
        {"market": 0.8},
    ),
    "open_ground": Layout(
        (
            put("pigeons", 21.4, 2.4, strays=1.6),
            put("loose_straw", 24.0, -5.4, often=0.6, strays=1.0),
            put(CROWD, 24.6, -3.0, None, strays=1.8),
            put(CROWD, 22.6, 5.6, None, strays=1.8),
            put(CROWD, 18.0, -1.6, None, strays=1.8),
            put("barrow handcart", 26.4, 8.2, 1, often=0.4),
        ),
        {"market": 0.5},
        ages=(0, 2),
    ),
    "empty_ground": Layout(
        (
            put("pigeons", 21.4, 2.4, strays=1.6),
            put(CROWD, 24.6, -3.0, None, strays=1.8),
            put(CROWD, 22.6, 5.6, None, strays=1.8),
            put(CROWD, 18.0, -1.6, None, often=0.7, strays=1.8),
        ),
        {"market": 0.5},
        ages=(3, TODAY),
    ),
    "casks_and_sacks": Layout(
        (
            *(put("barrels", 26.2, v, like=k) for k, v in enumerate((-9.8, -5.8, -1.8))),
            *(put("sacks", 26.2, v) for v in (2.2, 5.8, 9.4)),
            put("sacks barrels", 21.6, -4.6, often=0.7),
            put("market_cart", 21.0, 4.0, 3, often=0.7),
            put(CROWD, 19.4, 0.2, None, strays=0.8),
            put(CROWD, 23.2, -0.4, None, often=0.7, strays=0.5),
        ),
        {"market": 0.8},
    ),
    # Two rows of stalls with a lane between them.
    "stall_rows": Layout(
        (
            *(put("stall", 25.6, 4.9 * (k - 2), 3, strays=0.25) for k in range(5)),
            *(put("stall", 17.2, 5.0 * (k - 1), 0, strays=0.25) for k in range(3)),
            put(CROWD, 21.6, -7.0, None, strays=0.7),
            put(CROWD, 21.2, -3.4, None, strays=0.7),
            put(CROWD, 21.6, 0.2, None, strays=0.7),
            put(CROWD, 21.2, 3.6, None, strays=0.7),
            put(CROWD, 21.6, 7.2, None, strays=0.7),
            put("sacks barrels", 21.0, 10.6, None, strays=0.3),
            put("fruit_basket", 19.8, -5.4, strays=0.5),
        ),
        {"market": 1.1},
    ),
    # Stalls round a heap of pumpkins and crates.
    "stall_ring": Layout(
        (
            put("stall", 25.6, -8.6, 3, strays=0.2),
            put("stall", 25.6, -3.4, 3, strays=0.2),
            put("stall", 25.6, 3.4, 3, strays=0.2),
            put("stall", 25.6, 8.6, 3, strays=0.2),
            put("pumpkins", 20.0, 0.0),
            put("crocks", 18.8, -6.0, 1),
            put("poultry", 18.8, 5.8, 5),
            put(CROWD, 22.0, -5.4, None, strays=0.6),
            put(CROWD, 22.2, 2.6, None, strays=0.6),
            put(CROWD, 22.0, 6.4, None, strays=0.6),
            put("hawker", 16.0, 1.0, None, strays=0.6),
            put(CROWD, 14.6, -2.6, None, strays=0.6),
        ),
        {"market": 1.0},
    ),
    # One long row of stalls.
    "long_row": Layout(
        (
            *(put("stall", 24.4, 4.7 * (k - 2), 0, strays=0.2) for k in range(5)),
            put("sacks barrels", 26.8, -13.0, 3, strays=0.2),
            put("pumpkins", 20.0, 8.6),
            put(CROWD, 20.6, -6.4, None, strays=0.7),
            put(CROWD, 20.2, -1.6, None, strays=0.7),
            put(CROWD, 20.6, 3.6, None, strays=0.7),
            put(CROWD, 15.4, 0.6, None, strays=0.8),
        ),
        {"market": 1.1},
    ),
    # Carts in from the country.
    "carts": Layout(
        (
            put("market_cart", 25.4, -8.6, 3, strays=0.3),
            put("market_cart", 25.6, -3.0, 3, strays=0.3),
            put("market_cart", 25.4, 2.6, 3, strays=0.3),
            put("sacks", 25.8, 7.4, 3),
            put("barrels", 25.4, 10.8, 3),
            put("stall", 17.4, -3.6, 0, strays=0.2),
            put("stall", 17.4, 2.6, 0, strays=0.2),
            put("farmer countrywoman", 21.4, -6.6, None, strays=0.5),
            put("farmer countrywoman", 21.6, 0.0, None, strays=0.5),
            put(CROWD, 21.2, 5.4, None, strays=0.6),
            put("hens", 21.8, 9.0, None, often=0.6),
        ),
        {"market": 1.0},
        ages=(0, 3),
    ),
    # Sheep and pigs for sale.
    "beast_market": Layout(
        (
            put("pen", 24.6, -7.0, 0),
            put("pen", 24.6, 0.2, 0),
            put("market_cart", 24.8, 7.8, 3, strays=0.3),
            put("poultry", 18.4, 6.0, 0),
            put("stall", 17.2, -1.8, 0, strays=0.2),
            put("farmer workman", 20.6, -6.6, None, strays=0.4),
            put("farmer workman", 20.8, 2.2, None, strays=0.4),
            put(CROWD, 14.4, 2.6, None, strays=0.5),
        ),
        {"market": 1.0},
        ages=(0, 3),
    ),
    # Flowers and crocks.
    "flower_stalls": Layout(
        (
            put("flower_seller", 25.8, -8.4, 3),
            put("flower_seller", 25.8, -1.6, 3),
            put("stall", 25.6, 5.4, 3),
            put("crocks", 18.8, -4.6, 1),
            put("stall", 17.6, 3.8, 0),
            put("pumpkins", 25.6, 10.8),
            put(CROWD, 22.0, -4.8, None, strays=0.6),
            put(CROWD, 22.0, 1.6, None, strays=0.6),
            put(CROWD, 21.8, 6.6, None, strays=0.6),
            put("hawker", 14.6, -1.2, None, strays=0.5),
        ),
        {"market": 1.0},
    ),
    # Traders' vans drawn up behind their stalls.
    "vans_and_stalls": Layout(
        (
            *(put("vans", 27.4, 7.4 * (k - 1), 1, often=0.9) for k in range(3)),
            *(put("stall", 22.4, 4.8 * (k - 1.5), 3, often=0.92, strays=0.15) for k in range(4)),
            put(CROWD, 18.6, -4.6, None, strays=0.7),
            put(CROWD, 18.4, 0.4, None, strays=0.7),
            put(CROWD, 18.6, 5.0, None, strays=0.7),
        ),
        {"market": 1.2},
        ages=(2, TODAY),
    ),
    "market_day_parking": Layout(
        (
            put("bays", 21.4, -5.8),
            *(put("motor_cars vans", 16.4 + 2.5 * k, -5.8, 1, often=0.8) for k in range(5)),
            put("stall", 25.4, 3.4, 5, strays=0.2),
            put("stall", 20.8, 5.6, 5, strays=0.2),
            put(CROWD, 21.0, 0.8, None, strays=0.6),
            put(CROWD, 25.0, 8.6, None, often=0.7, strays=0.8),
        ),
        {"market": 0.8},
        ages=(3, TODAY),
    ),
    # What a market is held round, if anything.
    "open_market": Layout(
        (
            put(CROWD, 7.0, -4.0, None, strays=2.0),
            put(CROWD, 1.0, 3.6, None, often=0.7, strays=2.0),
            put("pigeons", 4.0, 1.0, often=0.7, strays=2.0),
        ),
        {"market": 0.4},
        middle=True,
    ),
    "round_of_stalls": Layout(
        (
            *(
                put(
                    "stall",
                    3.0 + 6.8 * math.cos(math.tau * k / 6),
                    6.8 * math.sin(math.tau * k / 6),
                    k,
                    often=0.9,
                )
                for k in range(6)
            ),
            put(CROWD, 11.6, 1.4, None, strays=0.8),
            put(CROWD, 7.6, -9.6, None, strays=0.8),
            put(CROWD, 3.0, 0.4, None, strays=0.8),
        ),
        {"market": 1.0},
        middle=True,
    ),
    "market_tree": Layout(
        (
            put("grate", 3.2, 0.0),
            put("chestnut great_tree", 3.2, 0.0),
            put("round_bench", 3.2, 0.0, down=0.6),
            put("stall", 2.6, -8.0, 1),
            put("stall", 2.6, 8.0, 5, often=0.7),
            put(CROWD, 9.4, 2.0, None, strays=0.8),
        ),
        {"market": 1.0},
        middle=True,
    ),
    "market_pump": Layout(
        (
            put("pump", 3.4, 0.0, 3),
            put("barrels", 6.4, -5.0),
            put("fruit_basket", 6.8, 3.8),
            put(CROWD, 6.0, 1.6, None, strays=0.5),
            put(CROWD, 0.8, -2.8, None, strays=0.6),
            put("pigeons", 0.0, 4.6, often=0.7),
        ),
        {"market": 0.8},
        middle=True,
        ages=(1, 4),
    ),
    "old_hall": Layout(
        (
            put("market_hall", 3.4, 0.0, 0),
            put("barrels", -2.4, -5.6, 0),
            put("sacks", 9.4, 5.6, 0),
            put(CROWD, 9.6, -2.6, None, strays=0.6),
            put(CROWD, 10.0, 2.2, None, strays=0.6),
            put(CROWD, -3.4, 3.6, None, strays=0.6),
        ),
        {"market": 1.0},
        middle=True,
        star=True,
    ),
    "roundabout": Layout(
        (
            put("merry_go_round", 3.6, 0.0),
            put("balloon_seller", 10.2, -2.8, None),
            put("children", 10.0, 1.4, None, strays=0.5),
            put("children", 5.6, -7.6, None, strays=0.5),
            put("mother_and_child lady couple", 6.4, 7.6, None, strays=0.5),
            put(CROWD, -3.4, -1.8, None, strays=0.5),
        ),
        {"market": 0.5},
        middle=True,
        star=True,
        ages=(0, 4),
    ),
    "by_the_cross": Layout(
        (
            put("market_cross", 4.4, 0.0, None),
            put("stall", 1.6, -6.6, 1),
            put("stall", 1.6, 6.6, 5),
            put("pump", 10.4, 0.6, 3),
            put("pigeons", 8.6, -4.4),
            put(CROWD, 7.8, 4.4, None, strays=0.6),
            put(CROWD, -2.6, 0.0, None, strays=0.6),
            put("milkmaid countrywoman", 9.2, -1.4, None, strays=0.4),
        ),
        {"market": 1.0},
        middle=True,
        star=True,
        ages=(0, 2),
    ),
}
# The parks of the richer towns.
PARKS: dict[str, Layout] = {
    "wide_lawn": Layout(
        (
            put(f"great_tree {SHADE}", 25.0, -8.4, strays=1.0),
            put(f"{SHADE} copper_beech", 25.4, 8.8, often=0.8, strays=1.0),
            put("children", 22.0, 1.0, None, strays=2.0),
            put(TOWN, 19.4, 4.6, None, often=0.7, strays=1.6),
        ),
        {"park": 0.8},
    ),
    "tree_clump": Layout(
        (
            put(f"great_tree {SHADE}", 25.6, -6.4, strays=0.8),
            put(SHADE, 21.4, -5.0, strays=0.8),
            put(f"{SHADE} copper_beech", 25.2, 0.6, strays=0.8),
            put("birch", 21.0, 1.4, often=0.6, strays=0.8),
            put("hazel lilac", 27.2, 7.6, often=0.7, strays=0.8),
        ),
        {"park": 1.4},
    ),
    "lone_beech": Layout(
        (
            put("copper_beech great_tree chestnut", 23.0, 0.0, strays=2.2),
            put(BENCH, 18.8, 2.6, 3, often=0.7),
            put(TOWN, 20.0, -5.4, None, often=0.7, strays=1.2),
        ),
        {"park": 1.2},
    ),
    "birch_stand": Layout(
        (
            *(
                put("birch", out, v, often=0.9, strays=0.9)
                for out, v in ((26.4, -8.4), (23.0, -6.0), (26.2, -2.6), (22.4, -0.8), (25.6, 3.6))
            ),
            put("wild_flowers", 21.6, 5.8, None, often=0.7, strays=1.4),
        ),
        {"park": 1.0},
    ),
    "shrubbery": Layout(
        (
            *(put(BUSH, 27.0, 4.0 * (k - 3), often=0.9, strays=0.5) for k in range(7)),
            put(BENCH, 23.8, 1.2, 3),
            put(TOWN, 19.6, -2.8, None, strays=1.4),
        ),
        {"park": 1.1},
    ),
    "park_benches": Layout(
        (
            put(BENCH, 26.4, -7.2, 3),
            put(BENCH, 26.4, -2.8, 3),
            put(BENCH, 26.4, 4.4, 3, often=0.8),
            put("candelabra", 27.0, 0.8),
            put(f"{SHADE} lime", 25.4, 10.4, strays=0.6),
            put(f"{SHADE} copper_beech", 21.8, -8.4, strays=0.8),
            put(TOWN, 21.4, -2.4, None, strays=1.4),
        ),
        {"park": 1.0},
    ),
    "flower_edge": Layout(
        (
            *(put("border", 28.0, 9.9 * (k - 1), 3) for k in range(3)),
            put("birch tree great_tree", 21.6, -5.0, strays=1.0),
            put(BENCH, 23.8, 3.6, 3, often=0.7),
            put(TOWN, 19.6, 1.4, None, often=0.7, strays=1.4),
        ),
        {"park": 1.0},
    ),
    "wild_flowers": Layout(
        (
            *(
                put("wild_flowers", out, v, None, often=0.85, strays=1.4)
                for out, v in ((26.0, -7.0), (24.6, 0.0), (26.0, 7.0), (20.6, -3.6), (20.4, 4.2))
            ),
            put("tree birch", 18.6, 0.6, strays=1.0),
        ),
        {"park": 0.6},
    ),
    # Limes in two rows.
    "avenue": Layout(
        (
            *(put("lime", 26.6, 5.4 * (k - 2)) for k in range(5)),
            *(put("lime", 20.6, 5.4 * (k - 1.5)) for k in range(4)),
            put(BENCH, 24.4, -2.7, 3, often=0.7),
            put(TOWN, 23.6, 3.4, None, strays=0.8),
            put(TOWN, 23.4, -6.6, None, often=0.6, strays=0.8),
        ),
        {"park": 1.0},
    ),
    "hedge_and_bed": Layout(
        (
            *(put("low_hedge", 27.2, 5.2 * (k - 1.5)) for k in range(4)),
            put("flower_bed", 22.6, 0.0),
            put(BENCH, 25.6, -4.8, 3),
            put(BENCH, 25.6, 4.8, 3, often=0.7),
            put(f"{SHADE} copper_beech", 18.4, -2.4, strays=0.6),
            put(TOWN, 18.8, 4.4, None, strays=1.0),
        ),
        {"park": 0.9},
    ),
    # Old trees over benches.
    "park_grove": Layout(
        (
            put("great_tree chestnut copper_beech", 24.2, -8.2, strays=0.5),
            put("great_tree chestnut", 24.6, 6.8, strays=0.5),
            put("birch tree", 18.2, 0.2, strays=0.5),
            put(BENCH, 21.4, -3.0, 3),
            put("picnic", 20.2, 7.0, None, often=0.6),
            put("children", 24.8, -0.4, None, strays=0.8),
            put(TOWN, 17.0, -5.6, None, strays=0.6),
            put("lilac hawthorn", 27.2, -14.0, strays=0.5),
            put("lilac hazel", 27.2, 13.6, strays=0.5),
        ),
        {"park": 1.2},
    ),
    # A walk in from the gate between beds of roses.
    "rose_walk": Layout(
        (
            put("gate_walk", 22.0, 0.0),
            put("rose_bed", 24.8, -8.0, 0),
            put("rose_bed", 24.8, 8.0, 0),
            put("statue", 19.8, -5.2, 3),
            put("statue", 19.8, 5.2, 3),
            put(BENCH, 22.0, -2.6, 2),
            put(BENCH, 22.0, 2.6, 4),
            put("lime", 27.2, -13.6),
            put("lime", 27.2, 13.6),
            put(TOWN, 25.4, 0.4, None, strays=0.5),
            put(TOWN, 18.0, -0.4, None, strays=0.5),
        ),
        {"park": 1.0},
        gate=True,
    ),
    # Croquet on the lawn.
    "croquet_lawn": Layout(
        (
            put("croquet", 21.4, 0.6, None),
            put(BENCH, 25.8, -7.4, 3),
            put(BENCH, 25.8, 8.4, 3),
            put("strolling_pair", 18.8, -6.4, None),
            put("tree birch copper_beech", 25.2, -12.0, strays=0.4),
            put("tree birch", 25.4, 13.0, strays=0.4),
            put("border", 28.0, 0.4, 3),
            put(TOWN, 24.0, 5.0, None, strays=0.5),
        ),
        {"park": 0.8},
        ages=(0, 2),
    ),
    # A gardener at work among the beds.
    "flower_lawn": Layout(
        (
            put("flower_bed", 24.4, -8.0),
            put("flower_bed", 25.0, 0.0),
            put("flower_bed", 24.4, 8.0),
            put("statue", 19.4, 0.0, 3),
            put("mowing motor_mower", 18.6, -6.2, None),
            put(BENCH, 20.6, 5.8, 3),
            put("lilac", 27.0, -13.4, strays=0.4),
            put("willow tree", 25.6, 13.4),
            put(TOWN, 21.8, 3.0, None, strays=0.5),
            put("children", 21.6, -3.6, None, strays=0.5),
        ),
        {"park": 1.0},
    ),
    # A picnic under the chestnuts by the gate walk.
    "picnic_lawn": Layout(
        (
            put("gate_walk", 22.0, 0.0),
            put("chestnut great_tree", 24.0, -8.8, strays=0.4),
            put("picnic", 20.0, -5.8, None),
            put("tree birch", 25.0, 6.6, strays=0.4),
            put("picnic", 20.6, 6.0, None, often=0.7),
            put("lime", 27.0, 13.0),
            put(TOWN, 24.6, 0.4, None, strays=0.6),
            put(TOWN, 19.0, 0.2, None, strays=0.6),
            put("balloon_seller", 26.4, 2.8, None, often=0.5),
        ),
        {"park": 0.9},
        gate=True,
        ages=(0, 2),
    ),
    # A pond with swans under willows.
    "swan_pond": Layout(
        (
            put("pond", 19.0, 11.0, 1),
            put("swans", 18.2, 10.8, 2),
            put("reeds", 24.4, 16.8),
            put("reeds", 13.6, 5.2),
            put("willow", 26.0, 4.0),
            put(BENCH, 21.2, 0.2, 2),
            put("children", 24.6, 9.4, None, strays=0.4),
            put("birch tree", 25.2, -8.6, strays=0.5),
            put(TOWN, 18.4, -3.6, None, strays=0.6),
            put("lilac", 21.0, -8.2, strays=0.4),
            beyond(put("willow", 26.0, 6.0)),
            beyond(put(BENCH, 19.0, 5.0, 3)),
            beyond(put("copper_beech chestnut", 25.0, 12.8, strays=0.3)),
            beyond(put(TOWN, 21.4, 8.2, None, strays=0.6)),
        ),
        {"park": 1.1},
        sixths=2,
        star=True,
    ),
    # What the 1900s brought: playgrounds and ball games.
    "playground": Layout(
        (
            put("trodden", 24.0, -5.2),
            put("trodden", 21.0, 1.4),
            put("climbing_frame", 24.6, -6.4),
            put("slide", 25.0, 1.4, 3),
            put("swing", 19.6, -2.8, 1),
            put("sandpit", 23.0, 7.2),
            put("children", 21.8, 1.4, None, strays=0.8),
            put("children", 18.2, 3.2, None, strays=0.8),
            put("bench", 27.6, 8.0, 3),
        ),
        {"park": 0.9},
        ages=(3, TODAY),
        star=True,
    ),
    "kickabout": Layout(
        (
            put("goal", 24.4, -9.4, 2),
            put("goal", 24.4, 9.4, 4),
            put("children", 23.0, -4.4, None, strays=1.0),
            put("children", 20.2, 0.4, None, strays=1.4),
            put("children", 24.2, 2.8, None, strays=1.4),
            put("children", 20.8, 4.6, None, often=0.7, strays=1.0),
        ),
        {"park": 0.8},
        ages=(3, TODAY),
    ),
    "park_bikes": Layout(
        (
            put("bike_rack", 26.0, -3.6),
            put("concrete_box planter", 26.0, 3.4),
            put("bench", 22.8, 3.8, 3),
            put(SHADE, 23.4, -9.0, strays=0.6),
            put(TOWN, 20.0, -1.2, None, strays=1.2),
        ),
        {"park": 0.7},
        ages=(4, TODAY),
    ),
    # What lies inside the round walk of a park.
    "walk_and_grass": Layout(
        (
            put("round_walk", 0.0, 0.0),
            put(f"great_tree {SHADE}", 3.0, 1.0, often=0.85, strays=2.6),
            put("children", 4.0, -3.0, None, often=0.7, strays=2.0),
            put(TOWN, 12.4, 1.6, None, strays=0.6),
            put(TOWN, -8.8, -8.8, None, strays=0.6),
        ),
        {"park": 0.8},
        middle=True,
    ),
    "walk_and_trees": Layout(
        (
            put("round_walk", 0.0, 0.0),
            put(f"great_tree {SHADE}", 5.4, -4.2, strays=0.8),
            put(SHADE, 0.6, -1.4, strays=0.8),
            put(f"{SHADE} copper_beech", 4.6, 4.4, strays=0.8),
            put(BENCH, 9.8, 0.4, 3),
            put(TOWN, 12.4, -2.4, None, strays=0.6),
        ),
        {"park": 1.2},
        middle=True,
    ),
    "walk_and_beds": Layout(
        (
            put("round_walk", 0.0, 0.0),
            *(
                put("flower_bed", 3.0 + 4.8 * math.cos(a), 4.8 * math.sin(a), like=0)
                for a in (math.tau * k / 5 for k in range(5))
            ),
            put("sundial", 3.0, 0.0),
            put(BENCH, 10.4, 2.6, 3),
            put(TOWN, 12.6, -1.8, None, strays=0.6),
            put(TOWN, 6.6, -10.4, None, often=0.7, strays=0.6),
        ),
        {"park": 1.0},
        middle=True,
    ),
    "bandstand_green": Layout(
        (
            put("round_walk", 0.0, 0.0),
            put("gravel_place", 1.6, 0.0),
            put("gravel_place", 5.0, 0.0),
            put("bandstand", 2.4, 0.0, 0),
            put(BENCH, 9.0, -3.0, 3),
            put(BENCH, 9.0, 2.6, 3),
            put(BENCH, 5.4, 7.0, 5),
            put("candelabra", 8.6, -6.6),
            put(TOWN, 7.4, -0.6, None, strays=0.5),
            put("children", -3.8, 3.6, None, strays=0.6),
            put(TOWN, -10.0, -7.0, None, strays=0.6),
            put(TOWN, 10.4, 7.2, None, strays=0.6),
        ),
        {"park": 1.0},
        middle=True,
        star=True,
    ),
    "palm_garden": Layout(
        (
            put("round_walk", 0.0, 0.0),
            put("palm_house", 1.2, 0.0, 0),
            put("parterre", 8.4, -4.4, 0),
            put("parterre", 8.4, 4.4, 0),
            put("tub", 6.2, -1.6),
            put("tub", 6.2, 1.6),
            put(TOWN, 11.6, 0.0, None, strays=0.6),
            put(TOWN, 8.0, 9.4, None, strays=0.6),
            put(TOWN, -9.0, 8.4, None, strays=0.6),
        ),
        {"park": 0.7},
        middle=True,
        star=True,
    ),
    "sculpture_lawn": Layout(
        (
            put("round_walk", 0.0, 0.0),
            put("statue", 2.6, 0.0, 0),
            put("flower_bed", 7.6, -3.4),
            put("flower_bed", 7.6, 3.4),
            put("flower_bed", -2.0, -5.0),
            put("flower_bed", -2.0, 5.0),
            put(BENCH, 10.6, 0.0, 3),
            put("tree birch copper_beech", 4.0, -8.4, often=0.7),
            put(TOWN, 12.4, -2.6, None, strays=0.6),
            put(TOWN, -8.6, 9.0, None, strays=0.6),
            put("children", 4.4, 5.8, None, strays=0.6),
        ),
        {"park": 0.9},
        middle=True,
    ),
    "beech_ring": Layout(
        (
            put("round_walk", 0.0, 0.0),
            put("copper_beech great_tree", 2.8, 0.0),
            put("round_bench", 2.8, 0.0, down=0.6),
            put("croquet", -3.4, 5.4, None, often=0.6),
            put("picnic", 7.2, -5.0, None, often=0.7),
            put("children", 7.4, 4.4, None, strays=0.6),
            put(TOWN, 12.4, 1.8, None, strays=0.6),
            put(TOWN, -8.2, -9.2, None, strays=0.6),
        ),
        {"park": 0.9},
        middle=True,
    ),
}
# The banks of a minor river through a garden, water in the middle.
RIVERBANKS: dict[str, Layout] = {
    "reedy_bank": Layout(
        (
            put("reeds", 27.4, 10.8, strays=0.3),
            put("reeds", 24.6, 10.2, often=0.8, strays=0.3),
            put("reeds", 21.4, -10.8, strays=0.3),
            put("reeds", 26.4, -11.0, often=0.8, strays=0.3),
            put("blackthorn hazel", 25.8, 14.0, often=0.7, strays=0.4),
        ),
        {"riverside": 1.4},
    ),
    "open_bank": Layout(
        (
            put("birch willow tree", 25.6, 13.8, often=0.8, strays=0.3),
            put("wild_flowers", 23.6, -12.0, None, often=0.7),
            put("reeds", 22.0, 10.8, often=0.7, strays=0.3),
        ),
        {"riverside": 1.2},
    ),
    "willow_bank": Layout(
        (
            put("willow", 25.2, 14.0),
            put("rowing_boat", 24.4, -12.6, 5),
            put("reeds", 27.6, 10.8),
            put("reeds", 21.0, -11.4),
            put("angler", 20.6, 11.2, 4),
            put(BUSH, 27.0, -14.8, strays=0.3),
        ),
        {"riverside": 1.0},
    ),
    "washing_place": Layout(
        (
            put("at_the_wash", 24.2, -11.6, 2),
            put("tree birch", 26.4, 13.8),
            put("reeds", 23.2, 10.8),
            put("village_bench", 21.0, 12.0, 3),
            put(BUSH, 21.6, -12.0, strays=0.3, often=0.7),
        ),
        {"riverside": 0.8},
        ages=(0, 2),
    ),
    "anglers": Layout(
        (
            put("angler", 25.4, -11.2, 2),
            put("angler", 22.0, 11.2, 4),
            put("willow birch", 26.6, 14.2),
            put("reeds", 21.4, -11.0),
            put("reeds", 27.6, 10.6),
            put("children", 23.4, -13.0, None),
        ),
        {"riverside": 0.8},
    ),
}
LAYOUTS: dict[str, Layout] = {**GARDENS, **SQUARES, **MARKETS, **PARKS, **RIVERBANKS}


def _lengths(kind: str, form: str) -> tuple[Put, ...]:
    """Five lengths of a fence along one side of a cell: the middle one with a gate in it where
    the `form` asks for one, or only those at the ends of the side where a river runs out through
    the middle of it."""
    return tuple(
        put(f"{kind}_gate" if form == "_gate" and n == 2 else kind, FENCE_OUT, 6.88 * (n - 2))
        for n in range(5)
        if form != "_banks" or n in (0, 4)
    )


_FENCED = {
    "pickets": ({"garden": 1.3, "vegetables": 1.0}, (0, TODAY)),
    "hedge": ({"garden": 1.3, "vegetables": 1.0}, (0, TODAY)),
    "dry_wall": ({"garden": 1.0, "vegetables": 1.0}, (0, 4)),
    "wattle": ({"garden": 1.0, "vegetables": 1.2}, (0, 2)),
    "rails": ({"garden": 0.8, "vegetables": 1.0}, (0, TODAY)),
    "chains": ({"square": 1.0}, (0, TODAY)),
    "railings": ({"park": 1.0}, (0, TODAY)),
}
# The fences along the plots of a cell, all of one kind: plain, with a gate and open for a river,
# which only the plain one is picked for.
FENCES: dict[str, Layout] = {
    **{
        kind + form: Layout(_lengths(kind, form), often if not form else {}, ages=ages)
        for kind, (often, ages) in _FENCED.items()
        for form in ("", "_gate", "_banks")
    },
    # Some squares lie open to the road.
    "open": Layout((), {"square": 1.0}),
    "open_gate": Layout((), {}),
}


def _parting(kind: str) -> tuple[Put, ...]:
    """Three lengths of a fence from the middle of a cell out to its road, between a sixth and the
    next."""
    c, n = math.cos(math.pi / 6), math.sin(math.pi / 6)
    return tuple(put(kind, far * c, far * n, 2) for far in (15.8, 22.6, 29.4))


# What parts one garden from the next in some cells: a fence of the kind that runs along their road.
PARTINGS: dict[str, Layout] = {
    kind: Layout(_parting(kind), {}, ages=ages)
    for kind, (often, ages) in _FENCED.items()
    if "garden" in often
}
