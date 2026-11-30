"""The goods of the game (railroads.sim.economy trades them): what every building makes and
needs, what each good earns, and the order a month's trade goes in.

Buildings need needs (NEEDS), each met by one or more goods (FITS): any food good feeds a house,
any fruit fills a cannery, wool, cotton or flax a textile mill. Some needs start only in later
years (NEED_YEARS), a few only for one kind of building (KIND_NEED_YEARS), and some kinds of
building start to take a need only once its tile's demand reaches a level (railroads.sim.tiles
UNLOCKS, need_open). Farms, orchards, date
palms, banana plantations, sugar fields, potato farms, rice paddies and maize fields grow food
(MAKES); mines dig coal, logging camps fell logs, pits and quarries dig clay, limestone and sand; ports give and
take goods of their own (railroads.sim.ports). Homes burn logs as they are, but every other
building takes only sawn wood.

Processors turn their inputs into something else by a recipe (RECIPES): steel mills coal and
iron ore into steel, canneries fruit and steel into cans, sawmills logs into planks and wood
chips, paper mills wood chips into paper, factories planks and steel into goods, big factories
steel and copper, mega factories steel, copper and machinery. An input whose need
starts later is left out of a recipe until its year.

What a building needs is split in two. Its demands (demands_of) are what it must get to be
satisfied; a home's are food, common goods and heating (HOMES). Its bonus goods (bonus_of, from BONUS_NEEDS) it can do without, but each one it gets
raises its satisfaction above what its demands give (railroads.sim.economy). A processor's
inputs make what it makes; its only bonus goods are those it builds with (WORKS_BONUSES), as
bricks and cement for factories. A building that makes nothing whose every need is
a bonus good keeps them all as demands, since getting them is what it is there for. A building
that makes goods has boosts instead (boosts_of): what it can do without but makes up to BOOST_MOST
more with, as barrels for a brewery, wheat or maize for animals and planks for mines.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from types import MappingProxyType

from railroads.sim.constructions import MERGED, BuildingKind
from railroads.sim.keyed import Keyed
from railroads.sim.year_caches import on_forget


class Good(Keyed):
    WHEAT = "wheat"
    APPLES = "apples"
    BANANAS = "bananas"
    DATES = "dates"
    ORANGES = "oranges"
    SUGAR = "sugar"
    HONEY = "honey"
    FISH = "fish"
    CANS = "cans"
    BREAD = "bread"
    LOGS = "logs"
    PLANKS = "planks"
    WOOD_CHIPS = "wood chips"
    COAL = "coal"
    IRON = "iron ore"
    COPPER = "copper"
    GOLD = "gold"
    DIAMONDS = "diamonds"
    SILVER = "silver"
    OIL = "oil"
    SALT = "salt"
    WOOL = "wool"
    COTTON = "cotton"
    GRAPES = "grapes"
    COFFEE = "coffee"
    RUBBER = "rubber"
    WAX = "wax"
    FERTILISER = "fertiliser"
    INCENSE = "incense"
    FURS = "furs"
    SILK = "silk"
    COCOA = "cocoa"
    STEEL = "steel"
    TOOLS = "tools"
    FUEL = "fuel"
    GAS = "gas"
    CHEMICALS = "chemicals"
    FURNITURE = "furniture"
    CLOTHES = "clothes"
    BARRELS = "barrels"
    WINE = "wine"
    ELECTRONICS = "electronics"
    CARS = "cars"
    GUNS = "guns"
    TANKS = "tanks"
    PLANES = "planes"
    GOODS = "goods"
    CLAY = "clay"
    LIMESTONE = "limestone"
    SAND = "sand"
    POTATOES = "potatoes"
    RICE = "rice"
    SOYBEANS = "soybeans"
    MAIZE = "maize"
    SOY_SAUCE = "soy sauce"
    TOFU = "tofu"
    MISO = "miso"
    TEA = "tea"
    DRIED_FISH = "dried fish"
    CATTLE = "cattle"
    PIGS = "pigs"
    CHICKENS = "chickens"
    EGGS = "eggs"
    SHEEP = "sheep"
    FLAX = "flax"
    HOPS = "hops"
    MACHINERY = "machinery"
    BRICKS = "bricks"
    CEMENT = "cement"
    GLASS = "glass"
    BEER = "beer"
    VODKA = "vodka"
    SAKE = "sake"
    LEATHER = "leather"
    SHOES = "shoes"
    PLASTICS = "plastics"
    APPLIANCES = "appliances"
    PAPER = "paper"
    NEWSPAPERS = "newspapers"
    REFINED_SUGAR = "refined sugar"
    PORCELAIN = "porcelain"
    MEAT = "meat"
    MILK = "milk"
    DAIRY = "dairy products"
    POTS = "pots"
    STOVE_TILES = "stove tiles"
    CASTINGS = "castings"
    SAUSAGES = "sausages"
    LUXURIES = "luxury goods"
    JUICE = "juice"
    COLA = "cola"
    PASSENGERS = "passengers"
    MAIL = "mail"


class Need(Keyed):
    FOOD = "food"
    WHEAT = "wheat"
    FEED = "feed"
    FRUIT = "fruit"
    FIBRE = "fibre"
    LOGS = "logs"
    PLANKS = "planks"
    WOOD_CHIPS = "wood chips"
    COAL = "coal"
    IRON = "iron ore"
    COPPER = "copper"
    GOLD = "gold"
    DIAMONDS = "diamonds"
    SILVER = "silver"
    PRECIOUS = "precious metals"
    BULLION = "bullion"
    OIL = "oil"
    SALT = "salt"
    GRAPES = "grapes"
    COFFEE = "coffee"
    RUBBER = "rubber"
    WAX = "wax"
    FERTILISER = "fertiliser"
    INCENSE = "incense"
    FURS = "furs"
    SILK = "silk"
    COCOA = "cocoa"
    STEEL = "steel"
    TOOLS = "tools"
    FUEL = "fuel"
    CHEMICALS = "chemicals"
    FURNITURE = "furniture"
    CLOTHES = "clothes"
    BARRELS = "barrels"
    WINE = "wine"
    ELECTRONICS = "electronics"
    CARS = "cars"
    GUNS = "guns"
    TANKS = "tanks"
    PLANES = "planes"
    GOODS = "goods"
    SUGAR = "sugar"
    POTATOES = "potatoes"
    RICE = "rice"
    SOYBEANS = "soybeans"
    SOY_SAUCE = "soy sauce"
    HOT_DRINKS = "hot drinks"
    FISH = "fish"
    CLAY = "clay"
    LIMESTONE = "limestone"
    SAND = "sand"
    LIVESTOCK = "livestock"
    ANIMALS = "animals"
    HOPS = "hops"
    MACHINERY = "machinery"
    BRICKS = "bricks"
    CEMENT = "cement"
    GLASS = "glass"
    BEER = "beer"
    VODKA = "vodka"
    SAKE = "sake"
    LEATHER = "leather"
    SHOES = "shoes"
    PLASTICS = "plastics"
    APPLIANCES = "appliances"
    PAPER = "paper"
    NEWSPAPERS = "newspapers"
    REFINED_SUGAR = "refined sugar"
    PORCELAIN = "porcelain"
    GAS = "gas"
    HEATING = "heating"
    BOILER_FUEL = "boiler fuel"
    MILK = "milk"
    MEAT = "meat"
    POTS = "pots"
    STOVE_TILES = "stove tiles"
    CASTINGS = "castings"
    LUXURIES = "luxury goods"
    COMMON = "common goods"
    ALCOHOL = "alcohol"
    PASSENGERS = "passengers"
    MAIL = "mail"
    APPLES = "apples"
    BANANAS = "bananas"
    DATES = "dates"
    ORANGES = "oranges"
    CHICKENS = "chickens"
    TOFU = "tofu"
    MISO = "miso"
    DAIRY = "dairy products"
    SAUSAGES = "sausages"
    CANS = "cans"
    WOOL = "wool"
    JUICE = "juice"
    COLA = "cola"
    COTTON = "cotton"
    FLAX = "flax"
    TEA = "tea"
    MAIZE = "maize"


# Needs only ports feel, for goods no other building needs on their own
# (railroads.sim.ports): a port may take or ship any good.
PORT_NEEDS = (
    Need.APPLES,
    Need.BANANAS,
    Need.DATES,
    Need.ORANGES,
    Need.CHICKENS,
    Need.TOFU,
    Need.MISO,
    Need.DAIRY,
    Need.SAUSAGES,
    Need.CANS,
    Need.WOOL,
    Need.JUICE,
    Need.COTTON,
    Need.FLAX,
    Need.TEA,
    Need.MAIZE,
)


FRUITS = (Good.APPLES, Good.BANANAS, Good.DATES, Good.ORANGES, Good.GRAPES, Good.SUGAR)

FOODS = (
    Good.WHEAT,
    *FRUITS,
    Good.HONEY,
    Good.FISH,
    Good.CANS,
    Good.BREAD,
    Good.POTATOES,
    Good.RICE,
    Good.MAIZE,
    Good.TOFU,
    Good.MISO,
    Good.DRIED_FISH,
    Good.MEAT,
    Good.EGGS,
    Good.MILK,
    Good.DAIRY,
    Good.SAUSAGES,
    Good.JUICE,
    Good.SOY_SAUCE,
)

# Everyday things for the home: any of them meets a home's need for common goods.
COMMON_GOODS = (
    Good.CLOTHES,
    Good.SHOES,
    Good.FURNITURE,
    Good.POTS,
    Good.STOVE_TILES,
    Good.CASTINGS,
)


# Food made from other goods; the rest of the food is grown, caught or gathered.
PROCESSED_FOODS = (
    Good.CANS,
    Good.BREAD,
    Good.MEAT,
    Good.DAIRY,
    Good.SAUSAGES,
    Good.JUICE,
    Good.TOFU,
    Good.MISO,
    Good.DRIED_FISH,
    Good.SOY_SAUCE,
)


class General(Keyed):
    """A car for a whole kind of goods (railroads.sim.trains), which takes whichever of them pays
    best where the train goes next."""

    FOOD = "general food"
    PROCESSED_FOOD = "general processed food"
    COMMON = "general common goods"


GENERAL_GOODS: Mapping[General, tuple[Good, ...]] = MappingProxyType(
    {
        General.FOOD: tuple(good for good in FOODS if good not in PROCESSED_FOODS),
        General.PROCESSED_FOOD: PROCESSED_FOODS,
        General.COMMON: COMMON_GOODS,
    }
)

# The goods that meet each need.
FITS: Mapping[Need, tuple[Good, ...]] = MappingProxyType(
    {
        **{need: (Good(need.value),) for need in Need if need.value in Good._value2member_map_},
        Need.FOOD: FOODS,
        Need.COMMON: COMMON_GOODS,
        Need.FRUIT: FRUITS,
        Need.ALCOHOL: (Good.BEER, Good.WINE, Good.VODKA, Good.SAKE),
        Need.HOT_DRINKS: (Good.COFFEE, Good.TEA, Good.COCOA),
        Need.LUXURIES: (Good.LUXURIES, Good.PORCELAIN, Good.FURS),
        Need.FIBRE: (Good.WOOL, Good.COTTON, Good.FLAX),
        Need.LIVESTOCK: (Good.CATTLE, Good.SHEEP),
        Need.FEED: (Good.WHEAT, Good.MAIZE),
        Need.PRECIOUS: (Good.GOLD, Good.SILVER, Good.DIAMONDS),
        Need.BULLION: (Good.GOLD, Good.SILVER),
        Need.ANIMALS: (Good.CATTLE, Good.PIGS, Good.CHICKENS, Good.SHEEP),
        Need.HEATING: (Good.LOGS, Good.COAL, Good.GAS, Good.FUEL),
        Need.BOILER_FUEL: (Good.COAL, Good.OIL, Good.GAS),
    }
)

# The year needs of the first era start to be felt, where that is after history begins; the needs
# of later eras come with their goods (railroads.sim.tiles.need_era, need_exists).
NEED_YEARS: Mapping[Need, int] = MappingProxyType(
    {
        Need.PAPER: 1150,
        Need.VODKA: 1600,
        Need.NEWSPAPERS: 1600,
        Need.COAL: 1700,
        Need.LUXURIES: 1700,
        Need.CASTINGS: 1800,
        Need.COFFEE: 1700,
        Need.HOT_DRINKS: 1700,
        Need.CLOTHES: 1780,
        Need.REFINED_SUGAR: 1800,
        Need.SHOES: 1850,
    }
)

# Needs a kind of building feels only from a later year than everyone else.
# Diesel fuel lets what makes goods from the land make up to DIESEL_BOOST more (DIESEL_USERS): farms,
# mines, quarries, logging camps and sawmills (RECIPES) once the oil and fuel tile opens it for them
# (railroads.sim.tiles.UNLOCKS), fisheries and ports from MOTOR_BOAT_YEAR.
DIESEL_BOOST = 0.5
MOTOR_BOAT_YEAR = 1910
DIESEL_USERS: Mapping[BuildingKind, tuple[float, int]] = MappingProxyType(
    {
        BuildingKind.FARM: (1.2, 0),
        BuildingKind.POTATO_FARM: (1.2, 0),
        BuildingKind.RICE_PADDY: (1.2, 0),
        BuildingKind.SOY_FIELD: (1.2, 0),
        BuildingKind.MAIZE_FIELD: (1.2, 0),
        BuildingKind.MINE: (3.0, 0),
        BuildingKind.IRON_MINE: (3.0, 0),
        BuildingKind.COPPER_MINE: (3.0, 0),
        BuildingKind.GOLD_MINE: (1.2, 0),
        BuildingKind.DIAMOND_MINE: (1.2, 0),
        BuildingKind.SALT_WORKS: (3.0, 0),
        BuildingKind.CLAY_PIT: (3.0, 0),
        BuildingKind.LIMESTONE_QUARRY: (3.0, 0),
        BuildingKind.SAND_PIT: (3.0, 0),
        BuildingKind.LOGGING_CAMP: (2.0, 0),
        BuildingKind.FISHERY: (1.2, MOTOR_BOAT_YEAR),
        BuildingKind.PORT: (6.0, MOTOR_BOAT_YEAR),
        BuildingKind.BIG_PORT: (12.0, MOTOR_BOAT_YEAR),
        BuildingKind.MEGA_PORT: (25.0, MOTOR_BOAT_YEAR),
    }
)
# Boosts of what makes goods from the land that make up to so much more each, whatever else
# boosts it; its other boosts share BOOST_MOST between them.
LAND_BOOST_MOST: Mapping[Need, float] = MappingProxyType({Need.FUEL: DIESEL_BOOST})
# Boosts a kind of building that makes goods from the land takes, everyone's alike, and the most
# more each makes it make, whatever else boosts it: machinery lets a logging camp fell twice the
# logs.
KIND_BOOST_MOST: Mapping[tuple[BuildingKind, Need], float] = MappingProxyType(
    {
        (BuildingKind.LOGGING_CAMP, Need.MACHINERY): 1.0,
        (BuildingKind.MINE, Need.MACHINERY): 0.5,
        (BuildingKind.IRON_MINE, Need.MACHINERY): 0.5,
        (BuildingKind.FARM, Need.FERTILISER): 0.5,
        (BuildingKind.PIG_FARM, Need.POTATOES): 0.5,
    }
)
# Boosts only the buildings the player controls take, once their tile opens them
# (railroads.sim.tiles.UNLOCKS), and the most more each makes them make.
OWNED_BOOSTS: Mapping[tuple[BuildingKind, Need], float] = MappingProxyType(
    {
        (BuildingKind.FARM, Need.LIMESTONE): 0.5,
        (BuildingKind.FARM, Need.MACHINERY): 2.0,
        (BuildingKind.SHEEP_FARM, Need.MACHINERY): 1.0,
    }
)

# The year potatoes come to Europe, and pig farms are fed them (railroads.sim.ladders.POTATO_FARMS).
POTATO_YEAR = 1600
KIND_NEED_YEARS: Mapping[tuple[BuildingKind, Need], int] = MappingProxyType(
    {
        **{(kind, Need.FUEL): year for kind, (_, year) in DIESEL_USERS.items() if year},
        (BuildingKind.PIG_FARM, Need.POTATOES): POTATO_YEAR,
    }
)

# Goods a kind of building makes only from a later year than everyone else.
KIND_GOOD_YEARS: Mapping[tuple[BuildingKind, Good], int] = MappingProxyType({})


def good_exists(good: Good, year: int) -> bool:
    """Whether a good is made in a year: once its era has come (railroads.sim.tiles.good_era)."""
    from railroads.sim.tiles import era_come, good_era

    return era_come(good_era(good), year)


def need_exists(need: Need, year: int) -> bool:
    """Whether a need is felt in a year: once its year has come (NEED_YEARS) and the era of its
    goods (railroads.sim.tiles.need_era)."""
    from railroads.sim.tiles import era_come, need_era

    return NEED_YEARS.get(need, 0) <= year and era_come(need_era(need), year)


# What carrying a unit of each good to a building that takes it earns, at full satisfaction
# (freight_of); goods left out earn CARGO_PRICE. Their market price is MARKET_TIMES as much, and
# freight FREIGHT_SHARE of that.
CARGO_PRICE = 30.0
MARKET_TIMES = 5.0
FREIGHT_SHARE = 0.2

PRICES: Mapping[Good, float] = MappingProxyType(
    {
        Good.WHEAT: 4,
        Good.APPLES: 16,
        Good.BANANAS: 16,
        Good.DATES: 16,
        Good.ORANGES: 16,
        Good.SUGAR: 20,
        Good.FISH: 16,
        Good.CANS: 30,
        Good.BREAD: 2.2,
        Good.CLAY: 5.6,
        Good.LIMESTONE: 8.4,
        Good.SAND: 8.4,
        Good.POTATOES: 12,
        Good.RICE: 4,
        Good.SOYBEANS: 12,
        Good.MAIZE: 4,
        Good.SOY_SAUCE: 22.6,
        Good.TOFU: 12,
        Good.MISO: 18.8,
        Good.TEA: 60,
        Good.DRIED_FISH: 20,
        Good.CATTLE: 30,
        Good.PIGS: 22,
        Good.CHICKENS: 10,
        Good.EGGS: 12,
        Good.MILK: 10,
        Good.DAIRY: 12,
        Good.POTS: 13.2,
        Good.STOVE_TILES: 45.5,
        Good.CASTINGS: 62.5,
        Good.SAUSAGES: 22,
        Good.JUICE: 46.6,
        Good.COLA: 50,
        Good.LUXURIES: 500,
        Good.SHEEP: 25,
        Good.MEAT: 9.6,
        Good.FLAX: 34.8,
        Good.HOPS: 18,
        Good.MACHINERY: 352,
        Good.BRICKS: 95.2,
        Good.CEMENT: 291,
        Good.GLASS: 31.8,
        Good.BEER: 7.2,
        Good.VODKA: 180,
        Good.SAKE: 24,
        Good.LEATHER: 40,
        Good.SHOES: 242,
        Good.PLASTICS: 60,
        Good.APPLIANCES: 500,
        Good.PAPER: 24,
        Good.NEWSPAPERS: 11.6,
        Good.REFINED_SUGAR: 50,
        Good.PORCELAIN: 36.6,
        Good.COAL: 15,
        Good.LOGS: 10,
        Good.PLANKS: 15,
        Good.WOOD_CHIPS: 15,
        Good.IRON: 19.4,
        Good.SALT: 25,
        Good.WOOL: 30,
        Good.GRAPES: 20,
        Good.OIL: 26.4,
        Good.COTTON: 31,
        Good.COPPER: 45,
        Good.RUBBER: 43,
        Good.COFFEE: 33.8,
        Good.STEEL: 119,
        Good.FUEL: 30,
        Good.GAS: 15,
        Good.CHEMICALS: 59.1,
        Good.FERTILISER: 25,
        Good.FURNITURE: 156,
        Good.CLOTHES: 110,
        Good.TOOLS: 222,
        Good.GOODS: 227,
        Good.WINE: 640,
        Good.HONEY: 20,
        Good.BARRELS: 31.2,
        Good.WAX: 45.2,
        Good.INCENSE: 77.2,
        Good.ELECTRONICS: 250,
        Good.PASSENGERS: 15,
        Good.MAIL: 40,
        Good.GOLD: 260,
        Good.DIAMONDS: 3000,
        Good.SILVER: 100,
        Good.FURS: 40,
        Good.SILK: 30,
        Good.COCOA: 16,
        Good.CARS: 7500,
        Good.GUNS: 187,
        Good.TANKS: 12_600,
        Good.PLANES: 19_000,
    }
)


def price_of(good: Good) -> float:
    """A unit of a good's market price: what the player's own buildings sell it to their stations
    for, MARKET_TIMES its PRICES."""
    return MARKET_TIMES * PRICES.get(good, CARGO_PRICE)


def freight_of(good: Good) -> float:
    """What carrying a unit of a good to a building that takes it earns: FREIGHT_SHARE of its
    market price, before what the buyer's satisfaction adds (railroads.sim.trade.worth_to)."""
    return FREIGHT_SHARE * price_of(good)


