"""What goes along the roads of towns and villages (railroads.ui.pixel.town_roads) and stands beside
them, from the sprites of railroads.ui.pixel.art.street_life: by what each road is surfaced with
(railroads.ui.pixel.road_surfaces), so by how many people live round it, and by the age of the
streets (Streets.age).

On a dirt track a cart goes now and then, its wheels in the ruts, and people walk on the verge. A
lane of setts is busier, and along streets with pavements, setts or asphalt, carriages or cars
stand at the kerbs and drive in the lanes, people walk on the pavements and a lamp stands halfway
along. Which of them come along which roads in which ages, and how often each beside the others,
is in DRIVING, WAITING and WALKING.

Whether anything stands at a spot comes from a random number of the road's ends, which keeps it
where it stands while the town round it changes. What it is, and in which of its looks, comes from
where the road lies, so that roads near one another differ (_Roads.mix), and nothing comes twice
along one road (_Placed.once). Everything is worked out for all the roads at once, as a big map has
thousands."""

import math
from collections.abc import Mapping
from dataclasses import dataclass, field

import numpy as np
import numpy.typing as npt

from railroads.sim.grids import FloatArray, IntArray
from railroads.ui.pixel.art.lit_scene import CELL_METRES
from railroads.ui.pixel.art.street_life import (
    FACINGS,
    PASSERS,
    SIDES,
    light_name,
    passer_name,
    road_heading,
)
from railroads.ui.pixel.ground_palette import ASPHALT_HALF, KERB_WIDE, PAVEMENT, ROAD_METRES
from railroads.ui.pixel.noise import table_hash
from railroads.ui.pixel.road_surfaces import ASPHALT, DIRT, SETTS, STREET, Streets, corner_keys
from railroads.ui.pixel.sheet import SpriteSheet

type BoolArray = npt.NDArray[np.bool_]


@dataclass(frozen=True)
class Comes:
    """That something of PASSERS comes along roads of some surfaces in some ages of the streets,
    the first and the last of them, and how often beside what else does."""

    kind: str
    roads: tuple[int, ...]
    ages: tuple[int, int]
    often: float = 1.0


