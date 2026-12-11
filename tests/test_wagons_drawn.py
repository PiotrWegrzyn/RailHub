import itertools

import numpy as np
import pytest

from railroads.sim.goods import Good
from railroads.sim.grids import HexGrid
from railroads.ui.pixel.classic_wagons import COLD, COVERED, STRONG
from railroads.ui.pixel.early_wagons import CARRIED
from railroads.ui.pixel.models import Model, without_fine
from railroads.ui.pixel.projection import PixelProjection
from railroads.ui.pixel.trains import HEADINGS, fine_pictures
from railroads.ui.pixel.wagon_doors import STOCKS, Thing
from railroads.ui.pixel.wagon_emblems import EMBLEMS
from railroads.ui.pixel.wagon_eras import ERAS
from railroads.ui.pixel.wagon_letters import BLOCK, TALL
from railroads.ui.pixel.wagon_loads import HERDS, LOADS
from railroads.ui.pixel.wagon_paint import SIGNS
from railroads.ui.pixel.wagon_shapes import Bed
from railroads.ui.pixel.wagons import car

GOODS = sorted(CARRIED, key=lambda good: good.name)
DRAWN = (1, 2, 3, 4, 5, 6, 7)
# Goods that later go in lorry trailers on flat wagons, whose wheels are at one end.
ROAD_TRAILERS = {Good.BREAD, Good.COLA}
MATRIX = PixelProjection.of(HexGrid(rows=10, cols=10, km_per_cell=2.0), 0.0, 1.0).matrix
KEY = tuple(float(v) for v in MATRIX.ravel())


@pytest.mark.parametrize("good", [*LOADS, *HERDS], ids=lambda good: good.name)
def test_a_load_stays_over_the_floor_it_stands_on(good: Good) -> None:
    bed = Bed(0.18, 0.06, 0.12)
    model = Model()

    {**LOADS, **HERDS}[good].build(model, bed)

    corners = np.array([corner for face in model.faces for corner in face.corners])
    assert corners[:, 2].min() >= bed.z - 1e-6
    assert np.abs(corners[:, 1]).max() <= bed.wide + 0.003
    assert all(face.fine for face in model.faces)


@pytest.mark.parametrize("generation", DRAWN)
@pytest.mark.parametrize("good", GOODS, ids=lambda good: good.name)
def test_nothing_under_a_wagon_sticks_out_wider_than_its_body(good: Good, generation: int) -> None:
    era = ERAS[generation]

    faces = car(good, False, generation).faces

    under = [c for face in faces for c in face.corners if c[2] < era.floor - 0.025]
    assert max(abs(v) for _, v, _ in under) <= era.wide + 0.003


@pytest.mark.parametrize("generation", DRAWN)
def test_every_wagon_looks_unlike_any_other_when_it_is_loaded(generation: int) -> None:
    pictures = {
        good: np.asarray(fine_pictures(KEY, (good, True, generation), 4, (0,))[0].image)
        for good in GOODS
    }

    for one, other in itertools.combinations(GOODS, 2):
        assert not np.array_equal(pictures[one], pictures[other]), (one, other)


@pytest.mark.parametrize("generation", DRAWN)
@pytest.mark.parametrize("full", [True, False], ids=["full", "empty"])
def test_a_car_built_without_fine_details_has_only_the_rest(full: bool, generation: int) -> None:
    goods = [*GOODS, Good.PASSENGERS, Good.MAIL]

    whole = [car(good, full, generation).faces for good in goods]
    with without_fine():
        bare = [car(good, full, generation).faces for good in goods]

    assert bare == [[face for face in faces if not face.fine] for faces in whole]


@pytest.mark.parametrize("generation", DRAWN)
def test_every_wagon_looks_different_loaded_and_empty(generation: int) -> None:
    looks = [(good, full, generation) for good in GOODS for full in (True, False)]

    drawn = {look: np.asarray(fine_pictures(KEY, look, 4, (0,))[0].image) for look in looks}

    for good in GOODS:
        loaded, empty = drawn[good, True, generation], drawn[good, False, generation]
        assert not np.array_equal(loaded, empty), good


@pytest.mark.parametrize("generation", range(3, 8))
@pytest.mark.parametrize("full", [True, False], ids=["full", "empty"])
def test_a_van_shows_its_name_door_and_goods_from_either_side(full: bool, generation: int) -> None:
    vans = (COVERED | COLD | STRONG) - ROAD_TRAILERS

    for good in vans:
        left, right = (
            np.asarray(picture.image).astype(int)[..., :3]
            for picture in fine_pictures(KEY, (good, full, generation), 12, (0, HEADINGS // 2))
        )
        unlike = np.abs(left - right).max(axis=2) > 48
        assert unlike.mean() < 0.006, good


@pytest.mark.parametrize("good", GOODS, ids=lambda good: good.name)
def test_every_name_on_a_wagon_can_be_painted(good: Good) -> None:
    name = SIGNS[good].name

    missing = [letter for letter in name if letter not in TALL or letter not in BLOCK]

    assert name
    assert not missing


@pytest.mark.parametrize("alphabet", [TALL, BLOCK], ids=["tall", "block"])
def test_the_rows_of_a_letter_are_as_long_as_each_other(alphabet: dict[str, str]) -> None:
    rows = {letter: drawing.split() for letter, drawing in alphabet.items()}

    uneven = [letter for letter, drawn in rows.items() if len({len(row) for row in drawn}) != 1]

    assert not uneven
    assert len({len(drawn) for drawn in rows.values()}) == 1


def test_every_dot_of_a_picture_on_a_wagon_has_a_colour() -> None:
    things: list[Thing] = [*EMBLEMS.values()]
    things += [thing for stock in STOCKS.values() for thing in (*stock.things, *stock.below)]

    for thing in things:
        rows = thing.drawing.split()
        assert len({len(row) for row in rows}) == 1, thing.drawing
        assert set("".join(rows)) - {"."} <= set(thing.tints), thing.drawing
