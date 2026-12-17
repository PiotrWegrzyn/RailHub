"""Supply and demand tiles: how the world's making and wanting of goods grows, year by year.

Every good belongs to a tile (TILE_GOODS), and every tile stands on two boards: supply, how much
of its goods buildings make, and demand, how much of them ordinary buyers want. Every year from
FIRST_YEAR SUPPLY_PICKS supply tiles and DEMAND_PICKS demand tiles go up a level: the ones the
player picked, the lowest for the rest. No tile on a board may get more than MOST_APART levels
above the lowest one on it.

The game is balanced for BENCHMARK_YEAR: a tile makes, is wanted and earns its base at its BASE_LEVELS
level, the one it has then as the world grows by itself, and a tile that comes later at the level
it comes at. Each level above adds a flat share of that base, not compounded: on supply the share
its level's period gives it (SUPPLY_STEPS, PERIODS), on demand always the same (DEMAND_STEPS). Each
level below takes away its share of the years before (BEFORE_BASE).

Once every supply tile reaches the level of the next era (ERAS), the era comes with the next
generation of wagons and its new tiles, on both boards at the lowest level on that board. A
good, the buildings that make it and those there only to buy it come into the game with its era:
its tile's, or one of its own (GOOD_ERAS): silver and gold were dug long before steel came, and
guns are forged from steel from the era steel comes in.

What a unit of a tile's goods earns is its PRICE LIST: PRICE_LEVEL times (demand ÷ supply) **
PRICE_POWER of its base, and that over supply ** SUPPLY_FALL, so prices start high while little is
made and fall further the more the world makes, by more than half over the game. It is worked
out from the levels alone, so it changes only when a tile goes up a level, and the player sees
what a pick does to it before making it. A game's difficulty marks every price up or down by the
same factor all game (Tiles.markup, railroads.sim.company.PRICE_FACTORS).

A game's tiles are on the boards of the year it is in (Tiles); everything else asks for a year's
(of_year), from the game in play (activate) or, with none, as the world grows by itself, every
year the lowest tiles.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, replace
from functools import cache
from types import MappingProxyType

from railroads.sim.clock import FIRST_RAILWAY_YEAR
from railroads.sim.constructions import BuildingKind
from railroads.sim.goods import FITS, HANDED_OUT, MAKES, NEEDS, Good, Need, need_year
from railroads.sim.keyed import Keyed
from railroads.sim.track_rules import Bridge
from railroads.sim.year_caches import forget, year_cached


class Tile(Keyed):
    COAL = "coal"
    ORE = "stone"
    WOOD = "wood"
    FARMING = "farming"
    ANIMALS = "animals"
    FOOD = "food and drink"
    HOUSEHOLD = "basic goods"
    PASSENGERS = "passengers"
    MAIL = "mail and press"
    LUXURIES = "luxuries"
    OIL = "oil and fuel"
    STEEL = "steel and metals"
    MACHINES = "machines and tools"
    CHEMICALS = "chemicals and building"
    COPPER = "copper and rubber"
    VEHICLES = "vehicles"
    MODERN = "modern goods"


class Board(Keyed):
    SUPPLY = "supply"
    DEMAND = "demand"


G = Good
TILE_GOODS: Mapping[Tile, tuple[Good, ...]] = MappingProxyType(
    {
        Tile.COAL: (G.COAL,),
        Tile.ORE: (G.CLAY, G.LIMESTONE, G.SAND, G.SALT),
        Tile.WOOD: (G.LOGS, G.PLANKS, G.WOOD_CHIPS, G.BARRELS),
        Tile.FARMING: (
            G.WHEAT,
            G.POTATOES,
            G.RICE,
            G.SOYBEANS,
            G.MAIZE,
            G.SUGAR,
            G.HOPS,
            G.FLAX,
            G.APPLES,
            G.ORANGES,
            G.BANANAS,
            G.DATES,
            G.GRAPES,
            G.COFFEE,
            G.TEA,
            G.COCOA,
        ),
        Tile.ANIMALS: (G.CATTLE, G.PIGS, G.SHEEP, G.CHICKENS, G.EGGS, G.MILK, G.FISH),
        Tile.FOOD: (
            G.BREAD,
            G.MEAT,
            G.SAUSAGES,
            G.DAIRY,
            G.CANS,
            G.REFINED_SUGAR,
            G.JUICE,
            G.COLA,
            G.BEER,
            G.WINE,
            G.VODKA,
            G.SAKE,
            G.MISO,
            G.TOFU,
            G.SOY_SAUCE,
            G.DRIED_FISH,
            G.HONEY,
        ),
        Tile.HOUSEHOLD: (
            G.WOOL,
            G.COTTON,
            G.CLOTHES,
            G.LEATHER,
            G.SHOES,
            G.FURNITURE,
            G.POTS,
            G.CASTINGS,
            G.STOVE_TILES,
            G.BRICKS,
            G.GLASS,
            G.WAX,
            G.GOODS,
        ),
        Tile.PASSENGERS: (G.PASSENGERS,),
        Tile.MAIL: (G.MAIL, G.PAPER, G.NEWSPAPERS),
        Tile.LUXURIES: (G.DIAMONDS, G.INCENSE, G.LUXURIES, G.PORCELAIN, G.FURS, G.SILK),
        Tile.OIL: (G.OIL, G.FUEL, G.GAS, G.ELECTRICITY),
        Tile.STEEL: (G.STEEL, G.IRON, G.SILVER, G.GOLD),
        Tile.MACHINES: (G.TOOLS, G.MACHINERY, G.GUNS),
        Tile.CHEMICALS: (G.CHEMICALS, G.CEMENT, G.FERTILISER),
        Tile.COPPER: (G.COPPER, G.RUBBER),
        Tile.VEHICLES: (G.CARS, G.PLANES, G.TANKS),
        Tile.MODERN: (G.PLASTICS, G.APPLIANCES, G.ELECTRONICS),
    }
)
TILE_OF: Mapping[Good, Tile] = MappingProxyType(
    {good: tile for tile, goods in TILE_GOODS.items() for good in goods}
)

FIRST_YEAR = FIRST_RAILWAY_YEAR
SUPPLY_PICKS = 2
DEMAND_PICKS = 1
MOST_APART = 2
PRICE_POWER = 0.8
# How much more than its base a unit earns where its tile makes and is wanted its base, and how
# much more of it every doubling of what its tile makes takes away, besides the demand over the
# supply: a fifth at 0.31.
PRICE_LEVEL = 1.67
SUPPLY_FALL = 0.31
BENCHMARK_YEAR = 1850


@dataclass(frozen=True, slots=True)
class Era:
    # The level every open supply tile must reach for it to come.
    level: int
    # The generation of wagons it brings.
    wagons: int
    tiles: tuple[Tile, ...]


T = Tile
ERAS: tuple[Era, ...] = (
    Era(
        1,
        1,
        (
            T.COAL,
            T.ORE,
            T.WOOD,
            T.FARMING,
            T.ANIMALS,
            T.FOOD,
            T.HOUSEHOLD,
            T.PASSENGERS,
            T.MAIL,
            T.LUXURIES,
        ),
    ),
    Era(9, 2, (T.OIL, T.STEEL)),
    Era(14, 3, (T.MACHINES, T.CHEMICALS)),
    Era(18, 4, (T.COPPER, T.VEHICLES)),
    Era(22, 5, ()),
    Era(25, 6, (T.MODERN,)),
    Era(27, 7, ()),
)
# The supply and demand levels of the tiles there are in BENCHMARK_YEAR, as the world grows by
# itself: where they make and are wanted their base.
BASE_LEVELS: Mapping[Tile, tuple[int, int]] = MappingProxyType(
    {
        T.COAL: (11, 6),
        T.ORE: (11, 6),
        T.WOOD: (10, 6),
        T.FARMING: (10, 6),
        T.ANIMALS: (10, 6),
        T.FOOD: (10, 6),
        T.HOUSEHOLD: (10, 6),
        T.PASSENGERS: (10, 5),
        T.MAIL: (10, 5),
        T.LUXURIES: (10, 5),
        T.OIL: (10, 5),
        T.STEEL: (10, 5),
    }
)
# The share of its base every supply and demand level below BASE_LEVELS takes away: about two thirds of
# it made and wanted in FIRST_YEAR, at about its base price.
BEFORE_BASE: Mapping[Tile, tuple[float, float]] = MappingProxyType(
    {
        T.COAL: (0.04, 0.08),
        T.ORE: (0.04, 0.08),
        T.WOOD: (0.04, 0.07),
        T.FARMING: (0.04, 0.07),
        T.ANIMALS: (0.04, 0.07),
        T.FOOD: (0.04, 0.07),
        T.HOUSEHOLD: (0.04, 0.07),
        T.PASSENGERS: (0.04, 0.09),
        T.MAIL: (0.04, 0.09),
        T.LUXURIES: (0.04, 0.09),
        T.OIL: (0.04, 0.07),
        T.STEEL: (0.04, 0.07),
    }
)

# The supply level each period begins at; a level counts in the last period begun below it.
PERIODS = (1, 8, 14, 17, 21, 25, 30)
# The share of its base every supply level above it adds to a tile, by period: about eight times
# its base by 2050, more a level later on, so that its price falls evenly against demand; coal
# winds down in the last period, every level making less (COAL_WINDS_DOWN).
SUPPLY_STEPS: Mapping[Tile, tuple[float, ...]] = MappingProxyType(
    {
        T.COAL: (0.0, 0.12, 0.14, 0.18, 0.23, 0.31, -0.25),
        T.ORE: (0.0, 0.12, 0.14, 0.18, 0.23, 0.31, 0.51),
        T.WOOD: (0.0, 0.09, 0.14, 0.18, 0.23, 0.31, 0.51),
        T.FARMING: (0.0, 0.09, 0.14, 0.18, 0.23, 0.31, 0.51),
        T.ANIMALS: (0.0, 0.09, 0.14, 0.18, 0.23, 0.31, 0.50),
        T.FOOD: (0.0, 0.09, 0.14, 0.18, 0.23, 0.31, 0.50),
        T.HOUSEHOLD: (0.0, 0.10, 0.15, 0.19, 0.25, 0.33, 0.45),
        T.PASSENGERS: (0.0, 0.11, 0.15, 0.19, 0.25, 0.33, 0.44),
        T.MAIL: (0.0, 0.11, 0.15, 0.19, 0.25, 0.33, 0.44),
        T.LUXURIES: (0.0, 0.11, 0.15, 0.19, 0.25, 0.33, 0.44),
        T.OIL: (0.0, 0.12, 0.15, 0.19, 0.25, 0.33, 0.44),
        T.STEEL: (0.0, 0.12, 0.15, 0.19, 0.25, 0.33, 0.44),
        T.MACHINES: (0.0, 0.0, 0.16, 0.19, 0.26, 0.36, 0.50),
        T.CHEMICALS: (0.0, 0.0, 0.16, 0.19, 0.26, 0.36, 0.50),
        T.COPPER: (0.0, 0.0, 0.0, 0.21, 0.26, 0.38, 0.57),
        T.VEHICLES: (0.0, 0.0, 0.0, 0.21, 0.26, 0.38, 0.57),
        T.MODERN: (0.0, 0.0, 0.0, 0.0, 0.0, 0.44, 0.96),
    }
)
# The share of its base every demand level above it adds to what ordinary buyers want of a tile:
# about five times its base by 2050.
DEMAND_STEPS: Mapping[Tile, float] = MappingProxyType(
    {
        T.COAL: 0.31,
        T.ORE: 0.31,
        T.WOOD: 0.31,
        T.FARMING: 0.31,
        T.ANIMALS: 0.31,
        T.FOOD: 0.33,
        T.HOUSEHOLD: 0.33,
        T.PASSENGERS: 0.31,
        T.MAIL: 0.31,
        T.LUXURIES: 0.31,
        T.OIL: 0.31,
        T.STEEL: 0.31,
        T.MACHINES: 0.36,
        T.CHEMICALS: 0.36,
        T.COPPER: 0.44,
        T.VEHICLES: 0.44,
        T.MODERN: 0.67,
    }
)

# The buyers a demand tile's levels open: each kind of building and the need it starts to take,
# with the tile and the level that open it.
K = BuildingKind
_DIESEL = (
    K.FARM,
    K.POTATO_FARM,
    K.RICE_PADDY,
    K.SOY_FIELD,
    K.MAIZE_FIELD,
    K.MINE,
    K.IRON_MINE,
    K.COPPER_MINE,
    K.GOLD_MINE,
    K.DIAMOND_MINE,
    K.SILVER_MINE,
    K.SALT_WORKS,
    K.CLAY_PIT,
    K.LIMESTONE_QUARRY,
    K.SAND_PIT,
    K.LOGGING_CAMP,
    K.SAWMILL,
)
# The food and drink demand level from which cola is bottled and manors drink it.
COLA_OPENS = (T.FOOD, 13)
UNLOCKS: Mapping[tuple[BuildingKind, Need], tuple[Tile, int]] = MappingProxyType(
    {
        (K.MINE, Need.PLANKS): (T.WOOD, 2),
        **{
            (kind, Need.FEED): (T.FARMING, 2)
            for kind in (K.CATTLE_RANCH, K.PIG_FARM, K.CHICKEN_FARM, K.SHEEP_FARM)
        },
        (K.FARM, Need.LIMESTONE): (T.ORE, 3),
        **{
            (kind, Need.BARRELS): (T.WOOD, 4) for kind in (K.BREWERY, K.BIG_BREWERY, K.MEGA_BREWERY)
        },
        (K.MINE, Need.MACHINERY): (T.MACHINES, 8),
        (K.IRON_MINE, Need.MACHINERY): (T.MACHINES, 8),
        (K.FARM, Need.MACHINERY): (T.MACHINES, 10),
        (K.SHEEP_FARM, Need.MACHINERY): (T.MACHINES, 10),
        (K.FARM, Need.FERTILISER): (T.CHEMICALS, 10),
        **{(kind, Need.FUEL): (T.OIL, 11) for kind in _DIESEL},
        **{(kind, Need.PAPER): (T.MAIL, 10) for kind in (K.FACTORY, K.BIG_FACTORY, K.MEGA_FACTORY)},
        (K.MANOR, Need.COLA): COLA_OPENS,
        (K.TENEMENT, Need.CARS): (T.VEHICLES, 13),
        (K.HOUSE, Need.CARS): (T.VEHICLES, 14),
        (K.TENEMENT, Need.FUEL): (T.VEHICLES, 13),
        (K.HOUSE, Need.FUEL): (T.VEHICLES, 14),
        (K.FLATS, Need.FUEL): (T.VEHICLES, 1),
        (K.SKYSCRAPER, Need.FUEL): (T.VEHICLES, 1),
        (K.TENEMENT, Need.APPLIANCES): (T.MODERN, 14),
        (K.HOUSE, Need.APPLIANCES): (T.MODERN, 15),
        **{
            (kind, Need.LEATHER): (T.HOUSEHOLD, 9)
            for kind in (K.FURNITURE_MAKER, K.BIG_FURNITURE_MAKER, K.MEGA_FURNITURE_MAKER)
        },
        **{
            (kind, Need.LEATHER): (T.VEHICLES, 12)
            for kind in (K.CAR_FACTORY, K.BIG_CAR_FACTORY, K.MEGA_CAR_FACTORY)
        },
        **{
            (kind, Need.GAS): (T.OIL, 13)
            for kind in (K.STEEL_MILL, K.BIG_STEEL_MILL, K.MEGA_STEEL_MILL)
        },
    }
)
# The demand level of a tile from which a kind of works comes up: cola bottling plants once manors
# start to want cola, saddlers once homes want more of what is made of textiles and leather,
# nitrogen works once farms start to want fertiliser.
KIND_OPENED_BY: Mapping[BuildingKind, tuple[Tile, int]] = MappingProxyType(
    {
        K.COLA_BOTTLER: COLA_OPENS,
        K.SADDLER: (T.HOUSEHOLD, 7),
        K.NITROGEN_WORKS: UNLOCKS[(K.FARM, Need.FERTILISER)],
    }
)


@dataclass(frozen=True, slots=True)
class Orders:
    """What every level a supply tile goes up puts up on the map (railroads.sim.growth): `each`
    buildings drawn from its pool by the odds of each kind in it, in percent, as their big works
    with `big` (railroads.sim.constructions.MERGED);
    from level `closes_from` on it puts up none and closes `closes` of the pool's buildings
    instead."""

    each: int
    odds: Mapping[BuildingKind, float]
    closes_from: int | None = None
    closes: int = 0
    big: bool = False

    @property
    def pool(self) -> tuple[BuildingKind, ...]:
        """Every kind a level can put up."""
        return tuple(self.odds)

    def shares(self, possible: Iterable[BuildingKind]) -> dict[BuildingKind, float]:
        """The share of the draws each of these kinds of the pool gets where only they can come
        up: their odds, with those of the rest shared out among them in the same proportions."""
        odds = {kind: self.odds[kind] for kind in possible}
        total = sum(odds.values())
        return {kind: each / total for kind, each in odds.items()}

    def closing(self, level: int) -> int:
        """How many of the pool's buildings a level the tile reaches closes."""
        return self.closes if self.closes_from is not None and level >= self.closes_from else 0

    def draws(self, level: int) -> int:
        """How many buildings a level the tile reaches puts up."""
        return 0 if self.closing(level) else self.each


