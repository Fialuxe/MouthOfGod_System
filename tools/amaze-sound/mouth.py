"""1 つの口だけで鳴らせる音を作ります。声・ボイスパーカッション・舌打ち・咀嚼音・息・げっぷです。

録音は使いません。声は、声帯の倍音に、口の形（フォルマント）の山を時間ごとに掛けて作ります。
どの関数も、最大がおよそ 1 のモノラルの配列を返します。
"""
import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

SR = 48000
CONTROL = 96  # 口の形を計算し直す間隔（サンプル数）

# 口の形です。（山の周波数 Hz、山の強さ dB）を 4 つずつ並べます。
VOWELS = {
    "a": ((780, 1180, 2750, 3700), (0, -5, -19, -28)),
    "e": ((440, 1850, 2600, 3500), (0, -10, -15, -24)),
    "i": ((290, 2250, 2950, 3700), (0, -16, -18, -24)),
    "o": ((460, 820, 2700, 3400), (0, -7, -26, -32)),
    "u": ((320, 700, 2500, 3300), (0, -12, -32, -38)),
    "m": ((240, 950, 2100, 3000), (-6, -26, -34, -42)),
    "r": ((480, 1250, 1600, 3300), (0, -8, -12, -28)),
}
WIDTHS = np.array([85.0, 100.0, 150.0, 220.0])
CLARITY = np.array([0.0, 3.0, 8.0, 9.0])  # 高い方の山を持ち上げる量（dB）。母音が聞き分けられるようにします。


def rng_of(seed):
    return np.random.default_rng(seed)


def hz(note):
    """MIDI の番号を周波数にします。"""
    return 440.0 * 2 ** ((np.asarray(note, float) - 69) / 12)


def normalize(x, peak=0.95):
    top = np.max(np.abs(x)) if len(x) else 0
    return x * (peak / top) if top > 0 else x


def band(x, low, high, order=2):
    return sosfilt(butter(order, [low, high], "band", fs=SR, output="sos"), x)


def lowpass(x, cut, order=4):
    return sosfilt(butter(order, cut, "low", fs=SR, output="sos"), x, axis=0)


def highpass(x, cut, order=2):
    return sosfilt(butter(order, cut, "high", fs=SR, output="sos"), x, axis=0)


def curve(points, n):
    """（0〜1 の位置, 値）の並びを、n 点の折れ線にします。"""
    at, values = zip(*points)
    return np.interp(np.linspace(0, 1, n), at, values)


def fade(x, attack=0.005, release=0.03):
    x = np.array(x, float)
    a, r = min(len(x), int(attack * SR)), min(len(x), int(release * SR))
    if a:
        x[:a] *= np.sin(np.linspace(0, np.pi / 2, a)) ** 2
    if r:
        x[-r:] *= np.cos(np.linspace(0, np.pi / 2, r)) ** 2
    return x


def mouth_shape(path, frames, size=1.0):
    """（位置, 母音）の並びから、フレームごとの山の周波数と強さを返します。size が大きいほど小さい口です。"""
    at = [p for p, _ in path]
    where = np.linspace(0, 1, frames)
    f = np.stack([np.interp(where, at, [VOWELS[v][0][i] for _, v in path]) for i in range(4)], 1) * size
    g = np.stack([np.interp(where, at, [VOWELS[v][1][i] for _, v in path]) for i in range(4)], 1)
    return f, 10 ** ((g + CLARITY) / 20)


def resonance(freqs, f, g):
    """各フレームの freqs（frames × k）での、口の響きの強さです。"""
    total = np.zeros_like(freqs)
    for i in range(4):
        centre = f[:, i : i + 1]
        ratio = freqs / centre
        total += g[:, i : i + 1] / np.sqrt((1 - ratio**2) ** 2 + (ratio * WIDTHS[i] * 1.6 / centre) ** 2) * (WIDTHS[i] / centre)
    return total


def noise_through_mouth(x, f, g):
    """雑音を、動く口の形に通します。"""
    size, hop = 1024, 256
    window = np.hanning(size)
    padded = np.concatenate([np.zeros(size), x, np.zeros(size)])
    out = np.zeros_like(padded)
    bins = np.fft.rfftfreq(size, 1 / SR)[None, :] + 1.0
    starts = np.arange(0, len(padded) - size, hop)
    pick = np.clip(((starts) / max(len(x), 1) * len(f)).astype(int), 0, len(f) - 1)
    frames = np.stack([padded[s : s + size] for s in starts]) * window
    spectrum = np.fft.rfft(frames, axis=1) * resonance(np.repeat(bins, len(starts), 0), f[pick], g[pick])
    for s, y in zip(starts, np.fft.irfft(spectrum, size, axis=1) * window):
        out[s : s + size] += y
    return out[size : size + len(x)]


