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
chunk with no track near is made as soon as it shows. What stands in a chunk, thousands of trees in
the woods, is worked out a few milliseconds of every frame, while the map moves ahead of the view.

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
fills in from the middle out.

Up close a chunk's texture is so big (151 MB at the closest zoom) that the few on screen would
take more than the graphics card is given for them, so there it is cut into PARTS x PARTS parts,
and only those on screen and around it are made and kept, each let go of on its own."""

import math
import time
from collections import OrderedDict
from functools import cache
from itertools import pairwise
from typing import Protocol

import numpy as np
from imgui_bundle import hello_imgui, imgui

from railroads.ui.iso_camera import IsoCamera, Vec2
from railroads.ui.pixel.chunk_painter import Painter
from railroads.ui.pixel.copies import GROUND, TRACK, ChunkJob
from railroads.ui.pixel.gl_util import NearSides
from railroads.ui.pixel.projection import CHUNK, ChunkPlacement, FloatArray, Rgba
from railroads.ui.pixel.scenery import Scenery
from railroads.ui.pixel.sheet import FINE, drawn_densities
from railroads.ui.pixel.stand_shader import Box, sheet_for
from railroads.ui.pixel.track_art import no_track
from railroads.ui.pixel.web_painter import WorkerPainter, page_workers
from railroads.ui.pixel.world import CLOSE, STOOD_KEPT, PixelWorld
from railroads.ui.workers import threads_start

# Time a frame may spend turning drawn chunks into textures; at least one is always made.
UPLOAD_BUDGET_S = 0.006
# Time a frame may spend working out what stands in the chunks once the view has jumped, more than
# half of its chunks missing, which fills sooner that way; and how long after the view moved what
# stands in the chunks round it, the next to show, is worked out on frames with time to spare.
JUMP_BUDGET_S = 0.04
AHEAD_S = 1.0
# Most chunks drawn while a game loads, enough to fill a large window.
PREPARED_CHUNKS = 48
# How long the view must stand still before chunks are drawn on frames, where they wait for it.
SETTLE_S = 0.3
# Most bytes of drawn chunks kept in memory; a fine chunk takes four times a plain one's.
CHUNK_BUDGET = 128 * 1024 * 1024
# Most bytes of chunk textures kept on the graphics card; the least recently shown go first.
TEXTURE_BUDGET = 512 * 1024 * 1024
# From how many pixels across a chunk's texture made on the graphics card is cut into PARTS x
# PARTS parts, of which only those within a part's half of the view are made and kept.
CUT_FROM = 4096
PARTS = 3
# From how many screen points per art pixel the view is close: chunks are drawn CLOSE times finer,
# so the ground, fields and woods keep their texture fine (PixelWorld.render).
CLOSE_FROM = 4

type ChunkKey = tuple[int, int]


class Texture(Protocol):
    """A chunk's texture: one hello_imgui made, or one the graphics card made."""

    def texture_id(self) -> int: ...


class Stand(Protocol):
    """What makes a chunk's texture on the graphics card (StandShader.stand), whole or in
    `parts`."""

    def __call__(
        self,
        chunk: ChunkKey,
        scale: int,
        k: int,
        scenery: Scenery,
        track: Rgba,
        ground: Rgba | None = None,
        parts: tuple[Box, ...] = (),
    ) -> list[Texture]: ...


class Unpack(Protocol):
    """What unpacks the sprites standing in a chunk until a moment of time.perf_counter(), and
    says whether all of them are (StandShader.unpack)."""

    def __call__(self, chunk: ChunkKey, scale: int, scenery: Scenery, until: float) -> bool: ...


type Rect = tuple[Vec2, Vec2]


