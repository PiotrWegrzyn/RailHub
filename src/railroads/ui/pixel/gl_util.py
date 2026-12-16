"""The few OpenGL calls every shader of the map makes the same way: compiling programs, setting
uniforms, textures and framebuffers to draw into, and saving and restoring the GL state imgui
draws with. On the desktop GL is PyOpenGL; in the browser build, the WebGL 2 imgui draws with
(railroads.ui.pixel.webgl); None without either."""

import sys
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass

import numpy as np

if sys.platform == "emscripten":
    from railroads.ui.pixel import webgl as GL

    HEADER = "#version 300 es\nprecision highp float;\nprecision highp int;\n"
else:
    try:
        from OpenGL import GL
    except ImportError:
        GL = None
    HEADER = "#version 330 core\n"


@dataclass(frozen=True)
class FrameBuffer:
    """A framebuffer the shaders draw into, `size` device pixels."""

    framebuffer: int
    size: tuple[int, int]


# Part of what a shader draws into, as glViewport takes it: x and y of its first pixel, width and
# height.
type Region = tuple[int, int, int, int]


def cut_to(region: Region | None) -> None:
    """Lets the draws that follow reach only `region` of what they draw into, or all of it."""
    if region is None:
        GL.glDisable(GL.GL_SCISSOR_TEST)
    else:
        GL.glEnable(GL.GL_SCISSOR_TEST)
        GL.glScissor(*region)


# Textures and framebuffers let go of since GL was last reached, deleted then: they can be let go
# of by whichever thread drops the last hold on them, and GL is reached from the frames only.
_UNWANTED: list[int] = []
_UNWANTED_FRAMEBUFFERS: list[int] = []


def let_go(*textures: int) -> None:
    """Has textures nothing holds any more deleted on a frame to come (free_textures)."""
    _UNWANTED.extend(textures)


class ChunkTexture:
    """A chunk's texture made by the graphics card (StandShader.stand), shown like any
    texture imgui made and deleted once nothing holds it, with the `near` sides of the bridges
    in it, if there are any, for what is drawn over the chunk before them."""

    def __init__(self, texture: int, near: NearSides | None = None) -> None:
        self._texture = texture
        self.near = near

    def texture_id(self) -> int:
        return self._texture

    def __del__(self) -> None:
        let_go(self._texture)


@dataclass(frozen=True)
class NearSides:
    """The near sides of the bridges in a chunk's texture, which stand before the trains on them
    (TrackShapes.near), on a texture of their own, and the part of the chunk's they lie over, as
    shares of its width and height: left, top, right and bottom."""

    texture: ChunkTexture
    box: tuple[float, float, float, float]


def free_textures() -> None:
    """Deletes the textures let go of and the framebuffers of render targets nothing holds any
    more; called from the frames."""
    if _UNWANTED:
        unwanted = [_UNWANTED.pop() for _ in range(len(_UNWANTED))]
        GL.glDeleteTextures(len(unwanted), unwanted)
    if _UNWANTED_FRAMEBUFFERS:
        unwanted = [_UNWANTED_FRAMEBUFFERS.pop() for _ in range(len(_UNWANTED_FRAMEBUFFERS))]
        GL.glDeleteFramebuffers(len(unwanted), unwanted)