# The coal supply level from which coal winds down, about 2000: every level from it closes two
# mines rather than opening one, and makes less coal (SUPPLY_STEPS).
COAL_WINDS_DOWN = 31

# What a supply level of each tile puts up and the odds of every kind in its pool, in percent, set
# by hand: a coal mine until coal winds down, three farms and one of every other tile's. Where
# some can't come up on a map, the others share their odds (Orders.shares).
SUPPLY_ORDERS: Mapping[Tile, Orders] = MappingProxyType(
    {
        T.COAL: Orders(1, {K.MINE: 100}, closes_from=COAL_WINDS_DOWN, closes=2),
        T.ORE: Orders(1, {K.CLAY_PIT: 32, K.LIMESTONE_QUARRY: 30, K.SAND_PIT: 30, K.SALT_WORKS: 8}),
        T.WOOD: Orders(1, {K.LOGGING_CAMP: 56, K.SAWMILL: 32, K.BARREL_MAKER: 12}),
        T.FARMING: Orders(
            3,
            {
                K.FARM: 20,
                K.POTATO_FARM: 14,
                K.RICE_PADDY: 14,
                K.MAIZE_FIELD: 8,
                K.SOY_FIELD: 6,
                K.ORCHARD: 8,
                K.SUGAR: 5,
                K.HOP_GARDEN: 4,
                K.FLAX_FIELD: 4,
                K.VINEYARD: 4,
                K.ORANGE_FARM: 4,
                K.BANANAS: 2,
                K.DATE_PALMS: 2,
                K.COFFEE_PLANTATION: 2,
                K.TEA_PLANTATION: 2,
                K.COCOA_PLANTATION: 1,
            },
        ),
        T.ANIMALS: Orders(
            1,
            {
                K.FISHERY: 36,
                K.CATTLE_RANCH: 20,
                K.CHICKEN_FARM: 18,
                K.PIG_FARM: 16,
                K.SHEEP_FARM: 10,
            },
        ),
        T.FOOD: Orders(
            1,
            {
                K.BAKERY: 24,
                K.MEAT_FACTORY: 14,
                K.DAIRY: 7,
                K.BREWERY: 6,
                K.SAUSAGE_MAKER: 6,
                K.DISTILLERY: 6,
                K.FOOD_PLANT: 5,
                K.SAKE_BREWERY: 5,
                K.SUGAR_REFINERY: 4,
                K.JUICE_WORKS: 4,
                K.FISH_DRYER: 4,
                K.WINERY: 3,
                K.TOFU_MAKER: 3,
                K.COLA_BOTTLER: 3,
                K.BEEKEEPER: 2,
                K.MISO_MAKER: 2,
                K.SOY_SAUCE_BREWERY: 2,
            },
        ),
        T.HOUSEHOLD: Orders(
            1,
            {
                K.TEXTILE_MILL: 15,
                K.POTTER: 15,
                K.BRICKWORKS: 12,
                K.FURNITURE_MAKER: 10,
                K.COTTON_FIELD: 8,
                K.GLASSWORKS: 8,
                K.FACTORY: 8,
                K.TANNERY: 7,
                K.TILE_WORKS: 6,
                K.FOUNDRY: 6,
                K.SHOE_FACTORY: 3,
                K.SHIPYARD: 2,
            },
        ),
        T.PASSENGERS: Orders(0, {}),
        T.MAIL: Orders(1, {K.PRINTING_WORKS: 60, K.PAPER_MILL: 40}),
        T.LUXURIES: Orders(
            1,
            {
                K.MINK_FARM: 12,
                K.CHOCOLATE_FACTORY: 10,
                K.PORCELAIN_WORKS: 10,
                K.SCULPTOR: 10,
                K.TRAPPER: 8,
                K.CARPET_WEAVER: 8,
                K.CLOCK_MAKER: 8,
                K.MIRROR_MAKER: 8,
                K.SADDLER: 6,
                K.PERFUMERY: 5,
                K.CRYSTAL_GLASSWORKS: 5,
                K.INCENSE_GROVE: 3,
                K.SILK_FARM: 3,
                K.DIAMOND_MINE: 1,
                K.JEWELLER: 1,
                K.PIANO_FACTORY: 1,
                K.FASHION_HOUSE: 1,
            },
        ),
        T.OIL: Orders(
            1,
            {
                K.REFINERY: 30,
                K.GASWORKS: 25,
                K.OIL_WELL: 25,
                K.POWER_PLANT: 10,
                K.DIESEL_POWER_PLANT: 5,
                K.GAS_POWER_PLANT: 5,
            },
        ),
        T.STEEL: Orders(1, {K.STEEL_MILL: 51, K.IRON_MINE: 39, K.SILVER_MINE: 5, K.GOLD_MINE: 5}),
        T.MACHINES: Orders(1, {K.MACHINE_WORKS: 60, K.TOOL_WORKS: 22, K.GUN_FACTORY: 18}),
        T.CHEMICALS: Orders(1, {K.CHEMICAL_WORKS: 40, K.NITROGEN_WORKS: 30, K.CEMENT_WORKS: 30}),
        T.COPPER: Orders(1, {K.COPPER_MINE: 90, K.RUBBER_PLANTATION: 10}),
        T.VEHICLES: Orders(1, {K.CAR_FACTORY: 50, K.PLANE_FACTORY: 25, K.TANK_FACTORY: 25}),
        T.MODERN: Orders(
            1, {K.PLASTICS_WORKS: 60, K.APPLIANCE_FACTORY: 20, K.ELECTRONICS_PLANT: 20}
        ),
    }
)


