"""What of every model of the Godot trial can be seen at all, so that the scene need not draw the rest.

The camera never turns and neither does the sun. So most of what a model is made of never shows: its back, what stands behind something
else of it or of its neighbours, what lies in the ground. It costs the graphics card as much as what does show, once for the picture and
once more for the shadows. Here each model is looked at from the camera's side and from the sun's, a centimetre or two to a pixel, every
triangle in a colour of its own, and `seen.gd` leaves out what turns up in neither picture. What the player sees stays the same.

What stands in a district is looked at where it stands, among its neighbours. A model that stands on many a map, such as a home or a
station, is looked at alone in each of the four ways it can face.

    uv run python godot/blender/seen.py

Run it again whenever one of those models or a layout has changed, after Godot has taken it in (`godot --headless --path godot
--import`): it reads the models as Godot holds them, in an order of its own. Until then what has changed is drawn whole, and so is all of a
district that it stands in.
"""

from __future__ import annotations

import ctypes
import hashlib
import json
import math
import struct
import subprocess
import tempfile
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import NamedTuple

import numpy as np

GODOT = Path(__file__).resolve().parent.parent
MODELS = ("home_house*", "home_tenement*", "home_flats*", "farmstead_*", "station_l?", "bridge_*")
"""What `_stand` in main.gd puts up facing one of four ways."""
FACING = (45.0, 135.0, 225.0, 315.0)
PITCH = math.atan(1 / math.sqrt(2))
CAMERA = np.array([0.0, math.sin(PITCH), math.cos(PITCH)])
SUN = np.array([-0.62, 0.80, 0.34]) / math.hypot(-0.62, 0.80, 0.34)
FINEST, SHADED = 0.01, 0.02
"""Metres to a pixel of the camera's pictures and of the sun's, whose shadows are never as sharp."""
TILE = 4096
LONGEST = 65535
"""As long as a stretch can be told of in two bytes."""
UNDER = -0.03
"""How low what lies under a town's level ground begins."""

DUMP = """
extends SceneTree

func _initialize() -> void:
	var out := OS.get_environment("OUT")
	var told := []
	for path: String in OS.get_environment("MODELS").split(","):
		var node: Node = (load("res://models/%s.glb" % path) as PackedScene).instantiate()
		for part in node.find_children("*", "MeshInstance3D", true, false):
			var mesh: Mesh = (part as MeshInstance3D).mesh
			if not (part as Node3D).transform.is_equal_approx(Transform3D.IDENTITY):
				continue
			for s in mesh.get_surface_count():
				var arrays := mesh.surface_get_arrays(s)
				var look := mesh.surface_get_material(s) as BaseMaterial3D
				var corners := (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).to_byte_array()
				var index := arrays[Mesh.ARRAY_INDEX] as PackedInt32Array
				told.append([path, String(part.name), s, hash([arrays[Mesh.ARRAY_VERTEX], index]), look != null and look.cull_mode == BaseMaterial3D.CULL_DISABLED, look != null and look.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED])
				var file := FileAccess.open("%s/%d.corners" % [out, told.size() - 1], FileAccess.WRITE)
				file.store_buffer(corners)
				file = FileAccess.open("%s/%d.index" % [out, told.size() - 1], FileAccess.WRITE)
				file.store_buffer(index.to_byte_array())
		node.free()
	FileAccess.open(out + "/told.json", FileAccess.WRITE).store_string(JSON.stringify(told))
	quit()
"""


class Surface(NamedTuple):
    model: str
    part: str
    number: int
    mark: int
    both_sides: bool
    clear: bool
    corners: np.ndarray
    """Three corners of each triangle, in the model's own metres."""


def held() -> dict[tuple[str, str], list[Surface]]:
    """Every mesh of the models as Godot holds it, by its model and its name."""
    names = sorted({p.stem for some in MODELS for p in (GODOT / "models").glob(f"{some}.glb")}) + [
        "things"
    ]
    found: dict[tuple[str, str], list[Surface]] = {}
    with tempfile.TemporaryDirectory() as folder:
        script = Path(folder) / "dump.gd"
        script.write_text(DUMP)
        env = {
            "OUT": folder,
            "MODELS": ",".join(names),
            "PATH": "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin",
            "HOME": str(Path.home()),
        }
        subprocess.run(
            ["godot", "--headless", "--path", GODOT, "--script", script],
            env=env,
            check=True,
            capture_output=True,
        )
        for k, (model, part, number, mark, both, clear) in enumerate(
            json.loads((Path(folder) / "told.json").read_text())
        ):
            at = np.fromfile(Path(folder) / f"{k}.corners", "<f4").reshape(-1, 3)
            index = np.fromfile(Path(folder) / f"{k}.index", "<i4").reshape(-1, 3)
            found.setdefault((model, part), []).append(
                Surface(model, part, number, int(mark), both, clear, at[index].astype(np.float64))
            )
    return found


