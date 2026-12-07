"""How rare each kind of building is: how many of it stand on a typical map, in the colours of
rarity everywhere in the game (railroads.sim.ports.Tier): green common, blue rare, purple epic,
gold legendary. A rarer works' goods are worth more over what it takes, it trades more a month
and supply levels put it up less often. Measured on the maps of 1950 (docs/proposals) with a few
set by hand; big and mega works are as rare as the works they grew from, one-off buildings
legendary."""

from collections.abc import Iterable, Mapping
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
    B.PLANE_FACTORY: E,
    B.AIRPORT: L,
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
    B.MANOR: L,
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
    B.MEGA_FACTORY: R,
    B.BIG_PORT: E,
    B.MEGA_PORT: L,
}

RARITY: Mapping[B, Tier] = MappingProxyType(
    _RARITY
    | {grown: _RARITY[kind] for grown, kind in GREW_FROM.items()}
    | dict.fromkeys(ONE_OFFS, L)
)

# The weight in doublings each rarity aims at when its buildings are weighed (docs/principles.md,
# tools/balance_sheet.py): what a building makes against what it takes, its trade and its car.
WEIGHT_TARGETS: Mapping[Tier, float] = MappingProxyType({C: 1, R: 2, E: 3, L: 4})


# How likely a supply level draws each building of its pool, by its rarity
# (railroads.sim.tiles.SUPPLY_ORDERS), and the most of the draws a rarer colour may take however
# many of its buildings the pool holds; what it would take over that goes to the commoner ones.
DRAW_WEIGHTS: Mapping[Tier, float] = MappingProxyType({C: 10, R: 4, E: 1, L: 0.4})
DRAW_CAPS: Mapping[Tier, float] = MappingProxyType({R: 0.3, E: 0.07, L: 0.03})
COMMONEST_FIRST = (C, R, E, L)


def colour_shares(pool: Iterable[B]) -> dict[Tier, float]:
    """The share of a supply tile's draws each rarity in its pool gets: every building its
    colour's weight (DRAW_WEIGHTS), a rarer colour no more than its cap (DRAW_CAPS), the rest
    shared by the commoner colours as they were."""
    weights: dict[Tier, float] = {}
    for kind in pool:
        tier = RARITY[kind]
        weights[tier] = weights.get(tier, 0.0) + DRAW_WEIGHTS[tier]
    total = sum(weights.values())
    shares = {tier: weight / total for tier, weight in weights.items()}
    for tier in reversed(COMMONEST_FIRST[1:]):
        over = shares.get(tier, 0.0) - DRAW_CAPS[tier]
        commoner = [t for t in COMMONEST_FIRST[: COMMONEST_FIRST.index(tier)] if t in shares]
        if over <= 0 or not commoner:
            continue
        shares[tier] = DRAW_CAPS[tier]
        held = sum(shares[t] for t in commoner)
        for t in commoner:
            shares[t] += over * shares[t] / held
    return shares
