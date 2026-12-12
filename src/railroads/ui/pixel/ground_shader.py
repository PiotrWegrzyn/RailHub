"""The ground of the pixel map drawn by the graphics card: a shader works out every screen pixel
from the art pixel under it the way railroads.ui.pixel.ground does on the CPU (Ground.render):
which hex cell it lies in, the cell's biome and its ramp of shades picked by noise, meadows,
savanna, tundra and desert with blades, flowers and dunes, tufts, water deep or shallow with
waves and glints and soft sandy shores, the light on the slopes and the signs of deposits. Hills and mountains rise as railroads.ui.pixel.relief raises
them: the heights worked out from the same rasters, lit by their slopes and coloured with
foothills, bare rock and snow, then lifted, each art pixel showing the nearest ground below raised
up to it. The noise reads the same table of random numbers as the CPU's, so both draw the same
ground.

It draws one pixel per art pixel over the part of the map on screen, then blows that up into a
texture the size of the map on screen, every art pixel a crisp square, which the map shows like
any picture under the chunks (railroads.ui.pixel.layer). A picture is drawn again only when the
zoom, the cells or the bed graded for track change; as the map moves, what still shows of it is
moved along and only the strips that come into view are drawn.

What lies on the ground is drawn here too, a chunk at a time as its texture is made
(GroundShader.lay_surfaces): where woods cover each art pixel round the chunk (WOODS) and how much
of the ground round it (EDGES), then the floor of the woods and the ground round buildings the way
railroads.ui.pixel.ground paints them (SURFACES),
and last all of it raised with the ground and with its texture into the chunk's texture, with the
fields, groves and roads worked out at every pixel of it (DRESS), over which
railroads.ui.pixel.stand_shader stands the track and everything standing on the ground, the trees
of the woods among it. It differs from the CPU's only by the grain of that texture, as the ground
does. Where the CPU works
out a chunk's raised ground finely, that is blown up into the chunk's texture instead
(GroundShader.blow_up_onto).

On the desktop it reaches OpenGL through PyOpenGL; in the browser build, through the GL that
imgui draws with there (railroads.ui.pixel.webgl), as WebGL 2. Without either, or if the graphics
card refuses the shaders or can't draw into textures of floats, GroundShader.make returns None and
the map keeps its smooth ground picture under whole chunks.
"""

import ctypes
import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

from railroads.sim.grids import FloatArray
from railroads.ui.iso_camera import PIXEL_CELL_WIDTH, TILT
from railroads.ui.pixel import ground as cpu
from railroads.ui.pixel import relief
from railroads.ui.pixel.gl_util import (
    GL,
    HEADER,
    FrameBuffer,
    Region,
    RenderTarget,
    copy_moved,
    cut_to,
    gl_program,
    gl_state_kept,
    let_go,
    new_texture,
    use,
)
from railroads.ui.pixel.ground_glsl import (
    PLOT_REACH,
    VERTEX,
    WOODS_MARGIN,
    blow_up_source,
    dress_source,
    edges_source,
    fragment_source,
    raise_source,
    relief_source,
    shown_source,
    surfaces_source,
    tint_source,
    woods_source,
)
from railroads.ui.pixel.ground_palette import HILL_SHADE
from railroads.ui.pixel.noise import NOISE_TABLE
from railroads.ui.pixel.projection import CHUNK, PixelProjection
from railroads.ui.pixel.relief import Heights
from railroads.ui.pixel.sheet import FINEST

# The finest the floor of the woods and yards, and where fields and roads lie, are worked out, in
# pixels to an art pixel: as fine as close views draw their chunks (railroads.ui.pixel.world.CLOSE).
SURFACES_FINEST = FINEST
# How far towards the light, across and up the picture in art pixels, a hill whose shade falls into a
# view may stand from it.
SHADE_REACH = (
    math.ceil(max(HILL_SHADE) * PIXEL_CELL_WIDTH) + 1,
    math.ceil(max(HILL_SHADE) * PIXEL_CELL_WIDTH * TILT) + 1,
)

# How many art pixels round what is blown up of the ground are worked out with it, as far as
# BLOW_UP looks round a pixel: to the sign of a deposit, or the slope it lies on.
MARGIN = 8
# The rows below a view where ground lifted into it may lie.
REACH = relief.MOST_LIFT + 2
# The least width of the strip of art pixels worked out where the map moves; wider ones are as many
# times twice that as it takes, so its textures are seldom made anew.
LEAST_STRIP = 32

GL_ONE = 1
GL_SRC_ALPHA = 0x0302
GL_ONE_MINUS_SRC_ALPHA = 0x0303


def cell_info(
    biomes: npt.NDArray[np.integer],
    deposits: npt.NDArray[np.integer] | None,
    hills: npt.NDArray[np.bool_],
    mountains: npt.NDArray[np.bool_] | None = None,
    streams: npt.NDArray[np.uint8] | None = None,
) -> npt.NDArray[np.uint8]:
    """What the shader needs of each cell, as (rows, cols, 4) bytes: its biome, its deposit, and 1
    on hills and 2 on mountains with its links along a minor river (streams.stream_links) four
    times over."""
    info = np.zeros((*biomes.shape, 4), dtype=np.uint8)
    info[..., 0] = biomes
    if deposits is not None:
        info[..., 1] = deposits
    info[..., 2] = hills
    if mountains is not None:
        info[..., 2] |= mountains.astype(np.uint8) << 1
    if streams is not None:
        info[..., 2] |= streams << 2
    return info