def voice(note, seconds, path, *, seed=0, size=1.0, vibrato=0.25, jitter=0.12, breath=0.03, tilt=1.15,
          attack=0.03, release=0.08, gain=None, rate=5.2):
    """歌声です。note は MIDI の番号か、（位置, 番号）の並びです。"""
    rng = rng_of(seed)
    n = int(seconds * SR)
    frames = n // CONTROL + 2
    where = np.linspace(0, 1, frames)
    time = where * seconds
    line = np.full(frames, float(note)) if np.isscalar(note) else np.interp(where, *zip(*note))
    wander = np.interp(time, np.arange(0, seconds + 0.2, 0.11), rng.normal(0, 1, len(np.arange(0, seconds + 0.2, 0.11))))
    swell = np.clip(time / 0.35 - 0.4, 0, 1)
    pitch = line + jitter * wander + vibrato * swell * np.sin(2 * np.pi * rate * time + rng.uniform(0, 6))
    f0 = hz(pitch)
    f, g = mouth_shape(path, frames, size)
    count = int(min(60, 9000 / np.max(f0)))
    k = np.arange(1, count + 1)
    amount = resonance(f0[:, None] * k, f, g) * k ** (-max(0.3, tilt - 0.5))
    amount *= f0[:, None] * k < 10000
    at = np.arange(frames) * CONTROL
    sample = np.arange(n)
    phase = 2 * np.pi * np.cumsum(np.interp(sample, at, f0)) / SR
    out = np.zeros(n)
    for i, start in zip(k, rng.uniform(0, 0.6, count)):
        out += np.interp(sample, at, amount[:, i - 1]) * np.sin(i * phase + start)
    out = normalize(out)
    if breath > 0:
        out += breath * normalize(noise_through_mouth(rng.normal(0, 1, n), f, g))
    if gain is not None:
        out *= curve(gain, n)
    return normalize(fade(out, attack, release))


def syllable(kind, note, seconds, vowel, **options):
    """子音から始まる 1 音です。kind は b, d, m, n, y, w, p, k, h, '' のどれかです。"""
    starts = {"b": "m", "p": "u", "m": "m", "n": "m", "d": "e", "y": "i", "w": "u", "k": "e", "h": vowel, "": vowel}
    shift = min(0.35, 0.07 / seconds) if kind in "bpdk" else min(0.5, 0.13 / seconds)
    ending = options.pop("ending", vowel)
    path = [(0, starts[kind]), (shift, vowel), (0.6, vowel), (1, ending)]
    attack = 0.006 if kind in ("b", "p", "d", "k") else 0.04
    sung = voice(note, seconds, path, **{"attack": attack, **options})
    pop = {"b": (120, 700, 0.35), "p": (400, 2500, 0.6), "d": (1500, 4500, 0.3), "k": (1200, 3200, 0.6), "h": (600, 3000, 0.25)}
    if kind in pop:
        low, high, level = pop[kind]
        length = int((0.09 if kind == "h" else 0.022) * SR)
        burst = normalize(band(rng_of(len(kind) + int(note if np.isscalar(note) else 1)).normal(0, 1, length), low, high))
        sung[:length] += level * burst[: len(sung)] * np.linspace(1, 0, length) ** 2
    return normalize(sung)


def choir(notes, seconds, path, *, singers=4, seed=0, **options):
    """合唱です。左右に広げたステレオ（n × 2）で返します。"""
    rng = rng_of(seed)
    out = np.zeros((int((seconds + 0.12) * SR), 2))
    for index, note in enumerate(notes):
        for one in range(singers):
            size = np.clip(0.88 + (note - 40) * 0.0095, 0.86, 1.25) * rng.uniform(0.96, 1.04)
            sung = voice(note + rng.normal(0, 0.09), seconds, path, seed=seed * 97 + index * 13 + one, size=size,
                         breath=0.06, vibrato=rng.uniform(0.15, 0.35), rate=rng.uniform(4.6, 5.9), **options)
            start = int(rng.uniform(0, 0.05) * SR)
            side = rng.uniform(0.1, 0.9)
            level = 1.0 if note < 55 else 0.8
            out[start : start + len(sung), 0] += sung * np.cos(side * np.pi / 2) * level
            out[start : start + len(sung), 1] += sung * np.sin(side * np.pi / 2) * level
    return normalize(out)


