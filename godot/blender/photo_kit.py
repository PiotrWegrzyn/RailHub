"""A studio in Blender for photographing what grows: the game's camera angle, its sun and its sky, each on its own.

The camera of the game never turns, so a picture of a real plant is as good as the plant. How much of the sun and how
much of the sky it gets are photographed apart, for the game's own light and shades to fall on it.
"""

import math
import os
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
OUT = HERE / "textures"
KEPT = HERE / "shots" / "meadow"
PITCH = math.atan(1 / math.sqrt(2))
SUN = np.array([-0.62, -0.34, 0.80]) / np.linalg.norm([-0.62, -0.34, 0.80])
SUNNY = 0.6
"""How much of the light on open ground comes from the sun, the rest from the sky."""


def linear(c: tuple[int, int, int]) -> np.ndarray:
    a = np.array(c) / 255
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def shown(rgb: np.ndarray) -> np.ndarray:
    """Light as a picture file keeps it."""
    return np.where(
        rgb <= 0.0031308, rgb * 12.92, 1.055 * np.maximum(rgb, 0.0031308) ** (1 / 2.4) - 0.055
    )


def save(a: np.ndarray, name: str) -> None:
    from PIL import Image

    Image.fromarray(np.uint8(np.round(np.clip(a, 0, 1) * 255))).save(OUT / name, optimize=True)
    print(name, a.shape[1], "x", a.shape[0], (OUT / name).stat().st_size)


