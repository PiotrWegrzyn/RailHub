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


# Which ways a field's rows and a grove's trees run on the ground, in radians: along one of the
# two edges of the hex that meet behind the field, in step with the farmstead's wings there.
ROW_TURNS = (math.pi / 6, 5 * math.pi / 6)


# Orchards and plantations. Their plants are models standing on the ground like the trees of the
# woods (railroads.ui.pixel.groves, drawn by railroads.ui.pixel.art.groves), the sprites whose names
# start with `plant`: each `gap` art pixels from the six round it, out to `reach` art pixels from
# the middle of the cell towards each of its edges, so they fill their fence evenly, and none where
# it would hide the farmstead (FARMSTEAD_WIDE) behind it, `tall` art pixels up the picture. Trees
# stand in staggered rows across the picture, each row in the gaps of the next, so every one shows;
# what grows joined into rows, such as vines, runs along an edge of the hex (ROW_TURNS) on strips of
# `soil`. The `ground` between them is laid thinly over the grass.
@dataclass(frozen=True)
class Grove:
    plant: str
    gap: float
    reach: float
    tall: float
    ground: RGB
    soil: RGB | None = None

    @property
    def turn(self) -> float:
        """Which way its rows run on the ground, in radians."""
        return 0.0 if self.soil is None else ROW_TURNS[0]

    @property
    def pitch(self) -> float:
        """How far apart its rows are, in cells."""
        return self.gap * math.sqrt(3) / 2 / PIXEL_CELL_WIDTH


GROVES: dict[BuildingKind, Grove] = {
    BuildingKind.ORCHARD: Grove("apple_tree", 4.3, 11.7, 1.9, (138, 168, 80)),
    BuildingKind.DATE_PALMS: Grove("date_palm", 5.5, 11.1, 4.6, (150, 156, 82)),
    BuildingKind.BANANAS: Grove("banana_plant", 3.8, 11.8, 1.7, (92, 112, 56)),
    BuildingKind.ORANGE_FARM: Grove("orange_tree", 3.8, 11.8, 1.4, (150, 160, 84)),
    BuildingKind.VINEYARD: Grove("vine_row", 2.6, 11.3, 0.4, (146, 152, 88), (136, 106, 72)),
    BuildingKind.COFFEE_PLANTATION: Grove(
        "coffee_row", 2.6, 11.3, 0.5, (110, 118, 62), (112, 76, 50)
    ),
    BuildingKind.RUBBER_PLANTATION: Grove("rubber_tree", 4.3, 11.7, 2.8, (78, 104, 56)),
    BuildingKind.HOP_GARDEN: Grove("hop_row", 3.7, 11.1, 1.5, (146, 144, 90), (128, 100, 70)),
    BuildingKind.TEA_PLANTATION: Grove("tea_row", 2.6, 11.3, 0.3, (126, 130, 74), (116, 88, 58)),
    BuildingKind.COCOA_PLANTATION: Grove("cocoa_tree", 4.3, 11.7, 1.6, (104, 94, 56)),
    BuildingKind.SILK_FARM: Grove("mulberry", 4.3, 11.7, 1.6, (140, 158, 84)),
}
# How far either side of the middle of its cell a farmstead stands and works in its yard, in cells.
FARMSTEAD_WIDE = 0.25


# What grows in rows on farms, every field of it a model standing on the ground
# (railroads.ui.pixel.crops), and everything that fills its cell with what it grows, crops and the
# plants of groves, its farmstead standing at the back of it.
CROP_KINDS = (
    BuildingKind.FARM,
    BuildingKind.SUGAR,
    BuildingKind.COTTON_FIELD,
    BuildingKind.POTATO_FARM,
    BuildingKind.RICE_PADDY,
    BuildingKind.SOY_FIELD,
    BuildingKind.MAIZE_FIELD,
    BuildingKind.FLAX_FIELD,
)
FIELD_KINDS = (*CROP_KINDS, *GROVES)
# The farms animals are kept on, whose ground is a model too, under them
# (railroads.ui.pixel.farm_lands).
HERD_KINDS = (
    BuildingKind.CATTLE_RANCH,
    BuildingKind.SHEEP_FARM,
    BuildingKind.CHICKEN_FARM,
    BuildingKind.PIG_FARM,
)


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


