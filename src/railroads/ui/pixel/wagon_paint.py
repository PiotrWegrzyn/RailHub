"""What the wagons are painted in: each in its good's colour (PAINT), faded by soot and dust, and
from the covered vans on with the good's name on a board of its own (SIGNS)."""

from dataclasses import dataclass

from railroads.sim.goods import Good
from railroads.ui.pixel.models import RGB
from railroads.ui.pixel.wagon_bodies import CHALK, mixed

# Each good's wagon's paint, when it was new: the good's colour.
PAINT: dict[Good, RGB] = {
    Good.WHEAT: (186, 144, 74),
    Good.APPLES: (162, 70, 56),
    Good.BANANAS: (184, 164, 74),
    Good.DATES: (128, 92, 62),
    Good.ORANGES: (196, 120, 56),
    Good.SUGAR: (122, 138, 84),
    Good.HONEY: (200, 148, 62),
    Good.FISH: (92, 122, 146),
    Good.CANS: (186, 112, 62),
    Good.BREAD: (176, 126, 78),
    Good.LOGS: (116, 90, 66),
    Good.PLANKS: (130, 102, 74),
    Good.WOOD_CHIPS: (150, 120, 82),
    Good.COAL: (92, 90, 94),
    Good.IRON: (150, 84, 64),
    Good.COPPER: (172, 108, 72),
    Good.GOLD: (70, 68, 74),
    Good.DIAMONDS: (78, 88, 110),
    Good.SILVER: (86, 90, 100),
    Good.OIL: (76, 74, 84),
    Good.SALT: (158, 166, 178),
    Good.WOOL: (182, 172, 146),
    Good.COTTON: (186, 182, 168),
    Good.GRAPES: (108, 74, 118),
    Good.COFFEE: (112, 78, 56),
    Good.RUBBER: (84, 82, 78),
    Good.WAX: (192, 176, 118),
    Good.FERTILISER: (158, 154, 112),
    Good.INCENSE: (138, 106, 152),
    Good.FURS: (122, 92, 68),
    Good.SILK: (194, 178, 146),
    Good.COCOA: (138, 86, 56),
    Good.STEEL: (112, 124, 142),
    Good.TOOLS: (104, 118, 140),
    Good.FUEL: (186, 158, 62),
    Good.GAS: (98, 140, 180),
    Good.CHEMICALS: (118, 148, 90),
    Good.FURNITURE: (146, 100, 62),
    Good.CLOTHES: (176, 108, 138),
    Good.BARRELS: (156, 114, 72),
    Good.WINE: (124, 52, 68),
    Good.ELECTRONICS: (68, 92, 116),
    Good.GUNS: (106, 114, 72),
    Good.GOODS: (70, 96, 150),
    Good.CLAY: (162, 102, 72),
    Good.LIMESTONE: (168, 164, 148),
    Good.SAND: (184, 166, 114),
    Good.POTATOES: (150, 122, 82),
    Good.RICE: (184, 170, 132),
    Good.SOYBEANS: (158, 154, 96),
    Good.MAIZE: (200, 160, 64),
    Good.SOY_SAUCE: (102, 66, 52),
    Good.TOFU: (182, 188, 184),
    Good.MISO: (160, 120, 78),
    Good.TEA: (98, 126, 80),
    Good.DRIED_FISH: (158, 136, 98),
    Good.CATTLE: (142, 104, 72),
    Good.PIGS: (136, 98, 84),
    Good.CHICKENS: (182, 158, 112),
    Good.EGGS: (188, 168, 128),
    Good.SHEEP: (104, 136, 132),
    Good.FLAX: (112, 122, 162),
    Good.HOPS: (118, 142, 80),
    Good.MACHINERY: (92, 112, 100),
    Good.BRICKS: (156, 80, 62),
    Good.CEMENT: (148, 148, 144),
    Good.GLASS: (112, 154, 168),
    Good.BEER: (196, 134, 56),
    Good.VODKA: (156, 178, 196),
    Good.SAKE: (186, 168, 136),
    Good.LEATHER: (136, 92, 60),
    Good.SHOES: (112, 76, 56),
    Good.PLASTICS: (186, 92, 100),
    Good.APPLIANCES: (182, 188, 194),
    Good.PAPER: (186, 178, 152),
    Good.NEWSPAPERS: (138, 138, 132),
    Good.REFINED_SUGAR: (136, 152, 190),
    Good.PORCELAIN: (112, 138, 190),
    Good.MEAT: (172, 80, 70),
    Good.MILK: (188, 198, 202),
    Good.DAIRY: (208, 178, 98),
    Good.POTS: (166, 102, 74),
    Good.STOVE_TILES: (92, 126, 158),
    Good.CASTINGS: (86, 88, 94),
    Good.SAUSAGES: (154, 76, 60),
    Good.JUICE: (206, 132, 58),
    Good.COLA: (168, 46, 48),
    Good.LUXURIES: (112, 66, 124),
}
BARE: RGB = (134, 112, 88)
# The soot and dust a wagon's paint fades into, and how far it has.
DUST: RGB = (126, 114, 100)
FADED = 0.24


