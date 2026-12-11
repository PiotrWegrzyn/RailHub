"""Engines' pictures for the windows, as the map draws them (train_layer.engine_picture), each a
texture kept once made. Making an engine's first one builds its model, which holds up a frame, so in
the browser the page's workers draw the engines the player can buy or runs while the game goes on, one
look at a time, and a window opened then only shrinks them to the sizes it shows; one not drawn yet
is drawn at once."""

import pickle
from collections.abc import Callable, Iterable
from functools import cache

import numpy as np
from imgui_bundle import hello_imgui, imgui
from PIL import Image

from railroads.ui.iso_camera import Vec2
from railroads.ui.pixel.art.painter import Sprite
from railroads.ui.pixel.train_layer import TrainLayer, engine_looks, engine_picture, shown_heading
from railroads.ui.pixel.trains import DRAWN_AT, FinePainter, liveries_of, turned
from railroads.ui.pixel.web_painter import page_workers


class EnginePictures:
    def __init__(self, layer: Callable[[], TrainLayer]) -> None:
        self._layer = layer
        # Each picture by engine, how many times as fine as the sheet it is drawn and its other
        # livery: its texture and its size in the sheet's pixels.
        self._made: dict[tuple[str, int, str | None], tuple[hello_imgui.TextureGpu, Vec2]] = {}
        # The looks asked of the workers so far, and the one they have not drawn yet.
        self._ahead: set[object] = set()
        self._asked: object | None = None

    def get(
        self, engine: str, times: int, livery: str | None = None
    ) -> tuple[imgui.ImTextureRef, Vec2]:
        """An engine as the map draws it, in its own look or one of its other `livery`s, drawn
        `times` times as fine each way with its fine details, and its size in the sheet's
        pixels."""
        kept = self._made.get((engine, times, livery))
        if kept is None:
            layer = self._layer()
            matrix = layer.world.projection.matrix
            pixels = engine_picture(layer.sprites, matrix, engine, times, livery)
            texture = hello_imgui.create_texture_gpu_from_rgba_data(np.ascontiguousarray(pixels))
            kept = (texture, (pixels.shape[1] / times, pixels.shape[0] / times))
            self._made[(engine, times, livery)] = kept
        return imgui.ImTextureRef(kept[0].texture_id()), kept[1]

    def draw_ahead(self, engines: Iterable[str]) -> None:
        """Has a worker, where the page has them, draw the next look of these engines, in all
        their liveries, as large as every picture of them is shrunk from (trains.DRAWINGS), once
        it drew the one before."""
        workers = page_workers()
        if workers is None or not workers.ready:
            return
        matrix = self._layer().world.projection.matrix
        matrix_key = tuple(float(v) for v in matrix.ravel())
        heading = turned(shown_heading(matrix))
        if self._asked is not None:
            key = ("engine picture", self._asked)
            if key not in workers.pages:
                return
            page = workers.pages.pop(key)
            if page is not None:
                pixels, spots = page
                *_, x, y = spots[0]
                drawing = Sprite(Image.fromarray(pixels, "RGBa"), (x, y))
                FinePainter(matrix_key, self._asked, DRAWN_AT).keep(heading, drawing)
            self._asked = None
        for engine in engines:
            for look in _looks(engine):
                if look in self._ahead:
                    continue
                message = pickle.dumps(
                    (matrix_key, look, heading), protocol=pickle.HIGHEST_PROTOCOL
                )
                if workers.ask_page(("engine picture", look), look, message):
                    self._ahead.add(look)
                    self._asked = look
                return


@cache
def _looks(engine: str) -> tuple[object, ...]:
    """Every look an engine's pictures are put together from, in all its liveries."""
    looks = [look for livery, _ in liveries_of(engine) for look in engine_looks(engine, livery)]
    return tuple(dict.fromkeys(looks))
