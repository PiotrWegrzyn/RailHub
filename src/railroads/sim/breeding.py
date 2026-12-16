"""How likely each ladder's buildings are to breed: BREEDING_TIMES its base pull, and what draws
them and keeps them away near and a little further (DRAWN_BY, FAR, ALSO_DRAWN_BY)."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from math import log2
from types import MappingProxyType

from railroads.sim.constructions import (
    MERGED,
    BuildingKind,
)
from railroads.sim.ladder_types import Ladder
from railroads.sim.ladders import (
    CHANCE_UNIT,
    HEAVY_INDUSTRY,
    GrowthRule,
)
from railroads.sim.points import Points

# How many times its base chance each served point of a ladder's own kind in a cell adds there,
# unless the ladder gives its own (railroads.sim.ladder_types.Ladder).
BREEDING_TIMES = 4.0


# In a cell, each served point of a works' own kind counts SERVED_OWN_TIMES towards its breeding and
# each of the rest of industry SERVED_CATEGORY_SHARE, so a served sawmill breeds sawmills, not
# brickworks.
SERVED_OWN_TIMES = 10.0
SERVED_CATEGORY_SHARE = 0.1

# Works that merge into big and mega ones breed alike, whatever points they give: each satisfied
# one of their kind in a cell, a big one counting as the works it merged from, adds WORKS_PULL
# (in CHANCE_UNITs) times the square of its satisfaction, so that a single works kept 80%
# satisfied from 1850 grows into a mega one by about 2040 where nothing keeps it away.
WORKS_PULL = 20_800.0
# Sawmills don't merge, but breed as those works do and twice as fast, a satisfied one bringing
# another about every 25 years, as planks go into so much.
SAWMILLS_PULL = 2 * WORKS_PULL
# Clay and sand pits: one all of whose clay or sand goes brings another by the water near it about
# every 20 years, three times as often as a bakery, so that they come up where their stone is
# fetched and the works wanting it can be fed. Only their own kind satisfied breeds them, no other
# mine.
PITS = frozenset({BuildingKind.CLAY_PIT, BuildingKind.SAND_PIT})
PITS_PULL = 50_000.0
# Heavy industry is kept away by the people beside it (DRAWN_BY), so it breeds as much more
# strongly as EDGE_OF_TOWN people beside it take off, and grows as fast at the edge of a town.
EDGE_OF_TOWN = 2
HEAVY_PULL = WORKS_PULL * (1 + log2(1 + EDGE_OF_TOWN))


# What a ladder's chances can follow: points of a kind, or the points the buildings of one
# ladder give, named by its first kind.
Channel = Points | BuildingKind


# What draws and what keeps away the buildings of each kind of points, by the kinds of points
# around them in the cell and the cells next to it (railroads.sim.growth.NEIGHBOURHOOD_STEPS): a
# weight above nothing draws them, below nothing keeps them away. The ring of cells past those
# counts FAR_SHARE as much, unless FAR gives it a weight of its own: heavy industry and mines keep
# homes away from right beside them but draw them from a little further, where those who work
# there live, and people two cells away draw heavy industry more strongly than it draws them.
FAR_SHARE = 0.5

# Ports draw industry: every trade point of the ports around counts PORTS_DRAW times for works.
PORTS_DRAW = 4.0

DRAWN_BY: Mapping[Points, Mapping[Channel, float]] = MappingProxyType(
    {
        Points.POPULATION: {
            Points.POPULATION: 3.0,
            Points.ORE: -1.0,
            Points.TRADE: 1.0,
            Points.INDUSTRY: 1.0,
            Points.HEAVY: -8.0,
            Points.ENTERTAINMENT: 2.0,
            Points.CORPORATE: 2.0,
            Points.WORSHIP: 1.0,
            Points.MILITARY: -1.0,
        },
        Points.FOOD: {
            Points.POPULATION: 1.0,
            Points.FOOD: 2.0,
            Points.ORE: -1.0,
            Points.HEAVY: -2.0,
        },
        Points.ORE: {Points.ORE: 1.0, Points.INDUSTRY: 1.0},
        Points.OIL: {Points.OIL: 1.0, Points.INDUSTRY: 1.0},
        Points.TIMBER: {Points.ORE: 2.0, Points.TIMBER: 1.0, Points.INDUSTRY: 1.0},
        Points.TRADE: {
            Points.POPULATION: 1.0,
            Points.TRADE: 1.0,
            Points.INDUSTRY: 1.0,
            Points.CORPORATE: 1.0,
        },
        Points.INDUSTRY: {
            Points.POPULATION: 1.0,
            Points.ORE: 2.0,
            Points.INDUSTRY: 1.0,
            Points.TRADE: PORTS_DRAW,
            Points.MILITARY: 1.0,
        },
        Points.HEAVY: {
            Points.POPULATION: -1.0,
            Points.HEAVY: 2.0,
            Points.ORE: 2.0,
            Points.OIL: 2.0,
            Points.INDUSTRY: 1.0,
            Points.TRADE: PORTS_DRAW,
        },
        Points.ENTERTAINMENT: {Points.POPULATION: 2.0, Points.HEAVY: -1.0},
        Points.CORPORATE: {Points.POPULATION: 2.0, Points.CORPORATE: 1.0, Points.HEAVY: -1.0},
        Points.WORSHIP: {Points.POPULATION: 2.0, Points.HEAVY: -1.0},
        Points.AIR: {Points.POPULATION: 2.0},
        Points.MILITARY: {Points.POPULATION: -1.0, Points.MILITARY: 1.0},
    }
)

# The weights of the ring further out that are not FAR_SHARE of the near ones.
FAR: Mapping[Points, Mapping[Channel, float]] = MappingProxyType(
    {
        Points.POPULATION: {Points.ORE: 1.0, Points.HEAVY: 1.0, Points.MILITARY: 1.0},
        Points.HEAVY: {Points.POPULATION: 2.0},
    }
)


# How strongly airports and aircraft factories draw each other: each point of the other counts
# this many times.
AIRCRAFT_DRAW = 20.0


# The farms that raise animals, which draw butchers as strongly as the people around do, each
# point of them ANIMALS_DRAW times.
ANIMAL_FARMS = (
    BuildingKind.CATTLE_RANCH,
    BuildingKind.PIG_FARM,
    BuildingKind.CHICKEN_FARM,
    BuildingKind.SHEEP_FARM,
)
ANIMALS_DRAW = 2.0


# Kinds drawn by a building of their own besides what draws their kind of points: refineries by
# the oil wells, butchers by the animal farms, airports and aircraft factories by each other.
ALSO_DRAWN_BY: Mapping[BuildingKind, Mapping[Channel, float]] = MappingProxyType(
    {
        BuildingKind.REFINERY: {Points.OIL: 1.0},
        BuildingKind.MEAT_FACTORY: dict.fromkeys(ANIMAL_FARMS, ANIMALS_DRAW),
        BuildingKind.PLANE_FACTORY: {Points.AIR: AIRCRAFT_DRAW},
        BuildingKind.AIRPORT: {BuildingKind.PLANE_FACTORY: AIRCRAFT_DRAW},
    }
)


@dataclass(frozen=True, slots=True)
class Breeding:
    """How a ladder's buildings come up: its base chance, the kind of points its buildings give,
    which points around draw them and how much, near (the cell and those next to it) and far
    (the ring past them), and what each served point adds: for homes per doubling of what draws
    them and cut by what keeps them away, so that they gather into towns, for every other
    building the same wherever it stands."""

    spawn: float
    own: Points
    drawn_by: Mapping[Channel, float]
    pull: float
    # The points nearby that its whole chance is divided by, one plus each times its weight.
    shunned_by: Mapping[Channel, float] = field(default_factory=dict)
    # The served points in a cell that make it breed, each times its weight; its own kind of
    # points when not given.
    served_by: Mapping[Channel, float] = field(default_factory=dict)
    drawn_far: Mapping[Channel, float] = field(default_factory=dict)
    shunned_far: Mapping[Channel, float] = field(default_factory=dict)
    # Whether what draws it and keeps it away also scale its breeding: homes only.
    pull_drawn: bool = False


_BREEDINGS: dict[tuple[int, int], tuple[Ladder, Mapping, Breeding]] = {}


def breeding_of(ladder: Ladder, points: Mapping[BuildingKind, tuple[Points, int]]) -> Breeding:
    """How a ladder's buildings come up, worked out once for each ladder and points."""
    kept = _BREEDINGS.get((id(ladder), id(points)))
    if kept is not None and kept[0] is ladder and kept[1] is points:
        return kept[2]
    own = points[ladder.kinds[0]][0]
    kind = ladder.kinds[0]
    spawn = CHANCE_UNIT * ladder.base
    category = Points.HEAVY if kind in HEAVY_INDUSTRY else own
    near: dict[Channel, float] = {
        **DRAWN_BY.get(category, {own: 1.0}),
        **ALSO_DRAWN_BY.get(kind, {}),
    }
    far = {channel: FAR_SHARE * weight for channel, weight in near.items()}
    far.update(FAR.get(category, {}))
    served_by: dict[Channel, float] = {own: 1.0}
    pull = BREEDING_TIMES * spawn
    if kind in MERGED:
        served_by = {kind: 1 / points[kind][1]}
        pull = CHANCE_UNIT * (HEAVY_PULL if kind in HEAVY_INDUSTRY else WORKS_PULL)
    elif own == Points.INDUSTRY:
        served_by = {kind: SERVED_OWN_TIMES, own: SERVED_CATEGORY_SHARE}
    if kind in PITS or kind == BuildingKind.SAWMILL:
        served_by = {kind: 1 / points[kind][1]}
        pull = CHANCE_UNIT * (PITS_PULL if kind in PITS else SAWMILLS_PULL)
    elif ladder.own_pull is not None:
        pull = CHANCE_UNIT * ladder.own_pull
    breeding = Breeding(
        spawn,
        own,
        {channel: weight for channel, weight in near.items() if weight > 0},
        pull,
        {channel: -weight for channel, weight in near.items() if weight < 0},
        served_by,
        {channel: weight for channel, weight in far.items() if weight > 0},
        {channel: -weight for channel, weight in far.items() if weight < 0},
        own == Points.POPULATION,
    )
    _BREEDINGS[(id(ladder), id(points))] = (ladder, points, breeding)
    return breeding


def kind_channels(rule: GrowthRule) -> dict[BuildingKind, BuildingKind]:
    """Every kind on a ladder whose points some ladder's chances follow apart from the rest of
    their kind of points, its own or another's (ALSO_DRAWN_BY and the served points of works), to
    the first kind of that ladder; a kind followed whose ladder does not grow here, to itself."""
    channels: dict[BuildingKind, BuildingKind] = {}
    breedings = [breeding_of(ladder, rule.points) for ladder in rule.ladders]
    followed = {
        channel
        for breeding in breedings
        for channel in (
            *breeding.drawn_by,
            *breeding.served_by,
            *breeding.shunned_by,
            *breeding.drawn_far,
            *breeding.shunned_far,
        )
        if isinstance(channel, BuildingKind)
    }
    for ladder in rule.ladders:
        first = ladder.kinds[0]
        if first in followed:
            for kind in ladder.kinds:
                channels[kind] = first
    for kind in followed:
        channels.setdefault(kind, kind)
    return channels
