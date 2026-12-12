"""Everything standing on the pixel map's ground, back to front: trees, rocks, and every building,
station and farmstead, each with its sprite, lifted with the ground under it where hills and
mountains rise (railroads.ui.pixel.relief)."""

import math
import weakref
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, fields, replace
from typing import Self

import numpy as np
from PIL import Image, ImageDraw

from railroads.kept import KeptFor
from railroads.sim.constructions import (
    BUILDING_RULES,
    CELL_SPACE,
    GREW_FROM,
    PORT_KINDS,
    Annex,
    Building,
    BuildingKind,
    Construction,
    Constructions,
    Facility,
    Track,
    TrackWidth,
)
from railroads.sim.grids import (
    HEX_RADIUS,
    BoolGrid,
    Cell,
    FloatArray,
    Grid,
    HexGrid,
    IntArray,
)
from railroads.sim.ownership import Owners
from railroads.sim.rarity import RARITY
from railroads.sim.sheds import lead_end
from railroads.sim.steps import Steps, finish
from railroads.sim.tilemap import Relief, Temperature, Terrain, TileMap
from railroads.sim.track_rules import Bridge, TrackBed
from railroads.ui.biomes import Biome, biome_grid
from railroads.ui.building_spots import (
    BuildingSpots,
    cell_spots,
    easter_egg,
    field_middle,
    first_edge,
    laid_out,
    plots_of,
)
from railroads.ui.iso_camera import PIXEL_CELL_WIDTH, TILT
from railroads.ui.pixel.art.facilities import SHED_HEADINGS, shed_sprite
from railroads.ui.pixel.art.fences import (
    FENCE_ANCHORS,
    FENCE_INSET,
    FOOT_REACH,
    edge_ends,
    fence_name,
)
from railroads.ui.pixel.art.fillers import FILLER_ANCHORS, filler_kerbs
from railroads.ui.pixel.art.layouts import LAYOUT_TURNS
from railroads.ui.pixel.art.lit_scene import CELL_METRES
from railroads.ui.pixel.art.parked_cars import CAR_COLOURS, LENGTH, car_heading, car_name
from railroads.ui.pixel.art.ports import (
    CORNER_ANCHORS,
    PORT_GROUNDS,
    PORT_HEADINGS,
    QUAY_ANCHORS,
    port_quayside,
    port_sprite,
    port_yard,
    quay_corner,
    quay_end,
    quay_sprite,
)
from railroads.ui.pixel.art.stations import (
    LOOKS,
    REACHES,
    STATION_GROUNDS,
    Look,
    station_ground,
    station_over,
    station_shade,
    station_sprite,
)
from railroads.ui.pixel.art.street_life import (
    CAB_HORSES,
    CAB_REACH,
    CAB_SIDES,
    WALKER_LOOKS,
    WALKERS,
    cab_name,
    walker_name,
)
from railroads.ui.pixel.farmsteads import STAYS, Foot, Grown, is_mild, moved
from railroads.ui.pixel.ground_palette import (
    ASPHALT_HALF,
    CAMP_TREE_GAP,
    CAMP_TREE_RING,
    CAMP_TREES,
    CLEARING_DEPTH,
    CLEARING_DROP,
    CROP_KINDS,
    FIELD_KINDS,
    GROWN_FROM_LAND,
    IN_THE_WOODS,
    KERB_WIDE,
    MILL_CLEARING,
    PAVEMENT,
    ROAD_METRES,
    YARD_LEAST,
    YARD_SHARE,
)
from railroads.ui.pixel.noise import table_hash
from railroads.ui.pixel.projection import PixelProjection, Point, hash01
from railroads.ui.pixel.relief import MOST_LIFT, Elevation
from railroads.ui.pixel.road_surfaces import ASPHALT as PAVED
from railroads.ui.pixel.road_surfaces import STREET
from railroads.ui.pixel.sheet import SpriteSheet
from railroads.ui.pixel.town_fillers import cell_sixths
from railroads.ui.pixel.town_roads import cell_at_point, corner_key
from railroads.ui.pixel.track_art import (
    BANK,
    BANK_SLOPE,
    BRIDGE_WIDTH,
    GUIDEWAY_LIFT,
    PLATFORM_WIDTH,
    TRACK_SIZE,
    TRUSS_MIDDLE,
    Rise,
    TrackArt,
    bend_spread,
    centre_line,
    station_back,
    station_line,
    station_spot,
    station_width,
    strip_along,
    track_spread,
)
from railroads.ui.pixel.woods import Trees

# What grows on each biome as single trees: how many per cell (a fraction is a chance of one)
# and which kinds, by sprite name prefix. The trees of the woods are worked out a chunk at a time
# instead (railroads.ui.pixel.woods).
TREES: dict[Biome, tuple[float, tuple[str, ...]]] = {
    Biome.GRASSLAND: (0.06, ("leafy",)),
    Biome.SAVANNA: (0.04, ("acacia",)),
    Biome.TUNDRA: (0.03, ("pine",)),
}
# The trees that stand alone or round a camp, by sprite name prefix.
LONE_TREES = ("leafy", "pine", "acacia")


ROCKS_ON = (Biome.MOUNTAIN, Biome.SNOW)


ROCK_CHANCE = 0.4


TREE_SPREAD = 0.4


# How far out from a cell's middle the point just past one of its edges lies, in cells.
BEYOND = 0.62
# How far along the way from where a building stands to its cell's middle it is moved in turn
# until its foot fits inside its railing (railroads.ui.pixel.art.fences.FOOT_REACH).
FIT_STEPS = np.linspace(0.0, 1.0, 6)
# How opaque a sprite's pixel must be to count as part of what it shows.
FOOT_ALPHA = 0.1
# How far above its anchor, in pixels, a sprite's column of pixels may end and still stand on the
# ground.
GROUND_REACH = 3


# Buildings near track stand where they hide as little of it as they can, so it shows: each art
# pixel of track a building would cover where it stands counts HIDE_COST against standing there,
# each pixel its foot reaches out past its foot line (railroads.ui.pixel.art.fences.FOOT_REACH)
# OUT_COST, each pixel of another building in its cell it covers or is covered by CROWD_COST and
# each pixel it is moved from where it would stand MOVE_COST. It moves only to a spot where its
# foot reaches no further out than OUT_MOST of the way to each edge of its cell, to the kerb of the
# road along it, or than where it would stand, and where the others cover or are covered by no
# more than CROWD_MOST of it, and it stands no further than SHORE_SHARE of the way from the cell's
# middle to an edge water lies beyond. Track counts TRACK_MARGIN pixels wider either side than its
# bank, and a sprite's pixel covers what is under it from HIDING_ALPHA.
HIDE_COST = 10.0
OUT_COST = 4.0
OUT_MOST = 1 - 2 * ASPHALT_HALF
CROWD_COST = 0.5
CROWD_MOST = 0.5
MOVE_COST = 0.3
SHORE_SHARE = 0.6
TRACK_MARGIN = 1
HIDING_ALPHA = 0.5


# Buildings drawn in one of several looks, picked by sprite name prefix; others by one name.
VARIED_SPRITES = {
    BuildingKind.HOUSE: "house",
    BuildingKind.TENEMENT: "tenement",
    BuildingKind.FLATS: "flats",
    BuildingKind.SKYSCRAPER: "skyscraper",
    BuildingKind.FISHERY: "fishery",
}


BUILDING_SPRITES = {
    BuildingKind.FARM: "farm",
    BuildingKind.MINE: "mine",
    BuildingKind.FACTORY: "factory",
    BuildingKind.BIG_FACTORY: "big_factory",
    BuildingKind.MEGA_FACTORY: "mega_factory",
    BuildingKind.ORCHARD: "orchard",
    BuildingKind.IRON_MINE: "iron_mine",
    BuildingKind.COPPER_MINE: "copper_mine",
    BuildingKind.GOLD_MINE: "gold_mine",
    BuildingKind.SILVER_MINE: "silver_mine",
    BuildingKind.DIAMOND_MINE: "diamond_mine",
    BuildingKind.OIL_WELL: "oil_well",
    BuildingKind.SALT_WORKS: "salt_works",
    BuildingKind.SHEEP_FARM: "sheep_farm",
    BuildingKind.COTTON_FIELD: "cotton_field",
    BuildingKind.VINEYARD: "vineyard",
    BuildingKind.COFFEE_PLANTATION: "coffee_plantation",
    BuildingKind.RUBBER_PLANTATION: "rubber_plantation",
    BuildingKind.TEXTILE_MILL: "textile_mill",
    BuildingKind.FURNITURE_MAKER: "furniture_maker",
    BuildingKind.TOOL_WORKS: "tool_works",
    BuildingKind.WINERY: "winery",
    BuildingKind.REFINERY: "refinery",
    BuildingKind.CHEMICAL_WORKS: "chemical_works",
    BuildingKind.NITROGEN_WORKS: "nitrogen_works",
    BuildingKind.ELECTRONICS_PLANT: "electronics_plant",
    BuildingKind.CAR_FACTORY: "car_factory",
    BuildingKind.CAR_DEALER: "car_dealer",
    BuildingKind.JEWELLER: "jeweller",
    BuildingKind.MINT: "mint",
    BuildingKind.SCULPTOR: "sculptor",
    BuildingKind.CRYSTAL_GLASSWORKS: "crystal_glassworks",
    BuildingKind.PIANO_FACTORY: "piano_factory",
    BuildingKind.FASHION_HOUSE: "fashion_house",
    BuildingKind.TRAPPER: "trapper",
    BuildingKind.MINK_FARM: "mink_farm",
    BuildingKind.SILK_FARM: "silk_farm",
    BuildingKind.COCOA_PLANTATION: "cocoa_plantation",
    BuildingKind.PERFUMERY: "perfumery",
    BuildingKind.CHOCOLATE_FACTORY: "chocolate_factory",
    BuildingKind.ORANGE_FARM: "orange_farm",
    BuildingKind.OUTPOST: "outpost",
    BuildingKind.BASE: "base",
    BuildingKind.HEADQUARTERS: "headquarters",
    BuildingKind.GUN_FACTORY: "gun_factory",
    BuildingKind.TANK_FACTORY: "tank_factory",
    BuildingKind.PLANE_FACTORY: "plane_factory",
    BuildingKind.AIRPORT: "airport",
    BuildingKind.BARREL_MAKER: "barrel_maker",
    BuildingKind.BEEKEEPER: "beekeeper",
    BuildingKind.INCENSE_GROVE: "incense_grove",
    BuildingKind.CHURCH: "church",
    BuildingKind.BASILICA: "basilica",
    BuildingKind.CATHEDRAL: "cathedral",
    BuildingKind.ST_PETERS: "st_peters",
    BuildingKind.DATE_PALMS: "date_palms",
    BuildingKind.BANANAS: "bananas",
    BuildingKind.SUGAR: "sugar",
    BuildingKind.FOOD_PLANT: "food_plant",
    BuildingKind.BAKERY: "bakery",
    BuildingKind.GASWORKS: "gasworks",
    BuildingKind.POTTER: "potter",
    BuildingKind.TILE_WORKS: "tile_works",
    BuildingKind.FOUNDRY: "foundry",
    BuildingKind.DAIRY: "dairy",
    BuildingKind.SAUSAGE_MAKER: "sausage_maker",
    BuildingKind.CARPET_WEAVER: "carpet_weaver",
    BuildingKind.CLOCK_MAKER: "clock_maker",
    BuildingKind.MIRROR_MAKER: "mirror_maker",
    BuildingKind.SADDLER: "saddler",
    BuildingKind.MANOR: "manor",
    BuildingKind.THEATRE: "theatre",
    BuildingKind.HOSPITAL: "hospital",
    BuildingKind.RAILWAY_WORKS: "railway_works",
    BuildingKind.STEEL_MILL: "steel_mill",
    BuildingKind.SHIPYARD: "shipyard",
    BuildingKind.LOGGING_CAMP: "logging_camp",
    BuildingKind.SAWMILL: "sawmill",
    BuildingKind.PORT: "port",
    BuildingKind.BIG_PORT: "big_port",
    BuildingKind.MEGA_PORT: "mega_port",
    BuildingKind.CLAY_PIT: "clay_pit",
    BuildingKind.LIMESTONE_QUARRY: "limestone_quarry",
    BuildingKind.SAND_PIT: "sand_pit",
    BuildingKind.POTATO_FARM: "potato_farm",
    BuildingKind.RICE_PADDY: "rice_paddy",
    BuildingKind.SOY_FIELD: "soy_field",
    BuildingKind.MAIZE_FIELD: "maize_field",
    BuildingKind.TEA_PLANTATION: "tea_plantation",
    BuildingKind.SOY_SAUCE_BREWERY: "soy_sauce_brewery",
    BuildingKind.TOFU_MAKER: "tofu_maker",
    BuildingKind.MISO_MAKER: "miso_maker",
    BuildingKind.FISH_DRYER: "fish_dryer",
    BuildingKind.CATTLE_RANCH: "cattle_ranch",
    BuildingKind.PIG_FARM: "pig_farm",
    BuildingKind.CHICKEN_FARM: "chicken_farm",
    BuildingKind.FLAX_FIELD: "flax_field",
    BuildingKind.HOP_GARDEN: "hop_garden",
    BuildingKind.MACHINE_WORKS: "machine_works",
    BuildingKind.BRICKWORKS: "brickworks",
    BuildingKind.CEMENT_WORKS: "cement_works",
    BuildingKind.GLASSWORKS: "glassworks",
    BuildingKind.BREWERY: "brewery",
    BuildingKind.DISTILLERY: "distillery",
    BuildingKind.SAKE_BREWERY: "sake_brewery",
    BuildingKind.TANNERY: "tannery",
    BuildingKind.SHOE_FACTORY: "shoe_factory",
    BuildingKind.PLASTICS_WORKS: "plastics_works",
    BuildingKind.APPLIANCE_FACTORY: "appliance_factory",
    BuildingKind.PAPER_MILL: "paper_mill",
    BuildingKind.PRINTING_WORKS: "printing_works",
    BuildingKind.SUGAR_REFINERY: "sugar_refinery",
    BuildingKind.PORCELAIN_WORKS: "porcelain_works",
    BuildingKind.MEAT_FACTORY: "meat_factory",
    BuildingKind.POWER_PLANT: "power_plant",
    BuildingKind.DIESEL_POWER_PLANT: "diesel_power_plant",
    BuildingKind.GAS_POWER_PLANT: "gas_power_plant",
    BuildingKind.SPACE_CENTER: "space_center",
    BuildingKind.PEAR_HQ: "pear_hq",
    BuildingKind.GIGAFACTORY: "gigafactory",
    BuildingKind.ROYAL_PALACE: "royal_palace",
    BuildingKind.SALT_CATHEDRAL: "salt_cathedral",
    BuildingKind.SPA_RESORT: "spa_resort",
    BuildingKind.WORLDS_FAIR: "worlds_fair",
    BuildingKind.FILM_STUDIO: "film_studio",
    BuildingKind.AMUSEMENT_PARK: "amusement_park",
    BuildingKind.OLYMPIC_STADIUM: "olympic_stadium",
    BuildingKind.TAVERN: "tavern",
    BuildingKind.CLUB: "tavern",
    BuildingKind.SUSHI_HUT: "sushi_hut",
    BuildingKind.HOTEL: "hotel",
    BuildingKind.JUICE_WORKS: "winery",
    BuildingKind.COLA_BOTTLER: "cola_bottler",
}
# The farmsteads built another way where it is not hot and their fields grow something else
# (railroads.ui.pixel.art.crops.MILD_CROPS).
MILD_SPRITES = {BuildingKind.SUGAR: "sugar_beet"}

