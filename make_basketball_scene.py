import math
import os
import random

import bpy

OUT_DIR = "/workspace/render3d_bball"
FPS = 24
DUR = 9.5
FRAMES = int(FPS * DUR)
RES_X, RES_Y = 960, 540
SAMPLES = 20

RIM = (0.75, 0.0, 3.05)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True
scene.render.resolution_x = RES_X
scene.render.resolution_y = RES_Y
scene.render.image_settings.file_format = "PNG"
os.makedirs(OUT_DIR, exist_ok=True)


def mat(name, color, rough=0.5, metal=0.0, emit=0.0, emit_color=None):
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


M_WOOD = mat("wood", (0.45, 0.28, 0.14), rough=0.35)
M_LINE = mat("line", (0.92, 0.9, 0.85), rough=0.5)
M_KEY = mat("key", (0.55, 0.12, 0.12), rough=0.5)
M_JERSEY = mat("jersey", (0.55, 0.08, 0.1), rough=0.6)
M_GREEN = mat("green", (0.05, 0.32, 0.14), rough=0.6)
M_WHITE = mat("white", (0.9, 0.9, 0.92), rough=0.4)
M_SKIN = mat("skin", (0.55, 0.36, 0.24), rough=0.55)
M_HAIR = mat("hair", (0.08, 0.05, 0.04), rough=0.7)
M_BALL = mat("ball", (0.7, 0.3, 0.08), rough=0.55)
M_RIM = mat("rim", (0.75, 0.25, 0.05), rough=0.3, metal=0.6)
M_BOARD = mat("board", (0.85, 0.92, 0.95), rough=0.1)
M_STAND = mat("stand", (0.22, 0.23, 0.3), rough=0.8)
M_DARK = mat("dark", (0.03, 0.03, 0.05), rough=0.8)
M_ACC = mat("acc", (0, 0, 0), emit=5.0, emit_color=(0.0, 0.8, 1.0))
M_FIXTURE = mat("fixture", (0, 0, 0), emit=12.0, emit_color=(1.0, 0.95, 0.85))

FAN_COLORS = [mat(f"fan{i}", c, rough=0.7) for i, c in enumerate([
    (0.62, 0.62, 0.68), (0.8, 0.42, 0.42), (0.42, 0.66, 0.48), (0.85, 0.76, 0.62),
    (0.46, 0.46, 0.76), (0.85, 0.42, 0.47), (0.38, 0.7, 0.45)])]


def sphere(loc, r, m, parent=None, seg=24):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=seg // 2)
    o = bpy.context.active_object
    o.data.materials.append(m)
    if parent:
        o.parent = parent
    return o


def cyl(loc, r, depth, m, parent=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, vertices=24)
    o = bpy.context.active_object
    o.rotation_euler = rot
    o.data.materials.append(m)
    if parent:
        o.parent = parent
    return o


