import random
from types import SimpleNamespace

import pytest
from imgui_bundle import imgui
from screens import gui_context

from railroads.sim.constructions import CELL_SPACE, Building, BuildingKind, Constructions
from railroads.sim.facilities import SHED_LEVELS
from railroads.sim.tilemap import Terrain
from railroads.sim.track_rules import Bridge
from railroads.sim.trains import ENGINES
from railroads.ui.iso_camera import ZOOM_CELL_WIDTHS
from railroads.ui.menu_scene import (
    AIRPORT,
    CITY,
    CITY_LEVEL,
    OLD_TOWN,
    PLATFORM,
    SHOWN_COLS,
    MenuScene,
    layout_camera,
    layout_game,
    zoom_for,
)
from railroads.ui.pixel.road_surfaces import motoring


def _junctions(constructions: Constructions) -> int:
    return sum(
        any(
            set(piece.ends) & set(other.ends)
            for piece in pieces
            for other in pieces
            if piece is not other
        )
        for _, pieces in ((cell, constructions.track_at(cell)) for cell, _ in constructions.cells())
    )


@pytest.mark.parametrize("seed", range(3))
def test_every_train_of_the_layout_has_a_way_round_its_stops_and_fuel_for_every_leg(
    seed: int,
) -> None:
    railway = layout_game(random.Random(seed)).railway

    legs = [railway.leg_lengths(train.stops, train.engine) for train in railway.trains]
    short = [railway.long_legs(train) for train in railway.trains]

    assert all(None not in way for way in legs)
    assert not any(short)


def test_the_maglev_crosses_the_river_on_a_concrete_bridge_over_its_rails() -> None:
    constructions = layout_game(random.Random(0)).constructions
    terrain = constructions.tile_map.terrain

    guideway = [piece for piece in constructions.track() if piece.maglev]
    over_water = [piece for piece in guideway if terrain[piece.cell] == Terrain.RIVER]

    assert over_water
    assert {piece.bridge for piece in over_water} == {Bridge.CONCRETE}
    assert all(piece.rails for piece in guideway)


def test_only_the_maglev_flies_over_track_and_the_spurs_meet_the_main_line() -> None:
    constructions = layout_game(random.Random(0)).constructions

    flyovers = [piece for piece in constructions.track() if constructions.is_flyover(piece)]

    assert all(piece.maglev for piece in flyovers)
    assert _junctions(constructions) >= 1


def test_the_city_station_has_its_level_its_platform_and_a_shed_as_high_as_it_goes() -> None:
    game = layout_game(random.Random(0))

    shed = game.constructions.shed_of(CITY)

    assert game.railway.level(CITY) == CITY_LEVEL
    assert game.constructions.main_station(PLATFORM) == CITY
    assert shed is not None
    assert game.railway.shed_level(shed) == SHED_LEVELS


def test_the_citys_skyscrapers_stand_nowhere_in_front_of_its_station() -> None:
    constructions = layout_game(random.Random(0)).constructions

    rows = [
        built.cell[0]
        for built in constructions
        if isinstance(built, Building) and built.kind == BuildingKind.SKYSCRAPER
    ]

    assert rows
    assert all(row <= CITY[0] for row in rows)


def test_nothing_filling_a_whole_cell_stands_right_behind_the_citys_station() -> None:
    constructions = layout_game(random.Random(0)).constructions
    around = constructions.tile_map.grid.neighbours(*CITY)

    behind = [constructions.buildings_at(cell) for cell in around if cell[0] < CITY[0]]

    assert all(behind)
    assert all(built.space < CELL_SPACE for buildings in behind for built in buildings)


@pytest.mark.parametrize("seed", range(3))
def test_the_trains_from_the_old_town_are_older_than_those_by_the_airport(seed: int) -> None:
    trains = layout_game(random.Random(seed)).railway.trains

    west = [ENGINES[train.engine].year for train in trains if train.stops[0].cell == OLD_TOWN]
    airport = [
        ENGINES[train.engine].year
        for train in trains
        if AIRPORT in [stop.cell for stop in train.stops]
    ]

    assert west and airport
    assert max(west) < min(airport)


def test_the_layout_stands_in_a_year_its_streets_are_asphalt() -> None:
    game = layout_game(random.Random(0))

    year = game.growth.year

    assert motoring(year)


@pytest.mark.parametrize("width", [800, 1280, 1440, 1920, 2560, 3840])
def test_the_menu_looks_as_close_as_still_shows_enough_cells_across(width: int) -> None:
    zoom = zoom_for(width)

    shown = width / ZOOM_CELL_WIDTHS[zoom]
    closer = width / ZOOM_CELL_WIDTHS[zoom + 1] if zoom + 1 < len(ZOOM_CELL_WIDTHS) else 0.0

    assert shown >= SHOWN_COLS
    assert closer < SHOWN_COLS


@pytest.mark.parametrize("width", [0, 375])
def test_the_menu_on_a_narrow_screen_looks_no_further_out_than_the_pixel_art_is_drawn(
    width: int,
) -> None:
    camera = layout_camera()

    camera.zoom_level = zoom_for(width)

    assert camera.pixel_scale >= 1


class PaintedOnTheThirdFrame:
    """A layout whose map is whole on the third frame, noting the order things are asked in."""

    def __init__(self) -> None:
        self.asked: list[str] = []
        self.frames = 0
        self.game = SimpleNamespace(railway=SimpleNamespace(run=lambda months: None, trains=[]))
        self.ground = SimpleNamespace(draw=lambda *_: True, stand=None, draw_again=None)
        self.pixels = SimpleNamespace(
            draw=self._draw_map, waiting=lambda: 0, draw_near_sides=None, draw_again=None
        )
        self.signals = SimpleNamespace(draw=lambda *_, **__: None)
        self.trains = SimpleNamespace(
            pages_ready=lambda *_: self.asked.append("pages") or True,
            draw=lambda *_: self.asked.append("trains"),
        )

    def _draw_map(self, *_: object, **__: object) -> bool:
        self.frames += 1
        self.asked.append("map")
        return self.frames == 3


def test_the_menus_trains_wait_until_its_whole_map_is_painted() -> None:
    layout = PaintedOnTheThirdFrame()
    scene = MenuScene()
    scene._layout = layout  # type: ignore[assignment]

    with gui_context():
        for _ in range(4):
            imgui.new_frame()
            imgui.begin("menu")
            scene.draw(imgui.ImVec2(0, 0), imgui.ImVec2(1280, 800))
            imgui.end()
            imgui.end_frame()

    assert layout.asked == ["map", "map", "map", "pages", "trains", "map", "trains"]
