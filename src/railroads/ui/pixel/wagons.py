"""The cars trains pull, as models of boxes and cylinders (railroads.ui.pixel.models), one for each
good, loaded or empty, and generation of wagons (railroads.sim.trains.GENERATIONS).

Every generation is built as the wagons of its years were (ERAS): the pioneers' short wooden
wagons on dumb buffers and spoked wheels, planked wagons strapped in iron on two axles, steel
wagons riveted and ribbed, and from the 1950s long cars on bogies. Each car shows at a glance what
it carries: vans in the colours of their goods, the load heaped in open wagons, logs, planks,
coils and vehicles on flat wagons, liquids in tanks.

Sizes are in model cells, as in railroads.ui.pixel.trains: u along the track, v across it, z up
from the rails.
"""

import itertools
import math
from collections.abc import Callable
from dataclasses import dataclass

from railroads.sim.goods import Good
from railroads.sim.trains import (
    CAR_LENGTHS,
    COACH_LENGTHS,
    GENERATIONS,
    SECTION_LENGTH,
    car_length,
)
from railroads.ui.pixel import train_parts as parts
from railroads.ui.pixel.models import RGB, Face, Model, keeping_fine, shade
from railroads.ui.pixel.train_scale import COUPLING, SCALE

FRAME: RGB = (34, 32, 34)
OLD_FRAME: RGB = (70, 52, 40)
IRON: RGB = (40, 40, 46)
WINDOW: RGB = (44, 52, 68)
LIT_WINDOW: RGB = (236, 206, 120)
BRASS: RGB = (206, 162, 70)
STEEL: RGB = (150, 166, 186)
ROOF_GREY: RGB = (110, 108, 112)
OLD_ROOF: RGB = (84, 82, 84)
WOOD: RGB = (128, 88, 54)
DECK: RGB = (104, 74, 48)
STEEL_DECK: RGB = (88, 86, 84)
COAL: RGB = (40, 40, 44)
LOG: RGB = (148, 98, 56)
LOG_END: RGB = (206, 166, 114)
PLANK: RGB = (206, 168, 112)
PLANK_END: RGB = (232, 204, 150)
HOPPER: RGB = (70, 70, 76)
OLD_HOPPER: RGB = (92, 84, 78)
GRAIN: RGB = (214, 176, 92)
GRAIN_HOPPER: RGB = (150, 112, 64)
SUGAR_HOPPER: RGB = (226, 224, 214)
BOXCAR: RGB = (138, 56, 42)
BANANA_VAN: RGB = (228, 204, 72)
BREAD_VAN: RGB = (176, 120, 70)
CANS_STRIPE: RGB = (236, 140, 50)
APPLE: RGB = (196, 40, 40)
DATE: RGB = (110, 62, 36)
ORANGE: RGB = (240, 140, 36)
AUTO_BODIES: tuple[RGB, ...] = ((176, 44, 60), (40, 70, 130), (220, 220, 214), (60, 110, 70))
TANK_HULL: RGB = (88, 100, 60)
PLANE_BODY: RGB = (188, 196, 206)
EXPRESS_BLUE: RGB = (36, 78, 168)
TARPAULIN: RGB = (64, 78, 62)
MAIL_VAN: RGB = (92, 54, 112)
DINER: RGB = (98, 58, 40)
DINER_CREAM: RGB = (232, 218, 178)
ICE_HATCH: RGB = (200, 200, 196)
# A maglev's own look, which the cars it pulls take on (section).
MAGLEV_WHITE: RGB = (226, 232, 238)
MAGLEV_TEAL: RGB = (0, 150, 160)
MAGLEV_BAND: RGB = (36, 44, 58)

# Closed vans, by good: body and stripe.
VANS: dict[Good, tuple[RGB, RGB]] = {
    Good.CLOTHES: ((72, 90, 132), (232, 232, 232)),
    Good.FURNITURE: ((128, 92, 58), (200, 160, 110)),
    Good.TOOLS: ((86, 92, 100), (220, 180, 70)),
    Good.WINE: ((110, 40, 70), (220, 190, 120)),
    Good.ELECTRONICS: ((48, 60, 84), (90, 200, 220)),
    Good.COFFEE: ((84, 56, 40), (200, 160, 110)),
    Good.CHEMICALS: ((196, 192, 118), (90, 90, 60)),
    Good.FISH: ((214, 194, 140), (90, 130, 170)),
    Good.GOLD: ((96, 98, 106), (232, 190, 70)),
    Good.SILVER: ((96, 98, 106), (206, 212, 224)),
    Good.FURS: ((96, 72, 56), (150, 110, 80)),
    Good.SILK: ((150, 132, 110), (236, 226, 204)),
    Good.COCOA: ((84, 56, 40), (120, 76, 48)),
    Good.DIAMONDS: ((96, 98, 106), (190, 238, 255)),
    Good.GUNS: ((84, 92, 64), (190, 56, 48)),
    Good.HONEY: ((200, 150, 50), (250, 220, 120)),
    Good.WAX: ((220, 208, 150), (150, 120, 70)),
    Good.FERTILISER: ((206, 184, 140), (120, 160, 80)),
    Good.INCENSE: ((96, 70, 110), (230, 200, 130)),
    Good.BEER: ((150, 96, 40), (240, 190, 70)),
    Good.VODKA: ((210, 214, 220), (60, 90, 170)),
    Good.SAKE: ((200, 170, 120), (190, 40, 40)),
    Good.SOY_SAUCE: ((92, 56, 40), (196, 46, 40)),
    Good.TOFU: ((226, 226, 220), (120, 160, 196)),
    Good.MISO: ((170, 120, 70), (230, 210, 160)),
    Good.TEA: ((96, 130, 70), (210, 220, 160)),
    Good.DRIED_FISH: ((150, 140, 116), (200, 206, 210)),
    Good.LEATHER: ((120, 80, 48), (190, 140, 90)),
    Good.SHOES: ((82, 52, 38), (200, 160, 110)),
    Good.CATTLE: ((132, 88, 56), (220, 200, 170)),
    Good.PIGS: ((132, 88, 56), (230, 166, 160)),
    Good.CHICKENS: ((150, 120, 80), (244, 240, 230)),
    Good.EGGS: ((214, 194, 140), (244, 232, 206)),
    Good.SHEEP: ((120, 96, 70), (238, 234, 222)),
    Good.MEAT: ((214, 194, 140), (190, 60, 56)),
    Good.GLASS: ((96, 130, 150), (190, 236, 244)),
    Good.PLASTICS: ((220, 220, 224), (220, 70, 80)),
    Good.APPLIANCES: ((226, 228, 232), (90, 120, 170)),
    Good.PAPER: ((214, 204, 176), (120, 110, 90)),
    Good.NEWSPAPERS: ((100, 100, 104), (230, 228, 220)),
    Good.REFINED_SUGAR: ((236, 230, 232), (220, 120, 150)),
    Good.PORCELAIN: ((230, 232, 240), (60, 90, 190)),
    Good.COLA: ((176, 28, 34), (240, 236, 228)),
    Good.DAIRY: ((236, 232, 218), (230, 196, 90)),
    Good.SAUSAGES: ((214, 194, 140), (160, 70, 50)),
    Good.POTS: ((150, 100, 70), (210, 150, 100)),
    Good.STOVE_TILES: ((214, 206, 190), (60, 110, 160)),
    Good.CASTINGS: ((70, 72, 78), (150, 150, 156)),
    Good.LUXURIES: ((90, 40, 90), (232, 190, 70)),
}
# Open wagons and hoppers, by good: body and load.
HOPPERS: dict[Good, tuple[RGB, RGB]] = {
    Good.COAL: (HOPPER, COAL),
    Good.IRON: ((96, 72, 62), (146, 88, 68)),
    Good.COPPER: ((96, 84, 66), (194, 122, 72)),
    Good.SALT: ((176, 176, 172), (238, 238, 232)),
    Good.RUBBER: ((74, 74, 72), (42, 42, 44)),
    Good.CLAY: ((112, 80, 62), (194, 116, 76)),
    Good.LIMESTONE: ((120, 118, 112), (226, 222, 204)),
    Good.SAND: ((124, 110, 80), (240, 220, 150)),
    Good.WOOD_CHIPS: ((112, 88, 62), (214, 180, 122)),
}
# Covered hoppers, by good: body and load. Open wagons before the steel ones.
COVERED_HOPPERS: dict[Good, tuple[RGB, RGB]] = {
    Good.WHEAT: (GRAIN_HOPPER, GRAIN),
    Good.RICE: (GRAIN_HOPPER, (236, 228, 200)),
    Good.SOYBEANS: (GRAIN_HOPPER, (204, 180, 110)),
    Good.MAIZE: (GRAIN_HOPPER, (236, 190, 60)),
    Good.SUGAR: (SUGAR_HOPPER, (240, 236, 226)),
    Good.CEMENT: ((150, 150, 148), (196, 196, 192)),
}
# Low wagons heaped with a load.
HEAPS: dict[Good, RGB] = {
    Good.WOOL: (235, 232, 220),
    Good.COTTON: (246, 246, 240),
    Good.GRAPES: (92, 48, 110),
    Good.BARRELS: (128, 84, 48),
    Good.POTATOES: (180, 146, 94),
    Good.FLAX: (196, 180, 120),
    Good.HOPS: (130, 190, 84),
    Good.BRICKS: (180, 82, 60),
    Good.MACHINERY: (96, 100, 112),
}
TANKS: dict[Good, RGB] = {
    Good.OIL: (34, 32, 38),
    Good.FUEL: (190, 170, 60),
    Good.GAS: (200, 206, 214),
    Good.MILK: (240, 240, 236),
    Good.JUICE: (236, 150, 40),
}
# Vans for animals, with slatted sides they show through, and refrigerated vans with ice hatches
# on the roof.
LIVESTOCK = frozenset({Good.CATTLE, Good.PIGS, Good.SHEEP, Good.CHICKENS})
REEFERS = frozenset({Good.MEAT, Good.FISH, Good.DAIRY, Good.SAUSAGES, Good.EGGS})

# Half the width of a car's body, and how far out of the middle its wheels run.
WIDE = 0.08
GAUGE = 0.075
# Shades planks of a wooden side take in turn, so the boards show one by one up close.
PLANK_SHADES = (1.0, 0.92, 0.97, 0.88, 1.02, 0.94, 0.9, 0.98)


def _half(length: float) -> float:
    """Half the length, buffers apart, in model cells, of a car `length` cells long on the map with
    its coupling."""
    return (length / SCALE - COUPLING) / 2


@dataclass(frozen=True)
class Era:
    """How the cars of one generation are built: the radius of their wheels, whether they ride on
    bogies, are built of wood or steel and run on spoked wheels, whether their buffers are dumb
    blocks of timber, how high a van stands, and half a goods wagon's length and a coach's, as
    long as the simulation's cars of that generation."""

    wheel: float
    bogies: bool
    wood: bool
    spoked: bool
    dumb: bool
    top: float
    # Coaches' paint: body, band, and roof.
    livery: tuple[RGB, RGB, RGB]
    generation: int

    @property
    def half(self) -> float:
        return _half(CAR_LENGTHS[self.generation - 1])

    @property
    def coach_half(self) -> float:
        return _half(COACH_LENGTHS[self.generation - 1])

    @property
    def floor(self) -> float:
        """Where the floor lies, on top of the frame."""
        return 2 * self.wheel + 0.02

    @property
    def frame(self) -> RGB:
        return OLD_FRAME if self.generation <= 2 else FRAME

    @property
    def roof(self) -> RGB:
        return OLD_ROOF if self.wood else ROOF_GREY


# The wagons of each generation, from the pioneers' to today's.
ERAS: dict[int, Era] = {
    1: Era(
        wheel=0.028,
        bogies=False,
        wood=True,
        spoked=True,
        dumb=True,
        top=0.2,
        livery=((226, 184, 52), (40, 40, 44), (52, 50, 48)),
        generation=1,
    ),
    2: Era(
        wheel=0.03,
        bogies=False,
        wood=True,
        spoked=True,
        dumb=False,
        top=0.215,
        livery=((176, 98, 46), (206, 160, 82), (128, 126, 120)),
        generation=2,
    ),
    3: Era(
        wheel=0.032,
        bogies=False,
        wood=True,
        spoked=False,
        dumb=False,
        top=0.23,
        livery=((46, 92, 64), (214, 200, 160), (122, 120, 114)),
        generation=3,
    ),
    4: Era(
        wheel=0.034,
        bogies=False,
        wood=True,
        spoked=False,
        dumb=False,
        top=0.24,
        livery=((150, 86, 44), (226, 190, 110), (90, 88, 90)),
        generation=4,
    ),
    5: Era(
        wheel=0.034,
        bogies=False,
        wood=False,
        spoked=False,
        dumb=False,
        top=0.25,
        livery=((140, 34, 40), (228, 210, 164), (104, 102, 106)),
        generation=5,
    ),
    6: Era(
        wheel=0.034,
        bogies=True,
        wood=False,
        spoked=False,
        dumb=False,
        top=0.26,
        livery=((42, 66, 112), (204, 208, 214), (96, 98, 104)),
        generation=6,
    ),
    7: Era(
        wheel=0.034,
        bogies=True,
        wood=False,
        spoked=False,
        dumb=False,
        top=0.27,
        livery=((238, 238, 236), (196, 32, 42), (150, 152, 156)),
        generation=7,
    ),
}
assert set(ERAS) == set(range(1, GENERATIONS + 1))


