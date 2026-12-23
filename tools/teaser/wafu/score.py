"""和風ティザーの曲と効果音です。箏・三味線・尺八・太鼓を中心に、96 BPM で作ります。

使い方: python score.py <出力.wav>
"""
import plan as P
import music as M
from music import *
T = M.T; S = P.SPB; VO = ROOT + "/Assets/Audio/Voices/Miko/"; HERE = os.path.dirname(os.path.abspath(__file__))
M.notes = notes = {}; M.PROG = dict(koto=107, koto2=107, sham=106, shaku=77, bass=32, str=48, piano=0, glock=9, choir=52, mar=12, flute=73)
def n(p, b, d, k, v=100): notes.setdefault(p, []).append((b, d, int(k), int(max(1, min(127, v)))))
rn = np.random.default_rng(11)

# 和音（根音, 構成音）。明るい所は民謡音階、静かな所は都節音階です
CH = dict(Bb=(46, (0, 4, 7, 9)), C=(48, (0, 4, 7, 9)), Dm=(50, (0, 3, 7, 10)), F=(41, (0, 4, 7, 9)), Gm=(43, (0, 3, 7, 10)), A=(45, (0, 5, 7, 12)))
FULL = ["Bb", "C", "Dm", "Dm", "Bb", "C", "F", "A"]
MEL = [  # 主旋律（8 小節、8 分ごと、0 は伸ばす）
    [74, 0, 77, 79, 81, 0, 79, 77], [79, 0, 0, 77, 76, 0, 72, 0], [74, 0, 69, 72, 74, 0, 77, 79], [81, 0, 0, 0, 84, 81, 79, 77],
    [74, 0, 77, 79, 81, 0, 84, 86], [84, 0, 0, 81, 79, 0, 77, 79], [81, 0, 79, 77, 81, 0, 84, 0], [86, 0, 84, 81, 79, 81, 77, 76]]