TOWN = (STREET, ASPHALT)
PAVED = (SETTS, STREET, ASPHALT)
ANY = (DIRT, SETTS, STREET, ASPHALT)
DRIVING = (
    # What horses draw, and what walks along the road.
    Comes("hay_wagon", (DIRT,), (0, 3), 1.4),
    Comes("hay_wagon", (SETTS,), (0, 2), 0.5),
    Comes("farm_cart", (DIRT,), (0, 2), 2.4),
    Comes("farm_cart", (SETTS,), (0, 2), 1.0),
    Comes("farm_cart", (DIRT, SETTS), (3, 3), 1.2),
    Comes("handcart", (DIRT, SETTS), (0, 2), 0.8),
    Comes("handcart", (STREET,), (0, 1), 0.4),
    Comes("goose_girl", (DIRT,), (0, 3), 1.2),
    Comes("shepherd", (DIRT,), (0, 4), 1.0),
    Comes("cowherd", (DIRT,), (0, 4), 1.0),
    Comes("living_wagon", (DIRT, SETTS), (0, 3), 0.4),
    Comes("mail_coach", (DIRT, SETTS), (0, 1), 0.8),
    Comes("rider", (DIRT, SETTS), (0, 2), 0.8),
    Comes("rider", (STREET,), (0, 1), 0.5),
    Comes("gig", (DIRT, SETTS, STREET), (0, 2), 0.8),
    Comes("dray", (SETTS, STREET), (0, 2)),
    Comes("coal_cart", (SETTS, STREET), (0, 3), 0.7),
    Comes("landau", (SETTS, STREET), (0, 1)),
    Comes("hansom", (STREET,), (0, 1), 2.0),
    Comes("omnibus", (STREET,), (0, 0), 2.0),
    Comes("brougham", (SETTS, STREET), (1, 2)),
    Comes("garden_seat", (STREET,), (1, 1), 2.2),
    Comes("tradesmans_van", (SETTS, STREET), (1, 2), 1.2),
    Comes("milk_float", (DIRT, SETTS), (1, 3), 0.7),
    Comes("milk_float", (STREET,), (1, 2), 0.5),
    Comes("fire_engine", (SETTS, STREET), (1, 2), 0.3),
    # What goes on two wheels.
    Comes("high_wheeler", PAVED, (1, 1), 0.5),
    Comes("safety", ANY, (1, 2), 0.7),
    Comes("errand_boy", PAVED, (2, 4), 0.6),
    Comes("sidecar", ANY, (2, 3), 0.5),
    Comes("cyclist", (DIRT, SETTS), (3, 4), 1.3),
    Comes("cyclist", TOWN, (3, 4), 0.7),
    Comes("cyclist", ANY, (5, 5), 0.6),
    Comes("scooter", ANY, (4, 4), 0.8),
    Comes("scooter", ANY, (5, 6), 0.3),
    Comes("bmx", ANY, (5, 6), 0.5),
    Comes("racer", ANY, (5, 5), 0.3),
    Comes("racer", ANY, (6, 6), 0.6),
    Comes("cargo_bike", PAVED, (6, 6), 0.6),
    Comes("courier", TOWN, (6, 6), 0.8),
    Comes("electric_scooter", PAVED, (6, 6), 0.8),
    # Motors of the 1900s to 20s.
    Comes("tourer", (DIRT,), (2, 2), 0.6),
    Comes("tourer", PAVED, (2, 2), 1.4),
    Comes("upright_saloon", PAVED, (2, 2), 1.6),
    Comes("motor_cab", TOWN, (2, 2), 1.4),
    Comes("old_lorry", (DIRT,), (2, 2), 0.6),
    Comes("old_lorry", PAVED, (2, 2)),
    Comes("open_top", TOWN, (2, 2), 2.0),
    # Of the 1930s to early 50s.
    Comes("streamliner", PAVED, (3, 3), 1.8),
    Comes("roundback", ANY, (3, 4), 1.2),
    Comes("high_cab", TOWN, (3, 4)),
    Comes("pickup", (DIRT,), (3, 4), 1.2),
    Comes("pickup", (SETTS,), (3, 4), 0.6),
    Comes("lorry", ANY, (3, 4), 0.8),
    Comes("corrugated_van", PAVED, (3, 4), 0.8),
    Comes("coach", (DIRT, SETTS), (3, 4), 0.8),
    Comes("coach", TOWN, (3, 4), 0.5),
    # Of the late 1950s and 60s.
    Comes("tractor", (DIRT,), (3, 3), 1.2),
    Comes("tractor", (DIRT,), (4, 4), 2.6),
    Comes("tractor", (SETTS,), (4, 4), 0.6),
    Comes("small", ANY, (4, 4), 1.5),
    Comes("saloon", PAVED, (4, 4), 1.7),
    Comes("packed_saloon", PAVED, (4, 4), 0.5),
    Comes("finned", TOWN, (4, 4)),
    Comes("taxi", TOWN, (4, 4)),
    Comes("van", ANY, (4, 4)),
    Comes("decker", (STREET,), (3, 3), 1.6),
    Comes("decker", TOWN, (4, 4), 1.6),
    # Of the 1970s to 90s.
    Comes("cab_tractor", (DIRT,), (5, 5), 2.6),
    Comes("cab_tractor", (SETTS,), (5, 5), 0.5),
    Comes("cab_tractor", (DIRT,), (6, 6), 0.6),
    Comes("tiny", ANY, (5, 5), 1.3),
    Comes("hatch", ANY, (5, 5), 1.6),
    Comes("boxy", PAVED, (5, 5), 1.4),
    Comes("estate", ANY, (5, 5), 0.6),
    Comes("boxy_taxi", TOWN, (5, 5)),
    Comes("square_van", ANY, (5, 5), 0.8),
    Comes("ice_cream_van", PAVED, (5, 6), 0.15),
    Comes("box_lorry", ANY, (5, 5), 0.7),
    Comes("square_bus", (DIRT, SETTS), (5, 5), 0.8),
    Comes("square_bus", (DIRT,), (6, 6), 0.5),
    Comes("square_bus", TOWN, (5, 5), 1.6),
    # Of today.
    Comes("great_tractor", (DIRT,), (6, 6), 2.2),
    Comes("modern", ANY, (6, 6), 1.5),
    Comes("suv", ANY, (6, 6), 1.5),
    Comes("electric", PAVED, (6, 6), 1.5),
    Comes("modern_taxi", TOWN, (6, 6)),
    Comes("parcel_van", ANY, (6, 6), 0.8),
    Comes("dustcart", ANY, (6, 6), 0.5),
    Comes("low_floor", (SETTS,), (6, 6), 0.7),
    Comes("low_floor", TOWN, (6, 6), 1.7),
)
WAITING = (
    Comes("hansom", PAVED, (0, 1), 2.0),
    Comes("landau", PAVED, (0, 1)),
    Comes("gig", PAVED, (0, 1), 0.8),
    Comes("barrow", PAVED, (0, 2), 1.4),
    Comes("brougham", PAVED, (1, 2)),
    Comes("tradesmans_van", PAVED, (1, 2)),
    Comes("milk_float", PAVED, (1, 3), 0.4),
    Comes("tourer", PAVED, (2, 2), 1.6),
    Comes("upright_saloon", PAVED, (2, 2), 1.8),
    Comes("motor_cab", PAVED, (2, 2)),
    Comes("streamliner", PAVED, (3, 3), 1.8),
    Comes("roundback", PAVED, (3, 4), 1.4),
    Comes("high_cab", TOWN, (3, 4), 0.6),
    Comes("corrugated_van", PAVED, (3, 4), 0.5),
    Comes("pickup", (SETTS,), (3, 4), 0.8),
    Comes("small", PAVED, (4, 4), 2.0),
    Comes("saloon", PAVED, (4, 4), 2.4),
    Comes("finned", PAVED, (4, 4)),
    Comes("taxi", TOWN, (4, 4), 0.6),
    Comes("van", PAVED, (4, 4)),
    Comes("hatch", PAVED, (5, 5), 2.4),
    Comes("tiny", PAVED, (5, 5), 1.8),
    Comes("boxy", PAVED, (5, 5), 1.6),
    Comes("estate", PAVED, (5, 5), 0.8),
    Comes("boxy_taxi", TOWN, (5, 5), 0.5),
    Comes("square_van", PAVED, (5, 5), 0.5),
    Comes("ice_cream_van", PAVED, (5, 6), 0.1),
    Comes("modern", PAVED, (6, 6), 2.2),
    Comes("suv", PAVED, (6, 6), 2.0),
    Comes("electric", PAVED, (6, 6), 2.0),
    Comes("modern_taxi", TOWN, (6, 6), 0.5),
    Comes("parcel_van", PAVED, (6, 6), 0.4),
)
WALKING = (
    # The village's own, whatever the years.
    Comes("farmer", (DIRT,), (0, 3), 1.8),
    Comes("farmer", (DIRT,), (4, 6), 0.7),
    Comes("wheelbarrow", (DIRT, SETTS), (0, 4), 0.7),
    Comes("mother_and_child", (DIRT, SETTS), (0, 3), 0.8),
    Comes("hens", (DIRT,), (0, 6), 0.8),
    Comes("farmer", (SETTS,), (0, 2), 0.5),
    Comes("countrywoman", (DIRT,), (0, 4), 1.8),
    Comes("countrywoman", (DIRT,), (5, 6), 0.5),
    Comes("countrywoman", (SETTS,), (0, 2), 1.2),
    Comes("countrywoman", (SETTS,), (3, 4), 0.5),
    Comes("countrywoman", (STREET,), (0, 1), 0.5),
    Comes("milkmaid", (DIRT, SETTS), (0, 1), 0.8),
    # People at their work.
    Comes("workman", (DIRT,), (0, 2), 0.6),
    Comes("workman", (SETTS, STREET), (0, 2), 1.2),
    Comes("lamplighter", (STREET,), (0, 1), 0.4),
    Comes("sweep", ANY, (0, 2), 0.3),
    Comes("constable", TOWN, (0, 4), 0.4),
    Comes("postman", ANY, (1, 4), 0.5),
    Comes("newsboy", (SETTS, STREET), (1, 3), 0.6),
    Comes("sandwich_man", (STREET,), (1, 3), 0.5),
    Comes("nursemaid", (SETTS, STREET), (1, 2), 0.7),
    Comes("nuns", ANY, (1, 4), 0.3),
    Comes("mechanic", (DIRT,), (3, 4), 0.5),
    Comes("mechanic", PAVED, (3, 4)),
    # The 1850s and 60s.
    Comes("boy", (DIRT, SETTS, STREET), (0, 1), 0.8),
    Comes("girl", (DIRT, SETTS, STREET), (0, 1), 0.8),
    Comes("gentleman", (SETTS,), (0, 0), 0.8),
    Comes("lady", (SETTS,), (0, 0), 0.8),
    Comes("couple", (SETTS,), (0, 0), 0.6),
    Comes("gentleman", (STREET,), (0, 0), 1.6),
    Comes("lady", (STREET,), (0, 0), 1.6),
    Comes("couple", (STREET,), (0, 0), 1.4),
    # To the end of the century.
    Comes("stroller", (SETTS,), (1, 1), 1.3),
    Comes("belle", (SETTS,), (1, 1), 1.5),
    Comes("stroller", (STREET,), (1, 1), 2.4),
    Comes("belle", (STREET,), (1, 1), 2.6),
    Comes("dog_of_1900", (SETTS, STREET), (1, 2), 0.7),
    # To the early 1930s.
    Comes("sailor_suit", (DIRT, SETTS, STREET), (2, 2), 0.8),
    Comes("edwardian", (SETTS,), (2, 2)),
    Comes("flapper", (SETTS,), (2, 2)),
    Comes("dandy", (SETTS,), (2, 2), 1.6),
    Comes("edwardian", TOWN, (2, 2), 1.5),
    Comes("flapper", TOWN, (2, 2), 1.7),
    Comes("dandy", TOWN, (2, 2), 2.5),
    # To the early 1950s.
    Comes("in_shorts", ANY, (3, 3)),
    Comes("housewife", (DIRT,), (3, 3)),
    Comes("citizen", (SETTS,), (3, 3), 1.5),
    Comes("housewife", (SETTS,), (3, 3), 2.0),
    Comes("citizen", TOWN, (3, 3), 2.6),
    Comes("housewife", TOWN, (3, 3), 2.6),
    Comes("dog_of_1950", ANY, (3, 4), 0.6),
    Comes("pram", PAVED, (3, 4), 0.8),
    # The 1960s.
    Comes("schoolchild", ANY, (4, 4), 1.2),
    Comes("shopper", (DIRT,), (4, 4), 0.5),
    Comes("clerk", (SETTS,), (4, 4), 0.8),
    Comes("shopper", (SETTS,), (4, 4), 1.6),
    Comes("pair", (SETTS,), (4, 4), 0.8),
    Comes("clerk", TOWN, (4, 4), 2.0),
    Comes("shopper", TOWN, (4, 4), 2.2),
    Comes("pair", TOWN, (4, 4), 1.2),
    # To the end of the century, and since.
    Comes("in_denim", (DIRT,), (5, 5), 1.2),
    Comes("in_shoulder_pads", (DIRT,), (5, 5)),
    Comes("in_denim", PAVED, (5, 5), 2.4),
    Comes("in_shoulder_pads", PAVED, (5, 5), 2.4),
    Comes("jogger", ANY, (5, 6), 0.6),
    Comes("pushchair", ANY, (5, 6), 0.7),
    Comes("skater", PAVED, (5, 6), 0.5),
    Comes("dog_of_today", ANY, (5, 6), 0.8),
    Comes("millennial", (DIRT,), (6, 6)),
    Comes("today", (DIRT,), (6, 6)),
    Comes("millennial", PAVED, (6, 6), 2.4),
    Comes("today", PAVED, (6, 6), 2.6),
    Comes("with_luggage", PAVED, (6, 6), 0.7),
)
# The lamps along streets in each age: gas ones on posts of their own, and then one of LIGHTS.
LAMPS = {0: None, 1: None, 2: "swan", 3: "swan", 4: "arc", 5: "arc", 6: "slim"}
# The share of the roads of each surface something drives along, and of the rooms along their
# kerbs and the spots along their edges that are taken.
DRIVEN = {DIRT: 0.12, SETTS: 0.22, STREET: 0.34, ASPHALT: 0.40}
WAITED = {DIRT: 0.0, SETTS: 0.07, STREET: 0.16, ASPHALT: 0.45}
WALKED = {DIRT: 0.16, SETTS: 0.26, STREET: 0.42, ASPHALT: 0.42}