# The goods a maglev's sections carry, and the size of a section: half its length, half its width
# and how high its sides stand, as the maglev's own.
SECTION_GOODS = frozenset({Good.PASSENGERS, Good.MAIL})
SECTION_HALF = _half(SECTION_LENGTH)
SECTION_WIDE = 0.085
SECTION_TOP = 0.22


def car_half(good: Good, generation: int) -> float:
    """Half the length of a car for a good of a generation, buffers apart, in model cells."""
    return _half(car_length(good, generation))


def car(good: Good, full: bool, generation: int) -> Model:
    """A car for a good, loaded or empty, of a generation of wagons, its body by what it carries."""
    m = Model()
    _body_of(good)(m, good, full, ERAS[generation])
    return m


def dining(generation: int) -> Model:
    """An express's dining car: umber below and cream above, its saloon windows always lit,
    with a kitchen at the back end behind small windows and a stovepipe through the roof."""
    m = Model()
    e = ERAS[generation]
    h = e.coach_half
    _chassis(m, e, h, _coach_gear(e), frame=FRAME if e.generation > 1 else None)
    top = e.top + 0.005
    belt = e.floor + (top - e.floor) * 0.42
    kitchen = -h + 0.03 + min(0.1, h * 0.3)
    saloon = (kitchen + 0.02, h - 0.04)
    count = max(2, round((saloon[1] - saloon[0]) / 0.075))
    step = (saloon[1] - saloon[0]) / count
    low, high = belt + 0.012, top - 0.025
    windows = [(saloon[0] + step * (k + 0.5), step * 0.4) for k in range(count)]
    panels: list[Panel] = [((-h + 0.012, h - 0.012), (belt, top - 0.016), DINER_CREAM)]
    panels += [((u - w, u + w), (low, high), LIT_WINDOW) for u, w in windows]
    panels += [
        ((u - 0.012, u + 0.012), (belt + 0.03, high), WINDOW) for u in (-h + 0.04, kitchen - 0.02)
    ]
    _shell(m, h, (e.floor, top), DINER, panels)
    _coach_roof(m, e, h, top, shade(e.livery[2], 0.9))
    if e.generation <= 3:
        _footboards(m, e, h)
    for u, w in windows:
        parts.window_frames(m, (u - w, u + w), (low, high), WIDE + 0.0009, DINER, LIT_WINDOW, 2)
    with m.fine():
        m.box((-h + 0.03, -h + 0.06), (-0.015, 0.015), (top + 0.02, top + 0.06), IRON)
        for v in (WIDE + 0.0012, -WIDE - 0.0012):
            parts.plate(m, (-h + 0.012, h - 0.012), (belt - 0.002, belt + 0.002), v, BRASS)
            parts.plate(m, (-h + 0.012, h - 0.012), (top - 0.02, top - 0.017), v, BRASS)
    _gangways(m, e, h, top)
    return m


def section(good: Good | None, full: bool) -> Model:
    """A car behind a maglev in the maglev's own look: a white body floating on a teal skirt over
    its guideway runner, with a dark band along it holding the windows, lit for passengers and
    always in a dining section (`good` None), plug doors near its ends, and a mail section's few
    windows beside its loading door; bellows join it to the next."""
    m = Model()
    h, wide, top = SECTION_HALF, SECTION_WIDE, SECTION_TOP
    floor, skirt = 0.02, 0.06
    m.box((-h + 0.03, h - 0.03), (-0.07, 0.07), (0.0, 0.03), FRAME)
    m.box((-h, h), (-wide, wide), (floor, skirt), MAGLEV_TEAL)
    band = (top - 0.09, top - 0.03)
    glass = LIT_WINDOW if good is None or full else WINDOW
    panels: list[Panel] = [((-h + 0.012, h - 0.012), band, MAGLEV_BAND)]
    doors = (-h + 0.06, h - 0.06)
    if good == Good.MAIL:
        panels.append(((-0.045, 0.045), (skirt + 0.006, top - 0.016), shade(MAGLEV_WHITE, 0.86)))
        panels += [((u - 0.025, u + 0.025), (top - 0.08, top - 0.04), glass) for u in (-0.2, 0.2)]
    else:
        count = max(4, round((doors[1] - doors[0] - 0.08) / 0.09))
        step = (doors[1] - doors[0] - 0.08) / count
        width = 0.03 if good is not None else 0.036
        for k in range(count):
            u = doors[0] + 0.04 + step * (k + 0.5)
            panels.append(((u - width, u + width), (top - 0.08, top - 0.035), glass))
        for u in doors:
            panels.append(
                ((u - 0.022, u + 0.022), (skirt + 0.006, top - 0.016), shade(MAGLEV_WHITE, 0.86))
            )
            panels.append(((u - 0.012, u + 0.012), (top - 0.075, top - 0.04), glass))
    _shell(m, h, (skirt, top), MAGLEV_WHITE, panels, wide=wide)
    with m.coarse():
        m.box((-h, h), (-wide, wide), (top, top + 0.015), ROOF_GREY)
    with m.fine():
        m.vault((-h, h), wide, (top + 0.006, top + 0.023), ROOF_GREY)
        for end in (h, -h):
            out = 1.0 if end > 0 else -1.0
            m.box(
                tuple(sorted((end, end + out * 0.012))),
                (-0.05, 0.05),
                (skirt, top - 0.01),
                (40, 38, 38),
            )
        for v in (wide + 0.0012, -wide - 0.0012):
            parts.plate(
                m, (-h + 0.012, h - 0.012), (band[0] - 0.006, band[0] - 0.003), v, MAGLEV_TEAL
            )
    return m


type CarBody = Callable[[Model, Good, bool, Era], None]
# A patch on both sides of a car's body: from where to where along it and up it, and its colour.
type Panel = tuple[tuple[float, float], tuple[float, float], RGB]


def _body_of(good: Good) -> CarBody:
    if good in LIVESTOCK:
        return _stock_car
    if good in REEFERS:
        return _reefer
    if good in VANS:
        return _van
    if good in HOPPERS:
        return _open_wagon
    if good in COVERED_HOPPERS:
        return _grain_wagon
    if good in HEAPS:
        return _heap
    if good in TANKS:
        return _tank
    return CAR_BODIES.get(good, _flat)


# Running gear --------------------------------------------------------------------------------


def _freight_gear(e: Era) -> str:
    return "bogies" if e.bogies else "two"


def _coach_gear(e: Era) -> str:
    if e.generation <= 2:
        return "two"
    if e.generation == 3:
        return "six"
    return "bogies"


def _axles(e: Era, h: float, gear: str) -> list[float]:
    """Where the axles of a car `h` long each way sit along it."""
    if gear == "two":
        base = h * (0.56 if e.generation <= 2 else 0.6)
        return [base, -base]
    if gear == "six":
        base = h * 0.66
        return [base, 0.0, -base]
    centre = h - 0.115
    span = 0.045
    return [centre + span, centre - span, -centre + span, -centre - span]


def _chassis(
    m: Model,
    e: Era,
    h: float,
    gear: str,
    beam: RGB | None = None,
    solebars: bool = True,
    frame: RGB | None = None,
) -> None:
    """A car's frame and running gear: solebars along both sides, or with none a frame over each
    bogie only, as under a hopper, and headstocks at the ends; wheels on axle guards and springs
    or in bogies, brakes, buffers and couplings."""
    r, floor = e.wheel, e.floor
    frame = frame or e.frame
    low = floor - 0.024
    if solebars:
        m.box((-h, h), (-WIDE + 0.006, WIDE - 0.004), (low, floor), frame)
    else:
        for span in ((h - 0.2, h), (-h, -h + 0.2)):
            m.box(span, (-WIDE + 0.006, WIDE - 0.004), (low, floor), frame)
    axles = _axles(e, h, gear)
    m.wheels(axles, r, FRAME, GAUGE)
    for u in axles:
        if e.spoked:
            parts.spoked_wheel(m, u, r, GAUGE, FRAME, parts.STEEL, 6)
        else:
            parts.disc_wheel(m, u, r, GAUGE, FRAME)
    if gear == "bogies":
        _bogies(m, e, h, low)
    else:
        _axle_guards(m, e, axles, low)
    _buffers(m, e, h, floor - 0.012, beam or shade(frame, 1.15))
    if not keeping_fine():
        return
    with m.fine():
        for v in (WIDE - 0.004, -WIDE + 0.004):
            spans = (
                [(-h + 0.004, h - 0.004)]
                if solebars
                else [(h - 0.196, h - 0.004), (-h + 0.004, -h + 0.196)]
            )
            for a, b in spans:
                if e.wood:
                    for k in range(1, 4):
                        u = a + (b - a) * k / 4
                        parts.plate(
                            m,
                            (u - 0.003, u + 0.003),
                            (low + 0.002, floor - 0.002),
                            v,
                            shade(frame, 0.6),
                        )
                else:
                    parts.plate(m, (a, b), (low + 0.003, low + 0.006), v, shade(frame, 1.6))
                    parts.rivets(
                        m,
                        (a + 0.01, b - 0.01),
                        floor - 0.006,
                        v,
                        shade(frame, 1.5),
                        max(2, int((b - a) / 0.06)),
                    )
    with m.finest():
        _brakes(m, e, axles, gear)


def _axle_guards(m: Model, e: Era, axles: list[float], low: float) -> None:
    """Axle guards hanging from the solebars round each wheel, with an axle box and a leaf
    spring over the axle."""
    if not keeping_fine():
        return
    r = e.wheel
    with m.fine():
        for u in axles:
            for side in (GAUGE + 0.013, -GAUGE - 0.013):
                out = 1.0 if side > 0 else -1.0
                v = side + out * 0.0006
                corners = [
                    (u - 0.03, v, low + 0.002),
                    (u + 0.03, v, low + 0.002),
                    (u + 0.014, v, r - 0.016),
                    (u - 0.014, v, r - 0.016),
                ]
                m.faces.append(Face(corners, e.frame, (0.0, out, 0.0)))
            parts.axle_box(m, u, r, GAUGE + 0.014, shade(e.frame, 1.2))


def _bogies(m: Model, e: Era, h: float, low: float) -> None:
    """Two bogies under the ends, their side frames round the wheels with coil springs over the
    axle boxes; far out a dark block for each."""
    r = e.wheel
    centre = h - 0.115
    with m.coarse():
        for c in (centre, -centre):
            m.box(
                (c - 0.085, c + 0.085),
                (-GAUGE - 0.016, GAUGE + 0.016),
                (r - 0.012, r + 0.016),
                FRAME,
            )
    if not keeping_fine():
        return
    with m.fine():
        for c in (centre, -centre):
            m.box(
                (c - 0.03, c + 0.03),
                (-GAUGE + 0.02, GAUGE - 0.02),
                (r + 0.012, low),
                shade(FRAME, 1.1),
            )
            for side in (GAUGE + 0.013, -GAUGE - 0.013):
                out = 1.0 if side > 0 else -1.0
                inner, outer = sorted((side, side + out * 0.008))
                m.box((c - 0.088, c + 0.088), (inner, outer), (r + 0.004, r + 0.018), FRAME)
                m.box((c - 0.03, c + 0.03), (inner, outer), (r - 0.012, r + 0.004), FRAME)
                for u in (c - 0.045, c + 0.045):
                    m.box(
                        (u - 0.016, u + 0.016),
                        (inner, outer + out * 0.004),
                        (r - 0.014, r + 0.006),
                        shade(FRAME, 1.3),
                    )
                    start = len(m.faces)
                    m.cylinder_up(u, 0.008, (r + 0.018, low), (96, 92, 70))
                    m.move(start, 0.0, side + out * 0.004)
                parts.plate(
                    m, (c - 0.026, c + 0.026), (r - 0.008, r), outer + out * 0.0006, (190, 180, 60)
                )