class RenderTarget:
    """A texture the shaders draw into, with its framebuffer: of bytes, or of floats where
    `floats`, for what is worked on before it is shown. Both are deleted once nothing holds it,
    as a game left behind holds some as big as the window."""

    texture = 0
    framebuffer = 0

    def __init__(self, floats: bool = False) -> None:
        self.framebuffer = GL.glGenFramebuffers(1)
        self.size = (0, 0)
        self._form = (GL.GL_RGBA32F, GL.GL_FLOAT) if floats else (GL.GL_RGBA8, GL.GL_UNSIGNED_BYTE)

    def fit(self, width: int, height: int) -> bool:
        """Makes the texture this size; returns whether it had to be made anew."""
        if self.size == (width, height):
            return False
        if self.texture:
            GL.glDeleteTextures(1, [self.texture])
        self.texture = new_texture()
        internal, kind = self._form
        GL.glTexImage2D(GL.GL_TEXTURE_2D, 0, internal, width, height, 0, GL.GL_RGBA, kind, None)
        saved = GL.glGetIntegerv(GL.GL_FRAMEBUFFER_BINDING)
        GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, self.framebuffer)
        GL.glFramebufferTexture2D(
            GL.GL_FRAMEBUFFER, GL.GL_COLOR_ATTACHMENT0, GL.GL_TEXTURE_2D, self.texture, 0
        )
        complete = GL.glCheckFramebufferStatus(GL.GL_FRAMEBUFFER) == GL.GL_FRAMEBUFFER_COMPLETE
        GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, int(saved))
        if not complete:
            raise RuntimeError("The graphics card can't draw into this texture")
        self.size = (width, height)
        return True

    def __del__(self) -> None:
        let_go(self.texture)
        _UNWANTED_FRAMEBUFFERS.append(self.framebuffer)


def copy_moved(source: RenderTarget, target: RenderTarget, x: int, y: int) -> None:
    """Copies what `source` holds into `target`, as big, moved by (`x`, `y`) pixels, leaving out
    what falls beside it."""
    width, height = target.size
    size = width - abs(x), height - abs(y)
    with gl_state_kept():
        GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, source.framebuffer)
        GL.glBindTexture(GL.GL_TEXTURE_2D, target.texture)
        to, at = (max(x, 0), max(y, 0)), (max(-x, 0), max(-y, 0))
        GL.glCopyTexSubImage2D(GL.GL_TEXTURE_2D, 0, *to, *at, *size)


def use(program: int, uniforms: dict[str, tuple[str, tuple]], inputs: tuple[int, ...]) -> None:
    """Draws with `program` from now on, with these uniforms, reading `inputs` from texture
    units 0 on; for use inside gl_state_kept. A program keeps its uniforms, so only those that
    changed since it last drew are told: every call into the browser's GL is dear."""
    global _bound
    GL.glUseProgram(program)
    told = _TOLD.setdefault(program, {})
    for name, value in uniforms.items():
        if told.get(name) == value:
            continue
        told[name] = value
        kind, values = value
        at = uniform(program, name)
        match kind:
            case "1i":
                GL.glUniform1i(at, *values)
            case "2i":
                GL.glUniform2i(at, *values)
            case "1f":
                GL.glUniform1f(at, *values)
            case "2f":
                GL.glUniform2f(at, *values)
            case "4f":
                GL.glUniform4f(at, *values)
            case "m2":
                matrix = np.array(values, np.float32)
                GL.glUniformMatrix2fv(at, 1, GL.GL_FALSE, matrix)
    for unit, texture in enumerate(inputs):
        GL.glActiveTexture(GL.GL_TEXTURE0 + unit)
        GL.glBindTexture(GL.GL_TEXTURE_2D, texture)
    _unbind(len(inputs))
    _bound = len(inputs)
    # Whatever is made from here on binds in the place of the first, which each program reads.
    GL.glActiveTexture(GL.GL_TEXTURE0)


# What each program was last told its uniforms are, and how many texture units the last one read.
_TOLD: dict[int, dict[str, tuple[str, tuple]]] = {}
_bound = 0


def _unbind(first: int) -> None:
    """Takes the textures read last off the units from `first` on, as a program may not draw into
    one a unit it reads still holds."""
    for unit in range(first, _bound):
        GL.glActiveTexture(GL.GL_TEXTURE0 + unit)
        GL.glBindTexture(GL.GL_TEXTURE_2D, 0)


# Where each program's uniforms are, by program and name, found once: a program's uniforms stay
# where they are, and asking GL each time cost a call per uniform every frame.
_UNIFORMS: dict[tuple[int, str], int] = {}


def uniform(program: int, name: str) -> int:
    """Where the program's uniform of this name is."""
    key = (program, name)
    at = _UNIFORMS.get(key)
    if at is None:
        at = _UNIFORMS[key] = int(GL.glGetUniformLocation(program, name))
    return at