class Eye:
    """Draws triangles from one side, each in its own number, and tells which of them are in the picture."""

    VERTEX = """#version 410 core
    in vec3 at; uniform vec4 frame; uniform vec2 deep;
    void main() { gl_Position = vec4((at.xy - frame.xy) * frame.zw - 1.0, 1.0 - 2.0 * (at.z - deep.x) * deep.y, 1.0); }"""
    FRAGMENT = """#version 410 core
    out uint number; void main() { number = uint(gl_PrimitiveID) + 1u; }"""

    def __init__(self) -> None:
        cgl = ctypes.CDLL("/System/Library/Frameworks/OpenGL.framework/OpenGL")
        wanted = (ctypes.c_int * 4)(99, 0x3200, 73, 0)
        form, count, context = ctypes.c_void_p(), ctypes.c_int(), ctypes.c_void_p()
        assert cgl.CGLChoosePixelFormat(wanted, ctypes.byref(form), ctypes.byref(count)) == 0
        assert cgl.CGLCreateContext(form, None, ctypes.byref(context)) == 0
        assert cgl.CGLSetCurrentContext(context) == 0
        from OpenGL import GL

        self.gl = GL
        self.program = GL.glCreateProgram()
        for kind, text in (
            (GL.GL_VERTEX_SHADER, self.VERTEX),
            (GL.GL_FRAGMENT_SHADER, self.FRAGMENT),
        ):
            shader = GL.glCreateShader(kind)
            GL.glShaderSource(shader, text)
            GL.glCompileShader(shader)
            assert GL.glGetShaderiv(shader, GL.GL_COMPILE_STATUS), GL.glGetShaderInfoLog(shader)
            GL.glAttachShader(self.program, shader)
        GL.glLinkProgram(self.program)
        GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, GL.glGenFramebuffers(1))
        for form, kind, what, where in (
            (GL.GL_R32UI, GL.GL_RED_INTEGER, GL.GL_UNSIGNED_INT, GL.GL_COLOR_ATTACHMENT0),
            (GL.GL_DEPTH_COMPONENT32F, GL.GL_DEPTH_COMPONENT, GL.GL_FLOAT, GL.GL_DEPTH_ATTACHMENT),
        ):
            sheet = GL.glGenTextures(1)
            GL.glBindTexture(GL.GL_TEXTURE_2D, sheet)
            GL.glTexImage2D(GL.GL_TEXTURE_2D, 0, form, TILE, TILE, 0, kind, what, None)
            GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MIN_FILTER, GL.GL_NEAREST)
            GL.glFramebufferTexture2D(GL.GL_FRAMEBUFFER, where, GL.GL_TEXTURE_2D, sheet, 0)
        assert GL.glCheckFramebufferStatus(GL.GL_FRAMEBUFFER) == GL.GL_FRAMEBUFFER_COMPLETE
        GL.glBindVertexArray(GL.glGenVertexArrays(1))
        GL.glBindBuffer(GL.GL_ARRAY_BUFFER, GL.glGenBuffers(1))
        GL.glEnableVertexAttribArray(GL.glGetAttribLocation(self.program, "at"))
        GL.glVertexAttribPointer(
            GL.glGetAttribLocation(self.program, "at"), 3, GL.GL_FLOAT, False, 0, None
        )
        GL.glViewport(0, 0, TILE, TILE)
        GL.glEnable(GL.GL_DEPTH_TEST)
        GL.glUseProgram(self.program)

    def shows(
        self, triangles: np.ndarray, both_sides: np.ndarray, way: np.ndarray, pixel: float
    ) -> np.ndarray:
        """Which triangles show, seen from `way`. Those with one side only do not show from behind and hide nothing there."""
        gl = self.gl
        right = np.cross([0.0, 1.0, 0.0], way)
        right /= np.linalg.norm(right)
        flat = triangles @ np.stack([right, np.cross(way, right), way], 1)
        a, b, c = flat[:, 0], flat[:, 1], flat[:, 2]
        # Godot's faces run clockwise
        area = (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1]) - (c[:, 1] - a[:, 1]) * (b[:, 0] - a[:, 0])
        drawn = np.flatnonzero((area > 0) | (both_sides & (area != 0)))
        flat = flat[drawn]
        lo, hi = flat.min((0, 1)), flat.max((0, 1))
        flat -= lo
        size = hi - lo
        gl.glBufferData(gl.GL_ARRAY_BUFFER, flat.astype(np.float32), gl.GL_STATIC_DRAW)
        gl.glUniform2f(gl.glGetUniformLocation(self.program, "deep"), -1.0, 1.0 / (size[2] + 2.0))
        seen = np.zeros(len(flat) + 1, bool)
        wide = TILE * pixel
        frame = gl.glGetUniformLocation(self.program, "frame")
        for j in range(math.ceil((size[1] + pixel) / wide)):
            for i in range(math.ceil((size[0] + pixel) / wide)):
                for step in (0.0, 0.5):
                    gl.glClearBufferuiv(gl.GL_COLOR, 0, [0, 0, 0, 0])
                    gl.glClearBufferfv(gl.GL_DEPTH, 0, [1.0])
                    gl.glUniform4f(
                        frame,
                        i * wide - step * pixel,
                        j * wide - step * pixel,
                        2.0 / wide,
                        2.0 / wide,
                    )
                    gl.glDrawArrays(gl.GL_TRIANGLES, 0, 3 * len(flat))
                    picture = gl.glReadPixels(
                        0, 0, TILE, TILE, gl.GL_RED_INTEGER, gl.GL_UNSIGNED_INT
                    )
                    seen[np.frombuffer(picture, np.uint32)] = True
        shown = np.zeros(len(triangles), bool)
        shown[drawn[seen[1:]]] = True
        return shown