# Where things go across a road, in metres of buildings (lit_scene.CELL_METRES) out from its
# middle: in the lanes, on a dirt track in its middle; GAP from the kerb for what waits there; and
# on foot in the middle of the pavement, or along the edge of a road that has none.
LANE = {DIRT: 0.0, SETTS: 1.9, STREET: 2.0, ASPHALT: 2.0}
KERB = ASPHALT_HALF * CELL_METRES - KERB_WIDE * CELL_METRES / ROAD_METRES
GAP = 0.22
PATH = {
    DIRT: 2.45,
    SETTS: 3.45,
    STREET: (ASPHALT_HALF + PAVEMENT * 0.54) * CELL_METRES,
    ASPHALT: (ASPHALT_HALF + PAVEMENT * 0.54) * CELL_METRES,
}
LAMP_OUT = (ASPHALT_HALF + PAVEMENT * 0.28) * CELL_METRES
# How far from where roads meet everything keeps, and how far past its own length what drives
# keeps from what waits.
CLEAR = 5.6
APART = 0.7
# How far along a road its spots for people lie, as shares of its length, and how far either way
# of there each stands.
SPOTS = (0.24, 0.76)
STRAYS = 0.085
# How far apart what comes along two roads is picked, as a share of everything that may come
# there, for every step their middles lie apart across the map and down it, as corner_keys counts
# them, and for each spot along a road (_Roads.mix): shares found by trying, which keep the picks
# of roads within two cells of each other as unlike as they can be. And how much of a pick is
# left to chance.
APART_MIX = (0.888452, 0.585367, 0.611077)
MIX_CHANCE = 0.03
# Before a road closed for a train: how far short of it the first to come stops, how far apart those
# behind stand, how far from where roads meet the last of them keeps, and how likely each is there.
STOPS_SHORT = 1.7
QUEUE_GAP = 1.9
BEHIND_POSTS = 2.4
CORNER = 3.0
QUEUED = (0.85, 0.7, 0.5)
# What waits there: of all that drives, what reaches no more than 2.95 metres ahead of its middle,
# as a bus before a boom would hide it.
QUEUEING = tuple(one for one in DRIVING if PASSERS[one.kind].ahead <= 2.95)
# How long the rooms along a kerb are in each age, long enough for the longest that waits there.
ROOMS = {0: 10.6, 1: 10.6, 2: 9.2, 3: 8.7, 4: 8.5, 5: 7.73, 6: 7.73}