@dataclass(frozen=True)
class View:
    """The art pixels a ground picture shows: `width` by `height` of them from (`left`, `top`)."""

    left: int
    top: int
    width: int
    height: int


def view_of(
    origin: tuple[int, int],
    scale: int,
    top_left: tuple[float, float],
    size: tuple[float, float],
) -> View:
    """The art pixels showing in a map area at `top_left` of `size` screen pixels, with art pixel
    (0, 0) at screen `origin` (as ChunkPlacement places it) and `scale` screen pixels to one."""
    left = math.floor((top_left[0] - origin[0]) / scale)
    top = math.floor((top_left[1] - origin[1]) / scale)
    right = math.ceil((top_left[0] + size[0] - origin[0]) / scale)
    bottom = math.ceil((top_left[1] + size[1] - origin[1]) / scale)
    return View(left, top, right - left, bottom - top)


@dataclass(frozen=True)
class Screen:
    """Where a ground picture goes on screen: its size in device pixels, where art pixel (0, 0)
    starts in it and how many device pixels each art pixel covers."""

    width: int
    height: int
    origin: tuple[float, float]
    scale: float


def screen_of(
    origin: tuple[int, int],
    scale: int,
    top_left: tuple[float, float],
    size: tuple[float, float],
    density: int,
) -> Screen:
    """The screen for a map area at `top_left` of `size` screen pixels, `density` device pixels
    to a screen pixel, with art pixel (0, 0) at screen `origin` and `scale` screen pixels to one."""
    return Screen(
        round(size[0] * density),
        round(size[1] * density),
        ((origin[0] - top_left[0]) * density, (origin[1] - top_left[1]) * density),
        scale * density,
    )


@dataclass(frozen=True)
class ChunkInputs:
    """What the ground shader worked out for a chunk that what stands on it reads: where the
    chunk starts, its raised ground (RELIEF) and where its first art pixel lies, which of it each
    art pixel shows (SHOWN), one more of them round the chunk, whether each art pixel lies on the
    map (WOODS, its third channel) and where its first lies, and the metres an art pixel of lift
    stands for."""

    chunk_origin: tuple[int, int]
    relief: int
    relief_origin: tuple[int, int]
    sources: int
    wooded: int
    woods_origin: tuple[int, int]
    metres_per_pixel: float


@dataclass(frozen=True)
class _Programs:
    ground: int
    relief: int
    raised: int
    shown: int
    blow_up: int
    tint: int
    woods: int
    edges: int
    surfaces: int
    dress: int


class _Passes:
    """What the art pixels of a view are worked out into, one after the other: the raised ground
    (RELIEF), it lit and coloured (FRAGMENT) with what BLOW_UP details it by, the ground raised
    (RAISE) and which of it each art pixel shows (SHOWN)."""

    def __init__(self) -> None:
        self.relief = RenderTarget(floats=True)
        self.lit = RenderTarget(floats=True)
        self.params = RenderTarget()
        self.art = RenderTarget()
        self.shown = RenderTarget(floats=True)


class _MovedPicture:
    """A picture of the map area on screen that is moved along as the map is: only the strips that
    come into view are drawn (coming_into_view), all of it only where it can't be. It is moved
    along into the target in `spare`, which it then swaps for its own: pictures that share that take
    the room of one more between them."""

    def __init__(self, spare: list[RenderTarget]) -> None:
        self._target = RenderTarget()
        self._spare = spare
        self._shown: tuple[View, Screen, tuple] | None = None

    def show(self, view: View, screen: Screen, look: tuple, draw: _Draw) -> int:
        """Its texture showing `view` for `screen`, drawn anew where `look`, all else it shows,
        changed since; `draw` draws into the part it is given of the target, or all of it, the art
        pixels of a view."""
        before, self._shown = self._shown, (view, screen, look)
        if before != self._shown:
            with gl_state_kept():
                self._draw(before, view, screen, look, draw)
        return self._target.texture

    def _draw(
        self,
        before: tuple[View, Screen, tuple] | None,
        view: View,
        screen: Screen,
        look: tuple,
        draw: _Draw,
    ) -> None:
        strips = None
        if before is not None and before[2] == look:
            strips = coming_into_view(before[1], screen)
        if before is None or strips is None:
            self._target.fit(screen.width, screen.height)
            draw(self._target, _widened(view), None, None)
            return
        x, y = (int(now - at) for now, at in zip(screen.origin, before[1].origin, strict=True))
        [spare] = self._spare
        spare.fit(screen.width, screen.height)
        copy_moved(self._target, spare, x, y)
        self._target, self._spare[0] = spare, self._target
        for number, strip in enumerate(strips):
            if strip is not None:
                draw(self._target, view_under(strip, screen), strip, number)


# Draws the art pixels of a view into a target, or only into a region of it: the strip beside what
# still shows there (0), or the one above or below it (1).
type _Draw = Callable[[RenderTarget, View, Region | None, int | None], None]


