"""What stands where on the plots of town cells (railroads.ui.pixel.plots): the layouts of gardens,
the banks of rivers through them, parks, squares and markets, and the fences round them.

A layout is drawn up on one sixth of a cell, the wedge between the cell's middle and one of its
edges, or on two beside each other, in metres: so far out from the middle of the cell towards the
middle of that edge, and so far across from there, to the right as it is seen from the middle. The
road runs FENCE_OUT out; a wedge is as wide there as it is long, and narrows to nothing at the
middle of the cell."""

import math
from dataclasses import dataclass, field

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
    a sixth further."""

    what: tuple[str, ...]
    out: float
    across: float
    turn: int | None = 0
    often: float = 1.0
    strays: float = 0.0
    down: float = 0.0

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
    return Put(one.what, out, across, turn, one.often, one.strays, one.down)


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
BENCH = "on_a_bench bench"
TABLE = "cafe_table empty_table"
VILLAGE = "villagers"
TOWN = "townsfolk"
CROWD = "marketgoers"
WORK = "digging hoeing watering"

_GARDEN = {"garden": 1.0, "vegetables": 0.4}
_ROWS = {"garden": 0.5, "vegetables": 2.0}
_BEDS = (
    put("bed", 25.5, -6.6),
    put("bed", 25.5, 6.6),
    put("bed", 21.6, -5.9),
    put("bed", 21.6, 5.9),
)
_SQUARE = {"square": 1.0}
_PARK = {"park": 1.0}


def _limes(out: float, across: tuple[float, ...]) -> tuple[Put, ...]:
    """Clipped limes in a row, each in its grate."""
    return tuple(put(what, out, v) for v in across for what in ("grate", "lime"))


LAYOUTS: dict[str, Layout] = {
    # Rows of vegetables either side of a path in from the gate.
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
        _ROWS,
        gate=True,
    ),
    # More of them by the tool shed.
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
        _ROWS,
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
        {"garden": 0.9, "vegetables": 1.4},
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
        _GARDEN,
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
            put("village_bench", 16.0, 3.2, 3),
            put("lilac", 26.4, 11.8, strays=0.8),
            put("watering planting", 20.6, -0.4, None),
        ),
        _GARDEN,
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
        {"garden": 1.4, "vegetables": 0.7},
    ),
    # A green for the washing under the trees.
    "washing_green": Layout(
        (
            put("washing", 25.6, -5.0, 0),
            put("washing", 21.4, -4.4, 0),
            put("hanging_out", 23.4, 1.6, 4),
            put(SHADE, 24.4, 8.8, strays=0.6),
            put("village_bench", 19.6, 6.2, 3),
            put("children", 17.8, 1.0, None),
            put("border", 28.0, 10.8, 3, often=0.7),
            put("lilac", 16.4, -5.2, strays=0.5),
        ),
        _GARDEN,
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
        {"garden": 1.1, "vegetables": 0.5},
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
            put("village_bench", 15.4, -4.2, 3),
            put("sundial", 15.0, 3.4),
            put("watering planting", 21.2, 3.8, None),
            put(VILLAGE, 25.0, 1.6, None),
            put("lilac", 18.4, 7.6, strays=0.5),
        ),
        _GARDEN,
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
            put("village_bench", 17.6, -5.8, 3, down=1.5),
            put("border", 28.0, 8.4, 3),
            put(BUSH, 27.0, -13.6, strays=0.6),
        ),
        _GARDEN,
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
        {"garden": 0.9, "vegetables": 0.5},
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
        {"garden": 0.8, "vegetables": 0.4},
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
            beyond(put("village_bench", 19.0, 5.8, 3, down=1.0)),
            beyond(put(FRUIT, 25.0, 12.4, strays=0.5)),
            beyond(put(BUSH, 27.2, -2.4, strays=0.6)),
        ),
        {"garden": 1.4, "vegetables": 0.6},
        sixths=2,
        star=True,
    ),
    # What lies in the middle of a garden with room for it.
    "village_oak": Layout(
        (
            put("trodden", 3.0, 0.0, down=1.0),
            put("great_tree", 3.0, 0.0),
            put("round_bench", 3.0, 0.0, down=0.6),
            put(VILLAGE, 8.6, 3.4, None, strays=0.8),
            put("children", 0.6, -6.6, None, strays=0.8),
            put("hens", 8.2, -5.0, None, often=0.6),
        ),
        _GARDEN,
        middle=True,
    ),
    "pasture": Layout(
        (
            put("cow_at_grass", 5.4, -4.2, None, strays=1.0),
            put("cow_at_grass", 2.6, 4.4, None, strays=1.0),
            put(FRUIT, 10.0, 3.2),
            put("haystack", -3.6, -2.2, often=0.6),
        ),
        _GARDEN,
        middle=True,
    ),
    "flock": Layout(
        (
            put("sheep_at_grass", 5.2, -4.0, None, strays=1.0),
            put("sheep_at_grass", 3.2, 4.6, None, strays=1.0),
            put("tree birch", 9.6, 1.2),
            put(BUSH, -3.4, -1.0, strays=1.0),
        ),
        _GARDEN,
        middle=True,
    ),
    "hay_meadow": Layout(
        (
            put("haystack", 5.0, -4.4, strays=0.8),
            put("haystack", 3.4, 4.8, strays=0.8),
            put("raking", 8.8, 1.0, None, strays=0.8),
            put("raking", -1.4, 0.4, None, strays=0.8),
        ),
        _GARDEN,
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
        {"vegetables": 1.6},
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
        {"garden": 0.8, "vegetables": 0.8},
        middle=True,
        ages=(0, 4),
    ),
    # A square: a promenade under clipped limes.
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
        _SQUARE,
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
        {"square": 1.3},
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
        _SQUARE,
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
        _SQUARE,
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
        _SQUARE,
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
        {"square": 0.8},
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
        _SQUARE,
    ),
    # What a square is built round.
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
        {"square": 1.2},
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
        {"square": 1.1},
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
        {"square": 1.2},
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
        {"square": 1.1},
        middle=True,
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
    # A market: two rows of stalls with a lane between them.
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
        {"market": 1.5},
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
        {"market": 1.3},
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
        {"market": 1.0},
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
        {"market": 0.8},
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
    # What a market is held round.
    "old_hall": Layout(
        (
            put("market_hall", 3.4, 0.0, 0),
            put("barrels", -2.4, -5.6, 0),
            put("sacks", 9.4, 5.6, 0),
            put(CROWD, 9.6, -2.6, None, strays=0.6),
            put(CROWD, 10.0, 2.2, None, strays=0.6),
            put(CROWD, -3.4, 3.6, None, strays=0.6),
        ),
        {"market": 1.6},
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
        {"market": 1.0},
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
    # A park: old trees over benches.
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
        _PARK,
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
        _PARK,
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
        _PARK,
        ages=(0, 2),
    ),
    # A gardener at work among the beds.
    "flower_lawn": Layout(
        (
            put("round_bed", 24.4, -8.0),
            put("round_bed", 25.0, 0.0),
            put("round_bed", 24.4, 8.0),
            put("statue", 19.4, 0.0, 3),
            put("mowing", 18.6, -6.2, None),
            put(BENCH, 20.6, 5.8, 3),
            put("lilac", 27.0, -13.4, strays=0.4),
            put("willow tree", 25.6, 13.4),
            put(TOWN, 21.8, 3.0, None, strays=0.5),
            put("children", 21.6, -3.6, None, strays=0.5),
        ),
        _PARK,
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
        _PARK,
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
    # What lies inside the round walk of a park.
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
        {"park": 1.4},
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
        {"park": 0.9},
        middle=True,
        star=True,
    ),
    "sculpture_lawn": Layout(
        (
            put("round_walk", 0.0, 0.0),
            put("statue", 2.6, 0.0, 0),
            put("round_bed", 7.6, -3.4),
            put("round_bed", 7.6, 3.4),
            put("round_bed", -2.0, -5.0),
            put("round_bed", -2.0, 5.0),
            put(BENCH, 10.6, 0.0, 3),
            put("tree birch copper_beech", 4.0, -8.4, often=0.7),
            put(TOWN, 12.4, -2.6, None, strays=0.6),
            put(TOWN, -8.6, 9.0, None, strays=0.6),
            put("children", 4.4, 5.8, None, strays=0.6),
        ),
        {"park": 1.0},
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
        {"park": 1.0},
        middle=True,
    ),
    # The banks of a minor river through a garden, water in the middle.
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
        {"riverside": 1.0},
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
        {"riverside": 1.0},
    ),
}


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
    kind + form: Layout(_lengths(kind, form), often if not form else {}, ages=ages)
    for kind, (often, ages) in _FENCED.items()
    for form in ("", "_gate", "_banks")
}