@dataclass(frozen=True)
class Stands:
    """Things along roads: the point on the map each stands at, its sprite, and how far along the
    road it reaches either way, in cells."""

    x: FloatArray
    y: FloatArray
    sprite: IntArray
    long: FloatArray


@dataclass(frozen=True)
class _Roster:
    """What comes along a road of one surface in one age, one way of being there: how often up to
    and with each, as shares, its looks, how far it reaches along and aside, in metres, and its
    sprites, by look, side and facing."""

    until: FloatArray
    looks: IntArray
    long: FloatArray
    wide: FloatArray
    sprites: IntArray


@dataclass(frozen=True)
class _Roads:
    """The roads, each as where it starts, the way it runs, how long it is, its surface, which of
    a cell's SIDES it runs along, whether it runs the way road_heading(side, 0) does, its own
    random number and where its middle lies, across the map and down it."""

    x: FloatArray
    y: FloatArray
    ux: FloatArray
    uy: FloatArray
    long: FloatArray
    kind: IntArray
    side: IntArray
    forward: BoolArray
    seed: IntArray
    middle: tuple[IntArray, IntArray]

    @classmethod
    def of(cls, table: FloatArray) -> _Roads:
        x0, y0, x1, y1 = table[:, :4].T
        length = np.hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / length, (y1 - y0) / length
        side = np.rint(np.degrees(np.arctan2(-ux, uy)) / 60).astype(np.int64) % 3
        turn = np.radians([road_heading(one, 0) for one in SIDES])[side]
        (a0, a1), (b0, b1) = corner_keys(x0, y0), corner_keys(x1, y1)
        return cls(
            x0,
            y0,
            ux,
            uy,
            length * CELL_METRES,
            table[:, 4].astype(np.int64),
            side,
            ux * np.cos(turn) + uy * np.sin(turn) > 0,
            a0 * 31 + a1 * 17 + b0 * 13 + b1 * 7,
            (a0 + b0, a1 + b1),
        )

    def roll(self, spot: int, salt: int, at: IntArray | None = None) -> FloatArray:
        """A random number from 0 to 1 for a spot along each road, or each of the roads `at`."""
        seed = self.seed if at is None else self.seed[at]
        return np.asarray(table_hash(seed, spot, salt), np.float64)

    def mix(self, spot: int, salt: int, at: IntArray) -> FloatArray:
        """A number from 0 to 1 for a spot along each of the roads `at`, far from those of the
        roads near it (APART_MIX)."""
        across, down, along = APART_MIX
        step = across * self.middle[0][at] + down * self.middle[1][at] + along * (spot + salt * 7)
        return (step + MIX_CHANCE * self.roll(spot, salt, at)) % 1.0

    def facing_of(self, road: IntArray, right: BoolArray) -> IntArray:
        """Which of FACINGS what drives along some of the roads faces, on the `right` of the way
        each runs or on its left."""
        return np.where(self.forward[road] == right, 0, 1)

    def by_surface(self, shares: Mapping[int, float], at: IntArray | None = None) -> FloatArray:
        """What `shares` gives for the surface of each road, or each of the roads `at`."""
        kind = self.kind if at is None else self.kind[at]
        return np.array([shares[one] for one in (DIRT, SETTS, STREET, ASPHALT)])[kind]