# The goods meeting each need in the order stations hand them out: the most valuable first, so
# meat feeds a house before wheat does.
HANDED_OUT: Mapping[Need, tuple[Good, ...]] = MappingProxyType(
    {need: tuple(sorted(goods, key=price_of, reverse=True)) for need, goods in FITS.items()}
)

# Passengers and mail come and go at stations (railroads.sim.growth) and are never shared out
# between buildings.
TRAVELLERS = (Good.PASSENGERS, Good.MAIL)


# How much more a building makes with all of what boosts it (boosts_of): its share of its boosts
# times this, unless its recipe says otherwise.
BOOST_MOST = 1.0
# Factories pack what they make in paper once the mail and press tile opens it for them
# (railroads.sim.tiles.UNLOCKS), and make up to PACKAGING_MOST more for it.
PACKAGING: Mapping[Need, float] = MappingProxyType({Need.PAPER: 0.1})
PACKAGING_MOST = 0.5
# Furniture makers polish and shoe works blacken with wax, which makes them make up to this
# much more; furniture makers share it with the leather they upholster with.
WAX_BOOST = 0.25
# Car works upholster their seats with leather, which makes them make up to this much more.
SEATS_BOOST = 0.25
# Machine and car works build on cast frames and engine blocks, which make them make up to this
# much more; car works share it with the leather for their seats.
CASTINGS_BOOST = 0.25


