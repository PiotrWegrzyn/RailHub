"""The game's sprites, drawn pixel by pixel in code and packed into one sheet.

`tools/build_sprites.py` saves the sheet as a PNG with a JSON index next to it, so any sprite can
be repainted by hand afterwards; the game only ever reads the PNG. Sprites are drawn for a cell 32
pixels wide, seen from the fixed view angle, with light from the top left. Each one stands on an
anchor: the point that sits on the ground where the thing is.

Each family of sprites has its own module; the Painter they draw with is in painter, and pieces
several families share are in parts. This module lists them all (SPRITES) and packs the sheet.
"""

import hashlib
from collections.abc import Callable
from functools import cache, partial

import numpy as np
from PIL import Image

from railroads.sim.constructions import (
    BUILDING_RULES,
    CELL_SPACE,
    HALF_SPACE,
    MERGED,
    PORT_KINDS,
    BuildingKind,
)
from railroads.ui.pixel.art import (
    aircraft,
    appliances,
    arms_and_rails,
    breweries,
    cars,
    cement,
    chemical,
    craft_works,
    drink_works,
    electronics,
    fire_works,
    food_works,
    furniture,
    gas_works,
    grand_crafts,
    grand_fire,
    grand_food,
    grand_modern,
    machines,
    mega_carpet_saddle,
    mega_cellars,
    mega_clay,
    mega_dairy_tofu,
    mega_drinks,
    mega_fire,
    mega_food,
    mega_leather,
    mega_soy_factory,
    oil_refinery,
    paper,
    plastics,
    porcelain,
    printing,
    soy_and_miso,
    tank_works,
    textile,
    tofu_and_fish,
    toolmaking,
)
from railroads.ui.pixel.art.air_and_sushi import sushi_hut
from railroads.ui.pixel.art.aircraft import plane_factory
from railroads.ui.pixel.art.airfield import airport
from railroads.ui.pixel.art.appliances import appliance_factory
from railroads.ui.pixel.art.arms_and_rails import gun_factory, railway_works
from railroads.ui.pixel.art.asian_farms import rice_farm, soy_farm, tea_estate
from railroads.ui.pixel.art.bakeries import bakery, big_bakery, mega_bakery
from railroads.ui.pixel.art.beet_farm import beet_farm
from railroads.ui.pixel.art.cars import car_factory
from railroads.ui.pixel.art.cement import cement_works
from railroads.ui.pixel.art.chemical import chemical_works
from railroads.ui.pixel.art.churches import basilica, cathedral, church, st_peters
from railroads.ui.pixel.art.clocks_and_yard import clock_maker
from railroads.ui.pixel.art.coal_mines import COAL_MINES
from railroads.ui.pixel.art.cola import cola_bottler
from railroads.ui.pixel.art.collieries import (
    copper_mine,
    diamond_mine,
    gold_mine,
    iron_mine,
)
from railroads.ui.pixel.art.commerce import (
    car_dealer,
    jeweller,
)
from railroads.ui.pixel.art.cooperage import barrel_maker
from railroads.ui.pixel.art.craft_works import shoe_factory
from railroads.ui.pixel.art.crafts import (
    carpet_weaver,
    manor,
    potter,
    saddler,
    sausage_maker,
)
from railroads.ui.pixel.art.crops import CROP_SPRITES
from railroads.ui.pixel.art.deco_towers import city_hall, radiator_building
from railroads.ui.pixel.art.drylands import DRY_LAND
from railroads.ui.pixel.art.electronics import electronics_plant
from railroads.ui.pixel.art.estates import coffee_plantation, orchard, rubber_plantation
from railroads.ui.pixel.art.facilities import FACILITIES
from railroads.ui.pixel.art.factories import big_factory, factory
from railroads.ui.pixel.art.farm_lands import LAND_SPRITES, LANDS
from railroads.ui.pixel.art.fences import FENCES
from railroads.ui.pixel.art.fire_works import foundry, tile_works
from railroads.ui.pixel.art.fishery import FISHERIES
from railroads.ui.pixel.art.food_works import big_dairy, food_plant
from railroads.ui.pixel.art.fun_and_games import amusement_park, olympic_stadium
from railroads.ui.pixel.art.furniture import furniture_maker
from railroads.ui.pixel.art.furs_and_cocoa import cocoa_plantation, trapper
from railroads.ui.pixel.art.gas_works import gasworks
from railroads.ui.pixel.art.groves import GROVE_PLANTS
from railroads.ui.pixel.art.grown import grown
from railroads.ui.pixel.art.herds import mink_farm
from railroads.ui.pixel.art.homes import TOWERS, flats, house, skyscraper, tenement
from railroads.ui.pixel.art.homesteads import flax_farm, potato_farm, vineyard_farm
from railroads.ui.pixel.art.hop_farm import hop_farm
from railroads.ui.pixel.art.industry import (
    brickworks,
    distillery,
    glassworks,
    meat_factory,
    sake_brewery,
    sugar_refinery,
    tannery,
    winery,
    works,
)
from railroads.ui.pixel.art.layouts import HEX_TURN, LAYOUT_TURNS, laid_name
from railroads.ui.pixel.art.level_crossings import CROSSINGS
from railroads.ui.pixel.art.lit_scene import Scene, few_colours
from railroads.ui.pixel.art.luxury_crafts import crystal_glassworks, perfumery, sculptor
from railroads.ui.pixel.art.luxury_houses import chocolate_factory, fashion_house, piano_factory
from railroads.ui.pixel.art.machines import machine_works
from railroads.ui.pixel.art.maize_farm import flying_saucer, maize_field
from railroads.ui.pixel.art.meadows import MEADOW
from railroads.ui.pixel.art.mega_soy_factory import mega_factory
from railroads.ui.pixel.art.military import base, headquarters, outpost
from railroads.ui.pixel.art.mines import (
    clay_pit,
    limestone_quarry,
    logging_camp,
    salt_works,
    sand_pit,
)
from railroads.ui.pixel.art.mirror_palace import mega_mirror_maker
from railroads.ui.pixel.art.mirror_shop import mirror_maker
from railroads.ui.pixel.art.mirror_works import big_mirror_maker
from railroads.ui.pixel.art.nature import TREES, rocks, woods_tree
from railroads.ui.pixel.art.oil_field import oil_well
from railroads.ui.pixel.art.oil_refinery import refinery
from railroads.ui.pixel.art.painter import (
    FLAT_WALLS,
    ROOFS,
    TENEMENT_ROOFS,
    TENEMENT_WALLS,
    WALLS,
    Painter,
    Sprite,
    drawn_at,
    shade,
    turned_on_ground,
)
from railroads.ui.pixel.art.palace_and_spa import royal_palace, spa_resort
from railroads.ui.pixel.art.paper import paper_mill
from railroads.ui.pixel.art.parts import SCALE
from railroads.ui.pixel.art.plantations import (
    banana_farm,
    cotton_farm,
    date_oasis,
    orange_finca,
)
from railroads.ui.pixel.art.plastics import plastics_works
from railroads.ui.pixel.art.plot_grounds import PLOT_GROUNDS
from railroads.ui.pixel.art.plot_things import PLOT_SPRITES
from railroads.ui.pixel.art.plot_trees import PLOT_TREES
from railroads.ui.pixel.art.porcelain import porcelain_works
from railroads.ui.pixel.art.ports import PORTS
from railroads.ui.pixel.art.power_plants import diesel_power_plant, gas_power_plant, power_plant
from railroads.ui.pixel.art.printing import printing_works
from railroads.ui.pixel.art.provisions import dairy
from railroads.ui.pixel.art.salt_and_fair import salt_cathedral, worlds_fair
from railroads.ui.pixel.art.sawmills import sawmill
from railroads.ui.pixel.art.sericulture import silk_farm
from railroads.ui.pixel.art.shipyards import shipyard
from railroads.ui.pixel.art.showpieces import big_clock_maker, mega_clock_maker
from railroads.ui.pixel.art.silver_and_mint import mint, silver_mine
from railroads.ui.pixel.art.slim_towers import broad_street, fifth_avenue, park_avenue, rose_hill
from railroads.ui.pixel.art.small_holdings import beekeeper, incense_grove
from railroads.ui.pixel.art.soy_and_miso import miso_maker, soy_sauce_brewery
from railroads.ui.pixel.art.space_and_pear import pear_hq, space_center
from railroads.ui.pixel.art.stations import STATIONS
from railroads.ui.pixel.art.steelworks import big_steel_mill, steel_mill
from railroads.ui.pixel.art.street_life import STREET_LIFE
from railroads.ui.pixel.art.studio_and_giga import film_studio, gigafactory
from railroads.ui.pixel.art.sugar_estate import sugar_estate
from railroads.ui.pixel.art.tank_works import tank_factory
from railroads.ui.pixel.art.textile import textile_mill
from railroads.ui.pixel.art.theatre import theatre
from railroads.ui.pixel.art.tofu_and_fish import fish_dryer, tofu_maker
from railroads.ui.pixel.art.toolmaking import tool_works
from railroads.ui.pixel.art.tower_parts import tower
from railroads.ui.pixel.art.town_services import hospital, hotel, tavern
from railroads.ui.pixel.art.wheat_farm import wheat_farm
from railroads.ui.pixel.ground_palette import GROWN_FROM_LAND

