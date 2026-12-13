"""Small pictures of buildings for windows and cards: each kind as the map draws it, in the first of
its looks, shrunk from its sprite to just the pixels it covers on the screen."""

import numpy as np
import numpy.typing as npt
from imgui_bundle import hello_imgui, imgui
from PIL import Image

from railroads.sim.constructions import BuildingKind
from railroads.ui.pixel.layer import blown_up_texture
from railroads.ui.pixel.scenery import pictures_of
from railroads.ui.pixel.sheet import ByteSheet, SpriteSheet, drawn_densities, map_sheets

type Size = tuple[float, float]

# How opaque a sprite's pixel must be to count towards how big it is, so faint shadows and smoke
# don't shrink the building.
SOLID = 0.35


class BuildingPictures:
    """The pictures made so far, each kept as a texture."""

    def __init__(self) -> None:
        # Each picture by kind and the box it fits, in points: its texture, its size in points and
        # the sheet it was shrunk from, or 0 if a finer one would add nothing.
        self._made: dict[
            tuple[BuildingKind, Size], tuple[hello_imgui.TextureGpu, Size, int]
        ] = {}

    def get(self, kind: BuildingKind, box: Size) -> tuple[imgui.ImTextureRef, Size]:
        """A building of the kind shrunk to fit `box`, and its size, in points. It is made again
        once a finer sheet comes, where it needs one (sheet.drawn_densities)."""
        made = self._made.get((kind, box))
        if made is None or (made[2] and made[2] != drawn_densities()[-1]):
            pixels, coarse = building_thumb(kind, box, _screen_density())
            density = _screen_density()
            size = (pixels.shape[1] / density, pixels.shape[0] / density)
            made = self._made[(kind, box)] = (blown_up_texture(pixels, 1), size, coarse)
        return imgui.ImTextureRef(made[0].texture_id()), made[1]


def _screen_density() -> int:
    return max(1, round(imgui.get_io().display_framebuffer_scale.x))


def _sheet(resolution: int) -> ByteSheet:
    return map_sheets()[2] if resolution == 4 else SpriteSheet.load_bytes(resolution)


def building_thumb(
    kind: BuildingKind, box: Size, density: int
) -> tuple[npt.NDArray[np.uint8], int]:
    """A building of the kind as RGBA bytes fitting `box` points of `density` pixels each, from
    the coarsest sheet here fine enough for it; and the finest here if none is, else 0."""
    sprite = pictures_of(map_sheets()[0], kind)[0]
    room = (box[0] * density, box[1] * density)
    finer = [resolution for resolution in drawn_densities() if resolution >= 4]
    for resolution in finer:
        pixels = _solid_part(_sheet(resolution).pixels[sprite])
        scale = min(room[0] / pixels.shape[1], room[1] / pixels.shape[0])
        if scale <= 1:
            break
    size = (max(1, round(pixels.shape[1] * scale)), max(1, round(pixels.shape[0] * scale)))
    # Shrunk with its colours weighed by how opaque they are, so no dark rim comes round it.
    small = Image.fromarray(pixels).convert("RGBa").resize(size, Image.Resampling.LANCZOS)
    return np.asarray(small.convert("RGBA")), finer[-1] if scale > 1 else 0


def _solid_part(pixels: npt.NDArray[np.uint8]) -> npt.NDArray[np.uint8]:
    """The sprite cut to what it shows."""
    solid = pixels[..., 3] > SOLID * 255
    rows, cols = np.flatnonzero(solid.any(axis=1)), np.flatnonzero(solid.any(axis=0))
    return np.ascontiguousarray(pixels[rows[0] : rows[-1] + 1, cols[0] : cols[-1] + 1])
