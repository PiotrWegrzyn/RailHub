"""What stands and goes along the roads of towns and villages (railroads.ui.pixel.kerbside): people
(railroads.ui.pixel.art.street_folk), bicycles (bicycles), what horses draw (carriages, carts),
cars (early_motors, motor_cars), lorries and buses (lorries, buses) and lamps (street_lamps), each
a lit model in metres after a real one.

Everything that goes along a road (PASSERS) is drawn from each of the six ways a road runs past a
cell: along one of its three SIDES, the edges a fence of the same number faces
(railroads.ui.pixel.art.fences), facing one way or the other, and anchored on the middle of the
ground it takes. People and what they push are drawn FOLK times their true size, horses and what
they draw DRAWN times and cars MOTOR times (railroads.ui.pixel.art.street_parts)."""

from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from importlib import import_module

from railroads.ui.pixel.art.lit_scene import Part, Scene, drawn, lit
from railroads.ui.pixel.art.painter import Sprite
from railroads.ui.pixel.art.street_parts import DRAWN, FOLK, MOTOR, facing

SIDES = (0, 1, 2)
FACINGS = (0, 1)
# How many pixels a metre takes where the shadows on the streets are worked out.
SHADOW_PIXELS = 30.0
# How much light the street throws back up on what stands on it (Scene.bounce): without it the
# shaded side of something so small is lost against dark setts and asphalt.
BOUNCE = 0.14


@dataclass(frozen=True)
class Passer:
    """Something that goes along the roads: what builds its model in each of its `looks` (built),
    how many times its true size it is drawn, how far it reaches ahead and behind its middle and
    how far out its body stands to either side, its mirrors and awnings left out, in metres at its
    true size."""

    build: str
    looks: int
    size: float
    ahead: float
    aside: float


