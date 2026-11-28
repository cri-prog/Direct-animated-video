import math
import random

import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw

W, H = 1280, 720
FPS = 30
DURATION = 12
TOTAL_FRAMES = FPS * DURATION

SKY_TOP = (24, 28, 58)
SKY_MID = (58, 48, 92)
SKY_LOW = (110, 80, 110)
TRACK_RED = (178, 60, 48)
TRACK_RED_DARK = (150, 48, 38)
LANE_WHITE = (235, 225, 215)
GRASS = (46, 92, 52)
GRASS_DARK = (36, 74, 42)
INK = (20, 20, 28)

RUN_SPEED = 420.0
GROUND_Y = 560


def sky_background(phase):
    rows = np.linspace(0, 1, H)[:, None]
    t = np.clip(rows * 1.6, 0, 1)
    top = np.array(SKY_TOP, dtype=float)
    mid = np.array(SKY_MID, dtype=float)
    low = np.array(SKY_LOW, dtype=float)
    grad = np.where(t < 0.55, top + (mid - top) * (t / 0.55), mid + (low - mid) * ((t - 0.55) / 0.45))
    return np.broadcast_to(grad[:, None, :], (H, W, 3))


def draw_clouds(draw, scroll, frame):
    rng = random.Random(11)
    cloud_data = [(rng.random() * 2000, 40 + rng.random() * 110, 90 + rng.random() * 130) for _ in range(9)]
    for cx, cy, cw in cloud_data:
        x = ((cx - scroll * 0.08) % (W + 400)) - 200
        shade = 66 + int(14 * math.sin(frame * 0.02 + cx))
        for k, (dx, dy, s) in enumerate([(-0.35, 6, 0.55), (0, 0, 1.0), (0.4, 8, 0.6)]):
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


