"""What the map view draws over the map: cell outlines and grid lines, station names, the compass,
the buildings a search found, the status strip saying what is under the pointer, the card of
the hovered cell's buildings and, while Shift is held, how satisfied buildings are."""

import itertools
import math
from collections import Counter
from collections.abc import Mapping
from functools import cache

import numpy as np
import numpy.typing as npt
from imgui_bundle import hello_imgui, imgui
from imgui_bundle import icons_fontawesome_4 as fa
from PIL import Image, ImageDraw, ImageFilter

from railroads.sim.amounts import EPSILON
from railroads.sim.constructions import (
    Annex,
    Building,
    BuildingKind,
    Construction,
    Constructions,
    Station,
    Track,
)
from railroads.sim.goods import HANDED_OUT, Need
from railroads.sim.grids import HEX_RADIUS, HEX_ROW_STEP, Cell, FloatArray, Grid
from railroads.sim.growth import Growth
from railroads.sim.railway import Railway
from railroads.sim.reach import reach_of
from railroads.sim.tilemap import Relief, TileMap
from railroads.sim.towns import Towns
from railroads.sim.track_rules import TrackBed, bed_name
from railroads.sim.trade import HALF_SATISFIED, Satisfaction, Trade
from railroads.sim.yearly import makes_of, needs_of
from railroads.ui import kit
from railroads.ui.biomes import biome_of
from railroads.ui.build_menu import reach_border
from railroads.ui.hex_rows import recently_described, satisfied_text
from railroads.ui.iso_camera import PIXEL_CELL_WIDTH, ZOOM_CELL_WIDTHS, IsoCamera, Vec2
from railroads.ui.minimap import MinimapLayout
from railroads.ui.ornate import hover_card
from railroads.ui.palette import BONE
from railroads.ui.pixel.layer import blown_up_texture
from railroads.ui.pixel.track_ends import RISE
from railroads.ui.search import BuildingSearch, pulse
from railroads.ui.supply_lines import (
    ASIDE,
    BRINGS,
    GLINT,
    PIECES,
    TAKES,
    Runs,
    SupplyLine,
    glints,
    line_width,
)
from railroads.ui.theme import (
    BRASS,
    DOT,
    MOODS,
    OVERLAY,
    TEXT,
    Rgba,
    building_name,
    color_u32,
    colored,
    draw_good_icon,
    good_icon,
    rgba_u32,
    town_tint,
)
from railroads.words import times_over

GRID_COLOR = (0.0, 0.0, 0.0, 0.25)
HOVER_COLOR = (1.0, 1.0, 1.0, 0.9)
SELECTED_COLOR = (1.0, 0.85, 0.2, 1.0)
COMPASS_COLOR = (1.0, 1.0, 1.0, 0.85)
FOUND_COLOR = (0.3, 0.95, 1.0, 1.0)
# The selected cell's hand-out range and the buildings in it that take what it makes: washed, or
# filled and outlined where the graphics card can't wash them.
HAND_OUT_RING = (1.0, 0.85, 0.3, 0.95)
CONSUMER_WASH = (0.8, 1.0, 0.72, 0.5)
CONSUMER_FILL = (0.25, 0.85, 0.3, 0.35)
CONSUMER_LINE = (0.3, 0.95, 0.35, 0.95)
# What Shift lays over the land under buildings by how much of what they want they get: all,
# at least half, short of half and nothing at all.
SATISFIED_TINT = (0.2, 0.85, 0.25, 0.5)
HALF_SATISFIED_TINT = (0.95, 0.88, 0.15, 0.5)
LITTLE_SATISFIED_TINT = (1.0, 0.5, 0.1, 0.5)
UNSATISFIED_TINT = (0.9, 0.12, 0.1, 0.5)
# The edge drawn round a cell in which some kind of building gets nothing at all.
STARVING_EDGE = (0.35, 0.02, 0.02, 0.95)
STARVING_RIM = (0.42, 0.02, 0.02, 0.1)
# What the satisfaction lens's colours mean, as its legend shows them (theme.legend).
MOODS_LEGEND = (
    (SATISFIED_TINT, "all", False),
    (HALF_SATISFIED_TINT, f"{HALF_SATISFIED:.0%}+", False),
    (LITTLE_SATISFIED_TINT, f"under {HALF_SATISFIED:.0%}", False),
    (UNSATISFIED_TINT, "nothing", False),
    (STARVING_EDGE, "a kind gets nothing", True),
)
MOODS_TITLE = "Share of what buildings want"
TOWNS_TITLE = "Towns: a colour each"
TOWNS_NOTE = "Passengers and mail travel only between towns."
# From this cell width the tint fills each cell's hexagon; further out it is a square.
TINT_HEXES_FROM = 8
# From this cell width, buildings found are outlined; further out each is a small square.
OUTLINE_FOUND_FROM = 16
MOST_OUTLINES = 1500
MOST_FOUND_MARKS = 6000
MOST_MINIMAP_MARKS = 3000
# And their colour there, darker than on the map itself to show on its paper.
FOUND_ON_PAPER = (0.0, 0.47, 0.6, 1.0)
# Station names show from this zoom level in, this many cell widths above the station's middle.
NAMES_FROM_ZOOM = 2
# The gold dollar hanging over every building the player controls (railroads.sim.ownership.CONTROL):
# from how wide a cell it shows, how tall it is and how far over the top of the building's picture
# it hangs, both in cell widths.
MARKERS_FROM_WIDTH = 24.0
MARKER_HEIGHT = 0.12
MARKER_GAP = 0.02
# The dollar is drawn this many pixels wide and high, and its gold side this many pixels deep,
# before the screen shrinks it.
DOLLAR_WIDTH = 96
DOLLAR_HEIGHT = 128
DOLLAR_DEPTH = 7
NAME_LIFT = 0.55
NAME_PADDING = 6.0
# The arrow to a cell the tutorial wants clicked that is off the screen: how far from the edge of
# the map it points, how long it is, how big its head, how wide its dark rim and how far it sways.
POINTER_INSET = 46.0
POINTER_LENGTH = 52.0
POINTER_HEAD = 26.0
POINTER_RIM = 2.0
POINTER_SWAY = 10.0
STATUS_MARGIN = 10.0
STATUS_PADDING = 10.0
# How much of the map's top right the status strip leaves to the compass.
STATUS_COMPASS_ROOM = 80.0
# How big the goods' icons are in the card of the hovered cell's buildings.
HOVER_ICON = 16.0
# The icons of the goods on the supply lines: from how wide a cell they show, and how big they are
# as a share of a cell's width, in points at the least and at the most.
LINE_GOODS_FROM = 64
LINE_GOOD_SIZE = 0.19
LEAST_LINE_GOOD = 15.0
MOST_LINE_GOOD = 26.0
# Lower left, upper left, top and upper right corner: three edges per hexagon draw the whole grid.
_HEX_EDGE_ANGLES = np.radians([150, 210, 270, 330])


