"""The land around the map the player can buy (railroads.sim.lots, railroads.land). Every lot not
owned is drawn where it lies, past the map's edge or in a gap of it, with the ground of the
place's map there (railroads.newgame.place_map), which reaches past the place's own map into the
real world: its rivers, lakes, forests, hills and mountains, without the buildings, so what lies
there is no surprise. It is laid out as the board of cells the zoomed-out map is
(railroads.ui.pixel.far_shader), at every zoom; or as the world map shows it where the place's map
isn't known. It lies in shade behind a chain with a padlock, and with its price if it is on offer.
A click on one asks to confirm buying it."""

import math
from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np
from imgui_bundle import hello_imgui, imgui
from imgui_bundle import icons_fontawesome_4 as fa

from railroads.sim.finance import Finances
from railroads.sim.grids import HEX_RADIUS, HEX_ROW_STEP
from railroads.sim.lots import Lot, Lots, Windowed
from railroads.sim.tilemap import TileMap
from railroads.ui import kit
from railroads.ui.ground_picture import cell_colors
from railroads.ui.iso_camera import IsoCamera, Vec2
from railroads.ui.pixel.far_relief import FarRelief, far_relief
from railroads.ui.pixel.far_shader import cell_kinds
from railroads.ui.theme import BRASS, BRASS_DARK, GONE, OVERLAY, colored, rgba_u32
from railroads.words import dollars

# A box on screen, in points: left, top, right and bottom.
type Box = tuple[float, float, float, float]

CONFIRM_POPUP = "Buy land###buy land"
CONFIRM_WIDTH = 380.0
# How the world map is shown under a lot, and the shade over it, lighter on the one hovered.
LAND_TINT = (0.82, 0.82, 0.82, 1.0)
SHADE = (0.05, 0.04, 0.03, 0.42)
HOVERED_SHADE = (0.05, 0.04, 0.03, 0.18)
STEEL = (0.7, 0.72, 0.74, 1.0)
STEEL_DARK = (0.16, 0.16, 0.17, 0.9)
# A chain link's length, in screen points, and the padlock's size, from a share of the lot's
# shorter side on screen but kept between the two.
LINK = 11.0
LOCK_SHARE = 0.16
LOCK_SIZE = (18.0, 54.0)
# How far past a lot's outline its padlock and price tag may reach on screen, in points: a lot
# drawn smaller than its tag still shows it whole.
TAG_REACH = 160.0


def lot_corners(lots: Lots, lot: Lot) -> list[Vec2]:
    """A lot's six corners on the game's map, in cell units, clockwise."""
    return [lots.map_point(corner) for corner in lots.corners(lot)]


def lot_under(lots: Lots, x: float, y: float) -> Lot:
    """The lot a point on the game's map in cell units lies in, past the map's edges too."""
    return lots.lot_at_point(*lots.place_point((x, y)))


def world_uv(tile_map: TileMap, point: Vec2) -> Vec2:
    """Where a point on the map, in cell units, lies on the world map's picture
    (railroads.ui.minimap.world_rgba): from 180°W to 180°E across, the poles down."""
    km = tile_map.grid.km_per_cell
    lon, lat = tile_map.bounds.to_lonlat(point[0] * km, point[1] * km)
    return (float(lon) + 180.0) / 360.0, (90.0 - float(lat)) / 180.0


