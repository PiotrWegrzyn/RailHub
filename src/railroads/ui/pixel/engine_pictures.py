"""Engines' pictures for the windows, as the map draws them (train_layer.engine_picture), each a
texture kept once made. Making one builds its engine's model, which holds up a frame, so in the
browser the page's workers draw the engines the player can buy or runs while the game goes on, in
every livery, one look at a time, and a window opened then finds them drawn. One a window wants
sooner, or finer, goes first, the engine's picture nearest it showing meanwhile; with no worker or
nothing to show meanwhile it is drawn at once."""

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
from railroads.ui.pixel.trains import liveries_of, turned
from railroads.ui.pixel.web_painter import Workers, page_workers

# An engine, how many times as fine as the sheet it is drawn and its other livery.
type _Wanted = tuple[str, int, str | None]


class EnginePictures:
    def __init__(self, layer: Callable[[], TrainLayer]) -> None:
        self._layer = layer
        # Each picture's texture and its size in the sheet's pixels.
        self._made: dict[_Wanted, tuple[hello_imgui.TextureGpu, Vec2]] = {}
        # The looks workers drew, by look and how many times as fine as the sheet, None for one
        # they could not, and the one asked of them now.
        self._drawn: dict[tuple[object, int], DrawnLook | None] = {}
        self._asked: tuple[object, int] | None = None
        # The pictures windows are showing others for, until workers have drawn their looks.
        self._awaited: dict[_Wanted, None] = {}

    def get(
        self, engine: str, times: int, livery: str | None = None
    ) -> tuple[imgui.ImTextureRef, Vec2]:
        """An engine as the map draws it, in its own look or one of its other `livery`s, drawn
        `times` times as fine each way with its fine details, and its size in the sheet's
        pixels."""
        wanted = (engine, times, livery)
        kept = self._made.get(wanted)
        if kept is None:
            kept = self._meanwhile(wanted) or self._make(wanted)
        return imgui.ImTextureRef(kept[0].texture_id()), kept[1]

    def draw_ahead(self, engines: Iterable[str], times: int) -> None:
        """Has a worker, where the page has them, draw the next look these engines' pictures
        `times` as fine as the sheet want, once it drew the one before."""
        workers = _workers()
        if workers is None or not self._answered(workers):
            return
        liveries = (
            (engine, times, livery) for engine in engines for livery, _ in liveries_of(engine)
        )
        for wanted in (*self._awaited, *liveries):
            if wanted not in self._made and self._ask(workers, wanted):
                return

    def _make(self, wanted: _Wanted) -> tuple[hello_imgui.TextureGpu, Vec2]:
        """Puts a picture together from its looks, drawing those no worker drew."""
        engine, times, livery = wanted
        layer = self._layer()
        drawn = {
            look: found
            for look in engine_looks(engine, livery)
            if (found := self._drawn.get((look, times))) is not None
        }
        matrix = layer.world.projection.matrix
        pixels = engine_picture(layer.sprites, matrix, engine, times, livery, drawn)
        texture = hello_imgui.create_texture_gpu_from_rgba_data(np.ascontiguousarray(pixels))
        made = (texture, (pixels.shape[1] / times, pixels.shape[0] / times))
        self._made[wanted] = made
        self._awaited.pop(wanted, None)
        return made

    def _meanwhile(self, wanted: _Wanted) -> tuple[hello_imgui.TextureGpu, Vec2] | None:
        """The engine's picture made already that is nearest one whose looks a worker is still to
        draw: of the same livery if there is one, the finest. None if its looks are drawn, or
        there is none or no worker."""
        workers = _workers()
        if workers is None:
            return None
        engine, times, livery = wanted
        if all((look, times) in self._drawn for look in engine_looks(engine, livery)):
            return None
        near = [key for key in self._made if key[0] == engine]
        if not near:
            return None
        self._awaited[wanted] = None
        if self._answered(workers):
            self._ask(workers, next(iter(self._awaited)))
        return self._made[max(near, key=lambda key: (key[2] == livery, key[1]))]

    def _answered(self, workers: Workers) -> bool:
        """Whether no look is being drawn, taking the one asked for if it is done."""
        if self._asked is None:
            return True
        key = ("engine picture", *self._asked)
        if key not in workers.pages:
            return False
        page = workers.pages.pop(key)
        self._drawn[self._asked] = None
        if page is not None:
            pixels, spots = page
            heading = turned(shown_heading(self._layer().world.projection.matrix))
            x, y, w, h, *anchor = spots[heading]
            self._drawn[self._asked] = (pixels[y : y + h, x : x + w].copy(), tuple(anchor))
        self._asked = None
        return True

    def _ask(self, workers: Workers, wanted: _Wanted) -> bool:
        """Asks a worker for the first look of a picture not drawn yet; whether there was one."""
        engine, times, livery = wanted
        for look in engine_looks(engine, livery):
            if (look, times) in self._drawn:
                continue
            matrix = self._layer().world.projection.matrix
            asked = (tuple(float(v) for v in matrix.ravel()), look, times, PAGE_WIDTH * times)
            message = pickle.dumps(asked, protocol=pickle.HIGHEST_PROTOCOL)
            if workers.ask_page(("engine picture", look, times), message):
                self._asked = (look, times)
            return True
        return False


def _workers() -> Workers | None:
    """The page's workers, if any can draw."""
    workers = page_workers()
    return workers if workers is not None and workers.ready else None