def groove(b0, b1, full=1., mel=True, start=0, sham=True):
    """にぎやかな所です。full は楽器の厚みです。"""
    b = b0
    while b < b1 - .01:
        i = int((b - b0) // 4) + start; c = CH[FULL[i % 8]]; r, iv = c; e = min(4, b1 - b); tn = [r + x for x in iv]
        for q in range(int(e * 4)):
            x = b + q / 4; k = tn[(0, 2, 1, 3, 2, 0, 3, 1)[q % 8]] + 12 + (12 if q % 8 in (3, 6) else 0)
            while k < 62: k += 12
            n("koto2", x, .5, k, (88 if q % 4 == 0 else 62) * (.8 + .2 * full))
        if sham:
            for o, d in ((0, .5), (.75, .25), (1, .5), (1.75, .25), (2.5, .5), (3, .5), (3.5, .25), (3.75, .25)):
                if o < e: n("sham", b + o, d * .9, r + 12 + (0, 7, 12, 7, 12, 10 if "m" in FULL[i % 8] else 9, 7, 12)[[0, .75, 1, 1.75, 2.5, 3, 3.5, 3.75].index(o)], 104 if o in (0, 2.5) else 84)
        for o, k in ((0, 0), (1.5, 0), (2, 7), (3, 12), (3.5, 7)):
            if o < e: n("bass", b + o, .45, r - 12 + k - (12 if r > 46 else 0), 100 if o == 0 else 84)
        if full >= 1:
            for x in tn[:3]: n("str", b, e * .98, x + 12, 74); n("choir", b, e * .98, x + 12, 54)
        if mel:
            L = MEL[i % 8]
            for q, k in enumerate(L):
                if not k or q / 2 >= e: continue
                d = .5
                while q + int(d * 2) < 8 and L[q + int(d * 2)] == 0: d += .5
                d = min(d, e - q / 2); n("shaku", b + q / 2, d * .96, k, 98); n("koto", b + q / 2, d, k + 12, 96); n("koto", b + q / 2 + .02, d, k, 88)
                if full > 1: n("str", b + q / 2, d * .95, k, 92); n("glock", b + q / 2, d, k + 12, 60)
        b += 4

IN = [62, 63, 67, 69, 70, 74, 75, 79, 81, 82, 86]   # 都節音階
def calm(b0, b1, prog, dens=1., v=80):
    b, i = b0, 0
    while b < b1 - .01:
        r, iv = CH[prog[i % len(prog)]]; tn = [r + 12 + x for x in iv]; e = min(4, b1 - b)
        for o, k in zip((0, .5, 1, 1.5, 2, 2.5, 3), (0, 1, 2, 3, 2, 1, 2)):
            if o < e and (dens >= 1 or o in (0, 1, 2)): n("koto", b + o, 2, tn[k] + (12 if tn[k] < 60 else 0), v * (1 if o == 0 else .74))
        n("bass", b, e * .95, r - (12 if r > 46 else 0), 66)
        for x in tn[:3]: n("str", b, e * .98, x, 50)
        b += 4; i += 1
def line(p, seq, v=90, tr=0):
    for b, d, k in seq: n(p, b, d, k + tr, v)

def write():
    # つかみ: 膨らむたびに、箏が 1 音ずつ上がります
    for b, k in ((0, 62), (.5, 65), (1.5, 67), (2.25, 69), (3, 74)): n("koto", b, 2.5, k, 104); n("koto", b + .03, 2.5, k - 12, 88)
    for i in range(16): n("sham", i / 4, .2, 50, 58 + 2.5 * i)
    groove(4, 9.5, .7, True, 0)
    # 失敗のあと: 心音と、下がっていく箏
    line("shaku", [(14.2, 1.3, 69), (15.5, 1.8, 63)], 84); n("bass", 14, 3, 38, 60)
    for b, k in ((17.2, 62), (18.2, 63), (19.5, 67), (20.25, 65), (21.25, 62)): n("koto", b, 2, k, 88); n("piano", b, 2, k - 12, 56)
    # 抜いた瞬間に、曲が始まります
    for i in range(6): n("koto", 24.25 + i / 8, .3, (62, 65, 67, 69, 72, 74)[i] , 64 + 8 * i)
    groove(25, 45, 1.2, True, 0); groove(45, 47, 1., False, 6)
    for i, k in enumerate((50, 57, 62, 65, 69, 74)): n("koto", 47 + i * .03, 3, k, 104)
    # 一 どんな話か: 静かに
    line("koto", [(49, 2, 74), (50, 2, 70), (51, 2, 69), (52, 3, 63)], 78); calm(54, 70, ["Gm", "Bb", "Dm", "A"], 1, 76); line("shaku", [(54.5, 1.5, 74), (56, 1, 75), (57, 1.8, 74), (59, 1, 70), (60, 1, 69), (61, 2.4, 67), (64, 1, 69), (65, 2.5, 70), (68, 2.6, 74)], 88)
    # 二 どうやるか: 三味線で歩きます
    groove(71, 87, .8, False, 0); line("shaku", [(71, 1.5, 74), (72.5, .5, 77), (73, 2, 79), (75, 1, 77)], 84)
    for i, b in enumerate(P.SIX): n("koto", b, 2, (62, 65, 67, 69, 72, 74)[i], 104); n("koto", b + .03, 2, (50, 53, 55, 57, 60, 62)[i], 90); n("bass", b, 1.5, (38, 41, 43, 45, 48, 50)[i] - 0, 74); [n("sham", b + q / 4, .2, 50 + (0, 12, 7, 12, 0, 12)[q], 56 + 6 * i) for q in range(6)]
    # 三 同じ 1 節を、場所ごとに違う楽器で鳴らします
    motif = [(0, .5, 74), (.5, .5, 77), (1, .5, 81), (1.5, 1.4, 86)]
    line("koto", [(b + 101.5, d, k) for b, d, k in motif], 88)
    for b0, p, g in ((104, "shaku", 104), (107, "sham", 112), (110, "koto", 112), (113, "mar", 118)):
        line(p, [(b0 + b, d, k - (12 if p == "sham" else 0)) for b, d, k in motif], g); r = {104: 50, 107: 46, 110: 41, 113: 48}[b0]
        for q in range(12): n("koto2", b0 + q / 4, .4, r + (12, 24, 19, 24, 28 if r != 50 else 27, 24, 19, 24, 12, 24, 19, 24)[q], 70)
        for o in (0, 1.5, 2.5): n("bass", b0 + o, .5, r - 12, 92)
        for x in (12, 19, 24): n("str", b0, 2.9, r + x, 58)
    line("shaku", [(116.5, 1.4, 69), (118, 1.8, 63)], 74); n("bass", 116, 3.8, 38, 64)
    groove(120, 136, 1.2, True, 0)
    for i, f in enumerate(P.ORDER): n("glock", P.WISH[f], 1, (74, 77, 79, 81, 84, 86, 89, 91, 93, 96, 98, 101, 103)[i], 70)
    # 結び
    calm(136, 142, ["Bb", "C"], 1, 78); line("shaku", [(136.5, 1.5, 77), (138, 1, 79), (139, 2.6, 81)], 86)
    for i, k in enumerate((38, 50, 57, 62, 65, 69, 74, 77)): n("koto", 142 + i * .05, 5, k, 100)
    for x in (50, 57, 62, 65): n("str", 142, 9, x, 62); n("choir", 142, 9, x + 12, 50)
    n("bass", 142, 8, 38, 84); line("shaku", [(143, 1, 74), (144, 1, 77), (145, 2.5, 81), (148, 1, 79), (149, 2, 74)], 90); line("koto", [(143.5, 1, 86), (144.5, 1, 89), (145.5, 2, 93), (148.5, 1, 86)], 74)

def tsuzumi(): t = tt(.6); f = 210 + 190 * np.minimum(1, t * 9) ; return st(np.tanh(1.6 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 11) + .5 * band(rng.standard_normal(len(t)), 700, 3500) * np.exp(-t * 120)))
def inhale(s=1.1): x = sweep(noise(s), 500, 3200, .8); u = np.linspace(0, 1, len(x)); return x / np.abs(x).max() * (np.sin(np.pi * u ** 1.5) ** 1.2)[:, None]
def heart(): t = tt(.5); f = lambda t0, g: g * np.sin(2 * np.pi * 52 * np.maximum(0, t - t0)) * np.exp(-np.maximum(0, t - t0) * 22) * (t > t0); return st(f(0, 1) + f(.17, .7))
def swell(up=True, big=1.):
    """先が膨らむ音です。低いゴムのきしみに、湿った音を足します。"""
    t = tt(.42); u = t / .42; f = 95 * (1 + (.9 * u if up else .9 * (1 - u))) / big; x = np.sin(2 * np.pi * np.cumsum(f) / SR + 1.8 * np.sin(2 * np.pi * 23 * t) * u) * np.sin(np.pi * u) ** .6; w = band(rng.standard_normal(len(t)), 400, 2400) * np.sin(np.pi * u) ** 2 * (.5 + .5 * np.sin(2 * np.pi * 31 * t)); return st(x * .8 + w * .5)
