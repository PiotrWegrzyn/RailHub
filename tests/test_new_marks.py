import numpy as np
import numpy.typing as npt
import pytest
from imgui_bundle import hello_imgui, imgui
from screens import FakeTexture, gui_context, world_over_mountains

from railroads.sim.constructions import Building, BuildingKind
from railroads.sim.ports import TIER_COLOURS
from railroads.sim.rarity import RARITY
from railroads.sim.summaries import NewBuildings
from railroads.ui.pixel.new_marks import NewMarks, newest

CELL = (10, 12)


def test_new_buildings_are_the_last_of_their_kind_in_the_cell() -> None:
    new = (NewBuildings(CELL, BuildingKind.HOUSE, 2, 1),)

    found = newest([new], {(CELL, BuildingKind.HOUSE): 3})

    assert found == [(new, new[0], [1, 2])]


def test_a_new_building_that_merged_or_went_is_marked_no_more() -> None:
    houses = (NewBuildings(CELL, BuildingKind.HOUSE, 2, 1),)
    tenement = (NewBuildings(CELL, BuildingKind.TENEMENT, 1, 0),)

    found = newest([tenement, houses], {(CELL, BuildingKind.TENEMENT): 1})

    assert found == [(tenement, tenement[0], [0])]


def test_a_building_put_up_where_a_new_one_went_is_marked_once_for_its_own_month() -> None:
    later = (NewBuildings(CELL, BuildingKind.HOUSE, 1, 0),)
    earlier = (NewBuildings(CELL, BuildingKind.HOUSE, 1, 0),)

    found = newest([later, earlier], {(CELL, BuildingKind.HOUSE): 1})

    assert found == [(later, later[0], [0])]


def test_the_glow_runs_round_a_building_and_never_over_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    pictures: list[npt.NDArray[np.uint8]] = []
    monkeypatch.setattr(
        hello_imgui,
        "create_texture_gpu_from_rgba_data",
        lambda pixels: pictures.append(pixels) or FakeTexture(),
    )
    world, _, _ = world_over_mountains()
    world.constructions.build(Building((10, 4), BuildingKind.TENEMENT))
    world.buildings_changed([(10, 4)])
    new = (NewBuildings((10, 4), BuildingKind.TENEMENT, 1),)
    everywhere = ((0.0, 0.0), (1e5, 1e5))

    with gui_context():
        imgui.new_frame()
        marks = NewMarks(world)
        while not marks.draw(
            imgui.get_background_draw_list(), [(new, 1.0)], (0, 0), 4, 1, everywhere
        ):
            pass
        imgui.end_frame()

    (picture,) = pictures
    shows = picture[..., 3]
    tall, wide = shows.shape
    assert shows.max() > 200
    assert shows[tall // 2, wide // 2] == 0
    assert shows[0].max() < 40
    strongest = picture[np.unravel_index(shows.argmax(), shows.shape)][:3]
    assert strongest.argmax() == np.argmax(TIER_COLOURS[RARITY[BuildingKind.TENEMENT]])