__all__ = [
    "SPRITES",
    "Painter",
    "Sprite",
    "draw_sheet",
    "draw_sheets",
    "drawn_at",
    "fine_sprite",
    "shade",
    "shrunk_from",
]

# Every building, a works as much as a house, is drawn at one scale, the houses': a metre is as
# long in every one of them (railroads.ui.pixel.art.parts.METRE), so a barn stands a touch bigger
# than a house and a works bigger than a tenement because they are, never because they are drawn
# bigger. A works that would not fit its cell at it is drawn smaller (MOST_WIDTH).
#
# The trees of the woods and those standing alone are drawn in art pixels
# (railroads.ui.pixel.art.nature.TREES).
TREE_SCALES = {f"{kind}_": 1.0 for kind in TREES}

HOMES = ("house", "tenement", "flats", "skyscraper")

# What stands on the map at the scale of the buildings but is not one.
AT_HOUSE_SCALE = ("flying_saucer", *FENCES)

# Ports, fisheries, stations, the oil well, the mirror works of every size and the farmsteads of
# wheat, sugar and hops are lit models in the map's own metres (railroads.ui.pixel.art.lit_scene),
# which are the houses' already.
MIRROR_WORKS = {
    "mirror_maker",
    "mega_mirror_maker",
    *(laid_name("big_mirror_maker", way) for way in LAYOUT_TURNS),
}
LIT_FARMS: dict[str, Callable[[], Sprite]] = {
    "farm": wheat_farm,
    "sugar": sugar_estate,
    "sugar_beet": beet_farm,
    "hop_garden": hop_farm,
}
REFINERIES = {"refinery", "big_refinery", "mega_refinery"}
BREWERIES = {
    "brewery",
    "mega_brewery",
    *(laid_name("big_brewery", way) for way in LAYOUT_TURNS),
}
# The slender skyscrapers, built as lit models, and every look of a skyscraper: these among the
# painted ones, after the modern blocks and before the famous towers of glass.
SLENDER: tuple[Callable[[Scene], None], ...] = (
    fifth_avenue,
    park_avenue,
    rose_hill,
    broad_street,
    radiator_building,
    city_hall,
)
BLOCKS = 4
SKYSCRAPERS: tuple[Callable[[], Sprite], ...] = (
    *(partial(skyscraper, look) for look in range(BLOCKS)),
    *(partial(tower, build) for build in SLENDER),
    *(partial(skyscraper, look) for look in range(BLOCKS, len(TOWERS))),
)
LIT = frozenset(
    {
        *PORTS,
        *FISHERIES,
        *STATIONS,
        "oil_well",
        *MIRROR_WORKS,
        *LIT_FARMS,
        *REFINERIES,
        *BREWERIES,
        *(laid_name(mine, way) for mine in COAL_MINES for way in LAYOUT_TURNS),
        *STREET_LIFE,
        *CROSSINGS,
        *PLOT_SPRITES,
        *PLOT_GROUNDS,
        *(f"skyscraper_{BLOCKS + i}" for i in range(len(SLENDER))),
    }
)
LIT_SCALE = 1.0