def _brakes(m: Model, e: Era, axles: list[float], gear: str) -> None:
    """Brake blocks at the wheels, and on two-axle wagons the lever along the solebar."""
    dark = shade(e.frame, 1.4)
    for u in axles:
        for v in (GAUGE + 0.001, -GAUGE - 0.001):
            for at in (u - e.wheel - 0.006, u + e.wheel + 0.006):
                if gear == "bogies" and abs(at) < abs(u):
                    continue
                m.box(
                    (at - 0.004, at + 0.004),
                    (v - 0.007, v + 0.007),
                    (e.wheel * 0.5, e.wheel * 1.5),
                    dark,
                )
    if gear == "two":
        u = axles[0]
        for side in (GAUGE + 0.02, -GAUGE - 0.02):
            parts.bar(
                m,
                (-u * 0.45, e.floor - 0.034),
                (u * 0.45, e.floor - 0.042),
                0.004,
                side,
                shade(IRON, 2.0),
            )


def _buffers(m: Model, e: Era, h: float, z: float, beam: RGB | None) -> None:
    """Dumb buffers, the solebars' own timber ends, on the pioneers' wagons; sprung round buffers
    on a headstock after them; and a coupling hook between."""
    if e.dumb:
        for end in (h, -h):
            out = 1.0 if end > 0 else -1.0
            for v in (0.055, -0.055):
                m.box(
                    tuple(sorted((end, end + out * 0.022))),
                    (v - 0.014, v + 0.014),
                    (z - 0.016, z + 0.014),
                    OLD_FRAME,
                )
        return
    for end in (h, -h):
        parts.buffers(m, end, z, beam=beam or shade(e.frame, 1.15), width=WIDE - 0.004)


def _gangways(m: Model, e: Era, h: float, top: float) -> None:
    """Bellows at both ends of a coach, joining it to the next."""
    if e.generation < 4:
        return
    with m.fine():
        for end in (h, -h):
            out = 1.0 if end > 0 else -1.0
            m.box(
                tuple(sorted((end, end + out * 0.014))),
                (-0.042, 0.042),
                (e.floor + 0.004, top - 0.01),
                (40, 38, 38),
            )
            for k in range(3):
                z = e.floor + 0.01 + k * (top - e.floor - 0.03) / 3
                parts.front_plate(
                    m, end + out * 0.0146, (-0.042, 0.042), (z, z + 0.004), (70, 66, 64)
                )


def _shell(
    m: Model,
    h: float,
    z: tuple[float, float],
    color: RGB,
    panels: list[Panel],
    far: list[Panel] | None = None,
    round: float = 0.014,
    wide: float = WIDE,
) -> None:
    """A car's closed body `h` long each way from `z[0]` up to `z[1]` and `wide` each side of the
    middle, its top edges rounded up close, with patches of paint, glass or doors on both sides:
    `panels` at every zoom and `far` only far out. Far out the sides are laid as one mosaic of
    patches, so none hides under a side lying nearer than it; up close each patch lies on the
    side, painted straight after it, bigger patches under smaller ones, over a little grime
    along the foot of the side. It has no top: a roof goes over it, whose far end the top would
    be painted over."""
    z0, z1 = z
    with m.coarse():
        _box_ends(m, h, z, color, wide)
        _mosaic(m, h, z, color, panels + (far or []), wide)
    start = len(m.faces)
    with m.fine():
        m.body((-h, h), (-wide, wide), z, color, round)
    m.faces[start:] = [
        face for face in m.faces[start:] if min(c[2] for c in face.corners) < z1 - round - 1e-9
    ]
    if not keeping_fine():
        return
    grime: Panel = ((-h + 0.012, h - 0.012), (z0 + 0.001, z0 + 0.012), shade(color, 0.8))
    with m.fine():
        for (u0, u1), (a, b), tint in sorted([*panels, grime], key=_area, reverse=True):
            for v in (wide + 0.0003, -wide - 0.0003):
                parts.plate(m, (u0, u1), (a, min(b, z1 - round)), v, tint)


def _area(panel: Panel) -> float:
    (u0, u1), (z0, z1), _ = panel
    return (u1 - u0) * (z1 - z0)


def _box_ends(m: Model, h: float, z: tuple[float, float], color: RGB, wide: float) -> None:
    (z0, z1), u0, u1, v0, v1 = z, -h, h, -wide, wide
    m.faces += [
        Face([(u1, v0, z0), (u1, v1, z0), (u1, v1, z1), (u1, v0, z1)], color, (1, 0, 0)),
        Face([(u0, v0, z0), (u0, v0, z1), (u0, v1, z1), (u0, v1, z0)], color, (-1, 0, 0)),
    ]


def _mosaic(
    m: Model, h: float, z: tuple[float, float], color: RGB, panels: list[Panel], wide: float
) -> None:
    """Both sides of a body as patches side by side: the body's colour where no panel lies, and
    each panel's where it does, the smallest on top."""
    z0, z1 = z
    ordered = sorted(panels, key=_area, reverse=True)
    us = sorted({-h, h, *(min(h, max(-h, u)) for (a, b), _, _ in panels for u in (a, b))})
    zs = sorted({z0, z1, *(min(z1, max(z0, c)) for _, (a, b), _ in panels for c in (a, b))})
    for side in (wide, -wide):
        out = 1.0 if side > 0 else -1.0
        for za, zb in itertools.pairwise(zs):
            runs: list[list] = []
            for ua, ub in itertools.pairwise(us):
                cu, cz = (ua + ub) / 2, (za + zb) / 2
                tint = color
                for (pa, pb), (qa, qb), panel in ordered:
                    if pa <= cu <= pb and qa <= cz <= qb:
                        tint = panel
                if runs and runs[-1][2] == tint:
                    runs[-1][1] = ub
                else:
                    runs.append([ua, ub, tint])
            for ua, ub, tint in runs:
                corners = [(ua, side, za), (ub, side, za), (ub, side, zb), (ua, side, zb)]
                m.faces.append(Face(corners if side > 0 else corners[::-1], tint, (0.0, out, 0.0)))


def _crown(e: Era, top: float) -> float:
    """How high the crown of a car's arched roof stands over the top of its sides at `top`: low
    on the old wagons, higher later, and high and round on the old compartment coaches."""
    if e.generation in (2, 3):
        return top + 0.026
    return top + (0.016 if e.generation <= 2 else 0.022 if e.wood else 0.028)


def _hooded_roof(m: Model, h: float, top: float, crown: float, color: RGB) -> None:
    """A high arched roof whose ends curve down over the end walls like a hood, as on the old
    compartment coaches, with rain strips across it up close."""
    half = WIDE + 0.006
    eaves = top - 0.002
    bend = 0.045
    with m.coarse():
        m.box((-h - 0.004, h + 0.004), (-half, half), (top, crown - 0.008), color)
        for end in (h - bend * 0.5, -h + bend * 0.5):
            m.box((end - bend * 0.5, end + bend * 0.5), (-half, half), (top, crown - 0.014), color)
    if not keeping_fine():
        return
    arc = 12
    steps = 6

    def section(u: float, rise: float) -> tuple[float, list[tuple[float, float]]]:
        return (
            u,
            [
                (half * math.cos(math.pi * j / arc), eaves + rise * math.sin(math.pi * j / arc))
                for j in range(arc + 1)
            ],
        )

    full = crown - eaves
    sections = []
    for k in range(steps, -1, -1):
        t = k / steps
        sections.append(section(-h + bend - (bend + 0.004) * t, full * math.sqrt(1 - t**2)))
    for k in range(steps + 1):
        t = k / steps
        sections.append(section(h - bend + (bend + 0.004) * t, full * math.sqrt(1 - t**2)))
    with m.fine():
        m.loft(sections, color)
        ribs = max(3, round((2 * h - 2 * bend) / 0.08))
        for k in range(ribs):
            u = -h + bend + (2 * h - 2 * bend) * k / (ribs - 1)
            m.vault(
                (u - 0.002, u + 0.002), half + 0.0012, (eaves, crown + 0.0012), shade(color, 0.93)
            )
        m.box(
            (-h + bend, h - bend),
            (-half - 0.0015, -half),
            (eaves - 0.004, eaves + 0.002),
            shade(color, 0.7),
        )
        m.box(
            (-h + bend, h - bend),
            (half, half + 0.0015),
            (eaves - 0.004, eaves + 0.002),
            shade(color, 0.7),
        )


def _coach_ends(m: Model, e: Era, h: float, body: RGB, window: RGB) -> None:
    """The ends of a compartment coach: two windows in each end wall, beading round them, and a
    lamp iron and steps up to the roof at one end."""
    if not keeping_fine():
        return
    floor, top = e.floor, e.top
    low, high = floor + (top - floor) * 0.52, top - 0.02
    with m.fine():
        for end in (h, -h):
            out = 1.0 if end > 0 else -1.0
            for v in (-0.04, 0.04):
                parts.front_plate(
                    m,
                    end + out * 0.0005,
                    (v - 0.024, v + 0.024),
                    (low - 0.004, high + 0.004),
                    shade(body, 0.62),
                )
                parts.front_plate(m, end + out * 0.001, (v - 0.02, v + 0.02), (low, high), window)
                parts.front_plate(
                    m,
                    end + out * 0.0015,
                    (v - 0.016, v - 0.008),
                    (high - 0.016, high - 0.004),
                    shade(window, 1.5),
                )
            parts.front_plate(
                m, end + out * 0.0005, (-0.07, 0.07), (low - 0.014, low - 0.01), shade(body, 0.62)
            )
            parts.front_plate(
                m,
                end + out * 0.0005,
                (-0.07, 0.07),
                (floor + 0.006, floor + 0.01),
                shade(body, 0.62),
            )
            m.box(
                tuple(sorted((end, end + out * 0.006))),
                (-0.004, 0.004),
                (top - 0.03, top - 0.012),
                IRON,
            )
        for k in range(3):
            z = floor + 0.02 + k * (top - floor - 0.03) / 3
            m.box((h, h + 0.008), (0.05, 0.066), (z, z + 0.004), IRON)


def _footboards(m: Model, e: Era, h: float) -> None:
    """Long boards along both sides under the doors, to step up into the compartments."""
    floor = e.floor
    for v in ((WIDE, WIDE + 0.014), (-WIDE - 0.014, -WIDE)):
        m.box((-h + 0.012, h - 0.012), v, (floor - 0.017, floor - 0.012), shade(FRAME, 1.4))
    with m.fine():
        for v in ((WIDE, WIDE + 0.004), (-WIDE - 0.004, -WIDE)):
            count = max(3, round(2 * h / 0.1))
            for k in range(count):
                u = -h + 0.03 + (2 * h - 0.06) * k / (count - 1)
                m.box((u - 0.003, u + 0.003), v, (floor - 0.012, floor + 0.004), IRON)


def _coach_roof(m: Model, e: Era, h: float, top: float, color: RGB) -> None:
    """A coach's roof: hooded over the ends on the old compartment coaches, with a clerestory
    along it in the 1900s, and plainly arched after."""
    if e.generation in (2, 3):
        _hooded_roof(m, h, top, _crown(e, top), color)
    elif e.generation == 4:
        _clerestory(m, e, h, top, color)
    else:
        _arched_roof(m, e, h, top, color)


# Shapes ----------------------------------------------------------------------------------------


def _prism(
    m: Model, outline: list[tuple[float, float]], v: float, color: RGB, sides: RGB | None = None
) -> None:
    """A shape drawn round `outline`, (u, z) points in order, stood across the track from `-v`
    to `v`: its two flat sides in `sides`, or `color`, and its edges in `color`."""
    if m.skipping:
        return
    cu = sum(u for u, _ in outline) / len(outline)
    cz = sum(z for _, z in outline) / len(outline)
    flat = sides or color
    m.faces.append(Face([(u, v, z) for u, z in outline], flat, (0.0, 1.0, 0.0)))
    m.faces.append(Face([(u, -v, z) for u, z in reversed(outline)], flat, (0.0, -1.0, 0.0)))
    for (au, az), (bu, bz) in zip(outline, outline[1:] + outline[:1], strict=True):
        du, dz = bu - au, bz - az
        length = math.hypot(du, dz)
        if length < 1e-9:
            continue
        nu, nz = dz / length, -du / length
        if nu * ((au + bu) / 2 - cu) + nz * ((az + bz) / 2 - cz) < 0:
            nu, nz = -nu, -nz
        m.faces.append(
            Face([(au, -v, az), (bu, -v, bz), (bu, v, bz), (au, v, az)], color, (nu, 0.0, nz))
        )


def _shape_on_side(m: Model, outline: list[tuple[float, float]], v: float, color: RGB) -> None:
    """A flat patch of any (u, z) outline on both sides `v` out, up close."""
    if not keeping_fine():
        return
    with m.fine():
        for side in (v, -v):
            out = 1.0 if side > 0 else -1.0
            corners = [(u, side, z) for u, z in (outline if side > 0 else outline[::-1])]
            m.faces.append(Face(corners, color, (0.0, out, 0.0)))


