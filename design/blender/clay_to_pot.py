"""
Builds the "From clay to pot" scene in Blender and, optionally, renders it.

An uneven lump of wet terracotta on a potter's wheel is coned up, centred,
opened, pulled up and shaped into a vessel. The wheel coasts to a stop, the
pot dries and lifts away, and a new lump lands on the wheel, so the whole
thing loops. The steps match the words in src/data/story.ts.

The website scrubs through frames 0 to 120 (one step every 24 frames) as the
page scrolls. Frames 121 to 173 are the rest of the loop, for video.

Run with Blender 5.x (or the `bpy` Python module):

    blender -b -P design/blender/clay_to_pot.py -- --save out/clay-to-pot.blend
    blender -b -P design/blender/clay_to_pot.py -- --render out/frames --size 720

Frames are written as PNGs with a transparent background, named 000.png on.
Add `--frames 0,24,48` to render only some of them.
"""

import math
import sys

import bpy
from mathutils import Vector
from mathutils import noise as mnoise

# ---------------------------------------------------------------------------
# Timing (in frames, 24 a second)

FRAMES_PER_STEP = 24
SITE_LAST_FRAME = 120  # the finished pot, lifted off the wheel
LOOP_FRAMES = 174  # frame 174 would be frame 0 again
KEY_EVERY = 2  # the clay's shape is stored every 2 frames

SHAPED = 96  # the vessel is finished and stops changing
LIFT_START = 104
LIFT_HOLD = 124  # it hangs there for a moment
GONE = 140  # the pot has left the top of the picture
DROP_START = 141  # a new lump comes down
LANDED = 152

SPIN_SLOWS = 84  # the wheel starts to coast
SPIN_STOPS = 110
SPIN_STARTS = 154
TURNS = 8  # whole turns of the wheel in one loop, so the loop joins up

SEGMENTS = 96  # around the pot
SCALE = 0.01  # the outlines below are in millimetres of a pot about 15 cm tall; 100 = 1 Blender unit

N_BASE = 6
N_OUTER = 56
N_LIP = 5
N_INNER = 30
N_FLOOR = 8

# ---------------------------------------------------------------------------
# The clay's outline at moments along the way.
#
# when:  0 = the lump, 1 = centred, 2 = opened, 3 = walls pulled up, 4 = shaped
# outer: the outside, base to rim, as (distance from the centre, height)
# lip:   wall thickness at the rim
# hole:  the widest the inside can be (small while the thumbs are opening it)
# floor: height of the inside floor
# foot:  wall thickness at the bottom

SHAPES = [
    dict(when=0.00, outer=[(74, 0), (85, 16), (81, 40), (65, 60), (38, 75), (0, 80)], lip=0, hole=0, floor=80, foot=0),
    dict(when=0.45, outer=[(54, 0), (57, 24), (51, 60), (40, 92), (23, 116), (0, 124)], lip=0, hole=0, floor=124, foot=0),
    dict(when=1.00, outer=[(66, 0), (70, 18), (68, 44), (59, 66), (35, 81), (0, 85)], lip=0, hole=0, floor=85, foot=0),
    dict(when=1.30, outer=[(66, 0), (70, 18), (69, 44), (63, 66), (46, 80), (26, 84)], lip=13, hole=13, floor=58, foot=13),
    dict(when=1.65, outer=[(67, 0), (71, 20), (70, 44), (67, 64), (56, 80), (42, 86)], lip=15, hole=27, floor=24, foot=20),
    dict(when=2.00, outer=[(66, 0), (70, 20), (70, 44), (68, 66), (64, 82), (60, 88)], lip=13, hole=47, floor=18, foot=17),
    dict(when=2.35, outer=[(62, 0), (66, 24), (64, 58), (60, 92), (57, 112), (55, 118)], lip=11, hole=120, floor=16, foot=14),
    dict(when=2.70, outer=[(58, 0), (61, 30), (59, 72), (56, 112), (54, 140), (53, 146)], lip=9, hole=120, floor=15, foot=11),
    dict(when=3.00, outer=[(56, 0), (58, 32), (57, 76), (55, 118), (53, 154), (52, 162)], lip=8, hole=120, floor=14, foot=10),
    dict(when=3.35, outer=[(54, 0), (66, 22), (71, 62), (63, 108), (50, 142), (48, 158)], lip=7.5, hole=120, floor=14, foot=10),
    dict(when=3.70, outer=[(52, 0), (77, 18), (87, 56), (69, 102), (38, 133), (36, 153)], lip=7, hole=120, floor=13, foot=9),
    dict(when=4.00, outer=[(49, 0), (79, 15), (91, 52), (73, 97), (33, 129), (37, 150)], lip=6.5, hole=120, floor=13, foot=9),
    dict(when=5.00, outer=[(49, 0), (79, 15), (91, 52), (73, 97), (33, 129), (37, 150)], lip=6.5, hole=120, floor=13, foot=9),
]