SPRITES: dict[str, Callable[[], Sprite]] = {
    **{
        f"{kind}_{look}": (lambda kind=kind, look=look: woods_tree(kind, look))
        for kind, looks in TREES.items()
        for look in range(len(looks))
    },
    "rocks": rocks,
    **{f"house_{i}": (lambda i=i: house(WALLS[i], ROOFS[i], i)) for i in range(len(WALLS))},
    **{
        f"tenement_{i}": (lambda i=i: tenement(TENEMENT_WALLS[i], TENEMENT_ROOFS[i], i))
        for i in range(len(TENEMENT_WALLS))
    },
    **{f"flats_{i}": (lambda i=i: flats(FLAT_WALLS[i], i)) for i in range(len(FLAT_WALLS))},
    **{f"skyscraper_{i}": draw for i, draw in enumerate(SKYSCRAPERS)},
    "factory": factory,
    "big_factory": big_factory,
    "mega_factory": mega_factory,
    **COAL_MINES,
    "logging_camp": logging_camp,
    "sawmill": sawmill,
    "orchard": orchard,
    "iron_mine": iron_mine,
    "copper_mine": copper_mine,
    "gold_mine": gold_mine,
    "silver_mine": silver_mine,
    "mint": mint,
    "sculptor": sculptor,
    "crystal_glassworks": crystal_glassworks,
    "piano_factory": piano_factory,
    "fashion_house": fashion_house,
    "trapper": trapper,
    "mink_farm": mink_farm,
    "silk_farm": silk_farm,
    "cocoa_plantation": cocoa_plantation,
    "perfumery": perfumery,
    "chocolate_factory": chocolate_factory,
    "diamond_mine": diamond_mine,
    "oil_well": oil_well,
    "salt_works": salt_works,
    **FISHERIES,
    "sheep_farm": LANDS[BuildingKind.SHEEP_FARM].farm,
    "cotton_field": cotton_farm,
    "vineyard": vineyard_farm,
    "coffee_plantation": coffee_plantation,
    "rubber_plantation": rubber_plantation,
    "textile_mill": textile_mill,
    "furniture_maker": furniture_maker,
    "tool_works": tool_works,
    "winery": winery,
    "refinery": refinery,
    "chemical_works": chemical_works,
    "nitrogen_works": lambda: works((210, 190, 146), (140, 124, 92), (238, 232, 214), 1),
    "electronics_plant": electronics_plant,
    "car_factory": car_factory,
    "car_dealer": car_dealer,
    "jeweller": jeweller,
    "orange_farm": orange_finca,
    "outpost": outpost,
    "base": base,
    "headquarters": headquarters,
    "airport": airport,
    "barrel_maker": barrel_maker,
    "beekeeper": beekeeper,
    "incense_grove": incense_grove,
    "church": church,
    "basilica": basilica,
    "cathedral": cathedral,
    "st_peters": st_peters,
    "gun_factory": gun_factory,
    "tank_factory": tank_factory,
    "plane_factory": plane_factory,
    "date_palms": date_oasis,
    "bananas": banana_farm,
    **LIT_FARMS,
    "food_plant": food_plant,
    "bakery": bakery,
    "big_bakery": big_bakery,
    "mega_bakery": mega_bakery,
    "gasworks": gasworks,
    "potter": potter,
    "tile_works": tile_works,
    "foundry": foundry,
    "dairy": dairy,
    "big_dairy": big_dairy,
    "sausage_maker": sausage_maker,
    "carpet_weaver": carpet_weaver,
    "clock_maker": clock_maker,
    "big_clock_maker": big_clock_maker,
    "mega_clock_maker": mega_clock_maker,
    "mirror_maker": mirror_maker,
    "big_mirror_maker": big_mirror_maker,
    "mega_mirror_maker": mega_mirror_maker,
    "saddler": saddler,
    "manor": manor,
    "theatre": theatre,
    "hospital": hospital,
    "railway_works": railway_works,
    "steel_mill": steel_mill,
    "big_steel_mill": big_steel_mill,
    "shipyard": shipyard,
    "clay_pit": clay_pit,
    "limestone_quarry": limestone_quarry,
    "sand_pit": sand_pit,
    "potato_farm": potato_farm,
    "rice_paddy": rice_farm,
    "soy_field": soy_farm,
    "maize_field": maize_field,
    "flying_saucer": flying_saucer,
    "tea_plantation": tea_estate,
    "soy_sauce_brewery": soy_sauce_brewery,
    "tofu_maker": tofu_maker,
    "miso_maker": miso_maker,
    "fish_dryer": fish_dryer,
    "cattle_ranch": LANDS[BuildingKind.CATTLE_RANCH].farm,
    "pig_farm": LANDS[BuildingKind.PIG_FARM].farm,
    "chicken_farm": LANDS[BuildingKind.CHICKEN_FARM].farm,
    "flax_field": flax_farm,
    "machine_works": machine_works,
    "brickworks": brickworks,
    "cement_works": cement_works,
    "glassworks": glassworks,
    "brewery": breweries.brewery,
    "distillery": distillery,
    "sake_brewery": sake_brewery,
    "tannery": tannery,
    "shoe_factory": shoe_factory,
    "plastics_works": plastics_works,
    "appliance_factory": appliance_factory,
    "paper_mill": paper_mill,
    "printing_works": printing_works,
    "sugar_refinery": sugar_refinery,
    "porcelain_works": porcelain_works,
    "cola_bottler": cola_bottler,
    "tavern": tavern,
    "sushi_hut": sushi_hut,
    "hotel": hotel,
    "meat_factory": meat_factory,
    "power_plant": power_plant,
    "diesel_power_plant": diesel_power_plant,
    "gas_power_plant": gas_power_plant,
    "space_center": space_center,
    "pear_hq": pear_hq,
    "gigafactory": gigafactory,
    "royal_palace": royal_palace,
    "salt_cathedral": salt_cathedral,
    "spa_resort": spa_resort,
    "worlds_fair": worlds_fair,
    "film_studio": film_studio,
    "amusement_park": amusement_park,
    "olympic_stadium": olympic_stadium,
}

