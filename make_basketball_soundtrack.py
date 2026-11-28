import numpy as np
import wave

SR = 44100
DUR = 9.5
N = int(SR * DUR)
mix = np.zeros(N)


def lowpass_fft(x, cutoff):
    X = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / (1 + (freqs / cutoff) ** 4)
    return np.fft.irfft(X, len(x))


def add(i0, snd):
    i0 = int(i0)
    end = min(i0 + len(snd), N)
    if i0 < N:
        mix[i0:end] += snd[:end - i0]


def sine(freq, tt):
    return np.sin(2 * np.pi * freq * tt)


def saw(freq, tt):
    return 2 * ((freq * tt) % 1.0) - 1


def bell(freq, dur, vol):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    x = sine(freq, tt) + 0.5 * sine(freq * 2.01, tt) + 0.22 * sine(freq * 2.99, tt)
    return x * np.exp(-tt * 4.0) * vol


def thud(vol=0.8):
    n = int(0.28 * SR)
    tt = np.arange(n) / SR
    f = 150 * np.exp(-tt * 26) + 55
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 16)
    click = np.random.default_rng(3).uniform(-1, 1, n) * np.exp(-tt * 120) * 0.4
    return (body + lowpass_fft(click, 4000)) * vol


def squeak(vol=0.12):
    n = int(0.12 * SR)
    tt = np.arange(n) / SR
    f = 3200 + 1400 * np.sin(2 * np.pi * 30 * tt)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 40)
    return x * vol


def snare(vol=0.3):
    n = int(0.18 * SR)
    x = np.random.default_rng(4).uniform(-1, 1, n)
    x = lowpass_fft(x, 6000)
    tt = np.arange(n) / SR
    return (x * np.exp(-tt * 30) + 0.4 * sine(190, tt) * np.exp(-tt * 35)) * vol


def swish(vol=0.4):
    n = int(0.35 * SR)
    x = np.random.default_rng(5).uniform(-1, 1, n)
    tt = np.arange(n) / SR
    x = lowpass_fft(x, 3500) - 0.5 * lowpass_fft(x, 900)
    e = np.minimum(tt / 0.03, 1) * np.exp(-tt * 9)
    return x * e * vol


def boom(vol=1.0):
    n = int(0.9 * SR)
    tt = np.arange(n) / SR
    f = 180 * np.exp(-tt * 18) + 38
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 7)
    rattle = 0.3 * bell(210, 0.4, 1)
    r2 = 0.2 * bell(340, 0.35, 1)
    rattle[:len(r2)] += r2
    pad = np.zeros(n)
    pad[:len(rattle)] += rattle[:n]
    return (body + pad) * vol


def horn(vol=0.16):
    n = int(0.8 * SR)
    tt = np.arange(n) / SR
    x = saw(392, tt) + 0.6 * saw(415.3, tt) + 0.4 * sine(196, tt)
    e = np.minimum(tt / 0.05, 1) * np.minimum(1, np.exp(-(tt - 0.6) * 8)) * (tt < 0.75)
    return lowpass_fft(x * e, 2500) * vol


def noise_swell(dur, vol, cutoff, rise):
    n = int(dur * SR)
    x = np.random.default_rng(6).uniform(-1, 1, n)
    x = lowpass_fft(x, cutoff)
    tt = np.arange(n) / SR
    e = np.clip(tt / rise, 0, 1) ** 1.5
    return x * e * vol


BOUNCES = [0.45, 1.05, 1.65, 2.25]
for b in BOUNCES:
    add(b * SR, thud(0.85))

for s in [2.3, 3.15, 5.2]:
    add(s * SR, squeak())

for k in np.arange(1.2, 3.2, 0.25):
    add(k * SR, thud(0.4))
for s in [1.7, 2.2, 2.7, 3.2]:
    add(s * SR, snare(0.28))

add(4.2 * SR, boom(1.0))
add(4.3 * SR, swish(0.45))

add(6.65 * SR, horn())
add(6.6 * SR, noise_swell(2.8, 0.5, 1600, 0.5))
add(5.6 * SR, noise_swell(1.0, 0.12, 1200, 0.9))

for i, dt in enumerate(np.arange(0.0, 1.4, 0.12)):
    f = [523.25, 659.25, 783.99, 1046.5, 1318.5, 1568.0, 1046.5, 783.99,
         1046.5, 1318.5, 1568.0, 2093.0][i % 12]
    add((7.2 + dt) * SR, bell(f, 0.6, 0.1))

PADS = [
    (0.0, 2.55, (110.0, 130.81, 164.81)),
    (2.55, 4.4, (87.31, 110.0, 130.81)),
    (4.4, 6.6, (98.0, 123.47, 146.83)),
    (6.6, 9.5, (130.81, 164.81, 196.0, 261.63)),
]
for start, end, freqs in PADS:
    i0, i1 = int(start * SR), int(end * SR)
    n = i1 - i0
    tt = np.arange(n) / SR
    seg = np.zeros(n)
    for f in freqs:
        seg += saw(f, tt) * 0.32 + saw(f * 1.004, tt) * 0.32 + sine(f / 2, tt) * 0.36
    e_len = min(0.7, n / SR * 0.4)
    e = np.minimum(tt / 0.7, 1) * 0.5 + 0.5 * np.exp(-(n / SR - tt) * 3)
    seg = lowpass_fft(seg, 850) * e * 0.05
    add(i0, seg)

amb = np.random.default_rng(7).uniform(-1, 1, N)
amb = lowpass_fft(amb, 700) * 0.028
tt_all = np.arange(N) / SR
amb *= 1 + 2.2 * np.clip((tt_all - 5.6) / 1.2, 0, 1)
mix += amb

mix = lowpass_fft(mix, 12000)
mix = mix / np.max(np.abs(mix)) * 0.8
fade = int(0.12 * SR)
mix[:fade] *= np.linspace(0, 1, fade)
mix[-int(0.4 * SR):] *= np.linspace(1, 0, int(0.4 * SR))

stereo = np.zeros((N, 2))
stereo[:, 0] = mix
stereo[:, 1] = np.roll(mix, 26)
pcm = (np.clip(stereo, -1, 1) * 32767).astype(np.int16)
with wave.open("bball_soundtrack.wav", "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print("bball_soundtrack.wav", len(pcm) / SR, "s")
