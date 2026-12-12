"""The pictures of the signals beside the track as the map shows them at each zoom. They are drawn
once, as fine as the map is seen up close, on a sheet of their own (tools/build_signals.py), and
shrunk to the zoom shown, a pixel of the picture to each of the screen, with the light of their
lamps worked out here (lit_glass): a lit glass and the shine round it."""

import json
import math
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Protocol

import numpy as np
import numpy.typing as npt
from imgui_bundle import hello_imgui, imgui
from PIL import Image

from railroads.ui.pixel.sheet import DENSITIES

type Pixels = npt.NDArray[np.uint8]
type Floats = npt.NDArray[np.float32]

SIGNALS_PNG = Path(__file__).parent / "signals.png"
SIGNALS_INDEX = Path(__file__).parent / "signals.json"

# The light of a lamp at danger and at clear.
RED = (1.0, 0.18, 0.11)
GREEN = (0.16, 0.98, 0.50)
# How big a lit glass shows at least, in pixels of the screen each way from its middle, however
# small it is, so far off it can still be told red from green; and how big where nothing else of
# the signals shows.
LEAST_GLASS, LONE_GLASS = 2.3, 2.8
# How far the shine round a lit glass reaches, how strong it is next to it and how fast it falls
# off, in glasses.
SHINE, SHINING, FADING = 3.0, 0.5, 1.05


class Texture(Protocol):
    def texture_id(self) -> int: ...


@dataclass(frozen=True, slots=True)
class Picture:
    """Where a picture lies on its zoom's sheet, and how far right and down of the point it is
    drawn from its corners show, in the sheet's pixels."""

    left: int
    top: int
    right: int
    bottom: int
    first: tuple[float, float]
    last: tuple[float, float]


class SignalSheet:
    """The signals' pictures `fine` pixels to an art pixel, on one texture: their masts and arms,
    unless only the `lamps` are to show, and the light of a lamp whose glass reaches `glass` art
    pixels from its middle."""

    def __init__(self, fine: int, glass: float, lamps: bool) -> None:
        self.fine = fine
        cut = {} if lamps else _shrunk(fine)
        size = LONE_GLASS if lamps else max(LEAST_GLASS, glass * fine)
        for name, colour in (("red", RED), ("green", GREEN)):
            lit = lit_glass(size, colour)
            cut[name] = (lit, (lit.shape[1] // 2, lit.shape[0] // 2))
        sheet, places = _packed(cut)
        height, width = sheet.shape[:2]
        self.pictures = {
            name: Picture(
                left=-ax,
                top=-ay,
                right=w - ax,
                bottom=h - ay,
                first=(x / width, y / height),
                last=((x + w) / width, (y + h) / height),
            )
            for name, (x, y, w, h, ax, ay) in places.items()
        }
        self._texture: Texture = hello_imgui.create_texture_gpu_from_rgba_data(sheet)
        self._ref = imgui.ImTextureRef(self._texture.texture_id())

    def draw(
        self,
        draw_list: imgui.ImDrawList,
        name: str,
        at: tuple[float, float],
        pixel: float,
        colour: int,
    ) -> None:
        """Draws a picture from the point `at` on the screen, `pixel` points to each of its
        pixels."""
        shown = self.pictures[name]
        x, y = at
        draw_list.add_image(
            self._ref,
            (x + shown.left * pixel, y + shown.top * pixel),
            (x + shown.right * pixel, y + shown.bottom * pixel),
            shown.first,
            shown.last,
            colour,
        )


def fine_for(device: int) -> int:
    """How fine the signals are shown where an art pixel covers `device` pixels of the screen: as
    many, or the most that blow up evenly to it."""
    return max(fine for fine in DENSITIES if device % fine == 0)


def lit_glass(size: float, colour: tuple[float, float, float]) -> Pixels:
    """A lit glass `size` pixels from its middle to its edge: near white in the middle, where the
    lamp burns behind it, and its colour shining round it."""
    reach = math.ceil(size * SHINE) + 1
    down, across = np.mgrid[-reach : reach + 1, -reach : reach + 1]
    off = np.hypot(across, down) / size
    glass = np.clip((1 - off) * size + 0.5, 0, 1)
    shine = SHINING * np.exp(-((np.maximum(off - 0.6, 0) / FADING) ** 2))
    shine *= np.clip((SHINE - off) / 0.8, 0, 1)
    burning = 0.75 * np.clip(1 - off / 0.75, 0, 1)[..., None] ** 1.2
    shown = np.array(colour)[None, None] * (1 - burning) + burning
    out = np.dstack([shown, np.maximum(glass, shine)])
    return np.rint(np.clip(out, 0, 1) * 255).astype(np.uint8)


type Cut = dict[str, tuple[Pixels, tuple[int, int]]]


@cache
def _sheet() -> tuple[Pixels, dict[str, list[int]]]:
    with Image.open(SIGNALS_PNG) as sheet:
        return np.asarray(sheet.convert("RGBA")), json.loads(SIGNALS_INDEX.read_text())


def _shrunk(fine: int) -> Cut:
    """Each picture on the sheet averaged down to `fine` pixels an art pixel, with the point it is
    drawn from on a corner of its pixels."""
    sheet, places = _sheet()
    times = DENSITIES[-1] // fine
    cut: Cut = {}
    for name, (x, y, w, h, ax, ay) in places.items():
        pixels = sheet[y : y + h, x : x + w]
        if times > 1:
            before = (-ay % times, -ax % times)
            around = [(n, -(size + n) % times) for n, size in zip(before, (h, w), strict=True)]
            padded = np.pad(pixels, (*around, (0, 0)))
            pixels = averaged(padded, times)
            ax, ay = (ax + before[1]) // times, (ay + before[0]) // times
        cut[name] = (pixels, (ax, ay))
    return cut


def averaged(pixels: Pixels, times: int) -> Pixels:
    """A picture `times` smaller each way, each pixel the average of those it stands for."""
    height, width = pixels.shape[0] // times, pixels.shape[1] // times
    solid = pixels.astype(np.float32) / 255
    solid[..., :3] *= solid[..., 3:]
    small = solid.reshape(height, times, width, times, 4).mean(axis=(1, 3))
    small[..., :3] /= np.maximum(small[..., 3:], 1e-6)
    return np.rint(np.clip(small, 0, 1) * 255).astype(np.uint8)


def _packed(cut: Cut) -> tuple[Pixels, dict[str, tuple[int, int, int, int, int, int]]]:
    """Pictures laid out on one sheet, a pixel apart, and where each lies on it."""
    area = sum((p.shape[0] + 1) * (p.shape[1] + 1) for p, _ in cut.values())
    wide = max(max(p.shape[1] for p, _ in cut.values()), math.ceil(math.sqrt(area * 1.1)))
    places = {}
    x = y = row = 0
    for name in sorted(cut, key=lambda name: -cut[name][0].shape[0]):
        pixels, anchor = cut[name]
        height, width = pixels.shape[:2]
        if x + width > wide:
            x, y, row = 0, y + row + 1, 0
        places[name] = (x, y, width, height, *anchor)
        x, row = x + width + 1, max(row, height)
    sheet = np.zeros((y + row, wide, 4), dtype=np.uint8)
    for name, (left, top, width, height, *_) in places.items():
        sheet[top : top + height, left : left + width] = cut[name][0]
    return sheet, places