@dataclass(frozen=True)
class PlacePicture:
    """The ground of the place's map under the player's land and the lots shown round it, a
    pixel a cell, and the place's cell its pixel (0, 0) shows; with what a board of those cells
    needs besides: their kinds, all but the lots shown left out, and what rises on them
    (railroads.ui.pixel.far_shader). Only that much of the place's map is asked for, as the land
    past the place's own map is made when it is first asked for (railroads.mapgen.place_map)."""

    pixels: np.ndarray
    kinds: np.ndarray
    relief: list[FarRelief]
    top: int
    left: int

    @classmethod
    def of(cls, place: Windowed, lots: Lots) -> PlacePicture:
        shown = {lot for lot, _ in shown_lots(lots)}
        window = lots.window_of(lots.owned | shown)
        ground = place.window(*window)
        kinds = cell_kinds(ground)
        # The sides of a lot cut through cells beside it too.
        near = np.lib.stride_tricks.sliding_window_view(
            np.pad(lots.in_lots(window, shown), 1), (3, 3)
        )
        kinds[..., 3] = ~near.any(axis=(2, 3))
        pixels = np.ascontiguousarray(cell_colors(ground))
        return cls(pixels, kinds, far_relief(ground), window[0], window[1])

    def origin(self, lots: Lots) -> Vec2:
        """Where the corner of the picture's first cell's plane lies on the game's map."""
        return lots.map_point((self.left, self.top * HEX_ROW_STEP))

    def uv(self, point: Vec2) -> Vec2:
        """Where a point on the place's map's plane lies on the picture."""
        rows, cols = self.pixels.shape[:2]
        row = (point[1] - HEX_RADIUS) / HEX_ROW_STEP
        return (point[0] - self.left) / cols, (row + 0.5 - self.top) / rows

    def uvs(self, lots: Lots, lot: Lot) -> list[Vec2]:
        """Where a lot's corners lie on the picture, in the order of lot_corners."""
        return [self.uv(corner) for corner in lots.corners(lot)]


@dataclass(frozen=True)
class Board:
    """The place's ground laid out as a board of cells over a box of the screen: `drawn` draws it
    there and returns its picture, called only once a lot is in sight."""

    box: Box
    drawn: Callable[[], imgui.ImTextureRef]


@dataclass(frozen=True)
class DrawnLot:
    """A lot in sight as drawn from one camera: its corners on screen and on its picture (the
    place's ground if `on_place`, else the world map), its chain's links (chain_links), and the
    middle and size of its padlock."""

    lot: Lot
    offered: bool
    on_place: bool
    points: list[imgui.ImVec2]
    uvs: list[imgui.ImVec2]
    links: list[tuple[imgui.ImVec2, imgui.ImVec2, float]]
    middle: Vec2
    size: float


def shown_lots(lots: Lots) -> list[tuple[Lot, bool]]:
    """Every lot not owned to draw, with whether it is on offer: those on offer, and those with
    cells in the map's gaps."""
    offers = set(lots.offers)
    return sorted((lot, lot in offers) for lot in offers | set(lots.locked_lots()))


