import importlib
import importlib.util
import tomllib
from pathlib import Path

from railroads.ui.waiting_screen import TIPS, WORK

PAGE = Path(__file__).resolve().parents[1] / "web" / "index.html"
PAINTER = PAGE.with_name("painter.js")
PYPROJECT = Path(__file__).resolve().parents[1] / "pyproject.toml"
BUILD = PAGE.with_name("build_site.py")


def test_the_page_shows_make_believe_work_while_it_loads_in_place_of_loading() -> None:
    page = PAGE.read_text()

    shown = 'id="loader">Turning cogs (0%)...<' in page

    assert shown
    assert "Loading (" not in page


def test_the_page_shows_the_same_make_believe_work_as_the_waiting_screen() -> None:
    page = PAGE.read_text()
    spec = importlib.util.spec_from_file_location("build_site", BUILD)
    assert spec is not None and spec.loader is not None
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)

    work = build.waiting_work()

    assert 'const WORK = "__WORK__";' in page
    assert work == list(WORK)


def test_no_line_on_the_page_calls_for_leeroy() -> None:
    page = PAGE.read_text().lower()

    called = "lero" in page or "jenkins" in page or "jennn" in page

    assert not called


def test_the_landing_page_offers_the_same_tips_as_the_game() -> None:
    page = PAGE.read_text()

    missing = [tip for tip in TIPS if f'"{tip}"' not in page]

    assert missing == []


def test_the_page_starts_the_game_from_the_same_main_as_the_railroads_command() -> None:
    script = tomllib.loads(PYPROJECT.read_text())["project"]["scripts"]["railroads"]
    module, function = script.split(":")
    page = PAGE.read_text()

    started = f"from {module} import {function}" in page

    assert started
    assert callable(getattr(importlib.import_module(module), function))


def test_workers_run_the_wheel_the_page_loaded_rather_than_fetching_their_own() -> None:
    painter = PAINTER.read_text()
    page = PAGE.read_text()

    fetched_by_worker = "wheels/" in painter or "__VERSION__" in painter
    handed_over = 'postMessage({ kind: "start", wheel })' in page

    assert not fetched_by_worker
    assert handed_over


def test_every_file_of_the_game_the_page_fetches_changes_its_address_with_the_version() -> None:
    page = PAGE.read_text()

    assert "sprites/${name}?v=__VERSION__" in page
    assert "painter.js?v=__VERSION__" in page
    assert "wheels/railroads-__VERSION__" in page
