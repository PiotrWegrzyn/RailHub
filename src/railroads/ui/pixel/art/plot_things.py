"""What stands and lies in the gardens, parks, squares and markets of towns and villages
(railroads.ui.pixel.plots), each a lit model in metres (railroads.ui.pixel.art.lit_scene): what
grows there (garden_beds), what stands about a garden (garden_things), a square (square_things)
and a market (market_things), the plain things of all of them (plain_things) and what came with the
1900s (later_things), who is at work (garden_folk) and who sits on the benches (plot_benches), and
the fences round it all (garden_fences).

Every thing (PLOT_THINGS) is drawn turned as many ways as it looks different: six for what has a
front, three for what looks the same from behind, such as a bed of cabbages, one for what is
round. Turned none, it faces out from its cell's middle through the middle of the cell's right
edge, and each way on turns it a sixth round. What people use is drawn FURNITURE times its true
size, people, animals, benches and what grows and stands as high as a house at theirs."""

from dataclasses import dataclass
from functools import partial

from railroads.ui.pixel.art.painter import Sprite
from railroads.ui.pixel.art.street_life import built, modelled

FURNITURE = 1.5
# How many ages of the streets there are (railroads.ui.pixel.road_surfaces.AGES_FROM), the last.
TODAY = 6


@dataclass(frozen=True)
class Thing:
    """Something in a garden, park, square or market: what builds its model in each of its
    `looks`, how many times its true size it is drawn, how many ways it is drawn turned, the first
    and the last of the ages of the streets it belongs to, whether it lies flat on the ground,
    whether it has a front to be seen, so it is never set down with its back to the viewer, and
    whether it rises high enough to hide a building behind it."""

    build: str
    looks: int
    size: float = FURNITURE
    ways: int = 6
    ages: tuple[int, int] = (0, TODAY)
    flat: bool = False
    front: bool = False
    tall: bool = False


