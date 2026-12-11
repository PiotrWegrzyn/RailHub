"""Engines' pictures for the windows, as the map draws them (train_layer.engine_picture), each a
texture kept once made. Making an engine's first one builds its model, which holds up a frame, so
in the browser the page's workers draw the engines the player can buy or runs while the game goes
on, one look at a time, and a window opened then only shrinks them to the sizes it shows. Those a
window shows before they are drawn go first, a look to each worker, with the engine as small as the
map's sheet holds it, if it does, in their place meanwhile; where no worker draws, one is drawn at
once."""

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
from railroads.ui.pixel.web_painter import Workers, page_workers

# About how big an engine on the sheet is, in pixels: the room left for one nothing shows yet.
ABOUT = (40, 20)


class EnginePictures:
    def __init__(self, layer: Callable[[], TrainLayer]) -> None:
        self._layer = layer
        # Each picture by engine, how many times as fine as the sheet it is drawn and its other
        # livery: its texture and its size in the sheet's pixels.
        self._made: dict[tuple[str, int, str | None], tuple[hello_imgui.TextureGpu, Vec2]] = {}
        # What shows in the place of an engine's picture not drawn yet, by engine and livery.
        self._meanwhile: dict[tuple[str, str | None], tuple[hello_imgui.TextureGpu, Vec2]] = {}
        # The looks workers were asked for and have not drawn yet, those they are done with, and
        # those windows are waiting for.
        self._asked: set[object] = set()
        self._done: set[object] = set()
        self._awaited: dict[object, None] = {}

    def get(
        self, engine: str, times: int, livery: str | None = None
    ) -> tuple[imgui.ImTextureRef, Vec2]:
        """An engine as the map draws it, in its own look or one of its other `livery`s, drawn
        `times` times as fine each way with its fine details, and its size in the sheet's
        pixels."""
        kept = self._made.get((engine, times, livery))
        if kept is None:
            workers = _workers()
            if workers is not None:
                self._take(workers)
            lacking = [look for look in engine_looks(engine, livery) if look not in self._done]
            if workers is not None and lacking:
                self._awaited |= dict.fromkeys(lacking)
                self._ask(workers, self._awaited, len(workers.ready))
                hello_imgui.request_refresh()
                kept = self._in_its_place(engine, livery)
            else:
                kept = self._made[(engine, times, livery)] = self._make(engine, times, livery)
        return imgui.ImTextureRef(kept[0].texture_id()), kept[1]

    def draw_ahead(self, engines: Iterable[str]) -> None:
        """Has a worker, where the page has them, draw the next look of these engines, in all
        their liveries, as large as every picture of them is shrunk from (trains.DRAWINGS), once
        it drew the one before."""
        workers = _workers()
        if workers is None:
            return
        self._take(workers)
        self._ask(workers, (look for engine in engines for look in _looks(engine)), 1)

    def _make(
        self, engine: str, times: int, livery: str | None
    ) -> tuple[hello_imgui.TextureGpu, Vec2]:
        layer = self._layer()
        matrix = layer.world.projection.matrix
        pixels = engine_picture(layer.sprites, matrix, engine, times, livery)
        texture = hello_imgui.create_texture_gpu_from_rgba_data(np.ascontiguousarray(pixels))
        return texture, (pixels.shape[1] / times, pixels.shape[0] / times)

    def _in_its_place(self, engine: str, livery: str | None) -> tuple[hello_imgui.TextureGpu, Vec2]:
        """The engine off the map's sheet, if that holds all of it, else nothing but its room."""
        kept = self._meanwhile.get((engine, livery))
        if kept is None:
            sprites = self._layer().sprites
            if not all(sprites.has(look) for look in engine_looks(engine, livery)):
                return self._nothing()
            kept = self._meanwhile[(engine, livery)] = self._make(engine, 1, livery)
        return kept

    def _nothing(self) -> tuple[hello_imgui.TextureGpu, Vec2]:
        kept = self._meanwhile.get(("", None))
        if kept is None:
            clear = np.zeros((ABOUT[1], ABOUT[0], 4), dtype=np.uint8)
            texture = hello_imgui.create_texture_gpu_from_rgba_data(clear)
            kept = self._meanwhile[("", None)] = (texture, ABOUT)
        return kept

    def _take(self, workers: Workers) -> None:
        """Keeps what workers have drawn of what they were asked for."""
        workers.poll()
        for look in list(self._asked):
            key = ("engine picture", look)
            if key not in workers.pages:
                continue
            page = workers.pages.pop(key)
            if page is not None:
                pixels, spots = page
                *_, x, y = spots[0]
                drawing = Sprite(Image.fromarray(pixels, "RGBa"), (x, y))
                matrix_key, heading = self._facing()
                FinePainter(matrix_key, look, DRAWN_AT).keep(heading, drawing)
            self._asked.discard(look)
            self._awaited.pop(look, None)
            self._done.add(look)

    def _ask(self, workers: Workers, looks: Iterable[object], at_once: int) -> None:
        """Asks workers for those of `looks` they were not asked for, up to `at_once` in all."""
        for look in looks:
            if len(self._asked) >= at_once:
                return
            if look in self._asked or look in self._done:
                continue
            matrix_key, heading = self._facing()
            message = pickle.dumps((matrix_key, look, heading), protocol=pickle.HIGHEST_PROTOCOL)
            if not workers.ask_page(("engine picture", look), look, message):
                return
            self._asked.add(look)

    def _facing(self) -> tuple[tuple[float, ...], int]:
        """The map's projection and which of the headings looks are drawn at pictures show."""
        matrix = self._layer().world.projection.matrix
        return tuple(float(v) for v in matrix.ravel()), turned(shown_heading(matrix))


def _workers() -> Workers | None:
    """The page's workers, if any can draw."""
    workers = page_workers()
    return workers if workers is not None and workers.ready else None


@cache
def _looks(engine: str) -> tuple[object, ...]:
    """Every look an engine's pictures are put together from, in all its liveries."""
    looks = [look for livery, _ in liveries_of(engine) for look in engine_looks(engine, livery)]
    return tuple(dict.fromkeys(looks))
