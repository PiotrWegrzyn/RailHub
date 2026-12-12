import json
import math
from collections.abc import Iterator
from typing import NamedTuple

import numpy as np
import pytest
from imgui_bundle import hello_imgui, imgui  # noqa: TID251
from PIL import Image
from screens import PLAIN_LOOKS, FakeTexture, gui_context

from builders import flat_map, layer
from railroads.sim.constructions import Constructions, Station, Track, TrackWidth
from railroads.sim.game import Game
from railroads.sim.grids import Cell, HexGrid
from railroads.sim.signals import SIGNAL_GAP, SignalSpot, blocks_of
from railroads.sim.tilemap import Terrain
from railroads.sim.track_rules import Bridge, TrackBed
from railroads.sim.trains import Stop
from railroads.ui.iso_camera import ZOOM_CELL_WIDTHS, IsoCamera
from railroads.ui.pixel.art import signals as art
from railroads.ui.pixel.art.lit_scene import Scene
from railroads.ui.pixel.art.stations import EVERY_LOOK
from railroads.ui.pixel.ground_palette import ASPHALT_HALF, PAVEMENT
from railroads.ui.pixel.sheet import SpriteSheet
from railroads.ui.pixel.signal_layer import SWING, SignalLayer, _Mast
from railroads.ui.pixel.signal_pictures import SIGNALS_INDEX, SIGNALS_PNG, SignalSheet
from railroads.ui.pixel.track_art import (
    BRIDGE_RISE,
    BRIDGE_WIDTH,
    TRACK_SIZE,
    TRUSS_MIDDLE,
    track_spread,
)
from railroads.ui.pixel.track_ribbons import METRE, SHAPE
from railroads.ui.pixel.world import PixelWorld

LAKE, FORK = (9, 5), (9, 6)
TERRAIN = layer(12, 20, Terrain.LAND)
TERRAIN[LAKE] = Terrain.LAKE
MAP = flat_map(12, 20, terrain=TERRAIN)
CELL, FAR = (5, 6), (5, 16)
E, SE, S, W, N = 0, 2, 3, 6, 9
CLOSEST = len(ZOOM_CELL_WIDTHS) - 1


class Standing(NamedTuple):
    """How the map stands a signal: its spot, its mast, how far before the edge its block begins
    at and to the right of the way past it that stands, in cells, and how far it is raised."""

    spot: SignalSpot
    mast: _Mast
    before: float
    aside: float
    rise: float


def onward(
    point: int, width: TrackWidth = TrackWidth.SINGLE, cell: Cell = CELL, **kind: object
) -> Track:
    """Straight track running on from a cell by a track point of it."""
    beyond, entry = MAP.grid.track_exit(cell, point)
    return Track(beyond, tuple(sorted((entry, (entry + 6) % 12))), width, **kind)  # type: ignore[arg-type]


def world_of(constructions: Constructions) -> PixelWorld:
    return PixelWorld(MAP, constructions, SpriteSheet.load(), *PLAIN_LOOKS[HexGrid])


def standing(*built: Station | Track) -> list[Standing]:
    constructions = Constructions(MAP)
    for each in built:
        constructions.build(each)
    masts = SignalLayer(world_of(constructions))._masts(constructions)
    spots = {(spot.cell, spot.at): spot for spot in blocks_of(constructions).spots}
    found = []
    for mast, point, rise in zip(masts.masts, masts.points.T, masts.rises.tolist(), strict=True):
        for arm in mast.arms:
            spot = spots[arm.key[1:]]
            ahead = np.array(spot.heading) / math.hypot(*spot.heading)
            off = point - np.array(spot.at)
            aside = float(off @ np.array([-ahead[1], ahead[0]]))
            found.append(Standing(spot, mast, -float(off @ ahead), aside, rise))
    return found


def top_of(scene: Scene) -> float:
    return max(z for _, _, z in scene.corners)


class Shown:
    """A railway between two stations with the signals of the first on the screen, and the names
    of the pictures they are drawn with."""

    def __init__(self, pictures: list[str]) -> None:
        self.pictures = pictures
        game = Game(Constructions(MAP))
        game.finances.cash = 1_000_000.0
        for cell in (CELL, FAR):
            game.build_station(cell)
        game.lay_track(CELL, FAR)
        self.railway = game.railway
        self.layer = SignalLayer(world_of(game.constructions))
        x, y = MAP.grid.center(*CELL)
        self.camera = IsoCamera(float(x), float(y), *PLAIN_LOOKS[HexGrid])

    def drawn(self, zoom: int = CLOSEST, seconds: float = 1.0) -> list[str]:
        self.camera.zoom_level = zoom
        self.pictures.clear()
        imgui.get_io().delta_time = seconds
        imgui.new_frame()
        paper = imgui.get_foreground_draw_list()
        for near in (False, True):
            self.layer.draw(paper, self.railway, self.camera, (640.0, 400.0), near)
        imgui.end_frame()
        return list(self.pictures)

    def send_a_train(self) -> None:
        train = self.railway.buy()
        assert train is not None
        train.stops = [Stop(CELL), Stop(FAR)]
        while train.along < 1.5:
            self.railway.run(1e-3)


