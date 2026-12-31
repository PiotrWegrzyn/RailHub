"""Two small maps in the corner of the view, printed on paper like the map beside a schedule, each
with its own toggle: the world, with the game's map marked on it, and the whole game map with the
land, the railway and its stations, and the part on screen outlined. Clicking or dragging on the
second one moves the view there, and the wheel over it zooms it in, through OVERVIEW_ZOOMS, to the
part of the map around the view."""

from collections.abc import Sequence
from dataclasses import dataclass, replace
from math import sqrt
from typing import Protocol

import numpy as np
from imgui_bundle import hello_imgui, imgui

from railroads.mapgen.world import WorldLand
from railroads.sim.geo import Bounds
from railroads.sim.tilemap import TileMap
from railroads.ui import kit, palette
from railroads.ui.iso_camera import IsoCamera, Vec2
from railroads.ui.pixel.paper_shader import PAPER, SHORE, WATER, Way
from railroads.ui.theme import bold_font, rgba_u32

# The top left and bottom right corners of something on the screen.
type Box = tuple[Vec2, Vec2]

# How far the frame round each map stands out past the map itself.
FRAME_PAD = 4.0
# Latitudes the world map shows, north to south; the poles are left out.
WORLD_NORTH = 84.0
WORLD_SOUTH = -60.0
WORLD_WIDTH = 300.0
# The overview takes as much of the screen as a square OVERVIEW_SIDE on a side, so a tall or wide
# map shows as big as a square one, but its longer side no more than OVERVIEW_LONGEST.
OVERVIEW_SIDE = 230.0
OVERVIEW_LONGEST = 300.0
MARGIN = 12.0
GAP = 8.0
# Smallest size of the map's box on the world map, in pixels, so a small map still shows.
MIN_BOX = 6.0
# How many times as close the overview can show the map.
OVERVIEW_ZOOMS = (1, 2, 4, 8)

# The sea and the land of the world's picture, as the land for sale is drawn from it too, and how
# rounded the maps' corners are.
SEA_RGB = (32, 58, 92)
LAND_RGB = (138, 150, 104)
ROUNDING = 4.0
# How big the trees and all else on the land are against those on the bigger map beside a schedule.
FINE = 0.7
# How far, in pixels, a station's ring reaches on the overview at each of OVERVIEW_ZOOMS.
STATION_REACH = (2.0, 2.4, 2.8, 3.2)
# The ink marking on the maps what the view shows and where the game's map lies in the world, with
# a light edge, the faint cross leading to the latter, and the shade over what the view leaves out.
MARK = palette.WALNUT
HALO = (0.99, 0.97, 0.93, 0.95)
CROSS = (*palette.BRONZE_DARK[:3], 0.4)
SHADE = (*palette.WALNUT[:3], 0.09)


@dataclass(frozen=True, slots=True)
class Panel:
    left: float
    top: float
    width: float
    height: float

    @property
    def right(self) -> float:
        return self.left + self.width

    @property
    def bottom(self) -> float:
        return self.top + self.height

    def contains(self, x: float, y: float) -> bool:
        return self.left <= x < self.right and self.top <= y < self.bottom

    def clear_of(self, bar: Box) -> Panel:
        """The panel where it is, or, where its frame would run under the bar, just over it."""
        (_, bar_top), (bar_right, _) = bar
        if self.left - FRAME_PAD - GAP >= bar_right:
            return self
        lowest = bar_top - GAP - FRAME_PAD - self.height
        return replace(self, top=min(self.top, lowest))


@dataclass(frozen=True, slots=True)
class MapFrame:
    """Where the map shows in its panel: the map point at the panel's top-left corner and how
    many pixels a map unit takes."""

    panel: Panel
    origin: Vec2
    scale: float

    @classmethod
    def of(cls, panel: Panel, map_size: Vec2, zoom: float, focus: Vec2 | None = None) -> MapFrame:
        """`zoom` times as close as the whole map fitting the panel, centred on `focus` but kept
        on the map, and centred on the map along a side it doesn't fill."""
        width, height = map_size
        scale = min(panel.width / width, panel.height / height) * zoom
        cx, cy = (width / 2, height / 2) if focus is None else focus
        return cls(
            panel,
            (_start(cx, panel.width / scale, width), _start(cy, panel.height / scale, height)),
            scale,
        )

    @property
    def center(self) -> Vec2:
        return (
            self.origin[0] + self.panel.width / self.scale / 2,
            self.origin[1] + self.panel.height / self.scale / 2,
        )

    def to_screen(self, x: float, y: float) -> Vec2:
        return (
            self.panel.left + (x - self.origin[0]) * self.scale,
            self.panel.top + (y - self.origin[1]) * self.scale,
        )

    def to_map(self, screen_x: float, screen_y: float) -> Vec2:
        return (
            self.origin[0] + (screen_x - self.panel.left) / self.scale,
            self.origin[1] + (screen_y - self.panel.top) / self.scale,
        )