def ordered_kinds() -> frozenset[BuildingKind]:
    """Every kind of building some supply level puts up."""
    return frozenset(kind for orders in SUPPLY_ORDERS.values() for kind in orders.pool)


# The tile level on a board each kind of bridge after wood is built from: stone once stone
# is wanted at level 7, about 1857, steel and the flyovers it brings once steel and metals are
# wanted at level 9, about 1893, so never before stone, as no tile gets more than MOST_APART
# levels above the lowest, and concrete once chemicals and building materials are wanted
# at level 11, about 1925.
BRIDGES_OPENED_BY: Mapping[Bridge, tuple[Board, Tile, int]] = MappingProxyType(
    {
        Bridge.STONE: (Board.DEMAND, T.ORE, 7),
        Bridge.STEEL: (Board.DEMAND, T.STEEL, 9),
        Bridge.CONCRETE: (Board.DEMAND, T.CHEMICALS, 11),
    }
)


def bridge_open(bridge: Bridge, year: int) -> bool:
    """Whether a kind of bridge can be built in a year: wood always, the others once their tile
    reaches its level (BRIDGES_OPENED_BY)."""
    opened = BRIDGES_OPENED_BY.get(bridge)
    if opened is None:
        return True
    board, tile, level = opened
    boards = of_year(year)
    levels = boards.supply if board == Board.SUPPLY else boards.demand
    return levels.get(tile, 0) >= level