def draw_outline(
    draw_list: imgui.ImDrawList,
    camera: IsoCamera,
    grid: Grid,
    center: Vec2,
    cell: Cell,
    rgba: Rgba = HOVER_COLOR,
    thickness: float = 2.0,
) -> None:
    points = [imgui.ImVec2(*camera.to_screen(x, y, center)) for x, y in grid.corners(*cell)]
    draw_list.add_polyline(points, rgba_u32(rgba), thickness, imgui.ImDrawFlags_.closed.value)


def visible_area(
    camera: IsoCamera, center: Vec2, top_left: Vec2, bottom_right: Vec2
) -> tuple[float, ...]:
    """The part of the map plane on screen: its least and greatest x and y."""
    corners = [
        camera.to_plane(x, y, center)
        for x in (top_left[0], bottom_right[0])
        for y in (top_left[1], bottom_right[1])
    ]
    xs, ys = [corner[0] for corner in corners], [corner[1] for corner in corners]
    return min(xs), min(ys), max(xs), max(ys)


def draw_grid_lines(
    draw_list: imgui.ImDrawList, camera: IsoCamera, grid: Grid, center: Vec2, visible: tuple
) -> None:
    if grid.kind == "square":
        _draw_square_lines(draw_list, camera, grid, center, visible)
    else:
        _draw_hex_lines(draw_list, camera, grid, center, visible)


def _draw_square_lines(
    draw_list: imgui.ImDrawList, camera: IsoCamera, grid: Grid, center: Vec2, visible: tuple
) -> None:
    x0, y0, x1, y1 = visible
    c0, c1 = max(0, math.floor(x0)), min(grid.cols, math.ceil(x1))
    r0, r1 = max(0, math.floor(y0)), min(grid.rows, math.ceil(y1))
    if c0 >= c1 or r0 >= r1:
        return
    line = rgba_u32(GRID_COLOR)
    to_screen = camera.to_screen
    for x in range(c0, c1 + 1):
        draw_list.add_line(to_screen(x, r0, center), to_screen(x, r1, center), line)
    for y in range(r0, r1 + 1):
        draw_list.add_line(to_screen(c0, y, center), to_screen(c1, y, center), line)


def _draw_hex_lines(
    draw_list: imgui.ImDrawList, camera: IsoCamera, grid: Grid, center: Vec2, visible: tuple
) -> None:
    x0, y0, x1, y1 = visible
    r0, r1 = (
        max(0, math.floor(y0 / HEX_ROW_STEP) - 1),
        min(grid.rows, math.ceil(y1 / HEX_ROW_STEP) + 1),
    )
    c0, c1 = max(0, math.floor(x0) - 1), min(grid.cols, math.ceil(x1) + 1)
    if c0 >= c1 or r0 >= r1:
        return
    rows, cols = np.mgrid[r0:r1, c0:c1]
    cx, cy = grid.center(rows.ravel(), cols.ravel())
    px = cx[:, None] + HEX_RADIUS * np.cos(_HEX_EDGE_ANGLES)
    py = cy[:, None] + HEX_RADIUS * np.sin(_HEX_EDGE_ANGLES)
    sx, sy = camera.to_screen(px, py, center)
    line = rgba_u32(GRID_COLOR)
    for points in np.stack([sx, sy], axis=2).tolist():
        draw_list.add_polyline([imgui.ImVec2(x, y) for x, y in points], line, 1.0, 0)


# How far off the screen, in points, a station can be for its name's tag to still reach it.
TAG_REACH = 600.0


