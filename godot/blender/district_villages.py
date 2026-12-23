"""The two villages among the example districts of the Godot trial: one strung out along its lane, one round its green."""

from __future__ import annotations

import math

from district_kit import (
    LOWER_LEFT,
    LOWER_RIGHT,
    UPPER_LEFT,
    UPPER_RIGHT,
    VIEWER,
    District,
    Spot,
)

FRUIT = "apple_1 apple_2 apple_3 pear plum cherry"
BLOSSOM = "lilac lilac_white lilac shrub"
BROAD = "maple lime_tall oak"
VILLAGERS = "farmer farmer countrywoman countrywoman workman boy girl mother_and_child"


class Croft:
    """A villager's land: from `a` to `b` along a lane and `deep` metres away from it. `u` is the map's own measure along the lane
    and `v` how far from the fence at the lane a spot lies."""

    def __init__(
        self, d: District, front: float, line: float, a: float, b: float, deep: float
    ) -> None:
        self.d, self.front, self.line, self.a, self.b, self.deep = d, front, line, a, b, deep
        self.level = front in (LOWER_RIGHT, UPPER_LEFT)
        self.inward = -1 if front in (LOWER_RIGHT, UPPER_RIGHT) else 1
        self.house_u = 0.0

    def at(self, u: float, v: float) -> Spot:
        deep = self.line + self.inward * v
        return (u, deep) if self.level else (deep, u)

    def put(self, kind: str, u: float, v: float, facing: float = LOWER_LEFT, **more) -> None:
        self.d.put(kind, *self.at(u, v), facing, **more)

    def tree(self, kind: str, u: float, v: float, size: float | None = None) -> None:
        self.d.tree(kind, *self.at(u, v), size, 0.35)

    def path(self, *points: Spot, half: float = 0.65) -> None:
        self.d.path(*[self.at(*p) for p in points], half=half)

    def house(self, model: str, u: float, fence: str, back: float = 7.0) -> None:
        """The house `back` metres from the lane to its middle, the fence before it with a gate at its door and the path to that."""
        self.house_u = u
        self.d.home(model, *self.at(u, back), self.front)
        self.d.fence(fence, self.at(self.a, 0), self.at(self.b, 0), [u - self.a], self.front)
        step = max(1, round((self.b - self.a) / 4.5))
        gate = (
            self.a
            + (math.floor((u - self.a) / (self.b - self.a) * step) + 0.5) * (self.b - self.a) / step
        )
        self.path((gate, -1.0), (gate, 0.8), (u, back - 5.0))

    def yard(self, *points: Spot, half: float = 2.2) -> None:
        """The earth trodden bare between the house and what stands round it."""
        self.path(*points, half=half)

    def beds(
        self,
        u: float,
        v: float,
        many: int,
        kinds: tuple[int, ...],
        apart: float = 3.3,
        along: bool = False,
    ) -> None:
        """Vegetable beds side by side, from the middle of the first on: across the croft, or `along` the lane."""
        for k in range(many):
            spot = (u, v + k * apart) if along else (u + k * apart, v)
            facing = self.front if along else self.front + 90.0
            self.put("bed", *spot, facing, look=kinds[k % len(kinds)], worn=False)

    def orchard(self, us: tuple[float, ...], vs: tuple[float, ...], kinds: str = FRUIT) -> None:
        for v in vs:
            for u in us:
                self.tree(kinds, u, v)


def lane_life(d: District, *cast: tuple[str, str, float, float, bool]) -> None:
    """Who is on the lanes: what, along x or y, on which lane, where and whether it goes the way that grows."""
    for kind, lane, line, at, on in cast:
        d.going(kind, lane, line, at, on)


