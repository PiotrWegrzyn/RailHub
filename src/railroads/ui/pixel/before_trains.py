"""What stands before trains and hides them: towers, works, stations and trees before the track they
run on, and what stations reach over their track with, such as a footbridge. The map stands all of
it with everything else (railroads.ui.pixel.scenery), and trains are drawn over all of that
(railroads.ui.pixel.train_layer), so it is drawn once more over each part of a train it hides."""

import itertools
import math
from collections import OrderedDict
from dataclasses import dataclass
from typing import Protocol

import numpy as np
from imgui_bundle import hello_imgui, imgui

from railroads.sim.grids import Cell, FloatArray, IntArray
from railroads.ui.iso_camera import PIXEL_CELL_WIDTH, TILT
from railroads.ui.pixel.art.crossing_names import CROSSING, SIDE_LOOKS, side_heading, side_name
from railroads.ui.pixel.art.facilities import FACILITIES
from railroads.ui.pixel.art.lit_scene import CELL_METRES
from railroads.ui.pixel.art.station_parts import EDGE_FROM_TRACK
from railroads.ui.pixel.art.stations import (
    EVERY_LOOK,
    REACHES,
    STATION_OVERS,
    TURNED_LINES,
    is_over,
    station_sprite,
)
from railroads.ui.pixel.scenery import STANDS_BEFORE, Scenery
from railroads.ui.pixel.sheet import SHEETS, SpriteSheet, map_sheets
from railroads.ui.pixel.stand_shader import sheet_for
from railroads.ui.pixel.track_art import BRIDGE_RISE
from railroads.ui.pixel.world import PixelWorld

type Box = tuple[float, float, float, float]

# How high over the ground a part of a train must run, in art pixels, to pass over those on the
# ground under it and over a footbridge: more than half way up to a bridge.
HIGH = BRIDGE_RISE / 2
# How high up the picture something must rise over where it stands, in art pixels, to hide track
# and trains behind it: higher than a house, which never stands so near before the track.
HIDES_FROM = 7
# How far from the middle of a cell across the picture a part of a train in it can show, in art
# pixels, and how far up, on a guideway or a bridge, and down.
SHOWS_ASIDE = 24.0
SHOWS_ABOVE = 28.0
SHOWS_BELOW = 14.0
# The most pictures kept as textures at once, the ones drawn longest ago let go of first.
PICTURES_KEPT = 96


class Texture(Protocol):
    def texture_id(self) -> int: ...


@dataclass(frozen=True, slots=True)
class Place:
    """Where a part of a train is: the cell it is in, how far across and down the picture the
    ground under its middle lies, in art pixels, were the ground level, and how many art pixels
    over that ground it runs."""

    cell: Cell
    x: float
    y: float
    rise: float


@dataclass(frozen=True, slots=True)
class _Standing:
    """One thing that may hide trains: its sprite, where it is drawn from in art pixels, lifted,
    the box it fills round that, how far down the picture it stands, were the ground level, and
    how much further for each art pixel across, as a station's house runs along its track; how
    far across the picture it hides trains at the most, a station along track running up and
    down only what passes to the left of that; and whether it reaches over the track, such as a
    footbridge."""

    sprite: int
    x: float
    y: float
    box: Box
    foot: float
    slope: float
    until: float
    over: bool

    def hides(self, place: Place) -> bool:
        if self.over:
            return place.rise < HIGH
        foot = self.foot + self.slope * (place.x - self.x)
        return foot > place.y + STANDS_BEFORE and place.x < self.until


@dataclass(frozen=True)
class _Shown:
    """The picture of one at one zoom: the texture, where its top left corner lies from the pixel
    it is drawn from and how big it is, in pixels of that zoom's sheet."""

    texture: Texture
    corner: tuple[int, int]
    size: tuple[int, int]


@dataclass(frozen=True)
class _Found:
    """What may hide trains in one scenery, back to front: the place of each in it and the box it
    fills were the ground level, as how far its left, top, right and bottom lie across and down
    the picture; and those that may hide a train in each cell asked of."""

    scenery: Scenery
    index: IntArray
    left: FloatArray
    top: FloatArray
    right: FloatArray
    bottom: FloatArray
    near: dict[Cell, tuple[_Standing, ...]]