# Big and mega works have sprites of their own (railroads.ui.pixel.art.registry.GROWN_WIDTH).
for _grown, _kind in GREW_FROM.items():
    BUILDING_SPRITES[_grown] = f"{_grown.name.split('_')[0].lower()}_{BUILDING_SPRITES[_kind]}"


def facility_spot(constructions: Constructions, annex: Annex) -> tuple[float, float, str]:
    """Where an engine shed stands on the map and its sprite, of its level: in the middle of its
    cell, turned so its lead track runs out by the end of its track that track joins, else the one
    nearer its station (railroads.sim.sheds.lead_end)."""
    grid = constructions.tile_map.grid
    x, y = grid.center(*annex.cell)
    lx, ly = grid.track_points()[lead_end(constructions, annex.cell)]
    angle = math.degrees(math.atan2(float(ly), float(lx)))
    step = SHED_HEADINGS[1] - SHED_HEADINGS[0]
    return x, y, shed_sprite(round(angle / step) * step % 360, annex.level, annex.sand_tower)


@dataclass(frozen=True)
class Waterfront:
    """Where a port stands: its cell, the headings of the cell's edges that water lies beyond
    (PORT_HEADINGS), the one of them the port faces, with its ships before it, and whether a
    bridge crosses that water nearer the viewer than the port."""

    cell: Cell
    water: tuple[int, ...]
    heading: int
    behind_bridge: bool


def _waterfronts(constructions: Constructions, spots: BuildingSpots) -> dict[int, Waterfront]:
    """Every port among the spots, by its place among them. A port faces water no track crosses
    before water a bridge does, then the cell with the most water on either side of it, where its
    ships have the most room, and of those as good the one nearest the viewer. Ports with no water
    beside them are left out."""
    tile_map = constructions.tile_map
    grid = tile_map.grid
    fronts: dict[int, Waterfront] = {}
    step = PORT_HEADINGS[1] - PORT_HEADINGS[0]
    for at, kind in enumerate(spots.kinds):
        if kind not in PORT_KINDS:
            continue
        rows, cols = grid.cell_at(spots.x[at], spots.y[at])
        cell = (int(rows), int(cols))
        cx, cy = grid.center(*cell)
        beside: dict[int, Cell] = {}
        for near in grid.neighbours(*cell):
            if tile_map.terrain[near] != Terrain.LAND:
                nx, ny = grid.center(*near)
                angle = math.degrees(math.atan2(float(ny - cy), float(nx - cx)))
                beside[round(angle / step) * step % 360] = near
        if not beside:
            continue

        def room(heading: int, beside: dict[int, Cell] = beside) -> tuple[bool, int, float, int]:
            either = sum((heading + way) % 360 in beside for way in (-step, step))
            nearer = round(math.sin(math.radians(heading)), 6)
            return not constructions.track_at(beside[heading]), either, nearer, -heading

        water = tuple(sorted(beside))
        heading = max(water, key=room)
        bridged = bool(constructions.track_at(beside[heading]))
        nearer = math.sin(math.radians(heading)) > -0.5
        fronts[at] = Waterfront(cell, water, heading, bridged and nearer)
    return fronts


def station_look(cell: Cell, level: int) -> Look:
    """The look of a station raised to a level standing in a cell: one of its level's, always the
    same one there."""
    looks = LOOKS[min(max(level, 1), len(LOOKS)) - 1]
    row, col = (np.array([each]) for each in cell)
    return looks[int(hash01(row, col, LOOK_PICK)[0] * len(looks)) % len(looks)]


# Picks each station's look (station_look).
LOOK_PICK = 41


# How many cells by track _off_track places the buildings of in a step.
PLACED_STEP = 60


@dataclass(frozen=True)
class Scenery:
    """Everything standing on the ground, sorted back to front: cell by cell, by how far the
    middle of the cell each stands in lies from the viewer, and within a cell by where it stands,
    so what stands in a cell nearer the viewer, such as a station house wider than its cell, is
    drawn over what stands in the cells behind. For each: where it stands in art pixels, which are
    whole but for stations, which stand exactly by their track at every zoom (_stations), and the
    plants of orchards and plantations (railroads.ui.pixel.groves), which sprite it is, how many
    art pixels the ground under it is lifted, whether it is drawn under the track, as everything
    lying flat on the ground, a building that cannot stand clear of the track and the fences and
    gardens running out to it are, so the track shows over it, whether it lies flat on the ground
    (lies_flat) rather than stands on it, and whether it stands behind peaks (_peaks_before), so
    it shows through raised ground in front of it as through mist where that ground would hide
    track: what lies flat where the ground showing lies further down the map than it does, and
    what stands where it lies further down than its foot; what is `wild`, a tree or rocks, is
    hidden there. The trees of the woods and of orchards and plantations and the crops of farms
    stand only in the scenery of a chunk (`among`), and only there is it known whether each
    stands before the maglev guideways it shows over (`before`), which are drawn over everything
    else."""

    x: IntArray | FloatArray
    y: IntArray | FloatArray
    sprite: IntArray
    lift: IntArray
    depth: FloatArray
    under_track: BoolGrid
    flat: BoolGrid
    behind_peaks: BoolGrid
    wild: BoolGrid
    before_guideways: BoolGrid

    @classmethod
    def of(
        cls,
        tile_map: TileMap,
        constructions: Constructions,
        projection: PixelProjection,
        sheet: SpriteSheet,
        station_levels: Mapping[Cell, int] | None = None,
        elevation: Elevation | None = None,
        roads: FloatArray | None = None,
    ) -> Self:
        return finish(
            cls.of_steps(
                tile_map, constructions, projection, sheet, station_levels, elevation, roads
            )
        )

    @classmethod
    def of_steps(
        cls,
        tile_map: TileMap,
        constructions: Constructions,
        projection: PixelProjection,
        sheet: SpriteSheet,
        station_levels: Mapping[Cell, int] | None = None,
        elevation: Elevation | None = None,
        roads: FloatArray | None = None,
    ) -> Steps[Self]:
        """`of` a part at a time: the buildings by track are placed a few cells at a time the
        first time, as a game loads, which takes long for a big railway. With the table of the
        town roads (railroads.ui.pixel.ground.Ground.road_table), cars stand parked along the
        kerbs of their asphalt."""
        grid = tile_map.grid
        biomes = biome_grid(tile_map)
        built = np.zeros(grid.shape, dtype=bool)
        standing = [construction.cell for construction in constructions]
        if standing:
            rows, cols = np.array(standing, dtype=np.int64).T
            built[rows, cols] = True
        for cell in constructions.every_station_cell():
            if station_width(constructions, cell) == TrackWidth.QUADRUPLE:
                for beside in grid.neighbours(*cell):
                    built[beside] = True
        xs: list[FloatArray] = []
        ys: list[FloatArray] = []
        sprites: list[IntArray] = []
        for biome, (per_cell, kinds) in TREES.items():
            rows, cols = np.nonzero((biomes == biome) & ~built)
            choices = np.concatenate([sheet.variants(kind) for kind in kinds])
            weights = np.concatenate([np.full(len(sheet.variants(k)), 1.0) for k in kinds])
            weights /= weights.sum()
            for k in range(math.ceil(per_cell)):
                chance = min(1.0, per_cell - k)
                keep = hash01(rows, cols, k, 1) < chance
                r, c = rows[keep], cols[keep]
                x, y = _jitter(grid, r, c, k)
                pick = np.searchsorted(np.cumsum(weights), hash01(r, c, k, 2), side="right")
                xs.append(x)
                ys.append(y)
                sprites.append(choices[np.minimum(pick, len(choices) - 1)])
        rocky = np.isin(biomes, ROCKS_ON) & (tile_map.relief != Relief.MOUNTAINS)
        rows, cols = np.nonzero(rocky & ~built)
        keep = hash01(rows, cols, 3) < ROCK_CHANCE
        x, y = _jitter(grid, rows[keep], cols[keep], 9)
        xs.append(x)
        ys.append(y)
        sprites.append(np.full(len(x), sheet.index("rocks")))
        x, y = saucer_spots(constructions)
        xs.append(x)
        ys.append(y)
        sprites.append(np.full(len(x), sheet.index("flying_saucer")))
        yield
        annexes = [
            facility_spot(constructions, a)
            for a in constructions.every_annex()
            if a.facility == Facility.ENGINE_SHED
        ]
        if annexes:
            xs.append(np.array([x for x, _, _ in annexes], dtype=np.float64))
            ys.append(np.array([y for _, y, _ in annexes], dtype=np.float64))
            sprites.append(np.array([sheet.index(name) for _, _, name in annexes]))
        yield
        spots = BuildingSpots.of(constructions, frozenset(FIELD_KINDS))
        yield
        looks = {kind: sheet.variants(name) for kind, name in VARIED_SPRITES.items()}
        rows, cols = (np.asarray(at) for at in grid.cell_at(spots.x, spots.y))
        mild = tile_map.temperature[rows, cols] != Temperature.HOT
        built_looks = np.array(
            [
                sheet.laid(
                    looks[kind][variant % len(looks[kind])]
                    if kind in looks
                    else sheet.index(building_sprite(kind, on_mild)),
                    layout,
                )
                for kind, variant, layout, on_mild in zip(
                    spots.kinds, spots.variants, spots.layouts, mild.tolist(), strict=True
                )
            ],
            dtype=np.int64,
        )
        before = sum(len(x) for x in xs)
        spot_x = np.array(spots.x, dtype=np.float64)
        spot_y = np.array(spots.y, dtype=np.float64)
        fronts = _waterfronts(constructions, spots)
        for at, front in fronts.items():
            look = port_sprite(BUILDING_SPRITES[spots.kinds[at]], front.heading)
            built_looks[at] = sheet.index(look)
            spot_x[at], spot_y[at] = grid.center(*front.cell)
        for at, (across, down) in _off_rivers(tile_map, sheet, spots).items():
            spot_x[at] += across
            spot_y[at] += down
        xs.append(spot_x)
        ys.append(spot_y)
        sprites.append(built_looks)
        yield
        mx, my = np.concatenate(xs), np.concatenate(ys)
        px, py = projection.to_pixels(mx, my)
        in_rows, in_cols = grid.cell_at(mx, my)
        in_rows, in_cols = np.array(in_rows, dtype=np.int64), np.array(in_cols, dtype=np.int64)
        depth = projection.to_pixels(*grid.center(in_rows, in_cols))[1]
        fitted = np.array(
            [
                at
                for at, kind in enumerate(spots.kinds)
                if kind not in FIELD_KINDS and at not in fronts
            ],
            dtype=np.int64,
        )
        if fitted.size:
            px[before + fitted], py[before + fitted] = _inside_cells(
                grid,
                projection,
                sheet,
                spot_x[fitted],
                spot_y[fitted],
                built_looks[fitted],
            )
        yield
        px, py = np.rint(px).astype(np.int64), np.rint(py).astype(np.int64)
        sprite = np.concatenate(sprites).astype(np.int64)
        cells = list(zip(rows.tolist(), cols.tolist(), strict=True))
        # A port stands where its yard and quays lie, whatever runs beside it.
        moving = [
            None if at in fronts else (cell, BUILDING_RULES[kind].space)
            for at, (cell, kind) in enumerate(zip(cells, spots.kinds, strict=True))
        ]
        under = yield from _off_track(
            constructions, projection, sheet, (px, py), sprite, before, moving
        )
        camps = (px, py), sprite
        yield
        plots = cell_sixths(constructions)
        yield
        level_x, level_y = px.astype(np.float64), py.astype(np.float64)
        # What stands on a town's plot is lifted with the middle of its cell as the plot is, and a
        # farmstead with its field and the fence round them.
        on_plots = np.array(
            [
                at
                for at, (cell, kind) in enumerate(zip(cells, spots.kinds, strict=True))
                if cell in plots or kind in FIELD_KINDS
            ],
            dtype=np.int64,
        )
        if on_plots.size:
            plot_rows = np.array([cells[at][0] for at in on_plots.tolist()], dtype=np.int64)
            plot_cols = np.array([cells[at][1] for at in on_plots.tolist()], dtype=np.int64)
            middle_x, middle_y = projection.to_pixels(*grid.center(plot_rows, plot_cols))
            level_x[before + on_plots], level_y[before + on_plots] = middle_x, middle_y
        fences = yield from _fences_steps(constructions, projection, sheet)
        parts = [(px, py, sprite, depth, (level_x, level_y), under)]
        for extras in (
            lambda: fences,
            lambda: _camp_trees(constructions, projection, sheet, biomes, built, *camps),
            lambda: _farm_bushes(constructions, projection, sheet),
            lambda: _fillers(constructions, projection, sheet, plots),
            lambda: _yards_and_quays(grid, projection, sheet, spots, fronts),
            lambda: _kerbside(roads, constructions, projection, sheet, station_levels or {}),
            lambda: _stations(constructions, projection, sheet, station_levels or {}),
            lambda: _quaysides(grid, projection, sheet, spots, fronts),
        ):
            yield
            extra_x, extra_y, extra, extra_depth, *more = extras()
            level = more[0] if more else (extra_x, extra_y)
            below = more[1] if len(more) > 1 else np.zeros(len(extra), dtype=bool)
            parts.append((extra_x, extra_y, extra, extra_depth, level, below))
        yield
        under = np.concatenate([part[5] for part in parts])
        at_x, at_y, depth = (
            np.concatenate([np.asarray(part[n], dtype=np.float64) for part in parts])
            for n in (0, 1, 3)
        )
        sprite = np.concatenate([part[2] for part in parts]).astype(np.int64)
        px, py = np.rint(at_x).astype(np.int64), np.rint(at_y).astype(np.int64)
        level_x, level_y = (
            np.concatenate([np.asarray(part[4][n], dtype=np.float64) for part in parts])
            for n in range(2)
        )
        yield
        flat = lies_flat(sheet)[sprite]
        raised = _under_raised(constructions, projection, sheet, (px, py), sprite)
        # A port stands before any track raised behind it, and only a bridge across the water it
        # faces passes before it, no further in than its quayside.
        raised[before + np.array(list(fronts), dtype=np.int64)] = False
        raised[len(px) - len(fronts) :] = [front.behind_bridge for front in fronts.values()]
        # No track but a station's own runs through its cell.
        exact = np.zeros(px.shape, dtype=bool)
        exact[len(px) - len(fronts) - len(parts[-2][2]) : len(px) - len(fronts)] = True
        raised &= ~exact
        under |= flat | raised
        yield
        lift = np.zeros(px.shape, dtype=np.int64)
        if elevation is not None and px.size:
            x, y = projection.to_plane(level_x, level_y)
            lifted = elevation.lift(x, y)
            lift = np.rint(lifted).astype(np.int64)
            at_y -= np.where(exact, lifted - lift, 0.0)
            yield
        order = np.lexsort((px, py, np.round(depth, 6)))
        yield
        rows, cols = grid.cell_at(*projection.to_plane(level_x, level_y))
        behind = _peaks_before(tile_map, np.asarray(rows), np.asarray(cols))
        return cls(
            at_x[order],
            at_y[order],
            sprite[order],
            lift[order],
            np.round(depth, 6)[order],
            under[order],
            flat[order],
            behind[order],
            np.isin(sprite, [*lone_trees(sheet), sheet.index("rocks")])[order],
            np.zeros(len(order), dtype=bool),
        )

    def __len__(self) -> int:
        return len(self.x)

    def near(self, left: int, top: int, width: int, rows: int, reach: int) -> Self:
        """What stands within `reach` art pixels of the art pixels `width` across and `rows` down
        from (`left`, `top`), where it shows."""
        shown = self.y - self.lift
        here = (self.x >= left - reach) & (self.x < left + width + reach)
        here &= (shown >= top - reach) & (shown < top + rows + reach)
        return type(self)(*(getattr(self, field.name)[here] for field in fields(self)))

    def among(
        self,
        stands: Sequence[tuple[Trees, bool]],
        tile_map: TileMap,
        projection: PixelProjection,
        elevation: Elevation,
    ) -> Self:
        """This with all that is worked out for a chunk standing among it: trees and the like, each
        with whether it is drawn under the track, as crops are where it runs along the edge of
        their field."""
        stands = [(trees, under) for trees, under in stands if len(trees.x)]
        if not stands:
            return self
        theirs = []
        for trees, under_track in stands:
            x, y = projection.to_plane(trees.level_x, trees.level_y)
            rows, cols = tile_map.grid.cell_on_map(x, y)
            behind = _peaks_before(tile_map, np.asarray(rows), np.asarray(cols))
            no, under = np.zeros(len(trees.x), dtype=bool), np.full(len(trees.x), under_track)
            lift = elevation.lift(x, y) if trees.lift is None else trees.lift
            lift = np.rint(lift).astype(np.int64)
            theirs.append(
                (
                    *(trees.x, trees.y, trees.sprite, lift, np.round(trees.depth, 6)),
                    *(under, no, behind, trees.wild, no),
                )
            )
        both = [
            np.concatenate([getattr(self, field.name), *more])
            for field, more in zip(fields(self), zip(*theirs, strict=True), strict=True)
        ]
        order = np.lexsort((both[0], both[1], both[4]))
        return type(self)(*(values[order] for values in both))

    def before(self, guideways: Sequence[FloatArray], sizes: IntArray, anchors: IntArray) -> Self:
        """This with it known what stands before maglev guideways running over these lines on
        the ground (TrackArt.guideway_lines): what stands up from the ground, shows where a
        guideway or its piers do, its sprite one of these `sizes` and `anchors`, and stands
        further down the map than the spot of the lines nearest it."""
        if not guideways:
            return self
        starts = np.concatenate([line[:, :-1] for line in guideways], axis=1)
        ends = np.concatenate([line[:, 1:] for line in guideways], axis=1)
        (ax, ay, lift), (bx, by, _) = starts, ends
        left = self.x - anchors[self.sprite, 0]
        top = self.y - self.lift - anchors[self.sprite, 1]
        right, bottom = left + sizes[self.sprite, 0], top + sizes[self.sprite, 1]
        stands = np.flatnonzero(~self.flat & ~self.under_track)
        over = (left[stands, None] < np.maximum(ax, bx) + GUIDEWAY_ASIDE) & (
            right[stands, None] > np.minimum(ax, bx) - GUIDEWAY_ASIDE
        )
        over &= top[stands, None] < np.maximum(ay, by) - lift + GUIDEWAY_ASIDE
        over &= bottom[stands, None] > np.minimum(ay, by) - lift - GUIDEWAY_LIFT - GUIDEWAY_ASIDE
        stands = stands[over.any(axis=1)]
        before = np.zeros(len(self), dtype=bool)
        before[stands] = stands_before((ax, ay), (bx, by), self.x[stands], self.y[stands])
        return replace(self, before_guideways=before)