def village_along_a_lane() -> District:
    """A village strung out along its lane, as round Krakow: the crofts run back from it in strips, each a house at the lane, its yard
    and beds, then fruit trees and last a piece of meadow."""
    d = District("village_lane", 11)
    d.lanes(d.every_edge())

    # On the left, their doors to the lane: three narrow crofts.
    c = Croft(d, LOWER_RIGHT, 72.0, 9.0, 30.0, 63.0)
    c.house("house_white", 23.4, "pickets")
    c.yard((17.0, 3.5), (15.6, 9.0), (14.8, 14.0), (22.0, 14.4))
    c.put("shed", 12.2, 9.6, LOWER_RIGHT, look=1)
    c.put("water_butt", 15.2, 7.2)
    c.put("village_bench", 26.0, 1.5, LOWER_RIGHT, worn=False)
    c.put("border", 16.6, 1.6, LOWER_RIGHT, worn=False, look=2)
    c.tree("lilac", 28.6, 1.8, 0.8)
    c.beds(11.6, 21.6, 5, (0, 1, 3, 2, 4))
    c.put("watering", 14.9, 18.6, 100)
    c.put("scarecrow", 27.0, 20.4, VIEWER)
    c.orchard((12.6, 19.6, 26.6), (32.0, 39.0), "apple_1 apple_2 apple_3 apple_1")
    c.put("ladder", 17.6, 36.4)
    c.put("picking", 18.4, 34.6, 40)
    c.put("fruit_basket", 16.6, 34.4)
    c.put("haystack", 14.6, 51.0)
    c.put("haystack", 22.4, 54.0)
    c.put("raking", 18.0, 48.2, 200)
    c.tree("maple", 26.6, 58.8, 0.95)

    c = Croft(d, LOWER_RIGHT, 72.0, 30.0, 51.0, 63.0)
    c.house("house", 44.4, "wattle")
    c.yard((38.0, 3.5), (36.4, 9.0), (37.0, 14.0), (44.0, 14.4))
    c.put("hen_house", 33.4, 8.8, LOWER_RIGHT)
    c.put("feeding_hens", 37.2, 9.6, 150)
    c.put("hens", 38.6, 6.0, 30)
    c.put("privy", 32.4, 15.0, LOWER_RIGHT)
    c.tree("lilac_white", 49.6, 1.8, 0.8)
    c.tree("shrub", 34.4, 1.7)
    c.beds(35.0, 22.6, 4, (7, 2, 5, 0))
    c.put("hoeing", 43.4, 26.6, 200)
    c.orchard((33.6, 40.2, 47.4), (32.6, 39.6), "plum cherry pear plum")
    c.put("skeps", 36.8, 45.6, LOWER_RIGHT)
    c.put("skeps", 42.0, 46.2, LOWER_RIGHT)
    c.put("cow_at_grass", 38.4, 54.0, 200)
    c.put("cow_at_grass", 44.0, 57.4, 330)
    c.put("trough", 34.0, 57.6, LOWER_LEFT)

    c = Croft(d, LOWER_RIGHT, 72.0, 51.0, 72.0, 63.0)
    c.house("house_2", 65.4, "rails")
    c.yard((59.0, 3.5), (57.4, 9.0), (57.8, 14.2), (65.0, 14.4))
    c.put("well", 56.0, 6.4, LOWER_RIGHT)
    c.put("washing", 56.6, 13.6, 90)
    c.put("hanging_out", 58.8, 12.0, 270)
    c.tree("lilac", 70.6, 1.8, 0.8)
    c.put("round_bed", 60.0, 2.9, worn=False)
    c.beds(54.6, 22.6, 3, (4, 0, 1))
    c.put("shed", 67.6, 19.4, LOWER_LEFT, look=2)
    c.orchard((55.4, 62.4, 69.0), (33.0, 40.4), "cherry apple_3 pear")
    c.put("goat", 57.0, 52.6, 170)
    c.put("woodpile", 66.0, 47.4, LOWER_RIGHT)
    c.tree("birch", 68.6, 58.0, 0.95)
    c.tree("birch", 62.6, 60.0, 0.8)
    for x, kind in ((30.0, "rails"), (51.0, "wattle")):
        d.fence(kind, (x, 72.0), (x, 9.0), out=LOWER_LEFT)
    d.fence("rails", (9.0, 9.0), (72.0, 9.0), (10.5, 31.5, 52.0))
    d.fence("rails", (9.0, 9.0), (9.0, 72.0), out=LOWER_LEFT)
    d.fence("rails", (72.0, 9.0), (72.0, 72.0), (31.0,))

    # At the top, further up the lane: a wide croft with its flowers and one with its wood.
    c = Croft(d, LOWER_RIGHT, 72.0, 81.0, 112.5, 63.0)
    c.house("house_blue", 104.4, "pickets")
    c.put("arch", 97.0, 0.9, LOWER_RIGHT)
    c.path((97.0, -1.0), (97.0, 9.0), (100.0, 14.0), half=0.7)
    c.put("round_bed", 92.4, 5.4, worn=False)
    c.put("border", 91.4, 1.5, LOWER_RIGHT, worn=False, look=0)
    c.put("border", 94.6, 12.8, LOWER_LEFT, worn=False, look=1)
    c.put("on_a_bench", 87.0, 7.4, 60)
    c.put("sundial", 87.6, 11.6)
    c.tree("lilac", 110.4, 1.9, 0.85)
    c.tree("birch", 84.0, 3.4, 0.85)
    c.yard((104.0, 13.6), (108.0, 15.0), half=1.6)
    c.beds(84.2, 23.0, 6, (3, 1, 0, 6, 4, 2))
    c.put("planting", 90.8, 18.4, 180)
    c.put("cold_frame", 105.0, 21.0, LOWER_LEFT)
    c.put("shed", 109.4, 21.4, LOWER_LEFT, look=0)
    c.orchard((85.4, 92.4, 99.4, 106.4), (33.6, 41.0), "apple_1 cherry apple_2 pear apple_3")
    c.put("swing", 96.4, 47.4, 90)
    c.put("sheep_at_grass", 88.4, 53.6, 200)
    c.put("sheep_at_grass", 95.0, 56.8, 60)
    c.put("sheep_at_grass", 102.4, 53.4, 120)
    c.tree("oak", 107.0, 56.0, 0.95)

    c = Croft(d, LOWER_RIGHT, 72.0, 112.5, 144.0, 63.0)
    c.house("house_ochre", 136.0, "wattle")
    c.yard((129.0, 3.5), (126.6, 9.0), (126.0, 15.0), (136.0, 14.6), half=3.0)
    c.put("pump", 128.4, 5.4, LOWER_RIGHT)
    c.put("woodpile", 120.4, 12.4, LOWER_RIGHT)
    c.put("chopping_block", 124.4, 10.2)
    c.put("chopping", 125.8, 12.2, 230)
    c.put("sty", 117.6, 5.8, LOWER_RIGHT)
    c.tree("lilac_white", 142.2, 1.9, 0.85)
    c.beds(116.0, 23.4, 4, (5, 2, 0, 7))
    c.put("pumpkins", 131.8, 22.4)
    c.put("barrow", 129.2, 26.0, 200)
    c.orchard((117.0, 124.0, 131.0, 138.6), (34.0,), FRUIT)
    c.put("haystack", 120.6, 46.4)
    c.put("haystack", 128.6, 49.6)
    c.put("haystack", 136.6, 45.4)
    c.tree("lime_tall", 140.0, 58.0, 0.9)
    d.fence("dry_wall", (112.5, 72.0), (112.5, 9.0), out=LOWER_LEFT)
    d.fence("rails", (81.0, 9.0), (144.0, 9.0), (15.0, 47.0))
    d.fence("rails", (81.0, 9.0), (81.0, 72.0), (30.0,), out=LOWER_LEFT)
    d.fence("rails", (144.0, 9.0), (144.0, 72.0))

    # Nearest, their backs to the viewer, so that all that grows and stands in them shows.
    c = Croft(d, UPPER_LEFT, 81.0, 9.0, 37.5, 63.0)
    c.house("house_ochre", 16.4, "wattle")
    c.yard((22.4, 4.0), (24.6, 10.0), (22.0, 15.4), (15.0, 14.6), half=2.8)
    c.put("well", 27.0, 7.4, LOWER_LEFT)
    c.put("woodpile", 33.6, 5.0, LOWER_LEFT)
    c.put("chopping_block", 29.8, 11.6)
    c.put("chopping", 28.4, 13.2, 330)
    c.put("privy", 11.6, 15.8, LOWER_RIGHT)
    c.put("water_butt", 21.8, 9.6)
    c.tree("lilac", 11.0, 2.0, 0.8)
    c.beds(14.0, 24.4, 7, (0, 3, 2, 1, 4, 5, 0))
    c.put("hoeing", 18.9, 21.0, 20)
    c.put("scarecrow", 28.8, 26.0, VIEWER)
    c.orchard((13.6, 20.6, 27.6, 34.2), (35.4, 42.6), "apple_1 apple_2 plum apple_3 pear")
    c.put("ladder", 25.2, 39.0)
    c.put("picking", 24.0, 40.6, 330)
    c.put("fruit_basket", 23.0, 39.6)
    c.put("cow_at_grass", 16.0, 53.4, 170)
    c.put("cow_at_grass", 22.0, 57.0, 20)
    c.put("cow_at_grass", 29.6, 52.4, 250)
    c.put("cowherd", 25.4, 51.0, 120)
    c.tree("willow", 33.4, 57.6, 0.85)

    c = Croft(d, UPPER_LEFT, 81.0, 37.5, 63.0, 63.0)
    c.house("house_yellow", 45.6, "pickets")
    c.yard((52.0, 4.0), (53.6, 10.0), (51.0, 15.4), (45.0, 14.6), half=2.4)
    c.put("shed", 59.6, 5.6, LOWER_LEFT, look=0)
    c.put("kennel", 55.6, 3.8, LOWER_RIGHT)
    c.put("washing", 57.4, 12.6, 200)
    c.put("hanging_out", 55.4, 12.0, 20)
    c.tree("lilac_white", 40.0, 2.0, 0.8)
    c.beds(41.0, 24.0, 4, (4, 1, 7, 3))
    c.put("watering", 47.6, 27.8, 200)
    c.put("cold_frame", 54.4, 21.8, LOWER_LEFT)
    c.put("round_bed", 58.6, 22.0, worn=False)
    c.tree("cherry", 60.4, 29.4)
    c.put("haystack", 43.0, 37.4)
    c.put("haystack", 50.6, 41.2)
    c.put("haystack", 43.6, 46.4)
    c.put("raking", 49.0, 35.6, 150)
    c.put("raking", 53.8, 47.0, 30)
    c.tree("pear", 58.4, 38.0)
    c.tree("apple_2", 59.4, 45.8)
    c.tree("maple", 57.6, 57.0, 0.95)
    c.tree("apple_1", 42.0, 57.8)
    c.tree("plum", 49.0, 56.4)
    d.fence("wattle", (37.5, 81.0), (37.5, 144.0), out=LOWER_LEFT)
    d.fence("rails", (63.0, 81.0), (63.0, 144.0), out=LOWER_LEFT)
    d.fence("rails", (9.0, 144.0), (63.0, 144.0), (18.0, 43.0), out=LOWER_RIGHT)
    d.fence("rails", (9.0, 81.0), (9.0, 144.0), out=LOWER_LEFT)

    # The corner at the crossing is everybody's: an old lime with a bench, the pump and geese.
    d.tree("lime_tall", 67.6, 92.0, 1.0)
    d.put("round_bench", 67.6, 92.0, LOWER_LEFT)
    d.put("pump", 69.4, 84.6, LOWER_LEFT)
    d.put("milkmaid", 71.4, 86.0, 200)
    d.put("goose_girl", 67.4, 103.0, 100)
    d.path((71.6, 80.0), (69.6, 85.0), (67.8, 91.0))
    d.tree("hazel", 66.0, 112.0)
    d.tree("shrub", 68.6, 116.4)
    d.put("sheep_at_grass", 68.0, 124.0, 80)
    d.tree("birch", 67.4, 137.0, 0.95)
    d.tree("birch", 68.8, 131.4, 0.8)

    # On the right: a croft with a big garden and two behind it that look to the lane across.
    c = Croft(d, UPPER_LEFT, 81.0, 81.0, 112.5, 63.0)
    c.house("house", 89.6, "rails")
    c.yard((96.0, 4.0), (98.4, 10.0), (95.4, 15.6), (89.0, 14.8), half=2.8)
    c.put("hen_house", 104.4, 5.2, LOWER_LEFT)
    c.put("feeding_hens", 100.6, 9.4, 330)
    c.put("hens", 99.4, 13.0, 200)
    c.put("kennel", 95.6, 2.8, LOWER_LEFT)
    c.put("barrow", 105.0, 12.6, 200)
    c.tree("lilac", 83.0, 2.0, 0.8)
    c.tree("lilac_white", 110.4, 3.0, 0.9)
    c.beds(84.2, 24.4, 8, (2, 0, 4, 1, 3, 5, 0, 7))
    c.put("digging", 95.8, 20.6, 40)
    c.put("watering", 102.4, 27.4, 200)
    c.orchard((85.6, 92.6, 99.6, 106.6), (35.4, 43.0), "cherry apple_3 plum apple_1 pear")
    c.put("skeps", 88.8, 49.2, LOWER_LEFT)
    c.put("skeps", 95.0, 50.0, LOWER_LEFT)
    c.put("goat", 102.0, 54.0, 200)
    c.put("goat", 92.4, 57.4, 60)
    c.tree("maple", 107.4, 57.0, 0.9)

    c = Croft(d, UPPER_LEFT, 81.0, 112.5, 144.0, 63.0)
    c.house("house_white", 121.0, "wattle")
    c.yard((127.4, 4.0), (129.6, 10.0), (127.0, 15.6), (120.4, 14.8), half=2.8)
    c.put("shed", 136.6, 6.0, LOWER_LEFT, look=1)
    c.put("well", 131.4, 6.0, LOWER_RIGHT)
    c.put("woodpile", 139.4, 14.0, LOWER_LEFT)
    c.tree("lilac", 114.4, 2.0, 0.8)
    c.beds(116.0, 24.4, 4, (1, 3, 0, 2))
    c.put("pumpkins", 131.6, 22.6)
    c.put("hoeing", 124.4, 28.0, 200)
    c.orchard((132.6, 139.4), (29.0, 36.0, 43.0), "apple_1 apple_2 plum")
    c.put("sheep_at_grass", 118.0, 40.0, 200)
    c.put("sheep_at_grass", 124.4, 44.4, 20)
    c.put("sheep_at_grass", 118.6, 49.4, 100)
    c.put("sheep_at_grass", 126.0, 53.4, 300)
    c.tree("willow", 138.4, 55.0, 0.85)
    c.tree("hazel", 131.4, 58.4)
    d.fence("wattle", (112.5, 81.0), (112.5, 144.0), out=LOWER_LEFT)
    d.fence("rails", (81.0, 144.0), (144.0, 144.0), (12.0, 46.0), out=LOWER_RIGHT)
    d.fence("dry_wall", (81.0, 81.0), (81.0, 144.0), (26.0,), out=LOWER_LEFT)
    d.fence("rails", (144.0, 81.0), (144.0, 144.0))

    lane_life(
        d,
        ("hay_wagon", "x", 76.5, 34.0, True),
        ("farm_cart", "x", 76.5, 118.0, False),
        ("milkmaid", "x", 76.5, 58.0, False),
        ("countrywoman", "x", 76.5, 22.0, False),
        ("boy", "x", 76.5, 47.0, True),
        ("girl", "x", 76.5, 49.0, True),
        ("mother_and_child", "x", 76.5, 99.0, True),
        ("rider", "x", 76.5, 88.0, False),
        ("shepherd", "y", 76.5, 104.0, True),
        ("farmer", "y", 76.5, 44.0, False),
        ("wheelbarrow", "y", 76.5, 28.0, True),
        ("cowherd", "x", 148.5, 40.0, True),
        ("farm_cart", "y", 4.5, 40.0, True),
        ("farmer", "x", 148.5, 110.0, False),
        ("workman", "y", 4.5, 112.0, False),
        ("goose_girl", "x", 148.5, 74.0, True),
        ("farmer", "y", 148.5, 60.0, True),
    )
    return d


