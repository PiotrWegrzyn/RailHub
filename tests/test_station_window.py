from collections.abc import Iterator

import pytest
from imgui_bundle import hello_imgui, imgui
from screens import FakeTexture, gui_context

from builders import joined_stations
from railroads.sim.facilities import Facility
from railroads.ui import kit, station_window


@pytest.fixture
def gui(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    with gui_context():
        monkeypatch.setattr(
            hello_imgui, "create_texture_gpu_from_rgba_data", lambda _: FakeTexture()
        )
        yield


def test_a_double_click_on_a_facilitys_price_puts_it_up_without_closing_it_again(
    gui: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, railway = joined_stations()
    station = (6, 3)
    railway.finances.cash = 1e9
    while railway.level(station) < 5 and railway.upgrade(station):
        pass
    built: list[frozenset[Facility]] = []
    monkeypatch.setattr(kit, "button", lambda *_, **__: True)
    imgui.get_io().delta_time = 0.1

    for _ in range(9):
        imgui.new_frame()
        imgui.begin("Station")
        station_window._facility_button(
            railway,
            station,
            Facility.REFRESHMENT_ROOM,
            railway.facilities_at(station),
            railway.level(station),
            lambda _, __: None,
            lambda _: None,
        )
        imgui.end()
        imgui.end_frame()
        built.append(frozenset(railway.facilities_at(station)))

    stands = [Facility.REFRESHMENT_ROOM in now for now in built]
    assert stands[:4] == [True] * 4
    assert not all(stands)