# Each pull of the walls: a ridge of clay travels up under the fingers. (start, end, size)
PULLS = [(2.03, 2.36, 3.2), (2.40, 2.72, 3.0), (2.74, 3.0, 2.4), (3.05, 3.5, 1.8), (3.55, 3.95, 1.4)]


def srgb_to_linear(c):
    c = c / 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rgb(r, g, b, a=1.0):
    return (srgb_to_linear(r), srgb_to_linear(g), srgb_to_linear(b), a)


def clamp(v, lo=0.0, hi=1.0):
    return min(hi, max(lo, v))


def smoothstep(a, b, v):
    t = clamp((v - a) / (b - a))
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------------------
# Blending between the outlines, smoothly and without overshooting


def _flatten(shape):
    return [c for pt in shape["outer"] for c in pt] + [shape["lip"], shape["hole"], shape["floor"], shape["foot"]]


_TIMES = [s["when"] for s in SHAPES]
_VALUES = [_flatten(s) for s in SHAPES]


def _tangents(column):
    """Slopes for a smooth curve through the values that never overshoots them."""
    n = len(column)
    d = [(column[i + 1] - column[i]) / (_TIMES[i + 1] - _TIMES[i]) for i in range(n - 1)]
    m = [0.0] * n
    m[0], m[-1] = d[0], d[-1]
    for i in range(1, n - 1):
        if d[i - 1] * d[i] > 0:
            w1 = 2 * (_TIMES[i + 1] - _TIMES[i]) + (_TIMES[i] - _TIMES[i - 1])
            w2 = (_TIMES[i + 1] - _TIMES[i]) + 2 * (_TIMES[i] - _TIMES[i - 1])
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    return m


_SLOPES = list(zip(*[_tangents(col) for col in zip(*_VALUES)]))


def shape_at(when):
    """The outline at any moment between the first and last shape."""
    when = clamp(when, _TIMES[0], _TIMES[-1])
    i = max(k for k in range(len(_TIMES) - 1) if _TIMES[k] <= when)
    h = _TIMES[i + 1] - _TIMES[i]
    t = (when - _TIMES[i]) / h
    t2, t3 = t * t, t * t * t
    v = [
        (2 * t3 - 3 * t2 + 1) * a + (t3 - 2 * t2 + t) * h * ma + (-2 * t3 + 3 * t2) * b + (t3 - t2) * h * mb
        for a, b, ma, mb in zip(_VALUES[i], _VALUES[i + 1], _SLOPES[i], _SLOPES[i + 1])
    ]
    return dict(outer=[(max(v[k], 0.0), v[k + 1]) for k in range(0, 12, 2)], lip=max(v[12], 0), hole=max(v[13], 0), floor=v[14], foot=max(v[15], 0))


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
    return [(max(r, 0.0), z) for r, z in out]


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