@pytest.fixture
def shown(monkeypatch: pytest.MonkeyPatch) -> Iterator[Shown]:
    pictures: list[str] = []
    monkeypatch.setattr(SignalSheet, "draw", lambda _, __, name, *___: pictures.append(name))
    monkeypatch.setattr(hello_imgui, "create_texture_gpu_from_rgba_data", lambda _: FakeTexture())
    with gui_context():
        yield Shown(pictures)


@pytest.mark.parametrize("width", TrackWidth)
@pytest.mark.parametrize("ends", [(0, 6), (2, 8), (4, 10)])
def test_a_signal_stands_on_the_right_of_its_own_track_clear_of_the_bank(
    ends: tuple[int, int], width: TrackWidth
) -> None:
    track = [onward(end, width) for end in ends]

    signals = standing(Station(CELL, ends), *track)

    beside = [signal.aside - track_spread(track[0], station=True) for signal in signals]
    assert len(signals) == 2
    assert SHAPE.bank_foot * METRE < min(beside) <= max(beside) < 0.1


@pytest.mark.parametrize("ends", [(0, 6), (2, 8), (4, 10)])
def test_a_signal_stands_past_a_street_along_the_edge_but_not_past_a_train_waiting_at_it(
    ends: tuple[int, int],
) -> None:
    signals = standing(Station(CELL, ends), *map(onward, ends))

    for signal in signals:
        assert ASPHALT_HALF + PAVEMENT < signal.before < SIGNAL_GAP


@pytest.mark.parametrize(
    ("ends", "before_trains"), [((W, E), [False, True]), ((N, S), [True, True])]
)
def test_signals_this_side_of_the_track_and_those_reaching_over_it_show_before_its_trains(
    ends: tuple[int, int], before_trains: list[bool]
) -> None:
    signals = standing(Station(CELL, tuple(sorted(ends))), *map(onward, ends))

    ahead = sorted(signals, key=lambda signal: sum(signal.spot.heading))

    assert [signal.mast.near for signal in ahead] == before_trains


def test_a_signal_on_a_bridge_stands_on_a_bracket_off_the_side_of_its_deck() -> None:
    bridge = onward(W, cell=FORK, bed=TrackBed.BRIDGE, bridge=Bridge.STEEL)
    fork = [Track(FORK, (E, W)), Track(FORK, (SE, W))]

    signals = standing(bridge, *fork, onward(E, cell=FORK), onward(SE, cell=FORK))

    raised = [signal for signal in signals if signal.rise]
    assert len(raised) == 2
    for signal in raised:
        assert signal.rise == BRIDGE_RISE
        assert signal.mast.bracket is not None
        assert signal.aside > BRIDGE_WIDTH / 2 * TRACK_SIZE


def test_a_semaphore_stands_lower_than_any_station_and_than_the_truss_of_a_steel_bridge() -> None:
    stations = [Scene() for _ in EVERY_LOOK]
    for look, scene in zip(EVERY_LOOK, stations, strict=True):
        look.build(scene)

    top = top_of(art.mast(1))

    assert top < min(map(top_of, stations))
    assert top * art.UPWARDS < TRUSS_MIDDLE


def test_signals_show_green_on_free_track_and_red_behind_a_train(shown: Shown) -> None:
    before = shown.drawn()
    shown.send_a_train()

    after = shown.drawn()

    assert "green" in before
    assert "red" not in before
    assert "red" in after


def test_an_arm_is_half_way_down_half_way_through_its_fall(shown: Shown) -> None:
    risen = [name for name in shown.drawn() if name.startswith("arm-")]
    shown.send_a_train()

    falling = [name for name in shown.drawn(seconds=SWING / 2) if name.startswith("arm-")]

    steps = [[int(name.split("-")[2]) for name in names] for names in (risen, falling)]
    assert set(steps[0]) == {art.STEPS - 1}
    assert 0 < min(steps[1]) < art.STEPS - 1


def test_far_off_only_the_lamps_of_the_signals_show(shown: Shown) -> None:
    close, far = shown.drawn(), shown.drawn(zoom=ZOOM_CELL_WIDTHS.index(32))

    assert {"mast-1-left", "green"} <= set(close)
    assert set(far) == {"green"}


def test_the_stored_pictures_of_the_signals_are_those_the_code_draws() -> None:
    def colour(sheet: Image.Image, place: list[int]) -> list[float]:
        left, top, width, height, *_ = place
        cut = sheet.crop((left, top, left + width, top + height))
        pixels = np.asarray(cut, dtype=np.float64)
        return (pixels * pixels[..., 3:] / 255).mean(axis=(0, 1)).tolist()

    stored, stored_places = Image.open(SIGNALS_PNG), json.loads(SIGNALS_INDEX.read_text())

    drawn, places = art.drawn_sheet()

    assert stored_places.keys() == places.keys()
    for name, place in places.items():
        assert stored_places[name][2:] == pytest.approx(place[2:], abs=1), name
        assert colour(stored, stored_places[name]) == pytest.approx(colour(drawn, place), abs=2)
