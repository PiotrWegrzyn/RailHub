"""The windows' palette, as docs/principles.md names it (Windows), and the shades of it the
style kit draws with (railroads.ui.kit); the dark style's colours turn to these on a window's
cream page (railroads.ui.theme.page_colour)."""

type Rgba = tuple[float, float, float, float]


def from_hex(code: str, alpha: float = 1.0) -> Rgba:
    """A colour written as #RRGGBB, as the principles name it."""
    value = int(code.lstrip("#"), 16)
    return ((value >> 16) / 255, (value >> 8 & 0xFF) / 255, (value & 0xFF) / 255, alpha)


# The palette (docs/principles.md, Windows).
WALNUT = from_hex("#4E3324")
BRONZE = from_hex("#A98057")
BRONZE_LIGHT = from_hex("#D6B083")
BRONZE_DARK = from_hex("#765639")
GUNMETAL = from_hex("#2D2F32")
GUNMETAL_LIGHT = from_hex("#45484D")
CREAM = from_hex("#EFE6DA")
MARBLE = from_hex("#ECE7E0")
BEIGE = from_hex("#E2D4C1")
INK = from_hex("#26231F")
MUTED = from_hex("#8A7562")
BONE = from_hex("#F4EADC")
CHERRY = from_hex("#A63D2C")
OLIVE = from_hex("#5F7F45")
# Shades of the palette the pieces draw with: a button's face and its face under the mouse, a
# bar's track, a hairline between rows, the wood's flutes and the bone of a window's second line.
FACE = from_hex("#F8F3EC")
FACE_HOVER = from_hex("#FDFAF5")
TRACK = from_hex("#E4D8C7")
HAIRLINE = from_hex("#E0D3C0")
FLUTE_LIGHT = (1.0, 0.886, 0.745, 0.07)
FLUTE_DARK = (0.0, 0.0, 0.0, 0.2)
BONE_DIM = from_hex("#DCCAB2")
# A cherry button's face under the mouse and its rim.
CHERRY_HOVER = from_hex("#B8493A")
CHERRY_DARK = from_hex("#74291E")
# What the bars of a station's stockpile, supply and demand are filled with: gunmetal for what
# it holds, blue as the ring it gathers from for what is made, bronze for what was taken.
HELD_FILL = GUNMETAL_LIGHT
MADE_FILL = from_hex("#4A6FA5")
MET_FILL = BRONZE
# How the map marks where a station's supply comes from and, see-through, where its demand is.
SUPPLY_MARK = (0.56, 0.74, 1.0, 0.95)
DEMAND_MARK = (0.98, 0.78, 0.36, 0.6)
# What a satisfaction bar is filled with past 100%, where bonus goods lift it.
BONUS_FILL = from_hex("#D4A62A")
