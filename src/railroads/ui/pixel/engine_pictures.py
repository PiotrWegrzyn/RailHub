"""Engines' pictures for the windows, as the map draws them (train_layer.engine_picture), each a
texture kept once made. Making one builds its engine's model, which holds up a frame, so in the
browser the page's workers draw the engines the player can buy or runs while the game goes on, one
look at a time, and a window opened then finds them drawn; one not drawn yet is drawn at once."""

import pickle
from collections.abc import Callable, Iterable

import numpy as np
from imgui_bundle import hello_imgui, imgui

from railroads.ui.iso_camera import Vec2
from railroads.ui.pixel.train_layer import (
    PAGE_WIDTH,
    DrawnLook,
    TrainLayer,
    engine_looks,
    engine_picture,
    shown_heading,
)
from railroads.ui.pixel.trains import turned
from railroads.ui.pixel.web_painter import page_workers


class EnginePictures:
    def __init__(self, layer: Callable[[], TrainLayer]) -> None:
        self._layer = layer
        # Each picture by engine, how many times as fine as the sheet it is drawn and its other
        # livery: its texture and its size in the sheet's pixels.
        self._made: dict[tuple[str, int, str | None], tuple[hello_imgui.TextureGpu, Vec2]] = {}
        # The looks workers drew, by look and how many times as fine as the sheet, None for one
        # they could not, and the one asked of them now.
        self._drawn: dict[tuple[object, int], DrawnLook | None] = {}
        self._asked: tuple[object, int] | None = None

    def get(
        self, engine: str, times: int, livery: str | None = None
    ) -> tuple[imgui.ImTextureRef, Vec2]:
        """An engine as the map draws it, in its own look or one of its other `livery`s, drawn
        `times` times as fine each way with its fine details, and its size in the sheet's
        pixels."""
        kept = self._made.get((engine, times, livery))
        if kept is None:
            layer = self._layer()
            drawn = {
                look: found
                for look in engine_looks(engine, livery)
                if (found := self._drawn.get((look, times))) is not None
            }
            matrix = layer.world.projection.matrix
            pixels = engine_picture(layer.sprites, matrix, engine, times, livery, drawn)
            texture = hello_imgui.create_texture_gpu_from_rgba_data(np.ascontiguousarray(pixels))
            kept = (texture, (pixels.shape[1] / times, pixels.shape[0] / times))
            self._made[(engine, times, livery)] = kept
        return imgui.ImTextureRef(kept[0].texture_id()), kept[1]

    def draw_ahead(self, engines: Iterable[str], times: int) -> None:
        """Has a worker, where the page has them, draw the next look these engines' pictures
        `times` as fine as the sheet want, once it drew the one before."""
        workers = page_workers()
        if workers is None or not workers.ready:
            return
        matrix = self._layer().world.projection.matrix
        if self._asked is not None:
            key = ("engine picture", *self._asked)
            if key not in workers.pages:
                return
            page = workers.pages.pop(key)
            self._drawn[self._asked] = None
            if page is not None:
                pixels, spots = page
                x, y, w, h, *anchor = spots[turned(shown_heading(matrix))]
                self._drawn[self._asked] = (pixels[y : y + h, x : x + w].copy(), tuple(anchor))
            self._asked = None
        for engine in engines:
            if (engine, times, None) in self._made:
                continue
            for look in engine_looks(engine):
                if (look, times) in self._drawn:
                    continue
                asked = (
                    tuple(float(v) for v in matrix.ravel()),
                    look,
                    times,
                    PAGE_WIDTH * times,
                    0.0,
                )
                message = pickle.dumps(asked, protocol=pickle.HIGHEST_PROTOCOL)
                if workers.ask_page(("engine picture", look, times), message):
                    self._asked = (look, times)
                return
