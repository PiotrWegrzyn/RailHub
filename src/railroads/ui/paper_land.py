"""What lies under the stations on the schedule's map: the land and the railway drawn by the
graphics card as a map printed on paper (railroads.ui.pixel.paper_shader), or where it can't, the
railway alone on plain paper."""

from collections.abc import Callable, Sequence

from imgui_bundle import hello_imgui, imgui

from railroads.sim.growth import Growth
from railroads.ui.iso_camera import Vec2
from railroads.ui.pixel.paper_shader import (
    DOUBLE,
    PAPER,
    ROUTE,
    RUN,
    TRACK_INK,
    TRACK_WIDE,
    PaperShader,
    Way,
    paper_cells,
)
from railroads.ui.route_map import MapFrame
from railroads.ui.theme import color_u32


class PaperLand:
    def __init__(self, growth: Growth, forests: Callable[[], int]) -> None:
        """The map of a game's land, whose woods are as they were until `forests` changes."""
        self._growth = growth
        self._forests = forests
        self._shader: PaperShader | None = None
        self._tried = False

    @property
    def size(self) -> Vec2:
        return self._growth.grid.size()

    def ready(self) -> PaperShader | None:
        """The map's shader, made the first time it is wanted in a real window."""
        if not self._tried:
            self._tried = True
            if hello_imgui.is_using_hello_imgui():
                self._shader = PaperShader.make()
        return self._shader

    def draw(
        self, draw_list: imgui.ImDrawList, frame: MapFrame, ways: Sequence[Way], rounding: float
    ) -> None:
        """Draws what the frame shows, its corners rounded off, with the railway's lines `ways`,
        the same list as long as they have not changed."""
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
        texture = imgui.ImTextureRef(shader.draw(size, origin, ppc, density))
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
        track = [way for way in ways if way.kind != RUN]
        for way in track:
            wide = TRACK_WIDE[way.kind == DOUBLE]
            draw_list.add_polyline(_on_screen(way, frame), _ink(TRACK_INK), wide, 0)
        for rgb, alpha, wide in ROUTE:
            for way in ways:
                if way.kind == RUN:
                    draw_list.add_polyline(_on_screen(way, frame), _ink(rgb, alpha), wide, 0)
        draw_list.pop_clip_rect()


def _on_screen(way: Way, frame: MapFrame) -> list[imgui.ImVec2]:
    return [imgui.ImVec2(*frame.to_screen(x, y)) for x, y in way.points.tolist()]


def _ink(rgb: Sequence[float], alpha: float = 1.0) -> int:
    return color_u32((*(part / 255 for part in rgb[:3]), alpha))