def draw_station_names(
    draw_list: imgui.ImDrawList, camera: IsoCamera, grid: Grid, railway: Railway, center: Vec2
) -> None:
    """Each station's name on a dark tag above it, once zoomed in to NAMES_FROM_ZOOM."""
    if camera.zoom_level < NAMES_FROM_ZOOM:
        return
    width = camera.cell_width
    screen = imgui.get_io().display_size
    for station in railway.stations():
        x, y = camera.to_screen(*grid.center(*station), center)
        if not (-TAG_REACH <= x <= screen.x + TAG_REACH and 0 <= y <= screen.y + TAG_REACH):
            continue
        _draw_tag(draw_list, railway.name_of(station), x, y - width * NAME_LIFT)


def station_named_at(
    camera: IsoCamera, grid: Grid, railway: Railway, center: Vec2, spot: Vec2
) -> Cell | None:
    """The station whose name tag (draw_station_names) lies at a spot on the screen, the one drawn
    last where several do."""
    if camera.zoom_level < NAMES_FROM_ZOOM:
        return None
    for station in reversed(list(railway.stations())):
        x, y = camera.to_screen(*grid.center(*station), center)
        (left, top), (right, bottom) = _tag_box(
            railway.name_of(station), x, y - camera.cell_width * NAME_LIFT
        )
        if left <= spot[0] <= right and top <= spot[1] <= bottom:
            return station
    return None


def _tag_box(name: str, x: float, bottom: float) -> tuple[Vec2, Vec2]:
    """The corners of a name's tag standing on a point of the screen."""
    size = imgui.calc_text_size(name)
    aside = size.x / 2 + NAME_PADDING
    return (x - aside, bottom - size.y - NAME_PADDING), (x + aside, bottom)


def _draw_tag(
    draw_list: imgui.ImDrawList, name: str, x: float, bottom: float, rgba: Rgba = TEXT
) -> None:
    """A name on a dark tag standing on a point of the screen."""
    (left, top), foot = _tag_box(name, x, bottom)
    draw_list.add_rect_filled((left, top), foot, color_u32(OVERLAY), 5.0)
    draw_list.add_text((left + NAME_PADDING, top + NAME_PADDING / 2), color_u32(rgba), name)


def draw_pointed_at(
    draw_list: imgui.ImDrawList,
    camera: IsoCamera,
    grid: Grid,
    center: Vec2,
    cells: Mapping[Cell, str],
    clear: tuple[Vec2, Vec2],
) -> None:
    """Shows where the cells to click are, each with what it is called, if anything: the name on a
    tag over one on the `clear` part of the map, and for one off it an arrow at the edge pointing
    to it with the name beside; without a name only for the nearest, and while none is in sight."""
    (left, top), (right, bottom) = clear
    middle = ((left + right) / 2, (top + bottom) / 2)
    hidden = []
    for cell, name in cells.items():
        x, y = (float(at) for at in camera.to_screen(*grid.center(*cell), center))
        if not (left <= x <= right and top <= y <= bottom):
            hidden.append((math.hypot(x - middle[0], y - middle[1]), x, y, name))
        elif name:
            _draw_tag(draw_list, name, x, y - camera.cell_width * NAME_LIFT, BRASS)
    unnamed = sorted(each for each in hidden if not each[3])
    in_sight = len(hidden) < len(cells)
    for _, x, y, name in [
        *(each for each in hidden if each[3]),
        *([] if in_sight else unnamed[:1]),
    ]:
        _draw_arrow_to(draw_list, middle, (x, y), name, clear)


def _draw_arrow_to(
    draw_list: imgui.ImDrawList, middle: Vec2, to: Vec2, name: str, clear: tuple[Vec2, Vec2]
) -> None:
    """A swaying arrow at the edge of the `clear` part of the map towards a point off it."""
    across, down = to[0] - middle[0], to[1] - middle[1]
    half = (
        (clear[1][0] - clear[0][0]) / 2 - POINTER_INSET,
        (clear[1][1] - clear[0][1]) / 2 - POINTER_INSET,
    )
    share = min(
        half[0] / abs(across) if across else math.inf, half[1] / abs(down) if down else math.inf
    )
    length = math.hypot(across, down)
    along, side = (across / length, down / length), (-down / length, across / length)
    away = POINTER_SWAY * pulse(imgui.get_time())
    tip = (
        middle[0] + across * share - along[0] * away,
        middle[1] + down * share - along[1] * away,
    )
    colour = color_u32(BRASS)

    def point(back: float, aside: float) -> Vec2:
        return (
            tip[0] - along[0] * back + side[0] * aside,
            tip[1] - along[1] * back + side[1] * aside,
        )

    head, tail = POINTER_HEAD, POINTER_LENGTH
    edge, rim = color_u32(OVERLAY), POINTER_RIM
    draw_list.add_line(point(tail + rim, 0), point(head * 0.8, 0), edge, head * 0.5 + 2 * rim)
    draw_list.add_triangle_filled(
        point(-2 * rim, 0),
        point(head + rim, head * 0.7 + 2 * rim),
        point(head + rim, -head * 0.7 - 2 * rim),
        edge,
    )
    draw_list.add_line(point(tail, 0), point(head * 0.8, 0), colour, head * 0.5)
    draw_list.add_triangle_filled(tip, point(head, head * 0.7), point(head, -head * 0.7), colour)
    if name:
        x, y = point(tail + imgui.calc_text_size(name).x / 2 * abs(along[0]) + 14, 0)
        _draw_tag(draw_list, name, x, y + imgui.get_text_line_height() / 2 + 3, BRASS)


