"""What stations reach over their track with, such as a footbridge, shown over the trains passing
under it. The map stands it with everything else (railroads.ui.pixel.scenery), and trains are
drawn over all of that (railroads.ui.pixel.train_layer), so it is drawn once more over each part
of a train it stands in front of."""

from dataclasses import dataclass
from typing import Protocol

import numpy as np
from imgui_bundle import hello_imgui, imgui

from railroads.ui.pixel.art.stations import STATION_OVERS, is_over
from railroads.ui.pixel.scenery import Scenery
from railroads.ui.pixel.sheet import SHEETS, SpriteSheet, map_sheets
from railroads.ui.pixel.stand_shader import sheet_for
from railroads.ui.pixel.world import PixelWorld

type Box = tuple[float, float, float, float]

# The most pictures kept as textures at once: every footbridge in sight at the zooms looked at
# lately shows from a few of them.
PICTURES_KEPT = 48


class Texture(Protocol):
    def texture_id(self) -> int: ...


@dataclass(frozen=True)
class _Over:
    """One thing reaching over a station's track: its sprite, where it is drawn from in art
    pixels, lifted, and the box it fills round that."""

    sprite: int
    x: float
    y: float
    box: Box


@dataclass(frozen=True)
class _Shown:
    """Its picture at one zoom: the texture, where its top left corner lies from the pixel it is
    drawn from and how big it is, in pixels of that zoom's sheet."""

    texture: Texture
    corner: tuple[int, int]
    size: tuple[int, int]


class StationOvers:
    """What reaches over the track of the stations of a world."""

    def __init__(self, world: PixelWorld) -> None:
        self._world = world
        # What there is, for the scenery it was found in: the world puts its scenery up anew
        # whenever a station is built, raised or taken down.
        self._found: tuple[Scenery | None, tuple[_Over, ...]] = (None, ())
        self._pictures: dict[tuple[int, int], _Shown] = {}

    def draw_over(
        self,
        draw_list: imgui.ImDrawList,
        part: Box,
        origin: tuple[int, int],
        scale: float,
        density: int,
    ) -> None:
        """Draws again, over a part of a train just drawn in the box `part` of the screen, what
        reaches over it."""
        for over in self._all():
            left, top, right, bottom = over.box
            if (
                origin[0] + right * scale <= part[0]
                or origin[0] + left * scale >= part[2]
                or origin[1] + bottom * scale <= part[1]
                or origin[1] + top * scale >= part[3]
            ):
                continue
            # On the very pixels the map shows it on (Scenery.corners), a texel of its picture
            # for each where a sheet is that fine.
            device = max(1, int(scale * density))
            fine = sheet_for(device)
            shown = self._picture(over.sprite, fine)
            per = scale / fine
            x = origin[0] + round(over.x * device) * scale / device + shown.corner[0] * per
            y = origin[1] + round(over.y * device) * scale / device + shown.corner[1] * per
            width, height = shown.size
            draw_list.push_clip_rect((part[0], part[1]), (part[2], part[3]), True)
            draw_list.add_image(
                imgui.ImTextureRef(shown.texture.texture_id()),
                (x, y),
                (x + width * per, y + height * per),
            )
            draw_list.pop_clip_rect()

    def _all(self) -> tuple[_Over, ...]:
        scenery = self._world.scenery
        if self._found[0] is not scenery:
            self._found = (scenery, tuple(self._find(scenery)))
        return self._found[1]

    def _find(self, scenery: Scenery) -> list[_Over]:
        sheet = self._world.sheet
        wanted = [sheet.index(name) for name in STATION_OVERS if is_over(name)]
        found = []
        for at in np.flatnonzero(np.isin(scenery.sprite, wanted)).tolist():
            sprite = int(scenery.sprite[at])
            x = float(scenery.x[at] + scenery.off_x[at])
            y = float(scenery.y[at] - scenery.lift[at] + scenery.off_y[at])
            (ax, ay), (height, width) = sheet.anchors[sprite], sheet.pixels[sprite].shape[:2]
            box = (x - ax - 1, y - ay - 1, x - ax + width + 1, y - ay + height + 1)
            found.append(_Over(sprite, x, y, box))
        return found

    def _picture(self, sprite: int, fine: int) -> _Shown:
        key = (sprite, fine)
        kept = self._pictures.get(key)
        if kept is None:
            if len(self._pictures) >= PICTURES_KEPT:
                self._pictures.clear()
            pixels, (ax, ay) = _pixels(sprite, fine)
            texture = hello_imgui.create_texture_gpu_from_rgba_data(np.ascontiguousarray(pixels))
            size = (pixels.shape[1], pixels.shape[0])
            kept = self._pictures[key] = _Shown(texture, (-int(ax), -int(ay)), size)
        return kept


def _pixels(sprite: int, fine: int) -> tuple[np.ndarray, np.ndarray]:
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
