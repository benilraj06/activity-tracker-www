"""Synthesises an original funk backing track for the ad (no samples, no third-party audio).

103.4 BPM so that bar lines land on the ad's key moments: groove drops at 3.4 s
(first app demo), breakdown + riser into the end card at 15.0 s, final hit at 17.32 s.
Writes music.wav (44.1 kHz stereo).
"""
import sys
import wave
import numpy as np
from scipy.signal import butter, sosfilt

SR = 44100
DUR = 19.0
BAR = 2.32                      # seconds per bar  -> 103.4 BPM
STEP = BAR / 16                 # 16th note
SWING = 0.10 * STEP             # delay on odd 16ths
ORIGIN = 3.4 - 2 * BAR          # bars at -1.24, 1.08, 3.4, 5.72 ... 15.0, 17.32
DROP, BREAK, ENDCARD, FINAL = 3.4, 13.84, 15.0, 17.32

rng = np.random.default_rng(7)
N = int(SR * DUR)
L = np.zeros(N)
R = np.zeros(N)


def filt(x, kind, f):
    return sosfilt(butter(2, f, btype=kind, fs=SR, output="sos"), x)


def add(sig, t, gain=1.0, pan=0.0):
    i = int(t * SR)
    if i >= N or i + len(sig) <= 0:
        return
    s = sig[max(0, -i):]
    i = max(i, 0)
    s = s[: N - i]
    L[i:i + len(s)] += s * gain * (1 - pan) ** 0.5
    R[i:i + len(s)] += s * gain * (1 + pan) ** 0.5


def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)


def hz(midi):
    return 440 * 2 ** ((midi - 69) / 12)


# ---------- instruments ----------
def kick():
    n = int(.45 * SR); t = np.arange(n) / SR
    f = 45 + 110 * np.exp(-t * 28)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7)
    click = filt(rng.standard_normal(n), "high", 2000) * np.exp(-t * 250) * .3
    return np.tanh((body + click) * 1.6)


def snare(v=1.0):
    n = int(.25 * SR); t = np.arange(n) / SR
    noise = filt(rng.standard_normal(n), "band", [1200, 7000]) * np.exp(-t * 22)
    tone = np.sin(2 * np.pi * 190 * t) * np.exp(-t * 30) * .6
    return (noise + tone) * v


def hat(open_=False, v=1.0):
    n = int((.28 if open_ else .05) * SR); t = np.arange(n) / SR
    return filt(rng.standard_normal(n), "high", 8000) * np.exp(-t * (9 if open_ else 70)) * v


def crash(length=1.6):
    n = int(length * SR); t = np.arange(n) / SR
    return filt(rng.standard_normal(n), "high", 5000) * np.exp(-t * 2.2) * .7


def swell(length=.6):
    """Reverse-cymbal style whoosh that peaks at its end."""
    n = int(length * SR); t = np.arange(n) / SR
    x = filt(rng.standard_normal(n), "band", [2000, 9000])
    return x * (t / length) ** 2.5


def bass(midi, length=STEP * 1.6, v=1.0):
    """Saw bass with a plucky filter envelope (slap-ish)."""
    n = int(length * SR); t = np.arange(n) / SR; f = hz(midi)
    saw = sum(np.sin(2 * np.pi * f * k * t) / k for k in range(1, 18))
    dark, bright = filt(saw, "low", 380), filt(saw, "low", 2600)
    e = np.exp(-t * 30)
    out = (bright * e + dark * (1 - e)) * env(n, .003, length * .7)
    out[-200:] *= np.linspace(1, 0, 200)
    return np.tanh(out * 1.4) * v


def clav(midis, v=1.0):
    n = int(.16 * SR); t = np.arange(n) / SR
    x = sum(np.sign(np.sin(2 * np.pi * hz(m) * t)) * (0.6 + 0.4 * np.sin(2 * np.pi * 5 * t)) for m in midis)
    return filt(x / len(midis), "band", [600, 4500]) * np.exp(-t * 24) * v


def epiano(midis, length):
    n = int(length * SR); t = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * hz(m) * t) + .25 * np.sin(4 * np.pi * hz(m) * t) * np.exp(-t * 6) for m in midis)
    trem = 1 + .25 * np.sin(2 * np.pi * 4.5 * t)
    return x / len(midis) * env(n, .01, length * .8) * trem


def blip():
    n = int(.12 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * (900 + 900 * np.exp(-t * 40)) * t) * np.exp(-t * 35)


