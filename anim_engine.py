"""Reusable 2D animation engine: scenes, easing, camera, particles, post-FX, MP4 output."""

import math
import random

import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def linear(t):
    return t


def ease_in_out(t):
    return 0.5 - 0.5 * math.cos(math.pi * t)


def ease_out_cubic(t):
    return 1 - (1 - t) ** 3


def ease_out_back(t):
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


def ease_out_bounce(t):
    n1, d1 = 7.5625, 2.75
    if t < 1 / d1:
        return n1 * t * t
    if t < 2 / d1:
        t -= 1.5 / d1
        return n1 * t * t + 0.75
    if t < 2.5 / d1:
        t -= 2.25 / d1
        return n1 * t * t + 0.9375
    t -= 2.625 / d1
    return n1 * t * t + 0.984375


def clamp01(t):
    return max(0.0, min(1.0, t))


def vertical_gradient(w, h, stops):
    rows = np.linspace(0, 1, h)
    pos = np.array([p for p, _ in stops])
    cols = np.array([c for _, c in stops], dtype=float)
    out = np.stack([np.interp(rows, pos, cols[:, i]) for i in range(3)], axis=1)
    return np.broadcast_to(out[:, None, :], (h, w, 3))


class Particle:
    __slots__ = ("x", "y", "vx", "vy", "life", "max_life", "size", "color", "gravity", "drag", "shrink")

    def __init__(self, x, y, vx, vy, life, size, color, gravity=0.0, drag=1.0, shrink=True):
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.life = self.max_life = life
        self.size = size
        self.color = color
        self.gravity = gravity
        self.drag = drag
        self.shrink = shrink

    def update(self, dt):
        self.vy += self.gravity * dt
        self.vx *= self.drag
        self.vy *= self.drag
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.life -= dt

    @property
    def dead(self):
        return self.life <= 0


class ParticleSystem:
    def __init__(self):
        self.particles = []

    def spawn(self, n, rng, x, y, spread=40, speed=(20, 90), life=(0.4, 1.0), size=(2, 6),
              colors=((200, 200, 200),), gravity=0.0, drag=0.98, upward_bias=0.0):
        for _ in range(n):
            a = rng.uniform(0, 2 * math.pi)
            sp = rng.uniform(*speed)
            vx = math.cos(a) * sp
            vy = math.sin(a) * sp - upward_bias
            self.particles.append(Particle(
                x + rng.uniform(-spread, spread), y + rng.uniform(-spread * 0.3, spread * 0.3),
                vx, vy, rng.uniform(*life), rng.uniform(*size),
                colors[rng.randrange(len(colors))], gravity, drag))

    def update(self, dt):
        for p in self.particles:
            p.update(dt)
        self.particles = [p for p in self.particles if not p.dead]

    def draw(self, draw):
        for p in self.particles:
            a = int(255 * clamp01(p.life / p.max_life))
            r = p.size * (p.life / p.max_life if p.shrink else 1.0)
            draw.ellipse([p.x - r, p.y - r, p.x + r, p.y + r], fill=p.color + (a,))


class Camera:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.zoom = 1.0
        self.offset = (0.0, 0.0)
        self._shake = 0.0

    def shake(self, amount):
        self._shake = max(self._shake, amount)

    def update(self, dt):
        self._shake *= math.pow(0.02, dt)

    def apply(self, img, frame):
        rng = random.Random(frame)
        ox = self.offset[0] + rng.uniform(-1, 1) * self._shake
        oy = self.offset[1] + rng.uniform(-1, 1) * self._shake
        z = max(0.05, self.zoom)
        cx, cy = self.w / 2, self.h / 2
        a, d = 1 / z, 1 / z
        c = cx - ox - cx / z
        f = cy - oy - cy / z
        return img.transform((self.w, self.h), Image.AFFINE, (a, 0, c, 0, d, f),
                             resample=Image.BILINEAR, fillcolor=(8, 8, 16))


def bloom(arr, threshold=185, strength=0.85, radius=10):
    a = arr.astype(float)
    lum = a.max(axis=2, keepdims=True)
    bright = np.clip((lum - threshold) / (255 - threshold), 0, 1) * a
    blurred = Image.fromarray(np.clip(bright, 0, 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(radius))
    return np.clip(a + np.asarray(blurred, dtype=float) * strength, 0, 255).astype(np.uint8)


def vignette(arr, strength=0.3):
    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    m = 1 - strength * np.clip(d - 0.55, 0, 1) ** 1.5
    return np.clip(arr * m[..., None], 0, 255).astype(np.uint8)


def color_grade(arr, mul=(1.03, 1.0, 1.06), add=(2, 0, 6)):
    a = arr.astype(float) * np.array(mul) + np.array(add)
    return np.clip(a, 0, 255).astype(np.uint8)


class Ctx:
    def __init__(self, frame, t, scene_index, scene_frame, scene_t, camera, particles, state):
        self.frame = frame
        self.t = t
        self.scene_index = scene_index
        self.scene_frame = scene_frame
        self.scene_t = scene_t
        self.camera = camera
        self.particles = particles
        self.state = state
        self.image = None
        self.draw = None


class Video:
    def __init__(self, w, h, fps, bg=(10, 10, 20)):
        self.w, self.h, self.fps = w, h, fps
        self.scenes = []
        self.bg = bg
        self.post = True
        self.motion_blur = 0.35
        self.bloom_strength = 0.85
        self.bloom_threshold = 185
        self.vignette_strength = 0.3

    def add(self, duration_s, draw_fn):
        self.scenes.append((int(round(duration_s * self.fps)), draw_fn))
        return self

    def render(self, path, on_frame=None):
        total = sum(f for f, _ in self.scenes)
        camera = Camera(self.w, self.h)
        particles = ParticleSystem()
        state = {}
        prev = None
        writer = imageio.get_writer(path, fps=self.fps, codec="libx264", quality=8,
                                    macro_block_size=None)
        frame = 0
        try:
            for scene_index, (frames, fn) in enumerate(self.scenes):
                for sf in range(frames):
                    ctx = Ctx(frame, frame / self.fps, scene_index, sf, sf / self.fps,
                              camera, particles, state)
                    camera.update(1 / self.fps)
                    particles.update(1 / self.fps)
                    img = Image.new("RGBA", (self.w, self.h), self.bg + (255,))
                    draw = ImageDraw.Draw(img, "RGBA")
                    ctx.image = img
                    ctx.draw = draw
                    fn(ctx)
                    img = camera.apply(img, frame)
                    arr = np.asarray(img.convert("RGB"))
                    if self.post:
                        if self.bloom_strength > 0:
                            arr = bloom(arr, threshold=self.bloom_threshold,
                                        strength=self.bloom_strength)
                        arr = color_grade(arr)
                        arr = vignette(arr, self.vignette_strength)
                    if prev is not None and self.motion_blur > 0:
                        arr = (arr.astype(float) * (1 - self.motion_blur)
                               + prev.astype(float) * self.motion_blur).astype(np.uint8)
                    prev = arr
                    if on_frame:
                        on_frame(ctx, arr)
                    writer.append_data(arr)
                    frame += 1
        finally:
            writer.close()
        return total
