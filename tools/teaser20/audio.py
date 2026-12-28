"""ティザーの音です。cuts.py の表に合わせて、build/audio.wav を合成します。"""
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, lfilter, fftconvolve
from cuts import *
SR = 44100; TAU = 2 * np.pi; N = int(round(DUR * SR)); rng = np.random.default_rng(7); T = START; dry = np.zeros((2, N)); wet = np.zeros((2, N))
span = lambda d: np.arange(int(round(d * SR))) / SR; hz = lambda m: 440 * 2 ** ((m - 69) / 12); noise = lambda d: rng.standard_normal(int(round(d * SR)))
def filt(x, fc, b="low"): return lfilter(*butter(2, np.array(fc) / (.5 * SR), btype=b), x)
def fade(x, a=.01, r=.05): n, m = int(a * SR), int(r * SR); x = x.copy(); x[:n] *= np.linspace(0, 1, n); x[-m:] *= np.linspace(1, 0, m); return x
def put(x, t0, g=1., pan=.5, send=.25):
    i = max(0, int(round(t0 * SR))); n = max(0, min(len(x), N - i))
    for c, p in ((0, 1 - pan), (1, pan)): dry[c, i:i + n] += x[:n] * g * p * 1.4; wet[c, i:i + n] += x[:n] * g * p * send * 1.4
def taiko(f=62, d=1.4): t = span(d); return np.sin(TAU * (f * t + f * .9 * (1 - np.exp(-t * 26)) / 26)) * np.exp(-t * 4.2) + filt(noise(d), 1100) * np.exp(-t * 55) * .9
def pluck(m, d=2.2, b=.5):  # 弦をはじく音（Karplus-Strong）
    n = int(SR / hz(m)); x = np.zeros(int(d * SR)); x[:n] = filt(rng.uniform(-1, 1, n), 1200 + 6000 * b); a = np.zeros(n + 2); a[0] = 1; a[n] = a[n + 1] = -.4985; return lfilter([1], a, x) * np.exp(-span(d) * .7)
def bell(m, d=2.5, k=5.): t = span(d); return sum(np.sin(TAU * hz(m) * r * t) * np.exp(-t * k * (.5 + r * .35)) * g for r, g in ((1, 1), (2.76, .5), (5.4, .28), (8.9, .12)))
def pad(ms, d, a=.6, r=.8, br=1500): t = span(d); return fade(filt(sum(sum(np.sin(TAU * hz(m) * h * t * (1 + c) + 3 * h) / h ** 1.25 for h in range(1, 9)) for m in ms for c in (-.0012, .0013)) / len(ms) / 3, br), a, r)
def whoosh(d, f0, f1, up=True): t = span(d); x = noise(d); y = sum(filt(x, (f, f * 1.7), "band") * np.exp(-((t / d - (i / 7)) * 5) ** 2) for i, f in enumerate(np.geomspace(f0, f1, 8))); return y * ((t / d) ** 2 if up else np.sin(np.pi * t / d))
def pop(m, d=.22): t = span(d); return np.sin(TAU * hz(m) * (t + .010 * (1 - np.exp(-t * 60)) * 3)) * np.exp(-t * 24)
def flute(m, d): t = span(d); v = np.cumsum(hz(m) * (1 + .007 * np.sin(TAU * 5.6 * t) * np.minimum(1, t * 3))) / SR; return fade(np.sin(TAU * v) + .32 * np.sin(TAU * 2 * v) + .1 * np.sin(TAU * 3 * v) + filt(noise(d), (hz(m), hz(m) * 2.2), "band") * .35, .035, .09)

def step(g=1.):
    """足音です。かかとが着いてから、つま先が着きます。"""
    t = span(.24); x = np.sin(TAU * (92 * t - 60 * t * t)) * np.exp(-t * 34) + filt(noise(.24), (300, 1500), "band") * np.exp(-t * 48) * .5; k = int(.07 * SR); x[k:] += filt(noise(.24), (900, 3200), "band")[k:] * np.exp(-(t[k:] - .07) * 40) * .22; return x * g