def riser(length):
    n = int(length * SR); t = np.arange(n) / SR
    x = rng.standard_normal(n)
    out = np.zeros(n); chunk = 2048
    for i in range(0, n, chunk):   # sweep a band-pass upwards
        fc = 400 + 7000 * (i / n) ** 2
        out[i:i + chunk] = filt(x[i:i + chunk], "band", [fc * .7, min(fc * 1.4, 20000)])
    return out * (t / length) ** 2


# ---------- song data (E dorian vamp: Em9 | A13) ----------
E2, G2, A2, B2, D3, E3, A3 = 40, 43, 45, 47, 50, 52, 57
BASS = [  # (step, midi) per two-bar phrase
    [(0, E2), (3, E3), (4, E2), (6, G2), (7, A2), (10, E2), (12, B2), (14, D3), (15, E3)],
    [(0, A2), (3, A3), (6, A2), (8, 49), (10, G2), (11, A2), (14, B2)],
]
CHORDS = [[55, 59, 62, 66], [55, 61, 66, 64 + 12]]  # Em9 shell, A13 shell
CLAV_STEPS = [2, 5, 8, 11, 14]
KICKS = [[0, 6, 10], [0, 3, 8, 11]]


def step_time(bar_start, s):
    return bar_start + s * STEP + (SWING if s % 2 else 0)


bar_idx = 0
bs = ORIGIN
while bs < FINAL:
    ph = bar_idx % 2
    full = bs >= DROP - 1e-6
    for s in range(16):
        t = step_time(bs, s)
        if t < 0 or t >= FINAL - 1e-6:
            continue
        in_break = BREAK <= t < ENDCARD
        # hats: from the start, softer in the intro
        hv = (.55 if s % 2 == 0 else .3) * (.6 if not full else 1)
        add(hat(open_=(s == 14 and full), v=hv), t, .22, pan=.3)
        # clav comp
        if s in CLAV_STEPS:
            add(clav(CHORDS[ph], v=1.0 if s in (2, 8) else .7), t, .16 if not in_break else .1, pan=-.35)
        # bass + kick from the second bar of the intro
        if t >= 1.08 - 1e-6 and not in_break:
            for st, m in BASS[ph]:
                if st == s:
                    add(bass(m), t, .34)
            if s in KICKS[ph]:
                add(kick(), t, .6)
        # snare + ghosts once the groove drops
        if full and not in_break:
            if s in (4, 12):
                add(snare(), t, .42, pan=.05)
            elif s in (7, 9, 15):
                add(snare(.22), t, .42, pan=.05)
    # electric piano pad each bar
    add(epiano(CHORDS[ph], BAR * .95), bs if bs > 0 else 0, .12, pan=-.1)
    bs += BAR
    bar_idx += 1

# fill into the drop
for k, s in enumerate(range(12, 16)):
    add(snare(.5 + k * .15), DROP - BAR + s * STEP, .42)
# hits & transitions
add(crash(), DROP, .35, pan=-.2)
for t in (6.6, 9.6, 12.4):                    # whooshes into each scene change
    add(swell(.55), t - .55, .25, pan=.2)
    add(crash(.9), t, .15, pan=.2)
add(blip(), 4.6, .25)                          # the on-screen tap
add(riser(ENDCARD - BREAK), BREAK, .3)
add(crash(), ENDCARD, .4, pan=-.2)
add(kick(), ENDCARD, .6)
# final hit: big Em9 stab that rings out
add(kick(), FINAL, .7)
add(crash(2.2), FINAL, .45)
add(bass(E2, 1.2), FINAL, .4)
add(epiano([52, 55, 59, 62, 66], 1.68), FINAL, .3)
add(clav([55, 59, 62, 66]), FINAL, .25)

# ---------- master ----------
mix = np.stack([L, R], 1)
mix = filt(mix.T, "high", 30).T
fade = np.ones(N); fs = int(.6 * SR); fade[-fs:] = np.linspace(1, 0, fs)
mix *= fade[:, None]
mix = np.tanh(mix * 1.3) / np.tanh(1.3)            # gentle glue/saturation
mix *= .89 / np.max(np.abs(mix))                   # peak ~ -1 dBFS
out = sys.argv[1] if len(sys.argv) > 1 else "music.wav"
with wave.open(out, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype("<i2").tobytes())
print("wrote", out)