# How many pixels for every art pixel each sprite is drawn at, once, for every sheet to shrink it
# from (draw_sheets): every resolution sheets are drawn at divides it.
MASTER_RESOLUTION = 24

SPRITES |= FACILITIES | PORTS | STATIONS | FENCES | STREET_LIFE | PLOT_SPRITES | PLOT_GROUNDS
SPRITES |= CROSSINGS
SPRITES |= {
    f"{name}_{look}": partial(draw, look)
    for name, (draw, looks) in (GROVE_PLANTS | DRY_LAND | MEADOW | PLOT_TREES).items()
    for look in range(looks)
}
SPRITES |= CROP_SPRITES | LAND_SPRITES

# Big and mega works drawn as buildings of their own, by trade.
for _module in (
    grand_fire,
    fire_works,
    grand_food,
    drink_works,
    food_works,
    grand_crafts,
    craft_works,
    grand_modern,
    gas_works,
    aircraft,
    tank_works,
    arms_and_rails,
    soy_and_miso,
    tofu_and_fish,
    textile,
    furniture,
    toolmaking,
    machines,
    paper,
    printing,
    electronics,
    chemical,
    appliances,
    plastics,
    cars,
    oil_refinery,
    porcelain,
    cement,
    mega_cellars,
    mega_drinks,
    breweries,
    mega_fire,
    mega_soy_factory,
    mega_leather,
    mega_clay,
    mega_food,
    mega_dairy_tofu,
    mega_carpet_saddle,
):
    SPRITES |= {
        name: draw
        for name, draw in vars(_module).items()
        if name.startswith(("big_", "mega_")) and callable(draw)
    }