PASSERS: dict[str, Passer] = {
    # On foot in the 1850s and 60s.
    "gentleman": Passer("street_folk.gentleman", 6, FOLK, 0.42, 0.34),
    "lady": Passer("street_folk.lady", 8, FOLK, 0.67, 0.6),
    "couple": Passer("street_folk.couple", 8, FOLK, 0.65, 0.9),
    "farmer": Passer("street_folk.farmer", 5, FOLK, 1.2, 0.35),
    "countrywoman": Passer("street_folk.countrywoman", 5, FOLK, 1.01, 0.4),
    "workman": Passer("street_folk.workman", 3, FOLK, 0.4, 0.35),
    "boy": Passer("street_folk.boy", 2, FOLK, 1, 0.26),
    "girl": Passer("street_folk.girl", 2, FOLK, 0.32, 0.31),
    "constable": Passer("street_folk.constable", 1, FOLK, 0.34, 0.35),
    "milkmaid": Passer("street_folk.milkmaid", 2, FOLK, 0.33, 0.8),
    "lamplighter": Passer("street_folk.lamplighter", 1, FOLK, 1.27, 0.4),
    "sweep": Passer("street_folk.sweep", 1, FOLK, 1.04, 0.5),
    "wheelbarrow": Passer("street_folk.wheelbarrow", 2, FOLK, 1.16, 0.26),
    "mother_and_child": Passer("street_folk.mother_and_child", 2, FOLK, 0.32, 0.58),
    "hens": Passer("street_folk.hens", 2, FOLK, 1.4, 0.5),
    "goose_girl": Passer("street_folk.goose_girl", 2, FOLK, 1.58, 0.64),
    "shepherd": Passer("street_folk.shepherd", 2, FOLK, 2.17, 0.88),
    "cowherd": Passer("street_folk.cowherd", 3, FOLK, 1.61, 0.68),
    # To the end of the century.
    "stroller": Passer("street_folk.stroller", 6, FOLK, 0.44, 0.34),
    "belle": Passer("street_folk.belle", 8, FOLK, 0.58, 0.6),
    "newsboy": Passer("street_folk.newsboy", 2, FOLK, 0.3, 0.4),
    "sandwich_man": Passer("street_folk.sandwich_man", 3, FOLK, 0.38, 0.33),
    "postman": Passer("street_folk.postman", 2, FOLK, 0.44, 0.35),
    "nursemaid": Passer("street_folk.nursemaid", 2, FOLK, 1.04, 0.34),
    "nuns": Passer("street_folk.nuns", 1, FOLK, 0.37, 0.6),
    "dog_of_1900": Passer("street_folk.dog_of_1900", 2, FOLK, 1.43, 0.49),
    # To the early 1930s.
    "edwardian": Passer("street_folk.edwardian", 6, FOLK, 0.59, 0.6),
    "flapper": Passer("street_folk.flapper", 6, FOLK, 0.32, 0.35),
    "dandy": Passer("street_folk.dandy", 7, FOLK, 0.42, 0.35),
    "sailor_suit": Passer("street_folk.sailor_suit", 3, FOLK, 1, 0.4),
    # To the early 1950s.
    "citizen": Passer("street_folk.citizen", 6, FOLK, 0.44, 0.34),
    "housewife": Passer("street_folk.housewife", 7, FOLK, 0.37, 0.5),
    "in_shorts": Passer("street_folk.in_shorts", 3, FOLK, 0.96, 0.7),
    "dog_of_1950": Passer("street_folk.dog_of_1950", 2, FOLK, 1.27, 0.47),
    # The 1960s.
    "clerk": Passer("street_folk.clerk", 6, FOLK, 0.39, 0.33),
    "shopper": Passer("street_folk.shopper", 7, FOLK, 0.43, 0.45),
    "pair": Passer("street_folk.pair_walking", 3, FOLK, 0.44, 0.65),
    "pram": Passer("street_folk.pram", 2, FOLK, 0.98, 0.29),
    "schoolchild": Passer("street_folk.schoolchild", 3, FOLK, 0.74, 0.26),
    "mechanic": Passer("street_folk.mechanic", 2, FOLK, 0.4, 0.33),
    # To the end of the century.
    "in_denim": Passer("street_folk.in_denim", 7, FOLK, 0.38, 0.35),
    "in_shoulder_pads": Passer("street_folk.in_shoulder_pads", 7, FOLK, 0.37, 0.45),
    "jogger": Passer("street_folk.jogger", 3, FOLK, 0.52, 0.4),
    "pushchair": Passer("street_folk.pushchair", 3, FOLK, 0.86, 0.3),
    "skater": Passer("street_folk.skater", 2, FOLK, 0.5, 0.38),
    "dog_of_today": Passer("street_folk.dog_of_today", 3, FOLK, 1.52, 0.5),
    # Today.
    "millennial": Passer("street_folk.millennial", 7, FOLK, 0.41, 0.35),
    "today": Passer("street_folk.today", 7, FOLK, 0.41, 0.4),
    "with_luggage": Passer("street_folk.with_luggage", 2, FOLK, 0.9, 0.4),
    # On two wheels.
    "high_wheeler": Passer("bicycles.high_wheeler", 2, FOLK, 1, 0.35),
    "safety": Passer("bicycles.safety", 3, FOLK, 0.95, 0.34),
    "cyclist": Passer("bicycles.cyclist", 3, FOLK, 0.95, 0.3),
    "errand_boy": Passer("bicycles.errand_boy", 2, FOLK, 0.95, 0.3),
    "bmx": Passer("bicycles.bmx", 2, FOLK, 0.74, 0.24),
    "racer": Passer("bicycles.racer", 2, FOLK, 0.9, 0.3),
    "courier": Passer("bicycles.courier", 2, FOLK, 0.9, 0.3),
    "cargo_bike": Passer("bicycles.cargo_bike", 2, FOLK, 1.3, 0.29),
    "electric_scooter": Passer("bicycles.electric_scooter", 2, FOLK, 0.62, 0.26),
    "sidecar": Passer("bicycles.sidecar", 2, DRAWN, 1.12, 0.89),
    "scooter": Passer("bicycles.scooter", 3, DRAWN, 0.93, 0.3),
    # Drawn by horses.
    "rider": Passer("carts.on_horseback", 3, DRAWN, 1.44, 0.44),
    "landau": Passer("carriages.landau", 3, DRAWN, 3.27, 0.88),
    "hansom": Passer("carriages.hansom", 3, DRAWN, 2.66, 0.89),
    "brougham": Passer("carriages.brougham", 3, DRAWN, 2.78, 0.88),
    "gig": Passer("carriages.gig", 3, DRAWN, 2.1, 0.88),
    "omnibus": Passer("carriages.omnibus", 3, DRAWN, 3.63, 0.98),
    "garden_seat": Passer("carriages.garden_seat", 3, DRAWN, 3.59, 1),
    "mail_coach": Passer("carriages.mail_coach", 2, DRAWN, 3.42, 0.98),
    "fire_engine": Passer("carriages.fire_engine", 1, DRAWN, 3.33, 1.05),
    "hay_wagon": Passer("carts.wagon_of_hay", 3, DRAWN, 3.52, 1.25),
    "farm_cart": Passer("carts.farm_cart", 3, DRAWN, 2.69, 0.95),
    "dray": Passer("carts.dray", 2, DRAWN, 3.95, 1),
    "milk_float": Passer("carts.milk_float", 2, DRAWN, 2.35, 0.93),
    "tradesmans_van": Passer("carts.tradesmans_van", 3, DRAWN, 2.77, 0.94),
    "coal_cart": Passer("carts.coal_cart", 2, DRAWN, 3, 1.2),
    "living_wagon": Passer("carts.living_wagon", 2, DRAWN, 3.09, 1),
    "barrow": Passer("carts.costers_barrow", 3, FOLK, 1.27, 0.7),
    "handcart": Passer("carts.handcart", 1, FOLK, 1.31, 0.65),
    # Motors of the 1900s to 20s.
    "motor_cab": Passer("early_motors.motor_cab", 2, MOTOR, 1.87, 0.84),
    "tourer": Passer("early_motors.tourer", 4, MOTOR, 1.85, 0.84),
    "upright_saloon": Passer("early_motors.upright_saloon", 5, MOTOR, 2, 0.85),
    "old_lorry": Passer("lorries.old_lorry", 3, MOTOR, 2.83, 1),
    "open_top": Passer("buses.open_top", 2, MOTOR, 3.2, 1.1),
    # Of the 1930s to early 50s.
    "streamliner": Passer("motor_cars.streamliner", 5, MOTOR, 2.34, 0.88),
    "roundback": Passer("motor_cars.roundback", 6, MOTOR, 2.12, 0.78),
    "high_cab": Passer("motor_cars.high_cab", 2, MOTOR, 2.14, 0.86),
    "pickup": Passer("lorries.pickup", 3, MOTOR, 2.95, 0.96),
    "lorry": Passer("lorries.lorry", 3, MOTOR, 3.29, 1.15),
    "corrugated_van": Passer("lorries.corrugated_van", 3, MOTOR, 2.32, 1),
    "coach": Passer("buses.coach", 3, MOTOR, 4, 1.18),
    # Of the late 1950s and 60s.
    "saloon": Passer("motor_cars.saloon", 6, MOTOR, 2.27, 0.83),
    "packed_saloon": Passer("motor_cars.packed_saloon", 2, MOTOR, 2.27, 0.83),
    "taxi": Passer("motor_cars.taxi", 2, MOTOR, 2.27, 0.83),
    "finned": Passer("motor_cars.finned", 4, MOTOR, 2.91, 1),
    "small": Passer("motor_cars.small", 6, MOTOR, 1.61, 0.67),
    "van": Passer("lorries.van", 4, MOTOR, 2.28, 0.88),
    "tractor": Passer("lorries.tractor", 3, MOTOR, 3.32, 0.83),
    "decker": Passer("buses.decker", 2, MOTOR, 4.15, 1.25),
    # Of the 1970s to 90s.
    "tiny": Passer("motor_cars.tiny", 6, MOTOR, 1.59, 0.72),
    "hatch": Passer("motor_cars.hatch", 6, MOTOR, 1.94, 0.84),
    "boxy": Passer("motor_cars.boxy", 5, MOTOR, 2.52, 0.9),
    "estate": Passer("motor_cars.estate", 2, MOTOR, 2.52, 0.9),
    "boxy_taxi": Passer("motor_cars.boxy_taxi", 2, MOTOR, 2.52, 0.9),
    "square_van": Passer("lorries.square_van", 3, MOTOR, 2.41, 0.98),
    "ice_cream_van": Passer("lorries.ice_cream_van", 2, MOTOR, 2.41, 1.1),
    "box_lorry": Passer("lorries.box_lorry", 3, MOTOR, 3.41, 1.2),
    "cab_tractor": Passer("lorries.cab_tractor", 3, MOTOR, 3.61, 1),
    "square_bus": Passer("buses.square_bus", 3, MOTOR, 4.91, 1.28),
    # Of today.
    "modern": Passer("motor_cars.modern", 6, MOTOR, 2.18, 0.95),
    "suv": Passer("motor_cars.suv", 6, MOTOR, 2.34, 0.97),
    "electric": Passer("motor_cars.electric", 6, MOTOR, 2.43, 0.96),
    "modern_taxi": Passer("motor_cars.modern_taxi", 2, MOTOR, 2.43, 0.96),
    "parcel_van": Passer("lorries.parcel_van", 3, MOTOR, 2.82, 1.05),
    "dustcart": Passer("lorries.dustcart", 2, MOTOR, 3.66, 1.2),
    "great_tractor": Passer("lorries.great_tractor", 2, MOTOR, 4.5, 1.2),
    "low_floor": Passer("buses.low_floor", 3, MOTOR, 5.26, 1.3),
}