def draw_fence_and_field(draw, scroll):
    top = 492
    draw.rectangle([0, top, W, GROUND_Y], fill=GRASS)
    off = (scroll * 0.6) % 90
    for i in range(-1, W // 90 + 2):
        x = i * 90 - off
        draw.line([(x, top + 6), (x, GROUND_Y)], fill=(70, 110, 78), width=4)
        draw.ellipse([x + 20, top + 26, x + 68, top + 74], fill=GRASS_DARK)
        draw.ellipse([x + 46, top + 40, x + 84, top + 78], fill=(58, 104, 62))


def draw_track(draw, scroll):
    draw.rectangle([0, GROUND_Y, W, H], fill=TRACK_RED)
    draw.rectangle([0, GROUND_Y, W, GROUND_Y + 8], fill=(120, 38, 30))
    for lane in range(1, 4):
        y = GROUND_Y + 26 + lane * 44
        draw.line([(0, y), (W, y)], fill=LANE_WHITE, width=4)
    step = 160
    off = scroll % step
    for i in range(-1, W // step + 2):
        x = i * step - off
        for lane in range(4):
            y = GROUND_Y + 12 + lane * 44
            draw.line([(x, y), (x + 74, y)], fill=LANE_WHITE, width=6)
    sparkle_rng = random.Random(int(scroll) // 40)
    for _ in range(5):
        sx = sparkle_rng.randint(0, W)
        sy = GROUND_Y + 20 + sparkle_rng.randint(0, 170)
        draw.line([(sx, sy), (sx + 5, sy - 2)], fill=(255, 224, 190))


def make_bolt_points(x, y0, y1, rng, jitter=34):
    pts = [(x, y0)]
    y = y0
    while y < y1 - 40:
        y += rng.randint(36, 64)
        x += rng.randint(-jitter, jitter)
        pts.append((x, min(y, y1)))
    pts.append((x, y1))
    return pts


def branch_bolt(draw, pts, rng):
    for i in range(1, len(pts) - 1):
        if rng.random() < 0.45:
            x, y = pts[i]
            bpts = [(x, y)]
            by, bx = y, x
            for _ in range(rng.randint(2, 4)):
                by += rng.randint(24, 46)
                bx += rng.choice([-1, 1]) * rng.randint(18, 44)
                bpts.append((bx, by))
            for wd, c in [(7, (120, 110, 255, 120)), (3, (190, 190, 255, 200))]:
                draw.line(bpts, fill=c, width=wd, joint="curve")


def draw_lightning(draw, frame, flash_positions):
    rng = random.Random(991)
    for x, seed in flash_positions:
        fr = random.Random(seed)
        pts = make_bolt_points(x, 90, GROUND_Y - 10, fr)
        for wd, c in [(18, (90, 80, 220, 60)), (10, (130, 120, 255, 130)),
                      (5, (220, 220, 255, 230)), (2, (255, 255, 255, 255))]:
            draw.line(pts, fill=c, width=wd, joint="curve")
        branch_bolt(draw, pts, fr)
        hx, hy = pts[-1]
        for r, a in [(46, 70), (28, 110), (14, 180)]:
            draw.ellipse([hx - r, hy - r * 0.5, hx + r, hy + r * 0.5], fill=(255, 255, 220, a))


def flash_intensity(frame, events):
    total = 0.0
    for start, _, _ in events:
        for _flash_i, offset in enumerate([0, 3, 6]):
            d = frame - (start + offset)
            if 0 <= d < 5:
                total += (1.0 - d / 5.0) * (1.0 if offset == 0 else 0.6)
    return min(1.0, total)


def active_bolts(frame, events):
    out = []
    for start, x, seed in events:
        if start <= frame < start + 12:
            out.append((x, seed))
    return out


def draw_stickman(draw, x, y, phase, flash):
    scale = 1.0
    bob = -7 * abs(math.sin(phase))
    hip_y = y + bob
    lean = 10
    neck_x, neck_y = x + lean, hip_y - 62 * scale
    head_r = 15
    head_y = neck_y - head_r - 6

    thigh = 34
    shin = 34
    arm = 28
    forearm = 26

    body_c = INK if flash < 0.5 else (60, 60, 80)

    def limb(ox, oy, a1, l1, a2, l2):
        kx = ox + l1 * math.sin(a1)
        ky = oy + l1 * math.cos(a1)
        ex = kx + l2 * math.sin(a1 + a2)
        ey = ky + l2 * math.cos(a1 + a2)
        return [(ox, oy), (kx, ky), (ex, ey)]

    lw = 8
    for side, ph_off in [(1, 0.0), (-1, math.pi)]:
        a_th = 0.55 * math.sin(phase + ph_off) + 0.15
        a_knee = 0.9 + 0.8 * math.sin(phase + ph_off - 1.0)
        pts = limb(x, hip_y, a_th, thigh, -abs(a_knee), shin)
        draw.line(pts, fill=body_c, width=lw, joint="curve")
        fx, fy = pts[-1]
        draw.ellipse([fx - 7, fy - 4, fx + 9, fy + 4], fill=body_c)

    draw.line([(neck_x, neck_y), (x, hip_y)], fill=body_c, width=lw + 2)

    for side, ph_off in [(1, math.pi), (-1, 0.0)]:
        a_up = -0.7 * math.sin(phase + ph_off) - 0.4
        a_el = -1.2 - 0.4 * math.sin(phase + ph_off)
        pts = limb(neck_x, neck_y + 8, a_up, arm, a_el, forearm)
        draw.line(pts, fill=body_c, width=lw - 1, joint="curve")

    draw.ellipse([neck_x - head_r, head_y - head_r, neck_x + head_r, head_y + head_r], fill=body_c)

    shadow_y = GROUND_Y + 6
    sw = 40 - 10 * bob / 7
    draw.ellipse([x - sw, shadow_y - 8, x + sw, shadow_y + 8], fill=(0, 0, 0, 80))


def draw_speed_lines(draw, scroll, phase):
    rng = random.Random(77)
    for i in range(6):
        y = 380 + rng.randint(0, 200)
        t = ((scroll * 1.4 + i * 220) % 520) / 520
        if t < 0.5:
            x = W * (1.1 - 1.3 * t)
            a = int(70 * (1 - t * 2))
            draw.line([(x, y), (x + 60, y)], fill=(255, 255, 255, a), width=3)


def main():
    rng = random.Random(4)
    events = []
    f = 40
    while f < TOTAL_FRAMES - 20:
        events.append((f, rng.randint(150, 1050), rng.randint(0, 10**6)))
        f += rng.randint(55, 95)

    writer = imageio.get_writer("stickman_video.mp4", fps=FPS, codec="libx264", quality=8,
                                macro_block_size=None)
    for frame in range(TOTAL_FRAMES):
        t = frame / FPS
        scroll = RUN_SPEED * t
        phase = t * 2 * math.pi * (RUN_SPEED / 240.0)

        base = sky_background(0)
        img = Image.fromarray(base.astype(np.uint8))
        draw = ImageDraw.Draw(img, "RGBA")

        draw_clouds(draw, scroll, frame)
        draw_hills(draw, scroll)
        draw_stands(draw, scroll)
        draw_fence_and_field(draw, scroll)
        draw_track(draw, scroll)

        bolts = active_bolts(frame, events)
        flash = flash_intensity(frame, events)

        if bolts:
            draw_lightning(draw, frame, bolts)

        if flash > 0:
            white = Image.new("RGBA", (W, H), (200, 205, 255, int(110 * flash)))
            img = Image.alpha_composite(img.convert("RGBA"), white)
            draw = ImageDraw.Draw(img, "RGBA")

        draw_speed_lines(draw, scroll, phase)

        runner_x = W * 0.42
        draw_stickman(draw, runner_x, GROUND_Y + 2, phase, flash)

        if frame % 30 == 0:
            pass

        writer.append_data(np.asarray(img.convert("RGB")))

    writer.close()
    print("done")


if __name__ == "__main__":
    main()