# How far aside of the middle of its line a maglev guideway with its piers shows, in art pixels,
# and how much further down the map than a line something must stand to stand before it: a
# station stands right on its own.
GUIDEWAY_ASIDE = 6.0
STANDS_BEFORE = 0.75


def stands_before(
    starts: tuple[FloatArray, FloatArray],
    ends: tuple[FloatArray, FloatArray],
    x: IntArray | FloatArray,
    y: IntArray | FloatArray,
) -> BoolGrid:
    """Whether what stands at each of these art pixels stands before lines on the ground running
    in stretches from `starts` to `ends`: further down the map than the spot of them nearest it,
    as measured on the ground, which the picture squashes down the map."""
    nearest, share = _nearest_stretch(starts, ends, x, y)
    ay, by = starts[1], ends[1]
    return np.asarray(y) > ay[nearest] + share * (by - ay)[nearest] + STANDS_BEFORE


def _nearest_stretch(
    starts: tuple[FloatArray, FloatArray],
    ends: tuple[FloatArray, FloatArray],
    x: IntArray | FloatArray,
    y: IntArray | FloatArray,
) -> tuple[IntArray, FloatArray]:
    """Which of the stretches of line from `starts` to `ends` on the picture comes nearest each
    of these art pixels, and how far along it, from 0 to 1, its nearest spot lies, as measured on
    the ground, which the picture squashes down the map."""
    (ax, ay), (bx, by) = starts, ends
    at_x, at_y = np.asarray(x, np.float64)[:, None], np.asarray(y, np.float64)[:, None]
    dx, dy = bx - ax, (by - ay) / TILT
    along = (at_x - ax) * dx + (at_y - ay) / TILT * dy
    share = np.clip(along / np.maximum(dx * dx + dy * dy, 1e-9), 0.0, 1.0)
    away = np.hypot(at_x - ax - share * dx, (at_y - ay) / TILT - share * dy)
    nearest = away.argmin(axis=1)
    return nearest, share[np.arange(len(nearest)), nearest]


# The fence round each kind of building (railroads.ui.pixel.art.fences): each kind of home its
# own, the farms whose fields are parted inside the same fence or wall that runs round them, what
# else grows from the land a timber one, and everything else iron railings; and what stands in no
# fence at all, the camps deep in the woods and the farms whose crops thin out into the meadow
# round them (railroads.ui.pixel.art.stands).
OWN_FENCES = {
    BuildingKind.HOUSE: "picket",
    BuildingKind.TENEMENT: "brick",
    BuildingKind.FLATS: "hedge",
    BuildingKind.SKYSCRAPER: "steel",
    BuildingKind.CATTLE_RANCH: "white",
    BuildingKind.PIG_FARM: "red",
    BuildingKind.SHEEP_FARM: "stone",
}
UNFENCED = frozenset((*IN_THE_WOODS, *CROP_KINDS))
# Two bushes of the meadow stand by the farmstead of every farm of a crop, inside the back corners
# of its cell, these many art pixels across and down the picture from its middle.
FARM_BUSHES = ((-11.5, -5.0), (10.5, -4.5))


def fence_style(kind: BuildingKind) -> str:
    """The style of the fence round a building of `kind`."""
    if kind in OWN_FENCES:
        return OWN_FENCES[kind]
    return "rail" if kind in GROWN_FROM_LAND else "iron"


# How much earlier than what stands in its cell the fence at the back of it is drawn, in art pixels
# down the picture: after the ground of the cell's sixths (GROUND_FIRST).
BACK_FENCE_FIRST = 0.1
# How many cells _fences_steps puts fences up in again in a step.
FENCED_STEP = 1500


def _fences(
    constructions: Constructions, projection: PixelProjection, sheet: SpriteSheet
) -> tuple[IntArray, IntArray, IntArray, FloatArray, tuple[FloatArray, FloatArray], BoolGrid]:
    """_fences_steps all at once."""
    return finish(_fences_steps(constructions, projection, sheet))


def _fences_steps(
    constructions: Constructions, projection: PixelProjection, sheet: SpriteSheet
) -> Steps[
    tuple[IntArray, IntArray, IntArray, FloatArray, tuple[FloatArray, FloatArray], BoolGrid]
]:
    """The fences round every building but UNFENCED ones, in the style of its kind (fence_style),
    and round every engine shed, in iron, one along each edge of its cell that the slots it takes
    face, inside the road there, and none where track leaves the cell across the edge or a shed's
    lead does, where water lies beyond the edge or in a station's cell. The edge nearest the
    viewer has the gate, in the colour of the building's rarity. Each stands on its side's anchor
    (FENCE_ANCHORS) from the pixel nearest its cell's middle, so the fences of a cell meet at its
    corners. Where each stands in art pixels, its sprite, how far down the picture its cell's
    middle lies, which orders it with the rest of its cell, less BACK_FENCE_FIRST for the two at
    the back of the cell, so what stands by them, such as a farmstead, stands in front of them,
    where that middle is, which the ground under it is lifted by, so the fences of a cell on a
    slope lie level and still meet, and whether one of its ends lies on track
    (_corners_on_track), so it is drawn under it and stops at its bed."""
    grid = constructions.tile_map.grid
    placed: list[_Fence] = []
    if isinstance(grid, HexGrid):
        land = (constructions.tile_map.terrain == Terrain.LAND).tolist()
        stations = set(constructions.every_station_cell())
        standing = list(constructions.cells())
        # The pixel nearest each cell's middle, for all the cells at once.
        rows = np.array([cell[0] for cell, _ in standing], dtype=np.int64)
        cols = np.array([cell[1] for cell, _ in standing], dtype=np.int64)
        middle_x, middle_y = projection.to_pixels(*grid.center(rows, cols))
        nearest = zip(np.rint(middle_x).tolist(), np.rint(middle_y).tolist(), strict=True)
        looks = (
            (projection.matrix.tobytes(), projection.origin),
            id(constructions.tile_map),
            id(sheet),
        )
        before, version, known = _FENCED.get(constructions, (None, -1, {}))
        changed = constructions.changed_since(version) if before == looks else None
        if changed is None:
            known = {}
        # An engine shed's fence opens for its lead, which runs to track that may have changed in
        # another cell.
        for cell in (*(changed or ()), *constructions.every_shed_cell()):
            known.pop(cell, None)
        version = constructions.version
        on_track = _corners_on_track(constructions, projection)
        fenced = 0
        for (cell, built), (px, py) in zip(standing, nearest, strict=True):
            corners = on_track.get(cell, NO_CORNERS)
            fences = known.get(cell)
            if fences is None or fences[0] != corners:
                if cell in stations:
                    continue
                leads = tuple(
                    lead_end(constructions, cell) for one in built if isinstance(one, Annex)
                )
                fences = known[cell] = (
                    corners,
                    [
                        (x, y, sheet.index(name), cx, cy, under)
                        for x, y, name, cx, cy, under in _cell_fences(
                            constructions, land, cell, built, leads, corners, (px, py)
                        )
                    ],
                )
                fenced += 1
                if fenced % FENCED_STEP == 0:
                    yield
            placed += fences[1]
        _FENCED[constructions] = (looks, version, known)
        yield
    x, y, sprites, centre_x, centre_y, under = np.array(placed, np.float64).reshape(-1, 6).T
    level = projection.to_pixels(centre_x, centre_y)
    return (
        x.astype(np.int64),
        y.astype(np.int64),
        sprites.astype(np.int64),
        level[1] - np.where(y < level[1] - 1, BACK_FENCE_FIRST, 0.0),
        level,
        under > 0,
    )