def new_texture() -> int:
    texture = GL.glGenTextures(1)
    GL.glBindTexture(GL.GL_TEXTURE_2D, texture)
    GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MIN_FILTER, GL.GL_NEAREST)
    GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MAG_FILTER, GL.GL_NEAREST)
    GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_WRAP_S, GL.GL_CLAMP_TO_EDGE)
    GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_WRAP_T, GL.GL_CLAMP_TO_EDGE)
    return texture


def gl_program(vertex: str, fragment: str) -> int:
    """The program of these two shaders, compiled and linked: one begun earlier
    (begin_programs) if there is one, else a new one."""
    program, shaders = _BEGUN.pop((vertex, fragment), None) or _begun(vertex, fragment)
    if not GL.glGetProgramiv(program, GL.GL_LINK_STATUS):
        for shader in shaders:
            if not GL.glGetShaderiv(shader, GL.GL_COMPILE_STATUS):
                raise RuntimeError(GL.glGetShaderInfoLog(shader))
        raise RuntimeError(GL.glGetProgramInfoLog(program))
    return program


def begin_programs(sources: list[tuple[str, str]]) -> None:
    """Begins compiling and linking a program for each pair of vertex and fragment shaders,
    without waiting for it: the graphics card works on them meanwhile, so the gl_program that
    later takes each waits little or not at all. Only in a real window, whose OpenGL can."""
    if GL is None:
        return
    for vertex, fragment in sources:
        if (vertex, fragment) not in _BEGUN:
            _BEGUN[(vertex, fragment)] = _begun(vertex, fragment)


# The programs begun ahead of being wanted, by their shaders' sources, with their shaders.
_BEGUN: dict[tuple[str, str], tuple[int, list[int]]] = {}


def _begun(vertex: str, fragment: str) -> tuple[int, list[int]]:
    program = GL.glCreateProgram()
    shaders = []
    for kind, source in ((GL.GL_VERTEX_SHADER, vertex), (GL.GL_FRAGMENT_SHADER, fragment)):
        shader = GL.glCreateShader(kind)
        GL.glShaderSource(shader, source)
        GL.glCompileShader(shader)
        GL.glAttachShader(program, shader)
        shaders.append(shader)
    GL.glLinkProgram(program)
    return program, shaders


# Whether the state imgui draws with is being kept already (gl_state_kept).
_keeping = False


@contextmanager
def gl_state_kept() -> Iterator[None]:
    """Puts the GL state imgui draws with back once what is inside has drawn; inside another, it
    leaves that to the outer one, so many passes in a row ask for and put back the state once."""
    global _bound, _keeping
    if _keeping:
        yield
        return
    saved = saved_gl_state()
    _keeping = True
    try:
        yield
    finally:
        _keeping = False
        _unbind(1)
        _bound = 0
        restore_gl_state(saved)


def saved_gl_state() -> tuple:
    return (
        int(GL.glGetIntegerv(GL.GL_FRAMEBUFFER_BINDING)),
        tuple(int(v) for v in GL.glGetIntegerv(GL.GL_VIEWPORT)),
        int(GL.glGetIntegerv(GL.GL_CURRENT_PROGRAM)),
        int(GL.glGetIntegerv(GL.GL_VERTEX_ARRAY_BINDING)),
        int(GL.glGetIntegerv(GL.GL_ACTIVE_TEXTURE)),
        bool(GL.glIsEnabled(GL.GL_BLEND)),
        bool(GL.glIsEnabled(GL.GL_SCISSOR_TEST)),
    )


def restore_gl_state(saved: tuple) -> None:
    framebuffer, viewport, program, vao, active, blend, scissor = saved
    GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, framebuffer)
    GL.glViewport(*viewport)
    GL.glUseProgram(program)
    GL.glBindVertexArray(vao)
    for unit in range(7, 0, -1):
        GL.glActiveTexture(GL.GL_TEXTURE0 + unit)
        GL.glBindTexture(GL.GL_TEXTURE_2D, 0)
    GL.glActiveTexture(active)
    if blend:
        GL.glEnable(GL.GL_BLEND)
    if scissor:
        GL.glEnable(GL.GL_SCISSOR_TEST)
    else:
        GL.glDisable(GL.GL_SCISSOR_TEST)
