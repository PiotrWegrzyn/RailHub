"""The colours and tuning numbers the pixel ground is drawn with, on the CPU
(railroads.ui.pixel.ground) and on the graphics card (railroads.ui.pixel.ground_glsl): water and
shores, relief, fields, grass, woods, clearings and deposits."""

import math
from dataclasses import dataclass

import numpy as np

from railroads.sim.constructions import BuildingKind
from railroads.sim.goods import MAKES, RECIPES
from railroads.ui.biomes import Biome
from railroads.ui.iso_camera import PIXEL_CELL_WIDTH
from railroads.ui.pixel.art.parts import METRE, SCALE
from railroads.ui.pixel.projection import RGB
from railroads.ui.pixel.relief import (
    SHADOW_TINT,
)

# Ground is worked out this far past a chunk's edges, so shores meet across chunks.
APRON = 2


# Four shades per biome, dark to light; broad patches of noise pick between them.
RAMPS: dict[Biome, list[RGB]] = {
    Biome.SEA: [(26, 56, 110), (34, 72, 136), (44, 90, 160), (110, 150, 200)],
    Biome.LAKE: [(30, 70, 130), (40, 88, 156), (52, 106, 178), (120, 164, 214)],
    Biome.RIVER: [(30, 70, 130), (40, 88, 156), (52, 106, 178), (120, 164, 214)],
    Biome.SNOW: [(174, 186, 188), (202, 212, 210), (223, 232, 226), (243, 250, 239)],
    Biome.TUNDRA: [(124, 128, 99), (143, 147, 115), (160, 165, 130), (180, 185, 149)],
    Biome.TAIGA: [(38, 59, 42), (48, 72, 52), (60, 86, 62), (77, 103, 77)],
    Biome.BADLANDS: [(138, 124, 91), (157, 143, 107), (175, 161, 122), (192, 180, 141)],
    Biome.GRASSLAND: [(69, 105, 48), (86, 125, 57), (103, 142, 66), (129, 164, 83)],
    Biome.FOREST: [(37, 63, 32), (47, 77, 39), (59, 92, 46), (75, 109, 55)],
    Biome.DESERT: [(171, 152, 104), (190, 171, 120), (205, 189, 136), (222, 209, 158)],
    Biome.SAVANNA: [(138, 137, 78), (157, 154, 91), (174, 172, 105), (192, 190, 123)],
    Biome.JUNGLE: [(26, 62, 32), (35, 76, 41), (45, 91, 49), (60, 108, 61)],
    Biome.MOUNTAIN: [(83, 83, 78), (106, 105, 95), (131, 130, 118), (165, 166, 150)],
}


WATER = (Biome.SEA, Biome.LAKE, Biome.RIVER)


SAND: RGB = (200, 184, 128)


# Water is lit like the land: shallow and light by the shore, deeper and darker away from it,
# by how much water lies round it (Ground._surroundings) from DEPTH_FROM to DEPTH_FROM and
# DEPTH_SPAN more; low waves brighten or darken it by WAVE_LIGHT a unit of slope towards LIGHT,
# within WAVE_RANGE, and a SPARKLE_SHARE of the pixels on waves facing it more than
# SPARKLE_FACING glint, SPARKLE_MIX of the way to SPARKLE.
SHALLOW = np.array((64, 128, 146), dtype=np.float32)
OPEN_WATER = np.array((38, 86, 134), dtype=np.float32)
DEEP_WATER = np.array((24, 56, 104), dtype=np.float32)
DEPTH_FROM = 0.45
DEPTH_SPAN = 0.5
WAVE_LIGHT = 0.012
WAVE_RANGE = (0.82, 1.2)
WAVE_STEP = 0.01
SPARKLE = np.array((206, 224, 232), dtype=np.float32)
SPARKLE_FACING = 0.17
SPARKLE_SHARE = 0.15
SPARKLE_MIX = 0.55
# Shores are soft: sand covers the land BEACH[0] fully beside the water and BEACH[1] a pixel
# further, the water is SHORE_MIX of the way to SHORE_WATER beside the land and a pixel
# further, and the bank shades the water below and right of it by BANK_SHADE.
BEACH = (0.8, 0.4)
SHORE_WATER = np.array((110, 160, 168), dtype=np.float32)
SHORE_MIX = (0.6, 0.25)
BANK_SHADE = SHADOW_TINT * 0.85
# The pixels round a pixel that a shore looks at: beside it, a pixel further, and up and left of
# it for the bank's shade, as (down, across) steps back to them.
BESIDE = [(0, 1), (0, -1), (1, 0), (-1, 0)]
FURTHER = [(0, 2), (0, -2), (2, 0), (-2, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)]
WATER_FURTHER = [(0, 2), (0, -2), (2, 0), (-2, 0)]
UP_LEFT = [(1, 1), (2, 1), (2, 2)]