# A fence as _cell_fences puts it up, with its sprite's place in the sheet for its name.
type _Fence = tuple[int, int, int, float, float, bool]
# The fences of each cell, with the corners of it on track (_corners_on_track) they were put up
# for, for each Constructions, with the look of the map and the version of what was built they
# are of.
_FENCED: weakref.WeakKeyDictionary[
    Constructions, tuple[tuple | None, int, dict[Cell, tuple[frozenset[int], list[_Fence]]]]
] = weakref.WeakKeyDictionary()


def _corners_on_track(
    constructions: Constructions, projection: PixelProjection
) -> dict[Cell, frozenset[int]]:
    """The corners of each cell, by their place among Grid.corners, where the ends of its fences
    lie on the bed of track (_on_beds): where track leaves it by a corner, and where track wide
    enough to reach past the road runs along its edge. Found again only once track or stations
    changed."""

    def found() -> dict[Cell, frozenset[int]]:
        grid = constructions.tile_map.grid
        places = np.unique(_beds(constructions, projection)[0])
        rows, cols = np.divmod(places[places >= 0], grid.cols)
        x, y = grid.center(rows[:, None], cols[:, None])
        ends_x, ends_y = np.array([edge_ends(side)[0] for side in range(CELL_SPACE)]).T
        ends = (x + ends_x).ravel(), (y + ends_y).ravel()
        on = _on_beds(constructions, projection, *ends, FENCE_STRAYS)
        corners = on.reshape(-1, CELL_SPACE)
        some = corners.any(axis=1)
        cells = zip(rows[some].tolist(), cols[some].tolist(), strict=True)
        each = (frozenset(np.flatnonzero(lying).tolist()) for lying in corners[some])
        return dict(zip(cells, each, strict=True))

    return _CORNERS_ON_TRACK.get(constructions, constructions.railway_version, found)


_CORNERS_ON_TRACK: KeptFor[Constructions, dict[Cell, frozenset[int]]] = KeptFor(weak=True)
NO_CORNERS: frozenset[int] = frozenset()
# How far from its place along its cell's edge a fence may show, standing on a whole art pixel, in
# cells.
FENCE_STRAYS = 0.5 / PIXEL_CELL_WIDTH


def _on_beds(
    constructions: Constructions,
    projection: PixelProjection,
    x: FloatArray,
    y: FloatArray,
    clear: FloatArray | float = 0.0,
) -> BoolGrid:
    """Which of these points on the map, by the edges of cells, lie on the bed of track leaving a
    cell there (_beds), or less than `clear` cells off it: within BED_STRAIGHT of the spot it
    leaves by, the way it runs there."""
    grid = constructions.tile_map.grid
    places, beds = _beds(constructions, projection)
    rows, cols = grid.cell_on_map(x, y)
    place = np.asarray(rows) * grid.cols + np.asarray(cols)
    first, last = (np.searchsorted(places, place, side) for side in ("left", "right"))
    many = last - first
    which = np.repeat(np.arange(len(place)), many)
    bed = beds[np.arange(len(which)) - np.repeat(np.cumsum(many) - last, many)]
    spot_x, spot_y, way_x, way_y, reach = bed.T
    dx, dy = x[which] - spot_x, y[which] - spot_y
    on = np.abs(dx * way_y - dy * way_x) < reach + np.broadcast_to(clear, x.shape)[which]
    on &= np.abs(dx * way_x + dy * way_y) < BED_STRAIGHT
    found = np.zeros(len(place), dtype=bool)
    found[which[on]] = True
    return found


def _beds(constructions: Constructions, projection: PixelProjection) -> tuple[IntArray, FloatArray]:
    """The bed of track where it leaves a cell, for each end of every piece of it and of the track
    through every station that other track or a station joins, as track that nothing joins ends
    short of the cell's edge (TrackArt.ends_at): once for each cell that meets there, by its place
    in the map laid out flat and in that order, as the spot on the map it runs out by, the way it
    runs there and how far out from its middle it reaches, in cells. Track in tunnels and maglev
    guideways with no rails under them have none. Found again only once track or stations
    changed."""

    def found() -> tuple[IntArray, FloatArray]:
        grid = constructions.tile_map.grid
        art = TrackArt(constructions.tile_map, constructions, projection)
        running = [
            piece for piece in constructions.track() if piece.bed != TrackBed.TUNNEL and piece.rails
        ]
        running += [
            Track(cell, constructions.station_ends(cell), station_width(constructions, cell))
            for cell in constructions.every_station_cell()
        ]
        ends = [
            (*piece.cell, point, BANK / 2 * TRACK_SIZE + track_spread(piece))
            for piece in running
            for point in piece.ends
            if not art.ends_at(piece, point)
        ]
        rows, cols, points, reach = np.array(ends, dtype=np.float64).reshape(-1, 4).T
        leaving = points.astype(np.int64)
        spots = np.column_stack(grid.center(rows, cols)) + grid.track_points()[leaving]
        ways = grid.track_steps()[leaving]
        ways /= np.linalg.norm(ways, axis=1, keepdims=True)
        left = np.column_stack([ways[:, 1], -ways[:, 0]])
        # Back into its own cell, and half left and half right of its way on: one cell beyond an
        # edge, two either side of track running out by a corner.
        meeting = np.concatenate(
            [spots - ways / 8, spots + (ways + left) / 8, spots + (ways - left) / 8]
        )
        in_rows, in_cols = grid.cell_at(*meeting.T)
        places = np.where(grid.contains(in_rows, in_cols), in_rows * grid.cols + in_cols, -1)
        order = np.argsort(places, kind="stable")
        beds = np.column_stack([spots, ways, reach])
        return places[order], np.tile(beds, (3, 1))[order]

    return _BEDS.get(constructions, constructions.railway_version, found)


_BEDS: KeptFor[Constructions, tuple[IntArray, FloatArray]] = KeptFor(weak=True)
# How far track runs straight either way of where it leaves a cell, in cells: past half an edge,
# where track running out by a corner meets the track of the cell beyond.
BED_STRAIGHT = 0.6 * HEX_RADIUS