def _start(center: float, span: float, length: float) -> float:
    if span >= length:
        return (length - span) / 2
    return min(max(center - span / 2, 0.0), length - span)


@dataclass(frozen=True, slots=True)
class MinimapLayout:
    """Where the maps that are shown sit on screen, side by side in the bottom-right corner of
    the view: the overview of the game map in the corner, the world to its left."""

    world: Panel | None
    overview: Panel | None
    map_size: Vec2
    # The part of the map the overview shows: its left, top, right and bottom in map units.
    window: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)

    @classmethod
    def of(
        cls,
        map_size: Vec2,
        bottom_right: Vec2,
        overview: bool = True,
        world: bool = True,
        zoom: int = 1,
        focus: Vec2 | None = None,
        bar: Box = ((0.0, 0.0), (0.0, 0.0)),
    ) -> MinimapLayout:
        """`zoom` times as close, the overview shows the part of the map around `focus`, kept
        on the map. A map with too little room beside the build `bar`, whose corners are given,
        stands over it."""
        width, height = map_size
        scale = min(OVERVIEW_SIDE / sqrt(width * height), OVERVIEW_LONGEST / max(width, height))
        right = bottom_right[0] - MARGIN
        overview_panel = None
        if overview:
            overview_panel = Panel(
                right - width * scale,
                bottom_right[1] - MARGIN - height * scale,
                width * scale,
                height * scale,
            ).clear_of(bar)
            right = overview_panel.left - GAP
        world_panel = None
        if world:
            world_height = WORLD_WIDTH * (WORLD_NORTH - WORLD_SOUTH) / 360.0
            world_panel = Panel(
                right - WORLD_WIDTH,
                bottom_right[1] - MARGIN - world_height,
                WORLD_WIDTH,
                world_height,
            ).clear_of(bar)
        return cls(world_panel, overview_panel, map_size, _window(map_size, zoom, focus))

    def contains(self, x: float, y: float) -> bool:
        return any(panel.contains(x, y) for panel in (self.world, self.overview) if panel)

    def world_point(self, lon: float, lat: float) -> Vec2:
        panel = self.world
        assert panel is not None
        return (
            panel.left + (lon + 180.0) / 360.0 * panel.width,
            panel.top + (WORLD_NORTH - lat) / (WORLD_NORTH - WORLD_SOUTH) * panel.height,
        )

    def map_box(self, bounds: Bounds) -> tuple[float, float, float, float]:
        """Left, top, right and bottom of the map's box on the world, made big enough to see."""
        left, top = self.world_point(bounds.west, bounds.north)
        right, bottom = self.world_point(bounds.east, bounds.south)
        grow_x = max(0.0, MIN_BOX - (right - left)) / 2
        grow_y = max(0.0, MIN_BOX - (bottom - top)) / 2
        return left - grow_x, top - grow_y, right + grow_x, bottom + grow_y

    def overview_point(self, x: float, y: float) -> Vec2:
        panel, (x0, y0, x1, y1) = self.overview, self.window
        assert panel is not None
        return (
            panel.left + (x - x0) / (x1 - x0) * panel.width,
            panel.top + (y - y0) / (y1 - y0) * panel.height,
        )

    def overview_to_map(self, screen_x: float, screen_y: float) -> Vec2:
        """The map point under a spot on the overview, kept on the part it shows."""
        panel, (x0, y0, x1, y1) = self.overview, self.window
        assert panel is not None
        u = min(max((screen_x - panel.left) / panel.width, 0.0), 1.0)
        v = min(max((screen_y - panel.top) / panel.height, 0.0), 1.0)
        return x0 + u * (x1 - x0), y0 + v * (y1 - y0)


def _window(map_size: Vec2, zoom: int, focus: Vec2 | None) -> tuple[float, float, float, float]:
    width, height = map_size
    span_x, span_y = width / zoom, height / zoom
    cx, cy = (width / 2, height / 2) if focus is None else focus
    x0 = min(max(cx - span_x / 2, 0.0), width - span_x)
    y0 = min(max(cy - span_y / 2, 0.0), height - span_y)
    return x0, y0, x0 + span_x, y0 + span_y