def bridge_opened_from(bridge: Bridge) -> str:
    """From when a kind of bridge can be built, in a few words: "" for always."""
    opened = BRIDGES_OPENED_BY.get(bridge)
    if opened is None:
        return ""
    board, tile, level = opened
    return f"{tile.value} {board.value} {level}"


def supply_step(tile: Tile, level: int) -> float:
    """The share of its base a tile's next supply level adds over this one: the share before its
    BASE_LEVELS up to it, its period's share above."""
    step = level + 1
    if tile in BASE_LEVELS and step <= BASE_LEVELS[tile][0]:
        return BEFORE_BASE[tile][0]
    period = max(i for i, start in enumerate(PERIODS) if start < step)
    return SUPPLY_STEPS[tile][period]


def demand_step(tile: Tile, level: int) -> float:
    """The share of its base a tile's next demand level adds over this one."""
    if tile in BASE_LEVELS and level < BASE_LEVELS[tile][1]:
        return BEFORE_BASE[tile][1]
    return DEMAND_STEPS[tile]


@cache
def supply_factor(tile: Tile, entry: int, level: int) -> float:
    """How many times its base a tile's goods are made at a supply level: its BASE_LEVELS, or the level
    it came at, makes its base, every level above adds its period's share and every level below
    takes its share away."""
    base = BASE_LEVELS.get(tile, (entry, entry))[0]
    added = sum(supply_step(tile, each) for each in range(base, level))
    taken = sum(supply_step(tile, each) for each in range(level, base))
    return 1.0 + added - taken


