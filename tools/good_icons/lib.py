"""Small Blender helpers for the goods icons: a lit stage with a shadow on the ground, matte
materials, lathe profiles and fitting the camera round what stands on the stage."""

import itertools
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector


def lin(c):
    """An sRGB colour in 0-255 as linear floats."""

    def one(v):
        v /= 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4

    return tuple(one(v) for v in c)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    for device in prefs.devices:
        device.use = True
    scene.cycles.device = "GPU"
    scene.cycles.samples = 128
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.render.resolution_x = scene.render.resolution_y = 512
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    world = bpy.data.worlds.new("w")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (*lin((206, 214, 226)), 1)
    bg.inputs["Strength"].default_value = 0.55
    return scene


def link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj


def stage(azimuth=-28.0, elevation=30.0, sun=3.2, ground=True):
    """The camera looking down at the middle from `azimuth` degrees round from the front, the sun
    over its left shoulder and a shadow-catching ground."""
    scene = bpy.context.scene
    cam_data = bpy.data.cameras.new("cam")
    cam_data.type = "ORTHO"
    cam = link(bpy.data.objects.new("cam", cam_data))
    az, el = math.radians(azimuth), math.radians(elevation)
    direction = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    cam.location = direction * 20
    cam.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    right = cam.matrix_world.to_3x3() @ Vector((1, 0, 0))
    up = cam.matrix_world.to_3x3() @ Vector((0, 1, 0))
    light_dir = (-right * 0.9 + Vector((0, 0, 1.7)) + direction * 0.5).normalized()
    sun_data = bpy.data.lights.new("sun", "SUN")
    sun_data.energy = sun
    sun_data.angle = math.radians(14)
    sun_data.color = lin((255, 246, 230))
    sun_obj = link(bpy.data.objects.new("sun", sun_data))
    sun_obj.rotation_euler = (-light_dir).to_track_quat("-Z", "Y").to_euler()
    rim_data = bpy.data.lights.new("rim", "SUN")
    rim_data.energy = sun * 0.45
    rim_data.angle = math.radians(20)
    rim_data.color = lin((220, 232, 255))
    rim_dir = (right * 0.8 + up * 0.5 - direction * 0.9).normalized()
    rim = link(bpy.data.objects.new("rim", rim_data))
    rim.rotation_euler = (-rim_dir).to_track_quat("-Z", "Y").to_euler()
    if ground:
        bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
        plane = bpy.context.active_object
        plane.name = "ground"
        plane.is_shadow_catcher = True
    return cam