def _planked(
    m: Model,
    u: tuple[float, float],
    z: tuple[float, float],
    v: float,
    color: RGB,
    board: float = 0.016,
) -> None:
    """Up close, the boards of a wooden side, each a shade of its own with a dark seam between."""
    if not keeping_fine():
        return
    (u0, u1), (z0, z1) = u, z
    count = max(2, round((z1 - z0) / board))
    step = (z1 - z0) / count
    seam = shade(color, 0.62)
    with m.fine():
        for side in (v, -v):
            for k in range(count):
                a = z0 + step * k
                parts.plate(
                    m, (u0, u1), (a + 0.0012, a + step), side, shade(color, PLANK_SHADES[k % 8])
                )
                parts.plate(m, (u0, u1), (a, a + 0.0012), side, seam)


def _strapped(
    m: Model, h: float, z: tuple[float, float], v: float, door: float, color: RGB = IRON
) -> None:
    """The ironwork of a wooden side: corner plates at the ends, and a door in the middle
    `door` wide each way between two upright straps, braced from the bottom corners."""
    if not keeping_fine():
        return
    z0, z1 = z
    with m.fine():
        for side in (v + 0.0012, -v - 0.0012):
            for end in (-h + 0.012, h - 0.012):
                parts.plate(m, (end - 0.006, end + 0.006), (z0, z1), side, color)
            for at in (-door, door):
                parts.plate(m, (at - 0.004, at + 0.004), (z0, z1), side, color)
            out = 1.0 if side > 0 else -1.0
            for a, b in ((-h + 0.018, -door - 0.006), (h - 0.018, door + 0.006)):
                parts.bar(m, (a, z0 + 0.004), (b, z1 - 0.004), 0.006, side + out * 0.0006, color)
            parts.plate(m, (-door + 0.004, door - 0.004), (z1 - 0.008, z1 - 0.004), side, color)


def _ribbed(
    m: Model, h: float, z: tuple[float, float], v: float, color: RGB, every: float = 0.055
) -> None:
    """The stanchions of a steel side standing out of it, each catching the light on one edge
    and casting a thin shadow on the other, a rail along its top, and rivets along its foot."""
    if not keeping_fine():
        return
    z0, z1 = z
    count = max(3, round(2 * h / every) + 1)
    light, dark = shade(color, 1.35), shade(color, 0.6)
    with m.fine():
        for side in (v + 0.0004, -v - 0.0004):
            for k in range(count):
                u = -h + 0.012 + (2 * h - 0.024) * k / (count - 1)
                parts.plate(m, (u - 0.004, u + 0.003), (z0, z1 - 0.008), side, light)
                parts.plate(m, (u + 0.003, u + 0.006), (z0, z1 - 0.008), side, dark)
            parts.plate(
                m, (-h + 0.006, h - 0.006), (z1 - 0.008, z1 - 0.001), side, shade(color, 1.22)
            )
            parts.plate(m, (-h + 0.006, h - 0.006), (z1 - 0.01, z1 - 0.008), side, dark)
    parts.rivets(m, (-h + 0.012, h - 0.012), z0 + 0.006, v + 0.0008, shade(color, 0.7), count * 2)


def _open_box(m: Model, e: Era, h: float, top: float, color: RGB) -> None:
    """The body of an open wagon from the floor up to `top`: wooden and strapped, or steel and
    ribbed, its inside dark when it carries nothing."""
    floor = e.floor
    m.body((-h, h), (-WIDE, WIDE), (floor, top), color, round=0.004)
    m.box(
        (-h + 0.012, h - 0.012),
        (-WIDE + 0.008, WIDE - 0.008),
        (top - 0.0, top + 0.0015),
        shade(color, 0.4),
    )
    if e.wood:
        _planked(m, (-h + 0.008, h - 0.008), (floor + 0.003, top - 0.006), WIDE, color)
        _strapped(m, h, (floor + 0.004, top - 0.004), WIDE, min(0.05, h * 0.25))
    else:
        _ribbed(m, h, (floor + 0.002, top), WIDE, color)
    if keeping_fine():
        with m.fine():
            for v in (WIDE + 0.0002, -WIDE - 0.0002):
                parts.plate(
                    m, (-h + 0.006, h - 0.006), (floor + 0.001, floor + 0.01), v, shade(color, 0.78)
                )
            for end in (h, -h):
                out = 1.0 if end > 0 else -1.0
                inner, outer = sorted((end, end + out * 0.004))
                m.box((inner, outer), (-WIDE, WIDE), (top - 0.008, top), shade(color, 1.15))


def _heaped(m: Model, h: float, top: float, load: RGB, rise: float = 0.035) -> None:
    """A load heaped over an open wagon's sides: a block and a ridge far out, lumps up close."""
    inside = (-h + 0.014, h - 0.014)
    with m.coarse():
        m.box(inside, (-WIDE + 0.01, WIDE - 0.01), (top - 0.005, top + rise * 0.45), load)
        m.box((inside[0] + 0.04, inside[1] - 0.04), (-0.045, 0.045), (top, top + rise * 0.85), load)
    with m.fine():
        for a, b in _lengths(inside):
            m.box(
                (a, b), (-WIDE + 0.008, WIDE - 0.008), (top - 0.02, top + 0.004), shade(load, 0.75)
            )
    parts.lumps(m, inside, (-WIDE + 0.008, WIDE - 0.008), top, load, 0.02, rise)


def _lengths(u: tuple[float, float], longest: float = 0.06) -> list[tuple[float, float]]:
    """`u` cut into equal lengths no longer than `longest`: a long flat part drawn as short ones,
    so the small parts lying on it are painted after each, not hidden under one painted late."""
    u0, u1 = u
    count = max(1, math.ceil((u1 - u0) / longest))
    return [(u0 + (u1 - u0) * k / count, u0 + (u1 - u0) * (k + 1) / count) for k in range(count)]


# Open wagons and hoppers ---------------------------------------------------------------------


def _open_wagon(m: Model, good: Good, full: bool, e: Era) -> None:
    """Coal, ore and the like: low wooden wagons strapped in iron at first, then riveted steel
    wagons, and from the 1950s hoppers on bogies, their pockets sloping down to the chutes."""
    body, load = HOPPERS[good]
    if e.wood:
        body = shade(body, 1.1) if good != Good.COAL else OLD_HOPPER
    h = e.half
    _chassis(m, e, h, _freight_gear(e), solebars=not e.bogies)
    if e.bogies:
        _hopper_body(m, e, h, body)
        top = e.top - 0.01
    else:
        top = e.floor + (0.075 if e.generation <= 2 else 0.095 if e.wood else 0.12)
        _open_box(m, e, h, top, body)
        parts.end_ladder(m, h, (e.floor, top))
        parts.brake_wheel(m, -h, top - 0.02)
    if full:
        _heaped(m, h, top, load)


def _hopper_body(m: Model, e: Era, h: float, color: RGB) -> None:
    """A bogie hopper: a tall box over the bogies whose floor slopes down into two deep pockets
    between them, ending in chutes over the track."""
    top = e.top - 0.01
    floor = e.floor
    inner = h - 0.2
    low = 0.032
    m.body((-h, h), (-WIDE, WIDE), (floor, top), color, round=0.004)
    for a, b in _lengths((-h + 0.012, h - 0.012)):
        m.box((a, b), (-WIDE + 0.008, WIDE - 0.008), (top, top + 0.0015), shade(color, 0.4))
    for sign in (1.0, -1.0):
        outline = [
            (sign * inner, floor + 0.001),
            (sign * 0.006, floor + 0.001),
            (sign * 0.05, low + 0.014),
            (sign * (inner - 0.06), low + 0.014),
        ]
        _prism(m, outline, WIDE - 0.004, shade(color, 1.08))
        chute = [
            (sign * 0.052, low + 0.015),
            (sign * (inner - 0.062), low + 0.015),
            (sign * (inner - 0.07), low),
            (sign * 0.06, low),
        ]
        _prism(m, chute, 0.055, shade(color, 0.7))
    _ribbed(m, h, (floor, top), WIDE, color, 0.06)
    if keeping_fine():
        with m.fine():
            for sign in (1.0, -1.0):
                for side in (WIDE - 0.0034, -WIDE + 0.0034):
                    a, b = sorted((sign * (inner - 0.004), sign * 0.016))
                    parts.plate(m, (a, b), (floor - 0.006, floor - 0.001), side, shade(color, 1.25))
    parts.end_ladder(m, h, (floor, top))
    with m.fine():
        for end in (h - 0.004, -h + 0.004):
            out = 1.0 if end > 0 else -1.0
            m.box(
                tuple(sorted((end, end + out * 0.03))),
                (-WIDE + 0.01, WIDE - 0.01),
                (floor - 0.004, floor + 0.002),
                shade(FRAME, 1.5),
            )
            parts.handrail(
                m,
                tuple(sorted((end, end + out * 0.028))),
                floor + 0.04,
                WIDE - 0.012,
                parts.BRIGHT,
                2,
            )


# Covered hoppers -----------------------------------------------------------------------------


def _grain_wagon(m: Model, good: Good, full: bool, e: Era) -> None:
    """Grain, sugar and cement: open wagons heaped with it before steel, then covered hoppers
    with hatches along the roof and chutes under the body."""
    body, load = COVERED_HOPPERS[good]
    h = e.half
    if e.wood:
        _chassis(m, e, h, _freight_gear(e))
        top = e.floor + (0.075 if e.generation <= 2 else 0.095)
        _open_box(m, e, h, top, shade(body, 1.05))
        if full:
            _heaped(m, h, top, load, 0.028)
        parts.brake_wheel(m, -h, top - 0.02)
        return
    _chassis(m, e, h, _freight_gear(e), solebars=not e.bogies)
    floor, top = e.floor, e.top
    m.body((-h, h), (-WIDE, WIDE), (floor, top), body, round=0.03)
    if e.bogies:
        inner = h - 0.2
        for sign in (1.0, -1.0):
            outline = [
                (sign * inner, floor + 0.001),
                (sign * 0.012, floor + 0.001),
                (sign * 0.035, 0.05),
                (sign * (inner - 0.035), 0.05),
            ]
            _prism(m, outline, WIDE - 0.008, body)
            u = sign * (inner + 0.012) / 2
            m.box((u - 0.022, u + 0.022), (-0.03, 0.03), (0.03, 0.051), shade(body, 0.5))
    else:
        for u in (-h * 0.45, h * 0.45):
            m.box(
                (u - 0.03, u + 0.03), (-0.04, 0.04), (floor - 0.03, floor + 0.001), shade(body, 0.7)
            )
    _ribbed(m, h, (floor, top - 0.03), WIDE, body, 0.07)
    with m.fine():
        hatches = max(2, round(h / 0.1))
        for k in range(hatches):
            u = -h + 0.05 + (2 * h - 0.1) * k / max(1, hatches - 1)
            m.box(
                (u - 0.022, u + 0.022),
                (-0.028, 0.028),
                (top + 0.002, top + 0.01),
                shade(body, 0.78),
            )
        m.box((-h + 0.02, h - 0.02), (-0.012, 0.012), (top + 0.01, top + 0.013), (150, 150, 150))
    parts.ladder(m, h - 0.025, (floor, top - 0.03), WIDE + 0.001)
    if full and keeping_fine():
        with m.fine():
            for v in (WIDE + 0.0012, -WIDE - 0.0012):
                parts.plate(m, (-0.05, 0.05), (top - 0.07, top - 0.045), v, shade(load, 0.9))


# Vans --------------------------------------------------------------------------------------