@dataclass
class _Placed:
    """Things put along `count` roads, a batch at a time: which road, how far along it and to its
    right, in metres, the sprite, and how far it reaches along; and which looks each batch brought
    along each road, so that nothing comes twice along one (once)."""

    count: int
    roads: list[IntArray] = field(default_factory=list)
    along: list[FloatArray] = field(default_factory=list)
    aside: list[FloatArray] = field(default_factory=list)
    sprite: list[IntArray] = field(default_factory=list)
    long: list[FloatArray] = field(default_factory=list)
    looks: list[IntArray] = field(default_factory=list)

    def once(self, road: IntArray, look: IntArray) -> BoolArray:
        """Which of the things that may come along roads, one a road, are not along them yet: each
        told by its look, one of its sprites."""
        new = np.ones(len(road), dtype=bool)
        for brought in self.looks:
            new &= brought[road] != look
        here = np.full(self.count, -1, dtype=np.int64)
        here[road[new]] = look[new]
        self.looks.append(here)
        return new

    def add(
        self,
        road: IntArray,
        along: FloatArray,
        aside: FloatArray,
        sprite: IntArray,
        long: FloatArray,
    ) -> None:
        self.roads.append(road)
        self.along.append(along)
        self.aside.append(aside)
        self.sprite.append(sprite)
        self.long.append(long)

    def leave(self, roads: _Roads, closed: FloatArray, queued: _Placed) -> None:
        """Takes away what stands where each road is `closed`, so far either side of its middle,
        and what stands where something of a queue does, and puts the queues there."""
        ahead = np.zeros((2, len(closed)))
        for road, along, long in zip(queued.roads, queued.along, queued.long, strict=True):
            from_middle = along - roads.long[road] / 2
            side = (from_middle > 0).astype(np.int64)
            np.maximum.at(ahead, (side, road), np.abs(from_middle) + long)
        for k, (road, along, long) in enumerate(
            zip(self.roads, self.along, self.long, strict=True)
        ):
            here = np.flatnonzero(closed[road] > 0)
            on = road[here]
            from_middle = along[here] - roads.long[on] / 2
            side = (from_middle > 0).astype(np.int64)
            taken = np.maximum(closed[on] + 0.6, ahead[side, on] + 0.3)
            gone = here[np.abs(from_middle) - long[here] <= taken]
            for part in (self.roads, self.along, self.aside, self.sprite, self.long):
                part[k] = np.delete(part[k], gone)
        for mine, theirs in (
            (self.roads, queued.roads),
            (self.along, queued.along),
            (self.aside, queued.aside),
            (self.sprite, queued.sprite),
            (self.long, queued.long),
        ):
            mine += theirs