def box(loc, size, m, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object
    o.scale = size
    o.data.materials.append(m)
    if parent:
        o.parent = parent
    return o


floor = box((3.5, 0, -0.05), (22, 16, 0.1), M_WOOD)

for (w, d, cx, cy) in [(0.12, 5.8, 0.75, 0), (5.8, 0.12, 3.5, -2.9), (5.8, 0.12, 3.5, 2.9)]:
    box((cx, cy, 0.001), (w, d, 0.02), M_LINE)
box((1.4, 2.5, 0.001), (1.4, 2.5, 0.02), M_KEY, ).location = (2.1, 0, 0.001)
box((0.12, 1.9, 0.001), (0.12, 1.9, 0.02), M_LINE).location = (1.4, 0, 0.002)

box((-0.2, 0, 1.9), (0.12, 1.8, 1.05), M_BOARD)
box((-0.14, 0, 3.05), (0.02, 0.45, 0.35), M_RIM)
box((-0.3, 0, 1.0), (0.16, 0.16, 2.0), M_DARK)
box((-0.55, 0, 0.25), (0.6, 0.7, 0.5), M_DARK)

bpy.ops.mesh.primitive_torus_add(major_radius=0.23, minor_radius=0.02, location=RIM)
rim = bpy.context.active_object
rim.rotation_euler = (math.pi / 2, 0, 0)
rim.data.materials.append(M_RIM)

net_p = bpy.data.objects.new("net_p", None)
net_p.location = RIM
scene.collection.objects.link(net_p)
for i in range(8):
    a = i * math.pi / 4
    x0, y0 = 0.21 * math.cos(a), 0.21 * math.sin(a)
    x1, y1 = 0.10 * math.cos(a), 0.10 * math.sin(a)
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    length = math.sqrt((x0 - x1) ** 2 + (y0 - y1) ** 2 + 0.4 ** 2)
    c = cyl((mx, my, -0.2), 0.006, length, M_WHITE, parent=net_p)
    from mathutils import Vector
    d = Vector((x1 - x0, y1 - y0, -0.4))
    c.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
for zz, rr in [(-0.15, 0.17), (-0.3, 0.13), (-0.42, 0.10)]:
    bpy.ops.mesh.primitive_torus_add(major_radius=rr, minor_radius=0.006, location=(0, 0, zz))
    t = bpy.context.active_object
    t.rotation_euler = (math.pi / 2, 0, 0)
    t.data.materials.append(M_WHITE)
    t.parent = net_p

for (x, y) in [(3, 3), (3, -3), (-3, 3), (-3, -3)]:
    box((x, y, 7.6), (1.6, 1.6, 0.1), M_FIXTURE)

stands = []
for (bx, by, sx, sy, rows) in [(-4.0, 7.4, 20, 1.2, 5), (-8.5, 1.5, 1.2, 12, 4)]:
    for r in range(rows):
        z = 0.55 + r * 0.55
        off = r * 1.1
        if sy > sx:
            s = box((bx, by + off, z / 2), (sx, 1.1, z), M_STAND)
            stands.append(("y", bx, by + off, sx, z))
        else:
            s = box((bx - off, by, z / 2), (1.1, sy, z), M_STAND)
            stands.append(("x", bx - off, by, sy, z))

rng = random.Random(11)
crowd = []
for (axis, cx, cy, span, ztop) in stands:
    n = int(span / 0.75)
    for i in range(n):
        u = -span / 2 + 0.4 + i * 0.75
        pos = (cx + u, cy, ztop) if axis == "y" else (cx, cy + u, ztop)
        if rng.random() < 0.15:
            continue
        e = bpy.data.objects.new("fan", None)
        e.location = pos
        scene.collection.objects.link(e)
        m = FAN_COLORS[rng.randrange(len(FAN_COLORS))]
        torso = cyl((0, 0, 0.28), 0.16, 0.55, m, parent=e)
        sphere((0, 0, 0.68), 0.13, M_SKIN, parent=e)
        for s in (-1, 1):
            arm = cyl((s * 0.22, 0, 0.3), 0.045, 0.5, m, parent=e)
            arm["is_arm"] = 1
        crowd.append((e, rng.uniform(0, 6.28), rng.uniform(0.7, 1.3)))

flashes = []
for i in range(14):
    st = stands[rng.randrange(len(stands))]
    axis, cx, cy, span, ztop = st
    u = rng.uniform(-span / 2 + 0.5, span / 2 - 0.5)
    pos = (cx + u, cy, ztop + 0.9) if axis == "y" else (cx, cy + u, ztop + 0.9)
    fm = mat(f"flash{i}", (0, 0, 0), emit=0.0, emit_color=(1, 1, 1))
    s = sphere(pos, 0.045, fm)
    flashes.append(fm)

confetti = []
CONF_COLORS = [M_JERSEY, M_GREEN, M_WHITE, M_ACC]
for i in range(60):
    bpy.ops.mesh.primitive_plane_add(size=0.07, location=(0, 0, 8))
    c = bpy.context.active_object
    c.data.materials.append(CONF_COLORS[i % 4])
    confetti.append((c, rng.uniform(-2, 3.5), rng.uniform(-2.5, 2.5),
                     rng.uniform(0, 6.28), rng.uniform(1.0, 1.8)))

for (x, y) in [(3, 3), (3, -3), (-3, 3), (-3, -3)]:
    bpy.ops.object.light_add(type="SPOT", location=(x, y, 7.4))
    sp = bpy.context.active_object
    sp.data.energy = 3000
    sp.data.spot_size = 1.1
    sp.rotation_euler = (math.atan2(math.hypot(x, y), 7.4), 0, math.atan2(y, x) + math.pi)
bpy.ops.object.light_add(type="AREA", location=(4, -6, 4))
fill = bpy.context.active_object
fill.data.energy = 300
fill.data.size = 8
fill.data.color = (0.6, 0.75, 1.0)
fill.rotation_euler = (1.0, 0, 0.5)

bpy.ops.object.light_add(type="AREA", location=(0, 9, 6.5))
cl = bpy.context.active_object
cl.data.energy = 3200
cl.data.size = 14
cl.rotation_euler = (0.4, 0, 0)
bpy.ops.object.light_add(type="AREA", location=(-9, 1, 6.5))
cl2 = bpy.context.active_object
cl2.data.energy = 2600
cl2.data.size = 12
cl2.rotation_euler = (0, -0.4, 0)

world = bpy.data.worlds.new("w")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.02, 0.025, 0.05, 1)

