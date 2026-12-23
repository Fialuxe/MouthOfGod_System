"""ティザーの曲と効果音です。曲はこの動画のために書いた物で、145 BPM の倍の速さで刻みます。

使い方: python music.py <出力.wav>
音源は GM のサウンドフォント（MuseScore General）と、ここで合成した音です。
"""
import os, subprocess, sys, struct, tempfile
import numpy as np, soundfile as sf
from pedalboard import Pedalboard, Compressor, Distortion, Reverb, HighpassFilter, LowpassFilter, Gain, Limiter, Delay, Chorus, PeakFilter, HighShelfFilter
from scipy.signal import butter, sosfilt, resample_poly
from concurrent.futures import ThreadPoolExecutor
import timeline as T

SR = 48000; S = T.SPB; ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
SF = "/usr/share/sounds/sf3/MuseScore_General_Full.sf3"
N = int((T.BEATS * S + T.TAIL + .3) * SR); rng = np.random.default_rng(7); TMP = tempfile.mkdtemp()
at = lambda b: int(b * S * SR)


# ---------- 楽譜 ----------
CH = {"F": (41, (0, 4, 7, 11)), "G": (43, (0, 4, 7, 14)), "Em": (40, (0, 3, 7, 10)), "E": (40, (0, 4, 7, 10)), "Am": (45, (0, 3, 7, 14)), "C": (48, (0, 4, 7, 14)), "Dm": (38, (0, 3, 7, 10))}
BARS = {}
for i, c in enumerate(["F", "G", "Em", "Am"] + ["Am", "Am", "F", "G"]): BARS[i] = (c, 0)          # 0〜7 小節: 掴みと稽古
for i, c in enumerate(["F", "G", "Em", "Am", "F", "G", "E", "Am"]): BARS[8 + i] = (c, 0)            # 8〜15: 1 回目の山
for i, c in enumerate(["F", "G", "Em", "Am", "F", "G", "Am"]): BARS[16 + i] = (c, 3)                 # 16〜22: 短 3 度上がる 2 回目の山
for i, c in enumerate(["F", "G", "Em", "Am", "F", "Am"]): BARS[23 + i] = (c, 3)                      # 23〜28: 題
LEAD = {
    0: [81, 0, 84, 83, 81, 0, 79, 76], 1: [79, 0, 0, 81, 83, 0, 86, 83], 2: [76, 79, 83, 0, 81, 79, 76, 0], 3: [81, 0, 0, 76, 79, 81, 84, 86],
    4: [88, 0, 86, 84, 86, 0, 84, 83], 5: [83, 0, 81, 83, 86, 0, 83, 79], 6: [80, 0, 83, 86, 88, 0, 89, 88], 7: [93, 0, 0, 0, 0, 0, 0, 0]}
notes = {}
def n(part, b, d, k, v=100): notes.setdefault(part, []).append((b, d, k, min(127, int(v))))
def full(b): return 32 <= b < 61 or 64 <= b < 91