def _van_body(
    m: Model, e: Era, h: float, body: RGB, stripe: RGB, full: bool, slatted: RGB | None = None
) -> None:
    """A covered van: a wooden one planked and braced with a sliding door, a steel one ribbed,
    and from the 1970s one whose whole sides slide open; under an arched roof. Loaded, the door
    stands open on crates in the good's colours."""
    floor, top = e.floor, e.top
    door = min(0.065, h * 0.28)
    if slatted is not None:
        far: list[Panel] = [
            ((-h + 0.02, h - 0.02), (floor + 0.06, top - 0.03), slatted if full else WINDOW)
        ]
        _shell(m, h, (floor, top), body, [], far)
        _arched_roof(m, e, h, top, e.roof)
        return
    stripes: list[Panel] = []
    if e.generation < 7:
        stripes = [
            ((-h + 0.014, -door - 0.02), (top - 0.05, top - 0.034), stripe),
            ((door * 3 + 0.016, h - 0.014), (top - 0.05, top - 0.034), stripe),
        ]
    far = [((-door, door), (floor + 0.01, top - 0.02), shade(body, 0.7) if full else WINDOW)]
    _shell(m, h, (floor, top), body, stripes, far)
    _arched_roof(m, e, h, top, e.roof)
    if e.generation == 7:
        _sliding_walls(m, h, floor, top, body, stripe, full)
        return
    if e.wood:
        _planked(
            m,
            (-h + 0.012, h - 0.012),
            (floor + 0.004, top - 0.016),
            WIDE,
            body,
            0.014 if e.generation > 2 else 0.018,
        )
        _strapped(m, h, (floor + 0.004, top - 0.016), WIDE, door + 0.006)
    else:
        _ribbed(m, h, (floor + 0.003, top - 0.016), WIDE, body, 0.05)
    if keeping_fine():
        with m.fine():
            for v in (WIDE + 0.0014, -WIDE - 0.0014):
                out = 1.0 if v > 0 else -1.0
                parts.plate(m, (-door - 0.01, door * 3 + 0.01), (top - 0.02, top - 0.015), v, IRON)
                parts.plate(
                    m, (-door - 0.01, door * 3 + 0.01), (floor + 0.002, floor + 0.007), v, IRON
                )
                if full:
                    parts.plate(m, (-door, door), (floor + 0.008, top - 0.02), v, shade(body, 0.25))
                    _crates(
                        m,
                        (-door + 0.004, door - 0.004),
                        (floor + 0.008, top - 0.032),
                        v + out * 0.0004,
                        stripe,
                    )
                    shut = (door + 0.002, 3 * door + 0.002)
                else:
                    shut = (-door, door)
                at = v + out * 0.0012
                parts.plate(m, shut, (floor + 0.006, top - 0.018), at, shade(body, 0.92))
                if e.wood:
                    parts.bar(
                        m,
                        (shut[0] + 0.005, floor + 0.01),
                        (shut[1] - 0.005, top - 0.022),
                        0.005,
                        at + out * 0.0005,
                        IRON,
                    )
                    parts.bar(
                        m,
                        (shut[0] + 0.005, top - 0.022),
                        (shut[1] - 0.005, floor + 0.01),
                        0.005,
                        at + out * 0.0005,
                        IRON,
                    )
                else:
                    for k in range(1, 4):
                        u = shut[0] + (shut[1] - shut[0]) * k / 4
                        parts.plate(
                            m,
                            (u - 0.002, u + 0.002),
                            (floor + 0.008, top - 0.02),
                            at + out * 0.0005,
                            shade(body, 1.2),
                        )
                parts.plate(
                    m,
                    (shut[0] + 0.004, shut[0] + 0.01),
                    ((floor + top) / 2 - 0.01, (floor + top) / 2 + 0.01),
                    at + out * 0.001,
                    IRON,
                )
    parts.end_ladder(m, h, (floor + 0.01, top - 0.01))
    parts.brake_wheel(m, -h, top - 0.04)


def _crates(m: Model, u: tuple[float, float], z: tuple[float, float], v: float, tint: RGB) -> None:
    """Crates stacked inside an open door, in the good's colour and darker."""
    (u0, u1), (z0, z1) = u, z
    rows = 2
    for row in range(rows):
        a = z0 + (z1 - z0) * row / rows
        b = z0 + (z1 - z0) * (row + 1) / rows - 0.003
        for k, (c, d) in enumerate(((u0, (u0 + u1) / 2 - 0.002), ((u0 + u1) / 2 + 0.002, u1))):
            color = tint if (row + k) % 2 else shade(tint, 0.78)
            parts.plate(m, (c, d), (a, b), v, color)
            parts.plate(
                m,
                (c, d),
                ((a + b) / 2 - 0.0015, (a + b) / 2 + 0.0015),
                v * 1.0002,
                shade(color, 0.6),
            )


def _sliding_walls(
    m: Model, h: float, floor: float, top: float, body: RGB, stripe: RGB, full: bool
) -> None:
    """Today's van whose sides are four tall panels sliding along rails at the top and bottom,
    a stripe in the good's colours across them; loaded, one stands open on the pallets."""
    if not keeping_fine():
        return
    panels = 4
    step = (2 * h - 0.03) / panels
    with m.fine():
        for v in (WIDE + 0.0014, -WIDE - 0.0014):
            out = 1.0 if v > 0 else -1.0
            parts.plate(m, (-h + 0.01, h - 0.01), (top - 0.014, top - 0.006), v, shade(body, 0.7))
            parts.plate(
                m, (-h + 0.01, h - 0.01), (floor + 0.002, floor + 0.01), v, shade(body, 0.7)
            )
            for k in range(panels):
                a = -h + 0.015 + step * k
                b = a + step - 0.003
                if full and k == 1:
                    parts.plate(m, (a, b), (floor + 0.01, top - 0.014), v, shade(body, 0.25))
                    _crates(
                        m,
                        (a + 0.004, b - 0.004),
                        (floor + 0.012, top - 0.03),
                        v + out * 0.0004,
                        stripe,
                    )
                    continue
                at = v + out * (0.003 if k % 2 else 0.0)
                parts.plate(m, (a, b), (floor + 0.01, top - 0.014), at, body)
                for j in range(1, 5):
                    u = a + (b - a) * j / 5
                    parts.plate(
                        m,
                        (u - 0.0015, u + 0.0015),
                        (floor + 0.014, top - 0.018),
                        at + out * 0.0004,
                        shade(body, 0.9),
                    )
                parts.plate(m, (a, b), (top - 0.05, top - 0.036), at + out * 0.0008, stripe)


def _arched_roof(m: Model, e: Era, h: float, top: float, color: RGB) -> None:
    """An arched roof over a van or coach, overhanging its ends, with rain strips across it up
    close: low on the old wagons, higher later."""
    crown = _crown(e, top)
    with m.coarse():
        m.box((-h - 0.008, h + 0.008), (-WIDE - 0.006, WIDE + 0.006), (top, crown - 0.006), color)
    with m.fine():
        m.vault((-h - 0.008, h + 0.008), WIDE + 0.006, (top + 0.004, crown), color)
        ribs = max(3, round(2 * h / 0.07))
        for k in range(ribs):
            u = -h + 0.02 + (2 * h - 0.04) * k / (ribs - 1)
            m.vault(
                (u - 0.003, u + 0.003),
                WIDE + 0.0075,
                (top + 0.004, crown + 0.0015),
                shade(color, 0.82),
            )


def _van(m: Model, good: Good, full: bool, e: Era) -> None:
    body, stripe = VANS[good]
    h = e.half
    _chassis(m, e, h, _freight_gear(e))
    _van_body(m, e, h, body, stripe, full)


def _reefer(m: Model, good: Good, full: bool, e: Era) -> None:
    """A refrigerated van, pale and insulated: ice hatches over its ends on the roof, and from
    the 1950s a cooling unit behind a grille at one end instead."""
    body, stripe = VANS[good]
    h = e.half
    _chassis(m, e, h, _freight_gear(e))
    _van_body(m, e, h, body, stripe, full)
    crown = _crown(e, e.top)
    with m.fine():
        if e.generation <= 5:
            for u in (-h + 0.04, h - 0.04):
                for v in (-0.04, 0.04):
                    m.box(
                        (u - 0.02, u + 0.02),
                        (v - 0.02, v + 0.02),
                        (crown - 0.004, crown + 0.006),
                        ICE_HATCH,
                    )
        else:
            u0, u1 = -h + 0.015, -h + 0.075
            parts.louvres(
                m, (u0, u1), (e.floor + 0.03, e.top - 0.05), WIDE + 0.002, (150, 150, 150), 6
            )
            m.box((-0.05, 0.05), (-0.03, 0.03), (crown - 0.004, crown + 0.008), ICE_HATCH)


def _boxcar(m: Model, good: Good, full: bool, e: Era) -> None:
    body, stripe = {
        Good.GOODS: (BOXCAR, (190, 150, 100)),
        Good.CANS: (BOXCAR, CANS_STRIPE),
        Good.BANANAS: (BANANA_VAN, (110, 150, 50)),
        Good.BREAD: (BREAD_VAN, (236, 200, 140)),
    }[good]
    h = e.half
    _chassis(m, e, h, _freight_gear(e))
    _van_body(m, e, h, body, stripe, full)


def _stock_car(m: Model, good: Good, full: bool, e: Era) -> None:
    """A cattle wagon with slatted sides: the animals show through the gaps, two decks of them
    for smaller beasts on the bogie wagons."""
    body, animal = VANS[good]
    h = e.half
    _chassis(m, e, h, _freight_gear(e))
    floor, top = e.floor, e.top
    _van_body(m, e, h, body, animal, full, slatted=animal)
    if not keeping_fine():
        return
    decks = 2 if e.bogies and good != Good.CATTLE else 1
    with m.fine():
        for v in (WIDE + 0.0006, -WIDE - 0.0006):
            out = 1.0 if v > 0 else -1.0
            parts.plate(
                m, (-h + 0.012, h - 0.012), (floor + 0.008, top - 0.016), v, shade(body, 0.25)
            )
            if full:
                for deck in range(decks):
                    low = floor + 0.012 + deck * (top - floor) / decks
                    high = low + (top - floor) / decks * (0.5 if good == Good.CHICKENS else 0.68)
                    count = max(3, round(2 * h / 0.09))
                    for k in range(count):
                        u = -h + 0.04 + k * (2 * h - 0.08) / max(1, count - 1)
                        parts.plate(
                            m, (u - 0.022, u + 0.022), (low, high), v + out * 0.0004, animal
                        )
                        parts.plate(
                            m,
                            (u + 0.012, u + 0.03),
                            (high - 0.024, high + 0.01),
                            v + out * 0.0008,
                            shade(animal, 0.85),
                        )
            slats = round((top - floor) / 0.024)
            for k in range(slats):
                z = floor + 0.012 + k * (top - floor - 0.03) / slats
                parts.plate(m, (-h + 0.012, h - 0.012), (z, z + 0.011), v + out * 0.0014, body)
            posts = max(3, round(2 * h / 0.08))
            for k in range(posts):
                u = -h + 0.012 + k * (2 * h - 0.036) / (posts - 1)
                parts.plate(
                    m,
                    (u, u + 0.012),
                    (floor + 0.004, top - 0.016),
                    v + out * 0.0018,
                    shade(body, 0.8),
                )
    parts.brake_wheel(m, -h, top - 0.04)


def _mail_van(m: Model, good: Good, full: bool, e: Era) -> None:
    """A travelling post office: a coach-long van in the mail's purple with a gilt band, a few
    windows to sort by, a letter box, and on the older ones the net that catches mail bags on
    the run."""
    h = e.coach_half
    _chassis(m, e, h, _coach_gear(e), frame=FRAME if e.generation > 1 else None)
    floor, top = e.floor, e.top + 0.005
    door = 0.04
    glass = LIT_WINDOW if full else WINDOW
    panels: list[Panel] = [((-h + 0.012, h - 0.012), (top - 0.034, top - 0.026), BRASS)]
    panels.append(
        ((-door, door), (floor + 0.012, top - 0.04), shade(MAIL_VAN, 0.7) if full else WINDOW)
    )
    count = max(1, round((h - door - 0.04) / 0.07))
    for k in range(count):
        for sign in (1.0, -1.0):
            u = sign * (door + 0.04 + k * 0.07)
            panels.append(((u - 0.02, u + 0.02), (top - 0.075, top - 0.045), glass))
    _shell(m, h, (floor, top), MAIL_VAN, panels)
    _coach_roof(m, e, h, top, e.livery[2])
    if e.generation <= 3:
        _footboards(m, e, h)
    if e.wood:
        _planked(m, (-h + 0.012, h - 0.012), (floor + 0.004, top - 0.036), WIDE, MAIL_VAN, 0.02)
    if keeping_fine():
        with m.fine():
            for v in (WIDE + 0.0012, -WIDE - 0.0012):
                out = 1.0 if v > 0 else -1.0
                parts.plate(
                    m,
                    (door + 0.012, door + 0.03),
                    (floor + 0.05, floor + 0.056),
                    v,
                    (236, 228, 200),
                )
                parts.plate(
                    m, (-door + 0.004, door - 0.004), (top - 0.065, top - 0.06), v * 1.0003, BRASS
                )
                if 3 <= e.generation <= 5:
                    u = -h + 0.05
                    parts.bar(
                        m,
                        (u, floor + 0.03),
                        (u - 0.035, floor + 0.075),
                        0.004,
                        v + out * 0.012,
                        IRON,
                    )
                    parts.plate(
                        m,
                        (u - 0.055, u - 0.025),
                        (floor + 0.06, floor + 0.1),
                        v + out * 0.0122,
                        (200, 190, 160),
                    )
    _gangways(m, e, h, top)


# Coaches -------------------------------------------------------------------------------------