def _cell_fences(
    constructions: Constructions,
    land: list[list[bool]],
    cell: Cell,
    built: list[Construction],
    leads: tuple[int, ...],
    on_track: frozenset[int],
    nearest: tuple[float, float],
) -> list[tuple[int, int, str, float, float, bool]]:
    """The fences of one cell, as _fences_steps puts them up, given which cells are `land`, the
    end of the track each engine shed's lead runs out by, the corners of the cell `on_track`
    (_corners_on_track) and the pixel nearest the cell's middle: where each stands, its sprite's
    name, where the cell's middle is on the map and whether it is drawn under the track. No gate
    stands on an edge with both corners on track, which runs along it, if the building has
    another."""
    grid = constructions.tile_map.grid
    row, col = cell
    px, py = nearest
    cx, cy = (float(v) for v in grid.center(row, col))
    crossed = {
        point // 2
        for piece in built
        if isinstance(piece, Track)
        for point in piece.ends
        if point % 2 == 0
    }
    sheds = iter(leads)
    placed = []
    for one, (taken, _) in zip(built, laid_out(constructions, cell, built), strict=True):
        passed = crossed
        if isinstance(one, Annex):
            style, rarity = "iron", None
            lead = next(sheds)
            passed = crossed | {lead // 2, (lead + 1) // 2 % CELL_SPACE}
        elif isinstance(one, Building) and one.kind not in UNFENCED:
            style, rarity = fence_style(one.kind), RARITY.get(one.kind)
        else:
            continue
        sides = []
        for side in taken:
            if side in passed:
                continue
            turn = math.radians(60 * side)
            beyond_row, beyond_col = cell_at_point(
                cx + BEYOND * math.cos(turn), cy + BEYOND * math.sin(turn)
            )
            if (
                0 <= beyond_row < grid.rows
                and 0 <= beyond_col < grid.cols
                and land[beyond_row][beyond_col]
            ):
                sides.append(side)
        if not sides:
            continue
        ends = {side: {side, (side + 1) % CELL_SPACE} & on_track for side in sides}
        open_ones = [side for side in sides if len(ends[side]) < 2]
        gate = max(open_ones or sides, key=lambda side: edge_ends(side)[2][::-1])
        for side in sides:
            ax, ay = FENCE_ANCHORS[side]
            name = fence_name(style, side, rarity if side == gate else None)
            placed.append((int(px) + ax, int(py) + ay, name, cx, cy, bool(ends[side])))
    return placed


# Cars park along the kerbs of asphalt, a car's room CAR_ROOM metres long, CAR_SHARE of them
# taken on either side of the road, each CAR_FROM_KERB metres out from its kerb to its middle,
# and none within CAR_CLEAR metres of where roads meet; cabs wait at the kerbs of the streets that
# run aslant (CAB_SIDES) the same way, in rooms CAB_ROOM long, CAB_SHARE of them taken, CAB_FARES
# of them carrying a couple. A gas lamp stands on the pavement of every street halfway along it,
# LAMP_IN metres in from the kerb, and people walk on WALKER_SHARE of them, a quarter of the way
# from either end, in the middle of the pavement.
CAR_ROOM = 6.2
CAR_SHARE = 0.3
CAR_FROM_KERB = 1.25
CAR_CLEAR = 8.0
CAB_ROOM = 12.0
CAB_SHARE = 0.12
CAB_FROM_KERB = 1.9
CAB_FARES = 0.5
LAMP_IN = 0.6
WALKER_SHARE = 0.45
# Each stands on a whole art pixel, over three metres across, so it moves up to SNAP metres along
# its road, in steps of SNAP_STEP, to where that pixel falls nearest its place across the road,
# and is left out where none falls within SNAP_MISS metres of it: a cab stays off the pavement
# and a lamp on it.
SNAP = 2.5
SNAP_STEP = 0.25
SNAP_MISS = 0.8


def _kerbside(
    roads: FloatArray | None,
    constructions: Constructions,
    projection: PixelProjection,
    sheet: SpriteSheet,
    levels: Mapping[Cell, int],
) -> tuple[IntArray, IntArray, IntArray, FloatArray]:
    """The cars parked along the kerbs of asphalt and the cabs waiting at those of streets in
    the road table `roads` (railroads.ui.pixel.ground.Ground.road_table), and the lamps and the
    people out walking on the pavements of streets, on land, out of the way of stations
    (_in_houses) and off the bed of any track crossing the road or running along it (_on_beds).
    Each is there or not, and looks as it does, by a random number of the road's ends, which
    keeps it where it stands while the town round it changes; cars and cabs face the way the
    traffic on their side goes. Where each stands in art pixels, its sprite, and how far down the
    picture it stands, which orders it between the cells either side of its road."""
    paved = np.zeros((0, 5)) if roads is None else roads[:, :5]
    paved = paved[(paved[:, 4] == PAVED) | (paved[:, 4] == STREET)]
    tile_map = constructions.tile_map
    known = _KERBS.of(tile_map, sheet, projection)
    wanted: list[_Road] = [(x0, y0, x1, y1, kind) for x0, y0, x1, y1, kind in paved.tolist()]
    if new := [road for road in wanted if road not in known]:
        _line(new, known, tile_map, projection, sheet)
    placed = [thing for road in wanted for thing in known[road]]
    things = np.array(placed, dtype=np.int64).reshape(-1, 3)
    px, py, sprites = things.T
    clear = ~_in_houses(constructions, projection, levels, px, py)
    reach = _half_long(sheet)[sprites]
    clear &= ~_on_beds(constructions, projection, *projection.to_plane(px, py), reach)
    px, py, sprites = things[clear].T
    return px, py, sprites, py.astype(np.float64)


def _half_long(sheet: SpriteSheet) -> FloatArray:
    """How far from its middle each of a sheet's sprites reaches along the road it stands by, in
    cells: cabs and cars, next to which lamps and people are no size at all."""
    reach = {"cab": CAB_REACH, "car": LENGTH / 2}
    return np.array([reach.get(name.split("_")[0], 0.0) for name in sheet.names]) / ROAD_METRES


def _in_houses(
    constructions: Constructions,
    projection: PixelProjection,
    levels: Mapping[Cell, int],
    px: IntArray,
    py: IntArray,
) -> BoolGrid:
    """Which of these art pixels lie where the house of the station in their cell stands, as far
    as those of its level reach (railroads.ui.pixel.art.stations.REACHES)."""
    grid = constructions.tile_map.grid
    stations = constructions.every_station_cell()
    if not stations:
        return np.zeros(px.shape, dtype=bool)
    laid = []
    for cell in stations:
        spot = np.array(station_spot(constructions, projection, cell)) + grid.center(*cell)
        back = station_back(constructions, projection, cell)
        long, deep = REACHES[_shown_level(constructions, levels, cell) - 1]
        laid.append((*spot, *back, long / CELL_METRES, deep / CELL_METRES))
    owner = np.full(constructions.tile_map.terrain.shape, len(stations), dtype=np.int64)
    owner[tuple(np.array(stations, dtype=np.int64).T)] = np.arange(len(stations))
    x, y = projection.to_plane(px, py)
    rows, cols = grid.cell_on_map(x, y)
    nowhere = (0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    cx, cy, bx, by, long, deep = np.array([*laid, nowhere])[owner[rows, cols]].T
    behind = (x - cx) * bx + (y - cy) * by
    along = (y - cy) * bx - (x - cx) * by
    return (behind > 0) & (behind < deep) & (np.abs(along) < long)


def _line(
    roads: list[_Road],
    known: dict[_Road, list[tuple[int, int, int]]],
    tile_map: TileMap,
    projection: PixelProjection,
    sheet: SpriteSheet,
) -> None:
    """Puts what stands along each of these streets and asphalt roads (_kerbs) into `known`:
    the art pixel each thing stands on (_snapped) and its sprite, those on land alone."""
    places: list[tuple[float, float, float, float, float, float, float]] = []
    names: list[str] = []
    owners: list[_Road] = []
    for road in roads:
        known[road] = []
        stands, looks = _kerbs(*road)
        places += stands
        names += looks
        owners += [road] * len(looks)
    px, py, miss = _snapped(np.array(places, dtype=np.float64).reshape(-1, 7), projection)
    x, y = projection.to_plane(px, py)
    rows, cols = tile_map.grid.cell_on_map(x, y)
    kept = (tile_map.terrain[rows, cols] == Terrain.LAND) & (miss * ROAD_METRES <= SNAP_MISS)
    across, down = px.astype(np.int64).tolist(), py.astype(np.int64).tolist()
    for at in np.flatnonzero(kept).tolist():
        known[owners[at]].append((across[at], down[at], sheet.index(names[at])))


# A street or asphalt road, as its row in the road table: where it starts and ends and what it is
# surfaced with.
type _Road = tuple[float, float, float, float, float]


class _Kerbs:
    """What stands along each street and asphalt road (_line) of the map last asked about, for
    up to KERBS_KEPT roads."""

    def __init__(self) -> None:
        self._look: tuple[object, ...] = ()
        self._known: dict[_Road, list[tuple[int, int, int]]] = {}

    def of(
        self, tile_map: TileMap, sheet: SpriteSheet, projection: PixelProjection
    ) -> dict[_Road, list[tuple[int, int, int]]]:
        look = (tile_map, sheet, projection.matrix.tobytes(), projection.origin)
        same = len(self._look) == len(look) and all(
            old is new or (index > 1 and old == new)
            for index, (old, new) in enumerate(zip(self._look, look, strict=True))
        )
        if not same or len(self._known) > KERBS_KEPT:
            self._look, self._known = look, {}
        return self._known


_KERBS = _Kerbs()
KERBS_KEPT = 200_000


def _kerbs(
    x0: float, y0: float, x1: float, y1: float, kind: float
) -> tuple[list[tuple[float, float, float, float, float, float, float]], list[str]]:
    """What stands along one street or asphalt road, as _kerbside places it: each thing as a
    row of where the road starts, the way it runs, how far along it and to its left the thing
    stands and how long the road is, in cells, and its sprite's name."""
    places: list[tuple[float, float, float, float, float, float, float]] = []
    names: list[str] = []
    kerb_at = ASPHALT_HALF * ROAD_METRES - KERB_WIDE
    lamp_out = (ASPHALT_HALF * ROAD_METRES + LAMP_IN) / ROAD_METRES
    walk_out = ASPHALT_HALF + PAVEMENT / 2
    colours = list(CAR_COLOURS)
    horses = list(CAB_HORSES)
    length = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / length, (y1 - y0) / length
    stands: list[tuple[float, float, str]] = []
    side = round(math.degrees(math.atan2(-ux, uy)) / 60) % 3
    ahead = car_heading(side, 0)
    (a0, a1), (b0, b1) = corner_key(x0, y0), corner_key(x1, y1)
    seed = a0 * 31 + a1 * 17 + b0 * 13 + b1 * 7
    metres = length * ROAD_METRES
    if kind == PAVED:
        room_size, share, out = CAR_ROOM, CAR_SHARE, kerb_at - CAR_FROM_KERB
    else:
        room_size, share, out = CAB_ROOM, CAB_SHARE, kerb_at - CAB_FROM_KERB
        if side not in CAB_SIDES:
            share = 0.0
    for room in range(int(metres // room_size)):
        along = (room + 0.5) * room_size
        if along < CAR_CLEAR or along > metres - CAR_CLEAR:
            continue
        for kerb in (1, -1):
            spot = room * 2 + (kerb > 0)
            if float(table_hash(seed, spot, 211)) >= share:
                continue
            pick = float(table_hash(seed, spot, 212))
            way = 1 if (ux * ahead[0] + uy * ahead[1]) * kerb > 0 else -1
            facing = 0 if way > 0 else 1
            if kind == PAVED:
                name = car_name(colours[int(pick * len(colours))], side, facing)
            else:
                fare = int(float(table_hash(seed, spot, 213)) < CAB_FARES)
                name = cab_name(horses[int(pick * len(horses))], fare, side, facing)
            stands.append((along, out / ROAD_METRES * kerb, name))
    if kind == STREET:
        kerb = 1 if float(table_hash(seed, 0, 214)) < 0.5 else -1
        stands.append((metres / 2, lamp_out * kerb, "street_lamp"))
        if float(table_hash(seed, 0, 215)) < WALKER_SHARE:
            along = metres * (0.25 if float(table_hash(seed, 0, 216)) < 0.5 else 0.75)
            kerb = 1 if float(table_hash(seed, 0, 217)) < 0.5 else -1
            who = WALKERS[int(float(table_hash(seed, 0, 218)) * len(WALKERS))]
            look = WALKER_LOOKS[int(float(table_hash(seed, 0, 219)) * len(WALKER_LOOKS))]
            stands.append((along, walk_out * kerb, walker_name(who, look)))
    for along, aside, name in stands:
        places.append((x0, y0, ux, uy, along / ROAD_METRES, aside, length))
        names.append(name)
    return places, names


def _snapped(
    places: FloatArray, projection: PixelProjection
) -> tuple[FloatArray, FloatArray, FloatArray]:
    """The whole art pixels things stand on, each place a row of where its road starts, the way
    it runs, how far along it and how far to its left the thing stands, and how long the road is,
    in cells: the pixel, up to SNAP metres along the road from the place, nearest it across the
    road, and how far across the road from the place it lies, in cells."""
    x0, y0, ux, uy, along, aside, length = (places[:, n : n + 1] for n in range(7))
    shifts = np.arange(-SNAP, SNAP + SNAP_STEP / 2, SNAP_STEP) / ROAD_METRES
    t = np.clip(along + shifts, 0.0, length)
    px, py = projection.to_pixels(x0 + ux * t - uy * aside, y0 + uy * t + ux * aside)
    px, py = np.rint(px), np.rint(py)
    x, y = projection.to_plane(px, py)
    off = (y - y0) * ux - (x - x0) * uy - aside
    best = np.argmin(np.abs(off) + np.abs(t - along) * 1e-3, axis=1)
    rows = np.arange(len(places))
    return px[rows, best], py[rows, best], np.abs(off[rows, best])


# How much earlier than the rest of its cell the ground of its sixths is drawn, in art pixels
# down the picture, so everything in the cell stands on it; and the sixths that are ground alone.
GROUND_FIRST = 0.5
BARE_GROUND = ("lawn", "setts")


# How many rows of cells down the map a mountain may stand from a cell and still rise over it on
# the picture, as far as the ground is ever lifted (relief.MOST_LIFT).
PEAKS_REACH = math.ceil(MOST_LIFT / (PIXEL_CELL_WIDTH * TILT * math.sqrt(3) / 2))


def _peaks_before(tile_map: TileMap, rows: IntArray, cols: IntArray) -> BoolGrid:
    """Whether a mountain stands within PEAKS_REACH rows in front of each of these cells, down
    the map and as far either side, so that only there what stands in them is misted behind
    raised ground, which costs the graphics card a look along the ground for every pixel."""
    high = (tile_map.relief == Relief.MOUNTAINS).astype(np.int64)
    total = np.zeros((high.shape[0] + 1, high.shape[1] + 1), dtype=np.int64)
    total[1:, 1:] = high.cumsum(0).cumsum(1)
    last_row, last_col = high.shape
    top = np.clip(rows, 0, last_row)
    bottom = np.clip(rows + PEAKS_REACH + 1, 0, last_row)
    left = np.clip(cols - PEAKS_REACH, 0, last_col)
    right = np.clip(cols + PEAKS_REACH + 1, 0, last_col)
    found = total[bottom, right] - total[top, right] - total[bottom, left] + total[top, left]
    return found > 0


def lies_flat(sheet: SpriteSheet) -> BoolGrid:
    """Which of a sheet's sprites lie flat on the ground rather than stand on it: the ground of
    the sixths of town cells and the kerbs between them (_fillers), the yards and quays of ports
    (_yards_and_quays) and the platforms and yards of stations (_stations)."""
    bare = tuple(f"filler_{kind}_" for kind in BARE_GROUND)
    return np.array(
        [
            name.startswith((*bare, "filler_kerb_"))
            or (name.startswith("filler_") and name.endswith("_ground"))
            or name in PORT_GROUNDS
            or name in STATION_GROUNDS
            for name in sheet.names
        ],
        dtype=bool,
    )


def _yards_and_quays(
    grid: Grid,
    projection: PixelProjection,
    sheet: SpriteSheet,
    spots: BuildingSpots,
    fronts: Mapping[int, Waterfront],
) -> tuple[IntArray, IntArray, IntArray, FloatArray, tuple[FloatArray, FloatArray]]:
    """What ports (_waterfronts) lay on the ground: a quay along every edge of their cell water
    lies beyond, a paved corner wherever two of those meet and boulders round their ends
    elsewhere, and over them their yard, all from the pixel nearest the cell's middle, so the
    pieces join. Where each lies in art pixels, its sprite, how far down the picture its cell's
    middle lies, less GROUND_FIRST for the quays and half that for the yard, and where that pixel
    is, which the ground is lifted by under the port and everything round it alike."""
    placed: list[tuple[int, int, int, float, float, float]] = []
    for at, front in fronts.items():
        kind = BUILDING_SPRITES[spots.kinds[at]]
        cx, cy = (float(v) for v in projection.to_pixels(*grid.center(*front.cell)))
        x, y = round(cx), round(cy)
        pieces = [(quay_sprite(kind, way), QUAY_ANCHORS[way], GROUND_FIRST) for way in front.water]
        for way in front.water:
            before, after = (way - 60) % 360, (way + 60) % 360
            if after in front.water:
                pieces.append((quay_corner(kind, way), CORNER_ANCHORS[way], GROUND_FIRST))
            else:
                pieces.append((quay_end(kind, way, 1), CORNER_ANCHORS[way], GROUND_FIRST))
            if before not in front.water:
                pieces.append((quay_end(kind, way, -1), CORNER_ANCHORS[before], GROUND_FIRST))
        pieces.append((port_yard(kind, front.heading), (0, 0), GROUND_FIRST / 2))
        placed += [
            (x + dx, y + dy, sheet.index(name), cy - first, float(x), float(y))
            for name, (dx, dy), first in pieces
        ]
    x, y, sprite, depth, level_x, level_y = np.array(placed, dtype=np.float64).reshape(-1, 6).T
    return (
        x.astype(np.int64),
        y.astype(np.int64),
        sprite.astype(np.int64),
        depth,
        (level_x, level_y),
    )


def _quaysides(
    grid: Grid,
    projection: PixelProjection,
    sheet: SpriteSheet,
    spots: BuildingSpots,
    fronts: Mapping[int, Waterfront],
) -> tuple[IntArray, IntArray, IntArray, FloatArray]:
    """What stands along the quay each of the ports faces and floats before it (_waterfronts), in
    their order: where each stands in art pixels, the pixel its port does, its sprite, and how far
    down the picture its port's cell's middle lies."""
    middles = [projection.to_pixels(*grid.center(*front.cell)) for front in fronts.values()]
    x, y = np.array(middles, dtype=np.float64).reshape(-1, 2).T
    sprites = [
        sheet.index(port_quayside(BUILDING_SPRITES[spots.kinds[at]], front.heading))
        for at, front in fronts.items()
    ]
    nearest = np.rint(x).astype(np.int64), np.rint(y).astype(np.int64)
    return *nearest, np.array(sprites, dtype=np.int64), y


def _fillers(
    constructions: Constructions,
    projection: PixelProjection,
    sheet: SpriteSheet,
    plots: dict[Cell, list[str | None]] | None = None,
) -> tuple[IntArray, IntArray, IntArray, FloatArray, tuple[FloatArray, FloatArray], BoolGrid]:
    """What fills the sixths of town cells and the ground under the sixths buildings stand on
    (railroads.ui.pixel.town_fillers): each sixth's ground and the kerbs between paved and other
    ground drawn before the rest of its cell, and what stands on a filler with it. Each module
    stands on its wedge's anchor (FILLER_ANCHORS) from the pixel nearest its cell's middle, so the
    modules of a cell join. Where each stands in art pixels, its sprite, how far down the
    picture its cell's middle lies, less GROUND_FIRST for what lies on the ground, where its
    cell's middle is, which the ground is lifted by under all of the cell's plot (`plots`, by
    default cell_sixths), so a plot on a slope lies level, and whether track runs over a corner
    of it (_corners_on_track), so it is drawn under the track like the fences there."""
    looks = (id(sheet), projection.matrix.tobytes(), projection.origin)
    if len(_FILLED) > FILLED_KEPT:
        _FILLED.clear()
    placed: list[_Filler] = []
    on_track = _corners_on_track(constructions, projection)
    for cell, kinds in (cell_sixths(constructions) if plots is None else plots).items():
        corners = on_track.get(cell, NO_CORNERS)
        key = (looks, cell, tuple(kinds), corners)
        found = _FILLED.get(key)
        if found is None:
            found = _FILLED[key] = _filled(
                constructions.tile_map.grid, projection, sheet, cell, kinds, corners
            )
        placed += found
    x, y, sprite, depth, middle_x, middle_y, under = (
        np.array(placed, dtype=np.float64).reshape(-1, 7).T
    )
    return (
        x.astype(np.int64),
        y.astype(np.int64),
        sprite.astype(np.int64),
        depth,
        (middle_x, middle_y),
        under > 0,
    )


# What stands or lies in a sixth as _filled places it: where, its sprite, how far down the picture
# it is drawn, where its cell's middle is and whether it is drawn under the track.
type _Filler = tuple[int, int, int, float, float, float, bool]
# What _filled worked out for each look of the map, cell, what its sixths hold and its corners on
# track, for up to FILLED_KEPT of them.
_FILLED: dict[tuple, list[_Filler]] = {}
FILLED_KEPT = 200_000


def _filled(
    grid: Grid,
    projection: PixelProjection,
    sheet: SpriteSheet,
    cell: Cell,
    kinds: list[str | None],
    on_track: frozenset[int],
) -> list[_Filler]:
    """What stands in the sixths of one cell, as _fillers places it, given the corners of the
    cell `on_track` (_corners_on_track)."""
    cx, cy = (float(v) for v in projection.to_pixels(*grid.center(*cell)))
    x, y = round(cx), round(cy)
    placed: list[tuple[int, int, str, float, bool]] = []
    for side, kind in enumerate(kinds):
        if kind is None:
            continue
        ax, ay = FILLER_ANCHORS[side]
        if kind in BARE_GROUND:
            placed.append((x + ax, y + ay, f"filler_{kind}_{side}", cy - GROUND_FIRST, True))
            continue
        under = not on_track.isdisjoint((side, (side + 1) % CELL_SPACE))
        placed.append((x + ax, y + ay, f"filler_{kind}_{side}_ground", cy - GROUND_FIRST, under))
        placed.append((x + ax, y + ay, f"filler_{kind}_{side}", cy, under))
    placed += [(x, y, name, cy - GROUND_FIRST / 2, True) for name in filler_kerbs(kinds)]
    return [
        (px, py, sheet.index(name), depth, cx, cy, under) for px, py, name, depth, under in placed
    ]


# How far up a tree its crown is widest, as a share of its height.
CROWN_WIDEST = 0.6
# Which trees stand round a camp in the woods, by the biome it stands in.
CAMP_TREE_KINDS = {Biome.TAIGA: "pine", Biome.TUNDRA: "pine", Biome.SAVANNA: "acacia"}


def _farm_bushes(
    constructions: Constructions, projection: PixelProjection, sheet: SpriteSheet
) -> tuple[IntArray, IntArray, IntArray, FloatArray, tuple[FloatArray, FloatArray]]:
    """The bushes standing by the farmstead of every farm of a crop (FARM_BUSHES), each a hawthorn
    or a hazel picked by chance: where each stands in art pixels, its sprite, how far down the
    picture its cell's middle lies and the point whose ground it is raised with, that middle, as
    the farmstead is."""
    grid = constructions.tile_map.grid
    farms = [
        built.cell
        for built in constructions
        if isinstance(built, Building) and built.kind in CROP_KINDS
    ]
    rows, cols = np.array(farms, dtype=np.int64).reshape(-1, 2).T
    middle_x, middle_y = (
        np.asarray(at, dtype=np.float64) for at in projection.to_pixels(*grid.center(rows, cols))
    )
    looks = np.array([*sheet.variants("hawthorn"), *sheet.variants("hazel")], dtype=np.int64)
    xs, ys, names = [], [], []
    for k, (across, down) in enumerate(FARM_BUSHES):
        xs.append(middle_x + across)
        ys.append(middle_y + down)
        names.append(looks[(hash01(rows, cols, k, 21) * len(looks)).astype(np.int64)])
    level = (np.tile(middle_x, len(FARM_BUSHES)), np.tile(middle_y, len(FARM_BUSHES)))
    return (
        np.rint(np.concatenate(xs)).astype(np.int64),
        np.rint(np.concatenate(ys)).astype(np.int64),
        np.concatenate(names),
        level[1],
        level,
    )


def _camp_trees(
    constructions: Constructions,
    projection: PixelProjection,
    sheet: SpriteSheet,
    biomes: IntArray,
    built: BoolGrid,
    at: tuple[IntArray, IntArray],
    sprites: IntArray,
) -> tuple[IntArray, IntArray, IntArray, FloatArray]:
    """The trees standing round each camp in the woods (IN_THE_WOODS) inside its clearing
    (railroads.ui.pixel.ground.Ground.clearings), CAMP_TREES of them on a ring between the shares
    CAMP_TREE_RING of its reach, leaving the front of the camp open (CAMP_TREE_GAP), but for those
    that would stand in water or hide what else is built in the cells round it or in its own
    (_clear_of_others). Where each stands in art pixels, its sprite, and how far down the picture
    its cell's middle lies."""
    grid = constructions.tile_map.grid
    camps = np.isin(sprites, [i for kind in IN_THE_WOODS for i in pictures_of(sheet, kind)])
    camp_x, camp_y, camp_looks = at[0][camps], at[1][camps], sprites[camps]
    reach = (
        np.maximum(YARD_LEAST, sheet.sizes[camp_looks, 0].astype(np.float64) * YARD_SHARE)
        * MILL_CLEARING
    )
    rows, cols = grid.cell_at(*projection.to_plane(camp_x, camp_y))
    rows = np.clip(np.asarray(rows, dtype=np.int64), 0, grid.rows - 1)
    cols = np.clip(np.asarray(cols, dtype=np.int64), 0, grid.cols - 1)
    kinds = [CAMP_TREE_KINDS.get(Biome(int(biome)), "leafy") for biome in biomes[rows, cols]]
    looks = {kind: np.array(sheet.variants(kind), dtype=np.int64) for kind in set(kinds)}
    many = np.array([len(looks[kind]) for kind in kinds], dtype=np.int64)[:, None]
    k = np.arange(CAMP_TREES)[None, :]
    here = (camp_x[:, None], camp_y[:, None])
    turn = 2 * math.pi * (k + hash01(*here, k, 11)) / CAMP_TREES
    low, high = CAMP_TREE_RING
    out = reach[:, None] * (low + (high - low) * hash01(*here, k, 12))
    keep = np.abs(np.remainder(turn - math.pi / 2 + math.pi, 2 * math.pi) - math.pi)
    keep = keep >= CAMP_TREE_GAP
    picks = (hash01(*here, k, 13) * many).astype(np.int64) % many
    looked = np.zeros(picks.shape, dtype=np.int64)
    for kind, variants in looks.items():
        mine = np.array([one == kind for one in kinds], dtype=bool)
        looked[mine] = variants[picks[mine]]
    tx = (here[0] + out * np.cos(turn))[keep].astype(np.float64)
    ty = (here[1] + CLEARING_DROP + out * np.sin(turn) * CLEARING_DEPTH)[keep].astype(np.float64)
    names = looked[keep]
    # A camp alone in its cell has it all to itself; in one it shares, its trees keep off the rest.
    own = np.array(
        [
            row * grid.cols + col if len(constructions.at((row, col))) == 1 else -1
            for row, col in zip(rows.tolist(), cols.tolist(), strict=True)
        ],
        dtype=np.int64,
    )
    own = np.broadcast_to(own[:, None], keep.shape)[keep]
    clear = _clear_of_others(constructions.tile_map, projection, sheet, built, (tx, ty, names), own)
    tx, ty, names = tx[clear], ty[clear], names[clear]
    rows, cols = grid.cell_at(*projection.to_plane(tx, ty))
    depth = projection.to_pixels(*grid.center(np.asarray(rows), np.asarray(cols)))[1]
    return (
        np.rint(tx).astype(np.int64),
        np.rint(ty).astype(np.int64),
        names,
        np.asarray(depth, dtype=np.float64),
    )


def _clear_of_others(
    tile_map: TileMap,
    projection: PixelProjection,
    sheet: SpriteSheet,
    built: BoolGrid,
    trees: tuple[FloatArray, FloatArray, IntArray],
    own: IntArray,
) -> BoolGrid:
    """Which of these trees, each by where it stands in art pixels and its sprite, stand on land
    and clear of every cell with something `built` in it but its `own`, given as that cell's place
    in the map laid out flat: their foot off the road along it and their crown not over what
    stands inside its fence (railroads.ui.pixel.art.fences.FENCE_INSET)."""
    grid = tile_map.grid
    x, y, looks = trees

    def others(at_x: FloatArray, at_y: FloatArray) -> BoolGrid:
        rows, cols = grid.cell_on_map(at_x, at_y)
        return built[rows, cols] & (rows * grid.cols + cols != own)

    foot_x, foot_y = projection.to_plane(x, y)
    clear = np.asarray(grid.contains(*grid.cell_at(foot_x, foot_y)))
    clear = clear & (tile_map.terrain[grid.cell_on_map(foot_x, foot_y)] == Terrain.LAND)
    for across, down in grid.edge_normals().tolist():
        clear &= ~others(foot_x + across * FENCE_INSET, foot_y + down * FENCE_INSET)
    left, tall = sheet.anchors[looks].T
    right = sheet.sizes[looks, 0] - left
    for across, share in ((0, 1.0), (-left, CROWN_WIDEST), (right, CROWN_WIDEST)):
        crown = projection.to_plane(x + across, y - tall * share)
        clear &= ~(others(*crown) & (grid.edge_distance(*crown) >= FENCE_INSET))
    return clear


def _inside_cells(
    grid: Grid,
    projection: PixelProjection,
    sheet: SpriteSheet,
    x: FloatArray,
    y: FloatArray,
    sprite: IntArray,
) -> tuple[FloatArray, FloatArray]:
    """Where in the picture buildings standing at (x, y) on the map are drawn so the foot of each
    stays inside its cell's railing (_feet, FOOT_REACH): moved no further than it must towards the
    middle of its cell, and all the way if even there it does not fit."""
    rows, cols = grid.cell_at(x, y)
    px, py = projection.to_pixels(x, y)
    cx, cy = projection.to_pixels(*grid.center(rows, cols))
    outward, reach = _cell_edges(grid, projection)
    reach = reach * FOOT_REACH
    unique, which = np.unique(sprite, return_inverse=True)
    feet = _feet(sheet, unique)[which]
    away = np.stack([px - cx, py - cy], axis=1)
    kept = np.zeros(len(px))
    for share in FIT_STEPS:
        points = feet + (away * share)[:, None, :]
        fits = (np.einsum("npj,ej->npe", points, outward) <= reach).all(axis=(1, 2))
        kept[fits] = share
    return cx + away[:, 0] * kept, cy + away[:, 1] * kept


def _cell_edges(grid: Grid, projection: PixelProjection) -> tuple[FloatArray, FloatArray]:
    """The edges of a cell in the picture: a unit vector out across each, and how far out from
    the cell's middle each lies along it, in pixels."""
    middle = np.array(projection.to_pixels(*grid.center(0, 0)))
    corners = np.array([projection.to_pixels(*c) for c in grid.corners(0, 0)]) - middle
    outward = np.roll(corners, -1, axis=0) - corners
    outward = np.stack([outward[:, 1], -outward[:, 0]], axis=1)
    outward /= np.linalg.norm(outward, axis=1, keepdims=True)
    outward *= np.sign(np.einsum("ij,ij->i", outward, corners))[:, None]
    return outward, np.einsum("ij,ij->i", outward, corners)


# A building standing in a cell: its sprite, where it stands, in pixels from the pixel nearest the
# cell's middle, and how many sixths of the cell it takes.
Standing = tuple[int, int, int, int]


def _off_track(
    constructions: Constructions,
    projection: PixelProjection,
    sheet: SpriteSheet,
    at: tuple[IntArray, IntArray],
    sprite: IntArray,
    first: int,
    cells: Sequence[tuple[Cell, int] | None],
) -> Steps[BoolGrid]:
    """Moves each building in or next to a cell with track to where it hides as little of the
    track as it can (_placed_off_track), changing where things stand in `at`; returns which still
    hide some they do not stand before, to be drawn under it. The buildings are everything from
    `first` on, and `cells` holds the cell of each with how many sixths of it it takes, None for
    one that stays where it is. Stations fill their cells, so no building shares one. A step ends
    after each PLACED_STEP cells whose buildings were placed again."""
    px, py = at
    under = np.zeros(len(px), dtype=bool)
    near = _track_near(constructions, projection)
    if not near:
        return under
    grid = constructions.tile_map.grid
    here: dict[Cell, list[int]] = {}
    sixths: dict[int, int] = {}
    for i, place in enumerate(cells, start=first):
        if place is not None and place[0] in near:
            here.setdefault(place[0], []).append(i)
            sixths[i] = place[1]
    known = _KNOWN.setdefault(constructions, {})
    if not here:
        return under
    # The pixel nearest each cell's middle, for all the cells at once.
    rows, cols = (np.array(axis, dtype=np.int64) for axis in zip(*here, strict=True))
    middle_x, middle_y = projection.to_pixels(*grid.center(rows, cols))
    origins = zip(
        np.rint(middle_x).astype(np.int64).tolist(),
        np.rint(middle_y).astype(np.int64).tolist(),
        strict=True,
    )
    looks = projection.matrix.tobytes()
    placing = 0
    for (cell, found), origin in zip(here.items(), origins, strict=True):
        wanted = tuple(
            (int(sprite[i]), int(px[i]) - origin[0], int(py[i]) - origin[1], sixths[i])
            for i in found
        )
        key = (id(sheet), looks, near[cell], wanted)
        entry = known.get(cell)
        if entry is None or entry[0] != key:
            placed = _placed_off_track(
                constructions.tile_map, projection, sheet, cell, near[cell], wanted
            )
            entry = known[cell] = (key, placed)
            placing += 1
            if placing % PLACED_STEP == 0:
                yield
        for i, (dx, dy, hiding) in zip(found, entry[1], strict=True):
            px[i], py[i] = origin[0] + dx, origin[1] + dy
            under[i] = hiding
    return under


# What _off_track worked out for each cell, for each Constructions, with what it was worked out
# from.
_KNOWN: weakref.WeakKeyDictionary[Constructions, dict[Cell, tuple]] = weakref.WeakKeyDictionary()


# The track near each cell (_track_near) for each Constructions, with the railway version it was
# found for.
_NEAR: KeptFor[Constructions, dict[Cell, tuple[Near, ...]]] = KeptFor(weak=True)


# A piece of track near a cell: whether it runs through a station, with its platform beside it,
# and how high over the ground it runs (TrackArt.rise_ends).
type Near = tuple[Track, bool, Rise]


def _track_near(
    constructions: Constructions, projection: PixelProjection
) -> dict[Cell, tuple[Near, ...]]:
    """The track drawn in or next to each cell (Near). Track in tunnels is out of sight and left
    out. Found again only once track or stations changed."""

    def near() -> dict[Cell, tuple[Near, ...]]:
        grid = constructions.tile_map.grid
        art = TrackArt(constructions.tile_map, constructions, projection)
        pieces = [
            (piece, False, art.rise_ends(piece))
            for piece in constructions.track()
            if piece.bed != TrackBed.TUNNEL
        ]
        pieces += [
            (
                Track(cell, constructions.station_ends(cell), station_width(constructions, cell)),
                True,
                Rise(0.0, 0.0),
            )
            for cell in constructions.every_station_cell()
        ]
        found: dict[Cell, list[Near]] = {}
        for each in pieces:
            for cell in (each[0].cell, *grid.neighbours(*each[0].cell)):
                found.setdefault(cell, []).append(each)
        return {cell: tuple(each) for cell, each in found.items()}

    return _NEAR.get(constructions, constructions.railway_version, near)


def _under_raised(
    constructions: Constructions,
    projection: PixelProjection,
    sheet: SpriteSheet,
    at: tuple[IntArray, IntArray],
    sprite: IntArray,
) -> BoolGrid:
    """Which of the things standing where `at` holds are drawn under track raised over the
    ground round them, on a bridge or the embankment up to it: what hides any of that track
    without standing before it, and what stands behind it and reaches up into the embankment or
    bridge carrying it, which hides its foot rather than it stand on them (_track_masks)."""
    px, py = at
    under = np.zeros(len(px), dtype=bool)
    raised = {
        cell: kept
        for cell, near in _track_near(constructions, projection).items()
        if (kept := tuple(each for each in near if each[2].first or each[2].second))
    }
    if not raised or not len(px):
        return under
    grid = constructions.tile_map.grid
    rows, cols = grid.cell_at(*projection.to_plane(px, py))
    rows, cols = np.asarray(rows), np.asarray(cols)
    raised_rows, raised_cols = np.array(list(raised), dtype=np.int64).T
    on_raised = np.flatnonzero(
        np.isin(rows * grid.cols + cols, raised_rows * grid.cols + raised_cols)
        & (cols >= 0)
        & (cols < grid.cols)
    )
    standing: dict[Cell, list[int]] = {}
    for i, row, col in zip(
        on_raised.tolist(), rows[on_raised].tolist(), cols[on_raised].tolist(), strict=True
    ):
        standing.setdefault((row, col), []).append(i)
    corners = np.array([projection.to_pixels(*c) for c in grid.corners(0, 0)])
    half = int(np.ceil(np.ptp(corners, axis=0).max())) + int(sheet.sizes.max()) + 1
    looks = (id(sheet), projection.matrix.tobytes(), projection.origin)
    if len(_UNDER_RAISED) > UNDER_RAISED_KEPT:
        _UNDER_RAISED.clear()
    for cell, pieces in raised.items():
        found = standing.get(cell)
        if not found:
            continue
        cx, cy = (int(np.rint(v)) for v in projection.to_pixels(*grid.center(*cell)))
        wanted = tuple((int(sprite[i]), int(px[i]) - cx, int(py[i]) - cy) for i in found)
        key = (looks, cell, pieces, wanted)
        hiding = _UNDER_RAISED.get(key)
        if hiding is None:
            rails, body, behind = _track_masks(grid, projection, cell, pieces, half)
            hiding = _UNDER_RAISED[key] = [
                (
                    _covered(rails, mask, anchor, half, dx, dy) > 0
                    and not all(
                        _is_before(grid, projection, near, (cx + dx, cy + dy)) for near in pieces
                    )
                )
                or (
                    behind[half + dy, half + dx] > 0
                    and _covered(body, mask, anchor, half, dx, dy) > 0
                )
                for index, dx, dy in wanted
                for mask in [(sheet.pixels[index][..., 3] > 0).astype(np.float32)]
                for anchor in [sheet.anchors[index]]
            ]
        under[found] = hiding
    return under


# Which of the things standing in a cell under raised track _under_raised found hide it, by the
# look of the map, the cell, its raised track and where each thing stands, for up to
# UNDER_RAISED_KEPT cells.
_UNDER_RAISED: dict[tuple, list[bool]] = {}
UNDER_RAISED_KEPT = 20_000


def _placed_off_track(
    tile_map: TileMap,
    projection: PixelProjection,
    sheet: SpriteSheet,
    cell: Cell,
    pieces: tuple[Near, ...],
    wanted: tuple[Standing, ...],
) -> list[tuple[int, int, bool]]:
    """Where each building wanted where it is in a cell near track stands, in pixels from the
    pixel nearest the cell's middle, and whether it is drawn under the track. One clear of the
    track where it is stays there; the others, biggest first, stand where hiding the track,
    reaching out of the cell, crowding the others in it and moving cost least (HIDE_COST and the
    rest), of the spots it may stand on: its anchor inside the cell and further in from the shore
    (_room), inside the sixths it takes (_in_sixths), on the same side of the track through the
    cell as where it was wanted (_on_side), its foot no further out of the cell than the kerb of
    the road round it (OUT_MOST) or than where it was wanted, and not crowded (CROWD_MOST). One
    that still hides track it does not stand before there is drawn under it, unless it stands
    before all the track it hides where it was wanted, as a skyscraper rising high before the
    track behind it: then it stays there, and hides it."""
    grid = tile_map.grid
    cx, cy = projection.to_pixels(*grid.center(*cell))
    middle = np.array([cx - np.rint(cx), cy - np.rint(cy)])
    outward, reach = _room(tile_map, projection, cell)
    corners = np.array([projection.to_pixels(*c) for c in grid.corners(0, 0)])
    sx, sy = np.ceil(np.ptp(corners, axis=0) / 2).astype(int).tolist()
    half = 2 * max(sx, sy) + int(sheet.sizes.max()) + 1
    bare, body, _ = _track_masks(grid, projection, cell, pieces, half)
    track = _wider(np.maximum(bare, body), TRACK_MARGIN)
    crowded = np.zeros_like(track)
    masks = {
        index: (sheet.pixels[index][..., 3] > HIDING_ALPHA).astype(np.float32)
        for index, *_ in wanted
    }
    offsets = np.stack(np.meshgrid(np.arange(-sx, sx + 1), np.arange(-sy, sy + 1)), axis=-1)
    inside = ((offsets - middle) @ outward.T <= reach).all(axis=-1)
    through = [near for near in pieces if near[0].cell == cell]

    def drawn_under(mask: FloatArray, anchor: IntArray, x: int, y: int) -> bool:
        """Whether a sprite standing at `x`, `y` hides track it does not stand before."""
        if _covered(bare, mask, anchor, half, x, y) == 0:
            return False
        at = float(np.rint(cx) + x), float(np.rint(cy) + y)
        beside = tuple(near for near in pieces if not _is_before(grid, projection, near, at))
        rest = _track_masks(grid, projection, cell, beside, half)[0]
        return _covered(rest, mask, anchor, half, x, y) > 0

    placed: list[tuple[int, int, bool] | None] = [None] * len(wanted)
    order = []
    for n, (index, dx, dy, _) in enumerate(wanted):
        if _covered(track, masks[index], sheet.anchors[index], half, dx, dy) == 0:
            placed[n] = (dx, dy, False)
            _stamp(crowded, masks[index], sheet.anchors[index], half, dx, dy)
        else:
            order.append(n)
    order.sort(key=lambda n: -masks[wanted[n][0]].sum())
    feet = _feet(sheet, np.array([wanted[n][0] for n in order], dtype=np.int64))
    for n, foot in zip(order, feet, strict=True):
        index, dx, dy, sixths = wanted[n]
        mask, anchor = masks[index], sheet.anchors[index]
        hidden = _covering(track, mask, anchor, half, (sx, sy))
        crowding = _covering(crowded, mask, anchor, half, (sx, sy))
        # What stands on the ground at its ends and at its front stands on as much of it at its
        # back, which its walls hide.
        ground = np.concatenate([foot, -foot]) - middle
        out = ((offsets[:, :, None, :] + ground) @ outward.T).max(axis=2)
        own = ((ground + (dx, dy)) @ outward.T).max(axis=0)
        moved = np.hypot(offsets[..., 0] - dx, offsets[..., 1] - dy)
        cost = HIDE_COST * hidden + CROWD_COST * crowding + MOVE_COST * moved
        cost += OUT_COST * np.clip(out - reach * FOOT_REACH, 0, None).sum(axis=-1)
        free = inside & (out <= np.maximum(own, reach * OUT_MOST) + 1e-6).all(axis=-1)
        free &= crowding <= CROWD_MOST * mask.sum()
        free &= _in_sixths(offsets - middle, np.array([dx, dy]) - middle, sixths)
        for near in through:
            free &= _on_side(grid, projection, near, (cx, cy), offsets, (dx, dy))
        x, y = _cheapest(offsets, np.where(free, cost, np.inf)) or (dx, dy)
        under = drawn_under(mask, anchor, x, y)
        if under and not drawn_under(mask, anchor, dx, dy):
            x, y, under = dx, dy, False
        placed[n] = (x, y, under)
        _stamp(crowded, mask, anchor, half, x, y)
    return [spot for spot in placed if spot is not None]


def _in_sixths(spots: FloatArray, at: FloatArray, sixths: int) -> BoolGrid:
    """Which of these spots, in pixels from a cell's middle on the picture, lie inside the sixths
    of the cell a building taking `sixths` of them takes, as measured on the ground: no further
    round from the way it was wanted at `at` than half of them reach."""
    if sixths >= CELL_SPACE or not at.any():
        return np.ones(spots.shape[:-1], dtype=bool)
    ground = spots / (1.0, TILT)
    way = at / (1.0, TILT)
    turned = ground @ way / np.maximum(np.hypot(ground[..., 0], ground[..., 1]), 1e-9)
    return turned >= math.cos(math.pi * sixths / CELL_SPACE) * float(np.hypot(*way)) - 1e-6


def _wider(mask: FloatArray, by: int) -> FloatArray:
    """The mask with every pixel up to `by` beside what it marks marked too."""
    for _ in range(by):
        wider = mask.copy()
        np.maximum(wider[1:], mask[:-1], out=wider[1:])
        np.maximum(wider[:-1], mask[1:], out=wider[:-1])
        np.maximum(wider[:, 1:], mask[:, :-1], out=wider[:, 1:])
        np.maximum(wider[:, :-1], mask[:, 1:], out=wider[:, :-1])
        mask = wider
    return mask


def _cheapest(offsets: IntArray, cost: FloatArray) -> tuple[int, int] | None:
    """Which of these spots costs least; None where all of them cost without end."""
    best = np.unravel_index(np.argmin(cost), cost.shape)
    return None if np.isinf(cost[best]) else (int(offsets[best][0]), int(offsets[best][1]))


def _is_before(grid: Grid, projection: PixelProjection, near: Near, at: Point) -> bool:
    """Whether what stands at an art pixel stands before a piece of track (stands_before)."""
    piece, station, _ = near
    x, y = projection.to_pixels(*_piece_line(grid, projection, piece, station))
    spot = np.array([at[0]]), np.array([at[1]])
    return bool(stands_before((x[:-1], y[:-1]), (x[1:], y[1:]), *spot)[0])


def _on_side(
    grid: Grid,
    projection: PixelProjection,
    near: Near,
    middle: Point,
    offsets: IntArray,
    at: tuple[int, int],
) -> BoolGrid:
    """Which of these spots lie on the same side of a piece of track as `at`, all in pixels from
    the pixel nearest `middle`: what stands beside track never changes sides."""
    piece, station, _ = near
    x, y = projection.to_pixels(*_piece_line(grid, projection, piece, station))
    x, y = x - np.rint(middle[0]), y - np.rint(middle[1])
    spots = np.concatenate([offsets.reshape(-1, 2), [at]]).astype(np.float64)
    starts, ends = (x[:-1], y[:-1]), (x[1:], y[1:])
    nearest, _ = _nearest_stretch(starts, ends, spots[:, 0], spots[:, 1])
    dx, dy = np.diff(x)[nearest], np.diff(y)[nearest]
    side = np.sign(dx * (spots[:, 1] - y[nearest]) - dy * (spots[:, 0] - x[nearest]))
    return (side[:-1] * side[-1] >= 0).reshape(offsets.shape[:2])


def _piece_line(grid: Grid, projection: PixelProjection, piece: Track, station: bool) -> FloatArray:
    """The middle of a piece of track through its cell, or through a station, as the map draws
    it: a row of x and a row of y in the plane."""
    side = _track_side(grid, piece, station) * PIXEL_CELL_WIDTH
    return np.array(centre_line(grid, grid.track_steps(), projection.matrix, piece, side)).T


def _track_side(grid: Grid, piece: Track, station: bool) -> float:
    """How far out from its middle a piece of track reaches, in cells: as wide as its bank or a
    bridge's deck, with both tracks of double track and a station's platform."""
    wide = BRIDGE_WIDTH if piece.bed == TrackBed.BRIDGE else BANK
    side = wide / 2 * TRACK_SIZE + bend_spread(piece, grid, station)
    return side + (PLATFORM_WIDTH if station else 0.0)


def _room(
    tile_map: TileMap, projection: PixelProjection, cell: Cell
) -> tuple[FloatArray, FloatArray]:
    """The edges of a cell in the picture as _cell_edges finds them, with how far out towards
    each a building may stand: to the edge, or SHORE_SHARE of the way where water lies beyond
    it, as the shore winds into the cell."""
    grid = tile_map.grid
    outward, reach = _cell_edges(grid, projection)
    cx, cy = projection.to_pixels(*grid.center(*cell))
    for row, col in grid.neighbours(*cell):
        if tile_map.terrain[row, col] != Terrain.LAND:
            nx, ny = projection.to_pixels(*grid.center(row, col))
            reach[np.argmax(outward @ [nx - cx, ny - cy])] *= SHORE_SHARE
    return outward, reach


def _track_masks(
    grid: Grid,
    projection: PixelProjection,
    cell: Cell,
    pieces: tuple[Near, ...],
    half: int,
) -> tuple[FloatArray, FloatArray, FloatArray]:
    """Where the track lies round a cell in the picture, over 2 * `half` pixels each way with the
    pixel nearest the cell's middle at (`half`, `half`), each as 1 where it does and 0
    elsewhere: the track itself, as far out over the ground as its bank, both tracks of double
    track, a bridge's deck or a station's platform reach (_track_side), at the height it runs at;
    where it runs raised, on a bridge or an embankment, what carries it, from the ground up to its
    deck and a steel bridge's truss over it; and the ground under that and behind it, which it
    hides."""
    cx, cy = projection.to_pixels(*grid.center(*cell))
    left, top = np.rint(cx) - half + 0.5, np.rint(cy) - half + 0.5
    images = [Image.new("L", (2 * half, 2 * half)) for _ in range(3)]
    rails, body, behind = (ImageDraw.Draw(image) for image in images)
    for piece, station, rise in pieces:
        side = _track_side(grid, piece, station) * PIXEL_CELL_WIDTH
        line = _piece_line(grid, projection, piece, station)
        x, y = projection.to_pixels(*line)
        ground = list(zip((x - left).tolist(), (y - top).tolist(), strict=True))
        if not rise.first and not rise.second:
            rails.polygon(strip_along(ground, side), fill=255)
            continue
        along = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(line)))])
        up = [rise.at(share) for share in (along / (along[-1] or 1.0)).tolist()]
        rails.polygon(strip_along(ground, side, up), fill=255)
        if piece.bed == TrackBed.BRIDGE and piece.bridge == Bridge.STEEL:
            up = [lift + TRUSS_MIDDLE for lift in up]
        over = [(px, py - lift) for (px, py), lift in zip(ground, up, strict=True)]
        foot = strip_along(ground, side + BANK_SLOPE * max(up))
        for shape in (ground + over[::-1], strip_along(ground, side, up), foot):
            body.polygon(shape, fill=255)
        far = [(px, py - 2 * half) for px, py in ground]
        for edge in (foot[: len(ground)], foot[: len(ground) - 1 : -1]):
            behind.polygon(edge + far[::-1], fill=255)
    masks = [(np.asarray(image) > 0).astype(np.float32) for image in images]
    return masks[0], masks[1], masks[2]