# A grove's own ground covers the grass GROVE_FLOOR fully out to GROVE_MARGIN cells past its outer
# rows, fading over GROVE_SOFT cells at an edge frayed by up to GROVE_FRAY cells, and the soil its
# rows stand on GROVE_SOIL fully, in strips STRIP of the way from row to row across. At the edges of
# its cell it fades over PLOT_FEATHER art pixels, frayed by noise PLOT_FRAY art pixels deep over
# PLOT_FRAY_SIZE cells.
PLOT_FEATHER = 2
PLOT_FRAY = 2.0
PLOT_FRAY_SIZE = 0.08
GROVE_FLOOR = 0.45
GROVE_MARGIN = 0.034
GROVE_SOFT = 0.02
GROVE_FRAY = 0.03
GROVE_SOIL = 0.8
STRIP = 0.62


# Grassland is drawn as meadow, and so is the ground under mountains, which shows where they rise
# only a little, and under the temperate woods, which shows in their clearings.
MEADOWS = (Biome.GRASSLAND, Biome.MOUNTAIN, Biome.FOREST)
# Cold land is drawn as tundra, and so is the ground at the foot of cold mountains.
TUNDRAS = (Biome.TUNDRA, Biome.SNOW)
# The meadows' grass (railroads.ui.pixel.ground_glsl.MEADOW) is MEADOW_GRASS, MEADOW_LUSH in soft
# lusher patches and MEADOW_DRY in drier ones, lit by low rolling ground: the light warms a colour
# by MEADOW_LIGHT and the shade cools it by MEADOW_SHADE. Where mountains rise it turns to
# MEADOW_ALPINE, and above the trees to bare rock, MEADOW_ROCK, warmer and colder in patches, with
# snow from MEADOW_SNOW's shaded blue over its white to its lit white, the ground just below it
# cooled by MEADOW_SNOW_SHADOW. Up close the long grass ripens to SEED_HEADS, and the flowers in
# drifts over it are MEADOW_FLOWERS: daisies, buttercups, poppies and clover.
MEADOW_GRASS = (122, 152, 74)
MEADOW_LUSH = (104, 141, 66)
MEADOW_DRY = (146, 156, 86)
MEADOW_LIGHT = np.array((1.34, 1.26, 1.12), dtype=np.float32)
MEADOW_SHADE = np.array((0.46, 0.56, 0.6), dtype=np.float32)
MEADOW_ALPINE = (118, 138, 74)
# Hills are lit by how steep they are, HILL_LIGHT of their slope, so they stand out from the plain,
# whose own low rolls fade out on them. Their tops are short turf bleached by the sun, HILL_TURF of
# the way to HILL_TOP from HILL_TOPS of their height up, and the grass in the hollows between is lush,
# HILL_HOLLOW as bright.
HILL_LIGHT = 3.2
# The sun stands low over the hills, climbing HILL_SUN metres for every one along the ground, so each
# throws a shadow over the valley behind it: how far that is looked for, in cells, how many metres
# under the top of the shade it turns from light to dark, and how dark it is.
HILL_SUN = 0.3
HILL_SHADE = (0.08, 0.17, 0.28, 0.42, 0.6)
HILL_SHADE_SOFT = 70.0
HILL_SHADE_DEEP = 0.5
HILL_TOPS = (0.5, 0.68)
HILL_TOP = (172, 172, 98)
HILL_TURF = 0.34
HILL_HOLLOW = np.array((0.84, 0.94, 0.82), dtype=np.float32)
MEADOW_ROCK = ((150, 146, 136), (166, 150, 126), (130, 134, 134))
MEADOW_SNOW = ((116, 140, 182), (196, 212, 232), (253, 252, 248))
MEADOW_SNOW_SHADOW = (0.6, 0.66, 0.78)
SEED_HEADS = (158, 160, 84)
MEADOW_FLOWERS = ((240, 238, 226), (240, 208, 78), (214, 72, 52), (160, 114, 208))
# The desert (railroads.ui.pixel.ground_glsl.MEADOW) is sand of DESERT_SAND in broad patches, with
# DESERT_GRAVEL where its dunes lie low and stones of DESERT_PEBBLES on it; the light warms sand by
# SAND_LIGHT and the lee of its dunes reddens it by SAND_SHADE. The jungle's floor is JUNGLE_GRASS,
# deeper where it is lusher, with patches of red JUNGLE_EARTH, blades of JUNGLE_BLADE, and
# JUNGLE_FERNS: ferns, broad leaves and their lighter tips.
DESERT_SAND = ((216, 184, 132), (226, 200, 152))
DESERT_GRAVEL = (192, 158, 116)
DESERT_PEBBLES = ((186, 152, 114), (164, 144, 124))
SAND_LIGHT = np.array((1.13, 1.14, 1.2), dtype=np.float32)
SAND_SHADE = np.array((0.56, 0.49, 0.48), dtype=np.float32)
JUNGLE_GRASS = ((86, 126, 58), (62, 104, 50))
JUNGLE_EARTH = (128, 92, 60)
JUNGLE_BLADE = (84, 126, 54)
JUNGLE_FERNS = ((78, 122, 50), (70, 116, 54), (104, 136, 58))
# The savanna is golden SAVANNA_GRASS, SAVANNA_DAMP where it is damper and SAVANNA_DRY where it is
# driest, with patches of red SAVANNA_EARTH, tall tussocks with SAVANNA_TIPS and the termites'
# mounds of TERMITE_EARTH. The tundra is TUNDRA_MOSS, reddish TUNDRA_HEATH and pale TUNDRA_LICHEN
# in patches, with stones and the white heads of COTTON_GRASS in the damp moss. The taiga's floor is
# TAIGA_MOSS, TAIGA_NEEDLES where the litter lies thick, dark TAIGA_BERRY bilberry and pale
# TAIGA_LICHEN, reindeer lichen.
SAVANNA_GRASS = (186, 160, 92)
SAVANNA_DAMP = (150, 146, 78)
SAVANNA_DRY = (208, 188, 128)
SAVANNA_EARTH = (162, 102, 64)
SAVANNA_TIPS = (226, 206, 146)
TERMITE_EARTH = (146, 98, 66)
TUNDRA_MOSS = (118, 128, 78)
TUNDRA_HEATH = (120, 98, 72)
TUNDRA_LICHEN = (184, 182, 152)
COTTON_GRASS = (244, 242, 232)
TAIGA_MOSS = (88, 104, 66)
TAIGA_NEEDLES = (120, 98, 66)
TAIGA_BERRY = (64, 86, 54)
TAIGA_LICHEN = (168, 176, 150)
# The badlands are a dry steppe: gravelly BADLANDS_EARTH, paler in patches, under BADLANDS_GRASS in
# tussocks with BADLANDS_TIPS, with low grey BADLANDS_SAGE and here and there a small pan of pale
# BADLANDS_CLAY that dried and cracked.
BADLANDS_EARTH = ((174, 154, 116), (194, 176, 138))
BADLANDS_GRASS = (176, 160, 108)
BADLANDS_TIPS = (218, 202, 152)
BADLANDS_SAGE = (148, 150, 122)
BADLANDS_CLAY = (206, 190, 156)
# Where woods are, model trees stand (railroads.ui.pixel.woods) on a floor of their own
# (Ground.woods_floor): leaf litter and undergrowth, needles and moss in the taiga and dark and wet
# in the jungle, blotched lighter and darker by LITTER over about LITTER_SIZE cells. Its edge
# follows the forest cells but frays, curving round clearings where something is built: from where
# the woods cover FLOOR_FROM of the ground round a point, give or take FLOOR_FRAY over about
# FLOOR_FRAY_SIZE cells, it covers the ground by FLOOR_GAIN of what is past that, FLOOR_COVER at
# most.
WOODS = (Biome.FOREST, Biome.TAIGA, Biome.JUNGLE)
WOODS_FLOOR = np.array((80, 92, 50), dtype=np.float32)
TAIGA_FLOOR = np.array((62, 66, 50), dtype=np.float32)
JUNGLE_FLOOR = np.array((44, 66, 36), dtype=np.float32)
LITTER = 0.7
LITTER_SIZE = 0.09
FLOOR_FROM = 0.36
FLOOR_FRAY = 0.55
FLOOR_FRAY_SIZE = 0.05
FLOOR_GAIN = 7.0
FLOOR_COVER = 0.74
# Up the mountains the floor thins out and gives way to bare slopes and rock, which the last trees
# stand right on: from the first to the second of these heights in metres above the valley.
FLOOR_CLIMBS = (150.0, 280.0)
# The edge of the woods wanders off the sides of the hexes: woods cover a point where the share of
# them round it (AROUND) is over half, give or take EDGE_WANDERS by noise over each of these sizes
# in cells, so it runs out into the open in tongues and back in bays.
EDGE_WANDERS = ((1.15, 0.85, 60), (0.45, 0.5, 61), (0.15, 0.22, 62))
# Woods climb the slopes of mountains up to the treeline: where the ground rises TREELINE_AT metres
# above its valley, give or take TREELINE_WANDERS metres by noise over each of these sizes in
# cells, so they run up the valleys in tongues and leave the ridges bare. A mountain's cell (SLOPES)
# has as much woods as the cells round it.
TREELINE_AT = 300.0
TREELINE_WANDERS = ((1.3, 660.0, 76), (0.4, 260.0, 77), (0.1, 140.0, 78))
SLOPES = (Biome.MOUNTAIN, Biome.SNOW)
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
# CAMP_TREE_GAP radians of straight in front of it, so the camp shows between them, and none in
# water or before what is built next door (railroads.ui.pixel.scenery).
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
# (railroads.ui.pixel.town_roads): setts ROAD_HALF cells either side of the road's line, between
# kerbs of rough stones; its edge wavers by ROAD_WAVER cells with noise of ROAD_WAVER_SIZE cells.
# A track's edge softens over ROAD_SOFT.
GROWN_FROM_LAND = frozenset(kind for kind in MAKES if kind not in RECIPES)
ROAD_SETTS = np.array((182, 173, 154), dtype=np.float32)
# The setts of streets (railroads.ui.pixel.road_surfaces.STREET): darker granite, which their
# light kerbs and flagged pavements frame.
STREET_SETTS = np.array((140, 137, 132), dtype=np.float32)
ROAD_KERB_COLOUR = np.array((138, 129, 112), dtype=np.float32)
ROAD_HALF = 0.06
ROAD_SOFT = 0.008
# Setts are laid in courses across the road, stones SETT metres along and across it, as big as
# those of the squares (railroads.ui.pixel.art.fillers.STREET_SETT), each half a stone on from the
# course before, its own shade by up to SETT_TONES and a touch warmer or cooler, domed so the
# edges facing the light from the upper left catch it, in joints SETT_JOINT metres wide
# SETT_GAP as bright. Where a metre takes fewer than SETT_SHOWS[0] pixels the road is one plain
# colour as bright as they are together, SETT_MEAN, the stones showing in full from SETT_SHOWS[1].
SETT = (1.4, 1.0)
SETT_TONES = (0.84, 0.26)
SETT_JOINT = 0.2
SETT_GAP = 0.52
SETT_MEAN = 0.82
SETT_SHOWS = (2.6, 5.0)
# Where the light comes from over the ground, as a way across the plane.
SETT_LIGHT = (-0.6, -0.8)
# How long the stones of a cobbled road's kerb are, in metres; they are KERB_WIDE wide.
KERB_LONG = 1.5
# A paved road crosses a minor river on a bridge, between parapets PARAPET_WIDE metres wide of
# blocks PARAPET_BLOCK metres long, its shadow BRIDGE_SHADE deep fading over BRIDGE_SHADOW metres
# of the water on the side away from the light.
PARAPET = np.array((186, 178, 160), dtype=np.float32)
PARAPET_WIDE = 1.0
PARAPET_BLOCK = 1.8
BRIDGE_SHADE = 0.45
BRIDGE_SHADOW = 2.6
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


# Deposits show in one in DEPOSIT_SIGNS of the 12 by 12 blocks over them: a sheep on wool land,
# elsewhere a rock with a vein of its ore.
DEPOSIT_SIGNS = 0.18
SHEEP = np.array((240, 236, 226), dtype=np.float32)
SHEEP_DARK = np.array((40, 36, 34), dtype=np.float32)
ORE_ROCK = np.array((112, 106, 98), dtype=np.float32)