def passer_name(kind: str, look: int, side: int, way: int) -> str:
    """The sprite of one of PASSERS in one of its looks, along `side` of a cell and facing one way
    along it or the other."""
    return f"street_{kind}_{look}_{side % 3}_{way}"


@dataclass(frozen=True)
class Light:
    """A lamp whose arm reaches out over the road: what builds it (built) and how many times its
    true size it is drawn."""

    build: str
    size: float


LIGHTS: dict[str, Light] = {
    "swan": Light("street_lamps.swan_neck", DRAWN),
    "arc": Light("street_lamps.arc_lamp", MOTOR),
    "slim": Light("street_lamps.slim_lamp", MOTOR),
}


def light_name(kind: str, way: int) -> str:
    """The sprite of one of LIGHTS whose arm reaches out `way` sixths of a turn from straight
    across the picture."""
    return f"street_light_{kind}_{way % 6}"


def road_heading(side: int, way: int) -> float:
    """The way something along `side` of a cell faces on the map, in degrees from straight across
    it towards straight down it: along the edge, `way` one way or the other."""
    return (90 + 60 * side + 180 * way) % 360


def built(name: str) -> Callable[..., None]:
    """What builds a model, by its module among these and its own name. It is looked up only when a
    picture is drawn: the game goes by the pictures and has no need to load all that draws them."""
    module, _, build = name.partition(".")
    return getattr(import_module(f"{__package__}.{module}"), build)