@dataclass
class LandOffers:
    """The lots shown around the map, which one the mouse is over, the one the player clicked
    and is asked to confirm, and the one confirmed, for the game to buy (railroads.ui.app)."""

    hovered: Lot | None = None
    asked: Lot | None = None
    wanted: Lot | None = None
    # The ground of the place's map, and its texture once made.
    place: PlacePicture | None = None
    _texture: hello_imgui.TextureGpu | None = None
    # The lots shown, with the lots' state they were found for.
    _shown: tuple[tuple[int, int, int], list[tuple[Lot, bool]]] | None = None
    # Each lot's corners on the game's map and on the place's picture (lot_corners,
    # PlacePicture.uvs), kept while the lots shown are.
    _outlines: dict[Lot, tuple[list[Vec2], list[Vec2] | None]] = field(default_factory=dict)
    # Each lot's corners on the world map's picture (world_uv), by the map and the lot.
    _world_corners: dict[tuple[int, Lot], list[Vec2]] = field(default_factory=dict)
    # The lots in sight as last drawn (_drawn), with the camera and lots they were found for.
    _drawn_lots: tuple[tuple, list[DrawnLot]] | None = None

    def shown(self, lots: Lots) -> list[tuple[Lot, bool]]:
        """shown_lots, found again only once a lot is bought."""
        key = (id(lots), lots.bought, len(lots.offers))
        if self._shown is None or self._shown[0] != key:
            self._shown = (key, shown_lots(lots))
            self._outlines = {}
        return self._shown[1]

    def _outline(self, lots: Lots, lot: Lot) -> tuple[list[Vec2], list[Vec2] | None]:
        outline = self._outlines.get(lot)
        if outline is None:
            uvs = None if self.place is None else self.place.uvs(lots, lot)
            outline = self._outlines[lot] = (lot_corners(lots, lot), uvs)
        return outline

    def show_place(self, place: Windowed, lots: Lots) -> None:
        """Draws the lots with the ground of the place's map from now on."""
        self.place = PlacePicture.of(place, lots)
        self._texture = None
        self._outlines = {}
        self._drawn_lots = None

    def _place_texture(self) -> imgui.ImTextureRef | None:
        if self.place is None:
            return None
        if self._texture is None:
            self._texture = hello_imgui.create_texture_gpu_from_rgba_data(self.place.pixels)
        return imgui.ImTextureRef(self._texture.texture_id())

    def hover(self, lots: Lots | None, point: Vec2 | None) -> None:
        """Notes the lot shown under a point on the map, if any."""
        self.hovered = None
        if lots is None or point is None:
            return
        lot = lot_under(lots, *point)
        if any(lot == shown for shown, _ in self.shown(lots)):
            self.hovered = lot

    def click(self, lots: Lots | None) -> bool:
        """Asks to confirm buying the lot clicked, if it is on offer; whether a lot took it."""
        if lots is None or self.hovered is None:
            return False
        if self.hovered in lots.offers:
            self.asked = self.hovered
        return True

    def draw(
        self,
        draw_list: imgui.ImDrawList,
        camera: IsoCamera,
        center: Vec2,
        tile_map: TileMap,
        lots: Lots,
        world: imgui.ImTextureRef,
        cash: float,
        board: Board | None = None,
    ) -> None:
        """Draws the lots in sight: on the place's `board`, as its plain picture where there is
        none, or on the `world` map."""
        price = lots.price()
        tint, dark, light = rgba_u32(LAND_TINT), rgba_u32(STEEL_DARK), rgba_u32(STEEL)
        box = None if board is None else board.box
        in_sight = self._drawn(
            camera, center, draw_list, tile_map, lots, self.place is not None, box
        )
        ground = None
        if any(drawn.on_place for drawn in in_sight):
            ground = self._place_texture() if board is None else board.drawn()
        for drawn in in_sight:
            picture = ground if drawn.on_place else world
            points, corners = drawn.points, drawn.uvs
            for a, b, c, d in ((0, 1, 2, 3), (3, 4, 5, 0)):
                draw_list.add_image_quad(
                    picture,
                    points[a],
                    points[b],
                    points[c],
                    points[d],
                    corners[a],
                    corners[b],
                    corners[c],
                    corners[d],
                    tint,
                )
            shade = HOVERED_SHADE if drawn.lot == self.hovered and drawn.offered else SHADE
            draw_list.add_convex_poly_filled(points, rgba_u32(shade))
            add = draw_list.add_ellipse
            for at, radius, angle in drawn.links:
                add(at, radius, dark, angle, 12, 3.2)
                add(at, radius, light, angle, 12, 1.6)
            _draw_padlock(draw_list, drawn.middle, drawn.size)
            if drawn.offered:
                _draw_price(draw_list, drawn.middle, drawn.size, dollars(price), cash >= price)

    def _drawn(
        self,
        camera: IsoCamera,
        center: Vec2,
        draw_list: imgui.ImDrawList,
        tile_map: TileMap,
        lots: Lots,
        on_place: bool,
        box: Box | None = None,
    ) -> list[DrawnLot]:
        """The lots in sight as they are drawn from this camera, found again only once it moves;
        those on the place's ground on its picture, or on its board covering `box`."""
        low, high = draw_list.get_clip_rect_min(), draw_list.get_clip_rect_max()
        seen = (low.x - LINK, low.y - LINK, high.x + LINK, high.y + LINK)
        shown = self.shown(lots)
        key = (
            camera.center_x,
            camera.center_y,
            camera.zoom_level,
            camera.angle_deg,
            camera.cell_units,
            tuple(center),
            seen,
            id(tile_map),
            on_place,
            box,
            self._shown,
        )
        if self._drawn_lots is not None and self._drawn_lots[0] == key:
            return self._drawn_lots[1]
        outlines = [self._outline(lots, lot) for lot, _ in shown]
        xs = np.array([[x for x, _ in plane] for plane, _ in outlines], dtype=np.float64)
        ys = np.array([[y for _, y in plane] for plane, _ in outlines], dtype=np.float64)
        screen_xs, screen_ys = camera.to_screen(xs, ys, center)
        drawn = []
        for (lot, offered), (plane, place_uvs), row_x, row_y in zip(
            shown, outlines, screen_xs.tolist(), screen_ys.tolist(), strict=True
        ):
            screen = list(zip(row_x, row_y, strict=True))
            if not reaches_box(screen, seen, TAG_REACH):
                continue
            if on_place and box is not None:
                wide, high = box[2] - box[0], box[3] - box[1]
                uvs, place = [((x - box[0]) / wide, (y - box[1]) / high) for x, y in screen], True
            elif on_place and place_uvs is not None:
                uvs, place = place_uvs, True
            else:
                uvs, place = self._world_uvs(tile_map, lot, plane), False
            middle = (sum(row_x) / len(screen), sum(row_y) / len(screen))
            radius = math.dist(middle, screen[0])
            drawn.append(
                DrawnLot(
                    lot,
                    offered,
                    place,
                    [imgui.ImVec2(*point) for point in screen],
                    [imgui.ImVec2(*uv) for uv in uvs],
                    chain_links(screen, seen),
                    middle,
                    min(max(radius * LOCK_SHARE * 2, LOCK_SIZE[0]), LOCK_SIZE[1]),
                )
            )
        self._drawn_lots = (key, drawn)
        return drawn

    def _world_uvs(self, tile_map: TileMap, lot: Lot, plane: list[Vec2]) -> list[Vec2]:
        key = (id(tile_map), lot)
        uvs = self._world_corners.get(key)
        if uvs is None:
            uvs = self._world_corners[key] = [world_uv(tile_map, point) for point in plane]
        return uvs

    def confirm(self, lots: Lots | None, finances: Finances) -> None:
        """The window asking to confirm buying the lot clicked."""
        if self.asked is not None and not imgui.is_popup_open(CONFIRM_POPUP):
            imgui.open_popup(CONFIRM_POPUP)
        shown, still_open = kit.begin_dialog(CONFIRM_POPUP, fa.ICON_FA_MAP, CONFIRM_WIDTH)
        if not shown:
            return
        if lots is None or self.asked is None:
            imgui.close_current_popup()
            kit.end_dialog()
            return
        price = lots.price()
        imgui.text_wrapped(
            f"This land costs {dollars(price)}. It grows up to this year first, as the rest of "
            "the map did."
        )
        afford = finances.can_afford(price)
        if not afford:
            colored(GONE, f"You have {dollars(finances.cash)}.")
        buy, cancel = kit.dialog_buttons(f"Buy for {dollars(price)}", "Cancel", afford)
        if buy:
            self.wanted, self.asked = self.asked, None
            imgui.close_current_popup()
        elif cancel or not still_open:
            self.asked = None
            imgui.close_current_popup()
        kit.end_dialog()


