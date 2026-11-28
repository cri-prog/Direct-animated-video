import numpy as np
from PIL import Image, ImageDraw, ImageFilter

rng = np.random.default_rng(7)

W, H = 1920, 1080
S = 2
WS, HS = W * S, H * S
HORIZON = int(0.62 * HS)

img = Image.new("RGB", (WS, HS))
px = np.zeros((HS, WS, 3), dtype=np.float32)

SKY_STOPS = [
    (0.00, (36, 16, 66)),
    (0.30, (110, 38, 96)),
    (0.55, (196, 74, 74)),
    (0.80, (244, 132, 62)),
    (1.00, (255, 196, 110)),
]


def gradient(stops, n):
    pos = np.array([p for p, _ in stops])
    cols = np.array([c for _, c in stops], dtype=np.float32)
    t = np.clip(np.linspace(0, 1, n), 0, 1)
    out = np.zeros((n, 3), dtype=np.float32)
    for i in range(len(stops) - 1):
        m = (t >= pos[i]) & (t <= pos[i + 1])
        u = (t[m] - pos[i]) / (pos[i + 1] - pos[i] + 1e-6)
        out[m] = cols[i] * (1 - u[:, None]) + cols[i + 1] * u[:, None]
    return out


sky = gradient(SKY_STOPS, HORIZON)
px[:HORIZON] = sky[:, None, :]

OCEAN_STOPS = [
    (0.00, (232, 130, 82)),
    (0.10, (150, 70, 90)),
    (0.40, (76, 40, 88)),
    (1.00, (30, 18, 56)),
]
ocean_h = HS - HORIZON
ocean = gradient(OCEAN_STOPS, ocean_h)
px[HORIZON:] = ocean[:, None, :]

SUN_X, SUN_Y = int(0.60 * WS), int(0.545 * HS)
SUN_R = int(0.075 * HS)

yy, xx = np.mgrid[0:HS, 0:WS].astype(np.float32)
d2 = (xx - SUN_X) ** 2 + (yy - SUN_Y) ** 2
glow = np.exp(-d2 / (2 * (2.6 * SUN_R) ** 2))
sun_tint = np.array([255, 190, 120], dtype=np.float32)
px += glow[..., None] * 110 * (sun_tint / 255.0)[None, None, :]

rr = np.sqrt(d2)
disc = rr < SUN_R
edge = np.clip((SUN_R - rr) / (1.5 * S), 0, 1)
sun_col = np.array([255, 236, 190], dtype=np.float32)
for c in range(3):
    px[..., c] = np.where(disc, px[..., c] * (1 - edge) + sun_col[c] * edge, px[..., c])

refl_cx = SUN_X
below = yy > HORIZON
depth = (yy - HORIZON) / (HS - HORIZON)
col_w = (26 + 90 * depth) * S
col_mask = below * (np.abs(xx - refl_cx) < col_w)
streak_noise = rng.random((HS, WS))
streaks = (np.sin(yy / (2.5 * S) + streak_noise * 40) > 0.55).astype(np.float32)
refl_strength = (1 - depth) * 0.85 * streaks * col_mask
refl_col = np.array([255, 168, 96], dtype=np.float32)
px += refl_strength[..., None] * refl_col[None, None, :] * 0.45

cloud_img = Image.new("RGBA", (WS, HS), (0, 0, 0, 0))
cd = ImageDraw.Draw(cloud_img)
clouds = [
    (0.16, 0.14, 0.30, 0.030, (120, 52, 96)),
    (0.55, 0.10, 0.34, 0.026, (104, 44, 88)),
    (0.82, 0.20, 0.26, 0.024, (134, 58, 92)),
    (0.32, 0.30, 0.28, 0.030, (178, 78, 84)),
    (0.72, 0.36, 0.30, 0.026, (204, 96, 78)),
    (0.10, 0.42, 0.22, 0.024, (226, 118, 70)),
]
for cx, cy, cw, chh, col in clouds:
    cx, cy, cw, chh = cx * WS, cy * HS, cw * WS, chh * HS
    for k in range(5):
        ox = rng.uniform(-0.45, 0.45) * cw
        oy = rng.uniform(-0.5, 0.5) * chh * 0.6
        r = chh * rng.uniform(0.6, 1.1)
        cd.ellipse([cx + ox - r * 2.2, cy + oy - r, cx + ox + r * 2.2, cy + oy + r],
                   fill=col + (200,))
cloud_img = cloud_img.filter(ImageFilter.GaussianBlur(3.5 * S))
bottom_lit = Image.new("RGBA", (WS, HS), (0, 0, 0, 0))
bl = ImageDraw.Draw(bottom_lit)
for cx, cy, cw, chh, col in clouds:
    cy2, cw2, chh2 = cy * HS, cw * WS, chh * HS
    col2 = (min(col[0] + 90, 255), min(col[1] + 70, 255), min(col[2] + 30, 255), 150)
    bl.ellipse([cx * WS - cw2 * 0.8, cy2 + chh2 * 0.4,
                cx * WS + cw2 * 0.8, cy2 + chh2 * 1.1], fill=col2)
bottom_lit = bottom_lit.filter(ImageFilter.GaussianBlur(2.5 * S))
cloud_img = Image.alpha_composite(cloud_img, bottom_lit)
img_arr = Image.fromarray(np.clip(px, 0, 255).astype(np.uint8))
img_arr = img_arr.convert("RGBA")
img_arr = Image.alpha_composite(img_arr, cloud_img)
px = np.asarray(img_arr.convert("RGB"), dtype=np.float32)

