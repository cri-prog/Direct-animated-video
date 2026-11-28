import numpy as np
from PIL import Image

SRC = "/mnt/vibefs/uploads/4a17abbb-d8ac-4634-8ddc-0bb0645a72da/Vyqas2dY-image.png"
FPS = 24
DUR = 8.0
TOTAL = int(FPS * DUR)

base = np.asarray(Image.open(SRC).convert("RGB"), dtype=np.float32)
H, W, _ = base.shape

EYE_L = (0.65 * W, 0.45 * H)
EYE_R = (0.75 * W, 0.45 * H)
EYE_BOX = (int(0.60 * W), int(0.40 * H), int(0.80 * W), int(0.50 * H))
HAIR_BOX = (int(0.55 * W), int(0.10 * H), int(0.92 * W), int(0.72 * H))
CHAR_X0 = int(0.52 * W)
CHAR_BOX = (int(0.54 * W), int(0.08 * H), W, H)

WIND_TAU = 2 * np.pi * 3 / DUR
BREATH_TAU = 2 * np.pi * 2 / DUR
GLOW_TAU = 2 * np.pi * 2 / DUR

rng = np.random.default_rng(42)
N_DROPS = 170
drops = np.column_stack([
    rng.uniform(-60, W + 60, N_DROPS),
    rng.uniform(0, H, N_DROPS),
    rng.uniform(520, 950, N_DROPS),
    rng.uniform(13, 26, N_DROPS),
    rng.uniform(35, 100, N_DROPS),
])

N_MOTES = 26
motes = np.column_stack([
    rng.uniform(0, CHAR_X0, N_MOTES),
    rng.uniform(0, H, N_MOTES),
    rng.uniform(6, 18, N_MOTES),
    rng.uniform(0, 6.28, N_MOTES),
    rng.uniform(25, 60, N_MOTES),
])

BLINKS = [1.4, 4.7, 7.2]
BLINK_DUR = 0.26

ex0, ey0, ex1, ey1 = EYE_BOX

X0, Y0, X1, Y1 = CHAR_BOX
cw, ch = X1 - X0, Y1 - Y0

yy, xx = np.mgrid[Y0:Y1, X0:X1].astype(np.float32)

fx0, fy0, fx1, fy1 = float(X0), float(Y0), float(X1), float(Y1)
edge = 46.0
ramp_x = np.minimum((xx - fx0) / edge, (fx1 - 1 - xx) / edge)
ramp_y = np.minimum((yy - fy0) / edge, (fy1 - 1 - yy) / edge)
mask = np.clip(ramp_x, 0, 1) * np.clip(ramp_y, 0, 1)
mask3 = mask[..., None]

hx0, hy0, hx1, hy1 = HAIR_BOX
hair_amp = np.zeros((ch, cw), dtype=np.float32)
hair_rows = np.clip((yy - hy0) / (hy1 - hy0), 0, 1)
hair_cols = np.clip(1 - np.abs(xx - (hx0 + hx1) / 2) / (hx1 - hx0) * 1.5, 0, 1)
hair_amp = 5.5 * hair_rows ** 1.6 * hair_cols


def bilinear(img, xs, ys):
    h, w, _ = img.shape
    x0 = np.clip(np.floor(xs).astype(np.int32), 0, w - 2)
    y0 = np.clip(np.floor(ys).astype(np.int32), 0, h - 2)
    fx = np.clip(xs - x0, 0, 1)[..., None]
    fy = np.clip(ys - y0, 0, 1)[..., None]
    p00 = img[y0, x0]
    p01 = img[y0, x0 + 1]
    p10 = img[y0 + 1, x0]
    p11 = img[y0 + 1, x0 + 1]
    return (p00 * (1 - fx) * (1 - fy) + p01 * fx * (1 - fy)
            + p10 * (1 - fx) * fy + p11 * fx * fy)


def blink_amount(t):
    for b in BLINKS:
        if b <= t <= b + BLINK_DUR:
            u = (t - b) / BLINK_DUR
            return math_sin_pi(u)
    return 0.0


