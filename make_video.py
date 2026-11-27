import math

import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 720
FPS = 30
DURATION = 16
TOTAL_FRAMES = FPS * DURATION

BACKGROUND_TOP = (16, 12, 48)
BACKGROUND_BOTTOM = (60, 10, 80)


def lerp_color(c1, c2, t):
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


def ease_out_back(t):
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


def ease_in_out(t):
    return 0.5 - 0.5 * math.cos(math.pi * t)


def build_background(phase):
    rows = np.linspace(0, 1, H)[:, None]
    t = np.clip(rows + 0.08 * np.sin(phase + rows * 6.0), 0, 1)
    top = np.array(BACKGROUND_TOP, dtype=float)
    bottom = np.array(BACKGROUND_BOTTOM, dtype=float)
    grad = (1 - t) * top + t * bottom
    return np.broadcast_to(grad[:, None, :], (H, W, 3))


def add_glow_field(base, phase):
    yy, xx = np.mgrid[0:H, 0:W]
    fx, fy = W * (0.5 + 0.3 * math.sin(phase * 0.9)), H * (0.45 + 0.25 * math.cos(phase * 0.7))
    d = np.sqrt((xx - fx) ** 2 + (yy - fy) ** 2) / (W * 0.6)
    glow = 70.0 * np.exp(-d ** 2 * 3.0)
    fx2, fy2 = W * (0.5 - 0.35 * math.sin(phase * 0.5 + 1.5)), H * (0.5 + 0.3 * math.sin(phase * 0.6))
    d2 = np.sqrt((xx - fx2) ** 2 + (yy - fy2) ** 2) / (W * 0.5)
    glow += 50.0 * np.exp(-d2 ** 2 * 4.0)
    base = base + glow[..., None] * np.array([0.6, 0.2, 1.0])
    return np.clip(base, 0, 255)


def load_font(size):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def draw_starfield(draw, frame, rng_seed=7):
    rng = np.random.default_rng(rng_seed)
    stars = rng.random((140, 3))
    for x, y, s in stars:
        tw = 0.4 + 0.6 * abs(math.sin(frame * 0.15 + s * 20))
        r = 1 + int(2 * s)
        c = int(120 + 135 * tw)
        draw.ellipse([x * W - r, y * H * 0.9 - r, x * W + r, y * H * 0.9 + r], fill=(c, c, min(255, c + 30)))


def draw_rotating_polygon(draw, cx, cy, radius, sides, angle, color, width=6):
    pts = [
        (cx + radius * math.cos(angle + i * 2 * math.pi / sides),
         cy + radius * math.sin(angle + i * 2 * math.pi / sides))
        for i in range(sides)
    ]
    draw.polygon(pts, outline=color, width=width)


def draw_particles(draw, frame, n=60, seed=3):
    rng = np.random.default_rng(seed)
    for i in range(n):
        x0, y0, speed, size = rng.random(), rng.random(), 0.05 + 0.2 * rng.random(), 2 + 4 * rng.random()
        y = ((y0 - frame * speed / FPS) % 1.0) * H
        x = (x0 + 0.03 * math.sin(frame * 0.03 + i)) * W
        c = int(160 + 90 * math.sin(frame * 0.1 + i))
        c = max(60, min(255, c))
        draw.ellipse([x - size, y - size, x + size, y + size], fill=(c, int(c * 0.8), 255))


