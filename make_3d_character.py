import bpy
import math
import random

OUT_DIR = "/workspace/render3d"
FRAMES = 192
FPS = 24
RES_X, RES_Y = 960, 540
SAMPLES = 32

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = SAMPLES
scene.render.resolution_x = RES_X
scene.render.resolution_y = RES_Y
scene.render.image_settings.file_format = "PNG"
import os
os.makedirs(OUT_DIR, exist_ok=True)


def mat(name, color, rough=0.45, metal=0.0, emit=0.0, emit_color=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit > 0:
        b.inputs["Emission Color"].default_value = (*(emit_color or color), 1)
        b.inputs["Emission Strength"].default_value = emit
    return m


M_BODY = mat("body", (0.10, 0.12, 0.18), rough=0.35, metal=0.2)
M_DARK = mat("dark", (0.05, 0.05, 0.08), rough=0.5)
M_CYAN = mat("cyan", (0, 0, 0), emit=6.0, emit_color=(0.0, 0.85, 1.0))
M_MAG = mat("mag", (0, 0, 0), emit=6.0, emit_color=(1.0, 0.25, 0.7))
M_WHITE = mat("white", (0.92, 0.94, 1.0), rough=0.3)
M_GROUND = mat("ground", (0.06, 0.07, 0.12), rough=0.6)
M_ACCENT = mat("accent", (0, 0, 0), emit=4.0, emit_color=(0.6, 0.3, 1.0))

bpy.ops.mesh.primitive_uv_sphere_add(radius=6.5, location=(0, 0, -0.12), segments=48, ring_count=24)
ground = bpy.context.active_object
ground.scale = (1, 1, 0.02)
ground.data.materials.append(M_GROUND)

bpy.ops.object.light_add(type="AREA", location=(4, -5, 6))
key = bpy.context.active_object
key.data.energy = 900
key.data.size = 5
key.rotation_euler = (0.9, 0, 0.5)

bpy.ops.object.light_add(type="AREA", location=(-5, -2, 3))
fill = bpy.context.active_object
fill.data.energy = 250
fill.data.size = 7
fill.data.color = (0.5, 0.7, 1.0)
fill.rotation_euler = (1.1, 0, -0.7)

bpy.ops.object.light_add(type="AREA", location=(0, 5, 3))
rim = bpy.context.active_object
rim.data.energy = 600
rim.data.size = 3
rim.data.color = (0.2, 0.9, 1.0)
rim.rotation_euler = (2.2, 0, 0)

world = bpy.data.worlds.new("w")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.01, 0.015, 0.04, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0

cam_data = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_data)
scene.collection.objects.link(cam)
cam.location = (2.6, -6.8, 2.4)
scene.camera = cam
target = bpy.data.objects.new("target", None)
scene.collection.objects.link(target)
target.location = (0, 0, 1.15)
con = cam.constraints.new(type="TRACK_TO")
con.target = target