def _coach(m: Model, good: Good, full: bool, e: Era) -> None:
    window = LIT_WINDOW if full else WINDOW
    if e.generation == 1:
        _stagecoaches(m, e, window)
        return
    h = e.coach_half
    body, band, roof = e.livery
    if e.generation <= 3:
        _chassis(m, e, h, _coach_gear(e), frame=FRAME)
        _compartments(m, e, h, body, band, window)
        _coach_ends(m, e, h, body, window)
        _footboards(m, e, h)
    else:
        _chassis(m, e, h, _coach_gear(e))
        _saloon(m, e, h, body, band, window)
    _coach_roof(m, e, h, e.top, roof)
    _gangways(m, e, h, e.top)


def _stagecoaches(m: Model, e: Era, window: RGB) -> None:
    """The pioneers' first-class carriage: three stagecoach bodies on one frame, yellow below and
    black above with curved lower panels, luggage strapped on the roof and a guard's seat."""
    h = e.coach_half
    _chassis(m, e, h, "two")
    yellow, black, _ = e.livery
    floor, top = e.floor + 0.006, e.top
    width = 2 * h / 3
    for k in range(3):
        c = -h + width * (k + 0.5)
        a, b = c - width / 2 + 0.006, c + width / 2 - 0.006
        bend = 0.025
        outline = [
            (a + bend * 0.6, floor),
            (b - bend * 0.6, floor),
            (b, floor + bend),
            (b, top),
            (a, top),
            (a, floor + bend),
        ]
        _prism(m, outline, WIDE - 0.004, yellow)
        m.box((a - 0.003, b + 0.003), (-WIDE + 0.001, WIDE - 0.001), (top, top + 0.008), black)
        m.panel((a + 0.004, b - 0.004), (top - 0.055, top - 0.004), WIDE - 0.0035, black)
        m.panel((c - 0.016, c + 0.016), (top - 0.05, top - 0.012), WIDE - 0.003, window)
        _shape_on_side(
            m,
            [
                (a + bend * 0.6 + 0.006, floor + 0.006),
                (b - bend * 0.6 - 0.006, floor + 0.006),
                (b - 0.006, floor + bend),
                (b - 0.006, top - 0.062),
                (a + 0.006, top - 0.062),
                (a + 0.006, floor + bend),
            ],
            WIDE - 0.0032,
            shade(yellow, 0.82),
        )
        with m.fine():
            m.box(
                (c - width * 0.35, c + width * 0.3),
                (-0.05, 0.05),
                (top + 0.008, top + 0.03),
                (110, 78, 48),
            )
            m.box(
                (c - width * 0.35, c + width * 0.3),
                (-0.052, 0.052),
                (top + 0.018, top + 0.021),
                IRON,
            )
            for v in (WIDE - 0.003, -WIDE + 0.003):
                parts.plate(
                    m, (c + 0.018, c + 0.024), (floor + 0.04, floor + 0.046), v * 1.001, BRASS
                )
    with m.fine():
        m.box((h - 0.03, h + 0.005), (-0.04, 0.04), (top + 0.008, top + 0.02), shade(black, 1.4))
        m.box((h - 0.006, h + 0.006), (-0.04, 0.04), (top + 0.02, top + 0.05), shade(black, 1.4))


def _compartments(m: Model, e: Era, h: float, body: RGB, band: RGB, window: RGB) -> None:
    """A compartment coach: a door to each compartment with its drop light between two windows,
    the panels beaded round in a darker shade, lighter lower panels, brass handles, and oil lamps
    standing on the roof."""
    floor, top = e.floor, e.top
    count = 4 if e.generation == 2 else 5
    step = (2 * h - 0.02) / count
    low, high = floor + (top - floor) * 0.52, top - 0.02
    bead = shade(body, 0.62)
    panels: list[Panel] = [((-h + 0.012, h - 0.012), (low - 0.012, low - 0.007), band)]
    for k in range(count):
        c = -h + 0.01 + step * (k + 0.5)
        panels.append(((c - step * 0.13, c + step * 0.13), (low, high), window))
        for side in (-1.0, 1.0):
            u = c + side * step * 0.33
            panels.append(((u - step * 0.1, u + step * 0.1), (low + 0.008, high), window))
    _shell(m, h, (floor, top), body, panels, round=0.003)
    if not keeping_fine():
        return
    with m.fine():
        for v in (WIDE + 0.0012, -WIDE - 0.0012):
            for k in range(count):
                c = -h + 0.01 + step * (k + 0.5)
                for u in (c - step * 0.19, c + step * 0.19):
                    parts.plate(m, (u - 0.0016, u + 0.0016), (floor + 0.004, top - 0.016), v, bead)
                parts.plate(
                    m, (c - step * 0.15, c + step * 0.15), (floor + 0.01, low - 0.016), v, bead
                )
                parts.plate(
                    m,
                    (c - step * 0.13, c + step * 0.13),
                    (floor + 0.013, low - 0.019),
                    v * 1.0003,
                    shade(body, 1.1),
                )
                for side in (-1.0, 1.0):
                    u = c + side * step * 0.33
                    parts.plate(
                        m,
                        (u - step * 0.1, u + step * 0.1),
                        (floor + 0.013, low - 0.019),
                        v * 1.0003,
                        shade(body, 1.06),
                    )
                parts.plate(
                    m,
                    (c + step * 0.135, c + step * 0.17),
                    (low - 0.03, low - 0.025),
                    v * 1.0006,
                    BRASS,
                )
                for u, w in (
                    (c, step * 0.13),
                    (c - step * 0.33, step * 0.1),
                    (c + step * 0.33, step * 0.1),
                ):
                    parts.plate(
                        m,
                        (u - w - 0.002, u + w + 0.002),
                        (high + 0.001, high + 0.004),
                        v * 1.0003,
                        bead,
                    )
        for k in range(count):
            c = -h + 0.01 + step * (k + 0.5)
            lamp = shade(e.livery[2], 0.55)
            crown = _crown(e, top)
            m.cylinder_up(c, 0.009, (crown - 0.006, crown + 0.008), lamp)
            m.cap(c, 0.009, (crown + 0.008, crown + 0.014), lamp)
            m.cylinder_up(c, 0.003, (crown + 0.014, crown + 0.02), lamp)


def _saloon(m: Model, e: Era, h: float, body: RGB, band: RGB, window: RGB) -> None:
    """A long coach: a row of windows over a band, doors with drop lights at both ends, and on
    the newer ones a ribbon of dark glass and plug doors."""
    floor, top = e.floor, e.top
    doors = 0.035
    inside = (-h + 0.02 + 2 * doors, h - 0.02 - 2 * doors)
    count = max(4, round((inside[1] - inside[0]) / (0.075 if e.generation < 7 else 0.11)))
    step = (inside[1] - inside[0]) / count
    low, high = floor + (top - floor) * (0.48 if e.generation < 6 else 0.42), top - 0.022
    panels: list[Panel] = []
    if e.generation == 7:
        panels.append(((-h + 0.012, h - 0.012), (low - 0.01, high + 0.004), shade(WINDOW, 0.8)))
        panels.append(((-h + 0.012, h - 0.012), (floor + 0.012, floor + 0.026), band))
    else:
        panels.append(((-h + 0.012, h - 0.012), (low - 0.014, low - 0.004), band))
        if e.generation == 6:
            panels.append(((-h + 0.012, h - 0.012), (low - 0.004, top - 0.014), band))
    spans = [(inside[0] + step * (k + 0.1), inside[0] + step * (k + 0.9)) for k in range(count)]
    panels += [(span, (low, high), window) for span in spans]
    door_face = shade(body, 0.92) if e.generation < 7 else band
    for u in (-h + 0.02 + doors, h - 0.02 - doors):
        panels.append(((u - 0.024, u + 0.024), (floor + 0.006, top - 0.016), shade(body, 0.55)))
        panels.append(((u - 0.021, u + 0.021), (floor + 0.008, top - 0.018), door_face))
        panels.append(((u - 0.012, u + 0.012), (low + 0.004, high - 0.004), window))
    _shell(m, h, (floor, top), body, panels)
    frame = shade(body, 0.8) if e.generation < 7 else shade(WINDOW, 0.6)
    for span in spans:
        parts.window_frames(
            m, span, (low, high), WIDE + 0.0009, frame, window, 1 if e.generation == 7 else 2
        )
    if not keeping_fine():
        return
    with m.fine():
        for v in (WIDE + 0.0012, -WIDE - 0.0012):
            for u in (-h + 0.02 + doors, h - 0.02 - doors):
                parts.plate(
                    m,
                    (u + 0.012, u + 0.017),
                    (low - 0.03, low - 0.022),
                    v,
                    BRASS if e.generation < 6 else (200, 200, 200),
                )
                m.box(
                    (u - 0.02, u + 0.02),
                    tuple(sorted((v, v * 1.12))),
                    (floor - 0.02, floor - 0.015),
                    IRON,
                )
            if e.generation == 4:
                parts.plate(m, (-h + 0.06, h - 0.06), (top - 0.018, top - 0.015), v, band)
                parts.plate(m, (-h + 0.06, h - 0.06), (floor + 0.012, floor + 0.015), v, band)
        if e.generation >= 5:
            for u in (-h * 0.35, h * 0.35):
                m.box(
                    (u - 0.04, u + 0.04),
                    (-0.05, 0.05),
                    (floor - 0.045, floor - 0.024),
                    (60, 60, 62),
                )
        if e.generation == 7:
            for u in (-h * 0.55, h * 0.55):
                m.box(
                    (u - 0.06, u + 0.06),
                    (-0.05, 0.05),
                    (top + 0.022, top + 0.04),
                    shade(e.livery[2], 1.1),
                )
                parts.roof_plate(
                    m, (u - 0.05, u + 0.05), (-0.04, 0.04), top + 0.0401, shade(e.livery[2], 0.7)
                )
        elif e.generation >= 5:
            for k in range(-2, 3):
                u = k * h * 0.35
                m.cylinder_up(u, 0.01, (top + 0.022, top + 0.034), shade(e.livery[2], 0.75))


def _clerestory(m: Model, e: Era, h: float, top: float, roof: RGB) -> None:
    """A clerestory roof: a low arch with a raised middle deck along it, lit by a row of small
    windows on each side, its ends rounded down."""
    _arched_roof(m, e, h, top, roof)
    deck = (top + 0.022, top + 0.045)
    m.box((-h + 0.04, h - 0.04), (-0.045, 0.045), (top + 0.012, deck[1]), roof)
    with m.fine():
        m.vault((-h + 0.035, h - 0.035), 0.05, (deck[1] - 0.003, deck[1] + 0.01), shade(roof, 0.9))
        count = max(4, round((2 * h - 0.1) / 0.05))
        for k in range(count):
            u = -h + 0.05 + (2 * h - 0.1) * (k + 0.5) / count
            for v in (0.0452, -0.0452):
                parts.plate(
                    m,
                    (u - 0.012, u + 0.012),
                    (deck[0], deck[1] - 0.006),
                    v,
                    LIT_WINDOW if k % 2 else shade(LIT_WINDOW, 0.8),
                )


# Heaps and flats -------------------------------------------------------------------------------


def _low_wagon(m: Model, e: Era, h: float, sides: float = 0.035) -> float:
    """A wagon with low sides: planked dropsides strapped in iron, or a steel one with
    stanchions; where its load stands."""
    color = DECK if e.wood else (96, 92, 88)
    floor = e.floor
    top = floor + sides
    m.body((-h, h), (-WIDE, WIDE), (floor, top), color, round=0.004)
    if e.wood:
        _planked(m, (-h + 0.008, h - 0.008), (floor + 0.003, top - 0.003), WIDE, color, 0.012)
        if keeping_fine():
            with m.fine():
                for v in (WIDE + 0.0012, -WIDE - 0.0012):
                    for k in range(5):
                        u = -h + 0.01 + (2 * h - 0.02) * k / 4
                        parts.plate(m, (u - 0.004, u + 0.004), (floor, top), v, IRON)
    else:
        _ribbed(m, h, (floor + 0.002, top), WIDE, color, 0.08)
    return top


def _heap(m: Model, good: Good, full: bool, e: Era) -> None:
    h = e.half
    _chassis(m, e, h, _freight_gear(e))
    top = _low_wagon(m, e, h)
    parts.brake_wheel(m, -h, top + 0.03)
    if not full:
        return
    color = HEAPS[good]
    with m.coarse():
        m.box((-h + 0.02, h - 0.02), (-WIDE + 0.01, WIDE - 0.01), (top, top + 0.045), color)
        m.box((-h + 0.06, h - 0.06), (-0.05, 0.05), (top + 0.045, top + 0.07), color)
    HEAP_LOADS.get(good, _lumped)(m, color, h, top)


