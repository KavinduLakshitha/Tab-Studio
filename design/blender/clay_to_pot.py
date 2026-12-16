"""
Builds the "From clay to pot" scene in Blender and, optionally, renders it.

A lump of clay on a potter's wheel is centred, opened, pulled up and shaped
into a vase with shells pressed into it, then lifted off the wheel. The six
steps match the words in src/data/story.ts. The website scrubs through the
rendered frames as the page scrolls.

Run with Blender 5.x (or the `bpy` Python module):

    blender -b -P design/blender/clay_to_pot.py -- --save out/clay-to-pot.blend
    blender -b -P design/blender/clay_to_pot.py -- --render out/frames --size 640

Frames are written as PNGs named 000.png ... 120.png, one step every 24 frames.
"""

import math
import sys

import bpy
from mathutils import Vector

# ---------------------------------------------------------------------------
# Settings

FRAMES_PER_STEP = 24
STEPS = 6
LAST_FRAME = FRAMES_PER_STEP * (STEPS - 1)  # 120
SEGMENTS = 128  # around the pot
SCALE = 0.01  # the outlines below are in centimetres; Blender works in metres

# The page background (--espresso), so the frames sit on the page without an edge.
PAGE = (0x2E, 0x21, 0x1A)

# Outer outline of each step, base to rim, as (distance from the centre, height) in cm,
# with the wall thickness once the clay is opened (0 = still a closed lump).
STAGES = [
    ([(78, 0), (86, 18), (80, 44), (62, 64), (36, 76), (0, 80)], 0),  # a ball of clay
    ([(64, 0), (66, 20), (60, 52), (48, 78), (28, 96), (0, 102)], 0),  # centred
    ([(66, 0), (70, 20), (70, 44), (68, 66), (64, 82), (60, 88)], 13),  # opened
    ([(56, 0), (58, 32), (57, 76), (55, 118), (53, 154), (52, 162)], 8),  # walls pulled up
    ([(50, 0), (82, 16), (90, 56), (64, 102), (27, 132), (31, 154)], 6),  # shaped
    ([(50, 0), (82, 16), (90, 56), (64, 102), (27, 132), (31, 154)], 6),  # finished, taken home
]

N_OUTER = 56
N_LIP = 5
N_INNER = 30
N_FLOOR = 8
N_BASE = 6


def srgb_to_linear(c):
    c = c / 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rgb(r, g, b, a=1.0):
    return (srgb_to_linear(r), srgb_to_linear(g), srgb_to_linear(b), a)


# ---------------------------------------------------------------------------
# The pot's outline


def catmull_rom(points, per_segment=24):
    """A dense polyline through the points."""
    out = []
    for i in range(len(points) - 1):
        p0 = points[max(i - 1, 0)]
        p1, p2 = points[i], points[i + 1]
        p3 = points[min(i + 2, len(points) - 1)]
        for k in range(per_segment):
            t = k / per_segment
            t2, t3 = t * t, t * t * t
            out.append(tuple(
                0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                       + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3)
                for j in range(2)
            ))
    out.append(points[-1])
    return out


def resample(line, n):
    """n points spaced evenly along a polyline."""
    lengths = [0.0]
    for a, b in zip(line, line[1:]):
        lengths.append(lengths[-1] + math.dist(a, b))
    total = lengths[-1] or 1.0
    out, j = [], 0
    for i in range(n):
        target = total * i / (n - 1)
        while j < len(lengths) - 2 and lengths[j + 1] < target:
            j += 1
        seg = lengths[j + 1] - lengths[j] or 1.0
        t = (target - lengths[j]) / seg
        a, b = line[j], line[j + 1]
        out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def radius_at(line, z):
    for a, b in zip(line, line[1:]):
        if min(a[1], b[1]) <= z <= max(a[1], b[1]):
            t = 0 if a[1] == b[1] else (z - a[1]) / (b[1] - a[1])
            return a[0] + (b[0] - a[0]) * t
    return line[-1][0]


def profile(stage):
    """
    The full outline of one step as a list of (r, z), the same number of points
    for every step: across the base, up the outside, over the lip, down the
    inside and across the floor to the centre.
    """
    outer_points, wall = stage
    dense = catmull_rom(outer_points)
    outer = resample(dense, N_OUTER)
    r0 = outer_points[0][0]
    rim_r, top = outer_points[-1]

    base = [(r0 * i / N_BASE, 0.0) for i in range(N_BASE)]  # centre outwards, up to (not including) the edge

    if wall == 0:
        # Still a closed lump: the inside is folded away into the top.
        lip = [(0.0, top)] * N_LIP
        inner = [(0.0, top)] * N_INNER
        floor = [(0.0, top)] * N_FLOOR
    else:
        lip = []
        for i in range(1, N_LIP + 1):
            a = math.pi * i / (N_LIP + 1)
            lip.append((rim_r - wall / 2 + (wall / 2) * math.cos(a), top + (wall / 2) * math.sin(a) * 0.8))
        floor_z = max(wall * 1.6, 10)
        inner = []
        for i in range(N_INNER):
            z = top - (top - floor_z) * i / (N_INNER - 1)
            inner.append((max(radius_at(dense, z) - wall, 0.5), z))
        r_floor = inner[-1][0]
        floor = [(r_floor * (1 - (i + 1) / N_FLOOR) * 0.999, floor_z) for i in range(N_FLOOR)]

    return base + outer + lip + inner + floor