cam_data = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
target = bpy.data.objects.new("ctarget", None)
scene.collection.objects.link(target)
cam.constraints.new(type="TRACK_TO").target = target

root = bpy.data.objects.new("root", None)
root.location = (4.6, 0, 0)
scene.collection.objects.link(root)

BODY_Z = 1.0
torso = sphere((0, 0, BODY_Z + 0.35), 0.30, M_JERSEY, parent=root)
torso.scale = (0.85, 1.0, 1.25)
shorts = cyl((0, 0, BODY_Z - 0.18), 0.26, 0.42, M_WHITE, parent=root)
chest = sphere((0, 0.2, BODY_Z + 0.42), 0.07, M_GREEN, parent=root)
head = sphere((0, 0, BODY_Z + 0.98), 0.21, M_SKIN, parent=root)
hair = sphere((0, 0.02, BODY_Z + 1.06), 0.215, M_HAIR, parent=root)
hair.scale = (1.0, 0.95, 0.72)
bpy.ops.mesh.primitive_torus_add(major_radius=0.20, minor_radius=0.025,
                                 location=(0, 0, BODY_Z + 0.94))
band = bpy.context.active_object
band.rotation_euler = (math.pi / 2, 0, 0)
band.data.materials.append(M_GREEN)
band.parent = root

SH_Z = BODY_Z + 0.66
arm_l_p = bpy.data.objects.new("al", None)
arm_l_p.location = (0, 0.4, SH_Z)
scene.collection.objects.link(arm_l_p)
arm_l_p.parent = root
arm_r_p = bpy.data.objects.new("ar", None)
arm_r_p.location = (0, -0.4, SH_Z)
scene.collection.objects.link(arm_r_p)
arm_r_p.parent = root
for pv in (arm_l_p, arm_r_p):
    cyl((0, 0, -0.36), 0.075, 0.72, M_SKIN, parent=pv)
hand_l = sphere((0, 0, -0.76), 0.09, M_SKIN, parent=arm_l_p)
hand_r = sphere((0, 0, -0.76), 0.095, M_SKIN, parent=arm_r_p)

HIP_Z = BODY_Z - 0.12
leg_l_p = bpy.data.objects.new("ll", None)
leg_l_p.location = (0, 0.17, HIP_Z)
scene.collection.objects.link(leg_l_p)
leg_l_p.parent = root
leg_r_p = bpy.data.objects.new("lr", None)
leg_r_p.location = (0, -0.17, HIP_Z)
scene.collection.objects.link(leg_r_p)
leg_r_p.parent = root
for pv in (leg_l_p, leg_r_p):
    cyl((0, 0, -0.42), 0.095, 0.85, M_SKIN, parent=pv)
