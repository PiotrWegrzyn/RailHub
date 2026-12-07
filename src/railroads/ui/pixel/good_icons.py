"""A small picture of every good and of the needs goods meet, on one sheet of equal squares that
windows show in place of the goods' names. Each is a little model rendered in Blender and shrunk
(tools/good_icons), with the sheet saying where each one lies in good_icons.json."""

from collections.abc import Mapping
from pathlib import Path
from types import MappingProxyType

from railroads.sim.goods import General, Need

ICON_DIR = Path(__file__).parent
ICONS_PNG = ICON_DIR / "good_icons.png"
ICONS_INDEX = ICON_DIR / "good_icons.json"
ICON_PIXELS = 64
COLUMNS = 8
# Kinds of general car drawn with the icon of the need they meet rather than one of their own: the
# food car looks like the food homes want, the common goods car like their common goods.
NEED_ICONS: Mapping[General, Need] = MappingProxyType(
    {General.FOOD: Need.FOOD, General.COMMON: Need.COMMON}
)