def water(): x = sweep(noise(.9), 3500, 500, .9); u = np.linspace(0, 1, len(x)); return x / np.abs(x).max() * (np.minimum(1, u * 30) * (1 - u) ** 2)[:, None]

def hits():
    X, W, D, V = (np.zeros((N, 2), np.float32) for _ in range(4)); tk = taiko(); kt = hit(62); ksh = hit(63); lo = hit(64); wd = clack(1250); ok = load(ROOT + "/Assets/Audio/Effects/RequestFulfilledSound.ogg", True); ng = load(ROOT + "/Assets/Audio/Effects/WrongFoodSound.wav", True); sh_ = hit(70); at_ = lambda f: load(os.path.join(HERE, "broken", f + ".wav"), True)
    def beat(b0, b1, g=1.):
        for i in range(int((b1 - b0) * 4 + .01)):
            b = b0 + i / 4; q = i % 16
            if q in (0, 6, 10): put(D, tk, b, (.95 if q == 0 else .6) * g)
            if q in (4, 12): put(D, wd, b, .34 * g, .2); put(D, ksh, b, .50 * g, -.2)
            if q in (3, 7, 9, 14, 15): put(D, kt, b, (.30 if q != 15 else .42) * g, .35 * (-1) ** i)
            if i % 2 == 0 or g > .95: put(D, sh_, b, (.17 if i % 4 == 2 else .09) * g, .4)
    beat(4, 9.5, .7); beat(25, 47, 1.); beat(71, 87, .55); beat(104, 116, .7); beat(120, 136, 1.)
    for i in range(8): put(D, kt, 46 + i / 8, .2 + .06 * i)
    for b in (1, 2, 3): put(D, tk, b, .5)
    # 膨らみと心音
    for b, g in ((.5, .9), (1.5, 1.05), (2.25, 1.2), (3, 1.4)): put(X, swell(True, g), b - .1, .75)
    for b in (20.25, 21.25): put(X, swell(False), b - .1, .65)
    for b in P.SIX[1:]: put(X, swell(True, 1.), b - .1, .6)
    put(X, swell(), 101.4, .6); [put(X, swell(i < 1), 117 + i - .1, .5) for i in range(3)]
    for b in [*np.arange(0, 4), *np.arange(17, 25), *np.arange(87, 99), *np.arange(116, 120)]: put(X, heart(), b, .55)
    # 決める・抜く
    for b, p in ((5.4, 6.), (23.3, 25.), (97.3, 99.)): put(X, clack(1900), b, .4); put(X, inhale((p - b - .15) * S), b + .1, .45)
    for b in (6., 25., 99.): put(W, tsuzumi(), b, .95); put(X, whoosh(.5, 5000, 400, False), b, .4)
    for b in (99.22, 99.44): put(W, tsuzumi(), b, .6)
    # 失敗: ゲームの音を使います。曲はここで止まります
    put(X, whoosh(.5), 8.7, .35); put(X, ng, 9.5, .6); put(X, at_("WrongFoodBurn"), 9.5, .85); put(X, at_("WishPlaqueBreak"), 12.4, 1.); put(X, boom(1.8, 45), 12.4, .55); put(X, at_("VillagerCollapse"), 13.6, .8); put(X, wd, 13.95, .5); put(X, wd, 14.05, .4)
    for b in (25, 43, 120, 142): put(X, boom(2.6), b, .75); put(D, hit(49), b, .22)
    # 恵み
    for b in P.HIT.values(): put(X, ok, b, .40); put(W, tk, b, .7); put(W, chime([1174.7, 1396.9, 1760, 2349.3]), b, .13); put(X, whoosh(.45, 400, 5000), b - .9, .28)
    put(X, water(), 34.5, .5); put(X, water(), 110 + P.SAME_HIT, .5)
    for b in (32.5, 36, 39.5): put(W, tk, b, .8); put(X, whoosh(.25), b - .3, .3)
    # 幕開けの拍子木: ゲームの本編の始まりと同じく、だんだん詰めて打ちます
    for b, g in ((47, .7), (47.4, .7), (47.7, .8), (48, 1.), (70.4, .6), (71, .9), (100.4, .6), (101, .9)): put(W, clack(1350), b, .75 * g); put(W, clack(1010), b + .01, .5 * g)
    put(W, bell(2349, 1.8), 52, .16); put(W, bell(3136, 1.4), 52.22, .07); put(W, bell(2349, 2), 65, .10); put(W, tk, 67.2, .9); put(X, boom(2.4), 67.2, .4)
    r = np.random.default_rng(5); [put(W, clack(r.uniform(1500, 2300)), 61 + r.random() * 4, .07, r.uniform(-.7, .7)) for _ in range(34)]; put(X, sweep(noise(2.6), 300, 900, 1.) * np.sin(np.pi * np.linspace(0, 1, int(2.6 * SR)))[:, None] / 6, 61, .5)
    put(X, whoosh(.4, 800, 8000), 81.8, .45); put(X, crunch(3, .5), 82.5, .5); put(W, bell(1568, 1.4), 82.5, .2); put(W, kt, 82.5, .7)
    for b in (104, 107, 110, 113): put(X, whoosh(.4), b - .3, .34); put(W, tk, b, .7); h = b + P.SAME_HIT; put(X, ok, h, .40); put(W, chime([1174.7, 1396.9, 1760, 2349.3]), h, .13); put(W, tsuzumi(), b + .1, .6)
    put(X, sweep(noise(1.1), 250, 1200, 1.) * np.sin(np.pi * np.linspace(0, 1, int(1.1 * SR)))[:, None] / 5, 120.1, .5)   # 障子
    for i, f in enumerate(P.ORDER): put(W, kt, P.WISH[f], .5, .5 * (-1) ** i); put(X, ok, P.WISH[f], .14)
    put(W, bell(1174.7, 3), 136, .12); put(W, bell(2349, 2), 139.2, .08); put(W, tk, 142, 1.); put(W, tk, 146, .4); put(W, clack(1350), 142, .6)
    put(X, swell(True, 1.1), 150.1, .7); put(X, chomp(), 151, .85); put(W, tk, 151, .9); put(X, crunch(9, .8), 151.05, .4)
    for f, b in (("Tutorial2_Find", 17.3), ("Back_Apple", 30.35), ("Back_Fish", 34.8), ("Back_Pumpkin", 38.3), ("Back_Cow", 41.8), ("Prologue_Introduce", 76.1), ("Tutorial2_HintPierce", 81.35), ("Common_BringToMouth", 84.7), ("Tutorial1_Feel", 88.), ("Tutorial1_Button", 94.4), ("Tutorial1_FirstBlessing", 99.3), ("Back_Apple", 105.7), ("Back_Carrot", 108.7), ("Back_Fish", 111.7), ("Back_Pig", 114.7), ("Tutorial4_Awaits", 145.2)):
        x = load(VO + f + ".mp3", True); e = np.abs(x).max(1); x = x[:np.nonzero(e > .01)[0][-1]]; put(V, x / (np.sqrt(np.mean(x[np.abs(x).max(1) > .05] ** 2)) + 1e-6) * .16, b, 1.)
    return X, W, D, V