# --- ボイスパーカッション ---

def kick(seconds=0.26):
    t = np.arange(int(seconds * SR)) / SR
    body = np.sin(2 * np.pi * np.cumsum(46 + 130 * np.exp(-t * 38)) / SR) * np.exp(-t * 13)
    lips = band(rng_of(1).normal(0, 1, len(t)), 200, 1200) * np.exp(-t * 120)
    return normalize(fade(body + 0.8 * lips, 0.001, 0.04))


def snare(seconds=0.2, seed=2):
    t = np.arange(int(seconds * SR)) / SR
    x = rng_of(seed).normal(0, 1, len(t))
    puff = band(x, 900, 5200) * np.exp(-t * 24) + 0.8 * band(x, 250, 700) * np.exp(-t * 45)
    return normalize(fade(puff, 0.001, 0.03))


def hat(seconds=0.07, seed=3):
    t = np.arange(int(seconds * SR)) / SR
    return normalize(fade(band(rng_of(seed).normal(0, 1, len(t)), 5500, 11000) * np.exp(-t * 55), 0.001, 0.01))


def tongue_click(tone=1.0, seconds=0.12):
    """「コッ」という舌打ちです。tone で口の開きを変えます。"""
    t = np.arange(int(seconds * SR)) / SR
    first = np.sin(2 * np.pi * np.cumsum(tone * (1050 + 260 * np.exp(-t * 60))) / SR) * np.exp(-t * 62)
    second = 0.4 * np.sin(2 * np.pi * 2350 * tone * t) * np.exp(-t * 110)
    snap = 0.5 * rng_of(5).normal(0, 1, len(t)) * np.exp(-t * 900)
    return normalize(fade(first + second + snap, 0.0005, 0.02))


# --- 食べる音 ---

def grains(seconds, count, low, high, sharp, seed, spread=None):
    """短い割れる音を、たくさん散らします。"""
    rng = rng_of(seed)
    n = int(seconds * SR)
    out = np.zeros(n + 4000)
    places = rng.beta(1.2, 2.6, count) if spread is None else rng.uniform(*spread, count)
    for place in places:
        length = int(rng.uniform(0.004, 0.022) * SR)
        t = np.arange(length) / SR
        tone = np.exp(rng.uniform(np.log(low), np.log(high)))
        grain = (np.sin(2 * np.pi * tone * t + rng.uniform(0, 6)) + 0.7 * rng.normal(0, 1, length)) * np.exp(-t * sharp)
        start = int(place * (n - 1))
        out[start : start + length] += grain * rng.uniform(0.2, 1)
    return out[:n]


def crunch(seconds=0.35, hardness=1.0, seed=10):
    body = grains(seconds, int(90 * hardness + 25), 500 + 700 * hardness, 2500 + 4000 * hardness, 260, seed)
    jaw = np.zeros(len(body))
    thud = kick(0.15) * 0.7
    jaw[: len(thud)] = thud[: len(jaw)]
    return normalize(fade(normalize(band(body, 250, 9000)) + 0.6 * jaw, 0.001, 0.05))


def wet(seconds, seed=20, rising=True, bubbles=26):
    """湿った音です。小さな泡が、口の中ではじけます。"""
    rng = rng_of(seed)
    n = int(seconds * SR)
    out = np.zeros(n + 6000)
    for _ in range(int(bubbles * seconds)):
        length = int(rng.uniform(0.012, 0.05) * SR)
        t = np.arange(length) / SR
        start_hz = rng.uniform(280, 1100)
        sweep = start_hz * (1 + (1.8 if rising else -0.5) * t / t[-1])
        blob = np.sin(2 * np.pi * np.cumsum(sweep) / SR) * np.sin(np.pi * np.linspace(0, 1, length)) ** 1.5
        start = rng.integers(0, n)
        out[start : start + length] += blob * rng.uniform(0.2, 1)
    return normalize(fade(out[:n], 0.004, 0.04))