@cache
def demand_factor(tile: Tile, entry: int, level: int) -> float:
    """How many times its base ordinary buyers want of a tile's goods at a demand level, from its
    BASE_LEVELS, or the level it came at."""
    base = BASE_LEVELS.get(tile, (entry, entry))[1]
    added = sum(demand_step(tile, each) for each in range(base, level))
    taken = sum(demand_step(tile, each) for each in range(level, base))
    return 1.0 + added - taken


def price(supply: float, demand: float) -> float:
    """How many times its base price a unit earns with so much made and wanted."""
    return PRICE_LEVEL * (demand / supply) ** PRICE_POWER / supply**SUPPLY_FALL


@dataclass(frozen=True, slots=True)
class Year:
    """The boards of one year: every tile there is with its levels, what they make of its goods
    and the era."""

    supply: Mapping[Tile, int]
    demand: Mapping[Tile, int]
    made: Mapping[Tile, float]
    wanted: Mapping[Tile, float]
    era: int
    # How many times the boards' price every good fetches (Tiles.markup).
    markup: float = 1.0

    def make_factor(self, good: Good) -> float:
        tile = TILE_OF.get(good)
        return 1.0 if tile is None else self.made.get(tile, 1.0)

    def want_factor(self, need: Need) -> float:
        """How many times its base ordinary buyers want of a need: the average over the tiles of
        the goods meeting it; as much as ever of what belongs to no tile (UNTILED)."""
        tiles = {TILE_OF[good] for good in FITS[need] if good in TILE_OF}
        return sum(self.wanted.get(tile, 1.0) for tile in tiles) / len(tiles) if tiles else 1.0

    def price(self, good: Good) -> float:
        tile = TILE_OF.get(good)
        if tile is None:
            return self.markup * price(1.0, 1.0)
        return self.markup * price(self.made.get(tile, 1.0), self.wanted.get(tile, 1.0))

    @property
    def wagons(self) -> int:
        return ERAS[self.era - 1].wagons