def _lumped(m: Model, color: RGB, h: float, top: float) -> None:
    """A load heaped in lumps, such as potatoes."""
    parts.lumps(m, (-h + 0.016, h - 0.016), (-WIDE + 0.01, WIDE - 0.01), top, color, 0.02, 0.045)


def _bales(m: Model, color: RGB, h: float, top: float) -> None:
    """Bales tied with bands in two layers: wool, cotton, flax, hops."""
    with m.fine():
        for row in range(2):
            z = top + row * 0.042
            count = max(2, round((2 * h - 0.03) / 0.095)) - row
            width = (2 * h - 0.03) / (count + row)
            for k in range(count):
                u = -h + 0.015 + width * (k + 0.5 + row * 0.5)
                for v in ((-0.07, -0.003), (0.003, 0.07)) if row == 0 else ((-0.036, 0.036),):
                    m.box(
                        (u - width * 0.46, u + width * 0.46),
                        v,
                        (z, z + 0.04),
                        shade(color, 1.0 - 0.06 * row),
                    )
                    for at in (u - width * 0.2, u + width * 0.2):
                        m.box(
                            (at - 0.003, at + 0.003),
                            (v[0] - 0.001, v[1] + 0.001),
                            (z - 0.001, z + 0.041),
                            shade(color, 0.6),
                        )


def _barrels(m: Model, color: RGB, h: float, top: float) -> None:
    """Barrels standing two by two, hooped in iron."""
    with m.fine():
        count = max(3, round((2 * h - 0.03) / 0.08))
        for k in range(count):
            u = -h + 0.015 + (2 * h - 0.03) * (k + 0.5) / count
            for v in (-0.037, 0.037):
                start = len(m.faces)
                m.cylinder_up(0.0, 0.033, (top, top + 0.07), color)
                m.cylinder_up(0.0, 0.0345, (top + 0.012, top + 0.018), IRON)
                m.cylinder_up(0.0, 0.0345, (top + 0.052, top + 0.058), IRON)
                m.move(start, u, v)


def _bricks(m: Model, color: RGB, h: float, top: float) -> None:
    """Bricks stacked on pallets, the courses showing."""
    with m.fine():
        count = max(2, round((2 * h - 0.02) / 0.2))
        width = (2 * h - 0.02) / count
        for k in range(count):
            u = -h + 0.01 + width * (k + 0.5)
            m.box((u - width * 0.46, u + width * 0.46), (-0.07, 0.07), (top, top + 0.01), DECK)
            m.box(
                (u - width * 0.43, u + width * 0.43),
                (-0.066, 0.066),
                (top + 0.01, top + 0.075),
                color,
            )
            for j in range(1, 6):
                z = top + 0.01 + 0.065 * j / 6
                for v in (0.0662, -0.0662):
                    parts.plate(
                        m,
                        (u - width * 0.43, u + width * 0.43),
                        (z - 0.0015, z + 0.0015),
                        v,
                        shade(color, 0.7),
                    )


def _crated(m: Model, color: RGB, h: float, top: float) -> None:
    """Machines lashed down under green sheets, dark straps over them, a flywheel bare."""
    with m.fine():
        m.box((-h + 0.03, 0.0), (-0.068, 0.068), (top, top + 0.08), TARPAULIN)
        m.vault((-h + 0.03, 0.0), 0.068, (top + 0.08, top + 0.1), TARPAULIN)
        m.box((0.03, h - 0.03), (-0.055, 0.055), (top, top + 0.045), color)
        m.box((0.05, h - 0.06), (-0.04, 0.04), (top + 0.045, top + 0.06), shade(color, 1.15))
        m.cylinder_across(h - 0.05, 0.03, top + 0.06, (-0.012, 0.012), shade(color, 0.85), STEEL)
        for u in (-h + 0.05, -h * 0.5, -0.02):
            m.vault((u - 0.004, u + 0.004), 0.07, (top + 0.08, top + 0.102), IRON)
            for v in (0.0686, -0.0686):
                parts.plate(m, (u - 0.004, u + 0.004), (top, top + 0.08), v, IRON)


def _tubs(m: Model, color: RGB, h: float, top: float) -> None:
    """Grapes heaped in wooden tubs."""
    with m.fine():
        count = max(3, round((2 * h - 0.03) / 0.09))
        for k in range(count):
            u = -h + 0.015 + (2 * h - 0.03) * (k + 0.5) / count
            for v in (-0.04, 0.04):
                start = len(m.faces)
                m.cylinder_up(0.0, 0.036, (top, top + 0.05), WOOD)
                m.cylinder_up(0.0, 0.037, (top + 0.04, top + 0.045), IRON)
                m.cap(0.0, 0.032, (top + 0.05, top + 0.066), color)
                m.move(start, u, v)


def _deck(m: Model, e: Era, h: float) -> float:
    """A flat wagon's deck, planked or steel; where its load stands."""
    color = DECK if e.wood else STEEL_DECK
    top = e.floor + 0.01
    m.box((-h, h), (-WIDE, WIDE), (e.floor, top), color)
    if keeping_fine():
        with m.fine():
            if e.wood:
                count = 7
                for k in range(count):
                    v0 = -WIDE + 2 * WIDE * k / count
                    parts.roof_plate(
                        m,
                        (-h + 0.004, h - 0.004),
                        (v0 + 0.001, v0 + 2 * WIDE / count),
                        top + 0.0005,
                        shade(color, PLANK_SHADES[k]),
                    )
            for v in (WIDE + 0.0006, -WIDE - 0.0006):
                parts.plate(
                    m, (-h + 0.004, h - 0.004), (e.floor + 0.002, top - 0.002), v, shade(color, 0.8)
                )
    return top


def _stakes(m: Model, e: Era, h: float, top: float, high: float) -> None:
    """Stakes standing up along a flat wagon's sides, timber at first and steel later."""
    color = WOOD if e.wood else (70, 72, 78)
    count = max(3, round(2 * h / 0.11) + 1)
    with m.fine():
        for k in range(count):
            u = -h + 0.012 + (2 * h - 0.024) * k / (count - 1)
            for v in ((WIDE - 0.01, WIDE), (-WIDE, -WIDE + 0.01)):
                m.box((u - 0.005, u + 0.005), v, (top - 0.02, high), color)


def _flat(m: Model, good: Good, full: bool, e: Era) -> None:
    """A bare flat wagon."""
    h = e.half
    _chassis(m, e, h, _freight_gear(e))
    _deck(m, e, h)


def _log_wagon(m: Model, good: Good, full: bool, e: Era) -> None:
    """A stake wagon with logs piled the length of it, their pale cut ends showing, chained
    down."""
    h = e.half
    _chassis(m, e, h, _freight_gear(e))
    top = _deck(m, e, h)
    high = top + 0.1
    _stakes(m, e, h, top, high)
    with m.coarse():
        for end in (h, -h):
            out = 1.0 if end > 0 else -1.0
            m.box(tuple(sorted((end, end - out * 0.012))), (-WIDE, WIDE), (top, high), e.frame)
    if not full:
        return
    radius = 0.017 if e.generation <= 4 else 0.02
    with m.coarse():
        for row, z in enumerate((top + 0.028, top + 0.075)):
            for v in (-0.045, 0.0, 0.045)[: 3 - row]:
                start = len(m.faces)
                m.cylinder_along((-h + 0.02, h - 0.02), 0.028, z, LOG, LOG_END)
                m.move(start, 0.0, v)
    with m.fine():
        lengths = (
            [(-h + 0.015, h - 0.015)]
            if e.generation <= 5
            else [(-h + 0.015, -0.006), (0.006, h - 0.015)]
        )
        for span in lengths:
            count = max(1, round((WIDE - 0.012) / radius))
            for row in range(count):
                many = count - row
                for k in range(many):
                    v = (k - (many - 1) / 2) * 2 * radius
                    nudge = 0.006 * ((row * 3 + k * 5) % 3 - 1)
                    start = len(m.faces)
                    tint = shade(LOG, (1.0, 0.88, 1.08, 0.94)[(row + k) % 4])
                    m.cylinder_along(
                        (span[0] + nudge, span[1] - nudge),
                        radius,
                        top + radius * (1 + 1.7 * row),
                        tint,
                        LOG_END,
                    )
                    m.move(start, 0.0, v)
        crest = top + radius * (2 + 1.7 * (round((WIDE - 0.012) / radius) - 1))
        for u in (-h * 0.5, h * 0.5):
            m.vault((u - 0.0025, u + 0.0025), WIDE - 0.004, (top + 0.02, crest + 0.004), IRON)


def _plank_wagon(m: Model, good: Good, full: bool, e: Era) -> None:
    """A stake wagon with two stacks of sawn boards on bearers, their pale ends and the gaps
    between the layers showing, strapped down."""
    h = e.half
    _chassis(m, e, h, _freight_gear(e))
    top = _deck(m, e, h)
    _stakes(m, e, h, top, top + 0.06)
    if not full:
        return
    stacks = 1 if e.generation <= 4 else 2
    length = (2 * h - 0.04) / stacks
    for k in range(stacks):
        a = -h + 0.02 + length * k + (0.004 if k else 0.0)
        b = a + length - (0.004 if stacks > 1 else 0.0)
        for v in (-0.037, 0.037):
            m.box((a, b), (v - 0.033, v + 0.033), (top + 0.008, top + 0.075), PLANK)
            parts.lines(
                m, (a, b), (top + 0.008, top + 0.075), abs(v) + 0.0332, shade(PLANK, 0.72), 4
            )
        with m.fine():
            for u in (a + 0.02, b - 0.02):
                m.box((u - 0.008, u + 0.008), (-0.07, 0.07), (top, top + 0.008), WOOD)
            for end in (a, b):
                for v in (-0.037, 0.037):
                    m.box(
                        (end - 0.0015, end + 0.0015),
                        (v - 0.032, v + 0.032),
                        (top + 0.009, top + 0.074),
                        PLANK_END,
                    )
                    for j in range(1, 5):
                        z = top + 0.008 + 0.067 * j / 5
                        m.box(
                            (end - 0.002, end + 0.002),
                            (v - 0.033, v + 0.033),
                            (z - 0.0012, z + 0.0012),
                            shade(PLANK, 0.6),
                        )
            for u in ((a + b) / 2 - length * 0.25, (a + b) / 2 + length * 0.25):
                m.vault((u - 0.003, u + 0.003), 0.071, (top + 0.07, top + 0.08), (200, 110, 40))


def _steel_wagon(m: Model, good: Good, full: bool, e: Era) -> None:
    """Steel: rails and girders on bearers at first; from the 1950s coils lying in cradles
    under a sliding hood's frame."""
    h = e.half
    _chassis(m, e, h, _freight_gear(e))
    top = _deck(m, e, h)
    if e.generation < 6:
        _stakes(m, e, h, top, top + 0.05)
    if not full:
        return
    if e.generation < 6:
        with m.fine():
            for u in (-h * 0.6, 0.0, h * 0.6):
                m.box((u - 0.01, u + 0.01), (-0.07, 0.07), (top, top + 0.01), WOOD)
        for v in (-0.04, 0.04):
            m.box((-h + 0.02, h - 0.02), (v - 0.03, v + 0.03), (top + 0.01, top + 0.045), STEEL)
            parts.lines(
                m,
                (-h + 0.02, h - 0.02),
                (top + 0.01, top + 0.045),
                abs(v) + 0.0302,
                shade(STEEL, 0.72),
                2,
            )
        m.box((-h + 0.04, h - 0.04), (-0.03, 0.03), (top + 0.045, top + 0.07), shade(STEEL, 1.05))
        with m.fine():
            for end in (-h + 0.04, h - 0.04):
                for v in (-0.02, 0.0, 0.02):
                    m.box(
                        (end - 0.002, end + 0.002),
                        (v - 0.004, v + 0.004),
                        (top + 0.047, top + 0.068),
                        shade(STEEL, 0.6),
                    )
        return
    count = 3 if e.generation == 6 else 4
    radius = 0.052
    for k in range(count):
        u = -h + 0.05 + (2 * h - 0.1) * k / (count - 1)
        with m.fine():
            m.box((u - 0.045, u + 0.045), (-0.06, 0.06), (top, top + 0.02), shade(STEEL_DECK, 0.8))
        m.cylinder_across(
            u, radius, top + radius + 0.006, (-0.058, 0.058), STEEL, shade(STEEL, 0.75)
        )
        with m.fine():
            for v in (0.0586, -0.0586):
                parts.ring(m, u, top + radius + 0.006, radius * 0.38, v, shade(STEEL, 0.5), 16)
            m.vault(
                (u - 0.003, u + 0.003), 0.059, (top + 0.006, top + 2 * radius + 0.01), (220, 70, 40)
            )