def _place(
    area: FloatArray, mask: FloatArray, anchor: IntArray, half: int, dx: int, dy: int
) -> tuple[slice, slice] | None:
    """The part of `area` a sprite's mask lies over with its anchor `dx`, `dy` from the middle;
    None if it reaches past the area."""
    top, left = half + dy - int(anchor[1]), half + dx - int(anchor[0])
    bottom, right = top + mask.shape[0], left + mask.shape[1]
    if top < 0 or left < 0 or bottom > area.shape[0] or right > area.shape[1]:
        return None
    return slice(top, bottom), slice(left, right)


def _covered(
    area: FloatArray, mask: FloatArray, anchor: IntArray, half: int, dx: int, dy: int
) -> float:
    """How much of `area` a sprite's mask covers with its anchor `dx`, `dy` from the middle; all
    of it, as far as anything goes, if the sprite reaches past it."""
    part = _place(area, mask, anchor, half, dx, dy)
    return math.inf if part is None else float((area[part] * mask).sum())


def _stamp(
    area: FloatArray, mask: FloatArray, anchor: IntArray, half: int, dx: int, dy: int
) -> None:
    part = _place(area, mask, anchor, half, dx, dy)
    if part is not None:
        area[part] += mask


def _covering(
    area: FloatArray, mask: FloatArray, anchor: IntArray, half: int, span: tuple[int, int]
) -> FloatArray:
    """How much of `area` a sprite's mask covers with its anchor at each pixel up to `span`
    across and down from the middle, as a (2 * down + 1, 2 * across + 1) array."""
    (sx, sy), (h, w) = span, mask.shape
    top, left = half - sy - int(anchor[1]), half - sx - int(anchor[0])
    region = area[top : top + 2 * sy + h, left : left + 2 * sx + w]
    windows = np.lib.stride_tricks.sliding_window_view(region, (h, w))
    return np.einsum("ijkl,kl->ij", windows, mask)