def main(out):
    write()
    with ThreadPoolExecutor(2) as ex: st_ = dict(zip(notes, ex.map(M.midi, notes)))
    X, W, D, V = hits(); fx = lambda x, *p: Pedalboard(list(p))(x.T.astype(np.float32), SR).T; nr = lambda x, db: x * (10 ** (db / 20) / (np.sqrt(np.mean(x[np.abs(x).max(1) > .002] ** 2)) + 1e-6)); tb = np.arange(N) / SR / S
    lv = dict(koto=-20, koto2=-24.5, sham=-23.5, shaku=-21, bass=-21.5, str=-27, piano=-25, glock=-31, choir=-30, mar=-21); room = dict(shaku=.32, koto=.24, koto2=.16, str=.3, choir=.4, glock=.3, piano=.35, mar=.2); pn = dict(koto2=.3, sham=-.3, mar=.1, glock=.35)
    mus = sum(nr(fx(v, HighpassFilter(34 if k == "bass" else 150), *([PeakFilter(2600, 3, .9)] if k == "sham" else []), Reverb(.72, .5, room.get(k, .06), .92)), lv[k]) * np.array([min(1, 1 - pn.get(k, 0)), min(1, 1 + pn.get(k, 0))]) for k, v in st_.items())
    lift = np.interp(tb, [0, 24.9, 25, 47, 48, 70, 71, 100, 104, 119.9, 120, 136, 137, 152], [.9, .9, 1.12, 1.12, .95, .95, .85, .85, 1., .9, 1.18, 1.18, .95, .95]); dr = fx(D, Compressor(-14, 3, 5, 80), Reverb(.45, .5, .14, .95)) * .52
    y = (mus + dr) * lift[:, None]
    # 失敗した瞬間に、曲が止まります
    i0, m = at(9.5), int(.45 * SR); src = y[i0:i0 + m].copy(); ph = np.cumsum(np.linspace(1, 0, m) ** 1.3).astype(int).clip(0, m - 1); y[i0:i0 + m] = src[ph] * np.linspace(1, 0, m)[:, None]; y[i0 + m:at(13.9)] = 0
    g = np.ones(N); g[at(24.75):at(25) - 60] = .0; g = np.convolve(g, np.ones(400) / 400, "same"); y *= g[:, None]
    vo = fx(V, HighpassFilter(150), PeakFilter(3500, 2.5, .8), Compressor(-20, 3, 3, 90), Reverb(.4, .5, .12, .95)); env = np.convolve(np.abs(vo).max(1), np.ones(6000) / 6000, "same"); y *= (1 - .62 * np.clip(env * 14, 0, 1))[:, None]
    y = y + fx(X, HighpassFilter(30), Compressor(-14, 3, 3, 90), Reverb(.4, .5, .10, .95)) * .42 + fx(W, Reverb(.72, .5, .26, .95)) * .42 + vo * 2.5
    # 口の中では、外の音がこもります
    lo = fx(y - vo, LowpassFilter(800), LowpassFilter(1100)); q = np.interp(tb, [0, .2, 3.8, 4.1, 19.4, 19.7, 24.7, 24.95, 87, 87.5, 98.7, 98.95, 116, 116.3, 119.7, 120], [.8, .65, .45, 0, 0, .6, .6, 0, 0, .35, .35, 0, 0, .7, .7, 0])[:, None]; y = y * (1 - q) + (lo + vo) * q
    y = fx(y, HighpassFilter(28), Compressor(-12, 2, 15, 140), HighShelfFilter(7500, 2)); e = np.ones(N); m = int(1.6 * SR); e[-m:] = np.linspace(1, 0, m) ** 1.5; y *= e[:, None]
    I = float(subprocess.run(["ffmpeg", "-hide_banner", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-af", "ebur128=framelog=quiet", "-f", "null", "-"], input=y.astype(np.float32).tobytes(), capture_output=True).stderr.decode().split("I:")[-1].split("LUFS")[0]); y *= 10 ** ((-14 - I) / 20); y = fx(y, Limiter(-1.5, 80)); sf.write(out, y.astype(np.float32), SR, subtype="FLOAT")
    print("LUFS", I, "peak", np.abs(y).max(), "len", N / SR); ls = lambda z, a: "%.0f" % (20 * np.log10(np.sqrt(np.mean(z[at(a):at(a + 4)] ** 2)) + 1e-6))
    for a in range(0, 152, 4): print(a, ls(y, a), "voice", ls(vo, a), end=" | ")
if __name__ == "__main__": main(sys.argv[1])
