import glob

import numpy as np
from moviepy import AudioFileClip, ImageSequenceClip, vfx

FRAMES_DIR = "/workspace/render3d_bball"
OUT = "/workspace/animated_video/bball_dunk_video.mp4"

frames = sorted(glob.glob(f"{FRAMES_DIR}/f_*.png"))
print("frames:", len(frames))
assert len(frames) >= 220, "render incomplete"


def enhance(img):
    x = img.astype(np.float32) / 255.0
    x = (x - 0.5) * 1.08 + 0.5
    x = np.clip(x, 0, 1) ** 0.94
    return (x * 255).astype(np.uint8)


clip = ImageSequenceClip(frames, fps=24)
clip = clip.image_transform(enhance)
clip = clip.with_effects([vfx.FadeIn(0.4), vfx.FadeOut(0.7)])
clip = clip.with_audio(AudioFileClip("/workspace/animated_video/bball_soundtrack.wav"))
clip.write_videofile(OUT, codec="libx264", audio_codec="aac", fps=24, preset="medium")
print("WROTE", OUT)