# Works merge into big and mega ones (railroads.sim.constructions.MERGED): unless they have
# sprites of their own, a big works is two of the buildings of the works it grew from and a mega
# works three (railroads.ui.pixel.art.grown), no wider on the map than GROWN_WIDTH pixels.
GROWN_WIDTH = {"big": 38, "mega": 46}

for _kind in MERGED:
    _base = _kind.name.lower()
    if _base in SPRITES:
        for _size, _most in GROWN_WIDTH.items():
            SPRITES.setdefault(
                f"{_size}_{_base}",
                partial(grown, SPRITES[_base], _size, _most / SCALE),
            )


def _laid(model: Callable[[], Sprite], degrees: float) -> Sprite:
    """The model drawn turned on the ground by `degrees` (turned_on_ground)."""
    with turned_on_ground(degrees):
        return model()


# What grows from the land and fills its cell but is no farm, its buildings built square to each
# other like any works'.
BUILT_ON_LAND = frozenset({BuildingKind.LOGGING_CAMP, BuildingKind.SALT_CATHEDRAL})
# What is laid out straight across its cell as it is drawn.
LAID_ACROSS = frozenset({BuildingKind.OLYMPIC_STADIUM, BuildingKind.AMUSEMENT_PARK})


def _turns(name: str) -> BuildingKind | None:
    """The kind of building the sprite is of, if its model is drawn turned by HEX_TURN: every
    one but those laid out along the edges of their cell as they are drawn, which are ports,
    facing the water, farms filling their cell, their walls along its edges, and LAID_ACROSS."""
    base, _, look = name.rpartition("_")
    kind = BuildingKind.__members__.get((base if look.isdigit() else name).upper())
    if kind is None or kind in PORT_KINDS or kind in LAID_ACROSS:
        return None
    farm = kind in GROWN_FROM_LAND and kind not in BUILT_ON_LAND
    return None if farm and BUILDING_RULES[kind].space == CELL_SPACE else kind


