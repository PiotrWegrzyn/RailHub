import argparse
import random
from pathlib import Path

import pytest

from railroads import maps, newgame
from railroads.newgame import EARLIEST_START_YEAR, make_game
from railroads.saves import Saves
from railroads.settings import MapChoice, Settings
from railroads.sim.constructions import Constructions
from railroads.sim.grids import HexGrid
from railroads.sim.lots import START_CELLS, Lots
from railroads.sim.steps import Steps
from railroads.sim.tilemap import TileMap
from railroads.ui.cli import settings_from
from railroads.ui.main_menu import MainMenu, map_note, maps_by_level, random_seed


def command_line(**given: object) -> argparse.Namespace:
    args = {"seed": None, "poland": False, "map": None, "years": None, "simulate": None}
    return argparse.Namespace(**(args | given))


def test_every_baked_map_is_offered_in_the_menu_and_nothing_else_is() -> None:
    titles = {start.title for start in maps.START_MAPS}

    choices = {choice.value for choice in MapChoice if choice.offered}

    assert choices == titles
    assert MapChoice.WORLD.start_map is None
    assert not MapChoice.TUTORIAL.offered


@pytest.mark.parametrize("start", maps.START_MAPS, ids=lambda start: start.key)
def test_each_baked_map_ships_covering_its_place_at_two_km_a_cell(start: maps.StartMap) -> None:
    bounds = start.bounds
    expected = HexGrid.covering(bounds.width_km, bounds.height_km, 2.0)

    tile_map = maps.load(start.key, "hex")

    assert tile_map.bounds == bounds
    assert tile_map.grid == expected
    assert maps.map_file(start.key, "hex").stat().st_size < 300_000


def test_baked_maps_can_be_long_and_thin_either_way() -> None:
    chile = maps.load("chile", "hex").grid
    japan = maps.load("japan", "hex").grid

    chile_width, chile_height = chile.size()
    japan_width, japan_height = japan.size()

    assert chile_height > 2 * chile_width
    assert japan_width > 1.5 * japan_height


def test_a_start_map_is_found_by_its_key_or_its_menu_title() -> None:
    by_key = maps.start_map("japan")

    by_title = maps.start_map("Japan: Osaka to Nagoya")

    assert by_key is not None and by_key.key == "japan"
    assert by_title is by_key
    assert maps.start_map("atlantis") is None


def test_a_game_on_a_long_thin_map_starts_on_the_honeycomb_round_its_start_and_loads_again(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def no_growth(tile_map: TileMap, *_: object, **__: object) -> Steps[Constructions]:
        yield
        return Constructions(tile_map)

    monkeypatch.setattr(newgame, "seed_steps", no_growth)
    saves = Saves(tmp_path)
    settings = Settings(seed=3, map=MapChoice.CHILE, start_year=EARLIEST_START_YEAR)

    saved = make_game(settings, report=lambda _: None)
    saves.save("Andes", saved)
    loaded = saves.load("Andes")
    place = maps.load("chile", "hex")
    start = place.window(*Lots.around(place, maps.start_map("chile").start).window())
    locked = loaded.game.tile_map.locked

    assert saved.title == "Central Chile, seed 3"
    assert loaded.title == saved.title
    assert loaded.settings == settings
    assert loaded.game.tile_map.grid == start.grid
    assert loaded.game.tile_map.bounds == start.bounds
    assert locked is not None
    assert int((~locked).sum()) == pytest.approx(START_CELLS, rel=0.03)


def test_the_command_line_picks_a_baked_map_by_its_key() -> None:
    settings = settings_from(command_line(map="japan", seed=4))

    assert settings is not None
    assert settings.map == MapChoice.JAPAN
    assert settings.seed == 4


@pytest.mark.parametrize(
    ("given", "expected"),
    [({"poland": True}, MapChoice.POLAND), ({"seed": 9}, MapChoice.WORLD)],
)
def test_the_command_line_still_offers_poland_and_a_random_place(
    given: dict, expected: MapChoice
) -> None:
    settings = settings_from(command_line(**given))

    assert settings is not None
    assert settings.map == expected


def test_the_menu_tells_how_hard_a_map_is_how_much_land_a_game_starts_on_and_what_is_on_it() -> (
    None
):
    note = map_note(MapChoice.BRITAIN)

    assert note.startswith("Normal. About 28,000 km² to start, in seven hexagonal lots. ")
    assert "Scotland" in note


def test_the_menu_tells_what_a_random_place_is() -> None:
    note = map_note(MapChoice.WORLD)

    assert "anywhere in the world" in note


def test_random_seeds_do_not_follow_pythons_random_module() -> None:
    seeds = []

    for _ in range(5):
        random.seed(1)
        seeds.append(random_seed())

    assert len(set(seeds)) > 1


def test_each_menu_opened_offers_its_own_seed(tmp_path: Path) -> None:
    menus = [MainMenu(Saves(tmp_path)) for _ in range(5)]

    seeds = {menu.seed for menu in menus}

    assert len(seeds) > 1


def test_the_menu_lists_the_maps_from_the_easiest_to_the_hardest_and_the_test_map_last() -> None:
    groups = maps_by_level()

    assert [level for level, _ in groups] == ["Easy", "Normal", "Hard", "Extreme", "Test"]
    assert MapChoice.NORWAY in dict(groups)["Extreme"]