def breath(seconds, inward=True, seed=30, path=None):
    n = int(seconds * SR)
    path = path or ([(0, "u"), (0.6, "o"), (1, "a")] if inward else [(0, "a"), (1, "u")])
    f, g = mouth_shape(path, n // 512 + 2, 1.15)
    x = noise_through_mouth(rng_of(seed).normal(0, 1, n), f, g)
    shape = [(0, 0), (0.7, 1), (0.92, 0.5), (1, 0)] if inward else [(0, 0), (0.15, 1), (1, 0)]
    return normalize(highpass(x, 180) * curve(shape, n))


def slurp(seconds=1.6, seed=31):
    """長いひとなめです。響きが低い所から高い所へ滑ります。"""
    n = int(seconds * SR)
    rng = rng_of(seed)
    where = np.linspace(0, 1, n // 512 + 2)
    f = np.stack([350 + 1000 * where**1.5, 900 + 1700 * where, 2800 + 400 * where, 3700 + 0 * where], 1)
    g = np.repeat(np.array([[1.0, 0.8, 0.25, 0.08]]), len(where), 0)
    x = noise_through_mouth(rng.normal(0, 1, n), f, g)
    flutter = np.interp(np.arange(n), np.arange(0, n + 1600, 1600), rng.uniform(0.25, 1, len(np.arange(0, n + 1600, 1600))))
    out = normalize(x * flutter) + 0.75 * wet(seconds, seed + 1, bubbles=34)
    out *= curve([(0, 0.2), (0.15, 0.8), (0.8, 1), (1, 0)], n)
    pop = tongue_click(0.8) * 0.8
    out = np.concatenate([out, np.zeros(len(pop))])
    out[-len(pop) - 800 : -800] += pop
    return normalize(out)


def raspberry(seconds=0.6, seed=32, start_hz=34, end_hz=13):
    """唇を震わせる「ぶるる」です。"""
    n = int(seconds * SR)
    phase = np.cumsum(np.linspace(start_hz, end_hz, n)) / SR
    flap = np.maximum(0, np.sin(2 * np.pi * phase)) ** 2
    buzz = voice([(0, 40), (1, 33)], seconds, [(0, "u"), (1, "o")], seed=seed, breath=0.5, vibrato=0)
    air = band(rng_of(seed).normal(0, 1, n), 200, 1800)
    return normalize(fade((buzz + 0.5 * normalize(air)) * flap * np.linspace(1, 0.35, n), 0.004, 0.06))


def burp(seconds=1.15, seed=33):
    rng = rng_of(seed)
    n = int(seconds * SR)
    sung = voice([(0, 37), (0.15, 43), (0.5, 40), (1, 33)], seconds, [(0, "u"), (0.2, "o"), (0.55, "a"), (1, "r")],
                 seed=seed, jitter=1.1, vibrato=0, tilt=0.75, breath=0.2, size=0.85, release=0.12)
    # 声帯が不規則に開くと、がらがらした声になります。
    beat = np.interp(np.arange(n), np.cumsum(rng.uniform(0.02, 0.045, 200)) * SR, rng.uniform(0.15, 1, 200))
    return normalize(np.tanh(2.2 * sung * beat) * curve([(0, 0.4), (0.2, 1), (0.7, 0.9), (1, 0)], n))


# --- 生き物と人 ---

def moo(seconds=1.5, seed=40):
    return voice([(0, 43), (0.25, 50), (0.7, 49), (1, 41)], seconds, [(0, "m"), (0.18, "m"), (0.4, "u"), (0.75, "o"), (1, "m")],
                 seed=seed, tilt=0.85, jitter=0.35, vibrato=0.2, size=0.85, attack=0.09, release=0.25, breath=0.08)


def oink(seed=41):
    parts = []
    for index, (seconds, low) in enumerate(((0.16, 52), (0.24, 57))):
        n = int(seconds * SR)
        rasp = 0.35 + 0.65 * np.maximum(0, np.sin(2 * np.pi * np.cumsum(np.linspace(62, 40, n)) / SR))
        snort = voice([(0, low), (0.5, low + 9), (1, low + 3)], seconds, [(0, "u"), (0.5, "i"), (1, "e")],
                      seed=seed + index, tilt=0.6, breath=0.8, vibrato=0, attack=0.01)
        parts += [snort * rasp, np.zeros(int(0.06 * SR))]
    return normalize(np.concatenate(parts))


def boing(seconds=0.6, seed=42, low=55):
    n = 60
    where = np.linspace(0, 1, n)
    wobble = low + 9 * np.exp(-where * 2) * np.cos(2 * np.pi * 7 * where**0.85) + 5 * where
    path = [(i / 8, "o" if i % 2 == 0 else "i") for i in range(9)]
    return syllable_free(list(zip(where, wobble)), seconds, path, seed)


def syllable_free(notes, seconds, path, seed):
    sung = voice(notes, seconds, path, seed=seed, vibrato=0, jitter=0.02, tilt=0.9, attack=0.004, release=0.15,
                 gain=[(0, 1), (0.6, 0.6), (1, 0.15)])
    pop = kick(0.1) * 0.5
    sung[: len(pop)] += pop
    return normalize(sung)


def cheer(seconds=0.95, people=9, seed=43, base=67):
    """小さな村人たちの「イェーイ」です。ステレオで返します。"""
    rng = rng_of(seed)
    out = np.zeros((int((seconds + 0.3) * SR), 2))
    for one in range(people):
        note = base + rng.choice([0, 4, 7, 12]) + rng.normal(0, 0.4)
        sung = voice([(0, note - 5), (0.25, note + 1), (0.6, note), (1, note - 6)], seconds * rng.uniform(0.75, 1),
                     [(0, "i"), (0.18, "e"), (0.55, "a"), (0.8, "i"), (1, "i")], seed=seed + one, size=rng.uniform(1.25, 1.5),
                     breath=0.12, tilt=0.9, vibrato=0.5, attack=0.02, release=0.2)
        start, side = int(rng.uniform(0, 0.2) * SR), rng.uniform(0.1, 0.9)
        out[start : start + len(sung), 0] += sung * np.cos(side * np.pi / 2)
        out[start : start + len(sung), 1] += sung * np.sin(side * np.pi / 2)
    return normalize(out)


def gasp(seed=44):
    sharp = breath(0.45, True, seed, [(0, "e"), (1, "a")])
    tone = voice([(0, 64), (1, 74)], 0.45, [(0, "u"), (1, "a")], seed=seed, breath=0.7, vibrato=0, tilt=1.6)
    return normalize(sharp + 0.35 * tone)


def spit(seed=45):
    """「プッ」と飛ばす音です。後ろに、つばの粒が残ります。"""
    n = int(0.4 * SR)
    t = np.arange(n) / SR
    puff = band(rng_of(seed).normal(0, 1, n), 500, 4200) * np.exp(-t * 26)
    pop = np.sin(2 * np.pi * np.cumsum(170 + 620 * np.exp(-t * 45)) / SR) * np.exp(-t * 30)
    drops = grains(0.4, 14, 900, 3000, 300, seed, spread=(0.15, 0.85)) * 0.16
    return normalize(fade(normalize(puff) + pop + drops, 0.001, 0.06))


def bite(seed=46):
    """歯が合わさる音です。固い当たりと、低いあごの響きを重ねます。"""
    n = int(0.32 * SR)
    t = np.arange(n) / SR
    teeth = sum(level * np.sin(2 * np.pi * f * t) * np.exp(-t * d)
                for f, level, d in ((1650, 1, 95), (2480, 0.7, 120), (3900, 0.35, 170)))
    jaw = np.sin(2 * np.pi * np.cumsum(58 + 110 * np.exp(-t * 30)) / SR) * np.exp(-t * 15)
    squish = grains(0.32, 22, 500, 2400, 260, seed, spread=(0.02, 0.4)) * 0.3
    snap = rng_of(seed).normal(0, 1, n) * np.exp(-t * 500) * 0.5
    return normalize(fade(0.6 * teeth + 1.1 * jaw + squish + snap, 0.0005, 0.05))


def room(x, seconds=1.8, amount=0.3, seed=50, dark=4500):
    """響きを足します。モノラルでもステレオでも、ステレオで返します。"""
    stereo = np.stack([x, x], 1) if x.ndim == 1 else x
    n = int(seconds * SR)
    t = np.arange(n) / SR
    tail = rng_of(seed).normal(0, 1, (n, 2)) * np.exp(-t * 6.9 / seconds)[:, None]
    tail[: int(0.012 * SR)] = 0
    tail = highpass(lowpass(tail, dark, 2), 160)
    tail /= np.sqrt(np.sum(tail**2, 0))
    out = np.zeros((len(stereo) + n - 1, 2))
    out[: len(stereo)] = stereo
    for side in range(2):
        out[:, side] += amount * fftconvolve(stereo[:, side], tail[:, side])
    return out