@dataclass
class TintLayer:
    """Cells tinted over the map (GroundShader.set_tints): their colours on the graphics card, with
    what they were worked out from, and the map area last drawn tinted by them, flat or raised."""

    tints: int = 0
    version: object = None
    picture: RenderTarget | None = None
    drawn: tuple | None = None
    raised: _MovedPicture | None = None


class GroundShader:
    """The compiled shaders, what they read on the graphics card (the cells, the slopes' light
    with the water and mountains round the ground, the rasters hills and mountains rise from and
    the noise table), the art pixels last drawn and the picture last blown up from them.

    The ground in a view is drawn in passes (_Passes), each over the whole of it, the first two
    reaching MOST_LIFT rows and a few more below the view, where ground lifted into it lies."""

    def __init__(
        self,
        programs: _Programs,
        projection: PixelProjection,
        shape: tuple[int, int],
        light: FloatArray,
        heights: Heights,
    ) -> None:
        self._programs = programs
        self._projection = projection
        (a, b), (c, d) = np.linalg.inv(projection.matrix).tolist()
        self._plane: dict[str, tuple[str, tuple]] = {
            "to_plane": ("m2", (a, c, b, d)),
            "projection_origin": ("2f", tuple(map(float, projection.origin))),
        }
        self._shape = shape
        self._light_shape = light.shape[:2]
        self._heights = heights
        self._vao = GL.glGenVertexArrays(1)
        self._buffer = GL.glGenBuffers(1)
        GL.glBindVertexArray(self._vao)
        GL.glBindBuffer(GL.GL_ARRAY_BUFFER, self._buffer)
        corners = np.array([-1, -1, 1, -1, -1, 1, 1, 1], dtype=np.float32)
        GL.glBufferData(GL.GL_ARRAY_BUFFER, corners.nbytes, corners, GL.GL_STATIC_DRAW)
        GL.glEnableVertexAttribArray(0)
        GL.glVertexAttribPointer(0, 2, GL.GL_FLOAT, GL.GL_FALSE, 0, ctypes.c_void_p(0))
        GL.glBindVertexArray(0)
        self._cells = new_texture()
        self._light = _floats(light)
        self._table = _floats(NOISE_TABLE)
        self._rasters = _floats(heights.rasters)
        self._beds = 0
        self._terraces = 0
        self._passes = _Passes()
        # What the strips that come into view as the map moves are worked out in.
        self._strips = (_Passes(), _Passes())
        self._spare = [RenderTarget()]
        self._picture = _MovedPicture(self._spare)
        self._lens_relief = RenderTarget(floats=True)
        self._lens_strips = (RenderTarget(floats=True), RenderTarget(floats=True))
        # The cells a lens tints, those the stations shown reach, and those whose buildings take
        # what the building looked at makes.
        self.lens = TintLayer()
        self.reach = TintLayer()
        self.consumers = TintLayer()
        self.cells_version = -1
        self.bed_version = -1
        self.set_bed(None, -1)
        self._woodland = new_texture()
        self._clearings = np.zeros((0, 4), dtype=np.float32)
        self._roads = np.zeros((0, 8))
        self._road_boxes = np.zeros((0, 4))
        self._plots = np.zeros((0, 10), dtype=np.float32)
        self._yards = np.zeros((0, 4), dtype=np.float32)
        self.surfaces_version: object = None
        self._chunk_relief = RenderTarget(floats=True)
        self._sources = RenderTarget(floats=True)
        self._wooded = RenderTarget(floats=True)
        self._edges = RenderTarget(floats=True)
        self._surfaces = RenderTarget(floats=True)
        self._groves = RenderTarget(floats=True)
        self._chunk_plots = 0
        self._chunk_roads = 0
        self._chunk_road_count = 0

    def __del__(self) -> None:
        let_go(self._cells, self._light, self._table, self._rasters, self._beds, self._terraces)
        let_go(self._woodland, self._chunk_plots, self._chunk_roads)

    @classmethod
    def make(
        cls,
        projection: PixelProjection,
        shape: tuple[int, int],
        light: FloatArray,
        heights: Heights,
    ) -> GroundShader | None:
        """The shaders for a map of `shape` cells, whose ground is lit and coloured by `light`
        (Ground.shading) and raised by `heights` (Elevation.heights), or None where OpenGL can't
        run them."""
        if GL is None:
            return None
        try:
            programs = _Programs(*(gl_program(*sources) for sources in cls.program_sources()))
            shader = cls(programs, projection, shape, light, heights)
            shader._lens_relief.fit(1, 1)
            return shader
        except Exception:  # noqa: BLE001 - any GL failure means falling back to the CPU ground
            return None

    @staticmethod
    def program_sources() -> list[tuple[str, str]]:
        """The vertex and fragment shader of each of its programs, in _Programs' order."""
        return [
            (HEADER + VERTEX, HEADER + fragment)
            for fragment in (
                fragment_source(),
                relief_source(),
                raise_source(),
                shown_source(),
                blow_up_source(),
                tint_source(),
                woods_source(),
                edges_source(),
                surfaces_source(),
                dress_source(),
            )
        ]

    def set_cells(self, info: npt.NDArray[np.uint8], version: int) -> None:
        """Takes what the shader needs of every cell (cell_info)."""
        GL.glBindTexture(GL.GL_TEXTURE_2D, self._cells)
        rows, cols = info.shape[:2]
        GL.glTexImage2D(
            GL.GL_TEXTURE_2D,
            0,
            GL.GL_RGBA8UI,
            cols,
            rows,
            0,
            GL.GL_RGBA_INTEGER,
            GL.GL_UNSIGNED_BYTE,
            np.ascontiguousarray(info),
        )
        self.cells_version = version

    def set_bed(
        self,
        bed: tuple[FloatArray, FloatArray] | None,
        version: int,
        terraces: FloatArray | None = None,
        hills: FloatArray | None = None,
        parts: Sequence[relief.Box] | None = None,
    ) -> None:
        """Takes the bed graded for track (Elevation.bed), or None where no track is, the
        terraces of buildings in the mountains (Elevation.terraces) and how hilly the ground is
        between what stands on it (Elevation.hills), with the number of times the ground has been
        graded: all of it, or only how hilly these `parts` are, where nothing else changed since
        (Elevation.settled_since)."""
        if parts is not None and hills is not None:
            GL.glBindTexture(GL.GL_TEXTURE_2D, self._beds)
            for rows, cols in parts:
                part = _beds(hills, bed, (rows, cols))
                height, width = part.shape[:2]
                corner = (cols.start, rows.start)
                GL.glTexSubImage2D(
                    GL.GL_TEXTURE_2D, 0, *corner, width, height, GL.GL_RGBA, GL.GL_FLOAT, part
                )
            self.bed_version = version
            return
        if self._terraces:
            GL.glDeleteTextures(1, [self._terraces])
        if terraces is None:
            terraces = np.full(self._shape, relief.NO_TERRACE, dtype=np.float32)
        self._terraces = _floats(terraces)
        hills = self._heights.hills if hills is None else hills
        if self._beds:
            GL.glDeleteTextures(1, [self._beds])
        self._beds = _floats(_beds(hills, bed, (slice(None), slice(None))))
        self.bed_version = version

    def set_tints(self, layer: TintLayer, colours: npt.NDArray[np.uint8], version: object) -> None:
        """Takes each cell's tint for a layer as (2 x rows, cols, 4) RGBA bytes, clear where it
        has none: the rows of the map, then again for the edges of cells edged in a colour of
        their own."""
        if not layer.tints:
            layer.tints = new_texture()
        GL.glBindTexture(GL.GL_TEXTURE_2D, layer.tints)
        rows, cols = colours.shape[:2]
        GL.glTexImage2D(
            GL.GL_TEXTURE_2D,
            0,
            GL.GL_RGBA8,
            cols,
            rows,
            0,
            GL.GL_RGBA,
            GL.GL_UNSIGNED_BYTE,
            np.ascontiguousarray(colours),
        )
        layer.version = version

    def tinted(
        self,
        layer: TintLayer,
        size: tuple[int, int],
        flat: tuple[float, float, float, float, float, float],
        raised: tuple[View, Screen] | None = None,
    ) -> int:
        """The texture of a map area `size` device pixels big with every pixel tinted by the cell
        it shows (set_tints): the map point at device pixel (x, y) from its top left corner being
        (a x + b y + e, c x + d y + f) for `flat` (a, b, c, d, e, f), or, with `raised`, the
        ground raised up to it where the ground picture of that view and screen shows it."""
        uniforms = self._plane_uniforms() | {
            "lifted": ("1i", (int(raised is not None),)),
            "metres_per_pixel": ("1f", (self._heights.metres_per_pixel,)),
            "cells_size": ("2i", (self._shape[1], self._shape[0])),
            "tints": ("1i", (0,)),
            "relief": ("1i", (1,)),
        }
        if raised is None:
            if layer.picture is None:
                layer.picture = RenderTarget()
            key = (size, flat, layer.version)
            if layer.picture.fit(*size) or layer.drawn != key:
                a, b, c, d, e, f = flat
                uniforms |= {
                    "screen_to_plane": ("m2", (a, c, b, d)),
                    "plane_origin": ("2f", (e, f)),
                }
                inputs = (layer.tints, self._lens_relief.texture)
                self._run(layer.picture, self._programs.tint, uniforms, inputs)
                layer.drawn = key
            return layer.picture.texture
        view, screen = raised

        def tint(
            target: RenderTarget, part: View, region: Region | None, strip: int | None
        ) -> None:
            ground = self._lens_relief if strip is None else self._lens_strips[strip]
            self._raise(ground, part)
            told = uniforms | {
                "origin": ("2f", screen.origin),
                "scale": ("1f", (screen.scale,)),
                "relief_origin": ("2i", _relief_origin(part)),
            }
            inputs = (layer.tints, ground.texture)
            self._run(target, self._programs.tint, told, inputs, region)

        if layer.raised is None:
            layer.raised = _MovedPicture(self._spare)
        return layer.raised.show(view, screen, (layer.version, self.bed_version), tint)

    def _raise(self, target: RenderTarget, view: View) -> None:
        """Works out the raised ground of every art pixel in `view` and round it."""
        origin = _relief_origin(view)
        across, down = view.left - origin[0], view.top - origin[1]
        target.fit(view.width + across + 1, view.height + REACH + down + 1)
        uniforms = self._plane_uniforms() | {
            "art_origin": ("2i", origin),
            "raster_size": ("2i", self._heights.hills.shape[::-1]),
            "table": ("1i", (0,)),
            "heights": ("1i", (1,)),
            "beds": ("1i", (2,)),
            "terraces": ("1i", (3,)),
            "cells_size": ("2i", (self._shape[1], self._shape[0])),
        }
        inputs = (self._table, self._rasters, self._beds, self._terraces)
        self._run(target, self._programs.relief, uniforms, inputs)

    def _draw_raised(self, view: View, passes: _Passes) -> None:
        passes.lit.fit(view.width, view.height + REACH)
        passes.params.fit(view.width, view.height + REACH)
        passes.art.fit(view.width, view.height)
        passes.shown.fit(view.width, view.height)
        self._raise(passes.relief, view)
        origin = ("2i", _relief_origin(view))
        uniforms = self._ground_uniforms(view) | {"relief_origin": origin}
        inputs = self._cells, self._light, self._table, passes.relief.texture, self._terraces
        for target, params_out in ((passes.lit, 0), (passes.params, 1)):
            told = uniforms | {"params_out": ("1i", (params_out,))}
            self._run(target, self._programs.ground, told, inputs)
        uniforms = {
            "art_origin": ("2i", (view.left, view.top)),
            "ground_origin": ("2i", (view.left, view.top)),
            "relief_origin": origin,
            "metres_per_pixel": ("1f", (self._heights.metres_per_pixel,)),
            "ground": ("1i", (0,)),
            "relief": ("1i", (1,)),
        }
        inputs = (passes.lit.texture, passes.relief.texture)
        self._run(passes.art, self._programs.raised, uniforms, inputs)
        shown = uniforms | {"relief": ("1i", (0,))}
        self._run(passes.shown, self._programs.shown, shown, (passes.relief.texture,))

    def picture(self, view: View, screen: Screen, blend: bool = False) -> int:
        """The texture holding the ground's art pixels in `view` blown up for `screen`, each a
        crisp square, or with `blend` blended between their middles, as the ground is up close;
        moved along with the map (_MovedPicture), and drawn anew where the cells changed."""

        def draw(
            target: RenderTarget, part: View, region: Region | None, strip: int | None
        ) -> None:
            passes = self._passes if strip is None else self._strips[strip]
            self._blow_up(target, part, screen, blend, passes, region)

        look = (self.cells_version, self.bed_version, blend)
        return self._picture.show(view, screen, look, draw)

    def _blow_up(
        self,
        target: RenderTarget,
        view: View,
        screen: Screen,
        blend: bool,
        passes: _Passes,
        region: Region | None = None,
    ) -> None:
        """Draws the ground of `view` into `target`, the picture for `screen`, or only into `region`
        of it."""
        self._draw_raised(view, passes)
        uniforms = {
            "origin": ("2f", screen.origin),
            "scale": ("1f", (screen.scale,)),
            "art_origin": ("2i", (view.left, view.top)),
            "blend": ("1i", (int(blend),)),
            "premultiply": ("1i", (0,)),
            "art": ("1i", (0,)),
            "params": ("1i", (1,)),
            "table": ("1i", (2,)),
            "relief": ("1i", (3,)),
            "view_shown": ("1i", (4,)),
            "lit": ("1i", (5,)),
            "relief_origin": ("2i", _relief_origin(view)),
            "metres_per_pixel": ("1f", (self._heights.metres_per_pixel,)),
            "with_params": ("1i", (1,)),
            "slope": self._ground_uniforms(view)["slope"],
            "metres_per_unit": ("1f", (self._heights.metres_per_unit,)),
        } | self._plane_uniforms()
        inputs = (
            passes.art.texture,
            passes.params.texture,
            self._table,
            passes.relief.texture,
            passes.shown.texture,
            passes.lit.texture,
        )
        self._run(target, self._programs.blow_up, uniforms, inputs, region)

    def blow_up_onto(
        self,
        target: RenderTarget,
        pixels: npt.NDArray[np.uint8],
        times: int,
        region: Region | None = None,
    ) -> None:
        """Draws a chunk's RGBA pixels into `target`, premultiplied by their alpha, each
        repeated `times` times each way; with `region` only into those of its pixels."""
        small = new_texture()
        rows, cols = pixels.shape[:2]
        data = np.ascontiguousarray(pixels)
        GL.glTexImage2D(
            GL.GL_TEXTURE_2D, 0, GL.GL_RGBA8, cols, rows, 0, GL.GL_RGBA, GL.GL_UNSIGNED_BYTE, data
        )
        uniforms = {
            "origin": ("2f", (0.0, 0.0)),
            "scale": ("1f", (float(times),)),
            "art_origin": ("2i", (0, 0)),
            "blend": ("1i", (0,)),
            "premultiply": ("1i", (1,)),
            "art": ("1i", (0,)),
            "with_params": ("1i", (0,)),
        }
        self._run(target, self._programs.blow_up, uniforms, (small,), region)
        GL.glDeleteTextures(1, [small])

    def set_surfaces(self, ground: cpu.Ground, version: object) -> None:
        """Takes what is drawn over the ground from `ground`: each cell's say in the woods and
        whether it is land, where logging camps clear the woods round them, the fields and groves,
        the buildings' yards and the roads of towns."""
        GL.glDeleteTextures(1, [self._woodland])
        self._woodland = _floats(np.pad(ground.woodland, ((0, 0), (0, 0), (0, 2))))
        self._roads = ground.road_table
        self._road_boxes = ground.road_boxes
        xs, feet, reaches = (np.asarray(values, dtype=np.float64) for values in ground.clearings)
        ys = feet + cpu.CLEARING_DROP
        seeds = (xs * 7 + ys * 13).astype(np.int64) & 1023
        self._clearings = np.stack([xs, ys, reaches, seeds], axis=-1).astype(np.float32)
        self._plots = ground.plot_table
        self._yards = ground.yard_table
        self.surfaces_version = version

    def lay_surfaces(self, chunk: tuple[int, int], k: int) -> None:
        """Works out what lies on a chunk's ground, `k` pixels to an art pixel (no finer than
        SURFACES_FINEST): its raised ground (RELIEF) and which of it each art pixel shows (SHOWN),
        where woods cover it (WOODS) and how much of the ground round each art pixel (EDGES), the
        floor of the woods and yards over it (SURFACES), and where its
        fields, groves and roads lie and how they are lit (SURFACES' second mode), for
        `dress_onto` to lay and for what stands on it to read (`chunk_inputs`)."""
        drawn = min(k, SURFACES_FINEST)
        left, top = chunk[0] * CHUNK, chunk[1] * CHUNK
        rows = CHUNK + relief.MOST_LIFT + 2
        woods_origin = relief_origin = (left - WOODS_MARGIN, top - WOODS_MARGIN)
        self._chunk_relief.fit(CHUNK + 2 * WOODS_MARGIN, rows + 2 * WOODS_MARGIN)
        self._wooded.fit(*self._chunk_relief.size)
        self._edges.fit(*self._wooded.size)
        self._surfaces.fit(CHUNK * drawn, rows * drawn)
        self._groves.fit(*self._surfaces.size)
        plane = self._plane_uniforms()
        uniforms = plane | {
            "art_origin": ("2i", relief_origin),
            "raster_size": ("2i", self._heights.hills.shape[::-1]),
            "table": ("1i", (0,)),
            "heights": ("1i", (1,)),
            "beds": ("1i", (2,)),
            "terraces": ("1i", (3,)),
            "cells_size": ("2i", (self._shape[1], self._shape[0])),
        }
        inputs = (self._table, self._rasters, self._beds, self._terraces)
        self._run(self._chunk_relief, self._programs.relief, uniforms, inputs)
        self._sources.fit(CHUNK + 2, CHUNK + 2)
        uniforms = {
            "art_origin": ("2i", (left - 1, top - 1)),
            "relief_origin": ("2i", relief_origin),
            "metres_per_pixel": ("1f", (self._heights.metres_per_pixel,)),
            "relief": ("1i", (0,)),
        }
        self._run(self._sources, self._programs.shown, uniforms, (self._chunk_relief.texture,))
        size = self._wooded.size
        mills = self._clearings
        most = float(mills[:, 2].max(initial=0.0)) * (1 + cpu.CLEARING_WOBBLE / 2)
        mills = _near(mills, woods_origin, size, most + 1)
        uniforms = plane | {
            "art_origin": ("2i", woods_origin),
            "cells_size": ("2i", (self._shape[1], self._shape[0])),
            "mill_count": ("1i", (len(mills),)),
            "table": ("1i", (0,)),
            "cells": ("1i", (1,)),
            "woods": ("1i", (2,)),
            "relief": ("1i", (3,)),
            "mills": ("1i", (4,)),
        }
        listed = _floats(_row(mills))
        inputs = (self._table, self._cells, self._woodland, self._chunk_relief.texture, listed)
        self._run(self._wooded, self._programs.woods, uniforms, inputs)
        GL.glDeleteTextures(1, [listed])
        uniforms = {"wooded": ("1i", (0,))}
        self._run(self._edges, self._programs.edges, uniforms, (self._wooded.texture,))
        chunk_size = (CHUNK, rows)
        plots = _near(self._plots, (left, top), chunk_size, PLOT_REACH)[:, 2:]
        yards = self._yards
        yards = _near(yards, (left, top), chunk_size, float(yards[:, 2].max(initial=0.0)) + 1)
        roads = cpu.near_roads(self._roads, self._road_boxes, (left, top), chunk_size)
        uniforms = self._ground_uniforms(View(left, top, CHUNK, rows)) | {
            "chunk_origin": ("2i", (left, top)),
            "k": ("1i", (drawn,)),
            "woods_origin": ("2i", woods_origin),
            "relief_origin": ("2i", relief_origin),
            "plot_count": ("1i", (len(plots),)),
            "yard_count": ("1i", (len(yards),)),
            "wooded": ("1i", (4,)),
            "edges": ("1i", (5,)),
            "plots": ("1i", (6,)),
            "yards": ("1i", (7,)),
            "road_count": ("1i", (len(roads),)),
            "roads": ("1i", (8,)),
            "woodland": ("1i", (9,)),
        }
        if self._chunk_plots:
            GL.glDeleteTextures(2, [self._chunk_plots, self._chunk_roads])
        self._chunk_plots = _floats(_columns(plots))
        listed = _floats(_row(yards))
        self._chunk_roads = _floats(_columns(roads.astype(np.float32)))
        self._chunk_road_count = len(roads)
        textures = (
            self._wooded.texture,
            self._edges.texture,
            self._chunk_plots,
            listed,
            self._chunk_roads,
            self._woodland,
        )
        inputs = (self._cells, self._light, self._table, self._chunk_relief.texture, *textures)
        lay = self._programs.surfaces
        self._run(self._surfaces, lay, uniforms | {"mode": ("1i", (0,))}, inputs)
        self._run(self._groves, lay, uniforms | {"mode": ("1i", (1,))}, inputs)
        GL.glDeleteTextures(1, [listed])

    def dress_onto(
        self,
        target: RenderTarget,
        chunk: tuple[int, int],
        k: int,
        times: int,
        region: Region | None = None,
        paving: bool = False,
    ) -> None:
        """Draws what `lay_surfaces` worked out for a chunk into `target`, premultiplied by its
        alpha, raised with the ground where it rises and laid with the ground's texture finely,
        crops with blades, fields, groves and roads worked out at every pixel under it: `k`
        pixels to an art pixel, blown up `times` times each way (DRESS); with
        `region` only into those of its pixels. With `paving` only its paved roads, over what is
        drawn there."""
        left, top = chunk[0] * CHUNK, chunk[1] * CHUNK
        uniforms = {
            "chunk_origin": ("2i", (left, top)),
            "k": ("1i", (k,)),
            "drawn": ("1i", (min(k, SURFACES_FINEST),)),
            "times": ("1i", (times,)),
            "paving": ("1i", (int(paving),)),
            "cells_size": ("2i", (self._shape[1], self._shape[0])),
            "woods_origin": ("2i", (left - WOODS_MARGIN, top - WOODS_MARGIN)),
            "surface": ("1i", (0,)),
            "sources": ("1i", (1,)),
            "edges": ("1i", (2,)),
            "groves": ("1i", (3,)),
            "plots": ("1i", (4,)),
            "table": ("1i", (5,)),
            "roads": ("1i", (6,)),
            "road_count": ("1i", (self._chunk_road_count,)),
            "cells": ("1i", (7,)),
        } | self._plane_uniforms()
        inputs = (
            self._surfaces.texture,
            self._sources.texture,
            self._edges.texture,
            self._groves.texture,
            self._chunk_plots,
            self._table,
            self._chunk_roads,
            self._cells,
        )
        self._run(target, self._programs.dress, uniforms, inputs, region, over=paving)

    def chunk_inputs(self, chunk: tuple[int, int]) -> ChunkInputs:
        """What `lay_surfaces` last worked out that what stands on a chunk reads: its raised
        ground, which of it each art pixel shows and whether each lies on the map, with where
        each starts."""
        left, top = chunk[0] * CHUNK, chunk[1] * CHUNK
        return ChunkInputs(
            (left, top),
            self._chunk_relief.texture,
            (left - WOODS_MARGIN, top - WOODS_MARGIN),
            self._sources.texture,
            self._wooded.texture,
            (left - WOODS_MARGIN, top - WOODS_MARGIN),
            self._heights.metres_per_pixel,
        )

    def _plane_uniforms(self) -> dict[str, tuple[str, tuple]]:
        return self._plane

    def _ground_uniforms(self, view: View) -> dict[str, tuple[str, tuple]]:
        (m00, m01), (m10, m11) = self._projection.matrix
        return self._plane_uniforms() | {
            "art_origin": ("2i", (view.left, view.top)),
            "slope": ("4f", (m00, m10, m01, m11)),
            "metres_per_unit": ("1f", (self._heights.metres_per_unit,)),
            "cells_size": ("2i", (self._shape[1], self._shape[0])),
            "light_size": ("2i", (self._light_shape[1], self._light_shape[0])),
            "cells": ("1i", (0,)),
            "light": ("1i", (1,)),
            "table": ("1i", (2,)),
            "relief": ("1i", (3,)),
            "terraces": ("1i", (4,)),
        }

    def _run(
        self,
        target: RenderTarget | FrameBuffer,
        program: int,
        uniforms: dict[str, tuple[str, tuple]],
        inputs: tuple[int, ...],
        region: Region | None = None,
        over: bool = False,
    ) -> None:
        """Draws `program` over the whole of `target`, or only `region` of it, reading `inputs`
        from texture units 0 on: in place of what is there, or `over` it, what it draws being
        multiplied by its alpha."""
        with gl_state_kept():
            GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, target.framebuffer)
            GL.glViewport(0, 0, *target.size)
            if over:
                GL.glEnable(GL.GL_BLEND)
                GL.glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA)
            else:
                GL.glDisable(GL.GL_BLEND)
            cut_to(region)
            use(program, uniforms, inputs)
            GL.glBindVertexArray(self._vao)
            GL.glDrawArrays(GL.GL_TRIANGLE_STRIP, 0, 4)
            if over:
                GL.glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)