PLOT_THINGS: dict[str, Thing] = {
    # What grows in rows.
    "bed": Thing("garden_beds.bed", 11, ways=3),
    "border": Thing("garden_beds.border", 4, front=True),
    "round_bed": Thing("garden_beds.round_bed", 3, ways=1),
    "reeds": Thing("garden_beds.reeds", 3, ways=1),
    # What stands in a garden.
    "well": Thing("garden_things.well", 2, ways=3, ages=(0, 2)),
    "pump": Thing("garden_things.pump", 2, ages=(1, 4)),
    "water_butt": Thing("garden_things.water_butt", 2, ways=1),
    "pond": Thing("garden_things.pond", 2, ways=3, flat=True),
    "jetty": Thing("garden_things.jetty", 1),
    "skeps": Thing("garden_things.skeps", 2, ages=(0, 1), front=True),
    "hives": Thing("garden_things.hives", 2, ages=(2, 6), front=True),
    "hen_house": Thing("garden_things.hen_house", 3, front=True),
    "sty": Thing("garden_things.sty", 1, ages=(0, 4), front=True),
    "kennel": Thing("garden_things.kennel", 1, front=True),
    "shed": Thing("garden_things.shed", 3, front=True),
    "privy": Thing("garden_things.privy", 3, ages=(0, 3), front=True),
    "woodpile": Thing("garden_things.woodpile", 2, front=True),
    "chopping_block": Thing("garden_things.chopping_block", 2, ways=1),
    "haystack": Thing("garden_things.haystack", 2, ways=1, ages=(0, 4)),
    "washing": Thing("garden_things.washing", 4, ways=3),
    "barrow": Thing("garden_things.barrow", 3),
    "scarecrow": Thing("garden_things.scarecrow", 3, ages=(0, 5)),
    "cold_frame": Thing("garden_things.cold_frame", 1, front=True),
    "ladder": Thing("garden_things.ladder", 3, ways=1),
    "fruit_basket": Thing("garden_things.fruit_basket", 4, ways=1),
    "sundial": Thing("garden_things.sundial", 2, ways=1),
    "arch": Thing("garden_things.arch", 3, ways=3),
    "ducks": Thing("garden_things.ducks", 3, 1.0, ways=1),
    "cow_at_grass": Thing("garden_things.cow_at_grass", 3, 1.0),
    "sheep_at_grass": Thing("garden_things.sheep_at_grass", 2, 1.0),
    "goat": Thing("garden_things.goat", 2, 1.0),
    "village_bench": Thing("plot_benches.village_bench", 3, 1.0, ages=(0, 3), front=True),
    "on_a_bench": Thing("plot_benches.on_a_bench", 5, 1.0, ages=(0, 1), front=True),
    "bench": Thing("plot_benches.bench", 2, 1.0, ages=(2, 6), front=True),
    "bench_of_1930": Thing("plot_benches.bench_of_1930", 4, 1.0, ages=(2, 3), front=True),
    "bench_of_1970": Thing("plot_benches.bench_of_1970", 4, 1.0, ages=(4, 5), front=True),
    "bench_of_today": Thing("plot_benches.bench_of_today", 4, 1.0, ages=(6, 6), front=True),
    "round_bench": Thing("plot_benches.round_bench", 2, 1.0, ways=1, ages=(0, 2)),
    "swing": Thing("garden_things.swing", 2, ways=3),
    "path": Thing("garden_things.path", 1, ways=3, flat=True),
    "trodden": Thing("garden_things.trodden", 2, ways=1, flat=True),
    # Who is at work there.
    "digging": Thing("garden_folk.digging", 3, 1.0, ages=(0, 4)),
    "hoeing": Thing("garden_folk.hoeing", 4, 1.0, ages=(0, 3)),
    "planting": Thing("garden_folk.planting", 3, 1.0, ages=(0, 3)),
    "watering": Thing("garden_folk.watering", 4, 1.0, ages=(0, 3)),
    "chopping": Thing("garden_folk.chopping", 3, 1.0, ages=(0, 4)),
    "hanging_out": Thing("garden_folk.hanging_out", 3, 1.0, ages=(0, 3)),
    "feeding_hens": Thing("garden_folk.feeding_hens", 4, 1.0, ages=(0, 4)),
    "picking": Thing("garden_folk.picking", 2, 1.0, ages=(0, 3)),
    "raking": Thing("garden_folk.with_a_rake", 3, 1.0, ages=(0, 3)),
    # What is plain, and left lying or grazing.
    "dug_patch": Thing("plain_things.dug_patch", 3, 1.0, ways=3, flat=True),
    "hay_rows": Thing("plain_things.hay_rows", 1, 1.0, ways=3, ages=(0, 4), flat=True),
    "hay_cock": Thing("plain_things.hay_cock", 2, 1.0, ways=1, ages=(0, 4)),
    "compost": Thing("plain_things.compost", 2, front=True),
    "currants": Thing("plain_things.currants", 3, 1.0, ways=3),
    "sapling": Thing("plain_things.sapling", 3, 1.0, ways=1),
    "wild_flowers": Thing("plain_things.wild_flowers", 4, 1.0, ways=3),
    "flower_bed": Thing("plain_things.flower_bed", 6, ways=1),
    "long_bed": Thing("plain_things.long_bed", 6, ways=3),
    "low_hedge": Thing("plain_things.low_hedge", 1, 1.0, ways=3),
    "planter": Thing("plain_things.planter", 4, ways=3),
    "stump": Thing("plain_things.stump", 2, 1.0, ways=3),
    "timber": Thing("plain_things.timber", 3, ways=3),
    "empty_cart": Thing("plain_things.empty_cart", 3, 1.0, ages=(0, 3)),
    "chicken_run": Thing("plain_things.chicken_run", 1, ways=3),
    "horse_at_grass": Thing("plain_things.horse_at_grass", 3, 1.0, ages=(0, 5)),
    "trestles": Thing("plain_things.trestles", 2, ways=3),
    "loose_straw": Thing("plain_things.loose_straw", 2, 1.0, ways=3, flat=True),
    "green": Thing("plain_things.green", 1, 1.0, flat=True),
    "small_green": Thing("plain_things.small_green", 1, 1.0, ways=3, flat=True),
    "verge": Thing("plain_things.verge", 1, 1.0, ways=3, flat=True),
    "round_green": Thing("plain_things.round_green", 1, 1.0, ways=1, flat=True),
    "mown_lawn": Thing("plain_things.mown_lawn", 2, 1.0, ways=3, ages=(3, 6), flat=True),
    "terrace": Thing("plain_things.terrace", 2, ways=3, ages=(2, 6), flat=True),
    "gravel_drive": Thing("plain_things.gravel_drive", 1, 1.0, ways=3, ages=(2, 3), flat=True),
    "paved_drive": Thing("plain_things.paved_drive", 1, 1.0, ways=3, ages=(4, 6), flat=True),
    "bays": Thing("plain_things.bays", 1, 1.0, ways=3, ages=(3, 6), flat=True),
    # What the 1900s brought to gardens and playgrounds.
    "greenhouse": Thing("later_things.greenhouse", 2, ages=(2, 6), front=True),
    "garage": Thing("later_things.garage", 2, 1.0, ages=(2, 6), front=True),
    "panel_garage": Thing("later_things.panel_garage", 1, 1.0, ages=(4, 6), front=True),
    "car_of_1910": Thing("early_motors.tourer", 2, 1.0, ages=(2, 2)),
    "car_of_1940": Thing("motor_cars.roundback", 2, 1.0, ages=(3, 3)),
    "car_of_1960": Thing("motor_cars.small", 3, 1.0, ages=(4, 4)),
    "car_of_1980": Thing("motor_cars.hatch", 3, 1.0, ages=(5, 5)),
    "car_of_2010": Thing("motor_cars.modern", 3, 1.0, ages=(6, 6)),
    "caravan": Thing("later_things.caravan", 3, 1.0, ages=(4, 6)),
    "garden_set": Thing("later_things.garden_set", 3, ways=1, ages=(3, 6)),
    "loungers": Thing("later_things.loungers", 2, ages=(4, 6)),
    "paddling_pool": Thing("later_things.paddling_pool", 2, ways=1, ages=(4, 6)),
    "trampoline": Thing("later_things.trampoline", 2, ways=1, ages=(6, 6)),
    "rotary_dryer": Thing("later_things.rotary_dryer", 2, ways=1, ages=(4, 6)),
    "bins": Thing("later_things.bins", 1, ages=(5, 6), front=True),
    "motor_mower": Thing("later_things.motor_mower", 2, 1.0, ages=(4, 6)),
    "sandpit": Thing("later_things.sandpit", 2, ways=3, ages=(3, 6)),
    "slide": Thing("later_things.slide", 2, ages=(3, 6)),
    "climbing_frame": Thing("later_things.climbing_frame", 2, ways=3, ages=(3, 6)),
    "seesaw": Thing("later_things.seesaw", 2, ages=(3, 6)),
    "goal": Thing("later_things.goal", 2, ages=(3, 6)),
    # On market squares.
    "stall": Thing("market_things.stall", 14, front=True),
    "crocks": Thing("market_things.crocks", 2, front=True),
    "poultry": Thing("market_things.poultry", 2),
    "sacks": Thing("market_things.sacks", 2),
    "barrels": Thing("market_things.barrels", 3),
    "pumpkins": Thing("market_things.pumpkins", 2, ways=1),
    "pen": Thing("market_things.pen", 2, ways=3),
    "market_cart": Thing("market_things.market_cart", 3, ages=(0, 3)),
    "hawker": Thing("market_things.hawker", 4, 1.0, ages=(0, 2)),
    "market_hall": Thing("market_things.market_hall", 1, 1.1, ways=3, tall=True),
    "market_cross": Thing("market_things.market_cross", 1, 1.4),
    "merry_go_round": Thing("market_things.merry_go_round", 1, 1.4, ways=1),
    # On squares.
    "fountain": Thing("square_things.fountain", 2, 1.35, ways=1),
    "monument": Thing("square_things.monument", 2, 1.35, front=True),
    "cafe_table": Thing("square_things.cafe_table", 6, 1.6, ages=(0, 1)),
    "table_of_1930": Thing("square_things.table_of_1930", 3, 1.6, ages=(2, 3)),
    "table_of_1970": Thing("square_things.table_of_1970", 3, 1.6, ages=(4, 5)),
    "table_of_today": Thing("square_things.table_of_today", 3, 1.6, ages=(6, 6)),
    "empty_table": Thing("square_things.empty_table", 4, 1.6, ways=3, ages=(2, 6)),
    "waiter": Thing("square_things.waiter", 1, 1.0),
    "kiosk": Thing("square_things.kiosk", 3, ways=1),
    "bill_column": Thing("square_things.bill_column", 3),
    "flower_seller": Thing("square_things.flower_seller", 3, 1.6, front=True, ages=(0, 4)),
    "organ_grinder": Thing("square_things.organ_grinder", 1, 1.6, front=True, ages=(0, 2)),
    "puppet_booth": Thing("square_things.puppet_booth", 2, 1.6, front=True, ages=(0, 3)),
    "balloon_seller": Thing("square_things.balloon_seller", 2, 1.0, ages=(0, 2)),
    "strolling_pair": Thing("square_things.strolling_pair", 1, 1.0, ages=(0, 0)),
    "pigeons": Thing("square_things.pigeons", 3, 1.0, ways=1),
    "tub": Thing("square_things.tub", 3, ways=1),
    "parterre": Thing("square_things.parterre", 3, ways=3),
    "grate": Thing("square_things.grate", 1, ways=3, flat=True),
    "trough": Thing("square_things.trough", 1, ways=3, ages=(0, 2)),
    "candelabra": Thing("square_things.candelabra", 1, ways=1),
    # What the 1900s brought to squares.
    "street_clock": Thing("later_things.street_clock", 1, ways=3, ages=(2, 6)),
    "phone_box": Thing("later_things.phone_box", 1, ways=3, ages=(3, 5)),
    "bus_shelter": Thing("later_things.bus_shelter", 1, ages=(3, 4), front=True),
    "steel_shelter": Thing("later_things.steel_shelter", 1, ages=(5, 6), front=True),
    "bike_rack": Thing("later_things.bike_rack", 2, ways=3, ages=(3, 6)),
    "concrete_box": Thing("later_things.concrete_box", 3, ages=(4, 6)),
    "wet_stones": Thing("later_things.wet_stones", 1, 1.0, ways=1, ages=(6, 6), flat=True),
    "jets": Thing("later_things.jets", 2, 1.0, ways=1, ages=(6, 6)),
    # In parks, and by the water.
    "round_walk": Thing("park_things.round_walk", 1, 1.0, ways=1, flat=True),
    "gate_walk": Thing("park_things.gate_walk", 1, 1.0, ways=3, flat=True),
    "gravel_place": Thing("park_things.gravel_place", 1, 1.0, ways=1, flat=True),
    "bandstand": Thing("park_things.bandstand", 2, 1.4, front=True),
    "statue": Thing("park_things.statue", 2, front=True),
    "rose_bed": Thing("park_things.rose_bed", 3, ways=3),
    "swans": Thing("park_things.swans", 1),
    "picnic": Thing("park_things.picnic", 2, 1.0, ages=(0, 2)),
    "croquet": Thing("park_things.croquet", 2, 1.0, ages=(0, 2)),
    "mowing": Thing("park_things.mowing", 3, 1.0, ages=(0, 3)),
    "palm_house": Thing("park_things.palm_house", 1, 1.25, front=True, tall=True),
    "rowing_boat": Thing("park_things.rowing_boat", 3),
    "angler": Thing("park_things.angler", 2, 1.0, ages=(0, 4)),
    "at_the_wash": Thing("park_things.at_the_wash", 2, 1.0, ages=(0, 2)),
    # The fences round gardens, a length of each and one with a gate in it.
    "pickets": Thing("garden_fences.pickets", 1, 1.0),
    "pickets_gate": Thing("garden_fences.pickets_gate", 1, 1.0),
    "wattle": Thing("garden_fences.wattle", 1, 1.0, ways=3, ages=(0, 2)),
    "wattle_gate": Thing("garden_fences.wattle_gate", 1, 1.0, ways=3, ages=(0, 2)),
    "hedge": Thing("garden_fences.hedge", 1, 1.0, ways=3),
    "hedge_gate": Thing("garden_fences.hedge_gate", 1, 1.0, ways=3),
    "dry_wall": Thing("garden_fences.dry_wall", 1, 1.0, ways=3),
    "dry_wall_gate": Thing("garden_fences.dry_wall_gate", 1, 1.0, ways=3),
    "rails": Thing("garden_fences.rails", 1, 1.0, ways=3),
    "rails_gate": Thing("garden_fences.rails_gate", 1, 1.0, ways=3),
    "chains": Thing("garden_fences.chains", 1, 1.0, ways=3),
    "chains_gate": Thing("garden_fences.chains_gate", 1, 1.0, ways=3),
    "railings": Thing("garden_fences.railings", 1, 1.0, ways=3),
    "railings_gate": Thing("garden_fences.railings_gate", 1, 1.0, ways=3),
}


def thing_name(kind: str, look: int, way: int) -> str:
    """The sprite of a thing in one of its looks, turned `way` sixths of a turn: the same for the
    ways it looks alike from."""
    return f"plot_{kind}_{look}_{way % PLOT_THINGS[kind].ways}"


def _thing(kind: str, look: int, way: int) -> Sprite:
    thing = PLOT_THINGS[kind]
    build = built(thing.build)
    return modelled(lambda s: build(s, look), 60.0 * way, thing.size)


PLOT_SPRITES = {
    thing_name(kind, look, way): partial(_thing, kind, look, way)
    for kind, thing in PLOT_THINGS.items()
    for look in range(thing.looks)
    for way in range(thing.ways)
}
FLAT_THINGS = tuple(f"plot_{kind}_" for kind, thing in PLOT_THINGS.items() if thing.flat)