@dataclass(frozen=True, slots=True)
class Recipe:
    """What a processor makes, the most of it one building makes in a month, and how much of
    each input every unit of it takes; the inputs it can do without that make it make up to
    boost_most more (boosts), and how much of each every unit it makes takes for that; and the
    inputs another can stand in for (swaps), with how many times as much every unit of the
    other inputs makes with it: plastic for glass at a juice works makes twice the juice from
    the same fruit, and a swap may start only in a later year (swaps_from): gas for coal at a
    steel mill once ore can be reduced with gas. Boosts in `takes_more` let it take in more instead, up to so much more
    each, making as much from every unit of its inputs: machinery lets a sawmill saw twice the
    logs, chemicals let a paper mill pulp twice the wood chips. What else every unit made leaves
    over it offers too (also): the wood chips of the planks a sawmill saws. A works that can
    make something else by another recipe (other) shares its month between the two: it makes
    by the other first, as far as its inputs allow, and by this one in the time left, so a
    textile mill weaving silk into luxury goods makes that much less clothing."""

    makes: Good
    most: float
    per_unit: Mapping[Need, float]
    boosts: Mapping[Need, float] = field(default_factory=dict)
    swaps: Mapping[Need, tuple[Need, float]] = field(default_factory=dict)
    boost_most: float = BOOST_MOST
    takes_more: Mapping[Need, float] = field(default_factory=dict)
    also: Mapping[Good, float] = field(default_factory=dict)
    other: Recipe | None = None
    swaps_from: Mapping[Need, int] = field(default_factory=dict)

    def inputs(self, year: int) -> Mapping[Need, float]:
        """What every unit takes in a given year: an input whose need starts later is left out
        until then."""
        return _inputs(self, year)

    def swaps_in(self, year: int) -> dict[Need, tuple[Need, float]]:
        """The swaps of inputs there are in a given year: both needs must have started, and the
        swap's own year must have come."""
        inputs = self.inputs(year)
        return {
            need: (swap, times)
            for need, (swap, times) in self.swaps.items()
            if need in inputs and need_exists(swap, year) and self.swaps_from.get(swap, 0) <= year
        }

    def takes(self, year: int) -> set[Need]:
        """Every input it takes in a given year, those that stand in for others included."""
        other = set() if self.other is None else self.other.takes(year)
        return set(self.inputs(year)) | {swap for swap, _ in self.swaps_in(year).values()} | other

    @property
    def every_need(self) -> set[Need]:
        """Every need it ever takes in: inputs, boosts and the inputs standing in for others."""
        other = set() if self.other is None else self.other.every_need
        return {*self.per_unit, *self.boosts, *(swap for swap, _ in self.swaps.values()), *other}

    def needs(self) -> dict[Need, float]:
        """What one building takes in a month to make the most it can: of an input another can
        stand in for, as much of either."""
        needs = {
            need: self.most * amount for need, amount in {**self.per_unit, **self.boosts}.items()
        }
        for need, (swap, times) in self.swaps.items():
            needs[swap] = self.most * self.per_unit[need] / times
        if self.other is not None:
            needs.update(self.other.needs())
        return needs