def revolve(points):
    """Vertices and faces of the outline turned round the vertical axis."""
    verts, faces = [], []
    for r, z in points:
        for k in range(SEGMENTS):
            a = 2 * math.pi * k / SEGMENTS
            verts.append((r * SCALE * math.cos(a), r * SCALE * math.sin(a), z * SCALE))
    for i in range(len(points) - 1):
        for k in range(SEGMENTS):
            a = i * SEGMENTS + k
            b = i * SEGMENTS + (k + 1) % SEGMENTS
            faces.append((a, b, b + SEGMENTS, a + SEGMENTS))
    return verts, faces


# ---------------------------------------------------------------------------
# Materials


def node_material(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    return mat, nodes, mat.node_tree.links, nodes["Principled BSDF"]


def clay_material():
    mat, nodes, links, bsdf = node_material("Clay")

    # 0 = wet grey clay on the wheel, 1 = the finished terracotta pot.
    dry = nodes.new("ShaderNodeValue")
    dry.name = dry.label = "Dryness"
    dry.outputs[0].default_value = 0

    tex = nodes.new("ShaderNodeTexCoord")
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 9
    noise.inputs["Detail"].default_value = 6
    links.new(tex.outputs["Object"], noise.inputs["Vector"])

    colour = nodes.new("ShaderNodeMix")
    colour.data_type = "RGBA"
    colour.inputs["A"].default_value = rgb(132, 117, 106)
    colour.inputs["B"].default_value = rgb(186, 112, 78)
    links.new(dry.outputs[0], colour.inputs["Factor"])

    # A little mottling so the clay doesn't look like plastic.
    mottle = nodes.new("ShaderNodeMix")
    mottle.data_type = "RGBA"
    mottle.blend_type = "MULTIPLY"
    mottle.inputs["Factor"].default_value = 0.18
    links.new(colour.outputs["Result"], mottle.inputs["A"])
    links.new(noise.outputs["Color"], mottle.inputs["B"])
    links.new(mottle.outputs["Result"], bsdf.inputs["Base Color"])

    rough = nodes.new("ShaderNodeMapRange")
    rough.inputs["To Min"].default_value = 0.3  # wet and shiny
    rough.inputs["To Max"].default_value = 0.78  # dry and matt
    links.new(dry.outputs[0], rough.inputs["Value"])
    links.new(rough.outputs["Result"], bsdf.inputs["Roughness"])

    # Throwing rings: soft ridges round the pot left by the fingers.
    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(tex.outputs["Object"], sep.inputs[0])
    rings = nodes.new("ShaderNodeMath")
    rings.operation = "SINE"
    scale = nodes.new("ShaderNodeMath")
    scale.operation = "MULTIPLY"
    scale.inputs[1].default_value = 95
    links.new(sep.outputs["Z"], scale.inputs[0])
    links.new(scale.outputs[0], rings.inputs[0])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.07
    bump.inputs["Distance"].default_value = 0.02
    links.new(rings.outputs[0], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def plain_material(name, colour, roughness, metallic=0.0):
    mat, nodes, links, bsdf = node_material(name)
    bsdf.inputs["Base Color"].default_value = colour
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def wheel_material():
    """Metal wheel head with dried slip on it, so you can see it turn."""
    mat, nodes, links, bsdf = node_material("Wheel head")
    tex = nodes.new("ShaderNodeTexCoord")
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.5
    noise.inputs["Detail"].default_value = 4
    links.new(tex.outputs["Object"], noise.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.45
    ramp.color_ramp.elements[0].color = rgb(86, 78, 72)
    ramp.color_ramp.elements[1].position = 0.7
    ramp.color_ramp.elements[1].color = rgb(112, 100, 90)
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    rough = nodes.new("ShaderNodeMapRange")
    rough.inputs["To Min"].default_value = 0.35
    rough.inputs["To Max"].default_value = 0.85
    links.new(noise.outputs["Fac"], rough.inputs["Value"])
    links.new(rough.outputs["Result"], bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = 0.4
    return mat


# ---------------------------------------------------------------------------
# Scene


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def add_mesh(name, verts, faces, material=None, smooth=True):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    if material:
        mesh.materials.append(material)
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    return obj


def ring_mesh(name, inner, outer, bottom, top, material):
    """A turned ring (or disc when inner = 0) with rounded-off corners left square."""
    pts = [(inner, bottom), (outer, bottom), (outer, top), (inner, top), (inner, bottom)]
    verts, faces = [], []
    for r, z in pts:
        for k in range(SEGMENTS):
            a = 2 * math.pi * k / SEGMENTS
            verts.append((r * math.cos(a), r * math.sin(a), z))
    for i in range(len(pts) - 1):
        for k in range(SEGMENTS):
            a = i * SEGMENTS + k
            b = i * SEGMENTS + (k + 1) % SEGMENTS
            faces.append((a, b, b + SEGMENTS, a + SEGMENTS))
    obj = add_mesh(name, verts, faces, material, smooth=False)
    # Sharp edges between the flat faces, smooth round the curve.
    for p in obj.data.polygons:
        n = p.normal
        p.use_smooth = abs(n.z) < 0.5
    return obj


def key_shape(obj, value_by_frame, key):
    for frame, value in value_by_frame:
        key.value = value
        key.keyframe_insert("value", frame=frame)


def build():
    clear()
    scene = bpy.context.scene
    scene.frame_start = 0
    scene.frame_end = LAST_FRAME
    scene.render.fps = 24

    clay = clay_material()

    # The pot: every step has the same number of points, so each one is a shape key.
    shapes = [profile(s) for s in STAGES]
    verts, faces = revolve(shapes[0])
    pot = add_mesh("Clay", verts, faces, clay)
    pot.shape_key_add(name="Ball of clay")
    keys = []
    for i, pts in enumerate(shapes[1:5], start=1):
        key = pot.shape_key_add(name=f"Step {i + 1}", from_mix=False)
        sv, _ = revolve(pts)
        for v, co in zip(key.data, sv):
            v.co = co
        keys.append(key)

    # Blend from one step to the next: step i is fully on at frame 24 * i.
    for i, key in enumerate(keys, start=1):
        f = FRAMES_PER_STEP * i
        frames = [(f - FRAMES_PER_STEP, 0), (f, 1)]
        if i < len(keys):
            frames.append((f + FRAMES_PER_STEP, 0))
        key_shape(pot, frames, key)

    # The wheel and the pot on it turn together; the pot stops and lifts off at the end.
    turn = bpy.data.objects.new("Turntable", None)
    scene.collection.objects.link(turn)
    pot.parent = turn

    head = ring_mesh("Wheel head", 0, 1.32, -0.12, 0, wheel_material())
    head.parent = turn
    pan_mat = plain_material("Splash pan", rgb(58, 44, 36), 0.55)
    ring_mesh("Splash pan", 1.55, 1.72, -0.55, -0.02, pan_mat)
    ring_mesh("Pan floor", 0, 1.72, -0.6, -0.5, pan_mat)
    ring_mesh("Spindle", 0, 0.5, -0.5, -0.12, plain_material("Spindle", rgb(40, 32, 27), 0.6, 0.6))

    # The wheel turns at a steady speed, then slows to a stop, facing front, for the shells.
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    turn.rotation_euler = (0, 0, 0)
    turn.keyframe_insert("rotation_euler", index=2, frame=0)
    turn.rotation_euler = (0, 0, math.radians(-972))
    turn.keyframe_insert("rotation_euler", index=2, frame=FRAMES_PER_STEP * 3)
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "BEZIER"
    turn.rotation_euler = (0, 0, math.radians(-1080))
    turn.keyframe_insert("rotation_euler", index=2, frame=FRAMES_PER_STEP * 3 + 16)

    # Shells pressed into the finished pot, on the side facing the camera.
    shell_mat = plain_material("Shell", rgb(242, 226, 212), 0.5)
    vase = profile(STAGES[4])
    outer = vase[N_BASE:N_BASE + N_OUTER]
    shells = []
    for n, (z, deg, size) in enumerate([(60, -62, 1.05), (82, -84, 0.85), (48, -96, 1.0), (74, -118, 0.9), (40, -130, 0.8)]):
        # Point on the surface at this height and its outward direction.
        for a, b in zip(outer, outer[1:]):
            if a[1] <= z <= b[1]:
                t = (z - a[1]) / (b[1] - a[1] or 1)
                r = a[0] + (b[0] - a[0]) * t
                dr, dz = b[0] - a[0], b[1] - a[1]
                break
        normal_rz = Vector((dz, -dr)).normalized()
        ang = math.radians(deg)
        outward = Vector((normal_rz.x * math.cos(ang), normal_rz.x * math.sin(ang), normal_rz.y)).normalized()
        pos = Vector((r * SCALE * math.cos(ang), r * SCALE * math.sin(ang), z * SCALE)) + outward * 0.004
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1, location=pos)
        shell = bpy.context.object
        shell.name = f"Shell {n + 1}"
        shell.data.materials.append(shell_mat)
        for p in shell.data.polygons:
            p.use_smooth = True
        shell.rotation_mode = "QUATERNION"
        shell.rotation_quaternion = outward.to_track_quat("Z", "Y")
        full = (0.085 * size, 0.068 * size, 0.024 * size)
        shell.parent = pot
        appear = FRAMES_PER_STEP * 3 + 8 + n * 2
        shell.scale = (0, 0, 0)
        shell.keyframe_insert("scale", frame=appear)
        shell.scale = full
        shell.keyframe_insert("scale", frame=appear + 8)
        shells.append(shell)

    # The clay dries to terracotta over the last two steps.
    dry = clay.node_tree.nodes["Dryness"].outputs[0]
    dry.default_value = 0
    dry.keyframe_insert("default_value", frame=FRAMES_PER_STEP * 4 - 6)
    dry.default_value = 1
    dry.keyframe_insert("default_value", frame=LAST_FRAME - 6)

    # Lift the finished pot off the wheel.
    pot.location = (0, 0, 0)
    pot.keyframe_insert("location", index=2, frame=FRAMES_PER_STEP * 4 + 6)
    pot.location = (0, 0, 0.42)
    pot.keyframe_insert("location", index=2, frame=LAST_FRAME)

    # Camera, a little above the wheel and looking down at it.
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 66
    cam = bpy.data.objects.new("Camera", cam_data)
    scene.collection.objects.link(cam)
    cam.location = (0, -7.4, 2.5)
    target = Vector((0, 0, 0.72))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam

    # Lights: a warm key from the front left, a soft rim from behind, a dim fill.
    def area(name, loc, power, size, colour):
        data = bpy.data.lights.new(name, "AREA")
        data.energy = power
        data.size = size
        data.color = colour
        obj = bpy.data.objects.new(name, data)
        scene.collection.objects.link(obj)
        obj.location = loc
        obj.rotation_euler = (Vector((0, 0, 0.7)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        return obj

    area("Key", (-3.2, -3.4, 4.2), 900, 2.6, (1.0, 0.86, 0.72))
    area("Rim", (2.8, 3.0, 3.0), 650, 1.6, (1.0, 0.9, 0.82))
    area("Fill", (3.6, -3.2, 1.2), 140, 3.0, (0.95, 0.9, 0.86))

    # The page colour behind everything, exactly, with only a faint warm light from it.
    world = bpy.data.worlds.new("Page")
    scene.world = world
    world.use_nodes = True
    wn = world.node_tree.nodes
    wl = world.node_tree.links
    bg = wn["Background"]
    bg.inputs["Color"].default_value = rgb(*PAGE)
    bg.inputs["Strength"].default_value = 0.6
    page = wn.new("ShaderNodeBackground")
    page.inputs["Color"].default_value = rgb(*PAGE)
    page.inputs["Strength"].default_value = 1.0
    path = wn.new("ShaderNodeLightPath")
    mix = wn.new("ShaderNodeMixShader")
    wl.new(path.outputs["Is Camera Ray"], mix.inputs[0])
    wl.new(bg.outputs[0], mix.inputs[1])
    wl.new(page.outputs[0], mix.inputs[2])
    wl.new(mix.outputs[0], wn["World Output"].inputs[0])

    # Render settings.
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 48
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.03
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.view_settings.view_transform = "Standard"  # keeps the page colour exact
    scene.view_settings.look = "None"
    scene.render.resolution_x = 800
    scene.render.resolution_y = 1000
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"

    return scene, turn


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opts = {}
    i = 0
    while i < len(argv):
        if argv[i].startswith("--"):
            opts[argv[i][2:]] = argv[i + 1] if i + 1 < len(argv) and not argv[i + 1].startswith("--") else True
            i += 2 if opts[argv[i][2:]] is not True else 1
        else:
            i += 1
    return opts


if __name__ == "__main__":
    opts = args()
    scene, turn = build()
    if "size" in opts:
        w = int(opts["size"])
        scene.render.resolution_x = w
        scene.render.resolution_y = int(w * 1.25)
    if "samples" in opts:
        scene.cycles.samples = int(opts["samples"])
    if "save" in opts:
        bpy.ops.wm.save_as_mainfile(filepath=bpy.path.abspath(opts["save"]))
    if "render" in opts:
        frames = range(LAST_FRAME + 1)
        if "frames" in opts:
            frames = [int(f) for f in str(opts["frames"]).split(",")]
        for f in frames:
            scene.frame_set(f)
            scene.render.filepath = f"{opts['render']}/{f:03d}.png"
            bpy.ops.render.render(write_still=True)