def modelled(build: Callable[[Scene], None], heading: float, size: float) -> Sprite:
    """What `build` builds, with its shadow, facing `heading` degrees round from straight across
    the map towards straight down it, `size` times its size."""
    s = Scene()
    s.sun_pixels = SHADOW_PIXELS
    s.bounce = BOUNCE
    facing(heading)
    with s.placed(scale=size):
        build(s)
    return drawn(lit(s, heading), Part.WHOLE)


def passer(kind: str, look: int, side: int, way: int) -> Sprite:
    """One of PASSERS as passer_name names it."""
    one = PASSERS[kind]
    build = built(one.build)
    return modelled(lambda s: build(s, look), road_heading(side, way), one.size)


def street_lamp() -> Sprite:
    """A gas lamp on the pavement."""
    return modelled(built("street_lamps.gas_lamp"), 30.0, DRAWN)


def street_light(kind: str, way: int) -> Sprite:
    """One of LIGHTS as light_name names it."""
    return modelled(built(LIGHTS[kind].build), 60.0 * way, LIGHTS[kind].size)


STREET_LIFE: dict[str, Callable[[], Sprite]] = {
    **{
        passer_name(kind, look, side, way): partial(passer, kind, look, side, way)
        for kind, one in PASSERS.items()
        for look in range(one.looks)
        for side in SIDES
        for way in FACINGS
    },
    "street_lamp": street_lamp,
    **{
        light_name(kind, way): partial(street_light, kind, way)
        for kind in LIGHTS
        for way in range(6)
    },
}