FIELD_STRIPES = 9
# Which ways a field's rows and a grove's trees run on the ground, in radians: along one of the
# two edges of the hex that meet behind the field, in step with the farmstead's wings there.
ROW_TURNS = (math.pi / 6, 5 * math.pi / 6)
# Crops other than wheat and maize grow along each stripe in FIELD_CLUMPS clumps a stripe's length,
# each a round mass of leaves CLUMP_ROUND times as long along the row as it is across it, its rim
# ruffled by noise over CLUMP_RUFFLE cells.
FIELD_CLUMPS = 7.0
CLUMP_ROUND = 3.08
CLUMP_RUFFLE = 1 / 60


# Groves of trees in rows over the ground of the cell: the ground, the trees, the colours of the
# fruit some of them bear, how many rows a cell each way and how big each crown is; a `hedge` is
# clipped into long rows of flat-topped hedges, as tea is, rather than grown into round crowns.
@dataclass(frozen=True)
class Grove:
    ground: RGB
    tree: RGB
    fruit: tuple[RGB, ...]
    rows: int
    crown: float
    hedge: bool = False


GROVES: dict[BuildingKind, Grove] = {
    BuildingKind.ORCHARD: Grove(
        (146, 178, 84), (58, 104, 46), ((204, 60, 46), (226, 150, 52)), 6, 0.32
    ),
    BuildingKind.DATE_PALMS: Grove((214, 192, 134), (78, 122, 56), ((110, 62, 36),), 5, 0.3),
    BuildingKind.BANANAS: Grove((76, 122, 50), (44, 100, 38), ((236, 206, 64),), 7, 0.4),
    BuildingKind.ORANGE_FARM: Grove((150, 176, 84), (50, 104, 44), ((244, 142, 36),), 6, 0.36),
    BuildingKind.VINEYARD: Grove((150, 150, 90), (70, 110, 50), ((104, 50, 124),), 8, 0.3),
    BuildingKind.COFFEE_PLANTATION: Grove((96, 120, 62), (40, 86, 44), ((190, 52, 44),), 7, 0.36),
    BuildingKind.RUBBER_PLANTATION: Grove((70, 104, 56), (36, 72, 40), ((226, 224, 210),), 5, 0.38),
    BuildingKind.HOP_GARDEN: Grove((150, 140, 96), (72, 132, 50), ((170, 214, 110),), 7, 0.34),
    BuildingKind.TEA_PLANTATION: Grove(
        (128, 150, 80), (56, 120, 52), ((150, 196, 96),), 6, 0.3, hedge=True
    ),
    BuildingKind.COCOA_PLANTATION: Grove(
        (104, 100, 58), (38, 80, 40), ((236, 192, 58), (224, 128, 40), (190, 54, 40)), 6, 0.4
    ),
    BuildingKind.SILK_FARM: Grove((146, 162, 88), (72, 128, 46), ((72, 30, 58),), 7, 0.34),
}


# Maize stands far taller than any other crop, in rows so dense they hide the soil. From above
# each row is a band of golden yellow-green tops flecked with pale tassels over its deep green
# side, with a dark crease of shade where the row in front hides the stalks; rows running away
# from the eye show a lit side and a shaded one either side of their tops. MAIZE_PLANTS plants
# stand to a stripe along a row, the odd one with a cob in its pale husk.
MAIZE_TOP: RGB = (200, 192, 74)
MAIZE_TASSEL: RGB = (240, 216, 126)
MAIZE_LEAF: RGB = (72, 120, 38)
MAIZE_SHADE: RGB = (44, 80, 28)
MAIZE_CREASE: RGB = (26, 44, 20)
MAIZE_HUSK: RGB = (214, 208, 132)
MAIZE_PLANTS = 3


# Crops in rows, like a farm's furrows.
CROP_ROWS: dict[BuildingKind, tuple[RGB, RGB]] = {
    BuildingKind.SUGAR: ((156, 200, 100), (70, 112, 52)),
    BuildingKind.COTTON_FIELD: ((70, 112, 58), (140, 118, 84)),
    BuildingKind.POTATO_FARM: ((84, 128, 60), (150, 120, 80)),
    BuildingKind.RICE_PADDY: ((132, 200, 76), (92, 134, 152)),
    BuildingKind.SOY_FIELD: ((100, 152, 60), (134, 108, 72)),
    BuildingKind.MAIZE_FIELD: (MAIZE_TOP, MAIZE_LEAF),
    BuildingKind.FLAX_FIELD: ((132, 160, 228), (104, 138, 78)),
}