def sph(loc, r, m, parent=None, seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=seg // 2)
    o = bpy.context.active_object
    o.data.materials.append(m)
    if parent:
        o.parent = parent
    return o


def cyl(loc, r, depth, m, parent=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, vertices=32)
    o = bpy.context.active_object
    o.rotation_euler = rot
    o.data.materials.append(m)
    if parent:
        o.parent = parent
    return o


def pivot(loc, parent=None):
    e = bpy.data.objects.new("pv", None)
    e.location = loc
    scene.collection.objects.link(e)
    if parent:
        e.parent = parent
    return e


root = pivot((0, 0, 0))
body_z = 1.35

torso = sph((0, 0, body_z), 0.52, M_BODY, parent=root)
torso.scale = (1.0, 0.8, 1.15)
chest = sph((0, -0.34, body_z + 0.12), 0.14, M_CYAN, parent=root)

head_z = body_z + 1.12
head = sph((0, 0, head_z), 0.42, M_BODY, parent=root)
for ex in (-0.16, 0.16):
    eye = sph((ex, -0.36, head_z + 0.05), 0.075, M_CYAN, parent=root)
bpy.ops.mesh.primitive_cylinder_add(radius=0.03, depth=0.35, location=(0, 0, head_z + 0.55), vertices=16)
ant = bpy.context.active_object
ant.data.materials.append(M_DARK)
ant.parent = root
ant_tip = sph((0, 0, head_z + 0.78), 0.07, M_MAG, parent=root)

BELT = sph((0, 0, body_z - 0.5), 0.3, M_ACCENT, parent=root)
BELT.scale = (1.0, 0.8, 0.35)


def make_limb(px, pz, length, radius, m, side):
    pv = pivot((px, 0, pz), parent=root)
    upper = cyl((0, 0, -length / 2), radius, length, m, parent=pv)
    joint = sph((0, 0, -length), radius * 1.15, m, parent=pv)
    return pv


arm_l = make_limb(-0.72, body_z + 0.45, 0.85, 0.13, M_BODY, "L")
arm_r = make_limb(0.72, body_z + 0.45, 0.85, 0.13, M_BODY, "R")
leg_l = make_limb(-0.28, body_z - 0.72, 0.85, 0.15, M_BODY, "L")
leg_r = make_limb(0.28, body_z - 0.72, 0.85, 0.15, M_BODY, "R")
for pv in (arm_l, arm_r, leg_l, leg_r):
    pv.empty_display_size = 0.01

hand_l = sph((-0.72, 0, body_z + 0.45 - 0.9), 0.16, M_CYAN, parent=root)
hand_r = sph((0.72, 0, body_z + 0.45 - 0.9), 0.16, M_CYAN, parent=root)
foot_l = sph((-0.28, -0.06, body_z - 0.72 - 0.9), 0.18, M_DARK, parent=root)
foot_r = sph((0.28, -0.06, body_z - 0.72 - 0.9), 0.18, M_DARK, parent=root)
foot_l.scale = (1, 1.4, 0.6)
foot_r.scale = (1, 1.4, 0.6)

props = []
rng = random.Random(7)
for i in range(7):
    a = rng.uniform(0, 2 * math.pi)
    r = rng.uniform(3.2, 5.5)
    z = rng.uniform(0.8, 3.2)
    s = rng.uniform(0.08, 0.2)
    p = sph((math.cos(a) * r, math.sin(a) * r, z), s, rng.choice([M_CYAN, M_MAG, M_ACCENT]))
    props.append((p, a, r, z, rng.uniform(0.5, 1.5)))


def pose(frame):
    t = frame / FPS
    run_hz = 2.2

    def arm_swing(s):
        arm_l.rotation_euler.x = s
        arm_r.rotation_euler.x = -s

    def legs_swing(s):
        leg_l.rotation_euler.x = -s
        leg_r.rotation_euler.x = s

    arm_l.rotation_euler = (0, 0, 0)
    arm_r.rotation_euler = (0, 0, 0)
    leg_l.rotation_euler = (0, 0, 0)
    leg_r.rotation_euler = (0, 0, 0)
    root.location = (0, 0, 0)
    root.rotation_euler = (0, 0, 0)
    root.scale = (1, 1, 1)
    hand_l.location = (-0.72, 0, body_z + 0.45 - 0.9)
    hand_r.location = (0.72, 0, body_z + 0.45 - 0.9)

    if t < 3.0:
        ph = 2 * math.pi * run_hz * t
        s = 0.85 * math.sin(ph)
        legs_swing(s)
        arm_swing(-0.7 * math.sin(ph))
        root.location.z = 0.08 * abs(math.cos(ph))
        root.rotation_euler.x = 0.06
        hand_l.location = (-0.72, 0, body_z + 0.45 - 0.9 + 0.35 * math.sin(ph))
        hand_r.location = (0.72, 0, body_z + 0.45 - 0.9 - 0.35 * math.sin(ph))
    elif t < 5.2:
        u = (t - 3.0) / 0.4
        raise_u = ease(min(1, u))
        arm_r.rotation_euler.y = -2.5 * raise_u
        wv = math.sin(2 * math.pi * 2.2 * (t - 3.4)) if t > 3.4 else 0
        arm_r.rotation_euler.z = 0.35 * wv * raise_u
        hand_r.location = (0.72 + 0.75 * raise_u, 0, body_z + 0.45 + 0.62 * raise_u)
        leg_l.rotation_euler.x = -0.05
        leg_r.rotation_euler.x = 0.05
    elif t < 7.0:
        p = (t - 5.2) / 1.8
        if p < 0.18:
            q = p / 0.18
            root.scale = (1 + 0.12 * q, 1 + 0.12 * q, 1 - 0.22 * q)
        elif p < 0.75:
            q = (p - 0.18) / 0.57
            h = math.sin(math.pi * q) * 1.5
            root.location.z = h
            stretch = 1 + 0.18 * math.sin(math.pi * q)
            root.scale = (1 / stretch, 1 / stretch, stretch)
            legs_swing(-0.5 * math.sin(math.pi * q))
            arm_swing(-1.4 * math.sin(math.pi * q))
        else:
            q = (p - 0.75) / 0.25
            root.scale = (1 + 0.1 * (1 - q), 1 + 0.1 * (1 - q), 1 - 0.2 * (1 - q) * math.sin(math.pi * q))
    else:
        u = min(1, (t - 7.0) / 0.6)
        arm_l.rotation_euler.y = 2.5 * ease(u)
        arm_r.rotation_euler.y = -2.5 * ease(u)
        hand_l.location = (-0.72 - 0.75 * ease(u), 0, body_z + 0.45 + 0.62 * ease(u))
        hand_r.location = (0.72 + 0.75 * ease(u), 0, body_z + 0.45 + 0.62 * ease(u))
        root.rotation_euler.z = 0.25 * math.sin(2 * math.pi * 0.8 * (t - 7.0)) * ease(u)
        root.location.z = 0.05 * abs(math.sin(2 * math.pi * 1.2 * (t - 7.0)))

    for (p, a0, r0, z0, sp) in props:
        a = a0 + t * 0.3 * sp
        p.location = (math.cos(a) * r0, math.sin(a) * r0, z0 + 0.25 * math.sin(t * sp + a0))
    ant_tip.location = (0, 0, head_z + 0.78)


def ease(u):
    return 1 - (1 - u) ** 3


for frame in range(FRAMES):
    pose(frame)
    scene.render.filepath = f"{OUT_DIR}/f_{frame:04d}.png"
    bpy.ops.render.render(write_still=True)
    if frame % 24 == 0:
        print(f"RENDERED {frame}/{FRAMES}")

print("ALL_FRAMES_DONE")