foot_l = sphere((0, 0.01, -0.88), 0.12, M_WHITE, parent=leg_l_p)
foot_r = sphere((0, -0.01, -0.88), 0.12, M_WHITE, parent=leg_r_p)
for f in (foot_l, foot_r):
    f.scale = (1.5, 1.0, 0.6)

ball = sphere((4.75, -0.35, 0.85), 0.16, M_BALL, seg=32)
for axis_rot in [(0, 0, 0), (math.pi / 2, 0, 0)]:
    bpy.ops.mesh.primitive_torus_add(major_radius=0.158, minor_radius=0.008,
                                     location=ball.location)
    seam = bpy.context.active_object
    seam.rotation_euler = axis_rot
    seam.data.materials.append(M_DARK)
    seam.parent = ball


def smooth(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def player_pose(t):
    px, pz = 4.6, 0.0
    lean = 0.1
    run = 0.0
    arm_r_rot = (0.35, 0, 0)
    arm_l_rot = (0.25, 0, 0)
    if t < 2.55:
        px = 4.6 - 3.0 * (t / 2.55)
        run = 2 * math.pi * 1.9 * t
        ph = math.sin(run)
        leg_l_p.rotation_euler = (0, -0.8 * ph, 0)
        leg_r_p.rotation_euler = (0, 0.8 * ph, 0)
        push = 0.0
        for hc in (0.15, 0.75, 1.35, 1.95):
            d = abs(t - hc)
            if d < 0.12:
                push = max(push, 1 - d / 0.12)
        arm_r_rot = (0.35 + 1.15 * push, 0, 0)
        arm_l_rot = (0.45, 0, 0.25)
        root.location.z = 0.05 * abs(math.cos(run))
    elif t < 3.2:
        px = 1.6 - 0.1 * smooth((t - 2.55) / 0.65)
        u = (t - 2.55) / 0.65
        leg_l_p.rotation_euler = (0, -0.25 * (1 - u), 0)
        leg_r_p.rotation_euler = (0, 0.3 * (1 - u), 0)
        arm_r_rot = (0.35 - 2.2 * smooth(u), 0, 0.15)
        arm_l_rot = (0.35 - 2.0 * smooth(u), 0, -0.15)
        root.location.z = 0.04 * smooth(u)
    elif t < 4.4:
        p = (t - 3.2) / 1.2
        px = 1.5 - 0.75 * smooth(p)
        pz = 4 * 1.05 * p * (1 - p) if p < 0.75 else 0.75 - 0.35 * (p - 0.75) / 0.25 * (1 if p <= 0.75 else 1) * 0 + (0.75 - (p - 0.75) * 0.7 / 0.25 if p > 0.75 else 0)
        pz = min(pz, 0.78)
        leg_l_p.rotation_euler = (0, -0.7 * math.sin(math.pi * min(1, p * 1.4)), 0.1)
        leg_r_p.rotation_euler = (0, 0.5 * math.sin(math.pi * min(1, p * 1.4)) + 0.6, -0.1)
        arm_r_rot = (0.35 + 3.15 * min(1, p * 1.6), 0, -0.18)
        arm_l_rot = (0.35 + 2.9 * min(1, p * 1.6), 0, 0.18)
        lean = 0.18 * (1 - p)
    elif t < 5.4:
        pz = max(0.0, 0.75 - (t - 4.6) * 0.9)
        px = 0.95
        arm_r_rot = (-2.65, 0, 0)
        arm_l_rot = (2.65, 0, 0)
        leg_l_p.rotation_euler = (0, -0.25, 0.12)
        leg_r_p.rotation_euler = (0, -0.15, -0.12)
        if t > 5.1:
            u = smooth((t - 5.1) / 0.3)
            arm_r_rot = (-2.65 + 2.9 * u, 0, 0)
            arm_l_rot = (2.65 - 2.9 * u, 0, 0)
            leg_l_p.rotation_euler = (0, -0.1 * smooth((t - 5.1) / 0.3), 0)
            leg_r_p.rotation_euler = (0, 0.1 * smooth((t - 5.1) / 0.3), 0)
    elif t < 6.6:
        u = smooth((t - 5.4) / 1.2)
        px = 0.95
        arm_r_rot = (0.35 - 0.4 * u, 0, 0)
        arm_l_rot = (0.35 - 0.4 * u, 0, 0)
        root.location.z = 0.03 * abs(math.sin(2 * math.pi * 0.8 * (t - 5.4)))
        leg_l_p.rotation_euler = (0, -0.08, 0)
        leg_r_p.rotation_euler = (0, 0.08, 0)
    else:
        px = 0.95
        u = (t - 6.6) / 2.9
        raise_u = smooth(min(1, u * 3))
        arm_r_rot = (-2.55 * raise_u, 0, 0.35 * math.sin(2 * math.pi * 0.9 * (t - 6.6)) * raise_u)
        arm_l_rot = (2.55 * raise_u, 0, -0.35 * math.sin(2 * math.pi * 0.9 * (t - 6.6)) * raise_u)
        if 6.9 <= t < 7.9:
            root.rotation_euler.z = 2 * math.pi * smooth((t - 6.9))
        if 8.2 <= t < 8.9:
            jp = (t - 8.2) / 0.7
            root.location.z = math.sin(math.pi * jp) * 0.45
            leg_l_p.rotation_euler = (0, -0.5 * math.sin(math.pi * jp), 0)
            leg_r_p.rotation_euler = (0, 0.5 * math.sin(math.pi * jp), 0)
        elif t >= 8.9:
            leg_l_p.rotation_euler = (0, 0, 0)
            leg_r_p.rotation_euler = (0, 0, 0)
    arm_l_p.rotation_euler = arm_l_rot
    arm_r_p.rotation_euler = arm_r_rot
    root.location.x = px
    root.rotation_euler.y = lean
    return px, pz, run, arm_r_rot, arm_l_rot


def hand_world(px, pz, rot):
    ry, rz = rot[0], rot[2]
    local = (0, 0, -0.76)
    c, s = math.cos(ry), math.sin(ry)
    x = local[0] * c + local[2] * s
    z = -local[0] * s + local[2] * c
    return (px + x, -0.4, SH_Z + pz + z)


def ball_pose(t, px, pz, arm_r_rot, arm_l_rot):
    HC = [0.15, 0.75, 1.35, 1.95]
    FH = [0.45, 1.05, 1.65, 2.25]
    CATCH = 2.55
    if t < HC[0]:
        return hand_world(px, pz, arm_r_rot)
    for i in range(4):
        if HC[i] <= t < FH[i]:
            u = (t - HC[i]) / (FH[i] - HC[i])
            z = 0.85 + (0.16 - 0.85) * u ** 1.6
            return (px + 0.18, -0.35, z)
        f_end = FH[i + 1] if i < 3 else CATCH
        if FH[i] <= t < f_end:
            u = (t - FH[i]) / (f_end - FH[i])
            z = 0.16 + (0.85 - 0.16) * (2 * u - u * u)
            return (px + 0.18, -0.35, z)
    if t < 3.0:
        u = smooth((t - CATCH) / 0.45)
        hx, hy, hz = hand_world(px, pz, arm_r_rot)
        cx, cz = px + 0.1, BODY_Z + pz + 0.45
        return (hx + (cx - hx) * (1 - u), hy + (-0.1 - hy) * (1 - u), hz + (cz - hz) * (1 - u))
    if t < 4.2:
        u = smooth((t - 3.0) / 1.2)
        hx, hy, hz = hand_world(px, pz, arm_r_rot)
        return (hx, hy + 0.25 * u, hz + 0.05)
    if t < 4.35:
        u = (t - 4.2) / 0.15
        return (1.2 - 0.45 * u, -0.15 + 0.15 * u, 2.97 + 0.35 * u)
    if t < 4.7:
        u = (t - 4.35) / 0.35
        return (0.75, 0.0, 3.32 + (0.15 - 3.32) * u ** 1.8)
    if t < 5.1:
        u = (t - 4.7) / 0.4
        return (0.75, 0.0, 0.15 + 0.5 * math.sin(math.pi * u))
    if t < 5.5:
        u = (t - 5.1) / 0.4
        return (0.75 - 0.1 * u, 0.0, 0.15 + 0.22 * math.sin(math.pi * u))
    u = min(1, (t - 5.5) / 1.5)
    return (0.65 - 0.2 * u, 0.0, 0.16)


def camera_pose(t, px, pz):
    chest = (px, 0, 1.35 + pz)
    if t < 3.2:
        u = smooth(t / 3.2)
        pos = ((px + 1.6 - 0.6 * u), (-7.2 + 1.0 * u), (2.1 - 0.4 * u))
    elif t < 5.4:
        u = smooth((t - 3.2) / 2.2)
        pos = (2.9 - 1.2 * u, -6.2 + 1.8 * u, 1.7 - 0.8 * u)
    elif t < 6.6:
        u = smooth((t - 5.4) / 1.2)
        pos = (1.7 + 0.9 * u, -4.4 - 1.2 * u, 0.9 + 0.7 * u)
    else:
        u = (t - 6.6) / 2.9
        phi = -math.pi / 2 - 0.4 + 1.4 * smooth(u)
        pos = (px + 5.4 * math.cos(phi), 5.4 * math.sin(phi), 1.7 + 0.5 * u)
    return pos, chest


for frame in range(FRAMES):
    t = frame / FPS
    px, pz, run, arr, arl = player_pose(t)
    ball.location = ball_pose(t, px, pz, arr, arl)
    cam_pos, tgt = camera_pose(t, px, pz)
    cam.location = cam_pos
    target.location = tgt

    swing = 0.0
    if t > 4.25:
        dt = t - 4.25
        swing = 0.35 * math.exp(-dt * 2.5) * math.sin(dt * 11)
    net_p.rotation_euler = (swing, swing * 0.6, 0)

    celeb = smooth((t - 6.6) / 0.9) if t > 6.6 else 0.0
    for (e, phase, rate) in crowd:
        bob = 0.05 * math.sin(3 * t * rate + phase)
        jump = 0.22 * abs(math.sin(2 * math.pi * 1.1 * t + phase)) * celeb
        e.location.z += bob + jump
        for ch in e.children:
            if ch.get("is_arm"):
                ch.rotation_euler.x = -math.pi * 0.85 * celeb * (0.6 + 0.4 * math.sin(phase))
    for fm in flashes:
        v = max(0.0, math.sin(t * 7 + hash(fm.name) % 10))
        strength = 14 * v * (0.3 + 0.7 * celeb) + (8 * v if rng.random() < 0.02 else 0)
        fm.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = strength
    for (c, cx, cy, phase, rate) in confetti:
        age = t - 6.55
        if age < 0:
            c.location.z = 9
        else:
            z = 8 - 2.1 * age * rate
            c.location = (cx + 0.4 * math.sin(age * rate + phase),
                          cy + 0.4 * math.cos(age * 0.8 * rate),
                          max(-0.05, z))
            c.rotation_euler = (age * rate * 3 + phase, age * rate * 2, phase)

    scene.render.filepath = f"{OUT_DIR}/f_{frame:04d}.png"
    bpy.ops.render.render(write_still=True)
    if frame % 24 == 0:
        print(f"RENDERED {frame}/{FRAMES}", flush=True)

print("ALL_FRAMES_DONE", flush=True)