def _feet(sheet: SpriteSheet, sprites: IntArray) -> FloatArray:
    """Where each sprite meets the ground at its left and right ends and at its lowest, in
    pixels from its anchor: of the columns of pixels reaching down to within GROUND_REACH of the
    anchor, so smoke and chimneys do not count."""
    feet = np.zeros((len(sprites), 3, 2))
    for i, index in enumerate(sprites.tolist()):
        painted = sheet.pixels[index][..., 3] > FOOT_ALPHA
        lowest = painted.shape[0] - 1 - np.argmax(painted[::-1], axis=0)
        reaching = painted.any(axis=0) & (lowest >= sheet.anchors[index][1] - GROUND_REACH)
        columns = np.flatnonzero(reaching)
        if not columns.size:
            continue
        bottom = columns[np.argmax(lowest[columns])]
        feet[i] = [
            (column, lowest[column]) for column in (columns[0], columns[-1], bottom)
        ] - sheet.anchors[index]
    return feet


def _shown_level(constructions: Constructions, levels: Mapping[Cell, int], cell: Cell) -> int:
    """The level a station looks, one below its station's for an added platform."""
    main = constructions.main_station(cell) or cell
    return max(1, min(levels.get(main, 1), len(LOOKS)) - (main != cell))


def _stations(
    constructions: Constructions,
    projection: PixelProjection,
    sheet: SpriteSheet,
    levels: Mapping[Cell, int],
) -> tuple[FloatArray, FloatArray, IntArray, FloatArray, tuple[FloatArray, FloatArray]]:
    """What every station and added platform is made of, in its look (station_look), an added
    platform's a level below its station's: its platform and yard, lying on the ground, what
    stands on them, and what reaches over its track with the shadow that casts. Where exactly each
    is drawn from in art pixels (railroads.ui.pixel.track_art.station_spot), its sprite, how far
    down the picture the middle of its cell lies, less half GROUND_FIRST for the platform, and
    where that middle is, which the ground is lifted by under all of them."""
    grid = constructions.tile_map.grid
    placed: list[tuple[float, float, int, float, float, float]] = []
    for cell in constructions.every_station_cell():
        look = station_look(cell, _shown_level(constructions, levels, cell))
        line = station_line(constructions, projection, cell)
        cx, cy = (float(v) for v in grid.center(*cell))
        dx, dy = station_spot(constructions, projection, cell)
        x, y = (float(v) for v in projection.to_pixels(cx + dx, cy + dy))
        middle_x, middle_y = (float(v) for v in projection.to_pixels(cx, cy))
        pieces = [(station_ground(look, line), GROUND_FIRST / 2)]
        tracks = int(station_width(constructions, cell))
        if look.over is not None:
            pieces.append((station_shade(look, line, tracks), 0.0))
        pieces.append((station_sprite(look, line), 0.0))
        if look.over is not None:
            pieces.append((station_over(look, line, tracks), 0.0))
        placed += [
            (x, y, sheet.index(name), middle_y - first, middle_x, middle_y)
            for name, first in pieces
        ]
    x, y, sprite, depth, level_x, level_y = np.array(placed, dtype=np.float64).reshape(-1, 6).T
    return x, y, sprite.astype(np.int64), depth, (level_x, level_y)