class Studio:
    """An empty Blender scene with the game's camera, sun and sky."""

    def __init__(self) -> None:
        import bpy
        from mathutils import Vector

        self.bpy = bpy
        self.scene = scene = bpy.context.scene
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o)
        scene.render.engine = "CYCLES"
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "METAL"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = d.type == "METAL"
        scene.cycles.device = "GPU"
        scene.cycles.use_denoising = False
        scene.cycles.max_bounces = 5
        scene.cycles.diffuse_bounces = 4
        scene.cycles.transmission_bounces = 4
        scene.cycles.use_adaptive_sampling = False
        scene.cycles.pixel_filter_type = "BLACKMAN_HARRIS"
        scene.cycles.filter_width = 1.3
        scene.view_settings.view_transform = "Raw"
        scene.render.film_transparent = True
        scene.render.image_settings.file_format = "OPEN_EXR"
        scene.render.image_settings.color_depth = "32"
        scene.render.image_settings.color_mode = "RGBA"
        scene.world = bpy.data.worlds.new("sky")
        scene.world.use_nodes = True
        self.sky = scene.world.node_tree.nodes["Background"]
        self.lamp = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        self.lamp.data.angle = math.radians(1.6)
        self.lamp.rotation_euler = Vector(-SUN).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(self.lamp)
        self.cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        self.cam.data.type = "ORTHO"
        self.cam.data.clip_end = 200.0
        scene.collection.objects.link(self.cam)
        scene.camera = self.cam
        self.layer = scene.view_layers[0]

    def matte(self, name: str, back: float, through: float = 0.0, paint: str = "") -> object:
        """A stuff that gives back so much of the light and lets so much through, times what the points' own `paint` says."""
        m = self.bpy.data.materials.new(name)
        m.use_nodes = True
        t = m.node_tree
        t.nodes.clear()
        end = t.nodes.new("ShaderNodeOutputMaterial")
        own = t.nodes.new("ShaderNodeAttribute")
        own.attribute_name = paint
        both = t.nodes.new("ShaderNodeAddShader")
        for k, (kind, much) in enumerate(
            (("ShaderNodeBsdfDiffuse", back), ("ShaderNodeBsdfTranslucent", through))
        ):
            node = t.nodes.new(kind)
            node.inputs["Color"].default_value = (much, much, much, 1)
            if paint:
                times = t.nodes.new("ShaderNodeVectorMath")
                times.operation = "SCALE"
                times.inputs["Scale"].default_value = much
                t.links.new(own.outputs["Color"], times.inputs[0])
                t.links.new(times.outputs[0], node.inputs["Color"])
            t.links.new(node.outputs[0], both.inputs[k])
        t.links.new(both.outputs[0], end.inputs["Surface"])
        return m

    def glow(self, name: str, paint: str) -> object:
        """A stuff that shows the points' own `paint` whatever the light."""
        m = self.bpy.data.materials.new(name)
        m.use_nodes = True
        t = m.node_tree
        t.nodes.clear()
        end = t.nodes.new("ShaderNodeOutputMaterial")
        lit = t.nodes.new("ShaderNodeEmission")
        own = t.nodes.new("ShaderNodeAttribute")
        own.attribute_name = paint
        t.links.new(own.outputs["Color"], lit.inputs["Color"])
        t.links.new(lit.outputs[0], end.inputs["Surface"])
        return m

    def mesh(
        self,
        name: str,
        verts: np.ndarray,
        faces: np.ndarray,
        paints: dict[str, np.ndarray],
        stuff: object,
        smooth: bool = True,
    ) -> object:
        """Faces of one number of corners, each point with its own grey or colour under every name of `paints`."""
        me = self.bpy.data.meshes.new(name)
        me.vertices.add(len(verts))
        me.vertices.foreach_set("co", verts.astype(np.float32).ravel())
        me.loops.add(faces.size)
        me.loops.foreach_set("vertex_index", faces.astype(np.int32).ravel())
        me.polygons.add(len(faces))
        me.polygons.foreach_set(
            "loop_start", np.arange(0, faces.size, faces.shape[1], dtype=np.int32)
        )
        me.polygons.foreach_set("loop_total", np.full(len(faces), faces.shape[1], np.int32))
        me.polygons.foreach_set("use_smooth", np.full(len(faces), smooth))
        for named, values in paints.items():
            rgb = np.repeat(values[:, None], 3, 1) if values.ndim == 1 else values
            a = me.attributes.new(named, "FLOAT_COLOR", "POINT")
            a.data.foreach_set("color", np.c_[rgb, np.ones(len(rgb))].astype(np.float32).ravel())
        me.update()
        me.materials.append(stuff)
        return me

    def put(self, me: object, at: tuple[float, float, float] = (0, 0, 0)) -> object:
        o = self.bpy.data.objects.new(me.name, me)
        o.location = at
        self.scene.collection.objects.link(o)
        return o

    def floor(self, stuff: object, lo: tuple[float, float], hi: tuple[float, float]) -> object:
        me = self.bpy.data.meshes.new("floor")
        me.from_pydata(
            [(lo[0], lo[1], 0), (hi[0], lo[1], 0), (hi[0], hi[1], 0), (lo[0], hi[1], 0)],
            [],
            [(0, 1, 2, 3)],
        )
        me.materials.append(stuff)
        return self.put(me)

    def drop(self, *objects: object) -> None:
        for o in objects:
            self.bpy.data.objects.remove(o)

    def aim(self, wide: float, deep: float, px: tuple[int, int]) -> None:
        """Looks at a patch of ground `wide` by `deep` metres from the origin, filling the picture with it."""
        from mathutils import Matrix, Vector

        render = self.scene.render
        render.resolution_x, render.resolution_y = px
        render.resolution_percentage = 100
        ratio = (deep * math.sin(PITCH) / wide) * px[0] / px[1]
        render.pixel_aspect_x = max(1.0, 1 / ratio)
        render.pixel_aspect_y = max(1.0, ratio)
        self.cam.data.sensor_fit = "HORIZONTAL"
        self.cam.data.ortho_scale = wide
        back = Vector((0, -math.cos(PITCH), math.sin(PITCH)))
        self.cam.matrix_world = (
            Matrix.Translation(Vector((wide / 2, deep / 2, 0)) + back * 60)
            @ back.to_track_quat("Z", "Y").to_matrix().to_4x4()
        )

    def light(self, sun: bool, white: bool) -> None:
        """Open ground gives back as much light as it does in broad daylight, from the sun or from a white sky."""
        self.lamp.data.energy = 1.0 / SUN[2] * math.pi if sun else 0.0
        self.sky.inputs[0].default_value = (1, 1, 1, 1) if white else (0, 0, 0, 1)

    def shoot(self, samples: int, level: float = 1.0) -> np.ndarray:
        self.scene.cycles.samples = samples
        path = KEPT / f"shot-{os.getpid()}.exr"
        self.scene.render.filepath = str(path)
        self.bpy.ops.render.render(write_still=True)
        img = self.bpy.data.images.load(str(path))
        a = np.empty(img.size[0] * img.size[1] * 4, np.float32)
        img.pixels.foreach_get(a)
        a = a.reshape(img.size[1], img.size[0], 4)[::-1].copy()
        self.bpy.data.images.remove(img)
        path.unlink()
        a[..., :3] *= level
        return a

    def in_sun_and_sky(self, samples: int, level: float = 1.0) -> tuple[np.ndarray, np.ndarray]:
        self.light(True, False)
        sun = self.shoot(samples, level)
        self.light(False, True)
        return sun, self.shoot(samples, level)

    def painted(self, stuff: object, samples: int) -> np.ndarray:
        """The same picture in the colours of `stuff` alone."""
        self.layer.material_override = stuff
        self.light(False, False)
        a = self.shoot(samples)
        self.layer.material_override = None
        return a
