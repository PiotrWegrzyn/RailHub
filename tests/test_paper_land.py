from collections.abc import Iterator

import numpy as np
import pytest
from imgui_bundle import hello_imgui, imgui  # noqa: TID251
from screens import gui_context

from builders import joined_stations
from railroads.sim.constructions import Building, BuildingKind
from railroads.sim.growth import Growth
from railroads.ui import paper_land
from railroads.ui.minimap import Panel
from railroads.ui.paper_land import PaperLand
from railroads.ui.pixel.paper_shader import DOUBLE, RUN, Way
from railroads.ui.route_map import MapFrame

PANEL = Panel(100.0, 50.0, 300.0, 200.0)


class Recorder:
    """A shader noting what it is told and asked to draw."""

    def __init__(self) -> None:
        self.land_version: object = None
        self.ways_version: object = None
        self.told: list[str] = []
        self.drawn: list[tuple[tuple[int, int], tuple[float, float], float, float]] = []

    def set_land(self, cells: np.ndarray, version: object) -> None:
        self.told.append("land")
        self.land_version = version

    def set_ways(self, ways: list[Way], version: object) -> None:
        self.told.append("railway")
        self.ways_version = version

    def draw(
        self, size: tuple[int, int], origin: tuple[float, float], ppc: float, density: float
    ) -> int:
        self.drawn.append((size, origin, ppc, density))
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

    PaperLand(growth, lambda: 0).draw(window, frame, [], 10.0)

    [(size, origin, ppc, density)] = recorder.drawn
    assert size == (600, 400)
    assert (ppc, density) == (pytest.approx(frame.scale * 2.0), 2.0)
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
