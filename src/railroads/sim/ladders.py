"""What grows on the map (railroads.sim.growth runs it): the points every building gives, the
land each kind grows on, and the ladders it climbs.

Every building that grows gives points of one kind (POINTS): houses give population, farms and
orchards food, mines ore, logging camps timber, ports trade, factories industry and skyscrapers
corporate points. Each cell's neighbourhood (the cell and the cells next to it) adds up the
points of every kind around it.

What grows comes in ladders (LADDERS). Every month each cell may take a turn on each ladder, by
chance: the ladder's base chance, plus what it adds for every doubling of the points nearby, plus
the worth of the served buildings in the cell. Points nearby count by their logarithm, so growth
from neighbours alone stays steady instead of compounding. Nothing grows until the neighbourhood
holds the points the ladder needs. The land multiplies the chance (Land): its vegetation, relief
and temperature, and the best water next to the cell; a weight of 0 means the ladder never grows
there.

On its turn a ladder puts up its first kind of building in the cell, unless it can merge: when
the neighbourhood has enough of one kind on the ladder (Merge), some of them are pulled down,
the cell's own first, and one of the next kind goes up in the cell instead, the highest merge
that fits first. Ladders can cap how many of their first kind stand in one cell or one
neighbourhood, so farms and ports keep their distance.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, replace
from types import MappingProxyType

from railroads.sim.constructions import MERGED, PORT_KINDS, BuildingKind
from railroads.sim.forests import FORESTS, ForestRule
from railroads.sim.goods import POTATO_YEAR, RECIPES, merged_works, merging
from railroads.sim.ladder_types import Ladder, Merge, Rise, TownLevel
from railroads.sim.points import Points
from railroads.sim.surroundings import Land
from railroads.sim.tilemap import Relief, Temperature, Terrain, Vegetation

# Farms and every other grower of food (not the works that make food from it) with this many
# population points around them or more are pulled down, and none grow there.
FARMS_CROWDED_OUT = 7

TRADE_EVERY_MONTHS = 1

# Growth chances are written in these, so that they read without a row of zeros.
CHANCE_UNIT = 7.5e-8

# A map has only a few printing works, one per this many land cells, each printing for many towns.
PRINTING_CELLS = 20_000

# How many cells apart jewellers keep.
JEWELLERS_APART = 10

# Passengers each point of a building in a station's inner ring sends, and wants to receive, every
# month.
PASSENGERS_PER_POINT: Mapping[Points, float] = MappingProxyType(
    {
        Points.POPULATION: 0.6,
        Points.FOOD: 0.3,
        Points.TIMBER: 0.3,
        Points.ORE: 1.0,
        Points.OIL: 1.0,
        Points.INDUSTRY: 1.0,
        Points.TRADE: 5.0,
        Points.CORPORATE: 3.0,
        Points.ENTERTAINMENT: 4.0,
        Points.MILITARY: 2.0,
        Points.AIR: 120.0,
        Points.WORSHIP: 0.6,
    }
)

_POINTS: dict[BuildingKind, tuple[Points, int]] = {
    BuildingKind.HOUSE: (Points.POPULATION, 1),
    BuildingKind.TENEMENT: (Points.POPULATION, 6),
    BuildingKind.FLATS: (Points.POPULATION, 16),
    BuildingKind.FARM: (Points.FOOD, 1),
    BuildingKind.ORCHARD: (Points.FOOD, 1),
    BuildingKind.DATE_PALMS: (Points.FOOD, 1),
    BuildingKind.ORANGE_FARM: (Points.FOOD, 1),
    BuildingKind.BANANAS: (Points.FOOD, 1),
    BuildingKind.SUGAR: (Points.FOOD, 1),
    BuildingKind.MINE: (Points.ORE, 1),
    BuildingKind.LOGGING_CAMP: (Points.TIMBER, 1),
    BuildingKind.PORT: (Points.TRADE, 1),
    BuildingKind.BIG_PORT: (Points.TRADE, 2),
    BuildingKind.MEGA_PORT: (Points.TRADE, 4),
    BuildingKind.FACTORY: (Points.INDUSTRY, 1),
    BuildingKind.BIG_FACTORY: (Points.INDUSTRY, merged_works(1)),
    BuildingKind.MEGA_FACTORY: (Points.INDUSTRY, merged_works(2)),
    BuildingKind.FOOD_PLANT: (Points.INDUSTRY, 2),
    BuildingKind.BAKERY: (Points.FOOD, 1),
    BuildingKind.STEEL_MILL: (Points.INDUSTRY, 3),
    BuildingKind.SHIPYARD: (Points.INDUSTRY, 3),
    BuildingKind.FISHERY: (Points.FOOD, 1),
    BuildingKind.SHEEP_FARM: (Points.FOOD, 1),
    BuildingKind.COTTON_FIELD: (Points.FOOD, 1),
    BuildingKind.VINEYARD: (Points.FOOD, 1),
    BuildingKind.COFFEE_PLANTATION: (Points.FOOD, 1),
    BuildingKind.RUBBER_PLANTATION: (Points.FOOD, 1),
    BuildingKind.IRON_MINE: (Points.ORE, 1),
    BuildingKind.SILVER_MINE: (Points.ORE, 1),
    BuildingKind.COPPER_MINE: (Points.ORE, 1),
    BuildingKind.GOLD_MINE: (Points.ORE, 1),
    BuildingKind.DIAMOND_MINE: (Points.ORE, 1),
    BuildingKind.OIL_WELL: (Points.OIL, 1),
    BuildingKind.SALT_WORKS: (Points.ORE, 1),
    BuildingKind.TEXTILE_MILL: (Points.INDUSTRY, 2),
    BuildingKind.FURNITURE_MAKER: (Points.INDUSTRY, 2),
    BuildingKind.TOOL_WORKS: (Points.INDUSTRY, 2),
    BuildingKind.WINERY: (Points.INDUSTRY, 2),
    BuildingKind.REFINERY: (Points.INDUSTRY, 3),
    BuildingKind.CHEMICAL_WORKS: (Points.INDUSTRY, 3),
    BuildingKind.NITROGEN_WORKS: (Points.INDUSTRY, 3),
    BuildingKind.ELECTRONICS_PLANT: (Points.INDUSTRY, 3),
    BuildingKind.CAR_FACTORY: (Points.INDUSTRY, 5),
    BuildingKind.GUN_FACTORY: (Points.INDUSTRY, 3),
    BuildingKind.TANK_FACTORY: (Points.INDUSTRY, 5),
    BuildingKind.PLANE_FACTORY: (Points.INDUSTRY, 5),
    BuildingKind.OUTPOST: (Points.MILITARY, 3),
    BuildingKind.BASE: (Points.MILITARY, 3 * merged_works(1)),
    BuildingKind.HEADQUARTERS: (Points.MILITARY, 3 * merged_works(2)),
    BuildingKind.AIRPORT: (Points.AIR, 1),
    BuildingKind.BARREL_MAKER: (Points.INDUSTRY, 2),
    BuildingKind.BEEKEEPER: (Points.FOOD, 1),
    BuildingKind.INCENSE_GROVE: (Points.FOOD, 1),
    BuildingKind.CHURCH: (Points.WORSHIP, 5),
    BuildingKind.BASILICA: (Points.WORSHIP, 20),
    BuildingKind.CATHEDRAL: (Points.WORSHIP, 50),
    BuildingKind.ST_PETERS: (Points.WORSHIP, 2137),
    BuildingKind.CAR_DEALER: (Points.CORPORATE, 1),
    BuildingKind.JEWELLER: (Points.CORPORATE, 1),
    BuildingKind.MINT: (Points.CORPORATE, 1),
    BuildingKind.SCULPTOR: (Points.CORPORATE, 1),
    BuildingKind.TRAPPER: (Points.FOOD, 1),
    BuildingKind.MINK_FARM: (Points.FOOD, 1),
    BuildingKind.SILK_FARM: (Points.FOOD, 1),
    BuildingKind.COCOA_PLANTATION: (Points.FOOD, 1),
    BuildingKind.PERFUMERY: (Points.CORPORATE, 1),
    BuildingKind.CHOCOLATE_FACTORY: (Points.INDUSTRY, 1),
    BuildingKind.CRYSTAL_GLASSWORKS: (Points.INDUSTRY, 1),
    BuildingKind.PIANO_FACTORY: (Points.INDUSTRY, 2),
    BuildingKind.FASHION_HOUSE: (Points.CORPORATE, 2),
    BuildingKind.SKYSCRAPER: (Points.CORPORATE, 10),
    BuildingKind.CLAY_PIT: (Points.ORE, 1),
    BuildingKind.LIMESTONE_QUARRY: (Points.ORE, 1),
    BuildingKind.SAND_PIT: (Points.ORE, 1),
    BuildingKind.POTATO_FARM: (Points.FOOD, 1),
    BuildingKind.RICE_PADDY: (Points.FOOD, 1),
    BuildingKind.SOY_FIELD: (Points.FOOD, 1),
    BuildingKind.MAIZE_FIELD: (Points.FOOD, 1),
    BuildingKind.TEA_PLANTATION: (Points.FOOD, 1),
    BuildingKind.TOFU_MAKER: (Points.FOOD, 1),
    BuildingKind.MISO_MAKER: (Points.FOOD, 1),
    BuildingKind.FISH_DRYER: (Points.FOOD, 1),
    BuildingKind.CATTLE_RANCH: (Points.FOOD, 1),
    BuildingKind.PIG_FARM: (Points.FOOD, 1),
    BuildingKind.CHICKEN_FARM: (Points.FOOD, 1),
    BuildingKind.GASWORKS: (Points.INDUSTRY, 1),
    BuildingKind.POTTER: (Points.INDUSTRY, 1),
    BuildingKind.TILE_WORKS: (Points.INDUSTRY, 1),
    BuildingKind.FOUNDRY: (Points.INDUSTRY, 2),
    BuildingKind.DAIRY: (Points.INDUSTRY, 1),
    BuildingKind.SAUSAGE_MAKER: (Points.FOOD, 1),
    BuildingKind.CARPET_WEAVER: (Points.CORPORATE, 2),
    BuildingKind.CLOCK_MAKER: (Points.CORPORATE, 2),
    BuildingKind.MIRROR_MAKER: (Points.CORPORATE, 2),
    BuildingKind.SADDLER: (Points.CORPORATE, 2),
    BuildingKind.MANOR: (Points.CORPORATE, 8),
    BuildingKind.THEATRE: (Points.ENTERTAINMENT, 5),
    BuildingKind.HOSPITAL: (Points.CORPORATE, 5),
    BuildingKind.RAILWAY_WORKS: (Points.INDUSTRY, 20),
    BuildingKind.FLAX_FIELD: (Points.FOOD, 1),
    BuildingKind.HOP_GARDEN: (Points.FOOD, 1),
    BuildingKind.MACHINE_WORKS: (Points.INDUSTRY, 3),
    BuildingKind.BRICKWORKS: (Points.INDUSTRY, 2),
    BuildingKind.CEMENT_WORKS: (Points.INDUSTRY, 2),
    BuildingKind.GLASSWORKS: (Points.INDUSTRY, 2),
    BuildingKind.BREWERY: (Points.INDUSTRY, 1),
    BuildingKind.DISTILLERY: (Points.INDUSTRY, 1),
    BuildingKind.SAKE_BREWERY: (Points.INDUSTRY, 1),
    BuildingKind.SOY_SAUCE_BREWERY: (Points.INDUSTRY, 1),
    BuildingKind.TANNERY: (Points.INDUSTRY, 2),
    BuildingKind.SHOE_FACTORY: (Points.INDUSTRY, 2),
    BuildingKind.PLASTICS_WORKS: (Points.INDUSTRY, 3),
    BuildingKind.APPLIANCE_FACTORY: (Points.INDUSTRY, 3),
    BuildingKind.PAPER_MILL: (Points.INDUSTRY, 2),
    BuildingKind.SAWMILL: (Points.INDUSTRY, 1),
    BuildingKind.PRINTING_WORKS: (Points.INDUSTRY, 2),
    BuildingKind.SUGAR_REFINERY: (Points.INDUSTRY, 2),
    BuildingKind.PORCELAIN_WORKS: (Points.INDUSTRY, 2),
    BuildingKind.MEAT_FACTORY: (Points.INDUSTRY, 1),
    BuildingKind.POWER_PLANT: (Points.INDUSTRY, 5),
    BuildingKind.DIESEL_POWER_PLANT: (Points.INDUSTRY, 4),
    BuildingKind.GAS_POWER_PLANT: (Points.INDUSTRY, 4),
    BuildingKind.SPACE_CENTER: (Points.CORPORATE, 25),
    BuildingKind.PEAR_HQ: (Points.CORPORATE, 50),
    BuildingKind.GIGAFACTORY: (Points.INDUSTRY, 40),
    BuildingKind.ROYAL_PALACE: (Points.CORPORATE, 15),
    BuildingKind.SALT_CATHEDRAL: (Points.WORSHIP, 200),
    BuildingKind.SPA_RESORT: (Points.ENTERTAINMENT, 15),
    BuildingKind.WORLDS_FAIR: (Points.CORPORATE, 50),
    BuildingKind.FILM_STUDIO: (Points.ENTERTAINMENT, 10),
    BuildingKind.AMUSEMENT_PARK: (Points.ENTERTAINMENT, 40),
    BuildingKind.OLYMPIC_STADIUM: (Points.ENTERTAINMENT, 100),
    BuildingKind.TAVERN: (Points.ENTERTAINMENT, 1),
    BuildingKind.CLUB: (Points.ENTERTAINMENT, 3),
    BuildingKind.SUSHI_HUT: (Points.ENTERTAINMENT, 1),
    BuildingKind.HOTEL: (Points.ENTERTAINMENT, 5),
    BuildingKind.JUICE_WORKS: (Points.INDUSTRY, 1),
    BuildingKind.COLA_BOTTLER: (Points.INDUSTRY, 2),
}

# A big works gives the points of the works merged into it, and a mega one of the big ones.
POINTS: Mapping[BuildingKind, tuple[Points, int]] = MappingProxyType(
    {
        **_POINTS,
        **{
            grown: (_POINTS[kind][0], _POINTS[kind][1] * merged_works(step))
            for kind, sizes in MERGED.items()
            for step, grown in enumerate(sizes, start=1)
        },
    }
)

# Points a building gives besides its own kind of them (POINTS): a block of flats has a shop on
# its ground floor, and a skyscraper is a business centre that also houses people and holds some
# light industry.
# The works that smoke and stink, every size of them: each industry point they give is a point of
# heavy industry too, which keeps homes, farms, shops and churches away (railroads.sim.breeding).
HEAVY_INDUSTRY = tuple(
    grown
    for kind in (
        BuildingKind.STEEL_MILL,
        BuildingKind.CHEMICAL_WORKS,
        BuildingKind.NITROGEN_WORKS,
        BuildingKind.CEMENT_WORKS,
        BuildingKind.GASWORKS,
        BuildingKind.REFINERY,
        BuildingKind.FOUNDRY,
        BuildingKind.BRICKWORKS,
        BuildingKind.GLASSWORKS,
        BuildingKind.PLANE_FACTORY,
    )
    for grown in (kind, *MERGED.get(kind, ()))
)

ALSO_GIVES: Mapping[BuildingKind, Mapping[Points, int]] = MappingProxyType(
    {
        BuildingKind.FLATS: MappingProxyType({Points.CORPORATE: 2}),
        BuildingKind.SKYSCRAPER: MappingProxyType({Points.POPULATION: 48, Points.INDUSTRY: 3}),
        **{
            kind: MappingProxyType({Points.HEAVY: POINTS[kind][1]})
            for kind in HEAVY_INDUSTRY
            if kind in POINTS
        },
    }
)


# What grows on the land or is dug from it, making its goods from nothing: fields, groves, herds,
# woods, fisheries, mines, pits, quarries and wells. It makes no town (railroads.sim.towns).
OF_THE_LAND = frozenset(
    kind
    for kind, (points, _) in POINTS.items()
    if points in (Points.FOOD, Points.TIMBER, Points.ORE, Points.OIL) and kind not in RECIPES
)


def gives(
    kind: BuildingKind, points: Mapping[BuildingKind, tuple[Points, int]] = POINTS
) -> list[tuple[Points, int]]:
    """Every kind of points a building gives, its own kind first, and how many of each."""
    return [points[kind], *ALSO_GIVES.get(kind, {}).items()]


def _merges(ladder: Ladder) -> Ladder:
    """A works ladder whose works merge as they gather (railroads.sim.constructions.MERGED): so
    many of a kind in a neighbourhood become its big one, and so many big ones its mega one
    (railroads.sim.goods.MERGING)."""
    kind = ladder.kinds[0]
    sizes = MERGED.get(kind)
    if sizes is None:
        return ladder
    big, _ = sizes
    most_nearby = ladder.most_nearby
    return replace(
        ladder,
        kinds=(kind, *sizes),
        merges={kind: Merge(merging(1), merging(1)), big: Merge(merging(2), merging(2))},
        most_nearby=None if most_nearby is None else max(most_nearby, merging(1)),
    )


# Built land: towns and the factories that follow them.
# People settle by water, and few clear a forest to live in it. Every
# house draws more, so that they gather into towns.
TOWN_LAND = Land(
    vegetation={Vegetation.BARREN: 0.5, Vegetation.FOREST: 0.3},
    relief={Relief.HILLS: 1.0, Relief.MOUNTAINS: 0.2},
    temperature={Temperature.COLD: 0.6, Temperature.HOT: 0.8},
    water={Terrain.RIVER: 1.5, Terrain.LAKE: 1.3},
)

FACTORY_LAND = Land(
    vegetation={Vegetation.FOREST: 0.2},
    relief={Relief.HILLS: 0.8, Relief.MOUNTAINS: 0.0},
    temperature={Temperature.COLD: 0.7},
    water={Terrain.RIVER: 1.5, Terrain.SEA: 1.3, Terrain.LAKE: 1.2},
)

TOWNS = Ladder(
    kinds=(BuildingKind.HOUSE, BuildingKind.TENEMENT, BuildingKind.FLATS),
    land=TOWN_LAND,
    base=20,
    own_pull=4_000,
    merges={
        BuildingKind.HOUSE: Merge(needed=9, pulled_down=6),
        BuildingKind.TENEMENT: Merge(needed=6, pulled_down=3),
    },
    skyscrapers=True,
)

# Farms want open, empty, flat, mild grassland by water, on the edge of towns to feed and among
# other farms; several can share a cell. They never grow inside a town, and a town that grows over
# them (FARMS_CROWDED_OUT) pulls them down.
FARMS = Ladder(
    kinds=(BuildingKind.FARM,),
    land=Land(
        vegetation={Vegetation.BARREN: 0.1, Vegetation.FOREST: 0.02, Vegetation.GRASS: 10.0},
        relief={Relief.HILLS: 0.1, Relief.MOUNTAINS: 0.0},
        temperature={Temperature.COLD: 0.2, Temperature.HOT: 0.6},
        water={Terrain.RIVER: 4.0, Terrain.LAKE: 4.0},
    ),
    base=3.15,
    crowded_at=FARMS_CROWDED_OUT,
    own_pull=12.6,
)

# Apple orchards grow on flat land, better on hills, by water, never in mountains; hardly any in
# the cold and almost none in hot lands.
ORCHARDS = Ladder(
    kinds=(BuildingKind.ORCHARD,),
    crowded_at=FARMS_CROWDED_OUT,
    land=Land(
        vegetation={Vegetation.BARREN: 0.2, Vegetation.FOREST: 0.1, Vegetation.GRASS: 10.0},
        relief={Relief.HILLS: 0.3, Relief.MOUNTAINS: 0.0},
        temperature={Temperature.COLD: 0.05, Temperature.HOT: 0.01},
        water={Terrain.RIVER: 3.0, Terrain.LAKE: 3.0},
    ),
    base=1.51,
    own_pull=6.04,
)

# Date palms grow in hot desert, few away from water and many at an oasis by a river or a lake.
DATE_PALMS = Ladder(
    kinds=(BuildingKind.DATE_PALMS,),
    crowded_at=FARMS_CROWDED_OUT,
    land=Land(
        vegetation={Vegetation.GRASS: 0.2, Vegetation.FOREST: 0.0},
        relief={Relief.HILLS: 0.7, Relief.MOUNTAINS: 0.0},
        temperature={Temperature.COLD: 0.0, Temperature.NORMAL: 0.0},
        water={Terrain.RIVER: 20.0, Terrain.LAKE: 20.0},
    ),
    base=2.27,
    own_pull=9.08,
)

# Bananas grow in the jungle, as much on the flat as on hills.
BANANA_PLANTATIONS = Ladder(
    kinds=(BuildingKind.BANANAS,),
    crowded_at=FARMS_CROWDED_OUT,
    land=Land(
        vegetation={Vegetation.BARREN: 0.0, Vegetation.GRASS: 0.0},
        relief={Relief.MOUNTAINS: 0.0},
        temperature={Temperature.COLD: 0.0, Temperature.NORMAL: 0.0},
        water={Terrain.RIVER: 2.0, Terrain.LAKE: 2.0},
    ),
    base=11.34,
    own_pull=45.36,
)

# Cocoa grows in the jungle's shade, as bananas do, a little rarer.
COCOA_PLANTATIONS = replace(
    BANANA_PLANTATIONS, kinds=(BuildingKind.COCOA_PLANTATION,), base=6, own_pull=24
)

# Trappers hunt furs in cold forests far from towns; mink farms, from 1900, breed them on cold
# and mild grassland.
TRAPPERS = Ladder(
    kinds=(BuildingKind.TRAPPER,),
    land=Land(
        vegetation={Vegetation.BARREN: 0.0, Vegetation.GRASS: 0.0},
        relief={Relief.MOUNTAINS: 0.0},
        temperature={Temperature.NORMAL: 0.3, Temperature.HOT: 0.0},
    ),
    base=2,
    most_per_cell=1,
    most_nearby=2,
    own_pull=8,
)
MINK_FARMS = Ladder(
    kinds=(BuildingKind.MINK_FARM,),
    land=Land(
        vegetation={Vegetation.BARREN: 0.0, Vegetation.FOREST: 0.2, Vegetation.GRASS: 10.0},
        relief={Relief.MOUNTAINS: 0.0},
        temperature={Temperature.HOT: 0.0},
    ),
    base=1,
    from_year=1900,
    crowded_at=FARMS_CROWDED_OUT,
    own_pull=4,
)

# Mulberries for the silkworms grow only where it is warm, never in the cold, the forest or
# the desert, and seldom: epic, two to five to a map.
SILK_FARMS = Ladder(
    kinds=(BuildingKind.SILK_FARM,),
    crowded_at=FARMS_CROWDED_OUT,
    land=Land(
        vegetation={Vegetation.BARREN: 0.0, Vegetation.FOREST: 0.0, Vegetation.GRASS: 10.0},
        relief={Relief.MOUNTAINS: 0.0},
        temperature={Temperature.COLD: 0.0, Temperature.NORMAL: 0.6, Temperature.HOT: 1.0},
    ),
    base=0.03,
    own_pull=0.12,
)

# Oranges want hot, green land: not the desert, not the jungle, as much on the flat as on hills.
# With the orchards' base chance a savanna holds about as many orange farms as grassland holds
# orchards.
ORANGE_FARMS = Ladder(
    kinds=(BuildingKind.ORANGE_FARM,),
    crowded_at=FARMS_CROWDED_OUT,
    land=Land(
        vegetation={Vegetation.BARREN: 0.0, Vegetation.FOREST: 0.0, Vegetation.GRASS: 10.0},
        relief={Relief.HILLS: 0.3, Relief.MOUNTAINS: 0.0},
        temperature={Temperature.COLD: 0.0, Temperature.NORMAL: 0.0},
        water={Terrain.RIVER: 2.0, Terrain.LAKE: 2.0},
    ),
    base=1.51,
    own_pull=6.04,
)

# Vines grow in the warm, as often on hillsides as on the flat, never in the cold, the forest or the
# desert: rare, a handful to a map.
VINEYARDS = Ladder(
    kinds=(BuildingKind.VINEYARD,),
    crowded_at=FARMS_CROWDED_OUT,
    land=Land(
        vegetation={Vegetation.BARREN: 0.0, Vegetation.FOREST: 0.0, Vegetation.GRASS: 10.0},
        relief={Relief.FLAT: 0.5, Relief.HILLS: 0.5, Relief.MOUNTAINS: 0.0},
        temperature={Temperature.COLD: 0.0, Temperature.NORMAL: 0.8, Temperature.HOT: 1.0},
        water={Terrain.RIVER: 1.5, Terrain.LAKE: 1.5},
    ),
    base=0.1,
    own_pull=0.4,
)

# Sugar grows on open, flat land wherever it is not cold: beet in mild lands, cane in hot ones.
SUGAR_FIELDS = Ladder(
    kinds=(BuildingKind.SUGAR,),
    crowded_at=FARMS_CROWDED_OUT,
    land=Land(
        vegetation={Vegetation.BARREN: 0.05, Vegetation.FOREST: 0.02, Vegetation.GRASS: 10.0},
        relief={Relief.HILLS: 0.1, Relief.MOUNTAINS: 0.0},
        temperature={Temperature.COLD: 0.0, Temperature.NORMAL: 0.6, Temperature.HOT: 1.0},
        water={Terrain.RIVER: 3.0, Terrain.LAKE: 2.0},
    ),
    base=0.8775,
    own_pull=3.51,
)

# Mines are dug in and beside mountains and in hills, where finding ore draws more digging nearby,
# so they gather in mining districts: coal mines, and far fewer iron mines on the same land.
MINING_LAND = Land(
    vegetation={Vegetation.FOREST: 0.6, Vegetation.GRASS: 0.8},
    relief={Relief.FLAT: 0.01, Relief.HILLS: 0.4, Relief.MOUNTAINS: 1.0},
    temperature={Temperature.COLD: 0.8},
    beside_mountains=3.0,
)
MINES = Ladder(
    kinds=(BuildingKind.MINE,),
    land=MINING_LAND,
    base=20.16,
    most_per_cell=2,
    most_nearby=8,
    from_year=1700,
    own_pull=80.64,
)
# Copper is dug on the same land as coal, about an eighth as readily.
COPPER_MINES = Ladder(
    kinds=(BuildingKind.COPPER_MINE,),
    land=MINING_LAND,
    base=2.52,
    most_per_cell=1,
    most_nearby=2,
    own_pull=10.08,
)
# Silver is dug on mining land as gold is, far less often than iron.
SILVER_MINES = Ladder(
    kinds=(BuildingKind.SILVER_MINE,),
    land=MINING_LAND,
    base=0.2,
    most_per_cell=1,
    most_nearby=1,
    own_pull=0.8,
)
IRON_MINES = Ladder(
    kinds=(BuildingKind.IRON_MINE,),
    land=MINING_LAND,
    base=0.432,
    most_per_cell=1,
    most_nearby=2,
    own_pull=1.728,
)

# Logging camps stand in forests with at least four forest cells around them and flat open land
# beside them, the likelier the more of the neighbourhood is forest, best by a river to float the
# logs and near towns to buy them. They clear the forest around them (railroads.sim.forests) as
# fast as they sell, and close once it is gone, another coming up in the nearest cell that suits
# one. A camp that sells nothing clears nothing, so few come up on their own; the ones that sell
# breed beside them, by the homes' pull for every satisfied point.
LOGGING_CAMPS = Ladder(
    kinds=(BuildingKind.LOGGING_CAMP,),
    land=Land(
        vegetation={Vegetation.BARREN: 0.0, Vegetation.GRASS: 0.0},
        relief={Relief.HILLS: 0.8, Relief.MOUNTAINS: 0.0},
        temperature={Temperature.HOT: 0.6},
        water={Terrain.RIVER: 1.5, Terrain.LAKE: 1.2, Terrain.SEA: 1.0},
        forest_edge=True,
        least_forest_nearby=4,
        forest_share=True,
    ),
    base=77.8,
    own_pull=2_020,
    most_per_cell=1,
    most_nearby=3,
)

# Ports open on the sea, less often a lake or a river, one to a cell; two in a neighbourhood
# merge into a big port, and two big ones into a mega port.
PORTS = Ladder(
    kinds=PORT_KINDS,
    land=Land(
        relief={Relief.HILLS: 0.5, Relief.MOUNTAINS: 0.0},
        water={Terrain.LAND: 0.0, Terrain.RIVER: 0.3, Terrain.SEA: 1.0, Terrain.LAKE: 0.3},
    ),
    base=3,
    merges={
        BuildingKind.PORT: Merge(needed=2, pulled_down=2),
        BuildingKind.BIG_PORT: Merge(needed=2, pulled_down=2),
    },
    most_per_cell=1,
    one_per_cell=True,
    own_pull=12,
)

# FISHERIES_PER_PORT fisheries within two hexes merge into a port, however few live there, in a
# cell without one.
FISHERIES_PER_PORT = 6

# Fisheries grow on the shore like farms on fields, by the sea twice as often as their base
# chance and far less by lakes and rivers, never by minor rivers alone, and more where people live
# (railroads.sim.breeding.DRAWN_BY); those well fed breed strongly.
FISHERIES = Ladder(
    kinds=(BuildingKind.FISHERY,),
    land=Land(
        relief={Relief.MOUNTAINS: 0.0},
        water={Terrain.LAND: 0.0, Terrain.SEA: 2.0, Terrain.LAKE: 0.15, Terrain.RIVER: 0.07},
        minor_rivers=False,
    ),
    base=90,
    own_pull=1_100,
    merges={
        BuildingKind.FISHERY: Merge(FISHERIES_PER_PORT, FISHERIES_PER_PORT, into=BuildingKind.PORT)
    },
)

# Factories make goods from steel, copper and machinery brought to them and draw more factories,
# so they gather in industrial districts more than they follow people.
FACTORIES = Ladder(
    kinds=(BuildingKind.FACTORY, BuildingKind.BIG_FACTORY, BuildingKind.MEGA_FACTORY),
    land=FACTORY_LAND,
    base=4,
    merges={
        BuildingKind.FACTORY: Merge(needed=merging(1), pulled_down=merging(1)),
        BuildingKind.BIG_FACTORY: Merge(needed=merging(2), pulled_down=merging(2)),
    },
    from_year=1780,
    own_pull=161.6,
)

# Canneries can the fruit of nearby orchards, palms, plantations and sugar fields with steel, and
# gather among other industry.
FOOD_PLANTS = _merges(
    Ladder(
        kinds=(BuildingKind.FOOD_PLANT,),
        land=FACTORY_LAND,
        base=1.44,
        needs={Points.FOOD: 1},
        from_year=1810,
        own_pull=20_800,
    )
)

# Steel mills make steel from iron ore and coal, near mines and among other industry. Most come
# from steel supply levels, where they are the only common kind, so their own chance is kept low:
# the rare iron mines feed only a few, and the rest would stand starving.
STEEL_MILLS = _merges(
    Ladder(
        kinds=(BuildingKind.STEEL_MILL,),
        land=Land(
            vegetation={Vegetation.FOREST: 0.2},
            relief={Relief.HILLS: 0.8, Relief.MOUNTAINS: 0.0},
            water={Terrain.RIVER: 1.5, Terrain.LAKE: 1.2, Terrain.SEA: 1.2},
        ),
        base=5.6,
        own_pull=53_767.22,
    )
)

# Shipyards build on the water beside a port, among industry that feeds them.
SHIPYARDS = Ladder(
    kinds=(BuildingKind.SHIPYARD,),
    land=Land(
        relief={Relief.HILLS: 0.3, Relief.MOUNTAINS: 0.0},
        water={Terrain.LAND: 0.0, Terrain.SEA: 1.0, Terrain.LAKE: 0.4, Terrain.RIVER: 0.3},
    ),
    base=40,
    needs={Points.TRADE: 1},
    own_pull=4_848,
)


def _works(
    kind: BuildingKind,
    needs: Mapping[Points, int],
    from_year: int = 0,
    land_cells_each: int | None = None,
    base: float = 0.0,
    starving_years: int | None = None,
    own_pull: float = 0.0,
) -> Ladder:
    """A works that opens anywhere by chance, a little likelier where people and industry are,
    whether or not its inputs are near."""
    return _merges(
        Ladder(
            kinds=(kind,),
            land=FACTORY_LAND,
            base=base,
            needs=needs,
            from_year=from_year,
            land_cells_each=land_cells_each,
            starving_years=starving_years,
            own_pull=own_pull,
        )
    )


# Oil lies under plains and low hills away from water, most under deserts and steppes.
OIL_WELLS = Ladder(
    kinds=(BuildingKind.OIL_WELL,),
    land=Land(
        vegetation={Vegetation.BARREN: 5.0, Vegetation.FOREST: 0.3},
        relief={Relief.HILLS: 0.5, Relief.MOUNTAINS: 0.0},
        water={Terrain.RIVER: 0.0, Terrain.LAKE: 0.0, Terrain.SEA: 0.0},
    ),
    base=0.2,
    most_per_cell=1,
    most_nearby=2,
    own_pull=0.8,
)
# Salt is panned from the sea and salt lakes and mined in hills and mountains.
SALT_WORKS = Ladder(
    kinds=(BuildingKind.SALT_WORKS,),
    land=Land(
        water={Terrain.SEA: 3.0, Terrain.LAKE: 1.5},
        temperature={Temperature.HOT: 1.5},
        inland_plain=0.0,
    ),
    base=0.2,
    most_per_cell=1,
    most_nearby=1,
    own_pull=0.8,
)
# Gold and diamonds are dug on mining land as silver is, far less often.
GOLD_MINES = Ladder(
    kinds=(BuildingKind.GOLD_MINE,),
    land=MINING_LAND,
    base=0.08,
    most_per_cell=1,
    most_nearby=1,
    own_pull=0.32,
)
DIAMOND_MINES = Ladder(
    kinds=(BuildingKind.DIAMOND_MINE,),
    land=MINING_LAND,
    base=0.024,
    most_per_cell=1,
    most_nearby=1,
    own_pull=0.096,
)
# Cotton grows on hot open plains, best watered by a river.
COTTON_FIELDS = Ladder(
    kinds=(BuildingKind.COTTON_FIELD,),
    crowded_at=FARMS_CROWDED_OUT,
    land=Land(
        vegetation={Vegetation.BARREN: 0.1, Vegetation.FOREST: 0.0},
        relief={Relief.HILLS: 0.1, Relief.MOUNTAINS: 0.0},
        temperature={Temperature.COLD: 0.0, Temperature.NORMAL: 0.0},
        water={Terrain.RIVER: 2.0, Terrain.LAKE: 1.5},
    ),
    base=2,
    own_pull=8,
)
# Coffee grows on hot hills, in the shade of the forest as well as in the open.
COFFEE_PLANTATIONS = Ladder(
    kinds=(BuildingKind.COFFEE_PLANTATION,),
    crowded_at=FARMS_CROWDED_OUT,
    land=Land(
        vegetation={Vegetation.BARREN: 0.0},
        relief={Relief.FLAT: 0.0, Relief.MOUNTAINS: 0.0},
        temperature={Temperature.COLD: 0.0, Temperature.NORMAL: 0.0},
    ),
    base=1.0,
    from_year=1700,
    own_pull=4,
)
# Rubber trees are tapped in the jungle, off the mountains.
RUBBER_PLANTATIONS = Ladder(
    kinds=(BuildingKind.RUBBER_PLANTATION,),
    land=Land(
        vegetation={Vegetation.BARREN: 0.0, Vegetation.GRASS: 0.0},
        relief={Relief.MOUNTAINS: 0.0},
        temperature={Temperature.COLD: 0.0, Temperature.NORMAL: 0.0},
    ),
    base=0.5,
    most_per_cell=1,
    most_nearby=2,
    own_pull=2,
)
# Incense trees stand in hot deserts, best on their hills.
INCENSE_GROVES = Ladder(
    kinds=(BuildingKind.INCENSE_GROVE,),
    land=Land(
        vegetation={Vegetation.GRASS: 0.0, Vegetation.FOREST: 0.0},
        relief={Relief.HILLS: 3.0, Relief.MOUNTAINS: 0.0},
        temperature={Temperature.COLD: 0.0, Temperature.NORMAL: 0.0},
    ),
    base=0.2,
    most_per_cell=1,
    most_nearby=1,
    own_pull=0.8,
)
# Rare resources, each where the land suits it.
RESOURCES = (
    GOLD_MINES,
    DIAMOND_MINES,
    OIL_WELLS,
    SALT_WORKS,
    COTTON_FIELDS,
    COFFEE_PLANTATIONS,
    RUBBER_PLANTATIONS,
    INCENSE_GROVES,
)

POP, IND = Points.POPULATION, Points.INDUSTRY

# Soldiers: an outpost comes up anywhere off the mountains, far likelier in the forest, hidden from
# view, and breeds from there; every patch of military ground a map was given also starts play
# with one base and two outposts (railroads.mapgen.seeding.muster_garrisons).
MILITARY = Ladder(
    kinds=(BuildingKind.OUTPOST, BuildingKind.BASE, BuildingKind.HEADQUARTERS),
    land=Land(relief={Relief.MOUNTAINS: 0.0}, vegetation={Vegetation.FOREST: 6.0}),
    base=2,
    merges={
        BuildingKind.OUTPOST: Merge(needed=merging(1), pulled_down=merging(1)),
        BuildingKind.BASE: Merge(needed=merging(2), pulled_down=merging(2)),
    },
    from_year=1800,
    own_pull=24,
)

# Parish churches go up in every town (TownLevel), spaced out, and rise with it: a basilica in a
# city, a cathedral in a big city, and the first metropolis gets the map's one St. Peter's
# Basilica.

CHURCHES = Ladder(
    kinds=(
        BuildingKind.CHURCH,
        BuildingKind.BASILICA,
        BuildingKind.CATHEDRAL,
        BuildingKind.ST_PETERS,
    ),
    land=Land(relief={Relief.MOUNTAINS: 0.0}),
    base=50,
    needs={POP: TownLevel.TOWN},
    most_per_cell=1,
    apart=4,
    rises={
        BuildingKind.CHURCH: Rise(TownLevel.CITY),
        BuildingKind.BASILICA: Rise(TownLevel.BIG_CITY),
        BuildingKind.CATHEDRAL: Rise(TownLevel.METROPOLIS, only_one=True),
    },
    own_pull=1_000,
)

# A few hives out on green land among the farms.
BEEKEEPERS = Ladder(
    kinds=(BuildingKind.BEEKEEPER,),
    crowded_at=FARMS_CROWDED_OUT,
    land=Land(
        vegetation={Vegetation.BARREN: 0.0, Vegetation.FOREST: 0.4},
        relief={Relief.MOUNTAINS: 0.0},
        temperature={Temperature.COLD: 0.1},
    ),
    base=0.351,
    most_per_cell=1,
    most_nearby=1,
    own_pull=1.404,
)

# Gasworks make town gas out of coal from 1820, the likelier the more industry is
# around.
GASWORKS = _merges(
    Ladder(
        kinds=(BuildingKind.GASWORKS,),
        land=FACTORY_LAND,
        base=1.08,
        from_year=1820,
        starving_years=250,
        own_pull=53_767.22,
    )
)

# Bakeries, butchers, brewers, distillers and potters open in villages (TownLevel), the likelier
# the more people live around: they are the food and drink towns grow on.
_BAKERY = Ladder(
    kinds=(BuildingKind.BAKERY,),
    land=TOWN_LAND,
    base=12.8,
    needs={Points.POPULATION: TownLevel.VILLAGE},
    own_pull=10_400,
)

BAKERIES = _merges(_BAKERY)

# Butchers open in villages from 1600, the likelier the more people live around, like bakeries but
# less often, about one to five bakeries.
BUTCHERS = _merges(
    replace(_BAKERY, kinds=(BuildingKind.MEAT_FACTORY,), base=8, from_year=1600, own_pull=20_800)
)

# Town crafts that come up, like bakeries, the likelier the more people live around: potters and
# dairies as often as other crafts; tile works, foundries and sausage makers, which need two
# inputs and make goods worth more, half as often; tofu makers, miso makers and fish drying
# sheds a quarter as often, and only in villages; the makers of luxury goods only in towns, half
# as often as potters (TownLevel).


def _town_craft(
    kind: BuildingKind,
    base: float,
    from_year: int = 0,
    least_people: int = 0,
    starving_years: int | None = None,
    own_pull: float = 0.0,
) -> Ladder:
    return _merges(
        Ladder(
            kinds=(kind,),
            land=TOWN_LAND,
            base=base,
            needs={Points.POPULATION: least_people} if least_people else {},
            from_year=from_year,
            starving_years=starving_years,
            own_pull=own_pull,
        )
    )


TOWN_CRAFTS = (
    _town_craft(
        BuildingKind.POTTER,
        6.408,
        least_people=TownLevel.VILLAGE,
        starving_years=250,
        own_pull=20_800,
    ),
    _town_craft(BuildingKind.DAIRY, 6.0, least_people=TownLevel.VILLAGE, own_pull=20_800),
    _town_craft(BuildingKind.TILE_WORKS, 0.2592, 0, TownLevel.TOWN, 250, own_pull=20_800),
    _town_craft(BuildingKind.FOUNDRY, 1.44, 1800, starving_years=50, own_pull=53_767.22),
    _town_craft(BuildingKind.SAUSAGE_MAKER, 4.8, 1850, TownLevel.TOWN, 50, own_pull=20_800),
    _town_craft(BuildingKind.TOFU_MAKER, 3.6, least_people=TownLevel.VILLAGE, own_pull=20_800),
    _town_craft(BuildingKind.MISO_MAKER, 3.6, least_people=TownLevel.VILLAGE, own_pull=20_800),
    _town_craft(BuildingKind.FISH_DRYER, 7.2, least_people=TownLevel.VILLAGE, own_pull=20_800),
    _town_craft(BuildingKind.JUICE_WORKS, 2.4, 1870, starving_years=50, own_pull=20_800),
    _town_craft(BuildingKind.COLA_BOTTLER, 0.72, starving_years=50, own_pull=58.176),
    _town_craft(BuildingKind.CARPET_WEAVER, 1.44, 1700, TownLevel.TOWN, 250, own_pull=20_800),
    _town_craft(BuildingKind.SCULPTOR, 4.8, 0, TownLevel.TOWN, 250, own_pull=19.2),
    _town_craft(BuildingKind.PERFUMERY, 1.44, 1700, TownLevel.CITY, 250, own_pull=5.76),
    _town_craft(BuildingKind.CHOCOLATE_FACTORY, 3.2, 1830, TownLevel.TOWN, 250, own_pull=129.28),
    _town_craft(BuildingKind.CRYSTAL_GLASSWORKS, 1.44, 1700, TownLevel.CITY, 250, own_pull=58.176),
    _town_craft(BuildingKind.CLOCK_MAKER, 7.2, 1880, TownLevel.CITY, 50, own_pull=20_800),
    _town_craft(BuildingKind.MIRROR_MAKER, 7.2, 1700, TownLevel.CITY, 50, own_pull=20_800),
    _town_craft(BuildingKind.SADDLER, 1.44, 0, TownLevel.TOWN, 250, own_pull=20_800),
)

# Buildings that only buy: manors in cities, theatres and hospitals, from 1850, in big cities
# (TownLevel);
# each one to a neighbourhood and the likelier the more people live around.


def _town_sight(
    kind: BuildingKind, base: float, least_people: int, from_year: int = 0, own_pull: float = 0.0
) -> Ladder:
    return Ladder(
        kinds=(kind,),
        land=TOWN_LAND,
        base=base,
        needs={Points.POPULATION: least_people},
        most_per_cell=1,
        most_nearby=1,
        from_year=from_year,
        own_pull=own_pull,
    )


TOWN_SIGHTS = (
    _town_sight(BuildingKind.MANOR, 4, TownLevel.CITY, own_pull=128),
    _town_sight(BuildingKind.THEATRE, 4, TownLevel.BIG_CITY, own_pull=80),
    _town_sight(BuildingKind.HOSPITAL, 4, TownLevel.BIG_CITY, 1850, own_pull=80),
)

# Potatoes like cool, open plains; they feed houses and the distilleries.
POTATO_FARMS = Ladder(
    kinds=(BuildingKind.POTATO_FARM,),
    land=Land(
        vegetation={Vegetation.BARREN: 0.05, Vegetation.FOREST: 0.02, Vegetation.GRASS: 10.0},
        relief={Relief.HILLS: 0.2, Relief.MOUNTAINS: 0.0},
        temperature={Temperature.NORMAL: 0.8, Temperature.HOT: 0.05},
        water={Terrain.RIVER: 2.0, Terrain.LAKE: 2.0},
    ),
    base=6.05,
    crowded_at=FARMS_CROWDED_OUT,
    from_year=POTATO_YEAR,
    own_pull=24.2,
)

# Rice grows only in warm lands, within RICE_LATITUDE degrees of the equator, on flat land and in
# terraces on hills, never in mountains or forest. It wants fresh water: rivers and lakes flood
# its paddies, but salty sea water does it no good.
RICE_LATITUDE = 41.0

RICE_PADDIES = Ladder(
    kinds=(BuildingKind.RICE_PADDY,),
    land=Land(
        vegetation={Vegetation.BARREN: 0.05, Vegetation.FOREST: 0.0, Vegetation.GRASS: 10.0},
        relief={Relief.HILLS: 0.3, Relief.MOUNTAINS: 0.0},
        temperature={Temperature.COLD: 0.0, Temperature.HOT: 1.2},
        water={Terrain.LAND: 1.0, Terrain.SEA: 1.0, Terrain.RIVER: 4.0, Terrain.LAKE: 4.0},
        most_latitude=RICE_LATITUDE,
    ),
    base=3.15,
    crowded_at=FARMS_CROWDED_OUT,
    own_pull=12.6,
)

# Soy is grown only in East Asia (SOY_REGION: China, Korea, Japan, Manchuria and the north of
# Vietnam), on open plains and gentle hills that are not cold, best by rivers and lakes.
SOY_REGION = (95.0, 150.0, 18.0, 50.0)

SOY_FIELDS = Ladder(
    kinds=(BuildingKind.SOY_FIELD,),
    land=Land(
        vegetation={Vegetation.BARREN: 0.05, Vegetation.FOREST: 0.02, Vegetation.GRASS: 10.0},
        relief={Relief.HILLS: 0.1, Relief.MOUNTAINS: 0.0},
        temperature={Temperature.COLD: 0.0},
        water={Terrain.RIVER: 2.0, Terrain.LAKE: 2.0},
        region=SOY_REGION,
    ),
    base=1.053,
    crowded_at=FARMS_CROWDED_OUT,
    own_pull=4.212,
)

# Maize wants a warm, frost-free summer on open grassland: the mild plains of the Ukraine, France,
# the Balkans, Poland and the American corn belt, and a little more the hot savanna of Brazil's
# cerrado, East and Southern Africa and Mexico; never the cold north, hardly any in desert, steppe,
# woods or jungle without irrigation, less on hills such as Mexico's and the Andes' slopes. Rain
# feeds most of it, so rivers and lakes help but are not needed. It feeds people and herds of
# cattle and pigs.
MAIZE_FIELDS = Ladder(
    kinds=(BuildingKind.MAIZE_FIELD,),
    land=Land(
        vegetation={Vegetation.BARREN: 0.05, Vegetation.FOREST: 0.05, Vegetation.GRASS: 10.0},
        relief={Relief.HILLS: 0.1, Relief.MOUNTAINS: 0.0},
        temperature={Temperature.COLD: 0.0, Temperature.HOT: 1.2},
        water={Terrain.RIVER: 2.0, Terrain.LAKE: 2.0},
    ),
    base=1.4,
    crowded_at=FARMS_CROWDED_OUT,
    own_pull=5.6,
)

# Tea grows in the warm, wet south and east of Asia (TEA_REGION: India, Ceylon, southern China,
# Japan, Java), seldom on hillsides, never in desert, the cold or mountains.
TEA_REGION = (65.0, 150.0, -10.0, 36.0)

TEA_PLANTATIONS = Ladder(
    kinds=(BuildingKind.TEA_PLANTATION,),
    crowded_at=FARMS_CROWDED_OUT,
    land=Land(
        vegetation={Vegetation.BARREN: 0.0, Vegetation.FOREST: 0.2},
        relief={Relief.FLAT: 0.3, Relief.HILLS: 0.3, Relief.MOUNTAINS: 0.0},
        temperature={Temperature.COLD: 0.0},
        water={Terrain.RIVER: 1.5, Terrain.LAKE: 1.5},
        region=TEA_REGION,
    ),
    base=0.6311,
    own_pull=2.5244,
)

# Cattle graze open grassland, seldom hills, the hot savanna as well as the mild plains.
CATTLE_RANCHES = Ladder(
    kinds=(BuildingKind.CATTLE_RANCH,),
    land=Land(
        vegetation={Vegetation.BARREN: 0.1, Vegetation.FOREST: 0.05, Vegetation.GRASS: 10.0},
        relief={Relief.HILLS: 0.1, Relief.MOUNTAINS: 0.0},
    ),
    base=0.261,
    crowded_at=FARMS_CROWDED_OUT,
    own_pull=1.044,
)

# Pig farms and chicken farms keep to the same land as cattle, but away from the heat; pigs are a
# little rarer.
PIG_FARMS = replace(
    CATTLE_RANCHES,
    kinds=(BuildingKind.PIG_FARM,),
    land=replace(CATTLE_RANCHES.land, temperature={Temperature.HOT: 0.3}),
    base=0.135,
    own_pull=0.54,
)
CHICKEN_FARMS = replace(
    PIG_FARMS,
    kinds=(BuildingKind.CHICKEN_FARM,),
    land=replace(PIG_FARMS.land, relief={Relief.HILLS: 0.2, Relief.MOUNTAINS: 0.0}),
    base=0.2565,
    own_pull=1.026,
)

# Sheep graze dry steppe and hills, scattered like any farm, rarely in the heat or the cold.
SHEEP_FARMS = Ladder(
    kinds=(BuildingKind.SHEEP_FARM,),
    land=Land(
        vegetation={Vegetation.BARREN: 1.5, Vegetation.FOREST: 0.05},
        relief={Relief.HILLS: 1.0, Relief.MOUNTAINS: 0.0},
        temperature={Temperature.COLD: 0.1, Temperature.HOT: 0.1},
    ),
    base=1.0,
    crowded_at=FARMS_CROWDED_OUT,
    own_pull=4,
)

# Flax wants cool, wet land by rivers and lakes.
FLAX_FIELDS = Ladder(
    kinds=(BuildingKind.FLAX_FIELD,),
    land=Land(
        vegetation={Vegetation.BARREN: 0.0, Vegetation.FOREST: 0.02, Vegetation.GRASS: 10.0},
        relief={Relief.HILLS: 0.1, Relief.MOUNTAINS: 0.0},
        temperature={Temperature.NORMAL: 0.6, Temperature.HOT: 0.0},
        water={Terrain.LAND: 0.3, Terrain.RIVER: 3.0, Terrain.LAKE: 2.0},
    ),
    base=0.1013,
    crowded_at=FARMS_CROWDED_OUT,
    own_pull=0.4052,
)

# Hop gardens stand near towns, whose brewers buy them.
HOP_GARDENS = Ladder(
    kinds=(BuildingKind.HOP_GARDEN,),
    land=Land(
        vegetation={Vegetation.BARREN: 0.0, Vegetation.FOREST: 0.05, Vegetation.GRASS: 10.0},
        relief={Relief.HILLS: 0.1, Relief.MOUNTAINS: 0.0},
        temperature={Temperature.COLD: 0.3, Temperature.HOT: 0.2},
    ),
    base=0.19,
    crowded_at=FARMS_CROWDED_OUT,
    own_pull=0.76,
)

# Clay is dug in river lowlands, limestone cut from hills, sand dug by the sea and rivers.

CLAY_PITS = Ladder(
    kinds=(BuildingKind.CLAY_PIT,),
    land=Land(
        vegetation={Vegetation.FOREST: 0.3},
        relief={Relief.HILLS: 0.3, Relief.MOUNTAINS: 0.0},
        water={Terrain.LAND: 0.1, Terrain.RIVER: 4.0, Terrain.LAKE: 2.0},
    ),
    base=0.54,
    most_per_cell=1,
    own_pull=16_700,
)

LIMESTONE_QUARRIES = Ladder(
    kinds=(BuildingKind.LIMESTONE_QUARRY,),
    land=Land(
        vegetation={Vegetation.FOREST: 0.5},
        relief={Relief.FLAT: 0.02, Relief.HILLS: 1.0, Relief.MOUNTAINS: 0.4},
    ),
    base=0.4,
    own_pull=15,
    most_per_cell=1,
)

SAND_PITS = Ladder(
    kinds=(BuildingKind.SAND_PIT,),
    land=Land(
        vegetation={Vegetation.BARREN: 3.0, Vegetation.FOREST: 0.3},
        relief={Relief.HILLS: 0.3, Relief.MOUNTAINS: 0.0},
        water={Terrain.LAND: 0.1, Terrain.SEA: 4.0, Terrain.RIVER: 3.0, Terrain.LAKE: 2.0},
    ),
    base=0.675,
    most_per_cell=1,
    own_pull=50_000,
)

# Taverns pour a lot of beer and vodka, one to a neighbourhood, in villages (TownLevel), and come up
# as readily as bakeries; from 1900 clubs pour far more in cities. Either one makes entertainment
# for the homes around from its drink.

TAVERNS = Ladder(
    kinds=(BuildingKind.TAVERN,),
    land=TOWN_LAND,
    base=60,
    needs={Points.POPULATION: TownLevel.VILLAGE},
    most_per_cell=1,
    most_nearby=1,
    own_pull=240,
)

CLUBS = replace(
    TAVERNS,
    kinds=(BuildingKind.CLUB,),
    base=150,
    needs={Points.POPULATION: TownLevel.CITY},
    from_year=1900,
    own_pull=1_800,
)

# Sushi huts are a rare treat of grown towns: they serve a lot of fish and rice, only in towns
# (TownLevel), a tenth as readily as taverns, SUSHI_APART cells apart and one per
# SUSHI_LAND_CELLS land cells at most, and only once fish and rice are got on the map; fed, they
# entertain the homes around them as taverns do.
SUSHI_APART = 6
SUSHI_LAND_CELLS = 4_000

SUSHI_HUTS = replace(
    TAVERNS,
    kinds=(BuildingKind.SUSHI_HUT,),
    base=6,
    needs={Points.POPULATION: TownLevel.TOWN},
    apart=SUSHI_APART,
    land_cells_each=SUSHI_LAND_CELLS,
    own_pull=24,
)

# Hotels open in big cities (TownLevel), spaced out, a few to a map.
HOTELS = Ladder(
    kinds=(BuildingKind.HOTEL,),
    land=TOWN_LAND,
    base=500,
    needs={Points.POPULATION: TownLevel.BIG_CITY},
    most_per_cell=1,
    apart=5,
    from_year=1900,
    own_pull=10_000,
)

# Sake breweries open in towns as distilleries do, once rice grows on the map.
SAKE_BREWERIES = _works(
    BuildingKind.SAKE_BREWERY,
    {POP: TownLevel.VILLAGE},
    base=21.6,
    own_pull=20_800,
)

# Soy sauce breweries open in towns as distilleries do, once soy grows on the map.
SOY_SAUCE_BREWERIES = _works(
    BuildingKind.SOY_SAUCE_BREWERY,
    {POP: TownLevel.VILLAGE},
    base=21.6,
    own_pull=20_800,
)

# Works that open by people and industry alone: their inputs must be brought to them.
# Works whose inputs seldom come together before the railway last starving_years long enough
# that the land holds about as many in 1850 as it gains by 2040 when well served.
WORKS = (
    _works(BuildingKind.SAWMILL, {}, base=2.4, own_pull=13_900),
    # Textile mills open three times as often as they once did.
    _works(BuildingKind.TEXTILE_MILL, {}, 1780, base=1.296, starving_years=250, own_pull=20_800),
    _works(BuildingKind.FURNITURE_MAKER, {}, base=0.792, own_pull=20_800),
    _works(BuildingKind.WINERY, {}, base=0.32, own_pull=20_800),
    _works(BuildingKind.BARREL_MAKER, {}, base=0.2, starving_years=250, own_pull=20_800),
    _works(BuildingKind.TOOL_WORKS, {IND: 3}, 0, base=1.296, own_pull=20_800),
    _works(BuildingKind.CHEMICAL_WORKS, {IND: 4}, 0, 20_000, base=2.88, own_pull=53_767.22),
    # Nitrogen works fix the air's nitrogen with gas into fertiliser, once farms want it
    # (railroads.sim.tiles.KIND_OPENED_BY).
    _works(BuildingKind.NITROGEN_WORKS, {IND: 4}, 0, 8_000, base=9.6, own_pull=1_163.52),
    _works(BuildingKind.REFINERY, {}, 0, 10_000, base=2.52, own_pull=53_767.22),
    _works(BuildingKind.CAR_FACTORY, {IND: 9}, 0, 40_000, base=28.8, own_pull=20_800),
    _works(BuildingKind.ELECTRONICS_PLANT, {IND: 4}, 0, 30_000, base=2.88, own_pull=20_800),
    _works(BuildingKind.PLANE_FACTORY, {IND: 9}, 0, 40_000, base=72, own_pull=53_767.22),
    _works(BuildingKind.TANK_FACTORY, {IND: 9}, 0, 40_000, base=32, own_pull=20_800),
    _works(BuildingKind.BRICKWORKS, {}, base=0.576, starving_years=250, own_pull=53_767.22),
    _works(BuildingKind.GLASSWORKS, {}, base=0.2592, starving_years=250, own_pull=53_767.22),
    _works(
        BuildingKind.BREWERY,
        {POP: TownLevel.VILLAGE},
        base=3.68,
        starving_years=250,
        own_pull=20_800,
    ),
    _works(
        BuildingKind.DISTILLERY,
        {POP: TownLevel.VILLAGE},
        1600,
        base=4.572,
        starving_years=250,
        own_pull=20_800,
    ),
    SAKE_BREWERIES,
    SOY_SAUCE_BREWERIES,
    _works(BuildingKind.TANNERY, {}, base=0.36, own_pull=20_800),
    _works(BuildingKind.SHOE_FACTORY, {POP: TownLevel.VILLAGE}, 1850, base=0.64, own_pull=20_800),
    _works(BuildingKind.PAPER_MILL, {}, 1150, base=1.08, own_pull=20_800),
    _works(BuildingKind.PRINTING_WORKS, {}, 1600, PRINTING_CELLS, base=2.88, own_pull=20_800),
    _works(BuildingKind.SUGAR_REFINERY, {}, 1800, base=0.648, own_pull=20_800),
    _works(BuildingKind.PORCELAIN_WORKS, {}, 1710, base=0.8, own_pull=20_800),
    _works(BuildingKind.MACHINE_WORKS, {IND: 3}, 0, base=14.4, own_pull=20_800),
    _works(BuildingKind.CEMENT_WORKS, {}, 1840, base=1.44, own_pull=53_767.22),
    _works(BuildingKind.PLASTICS_WORKS, {IND: 4}, 0, 30_000, base=2.88, own_pull=20_800),
    _works(BuildingKind.APPLIANCE_FACTORY, {IND: 4}, 0, 30_000, base=2.88, own_pull=20_800),
)

# The only source of guns when play begins.
GUN_FACTORIES = _works(
    BuildingKind.GUN_FACTORY, {}, 1800, 26_000, base=2.16, starving_years=250, own_pull=20_800
)

AIRPORTS = _works(
    BuildingKind.AIRPORT, {POP: TownLevel.BIG_CITY}, 1920, 20_000, base=10, own_pull=40
)

# Buyers found only in big cities, a handful to a map, each far from the others.
JEWELLERS = replace(
    _works(
        BuildingKind.JEWELLER,
        {POP: TownLevel.BIG_CITY},
        land_cells_each=26_000,
        base=400,
        own_pull=1_600,
    ),
    apart=JEWELLERS_APART,
)

# Mints strike coin of silver or gold, with copper for small change and paper for banknotes, in
# big cities, about one to a map.
MINTS = replace(
    _works(
        BuildingKind.MINT,
        {POP: TownLevel.BIG_CITY},
        land_cells_each=40_000,
        base=500,
        own_pull=2_000,
    ),
    apart=JEWELLERS_APART,
)

# Piano factories, from 1820, and fashion houses, from 1858, open in big towns, about one to a map
# each, in big cities, the dearest luxuries a town can buy.
PIANO_FACTORIES = replace(
    _works(
        BuildingKind.PIANO_FACTORY,
        {POP: TownLevel.BIG_CITY},
        1820,
        land_cells_each=40_000,
        base=32,
        own_pull=2_585.6,
    ),
    apart=JEWELLERS_APART,
)
FASHION_HOUSES = replace(
    _works(
        BuildingKind.FASHION_HOUSE,
        {POP: TownLevel.BIG_CITY},
        1858,
        land_cells_each=40_000,
        base=32,
        own_pull=256,
    ),
    apart=JEWELLERS_APART,
)

CAR_DEALERS = _works(
    BuildingKind.CAR_DEALER, {POP: TownLevel.BIG_CITY}, 0, 16_000, base=10, own_pull=40
)

LADDERS = (
    TOWNS,
    FARMS,
    ORCHARDS,
    DATE_PALMS,
    BANANA_PLANTATIONS,
    ORANGE_FARMS,
    COCOA_PLANTATIONS,
    TRAPPERS,
    MINK_FARMS,
    SILK_FARMS,
    VINEYARDS,
    SUGAR_FIELDS,
    MINES,
    IRON_MINES,
    SILVER_MINES,
    COPPER_MINES,
    LOGGING_CAMPS,
    PORTS,
    FISHERIES,
    FACTORIES,
    FOOD_PLANTS,
    STEEL_MILLS,
    SHIPYARDS,
    *RESOURCES,
    *WORKS,
    JEWELLERS,
    MINTS,
    PIANO_FACTORIES,
    FASHION_HOUSES,
    CAR_DEALERS,
    MILITARY,
    GUN_FACTORIES,
    AIRPORTS,
    CHURCHES,
    BEEKEEPERS,
    BAKERIES,
    BUTCHERS,
    GASWORKS,
    *TOWN_CRAFTS,
    *TOWN_SIGHTS,
    POTATO_FARMS,
    RICE_PADDIES,
    SOY_FIELDS,
    MAIZE_FIELDS,
    TEA_PLANTATIONS,
    CATTLE_RANCHES,
    PIG_FARMS,
    CHICKEN_FARMS,
    SHEEP_FARMS,
    FLAX_FIELDS,
    HOP_GARDENS,
    CLAY_PITS,
    LIMESTONE_QUARRIES,
    SAND_PITS,
    TAVERNS,
    CLUBS,
    SUSHI_HUTS,
    HOTELS,
)


@dataclass(frozen=True, slots=True)
class GrowthRule:
    # Whether goods are shared out and satisfaction scales the chances, and how often.
    trades: bool = True
    trade_every_months: int = TRADE_EVERY_MONTHS
    ladders: tuple[Ladder, ...] = LADDERS
    points: Mapping[BuildingKind, tuple[Points, int]] = field(default=POINTS)
    # How forests are cleared and spread, if they change at all, and how often.
    forests: ForestRule | None = FORESTS
    forests_every_months: int = 1
    # The first kinds of the ladders the map keeps at least a few of (Growth.least_of), putting
    # one up where too few grew; None for every ladder. Land bought keeps a quarter of them
    # (railroads.land).
    top_ups: frozenset[BuildingKind] | None = None
    # The share of what supply levels put up (railroads.sim.tiles.SUPPLY_ORDERS) that comes up:
    # all of it on the map, a quarter on land bought (railroads.land).
    orders_share: float = 1.0


GROWTH = GrowthRule()


def ladder_of(kind: BuildingKind, ladders: Iterable[Ladder] = LADDERS) -> Ladder | None:
    """The ladder a kind of building stands on, if any."""
    return next((ladder for ladder in ladders if kind in ladder.kinds), None)
