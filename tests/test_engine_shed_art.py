import math

import pytest

from builders import joined_stations
from railroads.sim.constructions import Facility
from railroads.sim.routes import add_facility
from railroads.sim.sheds import BUILT, ROUNDHOUSE_SIZE
from railroads.ui.iso_camera import LOOKS
from railroads.ui.pixel.art.built import SOIL, walls
from railroads.ui.pixel.art.facilities import SHOULDERS, roundhouse
from railroads.ui.pixel.art.fences import FOOT_REACH
from railroads.ui.pixel.models import Model
from railroads.ui.pixel.projection import PixelProjection
from railroads.ui.pixel.scenery import _fences
from railroads.ui.pixel.sheet import SpriteSheet


@pytest.mark.parametrize("level", sorted(BUILT))
@pytest.mark.parametrize("sanded", [False, True])
def test_an_engine_shed_stands_inside_the_railing_round_its_cell_but_for_its_lead(
    level: int, sanded: bool
) -> None:
    shed = roundhouse(level, sanded)

    reach = max(
        math.hypot(u, v) * ROUNDHOUSE_SIZE
        for face in shed.faces
        if not all(abs(v) <= SHOULDERS + 1e-9 and z < 0.003 for _, v, z in face.corners)
        for u, v, _ in face.corners
    )

    assert reach <= FOOT_REACH / 2


def test_an_engine_shed_is_fenced_but_where_its_lead_leaves_its_cell() -> None:
    growth, railway = joined_stations()
    railway.levels[(6, 3)] = 3
    add_facility(growth, (6, 3), Facility.ENGINE_SHED, (6, 2), (0, 6))
    grid = growth.constructions.tile_map.grid
    look = LOOKS[grid.kind]
    projection = PixelProjection.of(grid, look.angle_deg, look.cell_units)

    xs, _, _, _, _ = _fences(growth.constructions, projection, SpriteSheet.load())

    assert len(xs) == 5


def test_walls_off_the_middle_lay_their_earth_only_along_their_own_feet() -> None:
    m = Model()

    walls(m, (0.0, 1.0), (2.0, 3.0), 1.0, (120, 90, 70))

    across = [v for face in m.faces if face.color == SOIL for _, v, _ in face.corners]
    assert across and all(1.99 < v < 3.01 for v in across)
