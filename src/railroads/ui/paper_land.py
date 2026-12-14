"""What lies under the stations on the schedule's map and the minimap: the land and the railway
drawn by the graphics card as a map printed on paper (railroads.ui.pixel.paper_shader), or where it
can't, the railway alone on plain paper."""

from collections.abc import Callable, Sequence

import numpy as np
import numpy.typing as npt
from imgui_bundle import hello_imgui, imgui

from railroads.sim.constructions import Constructions, TrackWidth
from railroads.sim.growth import Growth
from railroads.ui.iso_camera import Vec2
from railroads.ui.minimap import MapFrame
from railroads.ui.pixel.paper_shader import (
    DOUBLE,
    PAPER,
    PLAIN,
    PLAIN_WIDE,
    ROUTE,
    RUN,
    SINGLE,
    TRACK_INK,
    TRACK_WIDE,
    PaperShader,
    Way,
    paper_cells,
)
from railroads.ui.theme import color_u32

# How wide each kind of track is where the graphics card doesn't draw it.
WIDE = {SINGLE: TRACK_WIDE[0], DOUBLE: TRACK_WIDE[1], PLAIN: PLAIN_WIDE}


class PaperLand:
    def __init__(
        self,
        growth: Growth,
        forests: Callable[[], int],
        shader: Callable[[], PaperShader | None] | None = None,
    ) -> None:
        """The map of a game's land, whose woods are as they were until `forests` changes, drawn by
        a shader of its own or the one given."""
        self._growth = growth
        self._forests = forests
        self._make = _made if shader is None else shader
        self._shader: PaperShader | None = None
        self._tried = False

    def another(self) -> PaperLand:
        """Another map of the same land, whose shader takes no compiling of its own."""

        def shader() -> PaperShader | None:
            first = self.ready()
            return None if first is None else first.another()

        return PaperLand(self._growth, self._forests, shader)

    @property
    def size(self) -> Vec2:
        return self._growth.grid.size()

    def ready(self) -> PaperShader | None:
        """The map's shader, made the first time it is wanted in a real window."""
        if not self._tried:
            self._tried = True
            self._shader = self._make()
        return self._shader

    def draw(
        self,
        draw_list: imgui.ImDrawList,
        frame: MapFrame,
        ways: Sequence[Way],
        rounding: float,
        fine: float = 1.0,
    ) -> None:
        """Draws what the frame shows, its corners rounded off, the trees and all else on the land
        `fine` times their size, with the railway's lines `ways`, the same list as long as they
        have not changed."""
        shader, panel = self.ready(), frame.panel
        if shader is None:
            self._draw_plain(draw_list, frame, ways, rounding)
            return
        constructions = self._growth.constructions
        version = constructions.version, self._forests()
        if shader.land_version != version:
            cells = paper_cells(constructions.tile_map, self._growth.points())
            shader.set_land(cells, version)
        if shader.ways_version is not ways:
            shader.set_ways(ways, ways)
        density = imgui.get_io().display_framebuffer_scale.x
        left, top = (round(at * density) / density for at in (panel.left, panel.top))
        size = round(panel.width * density), round(panel.height * density)
        ppc = frame.scale * density
        x, y = frame.to_map(left, top)
        # On whole pixels, so that nothing on the paper shimmers while the map is dragged.
        origin = round(x * ppc) / ppc, round(y * ppc) / ppc
        texture = imgui.ImTextureRef(shader.draw(size, origin, ppc, density, fine))
        far = left + size[0] / density, top + size[1] / density
        white = color_u32((1.0, 1.0, 1.0, 1.0))
        draw_list.add_image_rounded(texture, (left, top), far, (0, 0), (1, 1), white, rounding)

    @staticmethod
    def _draw_plain(
        draw_list: imgui.ImDrawList, frame: MapFrame, ways: Sequence[Way], rounding: float
    ) -> None:
        panel = frame.panel
        low, high = (panel.left, panel.top), (panel.right, panel.bottom)
        draw_list.add_rect_filled(low, high, _ink(PAPER), rounding)
        draw_list.push_clip_rect(low, high, True)
        for way in ways:
            if way.kind in WIDE:
                for line in _on_screen(way, frame):
                    draw_list.add_polyline(line, _ink(TRACK_INK), WIDE[way.kind], 0)
        for rgb, alpha, wide in ROUTE:
            for way in ways:
                if way.kind == RUN:
                    for line in _on_screen(way, frame):
                        draw_list.add_polyline(line, _ink(rgb, alpha), wide, 0)
        draw_list.pop_clip_rect()


def _made() -> PaperShader | None:
    return PaperShader.make() if hello_imgui.is_using_hello_imgui() else None


def track_pieces(
    constructions: Constructions,
) -> tuple[npt.NDArray[np.float64], npt.NDArray[np.bool_]]:
    """Every piece of track as three points of the map, from one side of its cell through the
    middle to another, and whether it is double or wider; with the track inside the stations, from
    the middle to each side where other track joins it."""
    grid = constructions.tile_map.grid
    sides = grid.track_steps() / 2
    track = constructions.track()
    cells = np.array([piece.cell for piece in track], dtype=np.intp).reshape(-1, 2)
    ends = np.array([piece.ends for piece in track], dtype=np.intp).reshape(-1, 2)
    middles = np.stack(grid.center(cells[:, 0], cells[:, 1]), axis=1)
    pieces = np.stack([middles + sides[ends[:, 0]], middles, middles + sides[ends[:, 1]]], axis=1)
    double = [piece.width >= TrackWidth.DOUBLE for piece in track]
    joined = set(map(tuple, pieces[:, (0, 2)].reshape(-1, 2).round(3).tolist()))
    inside = []
    for station in constructions.stations():
        for cell in constructions.station_cells(station):
            middle = np.array(grid.center(*cell), dtype=np.float64)
            for side in middle + sides[list(constructions.station_ends(cell))]:
                if tuple(side.round(3).tolist()) in joined:
                    inside.append((middle, (middle + side) / 2, side))
    whole = np.concatenate([pieces, np.array(inside).reshape(-1, 3, 2)])
    return whole, np.array(double + [False] * len(inside), dtype=np.bool_)


def _on_screen(way: Way, frame: MapFrame) -> list[list[imgui.ImVec2]]:
    """Each line of a way as points on the screen."""
    lines = way.points[None] if way.points.ndim == 2 else way.points
    return [[imgui.ImVec2(*frame.to_screen(x, y)) for x, y in line] for line in lines.tolist()]


def _ink(rgb: Sequence[float], alpha: float = 1.0) -> int:
    return color_u32((*(part / 255 for part in rgb[:3]), alpha))