def math_sin_pi(u):
    return np.sin(np.pi * u) ** 1.5


frames = []
for f in range(TOTAL):
    t = f / FPS
    frame = base.copy()

    glow = 1 + 0.055 * np.sin(GLOW_TAU * t)
    frame[:, :CHAR_X0] *= glow
    frame[:, :CHAR_X0] = frame[:, :CHAR_X0] * (1 - 0.02 + 0.02 * np.sin(GLOW_TAU * t * 1.0 + 1.2))

    for mx, my, speed, phase, alpha in motes:
        y = (my - speed * t * 0.35 + 6 * np.sin(1.5 * t + phase)) % H
        x = mx + 10 * np.sin(0.4 * t + phase)
        c = int(alpha * (0.6 + 0.4 * np.sin(2 * t + phase)))
        frame[int(y) - 1:int(y) + 1, int(max(0, x)):int(x) + 2] += c

    bob = 2.6 * np.sin(BREATH_TAU * t)
    sway_t = np.sin(WIND_TAU * t + 0.3)

    dx_field = hair_amp * (sway_t + 0.3 * np.sin(WIND_TAU * t * 2 + yy / 60.0))
    dy_field = bob + 0.8 * np.sin(WIND_TAU * t + yy / 90.0) * hair_rows

    src_x = xx + dx_field
    src_y = yy + dy_field
    region = bilinear(base, src_x, src_y)
    frame[Y0:Y1, X0:X1] = frame[Y0:Y1, X0:X1] * (1 - mask3) + region * mask3

    bk = blink_amount(t)
    if bk > 0.01:
        box_h = ey1 - ey0
        ys_eye = np.arange(ey0, ey1, dtype=np.float32)
        src_y = ey0 + (ys_eye - ey0) * (1 + 2.2 * bk)
        y0i = np.clip(np.floor(src_y).astype(np.int32), 0, H - 2)
        fy = np.clip(src_y - y0i, 0, 1)[:, None, None]
        rows0 = frame[y0i, ex0:ex1].astype(np.float32)
        rows1 = frame[y0i + 1, ex0:ex1].astype(np.float32)
        squashed = rows0 * (1 - fy) + rows1 * fy
        av = np.clip(np.minimum((ys_eye - ey0) / 12.0,
                                (ey1 - 1 - ys_eye) / 12.0), 0, 1)
        xs_eye = np.arange(ex0, ex1, dtype=np.float32)
        ah = np.clip(np.minimum((xs_eye - ex0) / 16.0,
                                (ex1 - 1 - xs_eye) / 16.0), 0, 1)
        A = ((bk ** 0.7) * av[:, None] * ah[None, :])[..., None]
        region_eye = frame[ey0:ey1, ex0:ex1].astype(np.float32)
        frame[ey0:ey1, ex0:ex1] = region_eye * (1 - A) + squashed * A

    overlay = np.zeros_like(frame)
    slant = 0.22
    ys = (drops[:, 1] + drops[:, 2] * t)
    ys = (ys % (H + 60)) - 30
    xs = drops[:, 0] - slant * ys
    lengths = drops[:, 3]
    alphas = drops[:, 4]
    for i in range(N_DROPS):
        x, y, ln, a = xs[i], ys[i], lengths[i], alphas[i]
        x0i = int(x)
        y0i = int(y)
        y1i = int(y + ln)
        x1i = int(x - slant * ln)
        if -30 < x0i < W and -30 < y0i < H:
            steps = max(2, ln.astype(int))
            for s in range(steps):
                u = s / steps
                px = int(x - slant * ln * u)
                py = int(y + ln * u)
                if 0 <= px < W and 0 <= py < H:
                    fade = 1 - u
                    frame[py, px] += a * fade * np.array([0.75, 0.82, 1.0])

    frame = np.clip(frame, 0, 255).astype(np.uint8)
    frames.append(frame)

    if f % 24 == 0:
        print("frame", f, flush=True)

np.save("portrait_frames.npy", np.stack(frames))
print("rendered", len(frames), "frames")