class Land(Protocol):
    """The land under the overview and the railway on it (railroads.ui.paper_land)."""

    def draw(
        self,
        draw_list: imgui.ImDrawList,
        frame: MapFrame,
        ways: Sequence[Way],
        rounding: float,
        fine: float,
    ) -> None: ...


@dataclass(frozen=True, eq=False)
class Network:
    """The railway as the overview shows it: its track, and the middles of its stations."""

    ways: Sequence[Way]
    stations: Sequence[Vec2]


def world_rgba(world: WorldLand) -> np.ndarray:
    """The world's picture: each pixel between the sea's colour and the land's by its share of
    land, looked up from the colour of every share worked out once."""
    share = np.arange(256, dtype=np.float64)[:, None] / 255
    rgb = np.array(SEA_RGB) * (1 - share) + np.array(LAND_RGB) * share
    colours = np.concatenate([rgb, np.full((256, 1), 255.0)], axis=-1).astype(np.uint8)
    return np.ascontiguousarray(colours[world.land])


def paper_world(world: WorldLand) -> np.ndarray:
    """The world printed on paper: pale land and water, with the line of a shore between them."""
    share = np.arange(256, dtype=np.float64)[:, None] / 255
    rgb = np.array(WATER) * (1 - share) + np.array(PAPER) * share
    shore = np.clip(1 - np.abs(2 * share - 1), 0, 1) ** 0.5
    rgb += (np.array(SHORE) - rgb) * shore * 0.8
    colours = np.concatenate([rgb, np.full((256, 1), 255.0)], axis=-1).astype(np.uint8)
    return np.ascontiguousarray(colours[world.land])


class Minimap:
    def __init__(self, tile_map: TileMap, world: WorldLand) -> None:
        self.tile_map = tile_map
        self.world = world
        # The overview of the game map, and the world map.
        self.shown = True
        self.world_shown = False
        # How many times as close the overview shows the map, and the map point it is centred
        # on, which follows the view except while the overview is being dragged.
        self.zoom = OVERVIEW_ZOOMS[0]
        self.focus: Vec2 | None = None
        # The world's picture the land for sale is drawn from, and the one shown here.
        self._world_texture: hello_imgui.TextureGpu | None = None
        self._paper_texture: hello_imgui.TextureGpu | None = None

    def zoom_by(self, steps: int) -> None:
        """Zooms the overview in (above 0) or out by so many of OVERVIEW_ZOOMS."""
        at = OVERVIEW_ZOOMS.index(self.zoom) + steps
        self.zoom = OVERVIEW_ZOOMS[min(max(at, 0), len(OVERVIEW_ZOOMS) - 1)]

    def world_texture(self) -> imgui.ImTextureRef:
        if self._world_texture is None:
            rgba = world_rgba(self.world)
            self._world_texture = hello_imgui.create_texture_gpu_from_rgba_data(rgba)
        return imgui.ImTextureRef(self._world_texture.texture_id())

    def draw(
        self,
        draw_list: imgui.ImDrawList,
        layout: MinimapLayout,
        land: Land,
        network: Network,
        view_corners: list[Vec2],
    ) -> None:
        """Draws the maps the layout holds, the overview with this land and railway."""
        if layout.world is not None:
            self._draw_world(draw_list, layout)
        if layout.overview is not None:
            self._draw_overview(draw_list, layout, land, network, view_corners)

    def _draw_world(self, draw_list: imgui.ImDrawList, layout: MinimapLayout) -> None:
        panel = layout.world
        assert panel is not None
        if self._paper_texture is None:
            rgba = paper_world(self.world)
            self._paper_texture = hello_imgui.create_texture_gpu_from_rgba_data(rgba)
        _frame(draw_list, panel)
        draw_list.add_image_rounded(
            imgui.ImTextureRef(self._paper_texture.texture_id()),
            (panel.left, panel.top),
            (panel.right, panel.bottom),
            (0.0, (90.0 - WORLD_NORTH) / 180.0),
            (1.0, (90.0 - WORLD_SOUTH) / 180.0),
            rgba_u32((1.0, 1.0, 1.0, 1.0)),
            ROUNDING,
        )
        left, top, right, bottom = layout.map_box(self.tile_map.bounds)
        mid_x, mid_y = (left + right) / 2, (top + bottom) / 2
        draw_list.push_clip_rect((panel.left, panel.top), (panel.right, panel.bottom), True)
        cross = rgba_u32(CROSS)
        draw_list.add_line((panel.left, mid_y), (left, mid_y), cross)
        draw_list.add_line((right, mid_y), (panel.right, mid_y), cross)
        draw_list.add_line((mid_x, panel.top), (mid_x, top), cross)
        draw_list.add_line((mid_x, bottom), (mid_x, panel.bottom), cross)
        _outline(draw_list, [(left, top), (right, top), (right, bottom), (left, bottom)])
        draw_list.pop_clip_rect()

    def _draw_overview(
        self,
        draw_list: imgui.ImDrawList,
        layout: MinimapLayout,
        land: Land,
        network: Network,
        view_corners: list[Vec2],
    ) -> None:
        panel = layout.overview
        assert panel is not None
        _frame(draw_list, panel)
        x0, y0, x1, _ = layout.window
        frame = MapFrame(panel, (x0, y0), panel.width / (x1 - x0))
        land.draw(draw_list, frame, network.ways, ROUNDING, FINE)
        draw_list.push_clip_rect((panel.left, panel.top), (panel.right, panel.bottom), True)
        face, rim = rgba_u32(palette.FACE), rgba_u32(palette.WALNUT)
        reach = STATION_REACH[OVERVIEW_ZOOMS.index(self.zoom)]
        for x, y in network.stations:
            at = frame.to_screen(x, y)
            if panel.contains(*at):
                draw_list.add_circle_filled(at, reach + 0.5, rim)
                draw_list.add_circle_filled(at, reach - 0.8, face)
        view = [layout.overview_point(x, y) for x, y in view_corners]
        _shade_round(draw_list, panel, view)
        _outline(draw_list, view)
        if self.zoom > 1:
            label = f"x{self.zoom}"
            size = imgui.calc_text_size(label)
            left, top = panel.right - size.x - 7, panel.top + 3
            halo, ink = rgba_u32(HALO), rgba_u32(palette.INK)
            font, letters = bold_font(), imgui.get_font_size()
            for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                draw_list.add_text(font, letters, (left + dx, top + dy), halo, label)
            draw_list.add_text(font, letters, (left, top), ink, label)
        draw_list.pop_clip_rect()