def _near(
    table: npt.NDArray[np.float32], origin: tuple[int, int], size: tuple[int, int], reach: float
) -> npt.NDArray[np.float32]:
    """The rows of `table`, each starting with a place in the picture, within `reach` art pixels
    of the art pixels from `origin` of `size`."""
    left, top = origin[0] - reach, origin[1] - reach
    right, bottom = origin[0] + size[0] + reach, origin[1] + size[1] + reach
    xs, ys = table[:, 0], table[:, 1]
    return table[(xs > left) & (xs < right) & (ys > top) & (ys < bottom)]


def _columns(values: npt.NDArray[np.float32]) -> npt.NDArray[np.float32]:
    """Eight values of each of a list as a column of two texels of four floats (at least one
    column) for a texture."""
    columns = np.zeros((2, max(len(values), 1), 4), dtype=np.float32)
    columns[0, : len(values)] = values[:, :4]
    columns[1, : len(values)] = values[:, 4:]
    return columns


def _row(values: npt.NDArray[np.float32]) -> npt.NDArray[np.float32]:
    """Values of a list, a few to each, as one row of four floats each (at least one) for a
    texture."""
    row = np.zeros((1, max(len(values), 1), 4), dtype=np.float32)
    row[0, : len(values), : values.shape[1]] = values
    return row