def draw_owned_markers(
    draw_list: imgui.ImDrawList,
    camera: IsoCamera,
    tops: list[tuple[float, float, float]],
    center: Vec2,
    clip: tuple[Vec2, Vec2],
) -> None:
    """A gold dollar hanging over every building the player controls (scenery.owned_tops), once a
    cell is MARKERS_FROM_WIDTH pixels wide; only those within `clip`."""
    width = camera.cell_width
    if width < MARKERS_FROM_WIDTH or not tops:
        return
    texture = imgui.ImTextureRef(_dollar_texture().texture_id())
    xs, ys = camera.to_screen(
        np.array([top[0] for top in tops]), np.array([top[1] for top in tops]), center
    )
    pixel = width / PIXEL_CELL_WIDTH
    (left, top_edge), (right, bottom) = clip
    for (_, _, rise), x, y in zip(tops, xs.tolist(), ys.tolist(), strict=True):
        high = width * MARKER_HEIGHT
        wide = high * DOLLAR_WIDTH / DOLLAR_HEIGHT
        foot = y - rise * pixel - width * MARKER_GAP
        if x + wide < left or x - wide > right or foot < top_edge or foot - high > bottom:
            continue
        draw_list.add_image(texture, (x - wide / 2, foot - high), (x + wide / 2, foot))


@cache
def _dollar_texture() -> hello_imgui.TextureGpu:
    return blown_up_texture(dollar_picture(), 1)


def _shifted(mask: npt.NDArray[np.float32], dx: int, dy: int) -> npt.NDArray[np.float32]:
    """A mask moved `dx` pixels right and `dy` down, what it leaves empty."""
    out = np.zeros_like(mask)
    h, w = mask.shape
    out[max(dy, 0) : h + min(dy, 0), max(dx, 0) : w + min(dx, 0)] = mask[
        max(-dy, 0) : h + min(-dy, 0), max(-dx, 0) : w + min(-dx, 0)
    ]
    return out


def _dollar_glyph() -> npt.NDArray[np.float32]:
    """Where the dollar sign is solid: an S of two round strokes and a bar through it."""
    mask = Image.new("L", (DOLLAR_WIDTH, DOLLAR_HEIGHT), 0)
    draw = ImageDraw.Draw(mask)
    stroke = 7.5
    path = [
        (46 + 21 * math.cos(math.radians(a)), 43 + 20 * math.sin(math.radians(a)))
        for a in np.linspace(-25, -270, 120)
    ] + [
        (46 + 21 * math.cos(math.radians(a)), 83 + 20 * math.sin(math.radians(a)))
        for a in np.linspace(-90, 155, 120)
    ]
    for x, y in path:
        draw.ellipse((x - stroke, y - stroke, x + stroke, y + stroke), fill=255)
    draw.rectangle((41, 10, 51, 116), fill=255)
    return np.asarray(mask, dtype=np.float32) / 255


