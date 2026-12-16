"""How rare each kind of building is: how many of it stand on a typical map, in the colours of
rarity everywhere in the game (railroads.sim.ports.Tier): green common, blue rare, purple epic,
gold legendary. A rarer works' goods are worth more over what it takes, it trades more a month
and supply levels put it up less often. Measured on the maps of 1950 (docs/proposals) with a few
set by hand; big works are a rarity rarer than the works they grew from and mega works two, and
one-off buildings legendary unless set otherwise."""

from collections.abc import Mapping
from types import MappingProxyType

from railroads.sim.constructions import GREW_FROM, ONE_OFFS
from railroads.sim.constructions import BuildingKind as B
from railroads.sim.ports import Tier

C, R, E, L = Tier.COMMON, Tier.RARE, Tier.EPIC, Tier.LEGENDARY

_RARITY: dict[B, Tier] = {
    B.FARM: C,
    B.HOUSE: C,
    B.TENEMENT: R,
    B.FLATS: E,
    B.MINE: C,
    B.FACTORY: R,
    B.SKYSCRAPER: L,
    B.ORCHARD: C,
    B.DATE_PALMS: C,
    B.ORANGE_FARM: C,
    B.BANANAS: C,
    B.SUGAR: C,
    B.FOOD_PLANT: R,
    B.BAKERY: C,
    B.FISHERY: C,
    B.SHEEP_FARM: C,
    B.COTTON_FIELD: R,
    B.VINEYARD: R,
    B.COFFEE_PLANTATION: E,
    B.RUBBER_PLANTATION: E,
    B.IRON_MINE: R,
    B.COPPER_MINE: R,
    B.GOLD_MINE: E,
    B.SILVER_MINE: E,
    B.MINT: E,
    B.SCULPTOR: C,
    B.CRYSTAL_GLASSWORKS: R,
    B.PIANO_FACTORY: L,
    B.FASHION_HOUSE: L,
    B.TRAPPER: C,
    B.MINK_FARM: C,
    B.SILK_FARM: E,
    B.COCOA_PLANTATION: C,
    B.PERFUMERY: R,
    B.CHOCOLATE_FACTORY: C,
    B.DIAMOND_MINE: L,
    B.OIL_WELL: E,
    B.SALT_WORKS: E,
    B.TEXTILE_MILL: C,
    B.FURNITURE_MAKER: R,
    B.TOOL_WORKS: R,
    B.WINERY: R,
    B.BARREL_MAKER: R,
    B.BEEKEEPER: C,
    B.INCENSE_GROVE: E,
    B.CHURCH: R,
    B.BASILICA: E,
    B.CATHEDRAL: L,
    B.REFINERY: R,
    B.CHEMICAL_WORKS: R,
    B.NITROGEN_WORKS: R,
    B.ELECTRONICS_PLANT: E,
    B.CAR_FACTORY: E,
    B.CAR_DEALER: E,
    B.JEWELLER: L,
    B.OUTPOST: R,
    B.BASE: E,
    B.HEADQUARTERS: L,
    B.GUN_FACTORY: R,
    B.TANK_FACTORY: E,
    B.PLANE_FACTORY: L,
    B.AIRPORT: E,
    B.STEEL_MILL: C,
    B.SHIPYARD: E,
    B.LOGGING_CAMP: C,
    B.SAWMILL: C,
    B.PORT: E,
    B.CLAY_PIT: C,
    B.LIMESTONE_QUARRY: C,
    B.SAND_PIT: C,
    B.POTATO_FARM: C,
    B.RICE_PADDY: C,
    B.SOY_FIELD: C,
    B.MAIZE_FIELD: C,
    B.TEA_PLANTATION: R,
    B.SOY_SAUCE_BREWERY: C,
    B.TOFU_MAKER: R,
    B.MISO_MAKER: R,
    B.FISH_DRYER: R,
    B.CATTLE_RANCH: C,
    B.PIG_FARM: C,
    B.CHICKEN_FARM: C,
    B.GASWORKS: R,
    B.POTTER: C,
    B.TILE_WORKS: R,
    B.FOUNDRY: R,
    B.DAIRY: C,
    B.SAUSAGE_MAKER: C,
    B.CARPET_WEAVER: R,
    B.CLOCK_MAKER: R,
    B.MIRROR_MAKER: R,
    B.SADDLER: R,
    B.MANOR: E,
    B.THEATRE: R,
    B.HOSPITAL: E,
    B.FLAX_FIELD: R,
    B.HOP_GARDEN: R,
    B.MACHINE_WORKS: R,
    B.BRICKWORKS: C,
    B.CEMENT_WORKS: R,
    B.GLASSWORKS: R,
    B.BREWERY: C,
    B.DISTILLERY: C,
    B.SAKE_BREWERY: C,
    B.TANNERY: R,
    B.SHOE_FACTORY: E,
    B.PLASTICS_WORKS: R,
    B.APPLIANCE_FACTORY: E,
    B.PAPER_MILL: R,
    B.PRINTING_WORKS: R,
    B.SUGAR_REFINERY: R,
    B.PORCELAIN_WORKS: C,
    B.MEAT_FACTORY: C,
    B.POWER_PLANT: E,
    B.DIESEL_POWER_PLANT: E,
    B.GAS_POWER_PLANT: E,
    B.TAVERN: C,
    B.HOTEL: E,
    B.CLUB: R,
    B.SUSHI_HUT: R,
    B.JUICE_WORKS: R,
    B.COLA_BOTTLER: R,
    B.BIG_FACTORY: R,
    B.MEGA_FACTORY: E,
    B.BIG_PORT: E,
    B.MEGA_PORT: L,
    B.SPA_RESORT: E,
    B.RAILWAY_WORKS: E,
}

TIERS = (C, R, E, L)


def grown_rarity(grown: B, kind: B) -> Tier:
    """A big works is a rarity rarer than the works it grew from and a mega one two, at most
    legendary."""
    steps = 1 if grown.name.startswith("BIG_") else 2
    return TIERS[min(TIERS.index(_RARITY[kind]) + steps, len(TIERS) - 1)]


RARITY: Mapping[B, Tier] = MappingProxyType(
    dict.fromkeys(ONE_OFFS, L)
    | {grown: grown_rarity(grown, kind) for grown, kind in GREW_FROM.items()}
    | _RARITY
)

# The weight in doublings each rarity aims at when its buildings are weighed (docs/principles.md,
# tools/balance_sheet.py): what a building makes against what it takes, its trade and its car.
WEIGHT_TARGETS: Mapping[Tier, float] = MappingProxyType({C: 1, R: 2, E: 3, L: 4})