def village_round_a_green() -> District:
    """A village round its green: a pond with ducks under a willow, an old oak with a bench round it, geese and children, and the
    houses looking on from two sides, their gardens behind them."""
    d = District("village_green", 23)
    d.lanes(d.every_edge())
    _green(d)

    # On the left, their doors to the green.
    c = Croft(d, LOWER_RIGHT, 72.0, 9.0, 40.5, 63.0)
    c.house("house_yellow", 31.0, "pickets")
    c.yard((24.4, 3.5), (22.6, 9.0), (22.0, 15.0), (31.0, 14.6), half=2.6)
    c.put("shed", 17.6, 8.0, LOWER_RIGHT, look=0)
    c.put("border", 23.4, 1.6, LOWER_RIGHT, worn=False, look=3)
    c.put("round_bed", 13.0, 4.6, worn=False)
    c.put("village_bench", 27.0, 1.6, LOWER_RIGHT, worn=False)
    c.put("washing", 24.0, 13.0, 90)
    c.put("hanging_out", 26.0, 11.6, 270)
    c.tree("lilac", 38.6, 2.0, 0.85)
    c.tree("lilac_white", 10.9, 8.6, 0.85)
    c.beds(12.0, 22.6, 5, (0, 2, 1, 5, 3))
    c.put("watering", 21.9, 26.0, 200)
    c.put("cold_frame", 31.0, 21.0, LOWER_LEFT)
    c.put("scarecrow", 36.4, 23.6, VIEWER)
    c.orchard((13.0, 20.0, 27.0, 34.4), (33.4, 40.8), "apple_1 pear apple_2 cherry plum")
    c.put("ladder", 23.8, 37.0)
    c.put("picking", 24.8, 35.2, 40)
    c.put("skeps", 16.4, 47.6, LOWER_RIGHT)
    c.put("skeps", 22.4, 48.4, LOWER_RIGHT)
    c.put("goat", 31.0, 52.0, 200)
    c.tree("birch", 13.4, 58.0, 0.95)
    c.tree("birch", 19.0, 60.0, 0.8)
    c.tree("maple", 35.6, 57.6, 0.9)

    c = Croft(d, LOWER_RIGHT, 72.0, 40.5, 72.0, 63.0)
    c.house("house_blue", 63.4, "wattle")
    c.yard((56.6, 3.5), (54.6, 9.0), (54.0, 15.0), (63.0, 14.6), half=3.0)
    c.put("well", 50.0, 6.6, LOWER_RIGHT)
    c.put("hen_house", 45.0, 7.4, LOWER_RIGHT)
    c.put("feeding_hens", 53.6, 10.0, 160)
    c.put("hens", 56.0, 5.4, 20)
    c.put("woodpile", 48.4, 14.6, LOWER_RIGHT)
    c.put("privy", 43.2, 15.4, LOWER_RIGHT)
    c.tree("lilac_white", 70.2, 2.0, 0.85)
    c.tree("shrub", 46.6, 1.8)
    c.beds(44.4, 24.0, 4, (4, 0, 7, 2))
    c.put("pumpkins", 60.0, 22.4)
    c.put("barrow", 58.6, 27.0, 200)
    c.orchard((44.6, 51.6, 58.6, 66.0), (34.6, 42.0), "plum apple_3 apple_1 cherry")
    c.put("cow_at_grass", 48.0, 51.4, 200)
    c.put("cow_at_grass", 55.0, 55.0, 330)
    c.put("cow_at_grass", 62.0, 51.0, 100)
    c.put("trough", 44.6, 57.6, LOWER_LEFT)
    c.tree("lime_tall", 67.0, 57.6, 0.85)
    d.fence("wattle", (40.5, 72.0), (40.5, 9.0), out=LOWER_LEFT)
    d.fence("rails", (9.0, 9.0), (72.0, 9.0), (16.0, 47.0))
    d.fence("rails", (9.0, 9.0), (9.0, 72.0), out=LOWER_LEFT)
    d.fence("rails", (72.0, 9.0), (72.0, 72.0), (24.0,))

    # On the right, their doors to the green and the light.
    c = Croft(d, LOWER_LEFT, 81.0, 81.0, 102.0, 63.0)
    c.house("house_ochre", 88.4, "wattle")
    c.yard((94.0, 4.0), (96.6, 9.0), (96.0, 15.0), (89.0, 14.8), half=2.6)
    c.put("shed", 98.4, 6.4, LOWER_LEFT, look=1)
    c.put("water_butt", 94.6, 8.6)
    c.tree("lilac", 82.8, 2.0, 0.85)
    c.beds(85.0, 24.0, 4, (1, 0, 3, 2))
    c.put("hoeing", 93.4, 28.0, 100)
    c.orchard((85.0, 91.6, 98.4), (34.6, 41.6), "apple_2 apple_1 pear")
    c.put("haystack", 88.0, 52.0)
    c.put("haystack", 95.4, 55.0)
    c.put("raking", 93.0, 48.6, 150)

    c = Croft(d, LOWER_LEFT, 81.0, 102.0, 123.0, 63.0)
    c.house("house_white", 109.4, "pickets")
    c.yard((115.0, 4.0), (117.4, 9.0), (117.0, 15.0), (110.0, 14.8), half=2.4)
    c.put("border", 116.6, 1.6, LOWER_LEFT, worn=False, look=1)
    c.put("on_a_bench", 113.8, 5.6, LOWER_LEFT)
    c.put("washing", 118.6, 11.4, 180)
    c.put("hanging_out", 116.8, 10.0, 0)
    c.tree("lilac_white", 103.8, 2.0, 0.85)
    c.beds(106.0, 24.0, 4, (5, 4, 0, 7))
    c.put("planting", 117.6, 20.6, 100)
    c.put("round_bed", 119.4, 24.8, worn=False)
    c.orchard((106.0, 112.6, 119.4), (34.6, 41.6), "cherry plum apple_3")
    c.put("skeps", 108.4, 48.6, LOWER_LEFT)
    c.put("sheep_at_grass", 108.0, 55.4, 200)
    c.put("sheep_at_grass", 115.0, 52.4, 60)
    c.tree("hazel", 120.6, 58.0)

    c = Croft(d, LOWER_LEFT, 81.0, 123.0, 144.0, 63.0)
    c.house("house_2", 130.4, "rails")
    c.yard((136.0, 4.0), (138.4, 9.0), (138.0, 15.0), (131.0, 14.8), half=2.6)
    c.put("pump", 137.6, 3.6, LOWER_LEFT)
    c.put("sty", 139.6, 9.4, LOWER_LEFT)
    c.put("woodpile", 141.4, 16.8, LOWER_LEFT)
    c.put("chopping_block", 137.0, 14.0)
    c.put("chopping", 135.4, 13.2, 80)
    c.tree("lilac", 124.8, 2.0, 0.85)
    c.beds(127.0, 24.0, 5, (2, 3, 0, 1, 5))
    c.put("scarecrow", 138.6, 20.0, VIEWER)
    c.orchard((127.4, 134.0, 140.4), (34.6, 41.6), "apple_1 apple_3 plum pear")
    c.put("cow_at_grass", 129.4, 52.0, 200)
    c.put("cow_at_grass", 135.6, 56.4, 20)
    c.tree("maple", 139.0, 58.0, 0.85)
    d.fence("rails", (81.0, 102.0), (144.0, 102.0), out=LOWER_RIGHT)
    d.fence("wattle", (81.0, 123.0), (144.0, 123.0), out=LOWER_RIGHT)
    d.fence("rails", (81.0, 144.0), (144.0, 144.0), (8.0,), out=LOWER_RIGHT)
    d.fence("rails", (81.0, 81.0), (144.0, 81.0), (46.0,), out=UPPER_LEFT)
    d.fence("rails", (144.0, 81.0), (144.0, 144.0), (11.0, 53.0))

    # At the top a big farm on its own: its yard towards the crossing, hay and an orchard behind.
    c = Croft(d, LOWER_RIGHT, 72.0, 81.0, 144.0, 63.0)
    c.house("house", 110.0, "dry_wall")
    c.yard((103.0, 3.5), (99.0, 9.0), (96.0, 14.0), (104.0, 17.0), (111.0, 15.0), half=3.6)
    c.put("shed", 91.0, 5.4, LOWER_RIGHT, look=0)
    c.put("shed", 91.0, 14.6, LOWER_RIGHT, look=2)
    c.put("well", 100.0, 7.4, LOWER_RIGHT)
    c.put("sty", 97.0, 18.6, LOWER_RIGHT)
    c.put("hen_house", 86.0, 10.0, LOWER_RIGHT)
    c.put("hens", 96.0, 10.4, 200)
    c.put("feeding_hens", 98.4, 13.0, 200)
    c.put("woodpile", 103.4, 18.8, LOWER_RIGHT)
    c.put("village_bench", 113.4, 1.6, LOWER_RIGHT, worn=False)
    c.tree("lime_tall", 84.6, 4.6, 0.85)
    c.tree("lilac", 116.4, 2.0, 0.85)
    c.beds(121.0, 8.0, 7, (0, 1, 3, 2, 4, 5, 7))
    c.put("hoeing", 126.0, 12.6, 30)
    c.put("watering", 135.8, 6.0, 200)
    c.beds(121.0, 19.6, 7, (3, 0, 2, 5, 1, 0, 4))
    c.put("scarecrow", 140.4, 14.0, VIEWER)
    c.orchard(
        (86.0, 93.0, 100.0, 107.0, 114.0),
        (30.0, 37.4, 44.8),
        "apple_1 apple_2 pear apple_3 plum cherry",
    )
    c.put("ladder", 96.6, 34.0)
    c.put("picking", 97.8, 32.2, 40)
    c.put("fruit_basket", 95.4, 32.0)
    c.put("haystack", 124.0, 34.0)
    c.put("haystack", 132.0, 37.6)
    c.put("haystack", 139.0, 33.4)
    c.put("haystack", 126.0, 43.4)
    c.put("raking", 131.0, 44.6, 60)
    c.put("sheep_at_grass", 90.0, 55.0, 200)
    c.put("sheep_at_grass", 98.0, 52.0, 60)
    c.put("sheep_at_grass", 105.0, 56.4, 120)
    c.put("shepherd", 110.4, 53.0, 200)
    c.tree("oak", 135.6, 55.0, 0.85)
    c.tree("hazel", 118.0, 57.0)
    d.fence("rails", (118.0, 72.0), (118.0, 9.0), (28.0,), out=LOWER_LEFT)
    d.fence("rails", (81.0, 9.0), (144.0, 9.0), (15.0, 47.0))
    d.fence("dry_wall", (81.0, 9.0), (81.0, 72.0), (30.0,), out=LOWER_LEFT)
    d.fence("rails", (144.0, 9.0), (144.0, 72.0))

    lane_life(
        d,
        ("farm_cart", "x", 76.5, 30.0, True),
        ("milkmaid", "x", 76.5, 52.0, False),
        ("mother_and_child", "x", 76.5, 63.0, True),
        ("hay_wagon", "y", 76.5, 116.0, False),
        ("countrywoman", "y", 76.5, 100.0, True),
        ("boy", "y", 76.5, 126.0, True),
        ("cowherd", "x", 76.5, 118.0, False),
        ("rider", "x", 76.5, 87.0, True),
        ("farmer", "y", 4.5, 50.0, True),
        ("shepherd", "x", 148.5, 58.0, True),
        ("farmer", "x", 148.5, 118.0, False),
        ("wheelbarrow", "y", 76.5, 40.0, True),
        ("farm_cart", "y", 148.5, 70.0, True),
        ("workman", "y", 4.5, 120.0, False),
    )
    return d