BASE = Year(
    MappingProxyType({}), MappingProxyType({}), MappingProxyType({}), MappingProxyType({}), 1
)


@dataclass
class Tiles:
    """A game's boards, the picks made for next year and every year's boards so far."""

    supply: dict[Tile, int] = field(default_factory=lambda: dict.fromkeys(ERAS[0].tiles, 1))
    demand: dict[Tile, int] = field(default_factory=lambda: dict.fromkeys(ERAS[0].tiles, 1))
    supply_entry: dict[Tile, int] = field(default_factory=lambda: dict.fromkeys(ERAS[0].tiles, 1))
    demand_entry: dict[Tile, int] = field(default_factory=lambda: dict.fromkeys(ERAS[0].tiles, 1))
    era: int = 1
    # The year each era came in.
    era_years: dict[int, int] = field(default_factory=dict)
    years: dict[int, Year] = field(default_factory=dict)
    # The tiles picked to go up on 1 January, in order.
    picks: dict[Board, list[Tile]] = field(
        default_factory=lambda: {Board.SUPPLY: [], Board.DEMAND: []}
    )
    # How many times the boards' price every good fetches, as the game's difficulty sets it.
    markup: float = 1.0
    # Whether everything the demand tiles open is open whatever their levels, as on the boards a
    # sandbox begins on; the levels still open engines and bridges as they would.
    all_open: bool = False

    @classmethod
    def until(cls, year: int) -> Tiles:
        """The boards as the world grows by itself, every year the lowest tiles, up to a year."""
        tiles = cls()
        for each in range(FIRST_YEAR, year + 1):
            tiles.turn(each)
        return tiles

    @property
    def year(self) -> int:
        return max(self.years, default=FIRST_YEAR - 1)

    def mark_up(self, markup: float) -> None:
        """Has every good fetch this many times the boards' price, in every year so far and to
        come."""
        self.markup = markup
        self.years = {year: replace(boards, markup=markup) for year, boards in self.years.items()}
        forget()

    def of_year(self, year: int) -> Year:
        if year < FIRST_YEAR or not self.years:
            return BASE
        return self.years.get(year) or self.years[min(self.year, max(year, FIRST_YEAR))]

    def levels(self, board: Board) -> dict[Tile, int]:
        return self.supply if board == Board.SUPPLY else self.demand

    def can_raise(self, board: Board, tile: Tile, levels: Mapping[Tile, int] | None = None) -> bool:
        """Whether a tile can go up a level on a board: no higher than MOST_APART above the lowest
        one once up."""
        levels = self.levels(board) if levels is None else levels
        return tile in levels and levels[tile] + 1 - min(levels.values()) <= MOST_APART

    def lowest(self, board: Board, levels: Mapping[Tile, int] | None = None) -> Tile:
        levels = self.levels(board) if levels is None else levels
        return min(levels, key=lambda tile: levels[tile])

    def picks_left(self, board: Board) -> int:
        return (SUPPLY_PICKS if board == Board.SUPPLY else DEMAND_PICKS) - len(self.picks[board])

    def planned(self, board: Board) -> dict[Tile, int]:
        """A board's levels once the tiles picked so far go up."""
        levels = dict(self.levels(board))
        for tile in self.picks[board]:
            levels[tile] += 1
        return levels

    def can_pick(self, board: Board, tile: Tile) -> bool:
        return self.picks_left(board) > 0 and self.can_raise(board, tile, self.planned(board))

    def pick(self, board: Board, tile: Tile) -> bool:
        """Picks a tile to go up on 1 January, if it still can."""
        if not self.can_pick(board, tile):
            return False
        self.picks[board].append(tile)
        return True

    def unpick(self, board: Board, tile: Tile) -> None:
        """Takes a pick back, with any made after it that it allowed."""
        picks = self.picks[board]
        if tile in picks:
            kept = picks[: len(picks) - 1 - picks[::-1].index(tile)]
            self.picks[board] = []
            for each in kept:
                self.pick(board, each)

    def price_after(self, board: Board, tile: Tile) -> float:
        """What a unit of a tile's goods would earn next year if it went up a level on a board
        on top of the picks so far."""
        supply = self.planned(Board.SUPPLY)
        demand = self.planned(Board.DEMAND)
        (supply if board == Board.SUPPLY else demand)[tile] += 1
        return self.markup * price(
            supply_factor(tile, self.supply_entry[tile], supply[tile]),
            demand_factor(tile, self.demand_entry[tile], demand[tile]),
        )

    def planned_price(self, tile: Tile) -> float:
        """What a unit of a tile's goods will earn next year once the picks so far go up."""
        return self.markup * price(
            supply_factor(tile, self.supply_entry[tile], self.planned(Board.SUPPLY)[tile]),
            demand_factor(tile, self.demand_entry[tile], self.planned(Board.DEMAND)[tile]),
        )

    def turn(self, year: int) -> list[str]:
        """Begins a year: the tiles picked go up, the lowest for the picks left, and an era
        comes once every supply tile is at its level. Returns what that brought, in words."""
        news = []
        for board in Board:
            levels = self.levels(board)
            for tile in self.picks[board]:
                if self.can_raise(board, tile):
                    levels[tile] += 1
            for _ in range(self.picks_left(board)):
                levels[self.lowest(board)] += 1
            self.picks[board] = []
        while self.era < len(ERAS):
            supply_low = min(self.supply.values())
            coming = ERAS[self.era]
            if supply_low < coming.level:
                break
            self.era += 1
            self.era_years[self.era] = year
            demand_low = min(self.demand.values())
            for tile in coming.tiles:
                self.supply[tile] = self.supply_entry[tile] = supply_low
                self.demand[tile] = self.demand_entry[tile] = demand_low
            news.append(era_news(coming))
        self.years[year] = self._snapshot()
        return news

    def _snapshot(self) -> Year:
        return Year(
            MappingProxyType(dict(self.supply)),
            MappingProxyType(dict(self.demand)),
            MappingProxyType(
                {t: supply_factor(t, self.supply_entry[t], lv) for t, lv in self.supply.items()}
            ),
            MappingProxyType(
                {t: demand_factor(t, self.demand_entry[t], lv) for t, lv in self.demand.items()}
            ),
            self.era,
            self.markup,
        )