def profile(shape, squash=1.0):
    """
    The whole outline as (r, z) points, the same number for every moment:
    across the base, up the outside, over the lip, down the inside and across
    the inside floor to the centre. `squash` flattens it (a lump landing).
    """
    spread = 1 / math.sqrt(squash)
    outer_points = [(r * spread, z * squash) for r, z in shape["outer"]]
    dense = catmull_rom(outer_points)
    outer = resample(dense, N_OUTER)
    r0 = outer_points[0][0]
    rim_r, top = outer_points[-1]
    floor_z = min(shape["floor"] * squash, top)
    depth = top - floor_z
    lip_w, foot_w, hole = shape["lip"], shape["foot"], shape["hole"]

    base = [(r0 * i / N_BASE, 0.0) for i in range(N_BASE)]

    def inside(z):
        s = 0.0 if depth <= 0 else (top - z) / depth
        wall = lip_w + (foot_w - lip_w) * s
        return max(min(radius_at(dense, z) - wall, hole), 0.0)

    inner_top = min(max(rim_r - lip_w, 0.0), hole)
    half = (rim_r - inner_top) / 2
    lip = []
    for i in range(1, N_LIP + 1):
        a = math.pi * i / (N_LIP + 1)
        lip.append((inner_top + half + half * math.cos(a), top + min(half, lip_w / 2) * 0.8 * math.sin(a)))

    # Down the inside wall, with a rounded corner where it meets the floor.
    r_bottom = inside(floor_z)
    corner = min(8.0, r_bottom * 0.6, depth * 0.6)
    inner = []
    for i in range(N_INNER):
        z = top - depth * i / (N_INNER - 1)
        r = inside(z) if i else inner_top
        if corner > 0 and z - floor_z < corner:
            s = (z - floor_z) / corner
            r -= corner * (1 - math.sqrt(max(1 - (1 - s) ** 2, 0)))
        inner.append((max(r, 0.0), z))
    r_floor = inner[-1][0]
    floor = [(r_floor * (1 - (i + 1) / N_FLOOR), floor_z) for i in range(N_FLOOR)]

    return base + outer + lip + inner + floor, top


# ---------------------------------------------------------------------------
# Hand-made unevenness: nothing on a wheel is perfectly round


def uneven(r, z, cos_a, sin_a, top, when, drift):
    """
    Where a point of the outline really sits, as (x, y, z).

    The lump starts lopsided and off-centre, and runs true once it is centred.
    From the moment it is opened, the walls and rim wander a little, the way
    hand-thrown clay does, and each pull sends a ridge up the wall.
    """
    h = z / top if top else 0.0
    near_axis = smoothstep(0.0, 44.0, r)  # the unevenness fades out towards the centre line, so the top doesn't crease
    dr = dz = 0.0
    x_off = y_off = 0.0

    lumpy = 1 - smoothstep(0.0, 0.95, when)
    if lumpy > 0:
        # Broad bumps and hollows, strongest round the middle of the lump.
        dr += lumpy * (0.45 + 0.55 * math.sin(math.pi * min(h, 1.0))) * (
            10.0 * mnoise.noise(Vector((cos_a * 0.9, sin_a * 0.9, z * 0.016 + 7.1)))
            + 3.5 * mnoise.noise(Vector((cos_a * 1.9 + 3.0, sin_a * 1.9, z * 0.04)))
        )
        dz += lumpy * 6.0 * h * h * near_axis * mnoise.noise(Vector((cos_a * 0.8 + 11.0, sin_a * 0.8, 0.5)))
        # The whole top is tipped to one side.
        dz += lumpy * 0.07 * h * (r * cos_a * 0.8 + r * sin_a * 0.6)
        x_off += lumpy * 5.0
        y_off += lumpy * 2.0

    thrown = smoothstep(1.1, 1.7, when)
    if thrown > 0:
        dr += thrown * 2.6 * h ** 1.5 * mnoise.noise(Vector((cos_a * 0.9 + drift, sin_a * 0.9, z * 0.012 + 20.0)))
        dr += thrown * 1.2 * h * mnoise.noise(Vector((cos_a * 2.2, sin_a * 2.2 + drift * 0.6, z * 0.03 + 31.0)))
        dz += thrown * 2.3 * h ** 3 * mnoise.noise(Vector((cos_a * 1.0 + 40.0, sin_a * 1.0 + drift * 0.7, 3.3)))
        # A slight lean: the top sits a touch off the middle.
        x_off += thrown * 2.2 * h * h
        y_off -= thrown * 1.4 * h * h

    for start, end, size in PULLS:
        if start < when < end:
            u = (when - start) / (end - start)
            ridge = top * (0.08 + 0.95 * u)
            dr += size * math.sin(math.pi * u) ** 0.6 * math.exp(-(((z - ridge) / 9.0) ** 2)) * min(1.0, z / 12.0)

    r = max(r + dr * near_axis, 0.0)
    return ((r * cos_a + x_off) * SCALE, (r * sin_a + y_off) * SCALE, max(z + dz, 0.0) * SCALE)