def dollar_picture() -> npt.NDArray[np.uint8]:
    """A gold dollar sign like a model's: its face shading from pale to deep gold, lit on its
    upper left edges and shaded on its lower right, a glint across it, its gold side showing
    down to the right and a dark outline round it so it reads on any ground."""
    face = _dollar_glyph()
    rgb = np.zeros((DOLLAR_HEIGHT, DOLLAR_WIDTH, 3), np.float32)
    alpha = np.zeros((DOLLAR_HEIGHT, DOLLAR_WIDTH), np.float32)
    for k in range(DOLLAR_DEPTH, 0, -1):
        side = _shifted(face, k, k // 2 + 1)
        t = k / DOLLAR_DEPTH
        colour = np.array([150, 96, 22]) * (1 - t) + np.array([96, 58, 10]) * t
        rgb = rgb * (1 - side[..., None]) + colour * side[..., None]
        alpha = np.maximum(alpha, side)
    down = np.linspace(0, 1, DOLLAR_HEIGHT)[:, None]
    pale, gold, deep = np.array([255, 236, 150]), np.array([240, 182, 52]), np.array([196, 132, 26])
    shading = np.where(
        down < 0.5,
        pale * (1 - down * 2) + gold * down * 2,
        gold * (2 - down * 2) + deep * (down * 2 - 1),
    )
    shading = np.repeat(shading[:, None, :], DOLLAR_WIDTH, axis=1)
    rgb = rgb * (1 - face[..., None]) + shading * face[..., None]
    alpha = np.maximum(alpha, face)
    lit = face * (1 - _shifted(face, 2, 2)) * 0.8
    shade = face * (1 - _shifted(face, -2, -2)) * 0.6
    rgb = rgb * (1 - lit[..., None]) + np.array([255, 248, 210]) * lit[..., None]
    rgb = rgb * (1 - shade[..., None]) + np.array([140, 88, 14]) * shade[..., None]
    rows, cols = np.mgrid[0:DOLLAR_HEIGHT, 0:DOLLAR_WIDTH]
    glint = (np.abs(cols - 0.5 * rows - 10) < 4) * face * 0.45
    rgb = rgb * (1 - glint[..., None]) + np.array([255, 252, 230]) * glint[..., None]
    solid = Image.fromarray(((alpha > 0.5) * 255).astype(np.uint8))
    grown = np.asarray(solid.filter(ImageFilter.MaxFilter(3)), dtype=np.float32) / 255
    outline = grown * (1 - np.asarray(solid, dtype=np.float32) / 255)
    rgb = rgb * (1 - outline[..., None]) + np.array([70, 42, 6]) * outline[..., None]
    alpha = np.maximum(alpha, outline)
    return np.dstack([np.clip(rgb, 0, 255), alpha * 255]).astype(np.uint8)


def draw_compass(draw_list: imgui.ImDrawList, camera: IsoCamera, anchor: Vec2) -> None:
    here = camera.to_screen(camera.center_x, camera.center_y, (0, 0))
    north = camera.to_screen(camera.center_x, camera.center_y - 1, (0, 0))
    dx, dy = north[0] - here[0], north[1] - here[1]
    length = math.hypot(dx, dy)
    dx, dy = dx / length, dy / length
    line = rgba_u32(COMPASS_COLOR)
    tip = (anchor[0] + dx * 14, anchor[1] + dy * 14)
    draw_list.add_line((anchor[0] - dx * 14, anchor[1] - dy * 14), tip, line, 2.0)
    draw_list.add_triangle_filled(
        tip,
        (tip[0] - dx * 7 - dy * 5, tip[1] - dy * 7 + dx * 5),
        (tip[0] - dx * 7 + dy * 5, tip[1] - dy * 7 - dx * 5),
        line,
    )
    label = imgui.calc_text_size("N")
    position = (anchor[0] + dx * 25 - label.x / 2, anchor[1] + dy * 25 - label.y / 2)
    draw_list.add_text(position, line, "N")


def draw_found(
    draw_list: imgui.ImDrawList,
    camera: IsoCamera,
    grid: Grid,
    search: BuildingSearch,
    center: Vec2,
    top_left: Vec2,
    bottom_right: Vec2,
) -> None:
    """Marks every building the search found that is on screen, and the one being visited."""
    if search.kind is None or not search.cells:
        return
    width = camera.cell_width
    sx, sy = camera.to_screen(*grid.center(search.rows, search.cols), center)
    on_screen = np.flatnonzero(
        (sx > top_left[0] - width)
        & (sx < bottom_right[0] + width)
        & (sy > top_left[1] - width)
        & (sy < bottom_right[1] + width)
    )
    if width >= OUTLINE_FOUND_FROM:
        for index in on_screen[:: max(1, on_screen.size // MOST_OUTLINES)].tolist():
            draw_outline(draw_list, camera, grid, center, search.cells[index], FOUND_COLOR)
    else:
        mark = rgba_u32(FOUND_COLOR)
        shown = on_screen[:: max(1, on_screen.size // MOST_FOUND_MARKS)]
        for x, y in zip(sx[shown].tolist(), sy[shown].tolist(), strict=True):
            draw_list.add_rect_filled((x - 2, y - 2), (x + 2, y + 2), mark)
    if search.current is not None:
        _draw_visited(draw_list, camera, grid, center, search.current)


def _draw_visited(
    draw_list: imgui.ImDrawList, camera: IsoCamera, grid: Grid, center: Vec2, cell: Cell
) -> None:
    """A bright outline round the building being visited and an arrow bobbing over it."""
    draw_outline(draw_list, camera, grid, center, cell, HOVER_COLOR)
    x, y = camera.to_screen(*grid.center(*cell), center)
    tip = float(y) - camera.cell_width * 0.55 - 10 * pulse(imgui.get_time())
    draw_list.add_triangle_filled(
        (float(x), tip),
        (float(x) - 10, tip - 16),
        (float(x) + 10, tip - 16),
        rgba_u32(FOUND_COLOR),
    )


def draw_found_on_overview(
    draw_list: imgui.ImDrawList, grid: Grid, search: BuildingSearch, minimap: MinimapLayout
) -> None:
    panel = minimap.overview
    if search.kind is None or panel is None or not search.cells:
        return
    step = max(1, len(search.cells) // MOST_MINIMAP_MARKS)
    xs, ys = grid.center(search.rows[::step], search.cols[::step])
    mark = rgba_u32(FOUND_ON_PAPER)
    sx, sy = minimap.overview_point(xs, ys)
    for x, y in zip(sx.tolist(), sy.tolist(), strict=True):
        if panel.contains(x, y):
            draw_list.add_rect_filled((x - 1.5, y - 1.5), (x + 1.5, y + 1.5), mark)


def status_text(
    camera: IsoCamera,
    tile_map: TileMap,
    constructions: Constructions,
    satisfaction: np.ndarray,
    hovered: Cell | None,
    over_minimap: bool,
) -> str:
    """What the status strip says: the zoom, and what is under the pointer, in short parts."""
    zoom = f"{fa.ICON_FA_SEARCH} {camera.zoom_level + 1}/{len(ZOOM_CELL_WIDTHS)}"
    if over_minimap or hovered is None:
        return zoom
    tile = tile_map.tile(hovered)
    row, col = hovered
    land = biome_of(tile).name.title()
    land += " hills" if tile.relief == Relief.HILLS else ""
    land += ", minor river" if tile.stream else ""
    parts = [zoom, land, *_built_notes(constructions, hovered)]
    level = int(satisfaction[row, col])
    if level >= 0:
        parts.append(Satisfaction(level).name.lower())
    return DOT.join(parts)


def _built_notes(constructions: Constructions, cell: Cell) -> list[str]:
    built = constructions.at(cell)
    if not built:
        return []
    counts = Counter(_construction_name(construction, constructions) for construction in built)
    listed = ", ".join(times_over(name, n) for name, n in counts.items())
    left = constructions.space_left(cell)
    return [listed, f"room for {left}" if left else "full"]


def _construction_name(construction: Construction, constructions: Constructions) -> str:
    match construction:
        case Building():
            return construction.kind.value
        case Station():
            return "station"
        case Annex():
            return construction.facility.value
        case Track():
            over = constructions.is_flyover(construction)
            bed = (
                ""
                if construction.bed == TrackBed.GROUND
                else f" on a {bed_name(construction.bed, construction.bridge, over)}"
            )
            kind = (
                " maglev" if construction.maglev else " electric" if construction.electric else ""
            )
            return f"{construction.width.name.lower()}{kind} track{bed}"


def draw_status(
    draw_list: imgui.ImDrawList,
    top_left: Vec2,
    bottom_right: Vec2,
    text: str,
    end: float = math.inf,
) -> Vec2:
    """The status text on a strip of walnut along the top of the map, running on to more lines where it
    is wider than there is room for before `end` and beside the compass; returns where the space
    below it starts."""
    x, y = top_left[0] + STATUS_MARGIN, top_left[1] + STATUS_MARGIN
    room = max(40.0, min(bottom_right[0] - STATUS_COMPASS_ROOM, end) - x - 2 * STATUS_PADDING)
    size = imgui.calc_text_size(text, wrap_width=room)
    right = x + size.x + 2 * STATUS_PADDING
    kit.wood_rect(draw_list, (x, y), (right, y + size.y + 2 * STATUS_PADDING * 0.6), 6.0, fill=True)
    draw_list.add_text(
        imgui.get_font(),
        imgui.get_font_size(),
        (x + STATUS_PADDING, y + STATUS_PADDING * 0.6),
        color_u32(BONE),
        text,
        room,
    )
    return x, y + size.y + 2 * STATUS_PADDING * 0.6 + STATUS_MARGIN / 2


def draw_hovered_buildings(
    growth: Growth, cell: Cell, top_left: Vec2, satisfaction: np.ndarray | None = None
) -> None:
    """The buildings in the cell under the mouse, one to a line, in a small card below the
    status strip: how satisfied each is, and icons of what it makes, what it demands and its
    bonus goods. `satisfaction` is every cell's, if known (railroads.ui.hex_rows.describe)."""
    rows = recently_described(growth, cell, satisfaction).buildings
    if not rows:
        return
    with hover_card("##hovered buildings", top_left) as shown:
        if shown:
            for row in rows:
                building_name(BuildingKind(row.name), times_over(row.name, row.count))
                if row.satisfaction in MOODS:
                    imgui.same_line(0, 8)
                    colored(MOODS[row.satisfaction], satisfied_text(row))
                for goods, label in (
                    ([*row.makes, *([(Need.WORK, 0.0)] if row.work else [])], "makes"),
                    (row.needs, "needs"),
                    (row.bonus, "bonus"),
                ):
                    if not goods:
                        continue
                    imgui.same_line(0, 10)
                    imgui.text_disabled(label)
                    for good, _ in goods:
                        imgui.same_line(0, 2)
                        good_icon(good, size=HOVER_ICON)


def consumers_in_reach(constructions: Constructions, cell: Cell, year: int) -> tuple[Cell, ...]:
    """The cells within reach_of a good the buildings in `cell` make that have a building needing
    it: where those goods can go on their own (railroads.sim.economy)."""
    made = {
        good
        for building in constructions.buildings_at(cell)
        for good in makes_of(building.kind, year)
    }
    needs = {
        need: max(reach_of(good) for good in made.intersection(goods))
        for need, goods in HANDED_OUT.items()
        if made.intersection(goods)
    }
    if not needs:
        return ()
    return tuple(
        near
        for near, away in constructions.tile_map.grid.within(cell, max(needs.values())).items()
        if any(
            away <= needs.get(need, -1)
            for building in constructions.buildings_at(near)
            for need in needs_of(building.kind, year)
        )
    )


def hand_out_reach(constructions: Constructions, cell: Cell, year: int) -> int:
    """How far the furthest-going good the buildings in `cell` make goes on its own."""
    return max(
        (
            reach_of(good)
            for building in constructions.buildings_at(cell)
            for good in makes_of(building.kind, year)
        ),
        default=0,
    )


def draw_hand_out(
    draw_list: imgui.ImDrawList,
    camera: IsoCamera,
    grid: Grid,
    center: Vec2,
    cell: Cell,
    consumers: tuple[Cell, ...],
    reach: int,
) -> None:
    """The border of how far the goods made in `cell` go on their own, `reach` cells, and the
    cells in it whose buildings take any of them in green."""
    hexes = [grid.corners(*near) for near in consumers]
    border = reach_border(grid, (cell,), reach)
    plane = [corner for corners in hexes for corner in corners]
    plane += [end for edge in border for end in edge]
    if not plane:
        return
    xs, ys = (np.array(values, dtype=np.float64) for values in zip(*plane, strict=True))
    sx, sy = camera.to_screen(xs, ys, center)
    points = [imgui.ImVec2(x, y) for x, y in zip(sx.tolist(), sy.tolist(), strict=True)]
    start = 0
    for corners in hexes:
        polygon = points[start : start + len(corners)]
        start += len(corners)
        draw_list.add_convex_poly_filled(polygon, rgba_u32(CONSUMER_FILL))
        draw_list.add_polyline(
            polygon, rgba_u32(CONSUMER_LINE), 2.0, imgui.ImDrawFlags_.closed.value
        )
    for a, b in itertools.batched(points[start:], 2, strict=True):
        draw_list.add_line(a, b, rgba_u32(HAND_OUT_RING), 2.5)


def _on_screen(
    camera: IsoCamera, center: Vec2, places: FloatArray
) -> tuple[FloatArray, FloatArray]:
    """Where points x, y and high on the map in cells, an (n, 3) array, show on screen."""
    sx, sy = camera.to_screen(places[:, 0], places[:, 1], center)
    return sx, sy - places[:, 2] * camera.cell_width / camera.cell_units * RISE


def draw_supply_lines(
    draw_list: imgui.ImDrawList,
    camera: IsoCamera,
    center: Vec2,
    lines: list[SupplyLine],
    opacity: float,
) -> None:
    """The supply lines (railroads.ui.supply_lines) as plain lines, for where the graphics card
    can't draw them."""
    along = np.linspace(0.0, 1.0, PIECES + 1)
    for line in lines:
        xs, ys = _on_screen(camera, center, line.at(along)[0])
        points = [imgui.ImVec2(x, y) for x, y in zip(xs.tolist(), ys.tolist(), strict=True)]
        r, g, b = (channel / 255 for channel in (BRINGS if line.brings else TAKES))
        wide = line_width(camera.cell_width)
        draw_list.add_polyline(points, rgba_u32((r, g, b, opacity)), wide, 0)


# How much of the glint's colour each of its strokes lays over the line, four of them in its middle.
STROKE_OPACITY = 0.2


def draw_glints(
    draw_list: imgui.ImDrawList,
    camera: IsoCamera,
    center: Vec2,
    clip: tuple[Vec2, Vec2],
    runs: Runs,
    seconds: float,
) -> None:
    """The glints running along the supply lines the way the goods went, having run for `seconds`;
    only those within `clip`."""
    wide, unit = line_width(camera.cell_width), camera.cell_width / camera.cell_units
    xs, ys = _on_screen(camera, center, runs.places.reshape(-1, 3))
    ax, ay = _on_screen(camera, center, (runs.places + runs.ways).reshape(-1, 3))
    goes = np.stack([ax - xs, ay - ys], axis=-1)
    right = np.stack([-goes[:, 1], goes[:, 0]], axis=-1)
    right /= np.maximum(np.linalg.norm(right, axis=1), 1e-9)[:, None]
    share = runs.along / runs.along[:, -1:]
    aside = ASIDE * wide * 4 * share * (1 - share)
    shown = np.stack([xs, ys], axis=-1) + right * aside.reshape(-1, 1)
    strokes = glints(
        shown.reshape(*runs.along.shape, 2), runs.along * unit, runs.ahead, wide, seconds
    )
    low, high = np.array(clip[0]), np.array(clip[1])
    inside = (strokes.max(axis=1) > low).all(axis=1) & (strokes.min(axis=1) < high).all(axis=1)
    r, g, b = (channel / 255 for channel in GLINT)
    colour = rgba_u32((r, g, b, STROKE_OPACITY))
    for start, end in strokes[inside].tolist():
        draw_list.add_line(start, end, colour, wide)


def draw_supply_goods(
    draw_list: imgui.ImDrawList,
    camera: IsoCamera,
    center: Vec2,
    clip: tuple[Vec2, Vec2],
    lines: list[SupplyLine],
) -> None:
    """What went along each supply line, the icons of its goods side by side on it, once a cell is
    LINE_GOODS_FROM points across; only those within `clip`."""
    width = camera.cell_width
    if width < LINE_GOODS_FROM or not lines:
        return
    size = min(max(width * LINE_GOOD_SIZE, LEAST_LINE_GOOD), MOST_LINE_GOOD)
    (left, top), (right, bottom) = clip
    xs, ys = _on_screen(camera, center, np.array([line.goods_spot for line in lines]))
    for line, x, y in zip(lines, xs.tolist(), ys.tolist(), strict=True):
        half = size * len(line.goods) / 2
        if x + half < left or x - half > right or y + size < top or y - size > bottom:
            continue
        for at, good in enumerate(line.goods):
            draw_good_icon(draw_list, good, (x - half + at * size, y - size / 2), size)


def cell_moods(
    trade: Trade | None, assumed: FloatArray | None = None
) -> tuple[npt.NDArray[np.intp], FloatArray, npt.NDArray[np.bool_]]:
    """The flat cells whose buildings want anything; how much of all they want together each
    cell's buildings get, each kind counting by how much it wants (Trade.share); and whether a
    kind of building in it gets nothing at all. `assumed` as Growth.assumed_shares stands in for
    both where it is given."""
    if trade is None:
        return np.zeros(0, dtype=np.intp), np.zeros(0), np.zeros(0, dtype=bool)
    least = np.full(trade.cells.size, np.nan)
    for kind in trade.got:
        least = np.fmin(least, trade.share((kind,), empty=np.nan))
    wanting = ~np.isnan(least)
    shares = trade.share(tuple(trade.got), empty=np.nan)[wanting]
    cells, starving = trade.cells[wanting], least[wanting] <= 0.0
    if assumed is not None:
        given = assumed[cells]
        shares = np.where(np.isnan(given), shares, given)
        starving = np.where(np.isnan(given), starving, given <= 0.0)
    return cells, shares, starving


def town_cells(towns: Towns) -> tuple[npt.NDArray[np.intp], list[int]]:
    """The flat cells that belong to a town, and each one's packed town colour."""
    cells = np.flatnonzero((towns.town.ravel() > 0) & (towns.sending.ravel() > 0))
    colors = [rgba_u32(town_tint(town)) for town in towns.town.ravel()[cells].tolist()]
    return cells, colors


def mood_tint(share: float) -> Rgba:
    """The tint of a cell whose buildings get `share` of what they want, as levels_of judges it."""
    if share >= 1.0 - EPSILON:
        return SATISFIED_TINT
    if share >= HALF_SATISFIED:
        return HALF_SATISFIED_TINT
    if share > 0.0:
        return LITTLE_SATISFIED_TINT
    return UNSATISFIED_TINT


def tint_colours(
    shape: tuple[int, int],
    cells: npt.NDArray[np.intp],
    colors: list[int],
    edged: npt.NDArray[np.intp] | None = None,
    edge: Rgba = STARVING_RIM,
) -> npt.NDArray[np.uint8]:
    """Each cell's tint as (rows, cols, 4) RGBA bytes from the flat `cells` and their packed
    colours, clear where a cell has none, and under them as many rows again with the colour of the
    edges of the `edged` cells, its alpha how much of it spreads into them, for the graphics card to tint them
    (railroads.ui.pixel.ground_shader.GroundShader.set_tints)."""
    rows, cols = shape
    tints = np.zeros((2 * rows * cols, 4), dtype=np.uint8)
    tints[cells] = np.array(colors, dtype=np.uint32).view(np.uint8).reshape(-1, 4)
    if edged is not None:
        tints[rows * cols + edged] = np.array([rgba_u32(edge)], dtype=np.uint32).view(np.uint8)
    return tints.reshape(2 * rows, cols, 4)


def draw_moods(
    draw_list: imgui.ImDrawList,
    camera: IsoCamera,
    grid: Grid,
    center: Vec2,
    clip: tuple[Vec2, Vec2],
    cells: npt.NDArray[np.intp],
    colors: list[int],
) -> None:
    """Fills each of the flat `cells` on screen in its packed colour: its hexagon, or a square
    once cells are smaller than TINT_HEXES_FROM."""
    for i, polygon in _cell_shapes(camera, grid, center, clip, cells):
        draw_list.add_convex_poly_filled(polygon, colors[i])


def draw_starving(
    draw_list: imgui.ImDrawList,
    camera: IsoCamera,
    grid: Grid,
    center: Vec2,
    clip: tuple[Vec2, Vec2],
    cells: npt.NDArray[np.intp],
) -> None:
    """Edges each of the flat `cells` on screen in which a kind of building gets nothing."""
    thickness = max(1.0, min(3.0, camera.cell_width / 12))
    for _, polygon in _cell_shapes(camera, grid, center, clip, cells):
        draw_list.add_polyline(
            polygon, rgba_u32(STARVING_EDGE), thickness, imgui.ImDrawFlags_.closed.value
        )


def _cell_shapes(
    camera: IsoCamera,
    grid: Grid,
    center: Vec2,
    clip: tuple[Vec2, Vec2],
    cells: npt.NDArray[np.intp],
) -> list[tuple[int, list[imgui.ImVec2]]]:
    """The flat `cells` on screen, by their index among `cells`, each as its corners on screen:
    its hexagon, or a square once cells are smaller than TINT_HEXES_FROM. The corners of every
    cell are put on screen in one go, as in draw_hand_out."""
    if not cells.size:
        return []
    width = camera.cell_width
    cx, cy = grid.center(*np.divmod(cells, grid.cols))
    sx, sy = camera.to_screen(cx, cy, center)
    (left, top), (right, bottom) = clip
    shown = np.flatnonzero(
        (sx > left - width) & (sx < right + width) & (sy > top - width) & (sy < bottom + width)
    )
    if width < TINT_HEXES_FROM:
        half = max(1.0, width / 2)
        return [
            (
                i,
                [
                    imgui.ImVec2(x - half, y - half),
                    imgui.ImVec2(x + half, y - half),
                    imgui.ImVec2(x + half, y + half),
                    imgui.ImVec2(x - half, y + half),
                ],
            )
            for i, x, y in zip(shown.tolist(), sx[shown].tolist(), sy[shown].tolist(), strict=True)
        ]
    offsets = np.array(grid.corners(0, 0)) - np.array(grid.center(0, 0))
    px = np.asarray(cx)[shown, None] + offsets[:, 0]
    py = np.asarray(cy)[shown, None] + offsets[:, 1]
    hx, hy = camera.to_screen(px.ravel(), py.ravel(), center)
    corners = np.stack([hx, hy], axis=1).reshape(shown.size, len(offsets), 2).tolist()
    return [
        (i, [imgui.ImVec2(x, y) for x, y in polygon])
        for i, polygon in zip(shown.tolist(), corners, strict=True)
    ]
