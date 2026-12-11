import itertools

import numpy as np
import pytest

from railroads.sim.goods import Good
from railroads.sim.grids import HexGrid
from railroads.ui.pixel.early_wagons import CARRIED
from railroads.ui.pixel.models import Model, without_fine
from railroads.ui.pixel.projection import PixelProjection
from railroads.ui.pixel.trains import fine_pictures
from railroads.ui.pixel.wagon_eras import ERAS
from railroads.ui.pixel.wagon_loads import HERDS, LOADS
from railroads.ui.pixel.wagon_shapes import Bed
from railroads.ui.pixel.wagons import car

GOODS = sorted(CARRIED, key=lambda good: good.name)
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


@pytest.mark.parametrize("generation", [1, 2])
@pytest.mark.parametrize("good", GOODS, ids=lambda good: good.name)
def test_nothing_under_an_early_wagon_sticks_out_wider_than_its_body(
    good: Good, generation: int
) -> None:
    era = ERAS[generation]

    faces = car(good, False, generation).faces

    under = [c for face in faces for c in face.corners if c[2] < era.floor - 0.025]
    assert max(abs(v) for _, v, _ in under) <= era.wide + 0.003


@pytest.mark.parametrize("generation", [1, 2])
def test_every_early_wagon_looks_unlike_any_other_when_it_is_loaded(generation: int) -> None:
    pictures = {
        good: np.asarray(fine_pictures(KEY, (good, True, generation), 4, (0,))[0].image)
        for good in GOODS
    }

    for one, other in itertools.combinations(GOODS, 2):
        assert not np.array_equal(pictures[one], pictures[other]), (one, other)


@pytest.mark.parametrize("generation", [1, 2])
@pytest.mark.parametrize("full", [True, False], ids=["full", "empty"])
def test_an_early_car_built_without_fine_details_has_only_the_rest(
    full: bool, generation: int
) -> None:
    goods = [*GOODS, Good.PASSENGERS, Good.MAIL]

    whole = [car(good, full, generation).faces for good in goods]
    with without_fine():
        bare = [car(good, full, generation).faces for good in goods]

    assert bare == [[face for face in faces if not face.fine] for faces in whole]