def main():
    font_big = load_font(92)
    font_sub = load_font(34)
    font_small = load_font(26)

    writer = imageio.get_writer("animated_video.mp4", fps=FPS, codec="libx264", quality=8, macro_block_size=None)

    balls = [
        dict(x0=0.25, y0=0.35, r=46, hue=(255, 90, 120), phase=0.0, speed=1.6),
        dict(x0=0.72, y0=0.30, r=34, hue=(90, 200, 255), phase=2.1, speed=1.2),
        dict(x0=0.5, y0=0.62, r=26, hue=(255, 200, 70), phase=4.2, speed=2.0),
    ]

    for frame in range(TOTAL_FRAMES):
        t = frame / TOTAL_FRAMES
        phase = t * 2 * math.pi * 2

        base = add_glow_field(build_background(phase), phase)
        img = Image.fromarray(base.astype(np.uint8))
        draw = ImageDraw.Draw(img, "RGBA")

        draw_starfield(draw, frame)
        draw_particles(draw, frame)

        cx, cy = W / 2, H * 0.46
        pulse = 1 + 0.04 * math.sin(phase * 2)
        for i, (radius, sides, color, a) in enumerate([
            (300, 6, (255, 90, 160), 110),
            (240, 6, (120, 200, 255), 130),
            (180, 3, (255, 220, 120), 150),
        ]):
            alpha = int(a * min(1, frame / 45) * (0.75 + 0.25 * math.sin(phase + i)))
            color_alpha = color + (alpha,)
            draw_rotating_polygon(draw, cx, cy, radius * pulse, sides,
                                  phase * (0.3 + 0.15 * i) + i * 0.7, color_alpha)

        for b in balls:
            bounce = abs(math.sin(frame * b["speed"] / FPS * math.pi + b["phase"]))
            bx = b["x0"] * W + 40 * math.sin(frame * 0.02 + b["phase"])
            by = H * (0.25 + 0.35 * bounce)
            r = b["r"]
            shadow_r = int(r * (1 + 0.5 * (1 - bounce)))
            draw.ellipse([bx - shadow_r, H * 0.88 - shadow_r * 0.25, bx + shadow_r, H * 0.88 + shadow_r * 0.25],
                         fill=(0, 0, 0, 90))
            for k in range(3, 0, -1):
                trail = 0.15 * k
                tr = int(r * (1 - 0.12 * k))
                tb = abs(math.sin((frame - k * 2) * b["speed"] / FPS * math.pi + b["phase"]))
                tby = H * (0.25 + 0.35 * tb)
                draw.ellipse([bx - tr, tby - tr, bx + tr, tby + tr], fill=b["hue"] + (int(255 * trail),))
            draw.ellipse([bx - r, by - r, bx + r, by + r], fill=b["hue"] + (255,))
            highlight_r = int(r * 0.35)
            draw.ellipse([bx - r * 0.4, by - r * 0.5, bx - r * 0.4 + highlight_r, by - r * 0.5 + highlight_r],
                         fill=(255, 255, 255, 180))

        if frame > 20:
            appear = ease_out_back(min(1.0, (frame - 20) / 40))
            title_alpha = int(255 * min(1.0, (frame - 20) / 25))
            title = "MADE WITH CODE"
            scale = 0.6 + 0.4 * appear
            fsize = int(92 * scale)
            f_big = load_font(max(10, fsize))
            bbox = draw.textbbox((0, 0), title, font=f_big)
            tw = bbox[2] - bbox[0]
            tx = (W - tw) / 2
            ty = H * 0.62 - 20 * (1 - appear)
            shimmer = int(200 + 55 * math.sin(frame * 0.2))
            draw.text((tx + 4, ty + 4), title, font=f_big, fill=(0, 0, 0, 120))
            draw.text((tx, ty), title, font=f_big, fill=(255, 255, 255, title_alpha))
            draw.text((tx, ty), title, font=f_big, fill=(shimmer, shimmer, 255, 60))

        if frame > 55:
            sub_alpha = int(255 * min(1.0, (frame - 55) / 30))
            sub = "Python + PIL + ffmpeg"
            bbox = draw.textbbox((0, 0), sub, font=font_sub)
            tw = bbox[2] - bbox[0]
            draw.text(((W - tw) / 2, H * 0.75), sub, font=font_sub, fill=(190, 190, 220, sub_alpha))

        bbox = draw.textbbox((0, 0), f"{frame:04d} / {TOTAL_FRAMES}", font=font_small)
        draw.text((W - (bbox[2] - bbox[0]) - 24, H - 44), f"{frame:04d} / {TOTAL_FRAMES}",
                  font=font_small, fill=(255, 255, 255, 110))

        writer.append_data(np.asarray(img))

    writer.close()
    print("done")


if __name__ == "__main__":
    main()