_RECIPE_INPUTS: dict[tuple[int, int], tuple[Recipe, Mapping[Need, float]]] = {}
on_forget(_RECIPE_INPUTS.clear)


def _inputs(recipe: Recipe, year: int) -> Mapping[Need, float]:
    """A recipe's inputs in a year, worked out once for each year and kept with the recipe."""
    kept = _RECIPE_INPUTS.get((id(recipe), year))
    if kept is None or kept[0] is not recipe:
        inputs = {
            need: amount for need, amount in recipe.per_unit.items() if need_exists(need, year)
        }
        kept = _RECIPE_INPUTS[(id(recipe), year)] = (recipe, MappingProxyType(inputs))
    return kept[1]


# How many works of a kind merge into the next size up (railroads.sim.constructions.MERGED):
# makers of food three, others two; and how much more than they made apart the merged one makes.
MERGING = 2
FOOD_MERGING = 3
MERGE_BONUS = 1.25


def merging(recipe: Recipe) -> int:
    """How many works making by this recipe merge into one the next size up."""
    return FOOD_MERGING if recipe.makes in FOODS else MERGING


def _with_merged(recipes: dict[BuildingKind, Recipe]) -> dict[BuildingKind, Recipe]:
    """The recipes with those of every big and mega works: the same inputs a unit, making as
    much as the works merged into it, and MERGE_BONUS more with each size."""
    merged = dict(recipes)
    for kind, sizes in MERGED.items():
        recipe = recipes[kind]
        for step, grown in enumerate(sizes, start=1):
            times = (merging(recipe) * MERGE_BONUS) ** step
            other = recipe.other and replace(recipe.other, most=recipe.other.most * times)
            merged[grown] = replace(recipe, most=recipe.most * times, other=other)
    return merged


# The year steel mills start to reduce ore with gas in place of coal.
GAS_REDUCTION_YEAR = 1970

# A sawmill saws a plank from every log, up to SAWMILL_MOST a month, and leaves a load of wood
# chips over from every LOGS_A_CHIP.
SAWMILL_MOST = 25
LOGS_A_CHIP = 5