_CIRCLE = [(math.cos(2 * math.pi * k / SEGMENTS), math.sin(2 * math.pi * k / SEGMENTS)) for k in range(SEGMENTS)]


def clay_at(frame):
    """Every point of the clay at a frame of the loop."""
    frame = frame % LOOP_FRAMES
    squash = 1.0
    if frame <= SITE_LAST_FRAME:
        when = frame / FRAMES_PER_STEP
    elif frame <= GONE:
        when = 5.0
    else:
        when = 0.0
        # The new lump flattens a little as it lands, then settles.
        since = frame - LANDED
        if 0 < since <= 3:
            squash = 1 - 0.12 * math.sin(math.pi / 2 * since / 3)
        elif since > 3:
            squash = 1 - 0.12 * math.exp(-(since - 3) / 2.2) * math.cos((since - 3) * 0.9)
    # The unevenness drifts slowly while the clay is being worked, then sets.
    drift = min(when, 4.0) * 0.85
    points, top = profile(shape_at(when), squash)
    return [uneven(r, z, c, s, top, when, drift) for r, z in points for c, s in _CIRCLE]


def faces():
    rings = N_BASE + N_OUTER + N_LIP + N_INNER + N_FLOOR
    out = []
    for i in range(rings - 1):
        for k in range(SEGMENTS):
            a = i * SEGMENTS + k
            b = i * SEGMENTS + (k + 1) % SEGMENTS
            out.append((a, b, b + SEGMENTS, a + SEGMENTS))
    return out


# ---------------------------------------------------------------------------
# Movement


def wheel_angle(frame):
    """Degrees the wheel has turned by a frame: steady, coasting to a stop, then spinning up again."""
    coast = SPIN_STOPS - SPIN_SLOWS
    start = LOOP_FRAMES - SPIN_STARTS
    speed = 360.0 * TURNS / (SPIN_SLOWS + coast / 2 + start / 2)
    if frame <= SPIN_SLOWS:
        return speed * frame
    if frame <= SPIN_STOPS:
        t = (frame - SPIN_SLOWS) / coast
        return speed * (SPIN_SLOWS + coast * (t / 2 + math.sin(math.pi * t) / (2 * math.pi)))
    stopped = speed * (SPIN_SLOWS + coast / 2)
    if frame <= SPIN_STARTS:
        return stopped
    t = (frame - SPIN_STARTS) / start
    return stopped + speed * start * (t / 2 - math.sin(math.pi * t) / (2 * math.pi))


def clay_height(frame):
    """How far the clay is above the wheel, in Blender units."""
    lift = 0.42
    out_of_sight = 4.6
    if frame <= LIFT_START:
        return 0.0
    if frame <= SITE_LAST_FRAME:
        # Eases up and comes to rest, so the last frame the website shows is sharp.
        return lift * smoothstep(LIFT_START, SITE_LAST_FRAME, frame)
    if frame <= LIFT_HOLD:
        return lift
    if frame <= GONE:
        # Then away, faster and faster, out of the top of the picture.
        t = (frame - LIFT_HOLD) / (GONE - LIFT_HOLD)
        return lift + (out_of_sight - lift) * t * t
    if frame <= DROP_START:
        return out_of_sight
    if frame <= LANDED:
        t = (frame - DROP_START) / (LANDED - DROP_START)
        return out_of_sight * (1 - t * t)
    return 0.0


def dryness(frame):
    """0 = wet clay, 1 = the dry, finished pot."""
    if frame <= GONE:
        return smoothstep(SHAPED, SITE_LAST_FRAME - 2, frame)
    return 0.0


# ---------------------------------------------------------------------------
# Materials