def _green(d: District) -> None:
    """The green, open to the lanes round it: the pond in its middle, trees at its edges and what the village does there."""
    pond = (38.0, 113.0)
    ring = d.pond(pond, (12.0, 7.6), 20)
    d.put("jetty", 49.6, 113.4, LOWER_LEFT, worn=False)
    d.put("at_the_wash", 45.6, 104.4, 130)
    d.put("washing", 52.6, 101.0, LOWER_LEFT)
    for k, name in (
        (3, "reeds"),
        (5, "reeds"),
        (13, "reeds"),
        (15, "reeds"),
        (24, "reeds"),
        (26, "reeds"),
        (27, "reeds"),
    ):
        x, y = ring[k]
        d.put(name, x, y, stray=0.3)
    for x, y in ((36.0, 111.0), (41.0, 114.6), (32.6, 115.0)):
        d.put("ducks", x, y, stray=0.5)
    d.tree("willow", 27.6, 103.6, 1.05)
    d.tree("willow", 22.4, 121.0, 0.85)
    d.tree("hazel shrub", 27.0, 125.6)
    d.tree("shrub", 43.4, 125.0)
    # The oak everybody meets under, its bench round it, the well close by.
    d.tree("oak", 56.0, 90.6, 1.0)
    d.put("round_bench", 55.8, 90.8, LOWER_LEFT)
    d.ground.disc("earth", (55.6, 91.0), 3.0)
    d.put("well", 64.6, 87.4, LOWER_LEFT)
    d.put("milkmaid", 62.6, 89.4, 330)
    d.put("countrywoman", 66.0, 89.8, 250)
    d.put("swing", 62.0, 104.0, LOWER_LEFT)
    d.put("girl", 59.6, 106.4, 320)
    d.put("goose_girl", 50.0, 121.4, 200)
    d.put("goat", 63.0, 120.0, 200)
    d.put("goat", 58.0, 127.6, 100)
    d.put("sheep_at_grass", 36.0, 132.4, 200)
    d.put("sheep_at_grass", 46.0, 135.4, 20)
    d.put("sheep_at_grass", 27.4, 136.0, 100)
    d.put("shepherd", 41.0, 137.6, 210)
    d.put("village_bench", 40.4, 101.2, 90)
    d.put("on_a_bench", 34.6, 100.6, 90)
    d.put("boy", 47.6, 98.0, 110)
    d.put("hens", 19.0, 91.6, 40)
    for x, y, kind, size in (
        (13.6, 86.0, "lime_tall", 0.9),
        (24.0, 87.4, "maple", 0.9),
        (12.8, 98.6, "chestnut", 0.85),
        (13.6, 134.0, "birch", 1.0),
        (18.4, 138.6, "birch", 0.85),
        (66.0, 137.4, "maple", 0.95),
        (68.4, 113.0, "hazel", 1.0),
        (54.4, 139.6, "hazel", 0.9),
        (36.6, 88.2, "hazel", 0.9),
        (69.0, 97.0, "lilac", 0.9),
    ):
        d.tree(kind, x, y, size)
    # Paths worn across it from corner to corner.
    d.path((75.6, 77.4), (66.0, 86.0), (59.6, 94.0), (52.0, 100.0), (47.0, 103.4), half=0.6)
    d.path((52.0, 100.0), (55.0, 110.0), (56.4, 122.0), (62.0, 134.0), (72.6, 148.0), half=0.5)
    d.path((47.0, 103.4), (34.0, 101.6), (21.0, 98.0), (5.0, 88.0), half=0.5)