RECIPES: Mapping[BuildingKind, Recipe] = MappingProxyType(
    _with_merged(
        {
            BuildingKind.STEEL_MILL: Recipe(
                Good.STEEL,
                30,
                {Need.IRON: 1.25, Need.COAL: 2.5},
                swaps={Need.COAL: (Need.GAS, 1.0)},
                swaps_from={Need.GAS: GAS_REDUCTION_YEAR},
            ),
            BuildingKind.POTTER: Recipe(Good.POTS, 25, {Need.CLAY: 0.5}),
            BuildingKind.TILE_WORKS: Recipe(
                Good.STOVE_TILES, 20, {Need.CLAY: 0.5, Need.SAND: 0.25}
            ),
            BuildingKind.FOUNDRY: Recipe(Good.CASTINGS, 5, {Need.IRON: 0.38, Need.SAND: 0.19}),
            BuildingKind.DAIRY: Recipe(Good.DAIRY, 70, {Need.MILK: 0.66}),
            BuildingKind.SAUSAGE_MAKER: Recipe(
                Good.SAUSAGES, 150, {Need.MEAT: 0.4, Need.SALT: 0.2}
            ),
            BuildingKind.CARPET_WEAVER: Recipe(Good.LUXURIES, 3, {Need.FIBRE: 4.0}),
            BuildingKind.CLOCK_MAKER: Recipe(
                Good.LUXURIES, 3, {Need.COPPER: 2.0, Need.GLASS: 1.0}, {Need.PRECIOUS: 0.05}
            ),
            BuildingKind.MIRROR_MAKER: Recipe(
                Good.LUXURIES, 3, {Need.GLASS: 2.4}, {Need.PRECIOUS: 0.05}
            ),
            BuildingKind.JEWELLER: Recipe(Good.LUXURIES, 10, {Need.PRECIOUS: 1.0}),
            BuildingKind.SCULPTOR: Recipe(Good.LUXURIES, 1, {Need.LIMESTONE: 15.0}),
            BuildingKind.PERFUMERY: Recipe(
                Good.LUXURIES, 2, {Need.INCENSE: 0.55, Need.CHEMICALS: 0.55, Need.GLASS: 0.55}
            ),
            BuildingKind.CHOCOLATE_FACTORY: Recipe(
                Good.LUXURIES, 1, {Need.COCOA: 2.2, Need.REFINED_SUGAR: 1.1, Need.MILK: 1.1}
            ),
            BuildingKind.CRYSTAL_GLASSWORKS: Recipe(
                Good.LUXURIES, 2, {Need.GLASS: 2.5, Need.SAND: 1.25}
            ),
            BuildingKind.PIANO_FACTORY: Recipe(
                Good.LUXURIES, 4, {Need.PLANKS: 0.57, Need.CASTINGS: 0.28, Need.FIBRE: 0.14}
            ),
            BuildingKind.FASHION_HOUSE: Recipe(
                Good.LUXURIES, 4, {Need.CLOTHES: 0.15, Need.SHOES: 0.075}
            ),
            BuildingKind.SADDLER: Recipe(Good.LUXURIES, 3, {Need.LEATHER: 4.0}),
            BuildingKind.GUN_FACTORY: Recipe(Good.GUNS, 60, {Need.STEEL: 0.54, Need.PLANKS: 0.27}),
            BuildingKind.TANK_FACTORY: Recipe(Good.TANKS, 12, {Need.STEEL: 6, Need.FUEL: 2}),
            BuildingKind.PLANE_FACTORY: Recipe(
                Good.PLANES, 12, {Need.STEEL: 3, Need.COPPER: 1, Need.FUEL: 1, Need.ELECTRONICS: 1}
            ),
            BuildingKind.FOOD_PLANT: Recipe(Good.CANS, 200, {Need.FRUIT: 0.3, Need.STEEL: 0.1}),
            BuildingKind.BAKERY: Recipe(
                Good.BREAD,
                70,
                {Need.WHEAT: 1 / 3},
                {Need.REFINED_SUGAR: 3 / 70, Need.COCOA: 3 / 70},
                boost_most=0.5,
            ),
            BuildingKind.JUICE_WORKS: Recipe(
                Good.JUICE,
                60,
                {Need.FRUIT: 0.41, Need.GLASS: 0.41},
                {Need.REFINED_SUGAR: 0.05},
                swaps={Need.GLASS: (Need.PLASTICS, 2.0)},
                boost_most=0.5,
            ),
            BuildingKind.COLA_BOTTLER: Recipe(
                Good.COLA,
                60,
                {Need.REFINED_SUGAR: 0.19, Need.CHEMICALS: 0.074, Need.COFFEE: 0.037},
                {Need.GLASS: 0.2},
                boost_most=0.5,
            ),
            BuildingKind.FACTORY: Recipe(
                Good.GOODS,
                20,
                {Need.PLANKS: 1 / 3, Need.STEEL: 1 / 3},
                PACKAGING,
                boost_most=PACKAGING_MOST,
            ),
            BuildingKind.BIG_FACTORY: Recipe(
                Good.GOODS,
                60,
                {Need.STEEL: 1 / 3, Need.COPPER: 1 / 3},
                PACKAGING,
                boost_most=PACKAGING_MOST,
            ),
            BuildingKind.MEGA_FACTORY: Recipe(
                Good.GOODS,
                170,
                {Need.STEEL: 1 / 3, Need.COPPER: 1 / 6, Need.MACHINERY: 1 / 6},
                PACKAGING,
                boost_most=PACKAGING_MOST,
            ),
            BuildingKind.SHIPYARD: Recipe(Good.GOODS, 20, {Need.STEEL: 2 / 3, Need.PLANKS: 1 / 3}),
            BuildingKind.TEXTILE_MILL: Recipe(
                Good.CLOTHES,
                25,
                {Need.FIBRE: 2.5},
                other=Recipe(Good.LUXURIES, 6, {Need.SILK: 1.5}),
            ),
            BuildingKind.FURNITURE_MAKER: Recipe(
                Good.FURNITURE,
                12,
                {Need.PLANKS: 1.1},
                {Need.WAX: 0.5, Need.LEATHER: 0.5},
                boost_most=WAX_BOOST,
            ),
            BuildingKind.TOOL_WORKS: Recipe(Good.TOOLS, 50, {Need.STEEL: 1.0}),
            BuildingKind.BARREL_MAKER: Recipe(Good.BARRELS, 25, {Need.PLANKS: 0.49}),
            BuildingKind.WINERY: Recipe(Good.WINE, 1.8, {Need.GRAPES: 8.0}, {Need.BARRELS: 2.0}),
            BuildingKind.REFINERY: Recipe(Good.FUEL, 600, {Need.OIL: 1.0}),
            BuildingKind.CHEMICAL_WORKS: Recipe(
                Good.CHEMICALS,
                60,
                {Need.SALT: 0.44, Need.BOILER_FUEL: 0.44},
                {Need.LIMESTONE: 0.25},
                boost_most=0.5,
                also={Good.FERTILISER: 0.5},
            ),
            BuildingKind.ELECTRONICS_PLANT: Recipe(
                Good.ELECTRONICS, 30, {Need.COPPER: 0.48, Need.CHEMICALS: 0.48}, {Need.SILVER: 0.05}
            ),
            BuildingKind.CAR_FACTORY: Recipe(
                Good.CARS,
                12,
                {Need.STEEL: 3.3, Need.FUEL: 1.36},
                {Need.LEATHER: 1.0, Need.CASTINGS: 0.2},
                boost_most=SEATS_BOOST + CASTINGS_BOOST,
            ),
            BuildingKind.MACHINE_WORKS: Recipe(
                Good.MACHINERY,
                25,
                {Need.STEEL: 0.75, Need.COPPER: 0.375},
                {Need.CASTINGS: 0.05},
                boost_most=CASTINGS_BOOST,
            ),
            BuildingKind.BRICKWORKS: Recipe(Good.BRICKS, 13, {Need.CLAY: 4.3}, {Need.HEATING: 1.0}),
            BuildingKind.CEMENT_WORKS: Recipe(
                Good.CEMENT, 9, {Need.LIMESTONE: 5.0}, {Need.HEATING: 1.0}
            ),
            BuildingKind.GLASSWORKS: Recipe(
                Good.GLASS, 40, {Need.SAND: 0.5}, {Need.HEATING: 0.25, Need.LIMESTONE: 0.25}
            ),
            BuildingKind.BREWERY: Recipe(Good.BEER, 22, {Need.HOPS: 1 / 3}, {Need.BARRELS: 0.1}),
            BuildingKind.DISTILLERY: Recipe(Good.VODKA, 2, {Need.POTATOES: 5.0}, {Need.GLASS: 0.4}),
            BuildingKind.SAKE_BREWERY: Recipe(Good.SAKE, 10, {Need.RICE: 2.0}),
            BuildingKind.SOY_SAUCE_BREWERY: Recipe(
                Good.SOY_SAUCE, 17, {Need.SOYBEANS: 0.3, Need.WHEAT: 0.3, Need.SALT: 0.12}
            ),
            BuildingKind.TOFU_MAKER: Recipe(Good.TOFU, 40, {Need.SOYBEANS: 0.4}),
            BuildingKind.MISO_MAKER: Recipe(
                Good.MISO, 40, {Need.SOYBEANS: 0.18, Need.RICE: 0.11, Need.SALT: 0.073}
            ),
            BuildingKind.FISH_DRYER: Recipe(Good.DRIED_FISH, 40, {Need.FISH: 0.4, Need.SALT: 0.1}),
            BuildingKind.TANNERY: Recipe(
                Good.LEATHER, 25, {Need.LIVESTOCK: 0.5}, {Need.LIMESTONE: 0.25}
            ),
            BuildingKind.MEAT_FACTORY: Recipe(Good.MEAT, 70, {Need.ANIMALS: 0.43}),
            BuildingKind.SHOE_FACTORY: Recipe(
                Good.SHOES, 12, {Need.LEATHER: 1.2}, {Need.WAX: 0.5}, boost_most=WAX_BOOST
            ),
            BuildingKind.NITROGEN_WORKS: Recipe(Good.FERTILISER, 60, {Need.GAS: 1.0}),
            BuildingKind.PLASTICS_WORKS: Recipe(
                Good.PLASTICS, 60, {Need.OIL: 0.5, Need.CHEMICALS: 0.5}
            ),
            BuildingKind.APPLIANCE_FACTORY: Recipe(
                Good.APPLIANCES,
                20,
                {Need.STEEL: 1.0, Need.COPPER: 0.5, Need.PLASTICS: 0.5, Need.ELECTRONICS: 0.25},
            ),
            BuildingKind.PAPER_MILL: Recipe(
                Good.PAPER,
                60,
                {Need.WOOD_CHIPS: 0.19},
                {Need.CHEMICALS: 0.25},
                takes_more={Need.CHEMICALS: 1.0},
            ),
            BuildingKind.PRINTING_WORKS: Recipe(Good.NEWSPAPERS, 300, {Need.PAPER: 0.2}),
            BuildingKind.SUGAR_REFINERY: Recipe(
                Good.REFINED_SUGAR,
                10,
                {Need.SUGAR: 0.9},
                {Need.HEATING: 40 / 60, Need.PAPER: 0.1, Need.LIMESTONE: 0.1},
            ),
            BuildingKind.GASWORKS: Recipe(Good.GAS, 40, {Need.COAL: 0.5}),
            BuildingKind.PORCELAIN_WORKS: Recipe(
                Good.PORCELAIN, 20, {Need.CLAY: 2.1}, {Need.HEATING: 0.25}
            ),
            BuildingKind.SAWMILL: Recipe(
                Good.PLANKS,
                SAWMILL_MOST,
                {Need.LOGS: 1.0},
                {Need.MACHINERY: 3 / SAWMILL_MOST, Need.FUEL: 2 / SAWMILL_MOST},
                takes_more={Need.MACHINERY: 1.0, Need.FUEL: DIESEL_BOOST},
                also={Good.WOOD_CHIPS: 1 / LOGS_A_CHIP},
            ),
        }
    )
)