def along_roads(
    table: FloatArray, streets: Streets, sheet: SpriteSheet, closed: FloatArray | None = None
) -> Stands:
    """Everything along the roads of a road table (railroads.ui.pixel.ground.Ground.road_table),
    were nothing in its way. `closed` tells how far either side of the middle of each road it is
    closed for a train, in metres, and nought for a road that is not: nothing stands within there,
    and what comes to it queues before it."""
    roads = _Roads.of(table)
    placed = _Placed(len(roads.seed))
    queued = None
    if closed is not None:
        queued = _queue(roads, streets.age, sheet, closed)
        # Nothing else along a road looks like what queues there.
        placed.looks += queued.looks
    driven = _drive(roads, streets.age, sheet, placed)
    _wait(roads, streets.age, sheet, placed, driven)
    _walk(roads, streets.age, sheet, placed)
    _light(roads, streets.age, sheet, placed)
    if closed is not None and queued is not None:
        placed.leave(roads, closed, queued)
    which, sprite = (
        np.concatenate(part).astype(np.int64) for part in (placed.roads, placed.sprite)
    )
    along, aside = (np.concatenate(part) / CELL_METRES for part in (placed.along, placed.aside))
    ux, uy = roads.ux[which], roads.uy[which]
    return Stands(
        roads.x[which] + ux * along - uy * aside,
        roads.y[which] + uy * along + ux * aside,
        sprite,
        np.concatenate(placed.long) / CELL_METRES,
    )


def _queue(roads: _Roads, age: int, sheet: SpriteSheet, closed: FloatArray) -> _Placed:
    """What waits before roads closed for a train, on both sides of the track: one behind another in
    the lane that comes to it, and people on foot beside them."""
    placed = _Placed(len(roads.seed))
    every = np.flatnonzero(closed > 0)
    front = np.zeros(len(closed))
    for number, side in enumerate((1.0, -1.0)):
        right = side < 0
        front[every], behind = closed[every] + STOPS_SHORT, every
        for turn, share in enumerate(QUEUED):
            spot = 41 + number * 4 + turn
            at = behind[roads.roll(spot, 703, behind) < share]
            road, sprites, long, _ = _pick(roads, at, QUEUEING, age, sheet, spot, 642)
            room = roads.long[road] / 2 - CORNER - front[road]
            fits = np.flatnonzero(2 * long <= room)
            fits = fits[placed.once(road[fits], sprites[fits, 0, 0])]
            on = road[fits]
            facing = roads.facing_of(on, np.full(len(on), right))
            sprite = sprites[fits, roads.side[on], facing]
            along = roads.long[on] / 2 + side * (front[on] + long[fits])
            lane = roads.by_surface(LANE, on) * (1.0 if right else -1.0)
            placed.add(on, along, lane, sprite, long[fits])
            front[on] += 2 * long[fits] + QUEUE_GAP
            # Nobody stands behind a gap in the queue.
            behind = np.sort(on)
        for beside, share in ((1.0, 0.55), (-1.0, 0.35)):
            spot = 61 + number * 2 + (beside > 0)
            at = every[roads.roll(spot, 643, every) < share]
            road, sprites, long, _ = _pick(roads, at, WALKING, age, sheet, spot, 644)
            fits = np.flatnonzero(placed.once(road, sprites[:, 0, 0]))
            on = road[fits]
            facing = roads.facing_of(on, np.full(len(on), right))
            sprite = sprites[fits, roads.side[on], facing]
            # On the side of the lane coming to the track they keep behind what closes it.
            back = BEHIND_POSTS if beside == (1.0 if right else -1.0) else 0.5
            along = roads.long[on] / 2 + side * (closed[on] + back + long[fits])
            path = roads.by_surface(PATH, on) * beside
            placed.add(on, along, path, sprite, long[fits])
    return placed


