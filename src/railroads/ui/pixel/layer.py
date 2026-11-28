"""Shows the pixel art on screen: chunks are drawn as the view reaches them and kept as textures
blown up to the zoom's pixel scale. Where each art pixel covers an even number of screen pixels the
chunks are drawn finer (PixelWorld.render), so buildings, trees and track keep thin lines instead of
growing blocky.

Chunks are drawn away from the frames (railroads.ui.pixel.chunk_painter); until a chunk is ready, the
ground drawn beneath shows where it is missing, and a chunk that changed keeps its old texture.

Where the ground shader runs, the graphics card makes every chunk's texture itself, at the size
it shows on screen (railroads.ui.pixel.stand_shader): what lies on the ground, the shade of
trees, fields, yards and woods, and everything standing on it and the track, so a sprite pixel
is a screen pixel at every zoom. Only the track is laid out away from the frames, as triangles; a
chunk with no track near is made as soon as it shows.

Chunks where hills or mountains rise show first as they are quickly drawn, over the ground the
graphics card raises where it can, then are drawn again whole with the heights, lift and colours of
their raised ground at the full resolution, and the finer drawing takes their place once it is
ready; where the graphics card stands what stands on them, the CPU draws only that ground again.

In a browser, where threads cannot start, the page's web workers draw the chunks instead
(railroads.ui.pixel.web_painter), several at once, and frames carry on meanwhile as with a thread.
Until a worker is ready, or if none can be, one chunk is drawn on each frame. Then, when the
ground shader shows the ground beneath, chunks wait until the view and the mouse have stood still
for a moment, so moving the map or the mouse doesn't stall on drawing them. Raised chunks are not
drawn again finely in a browser: on a frame that would stall it for a third of a second, and
workers draw them as the frames do, so the map looks the same whichever draws it and the workers
are soon free for the next view.

Chunks nearest the middle of the view are asked for and turned into textures first, so the view
fills in from the middle out."""

import time
from collections import OrderedDict
from typing import Protocol

import numpy as np
from imgui_bundle import hello_imgui, imgui

from railroads.ui.iso_camera import IsoCamera, Vec2
from railroads.ui.pixel.chunk_painter import Painter
from railroads.ui.pixel.copies import GROUND, TRACK, ChunkJob
from railroads.ui.pixel.projection import CHUNK, ChunkPlacement, Rgba
from railroads.ui.pixel.scenery import Scenery
from railroads.ui.pixel.sheet import FINE, drawn_densities
from railroads.ui.pixel.stand_shader import sheet_for
from railroads.ui.pixel.track_art import no_track
from railroads.ui.pixel.web_painter import WorkerPainter, page_workers
from railroads.ui.pixel.world import CLOSE, PixelWorld
from railroads.ui.workers import threads_start

# Time a frame may spend turning drawn chunks into textures; at least one is always made.
UPLOAD_BUDGET_S = 0.006
# Most chunks drawn while a game loads, enough to fill a large window.
PREPARED_CHUNKS = 48
# How long the view must stand still before chunks are drawn on frames, where they wait for it.
SETTLE_S = 0.3
# Most bytes of drawn chunks kept in memory; a fine chunk takes four times a plain one's.
CHUNK_BUDGET = 128 * 1024 * 1024
# Most bytes of chunk textures kept on the graphics card; the least recently shown go first.
TEXTURE_BUDGET = 512 * 1024 * 1024
# From how many screen points per art pixel the view is close: chunks are drawn CLOSE times finer,
# so the ground, fields and woods keep their texture fine (PixelWorld.render).
CLOSE_FROM = 4

type ChunkKey = tuple[int, int]


class Texture(Protocol):
    """A chunk's texture: one hello_imgui made, or one the graphics card made."""

    def texture_id(self) -> int: ...


class Stand(Protocol):
    """What makes a chunk's texture on the graphics card (StandShader.stand)."""

    def __call__(
        self,
        chunk: ChunkKey,
        scale: int,
        k: int,
        scenery: Scenery,
        track: Rgba,
        ground: Rgba | None = None,
    ) -> Texture: ...


def resolution_for(screen_pixels: int, resolutions: tuple[int, ...]) -> int:
    """The finest resolution a chunk can be drawn at that blows up evenly to `screen_pixels`
    for every art pixel."""
    return max(r for r in resolutions if screen_pixels % r == 0)


def chunk_resolution(pixel_scale: int, density: int, resolutions: tuple[int, ...]) -> int:
    """The resolution chunks are drawn at for a view `pixel_scale` screen points per art pixel on
    a screen `density` pixels per point: CLOSE when the view is close and that blows up evenly,
    otherwise the finest of `resolutions` that does."""
    screen_pixels = pixel_scale * density
    if pixel_scale >= CLOSE_FROM and screen_pixels % CLOSE == 0:
        return CLOSE
    return resolution_for(screen_pixels, resolutions)


