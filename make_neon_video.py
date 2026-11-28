import math
import random

import numpy as np
from PIL import Image, ImageDraw

from anim_engine import Video, ease_in_out, ease_out_cubic, clamp01

W, H = 1920, 1080
FPS = 24
DURATION = 20
GROUND_Y = 840
RUNNER_X = int(W * 0.38)
SPEED = 560.0

PALETTES = [
    dict(name="cyan", grid=(40, 220, 255), glow=(80, 240, 255), accent=(120, 255, 240), bg=(8, 14, 34)),
    dict(name="magenta", grid=(255, 60, 200), glow=(255, 90, 220), accent=(255, 150, 240), bg=(26, 8, 34)),
    dict(name="gold", grid=(255, 170, 40), glow=(255, 200, 80), accent=(255, 230, 140), bg=(30, 16, 8)),
]

SPIKE_FRAMES = [96, 168, 312]
SPIKE_JUMP_DUR = 22
PORTAL_FRAMES = [0, 150, 300]
FINISH_FRAME = 440


def scroll_at(frame):
    return SPEED * frame / FPS


def palette_at(frame):
    idx = sum(1 for pf in PORTAL_FRAMES[1:] if frame >= pf)
    p = PALETTES[idx % len(PALETTES)]
    for pf in PORTAL_FRAMES[1:]:
        if 0 < frame - pf <= 20:
            nxt = PALETTES[(idx + 1) % len(PALETTES)]
            return _mix(p, nxt, ease_in_out((frame - pf) / 20.0))
    return p


def _mix(a, b, t):
    return {k: (tuple(int(x + (y - x) * t) for x, y in zip(a[k], b[k])) if isinstance(a[k], tuple) else a[k])
            for k in a}


def air_height(frame):
    for jf in SPIKE_FRAMES:
        if jf <= frame < jf + SPIKE_JUMP_DUR:
            p = (frame - jf) / SPIKE_JUMP_DUR
            return math.sin(math.pi * p) * 150, p
    return 0.0, 0.0


