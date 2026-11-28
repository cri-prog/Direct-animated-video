import math
import random

import numpy as np
from PIL import Image, ImageDraw

from anim_engine import Video, vertical_gradient, ease_in_out, clamp01

W, H = 1280, 720
FPS = 30
SPEED = 420.0
GROUND_Y = 560
RUNNER_X = W * 0.42

SKY_STOPS = [(0.0, (24, 28, 58)), (0.55, (58, 48, 92)), (1.0, (110, 80, 110))]
INK = (20, 20, 28)

JUMP_FRAMES = [172, 227, 282]
JUMP_DURATION = 20
JUMP_HEIGHT = 92
BIG_STRIKE_FRAME = 240

LIGHTNING_EVENTS = [(60, 950, 111), (BIG_STRIKE_FRAME, RUNNER_X + 160, 777),
                    (330, 250, 424)]


def world_scroll(ctx):
    return SPEED * ctx.t


def run_phase(ctx):
    return ctx.t * 2 * math.pi * (SPEED / 240.0)


def air_height(ctx):
    for jf in JUMP_FRAMES:
        if jf <= ctx.frame < jf + JUMP_DURATION:
            p = (ctx.frame - jf) / JUMP_DURATION
            return math.sin(math.pi * p) * JUMP_HEIGHT, p
    return 0.0, 0.0


def draw_sky(ctx):
    grad = vertical_gradient(W, H, SKY_STOPS)
    ctx.image.paste(Image.fromarray(grad.astype(np.uint8)), (0, 0))


def draw_clouds(draw, scroll, frame):
    rng = random.Random(11)
    for cx, cy, cw in [(rng.random() * 2000, 40 + rng.random() * 110,
                        90 + rng.random() * 130) for _ in range(9)]:
        x = ((cx - scroll * 0.08) % (W + 400)) - 200
        shade = 66 + int(14 * math.sin(frame * 0.02 + cx))
        for dx, dy, s in [(-0.35, 6, 0.55), (0, 0, 1.0), (0.4, 8, 0.6)]:
            r = cw * s
            draw.ellipse([x + cw * dx - r, cy + dy - r * 0.45, x + cw * dx + r, cy + dy + r * 0.45],
                         fill=(shade, shade, shade + 16, 235))


def draw_hills(draw, scroll):
    rng = random.Random(5)
    for i in range(14):
        bx = i * 260 - (scroll * 0.15) % 260 - 260
        r = 130 + rng.randint(0, 120)
        by = 470 + rng.randint(-20, 40)
        draw.ellipse([bx - r, by - r * 0.7, bx + r, by + r * 0.8], fill=(38, 46, 78))