def _jitter(
    grid: Grid, rows: IntArray, cols: IntArray, k: int, spread: float = TREE_SPREAD
) -> tuple[FloatArray, FloatArray]:
    cx, cy = grid.center(rows, cols)
    dx = (hash01(rows, cols, k, 4) - 0.5) * 2 * spread
    dy = (hash01(rows, cols, k, 5) - 0.5) * 2 * spread
    return np.asarray(cx + dx, dtype=np.float64), np.asarray(cy + dy, dtype=np.float64)


def farmstead_feet(sheet: SpriteSheet) -> dict[Grown, Foot]:
    """The ground the farmstead of each kind of field stands on, as its sprite shows it, where it is
    hot and where it is not."""
    return {
        (kind, mild): Foot.of(sheet, sheet.index(building_sprite(kind, mild)))
        for kind in FIELD_KINDS
        for mild in (False, True)
    }


def _off_rivers(
    tile_map: TileMap, sheet: SpriteSheet, spots: BuildingSpots
) -> dict[int, tuple[float, float]]:
    """How far each farmstead among the spots that a minor river would run through is moved off it
    (farmsteads.moved), in cells, by its place among them."""
    kinds = np.array([kind in FIELD_KINDS for kind in spots.kinds], dtype=bool)
    rows, cols = tile_map.grid.cell_at(spots.x, spots.y)
    crossed = kinds & (tile_map.stream[np.asarray(rows), np.asarray(cols)] > 0)
    found = np.flatnonzero(crossed).tolist()
    if not found:
        return {}
    feet = farmstead_feet(sheet)
    moves = {}
    for at in found:
        cell = int(rows[at]), int(cols[at])
        moves[at] = moved(tile_map, cell, feet[spots.kinds[at], is_mild(tile_map, cell)])
    return {at: move for at, move in moves.items() if move != STAYS}


def saucer_spots(constructions: Constructions) -> tuple[FloatArray, FloatArray]:
    """Where a flying saucer hovers over a maize field, at the open middle of each field that
    holds its surprise (railroads.ui.building_spots.EASTER_EGG_ODDS), in cells."""
    grid = constructions.tile_map.grid
    spots = []
    for plot in plots_of(constructions, FIELD_KINDS)[BuildingKind.MAIZE_FIELD]:
        if easter_egg(*plot.cell):
            cx, cy = grid.center(*plot.cell)
            dx, dy = field_middle(first_edge(*plot.cell))
            spots.append((float(cx) + dx, float(cy) + dy))
    x, y = np.array(spots, dtype=np.float64).reshape(-1, 2).T
    return x, y


def building_sprite(kind: BuildingKind, mild: bool) -> str:
    """The sprite of a kind of building with no looks to pick from, where it is hot or on `mild`
    land (MILD_SPRITES)."""
    return MILD_SPRITES.get(kind, BUILDING_SPRITES[kind]) if mild else BUILDING_SPRITES[kind]


def building_picture(
    sheet: SpriteSheet,
    kind: BuildingKind,
    look: int,
    layout: str | None = None,
    mild: bool = False,
) -> int:
    """Which of the sheet's sprites a building of `kind` is drawn with: one of its kind's looks,
    picked by the number BuildingSpots gives it, or its one sprite, as it lies `layout` way on
    its half if it takes one (railroads.ui.pixel.art.layouts), or as it looks on `mild` land."""
    if kind in VARIED_SPRITES:
        looks = sheet.variants(VARIED_SPRITES[kind])
        return sheet.laid(looks[look % len(looks)], layout)
    return sheet.laid(sheet.index(building_sprite(kind, mild)), layout)


def lone_trees(sheet: SpriteSheet) -> list[int]:
    """The sprites of the trees that stand alone or round a camp (LONE_TREES)."""
    return [i for kind in LONE_TREES for i in sheet.variants(kind)]


def pictures_of(sheet: SpriteSheet, kind: BuildingKind) -> list[int]:
    """Every sprite a building of the kind is drawn with: its looks, or its one sprite and its
    pictures for each way it lies on its half (railroads.ui.pixel.art.layouts)."""
    if kind in VARIED_SPRITES:
        return sheet.variants(VARIED_SPRITES[kind])
    first = sheet.index(BUILDING_SPRITES[kind])
    return sorted({sheet.laid(first, layout) for layout in (None, *LAYOUT_TURNS)})


def owned_tops(
    constructions: Constructions, owners: Owners, sheet: SpriteSheet
) -> list[tuple[float, float, float]]:
    """Where every building the player controls stands, in cells, and how high its picture
    rises over that spot in the sheet's pixels: where the gold dollar over it hangs."""
    kinds = owners.kinds()
    tile_map, tops = constructions.tile_map, []
    for cell in owners.cells():
        owned = {kind for kind in kinds if owners.controls(cell, kind)}
        xs, ys, built, looks, layouts = cell_spots(constructions, cell, frozenset(FIELD_KINDS))
        for x, y, kind, look, layout in zip(xs, ys, built, looks, layouts, strict=True):
            if kind in owned:
                picture = building_picture(sheet, kind, look, layout, is_mild(tile_map, cell))
                if kind in FIELD_KINDS and tile_map.stream[cell]:
                    across, down = moved(tile_map, cell, Foot.of(sheet, picture))
                    x, y = x + across, y + down
                tops.append((x, y, float(sheet.anchors[picture][1])))
    return tops