def cloth(d=.4): return fade(filt(noise(d), (900, 3800), "band") * np.sin(np.pi * span(d) / d) ** 2, .05, .1)
def swell(d=.7, f0=52, f1=78): t = span(d); return np.sin(TAU * np.cumsum(f0 + (f1 - f0) * (t / d) ** .5) / SR) * np.sin(np.pi * np.clip(t / d, 0, 1)) ** .7 + filt(noise(d), 260) * np.sin(np.pi * t / d) * .8
def koto(ms, t0, dt, g=.4, d=2.2): [put(pluck(m, d, .75), t0 + i * dt, g, .3 + .4 * i / max(1, len(ms) - 1), .6) for i, m in enumerate(ms)]
# 部屋: 空気の音、足音、服のこすれ
put(fade(filt(noise(T["push"] + 2.2), 260) * .5 + filt(noise(T["push"] + 2.2), (1800, 5200), "band") * .012, .3, .7), 0, .15); put(pad((38, 45, 50), 5.2, 1.2, 1.2, 520), 0, .26)
for i in range(5): put(step(), i / 1.42 + .004, .62 - .04 * (i % 2), .60 - .06 * i, .45); put(cloth(.38), i / 1.42 + .14, .10, .58 - .05 * i, .3)
koto((62, 69, 74, 76), .0, 1 / 1.42, .26); put(cloth(.7), T["face"] + .05, .16, .5); put(swell(.8), T["face"] + .15, .30); put(pop(52, .3), T["face"] + .86, .50); put(taiko(50, .8), T["face"] + .86, .45); put(bell(74, 2.4, 2.6), T["face"] + .86, .07, .5, 1.)
put(taiko(58, 1.8), T["push"], .55); put(whoosh(2.0, 150, 5200), T["push"] + .1, .80, .5, .5)
# 現実から VR へ
W = T["push"] + WIPE[0] + .22; put(whoosh(1.2, 5000, 300, False), W - .25, .5, .5, .6); put(taiko(52, 2.2), W, .8)
for i, m in enumerate((74, 79, 81, 86, 91, 93)): put(bell(m, 2.0), W - .1 + i * .055, .10, .2 + i * .12, .9)
# 飢えた村と絵馬
put(fade(filt(noise(3.6), (280, 760), "band") * (1 + .6 * np.sin(TAU * .5 * span(3.6))), .6, .8), T["hunger"] - .7, .15); put(pad((50, 57, 58), 3.4, .5, .9, 900), T["hunger"] - .4, .30, .5, .5)
for dt, m, g in ((0, 74, .6), (.42, 70, .5), (.84, 69, .5), (2.05, 62, .7)): put(pluck(m, 2.4, .35), T["hunger"] + dt, g, .42, .6)
for i, (_, _, t0) in enumerate(PLAQUES): put(pop(60 + (0, 3, 7, 10)[i], .16) + filt(noise(.16), (900, 2600), "band") * np.exp(-span(.16) * 60), T["hunger"] + t0, .40, (.35, .62, .60, .38)[i]); put(taiko(120 + 12 * i, .3), T["hunger"] + t0, .22, (.35, .62, .60, .38)[i])
t = span(.6); put(fade(filt(np.sign(np.sin(TAU * (58 * t + 2.2 * np.sin(TAU * 5.3 * t)))), 240) * np.sin(np.pi * t / .6), .05, .1), T["hunger"] + .28, .20, .45)
# 巫女と神器
G = T["gift"]; put(pad((62, 69, 74, 76, 81), 3.4, .5, 1.1, 2600), G - .15, .42, .5, .8); put(pad((86, 88, 93), 3.1, .9, 1., 6000), G, .12, .5, 1.)
for t0 in (.0, .11, .2, .62, .70, 1.30, 1.95, 2.04): r_ = span(.5); put(sum(np.sin(TAU * f * r_) for f in (5230, 6120, 7460, 8890)) * np.exp(-r_ * 11) * (rng.random(len(r_)) * .4 + .6) / 4, G + t0, .16, .62, .8)
for i, m in enumerate((74, 76, 81, 86, 88, 93)): put(bell(m, 2.2, 4), G + .25 + i * .24, .12, .3 + .08 * i, .9)
put(taiko(70, 1.2), G + GRASP, .65); put(bell(62, 3, 2.4) + bell(74, 3, 3), G + GRASP + .03, .22, .5, .8)
# 雲を刺す
C = T["pierce"]; put(pad((50, 57), 1.6, .3, .2, 700), C - .1, .26)
for i in range(4): put(filt(noise(.05), (1800, 4200), "band") * np.exp(-span(.05) * 90), C + .08 + i * .16, .30 + .05 * i, .5, .3); put(taiko(56, .4), C + .08 + i * .16, .14 + .04 * i)
put(whoosh(.34, 500, 6500), C + HIT - .36, 1.4); put(taiko(74, 1.4), C + HIT, 1.); put(pop(67, .3), C + HIT, .5); put(fade(filt(noise(.5), (500, 3000), "band") * np.exp(-span(.5) * 9)), C + HIT, .5, .5, .5); put(pop(79, .22), C + HIT + .42, .45); put(bell(86, 1.6), C + HIT + .44, .14, .5, .8); put(whoosh(.6, 300, 1500), C + LEN["pierce"] - .55, .5, .45)
# 口へ。音が遠のき、鼓動だけが残ります
M = T["mouth"]; put(cloth(.6), M, .14, .45); put(whoosh(.8, 220, 1200), M, .45, .45); put(pop(52, .3), M + BITE, .55); put(taiko(46, 1.4), M + BITE, .75); put(filt(noise(.9), 240) * np.exp(-span(.9) * 3), M + BITE, .25)
# 口の中: 鼓動、大きさの変わる音、形ごとに高さの違う鈴、決める合図
L = T["feel"]; put(pad((38, 45, 57, 62), 3.2, .5, .5, 700), L, .34, .5, .5); put(pad((81, 86, 88), 3.1, 1.0, .5, 5000), L, .06, .5, 1.)
for t0 in (.08, .90, 1.70): put(taiko(46, .7), L + t0, .55); put(taiko(42, .6), L + t0 + .20, .32)
for t0, m, k in ((.15, 86, 1.), (.98, 81, 1.3), (1.62, 74, 1.8)): put(swell(.55 * k ** .5, 70 / k ** .5, 96 / k ** .5), L + t0 - .1, .28 + .10 * k); put(bell(m, 2.0, 3.2), L + t0 + .12, .12, .5, 1.); koto((m - 12, m - 5), L + t0 + .12, .07, .20)
for i in range(26): put(bell(98 + (i * 5) % 14, .5, 9), L + .1 + i * .085, .012, .2 + .6 * ((i * 7) % 10) / 10, 1.)
put(filt(noise(.03), (2200, 6000), "band") * np.exp(-span(.03) * 180), L + CLICK, .9, .5, .2); put(taiko(64, 1.6), L + CLICK, .9); put(bell(74, 2.6, 2.4) + bell(81, 2.6, 2.4) + bell(86, 2.6, 2.6), L + CLICK, .14, .5, 1.)
# 誕生: 抜く、息を吹く、命が次々に鳴く
B = T["birth"]; put(cloth(.8), B + .1, .16); put(pop(64, .22), B + .16, .5); put(whoosh(.6, 900, 300, False), B + .20, .22)
bt = span(2.75); put(fade(sum(filt(noise(2.75), (f, f * 1.8), "band") * g for f, g in ((420, .5), (900, .8), (2400, .55), (6000, .25))) * (np.minimum(1, bt / .35) * np.exp(-np.maximum(0, bt - 1.2) * 1.0)), .1, .4), B + BREATH - .06, .30, .5, .5)
put(pad((50, 57, 62, 66, 69, 74), 3.0, .7, .5, 3000), B + BREATH - .1, .48, .5, .8); put(pad((86, 90, 93), 2.8, 1.1, .4, 7000), B + BREATH, .10, .5, 1.); put(taiko(44, 2.6), B + BREATH, .95)
for i in range(11): m = (74, 78, 81, 83, 86, 88, 90, 93, 95, 98, 102)[i]; t0 = B + BREATH + .22 + .165 * i; put(pop(m - 12, .2), t0, .34, .35 + .03 * i); put(bell(m, 1.6), t0, .11, .3 + .04 * i, .9)
put(whoosh(.75, 300, 8000), T["born"] - .72, 1.2, .5, .6)
# 祭り: born から world まで
q = BEAT; V_ = T["born"]; END = T["petal"]; put(taiko(48, 2.4), V_, 1.1); put(fade(filt(noise(1.4), 5200) * np.exp(-span(1.4) * 3.6)), V_, .26, .5, .8)
for i, t0 in enumerate((.70, .84, .98, 1.12)): put(taiko(82 + 6 * i, .5), V_ + t0, .40, .35 + .08 * i); put(bell((74, 78, 81, 86)[i], 1.6), V_ + t0, .13, .3 + .1 * i, .8)
for i in range(round((END - V_) / q * 2)):
    t0 = V_ + i * q / 2; put(taiko(58 if i % 4 == 0 else 96, .6), t0, (.62, .16, .30, .24)[i % 4], .5 + .12 * (i % 2)); put(filt(noise(.06), 6500, "high") * np.exp(-span(.06) * 70), t0, .10 + .06 * (i % 2), .62)
    if i % 2 == 0: put(pluck((62, 69, 74, 69, 66, 69, 78, 69)[i // 2 % 8], 1.2, .8), t0, .5, .38)
for _, s0, s1, _ in TOUR:  # 歩く間は足音が重なり、VR に変わる拍で花が咲きます
    for k in (0, 1): put(step(), T["tour"] + s0 + (k + 1) / 1.75 - .4, .55, .5, .4)
    put(whoosh(.45, 500, 7000), T["tour"] + s1 - .40, .60, .5, .5); put(taiko(66, 1.2), T["tour"] + s1, .85); [put(bell(m, 1.6), T["tour"] + s1 + j * .06, .11, .3 + .13 * j, .9) for j, m in enumerate((74, 81, 86, 90))]
for t0, m, d in ((0, 81, 1), (1, 86, 1), (2, 88, .5), (2.5, 90, 2.4), (5, 86, 1), (6, 88, 1), (7, 90, 2), (9, 88, 1), (10, 90, 1), (11, 93, 2), (13, 90, 1), (14, 93, 1), (15, 95, 2), (17, 93, 1), (18, 90, 1), (19, 88, .5), (19.5, 90, .5), (20, 93, 1), (21, 95, .5), (21.5, 98, 1.5)): put(flute(m, d * q * .97), V_ + t0 * q, .19, .56, .6)
for k, ms in enumerate(((50, 57, 62, 66, 69), (47, 54, 62, 66, 71), (43, 50, 59, 62, 67), (45, 52, 57, 64, 69), (43, 50, 62, 67, 71), (50, 57, 62, 69, 74))): put(pad(ms, 4 * q + .5, .12, .45, 2600), V_ + k * 4 * q - .05, .32 if V_ + k * 4 * q < END - .3 else 0)
# 静かな部屋に戻ります
R = END; put(taiko(50, 2.), R, .7); put(whoosh(.7, 5000, 260, False), R, .35, .5, .6); put(fade(filt(noise(1.9), 260) * .5, .3, .5), R + .1, .16); put(pad((62, 69, 76), 2.2, .3, .9, 1500), R, .26, .5, .8); koto((86, 81, 78, 74), R + .35, .20, .26); put(bell(98, 2.2, 3), R + 1.15, .10, .5, 1.)
# 題字
E = T["title"]; put(whoosh(.8, 400, 7000), E - .75, .9, .5, .5); put(taiko(42, 2.6), E + .18, 1.3); put(pad((38, 50, 57, 62, 66, 69, 74), 2.43, .02, 1.6, 2200), E + .18, .55, .5, .8); put(bell(74, 2.4, 2) + bell(81, 2.4, 2.2) * .6, E + .18, .22, .5, 1.)
for i, m in enumerate((86, 90, 93, 98)): put(pluck(m - 12, 2., .9), E + .75 + i * .09, .34, .4 + .06 * i, .9)
ir = np.stack([filt(noise(2.4), 5200) * np.exp(-span(2.4) * 2.6) for _ in "LR"]); ir /= np.sqrt((ir ** 2).sum(1, keepdims=True)); mix = dry + np.stack([fftconvolve(wet[c], ir[c])[:N] for c in (0, 1)]) * .9
mix = np.stack([filt(c, 28, "high") for c in mix]); mix = np.tanh(mix / np.percentile(np.abs(mix), 99.7) * .80); mix[:, -int(.5 * SR):] *= np.linspace(1, 0, int(.5 * SR)) ** 1.5
peak = float(np.abs(mix).max()); assert np.isfinite(peak) and peak > 1e-3 and mix.shape == (2, N); wavfile.write("build/audio.wav", SR, (mix.T / peak * .70 * 32767).astype(np.int16)); print("audio", round(DUR, 3), "s")