eye: Eye | None = None


def turned(degrees: float) -> np.ndarray:
    a = math.radians(degrees)
    return np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])


def on_map(x: float, y: float) -> np.ndarray:
    """Where a spot of the map lies in the scene, as `_sq_world` in main.gd has it."""
    return np.array([x + y, 0.0, y - x]) * math.sqrt(0.5)


class Piece(NamedTuple):
    triangles: np.ndarray
    both_sides: bool


def together(pieces: list[Piece]) -> tuple[np.ndarray, np.ndarray]:
    return np.concatenate([p.triangles for p in pieces]), np.repeat(
        [p.both_sides for p in pieces], [len(p.triangles) for p in pieces]
    )


def looked_at(solid: list[Piece], fine: list[Piece], ground: bool) -> list[list[np.ndarray]]:
    """What the camera sees of each of `solid`, then of each of `fine`, which are seen up close alone and must not hide what they lie on,
    and what the sun sees of each of `solid`, which alone throw shade."""
    global eye
    eye = eye or Eye()
    ends = np.cumsum([len(p.triangles) for p in solid])
    all_solid, sides = together(solid)
    if ground:
        (x0, _, z0), (x1, _, z1) = all_solid.min((0, 1)) - 1.0, all_solid.max((0, 1)) + 1.0
        p, q, r, s = ([x0, UNDER, z0], [x1, UNDER, z0], [x1, UNDER, z1], [x0, UNDER, z1])
        all_solid = np.concatenate([all_solid, [[p, q, r], [p, r, s]]])
        sides = np.append(sides, [True, True])
    seen = eye.shows(all_solid, sides, CAMERA, FINEST)
    lit = eye.shows(all_solid, sides, SUN, SHADED)
    close: list[np.ndarray] = []
    if fine:
        small, small_sides = together(fine)
        near = eye.shows(
            np.concatenate([all_solid, small]), np.append(sides, small_sides), CAMERA, FINEST
        )[len(all_solid) :]
        close = np.split(near, np.cumsum([len(p.triangles) for p in fine])[:-1])
    return [np.split(seen[: ends[-1]], ends[:-1]), close, np.split(lit[: ends[-1]], ends[:-1])]


def of_district(things: list[Piece], homes: list[Piece]) -> list[np.ndarray]:
    seen, _, lit = looked_at(things + homes, [], True)
    return seen[: len(things)] + lit[: len(things)]


def of_model(solid: list[Surface], fine: list[Surface], facing: float) -> list[list[np.ndarray]]:
    """What shows of a model's surfaces when it faces one way. Glass is left whole and hides nothing."""
    turn = turned(facing).T
    dense = [
        [Piece(s.corners @ turn, s.both_sides) for s in some if not s.clear]
        for some in (solid, fine)
    ]
    seen, close, lit = looked_at(*dense, solid[0].model.startswith("home_"))
    told = []
    for some, shown in ((solid, seen), (fine, close), (solid, lit)):
        left = iter(shown)
        told.append([np.ones(len(s.corners), bool) if s.clear else next(left) for s in some])
    return told