def _shade_round(draw_list: imgui.ImDrawList, panel: Panel, corners: list[Vec2]) -> None:
    """Shades what of a map lies round these corners, where they stand square to it."""
    xs, ys = sorted(x for x, _ in corners), sorted(y for _, y in corners)
    if xs[1] - xs[0] > 0.5 or ys[1] - ys[0] > 0.5:
        return
    left, right = (min(max(x, panel.left), panel.right) for x in (xs[0], xs[-1]))
    top, bottom = (min(max(y, panel.top), panel.bottom) for y in (ys[0], ys[-1]))
    shade = rgba_u32(SHADE)
    draw_list.add_rect_filled((panel.left, panel.top), (panel.right, top), shade)
    draw_list.add_rect_filled((panel.left, bottom), (panel.right, panel.bottom), shade)
    draw_list.add_rect_filled((panel.left, top), (left, bottom), shade)
    draw_list.add_rect_filled((right, top), (panel.right, bottom), shade)


def _outline(draw_list: imgui.ImDrawList, corners: list[Vec2]) -> None:
    """A light line round these corners with dark edges, to show on any land."""
    line, closed = [imgui.ImVec2(*corner) for corner in corners], imgui.ImDrawFlags_.closed.value
    draw_list.add_polyline(line, rgba_u32(MARK), 3.6, closed)
    draw_list.add_polyline(line, rgba_u32(HALO), 1.6, closed)


def view_corners(camera: IsoCamera, center: Vec2, top_left: Vec2, bottom_right: Vec2) -> list[Vec2]:
    """The map points at the corners of the screen, in order around it."""
    (left, top), (right, bottom) = top_left, bottom_right
    return [
        camera.to_plane(x, y, center)
        for x, y in ((left, top), (right, top), (right, bottom), (left, bottom))
    ]


def _frame(draw_list: imgui.ImDrawList, panel: Panel) -> None:
    """A plate of fluted walnut with a bronze rim under a map."""
    pad = FRAME_PAD
    low = imgui.ImVec2(panel.left - pad, panel.top - pad)
    high = imgui.ImVec2(panel.right + pad, panel.bottom + pad)
    kit.wood_rect(draw_list, low, high, 6.0, fill=True)