def era_news(era: Era) -> str:
    number = ERAS.index(era) + 1
    new = ", ".join(tile.value for tile in era.tiles)
    tiles = f" and new tiles: {new}" if new else ""
    goods = [good.value for good in Good if good_era(good) == number]
    made = f" From now on buildings make {', '.join(goods)}." if goods else ""
    return f"A new era: wagons of generation {era.wagons}{tiles}.{made}"


# The world as it grows by itself, far enough for any year a game asks about.
_WORLD = Tiles.until(FIRST_YEAR)
_active: Tiles | None = None


def world() -> Tiles:
    return _active if _active is not None else _WORLD


def of_year(year: int) -> Year:
    """The boards of a year: of the game in play, or as the world grows by itself."""
    tiles = world()
    if year > tiles.year and tiles is _WORLD:
        for each in range(tiles.year + 1, year + 1):
            tiles.turn(each)
    return tiles.of_year(year)


def activate(tiles: Tiles | None) -> None:
    """Makes a game's boards the ones every year is asked of; None for the world growing by
    itself."""
    global _active
    _active = tiles
    forget()


def goods_of(tiles: Iterable[Tile]) -> list[Good]:
    return [good for tile in tiles for good in TILE_GOODS[tile]]


# Goods that stop meeting a need once a demand tile is at a level: from the ninth level of coal,
# about 1890, towns heat with coal, gas and electricity and no longer burn logs.
DROPS: Mapping[tuple[Need, Good], tuple[Tile, int]] = MappingProxyType(
    {(Need.HEATING, G.LOGS): (Tile.COAL, 9)}
)


