"""The cars trains pull, as models of boxes and cylinders (railroads.ui.pixel.models), one for each
good, loaded or empty, and generation of wagons (railroads.sim.trains.GENERATIONS).

Every generation is built as the wagons of its years were (railroads.ui.pixel.wagon_eras): the
pioneers' trucks and the open wagons of the 1850s (early_wagons, early_carriages), lettered vans
and the first bogie coaches (classic_wagons, classic_carriages), and from 1931 ribbed steel, then
bogies, containers and coaches of stainless steel (steel_wagons, steel_carriages). A car shows at
a glance what it carries: by its paint, its name in letters, a picture of its good, and when it is
loaded the load itself, heaped, stacked or in its open door.

Sizes are in model cells, as in railroads.ui.pixel.trains: u along the track, v across it, z up
from the rails.
"""

from railroads.sim.goods import Good
from railroads.sim.trains import SECTION_LENGTH, VEHICLES, car_length
from railroads.ui.pixel.classic_carriages import classic_carriage, classic_dining
from railroads.ui.pixel.classic_wagons import classic_wagon
from railroads.ui.pixel.early_carriages import carriage, dining_carriage
from railroads.ui.pixel.early_wagons import CARRIED, early_wagon
from railroads.ui.pixel.models import RGB, Model
from railroads.ui.pixel.steel_carriages import maglev_section, steel_carriage, steel_dining
from railroads.ui.pixel.steel_wagons import steel_wagon
from railroads.ui.pixel.wagon_eras import ERAS, half_of
from railroads.ui.pixel.wagon_people import diners as _diners
from railroads.ui.pixel.wagon_people import passengers as _passengers

__all__ = [
    "INSIDE",
    "PLANE_PARTS",
    "SECTION_GOODS",
    "SECTION_HALF",
    "_diners",
    "_passengers",
    "car",
    "car_half",
    "dining",
    "plane_part",
    "section",
]

# Glass with people behind it: the warm dim inside a full coach or a dining car.
INSIDE: RGB = (86, 70, 60)

# The goods a maglev's sections carry, and the size of a section: half its length, half its width
# and how high its sides stand, as the maglev's own.
SECTION_GOODS = frozenset({Good.PASSENGERS, Good.MAIL})
SECTION_HALF = half_of(SECTION_LENGTH)
SECTION_WIDE = 0.085
SECTION_TOP = 0.22

# What a plane wagon may carry of the planes it holds, one or the other along a train.
PLANE_PARTS = ("fuselage", "engines", "wings")


def car_half(good: Good, generation: int) -> float:
    """Half the length of a car for a good of a generation, buffers apart, in model cells."""
    return half_of(car_length(good, generation))


def car(good: Good, full: bool, generation: int) -> Model:
    """A car for a good, loaded or empty, of a generation of wagons."""
    m, e = Model(), ERAS[generation]
    if good in SECTION_GOODS:
        coach = (
            carriage if generation <= 2 else classic_carriage if generation <= 4 else steel_carriage
        )
        coach(m, good, full, e)
    else:
        wagon = (
            early_wagon if generation <= 2 else classic_wagon if generation <= 4 else steel_wagon
        )
        wagon(m, _carried(good, generation), full, e)
    return m


def _carried(good: Good, generation: int) -> Good:
    """What a wagon is drawn loaded with: the good itself, machinery for vehicles before the
    generation they are first carried in, and crates for what never goes by train."""
    first, _ = VEHICLES.get(good, (1, 0.0))
    if generation < first:
        return Good.MACHINERY
    return good if good in CARRIED or good in VEHICLES else Good.GOODS


def plane_part(part: str, generation: int) -> Model:
    """A full plane wagon of a generation carrying one of PLANE_PARTS."""
    m = Model()
    first, _ = VEHICLES[Good.PLANES]
    steel_wagon(m, Good.PLANES, True, ERAS[max(generation, first)], part)
    return m


def dining(generation: int) -> Model:
    """An express's dining car."""
    m = Model()
    build = (
        dining_carriage if generation <= 2 else classic_dining if generation <= 4 else steel_dining
    )
    build(m, ERAS[generation])
    return m


def section(good: Good | None, full: bool) -> Model:
    """A car behind a maglev in the maglev's own look, for passengers or mail, or with `good` None
    a dining one."""
    m = Model()
    maglev_section(m, good, full, SECTION_HALF, SECTION_WIDE, SECTION_TOP)
    return m