# A chain link's half sizes on screen, seen face on and edge on.
LINK_RADII = (imgui.ImVec2(LINK * 0.55, LINK * 0.3), imgui.ImVec2(LINK * 0.55, LINK * 0.1))


def chain_links(
    corners: list[Vec2], seen: tuple[float, float, float, float]
) -> list[tuple[imgui.ImVec2, imgui.ImVec2, float]]:
    """A chain round the lot: links along each side, every other one seen edge on, as each link's
    middle, half sizes and angle on screen. Only the links in the box `seen` (left, top, right,
    bottom) are there, each where it lies on its whole side."""
    links_found = []
    for start, end in zip(corners, corners[1:] + corners[:1], strict=True):
        length = math.dist(start, end)
        if length < LINK:
            continue
        part = seen_part(start, end, seen)
        if part is None:
            continue
        angle = math.atan2(end[1] - start[1], end[0] - start[0])
        links = int(length / (LINK * 0.8))
        first = max(0, math.ceil(part[0] * links - 0.5))
        last = min(links - 1, math.floor(part[1] * links - 0.5))
        x, y = start
        dx, dy = end[0] - x, end[1] - y
        for index in range(first, last + 1):
            share = (index + 0.5) / links
            at = imgui.ImVec2(x + dx * share, y + dy * share)
            links_found.append((at, LINK_RADII[index % 2], angle))
    return links_found