def faded(good: Good, by: float = FADED) -> RGB:
    """A good's wagon's paint after years on the line."""
    return mixed(PAINT.get(good, BARE), DUST, by)


@dataclass(frozen=True)
class Sign:
    """What stands on a wagon's side: the good's name, the colour of its letters, and that of the
    board or band they stand on, if not the wagon's own."""

    name: str
    ink: RGB = CHALK
    board: RGB | None = None


CREAM: RGB = (238, 226, 196)
WHITE: RGB = (240, 240, 234)
BLACK: RGB = (40, 38, 40)

SIGNS: dict[Good, Sign] = {
    Good.WHEAT: Sign("WHEAT"),
    Good.APPLES: Sign("APPLES", CREAM),
    Good.BANANAS: Sign("BANANAS", (66, 84, 34)),
    Good.DATES: Sign("DATES", (236, 206, 140)),
    Good.ORANGES: Sign("ORANGES", CREAM),
    Good.SUGAR: Sign("CANE"),
    Good.HONEY: Sign("HONEY", (84, 50, 24)),
    Good.FISH: Sign("FISH", (40, 86, 130), WHITE),
    Good.CANS: Sign("CANS", (152, 58, 34), (218, 222, 222)),
    Good.BREAD: Sign("BREAD", (124, 68, 34), CREAM),
    Good.LOGS: Sign("LOGS"),
    Good.PLANKS: Sign("PLANKS"),
    Good.WOOD_CHIPS: Sign("CHIPS", (84, 58, 34)),
    Good.COAL: Sign("COAL", WHITE),
    Good.IRON: Sign("IRON", WHITE),
    Good.COPPER: Sign("COPPER", CREAM),
    Good.GOLD: Sign("GOLD", (240, 192, 84)),
    Good.DIAMONDS: Sign("GEMS", (190, 228, 246)),
    Good.SILVER: Sign("SILVER", (222, 226, 234)),
    Good.OIL: Sign("OIL", WHITE),
    Good.SALT: Sign("SALT", (44, 72, 120), WHITE),
    Good.WOOL: Sign("WOOL", (90, 70, 50)),
    Good.COTTON: Sign("COTTON", (70, 70, 84)),
    Good.GRAPES: Sign("GRAPES", (226, 200, 230)),
    Good.COFFEE: Sign("COFFEE", (92, 56, 34), CREAM),
    Good.RUBBER: Sign("RUBBER"),
    Good.WAX: Sign("WAX", (246, 232, 180), (132, 100, 48)),
    Good.FERTILISER: Sign("GUANO", (250, 240, 196)),
    Good.INCENSE: Sign("INCENSE", (86, 48, 106), (226, 190, 112)),
    Good.FURS: Sign("FURS", (232, 208, 172), (78, 54, 40)),
    Good.SILK: Sign("SILK", (250, 238, 214), (158, 58, 70)),
    Good.COCOA: Sign("COCOA", (252, 236, 208), (206, 110, 44)),
    Good.STEEL: Sign("STEEL", WHITE),
    Good.TOOLS: Sign("TOOLS", (236, 190, 84)),
    Good.FUEL: Sign("FUEL", (150, 40, 34)),
    Good.GAS: Sign("GAS", WHITE),
    Good.CHEMICALS: Sign("ACID", (252, 240, 170)),
    Good.FURNITURE: Sign("REMOVALS", (244, 206, 120)),
    Good.CLOTHES: Sign("CLOTHES", (134, 48, 92), (246, 228, 226)),
    Good.BARRELS: Sign("BARRELS"),
    Good.WINE: Sign("WINE", (250, 226, 170)),
    Good.ELECTRONICS: Sign("RADIO", (130, 220, 236)),
    Good.GUNS: Sign("GUNS", (240, 226, 180)),
    Good.GOODS: Sign("GOODS", WHITE, (44, 64, 112)),
    Good.CLAY: Sign("CLAY", CREAM),
    Good.LIMESTONE: Sign("LIME", (62, 60, 56)),
    Good.SAND: Sign("SAND", (98, 74, 34)),
    Good.POTATOES: Sign("SPUDS", CREAM),
    Good.RICE: Sign("RICE", (126, 52, 40)),
    Good.SOYBEANS: Sign("SOYA", (62, 74, 30)),
    Good.MAIZE: Sign("MAIZE", (92, 66, 20)),
    Good.SOY_SAUCE: Sign("SOY", (240, 206, 130)),
    Good.TOFU: Sign("TOFU", (54, 88, 122), WHITE),
    Good.MISO: Sign("MISO", (250, 232, 190)),
    Good.TEA: Sign("TEA", (242, 204, 112), (50, 82, 48)),
    Good.DRIED_FISH: Sign("FISH", (84, 60, 34)),
    Good.CATTLE: Sign("CATTLE"),
    Good.PIGS: Sign("PIGS"),
    Good.CHICKENS: Sign("POULTRY", (92, 62, 30)),
    Good.EGGS: Sign("EGGS", (120, 84, 44)),
    Good.SHEEP: Sign("SHEEP"),
    Good.FLAX: Sign("FLAX", WHITE),
    Good.HOPS: Sign("HOPS", (246, 240, 190)),
    Good.MACHINERY: Sign("ENGINES"),
    Good.BRICKS: Sign("BRICKS", CREAM),
    Good.CEMENT: Sign("CEMENT", (60, 60, 66), WHITE),
    Good.GLASS: Sign("GLASS", WHITE),
    Good.BEER: Sign("BEER", (255, 240, 200)),
    Good.VODKA: Sign("VODKA", (190, 40, 44), WHITE),
    Good.SAKE: Sign("SAKE", (180, 42, 40)),
    Good.LEATHER: Sign("HIDES", CREAM),
    Good.SHOES: Sign("SHOES", (88, 52, 34), (226, 186, 132)),
    Good.PLASTICS: Sign("PLASTIC", WHITE),
    Good.APPLIANCES: Sign("HOME", (60, 90, 140)),
    Good.PAPER: Sign("PAPER", WHITE, (74, 82, 96)),
    Good.NEWSPAPERS: Sign("NEWS", BLACK, WHITE),
    Good.REFINED_SUGAR: Sign("SUGAR", (46, 74, 150), WHITE),
    Good.PORCELAIN: Sign("CHINA", (40, 72, 160), WHITE),
    Good.MEAT: Sign("MEAT", (176, 44, 40), WHITE),
    Good.MILK: Sign("MILK", (50, 92, 152)),
    Good.DAIRY: Sign("CHEESE", (170, 106, 24), CREAM),
    Good.POTS: Sign("POTS", CREAM),
    Good.STOVE_TILES: Sign("TILES", WHITE),
    Good.CASTINGS: Sign("CAST", (222, 222, 226)),
    Good.SAUSAGES: Sign("SALAMI", (146, 56, 40), CREAM),
    Good.JUICE: Sign("JUICE", (255, 244, 214)),
    Good.COLA: Sign("COLA", WHITE, (196, 34, 38)),
    Good.LUXURIES: Sign("LUXURY", (246, 206, 110), (58, 38, 70)),
}


def sign_of(good: Good) -> Sign:
    return SIGNS.get(good, Sign("GOODS"))
