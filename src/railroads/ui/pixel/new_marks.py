"""What marks the buildings that came up in the month just over: a light in the colour of each one's
rarity, low round the building and cut away where anything stands before it, so it hides nothing.

Each mark is a picture worked out once for the zoom it shows at, from the building's own sprite
and those standing round it, and laid over the map see-through as it fades, so a mark costs a frame
no more than a building's picture does. Zoomed out to the board, where buildings are badges, it is a
ring round the badge."""

import math
import time
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt
from imgui_bundle import hello_imgui, imgui
from PIL import Image, ImageDraw, ImageFilter

from railroads.sim.constructions import CELL_SPACE, Building, Constructions
from railroads.sim.grids import FloatArray
from railroads.sim.ports import TIER_COLOURS
from railroads.sim.rarity import RARITY
from railroads.sim.summaries import NewBuildings
from railroads.ui.building_spots import cell_spots
from railroads.ui.iso_camera import IsoCamera, Vec2
from railroads.ui.pixel.before_trains import sprite_pixels
from railroads.ui.pixel.dots_shader import ICON
from railroads.ui.pixel.projection import CHUNK
from railroads.ui.pixel.scenery import Scenery, buildings_drawn
from railroads.ui.pixel.stand_shader import sheet_for
from railroads.ui.pixel.world import PixelWorld
from railroads.ui.theme import rgba_u32

type Box = tuple[float, float, float, float]

STYLE = "glow"
# The finest a mark is worked out, in pixels to an art pixel: light needs no more.
FINEST = 12
# How fine what stands before a mark is cut out of it, in pixels to an art pixel.
COVER = 4
# How long a frame may spend on working marks out, in seconds: one at least is done.
BUDGET_S = 0.004
# How far round a building its light reaches and how wide its bright edge is, in points on the
# screen, at the furthest of the close zooms and at the closest.
REACH = (10.0, 24.0)
EDGE = (1.8, 3.0)
CLOSEST = 12
# How far from where a building stands the scenery may have moved it, off track or a river, in art
# pixels.
MOVED = 14.0
# How much of a mark behind a mountain shows, as through the mist the building shows through.
IN_MIST = 0.5
# How far from a building's parts its light still runs round rather than between them, in art
# pixels.
GAP = 3


@dataclass(frozen=True)
class _Spot:
    """A marked building as it is drawn: which of the scenery it is, its cell's corner points of
    the ground it takes in art pixels, and its colour."""

    at: int
    sprite: int
    x: float
    y: float
    lift: float
    ground: FloatArray
    colour: tuple[int, int, int]
    behind: bool


@dataclass(frozen=True)
class _Picture:
    texture: hello_imgui.TextureGpu
    box: Box


class NewMarks:
    def __init__(self, world: PixelWorld) -> None:
        self._world = world
        # The marks and the scenery the spots were found in, and the look they are drawn with.
        self._found: tuple[object, Scenery | None, str] = (None, None, "")
        self._spots: list[_Spot] = []
        # Each mark's picture by its sprite, where it stands and the screen pixels to an art pixel,
        # and those made before the scenery last changed, shown until they are made again.
        self._pictures: dict[tuple[int, float, float, int], _Picture] = {}
        self._before: dict[tuple[int, float, float, int], _Picture] = {}

    def draw(
        self,
        draw_list: imgui.ImDrawList,
        new: tuple[NewBuildings, ...],
        origin: tuple[int, int],
        scale: int,
        density: int,
        clip: tuple[Vec2, Vec2],
        shows: float,
    ) -> bool:
        """Lays the marks on screen over the map drawn from `origin`, `scale` points to an art
        pixel, as strong as `shows`; returns whether all of them were ready."""
        world = self._world
        marks, scenery, style = self._found
        if marks != new or scenery is not world.scenery or style != STYLE:
            self._found, self._spots = (new, world.scenery, STYLE), _spots(world, new)
            self._before = {**self._before, **self._pictures} if marks == new else {}
            self._pictures = {}
        device = scale * density
        tint = rgba_u32((1.0, 1.0, 1.0, shows))
        (left, top), (right, bottom) = clip
        until = time.perf_counter() + BUDGET_S
        ready, made = True, False
        for spot in self._spots:
            x0, y0, x1, y1 = _reach(world, spot, scale)
            if (
                origin[0] + x1 * scale < left
                or origin[0] + x0 * scale > right
                or origin[1] + y1 * scale < top
                or origin[1] + y0 * scale > bottom
            ):
                continue
            key = spot.sprite, spot.x, spot.y, device
            picture = self._pictures.get(key)
            if picture is None:
                late = made and time.perf_counter() > until
                stood = None if late else _stood(world, (x0, y0, x1, y1), until)
                if stood is None:
                    ready = False
                    picture = self._before.get(key)
                else:
                    picture = self._pictures[key] = _picture(world, spot, stood, scale, density)
                    made = True
            if picture is None:
                continue
            x0, y0, x1, y1 = picture.box
            draw_list.add_image(
                imgui.ImTextureRef(picture.texture.texture_id()),
                (origin[0] + x0 * scale, origin[1] + y0 * scale),
                (origin[0] + x1 * scale, origin[1] + y1 * scale),
                (0.0, 0.0),
                (1.0, 1.0),
                tint,
            )
        return ready