def reaches_box(points: list[Vec2], box: tuple[float, float, float, float], reach: float) -> bool:
    """Whether the box round the points, `reach` larger each way, overlaps the box (left, top,
    right, bottom)."""
    xs, ys = [x for x, _ in points], [y for _, y in points]
    return (
        min(xs) - reach < box[2]
        and max(xs) + reach > box[0]
        and min(ys) - reach < box[3]
        and max(ys) + reach > box[1]
    )


def seen_part(
    start: Vec2, end: Vec2, box: tuple[float, float, float, float]
) -> tuple[float, float] | None:
    """The shares of the way from `start` to `end` between which the line lies in the box
    (left, top, right, bottom); None if it misses it."""
    low, high = 0.0, 1.0
    for origin, step, near, far in (
        (start[0], end[0] - start[0], box[0], box[2]),
        (start[1], end[1] - start[1], box[1], box[3]),
    ):
        if step == 0.0:
            if not near <= origin <= far:
                return None
            continue
        a, b = (near - origin) / step, (far - origin) / step
        low, high = max(low, min(a, b)), min(high, max(a, b))
        if low > high:
            return None
    return low, high


def _draw_padlock(draw_list: imgui.ImDrawList, middle: Vec2, size: float) -> None:
    """A brass padlock with a steel shackle, `size` points tall, centred a little above
    `middle`."""
    x, y = middle
    top = y - size * 0.15
    shackle = size * 0.28
    draw_list.path_clear()
    draw_list.path_arc_to(imgui.ImVec2(x, top), shackle, math.pi, 2 * math.pi, 16)
    draw_list.path_stroke(rgba_u32(STEEL_DARK), size * 0.16)
    draw_list.path_arc_to(imgui.ImVec2(x, top), shackle, math.pi, 2 * math.pi, 16)
    draw_list.path_stroke(rgba_u32(STEEL), size * 0.09)
    body = (imgui.ImVec2(x - size * 0.42, top), imgui.ImVec2(x + size * 0.42, top + size * 0.62))
    draw_list.add_rect_filled(*body, rgba_u32(BRASS), size * 0.1)
    draw_list.add_rect(*body, rgba_u32(BRASS_DARK), size * 0.1, max(1.0, size * 0.05))
    hole = imgui.ImVec2(x, top + size * 0.24)
    draw_list.add_circle_filled(hole, size * 0.08, rgba_u32(STEEL_DARK))
    draw_list.add_triangle_filled(
        imgui.ImVec2(x, hole.y),
        imgui.ImVec2(x - size * 0.06, top + size * 0.46),
        imgui.ImVec2(x + size * 0.06, top + size * 0.46),
        rgba_u32(STEEL_DARK),
    )


def _draw_price(
    draw_list: imgui.ImDrawList, middle: Vec2, size: float, price: str, afford: bool
) -> None:
    """The price on a tag below the padlock: brass if there is cash for it, red if not."""
    text = imgui.calc_text_size(price)
    x, y = middle[0] - text.x / 2, middle[1] + size * 0.55
    pad = 5.0
    draw_list.add_rect_filled(
        imgui.ImVec2(x - pad, y - pad / 2),
        imgui.ImVec2(x + text.x + pad, y + text.y + pad / 2),
        rgba_u32(OVERLAY),
        4.0,
    )
    draw_list.add_text(imgui.ImVec2(x, y), rgba_u32(BRASS if afford else GONE), price)