def painter_for(world: PixelWorld, threads: bool | None = None) -> Painter | WorkerPainter:
    """A painter of its own thread where threads can start; otherwise the page's web workers,
    if it started any, or else the frames."""
    if threads is None:
        threads = threads_start()
        workers = None if threads else page_workers()
        if workers is not None:
            return WorkerPainter(world, workers)
    return Painter(threads)


class PixelLayer:
    def __init__(self, world: PixelWorld, threads: bool | None = None) -> None:
        self.world = world
        # Drawn chunks by where they are and the resolution they were drawn at.
        self._chunks: OrderedDict[tuple[int, int, int], Rgba] = OrderedDict()
        self._textures: OrderedDict[tuple[int, int, int], Texture] = OrderedDict()
        self._stale: set[tuple[int, int, int]] = set()
        self._painter = painter_for(world, threads)
        # Whether raised chunks are drawn again finely, which only a thread does.
        self._refines = isinstance(self._painter, Painter) and self._painter.threaded
        # Chunks drawn finely, and how many times each chunk has been refreshed, so a drawing
        # asked for before a refresh is thrown away.
        self._refined: set[tuple[int, int, int]] = set()
        self._refreshes: dict[ChunkKey, int] = {}
        # Whether hills or mountains rise in each chunk, which never changes.
        self._rises: dict[ChunkKey, bool] = {}
        self._view: tuple | None = None
        self._still_since = 0.0
        # Whether the graphics card draws and raises the ground beneath, so chunks are drawn
        # without theirs.
        self.over_ground = False
        # What makes chunks' textures on the graphics card, where it does (StandShader.stand):
        # then what is kept of each chunk is the track over it, as shapes, by where it is and
        # the scale it shows at, and its raised ground drawn finely, by the resolution it was
        # drawn at.
        self.stand: Stand | None = None
        self._tracks: OrderedDict[tuple[int, int, int], Rgba] = OrderedDict()
        self._grounds: dict[tuple[int, int, int], Rgba] = {}
        # The sheets of sprites here when chunks were last stood (sheet.drawn_densities).
        self._densities = drawn_densities()

    def refresh(self, chunks: set[ChunkKey]) -> None:
        """Draws these chunks again next time they show, keeping their old textures on screen
        until then."""
        for kept in (self._chunks, self._tracks, self._grounds):
            for key in [key for key in kept if key[:2] in chunks]:
                del kept[key]
        self._stale |= {key for key in self._textures if key[:2] in chunks}
        for chunk in chunks:
            self._refreshes[chunk] = self._refreshes.get(chunk, 0) + 1
        self._refined = {key for key in self._refined if key[:2] not in chunks}

    def restand(self, densities: tuple[int, ...]) -> None:
        """Stands the chunks again, keeping their old textures on screen until then, whose sprites
        come from another sheet now that the sheets `densities` are here."""
        if self.stand is not None and densities != self._densities:
            before = self._densities
            self._stale |= {
                key
                for key in self._textures
                if sheet_for(key[2], before) != sheet_for(key[2], densities)
            }
        self._densities = densities

    def catch_up(self) -> None:
        """Tells copies of the world painting elsewhere, as web workers do, what changed in it,
        so the next frame that asks for chunks needn't; nothing to do for a thread or the
        frames, which paint the world itself."""
        if isinstance(self._painter, WorkerPainter):
            self._painter.catch_up()

    def take_drawn(self) -> set[ChunkKey]:
        """Keeps the chunks the painter has finished, unless they changed since they were asked
        for; returns them."""
        taken: set[ChunkKey] = set()
        for (fine, drawn, refreshes, what), pixels, error in self._painter.finished():
            chunk = drawn[:2]
            if error is not None or refreshes != self._refreshes.get(chunk, 0):
                continue
            kept = self._tracks if what == TRACK else self._chunks
            if fine:
                self._refined.add(drawn)
                self._stale |= {key for key in self._textures if key[:2] == chunk}
                if what == GROUND:
                    kept = self._grounds
            elif drawn in kept:
                continue
            kept[drawn] = pixels
            taken.add(chunk)
        for kept in (self._chunks, self._tracks):
            while len(kept) > 1 and self._chunk_bytes() > CHUNK_BUDGET:
                # A chunk drawn finely and let go is drawn quickly when it shows again, and so
                # is drawn finely again too.
                dropped = kept.popitem(last=False)[0]
                self._refined.discard(dropped)
                self._grounds.pop(dropped, None)
        return taken

    def draw(
        self,
        draw_list: imgui.ImDrawList,
        camera: IsoCamera,
        center: Vec2,
        clip: tuple[Vec2, Vec2],
        ground_below: bool = False,
    ) -> bool:
        """Draws the chunks on screen; returns whether all of them were ready. With
        `ground_below`, the ground already shows where a chunk is missing."""
        self.restand(drawn_densities())
        placement = self._placement(camera, center, clip)
        density = max(1, round(imgui.get_io().display_framebuffer_scale.x))
        scale = placement.scale * density
        resolution = chunk_resolution(placement.scale, density, self.world.resolutions)
        self.take_drawn()
        now = time.perf_counter()
        io = imgui.get_io()
        pointer = (io.mouse_pos.x, io.mouse_pos.y, io.mouse_wheel, *io.mouse_down)
        waiting = ground_below and self._moved(camera, now, pointer)
        uploaded = False
        complete = True
        shown: set[int] = set()
        for chunk in middle_out(placement, center):
            key = (*chunk, scale)
            fine = self._resolution_of(chunk, resolution)
            drawn = key if self.stand is not None else (*chunk, fine)
            kept = self._kept()
            texture = self._textures.get(key)
            if texture is None or key in self._stale:
                late = uploaded and time.perf_counter() - now > UPLOAD_BUDGET_S
                if drawn not in kept:
                    self._ask(drawn, now)
                if drawn in kept and not late:
                    texture = self._upload(chunk, scale, fine)
                    self._stale.discard(key)
                    uploaded = True
                else:
                    complete = False
                if texture is None:
                    texture = self._shown_before(chunk)
                if texture is None:
                    continue
            self._refine((*chunk, fine), now, drawn)
            if key in self._textures:
                self._textures.move_to_end(key)
            top_left, bottom_right = placement.screen_rect(chunk)
            draw_list.add_image(imgui.ImTextureRef(texture.texture_id()), top_left, bottom_right)
            shown.add(id(texture))
        self._let_go(shown)
        if not self._painter.threaded and not waiting:
            self._painter.work_once(now)
        return complete and not self._painter.waiting()

    def _let_go(self, shown: set[int]) -> None:
        """Lets go of the textures shown longest ago while they take more than TEXTURE_BUDGET,
        but never one shown on this frame (`shown`, by id): up close a chunk's texture is so big
        that those on screen alone can take more than the budget, and letting one go would only
        make it again on the next frame, and the next."""
        for key in list(self._textures):
            if len(self._textures) <= 1 or self._texture_bytes() <= TEXTURE_BUDGET:
                return
            if id(self._textures[key]) not in shown:
                del self._textures[key]
                self._stale.discard(key)

    def prepare(
        self,
        camera: IsoCamera,
        center: Vec2,
        clip: tuple[Vec2, Vec2],
        density: int,
        standing: bool = False,
    ) -> None:
        """Draws the chunks this view would show, at most PREPARED_CHUNKS of them, on the calling
        thread, so they are ready for the first frame; for a game being loaded. With `standing`,
        as where the graphics card will make chunks' textures (`stand`), it lays out only
        their track."""
        placement = self._placement(camera, center, clip)
        resolution = chunk_resolution(placement.scale, density, self.world.resolutions)
        scale = placement.scale * density
        for chunk in placement.chunks[:PREPARED_CHUNKS]:
            if standing or self.stand is not None:
                drawn = (*chunk, scale)
                if drawn not in self._tracks:
                    self._tracks[drawn] = self.world.track_shapes(*chunk, scale)
                continue
            drawn = (*chunk, self._resolution_of(chunk, resolution))
            if drawn not in self._chunks:
                self._chunks[drawn] = self.world.render(*drawn)

    def _resolution_of(self, chunk: ChunkKey, resolution: int) -> int:
        """The resolution a chunk is drawn at in a view drawing chunks at `resolution`: in a close
        view, where hills or mountains rise, no finer than FINE, whose raised ground is several
        times quicker to draw and blown up looks as smooth."""
        if resolution != CLOSE:
            return resolution
        rises = self._rises.get(chunk)
        if rises is None:
            rises = self._rises[chunk] = self.world.rises(*chunk)
        return FINE if rises else resolution

    def _shown_before(self, chunk: ChunkKey) -> Texture | None:
        """The texture a chunk was last shown with at another zoom, to show stretched until it
        is drawn for this one, rather than the bare ground beneath."""
        for key in reversed(self._textures):
            if key[:2] == chunk:
                return self._textures[key]
        return None

    def _placement(
        self, camera: IsoCamera, center: Vec2, clip: tuple[Vec2, Vec2]
    ) -> ChunkPlacement:
        """Where the chunks lie on screen in this view."""
        camera_pixel = self.world.projection.to_pixels(camera.center_x, camera.center_y)
        return ChunkPlacement.of(
            self.world.projection,
            (float(camera_pixel[0]), float(camera_pixel[1])),
            camera.pixel_scale,
            center,
            clip,
        )

    def _moved(self, camera: IsoCamera, now: float, pointer: tuple = ()) -> bool:
        """Whether chunks drawn on frames must wait because the view or the mouse (`pointer`:
        where it is and what it presses) moved a moment ago."""
        view = (camera.center_x, camera.center_y, camera.pixel_scale, *pointer)
        if view != self._view:
            self._view = view
            self._still_since = now
        return not self._painter.threaded and now - self._still_since < SETTLE_S

    def _ask(self, drawn: tuple[int, int, int], now: float) -> None:
        """Asks for a chunk to be drawn: its picture, or where the graphics card makes its
        texture, the track over it, which a chunk with no track near has at once."""
        if drawn in self._kept():
            return
        refreshes = self._refreshes.get(drawn[:2], 0)
        if self.stand is None:
            work = ChunkJob(self.world, *drawn, over_ground=self.over_ground)
        elif not self.world.track_near(*drawn[:2]):
            self._tracks[drawn] = no_track()
            return
        else:
            work = ChunkJob(self.world, *drawn, what=TRACK)
        self._painter.want((False, drawn, refreshes, work.what), work, True, now)

    def _kept(self) -> OrderedDict[tuple[int, int, int], Rgba]:
        """What is kept of each chunk to make its texture from: its track where the graphics
        card makes chunks' textures, else its picture."""
        return self._tracks if self.stand is not None else self._chunks

    def _refine(
        self, drawn: tuple[int, int, int], now: float, kept: tuple[int, int, int] | None = None
    ) -> None:
        """Asks for a chunk to be drawn again with fine raised ground, if it has any and is not
        drawn finely already; `kept` is what is kept of the chunk meanwhile."""
        resolution = drawn[2]
        if not self._refines or resolution == 1:
            return
        if drawn in self._refined or (drawn if kept is None else kept) not in self._kept():
            return
        rises = self._rises.get(drawn[:2])
        if rises is None:
            rises = self._rises[drawn[:2]] = self.world.rises(*drawn[:2])
        if not rises:
            return
        refreshes = self._refreshes.get(drawn[:2], 0)
        what = GROUND if self.stand is not None else "picture"
        work = ChunkJob(self.world, *drawn, fine_relief=True, what=what)
        self._painter.want((True, drawn, refreshes, what), work, False, now)

    def _chunk_bytes(self) -> int:
        kept = [*self._chunks.values(), *self._tracks.values(), *self._grounds.values()]
        return sum(pixels.nbytes for pixels in kept)

    def _texture_bytes(self) -> int:
        return sum((CHUNK * key[2]) ** 2 * 4 for key in self._textures)

    def _upload(self, chunk: ChunkKey, scale: int, resolution: int) -> Texture:
        """Makes a chunk's texture from what is kept of it."""
        texture: Texture
        if self.stand is not None:
            drawn = (*chunk, scale)
            ground = self._grounds.get((*chunk, resolution))
            scenery = self.world.scenery
            texture = self.stand(chunk, scale, resolution, scenery, self._tracks[drawn], ground)
            self._tracks.move_to_end(drawn)
        else:
            drawn = (*chunk, resolution)
            texture = blown_up_texture(self._chunks[drawn], scale // resolution)
            self._chunks.move_to_end(drawn)
        self._textures[(*chunk, scale)] = texture
        return texture


def blown_up(pixels: Rgba, times: int) -> Rgba:
    """The pixels with each repeated `times` times each way, as the texture of a chunk drawn at
    a finer scale than the screen's where the graphics card can't blow it up. Drawn at the
    screen's scale, as every chunk is at zoom 3 on a double-density screen, they are the pixels
    themselves: copying them anyway cost a browser more than a millisecond a chunk."""
    if times == 1:
        return pixels
    return np.repeat(np.repeat(pixels, times, axis=0), times, axis=1)


def blown_up_texture(pixels: Rgba, times: int) -> hello_imgui.TextureGpu:
    """A texture of the pixels, each repeated `times` times each way (blown_up)."""
    return hello_imgui.create_texture_gpu_from_rgba_data(
        np.ascontiguousarray(blown_up(pixels, times))
    )


def middle_out(placement: ChunkPlacement, center: Vec2) -> list[ChunkKey]:
    """The chunks placed on screen, those nearest `center`, the middle of the view, first."""

    def off_middle(chunk: ChunkKey) -> float:
        (left, top), (right, bottom) = placement.screen_rect(chunk)
        return ((left + right) / 2 - center[0]) ** 2 + ((top + bottom) / 2 - center[1]) ** 2

    return sorted(placement.chunks, key=off_middle)