def _spots(world: PixelWorld, new: tuple[NewBuildings, ...]) -> list[_Spot]:
    """Where the new buildings stand in the world's scenery: of several of a kind in a cell, those
    built last. One not drawn yet is left out until the scenery is put up anew."""
    constructions, scenery = world.constructions, world.scenery
    grid, projection = constructions.tile_map.grid, world.projection
    spots = []
    for one in new:
        drawn = buildings_drawn(constructions, one.cell, world.sheet)
        ours = [n for n, (kind, *_) in enumerate(drawn) if kind == one.kind][-one.count :]
        cell = np.array(grid.corners(*one.cell))
        cell = np.stack(projection.to_pixels(*cell.T), axis=1)
        for n in ours:
            kind, x, y, sprite = drawn[n]
            px, py = (float(v) for v in projection.to_pixels(x, y))
            same = np.flatnonzero(scenery.sprite == sprite)
            away = np.hypot(scenery.x[same] - px, (scenery.y[same] - py) * 2)
            if not away.size or away.min() > MOVED:
                continue
            at = int(same[away.argmin()])
            ground = _ground(world, sprite, scenery.x[at], scenery.y[at], cell)
            if Building(one.cell, kind).space == CELL_SPACE:
                ground = cell.mean(axis=0) + (cell - cell.mean(axis=0)) * 0.97
            spots.append(
                _Spot(
                    at,
                    sprite,
                    float(scenery.x[at]),
                    float(scenery.y[at] - scenery.lift[at]),
                    float(scenery.lift[at]),
                    ground - (0.0, float(scenery.lift[at])),
                    TIER_COLOURS[RARITY[kind]],
                    bool(scenery.behind_peaks[at]),
                )
            )
    return spots


def _ground(world: PixelWorld, sprite: int, x: float, y: float, cell: FloatArray) -> FloatArray:
    """The corners of a hexagon lying on the ground round a building's foot, a cell shrunk to a
    little wider than what its sprite shows."""
    solid = sprite_pixels(sprite, 1)[0][..., 3] > 110
    cols, rows = np.flatnonzero(solid.any(axis=0)), np.flatnonzero(solid.any(axis=1))
    ax, ay = world.sheet.anchors[sprite].tolist()
    middle = x - ax + (cols[0] + cols[-1] + 1) / 2
    foot = y - ay + rows[-1] + 1
    wide, deep = np.ptp(cell, axis=0)
    size = (cols[-1] - cols[0] + 1 + 5) / wide
    return (cell - cell.mean(axis=0)) * size + (middle, foot + 1.5 - size * deep / 2)


def _reach(world: PixelWorld, spot: _Spot, scale: int) -> Box:
    """The box of art pixels a mark may fill."""
    ax, ay = world.sheet.anchors[spot.sprite].tolist()
    wide, tall = world.sheet_sizes[spot.sprite].tolist()
    room = _at_zoom(REACH, scale) / scale + 1
    x0, y0, x1, y1 = spot.x - ax, spot.y - ay, spot.x - ax + wide, spot.y - ay + tall
    if STYLE == "frame":
        (gx0, gy0), (gx1, gy1) = spot.ground.min(axis=0), spot.ground.max(axis=0)
        x0, y0, x1, y1 = gx0, gy0, gx1, gy1
    return (
        math.floor(x0 - room),
        math.floor(y0 - room),
        math.ceil(x1 + room),
        math.ceil(y1 + room),
    )


def _at_zoom(sizes: tuple[float, float], scale: int) -> float:
    """A size in points at a zoom, between that at the furthest and the closest."""
    share = math.log(scale) / math.log(CLOSEST)
    return sizes[0] + (sizes[1] - sizes[0]) * share