# How each crop in rows looks, every one its own plant (railroads.ui.pixel.ground.crop_look): leafy
# haulms on earthed-up ridges flowering white and lilac, round leaflets yellowing here and there,
# tufts of rice standing in the flooded paddy between low bunds, fine stems starred with flowers,
# bushes hung with white bolls, or tall cane with its long leaves crossing. Maize has its own rows
# (MAIZE_TOP and the rest).
CROP_LOOKS = ("haulms", "leaflets", "paddy", "flowers", "bolls", "cane")
CROP_LOOK: dict[BuildingKind, str] = {
    BuildingKind.SUGAR: "cane",
    BuildingKind.COTTON_FIELD: "bolls",
    BuildingKind.POTATO_FARM: "haulms",
    BuildingKind.RICE_PADDY: "paddy",
    BuildingKind.SOY_FIELD: "leaflets",
    BuildingKind.MAIZE_FIELD: "haulms",
    BuildingKind.FLAX_FIELD: "flowers",
}
# Their other colours: the flowers of potatoes, the yellowing of soy, the sky in the paddy's water,
# its bunds and the tips of its blades, the flax's stems, cotton's bolls and the cane's stalks.
POTATO_FLOWERS: tuple[RGB, RGB] = ((236, 232, 240), (196, 166, 222))
SOY_YELLOW: RGB = (188, 178, 82)
PADDY_SKY: RGB = (190, 214, 220)
PADDY_BUND: RGB = (96, 88, 62)
RICE_TIP: RGB = (214, 222, 132)
FLAX_STEM: RGB = (128, 162, 88)
COTTON_BOLL: RGB = (246, 244, 236)
CANE_STALK: RGB = (140, 110, 88)
# Rice stands in tufts RICE_TUFTS to an art pixel each way, flax flowers FLAX_FLOWERS across and
# twice as many up, cotton bolls COTTON_BOLLS across.
RICE_TUFTS = 1.3
FLAX_FLOWERS = 3.7
COTTON_BOLLS = 4.4
# The sky shows in the paddy's water in patches over PADDY_SKY_SCALE cells; flax's stems shade
# from green to grey-green over FLAX_STEM_SCALE cells.
PADDY_SKY_SCALE = 0.05
FLAX_STEM_SCALE = 0.01
# A hedge's clipped top is flushed with young leaves in patches over HEDGE_FLUSH_SCALE cells.
HEDGE_FLUSH_SCALE = 0.02


FIELD_KINDS = (BuildingKind.FARM, *CROP_ROWS, *GROVES)


# The colour of each deposit's ore, in the order of Deposit, shown in the rocks marking it.
DEPOSIT_SPECKS = np.array(
    [
        (0, 0, 0),
        (172, 96, 70),
        (206, 130, 76),
        (255, 214, 60),
        (196, 240, 255),
        (24, 22, 28),
        (240, 240, 244),
        (120, 176, 210),
        (236, 230, 212),
        (116, 58, 136),
        (248, 248, 244),
        (92, 58, 38),
        (58, 62, 54),
        (0, 0, 0),
        (226, 196, 128),
    ],
    dtype=np.float64,
)


BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - 0.5


HILL_LIFT = 0.3


# Slopes are lit from the top left of the screen, from the land's real heights. Heights are
# smoothed over a raster this many steps per cell wide, so slopes run across cell edges.
RELIEF_STEPS_PER_CELL = 4


RELIEF_SMOOTHING_CELLS = 0.75


# Shades of brightening per unit of grade facing the light (0.05 is a 5% grade), and the most
# a slope can brighten or darken.
SLOPE_LIGHT = 16.0


MAX_SLOPE_SHADES = 1.5