# Every building is drawn turned on the ground so its front runs along edges of its hex, and works
# taking half their cell once more for each other way they lie on it
# (railroads.ui.pixel.art.layouts): MODELS keeps the model each is turned from, which sets the
# scale all its pictures are drawn at. A picture the same as its model's, of art that cannot turn,
# is left off the sheets (draw_sheets).
MODELS: dict[str, Callable[[], Sprite]] = {}
for _name in list(SPRITES):
    _kind = _turns(_name)
    if _kind is None:
        continue
    MODELS[_name] = SPRITES[_name]
    SPRITES[_name] = partial(_laid, MODELS[_name], HEX_TURN)
    if BUILDING_RULES[_kind].space == HALF_SPACE and not _name.startswith(HOMES):
        for _layout, _degrees in LAYOUT_TURNS.items():
            if _degrees != HEX_TURN:
                SPRITES[laid_name(_name, _layout)] = partial(_laid, MODELS[_name], _degrees)


# How wide a works may be drawn at most, in pixels, so it stands inside its cell, which is 32
# pixels across and about 28 inside the road round it: by how much of the cell it takes
# (railroads.sim.constructions.BUILDING_RULES), a works taking the whole cell filling it, and for
# big and mega works by their size, never narrower than their kind. Ports fill their cell to its
# edges and reach out of it over the water (railroads.ui.pixel.art.ports).
MOST_WIDTH = {1: 20, 2: 20, 3: 22, 4: 23, 5: 23, 6: 28}
GROWN_MOST_WIDTH = {"big": 25, "mega": 26}
# How much smaller a works is tried again when shrinking it pixel by pixel left it too wide.
SHRINK_STEP = 0.98


