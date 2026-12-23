"""The orchards of the Godot trial: what stands in a cell of theirs besides the farmstead (`orchard_farm.py`), three of a kind.

Fruit trees in even rows inside a fence of rails, every row of one sort, a cart track where one row is left out, and the harvest in
hand among them: pickers, ladders against the trees, baskets, sheep, hens or geese on the grass under them.
"""

from district_kit import (
    CELL,
    LOWER_LEFT,
    LOWER_RIGHT,
    UPPER_RIGHT,
    District,
)
from district_towns import garden

APPLES, PEARS = "apple_1 apple_2 apple_3", "pear"
SORTS = (
    (APPLES, APPLES, PEARS, APPLES, APPLES, "", PEARS, APPLES, APPLES, APPLES),
    ("cherry", "plum", APPLES, APPLES, APPLES, "", "plum", APPLES, APPLES, "cherry"),
    (PEARS, PEARS, APPLES, APPLES, PEARS, "", APPLES, APPLES, PEARS, PEARS),
)
"""What each row grows, from the lower left on, in each of the three looks. The track runs where a row is missing."""
APART = 7.2
"""How far a tree stands from the next, along its row and across."""
FIRST = 3.6, 32.4
TRACK = 42.75
"""A little beyond the middle of its gap, where no crown stands before it."""
TOP, FOOT = 27.9, 70.8
"""Where the fences run along the yard and along the foot of the orchard."""
BASKETS = {"apple": (0,), "pear": (1, 3), "plum": (2,), "cherry": (0,)}
"""What a basket under each kind of tree is full of."""


def orchard(look: int) -> District:
    d = District(f"orchard_{look}", 60 + look, CELL, 4.0)
    for k, sorts in enumerate(SORTS[look]):
        for j in range(6 if sorts else 0):
            d.tree(sorts, FIRST[0] + APART * k, FIRST[1] + APART * j, 1.0, 0.35)
    d.dirt_lane((TRACK, 25.0), (TRACK, FOOT + 1.6), 3.4)
    d.fence("rails", (0, TOP), (CELL, TOP), (TRACK,), LOWER_RIGHT)
    d.fence("rails", (0, FOOT), (CELL, FOOT), (TRACK,), LOWER_RIGHT)
    d.fence("rails", (CELL, TOP), (CELL, FOOT), (), UPPER_RIGHT)
    # Where another orchard lies next to this one, the fence between them is that one's.
    first = len(d.things)
    d.fence("rails", (0, TOP), (0, FOOT), (), LOWER_LEFT)
    d.shared = first, len(d.things)
    _harvest(d, look)
    _about_the_yard(d, look)
    return d


def _basket(d: District, sort: str, x: float, y: float) -> None:
    d.put("fruit_basket", x, y, look=d.rng.choice(BASKETS[sort.partition("_")[0].split()[0]]))


def _harvest(d: District, look: int) -> None:
    """Pickers at a few trees near the track, the cart waiting on it, and what they have picked standing beside it."""
    x0, y0 = FIRST
    cart = y0 + APART * (1.9 + 0.9 * look)
    d.put(("farm_cart", "market_cart", "farm_cart")[look], TRACK, cart, 95, look % 2, worn=False)
    for row, k, ladder in (
        (4, look + 1, True),
        (6, 4 - look, True),
        (3, 3 - look, False),
        (6, 5 - look, False),
        (4, 4 - look, False),
        (7, 2 + look, False),
        (2, 1 + look, True),
        (8, 1, True),
        (1, 4, False),
    ):
        x, y, sort = x0 + APART * row, y0 + APART * k, SORTS[look][row]
        if ladder:
            # A ladder leans on the tree behind it: it stands on the side the viewer sees.
            d.put("ladder", x - 1.35, y + 1.1, 140, look=0 if "apple" in sort else None)
            _basket(d, sort, x - 2.5, y + 0.6)
        else:
            d.put("picking", x - 1.2, y + 1.6, 300)
            _basket(d, sort, x - 1.9, y + 2.4)
    for k in range(6):
        aside = 2.0 if k % 2 else -2.1
        _basket(d, SORTS[look][6 if k % 2 else 4], TRACK + aside, y0 + APART * (0.2 + 0.85 * k))
    d.someone("countrywoman", TRACK - 1.7, cart - 3.0, 120)
    d.put("farmer", TRACK + 1.6, cart + 3.4, 250, look=(0, 1, 4)[look])
    beasts, low = ("sheep_at_grass", "hens", "sheep_at_grass")[look], y0 + APART * 2
    for x, y in (
        (6.9, low),
        (13.2, low + 9),
        (57.6, low + 3),
        (62.0, low + 12),
        (20.6, low + 16),
        (50.2, low + 17),
    ):
        d.put(beasts, x, y, d.rng.uniform(0, 360), stray=0.5)
    if look == 2:
        d.put("goose_girl", 28.0, low + 11, 200)


def _about_the_yard(d: District, look: int) -> None:
    """What the farmstead leaves free of its strip: old trees at either end, a kitchen garden, beehives, and people at work, on
    ground trodden bare before the store, round the press and along the way to the house."""
    d.ground.line("earth", [(42.8, 15.2), (41.2, 18.6), (40.6, 22.0)], 2.5)
    d.ground.line("earth", [(35.6, 14.4), (39.0, 15.6), (42.0, 16.4)], 1.5)
    d.ground.line("earth", [(24.4, 19.2), (29.4, 20.6), (39.0, 20.4)], 0.55)
    d.ground.line("earth", [(41.0, 21.0), (TRACK, 25.6)], 1.7)
    d.tree("apple_1 apple_2", 6.4, 8.6, 1.2)
    d.tree(("plum", "pear", "cherry")[look], 4.2, 22.4, 1.05)
    d.tree("lilac hazel", 24.0, 8.2, 0.8)
    d.put(("woodpile", "haystack", "woodpile")[look], 3.4, 14.6, LOWER_LEFT)
    d.put("skeps", 57.6, 11.4, LOWER_RIGHT)
    d.put("skeps", 61.2, 11.4, LOWER_RIGHT)
    garden(d, ("beds", "beds", "washing")[look], (57.5, 14.2), (69.8, 25.2))
    d.fence("wattle", (56.4, 13.2), (56.4, 26.4), (6.5,), LOWER_LEFT)
    d.fence("wattle", (56.4, 26.4), (70.6, 26.4), (), LOWER_RIGHT)
    d.tree(("pear", "apple_3", "plum")[look], 67.4, 11.0, 1.1)
    d.put("water_butt", 29.9, 16.0, LOWER_RIGHT, worn=False)
    d.put("farmer", 35.9, 15.2, 300, look=(1, 4, 0)[look])
    d.put("wheelbarrow", 40.2, 23.6, 315)
    if look == 0:
        d.put("feeding_hens", 31.5, 22.6, 200)
        d.put("hens", 29.0, 24.4, 20)
    elif look == 1:
        d.put("washing", 13.6, 22.8, LOWER_LEFT)
        d.put("hanging_out", 12.2, 23.8, 330)
        d.put("hens", 33.0, 21.6, 200)
    else:
        d.put("goat", 14.0, 22.4, 190)
        d.put("feeding_hens", 32.0, 22.0, 250)