def node_material(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    return mat, nodes, mat.node_tree.links, nodes["Principled BSDF"]


def clay_material():
    mat, nodes, links, bsdf = node_material("Clay")

    def math_node(op, a=None, b=None):
        n = nodes.new("ShaderNodeMath")
        n.operation = op
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                links.new(v, n.inputs[i])
        return n.outputs[0]

    def noise(vector, scale, detail=4.0, rough=0.55):
        n = nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        links.new(vector, n.inputs["Vector"])
        return n.outputs["Fac"]

    def ramp(factor, start, end):
        """0 below `start`, 1 above `end`, smooth between."""
        n = nodes.new("ShaderNodeMapRange")
        n.interpolation_type = "SMOOTHSTEP"
        n.inputs["From Min"].default_value = start
        n.inputs["From Max"].default_value = end
        links.new(factor, n.inputs["Value"])
        return n.outputs["Result"]

    def mix_colour(kind, factor, a, b):
        n = nodes.new("ShaderNodeMix")
        n.data_type = "RGBA"
        n.blend_type = kind
        for socket, v in (("Factor", factor), ("A", a), ("B", b)):
            if isinstance(v, (int, float, tuple)):
                n.inputs[socket].default_value = v
            else:
                links.new(v, n.inputs[socket])
        return n.outputs["Result"]

    # 0 = wet clay on the wheel, 1 = the dry, finished pot.
    dry_node = nodes.new("ShaderNodeValue")
    dry_node.name = dry_node.label = "Dryness"
    dry = dry_node.outputs[0]
    wet = math_node("SUBTRACT", 1.0, dry)

    coords = nodes.new("ShaderNodeTexCoord").outputs["Object"]
    # Squashed coordinates turn blotches into the streaks left by wet fingers.
    streak_map = nodes.new("ShaderNodeMapping")
    streak_map.inputs["Scale"].default_value = (1.0, 1.0, 11.0)
    links.new(coords, streak_map.inputs["Vector"])
    streak_coords = streak_map.outputs["Vector"]

    blotch = noise(coords, 3.2, 5.0)
    streaks = noise(streak_coords, 2.4, 4.0, 0.6)
    grain = noise(coords, 70.0, 3.0, 0.7)

    # Colour: wet terracotta is a deep red-brown; it dries paler and pinker.
    colour = mix_colour("MIX", dry, rgb(122, 62, 42), rgb(190, 116, 82))
    # Darker and lighter patches, and streaks, so it is never one flat colour.
    colour = mix_colour("MIX", math_node("MULTIPLY", ramp(blotch, 0.62, 0.38), 0.3), colour, mix_colour("MULTIPLY", 1.0, colour, rgb(150, 132, 122)))
    colour = mix_colour("MIX", math_node("MULTIPLY", ramp(streaks, 0.6, 0.36), 0.2), colour, mix_colour("MULTIPLY", 1.0, colour, rgb(160, 140, 130)))
    # Slip: thin, paler clay and water in the streaks, gone once the pot dries.
    slip = math_node("MULTIPLY", wet, ramp(streaks, 0.52, 0.72))
    colour = mix_colour("MIX", math_node("MULTIPLY", slip, 0.26), colour, rgb(160, 96, 70))
    links.new(colour, bsdf.inputs["Base Color"])

    # Wet clay has a soft sheen, uneven from patch to patch. No hard, glassy highlights.
    wet_rough = math_node("ADD", 0.44, math_node("MULTIPLY", math_node("SUBTRACT", blotch, 0.5), 0.3))
    wet_rough = math_node("SUBTRACT", wet_rough, math_node("MULTIPLY", slip, 0.1))
    rough = nodes.new("ShaderNodeMix")
    rough.data_type = "FLOAT"
    links.new(dry, rough.inputs["Factor"])
    links.new(wet_rough, rough.inputs["A"])
    rough.inputs["B"].default_value = 0.86
    links.new(rough.outputs["Result"], bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.42

    # Throwing rings: uneven ridges left by the fingers. Their spacing wanders
    # and some fade out, so no two are alike.
    z = nodes.new("ShaderNodeSeparateXYZ")
    links.new(coords, z.inputs[0])
    wander = math_node("MULTIPLY", math_node("SUBTRACT", noise(coords, 1.6, 2.0), 0.5), 9.0)
    ring_a = math_node("SINE", math_node("ADD", math_node("MULTIPLY", z.outputs["Z"], 64.0), wander))
    ring_b = math_node("SINE", math_node("ADD", math_node("MULTIPLY", z.outputs["Z"], 27.0), math_node("MULTIPLY", wander, 1.7)))
    strength = ramp(noise(streak_coords, 1.3, 2.0), 0.35, 0.7)
    ridges = math_node("MULTIPLY", math_node("ADD", math_node("MULTIPLY", ring_a, 0.6), math_node("MULTIPLY", ring_b, 0.4)), strength)
    height = math_node("ADD", math_node("MULTIPLY", ridges, 0.5), math_node("MULTIPLY", blotch, 1.2))
    height = math_node("ADD", height, math_node("MULTIPLY", grain, 0.12))
    height = math_node("ADD", height, math_node("MULTIPLY", streaks, 0.35))
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.5
    bump.inputs["Distance"].default_value = 0.012
    links.new(height, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def plain_material(name, colour, roughness):
    mat, nodes, links, bsdf = node_material(name)
    bsdf.inputs["Base Color"].default_value = colour
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


def wheel_material():
    """A worn wheel head with dried terracotta slip smeared on it, so you can see it turn."""
    mat, nodes, links, bsdf = node_material("Wheel head")
    tex = nodes.new("ShaderNodeTexCoord")
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.0
    noise.inputs["Detail"].default_value = 5
    links.new(tex.outputs["Object"], noise.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.36
    ramp.color_ramp.elements[0].color = rgb(116, 106, 98)
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = rgb(150, 110, 88)
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.7
    bsdf.inputs["Metallic"].default_value = 0.0
    return mat


# ---------------------------------------------------------------------------
# Scene


def add_mesh(name, verts, quads, material=None, smooth=True):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], quads)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    if material:
        mesh.materials.append(material)
    for p in mesh.polygons:
        p.use_smooth = smooth
    return obj


def ring_mesh(name, inner, outer, bottom, top, material, bevel=0.02):
    """A turned ring (or a disc when inner = 0) with slightly rounded edges."""
    b = bevel
    pts = [(inner, bottom), (outer - b, bottom), (outer, bottom + b), (outer, top - b), (outer - b, top)]
    pts += [(inner + b, top), (inner, top - b), (inner, bottom)] if inner > 0 else [(0.0, top)]
    verts, quads = [], []
    for r, z in pts:
        for c, s in _CIRCLE:
            verts.append((r * c, r * s, z))
    for i in range(len(pts) - 1):
        for k in range(SEGMENTS):
            a = i * SEGMENTS + k
            b2 = i * SEGMENTS + (k + 1) % SEGMENTS
            quads.append((a, b2, b2 + SEGMENTS, a + SEGMENTS))
    obj = add_mesh(name, verts, quads, material, smooth=False)
    # Flat tops and bottoms, smooth round the sides.
    for p in obj.data.polygons:
        p.use_smooth = abs(p.normal.z) < 0.5
    return obj


def linear_keys(target, path, values, index=-1):
    """Key a value on every given frame, changing steadily between them."""
    for frame, value in values:
        if index >= 0:
            current = list(getattr(target, path))
            current[index] = value
            setattr(target, path, current)
        else:
            setattr(target, path, value)
        target.keyframe_insert(path, index=index, frame=frame)


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.frame_start = 0
    scene.frame_end = LOOP_FRAMES - 1
    scene.render.fps = 24
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"

    clay = clay_material()

    # The clay. Its shape is worked out every other frame and stored as a shape key;
    # Blender blends between neighbouring keys.
    pot = add_mesh("Clay", clay_at(0), faces(), clay)
    pot.shape_key_add(name="000")
    for frame in range(KEY_EVERY, LOOP_FRAMES, KEY_EVERY):
        key = pot.shape_key_add(name=f"{frame:03d}", from_mix=False)
        key.data.foreach_set("co", [c for v in clay_at(frame) for c in v])
        for f, value in ((frame - KEY_EVERY, 0.0), (frame, 1.0), (frame + KEY_EVERY, 0.0)):
            key.value = value
            key.keyframe_insert("value", frame=f)
        key.value = 0.0

    # The wheel head and the clay on it turn together.
    turn = bpy.data.objects.new("Turntable", None)
    scene.collection.objects.link(turn)
    pot.parent = turn

    head = ring_mesh("Wheel head", 0, 1.25, -0.1, 0, wheel_material(), bevel=0.012)
    head.parent = turn
    pan_mat = plain_material("Splash pan", rgb(52, 39, 32), 0.6)
    ring_mesh("Splash pan", 1.46, 1.6, -0.46, -0.02, pan_mat, bevel=0.03)
    ring_mesh("Pan floor", 0, 1.5, -0.46, -0.38, pan_mat, bevel=0.0)
    ring_mesh("Spindle", 0, 0.45, -0.4, -0.1, plain_material("Spindle", rgb(40, 32, 27), 0.65), bevel=0.0)

    frames = range(0, LOOP_FRAMES + 1)
    linear_keys(turn, "rotation_euler", [(f, math.radians(-wheel_angle(f))) for f in frames], index=2)
    linear_keys(pot, "location", [(f, clay_height(f % LOOP_FRAMES)) for f in frames], index=2)

    dry = clay.node_tree.nodes["Dryness"].outputs[0]
    linear_keys(dry, "default_value", [(f, dryness(f % LOOP_FRAMES)) for f in frames])

    # A floor that shows only the shadows falling on it, so the page colour comes through.
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, -0.46))
    floor = bpy.context.object
    floor.name = "Shadow floor"
    floor.is_shadow_catcher = True

    # Camera, a little above the wheel and looking down at it.
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 58
    cam = bpy.data.objects.new("Camera", cam_data)
    scene.collection.objects.link(cam)
    cam.location = (0, -7.4, 2.5)
    target = Vector((0, 0, 0.78))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam

    # Soft daylight: one big warm window from the front left, a gentle glow from behind.
    def area(name, loc, power, size, colour):
        data = bpy.data.lights.new(name, "AREA")
        data.energy = power
        data.size = size
        data.color = colour
        obj = bpy.data.objects.new(name, data)
        scene.collection.objects.link(obj)
        obj.location = loc
        obj.rotation_euler = (Vector((0, 0, 0.6)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        return obj

    area("Window", (-4.2, -3.6, 5.0), 620, 6.0, (1.0, 0.93, 0.84))
    area("Back glow", (3.4, 3.6, 3.2), 180, 4.0, (1.0, 0.95, 0.9))

    # A warm cream room all around, the colour of the site's sand and ivory.
    world = bpy.data.worlds.new("Cream room")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = rgb(240, 226, 204)
    bg.inputs["Strength"].default_value = 0.85

    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 48
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.03
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.render.film_transparent = True
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.4
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    scene.render.resolution_x = 720
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    return scene


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opts = {}
    i = 0
    while i < len(argv):
        if argv[i].startswith("--"):
            has_value = i + 1 < len(argv) and not argv[i + 1].startswith("--")
            opts[argv[i][2:]] = argv[i + 1] if has_value else True
            i += 2 if has_value else 1
        else:
            i += 1
    return opts


if __name__ == "__main__":
    opts = args()
    scene = build()
    if "size" in opts:
        w = int(opts["size"])
        scene.render.resolution_x = w
        scene.render.resolution_y = int(w * 1.25)
    if "samples" in opts:
        scene.cycles.samples = int(opts["samples"])
    if "save" in opts:
        bpy.ops.wm.save_as_mainfile(filepath=bpy.path.abspath(opts["save"]))
    if "render" in opts:
        todo = range(LOOP_FRAMES)
        if "frames" in opts:
            todo = [int(f) for f in str(opts["frames"]).split(",")]
        for f in todo:
            scene.frame_set(f)
            scene.render.filepath = f"{opts['render']}/{f:03d}.png"
            bpy.ops.render.render(write_still=True)