class Stretches:
    """Which triangles show: how many stretches of them there are, then for each how many are left out before it and how many it has.
    A single triangle left out between two that show is drawn along, for a stretch less."""

    def __init__(self) -> None:
        self.told = bytearray()
        self.many = 0

    def add(self, shown: np.ndarray) -> int:
        shown = shown.copy()
        shown[1:-1] |= shown[:-2] & shown[2:]
        edges = np.flatnonzero(np.diff(np.concatenate([[False], shown, [False]]).astype(np.int8)))
        long = np.diff(edges, prepend=0)
        for k in np.flatnonzero(long > LONGEST)[::-1]:
            long = np.concatenate(
                [
                    long[:k],
                    *[[LONGEST, 0]] * (long[k] // LONGEST),
                    [long[k] % LONGEST],
                    long[k + 1 :],
                ]
            )
        at = len(self.told)
        self.told += struct.pack("<I", len(long) // 2) + long.astype("<u2").tobytes()
        self.many += len(long) // 2
        return at


def main() -> None:
    meshes = held()
    layouts = {name: (GODOT / name).read_bytes() for name in ("districts.json", "orchards.json")}
    told: dict = {
        "camera": CAMERA.tolist(),
        "sun": SUN.tolist(),
        "layouts": {name: hashlib.md5(text).hexdigest() for name, text in layouts.items()},
        "districts": {},
        "facing": FACING,
        "models": {},
        "marks": {},
    }
    stretches = Stretches()
    districts = [one for text in layouts.values() for one in json.loads(text)["districts"]]
    names = sorted({model for model, part in meshes if part == "body"})
    with ProcessPoolExecutor(4) as pool:
        looks = {}
        for one in districts:
            things = [
                Piece(
                    meshes["things", name][0].corners * [1, 1, deep] @ turned(45.0 - yaw).T
                    + on_map(x, y)
                    + [0, up, 0],
                    False,
                )
                for name, x, y, yaw, up, deep in one["things"]
            ]
            homes = [
                Piece(s.corners @ turned(135.0 - yaw).T + on_map(x, y) + [0, up, 0], s.both_sides)
                for name, x, y, yaw, up in one["homes"]
                for s in meshes[name, "body"]
            ]
            looks[one["name"]] = pool.submit(of_district, things, homes)
        views = {
            (name, facing): pool.submit(
                of_model, meshes[name, "body"], meshes.get((name, "fine"), []), facing
            )
            for name in names
            for facing in FACING
        }
        for one in districts:
            shown = looks[one["name"]].result()
            told["districts"][one["name"]] = [stretches.add(flags) for flags in shown]
            told["marks"].update(
                {f"things/{name}": [meshes["things", name][0].mark] for name, *_ in one["things"]}
            )
            seen, lit = (
                sum(int(f.sum()) for f in some) / sum(map(len, some))
                for some in (shown[: len(shown) // 2], shown[len(shown) // 2 :])
            )
            print(
                f"{one['name']}: {sum(map(len, shown)) // 2} triangles, the camera sees {seen:.0%} and the sun {lit:.0%}"
            )
        for name in names:
            every = {what: [] for what in ("body", "fine", "shade")}
            told["models"][name] = {what: [] for what in every}
            for facing in FACING:
                for what, flags in zip(every, views[name, facing].result(), strict=True):
                    told["models"][name][what].append([stretches.add(f) for f in flags])
                    every[what] += flags
            told["marks"].update(
                {
                    f"{name}/{part}": [s.mark for s in meshes.get((name, part), [])]
                    for part in ("body", "fine")
                }
            )
            print(
                f"{name}: "
                + ", ".join(
                    f"{what} {np.concatenate(flags).mean():.0%} of {sum(map(len, flags)) // len(FACING)}"
                    for what, flags in every.items()
                    if flags
                )
            )
    head = json.dumps(told, separators=(",", ":")).encode()
    (GODOT / "models" / "seen.bin").write_bytes(
        struct.pack("<II", len(head), len(stretches.told)) + head + zlib.compress(stretches.told, 9)
    )
    print(
        f"seen.bin: {(GODOT / 'models' / 'seen.bin').stat().st_size / 1e6:.1f} MB, {stretches.many} stretches"
    )


if __name__ == "__main__":
    main()