def _widened(view: View) -> View:
    """A view with MARGIN art pixels round it."""
    width, height = view.width + 2 * MARGIN, view.height + 2 * MARGIN
    return View(view.left - MARGIN, view.top - MARGIN, width, height)


def coming_into_view(before: Screen, screen: Screen) -> tuple[Region | None, Region | None] | None:
    """The parts of a picture drawn for `before` that come into view when it is moved along for
    `screen`: the strip beside what still shows and the one above or below it, None for one that
    isn't there; or None instead of both where more of it comes into view than still shows, or it
    can't be moved, being of another size or scale, or moving by a part of a pixel."""
    if (before.width, before.height, before.scale) != (screen.width, screen.height, screen.scale):
        return None
    x, y = (now - then for now, then in zip(screen.origin, before.origin, strict=True))
    width, height = screen.width, screen.height
    if x % 1 or y % 1 or 2 * (width - abs(x)) * (height - abs(y)) < width * height:
        return None
    if abs(x) >= width or abs(y) >= height:
        return None
    x, y = int(x), int(y)
    beside = (0 if x > 0 else width + x, 0, abs(x), height) if x else None
    over = (max(x, 0), 0 if y > 0 else height + y, width - abs(x), abs(y)) if y else None
    return beside, over


def view_under(region: Region, screen: Screen) -> View:
    """The art pixels worked out to blow up `region` of a picture for `screen`: those under it
    with MARGIN round them, its narrower side widened to one of few lengths (LEAST_STRIP)."""
    x, y, width, height = region
    corner = (x - screen.origin[0], y - screen.origin[1])
    left, top = (math.floor(at / screen.scale) for at in corner)
    right = math.ceil((corner[0] + width) / screen.scale)
    bottom = math.ceil((corner[1] + height) / screen.scale)
    view = _widened(View(left, top, right - left, bottom - top))
    if width < height:
        return View(view.left, view.top, _strip(view.width), view.height)
    return View(view.left, view.top, view.width, _strip(view.height))