def dropped(need: Need, good: Good, year: int) -> bool:
    """Whether a good no longer meets a need in a year (DROPS)."""
    drop = DROPS.get((need, good))
    if drop is None:
        return False
    tile, level = drop
    return of_year(year).demand.get(tile, 0) >= level


@year_cached
def handed_out(need: Need, year: int) -> tuple[Good, ...]:
    """The goods meeting a need in a year in the order they are handed out (HANDED_OUT), without
    those that no longer meet it (DROPS)."""
    return tuple(good for good in HANDED_OUT[need] if not dropped(need, good, year))


def opens(kind: BuildingKind, need: Need, year: int) -> bool:
    """Whether a kind of building takes a need in a year as far as the demand board goes: always,
    unless a tile opens it (UNLOCKS) and is not at its level yet."""
    unlock = UNLOCKS.get((kind, need))
    if unlock is None or world().all_open:
        return True
    tile, level = unlock
    return of_year(year).demand.get(tile, 0) >= level


def kind_opened(kind: BuildingKind, year: int) -> bool:
    """Whether a kind of works can come up in a year as far as the demand board goes: always,
    unless a tile opens it (KIND_OPENED_BY) and is not at its level yet."""
    opened = KIND_OPENED_BY.get(kind)
    if opened is None or world().all_open:
        return True
    tile, level = opened
    return of_year(year).demand.get(tile, 0) >= level


def opened_from(kind: BuildingKind, need: Need) -> str:
    """From when a kind of building takes a need, in a few words: the demand tile level that opens
    it, the era of its goods, its year, or "" for always."""

    unlock = UNLOCKS.get((kind, need))
    if unlock is not None:
        tile, level = unlock
        return f"{tile.value} demand {level}"
    era = need_era(need)
    if era > 1:
        return f"era {era}"
    year = need_year(kind, need)
    return str(year) if year else ""


# The era each tile comes in, and goods that come in a later era than their tile.
TILE_ERAS: Mapping[Tile, int] = MappingProxyType(
    {tile: number for number, era in enumerate(ERAS, 1) for tile in era.tiles}
)
GOOD_ERAS: Mapping[Good, int] = MappingProxyType(
    {
        G.PLANES: 5,
        G.TANKS: 5,
        G.SILVER: 1,
        G.GOLD: 1,
        G.GUNS: 2,
        G.ELECTRICITY: 3,
        G.FAITH: 1,
        G.ENTERTAINMENT: 1,
    }
)
# Buildings there only to buy a later era's goods, which come in with them.
ERA_BUYERS = frozenset({K.CAR_DEALER})
# Kinds of building that come in an era of their own: coal power plants with the third, diesel
# ones with the fifth and gas ones with the sixth.
KIND_ERAS: Mapping[BuildingKind, int] = MappingProxyType(
    {K.POWER_PLANT: 3, K.DIESEL_POWER_PLANT: 5, K.GAS_POWER_PLANT: 6}
)


@cache
def good_era(good: Good) -> int:
    era = GOOD_ERAS.get(good)
    return TILE_ERAS[TILE_OF[good]] if era is None else era


@cache
def need_era(need: Need) -> int:
    """The era a need comes in: that of the first good meeting it, the first for work, which no
    good meets."""
    return min((good_era(good) for good in FITS[need]), default=1)


@cache
def kind_era(kind: BuildingKind) -> int:
    """The era a kind of building comes in: that of the first good it makes, or of the last it
    must buy if it is there only for those, or its own (KIND_ERAS); the first era for the rest."""
    if kind in KIND_ERAS:
        return KIND_ERAS[kind]
    made = MAKES.get(kind)
    if made:
        return min(good_era(good) for good in made)
    if kind in ERA_BUYERS:
        return max(need_era(need) for need in NEEDS[kind])
    return 1


def entry_want(kind: BuildingKind, need: Need) -> float:
    """How many times its base ordinary buyers wanted of a need when a kind of building came in
    with its era, from which it wants more as the demand tile rises: 1 for the first era, or an
    era that has not come."""
    era = kind_era(kind)
    year = world().era_years.get(era) if era > 1 else None
    return of_year(year).want_factor(need) if year is not None else 1.0


def era_come(era: int, year: int) -> bool:
    """Whether an era has come by a year: the first one always has."""
    return era <= 1 or of_year(year).era >= era


def unlocks_of(tile: Tile) -> list[tuple[int, BuildingKind, Need]]:
    """Every buyer a demand tile opens, by the level that opens it."""
    return sorted(
        ((level, kind, need) for (kind, need), (of, level) in UNLOCKS.items() if of == tile),
        key=lambda unlock: (unlock[0], unlock[1].value, unlock[2].value),
    )