def _car_carrier(m: Model, good: Good, full: bool, e: Era) -> None:
    """Motor cars on a flat wagon, chocked at their wheels; from the 1950s on two decks of an
    open rack."""
    h = e.half
    _chassis(m, e, h, _freight_gear(e))
    top = _deck(m, e, h)
    decks = [top] if e.generation < 6 else [top, top + 0.1]
    if len(decks) > 1:
        upper = decks[1] - 0.006
        m.box((-h, h), (-WIDE, WIDE), (upper, upper + 0.006), STEEL_DECK)
        posts = max(4, round(2 * h / 0.12) + 1)
        for k in range(posts):
            u = -h + 0.01 + (2 * h - 0.02) * k / (posts - 1)
            for v in ((WIDE - 0.008, WIDE), (-WIDE, -WIDE + 0.008)):
                m.box((u - 0.005, u + 0.005), v, (top, upper + 0.04), (110, 112, 118))
        with m.fine():
            for v in (WIDE - 0.004, -WIDE + 0.004):
                parts.plate(
                    m,
                    (-h + 0.01, h - 0.01),
                    (upper + 0.03, upper + 0.036),
                    v * 1.01,
                    (110, 112, 118),
                )
    if not full:
        return
    count = max(2, round((2 * h - 0.02) / 0.19))
    length = (2 * h - 0.02) / count
    for d, deck in enumerate(decks):
        for k in range(count):
            u = -h + 0.01 + length * (k + 0.5)
            _motor_car(
                m,
                u,
                deck,
                length * 0.44,
                AUTO_BODIES[(k + d * 2 + e.generation) % len(AUTO_BODIES)],
                e.generation,
            )


def _motor_car(m: Model, u: float, z: float, half: float, color: RGB, generation: int) -> None:
    """A motor car of its day: tall and boxy at first, low with a long bonnet later."""
    tall = generation <= 5
    body_top = z + (0.035 if tall else 0.03)
    cabin = (u - half * (0.55 if tall else 0.45), u + half * (0.25 if tall else 0.35))
    m.box((u - half, u + half), (-0.05, 0.05), (z + 0.012, body_top), color)
    m.box(cabin, (-0.045, 0.045), (body_top, body_top + (0.04 if tall else 0.028)), WINDOW)
    with m.fine():
        m.box(
            cabin,
            (-0.046, 0.046),
            (body_top + (0.036 if tall else 0.024), body_top + (0.042 if tall else 0.03)),
            color,
        )
        for at in (u - half * 0.62, u + half * 0.62):
            for v in (0.0502, -0.0502):
                parts.ring(m, at, z + 0.016, 0.014, v, IRON, 10)
                parts.ring(m, at, z + 0.016, 0.006, v * 1.004, STEEL, 8)
        parts.front_plate(m, u + half + 0.0005, (-0.04, -0.026), (z + 0.022, z + 0.03), parts.LAMP)
        parts.front_plate(m, u + half + 0.0005, (0.026, 0.04), (z + 0.022, z + 0.03), parts.LAMP)


def _tank_carrier(m: Model, good: Good, full: bool, e: Era) -> None:
    """A battle tank on a flat wagon: hull, tracks, turret and gun."""
    h = e.half
    _chassis(m, e, h, _freight_gear(e))
    top = _deck(m, e, h)
    if not full:
        return
    length = min(0.2, h - 0.03)
    m.box((-length, length), (-0.068, 0.068), (top, top + 0.06), TANK_HULL)
    m.box(
        (-length * 0.4, length * 0.4),
        (-0.048, 0.048),
        (top + 0.06, top + 0.1),
        shade(TANK_HULL, 0.88),
    )
    m.box(
        (length * 0.35, length + 0.07),
        (-0.01, 0.01),
        (top + 0.074, top + 0.088),
        shade(TANK_HULL, 0.6),
    )
    with m.fine():
        for v in (0.0686, -0.0686):
            parts.plate(m, (-length, length), (top, top + 0.036), v, shade(TANK_HULL, 0.45))
            for k in range(6):
                u = -length + 0.03 + (2 * length - 0.06) * k / 5
                parts.ring(m, u, top + 0.018, 0.015, v * 1.004, shade(TANK_HULL, 0.8), 10)
        m.cylinder_up(-length * 0.15, 0.012, (top + 0.1, top + 0.114), shade(TANK_HULL, 0.7))
        for u in (-length * 0.8, length * 0.8):
            for v in (-0.07, 0.07):
                m.box(
                    (u - 0.004, u + 0.004), (v - 0.004, v + 0.004), (top, top + 0.04), (200, 70, 40)
                )


def _plane_carrier(m: Model, good: Good, full: bool, e: Era) -> None:
    """An aircraft's fuselage on a long flat wagon, its wings stowed alongside."""
    h = e.half
    _chassis(m, e, h, _freight_gear(e))
    top = _deck(m, e, h)
    if not full:
        return
    z = top + 0.045
    m.cylinder_along((-h + 0.03, h - 0.06), 0.04, z, PLANE_BODY, shade(PLANE_BODY, 0.9))
    m.slope((-h + 0.03, z + 0.03), (-h + 0.075, z + 0.09), (-0.004, 0.004), shade(PLANE_BODY, 0.85))
    m.box(
        (-0.06, 0.06),
        (-WIDE + 0.004, WIDE - 0.004),
        (top + 0.002, top + 0.01),
        shade(PLANE_BODY, 0.8),
    )
    with m.fine():
        count = max(4, round((2 * h - 0.14) / 0.03))
        for v in (0.0402, -0.0402):
            for k in range(count):
                u = -h + 0.09 + k * 0.03
                parts.plate(m, (u - 0.007, u + 0.007), (z + 0.006, z + 0.016), v, WINDOW)
            parts.plate(m, (-h + 0.03, h - 0.06), (z - 0.006, z - 0.001), v, EXPRESS_BLUE)
        for v in (-0.05, 0.05):
            for u in (-h * 0.4, h * 0.4):
                m.box((u - 0.01, u + 0.01), (v - 0.012, v + 0.012), (top, z - 0.03), (200, 70, 40))


def _fruit_wagon(m: Model, good: Good, full: bool, e: Era) -> None:
    """Fruit in open crates on a low wagon, two layers of them, the fruit heaped in each."""
    h = e.half
    _chassis(m, e, h, _freight_gear(e))
    top = _low_wagon(m, e, h, 0.03)
    parts.brake_wheel(m, -h, top + 0.03)
    if not full:
        return
    fruit = {Good.APPLES: APPLE, Good.DATES: DATE, Good.ORANGES: ORANGE}[good]
    with m.coarse():
        m.box((-h + 0.02, h - 0.02), (-WIDE + 0.01, WIDE - 0.01), (top, top + 0.04), WOOD)
        m.box((-h + 0.04, h - 0.04), (-0.05, 0.05), (top + 0.04, top + 0.075), fruit)
    with m.fine():
        for row in range(2):
            z = top + row * 0.042
            count = max(2, round((2 * h - 0.03) / 0.1)) - row
            width = (2 * h - 0.03) / (count + row)
            for k in range(count):
                u = -h + 0.015 + width * (k + 0.5 + row * 0.5)
                for v in ((-0.068, -0.003), (0.003, 0.068)):
                    a, b = u - width * 0.45, u + width * 0.45
                    m.box((a, b), v, (z, z + 0.04), shade(WOOD, 1.15 - 0.1 * row))
                    for side in v:
                        out = 1.0 if side > 0 else -1.0
                        parts.plate(
                            m, (a, b), (z + 0.017, z + 0.022), side + out * 0.0006, shade(WOOD, 0.6)
                        )
                    parts.lumps(
                        m,
                        (a + 0.004, b - 0.004),
                        (v[0] + 0.004, v[1] - 0.004),
                        z + 0.04,
                        fruit,
                        0.012,
                        0.008,
                    )


# Tanks -------------------------------------------------------------------------------------


def _tank(m: Model, good: Good, full: bool, e: Era) -> None:
    """Liquids: big wooden tubs on a flat at first, as oil went in the 1860s; then an iron tank
    with a dome on saddles over a frame, longer and riveted later; and from the 1950s a long
    tank on bogies with a walkway, from the 1970s without a frame under it."""
    color = TANKS[good]
    h = e.half
    _chassis(m, e, h, _freight_gear(e))
    floor = e.floor
    if e.generation <= 2:
        top = _deck(m, e, h)
        for u in (-h * 0.5, h * 0.5):
            m.cylinder_up(u, 0.068, (top, top + 0.11), WOOD)
            with m.fine():
                for z in (top + 0.015, top + 0.055, top + 0.095):
                    m.cylinder_up(u, 0.0695, (z, z + 0.007), IRON)
                m.cylinder_up(u, 0.069, (top + 0.11, top + 0.114), shade(color, 1.0))
        return
    radius = 0.068 if e.generation <= 4 else 0.075 if e.generation == 5 else 0.082
    length = (-h + 0.01, h - 0.01)
    z = floor + radius + (0.012 if e.generation < 7 else -0.012)
    if e.generation < 7:
        m.box(
            (-h, h),
            (-WIDE + 0.01, WIDE - 0.01),
            (floor - 0.002, floor + 0.006),
            shade(e.frame, 1.1),
        )
        with m.fine():
            for u in (-h * 0.6, h * 0.6):
                m.box(
                    (u - 0.012, u + 0.012),
                    (-0.06, 0.06),
                    (floor, z - radius * 0.6),
                    shade(e.frame, 1.2),
                )
    m.cylinder_along(length, radius, z, color, shade(color, 0.92))
    dome = 0.032 if e.generation <= 5 else 0.022
    m.cylinder_up(0.0, dome, (z + radius - 0.01, z + radius + 0.022), color)
    with m.fine():
        m.cap(0.0, dome, (z + radius + 0.022, z + radius + 0.03), shade(color, 0.9))
        bands = 2 if e.generation <= 5 else 4
        for k in range(bands):
            u = -h + 0.05 + (2 * h - 0.1) * k / (bands - 1)
            m.cylinder_along((u - 0.004, u + 0.004), radius + 0.002, z, shade(color, 0.72))
        if e.generation >= 5:
            m.box(
                (-h + 0.03, h - 0.03),
                (-0.025, 0.025),
                (z + radius - 0.002, z + radius + 0.003),
                (120, 120, 120),
            )
            parts.handrail(
                m,
                (-h + 0.03, h - 0.03),
                z + radius + 0.025,
                0.03,
                parts.BRIGHT,
                max(3, round(h / 0.08)),
            )
        for v in (radius + 0.0012, -radius - 0.0012):
            parts.plate(m, (-0.07, -0.02), (z - 0.018, z + 0.018), v, (240, 240, 236))
            parts.plate(
                m,
                (-0.064, -0.026),
                (z - 0.012, z + 0.012),
                v * 1.002,
                shade(color, 0.85) if color != (240, 240, 236) else (60, 110, 170),
            )
        if e.generation >= 6:
            for end in (h - 0.01, -h + 0.01):
                out = 1.0 if end > 0 else -1.0
                m.box(
                    tuple(sorted((end, end + out * 0.03))),
                    (-WIDE + 0.01, WIDE - 0.01),
                    (floor - 0.004, floor + 0.002),
                    shade(FRAME, 1.5),
                )
                parts.handrail(
                    m,
                    tuple(sorted((end, end + out * 0.028))),
                    floor + 0.04,
                    WIDE - 0.012,
                    parts.BRIGHT,
                    2,
                )
    parts.ladder(m, 0.045, (floor, z + radius - 0.005), radius + 0.002)


# The body of each car that is not a van, hopper, heap or tank (VANS, HOPPERS, HEAPS, TANKS).
CAR_BODIES: dict[Good, CarBody] = {
    Good.CARS: _car_carrier,
    Good.TANKS: _tank_carrier,
    Good.PLANES: _plane_carrier,
    Good.GOODS: _boxcar,
    Good.CANS: _boxcar,
    Good.BANANAS: _boxcar,
    Good.BREAD: _boxcar,
    Good.APPLES: _fruit_wagon,
    Good.DATES: _fruit_wagon,
    Good.ORANGES: _fruit_wagon,
    Good.LOGS: _log_wagon,
    Good.PLANKS: _plank_wagon,
    Good.PASSENGERS: _coach,
    Good.MAIL: _mail_van,
    Good.STEEL: _steel_wagon,
}
# The load of each heap wagon (HEAPS) when it is drawn fine, lumps where none is given.
HEAP_LOADS: dict[Good, Callable[[Model, RGB, float, float], None]] = {
    Good.WOOL: _bales,
    Good.COTTON: _bales,
    Good.FLAX: _bales,
    Good.HOPS: _bales,
    Good.BARRELS: _barrels,
    Good.BRICKS: _bricks,
    Good.MACHINERY: _crated,
    Good.GRAPES: _tubs,
}