def _stood(world: PixelWorld, box: Box, until: float) -> list[Scenery] | None:
    """What stands in the chunks a box of art pixels lies in; None until all of it is worked
    out."""
    across, down = world.projection.chunks
    chunks = [
        (cx, cy)
        for cy in range(max(0, int(box[1] // CHUNK)), min(down - 1, int(box[3] // CHUNK)) + 1)
        for cx in range(max(0, int(box[0] // CHUNK)), min(across - 1, int(box[2] // CHUNK)) + 1)
    ]
    if not all(world.scenery_ready(chunk, until) for chunk in chunks):
        return None
    return [world.scenery_in(*chunk) for chunk in chunks]


def _picture(
    world: PixelWorld, spot: _Spot, stood: list[Scenery], scale: int, density: int
) -> _Picture:
    fine = sheet_for(scale * density)
    while fine > FINEST:
        fine = sheet_for(fine // 2)
    box = _reach(world, spot, scale)
    left, top = box[0], box[1]
    wide, tall = int((box[2] - left) * fine), int((box[3] - top) * fine)
    # How many pixels of the picture a point on the screen is.
    point = fine / scale
    reach, edge = _at_zoom(REACH, scale) * point, _at_zoom(EDGE, scale) * point
    own = np.zeros((tall, wide), dtype=np.uint8)
    own = _lay(own, spot.sprite, spot.x - left, spot.y - top, fine).astype(np.float32) / 255
    if STYLE == "glow":
        shape = _filled(np.clip((own - 0.45) / 0.35, 0.0, 1.0), fine)
        line = np.clip(_blurred(shape, edge * 0.6) * 3.2, 0.0, 1.0)
        light = np.clip(_blurred(line, reach * 0.42) * 1.35, 0.0, 1.0)
        alpha = np.maximum(line, light * 0.85) * (1 - np.maximum(own, shape))
        whiter = line * 0.25
    else:
        shape, line = _framed(spot.ground - (left, top), (tall, wide), fine, edge)
        inner = _blurred(line, reach * 0.4) * reach / edge
        light = np.clip(inner * 0.4, 0.0, 0.5)
        alpha = np.maximum(line * 0.95, np.maximum(light, 0.14 * shape))
        whiter = line * 0.25
        alpha *= 1 - own
    alpha = alpha * (1 - _hidden(world, spot, stood, box, (wide, tall)))
    if spot.behind and world.through_mist(spot.x, spot.y - 3) is not None:
        alpha = alpha * IN_MIST
    colour = np.array(_lit(spot.colour), dtype=np.float64) * 255
    pixels = np.empty((tall, wide, 4), dtype=np.uint8)
    for channel, value in enumerate(colour.tolist()):
        pixels[..., channel] = value + (255 - value) * whiter
    pixels[..., 3] = 255 * np.clip(alpha, 0.0, 1.0)
    texture = hello_imgui.create_texture_gpu_from_rgba_data(pixels)
    return _Picture(texture, box)


def _hidden(
    world: PixelWorld, spot: _Spot, stood: list[Scenery], box: Box, size: tuple[int, int]
) -> FloatArray:
    """How much of each pixel of a mark's picture of this `size` what stands before it hides:
    worked out at COVER pixels to an art pixel, from a sheet always at hand."""
    left, top, right, bottom = box
    hidden = np.zeros((int((bottom - top) * COVER), int((right - left) * COVER)), dtype=np.uint8)
    rows = top + (np.arange(hidden.shape[0]) + 0.5) / COVER
    seen = {(spot.x, spot.y, spot.sprite)}
    for scenery in stood:
        ax, ay = world.sheet.anchors[scenery.sprite].T
        wide, tall = world.sheet_sizes[scenery.sprite].T
        x, y = scenery.x - ax, scenery.y - scenery.lift - ay
        near = (x < right) & (x + wide > left) & (y < bottom) & (y + tall > top)
        near &= ~scenery.flat & ~scenery.under_track
        if STYLE == "glow":
            near &= scenery.y > spot.y + spot.lift + 0.75
        for i in np.flatnonzero(near).tolist():
            at = float(scenery.x[i]), float(scenery.y[i] - scenery.lift[i]), int(scenery.sprite[i])
            if at in seen:
                continue
            seen.add(at)
            # A frame lies on the ground: what stands before it hides only what is up the map.
            foot = np.searchsorted(rows, at[1] + 0.5) if STYLE == "frame" else None
            _lay(hidden[:foot], at[2], at[0] - left, at[1] - top, COVER)
    picture = Image.fromarray(hidden).resize(size, Image.Resampling.BILINEAR)
    return np.asarray(picture, dtype=np.float32) / 255


def _lay(
    on: npt.NDArray[np.uint8], sprite: int, x: float, y: float, fine: int
) -> npt.NDArray[np.uint8]:
    """Lays how opaque a sprite standing at art pixel (x, y) is `on` a picture."""
    pixels, (ax, ay) = sprite_pixels(sprite, fine)
    left, top = round(x * fine) - int(ax), round(y * fine) - int(ay)
    tall, wide = pixels.shape[:2]
    x0, x1 = max(0, left), min(on.shape[1], left + wide)
    y0, y1 = max(0, top), min(on.shape[0], top + tall)
    if x0 < x1 and y0 < y1:
        part = on[y0:y1, x0:x1]
        np.maximum(part, pixels[y0 - top : y1 - top, x0 - left : x1 - left, 3], out=part)
    return on


def _filled(shape: FloatArray, fine: int) -> FloatArray:
    """A building's shape with the gaps between its parts filled, such as those between the huts
    and trees of a camp, so light runs round all of it rather than into them."""
    tall, wide = shape.shape[0] // fine, shape.shape[1] // fine
    solid = shape.reshape(tall, fine, wide, fine).mean(axis=(1, 3)) > 0.5
    solid = np.pad(solid, GAP + 1)
    closed = ~_grown(~_grown(solid))[1:-1, 1:-1][GAP:-GAP, GAP:-GAP]
    picture = Image.fromarray(closed.astype(np.uint8) * 255)
    smooth = picture.resize((shape.shape[1], shape.shape[0]), Image.Resampling.BICUBIC)
    soft = np.asarray(smooth.filter(ImageFilter.GaussianBlur(fine)), dtype=np.float32) / 255
    return np.maximum(shape, np.clip((soft - 0.5) * fine + 0.5, 0.0, 1.0))


def _grown(solid: npt.NDArray[np.bool_]) -> npt.NDArray[np.bool_]:
    """A shape grown by GAP pixels every way."""
    out = solid.copy()
    for dy in range(-GAP, GAP + 1):
        for dx in range(-GAP, GAP + 1):
            if 0 < dx * dx + dy * dy <= GAP * GAP + 1:
                out |= np.roll(solid, (dy, dx), axis=(0, 1))
    return out


def _framed(
    ground: FloatArray, size: tuple[int, int], fine: int, edge: float
) -> tuple[FloatArray, FloatArray]:
    """How much of each pixel the ground a frame runs round covers, its corners rounded, and how
    much the line along its border does."""
    around = Image.new("L", (size[1], size[0]))
    ImageDraw.Draw(around).polygon([tuple(p) for p in (ground * fine).tolist()], fill=255)
    soft = (
        np.asarray(
            around.filter(ImageFilter.GaussianBlur(max(0.035 * np.ptp(ground[:, 0]) * fine, 0.8))),
            float,
        )
        / 255
    )
    shape = np.clip((soft - 0.5) * fine * 3 + 0.5, 0.0, 1.0)
    inner = _blurred(shape, edge * 0.5)
    line = np.clip(4 * inner * (1 - inner) * 1.3 - 0.15, 0.0, 1.0)
    return shape, line


def _blurred(values: FloatArray, radius: float) -> FloatArray:
    picture = Image.fromarray(np.rint(values * 255).astype(np.uint8))
    return np.asarray(picture.filter(ImageFilter.GaussianBlur(radius)), dtype=np.float32) / 255


def draw_on_board(
    draw_list: imgui.ImDrawList,
    constructions: Constructions,
    camera: IsoCamera,
    new: tuple[NewBuildings, ...],
    center: Vec2,
    shows: float,
) -> None:
    """A ring round the badge of each new building on the zoomed-out board."""
    cell = camera.cell_width
    for one in new:
        x, y, kinds, *_ = cell_spots(constructions, one.cell)
        ours = [n for n, kind in enumerate(kinds) if kind == one.kind][-one.count :]
        colour = _lit(TIER_COLOURS[RARITY[one.kind]])
        white = tuple(channel + (1 - channel) * 0.35 for channel in colour)
        for n in ours:
            at = tuple(float(v) for v in camera.to_screen(x[n], y[n], center))
            radius = max(ICON * cell, 3.0)
            if STYLE == "glow":
                for step in range(6):
                    faint = 0.6 * (1 - step / 6) ** 1.4 * shows
                    draw_list.add_circle(
                        at, radius + 1.5 + step * 1.7, rgba_u32((*colour, faint)), 0, 2.4
                    )
                draw_list.add_circle(at, radius + 1.2, rgba_u32((*white, shows)), 0, 1.8)
            else:
                size = max(1.7 * radius, 6.0)
                points = [
                    imgui.ImVec2(
                        at[0] + size * math.cos(math.radians(60 * k + 30)),
                        at[1] + size * math.sin(math.radians(60 * k + 30)) * 0.62,
                    )
                    for k in range(6)
                ]
                closed = imgui.ImDrawFlags_.closed.value
                draw_list.add_polyline(points, rgba_u32((*colour, 0.3 * shows)), 6.0, closed)
                draw_list.add_polyline(points, rgba_u32((*white, shows)), 1.8, closed)


def _lit(colour: tuple[int, int, int]) -> tuple[float, ...]:
    """A rarity's colour as light: as bright as it goes."""
    return tuple(channel / max(colour) for channel in colour)
