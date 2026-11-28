import numpy as np
import wave

SR = 44100
DUR = 8.0
N = int(SR * DUR)
t = np.arange(N) / SR

def env_ad(n, a, d, sustain=0.0):
    e = np.ones(n) * sustain
    na, nd = int(a * SR), int(d * SR)
    if na > 0:
        e[:na] = np.linspace(0, 1, na)
    if nd > 0:
        e[-nd:] = np.linspace(sustain if na < n - nd else e[-nd - 1] if False else 0, 0, nd)
    return e

def lowpass(x, alpha):
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc += alpha * (x[i] - acc)
        y[i] = acc
    return y

def lowpass_fft(x, cutoff):
    X = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / (1 + (freqs / cutoff) ** 4)
    return np.fft.irfft(X, len(x))

def note(freq, dur, wave_fn, vol=0.2, a=0.01, d=None):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    x = wave_fn(freq, tt)
    d = d if d is not None else dur * 0.6
    return x * env_ad(n, a, d) * vol

def saw(freq, tt):
    return 2 * ((freq * tt) % 1.0) - 1

def sine(freq, tt):
    return np.sin(2 * np.pi * freq * tt)

def tri(freq, tt):
    return 2 * abs(2 * ((freq * tt) % 1.0) - 1) - 1

def bell(freq, dur, vol):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    x = (sine(freq, tt) + 0.5 * sine(freq * 2.01, tt) + 0.25 * sine(freq * 2.99, tt))
    e = np.exp(-tt * 4.5)
    return x * e * vol

def kick(dur=0.25, vol=0.9):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    f = 120 * np.exp(-tt * 22) + 42
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 14) * vol

def hat(dur=0.06, vol=0.25):
    n = int(dur * SR)
    x = np.random.default_rng(1).uniform(-1, 1, n)
    return lowpass_fft(x, 9000) * np.exp(-np.arange(n) / SR * 60) * vol

def noise_burst(dur, vol, cutoff, attack=0.01):
    n = int(dur * SR)
    x = np.random.default_rng(2).uniform(-1, 1, n)
    x = lowpass_fft(x, cutoff)
    return x * env_ad(n, attack, dur * 0.8) * vol

mix = np.zeros(N)

PAD_CHORDS = [
    (0.0, 3.0, (110.0, 164.81, 220.0)),
    (3.0, 5.2, (130.81, 196.0, 261.63)),
    (5.2, 7.0, (98.0, 146.83, 196.0)),
    (7.0, 8.0, (130.81, 164.81, 196.0, 261.63)),
]
for start, end, freqs in PAD_CHORDS:
    i0, i1 = int(start * SR), int(end * SR)
    n = i1 - i0
    tt = np.arange(n) / SR
    seg = np.zeros(n)
    for f in freqs:
        det = 1.003
        seg += (saw(f, tt) * 0.35 + saw(f * det, tt) * 0.35 + sine(f / 2, tt) * 0.3)
    seg = lowpass_fft(seg, 900) * env_ad(n, 0.6, min(0.8, n / SR * 0.4), sustain=0.5) * 0.055
    mix[i0:i1] += seg

for beat_t in np.arange(0.0, 3.0, 0.25):
    i = int(beat_t * SR)
    snd = kick(vol=0.5 if beat_t % 0.5 else 0.75)
    end = min(i + len(snd), N)
    mix[i:end] += snd[:end - i]
for beat_t in np.arange(0.125, 3.0, 0.25):
    i = int(beat_t * SR)
    snd = hat()
    end = min(i + len(snd), N)
    mix[i:end] += snd[:end - i]

for step in range(4):
    i = int((3.4 + step * 0.42) * SR)
    f = [523.25, 659.25, 783.99, 1046.5][step]
    snd = bell(f, 0.9, 0.16)
    end = min(i + len(snd), N)
    mix[i:end] += snd[:end - i]

riser_i0 = int(5.2 * SR)
riser_n = int(1.3 * SR)
tt = np.arange(riser_n) / SR
riser_f = 200 + 500 * (tt / 1.3) ** 2
riser = np.sin(2 * np.pi * np.cumsum(riser_f) / SR) * (tt / 1.3) ** 1.5 * 0.12
mix[riser_i0:riser_i0 + riser_n] += riser
whoosh = noise_burst(0.4, 0.3, 1800, attack=0.25)
wi = int(5.3 * SR)
end = min(wi + len(whoosh), N)
mix[wi:end] += whoosh[:end - wi]

land_i = int(6.72 * SR)
thump = kick(0.4, 1.0)
end = min(land_i + len(thump), N)
mix[land_i:end] += thump[:end - land_i]
crunch = noise_burst(0.18, 0.2, 2500, attack=0.005)
end = min(land_i + len(crunch), N)
mix[land_i:end] += crunch[:end - land_i]

fanfare = [(0.0, 523.25), (0.02, 659.25), (0.04, 783.99), (0.06, 1046.5)]
for dt, f in fanfare:
    i = int((7.0 + dt) * SR)
    snd = bell(f, 1.0, 0.18)
    end = min(i + len(snd), N)
    mix[i:end] += snd[:end - i]
for step in range(6):
    i = int((7.15 + step * 0.13) * SR)
    f = [1046.5, 1318.5, 1568.0, 2093.0, 1568.0, 2093.0][step]
    snd = bell(f, 0.5, 0.09)
    end = min(i + len(snd), N)
    mix[i:end] += snd[:end - i]

mix = lowpass_fft(mix, 11000)
peak = np.max(np.abs(mix))
mix = mix / peak * 0.82
fade = int(0.15 * SR)
mix[:fade] *= np.linspace(0, 1, fade)
mix[-int(0.5 * SR):] *= np.linspace(1, 0, int(0.5 * SR))

stereo = np.zeros((N, 2))
stereo[:, 0] = mix
stereo[:, 1] = np.roll(mix, int(0.0006 * SR))
pcm = (np.clip(stereo, -1, 1) * 32767).astype(np.int16)

with wave.open("soundtrack.wav", "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print("soundtrack.wav written", len(pcm) / SR, "s")