def _base_scale(name: str) -> float:
    for prefix, tree_scale in TREE_SCALES.items():
        if name.startswith(prefix):
            return tree_scale
    if name in LIT:
        return LIT_SCALE
    if name.startswith(HOMES) or name in AT_HOUSE_SCALE or name.upper() in BuildingKind.__members__:
        return SCALE
    return 1.0


def _model_of(name: str) -> str:
    """The sprite whose model a sprite is drawn from: a picture of a building lying one way on
    its half is drawn from its building's (MODELS)."""
    for layout in LAYOUT_TURNS:
        base = name.removesuffix(f"_{layout}")
        if base != name and base in MODELS:
            return base
    return name


@cache
def _full_size(name: str) -> Sprite:
    with drawn_at(1):
        return MODELS.get(name, SPRITES[name])()


def _width(sprite: Sprite) -> int:
    """How many pixels wide a sprite is, from its leftmost painted pixel to its rightmost."""
    box = sprite.image.getchannel("A").getbbox()
    return 1 if box is None else box[2] - box[0]


@cache
def _scale_of(name: str) -> float:
    """How big a sprite is drawn on the map: the one scale of every building (SCALE), and smaller
    still if that would make a works wider than MOST_WIDTH lets it be; a picture of a building
    lying one way on its half at its model's scale, unturned."""
    if (model := _model_of(name)) != name:
        return _scale_of(model)
    scale = _base_scale(name)
    kind = BuildingKind.__members__.get(name.upper())
    if kind is None or kind in PORT_KINDS:
        return scale
    most = max(
        GROWN_MOST_WIDTH.get(name.partition("_")[0], 0), MOST_WIDTH[BUILDING_RULES[kind].space]
    )
    scale = min(scale, most / _width(_full_size(name)))
    while _shown_width(name, scale) > most:
        scale *= SHRINK_STEP
    return scale


def _shown_width(name: str, scale: float) -> int:
    """How many pixels wide a sprite shows on the map drawn at `scale`, shrunk there from its
    finest drawing (shrunk_from), edge pixels it only partly covers too."""
    with drawn_at(scale * MASTER_RESOLUTION):
        finest = MODELS.get(name, SPRITES[name])()
    return _width(shrunk_from(finest, MASTER_RESOLUTION))


def fine_sprite(name: str, resolution: int) -> Sprite:
    """A sprite drawn at `resolution` pixels for every art pixel of the map, at its size on the
    map."""
    with drawn_at(_scale_of(name) * resolution):
        return SPRITES[name]()


def draw_sheet(padding: int = 1, resolution: int = 1) -> tuple[Image.Image, dict[str, list[int]]]:
    """Every sprite packed in rows on one sheet, `resolution` pixels for every art pixel, and
    where each sits: x, y, width, height and its anchor inside it (draw_sheets)."""
    return draw_sheets((resolution,), padding)[resolution]


def draw_sheets(
    resolutions: tuple[int, ...], padding: int = 1, mapped: Callable = map
) -> dict[str, tuple[Image.Image, dict[str, list[int]]]]:
    """A sheet (draw_sheet) at each of `resolutions`. Every building is drawn at SCALE, but for
    works too wide for their cell (_scale_of). Each
    sprite is drawn once, MASTER_RESOLUTION times finer than an art pixel
    (fine_sprite), and every sheet holds it shrunk from that drawing (shrunk_from), so a sprite
    is the very same picture on every sheet, only smaller or bigger: lines a pixel wide where it
    is drawn, such as the outline round a model, would make the coarse sheets look like other,
    outlined pixel art if each were drawn at its own resolution. `mapped` draws the sprites one
    by one, or, given a process pool's map, several at once. A picture of a building lying one
    way on its half that came out the same as its model's is left off, and the building shows
    its own sprite there (SpriteSheet.laid)."""
    drawn = mapped(partial(_shrunk_drawing, resolutions=resolutions), SPRITES)
    shrunk: dict[str, dict[int, Sprite]] = {}
    looks: dict[str, str] = {}
    for name, (sizes, look) in zip(SPRITES, drawn, strict=True):
        shrunk[name], looks[name] = sizes, look
    for name in list(shrunk):
        model = _model_of(name)
        if model != name and looks[name] == looks[model]:
            del shrunk[name]
    return {
        resolution: _packed(
            {name: sizes[resolution] for name, sizes in shrunk.items()}, 128 * resolution, padding
        )
        for resolution in resolutions
    }