# The most each building makes in a month: raw goods from the land, and what processors make
# with all the inputs they need.
MAKES: Mapping[BuildingKind, Mapping[Good, float]] = MappingProxyType(
    {
        BuildingKind.FARM: {Good.WHEAT: 10},
        BuildingKind.ORCHARD: {Good.APPLES: 5},
        BuildingKind.DATE_PALMS: {Good.DATES: 5},
        BuildingKind.ORANGE_FARM: {Good.ORANGES: 5},
        BuildingKind.BANANAS: {Good.BANANAS: 6},
        BuildingKind.SUGAR: {Good.SUGAR: 2},
        BuildingKind.FISHERY: {Good.FISH: 5},
        BuildingKind.MINE: {Good.COAL: 10},
        BuildingKind.LOGGING_CAMP: {Good.LOGS: 12},
        BuildingKind.IRON_MINE: {Good.IRON: 15},
        BuildingKind.COPPER_MINE: {Good.COPPER: 19},
        BuildingKind.GOLD_MINE: {Good.GOLD: 6},
        BuildingKind.DIAMOND_MINE: {Good.DIAMONDS: 6},
        BuildingKind.SILVER_MINE: {Good.SILVER: 8},
        BuildingKind.TRAPPER: {Good.FURS: 2},
        BuildingKind.MINK_FARM: {Good.FURS: 2},
        BuildingKind.SILK_FARM: {Good.SILK: 3},
        BuildingKind.COCOA_PLANTATION: {Good.COCOA: 5},
        BuildingKind.OIL_WELL: {Good.OIL: 50, Good.GAS: 15},
        BuildingKind.SALT_WORKS: {Good.SALT: 36},
        BuildingKind.SHEEP_FARM: {Good.WOOL: 2.1, Good.SHEEP: 1},
        BuildingKind.COTTON_FIELD: {Good.COTTON: 25},
        BuildingKind.VINEYARD: {Good.GRAPES: 5},
        BuildingKind.COFFEE_PLANTATION: {Good.COFFEE: 20},
        BuildingKind.RUBBER_PLANTATION: {Good.RUBBER: 20},
        BuildingKind.BEEKEEPER: {Good.HONEY: 0.6, Good.WAX: 3},
        BuildingKind.INCENSE_GROVE: {Good.INCENSE: 10},
        BuildingKind.CLAY_PIT: {Good.CLAY: 45},
        BuildingKind.LIMESTONE_QUARRY: {Good.LIMESTONE: 20},
        BuildingKind.SAND_PIT: {Good.SAND: 20},
        BuildingKind.POTATO_FARM: {Good.POTATOES: 6},
        BuildingKind.RICE_PADDY: {Good.RICE: 13},
        BuildingKind.SOY_FIELD: {Good.SOYBEANS: 6},
        BuildingKind.MAIZE_FIELD: {Good.MAIZE: 13},
        BuildingKind.TEA_PLANTATION: {Good.TEA: 12},
        BuildingKind.CATTLE_RANCH: {Good.CATTLE: 1.8, Good.MILK: 11},
        BuildingKind.PIG_FARM: {Good.PIGS: 4},
        BuildingKind.CHICKEN_FARM: {Good.CHICKENS: 4, Good.EGGS: 6},
        BuildingKind.FLAX_FIELD: {Good.FLAX: 20},
        BuildingKind.HOP_GARDEN: {Good.HOPS: 11},
        BuildingKind.SALT_CATHEDRAL: {Good.SALT: 120},
        **{
            kind: {
                recipe.makes: recipe.most,
                **{good: recipe.most * amount for good, amount in recipe.also.items()},
                **({} if recipe.other is None else {recipe.other.makes: recipe.other.most}),
            }
            for kind, recipe in RECIPES.items()
        },
    }
)

# What each building needs in a month: consumers what they use, processors what they take in to
# make all they can.
# What processors can do without but that make them more satisfied, a month: factories build
# with bricks and cement. They make no more for it: only what they make and sell, and these,
# satisfy them.
WORKS_BONUSES: Mapping[BuildingKind, Mapping[Need, float]] = MappingProxyType(
    {
        BuildingKind.FACTORY: {Need.BRICKS: 1, Need.CEMENT: 1},
        BuildingKind.BIG_FACTORY: {Need.BRICKS: 3, Need.CEMENT: 3},
        BuildingKind.MEGA_FACTORY: {Need.BRICKS: 8, Need.CEMENT: 8},
    }
)