@cache
def part_boxes(span: int) -> tuple[Box, ...]:
    """The PARTS x PARTS parts of a chunk's texture `span` pixels across, row by row."""
    edges = [span * i // PARTS for i in range(PARTS + 1)]
    return tuple(
        (left, top, right - left, bottom - top)
        for top, bottom in pairwise(edges)
        for left, right in pairwise(edges)
    )


class Parts:
    """A chunk's texture `span` pixels across cut into its part_boxes, of which those made are
    kept in `textures` by their place among them."""

    def __init__(self, span: int) -> None:
        self.span = span
        self.textures: dict[int, Texture] = {}

    def nbytes(self) -> int:
        boxes = part_boxes(self.span)
        return sum(taken(texture, *boxes[part][2:]) for part, texture in self.textures.items())

    def rects(self, rect: Rect) -> list[Rect]:
        """Where each part shows on screen, the chunk showing at `rect`."""
        (left, top), (right, _) = rect
        size = (right - left) / self.span
        return [
            (
                (left + x * size, top + y * size),
                (left + (x + width) * size, top + (y + height) * size),
            )
            for x, y, width, height in part_boxes(self.span)
        ]

    def near(self, rect: Rect, clip: Rect, margin: float) -> set[int]:
        """The parts showing within `margin` screen points of `clip`, the chunk at `rect`."""
        (left, top), (right, bottom) = clip
        return {
            part
            for part, ((x0, y0), (x1, y1)) in enumerate(self.rects(rect))
            if x0 < right + margin
            and x1 > left - margin
            and y0 < bottom + margin
            and y1 > top - margin
        }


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
        self._textures: OrderedDict[tuple[int, int, int], Texture | Parts] = OrderedDict()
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
        # Where the map was last looked at from and when that last moved.
        self._looked: tuple[float, float, float] | None = None
        self._moved_at = -math.inf
        # Whether the graphics card draws and raises the ground beneath, so chunks are drawn
        # without theirs.
        # Whether nothing it draws is seen yet, as behind the main menu while the game loads: its
        # frames may then take JUMP_BUDGET_S each, so the map is whole sooner.
        self.unseen = False
        self.over_ground = False
        # What makes chunks' textures on the graphics card, where it does (StandShader.stand):
        # then what is kept of each chunk is the track over it, as shapes, by where it is and
        # the scale it shows at, and its raised ground drawn finely, by the resolution it was
        # drawn at.
        self.stand: Stand | None = None
        # What unpacks the sprites a chunk's texture is made from, a frame's share at a time, where
        # they are unpacked as they are wanted (StandShader.unpack).
        self.unpack: Unpack | None = None
        self._tracks: OrderedDict[tuple[int, int, int], Rgba] = OrderedDict()
        self._grounds: dict[tuple[int, int, int], Rgba] = {}
        # The sheets of sprites here when chunks were last stood (sheet.drawn_densities).
        self._densities = drawn_densities()
        # The chunks shown on this frame and the near sides of the bridges in them, and where
        # they go on the screen.
        self._shown: list[tuple[Texture, Rect]] = []
        self._near_sides: list[tuple[Texture, Rect]] = []

    def waiting(self) -> int:
        """How many chunks wait to be painted."""
        return self._painter.waiting()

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
        shown: list[tuple[Texture, Rect]] = []
        missing = sum((*chunk, scale) not in self._textures for chunk in placement.chunks)
        jumped = 2 * missing > len(placement.chunks)
        budget = JUMP_BUDGET_S if jumped or self.unseen else UPLOAD_BUDGET_S
        until = now + budget
        for chunk in middle_out(placement, center):
            key = (*chunk, scale)
            rect = placement.screen_rect(chunk)
            fine = self._resolution_of(chunk, resolution)
            drawn = key if self.stand is not None else (*chunk, fine)
            kept = self._kept()
            texture = self._textures.get(key)
            wanted = self._wanted(scale, rect, clip)
            if texture is None or key in self._stale or not made(texture, wanted):
                late = uploaded and time.perf_counter() - now > (
                    budget if self.unseen else UPLOAD_BUDGET_S
                )
                if drawn not in kept:
                    self._ask(drawn, now)
                if drawn in kept and not late and not self._worked_out(chunk, scale, until):
                    uploaded = late = True
                if drawn in kept and not late:
                    texture = self._upload(chunk, scale, fine, wanted)
                    self._stale.discard(key)
                    uploaded = True
                else:
                    complete = False
                before = None
                if texture is None or not made(texture, self._wanted(scale, rect, clip, 0.0)):
                    before = self._shown_before(chunk, scale)
                    if before is not None:
                        shown += show(draw_list, before, rect, clip)
                if texture is None and before is None:
                    continue
            self._refine((*chunk, fine), now, drawn)
            if texture is not None:
                self._textures.move_to_end(key)
                shown += show(draw_list, texture, rect, clip)
        self._shown = shown
        self._near_sides = [
            (near.texture, within(rect, near.box))
            for texture, rect in shown
            if (near := near_sides(texture)) is not None
        ]
        self._let_go({id(texture) for texture, _ in shown})
        looked = camera.center_x, camera.center_y, camera.pixel_scale
        if looked != self._looked:
            self._looked, self._moved_at = looked, now
        if complete and not uploaded and self.stand is not None and now - self._moved_at < AHEAD_S:
            self._look_ahead(camera, center, clip, until)
        if not self._painter.threaded and not waiting:
            self._painter.work_once(now)
        return complete and not self._painter.waiting()

    def draw_near_sides(self, draw_list: imgui.ImDrawList) -> None:
        """Draws the near sides of the bridges in the chunks just drawn (NearSides), which stand
        before the trains on them, over the trains drawn since."""
        for texture, rect in self._near_sides:
            draw_list.add_image(imgui.ImTextureRef(texture.texture_id()), *rect)

    def draw_again(self, draw_list: imgui.ImDrawList, shapes: FloatArray) -> None:
        """Draws what the chunks just drawn show within these four-sided shapes on the screen,
        a row of corners each, over what was drawn since."""
        for texture, rect in self._shown:
            found = overlapping(shapes, (*rect[0], *rect[1]))
            if not len(found):
                continue
            shares = (found - rect[0]) / np.subtract(rect[1], rect[0])
            ref = imgui.ImTextureRef(texture.texture_id())
            draw_list.push_clip_rect(*rect, True)
            for corners, uvs in zip(found.tolist(), shares.tolist(), strict=True):
                draw_list.add_image_quad(ref, *corners, *uvs)
            draw_list.pop_clip_rect()

    def _worked_out(self, chunk: ChunkKey, scale: int, until: float) -> bool:
        """Whether all that a chunk's texture is made from is there, what stands in it and its
        sprites unpacked, working out some of it while time.perf_counter() is before `until`."""
        if self.stand is None:
            return True
        if not self.world.scenery_ready(chunk, until):
            return False
        return self.unpack is None or self.unpack(
            chunk, scale, self.world.scenery_in(*chunk), until
        )

    def _look_ahead(
        self, camera: IsoCamera, center: Vec2, clip: tuple[Vec2, Vec2], until: float
    ) -> None:
        """Works out what stands in the chunks round the view while time.perf_counter() is before
        `until`, so that as the map moves they are made as soon as they show."""
        (left, top), (right, bottom) = clip
        ahead = CHUNK * camera.pixel_scale
        wider = (left - ahead, top - ahead), (right + ahead, bottom + ahead)
        chunks = self._placement(camera, center, wider).chunks
        if len(chunks) > STOOD_KEPT:
            return
        for chunk in chunks:
            if time.perf_counter() >= until or not self.world.scenery_ready(chunk, until):
                return

    def _let_go(self, shown: set[int]) -> None:
        """Lets go of the textures, and parts of them, shown longest ago while they take more
        than TEXTURE_BUDGET, but never one shown on this frame (`shown`, by id): letting it go
        would only make it again on the next frame, and the next."""
        for key in list(self._textures):
            texture = self._textures[key]
            if isinstance(texture, Parts):
                for part in [p for p, kept in texture.textures.items() if id(kept) not in shown]:
                    if self._texture_bytes() <= TEXTURE_BUDGET:
                        return
                    del texture.textures[part]
                if texture.textures:
                    continue
            elif len(self._textures) <= 1 or self._texture_bytes() <= TEXTURE_BUDGET:
                return
            elif id(texture) in shown:
                continue
            del self._textures[key]
            self._stale.discard(key)

    def _wanted(
        self, scale: int, rect: Rect, clip: Rect, margin: float | None = None
    ) -> set[int] | None:
        """The parts of a chunk's texture showing at `rect` to make and keep: those within
        `margin` of the view, by default half a part, or None where it is made whole."""
        span = CHUNK * scale
        if self.stand is None or span <= CUT_FROM:
            return None
        parts = Parts(span)
        if margin is None:
            margin = (rect[1][0] - rect[0][0]) / PARTS / 2
        return parts.near(rect, clip, margin)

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

    def _shown_before(self, chunk: ChunkKey, scale: int = 0) -> Texture | Parts | None:
        """The texture a chunk was last shown with at another zoom than `scale`, to show
        stretched until it is drawn for this one, rather than the bare ground beneath."""
        for key in reversed(self._textures):
            if key[:2] == chunk and key[2] != scale:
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

    def drawn_from(
        self, camera: IsoCamera, center: Vec2, clip: tuple[Vec2, Vec2]
    ) -> tuple[tuple[int, int], int, int]:
        """Where the picture's top left corner lies on screen in this view, how many points an
        art pixel takes and how many pixels of the screen a point does."""
        placement = self._placement(camera, center, clip)
        density = max(1, round(imgui.get_io().display_framebuffer_scale.x))
        return placement.origin, placement.scale, density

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
        drawn finely already, unless the graphics card raises the ground for every pixel of the
        screen itself (GroundShader.picture); `kept` is what is kept of the chunk meanwhile."""
        resolution = drawn[2]
        if not self._refines or self.over_ground or resolution == 1:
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
        return sum(
            texture.nbytes()
            if isinstance(texture, Parts)
            else taken(texture, CHUNK * key[2], CHUNK * key[2])
            for key, texture in self._textures.items()
        )

    def _upload(
        self, chunk: ChunkKey, scale: int, resolution: int, wanted: set[int] | None = None
    ) -> Texture | Parts:
        """Makes a chunk's texture from what is kept of it: whole, or the `wanted` parts of it
        not made yet."""
        texture: Texture | Parts
        key = (*chunk, scale)
        if self.stand is not None:
            drawn = (*chunk, scale)
            ground = self._grounds.get((*chunk, resolution))
            scenery = self.world.scenery_in(*chunk)
            track = self._tracks[drawn]
            if wanted is None:
                [texture] = self.stand(chunk, scale, resolution, scenery, track, ground)
            else:
                old = self._textures.get(key)
                fresh = isinstance(old, Parts) and key not in self._stale
                texture = old if fresh else Parts(CHUNK * scale)
                missing = sorted(wanted - texture.textures.keys())
                if missing:
                    boxes = tuple(part_boxes(texture.span)[part] for part in missing)
                    made_now = self.stand(chunk, scale, resolution, scenery, track, ground, boxes)
                    texture.textures.update(zip(missing, made_now, strict=True))
            self._tracks.move_to_end(drawn)
        else:
            drawn = (*chunk, resolution)
            texture = blown_up_texture(self._chunks[drawn], scale // resolution)
            self._chunks.move_to_end(drawn)
        self._textures[key] = texture
        return texture


def made(texture: Texture | Parts, wanted: set[int] | None) -> bool:
    """Whether a chunk's texture is made as `wanted`: whole where None, or with those parts."""
    if wanted is None:
        return not isinstance(texture, Parts)
    return isinstance(texture, Parts) and wanted <= texture.textures.keys()


def show(
    draw_list: imgui.ImDrawList, texture: Texture | Parts, rect: Rect, clip: Rect
) -> list[tuple[Texture, Rect]]:
    """Draws a chunk's texture at `rect` on screen, of a cut one only the parts made that show
    in `clip`; returns what it drew and where."""
    if isinstance(texture, Parts):
        rects = texture.rects(rect)
        showing = texture.near(rect, clip, 0.0) & texture.textures.keys()
        drawn = [(texture.textures[part], rects[part]) for part in showing]
    else:
        drawn = [(texture, rect)]
    for each, place in drawn:
        draw_list.add_image(imgui.ImTextureRef(each.texture_id()), *place)
    return drawn


def near_sides(texture: Texture) -> NearSides | None:
    """The near sides of the bridges in a chunk's texture the graphics card made, if any: one the
    CPU painted holds them itself, and trains run over them."""
    return getattr(texture, "near", None)


def overlapping(shapes: FloatArray, box: tuple[float, float, float, float]) -> FloatArray:
    """The shapes, a row of corners each, whose own boxes reach into `box`: left, top, right and
    bottom."""
    low, high = shapes.min(axis=1), shapes.max(axis=1)
    return shapes[((low < box[2:]) & (high > box[:2])).all(axis=1)]


def taken(texture: Texture, width: int, height: int) -> int:
    """How many bytes a texture of this size takes on the graphics card, with its near sides."""
    near = near_sides(texture)
    left, top, right, bottom = (0.0, 0.0, 0.0, 0.0) if near is None else near.box
    return round(width * height * 4 * (1 + (right - left) * (bottom - top)))


def within(rect: Rect, box: tuple[float, float, float, float]) -> Rect:
    """The part of `rect` a box covers, given as shares of its width and height."""
    (left, top), (right, bottom) = rect
    width, height = right - left, bottom - top
    x0, y0, x1, y1 = box
    return (left + x0 * width, top + y0 * height), (left + x1 * width, top + y1 * height)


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