def draw_stands(draw, scroll):
    base_y = 486
    step = 180
    off = (scroll * 0.35) % step
    for i in range(-1, W // step + 2):
        x = i * step - off
        draw.polygon([(x, base_y), (x + 150, base_y), (x + 170, base_y - 66), (x - 20, base_y - 66)],
                     fill=(52, 42, 74), outline=(30, 24, 48))
        for row in range(3):
            yy = base_y - 14 - row * 17
            for k in range(7):
                px = x + 12 + k * 18
                if (hash((i, row, k)) % 5) != 0:
                    c = [(210, 170, 140), (140, 160, 200), (190, 150, 170)][(i + row + k) % 3]
                    draw.ellipse([px - 3, yy - 5, px + 3, yy + 1], fill=c)


def draw_field(draw, scroll):
    top = 492
    draw.rectangle([0, top, W, GROUND_Y], fill=(46, 92, 52))
    off = (scroll * 0.6) % 90
    for i in range(-1, W // 90 + 2):
        x = i * 90 - off
        draw.line([(x, top + 6), (x, GROUND_Y)], fill=(70, 110, 78), width=4)
        draw.ellipse([x + 20, top + 26, x + 68, top + 74], fill=(36, 74, 42))
        draw.ellipse([x + 46, top + 40, x + 84, top + 78], fill=(58, 104, 62))


def draw_track(draw, scroll):
    draw.rectangle([0, GROUND_Y, W, H], fill=(178, 60, 48))
    draw.rectangle([0, GROUND_Y, W, GROUND_Y + 8], fill=(120, 38, 30))
    for lane in range(1, 4):
        y = GROUND_Y + 26 + lane * 44
        draw.line([(0, y), (W, y)], fill=(235, 225, 215), width=4)
    step = 160
    off = scroll % step
    for i in range(-1, W // step + 2):
        x = i * step - off
        for lane in range(4):
            y = GROUND_Y + 12 + lane * 44
            draw.line([(x, y), (x + 74, y)], fill=(235, 225, 215), width=6)


def draw_hurdles(draw, scroll):
    for jf in JUMP_FRAMES:
        wx = RUNNER_X + SPEED * (jf + JUMP_DURATION / 2) / FPS
        sx = wx - scroll
        if -80 < sx < W + 80:
            top = GROUND_Y - 72
            draw.line([(sx - 26, top), (sx - 26, GROUND_Y)], fill=(230, 230, 235), width=6)
            draw.line([(sx + 26, top), (sx + 26, GROUND_Y)], fill=(230, 230, 235), width=6)
            draw.line([(sx - 34, top), (sx + 34, top)], fill=(250, 250, 255), width=10)
            for k in range(4):
                x0 = sx - 30 + k * 16
                draw.line([(x0, top), (x0 + 8, top)], fill=(40, 40, 60), width=10)


def bolt_points(x, y0, y1, rng, jitter=34):
    pts = [(x, y0)]
    y = y0
    while y < y1 - 40:
        y += rng.randint(36, 64)
        x += rng.randint(-jitter, jitter)
        pts.append((x, min(y, y1)))
    pts.append((x, y1))
    return pts


def draw_bolt(draw, x, seed, ground_y=GROUND_Y - 10):
    fr = random.Random(seed)
    pts = bolt_points(x, 90, ground_y, fr)
    for wd, c in [(18, (90, 80, 220, 60)), (10, (130, 120, 255, 130)),
                  (5, (220, 220, 255, 230)), (2, (255, 255, 255, 255))]:
        draw.line(pts, fill=c, width=wd, joint="curve")
    for i in range(1, len(pts) - 1):
        if fr.random() < 0.45:
            bx, by = pts[i]
            bpts = [(bx, by)]
            for _ in range(fr.randint(2, 4)):
                by += fr.randint(24, 46)
                bx += fr.choice([-1, 1]) * fr.randint(18, 44)
                bpts.append((bx, by))
            for wd, c in [(7, (120, 110, 255, 120)), (3, (190, 190, 255, 200))]:
                draw.line(bpts, fill=c, width=wd, joint="curve")
    hx, hy = pts[-1]
    for r, a in [(46, 70), (28, 110), (14, 180)]:
        draw.ellipse([hx - r, hy - r * 0.5, hx + r, hy + r * 0.5], fill=(255, 255, 220, a))


def flash_intensity(frame):
    total = 0.0
    for start, _, _ in LIGHTNING_EVENTS:
        for offset, amp in [(0, 1.0), (3, 0.6), (6, 0.5)]:
            d = frame - (start + offset)
            if 0 <= d < 5:
                total += (1 - d / 5.0) * amp
    return min(1.0, total)


def active_bolts(frame):
    return [(x, seed) for start, x, seed in LIGHTNING_EVENTS if start <= frame < start + 12]


def draw_stickman(draw, x, y, phase, air, victory, flash):
    bob = -7 * abs(math.sin(phase)) if air == 0 else 0
    hip_y = y + bob - air
    lean = 10 if not victory else 2
    neck_x, neck_y = x + lean, hip_y - 62
    head_r = 15
    head_y = neck_y - head_r - 6
    thigh = shin = 34
    arm, forearm = 28, 26
    body_c = (60, 60, 80) if flash > 0.5 else INK
    lw = 8
    tuck = clamp01(air / 40.0)

    def limb(ox, oy, a1, l1, a2, l2):
        kx = ox + l1 * math.sin(a1)
        ky = oy + l1 * math.cos(a1)
        ex = kx + l2 * math.sin(a1 + a2)
        ey = ky + l2 * math.cos(a1 + a2)
        return [(ox, oy), (kx, ky), (ex, ey)]

    for ph_off in (0.0, math.pi):
        a_th = 0.55 * math.sin(phase + ph_off) + 0.15
        a_knee = -(0.9 + 0.8 * math.sin(phase + ph_off - 1.0))
        if tuck > 0:
            a_th = a_th * (1 - tuck) + (-1.1 * tuck)
            a_knee = a_knee * (1 - tuck) + (-2.2 * tuck)
        pts = limb(x, hip_y, a_th, thigh, a_knee, shin)
        draw.line(pts, fill=body_c, width=lw, joint="curve")
        fx, fy = pts[-1]
        draw.ellipse([fx - 7, fy - 4, fx + 9, fy + 4], fill=body_c)

    draw.line([(neck_x, neck_y), (x, hip_y)], fill=body_c, width=lw + 2)

    for ph_off in (math.pi, 0.0):
        if victory:
            a_up, a_el = -2.6, -0.4
        else:
            a_up = -0.7 * math.sin(phase + ph_off) - 0.4
            a_el = -1.2 - 0.4 * math.sin(phase + ph_off)
            if tuck > 0:
                a_up = a_up * (1 - tuck) + (-2.2 * tuck)
        pts = limb(neck_x, neck_y + 8, a_up, arm, a_el, forearm)
        draw.line(pts, fill=body_c, width=lw - 1, joint="curve")

    draw.ellipse([neck_x - head_r, head_y - head_r, neck_x + head_r, head_y + head_r], fill=body_c)

    if air == 0:
        sw = 40 - 10 * bob / 7
        draw.ellipse([x - sw, GROUND_Y + 6 - 8, x + sw, GROUND_Y + 6 + 8], fill=(0, 0, 0, 80))


def draw_speed_lines(draw, scroll):
    rng = random.Random(77)
    for i in range(6):
        y = 380 + rng.randint(0, 200)
        t = ((scroll * 1.4 + i * 220) % 520) / 520
        if t < 0.5:
            x = W * (1.1 - 1.3 * t)
            a = int(70 * (1 - t * 2))
            draw.line([(x, y), (x + 60, y)], fill=(255, 255, 255, a), width=3)


def make_scene(duration, camera_plan=None):
    def scene(ctx):
        scroll = world_scroll(ctx)
        phase = run_phase(ctx)
        frame = ctx.frame
        draw = ctx.draw

        draw_sky(ctx)
        draw_clouds(draw, scroll, frame)
        draw_hills(draw, scroll)
        draw_stands(draw, scroll)
        draw_field(draw, scroll)
        draw_track(draw, scroll)

        draw_hurdles(draw, scroll)

        for x, seed in active_bolts(frame):
            draw_bolt(draw, x, seed)

        flash = flash_intensity(frame)
        if flash > 0:
            white = Image.new("RGBA", (W, H), (200, 205, 255, int(110 * flash)))
            ctx.image.alpha_composite(white)

        draw_speed_lines(draw, scroll)

        air, _ = air_height(ctx)
        victory = ctx.scene_index == 2
        prev_air = ctx.state.get("air", 0.0)
        if prev_air == 0 and air == 0:
            s = math.sin(phase)
            if ctx.state.get("foot_sign", 0) * s < 0:
                ctx.particles.spawn(6, random.Random(frame), RUNNER_X - 10, GROUND_Y + 4,
                                    spread=8, speed=(30, 120), life=(0.3, 0.8), size=(2, 5),
                                    colors=((210, 170, 150), (180, 140, 120)), gravity=140)
            ctx.state["foot_sign"] = math.copysign(1, s) if s != 0 else ctx.state.get("foot_sign", 1)
        ctx.state["air"] = air

        if frame == BIG_STRIKE_FRAME:
            ctx.state["embers_done"] = False
        if 0 < frame - BIG_STRIKE_FRAME <= 10 and not ctx.state.get("embers_done"):
            ctx.particles.spawn(4, random.Random(frame * 7), RUNNER_X + 160, GROUND_Y - 20,
                                spread=30, speed=(60, 220), life=(0.5, 1.2), size=(2, 5),
                                colors=((255, 230, 140), (255, 180, 80), (200, 160, 255)),
                                gravity=260)
            if frame == BIG_STRIKE_FRAME + 10:
                ctx.state["embers_done"] = True
        if ctx.scene_index == 2 and ctx.scene_frame % 6 == 0:
            ctx.particles.spawn(3, random.Random(frame), RUNNER_X + random.uniform(-60, 60),
                                GROUND_Y - random.uniform(0, 120), spread=10, speed=(10, 40),
                                life=(1.0, 2.0), size=(2, 4),
                                colors=((255, 200, 120), (255, 160, 90)), upward_bias=50)

        draw_stickman(draw, RUNNER_X, GROUND_Y + 2, phase, air, victory, flash)
        ctx.particles.draw(draw)

        if camera_plan:
            camera_plan(ctx)

    return scene


def camera_plan(ctx):
    cam = ctx.camera
    if ctx.scene_index == 0:
        cam.zoom = 1.0 + 0.08 * ease_in_out(ctx.scene_t / 5.0)
    elif ctx.scene_index == 1:
        cam.zoom = 1.08 - 0.08 * ease_in_out(ctx.scene_t / 5.0)
        if ctx.frame == BIG_STRIKE_FRAME:
            cam.shake(14)
    elif ctx.scene_index == 2:
        cam.zoom = 1.0 + 0.15 * ease_in_out(ctx.scene_t / 2.0)
        cam.offset = (-(RUNNER_X - W / 2) * (cam.zoom - 1), -(GROUND_Y - 120 - H / 2) * (cam.zoom - 1))


def main():
    video = Video(W, H, FPS, bg=(24, 28, 58))
    video.motion_blur = 0.3
    video.bloom_strength = 0.9
    video.vignette_strength = 0.32
    video.add(5.0, make_scene(5))
    video.add(5.0, make_scene(5))
    video.add(2.0, make_scene(2))
    total = video.render("stickman_engine_video.mp4")
    print("frames:", total)


if __name__ == "__main__":
    main()
