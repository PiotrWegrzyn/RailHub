import random

import pytest

from railroads.sim.constructions import Building, BuildingKind, Constructions
from railroads.sim.facilities import SHED_LEVELS
from railroads.sim.tilemap import Terrain
from railroads.sim.track_rules import Bridge
from railroads.ui.iso_camera import ZOOM_CELL_WIDTHS
from railroads.ui.menu_scene import (
    CITY,
    CITY_LEVEL,
    LINE,
    SHOWN_COLS,
    layout_camera,
    layout_game,
    zoom_for,
)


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


def test_the_layout_crosses_water_on_wooden_stone_and_concrete_bridges() -> None:
    constructions = layout_game(random.Random(0)).constructions
    terrain = constructions.tile_map.terrain

    bridges = {
        piece.bridge for piece in constructions.track() if terrain[piece.cell] == Terrain.RIVER
    }

    assert bridges == {Bridge.WOOD, Bridge.STONE, Bridge.CONCRETE}


def test_only_the_maglev_flies_over_track_and_the_lines_meet_at_junctions() -> None:
    constructions = layout_game(random.Random(0)).constructions

    flyovers = [piece for piece in constructions.track() if constructions.is_flyover(piece)]

    assert flyovers
    assert all(piece.maglev for piece in flyovers)
    assert _junctions(constructions) >= 3


def test_the_city_station_has_its_level_and_an_engine_shed_raised_as_high_as_it_goes() -> None:
    game = layout_game(random.Random(0))

    shed = game.constructions.shed_of(CITY)

    assert game.railway.level(CITY) == CITY_LEVEL
    assert shed is not None
    assert game.railway.shed_level(shed) == SHED_LEVELS


def test_the_layouts_skyscrapers_stand_nowhere_in_front_of_the_main_line() -> None:
    constructions = layout_game(random.Random(0)).constructions

    rows = [
        built.cell[0]
        for built in constructions
        if isinstance(built, Building) and built.kind == BuildingKind.SKYSCRAPER
    ]

    assert rows
    assert all(row <= LINE for row in rows)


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