def _pick(
    roads: _Roads,
    at: IntArray,
    who: tuple[Comes, ...],
    age: int,
    sheet: SpriteSheet,
    spot: int,
    salt: int,
) -> tuple[IntArray, IntArray, FloatArray, FloatArray]:
    """What comes along each of the roads `at` at a spot, of `who` comes along roads like it: the
    roads something does come along, its sprites by side and facing, and how far it reaches along
    and aside."""
    which, found, long, wide = [], [], [], []
    rolls = roads.mix(spot, salt, at)
    for kind in (DIRT, SETTS, STREET, ASPHALT):
        here = np.flatnonzero(roads.kind[at] == kind)
        roster = _roster(sheet, who, kind, age)
        if roster is None or not len(here):
            continue
        one = np.searchsorted(roster.until, rolls[here], side="right")
        # Its look goes by where in its share the pick fell, so it is as far from those near it.
        first = np.append(0.0, roster.until)[one]
        share = (rolls[here] - first) / (roster.until[one] - first)
        look = np.minimum((share * roster.looks[one]).astype(np.int64), roster.looks[one] - 1)
        which.append(at[here])
        found.append(roster.sprites[one, look])
        long.append(roster.long[one])
        wide.append(roster.wide[one])
    if not which:
        nothing = np.zeros((0, len(SIDES), len(FACINGS)), dtype=np.int64)
        return np.zeros(0, dtype=np.int64), nothing, np.zeros(0), np.zeros(0)
    return tuple(np.concatenate(part) for part in (which, found, long, wide))


def _drive(
    roads: _Roads, age: int, sheet: SpriteSheet, placed: _Placed
) -> tuple[FloatArray, FloatArray, FloatArray]:
    """Puts something driving along some of the roads; returns for every road how far along it is,
    how far it reaches and on which side it drives: 1 on the right of the way the road runs, -1 on
    the left and 0 for nothing."""
    count = len(roads.seed)
    at = np.flatnonzero(roads.roll(0, 601) < roads.by_surface(DRIVEN))
    road, sprites, long, _ = _pick(roads, at, DRIVING, age, sheet, 0, 602)
    right = roads.roll(0, 604, road) < 0.5
    room = np.maximum(roads.long[road] - 2 * (CLEAR + long), 0.0)
    along = CLEAR + long + room * roads.roll(0, 605, road)
    fits = np.flatnonzero(roads.long[road] >= 2 * (CLEAR + long))
    fits = fits[placed.once(road[fits], sprites[fits, 0, 0])]
    lane = roads.by_surface(LANE, road)
    sprite = sprites[np.arange(len(road)), roads.side[road], roads.facing_of(road, right)]
    side = np.where(right, 1.0, -1.0)
    placed.add(road[fits], along[fits], (lane * side)[fits], sprite[fits], long[fits])
    spot, reach, way = np.zeros(count), np.zeros(count), np.zeros(count)
    spot[road[fits]], reach[road[fits]], way[road[fits]] = along[fits], long[fits], side[fits]
    return spot, reach, way