def draw_background(ctx, pal):
    img = ctx.image
    frame = ctx.frame
    grad = np.linspace(0, 1, H)[:, None]
    top = np.array((6, 8, 24), dtype=float)
    bot = np.array(pal["bg"], dtype=float)
    cols = top + (bot - top) * grad
    base = np.broadcast_to(cols[:, None, :], (H, W, 3)).astype(np.uint8)
    img.paste(Image.fromarray(base), (0, 0))

    draw = ctx.draw
    pulse = 0.6 + 0.4 * math.sin(frame * 0.12)
    scroll = scroll_at(frame)

    rng = random.Random(3)
    for i in range(10):
        sx = rng.random() * (W + 600)
        sy = rng.random() * 500 + 40
        size = 40 + rng.random() * 160
        sides = rng.choice([3, 4, 6])
        x = ((sx - scroll * 0.12) % (W + 600)) - 300
        rot = frame * 0.01 + i
        pts = [(x + size * math.cos(rot + k * 2 * math.pi / sides),
                sy + size * math.sin(rot + k * 2 * math.pi / sides)) for k in range(sides)]
        draw.polygon(pts, outline=pal["grid"] + (50 + int(30 * pulse),), width=3)

    grid_c = pal["grid"] + (70,)
    for i in range(0, 9):
        y = 560 + i * 62
        draw.line([(0, y), (W, y)], fill=grid_c, width=2)
    step = 240
    off = (scroll * 0.5) % step
    for i in range(-1, W // step + 2):
        x = i * step - off
        draw.line([(x, 560), (x, GROUND_Y)], fill=grid_c, width=2)


def draw_ground(ctx, pal):
    draw = ctx.draw
    frame = ctx.frame
    scroll = scroll_at(frame)
    draw.rectangle([0, GROUND_Y, W, H], fill=(10, 12, 30))
    glow_line = pal["glow"] + (255,)
    draw.line([(0, GROUND_Y), (W, GROUND_Y)], fill=glow_line, width=6)
    pulse = 0.5 + 0.5 * math.sin(frame * 0.2)
    draw.line([(0, GROUND_Y + 3), (W, GROUND_Y + 3)], fill=pal["accent"] + (int(120 * pulse),), width=10)
    step = 180
    off = scroll % step
    for i in range(-1, W // step + 2):
        x = i * step - off
        draw.line([(x, GROUND_Y + 14), (x + 90, GROUND_Y + 14)], fill=pal["grid"] + (120,), width=5)


def draw_spikes(ctx, pal):
    draw = ctx.draw
    scroll = scroll_at(ctx.frame)
    for jf in SPIKE_FRAMES:
        wx = RUNNER_X + SPEED * (jf + SPIKE_JUMP_DUR / 2) / FPS
        sx = wx - scroll
        if -100 < sx < W + 100:
            base_w, hgt = 84, 110
            pts = [(sx - base_w / 2, GROUND_Y), (sx, GROUND_Y - hgt), (sx + base_w / 2, GROUND_Y)]
            draw.polygon(pts, fill=(16, 18, 40), outline=pal["glow"] + (255,))
            draw.line([(sx, GROUND_Y - hgt), (sx, GROUND_Y - hgt + 46)], fill=(255, 255, 255, 220), width=4)


def draw_portals(ctx, pal):
    draw = ctx.draw
    scroll = scroll_at(ctx.frame)
    frame = ctx.frame
    for i, pf in enumerate(PORTAL_FRAMES[1:] + [FINISH_FRAME], start=1):
        wx = RUNNER_X + SPEED * pf / FPS
        sx = wx - scroll
        if -140 < sx < W + 140:
            col = PALETTES[i % len(PALETTES)]["glow"] if pf != FINISH_FRAME else (120, 255, 160)
            rx, ry = 34, 96
            cy = GROUND_Y - 108
            for wd, a in [(16, 70), (9, 140), (4, 255)]:
                draw.ellipse([sx - rx, cy - ry, sx + rx, cy + ry],
                             outline=col + (a,), width=wd)
            spin = frame * 0.2
            for k in range(3):
                a = spin + k * 2.1
                px = sx + rx * 0.9 * math.cos(a)
                py = cy + ry * 0.9 * math.sin(a)
                draw.ellipse([px - 5, py - 5, px + 5, py + 5], fill=col + (230,))


def draw_stickman(ctx, pal, flash_land):
    draw = ctx.draw
    frame = ctx.frame
    phase = ctx.t * 2 * math.pi * (SPEED / 300.0)
    air, ap = air_height(frame)
    x = RUNNER_X
    bob = -9 * abs(math.sin(phase)) if air == 0 else 0
    hip_y = GROUND_Y - 96 + bob - air
    lean = 12
    neck = (x + lean, hip_y - 74)
    head_r = 19
    thigh = shin = 42
    arm, forearm = 34, 32
    lw = 11

    ghosts = ctx.state.setdefault("trail", [])
    ghosts.append((x, hip_y, phase, air))
    if len(ghosts) > 7:
        ghosts.pop(0)
    for gi, (gx, gy, gph, gair) in enumerate(list(ghosts)[:-1]):
        a = int(70 * (gi + 1) / len(ghosts))
        _stick(draw, gx - 26 * (len(ghosts) - gi), gy, gph, gair, False,
               pal["glow"] + (a,), lw - 4)

    core = (255, 255, 255) if flash_land > 0 else pal["glow"]
    flash = ctx.state.get("flash", 0.0)
    tuck = clamp01(air / 60.0)

    def limb(ox, oy, a1, l1, a2, l2):
        kx = ox + l1 * math.sin(a1)
        ky = oy + l1 * math.cos(a1)
        return [(ox, oy), (kx, ky), (kx + l2 * math.sin(a1 + a2), ky + l2 * math.cos(a1 + a2))]

    def seg(pts, width, col):
        draw.line(pts, fill=col, width=width, joint="curve")
        ex, ey = pts[-1]
        r = width * 0.62
        draw.ellipse([ex - r, ey - r, ex + r, ey + r], fill=col)
        sx, sy = pts[0]
        draw.ellipse([sx - r, sy - r, sx + r, sy + r], fill=col)

    for ph_off in (0.0, math.pi):
        a_th = 0.5 * math.sin(phase + ph_off) + 0.18
        a_knee = -(0.85 + 0.75 * math.sin(phase + ph_off - 1.0))
        if tuck > 0:
            a_th = a_th * (1 - tuck) + (-1.2 * tuck)
            a_knee = a_knee * (1 - tuck) + (-2.3 * tuck)
        pts = limb(x, hip_y, a_th, thigh, a_knee, shin)
        seg(pts, lw, pal["glow"] + (255,))
        seg(pts, 5, core + (255,))
        fx, fy = pts[-1]
        draw.ellipse([fx - 8, fy - 5, fx + 10, fy + 5], fill=pal["glow"] + (255,))

    seg([neck, (x, hip_y)], lw + 3, pal["glow"] + (255,))

    for ph_off in (math.pi, 0.0):
        if ctx.scene_index == 2:
            a_up, a_el = -2.7, -0.3
        else:
            a_up = -0.75 * math.sin(phase + ph_off) - 0.45
            a_el = -1.25 - 0.4 * math.sin(phase + ph_off)
            if tuck > 0:
                a_up = a_up * (1 - tuck) + (-2.3 * tuck)
        pts = limb(neck[0], neck[1] + 10, a_up, arm, a_el, forearm)
        seg(pts, lw - 2, pal["glow"] + (255,))
        seg(pts, 4, core + (255,))

    hx, hy = neck[0], neck[1] - head_r - 8
    draw.ellipse([hx - head_r, hy - head_r, hx + head_r, hy + head_r],
                 outline=pal["glow"] + (255,), width=8)
    draw.ellipse([hx - head_r + 4, hy - head_r + 4, hx + head_r - 4, hy + head_r - 4],
                 fill=core + (255,))

    if air == 0:
        sw = 52 - 12 * bob / 9
        draw.ellipse([x - sw, GROUND_Y + 8 - 9, x + sw, GROUND_Y + 8 + 9], fill=(0, 0, 0, 110))


def _stick(draw, x, hip_y, phase, air, victory, col, lw):
    neck = (x + 10, hip_y - 74)

    def limb(ox, oy, a1, l1, a2, l2):
        kx = ox + l1 * math.sin(a1)
        ky = oy + l1 * math.cos(a1)
        return [(ox, oy), (kx, ky), (kx + l2 * math.sin(a1 + a2), ky + l2 * math.cos(a1 + a2))]

    for ph_off in (0.0, math.pi):
        a_th = 0.5 * math.sin(phase + ph_off) + 0.18
        a_knee = -(0.85 + 0.75 * math.sin(phase + ph_off - 1.0))
        tuck = clamp01(air / 60.0)
        if tuck > 0:
            a_th = a_th * (1 - tuck) + (-1.2 * tuck)
            a_knee = a_knee * (1 - tuck) + (-2.3 * tuck)
        draw.line(limb(x, hip_y, a_th, 42, a_knee, 42), fill=col, width=lw, joint="curve")
    draw.line([neck, (x, hip_y)], fill=col, width=lw)
    for ph_off in (math.pi, 0.0):
        a_up = -0.75 * math.sin(phase + ph_off) - 0.45
        a_el = -1.25 - 0.4 * math.sin(phase + ph_off)
        draw.line(limb(neck[0], neck[1] + 10, a_up, 34, a_el, 32), fill=col, width=lw, joint="curve")
    draw.ellipse([neck[0] - 19, neck[1] - 27 - 19, neck[0] + 19, neck[1] - 27 + 19], outline=col, width=lw)


def scene(ctx):
    pal = palette_at(ctx.frame)
    frame = ctx.frame
    draw_background(ctx, pal)
    draw_ground(ctx, pal)
    draw_spikes(ctx, pal)
    draw_portals(ctx, pal)

    for jf in SPIKE_FRAMES:
        if jf + SPIKE_JUMP_DUR - 4 == frame:
            ctx.particles.spawn(16, random.Random(frame), RUNNER_X, GROUND_Y - 4,
                                spread=26, speed=(60, 260), life=(0.3, 0.9), size=(3, 7),
                                colors=(pal["glow"], pal["accent"], (255, 255, 255)), gravity=420)
            ctx.camera.shake(9)
    for pf in PORTAL_FRAMES[1:] + [FINISH_FRAME]:
        if frame == pf:
            ctx.particles.spawn(30, random.Random(frame), RUNNER_X, GROUND_Y - 108,
                                spread=40, speed=(80, 300), life=(0.4, 1.1), size=(3, 8),
                                colors=(pal["glow"], (255, 255, 255)))
            ctx.camera.shake(6)

    flash = 0.0
    for jf in SPIKE_FRAMES:
        d = frame - (jf + SPIKE_JUMP_DUR - 4)
        if 0 <= d < 4:
            flash = max(flash, 0.25 - 0.06 * d)
    ctx.state["flash"] = flash

    if ctx.scene_index == 2 and ctx.scene_frame % 5 == 0:
        ctx.particles.spawn(4, random.Random(frame), RUNNER_X + random.uniform(-80, 80),
                            GROUND_Y - random.uniform(0, 200), spread=12, speed=(10, 50),
                            life=(1.0, 1.8), size=(3, 6),
                            colors=(pal["glow"], pal["accent"]), upward_bias=60)

    draw_stickman(ctx, pal, flash)
    ctx.particles.draw(ctx.draw)

    cam = ctx.camera
    if ctx.scene_index == 0:
        cam.zoom = 1.0 + 0.05 * ease_out_cubic(clamp01(ctx.scene_t / 6.25))
    elif ctx.scene_index == 1:
        cam.zoom = 1.05
    else:
        cam.zoom = 1.05 + 0.1 * ease_in_out(clamp01(ctx.scene_t / 3.33))
        cam.offset = (-(RUNNER_X - W / 2) * (cam.zoom - 1),
                      -(GROUND_Y - 160 - H / 2) * (cam.zoom - 1))


def main():
    video = Video(W, H, FPS, bg=(6, 8, 24))
    video.motion_blur = 0.28
    video.bloom_strength = 1.1
    video.bloom_threshold = 150
    video.vignette_strength = 0.38
    video.add(6.25, scene)
    video.add(6.25, scene)
    video.add(7.5, scene)
    print("frames:", video.render("neon_stickman_video.mp4"))


if __name__ == "__main__":
    main()