def score():
    for bar, (c, tr) in BARS.items():
        b0 = bar * 4; r, iv = CH[c]; r += tr; tones = [r + 12 + x for x in iv]
        # ピアノの 16 分。山では 1 オクターブ上でも弾きます
        pat = [0, 2, 1, 3, 2, 4, 3, 5, 4, 2, 3, 1, 2, 0, 1, 2]; ext = sorted(set([t % 12 + 72 for t in tones] + [t % 12 + 84 for t in tones[:3]]))
        for i in range(16):
            b = b0 + i / 4; k = ext[pat[(i + bar * 3) % 16] % len(ext)]; acc = 1 if i % 4 == 0 else .74 if i % 2 == 0 else .62
            if b < 8 and b >= 1.35 or full(b): n("piano", b, .24, k + (12 if full(b) and i % 8 in (0, 3, 6) else 0), 112 * acc)
            elif 20 <= b < 28: n("piano", b, .2, k - 12, (50 + (b - 20) * 8) * acc)
        # 左手とベース
        if full(b0):
            for i in range(8):
                b = b0 + i / 2
                if not full(b): continue
                n("bass", b, .46, r - 12 + (12 if i in (3, 6) else 0), 112 if i % 2 == 0 else 98); n("piano", b, .4, r + (0 if i % 2 == 0 else 12), 84)
            for (o, d) in ((0, 1.4), (1.5, .45), (2, .9), (3, .45), (3.5, .45)):
                if full(b0 + o):
                    for k in (r, r + 7, r + 12): n("gtrL", b0 + o, d, k, 108); n("gtrR", b0 + o + .012, d, k, 104)
            for x in tones[:3]: n("str", b0, 3.95 if full(b0 + 3.9) else 1, x + 12, 82); n("choir", b0, 3.95 if full(b0 + 3.9) else 1, x + 12, 70)
        elif b0 < 8:
            n("bass", max(b0, 1.35), 3, r - 12, 88)
            for x in tones[:3]: n("str", max(b0, 1.35), 3.2, x + 12, 64)
        elif 8 <= b0 < 12:
            for i, x in enumerate((0, 1, 1.5, 2.5, 3)): n("koto", b0 + x, 1, tones[(i * 2) % 4] + 12, 96)
        elif 12 <= b0 < 28:
            for i, x in enumerate((0, .75, 1.5, 2, 2.75, 3.5)):
                if not (17.9 < b0 + x < 20): n("bass", b0 + x, .4, r - 12 + (12 if i in (2, 5) else 0), 100); n("sham", b0 + x, .4, (69 if b0 < 20 else r + 24) + tr + (0, 3, 0, 5, 3, 0)[i], 108)
    # 三味線の走り句
    for b0, ks in ((11, [69, 72, 74, 76, 79, 81, 84, 88]), (31, [])):
        for i, k in enumerate(ks): n("sham", b0 + i / 8, .12, k, 80 + 5 * i)
    # 主旋律
    for sec, tr in ((32, 0), (64, 3)):
        for bar, line in LEAD.items():
            for i, k in enumerate(line):
                b = sec + bar * 4 + i / 2
                if not k or not full(b): continue
                d = .5
                while i + int(d * 2) < 8 and line[i + int(d * 2)] == 0: d += .5
                k += tr
                for p, v, o in (("lead", 104, 0), ("sham", 112, 0), ("vln", 100, 0), ("glock", 74, 12)): n(p, b, d * .94, k + o - (12 if p == "sham" else 0), v)
                if sec == 64: n("vln", b, d * .94, k - 5 if k % 12 in (0, 7) else k - 4, 78)
    # 題の後の、静かな一節
    mel = [(94, 2, 84), (96, .5, 83), (96.5, .5, 79), (97, 1, 81), (98, 2, 83), (100, 1, 79), (101, .5, 76), (101.5, .5, 79), (102, 2, 81), (104, .5, 84), (104.5, .5, 86), (105, 1, 88), (106, 2, 91), (108, 4, 93)]
    for b, d, k in mel: n("koto", b, d, k - 9, 108); n("piano", b, d, k + 3, 74); n("shaku", b + .02, d * .96, k - 9, 84)
    for i in range(int((108 - 94) * 2)):
        b = 94 + i / 2; c, tr = BARS[int(b // 4)]; r, iv = CH[c]; n("piano", b, .5, r + tr + 12 + iv[(0, 2, 1, 2)[i % 4]], 58)
    for bar in range(24, 28):
        c, tr = BARS[bar]; r, iv = CH[c]
        for x in iv[:3]: n("str", max(94, bar * 4), 4 if bar < 27 else 5, r + tr + 12 + x, 66)
        n("bass", max(94, bar * 4), 3.6, r + tr - 12, 84)
    for i, k in enumerate((48, 60, 64, 67, 72, 76, 79, 84)): n("piano", 108 + i * .06, 5, k, 88); n("koto", 108 + i * .12, 5, k + 12, 92)

PROG = dict(piano=1, bass=34, gtrL=30, gtrR=30, str=48, choir=52, koto=107, sham=106, lead=81, vln=40, glock=9, shaku=77)

def midi(part):
    ev = [(0, bytes([0xC0, PROG[part]])), (0, bytes([0xB0, 7, 110])), (0, bytes([0xB0, 91, 0])), (0, bytes([0xB0, 93, 0]))]
    for b, d, k, v in notes[part]: ev += [(round(b * 960), bytes([0x90, k, v])), (round((b + d) * 960) - 2, bytes([0x80, k, 0]))]
    ev.sort(key=lambda e: (e[0], e[1][0] == 0x90))
    def vl(x):
        o = [x & 127]; x >>= 7
        while x: o.append(x & 127 | 128); x >>= 7
        return bytes(o[::-1])
    tr = b"\0\xff\x51\x03" + struct.pack(">I", round(60e6 / T.BPM))[1:]; t = 0
    for a, m in ev: tr += vl(a - t) + m; t = a
    tr += vl(960) + b"\xff\x2f\0"
    f = f"{TMP}/{part}"; open(f + ".mid", "wb").write(b"MThd" + struct.pack(">IHHH", 6, 0, 1, 960) + b"MTrk" + struct.pack(">I", len(tr)) + tr)
    subprocess.run(["fluidsynth", "-ni", "-g", ".6", "-r", str(SR), "-o", "synth.reverb.active=0", "-o", "synth.chorus.active=0", "-F", f + ".wav", SF, f + ".mid"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    x, _ = sf.read(f + ".wav", dtype="float32"); return fit(x)

_h = {}
def hit(key, kit=0, v=120):
    """サウンドフォントの太鼓を 1 打だけ鳴らした音です。頭の無音は切ります。"""
    if (key, kit, v) not in _h:
        tr = bytes([0, 0xC9, kit, 0, 0x99, key, v, 0x8F, 0x00, 0x89, key, 0, 0x0F, 0xff, 0x2f, 0]); f = f"{TMP}/hit{key}_{kit}_{v}"
        open(f + ".mid", "wb").write(b"MThd" + struct.pack(">IHHH", 6, 0, 1, 960) + b"MTrk" + struct.pack(">I", len(tr)) + tr)
        subprocess.run(["fluidsynth", "-ni", "-g", ".8", "-r", str(SR), "-o", "synth.reverb.active=0", "-o", "synth.chorus.active=0", "-F", f + ".wav", SF, f + ".mid"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        x, _ = sf.read(f + ".wav", dtype="float32"); a = np.abs(x).max(1); m = a.max(); assert m > 1e-3, (key, kit); x = x[max(0, np.argmax(a > .02 * m) - 24):np.nonzero(a > .001 * m)[0][-1]] / m; _h[key, kit, v] = x.astype(np.float32)
    return _h[key, kit, v]

def fit(x): y = np.zeros((N, 2), np.float32); m = min(N, len(x)); y[:m] = x[:m]; return y


# ---------- 録音した音・合成した音 ----------
_c = {}
def load(p, trim=False):
    if (p, trim) not in _c:
        if p.endswith(".mp3"): q = f"{TMP}/{abs(hash(p))}.wav"; subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", p, "-ar", str(SR), "-ac", "2", q], check=True); x, r = sf.read(q, dtype="float32")
        else: x, r = sf.read(p, dtype="float32")
        if x.ndim == 1: x = np.stack([x, x], 1)
        if r != SR: g = np.gcd(r, SR); x = resample_poly(x, SR // g, r // g, axis=0).astype(np.float32)
        x = x / (np.abs(x).max() + 1e-6)
        if trim: i = np.argmax(np.abs(x).max(1) > .05); x = x[i:]
        _c[(p, trim)] = x
    return _c[(p, trim)]
def put(bus, x, b, g=1., pan=0.):
    i = at(b); i0 = max(0, -i); m = min(N - max(i, 0), len(x) - i0)
    if m > 0: bus[max(i, 0):max(i, 0) + m] += x[i0:i0 + m] * g * np.array([min(1, 1 - pan), min(1, 1 + pan)], np.float32)
tt = lambda s: np.arange(int(s * SR)) / SR
st = lambda x: np.stack([x, x], 1).astype(np.float32)
def band(x, lo, hi): return sosfilt(butter(2, [lo, hi], "band", fs=SR, output="sos"), x)
def speed(x, r): i = np.arange(0, len(x) - 1, r); a = i.astype(int); f = (i - a)[:, None]; return (x[a] * (1 - f) + x[a + 1] * f).astype(np.float32)

def syn_kick():
    t = tt(.32); ph = 2 * np.pi * np.cumsum(48 + 150 * np.exp(-t * 42)) / SR; return st(np.tanh(1.8 * np.sin(ph) * np.exp(-t * 13)) + .3 * rng.standard_normal(len(t)) * np.exp(-t * 400))
def boom(s=2.4, f=34):
    t = tt(s); ph = 2 * np.pi * np.cumsum(f + 95 * np.exp(-t * 11)) / SR; return st(np.tanh(2 * np.sin(ph)) * np.exp(-t * 2.1))
def noise(s): return rng.standard_normal((int(s * SR), 2)).astype(np.float32)
def sweep(x, f0, f1, q=1.2):
    """通す高さが動くノイズです。"""
    out = np.zeros_like(x); k = 1024; w = np.hanning(2 * k)[:, None]; fr = np.fft.rfftfreq(2 * k, 1 / SR); x = np.pad(x, ((0, 2 * k), (0, 0)))
    o = np.zeros((len(x), 2))
    for i in range(0, len(x) - 2 * k, k):
        f = f0 * (f1 / f0) ** (i / max(1, len(x) - 2 * k)); g = np.exp(-(np.log2(np.maximum(fr, 1) / f) / q) ** 2)
        o[i:i + 2 * k] += np.fft.irfft(np.fft.rfft(x[i:i + 2 * k] * w, axis=0) * g[:, None], axis=0)
    return o[:len(out)].astype(np.float32)
def whoosh(s=.45, f0=300, f1=5000, up=True):
    x = sweep(noise(s), f0, f1); t = np.linspace(0, 1, len(x)); e = t ** 2 * np.clip((1 - t) * 12, 0, 1) if up else np.clip(t * 30, 0, 1) * (1 - t) ** 2; x = x * e[:, None]; return x / np.abs(x).max()
def riser(s): x = sweep(noise(s), 200, 9000, .9); t = np.linspace(0, 1, len(x)); y = x / np.abs(x).max() * (t ** 2.2)[:, None]; tone = np.sin(2 * np.pi * np.cumsum(110 * 2 ** (t * 3)) / SR) * t ** 2 * .3; return (y + tone[:, None]).astype(np.float32)
def crunch(seed, big=1.):
    """かじる音です。細かい破裂を、短い間に並べます。"""
    r = np.random.default_rng(seed); L = int(.34 * SR); y = np.zeros(L)
    for _ in range(int(70 * big)):
        i = int(min(.95, r.exponential(.18)) * L); m = int(r.uniform(.002, .014) * SR); g = r.standard_normal(m) * np.exp(-np.linspace(0, 6, m)) * r.uniform(.2, 1); e = min(L, i + m); y[i:e] += g[:e - i]
    return st(np.tanh(2.2 * band(y, 350, 7800)) * np.linspace(1, .2, L))
def chomp():
    t = tt(.5); th = np.sin(2 * np.pi * np.cumsum(70 + 130 * np.exp(-t * 35)) / SR) * np.exp(-t * 12); cl = band(rng.standard_normal(len(t)), 1500, 6000) * np.exp(-t * 90); x = st(np.tanh(2.2 * th + 1.6 * cl)); c = crunch(5, 1.6); x[:len(c)] += c * .8; return x / np.abs(x).max()
def slurp(): x = sweep(noise(.7), 500, 3600, .5); t = np.linspace(0, 1, len(x)); x *= ((.5 + .5 * np.sin(2 * np.pi * 34 * t * t)) * np.sin(np.pi * t))[:, None]; return x / np.abs(x).max()
def bell(f, s=1.6, k=2.76): t = tt(s); return st(np.sin(2 * np.pi * f * t + 2.2 * np.exp(-t * 5) * np.sin(2 * np.pi * f * k * t)) * np.exp(-t * 3.2))
def chime(fs, gap=.055): x = np.zeros((int(1.9 * SR), 2), np.float32); [x.__setitem__(slice(int(i * gap * SR), int(i * gap * SR) + int(1.2 * SR)), x[int(i * gap * SR):int(i * gap * SR) + int(1.2 * SR)] + bell(f, 1.2)[:int(1.2 * SR)] * .5) for i, f in enumerate(fs)]; return x
def clack(f=1150): t = tt(.28); return st((np.sin(2 * np.pi * f * t) + .6 * np.sin(2 * np.pi * f * 2.71 * t)) * np.exp(-t * 42) + .4 * rng.standard_normal(len(t)) * np.exp(-t * 300))
def puff(f, s=.30): t = tt(s); u = t / s; return st(np.sin(2 * np.pi * np.cumsum(f * (1 + 1.5 * u ** 1.6)) / SR + 1.2 * np.sin(2 * np.pi * 27 * t) * u) * np.minimum(1, t * 90) * (1 - u) ** .7 * .8 + .25 * band(rng.standard_normal(len(t)), 500, 2600) * np.sin(np.pi * u) ** 2)  # 膨らむ音
def taiko(g=1.): t = tt(1.3); x = np.sin(2 * np.pi * np.cumsum(62 + 70 * np.exp(-t * 26)) / SR) * np.exp(-t * 4.2) + .35 * band(rng.standard_normal(len(t)), 200, 1800) * np.exp(-t * 55); return st(np.tanh(1.7 * x) * g)


def drums():
    kick, snare, sn2, hh, ho, cr = hit(36, 16), hit(40, 16), hit(38, 8), hit(42), hit(46), hit(49); sk = syn_kick()
    dj = [hit(62), hit(63), hit(60), hit(64)]  # 締めた音・開いた音・高い音・低い音
    D = np.zeros((N, 2), np.float32); K = np.zeros(N, np.float32); W = np.zeros((N, 2), np.float32)
    def k(b, g=1.): put(D, kick, b, .55 * g); put(D, sk, b, .75 * g); i = at(b); e = np.exp(-np.arange(int(.16 * SR)) / (.05 * SR)); m = min(N - i, len(e)); K[i:i + m] = np.maximum(K[i:i + m], e[:m] * g)
    def s(b, g=1.): put(D, snare, b, .62 * g); put(D, sn2, b, .45 * g)
    for i in range(int(T.BEATS * 4)):
        b = i / 4; q = i % 16
        if full(b):
            if q in (0, 3, 6, 8, 11, 14) if (i // 16) % 2 else q in (0, 2, 6, 8, 10, 14): k(b)
            if q % 8 == 4 or ((i // 16) % 4 == 3 and q in (13, 14, 15)): s(b, 1 if q % 8 == 4 else .7)
            elif q in (7, 9, 15): s(b, .16)
            put(D, hh, b, .22 if i % 2 == 0 else .12, .25)
            if q in (2, 10): put(D, ho, b, .20, .25)
            if (i // 16) % 2: put(D, dj[i % 3], b, .16 if i % 3 else .26, -.4 if i % 2 else .4)
        elif 12 <= b < 28 and not 17.9 < b < 20:
            if q in (0, 4, 8, 12): k(b, .85)
            if q % 8 == 4: s(b, .55)
            put(W, dj[(i * 5) % 4], b, (.34 if i % 4 == 0 else .2), -.35 if i % 2 else .35); put(D, hh, b, .13 if i % 2 else .07, .2)
        elif 1.3 < b < 8:
            if q in (0, 8): k(b, .7)
            if b >= 4: put(W, dj[3 if i % 4 == 0 else i % 3], b, .32 if i % 4 == 0 else .14, .3 if i % 2 else -.3)
        elif 8 <= b < 12 and q in (0, 6, 10): put(W, dj[3 if q == 0 else 1], b, .4)
    for i in range(24):  # 山の前の連打
        b = 26 + i * (1 / 6 if i < 6 else 1 / 6); 
        if b < 30: s(b, .15 + .5 * (b - 26) / 4)
    for b in (32, 36, 40, 44, 48, 52, 55, 56, 64, 68, 72, 80, 84, 88): put(D, cr, b, .42)
    for b in (71.5, 71.75, 79, 79.25, 79.5, 79.75, 87.5, 87.75): s(b, .75)
    return D, W, K


def effects():
    A = ROOT + "/Assets/Audio/"; X = np.zeros((N, 2), np.float32); Vx = np.zeros((N, 2), np.float32); W = np.zeros((N, 2), np.float32); tk = taiko()
    ok, ng = load(A + "Effects/RequestFulfilledSound.ogg", True), load(A + "Effects/WrongFoodSound.wav", True)
    put(W, tk, 0, .8); put(X, speed(chomp(), .8), 1.32, .45); put(X, whoosh(.5, 200, 4000), .4, .4); put(X, boom(2), 1.35, .55)
    for i, b in enumerate((4, 5, 6, 7)): put(W, tk, b, .8); put(X, whoosh(.22), b - .5, .28, (-1) ** i * .5); put(W, clack(900 + 90 * i), b, .35)
    put(X, whoosh(.4), 7.2, .4); put(W, bell(1760, 2.2), 8, .16); put(W, bell(2637, 2.2), 8.25, .10); put(W, bell(2093, 1.4), 10, .14)
    for b in (12, 20, 28, 29): put(X, whoosh(.32, 500, 7000), b - .55, .5); put(W, clack(), b + .28, .8); put(W, tk, b + .28, .8)
    for b, r in ((15, 1), (64.45, 1.1), (68.25, 1.25)): put(X, whoosh(.3, 800, 8000), b - .62, .5); put(X, speed(crunch(3, .6), 1.6 * r), b, .8); put(W, bell(1318 * r, 1.2), b, .22); put(W, dj_hit(), b, .5)
    put(X, whoosh(.8, 200, 2500), 16.3, .35); put(X, slurp(), 16.9, .25)
    for b in T.CHOMPS: put(X, chomp(), b - .04, 1.); put(X, boom(1.3, 40), b, .8)
    for i, b in enumerate((18.7, 19.2, 19.6)): put(X, puff(120 * 1.2 ** i, .34), b, .6, (-.3, .3, 0)[i])
    for i, (b, f, _) in enumerate(T.FEEL): put(X, puff(130 * 1.13 ** i), b, .8); put(W, tk, b, .55); put(X, slurp(), b - .1, .3 if f in ("fish", "tomato", "apple") else 0)
    put(W, chime([880, 1108.7, 1318.5, 1760]), 26, .3); put(X, clack(500), 27.5, .5); put(X, riser(4 * S), 28, .55); put(X, riser(1.7 * S), 30, .45); put(X, boom(1.2, 60), 30, .4)
    for i in range(20): put(W, bell(1500 + 130 * i, .5), 30 + i * .08, .05 + .004 * i, (-1) ** i * .6)
    for b in (32, 64, 80): put(X, boom(2.6), b, .9)
    for b in (32, 36, 66, 69): put(X, whoosh(.55, 6000, 300, False), b, .6); put(W, tk, b, .8)
    for i, (f, b) in enumerate(sorted(T.HIT.items(), key=lambda x: x[1])):
        put(X, whoosh(.36, 500, 6500), b - .85, .42, (-1) ** i * .4); put(W, tk, b, .75); put(X, ok, b, .42); put(W, chime([1046.5, 1318.5, 1568, 2093]), b, .20)
    put(X, whoosh(.5), 47.9 - 1.1, .4)
    for i, b in enumerate((48, 49, 50, 51)): put(W, tk, b, 1.); put(W, clack(1000 + 120 * i), b, .5); put(X, whoosh(.2), b - .45, .25)
    put(X, whoosh(1.6, 300, 1600), 52, .4); put(X, boom(1.8), 55, .7)
    # 間違い: 曲が止まり、墨が弾けます
    put(X, whoosh(.36), 60.2, .5); put(X, ng, 61, .9); put(X, speed(boom(1.6, 50), .8), 61, .7); put(X, slurp(), 61.05, .3); put(W, clack(700), 62.9, .55); put(W, clack(700), 63.4, .7); put(X, riser(.9 * S), 63.05, .5)
    for i in range(13): put(W, clack(1000 + 60 * i), 72.5 + i / 2, .34); put(W, chime([1046.5 * 2 ** (x / 12) for x in (i % 7 * 2, i % 7 * 2 + 4, i % 7 * 2 + 7)], .03), 72.5 + i / 2, .15)
    put(X, whoosh(.9), 78, .45); put(X, whoosh(1.0, 6000, 300, False), 80, .5); put(X, whoosh(1.2, 300, 5000), 88.1, .5)
    put(W, tk, 94, 1.1); put(X, boom(3), 94, .8); put(W, bell(523 * 1.189, 3), 94, .16); put(W, tk, 98, .6); put(W, tk, 102, .6)
    put(X, chomp(), 108, .5); put(W, tk, 108, 1.); put(X, boom(3), 108, .7); put(X, crunch(77, 1.), 111.1, .35); put(X, crunch(78, .8), 111.7, .28)
    V = lambda f: load(A + f"Voices/Miko/{f}.mp3", True)
    for f, b, g in (("Tutorial1_Button", 22.1, .8), ("Tutorial1_FirstBlessing", 32.6, 1.), ("Tutorial4_Missed", 61.7, .95), ("Tutorial4_Splendid", 109.0, .9)): put(Vx, V(f), b, g)
    return X, W, Vx
def dj_hit(): return hit(62)


def main(out):
    score()
    with ThreadPoolExecutor(3) as ex: stem = dict(zip(notes, ex.map(midi, notes)))
    D, W, K = drums(); X, Wx, Vx = effects()
    fx = lambda x, *p: Pedalboard(list(p))(x.T, SR).T
    pan = lambda x, p: x * np.array([min(1, 1 - p), min(1, 1 + p)], np.float32)
    nrm = lambda x, db: x * (10 ** (db / 20) / (np.sqrt(np.mean(x[np.abs(x).max(1) > .002] ** 2)) + 1e-6))
    mix = {
        "piano": nrm(fx(stem["piano"], HighpassFilter(180), PeakFilter(3200, 4, .8), Compressor(-22, 3, 3, 80), Reverb(.25, .5, .12, .95)), -20.5),
        "bass": nrm(fx(stem["bass"], Distortion(9), LowpassFilter(4200), Compressor(-20, 4, 5, 80)), -19.5),
        "gL": nrm(pan(fx(stem["gtrL"], HighpassFilter(110), Distortion(8), LowpassFilter(7200), PeakFilter(1800, 2, .8)), -.8), -23), "gR": nrm(pan(fx(stem["gtrR"], HighpassFilter(110), Distortion(10), LowpassFilter(6400), PeakFilter(1200, 2, .8)), .8), -23),
        "str": nrm(fx(stem["str"], HighpassFilter(220), Reverb(.6, .5, .25, .9)), -26), "choir": nrm(fx(stem["choir"], HighpassFilter(300), Reverb(.7, .5, .35, .8)), -29),
        "koto": nrm(fx(stem["koto"], Reverb(.6, .5, .28, .9), Delay(S * .75, .2, .16)), -21), "sham": nrm(fx(stem["sham"], HighpassFilter(200), PeakFilter(2600, 5, .9), Compressor(-22, 3, 2, 60), Reverb(.25, .5, .1, .95)), -20.5),
        "lead": nrm(fx(stem["lead"], LowpassFilter(8500), Chorus(.8, .15), Delay(S * .75, .2, .14), Reverb(.4, .5, .16, .9)), -23.5), "vln": nrm(fx(stem["vln"], HighpassFilter(300), Reverb(.45, .5, .2, .9)), -23), "glock": nrm(fx(stem["glock"], Reverb(.5, .5, .25, .8)), -31),
        "shaku": nrm(fx(stem["shaku"], Reverb(.75, .5, .35, .8)), -23.5)}
    music = sum(mix.values()); music *= (1 - .42 * K)[:, None]; tb = np.arange(N) / SR / S
    lift = np.interp(tb, [0, 8, 8.01, 12, 20, 28, 31.9, 32, 92, 94, 114], [.62, .62, .55, .55, .55, .72, .72, 1, 1, .62, .62]); music *= lift[:, None].astype(np.float32)
    dr = fx(D, Compressor(-14, 4, 4, 70), Distortion(3), HighShelfFilter(8000, 2)) * .95; wa = fx(W, Reverb(.4, .5, .18, .95)) * .7
    band_ = music + dr + wa
    # 噛んだ所・間違えた所・終わりで、曲を切ります
    t = np.arange(N) / SR / S; g = np.ones(N)
    def cut(a, b, lo=.0, ed=.03): m = (t >= a) & (t < b); g[m] *= lo
    cut(17.96, 20, .10); cut(31.55, 32); cut(61.35, 64); cut(91, 94, .0)
    # 間違いの所は、回転が落ちるように止めます
    i0, m = at(61), int(.42 * SR); src = band_[i0:i0 + m].copy(); ph = np.cumsum(np.linspace(1, 0, m) ** 1.3); a = np.clip(ph.astype(int), 0, m - 2); band_[i0:i0 + m] = src[a] * np.linspace(1, .5, m)[:, None]
    g = np.convolve(g, np.ones(240) / 240, "same"); band_ *= g[:, None]
    vo = fx(Vx, HighpassFilter(140), PeakFilter(3500, 3, .8), Compressor(-20, 3, 3, 90), Reverb(.3, .5, .12, .95)); env = np.convolve(np.abs(vo).max(1), np.ones(4800) / 4800, "same"); duck = 1 - .50 * np.clip(env * 9, 0, 1)
    fxs = fx(X, HighpassFilter(32), Compressor(-16, 4, 3, 90)) * .30 + fx(Wx, Reverb(.65, .5, .22, .95), Compressor(-16, 3, 5, 90)) * .42
    y = (band_ + fxs * .9) * duck[:, None] + vo * 1.75
    # 口の中では、外の音がこもります
    lo = fx(y, LowpassFilter(650), LowpassFilter(900)); q = np.zeros(N); q[(t < 1.3)] = .85; q[(t > 30) & (t < 31.9)] = .55; q = np.convolve(q, np.ones(1200) / 1200, "same")[:, None]; y = y * (1 - q) + lo * q
    y = fx(y.astype(np.float32), HighpassFilter(28), Compressor(-9, 1.8, 15, 120), Gain(1), HighShelfFilter(9000, 1.5), Limiter(-1.5, 90))
    e = np.ones(N); m = int(1.4 * SR); e[-m:] = np.linspace(1, 0, m) ** 1.5; y = y * e[:, None]
    sf.write(out + ".raw.wav", y, SR, subtype="FLOAT")
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", out + ".raw.wav", "-af", "loudnorm=I=-14:TP=-1.2:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
    I = float(r.split('"input_i" : "')[1].split('"')[0]); y = (y * 10 ** ((-14 - I) / 20)).astype(np.float32)
    sf.write(out, y, SR, subtype="FLOAT"); os.remove(out + ".raw.wav"); print("LUFS before", I, "len", N / SR)
    for a in range(0, int(T.BEATS), 4): s = y[at(a):at(a + 4)]; print(a, "rms %.1f" % (20 * np.log10(np.sqrt(np.mean(s ** 2)) + 1e-6)), end=" | ")
    if len(sys.argv) > 2:
        for k, v in dict(mix, drums=dr, world=wa, fx=fxs, voice=vo).items(): print("\n", k, "%.1f" % (20 * np.log10(np.sqrt(np.mean(v[at(32):at(60)] ** 2)) + 1e-6)), end="")

if __name__ == "__main__": main(sys.argv[1])
