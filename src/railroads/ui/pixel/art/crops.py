"""Every crop drawn standing in its fields (railroads.ui.pixel.art.stands), by the kind of farm that
grows it."""

from railroads.sim.constructions import BuildingKind
from railroads.ui.pixel.art.cotton import COTTON
from railroads.ui.pixel.art.flax import FLAX
from railroads.ui.pixel.art.maize import MAIZE
from railroads.ui.pixel.art.potatoes import POTATOES
from railroads.ui.pixel.art.rice import RICE
from railroads.ui.pixel.art.soybeans import SOYBEANS
from railroads.ui.pixel.art.stands import Crop
from railroads.ui.pixel.art.sugar_cane import SUGAR_CANE
from railroads.ui.pixel.art.wheat import WHEAT

CROPS: dict[BuildingKind, Crop] = {
    BuildingKind.FARM: WHEAT,
    BuildingKind.SUGAR: SUGAR_CANE,
    BuildingKind.COTTON_FIELD: COTTON,
    BuildingKind.POTATO_FARM: POTATOES,
    BuildingKind.RICE_PADDY: RICE,
    BuildingKind.SOY_FIELD: SOYBEANS,
    BuildingKind.MAIZE_FIELD: MAIZE,
    BuildingKind.FLAX_FIELD: FLAX,
}
# Every sprite of the crops, by name.
CROP_SPRITES = {name: draw for crop in CROPS.values() for name, draw in crop.sprites().items()}