# Plains are lit and coloured like the mountains beside them (railroads.ui.pixel.relief): they
# roll in low swells that catch the light from LIGHT, brightening or darkening by up to
# ROLL_RANGE, are greener near water and lie in a cool shade at the mountains' foot. How far
# the water and the mountains reach, in cells, how strongly near they count, and how much
# greener and darker they make the ground at the most.
ROLL_LIGHT = 0.14
# The plains differ from place to place too: their swells are low in some and deeper in others,
# from ROLL_LEAST to ROLL_MOST times ROLL_LIGHT over ROLL_SPAN cells, and their grass is drier or
# greener over PLAINS_SPAN cells, by up to these tints.
ROLL_SPAN = 2.5
ROLL_LEAST, ROLL_MOST = 0.3, 1.7
PLAINS_SPAN = 3.0
DRIER_PLAINS = np.array((1.06, 1.02, 0.88), dtype=np.float32)
GREENER_PLAINS = np.array((0.92, 1.0, 0.94), dtype=np.float32)
PLAINS_TINT = 0.6
ROLL_RANGE = (0.72, 1.24)
ROLL_STEP = 0.04
WET_REACH = 1.5
FOOT_REACH = 2.5
WET_GAIN = 2.5
FOOT_GAIN = 2.2
LUSH = 0.4
LUSH_TINT = np.array((0.72, 1.0, 0.7), dtype=np.float32)
FOOT_SHADE = 0.45
FOOT_TINT = SHADOW_TINT * 0.8
# Biomes and mountains on land meet along a winding line instead of the cells' edges: each pixel
# takes the biome and mountains of the cell under a point near it, pushed by noise up to WARP
# cells, WARP_FINE more on a smaller scale and WARP_BROAD more on a broader one, unless that
# cell is water. Together they push a point less than two rings of cells away.
WARP = 0.32
WARP_FINE = 0.12
WARP_BROAD = 0.3


# Farms grow wheat, which is what they make; other crops grow in rows (CROP_ROWS) over soil.
SOIL = np.array((128, 88, 54), dtype=np.float32)
SOIL_DARK = np.array((100, 68, 42), dtype=np.float32)
WHEAT = np.array((218, 184, 86), dtype=np.float32)
WHEAT_DARK = np.array((200, 166, 72), dtype=np.float32)
WHEAT_LIGHT = np.array((238, 210, 116), dtype=np.float32)
WHEAT_EARS = np.array((170, 134, 54), dtype=np.float32)
# One farm in EASTER_EGG_ODDS (railroads.ui.building_spots) has crop circles flattened into the
# wheat round the open middle of its field: circles and rings, each (how far along a path through
# the middle its own middle lies, its inside radius, its outside radius), joined by paths (from,
# to, half width) along it, in cells, the path turned from straight across the field by up to
# CIRCLES_TURN radians either way from farm to farm. The flattened wheat is paler, its stalks
# swirled round each circle's middle in SWIRL_SPOKES streaks twisting SWIRL_TWIST radians a cell
# out and combed along each path, and the wheat standing round it casts a shadow FLAT_SHADOW
# cells into it on the side towards the light.
CROP_CIRCLES = (
    (0.0, 0.0, 0.11),
    (0.0, 0.15, 0.18),
    (0.29, 0.0, 0.05),
    (0.4, 0.0, 0.03),
    (-0.31, 0.0, 0.016),
    (-0.31, 0.034, 0.054),
)
CROP_PATHS = ((0.1, 0.4, 0.016), (-0.31, -0.1, 0.016))
CIRCLES_TURN = 0.4
FLAT_WHEAT = np.array((248, 234, 178), dtype=np.float32)
SWIRL_SPOKES = 14
SWIRL_TWIST = 120.0
FLAT_SHADOW = 0.016
# In one maize field in EASTER_EGG_ODDS a flying saucer hovers over its open middle and has
# pressed a disc of maize SAUCER_CIRCLE cells in radius flat, swirled like crop circles. The maize
# standing round it is MAIZE_HIGH cells tall as it shows on the ground: its side shows behind the
# disc and its tops hide the front of it.
SAUCER_CIRCLE = 0.18
FLAT_MAIZE = np.array((192, 188, 106), dtype=np.float32)
MAIZE_HIGH = 0.08
# Fields are ploughed into the ground rather than laid on it: their colours are
# FIELD_SATURATION as strong, and they fade into the grass over FIELD_FEATHER art pixels at an
# edge frayed by noise FIELD_FRAY art pixels deep over FIELD_FRAY_SIZE cells. A grove's own
# ground covers the grass GROVE_FLOOR fully, and its trees' shadows GROVE_SHADOW.
FIELD_SATURATION = 0.88
FIELD_FEATHER = 2
FIELD_FRAY = 2.0
FIELD_FRAY_SIZE = 0.08
GROVE_FLOOR = 0.45
GROVE_SHADOW = 0.4


# A tuft of grass in a 6 by 6 block: three blades, in a TUFT_SHARE of the blocks on grassy land.
TUFT = np.zeros((6, 6), dtype=bool)
for _dx, _dy in ((0, 3), (0, 4), (1, 2), (2, 1), (2, 2), (2, 3), (2, 4), (3, 2), (4, 3), (4, 4)):
    TUFT[_dy, _dx] = True