_NEEDS: Mapping[BuildingKind, Mapping[Need, float]] = MappingProxyType(
    {
        BuildingKind.HOUSE: {
            Need.FOOD: 12,
            Need.SOY_SAUCE: 0.3,
            Need.HEATING: 2,
            Need.BEER: 0.6,
            Need.NEWSPAPERS: 0.6,
            Need.COMMON: 3,
            Need.VODKA: 0.3,
            Need.REFINED_SUGAR: 0.3,
            Need.BRICKS: 0.05,
            Need.GLASS: 0.12,
            Need.LIMESTONE: 0.3,
            Need.WAX: 0.3,
            Need.COLA: 0.6,
            Need.CARS: 0.05,
            Need.APPLIANCES: 0.1,
        },
        BuildingKind.MANOR: {
            Need.FOOD: 60,
            Need.HEATING: 6,
            Need.WINE: 4,
            Need.FURNITURE: 2,
            Need.LUXURIES: 1.3,
            Need.COLA: 3,
        },
        BuildingKind.THEATRE: {
            Need.CLOTHES: 6,
            Need.GLASS: 3,
            Need.PAPER: 3,
            Need.WAX: 3,
            Need.LUXURIES: 1,
        },
        BuildingKind.HOSPITAL: {
            Need.FOOD: 30,
            Need.HEATING: 3,
            Need.CHEMICALS: 6,
            Need.GLASS: 3,
            Need.WAX: 6,
        },
        BuildingKind.TENEMENT: {
            Need.FOOD: 63,
            Need.SOY_SAUCE: 3,
            Need.SALT: 6,
            Need.GOODS: 3.8,
            Need.HOT_DRINKS: 6,
            Need.COMMON: 40,
            Need.TOOLS: 1.9,
            Need.BEER: 6,
            Need.VODKA: 1.9,
            Need.BRICKS: 3,
            Need.GLASS: 6,
            Need.CEMENT: 0.95,
            Need.REFINED_SUGAR: 6,
            Need.NEWSPAPERS: 6,
            Need.HEATING: 12,
            Need.LIMESTONE: 6,
            Need.LUXURIES: 0.6,
            Need.WAX: 3,
            Need.FURNITURE: 2,
            Need.COLA: 6,
            Need.CARS: 0.3,
            Need.APPLIANCES: 0.5,
        },
        BuildingKind.FLATS: {
            Need.FOOD: 225,
            Need.SOY_SAUCE: 10,
            Need.SALT: 20,
            Need.GOODS: 14,
            Need.HOT_DRINKS: 20,
            Need.COMMON: 200,
            Need.TOOLS: 6,
            Need.FUEL: 20,
            Need.CARS: 2,
            Need.BEER: 20,
            Need.VODKA: 11,
            Need.BRICKS: 12,
            Need.CEMENT: 6.7,
            Need.GLASS: 30,
            Need.NEWSPAPERS: 20,
            Need.APPLIANCES: 3,
            Need.REFINED_SUGAR: 20,
            Need.HEATING: 50,
            Need.LUXURIES: 1.7,
            Need.FURNITURE: 6.7,
            Need.COLA: 30,
        },
        BuildingKind.SKYSCRAPER: {
            Need.GOODS: 15,
            Need.HOT_DRINKS: 6,
            Need.CLOTHES: 3,
            Need.FURNITURE: 3,
            Need.WINE: 8.8,
            Need.FUEL: 12,
            Need.ELECTRONICS: 20,
            Need.GLASS: 6,
            Need.CEMENT: 4.4,
            Need.NEWSPAPERS: 12,
            Need.PAPER: 12,
            Need.APPLIANCES: 3,
            Need.PORCELAIN: 1.2,
            Need.LUXURIES: 1.2,
        },
        BuildingKind.FARM: {Need.MACHINERY: 3, Need.LIMESTONE: 6, Need.FERTILISER: 3},
        BuildingKind.MINE: {Need.PLANKS: 6, Need.MACHINERY: 1.5},
        BuildingKind.IRON_MINE: {Need.MACHINERY: 1.5},
        BuildingKind.LOGGING_CAMP: {Need.MACHINERY: 3},
        BuildingKind.RAILWAY_WORKS: {Need.STEEL: 120, Need.CASTINGS: 4},
        BuildingKind.POWER_PLANT: {Need.COAL: 100},
        BuildingKind.DIESEL_POWER_PLANT: {Need.FUEL: 60},
        BuildingKind.GAS_POWER_PLANT: {Need.GAS: 250},
        BuildingKind.SPACE_CENTER: {Need.ELECTRONICS: 200, Need.FUEL: 600, Need.FOOD: 200},
        BuildingKind.PEAR_HQ: {Need.ELECTRONICS: 300, Need.FOOD: 600},
        BuildingKind.GIGAFACTORY: {
            Need.COPPER: 200,
            Need.CHEMICALS: 200,
            Need.ELECTRONICS: 120,
            Need.STEEL: 120,
        },
        BuildingKind.ROYAL_PALACE: {
            Need.FOOD: 120,
            Need.WINE: 30,
            Need.PORCELAIN: 12,
            Need.FURNITURE: 12,
            Need.WAX: 12,
        },
        BuildingKind.SPA_RESORT: {
            Need.FOOD: 60,
            Need.WINE: 12,
            Need.BEER: 12,
            Need.NEWSPAPERS: 12,
        },
        BuildingKind.WORLDS_FAIR: {Need.GOODS: 120, Need.GLASS: 60, Need.STEEL: 60},
        BuildingKind.FILM_STUDIO: {Need.CHEMICALS: 30, Need.CLOTHES: 30, Need.ELECTRONICS: 20},
        BuildingKind.AMUSEMENT_PARK: {Need.FOOD: 120, Need.BEER: 60, Need.FUEL: 30},
        BuildingKind.OLYMPIC_STADIUM: {Need.FOOD: 300, Need.BEER: 120, Need.NEWSPAPERS: 120},
        BuildingKind.CATTLE_RANCH: {Need.FEED: 64},
        BuildingKind.PIG_FARM: {Need.FEED: 20, Need.POTATOES: 10},
        BuildingKind.CHICKEN_FARM: {Need.FEED: 20},
        BuildingKind.SHEEP_FARM: {Need.FEED: 11, Need.MACHINERY: 0.5},
        BuildingKind.TAVERN: {Need.ALCOHOL: 14, Need.FOOD: 12},
        BuildingKind.CLUB: {Need.ALCOHOL: 50, Need.CHEMICALS: 3},
        BuildingKind.SUSHI_HUT: {Need.FISH: 40, Need.RICE: 40, Need.SOY_SAUCE: 6},
        BuildingKind.BUILDERS_YARD: {
            Need.BRICKS: 2,
            Need.CEMENT: 2,
            Need.GLASS: 6,
            Need.PLANKS: 20,
        },
        BuildingKind.DEPARTMENT_STORE: {
            Need.CLOTHES: 1.6,
            Need.SHOES: 1.6,
            Need.FURNITURE: 0.81,
            Need.PORCELAIN: 3,
            Need.APPLIANCES: 6,
        },
        BuildingKind.HOTEL: {
            Need.FOOD: 50,
            Need.WINE: 1.7,
            Need.BEER: 6,
            Need.NEWSPAPERS: 6,
            Need.LUXURIES: 0.55,
        },
        BuildingKind.MINT: {Need.BULLION: 12, Need.COPPER: 6, Need.PAPER: 6},
        BuildingKind.CAR_DEALER: {Need.CARS: 12, Need.RUBBER: 6},
        BuildingKind.OUTPOST: {Need.GUNS: 35, Need.CARS: 20, Need.CLOTHES: 12, Need.SHOES: 12},
        BuildingKind.BASE: {
            Need.GUNS: 110,
            Need.CARS: 60,
            Need.PLANES: 20,
            Need.CLOTHES: 36,
            Need.SHOES: 36,
        },
        BuildingKind.HEADQUARTERS: {
            Need.GUNS: 300,
            Need.CARS: 110,
            Need.PLANES: 60,
            Need.TANKS: 60,
            Need.CLOTHES: 100,
            Need.SHOES: 100,
        },
        BuildingKind.AIRPORT: {Need.FUEL: 25},
        BuildingKind.FILLING_STATION: {Need.FUEL: 2.4},
        BuildingKind.CHURCH: {Need.WAX: 1.2, Need.INCENSE: 1.2},
        BuildingKind.BASILICA: {Need.WAX: 20, Need.INCENSE: 12},
        BuildingKind.CATHEDRAL: {Need.WAX: 40, Need.INCENSE: 25},
        BuildingKind.ST_PETERS: {Need.WAX: 120, Need.INCENSE: 70},
        **{
            kind: {**recipe.needs(), **WORKS_BONUSES.get(kind, {})}
            for kind, recipe in RECIPES.items()
        },
    }
)
NEEDS: Mapping[BuildingKind, Mapping[Need, float]] = MappingProxyType(
    {
        **_NEEDS,
        **{
            kind: {**_NEEDS.get(kind, {}), Need.FUEL: amount}
            for kind, (amount, _) in DIESEL_USERS.items()
        },
    }
)