class BeforeTrains:
    """What stands before the trains of a world."""

    def __init__(self, world: PixelWorld) -> None:
        self._world = world
        sheet = world.sheet
        count = len(sheet.names)
        # Of each sprite, whether it may hide trains, how its foot runs across the picture, how
        # much further up than where it stands it ends if it stands along track running up and
        # down, and whether it reaches over track.
        # Trains run across an engine shed's turntable, so it hides none.
        self._hiding = sheet.anchors[:, 1] >= HIDES_FROM
        self._hiding[[sheet.index(name) for name in FACILITIES if name in sheet.names]] = False
        self._slope = np.zeros(count)
        self._back = np.zeros(count)
        self._over = np.zeros(count, dtype=bool)
        for name in STATION_OVERS:
            self._over[sheet.index(name)] = is_over(name)
            self._hiding[sheet.index(name)] = is_over(name)
        # What closes a road at a crossing stands low along its track, but is tall enough to show
        # before the wheels of a train.
        for name in sheet.names:
            if name.startswith(CROSSING):
                self._hiding[sheet.index(name)] = True
        for look, way in itertools.product(SIDE_LOOKS, range(6)):
            along = math.radians(side_heading(way) - 90)
            self._slope[sheet.index(side_name(look, way))] = math.tan(along) * TILT
        for look in EVERY_LOOK:
            for line, heading in TURNED_LINES.items():
                index = sheet.index(station_sprite(look, line))
                if heading % 180 == 90:
                    half = max(long for long, _ in REACHES) / CELL_METRES
                    self._back[index] = half * PIXEL_CELL_WIDTH * TILT
                else:
                    self._slope[index] = math.tan(math.radians(heading)) * TILT
        # What there is, for the scenery it was found in: the world puts its scenery up anew
        # whenever something is built, grows or is taken down.
        self._found: _Found | None = None
        self._pictures: OrderedDict[tuple[int, int], _Shown] = OrderedDict()

    def draw_over(
        self,
        draw_list: imgui.ImDrawList,
        part: Box,
        place: Place,
        origin: tuple[int, int],
        scale: float,
        density: int,
    ) -> None:
        """Draws again, over a part of a train just drawn at `place` in the box `part` of the
        screen, what hides it there, back to front."""
        for standing in self._near(place.cell):
            left, top, right, bottom = standing.box
            if (
                origin[0] + right * scale <= part[0]
                or origin[0] + left * scale >= part[2]
                or origin[1] + bottom * scale <= part[1]
                or origin[1] + top * scale >= part[3]
                or not standing.hides(place)
            ):
                continue
            # On the very pixels the map shows it on (PixelWorld._stand_scenery), a texel of its
            # picture for each where a sheet is that fine.
            device = max(1, int(scale * density))
            fine = sheet_for(device)
            shown = self._picture(standing.sprite, fine)
            per = scale / fine
            x = origin[0] + round(standing.x * device) * scale / device + shown.corner[0] * per
            y = origin[1] + round(standing.y * device) * scale / device + shown.corner[1] * per
            width, height = shown.size
            draw_list.push_clip_rect((part[0], part[1]), (part[2], part[3]), True)
            draw_list.add_image(
                imgui.ImTextureRef(shown.texture.texture_id()),
                (x, y),
                (x + width * per, y + height * per),
            )
            draw_list.pop_clip_rect()

    def _near(self, cell: Cell) -> tuple[_Standing, ...]:
        """What may hide a part of a train in a cell, back to front."""
        found = self._all()
        near = found.near.get(cell)
        if near is None:
            grid, projection = self._world.tile_map.grid, self._world.projection
            x, y = (float(v) for v in projection.to_pixels(*grid.center(*cell)))
            here = (found.left < x + SHOWS_ASIDE) & (found.right > x - SHOWS_ASIDE)
            here &= (found.top < y + SHOWS_BELOW) & (found.bottom > y - SHOWS_ABOVE)
            at = found.index[here].tolist()
            near = found.near[cell] = tuple(self._standing(found.scenery, i) for i in at)
        return near

    def _all(self) -> _Found:
        scenery = self._world.scenery
        if self._found is None or self._found.scenery is not scenery:
            hiding = self._hiding[scenery.sprite] & ~scenery.flat & ~scenery.under_track
            index = np.flatnonzero(hiding)
            sprite = scenery.sprite[index]
            anchors, sizes = self._world.sheet.anchors[sprite], self._world.sheet_sizes[sprite]
            left, top = scenery.x[index] - anchors[:, 0], scenery.y[index] - anchors[:, 1]
            right, bottom = left + sizes[:, 0], top + sizes[:, 1]
            self._found = _Found(scenery, index, left, top, right, bottom, {})
        return self._found

    def _standing(self, scenery: Scenery, at: int) -> _Standing:
        sprite = int(scenery.sprite[at])
        x, y = float(scenery.x[at]), float(scenery.y[at])
        drawn = y - float(scenery.lift[at])
        (ax, ay), (width, height) = (
            of[sprite].tolist() for of in (self._world.sheet.anchors, self._world.sheet_sizes)
        )
        box = (x - ax - 1, drawn - ay - 1, x - ax + width + 1, drawn - ay + height + 1)
        back, slope = float(self._back[sprite]), float(self._slope[sprite])
        until = x - EDGE_FROM_TRACK / CELL_METRES * PIXEL_CELL_WIDTH if back else math.inf
        return _Standing(sprite, x, drawn, box, y - back, slope, until, bool(self._over[sprite]))

    def _picture(self, sprite: int, fine: int) -> _Shown:
        key = (sprite, fine)
        kept = self._pictures.get(key)
        if kept is None:
            pixels, (ax, ay) = sprite_pixels(sprite, fine)
            texture = hello_imgui.create_texture_gpu_from_rgba_data(np.ascontiguousarray(pixels))
            size = (pixels.shape[1], pixels.shape[0])
            kept = self._pictures[key] = _Shown(texture, (-int(ax), -int(ay)), size)
            while len(self._pictures) > PICTURES_KEPT:
                self._pictures.popitem(last=False)
        self._pictures.move_to_end(key)
        return kept


def sprite_pixels(sprite: int, fine: int) -> tuple[np.ndarray, np.ndarray]:
    """A sprite's RGBA bytes drawn `fine` pixels to an art pixel, and its anchor: from the sheets
    every map holds, or from a zip of sprites, which unpacks this one alone."""
    if fine not in SHEETS:
        zipped = SpriteSheet.load_bytes(fine)
        return zipped.pixels[sprite], zipped.anchors[sprite]
    sheet = map_sheets()[SHEETS.index(fine)]
    pixels = sheet.pixels[sprite]
    if pixels.dtype != np.uint8:
        pixels = np.rint(pixels * 255).astype(np.uint8)
    return pixels, sheet.anchors[sprite]