TUFT_SHARE = 0.2
GRASSY = (Biome.GRASSLAND, Biome.SAVANNA, Biome.TUNDRA, Biome.FOREST, Biome.TAIGA, Biome.JUNGLE)

# Grassland is drawn as meadow, and so is the ground under mountains, which shows where they rise
# only a little, and under the temperate woods, which shows in their clearings.
MEADOWS = (Biome.GRASSLAND, Biome.MOUNTAIN, Biome.FOREST)
# Meadows are smooth grass of three kinds side by side, each a ramp of colours from shaded to lit:
# short pasture, darker rough grass whose blades show, and dry yellowing patches.
PASTURE = ((0.0, (62, 95, 42)), (0.5, (92, 132, 62)), (1.0, (134, 166, 88)))
ROUGH = ((0.0, (54, 84, 38)), (0.5, (79, 114, 53)), (1.0, (115, 147, 74)))
DRY = ((0.0, (98, 115, 57)), (0.5, (127, 142, 75)), (1.0, (159, 168, 100)))
# Savanna is drawn the same way in its own three kinds: golden grass, greener grass where it is
# damper, and patches of bare red earth.
GOLDEN = ((0.0, (137, 126, 71)), (0.5, (178, 167, 100)), (1.0, (208, 201, 138)))
DAMP = ((0.0, (121, 118, 64)), (0.5, (155, 152, 87)), (1.0, (188, 186, 119)))
EARTH = ((0.0, (124, 97, 67)), (0.5, (156, 127, 90)), (1.0, (186, 162, 120)))
# Tundra is drawn the same way as moss, brownish heath and pale lichen, and desert as sand,
# rippled sand and reddish gravel, lit along its dunes.
MOSS = ((0.0, (80, 92, 60)), (0.5, (112, 122, 82)), (1.0, (146, 152, 110)))
HEATH = ((0.0, (86, 80, 58)), (0.5, (118, 108, 78)), (1.0, (150, 140, 106)))
LICHEN = ((0.0, (106, 110, 98)), (0.5, (142, 146, 132)), (1.0, (178, 182, 168)))
# Taiga lies on cold moss, brown needle litter and patches of old snow; jungle on dark wet grass,
# ferns and mud.
BOREAL_MOSS = ((0.0, (64, 76, 56)), (0.5, (92, 104, 78)), (1.0, (124, 134, 106)))
NEEDLES = ((0.0, (70, 60, 44)), (0.5, (100, 88, 64)), (1.0, (130, 118, 90)))
OLD_SNOW = ((0.0, (150, 160, 166)), (0.5, (190, 198, 200)), (1.0, (222, 228, 228)))
WET_GRASS = ((0.0, (30, 54, 28)), (0.5, (46, 78, 38)), (1.0, (70, 104, 52)))
FERNS = ((0.0, (26, 56, 32)), (0.5, (40, 84, 44)), (1.0, (62, 114, 60)))
MUD = ((0.0, (52, 42, 30)), (0.5, (76, 62, 44)), (1.0, (102, 86, 62)))
SAND_FLAT = ((0.0, (166, 140, 98)), (0.5, (202, 178, 130)), (1.0, (228, 210, 162)))
SAND_RIPPLED = ((0.0, (150, 122, 84)), (0.5, (186, 158, 112)), (1.0, (216, 192, 146)))
GRAVEL = ((0.0, (128, 98, 74)), (0.5, (160, 126, 96)), (1.0, (190, 158, 124)))
# Each grassland: its short grass, its rough grass and its bare patches.
GRASSES = {
    "meadow": (PASTURE, ROUGH, DRY),
    "savanna": (GOLDEN, DAMP, EARTH),
    "tundra": (MOSS, HEATH, LICHEN),
    "desert": (SAND_FLAT, SAND_RIPPLED, GRAVEL),
    "taiga": (BOREAL_MOSS, NEEDLES, OLD_SNOW),
    "jungle": (WET_GRASS, FERNS, MUD),
}
# Dunes in the desert catch the light this much more for the way they face it.
DUNE_LIGHT = 0.11
DUNE_STEP = 0.02
# Woods are drawn as a canopy seen from above (Ground.canopy), lit the way the mountains are
# (railroads.ui.pixel.relief): crowns about CROWN_GAP art pixels apart, each a dome CROWN_SIZE
# art pixels across at most, conifers in their own darker greens, the roof they make rolling
# gently in broad swells, the whole brightened on slopes facing CROWN_LIGHT and tinted cool in
# its shade. Their edge follows the forest cells but frays, curving round clearings where
# something is built; their lower edge shows the dark side of the trees, and they throw a cool
# shadow on the ground beside them.
WOODS = (Biome.FOREST, Biome.TAIGA, Biome.JUNGLE)
CROWN_GAP = 4.4
CROWN_SIZE = (2.2, 1.8)
CROWN_LIGHT = np.array((-0.75, -0.5, 0.6)) / math.hypot(0.75, 0.5, 0.6)
CANOPY_SWELL = 0.7
CANOPY_SWELL_SIZE = 0.6
CROWN_SLOPES = 0.15
# Woods differ from stand to stand, so no two look alike: old stands of big crowns grown into
# each other and young ones of small crowns with gaps between (by noise over STAND_SPAN art
# pixels, crowns from YOUNG to OLD times their size), thin patches where up to THINNED of the
# crowns are missing (over THIN_SPAN art pixels), stands of conifers among broadleaved trees
# (over CONIFER_STANDS cells), and their greens turning darker or more golden over REGION_SPAN
# cells, by these tints.
STAND_SPAN = 110.0
YOUNG, OLD = 0.7, 1.25
THIN_SPAN = 70.0
THINNED = 0.7
CONIFER_STANDS = 1.3
REGION_SPAN = 2.2
DARK_GREENS = np.array((0.8, 0.9, 0.94), dtype=np.float32)
GOLDEN_GREENS = np.array((1.14, 1.06, 0.84), dtype=np.float32)
# How far round towards their rims crowns curve, how dark the hollows between them are, how
# fine the grain of their leaves, how far in from its edge a crown shows a dark rim and how
# dark, and from where and how much brighter the tops catching the light most are.
CROWN_ROUND = 0.9
CROWN_DEPTH = 0.5
LEAF_GRAIN = 0.04
LUMPS = 0.5
CROWN_RIM = (0.2, 0.7)
CROWN_SHINE = (0.85, 0.3)
# The darkest crowns get, as a share of their colour in full light.
CROWN_DARKEST = 0.32
CROWN_TONES = 0.5
# How many art pixels above and left of a block the woods are worked out, for their shadow.
CANOPY_REACH = 4
CONIFER_CROWNS = np.array([(58, 86, 58), (64, 90, 56)], dtype=np.float32)
LEAFY_CROWNS = np.array([(80, 108, 54), (90, 114, 56)], dtype=np.float32)
# Jungle grows broadleaved crowns in deeper, bluer greens, from the dark of the lower storey to
# the light of the giants standing over it, and palms among them: PALMS[0] of its crowns where
# few stand and PALMS[1] in their stands (the same stands conifers keep to elsewhere), in yellower
# greens. Drawn finer, a palm is a star of PALM_FRONDS fronds, each PALM_FROND of the crown wide
# at its widest, its leaflets PALM_LEAFLETS art pixels apart.
JUNGLE_CROWNS = np.array([(38, 82, 46), (120, 170, 78)], dtype=np.float32)
PALM_CROWNS = np.array([(86, 130, 54), (108, 146, 62)], dtype=np.float32)
PALMS = (0.05, 0.5)
PALM_FRONDS = 6
PALM_FROND = 0.22
PALM_LEAFLETS = 0.45
WOODS_FLOOR = np.array((54, 70, 40), dtype=np.float32)
# The floor between the crowns of the taiga, of needles and moss, and of the jungle, dark and wet;
# and how much deeper the jungle's shade and brighter its lit crowns are, for it stands taller
# and in more storeys than other woods.
TAIGA_FLOOR = np.array((62, 70, 54), dtype=np.float32)
JUNGLE_FLOOR = np.array((24, 38, 24), dtype=np.float32)
JUNGLE_RELIEF = 1.7
WOODS_SIDE = 0.7
EDGE_SHADOW = 0.28
# How far right and down of the crowns their shadow falls, in art pixels.
SHADOW_REACH = (2, 3)
SHADOW_COLOUR = np.array((18, 26, 46), dtype=np.float32)
# Drawn two or more pixels to an art pixel, woods show more: broadleaved crowns heaped from
# clumps of leaves about CLUMP_GAP art pixels apart, CLUMP_SIZE of that wide, each lit on its
# own by CLUMP_LIGHT, their outline scalloped by CLUMP_EDGE, with dark hollows between them where
# the crown is lower than HOLLOWS, showing BRANCHES branches; conifers as stars of CONIFER_POINTS
# drooping points, CONIFER_SLIM as wide as a broadleaved crown, in CONIFER_TIERS tiers. Crowns
# reach up to OVERHANG art pixels past the woods' edge on their own round outline, the trunks of
# the front row show below them, TRUNK_LENGTH art pixels long, and their shadow fades at its
# edge.
CLUMP_GAP = 1.5
CLUMP_SIZE = (0.62, 0.3)
CLUMP_LIGHT = 0.5
CLUMP_EDGE = 0.35
HOLLOWS = 0.4
HOLLOW_DARK = 0.5
BRANCHES = 6
BRANCH_WIDTH = 0.28
BRANCH = np.array((74, 58, 40), dtype=np.float32)
CONIFER_POINTS = 9
CONIFER_SLIM = 1.05
CONIFER_TIERS = 3.0
OVERHANG = 3
TRUNK_LENGTH = (1.0, 1.4)
TRUNK_HALF = 0.5
TRUNK_BELOW = 5
TRUNK_BARK = np.array((88, 66, 46), dtype=np.float32)
SHADOW_SOFT = 3.0
FLOOR_FROM = 0.8
# How mountainous ground may be before woods give way to the mountain's own bare slopes, and how
# far below that a bound on it (Elevation.most) must stay to show none of the woods are bare.
BARE_ABOVE = 0.3
BARE_MARGIN = 1e-4
CLEARING = -4.0
# Logging camps and trappers' camps stand in the woods: their cells keep their trees round a
# clearing felled for the camp, an oval MILL_CLEARING of its yard's reach across and CLEARING_DEPTH
# of that down, deeper than a circle on the ground so the whole camp stands in it, its middle
# CLEARING_DROP art pixels below the camp's foot, so it stands on the clearing's
# floor with room before it, where the crowns of the trees in front would reach over it, and
# behind it, where the front row of the woods shows its trunks; its edge winds in and out by up
# to half CLEARING_WOBBLE of its reach in bays about CLEARING_BAYS art pixels across, and frays by
# up to CLEARING_FRAY of it.
IN_THE_WOODS = (BuildingKind.LOGGING_CAMP, BuildingKind.TRAPPER)
# How far the ground round a building reaches, as a share of its sprite's width, at least
# YARD_LEAST art pixels.
YARD_SHARE = 0.55
YARD_LEAST = 6.0
# Trees stand round a camp in the woods inside its clearing, CAMP_TREES of them spread round it
# between the shares CAMP_TREE_RING of the clearing's reach out from its middle, none within
# CAMP_TREE_GAP radians of straight in front of it, so the camp shows between them.
CAMP_TREES = 9
CAMP_TREE_RING = (0.72, 0.92)
CAMP_TREE_GAP = 0.6
MILL_CLEARING = 1.4
CLEARING_DROP = -3.0
CLEARING_DEPTH = 0.62
CLEARING_WOBBLE = 0.12
CLEARING_BAYS = 4.0
CLEARING_FRAY = 0.1
# Where the woods' share of the ground is worked out around each point: the point itself and six
# around it, in cells.
AROUND = (
    (0.0, 0.0),
    (0.45, 0.0),
    (-0.45, 0.0),
    (0.22, 0.39),
    (-0.22, 0.39),
    (0.22, -0.39),
    (-0.22, -0.39),
)
# The ground laid round a building by the ground itself rather than its sprite: only the dark
# trodden floor of the woods felled round a logging camp, an oval its building's reach across and
# half that down, its edge frayed. Every other building lays its own ground in its sprite
# (railroads.ui.pixel.art.grounds), on the map's own grass.
YARD_COLOURS = {"felled": (86, 100, 54)}
# The floor of a logging camp's clearing, reaching FELLED_REACH times as far as the clearing so
# it runs on under the crowns round it, flocked like the scenery of a model layout: grass
# trampled short and flecked with lighter and darker tufts (FELLED_FLOCK), in patches about
# FELLED_PATCH art pixels across of moss, of rusty needle litter and, fewer, of bare earth, with
# bracken growing up thick towards its edge, where the light comes in, from FELLED_EDGE of the
# way out.
FELLED_FLOCK = np.array(((112, 124, 60), (66, 82, 42)), dtype=np.float32)
FELLED_MOSS = np.array((64, 88, 44), dtype=np.float32)
FELLED_LITTER = np.array((124, 96, 60), dtype=np.float32)
FELLED_EARTH = np.array((112, 92, 64), dtype=np.float32)
FELLED_BRACKEN = np.array((128, 140, 60), dtype=np.float32)
FELLED_REACH = 1.15
FELLED_PATCH = 1.6
FELLED_EDGE = 0.55
# What grows from the land (fields, farms, groves, mines, pits, quarries, wells, logging
# camps, fisheries) keeps its cell's own ground; everything else gets cobbled roads
# (railroads.ui.pixel.town_roads): setts ROAD_HALF cells either side of the road's line, a kerb
# ROAD_KERB of it at its sides, cobbles an art pixel each way laid half a cobble along each row,
# each its own shade, joints ROAD_JOINT of an art pixel wide once cobbles are big enough; its edge
# wavers by ROAD_WAVER cells with noise of ROAD_WAVER_SIZE cells and softens over ROAD_SOFT.
GROWN_FROM_LAND = frozenset(kind for kind in MAKES if kind not in RECIPES)
ROAD_SETTS = np.array((158, 150, 134), dtype=np.float32)
# The setts of streets (railroads.ui.pixel.road_surfaces.STREET): darker granite, which their
# light kerbs and flagged pavements frame.
STREET_SETTS = np.array((118, 116, 112), dtype=np.float32)
ROAD_KERB_COLOUR = np.array((116, 108, 94), dtype=np.float32)
ROAD_HALF = 0.06
ROAD_KERB = 0.012
ROAD_SOFT = 0.008
ROAD_JOINT = 0.16
ROAD_WAVER = 0.02
ROAD_WAVER_SIZE = 0.08
# How far past the line of a road its cobbles, tracks or pavements may reach in the picture, in
# art pixels.
ROAD_REACH = 4.0
# Roads are surfaced by the people round them (railroads.ui.pixel.road_surfaces): setts as above,
# or dirt tracks and asphalt, worked out at every pixel of the screen so their ruts and lines stay
# sharp, measured in metres on the ground (ROAD_METRES to a cell) with textures in the plane.
ROAD_METRES = PIXEL_CELL_WIDTH / (METRE * SCALE)
# A dirt track: trodden earth TRACK_HALF cells either side of its line, frayed into the grass by
# TRACK_FRAY cells of noise, with two ruts RUT_FROM_MIDDLE metres either side of its middle and
# about RUT_WIDE metres wide, grass down its middle up to GRASS_MIDDLE metres out, the odd puddle
# in the ruts and tufts of grass along its edges.
TRACK_HALF = 0.042
TRACK_FRAY = 0.012
TRACK_EARTH = np.array((152, 126, 90), dtype=np.float32)
TRACK_DRY = np.array((176, 154, 116), dtype=np.float32)
TRACK_RUT = np.array((96, 76, 52), dtype=np.float32)
TRACK_PUDDLE = np.array((122, 132, 130), dtype=np.float32)
RUT_FROM_MIDDLE = 1.15
RUT_WIDE = 0.38
GRASS_MIDDLE = (0.35, 0.75)
# Asphalt: a carriageway up to ASPHALT_HALF cells either side of its line, the last KERB_WIDE
# metres of it a stone kerb with a gutter in its shade, then PAVEMENT cells of flagstones FLAG
# metres along and across. White lines LINE_HALF metres either side of their middles run
# EDGE_LINE metres in from each kerb, and a dashed one down the middle, DASH metres of paint to
# every DASH_EVERY, stopping short of where roads meet; a line never gets thinner than
# LINE_LEAST of a pixel, so it reads from afar. The asphalt is patched in places PATCH metres
# along and across.
ASPHALT_HALF = 0.06
PAVEMENT = 0.022
KERB_WIDE = 0.46
ASPHALT = np.array((91, 91, 93), dtype=np.float32)
ROAD_PAINT = np.array((222, 220, 208), dtype=np.float32)
KERB_STONE = np.array((190, 186, 176), dtype=np.float32)
GUTTER = np.array((120, 118, 112), dtype=np.float32)
PAVING = np.array((180, 172, 154), dtype=np.float32)
PAVING_JOINT = np.array((122, 116, 102), dtype=np.float32)
FLAG = (1.2, 1.0)
EDGE_LINE = 0.55
LINE_HALF = 0.22
LINE_LEAST = 0.35
DASH = 3.0
DASH_EVERY = 6.0
PATCH = (2.6, 1.8)
# How dark the grass in a tree's shade gets, and how far the shade reaches from its foot, in art
# pixels across and down.
TREE_SHADE = 0.24
SHADE_REACH = (7.0, 3.5)


# Deposits show in one in DEPOSIT_SIGNS of the 12 by 12 blocks over them: a sheep on wool land,
# elsewhere a rock with a vein of its ore.
DEPOSIT_SIGNS = 0.18
SHEEP = np.array((240, 236, 226), dtype=np.float32)
SHEEP_DARK = np.array((40, 36, 34), dtype=np.float32)
ORE_ROCK = np.array((112, 106, 98), dtype=np.float32)
