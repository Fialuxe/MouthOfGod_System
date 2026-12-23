"""A MAZE. 用の仮の曲です。口から出る音（息・舌打ち・唇・歯・声）を軸に組みます。

使い方: python score.py <出力.wav>
口の音は合成した仮の物です。本番では、チームの人の口の音を録って差し替えます。
"""
import sys
import plan
import numpy as np, soundfile as sf, music as M
from music import *
T = plan.T; at, SR, N, S = M.at, M.SR, M.N, M.S
M.PROG.update(hum=53, aah=52, shaku=77, koto=107, sham=106, low=43, trem=44, piano=0, reed=20)
D3 = 50; IN = [0, 1, 5, 7, 8]  # 都節の音階です
deg = lambda i, o=0: D3 + 12 * (i // 5 + o) + IN[i % 5]

def breath(s, inn=True, f=1500):
    x = sweep(noise(s), f * (.55 if inn else 1.2), f * (1.5 if inn else .5), .7); t = np.linspace(0, 1, len(x)); return (x / (np.abs(x).max() + 1e-6) * ((t ** 1.6 if inn else np.minimum(1, t * 14) * (1 - t) ** 1.3)[:, None])).astype(np.float32)
def tongue(f=1250, g=1.):  # 舌打ちです。口の中の響きが、音の高さになります
    t = tt(.12); return st((np.sin(2 * np.pi * np.cumsum(f * (1 + .9 * np.exp(-t * 120))) / SR) * np.exp(-t * 60) + .5 * band(rng.standard_normal(len(t)), f * .8, f * 2.4) * np.exp(-t * 170)) * g)
def lip(f=300): t = tt(.16); return st(np.sin(2 * np.pi * np.cumsum(f * (1 + 2.6 * np.minimum(1, t * 16))) / SR) * np.exp(-t * 38) * np.minimum(1, t * 900))
def teeth(): t = tt(.09); return st(band(rng.standard_normal(len(t)), 2600, 9000) * np.exp(-t * 90) + .7 * np.sin(2 * np.pi * 2350 * t) * np.exp(-t * 110))
def voice(f, s, v=(700, 1150, 2600), att=.05):
    """声です。声帯の波を、口の形の響きに通します。"""
    t = tt(s); w = 2 * np.pi * np.cumsum(f * (1 + .006 * np.sin(2 * np.pi * 5.2 * t) * np.minimum(1, t * 2))) / SR; x = sum(np.sin(k * w) / k for k in range(1, 26)); y = sum(band(x, a * .88, a * 1.14) * g for a, g in zip(v, (1, .6, .25))) + .12 * band(x, 80, 400); return st(y / (np.abs(y).max() + 1e-6) * np.minimum(1, t / att) * np.minimum(1, (s - t) / .12))
A, U, O = (720, 1180, 2600), (320, 800, 2300), (450, 820, 2500)

def write():
    n = M.n
    n("low", 8, 34, 26, 70); n("low", 8, 34, 38, 56)
    for b, i in ((8, 5), (16, 6), (22, 5), (28, 8), (34, 7)): n("hum", b, 7.6 if b != 28 else 5.6, deg(i), 62); n("reed", b, 6, deg(i + 2, 1), 34); n("reed", b, 6, deg(i + 3, 1), 30)
    for b, i, d in ((9, 12, 1.5), (10.5, 13, .5), (11, 12, 3), (14, 10, 1.6), (18, 11, 1), (19, 10, 2.6), (24, 12, .5), (24.5, 13, 3), (30, 15, .7), (30.7, 13, 3), (36, 12, 1), (37, 11, 1), (38, 10, 3.6)): n("shaku", b, d, deg(i), 88)
    for k, b in enumerate(np.arange(34, 41.9, .5)): n("koto", b, 1.4, deg([5, 7, 8, 10, 12, 10, 8, 7][k % 8], 1), 60 + k * 3)
    # 儀式です。低い音と心臓の音だけで進みます
    for b in (56, 64, 70, 78, 86): n("low", b, 7, 26, 72); n("hum", b, 6.6, deg(5), 46)
    for k, b in enumerate((57, 58.5, 60, 62, 63, 64.5, 66, 67.5, 69, 70.5, 72)): n("koto", b, 2, deg([10, 11, 8, 7, 10, 12, 13, 12, 10, 8, 5][k], 0), 74)
    for i, b in enumerate(np.arange(86, 95.5, .5)): n("trem", b, .55, deg(5 + i // 3), 40 + i * 4)
    # 山です
    roots = [26, 26, 31, 33, 26, 34, 31, 33]
    def drive(a, z, up=0):
        k = 0
        for b in np.arange(a, z, .5):
            r = roots[int((b - a) // 4) % 8] + up; n("low", b, .42, r + (12 if k % 4 == 3 else 0), 112); n("sham", b, .3, deg([10, 10, 12, 13, 10, 15, 13, 12][k % 8]) + up, 116 if k % 2 == 0 else 92)
            if k % 8 == 6: n("sham", b + .25, .2, deg(13) + up, 100)
            k += 1
        for b in np.arange(a, z, 4):
            r = roots[int((b - a) // 4) % 8] + up
            for q in (24, 31, 36): n("aah", b, min(3.9, z - b), r + q, 92)
            n("trem", b, min(3.9, z - b), r + 36, 76)
        mel = [(0, 15, 1.5), (1.5, 16, .5), (2, 18, 2), (4, 17, 1), (5, 16, .5), (5.5, 15, 2.4), (8, 13, 1), (9, 15, 1), (10, 16, 2), (12, 18, 1.5), (13.5, 20, .5), (14, 18, 2)]
        for o in range(0, int(z - a), 16):
            for b, i, d in mel:
                if a + o + b < z - .1: n("shaku", a + o + b, d, deg(i) + up, 112); n("koto", a + o + b, d, deg(i, 1) + up, 92)
    drive(96, 128); drive(136, 166, 3)
    # 食卓です
    for b, ch in ((168, (50, 57, 65)), (172, (46, 58, 65)), (176, (43, 58, 62)), (180, (45, 57, 64)), (184, (50, 57, 66)), (188, (43, 59, 62)), (192, (50, 57, 66))):
        for i, k in enumerate(ch): n("piano", b + i * .12, 3.8, k, 52); n("hum", b, 3.9, k + 12, 50)
    for b, k, d in ((170, 77, 1), (171, 76, 1), (172, 74, 3), (178, 70, 1), (179, 72, 1), (180, 73, 3), (184, 74, 1.5), (185.5, 78, .5), (186, 81, 2), (188, 83, 1), (189, 81, 1), (190, 78, 2), (192, 74, 3.5)): n("piano", b, d, k, 66)
    for q in (26, 38, 45, 50, 57, 62): n("aah", 200, 8, q + 12, 100); n("low", 200, 10, min(q, 38), 90)
    for b, i, d in ((204, 15, 1.5), (205.5, 16, .5), (206, 18, 4), (212, 17, 1), (213, 16, 1), (214, 15, 6)): n("shaku", b, d, deg(i), 84)
    for q in (50, 57, 66): n("hum", 210, 18, q, 56)

def hits():
    X = np.zeros((N, 2), np.float32); W = np.zeros((N, 2), np.float32); D = np.zeros((N, 2), np.float32); tk = taiko(); A_ = M.ROOT + "/Assets/Audio/"; ok, ng = load(A_ + "Effects/RequestFulfilledSound.ogg", True), load(A_ + "Effects/WrongFoodSound.wav", True)
    for b, i, s in ((.4, 1, 1.3), (4, 0, 1.4), (8, 1, 1.2), (12, 0, 1.4), (50.4, 1, 1.5), (70.5, 1, 1.4), (76.6, 0, .6), (87, 1, .8), (90, 0, .9), (134.6, 1, .5), (168.2, 0, 1.5), (196.5, 1, 1.4), (230, 0, 1.4)): put(X, breath(s, i), b, .5)
    put(X, lip(210), 3.0, .4); put(X, lip(260), 11.0, .5)
    for i in range(170): put(X, tongue(2600 + 1800 * rng.random(), .3), 16.2 + 5.6 * rng.random() ** .8, .16, rng.uniform(-.7, .7))
    put(X, boom(1.4, 60), 23.7, .6); put(X, slurp(), 23.7, .5); [put(X, lip(500 + 90 * i), 23.8 + i * .22, .25, (-1) ** i * .5) for i in range(7)]
    for b in (28.6, 30.1, 31.6, 33.1): put(W, voice(73, .7, O, .12), b, .22)
    for i in range(16): put(W, clack(820 + 40 * (i % 5)), 34.3 + i * .44, .18 + i * .012, (-1) ** i * .5)
    put(W, clack(1500), 43.4, 1.); put(W, clack(1420), 43.5, .8); put(X, breath(.4, False, 2400), 48, .9); put(X, boom(2.4), 48.1, .6)
    for b in np.arange(56, 86, 2): put(X, boom(.5, 46), b, .42); put(X, boom(.5, 42), b + .55, .28)
    put(W, bell(880, 2.4), 56, .16); put(W, bell(1174, 2.4), 62, .13); put(W, bell(1318, 2.4), 66, .13); put(X, riser(6 * S), 70, .3); put(X, chomp(), 77.35, 1.); put(X, boom(1.6), 77.4, .8)
    for i, b in enumerate((78.6, 80.0, 81.4, 82.8)): put(X, puff(82 * 1.16 ** i, .8), b, .75)
    for i in range(10): put(W, clack(2100), 84 + i * .2, .16)
    for i, b in enumerate((87.4, 88.7, 89.6, 90.8, 91.5)): put(X, lip(240 + 60 * i), b, .35, (-1) ** i * .4)
    put(X, riser(6 * S), 90, .7); put(X, tongue(700), 94.15, 1.); put(W, clack(600), 94.15, .6)
    put(X, lip(170), 96.3, 1.2); put(X, whoosh(.5), 96.1, .8)
    def beat(a, z):
        for i in range(int((z - a) * 4)):
            b = a + i / 4; q = i % 16
            if q in (0, 3, 6, 10): put(D, tk, b, .8 if q == 0 else .5)
            if q in (4, 12): put(D, teeth(), b, .8); put(D, hit(40, 16), b, .30); put(D, tongue(900), b, .8)
            put(D, tongue((1500, 1150, 1800, 1250)[i % 4]), b, .42 if i % 2 == 0 else .24, .45 * (-1) ** i)
            if q in (2, 7, 11, 14): put(D, lip(320 if q != 7 else 420), b, .55, -.3)
            if q in (6, 15): put(D, breath(.14, True, 4200), b, .30, .3)
            if q in (0, 8) and (i // 16) % 2 == 1: put(D, voice(146 if q == 0 else 174, .22, A, .01), b, .34); put(D, voice(220, .2, A, .01), b, .2, .5)
    beat(97, 128); beat(136, 166)
    for b in (97, 98, 112, 136, 147, 155): put(D, hit(49), b, .4); put(X, boom(2.2), b, .7)
    for o in (0, 1): [put(X, chime([1046.5, 1318.5, 1568, 2093]), b, .13) for b in ((101, 105, 109) if o == 0 else (112.25, 113.25, 114.25, 115.25, 121, 125, 126, 127, 143.25))]
    for b in (101, 105, 109, 112.25, 113.25, 114.25, 115.25, 121, 125, 126, 127, 143.25): put(X, ok, b, .34); put(X, lip(260), b, .6)
    put(X, ng, 129, .9); put(X, boom(1.8, 50), 129, .8); [put(X, voice(330 * 2 ** (-i / 12), .13, A, .02), 132.5 + i * .33, .28, .3 * (-1) ** i) for i in range(6)]
    for b in (136.7, 138.7, 139.6, 140.7, 142.7, 166): put(X, chomp(), b, .55 if b < 160 else 1.)
    for i in range(13): put(W, clack(1000 + 60 * i), 147.5 + i / 2, .3)
    [put(X, teeth(), b, .16, rng.uniform(-.6, .6)) for b in 185 + 7 * rng.random(26)]; put(X, crunch(9, .8), 193.9, .5); put(X, lip(200), 194.6, .3)
    put(W, tk, 200, 1.2); put(X, boom(3), 200, .9); put(W, tk, 208, .6); put(W, tk, 216, .5); put(X, chomp(), 228, .5); put(X, boom(2.6), 228, .6)
    [put(X, voice(196 * f, .24, U, .03), 233 + i * .8, .4) for i, f in enumerate((1, 1.12, .94, 1.2))]; [put(X, voice(300 * 2 ** (-i / 14), .12, A, .02), 236.6 + i * .32, .25) for i in range(7)]
    return X, W, D

def main(out):
    write()
    with ThreadPoolExecutor(4) as ex: st_ = dict(zip(M.notes, ex.map(M.midi, M.notes)))
    X, W, D = hits(); fx = lambda x, *p: Pedalboard(list(p))(x.T.astype(np.float32), SR).T; nr = lambda x, db: x * (10 ** (db / 20) / (np.sqrt(np.mean(x[np.abs(x).max(1) > .002] ** 2)) + 1e-6)); tb = np.arange(N) / SR / S
    lv = dict(low=-22, hum=-25, reed=-33, shaku=-22, koto=-23, sham=-22, aah=-24, trem=-27, piano=-23); room = dict(shaku=.35, hum=.4, aah=.35, koto=.25, reed=.4, piano=.3, trem=.25)
    mus = sum(nr(fx(v, HighpassFilter(30 if k == "low" else 120), *([Distortion(6), LowpassFilter(2400)] if k == "low" else []), Reverb(.75, .5, room.get(k, .08), .9)), lv[k]) for k, v in st_.items())
    y = mus + fx(D, Compressor(-14, 3, 4, 80), Reverb(.3, .5, .08, .95)) * .62 + fx(X, HighpassFilter(30), Reverb(.4, .5, .10, .95)) * .50 + fx(W, Reverb(.7, .5, .25, .95)) * .5
    e = np.interp(tb, [0, 49.9, 50, 95.8, 96, 128.9, 129.3, 136, 168, 239, 240], [.95, .95, .85, 1.15, 1.3, 1.3, .9, 1.3, 1.1, 1.1, 0]); y = y * e[:, None]
    lo = fx(y, LowpassFilter(700), LowpassFilter(900)); q = np.interp(tb, [76.9, 77.4, 83.8, 84.2, 86, 86.3, 94, 96], [0, .75, .75, .2, .2, .6, .6, 0])[:, None]; y = y * (1 - q) + lo * q
    y = fx(y, HighpassFilter(28), Compressor(-12, 2, 15, 140), HighShelfFilter(7000, 2)); r = subprocess.run(["ffmpeg", "-hide_banner", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-af", "ebur128=framelog=quiet", "-f", "null", "-"], input=y.astype(np.float32).tobytes(), capture_output=True).stderr.decode()
    I = float(r.split("I:")[-1].split("LUFS")[0]); y *= 10 ** ((-15 - I) / 20); sf.write(out, y.astype(np.float32), SR, subtype="FLOAT"); print("LUFS", I, "peak", np.abs(y).max(), "len", N / SR)
    for a in range(0, 240, 8): print(a, "%.0f" % (20 * np.log10(np.sqrt(np.mean(y[at(a):at(a + 8)] ** 2)) + 1e-6)), end=" | ")
if __name__ == "__main__": main(sys.argv[1])