def _strip(width: int) -> int:
    return LEAST_STRIP << max(math.ceil(math.log2(width / LEAST_STRIP)), 0)


def _relief_origin(view: View) -> tuple[int, int]:
    """Where the raised ground worked out for a view starts: as far towards the light, on its upper
    left, as the shade of a hill may come from (ground_palette.HILL_SHADE)."""
    return view.left - SHADE_REACH[0], view.top - SHADE_REACH[1]


def _beds(
    hills: FloatArray, bed: tuple[FloatArray, FloatArray] | None, part: relief.Box
) -> npt.NDArray[np.float32]:
    """How hilly each step of a part of the rasters is, how fully it is graded into the bed for
    track and how high that rises there, four floats to a step."""
    values = np.zeros((*hills[part].shape, 4), dtype=np.float32)
    values[..., 0] = hills[part]
    if bed is not None:
        values[..., 1], values[..., 2] = (raster[part] for raster in bed)
    return values


def _floats(values: npt.NDArray[np.floating]) -> int:
    """A texture of one float per texel, or four where `values` has four to a place, read with
    texelFetch."""
    texture = new_texture()
    data = np.ascontiguousarray(values, dtype=np.float32)
    rows, cols = data.shape[:2]
    internal, form = (GL.GL_RGBA32F, GL.GL_RGBA) if data.ndim == 3 else (GL.GL_R32F, GL.GL_RED)
    GL.glTexImage2D(GL.GL_TEXTURE_2D, 0, internal, cols, rows, 0, form, GL.GL_FLOAT, data)
    return texture
