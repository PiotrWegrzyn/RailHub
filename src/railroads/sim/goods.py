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
    ELECTRICITY = "electricity"
    FAITH = "faith"
    ENTERTAINMENT = "entertainment"
    PASSENGERS = "passengers"
    MAIL = "mail"


# Every good, and where it stands among them.
GOODS = tuple(Good)
GOOD_AT = {good: at for at, good in enumerate(GOODS)}


class Need(Keyed):
    FOOD = "food"
    WORK = "work"
    BREAD = "bread"
    MATERIALS = "building materials"
    FAITH = "faith"
    ENTERTAINMENT = "entertainment"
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
    CATTLE = "cattle"
    PIGS = "pigs"
    SHEEP = "sheep"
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
    Good.CHICKENS,
    Good.EGGS,
    Good.MILK,
    Good.DAIRY,
    Good.SAUSAGES,
    Good.JUICE,
    Good.SOY_SAUCE,
    Good.REFINED_SUGAR,
    Good.SALT,
    Good.COFFEE,
    Good.TEA,
    Good.COCOA,
    Good.COLA,
)

# Everyday things for the home: any of them meets a home's need for common goods.
COMMON_GOODS = (
    Good.CLOTHES,
    Good.SHOES,
    Good.FURNITURE,
    Good.POTS,
    Good.STOVE_TILES,
    Good.CASTINGS,
    Good.GOODS,
    Good.TOOLS,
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


# The most goods a car of several takes whichever of.
MIX_MOST = 3


@dataclass(frozen=True)
class Mix:
    """A car for any of a few goods the player picked (railroads.sim.trains), which takes
    whichever of them pays best where the train goes next."""

    goods: tuple[Good, ...]

    @property
    def value(self) -> str:
        return " or ".join(good.value for good in self.goods)


def with_good(cargo: Good | Mix, good: Good) -> Mix:
    """A car's cargo taking `good` too."""
    goods = cargo.goods if isinstance(cargo, Mix) else (cargo,)
    return Mix(goods if good in goods else (*goods, good))


def without_good(cargo: Mix, good: Good) -> Good | Mix:
    """A car's cargo no longer taking `good`: a car of the one good left is a car of that good."""
    goods = tuple(each for each in cargo.goods if each != good)
    return goods[0] if len(goods) == 1 else Mix(goods)


# The goods that meet each need.
FITS: Mapping[Need, tuple[Good, ...]] = MappingProxyType(
    {
        **{need: (Good(need.value),) for need in Need if need.value in Good._value2member_map_},
        Need.FOOD: FOODS,
        Need.COMMON: COMMON_GOODS,
        Need.FRUIT: FRUITS,
        Need.ALCOHOL: (Good.BEER, Good.WINE, Good.VODKA, Good.SAKE),
        Need.HOT_DRINKS: (Good.COFFEE, Good.TEA, Good.COCOA),
        Need.LUXURIES: (Good.LUXURIES, Good.PORCELAIN),
        Need.FIBRE: (Good.WOOL, Good.COTTON, Good.FLAX),
        Need.LIVESTOCK: (Good.CATTLE, Good.SHEEP),
        Need.FEED: (Good.WHEAT, Good.MAIZE),
        Need.PRECIOUS: (Good.GOLD, Good.SILVER, Good.DIAMONDS),
        Need.BULLION: (Good.GOLD, Good.SILVER),
        Need.HEATING: (Good.LOGS, Good.COAL, Good.GAS, Good.ELECTRICITY),
        Need.MATERIALS: (Good.BRICKS, Good.CEMENT, Good.GLASS, Good.LIMESTONE),
        Need.BOILER_FUEL: (Good.COAL, Good.OIL, Good.GAS),
        Need.WORK: (),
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
        BuildingKind.FARM: (1.75, 0),
        BuildingKind.POTATO_FARM: (1.75, 0),
        BuildingKind.RICE_PADDY: (1.75, 0),
        BuildingKind.SOY_FIELD: (1.75, 0),
        BuildingKind.MAIZE_FIELD: (1.75, 0),
        BuildingKind.MINE: (35.0, 0),
        BuildingKind.IRON_MINE: (35.0, 0),
        BuildingKind.COPPER_MINE: (35.0, 0),
        BuildingKind.GOLD_MINE: (35.0, 0),
        BuildingKind.DIAMOND_MINE: (35.0, 0),
        BuildingKind.SALT_WORKS: (35.0, 0),
        BuildingKind.CLAY_PIT: (35.0, 0),
        BuildingKind.LIMESTONE_QUARRY: (35.0, 0),
        BuildingKind.SAND_PIT: (35.0, 0),
        BuildingKind.LOGGING_CAMP: (17.5, 0),
        BuildingKind.FISHERY: (12.0, MOTOR_BOAT_YEAR),
        BuildingKind.PORT: (60.0, MOTOR_BOAT_YEAR),
        BuildingKind.BIG_PORT: (120.0, MOTOR_BOAT_YEAR),
        BuildingKind.MEGA_PORT: (250.0, MOTOR_BOAT_YEAR),
    }
)
# Boosts of what makes goods from the land that make up to so much more each, whatever else
# boosts it; its other boosts share BOOST_MOST between them.
LAND_BOOST_MOST: Mapping[Need, float] = MappingProxyType({Need.FUEL: DIESEL_BOOST})
# Boosts a kind of building that makes goods from the land takes, and the most
# more each makes it make, whatever else boosts it: machinery lets a logging camp fell twice the
# logs.
KIND_BOOST_MOST: Mapping[tuple[BuildingKind, Need], float] = MappingProxyType(
    {
        (BuildingKind.LOGGING_CAMP, Need.MACHINERY): 1.0,
        (BuildingKind.MINE, Need.MACHINERY): 0.5,
        (BuildingKind.IRON_MINE, Need.MACHINERY): 0.5,
        (BuildingKind.FARM, Need.LIMESTONE): 0.5,
        (BuildingKind.FARM, Need.MACHINERY): 2.0,
        (BuildingKind.FARM, Need.FERTILISER): 0.5,
        (BuildingKind.SHEEP_FARM, Need.MACHINERY): 1.0,
        (BuildingKind.PIG_FARM, Need.POTATOES): 0.5,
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


# The market price of a unit of each good where its tile makes and is wanted its base, as in
# BENCHMARK_YEAR (railroads.sim.tiles), or as it comes into the game; goods left out fetch
# CARGO_PRICE. Carrying a unit to a building that takes it earns FREIGHT_SHARE of that.
CARGO_PRICE = 334.0
FREIGHT_SHARE = 0.2

PRICES: Mapping[Good, float] = MappingProxyType(
    {
        Good.WHEAT: 35,
        Good.APPLES: 175,
        Good.BANANAS: 175,
        Good.DATES: 295,
        Good.ORANGES: 175,
        Good.SUGAR: 180,
        Good.FISH: 235,
        Good.CANS: 175,
        Good.BREAD: 50,
        Good.CLAY: 65,
        Good.LIMESTONE: 65,
        Good.SAND: 65,
        Good.POTATOES: 110,
        Good.RICE: 50,
        Good.SOYBEANS: 110,
        Good.MAIZE: 50,
        Good.SOY_SAUCE: 295,
        Good.TOFU: 175,
        Good.MISO: 175,
        Good.TEA: 180,
        Good.DRIED_FISH: 450,
        Good.CATTLE: 1_200,
        Good.PIGS: 475,
        Good.CHICKENS: 110,
        Good.EGGS: 175,
        Good.MILK: 175,
        Good.DAIRY: 295,
        Good.POTS: 475,
        Good.STOVE_TILES: 730,
        Good.CASTINGS: 1_700,
        Good.SAUSAGES: 450,
        Good.JUICE: 295,
        Good.COLA: 450,
        Good.LUXURIES: 6_000,
        Good.SHEEP: 295,
        Good.MEAT: 235,
        Good.FLAX: 380,
        Good.HOPS: 380,
        Good.MACHINERY: 4_700,
        Good.BRICKS: 765,
        Good.CEMENT: 780,
        Good.GLASS: 475,
        Good.BEER: 295,
        Good.VODKA: 295,
        Good.SAKE: 295,
        Good.LEATHER: 450,
        Good.SHOES: 450,
        Good.PLASTICS: 285,
        Good.APPLIANCES: 2_200,
        Good.PAPER: 610,
        Good.NEWSPAPERS: 295,
        Good.REFINED_SUGAR: 110,
        Good.PORCELAIN: 730,
        Good.COAL: 65,
        Good.LOGS: 95,
        Good.PLANKS: 110,
        Good.WOOD_CHIPS: 135,
        Good.IRON: 110,
        Good.SALT: 110,
        Good.WOOL: 295,
        Good.GRAPES: 295,
        Good.OIL: 180,
        Good.COTTON: 285,
        Good.COPPER: 670,
        Good.RUBBER: 250,
        Good.COFFEE: 110,
        Good.STEEL: 2_000,
        Good.FUEL: 205,
        Good.GAS: 115,
        Good.CHEMICALS: 470,
        Good.FERTILISER: 115,
        Good.FURNITURE: 1_900,
        Good.CLOTHES: 295,
        Good.TOOLS: 690,
        Good.GOODS: 550,
        Good.WINE: 645,
        Good.HONEY: 475,
        Good.BARRELS: 295,
        Good.WAX: 730,
        Good.INCENSE: 450,
        Good.ELECTRONICS: 1_400,
        Good.ELECTRICITY: 15,
        Good.FAITH: 5,
        Good.ENTERTAINMENT: 120,
        Good.PASSENGERS: 175,
        Good.MAIL: 285,
        Good.GOLD: 6_000,
        Good.DIAMONDS: 12_500,
        Good.SILVER: 1_700,
        Good.FURS: 730,
        Good.SILK: 730,
        Good.COCOA: 175,
        Good.CARS: 41_000,
        Good.GUNS: 470,
        Good.TANKS: 100_000,
        Good.PLANES: 15_217_040,
    }
)


def price_of(good: Good) -> float:
    """A unit of a good's market price: what the player's own buildings sell it to their stations
    for, at its PRICES."""
    return PRICES.get(good, CARGO_PRICE)


def freight_of(good: Good) -> float:
    """What carrying a unit of a good to a building that takes it earns: FREIGHT_SHARE of its
    market price, however short the building was."""
    return FREIGHT_SHARE * price_of(good)


# The goods meeting each need in the order stations hand them out: the most valuable first, so
# meat feeds a house before wheat does.
HANDED_OUT: Mapping[Need, tuple[Good, ...]] = MappingProxyType(
    {need: tuple(sorted(goods, key=price_of, reverse=True)) for need, goods in FITS.items()}
)

# Passengers and mail come and go at stations (railroads.sim.growth) and are never shared out
# between buildings.
TRAVELLERS = (Good.PASSENGERS, Good.MAIL)
# Goods that go only by wire, to the buildings around what makes them: stations never gather
# them, so trains never carry them. Faith and entertainment are handed out the same way, by the
# churches and venues that make them to the homes around.
WIRED = frozenset({Good.ELECTRICITY, Good.FAITH, Good.ENTERTAINMENT})
# Goods that belong to no supply or demand tile: what they are worth and how much of them is made
# and wanted never change, so an aircraft factory always builds one plane a month.
UNTILED = frozenset({Good.FAITH, Good.ENTERTAINMENT, Good.PLANES})


# How much more a building makes with all of what boosts it (boosts_of): its share of its boosts
# times this, unless its recipe says otherwise.
BOOST_MOST = 1.0
# Factories fit what they make with copper and rubber and pack it in paper once the tiles open
# them (railroads.sim.tiles.UNLOCKS), and make up to PACKAGING_MOST more for them.
PACKAGING_MOST = 0.5
# Furniture makers polish and shoe works blacken with wax, which makes them make up to this
# much more; furniture makers varnish with chemicals and upholster with leather too, and make up to
# FURNITURE_BOOST more for all three.
WAX_BOOST = 0.25
FURNITURE_BOOST = 0.375
# Car works upholster their seats with leather, which makes them make up to this much more.
SEATS_BOOST = 0.25
# Machine and car works build on cast frames and engine blocks, which make them make up to this
# much more; car works share it with the leather for their seats, and machine works, once there is
# copper, with the copper of their bearings and pipes.
CASTINGS_BOOST = 0.25
# Car factories take tools and chemicals for their paint too, each worth as much to them as the seats
# or the castings.
CAR_BOOST = (SEATS_BOOST + CASTINGS_BOOST) * 4 / 3


@dataclass(frozen=True, slots=True)
class Recipe:
    """What a processor makes, the most of it one building makes in a month, and how much of
    each input every unit of it takes; the inputs it can do without that make it make up to
    boost_most more (boosts), and how much of each every unit it makes takes for that; and the
    inputs that can stand in for another (swaps), each with the input it stands in for and how
    many times as much every unit of the other inputs makes with it: plastic for glass at a
    juice works makes twice the juice from the same fruit. Several can stand in for one input,
    as pigs, sheep and chickens for cattle at a butcher. Boosts in `takes_more` let it take in more instead, up to so much more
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

    def inputs(self, year: int) -> Mapping[Need, float]:
        """What every unit takes in a given year: an input whose need starts later is left out
        until then."""
        return _inputs(self, year)

    def swaps_in(self, year: int) -> dict[Need, tuple[Need, float]]:
        """The swaps of inputs there are in a given year: both needs must have started."""
        inputs = self.inputs(year)
        return {
            swap: (need, times)
            for swap, (need, times) in self.swaps.items()
            if need in inputs and need_exists(swap, year)
        }

    def takes(self, year: int) -> set[Need]:
        """Every input it takes in a given year, those that stand in for others included."""
        other = set() if self.other is None else self.other.takes(year)
        return set(self.inputs(year)) | set(self.swaps_in(year)) | other

    @property
    def every_need(self) -> set[Need]:
        """Every need it ever takes in: inputs, boosts and the inputs standing in for others."""
        other = set() if self.other is None else self.other.every_need
        return {*self.per_unit, *self.boosts, *self.swaps, *other}

    def needs(self) -> dict[Need, float]:
        """What one building takes in a month to make the most it can: of an input another can
        stand in for, as much of either."""
        needs = {
            need: self.most * amount for need, amount in {**self.per_unit, **self.boosts}.items()
        }
        for swap, (need, times) in self.swaps.items():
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


# How many works of a kind merge into each next size up (railroads.sim.constructions.MERGED):
# three into a big one and two big ones into a mega one; and how many times what one works makes
# a big one and a mega one make: a big one three and a half times, a mega one two and a half times
# what a big one does.
MERGING = (3, 2)
MERGED_MAKES = (3.5, 8.75)


def merging(size: int) -> int:
    """How many works of the size below merge into one of this size: 1 big, 2 mega."""
    return MERGING[size - 1]


def merged_works(size: int) -> int:
    """How many of the smallest works one of this size holds: none merged at 0, then 3 and 6."""
    held = 1
    for step in range(1, size + 1):
        held *= merging(step)
    return held


def _serves(
    makes: Good, most: float, takes: Mapping[Need, float], boosts: Mapping[Need, float] = {}
) -> Recipe:
    """The recipe of a church or venue: the most faith or entertainment it makes a month from
    what it takes a month, and up to BOOST_MOST more with all its boosts."""
    return Recipe(
        makes,
        most,
        {need: amount / most for need, amount in takes.items()},
        {need: amount / most for need, amount in boosts.items()},
    )


# St Peter's Basilica works miracles (MIRACLES): whatever it gets, every month it makes
# ST_PETERS_FAITH faith and ST_PETERS_WINE wine out of water, and feeds the crowds ST_PETERS_BREAD
# bread and ST_PETERS_FISHES fish from the ST_PETERS_LOAVES loaves and ST_PETERS_FISH fish it
# takes, as five loaves and two fish fed five thousand; and it is always satisfied.
ST_PETERS_FAITH = 213_769
ST_PETERS_WINE = 100
ST_PETERS_LOAVES = 5
ST_PETERS_BREAD = 3_000
ST_PETERS_FISH = 2
ST_PETERS_FISHES = 2_000
MIRACLES = frozenset({BuildingKind.ST_PETERS})


def _with_merged(recipes: dict[BuildingKind, Recipe]) -> dict[BuildingKind, Recipe]:
    """The recipes with those of every big and mega works: the same inputs a unit, making as
    many times as much as one works as its size makes (MERGED_MAKES)."""
    merged = dict(recipes)
    for kind, sizes in MERGED.items():
        recipe = recipes[kind]
        for step, grown in enumerate(sizes, start=1):
            times = MERGED_MAKES[step - 1]
            other = recipe.other and replace(recipe.other, most=recipe.other.most * times)
            merged[grown] = replace(recipe, most=recipe.most * times, other=other)
    return merged


# A butcher cuts from every animal its worth in meat, MEAT_WORTH times over: twelve units from a
# head of cattle, seven and a half from a pig, two from a chicken; up to BUTCHER_MOST a month.
MEAT_WORTH = 3.0
BUTCHER_MOST = 60


def meat_from(animal: Good) -> float:
    """How much meat a butcher cuts from one of an animal."""
    return MEAT_WORTH * PRICES[animal] / PRICES[Good.MEAT]


# Fashion houses trim their coats with furs, which makes them make up to this much more.
FUR_TRIM_BOOST = 0.5

# What a power plant burns a month (PLANT_BURNS), and the electricity it makes from that.
PLANT_BURNS: Mapping[BuildingKind, tuple[Need, float, float]] = MappingProxyType(
    {
        BuildingKind.POWER_PLANT: (Need.COAL, 150.0, 1_500.0),
        BuildingKind.DIESEL_POWER_PLANT: (Need.FUEL, 600.0, 3_000.0),
        BuildingKind.GAS_POWER_PLANT: (Need.GAS, 400.0, 3_000.0),
    }
)

# A sawmill saws a plank from every log, up to SAWMILL_MOST a month, and leaves a load of wood
# chips over from every LOGS_A_CHIP.
SAWMILL_MOST = 25
LOGS_A_CHIP = 5

# What a tank or aircraft factory burns a month.
FACTORY_FUEL = 100.0

RECIPES: Mapping[BuildingKind, Recipe] = MappingProxyType(
    _with_merged(
        {
            BuildingKind.STEEL_MILL: Recipe(
                Good.STEEL,
                30,
                {Need.IRON: 1.25, Need.COAL: 2.5},
                swaps={Need.GAS: (Need.COAL, 1.0)},
            ),
            BuildingKind.POTTER: Recipe(Good.POTS, 25, {Need.CLAY: 0.5}),
            BuildingKind.TILE_WORKS: Recipe(
                Good.STOVE_TILES, 20, {Need.CLAY: 0.5, Need.SAND: 0.25, Need.HEATING: 0.5}
            ),
            BuildingKind.FOUNDRY: Recipe(Good.CASTINGS, 5, {Need.IRON: 0.38, Need.SAND: 0.19}),
            BuildingKind.DAIRY: Recipe(
                Good.DAIRY, 70, {Need.MILK: 0.66}, {Need.CHEMICALS: 10 / 70}, boost_most=0.5
            ),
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
                Good.LUXURIES, 4, {Need.FRUIT: 7.5, Need.CHEMICALS: 7.5, Need.GLASS: 7.5}
            ),
            BuildingKind.CHOCOLATE_FACTORY: Recipe(
                Good.LUXURIES, 1, {Need.COCOA: 2.2, Need.REFINED_SUGAR: 1.1, Need.MILK: 1.1}
            ),
            BuildingKind.CRYSTAL_GLASSWORKS: Recipe(
                Good.LUXURIES, 2, {Need.GLASS: 2.5, Need.SAND: 1.25}
            ),
            BuildingKind.PIANO_FACTORY: Recipe(
                Good.LUXURIES,
                5,
                {Need.PLANKS: 6, Need.CASTINGS: 2, Need.FIBRE: 2, Need.CHEMICALS: 0.6},
            ),
            BuildingKind.FASHION_HOUSE: Recipe(
                Good.LUXURIES,
                4,
                {Need.CLOTHES: 0.15, Need.SHOES: 0.075},
                {Need.FURS: 0.5},
                boost_most=FUR_TRIM_BOOST,
            ),
            BuildingKind.SADDLER: Recipe(Good.LUXURIES, 3, {Need.LEATHER: 50 / 3}),
            BuildingKind.GUN_FACTORY: Recipe(Good.GUNS, 60, {Need.STEEL: 0.54, Need.PLANKS: 0.27}),
            BuildingKind.TANK_FACTORY: Recipe(
                Good.TANKS, 12, {Need.STEEL: 6, Need.FUEL: FACTORY_FUEL / 12}
            ),
            BuildingKind.PLANE_FACTORY: Recipe(
                Good.PLANES,
                1,
                {
                    Need.STEEL: 2_000,
                    Need.COPPER: 150,
                    Need.FUEL: FACTORY_FUEL,
                    Need.CHEMICALS: 150,
                    Need.PLASTICS: 200,
                    Need.CASTINGS: 1_000,
                    Need.MACHINERY: 250,
                    Need.APPLIANCES: 50,
                    Need.ELECTRONICS: 200,
                },
            ),
            BuildingKind.FOOD_PLANT: Recipe(Good.CANS, 200, {Need.FRUIT: 0.3, Need.STEEL: 0.1}),
            BuildingKind.BAKERY: Recipe(
                Good.BREAD,
                70,
                {Need.WHEAT: 1 / 3},
                {Need.REFINED_SUGAR: 3 / 70, Need.COCOA: 3 / 70, Need.CHEMICALS: 5 / 70},
                boost_most=0.75,
            ),
            BuildingKind.JUICE_WORKS: Recipe(
                Good.JUICE,
                200,
                {Need.FRUIT: 0.5, Need.GLASS: 0.15},
                {Need.REFINED_SUGAR: 0.1, Need.CHEMICALS: 0.1},
                swaps={Need.PLASTICS: (Need.GLASS, 1.0)},
                boost_most=1.0,
            ),
            BuildingKind.COLA_BOTTLER: Recipe(
                Good.COLA,
                150,
                {
                    Need.REFINED_SUGAR: 0.2,
                    Need.CHEMICALS: 0.2,
                    Need.COFFEE: 1 / 15,
                    Need.GLASS: 1 / 3,
                },
                swaps={Need.PLASTICS: (Need.GLASS, 1.0), Need.STEEL: (Need.GLASS, 5.0)},
            ),
            BuildingKind.FACTORY: Recipe(
                Good.GOODS,
                10,
                {Need.PLANKS: 1.0, Need.STEEL: 0.5},
                {Need.COPPER: 0.8, Need.PAPER: 1.6},
                boost_most=PACKAGING_MOST,
            ),
            BuildingKind.BIG_FACTORY: Recipe(
                Good.GOODS,
                30,
                {Need.PLANKS: 1.0, Need.STEEL: 0.5},
                {Need.COPPER: 0.8, Need.PAPER: 1.6, Need.RUBBER: 2 / 3},
                boost_most=PACKAGING_MOST,
            ),
            BuildingKind.MEGA_FACTORY: Recipe(
                Good.GOODS,
                60,
                {Need.PLANKS: 1.0, Need.STEEL: 0.5},
                {
                    Need.COPPER: 0.8,
                    Need.PAPER: 1.6,
                    Need.RUBBER: 2 / 3,
                    Need.PLASTICS: 1 / 3,
                    Need.MACHINERY: 5 / 6,
                },
                boost_most=PACKAGING_MOST,
            ),
            BuildingKind.SHIPYARD: Recipe(Good.GOODS, 20, {Need.STEEL: 0.54, Need.PLANKS: 0.27}),
            BuildingKind.TEXTILE_MILL: Recipe(
                Good.CLOTHES,
                37.5,
                {Need.FIBRE: 2.5},
                other=Recipe(Good.LUXURIES, 6, {Need.SILK: 1.5}),
            ),
            BuildingKind.FURNITURE_MAKER: Recipe(
                Good.FURNITURE,
                12,
                {Need.PLANKS: 1.1},
                {Need.WAX: 0.5, Need.LEATHER: 0.5, Need.CHEMICALS: 10 / 12},
                boost_most=FURNITURE_BOOST,
            ),
            BuildingKind.TOOL_WORKS: Recipe(Good.TOOLS, 50, {Need.STEEL: 1.0}),
            BuildingKind.BARREL_MAKER: Recipe(Good.BARRELS, 25, {Need.PLANKS: 0.49}),
            BuildingKind.WINERY: Recipe(Good.WINE, 1.8, {Need.GRAPES: 8.0}, {Need.BARRELS: 2.0}),
            BuildingKind.REFINERY: Recipe(Good.FUEL, 60, {Need.OIL: 1.0}),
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
                10,
                {Need.STEEL: 5.0, Need.FUEL: 2.5},
                {Need.LEATHER: 1.5, Need.CASTINGS: 1.5, Need.TOOLS: 0.6, Need.CHEMICALS: 3.0},
                boost_most=CAR_BOOST,
            ),
            BuildingKind.MACHINE_WORKS: Recipe(
                Good.MACHINERY,
                25,
                {Need.STEEL: 0.75},
                {Need.CASTINGS: 0.05, Need.COPPER: 0.375},
                boost_most=CASTINGS_BOOST,
            ),
            BuildingKind.BRICKWORKS: Recipe(Good.BRICKS, 60, {Need.CLAY: 3.0}, {Need.HEATING: 0.5}),
            BuildingKind.CEMENT_WORKS: Recipe(
                Good.CEMENT, 20, {Need.LIMESTONE: 5.0, Need.HEATING: 1.5}
            ),
            BuildingKind.GLASSWORKS: Recipe(
                Good.GLASS, 20, {Need.SAND: 1.5, Need.HEATING: 1.0}, {Need.LIMESTONE: 0.5}
            ),
            BuildingKind.BREWERY: Recipe(
                Good.BEER, 20, {Need.HOPS: 0.5}, {Need.BARRELS: 0.5, Need.HEATING: 0.5}
            ),
            BuildingKind.DISTILLERY: Recipe(Good.VODKA, 5, {Need.POTATOES: 4.0}, {Need.GLASS: 1.0}),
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
                Good.LEATHER,
                37.5,
                {Need.CATTLE: 1 / 3},
                {Need.LIMESTONE: 1 / 6},
                swaps={Need.SHEEP: (Need.CATTLE, 2 / 3)},
            ),
            BuildingKind.MEAT_FACTORY: Recipe(
                Good.MEAT,
                BUTCHER_MOST,
                {Need.CATTLE: 1 / meat_from(Good.CATTLE)},
                {Need.CHEMICALS: 2 / BUTCHER_MOST},
                boost_most=0.25,
                swaps={
                    Need(animal.value): (Need.CATTLE, meat_from(animal) / meat_from(Good.CATTLE))
                    for animal in (Good.PIGS, Good.SHEEP, Good.CHICKENS)
                },
            ),
            BuildingKind.SHOE_FACTORY: Recipe(
                Good.SHOES, 12, {Need.LEATHER: 1.2}, {Need.WAX: 0.5}, boost_most=WAX_BOOST
            ),
            BuildingKind.NITROGEN_WORKS: Recipe(Good.FERTILISER, 60, {Need.GAS: 1.0}),
            BuildingKind.PLASTICS_WORKS: Recipe(
                Good.PLASTICS, 60, {Need.OIL: 0.35, Need.CHEMICALS: 0.35}
            ),
            BuildingKind.APPLIANCE_FACTORY: Recipe(
                Good.APPLIANCES,
                20,
                {Need.STEEL: 0.32, Need.COPPER: 0.16, Need.PLASTICS: 0.16, Need.ELECTRONICS: 0.08},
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
            BuildingKind.GASWORKS: Recipe(Good.GAS, 60, {Need.COAL: 1 / 3}),
            **{
                plant: Recipe(Good.ELECTRICITY, made, {fuel: burnt / made})
                for plant, (fuel, burnt, made) in PLANT_BURNS.items()
            },
            BuildingKind.PORCELAIN_WORKS: Recipe(
                Good.PORCELAIN, 20, {Need.CLAY: 2.1}, {Need.HEATING: 0.25}
            ),
            # Churches make faith from the candles they burn, and more with incense, bread and
            # wine; venues make entertainment from drink and the like. Each makes about twice
            # the worth of what it must take.
            BuildingKind.CHURCH: _serves(
                Good.FAITH,
                99,
                {Need.WAX: 1.2},
                {Need.INCENSE: 1.2, Need.BREAD: 10, Need.WINE: 1},
            ),
            BuildingKind.BASILICA: _serves(
                Good.FAITH,
                1_230,
                {Need.WAX: 20},
                {Need.INCENSE: 12, Need.BREAD: 30, Need.WINE: 3},
            ),
            BuildingKind.CATHEDRAL: _serves(
                Good.FAITH,
                2_512,
                {Need.WAX: 40},
                {Need.INCENSE: 25, Need.BREAD: 100, Need.WINE: 10},
            ),
            BuildingKind.TAVERN: _serves(
                Good.ENTERTAINMENT, 100, {Need.ALCOHOL: 50}, {Need.FOOD: 50}
            ),
            BuildingKind.CLUB: _serves(
                Good.ENTERTAINMENT, 250, {Need.ALCOHOL: 50}, {Need.CHEMICALS: 8}
            ),
            BuildingKind.SUSHI_HUT: _serves(
                Good.ENTERTAINMENT, 250, {Need.FISH: 50, Need.RICE: 50}, {Need.SOY_SAUCE: 10}
            ),
            BuildingKind.THEATRE: _serves(
                Good.ENTERTAINMENT,
                561,
                {Need.CLOTHES: 6, Need.GLASS: 3, Need.PAPER: 3},
                {Need.WAX: 3, Need.LUXURIES: 1},
            ),
            BuildingKind.AMUSEMENT_PARK: _serves(
                Good.ENTERTAINMENT, 1_000, {Need.FOOD: 120, Need.BEER: 60}
            ),
            BuildingKind.OLYMPIC_STADIUM: _serves(
                Good.ENTERTAINMENT, 1_000, {Need.FOOD: 300, Need.BEER: 120}
            ),
            BuildingKind.SAWMILL: Recipe(
                Good.PLANKS,
                SAWMILL_MOST,
                {Need.LOGS: 1.0},
                {Need.MACHINERY: 3 / SAWMILL_MOST, Need.FUEL: 20 / SAWMILL_MOST},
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
        BuildingKind.MINE: {Good.COAL: 20},
        BuildingKind.LOGGING_CAMP: {Good.LOGS: 24},
        BuildingKind.IRON_MINE: {Good.IRON: 22.5},
        BuildingKind.COPPER_MINE: {Good.COPPER: 19},
        BuildingKind.GOLD_MINE: {Good.GOLD: 6},
        BuildingKind.DIAMOND_MINE: {Good.DIAMONDS: 2},
        BuildingKind.SILVER_MINE: {Good.SILVER: 8},
        BuildingKind.TRAPPER: {Good.FURS: 2},
        BuildingKind.MINK_FARM: {Good.FURS: 2},
        BuildingKind.SILK_FARM: {Good.SILK: 13},
        BuildingKind.COCOA_PLANTATION: {Good.COCOA: 5},
        BuildingKind.OIL_WELL: {Good.OIL: 75, Good.GAS: 15},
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
        BuildingKind.SAND_PIT: {Good.SAND: 15},
        BuildingKind.POTATO_FARM: {Good.POTATOES: 6},
        BuildingKind.RICE_PADDY: {Good.RICE: 13},
        BuildingKind.SOY_FIELD: {Good.SOYBEANS: 6},
        BuildingKind.MAIZE_FIELD: {Good.MAIZE: 13},
        BuildingKind.TEA_PLANTATION: {Good.TEA: 3.5},
        BuildingKind.CATTLE_RANCH: {Good.CATTLE: 1.5, Good.MILK: 4},
        BuildingKind.PIG_FARM: {Good.PIGS: 3},
        BuildingKind.CHICKEN_FARM: {Good.CHICKENS: 4, Good.EGGS: 4},
        BuildingKind.FLAX_FIELD: {Good.FLAX: 20},
        BuildingKind.HOP_GARDEN: {Good.HOPS: 11},
        BuildingKind.SALT_CATHEDRAL: {Good.FAITH: 100, Good.SALT: 150},
        BuildingKind.CAR_DEALER: {Good.ENTERTAINMENT: 50},
        BuildingKind.ST_PETERS: {
            Good.FAITH: ST_PETERS_FAITH,
            Good.WINE: ST_PETERS_WINE,
            Good.BREAD: ST_PETERS_BREAD,
            Good.FISH: ST_PETERS_FISHES,
        },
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
# What processors can do without but that make them more satisfied, a month: every works but those
# that make building materials themselves (makes_materials) builds with a unit of them for each
# TRADE_A_MATERIAL dollars of its trade, the worth of all it takes and makes at full output. They
# make no more for it: only what they make and sell, and these, satisfy them.
TRADE_A_MATERIAL = 33_400.0


def trade_of(recipe: Recipe) -> float:
    """The worth of all a works takes and makes in a month at full output, each input counted at
    the cheapest good meeting it."""
    taken = sum(
        amount * min(price_of(good) for good in FITS[need])
        for need, amount in recipe.per_unit.items()
        if FITS.get(need)
    )
    return recipe.most * (taken + price_of(recipe.makes))


def makes_materials(recipe: Recipe) -> bool:
    """Whether a works makes any building material: it doesn't buy what it makes itself."""
    made = {recipe.makes, *recipe.also}
    if recipe.other is not None:
        made.add(recipe.other.makes)
    return not made.isdisjoint(FITS[Need.MATERIALS])


WORKS_BONUSES: Mapping[BuildingKind, Mapping[Need, float]] = MappingProxyType(
    {
        kind: {}
        if makes_materials(recipe)
        else {Need.MATERIALS: trade_of(recipe) / TRADE_A_MATERIAL}
        for kind, recipe in RECIPES.items()
    }
)

# The work every building but homes and churches makes a month, which homes take as a bonus
# (HOME_BONUSES): no good meets it and nothing carries it. It goes only by wire, as faith does, to
# the homes up to railroads.sim.reach.WIRED_REACH cells around, by how much its maker worked that
# month (railroads.sim.economy), and earns nothing. Big and mega works make as much more as their
# recipes do (_with_merged).
_WORK_MADE: Mapping[BuildingKind, float] = {
    BuildingKind.FARM: 3,
    BuildingKind.MINE: 10,
    BuildingKind.FACTORY: 30,
    BuildingKind.BIG_FACTORY: 90,
    BuildingKind.MEGA_FACTORY: 250,
    BuildingKind.ORCHARD: 2,
    BuildingKind.DATE_PALMS: 3,
    BuildingKind.ORANGE_FARM: 2,
    BuildingKind.BANANAS: 3,
    BuildingKind.SUGAR: 2,
    BuildingKind.FOOD_PLANT: 25,
    BuildingKind.BAKERY: 5,
    BuildingKind.FISHERY: 5,
    BuildingKind.SHEEP_FARM: 3,
    BuildingKind.COTTON_FIELD: 5,
    BuildingKind.VINEYARD: 2,
    BuildingKind.COFFEE_PLANTATION: 2,
    BuildingKind.RUBBER_PLANTATION: 3,
    BuildingKind.IRON_MINE: 40,
    BuildingKind.COPPER_MINE: 40,
    BuildingKind.GOLD_MINE: 40,
    BuildingKind.DIAMOND_MINE: 30,
    BuildingKind.SILVER_MINE: 40,
    BuildingKind.OIL_WELL: 20,
    BuildingKind.SALT_WORKS: 40,
    BuildingKind.TEXTILE_MILL: 20,
    BuildingKind.FURNITURE_MAKER: 8,
    BuildingKind.TOOL_WORKS: 30,
    BuildingKind.WINERY: 10,
    BuildingKind.BARREL_MAKER: 4,
    BuildingKind.BEEKEEPER: 2,
    BuildingKind.INCENSE_GROVE: 2,
    BuildingKind.REFINERY: 40,
    BuildingKind.CHEMICAL_WORKS: 20,
    BuildingKind.NITROGEN_WORKS: 25,
    BuildingKind.ELECTRONICS_PLANT: 30,
    BuildingKind.CAR_FACTORY: 100,
    BuildingKind.CAR_DEALER: 5,
    BuildingKind.JEWELLER: 5,
    BuildingKind.MINT: 15,
    BuildingKind.SCULPTOR: 5,
    BuildingKind.CRYSTAL_GLASSWORKS: 10,
    BuildingKind.PIANO_FACTORY: 10,
    BuildingKind.FASHION_HOUSE: 5,
    BuildingKind.TRAPPER: 2,
    BuildingKind.MINK_FARM: 3,
    BuildingKind.SILK_FARM: 3,
    BuildingKind.COCOA_PLANTATION: 5,
    BuildingKind.PERFUMERY: 5,
    BuildingKind.CHOCOLATE_FACTORY: 20,
    BuildingKind.OUTPOST: 50,
    BuildingKind.BASE: 150,
    BuildingKind.HEADQUARTERS: 450,
    BuildingKind.GUN_FACTORY: 25,
    BuildingKind.TANK_FACTORY: 100,
    BuildingKind.PLANE_FACTORY: 300,
    BuildingKind.AIRPORT: 30,
    BuildingKind.STEEL_MILL: 100,
    BuildingKind.SHIPYARD: 40,
    BuildingKind.LOGGING_CAMP: 8,
    BuildingKind.SAWMILL: 10,
    BuildingKind.PORT: 15,
    BuildingKind.BIG_PORT: 45,
    BuildingKind.MEGA_PORT: 100,
    BuildingKind.CLAY_PIT: 10,
    BuildingKind.LIMESTONE_QUARRY: 15,
    BuildingKind.SAND_PIT: 10,
    BuildingKind.POTATO_FARM: 2,
    BuildingKind.RICE_PADDY: 2,
    BuildingKind.SOY_FIELD: 2,
    BuildingKind.MAIZE_FIELD: 2,
    BuildingKind.TEA_PLANTATION: 2,
    BuildingKind.SOY_SAUCE_BREWERY: 10,
    BuildingKind.TOFU_MAKER: 5,
    BuildingKind.MISO_MAKER: 5,
    BuildingKind.FISH_DRYER: 5,
    BuildingKind.CATTLE_RANCH: 3,
    BuildingKind.PIG_FARM: 3,
    BuildingKind.CHICKEN_FARM: 3,
    BuildingKind.GASWORKS: 15,
    BuildingKind.POTTER: 2,
    BuildingKind.TILE_WORKS: 15,
    BuildingKind.FOUNDRY: 20,
    BuildingKind.DAIRY: 5,
    BuildingKind.SAUSAGE_MAKER: 5,
    BuildingKind.CARPET_WEAVER: 5,
    BuildingKind.CLOCK_MAKER: 3,
    BuildingKind.MIRROR_MAKER: 5,
    BuildingKind.SADDLER: 4,
    BuildingKind.MANOR: 10,
    BuildingKind.HOSPITAL: 20,
    BuildingKind.RAILWAY_WORKS: 10,
    BuildingKind.FLAX_FIELD: 2,
    BuildingKind.HOP_GARDEN: 3,
    BuildingKind.MACHINE_WORKS: 30,
    BuildingKind.BRICKWORKS: 20,
    BuildingKind.CEMENT_WORKS: 20,
    BuildingKind.GLASSWORKS: 10,
    BuildingKind.BREWERY: 10,
    BuildingKind.DISTILLERY: 10,
    BuildingKind.SAKE_BREWERY: 10,
    BuildingKind.TANNERY: 4,
    BuildingKind.SHOE_FACTORY: 15,
    BuildingKind.PLASTICS_WORKS: 30,
    BuildingKind.APPLIANCE_FACTORY: 30,
    BuildingKind.PAPER_MILL: 15,
    BuildingKind.PRINTING_WORKS: 15,
    BuildingKind.SUGAR_REFINERY: 20,
    BuildingKind.PORCELAIN_WORKS: 5,
    BuildingKind.MEAT_FACTORY: 5,
    BuildingKind.POWER_PLANT: 30,
    BuildingKind.DIESEL_POWER_PLANT: 30,
    BuildingKind.GAS_POWER_PLANT: 30,
    BuildingKind.SPACE_CENTER: 100,
    BuildingKind.PEAR_HQ: 100,
    BuildingKind.GIGAFACTORY: 100,
    BuildingKind.ROYAL_PALACE: 15,
    BuildingKind.SALT_CATHEDRAL: 20,
    BuildingKind.SPA_RESORT: 10,
    BuildingKind.WORLDS_FAIR: 20,
    BuildingKind.FILM_STUDIO: 20,
    BuildingKind.HOTEL: 10,
    BuildingKind.JUICE_WORKS: 20,
    BuildingKind.COLA_BOTTLER: 50,
    BuildingKind.TAVERN: 3,
    BuildingKind.CLUB: 5,
    BuildingKind.SUSHI_HUT: 5,
    BuildingKind.THEATRE: 5,
    BuildingKind.OLYMPIC_STADIUM: 10,
    BuildingKind.ST_PETERS: 10,
    BuildingKind.AMUSEMENT_PARK: 10,
}
WORK_MADE: Mapping[BuildingKind, float] = MappingProxyType(
    {
        **_WORK_MADE,
        **{
            grown: _WORK_MADE[kind] * MERGED_MAKES[step - 1]
            for kind, sizes in MERGED.items()
            for step, grown in enumerate(sizes, start=1)
        },
    }
)

# What homes must have a month, the most important first (NEED_RANKS): they want as much again of
# each as a bonus (BONUS_PART). A skyscraper houses as many as three blocks of flats and takes what
# they do, but no drink, and as much again heating, building materials, luxuries and appliances
# for the offices on its other floors.
HOME_MUSTS: Mapping[BuildingKind, Mapping[Need, float]] = MappingProxyType(
    {
        BuildingKind.HOUSE: {
            Need.FOOD: 10,
            Need.HEATING: 2,
            Need.MATERIALS: 1,
            Need.COMMON: 1,
            Need.FUEL: 1.5,
        },
        BuildingKind.TENEMENT: {
            Need.FOOD: 70,
            Need.HEATING: 14,
            Need.MATERIALS: 10,
            Need.COMMON: 10,
            Need.LUXURIES: 2.5,
            Need.FUEL: 15,
        },
        BuildingKind.FLATS: {
            Need.FOOD: 280,
            Need.HEATING: 55,
            Need.MATERIALS: 50,
            Need.COMMON: 50,
            Need.LUXURIES: 12.5,
            Need.FUEL: 60,
        },
        BuildingKind.SKYSCRAPER: {
            Need.FOOD: 337.5,
            Need.HEATING: 300,
            Need.MATERIALS: 300,
            Need.COMMON: 150,
            Need.LUXURIES: 90,
            Need.FUEL: 180,
            Need.APPLIANCES: 9,
        },
    }
)
# What homes take only as bonus goods a month.
HOME_BONUSES: Mapping[BuildingKind, Mapping[Need, float]] = MappingProxyType(
    {
        BuildingKind.HOUSE: {
            Need.WORK: 2,
            Need.ALCOHOL: 1,
            Need.NEWSPAPERS: 2,
            Need.WAX: 0.3,
            Need.CARS: 0.05,
            Need.APPLIANCES: 0.1,
            Need.FAITH: 1,
            Need.ENTERTAINMENT: 0.5,
        },
        BuildingKind.TENEMENT: {
            Need.WORK: 12,
            Need.ALCOHOL: 10,
            Need.NEWSPAPERS: 6,
            Need.WAX: 3,
            Need.CARS: 0.5,
            Need.APPLIANCES: 1,
            Need.FAITH: 5,
            Need.ENTERTAINMENT: 5,
        },
        BuildingKind.FLATS: {
            Need.WORK: 36,
            Need.ALCOHOL: 40,
            Need.CARS: 2,
            Need.NEWSPAPERS: 24,
            Need.APPLIANCES: 5,
            Need.FAITH: 15,
            Need.ENTERTAINMENT: 25,
        },
        BuildingKind.SKYSCRAPER: {
            Need.WORK: 108,
            Need.CARS: 6,
            Need.NEWSPAPERS: 60,
            Need.ELECTRONICS: 20,
            Need.PAPER: 12,
            Need.FAITH: 24,
            Need.ENTERTAINMENT: 144,
        },
    }
)

_NEEDS: Mapping[BuildingKind, Mapping[Need, float]] = MappingProxyType(
    {
        **{
            kind: {
                **{need: 2 * amount for need, amount in musts.items()},
                **HOME_BONUSES[kind],
            }
            for kind, musts in HOME_MUSTS.items()
        },
        BuildingKind.MANOR: {
            Need.FOOD: 60,
            Need.LUXURIES: 3,
            Need.ALCOHOL: 8,
            Need.HEATING: 6,
            Need.FURNITURE: 2,
            Need.FURS: 0.5,
            Need.COLA: 3,
        },
        BuildingKind.HOSPITAL: {
            Need.FOOD: 185,
            Need.CHEMICALS: 37,
            Need.COMMON: 40,
            Need.HEATING: 18,
            Need.GLASS: 18,
            Need.WAX: 37,
        },
        BuildingKind.FARM: {Need.MACHINERY: 3, Need.LIMESTONE: 6, Need.FERTILISER: 3},
        BuildingKind.MINE: {Need.PLANKS: 6, Need.MACHINERY: 3},
        BuildingKind.IRON_MINE: {Need.MACHINERY: 1.5},
        BuildingKind.LOGGING_CAMP: {Need.MACHINERY: 3},
        BuildingKind.RAILWAY_WORKS: {
            Need.COAL: 15,
            Need.CASTINGS: 4,
            Need.TOOLS: 2,
            Need.FUEL: 5,
            Need.SAND: 5,
            Need.PLANKS: 6,
        },
        BuildingKind.SPACE_CENTER: {
            Need.ELECTRONICS: 200,
            Need.FUEL: 50,
            Need.PLANES: 1,
            Need.FOOD: 200,
        },
        BuildingKind.PEAR_HQ: {Need.ELECTRONICS: 300, Need.FOOD: 600},
        BuildingKind.GIGAFACTORY: {
            Need.STEEL: 120,
            Need.ELECTRONICS: 120,
            Need.CHEMICALS: 200,
            Need.COPPER: 200,
        },
        BuildingKind.ROYAL_PALACE: {
            Need.FOOD: 120,
            Need.WINE: 60,
            Need.PORCELAIN: 20,
            Need.FURNITURE: 12,
            Need.WAX: 12,
        },
        BuildingKind.SPA_RESORT: {
            Need.FOOD: 60,
            Need.ALCOHOL: 12,
            Need.LUXURIES: 20,
            Need.BEER: 12,
            Need.NEWSPAPERS: 12,
        },
        BuildingKind.WORLDS_FAIR: {
            Need.GOODS: 120,
            Need.ELECTRONICS: 40,
            Need.CARS: 2,
            Need.LUXURIES: 10,
            Need.PLANES: 1,
            Need.COMMON: 60,
        },
        BuildingKind.FILM_STUDIO: {Need.CLOTHES: 30, Need.ELECTRONICS: 20, Need.CHEMICALS: 30},
        BuildingKind.CATTLE_RANCH: {Need.FEED: 20},
        BuildingKind.PIG_FARM: {Need.FEED: 20, Need.POTATOES: 10},
        BuildingKind.CHICKEN_FARM: {Need.FEED: 20},
        BuildingKind.SHEEP_FARM: {Need.FEED: 11, Need.MACHINERY: 0.5},
        BuildingKind.HOTEL: {
            Need.FOOD: 200,
            Need.ALCOHOL: 40,
            Need.FURNITURE: 40,
            Need.NEWSPAPERS: 5,
            Need.LUXURIES: 3,
        },
        BuildingKind.MINT: {Need.BULLION: 100, Need.COPPER: 150, Need.PAPER: 1_000},
        BuildingKind.CAR_DEALER: {Need.CARS: 10, Need.RUBBER: 10},
        BuildingKind.OUTPOST: {
            Need.GUNS: 20,
            Need.FOOD: 30,
            Need.CARS: 2,
            Need.HEATING: 10,
            Need.COMMON: 30,
        },
        BuildingKind.BASE: {
            Need.GUNS: 60,
            Need.TANKS: 1,
            Need.FOOD: 100,
            Need.CARS: 6,
            Need.HEATING: 30,
            Need.COMMON: 90,
        },
        BuildingKind.HEADQUARTERS: {
            Need.GUNS: 180,
            Need.TANKS: 5,
            Need.PLANES: 1,
            Need.FOOD: 300,
            Need.CARS: 18,
            Need.HEATING: 90,
            Need.COMMON: 180,
        },
        BuildingKind.AIRPORT: {Need.FUEL: 200, Need.PLANES: 1},
        BuildingKind.ST_PETERS: {
            Need.WAX: 120,
            Need.INCENSE: 70,
            Need.BREAD: ST_PETERS_LOAVES,
            Need.FISH: ST_PETERS_FISH,
        },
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
    BuildingKind.FOUNDRY,
    Need.CASTINGS,
    Need.WHEAT,
    Need.FEED,
    Need.CATTLE,
    Need.PIGS,
    Need.SHEEP,
    Need.FRUIT,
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
    *PLANT_BURNS,
    Need.HEATING,
    BuildingKind.TILE_WORKS,
    Need.STOVE_TILES,
    BuildingKind.BRICKWORKS,
    Need.BRICKS,
    BuildingKind.CEMENT_WORKS,
    Need.CEMENT,
    BuildingKind.GLASSWORKS,
    Need.GLASS,
    Need.MATERIALS,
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
    Need.FURS,
    BuildingKind.FASHION_HOUSE,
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
    Need.CHICKENS,
    BuildingKind.MEAT_FACTORY,
    Need.MEAT,
    BuildingKind.SAUSAGE_MAKER,
    Need.MILK,
    BuildingKind.CHOCOLATE_FACTORY,
    Need.LUXURIES,
    BuildingKind.DAIRY,
    BuildingKind.FOOD_PLANT,
    BuildingKind.JUICE_WORKS,
    BuildingKind.COLA_BOTTLER,
    Need.COLA,
    Need.FOOD,
    Need.BREAD,
    BuildingKind.CHURCH,
    BuildingKind.BASILICA,
    BuildingKind.CATHEDRAL,
    Need.FAITH,
    BuildingKind.TAVERN,
    BuildingKind.CLUB,
    BuildingKind.SUSHI_HUT,
    BuildingKind.THEATRE,
    BuildingKind.AMUSEMENT_PARK,
    BuildingKind.OLYMPIC_STADIUM,
    Need.ENTERTAINMENT,
    BuildingKind.FACTORY,
    BuildingKind.BIG_FACTORY,
    BuildingKind.MEGA_FACTORY,
    BuildingKind.SHIPYARD,
    Need.GOODS,
    Need.COMMON,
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
# (railroads.sim.ladders.RESOURCES), beer, newspapers, furniture and cola, the wheat or maize animals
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
    own year for that need if it has one."""
    return max(NEED_YEARS.get(need, 0), KIND_NEED_YEARS.get((kind, need), 0))


# Homes must have what HOME_MUSTS lists, more of each the bigger they grow; everything else they
# want is a bonus good.
HOMES = frozenset({BuildingKind.HOUSE, BuildingKind.TENEMENT, BuildingKind.FLATS})
# Needs whose last part is only a bonus: a home wants twice what it must have of each need
# (HOME_MUSTS), and the second half counts as a bonus good (railroads.sim.economy).
BONUS_PART: Mapping[tuple[BuildingKind, Need], float] = MappingProxyType(
    {(kind, need): amount for kind, musts in HOME_MUSTS.items() for need, amount in musts.items()}
)

# What a building must get counts towards its satisfaction by how much each need matters to it:
# its needs in NEED_RANKS order, the most important first, weigh RANK_WEIGHTS by the Fibonacci
# numbers and each one past them RANK_WEIGHT_REST; needs a kind does not rank come after those it
# does, in the order of its needs. Satisfaction is the share of each it got, weighed so.
RANK_WEIGHTS = (8.0, 5.0, 3.0, 2.0)
RANK_WEIGHT_REST = 1.0
NEED_RANKS: Mapping[BuildingKind, tuple[Need, ...]] = MappingProxyType(
    {
        **{kind: tuple(musts) for kind, musts in HOME_MUSTS.items()},
        BuildingKind.MANOR: (Need.FOOD, Need.LUXURIES, Need.ALCOHOL, Need.HEATING),
        BuildingKind.HOSPITAL: (
            Need.FOOD,
            Need.CHEMICALS,
            Need.COMMON,
            Need.HEATING,
            Need.GLASS,
        ),
        **dict.fromkeys(
            (BuildingKind.OUTPOST, BuildingKind.BASE, BuildingKind.HEADQUARTERS),
            (
                Need.GUNS,
                Need.TANKS,
                Need.PLANES,
                Need.FOOD,
                Need.CARS,
                Need.HEATING,
                Need.COMMON,
            ),
        ),
    }
)


# Needs only some kinds of building take as a bonus: palaces light candles and hospitals make
# salves and dressings with wax; hotels take luxury goods, and manors furs.
KIND_BONUSES: Mapping[BuildingKind, frozenset[Need]] = MappingProxyType(
    {
        BuildingKind.MANOR: frozenset({Need.FURS}),
        BuildingKind.ROYAL_PALACE: frozenset({Need.WAX}),
        BuildingKind.HOSPITAL: frozenset({Need.WAX}),
        BuildingKind.HOTEL: frozenset({Need.LUXURIES}),
        BuildingKind.MINT: frozenset({Need.PAPER}),
        BuildingKind.SPACE_CENTER: frozenset({Need.PLANES}),
        BuildingKind.AIRPORT: frozenset({Need.PLANES}),
    }
)
