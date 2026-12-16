from collections.abc import Iterator

import numpy as np
import pytest
from imgui_bundle import hello_imgui, imgui  # noqa: TID251
from screens import gui_context

from builders import flat_map, joined_stations
from railroads.sim.constructions import Building, BuildingKind, Constructions
from railroads.sim.growth import Growth
from railroads.sim.routes import build_station
from railroads.ui import paper_land
from railroads.ui.minimap import MapFrame, Panel
from railroads.ui.paper_land import PaperLand, track_pieces
from railroads.ui.pixel.paper_shader import DOUBLE, PLAIN, RUN, Way

PANEL = Panel(100.0, 50.0, 300.0, 200.0)


class Recorder:
    """A shader noting what it is told and asked to draw."""

    def __init__(self) -> None:
        self.land_version: object = None
        self.ways_version: object = None
        self.told: list[str] = []
        self.drawn: list[tuple[tuple[int, int], tuple[float, float], float, float, float]] = []
        self.others: list[Recorder] = []

    def another(self) -> Recorder:
        self.others.append(Recorder())
        return self.others[-1]

    def set_land(self, cells: np.ndarray, version: object) -> None:
        self.told.append("land")
        self.land_version = version

    def set_ways(self, ways: list[Way], version: object) -> None:
        self.told.append("railway")
        self.ways_version = version

    def draw(
        self,
        size: tuple[int, int],
        origin: tuple[float, float],
        ppc: float,
        density: float,
        fine: float,
    ) -> int:
        self.drawn.append((size, origin, ppc, density, fine))
        return 1


@pytest.fixture
def window() -> Iterator[imgui.ImDrawList]:
    with gui_context():
        imgui.get_io().display_framebuffer_scale = imgui.ImVec2(2.0, 2.0)
        imgui.new_frame()
        imgui.begin("window")
        yield imgui.get_window_draw_list()
        imgui.end()
        imgui.render()


@pytest.fixture
def recorder(monkeypatch: pytest.MonkeyPatch) -> Recorder:
    made = Recorder()
    monkeypatch.setattr(hello_imgui, "is_using_hello_imgui", lambda: True)
    monkeypatch.setattr(paper_land.PaperShader, "make", lambda: made)
    return made


def frame_of(growth: Growth, zoom: float = 1.0) -> MapFrame:
    return MapFrame.of(PANEL, growth.grid.size(), zoom)


def test_the_graphics_card_is_told_the_land_and_the_railway_again_only_once_they_change(
    window: imgui.ImDrawList, recorder: Recorder
) -> None:
    growth, _ = joined_stations()
    forests = [0]
    land = PaperLand(growth, lambda: forests[0])
    ways = [Way(np.array([(1.0, 1.0), (2.0, 1.0)]))]
    told = []

    land.draw(window, frame_of(growth), ways, 10.0)
    land.draw(window, frame_of(growth, 2.0), ways, 10.0)
    told.append(list(recorder.told))
    growth.build(Building((2, 2), BuildingKind.HOUSE))
    land.draw(window, frame_of(growth), ways, 10.0)
    told.append(list(recorder.told))
    forests[0] += 1
    land.draw(window, frame_of(growth), ways, 10.0)
    told.append(list(recorder.told))
    land.draw(window, frame_of(growth), [*ways], 10.0)

    assert told == [
        ["land", "railway"],
        ["land", "railway", "land"],
        ["land", "railway", "land", "land"],
    ]
    assert recorder.told[-1] == "railway"


def test_the_picture_takes_the_maps_place_in_the_screens_own_pixels(
    window: imgui.ImDrawList, recorder: Recorder
) -> None:
    growth, _ = joined_stations()
    frame = frame_of(growth, 3.0)

    PaperLand(growth, lambda: 0).draw(window, frame, [], 10.0, 0.7)

    [(size, origin, ppc, density, fine)] = recorder.drawn
    assert size == (600, 400)
    assert (ppc, density, fine) == (pytest.approx(frame.scale * 2.0), 2.0, 0.7)
    assert origin == pytest.approx(frame.to_map(PANEL.left, PANEL.top), abs=0.5 / ppc)


def test_without_the_graphics_card_the_railway_is_drawn_on_plain_paper(
    window: imgui.ImDrawList, monkeypatch: pytest.MonkeyPatch
) -> None:
    growth, _ = joined_stations()
    monkeypatch.setattr(hello_imgui, "is_using_hello_imgui", lambda: False)
    bare = PaperLand(growth, lambda: 0)
    ways = [
        Way(np.array([(5.0, 5.0), (9.0, 5.0)]), DOUBLE),
        Way(np.array([(9.0, 5.0), (12.0, 5.0)]), RUN),
    ]

    sizes = [window.vtx_buffer.size()]
    for lines in ([], ways):
        bare.draw(window, frame_of(growth), lines, 10.0)
        sizes.append(window.vtx_buffer.size())

    paper, with_railway = np.diff(sizes).tolist()
    assert with_railway > paper > 0


def test_without_the_graphics_card_every_line_of_a_table_of_them_is_drawn(
    window: imgui.ImDrawList, monkeypatch: pytest.MonkeyPatch
) -> None:
    growth, _ = joined_stations()
    monkeypatch.setattr(hello_imgui, "is_using_hello_imgui", lambda: False)
    bare = PaperLand(growth, lambda: 0)
    lines = np.array([[(5.0, 5.0), (5.5, 5.0)], [(8.0, 5.0), (8.5, 5.0)], [(9.0, 7.0), (9.5, 7.0)]])

    sizes = [window.vtx_buffer.size()]
    for table in (lines[:0], lines[:1], lines):
        bare.draw(window, frame_of(growth), [Way(table, PLAIN)], 10.0)
        sizes.append(window.vtx_buffer.size())

    none, one, three = np.diff(sizes).tolist()
    assert three - none == 3 * (one - none) > 0


def test_another_map_of_the_same_land_is_told_of_it_apart_and_compiles_nothing_more(
    window: imgui.ImDrawList, recorder: Recorder
) -> None:
    growth, _ = joined_stations()
    land = PaperLand(growth, lambda: 0)
    small = land.another()
    ways = [Way(np.array([(1.0, 1.0), (2.0, 1.0)]))]

    small.draw(window, frame_of(growth), ways, 10.0)
    land.draw(window, frame_of(growth, 2.0), ways, 10.0)
    small.draw(window, frame_of(growth), ways, 10.0)

    [other] = recorder.others
    assert other.told == recorder.told == ["land", "railway"]
    assert (len(other.drawn), len(recorder.drawn)) == (2, 1)


def test_track_runs_on_through_to_the_middles_of_the_stations_it_joins() -> None:
    growth, railway = joined_stations()
    build_station(growth, (10, 12))
    grid = growth.grid

    pieces, double = track_pieces(railway.constructions)

    xs = pieces[..., 0]
    assert xs.min() == pytest.approx(grid.center(6, 3)[0])
    assert xs.max() == pytest.approx(grid.center(6, 20)[0])
    assert np.unique(pieces[..., 1]).round(9).tolist() == [round(float(grid.center(6, 3)[1]), 9)]
    assert len(double) == len(pieces) and not double.any()


def test_a_map_with_no_track_yet_has_no_piece_of_it() -> None:
    pieces, double = track_pieces(Constructions(flat_map()))

    assert pieces.shape == (0, 3, 2)
    assert len(double) == 0