# The month's trade, a step at a time: a need is shared out, a kind of processor makes what it
# can. Inputs come before what is made from them, and the processors of food before houses.
_PIPELINE: tuple[Need | BuildingKind, ...] = (
    Need.OIL,
    BuildingKind.REFINERY,
    Need.FUEL,
    Need.LOGS,
    BuildingKind.SAWMILL,
    Need.PLANKS,
    Need.WOOD_CHIPS,
    Need.COAL,
    BuildingKind.GASWORKS,
    Need.GAS,
    Need.IRON,
    Need.COPPER,
    Need.SALT,
    Need.GRAPES,
    Need.FIBRE,
    Need.GOLD,
    Need.DIAMONDS,
    Need.SILVER,
    Need.PRECIOUS,
    Need.BULLION,
    Need.COFFEE,
    Need.COCOA,
    Need.SILK,
    Need.HOT_DRINKS,
    Need.RUBBER,
    Need.WAX,
    Need.INCENSE,
    Need.CLAY,
    Need.LIMESTONE,
    Need.SAND,
    BuildingKind.POTTER,
    Need.POTS,
    BuildingKind.TILE_WORKS,
    Need.STOVE_TILES,
    BuildingKind.FOUNDRY,
    Need.CASTINGS,
    Need.WHEAT,
    Need.FEED,
    Need.LIVESTOCK,
    Need.HOPS,
    BuildingKind.STEEL_MILL,
    Need.STEEL,
    BuildingKind.TOOL_WORKS,
    Need.TOOLS,
    BuildingKind.MACHINE_WORKS,
    Need.MACHINERY,
    Need.BOILER_FUEL,
    BuildingKind.CHEMICAL_WORKS,
    Need.CHEMICALS,
    BuildingKind.NITROGEN_WORKS,
    Need.FERTILISER,
    BuildingKind.PLASTICS_WORKS,
    Need.PLASTICS,
    Need.HEATING,
    BuildingKind.BRICKWORKS,
    Need.BRICKS,
    BuildingKind.CEMENT_WORKS,
    Need.CEMENT,
    BuildingKind.GLASSWORKS,
    Need.GLASS,
    BuildingKind.TANNERY,
    Need.LEATHER,
    BuildingKind.CARPET_WEAVER,
    BuildingKind.CLOCK_MAKER,
    BuildingKind.MIRROR_MAKER,
    BuildingKind.JEWELLER,
    BuildingKind.SADDLER,
    BuildingKind.PERFUMERY,
    BuildingKind.SCULPTOR,
    BuildingKind.CRYSTAL_GLASSWORKS,
    BuildingKind.PIANO_FACTORY,
    BuildingKind.TEXTILE_MILL,
    Need.CLOTHES,
    BuildingKind.FASHION_HOUSE,
    Need.LUXURIES,
    BuildingKind.PORCELAIN_WORKS,
    Need.PORCELAIN,
    BuildingKind.PAPER_MILL,
    Need.PAPER,
    BuildingKind.PRINTING_WORKS,
    Need.NEWSPAPERS,
    BuildingKind.SHOE_FACTORY,
    Need.SHOES,
    BuildingKind.FURNITURE_MAKER,
    Need.FURNITURE,
    Need.COMMON,
    BuildingKind.BARREL_MAKER,
    Need.BARRELS,
    BuildingKind.WINERY,
    Need.WINE,
    BuildingKind.ELECTRONICS_PLANT,
    Need.ELECTRONICS,
    BuildingKind.APPLIANCE_FACTORY,
    Need.APPLIANCES,
    BuildingKind.CAR_FACTORY,
    Need.CARS,
    BuildingKind.GUN_FACTORY,
    Need.GUNS,
    BuildingKind.TANK_FACTORY,
    Need.TANKS,
    BuildingKind.PLANE_FACTORY,
    Need.PLANES,
    BuildingKind.BREWERY,
    Need.BEER,
    Need.POTATOES,
    Need.RICE,
    Need.FISH,
    Need.SOYBEANS,
    BuildingKind.SOY_SAUCE_BREWERY,
    Need.SOY_SAUCE,
    BuildingKind.TOFU_MAKER,
    BuildingKind.MISO_MAKER,
    BuildingKind.FISH_DRYER,
    BuildingKind.DISTILLERY,
    Need.VODKA,
    BuildingKind.SAKE_BREWERY,
    Need.SAKE,
    Need.ALCOHOL,
    Need.SUGAR,
    BuildingKind.SUGAR_REFINERY,
    Need.REFINED_SUGAR,
    BuildingKind.BAKERY,
    Need.ANIMALS,
    BuildingKind.MEAT_FACTORY,
    Need.MEAT,
    BuildingKind.SAUSAGE_MAKER,
    Need.MILK,
    BuildingKind.CHOCOLATE_FACTORY,
    BuildingKind.DAIRY,
    Need.FRUIT,
    BuildingKind.FOOD_PLANT,
    BuildingKind.JUICE_WORKS,
    BuildingKind.COLA_BOTTLER,
    Need.COLA,
    Need.FOOD,
    BuildingKind.FACTORY,
    BuildingKind.BIG_FACTORY,
    BuildingKind.MEGA_FACTORY,
    BuildingKind.SHIPYARD,
    Need.GOODS,
    *PORT_NEEDS,
)
PIPELINE: tuple[Need | BuildingKind, ...] = tuple(
    kind
    for step in _PIPELINE
    for kind in (
        (step, *MERGED[step]) if isinstance(step, BuildingKind) and step in MERGED else (step,)
    )
)


# Needs buildings can do without but that raise their satisfaction: every special resource
# (railroads.mapgen.deposits), beer, newspapers, furniture and cola, the wheat or maize animals
# are fed and the planks mines prop their shafts with. Wool, cotton and fish meet needs that
# ordinary goods meet too (fibre and food), so those stay demands.
BONUS_NEEDS = frozenset(
    {
        Need.IRON,
        Need.COPPER,
        Need.GOLD,
        Need.DIAMONDS,
        Need.OIL,
        Need.SALT,
        Need.GRAPES,
        Need.COFFEE,
        Need.HOT_DRINKS,
        Need.SOY_SAUCE,
        Need.RUBBER,
        Need.INCENSE,
        Need.BEER,
        Need.NEWSPAPERS,
        Need.FURNITURE,
        Need.COLA,
        Need.FEED,
        Need.PLANKS,
        Need.LIMESTONE,
    }
)


def need_year(kind: BuildingKind, need: Need) -> int:
    """The year a kind of building starts to need something: once there is any of it, and its
    own year for that need if it has one, such as the year its recipe lets it stand in."""
    recipe = RECIPES.get(kind)
    swap = 0 if recipe is None else recipe.swaps_from.get(need, 0)
    return max(NEED_YEARS.get(need, 0), KIND_NEED_YEARS.get((kind, need), 0), swap)


# Homes need food, common goods and heating to live, more of each the bigger they grow; everything
# else they want is a bonus good.
HOMES = frozenset({BuildingKind.HOUSE, BuildingKind.TENEMENT, BuildingKind.FLATS})
HOME_DEMANDS = frozenset({Need.FOOD, Need.COMMON, Need.HEATING})
# A house must get only food and heating; common goods are a bonus for it.
HOUSE_DEMANDS = frozenset({Need.FOOD, Need.HEATING})
# Needs whose last part is only a bonus: a home must eat half the food it wants, and the other
# half counts as a bonus good (railroads.sim.economy): 6 of a house's 12, 35 of a tenement's 70
# and 125 of a block's 250.
BONUS_PART: Mapping[tuple[BuildingKind, Need], float] = MappingProxyType(
    {
        (BuildingKind.HOUSE, Need.FOOD): 6.0,
        (BuildingKind.TENEMENT, Need.FOOD): 35.0,
        (BuildingKind.FLATS, Need.FOOD): 125.0,
    }
)


# Venues need alcohol of any kind; a tavern takes food as a bonus, and a club a little of
# whatever chemicals it can get. A sushi hut needs fish and rice, and takes soy sauce as a bonus.
VENUE_BONUSES: Mapping[BuildingKind, frozenset[Need]] = MappingProxyType(
    {
        BuildingKind.TAVERN: frozenset({Need.FOOD}),
        BuildingKind.CLUB: frozenset({Need.CHEMICALS}),
        BuildingKind.SUSHI_HUT: frozenset({Need.SOY_SAUCE}),
    }
)

# Needs only some kinds of building take as a bonus: theatres and palaces light candles, which
# churches must have, and hospitals make salves and dressings with wax; hotels and theatres
# take luxury goods.
KIND_BONUSES: Mapping[BuildingKind, frozenset[Need]] = MappingProxyType(
    {
        BuildingKind.THEATRE: frozenset({Need.WAX, Need.LUXURIES}),
        BuildingKind.ROYAL_PALACE: frozenset({Need.WAX}),
        BuildingKind.HOSPITAL: frozenset({Need.WAX}),
        BuildingKind.HOTEL: frozenset({Need.LUXURIES}),
        BuildingKind.MINT: frozenset({Need.PAPER}),
        BuildingKind.RAILWAY_WORKS: frozenset({Need.CASTINGS}),
    }
)