def _shrunk_drawing(name: str, resolutions: tuple[int, ...]) -> tuple[dict[int, Sprite], str]:
    """The sprite drawn once at MASTER_RESOLUTION and shrunk to each of `resolutions`, and a
    digest of that finest drawing, the same for every sprite that draws the same picture."""
    master = fine_sprite(name, MASTER_RESOLUTION)
    finest = shrunk_from(master, 1)
    pixels = np.asarray(finest.image)
    look = hashlib.sha1(pixels.tobytes() + repr((pixels.shape, finest.anchor)).encode())
    shrunk = {
        resolution: shrunk_from(master, MASTER_RESOLUTION // resolution)
        for resolution in resolutions
    }
    if name in LIT:
        shrunk = {resolution: few_colours(sprite) for resolution, sprite in shrunk.items()}
    return shrunk, look.hexdigest()


def _packed(
    sprites: dict[str, Sprite], width: int, padding: int
) -> tuple[Image.Image, dict[str, list[int]]]:
    """The sprites packed in rows `width` pixels wide, and where each sits."""
    x = y = row_height = 0
    places: dict[str, list[int]] = {}
    for name, sprite in sprites.items():
        w, h = sprite.image.size
        if x + w > width:
            x, y, row_height = 0, y + row_height + padding, 0
        places[name] = [x, y, w, h, *sprite.anchor]
        x += w + padding
        row_height = max(row_height, h)
    sheet = Image.new("RGBA", (width, y + row_height), (0, 0, 0, 0))
    for name, sprite in sprites.items():
        sheet.paste(sprite.image, tuple(places[name][:2]))
    return sheet, places


def shrunk_from(sprite: Sprite, times: int) -> Sprite:
    """A sprite `times` times smaller each way, each pixel the average of those it covers,
    weighted by how solid each is, laid so its anchor falls on a pixel's corner as it does at
    full size, with the rows and columns left clear round it cut off."""
    ax, ay = sprite.anchor
    left, top = -ax % times, -ay % times
    pixels = np.asarray(sprite.image.convert("RGBA"), dtype=np.float64) / 255
    h, w = pixels.shape[:2]
    rows, cols = -(-(h + top) // times) * times, -(-(w + left) // times) * times
    padded = np.zeros((rows, cols, 4))
    padded[top : top + h, left : left + w] = pixels
    padded[..., :3] *= padded[..., 3:]
    small = padded.reshape(rows // times, times, cols // times, times, 4).mean(axis=(1, 3))
    small[..., :3] /= np.maximum(small[..., 3:], 1e-9)
    shrunk = np.rint(np.clip(small, 0, 1) * 255).astype(np.uint8)
    anchor = ((ax + left) // times, (ay + top) // times)
    solid = shrunk[..., 3] > 0
    if not solid.any():
        return Sprite(Image.fromarray(shrunk[:1, :1]), (0, 0))
    kept_rows, kept_cols = np.flatnonzero(solid.any(axis=1)), np.flatnonzero(solid.any(axis=0))
    r0, c0 = int(kept_rows[0]), int(kept_cols[0])
    cut = shrunk[r0 : int(kept_rows[-1]) + 1, c0 : int(kept_cols[-1]) + 1]
    return Sprite(Image.fromarray(np.ascontiguousarray(cut)), (anchor[0] - c0, anchor[1] - r0))