SHORE_Y = 0.845
shore_x = np.linspace(0, WS, 400)
shore_y = (SHORE_Y + 0.012 * np.sin(shore_x / WS * 5.2 + 1.1)
           + 0.007 * np.sin(shore_x / WS * 11.0)) * HS
shore_map = np.interp(xx[0], shore_x, shore_y)

sand_top = int(shore_y.min() - 0.02 * HS)
sand_stop_n = HS - sand_top
SAND_STOPS = [
    (0.00, (188, 128, 88)),
    (0.15, (214, 152, 100)),
    (1.00, (168, 106, 66)),
]
sand = gradient(SAND_STOPS, sand_stop_n)
sand_rows = yy >= shore_map
sand_idx = np.clip((yy - sand_top).astype(int), 0, sand_stop_n - 1)
for c in range(3):
    px[..., c] = np.where(sand_rows, sand[sand_idx, c], px[..., c])

wet = (yy >= shore_map - 3 * S) & (yy <= shore_map + 14 * S)
for c in range(3):
    px[..., c] = np.where(wet, px[..., c] * 0.82 + 18, px[..., c])

grain = rng.normal(0, 3.0, (HS, WS, 1)).astype(np.float32)
px += grain * sand_rows[..., None]

img = Image.fromarray(np.clip(px, 0, 255).astype(np.uint8))
draw = ImageDraw.Draw(img, "RGBA")

wave_lines = [
    (0.70, 0.010, 110),
    (0.745, 0.008, 140),
    (0.79, 0.007, 175),
    (0.825, 0.006, 210),
]
for base, amp, alpha in wave_lines:
    pts = []
    for xw in range(0, WS + 8 * S, 8 * S):
        yw = (base + amp * np.sin(xw / WS * 7.5 + base * 40)
              + amp * 0.5 * np.sin(xw / WS * 17 + base * 90)) * HS
        pts.append((xw, yw))
    draw.line(pts, fill=(255, 236, 214, alpha), width=int(1.6 * S))

PALM = (26, 12, 30, 255)


def palm_tree(bx, by, height, lean, fronds=9, scale=1.0):
    pts = []
    n = 40
    for i in range(n + 1):
        u = i / n
        x = bx + lean * height * u * u
        y = by - height * u
        w = (0.030 * height) * (1 - 0.75 * u)
        pts.append((x, y, w))
    for x, y, w in pts:
        draw.ellipse([x - w, y - w, x + w, y + w], fill=PALM)
    top_x = pts[-1][0]
    top_y = pts[-1][1]
    for k in range(fronds):
        ang = -170 + k * (340 / fronds) + rng.uniform(-6, 6)
        a = np.radians(ang)
        fl = (0.55 + 0.12 * rng.random()) * height * 0.62
        fx, fy = [], []
        m = 26
        droop = 0.55 + 0.25 * rng.random()
        for i in range(m + 1):
            u = i / m
            px_ = top_x + np.cos(a) * fl * u * (1 - 0.25 * u)
            py_ = top_y + np.sin(a) * fl * u * droop + 0.9 * fl * u * u
            fx.append(px_)
            fy.append(py_)
        for i in range(m):
            w0 = (0.016 * height) * (1 - i / m * 0.85) + 1
            draw.line([fx[i], fy[i], fx[i + 1], fy[i + 1]], fill=PALM,
                      width=max(1, int(w0 * scale)))
        for i in range(0, m, 3):
            w0 = 0.020 * height * (1 - i / m * 0.7)
            draw.ellipse([fx[i] - w0, fy[i] - w0, fx[i] + w0, fy[i] + w0], fill=PALM)
    for _ in range(3):
        c_r = 0.025 * height
        c_a = rng.uniform(0, 6.28)
        draw.ellipse([top_x + np.cos(c_a) * c_r - c_r, top_y + np.sin(c_a) * c_r * 0.7 - c_r,
                      top_x + np.cos(c_a) * c_r + c_r, top_y + np.sin(c_a) * c_r * 0.7 + c_r],
                     fill=PALM)


palm_tree(0.865 * WS, 1.02 * HS, 0.62 * HS, -0.22, fronds=10, scale=1.0)
palm_tree(0.965 * WS, 1.05 * HS, 0.44 * HS, -0.30, fronds=8, scale=0.85)
palm_tree(0.055 * WS, 1.00 * HS, 0.34 * HS, 0.26, fronds=8, scale=0.8)

for _ in range(9):
    bx = rng.uniform(0.2, 0.75) * WS
    by = rng.uniform(0.16, 0.34) * HS
    s_ = rng.uniform(0.5, 1.1) * S * 6
    draw.line([bx - s_, by, bx, by - s_ * 0.45, bx + s_, by],
              fill=(30, 14, 34, 230), width=max(1, int(1.2 * S)), joint="curve")

img = img.resize((W, H), Image.LANCZOS)
arr = np.asarray(img, dtype=np.float32)

gy, gx = np.mgrid[0:H, 0:W].astype(np.float32)
vig = 1 - 0.28 * (((gx - W / 2) / (W / 2)) ** 2 + ((gy - H / 2) / (H / 2)) ** 2)
arr *= vig[..., None]

arr += rng.normal(0, 1.6, arr.shape)
arr = np.clip(arr, 0, 255).astype(np.uint8)

Image.fromarray(arr).save("sunset_beach.png", optimize=True)
print("saved sunset_beach.png")
