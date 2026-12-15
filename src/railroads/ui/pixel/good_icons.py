"""A small picture of every good and of the needs goods meet, on one sheet of equal squares that
windows show in place of the goods' names. Each is a little model rendered in Blender and shrunk
(tools/good_icons), with the sheet saying where each one lies in good_icons.json."""

from pathlib import Path

ICON_DIR = Path(__file__).parent
ICONS_PNG = ICON_DIR / "good_icons.png"
ICONS_INDEX = ICON_DIR / "good_icons.json"
ICON_PIXELS = 64
COLUMNS = 8
# Needs with no picture of their own, and the picture they show instead: work shows tools.
STAND_INS = {"work": "tools"}