def material(name, color, rough=0.6, spec=0.35, metal=0.0, coat=0.0, sheen=0.0, sss=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*lin(color), 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = spec
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Sheen Weight"].default_value = sheen
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss
        b.inputs["Subsurface Radius"].default_value = (0.4, 0.15, 0.08)
        b.inputs["Subsurface Scale"].default_value = 0.05
    return m


def bsdf(m):
    return m.node_tree.nodes["Principled BSDF"]


def node(m, kind, **inputs):
    n = m.node_tree.nodes.new(kind)
    for key, value in inputs.items():
        if key.startswith("_"):
            setattr(n, key[1:], value)
        else:
            n.inputs[key].default_value = value
    return n


def wire(m, out, inp):
    m.node_tree.links.new(out, inp)


def coords(m, space="Object", scale=(1, 1, 1), rotation=(0, 0, 0)):
    tc = node(m, "ShaderNodeTexCoord")
    mp = node(m, "ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    mp.inputs["Rotation"].default_value = rotation
    wire(m, tc.outputs[space], mp.inputs["Vector"])
    return mp.outputs["Vector"]


def ramp(m, fac, stops, constant=False):
    r = node(m, "ShaderNodeValToRGB")
    els = r.color_ramp.elements
    if constant:
        r.color_ramp.interpolation = "CONSTANT"
    els[0].position, els[0].color = stops[0][0], (*lin(stops[0][1]), 1)
    els[1].position, els[1].color = stops[-1][0], (*lin(stops[-1][1]), 1)
    for pos, col in stops[1:-1]:
        e = els.new(pos)
        e.color = (*lin(col), 1)
    wire(m, fac, r.inputs["Fac"])
    return r.outputs["Color"]


def bump(m, height, strength=0.3, distance=0.02):
    b = node(m, "ShaderNodeBump", Strength=strength, Distance=distance)
    wire(m, height, b.inputs["Height"])
    wire(m, b.outputs["Normal"], bsdf(m).inputs["Normal"])
    return b


def give(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return obj


def smooth(obj, subdiv=0, auto=None):
    for p in obj.data.polygons:
        p.use_smooth = True
    if subdiv:
        mod = obj.modifiers.new("sub", "SUBSURF")
        mod.levels = mod.render_levels = subdiv
    return obj


def flat(obj):
    for p in obj.data.polygons:
        p.use_smooth = False
    return obj


def bevel(obj, width, segments=3):
    mod = obj.modifiers.new("bevel", "BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    return obj


def mesh_object(name, bm):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return link(bpy.data.objects.new(name, me))


def lathe(name, profile, steps=48, loc=(0, 0, 0), scale=(1, 1, 1), close=True):
    """A body of revolution round Z from (r, z) points, bottom to top."""
    bm = bmesh.new()
    verts = [bm.verts.new((r, 0, z)) for r, z in profile]
    edges = [bm.edges.new((a, b)) for a, b in itertools.pairwise(verts)]
    bmesh.ops.spin(
        bm,
        geom=verts + edges,
        cent=(0, 0, 0),
        axis=(0, 0, 1),
        angle=math.tau,
        steps=steps,
        use_merge=True,
    )
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = mesh_object(name, bm)
    obj.location = loc
    obj.scale = scale
    return obj


def sphere(name, loc, radius, scale=(1, 1, 1), rotation=(0, 0, 0), segments=48, rings=24):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=rings, radius=radius)
    obj = mesh_object(name, bm)
    obj.location, obj.scale, obj.rotation_euler = loc, scale, rotation
    return smooth(obj)


def rock(name, loc, radius, seed, size=(1.0, 0.85, 0.7)):
    """A chunky faceted lump: the hull of a jittered box's corners and a few points on its faces."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    sx, sy, sz = (radius * v for v in size)
    for cx in (-1, 1):
        for cy in (-1, 1):
            for cz in (-1, 1):
                bm.verts.new(
                    (
                        cx * sx * rnd.uniform(0.6, 1.0),
                        cy * sy * rnd.uniform(0.6, 1.0),
                        cz * sz * rnd.uniform(0.6, 1.0),
                    )
                )
    for _ in range(8):
        v = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)))
        k = max(abs(v.x), abs(v.y), abs(v.z))
        v = v / k * rnd.uniform(0.95, 1.12)
        bm.verts.new((v.x * sx, v.y * sy, v.z * sz))
    hull = bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.delete(
        bm,
        geom=[g for g in hull["geom_interior"] if isinstance(g, bmesh.types.BMVert)],
        context="VERTS",
    )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = mesh_object(name, bm)
    obj.location = loc
    return obj


def ico(name, loc, radius, subdiv=1):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    obj = mesh_object(name, bm)
    obj.location = loc
    return obj


def box(name, size, loc=(0, 0, 0), rotation=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    obj = mesh_object(name, bm)
    obj.location, obj.rotation_euler = loc, rotation
    return obj


def cylinder(name, radius, depth, loc=(0, 0, 0), rotation=(0, 0, 0), segments=40, radius2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        segments=segments,
        radius1=radius,
        radius2=radius if radius2 is None else radius2,
        depth=depth,
    )
    obj = mesh_object(name, bm)
    obj.location, obj.rotation_euler = loc, rotation
    for p in obj.data.polygons:
        p.use_smooth = len(p.vertices) == 4
    return obj


def tube(name, points, radius, mat, taper=None, resolution=12):
    """A bevelled curve through points, optionally tapering by (start, end) factors."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius
    cu.bevel_resolution = 6
    cu.use_fill_caps = True
    cu.resolution_u = resolution
    sp = cu.splines.new("POLY" if len(points) < 3 else "NURBS")
    sp.points.add(len(points) - 1)
    for p, co in zip(sp.points, points, strict=False):
        p.co = (*co, 1)
    if len(points) >= 3:
        sp.use_endpoint_u = True
        sp.order_u = min(4, len(points))
    if taper:
        for k, p in enumerate(sp.points):
            t = k / (len(points) - 1)
            p.radius = taper[0] + (taper[1] - taper[0]) * t
    obj = link(bpy.data.objects.new(name, cu))
    cu.materials.append(mat)
    return obj


def join(objs, name):
    """Joins mesh objects into one (keeping their materials)."""
    ctx = bpy.context
    for o in ctx.scene.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    ctx.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    objs[0].name = name
    return objs[0]


def apply_mods(obj):
    ctx = bpy.context
    for o in ctx.scene.objects:
        o.select_set(False)
    obj.select_set(True)
    ctx.view_layer.objects.active = obj
    for mod in list(obj.modifiers):
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return obj


def blend(objs, name, voxel=0.02, smooth_iters=12, factor=0.8):
    """Melts mesh objects into one surface with soft fillets where they meet, like clay."""
    for o in objs:
        apply_mods(o)
    obj = join(objs, name)
    rm = obj.modifiers.new("remesh", "REMESH")
    rm.mode = "VOXEL"
    rm.voxel_size = voxel
    sm = obj.modifiers.new("smooth", "SMOOTH")
    sm.factor = factor
    sm.iterations = smooth_iters
    apply_mods(obj)
    smooth(obj)
    return obj


def jitter(obj, amount, seed):
    rnd = random.Random(seed)
    for v in obj.data.vertices:
        v.co += Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * amount
    return obj


def fit(cam, margin=0.06):
    """Frames the camera round everything on the stage but the ground."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    inv = cam.matrix_world.inverted()
    xs, ys = [], []
    for obj in bpy.context.scene.objects:
        if obj.type not in {"MESH", "CURVE", "META"} or obj.name == "ground":
            continue
        ev = obj.evaluated_get(depsgraph)
        me = ev.to_mesh()
        for v in me.vertices:
            p = inv @ (ev.matrix_world @ v.co)
            xs.append(p.x)
            ys.append(p.y)
        ev.to_mesh_clear()
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    size = max(max(xs) - min(xs), max(ys) - min(ys))
    cam.location = cam.matrix_world @ Vector((cx, cy, 0))
    cam.data.ortho_scale = size * (1 + 2 * margin)


def render(path):
    """The picture, then a quick one of what stands without the ground, for the outline."""
    scene = bpy.context.scene
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    ground = scene.objects.get("ground")
    if ground is not None:
        ground.hide_render = True
    scene.cycles.samples = 16
    scene.cycles.use_denoising = False
    scene.render.filepath = path.replace(".png", ".mask.png")
    bpy.ops.render.render(write_still=True)


def rotate_mesh(obj, angle, axis="Z"):
    obj.data.transform(Matrix.Rotation(angle, 4, axis))
    return obj
