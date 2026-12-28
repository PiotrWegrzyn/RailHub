"""The mouse and keys on the map view: dragging pans, the wheel zooms, a press without a
drag is a click for the build tools (railroads.ui.map_tools), a right click picks a cell or
station or cancels building, or with the growth lens on picks a cell to show its chances, and
letter keys open windows and choose tools."""

from typing import TYPE_CHECKING, Literal

from imgui_bundle import imgui

from railroads.ui.build_menu import Tool
from railroads.ui.iso_camera import Vec2
from railroads.ui.map_tools import LOCKED_CELL
from railroads.ui.minimap import MinimapLayout
from railroads.ui.spotlight import locked

if TYPE_CHECKING:
    from railroads.ui.map_view import MapView

# A press that moves the mouse less than this many pixels is a click, not a drag.
CLICK_SLOP = 4.0
TOOL_KEYS = (
    (imgui.Key._1, Tool.STATION),
    (imgui.Key._2, Tool.TRACK),
    (imgui.Key._3, Tool.BULLDOZE),
)

# How fast the arrow keys move the map, in screen pixels a second.
PAN_SPEED = 900.0


def key_pressed(*keys: imgui.Key) -> bool:
    return any(imgui.is_key_pressed(key, repeat=False) for key in keys)


class MapInput:
    def __init__(self, view: MapView) -> None:
        self._view = view
        self.over_minimap = False
        self._dragged = 0.0
        # Which minimap the current drag started on, if any.
        self._pressed_on: Literal["world", "overview"] | None = None
        self._wheel = 0.0
        self._overview_wheel = 0.0

    def handle_mouse(self, center: Vec2, minimap: MinimapLayout | None) -> None:
        """Reads the mouse over the map, the invisible button drawn last."""
        view = self._view
        camera, grid = view.camera, view.tile_map.grid
        io = imgui.get_io()
        self.over_minimap = minimap is not None and minimap.contains(io.mouse_pos.x, io.mouse_pos.y)
        if imgui.is_item_activated():
            self._dragged = 0.0
            self._pressed_on = (
                None
                if minimap is None or not self.over_minimap
                else "overview"
                if minimap.overview is not None
                and minimap.overview.contains(io.mouse_pos.x, io.mouse_pos.y)
                else "world"
            )
        if imgui.is_item_active():
            self._dragged += abs(io.mouse_delta.x) + abs(io.mouse_delta.y)
            if self._pressed_on is None:
                camera.pan(io.mouse_delta.x, io.mouse_delta.y)
            elif self._pressed_on == "overview" and minimap is not None:
                x, y = minimap.overview_to_map(io.mouse_pos.x, io.mouse_pos.y)
                camera.center_x, camera.center_y = x, y
        on_overview = (
            minimap is not None
            and minimap.overview is not None
            and minimap.overview.contains(io.mouse_pos.x, io.mouse_pos.y)
        )
        if on_overview and imgui.is_item_hovered():
            self._overview_wheel += io.mouse_wheel
            steps = int(self._overview_wheel)
            if steps:
                self._overview_wheel -= steps
                view.minimap.zoom_by(steps)
        if not (self._pressed_on == "overview" and imgui.is_item_active()):
            view.minimap.focus = (camera.center_x, camera.center_y)
        hovered = imgui.is_item_hovered() and not self.over_minimap
        if hovered:
            self._wheel += io.mouse_wheel
            steps = int(self._wheel)
            if steps:
                self._wheel -= steps
                if view.build.placing_track and view.hovered is not None:
                    view.tools.turn_station(view.hovered, steps)
                else:
                    camera.zoom(steps, (io.mouse_pos.x, io.mouse_pos.y), center)
        lots = view.game.lots
        margin = (0.0, 0.0) if lots is None else (2 * lots.radius, 2 * lots.radius)
        camera.keep_within(*grid.size(), margin)
        view.hovered = None
        on_map = None
        if hovered:
            x, y = view.ground_under(io.mouse_pos.x, io.mouse_pos.y, center)
            row, col = grid.cell_at(x, y)
            cell = int(row), int(col)
            station = None
            if view.build.tool == Tool.NONE and not view.shows_growth():
                station = view.station_shown_at(io.mouse_pos.x, io.mouse_pos.y, center)
            if station is not None:
                view.hovered = station
            elif grid.contains(*cell) and not view.tile_map.is_locked(cell):
                view.hovered = cell
            elif not grid.contains(*cell) or view.tile_map.is_locked(cell):
                on_map = camera.to_plane(io.mouse_pos.x, io.mouse_pos.y, center)
        view.land.hover(lots, on_map)
        clicked = imgui.is_item_deactivated() and self._dragged < CLICK_SLOP
        if clicked and self._pressed_on is None:
            if view.hovered is not None:
                view.tools.click(view.hovered)
            elif not locked("land"):
                view.land.click(lots)
        if imgui.is_item_clicked(imgui.MouseButton_.right.value):
            self._right_click()
        view.tools.update_preview(view.hovered)
        view.tools.update_hover_note(view.hovered)

    def _right_click(self) -> None:
        view = self._view
        hovered = view.hovered
        station = None if hovered is None else view.station_of(hovered)
        if view.build.tool == Tool.NONE and hovered is not None and view.opens(hovered):
            view.glanced = None
        if view.build.tool != Tool.NONE:
            view.build.choose(Tool.NONE)
            view.build.say("Building cancelled.")
        elif hovered is not None and not view.opens(hovered):
            view.build.say(LOCKED_CELL)
        elif hovered is not None and view.shows_growth():
            view.selected = hovered
            view.station_window.station = None
        elif station is not None:
            opened = view.station_window.station == station
            view.station_window.station = None if opened else station
            view.port_window.cell = None
            view.selected = None
        elif hovered is not None and view.growth.ports.kind_at(hovered) is not None:
            opened = view.port_window.cell == hovered
            view.port_window.cell = None if opened else hovered
            view.station_window.station = None
            view.selected = None
        elif hovered is not None:
            view.selected = None if view.selected == hovered else hovered
            view.station_window.station = None
            view.port_window.cell = None

    def handle_keys(self) -> None:
        view = self._view
        if imgui.get_io().want_text_input:
            return
        if key_pressed(imgui.Key.m):
            view.toggle_minimap()
        if key_pressed(imgui.Key.w):
            view.toggle_world()
        for key, tool in TOOL_KEYS:
            if key_pressed(key):
                put_away = view.build.tool == tool or locked(f"tool:{tool.value}")
                view.build.choose(Tool.NONE if put_away else tool)
        if key_pressed(imgui.Key.q) and view.build.placing_track:
            view.tools.turn_station(view.hovered)
        if key_pressed(imgui.Key.t) and (view.build.trains.open or not locked("trains")):
            view.build.toggle_trains()
        if key_pressed(imgui.Key.s):
            view.build.stations.open = not view.build.stations.open and not locked("stations")
        if key_pressed(imgui.Key.f) and (view.search.open or not locked("search")):
            view.toggle_search()
        if view.search.kind is not None:
            for key, by in ((imgui.Key.left_arrow, -1), (imgui.Key.right_arrow, 1)):
                if imgui.is_key_pressed(key) and (cell := view.search.step(by)) is not None:
                    view.visit(cell)
            return
        step = PAN_SPEED * imgui.get_io().delta_time
        for key, (x, y) in (
            (imgui.Key.left_arrow, (step, 0.0)),
            (imgui.Key.right_arrow, (-step, 0.0)),
            (imgui.Key.up_arrow, (0.0, step)),
            (imgui.Key.down_arrow, (0.0, -step)),
        ):
            if imgui.is_key_down(key):
                view.camera.pan(x, y)