def _wait(
    roads: _Roads,
    age: int,
    sheet: SpriteSheet,
    placed: _Placed,
    driven: tuple[FloatArray, FloatArray, FloatArray],
) -> None:
    """Puts what waits along the kerbs, in rooms as long as ROOMS either side, where nothing
    drives past."""
    size, taken = ROOMS[age], roads.by_surface(WAITED)
    rooms = math.floor((float(roads.long.max(initial=0.0)) - 2 * CLEAR) / size)
    spot, reach, way = driven
    for room in range(max(rooms, 0)):
        for number, side in enumerate((1.0, -1.0)):
            place = 1 + room * 2 + number
            at = np.flatnonzero(roads.roll(place, 611) < taken)
            road, sprites, long, wide = _pick(roads, at, WAITING, age, sheet, place, 612)
            count = np.floor((roads.long[road] - 2 * CLEAR) / size)
            start = (roads.long[road] - count * size) / 2
            slack = np.maximum(size / 2 - long - APART / 2, 0.0)
            along = start + (room + 0.5) * size + slack * (2 * roads.roll(place, 614, road) - 1)
            clear = (room < count) & (
                (way[road] != side) | (np.abs(along - spot[road]) > long + reach[road] + APART)
            )
            fits = np.flatnonzero(clear)
            fits = fits[placed.once(road[fits], sprites[fits, 0, 0])]
            right = np.full(len(road), side > 0)
            sprite = sprites[np.arange(len(road)), roads.side[road], roads.facing_of(road, right)]
            aside = (KERB - GAP - wide) * side
            placed.add(road[fits], along[fits], aside[fits], sprite[fits], long[fits])


def _walk(roads: _Roads, age: int, sheet: SpriteSheet, placed: _Placed) -> None:
    """Puts people on foot along both sides of the roads, going either way."""
    taken = roads.by_surface(WALKED)
    for number, share in enumerate(SPOTS):
        for other, side in enumerate((1.0, -1.0)):
            place = 101 + number * 2 + other
            at = np.flatnonzero(roads.roll(place, 621) < taken)
            road, sprites, _, _ = _pick(roads, at, WALKING, age, sheet, place, 622)
            strays = STRAYS * (2 * roads.roll(place, 624, road) - 1)
            along = roads.long[road] * (share + strays)
            facing = (roads.roll(place, 625, road) < 0.5).astype(np.int64)
            sprite = sprites[np.arange(len(road)), roads.side[road], facing]
            aside = roads.by_surface(PATH, road) * side
            fits = placed.once(road, sprites[:, 0, 0])
            placed.add(road[fits], along[fits], aside[fits], sprite[fits], np.zeros(fits.sum()))


def _light(roads: _Roads, age: int, sheet: SpriteSheet, placed: _Placed) -> None:
    """Puts a lamp on the pavement halfway along every street."""
    road = np.flatnonzero((roads.kind == STREET) | (roads.kind == ASPHALT))
    right = roads.roll(0, 631, road) < 0.5
    kind = LAMPS[age]
    if kind is None:
        sprite = np.full(len(road), sheet.index("street_lamp"))
    else:
        lights = np.array([sheet.index(light_name(kind, way)) for way in range(6)])
        # Its arm reaches across the road from its side: a quarter turn on from the way it runs
        # for a lamp on the left, and a quarter back for one on the right.
        runs = np.degrees(np.arctan2(roads.uy[road], roads.ux[road])) + np.where(right, -90, 90)
        sprite = lights[np.rint(runs / 60).astype(np.int64) % 6]
    aside = np.where(right, LAMP_OUT, -LAMP_OUT)
    placed.add(road, roads.long[road] / 2, aside, sprite, np.zeros(len(road)))


def _roster(sheet: SpriteSheet, who: tuple[Comes, ...], road: int, age: int) -> _Roster | None:
    """What of `who` comes along roads of one surface in an age, or None if nothing does: the same
    every time, so it is kept with the sheet its sprites are on."""
    kept: dict[tuple[int, int, int], _Roster | None] = sheet.__dict__.setdefault("_rosters", {})
    key = (id(who), road, age)
    if key not in kept:
        kept[key] = _made_roster(sheet, who, road, age)
    return kept[key]


def _made_roster(sheet: SpriteSheet, who: tuple[Comes, ...], road: int, age: int) -> _Roster | None:
    coming = [one for one in who if road in one.roads and one.ages[0] <= age <= one.ages[1]]
    if not coming:
        return None
    often = np.array([one.often for one in coming])
    until = np.cumsum(often) / often.sum()
    until[-1] = 1.0
    passers = [PASSERS[one.kind] for one in coming]
    looks = [one.looks for one in passers]
    sprites = np.zeros((len(coming), max(looks), len(SIDES), len(FACINGS)), dtype=np.int64)
    for k, one in enumerate(coming):
        for look, side, way in np.ndindex(looks[k], len(SIDES), len(FACINGS)):
            sprites[k, look, side, way] = sheet.index(passer_name(one.kind, look, side, way))
    return _Roster(
        until,
        np.array(looks),
        np.array([one.ahead for one in passers]),
        np.array([one.aside for one in passers]),
        sprites,
    )
