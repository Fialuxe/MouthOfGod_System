"""仕上げです。色・ぶれ・霞・文字・印を重ね、題を描き、動画に書き出します。

使い方: python finish.py <コマの場所> <書き出し先.mp4> [--beats 始まり:終わり] [--part i/n]
        python finish.py <コマの場所> --still 拍,拍 <一覧.png>
文字の書体は、環境変数 TEASER_FONTS の場所から読みます。
"""
import plan as P
import comp as C
from comp import *
S, F = P.SPB, P.F
BRUSH = "YujiSyuku-Regular.ttf"; PAPER = (250, 241, 220)
D = None

# ---------- コマを読む ----------
_im = {}
def load(cut, f):
    k = (cut, f)
    if k not in _im:
        if len(_im) > 24: _im.pop(next(iter(_im)))
        p = f"{D}/{cut}/{f:05d}.png"
        if not os.path.exists(p):
            fs = sorted(int(x[:5]) for x in os.listdir(f"{D}/{cut}")) if os.path.isdir(f"{D}/{cut}") else []
            if not fs: return np.full((H, W, 4), .25, np.float32)
            p = f"{D}/{cut}/{min(fs, key=lambda g: abs(g - f)):05d}.png"
        im = cv2.imread(p, cv2.IMREAD_UNCHANGED).astype(np.float32) / 255; im = cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA if im.shape[2] == 4 else cv2.COLOR_BGR2RGBA)
        if im.shape[:2] != (H, W): im = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC); b = cv2.GaussianBlur(im, (0, 0), 1.3); im[..., :3] += (im - b)[..., :3] * .45
        _im[k] = np.clip(im, 0, 1)
    return _im[k]
DIS = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); yg, xg = np.mgrid[0:H, 0:W].astype(np.float32)
def flow(a, b):
    q = lambda x: cv2.resize(cv2.cvtColor((x[..., :3] * 255).astype(np.uint8), cv2.COLOR_RGB2GRAY), (W // 3, H // 3), interpolation=cv2.INTER_AREA)
    return cv2.resize(cv2.GaussianBlur(DIS.calc(q(a), q(b), None), (0, 0), 2), (W, H)) * 3
def warp(im, fl, t): return cv2.remap(im, (xg - fl[..., 0] * t).astype(np.float32), (yg - fl[..., 1] * t).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
def get(c, f):
    """描いた間隔が 2 の所は、前後のコマの動きから、間のコマを作ります。"""
    i = f - P.frames(c)[0]
    if c[4] == 1 or i % 2 == 0 or f + 1 not in P.frames(c): return load(c[2], f - (i % 2 if c[4] == 2 else 0))
    a, b = load(c[2], f - 1), load(c[2], f + 1); fl = flow(a, b); bk = flow(b, a); return .5 * warp(a, fl, .5) + .5 * warp(b, bk, .5)
def board(x):
    """絵馬の板だけを、生成りの色に戻します。暖かい照明で、板がだいだい色に寄るためです。"""
    r = np.maximum(x[..., 0], 1e-3); g, b = x[..., 1] / r, x[..., 2] / r; st = lambda v: np.clip(v, 0, 1) ** 2 * (3 - 2 * np.clip(v, 0, 1))
    w = st((.20 - b) / .10) * st((g - .28) / .08) * st((r - .06) / .10); w = cv2.GaussianBlur(w.astype(np.float32), (0, 0), 1.2)[..., None]
    return (x * (1 - w) + r[..., None] * np.array([1.16, 1.02, .82], np.float32) * w).astype(np.float32)

def moved(c, f, im):
    if c[2] == "scrolls": return im   # 掛け軸の文字が二重に見えるので、ぶれを付けません
    r = P.frames(c); st = c[4]; g = f + st if f + st in r else f - st
    if g not in r: return im
    fl = flow(im, get(c, g)) * (1 if g > f else -1) / st * .5; m = np.hypot(fl[..., 0], fl[..., 1])
    if np.percentile(m, 98) < 2: return im
    fl *= np.minimum(1, 60 / np.maximum(m, 1e-3))[..., None]; return sum(warp(im, fl, t) for t in (-.5, -.375, -.25, -.125, 0., .125, .25, .375, .5)) / 9

# ---------- 文字と印 ----------
def say(x, s, b, b0, b1, y=905, z=84, col=PAPER, cx=W / 2, fn=MINCHO, track=2, sh=.85, rise=18):
    """1 行の文です。下から静かに出て、静かに消えます。"""
    if not b0 <= b < b1: return
    a = (b - b0) * S; e = expo(a / .5); op = smooth(a / .22) * smooth((b1 - b) * S / .18); L = text(s, fn, z, col, track); k = min(1, W * .9 / L.shape[1])
    if sh and z >= 80:  # 明るい場面でも読めるように、文の後ろを横長に暗くします
        h0, h1 = max(0, int(y - 190)), min(H, int(y + 190)); w = L.shape[1] * k * .62 + 160; x[h0:h1] *= 1 - .42 * op * np.exp(-((yg[h0:h1] - y) / 85) ** 2 - np.abs((xg[h0:h1] - cx) / w) ** 4)[..., None]
    if sh: shadow(x, L, cx, y + rise * (1 - e), k, 0, sh * op, r=10, dy=3); shadow(x, L, cx, y + rise * (1 - e), k, 0, sh * .6 * op, r=34, dy=0)
    stamp(x, L, cx, y + rise * (1 - e), k, 0, op)
def brush(x, s, b, b0, b1, cx, cy, z=420, col=PAPER, op=.95):
    """筆の字です。左上から右下へ、墨がのるように出ます。"""
    if not b0 <= b < b1: return
    a = (b - b0) * S; k = ("br", s, z, col)
    if k not in C._txt:
        f = font(BRUSH, z); h = int(z * 1.12); im = Image.new("RGBA", (int(z * 1.4), h * len(s) + z // 3), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        for i, ch in enumerate(s): d.text((im.width / 2, h * (i + .5) + z // 6), ch, font=f, fill=col + (255,), anchor="mm")
        L = premul(im); r = np.random.default_rng(len(s)); g = cv2.resize(r.random((L.shape[0] // 5, L.shape[1] // 22)).astype(np.float32), (L.shape[1], L.shape[0])); C._txt[k] = L * np.clip(.80 + .5 * g, 0, 1)[..., None]
    L = C._txt[k]; h, w = L.shape[:2]; yy_, xx_ = np.mgrid[0:h, 0:w]; u = (xx_ / w * .35 + yy_ / h * .65); m = np.clip((a / .55 * 1.25 - u) * 7, 0, 1).astype(np.float32)[..., None]; o = op * smooth((b1 - b) * S / .2)
    L2 = L * m; g = np.zeros_like(L2); g[..., 3] = cv2.GaussianBlur(L2[..., 3], (0, 0), 16); stamp(x, g, cx, cy, 1, 0, .55 * o); stamp(x, L2, cx, cy, 1, 0, o)
def seal(x, ch, b, b0, dur=1.3, cx=W * .86, cy=H * .24, z=210, rot=-6):
    """朱の印です。願いがかなった所だけに押します。"""
    if not b0 <= b < b0 + dur: return
    k = ("seal", ch, z)
    if k not in C._txt:
        im = Image.new("RGBA", (z, z), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle((4, 4, z - 4, z - 4), z // 9, fill=VERM + (255,)); d.rounded_rectangle((15, 15, z - 15, z - 15), z // 12, outline=PAPER + (255,), width=5); d.text((z / 2, z / 2 - 2), ch, font=font(BRUSH, int(z * .68)), fill=PAPER + (255,), anchor="mm"); r = np.random.default_rng(4); g = cv2.resize(r.random((z // 5, z // 5)).astype(np.float32), (z, z)); C._txt[k] = premul(im) * np.clip(.62 + g * 1.2, 0, 1)[..., None]
    a = (b - b0) * S; k_ = 1 + .9 * (1 - expo(a / .13)); o = clamp(a / .05) * smooth((b0 + dur - b) * S / .15); L = C._txt[k]; shadow(x, L, cx, cy, k_, rot, .5 * o, r=14); stamp(x, L, cx, cy, k_, rot, o)
def step(x, ch, en, b, b0, b1):
    """やり方の札です。左に筆の字、下に英語を置きます。"""
    brush(x, ch, b, b0, b1, W * .115, H * .36, 330); say(x, en, b, b0 + .2, b1, H * .60, 58, cx=W * .115, track=3)
def chapter(x, b):
    for no, en, b0, b1 in (("一", "The story", 48.6, 70.9), ("二", "How to play", 71.6, 100.9), ("三", "Why it is new", 101.6, 135.4)):
        if b0 <= b < b1:
            o = smooth((b - b0) * S / .4) * smooth((b1 - b) * S / .3); k = ("ch", no)
            if k not in C._txt: im = Image.new("RGBA", (72, 72), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle((2, 2, 70, 70), 9, fill=VERM + (255,)); d.text((36, 35), no, font=font(MINCHO, 50), fill=PAPER + (255,), anchor="mm"); C._txt[k] = premul(im)
            stamp(x, C._txt[k], 96, 86, 1, 0, o); L = text(en, MINCHO, 44, PAPER, 1); X = 146 + L.shape[1] / 2; shadow(x, L, X, 86, 1, 0, .8 * o, r=9, dy=2); stamp(x, L, X, 86, 1, 0, o)

# ---------- 霞と光 ----------
def mist(x, b, at, half=.8):
    """絵巻のすやり霞です。横長の雲の帯が閉じ、場面を替えて開きます。ゲームでも、場面の切れ目を霞で隠します。"""
    t = (b - at) / half
    if abs(t) >= 1: return x
    k = smooth(1 - abs(t)) * 1.12; L = np.zeros((H // 2, W // 2), np.float32); r = random.Random(int(at)); n = 9
    for i in range(n):
        y = int((i + .5) / n * H / 2); h = int(H / 2 / n * .78); side = 1 if i % 2 else -1; e = clamp(k * 1.35 - r.uniform(0, .35)); w = int(W / 2 * 1.12 * e)
        if w <= h: continue
        x0, x1 = (-h * 2, w) if side < 0 else (W // 2 - w, W // 2 + h * 2); cv2.line(L, (x0, y), (x1 - h if side < 0 else x1, y), 1., 2 * h, cv2.LINE_AA) if side < 0 else cv2.line(L, (x0 + h, y), (x1, y), 1., 2 * h, cv2.LINE_AA)
    s = cv2.resize(cv2.GaussianBlur(L, (0, 0), 1.2), (W, H)); edge = np.clip(cv2.GaussianBlur(s, (0, 0), 16) - .0, 0, 1); sh = (cv2.GaussianBlur(s, (0, 0), 20) * (1 - s))[..., None] * .30; col = np.array([.985, .955, .885], np.float32) - (1 - edge)[..., None] * np.array([.05, .10, .20], np.float32); x = x * (1 - sh); return x * (1 - s[..., None]) + col * s[..., None]
def gather(x, b, b0, b1, cx, cy, n=150):
    """決定すると、金色の光の粒が口へ集まります。"""
    if not b0 <= b < b1: return x
    t = (b - b0) / (b1 - b0); L = np.zeros((H // 2, W // 2, 3), np.float32); r = random.Random(3)
    for _ in range(n):
        d = r.random() * .7; g = (t - d) / .3; a0 = r.uniform(0, 6.283); R = r.uniform(200, 480)
        if 0 < g < 1: e = 1 - g ** 1.7; p = (int(cx / 2 + math.cos(a0 + g) * R * e), int(cy / 2 + math.sin(a0 + g) * R * e * .8)); cv2.circle(L, p, max(1, int(r.uniform(1, 4) * (.5 + e))), tuple(np.array((1., .80, .36)) * min(1, g * 5)), -1, cv2.LINE_AA)
    c = np.exp(-(((xg[::2, ::2] - cx) / 90) ** 2 + ((yg[::2, ::2] - cy) / 70) ** 2))[..., None] * np.array([1, .74, .3], np.float32) * t ** 2 * .9; return 1 - (1 - x) * (1 - np.clip(cv2.resize(L + cv2.GaussianBlur(L, (0, 0), 6) * 2.2 + c, (W, H)), 0, 1))
_nz = None
def steam(x, t, cx, cy, k):
    global _nz
    if _nz is None: r = np.random.default_rng(8); _nz = sum(cv2.resize(r.random((64 * 2 ** i, 32 * 2 ** i)).astype(np.float32), (512, 1024), interpolation=cv2.INTER_CUBIC) / 2 ** i for i in range(4)) / 1.875
    h, w = H // 2, W // 2; u = xg[::2, ::2]; v = yg[::2, ::2]; up = np.clip((cy - v) / 620, 0, 1); wob = 50 * np.sin(v / 120 + t * 1.3) * up; m1 = cv2.remap(_nz, ((u + wob) * .28 + 60) % 511, (v * .34 + t * 95) % 1023, cv2.INTER_LINEAR); m2 = cv2.remap(_nz, ((u - wob) * .16 + 200) % 511, (v * .2 + t * 60 + 400) % 1023, cv2.INTER_LINEAR)
    a = np.clip((m1 * m2 - .20) * 5.5, 0, 1) * np.exp(-((u - cx - wob) / (150 + 200 * up)) ** 2) * np.clip(up * 7, 0, 1) * (1 - up) ** 1.2 * k; a = cv2.resize(cv2.GaussianBlur(a, (0, 0), 4), (W, H))[..., None]; return x * (1 - a) + a * np.array([1, .97, .92], np.float32)
def motes(x, t, k, col=(1, .9, .7), up=0., n=60, seed=2):
    r = random.Random(seed); L = np.zeros((H // 2, W // 2, 3), np.float32)
    for i in range(n):
        px = (r.random() * W / 2 + t * r.uniform(-9, 9) + 8 * math.sin(t * r.uniform(.5, 2) + i)) % (W / 2); py = (r.random() * H / 2 - t * (r.uniform(2, 8) + up * r.uniform(40, 130))) % (H / 2); cv2.circle(L, (int(px), int(py)), r.choice((1, 1, 1, 2)), tuple(np.array(col) * r.uniform(.2, 1) * k), -1, cv2.LINE_AA)
    return 1 - (1 - x) * (1 - np.clip(cv2.resize(cv2.GaussianBlur(L, (0, 0), .8) * 1.5 + cv2.GaussianBlur(L, (0, 0), 5) * 2, (W, H)), 0, 1))

def inset(x, b, b0):
    """同じ膨らみを、丸い窓で見せ続けます。"""
    a = (b - b0) * S; f = P.frames(next(c for c in P.CUTS if c[2] == "same"))[0] + 24 + int((b * F) % 20) // 2 * 2; im = load("same", f)[90:990, 420:1320, :3]; z = 270; im = cv2.resize(im, (z, z), interpolation=cv2.INTER_AREA); yy_, xx_ = np.mgrid[0:z, 0:z]; r = np.hypot(yy_ - z / 2, xx_ - z / 2); m = np.clip(z / 2 - 6 - r, 0, 1)[..., None].astype(np.float32); ring = np.clip(z / 2 - r, 0, 1)[..., None].astype(np.float32); L = np.zeros((z, z, 4), np.float32); L[..., :3] = grade(im, 1.1, 1.1) * m + (ring - m).clip(0) * np.array(PAPER, np.float32) / 255; L[..., 3:] = ring; stamp(x, L, W * .115, H * .78, 1, 0, 1)

# ---------- 題 ----------
def sun(bite=0., r=330):
    k = ("sun", round(bite, 2))
    if k not in C._txt:
        q = 2; z = int(r * 2.2) * q; c = z / 2; im = Image.new("L", (z, z), 0); d = ImageDraw.Draw(im); d.ellipse((c - r * q, c - r * q, c + r * q, c + r * q), fill=255)
        if bite > 0:  # 歯の形に、かじり取ります
            for i in range(6): a = math.radians(-78 + i * 17); R = r * q * (1.42 - .46 * bite); ox, oy = c + r * q * 1.12 * math.cos(math.radians(-35)), c + r * q * 1.12 * math.sin(math.radians(-35)); g = math.radians(145 - 62 + i * 25); w = r * q * .155; px, py = ox + math.cos(g) * r * q * .40 * bite, oy + math.sin(g) * r * q * .40 * bite; d.ellipse((px - w, py - w, px + w, py + w), fill=0)
            d.ellipse((ox - r * q * .42 * bite, oy - r * q * .42 * bite, ox + r * q * .42 * bite, oy + r * q * .42 * bite), fill=0)
        a = np.asarray(im.resize((z // q, z // q), Image.LANCZOS), np.float32) / 255; g = np.random.default_rng(1); tx = cv2.resize(g.random((z // 8, z // 40)).astype(np.float32), (z // q, z // q)); L = np.zeros(a.shape + (4,), np.float32); L[..., 3] = a * np.clip(.90 + .2 * tx, 0, 1); L[..., :3] = L[..., 3:] * np.array(VERM, np.float32) / 255; C._txt[k] = L
    return C._txt[k]
def petals(x, t, n=22, seed=4, k=1.):
    r = random.Random(seed)
    for i in range(n): v = r.uniform(60, 150); front = i % 5 == 0; stamp(x, petal2d(i), (r.uniform(0, W) + t * r.uniform(20, 70) + 40 * math.sin(t * r.uniform(.6, 1.4) + i)) % (W + 200) - 100, (r.uniform(0, H) + t * v) % (H + 260) - 130, (.46 if front else .20) * r.uniform(.8, 1.2), t * r.uniform(-60, 60) + i * 40, .95 * k, kx=.3 * (.35 + .65 * abs(math.cos(t * 1.6 + i))))
def title(b):
    x = paper(); t = (b - 142) * S; hit_ = math.exp(-max(0, b - 151) * S * 9) * (b >= 151); e = expo(t / .6); sx, sy = W * .765, H * .46
    stamp(x, sun(1. if b >= 151 else 0.), sx, sy, (.9 + .1 * e) * (1 + .05 * hit_), 0, smooth(t / .25)); brush(x, "神の口", b, 142.4, 999, sx - 12, sy + 6, 178, PAPER, 1.)
    if b < 151 and b >= 149.4: pass
    cx = W * .335
    for i, (s, y, z) in enumerate((("Mouth", 330, 236), ("of God", 560, 236))): a = t - .15 * i - .1; stamp(x, text(s, MINCHO, z, INK, 0), cx, y + 26 * (1 - expo(a / .6)), 1, 0, smooth(a / .35))
    a = (b - 144.3) * S; stamp(x, text("A VR game you play with your mouth.", MINCHO, 54, INK, 1), cx, 742 + 16 * (1 - expo(a / .5)), 1, 0, smooth(a / .4)); a = (b - 144.9) * S; stamp(x, text("BETA", MINCHO, 40, VERM, 10), cx, 822, 1, 0, smooth(a / .4)); petals(x, t + 3, k=smooth(t / 1.))
    C.caption(x, "Now you are a true god. The village awaits you.", b, 145.2, 149.9, 985)
    if b >= 150.1: say(x, "Open wide.", b, 150.1, 999, 960, 92, VERM, sh=0)
    if hit_: x = np.ascontiguousarray(punch(x, 1 + .018 * hit_, math.sin(b * 60) * 9 * hit_, math.cos(b * 71) * 9 * hit_))
    r = np.random.default_rng(6); u = (b - 151) * S
    if 0 < u < 1.4:
        for i in range(26): a = r.uniform(-1.7, .4); v = r.uniform(180, 760); p = (int(sx + 250 + math.cos(a) * v * u), int(sy - 190 + math.sin(a) * v * u + 900 * u * u)); cv2.circle(x, p, int(r.uniform(3, 12)), tuple(float(q) / 255 for q in VERM), -1, cv2.LINE_AA)
    return x * smooth((P.TOTAL / P.FPS - b * S) / .7)

# ---------- 1 コマ ----------
SAD = dict(burn=.55, fall=1., hush=1., wish=.85, split=.4)
PLACE = dict(at_mount=("山", "Mountain", "an apple."), at_village=("村", "Village", "a carrot."), at_sea=("海", "Sea", "a fish."), at_grass=("草", "Grassland", "a pig."))
NUM = "壱弐参肆伍陸"
def frame(f):
    b = P.beat(f) + 1e-6; c = P.cut_at(f); n = c[2]; t = b - c[0]
    if n == "title": return np.ascontiguousarray(mist(title(b), b, 142).astype(np.float32))
    im = get(c, f); im = moved(c, f, im) if c[3] != "comp" else im; x = np.ascontiguousarray(im[..., :3]).copy()
    if n in ("split", "emakake"): x = board(x)
    if n in SAD: q = SAD[n] * (smooth((b - P.WRONG) * S / .5) * .9 + .1 if n == "burn" else 1); x = grade(x, 1.1 - .62 * q, 1.12, (1 - .10 * q, 1 - .06 * q, 1 + .02 * q)); x = x * (1 - .16 * q)
    elif c[3] == "live": x = grade(x, 1.06, 1.10, (1.02, 1, .98))
    elif n == "seasons": q = 1 - smooth((t - 2) / 7); x = grade(x, 1.14 - .55 * q, 1.1, (1 - .06 * q, 1 - .03 * q, 1))
    else: x = grade(x, 1.12, 1.08, (1.03, 1.0, .97))
    if n in ("shade_fish", "shade_pumpkin", "shade_cow"): x = x * 1.12
    hits = [v for v in [*P.HIT.values(), P.WRONG, 6., 25., 99., 82.5, 12.4, *[c[0] + P.SAME_HIT] * (n in PLACE)] if 0 <= b - v < 1.5 and v >= c[0] - .01]; h = (b - hits[-1]) * S if hits else 9; q = math.exp(-h * 12)
    if q > .02: x = punch(x, 1 + .035 * q, math.sin(f * 2.4) * 9 * q, math.cos(f * 3.1) * 9 * q)
    x = bloom(np.clip(x, 0, 1), .80, .30)
    if n == "bowl": x = motes(x, t * S, .7 * smooth(t), n=46)
    if n == "wake": x = motes(x, t * S, .25 * smooth(t - 2), n=30)
    if n == "split": x = motes(x, t * S, .9, (1, .45, .12), 1., 70)
    if n in ("burn", "fall") and b > P.WRONG: x = motes(x, t * S, .8 * (1 if n == "burn" else 1 - smooth(t / 2)), (1, .45, .12), 1., 50, 5)
    if n == "feast": x = grade(x, 1.05, 1.0, (1.22, 1.18, 1.12)); x = steam(x, t * S, W * .5, H * .40, .62)
    if n == "press": x = gather(x, b, 23.4, 25, W * .415, H * .545)
    if n == "press2": x = gather(x, b, 97.4, 99, W * .415, H * .545)
    if n == "seasons" and b < 122:  # 障子が開いて、村が見えます
        d = load("doors", f); al = d[..., 3:]; g = grade(d[..., :3], 1.06, 1.08); x = x * (1 - al) + g * al
    x = np.ascontiguousarray(np.clip(x, 0, 1).astype(np.float32)) * VIG; words(x, b, n, t)
    for at, hf in ((48, .75), (71, .75), (101, .7), (136, .8), (142, .7)): x = mist(x, b, at, hf)
    if n == "rise": x = x * smooth(b * S / .35)
    return np.ascontiguousarray(np.clip(x, 0, 1).astype(np.float32))

def words(x, b, n, t):
    CX = W / 2; chapter(x, b)
    # つかみ
    say(x, "Something is growing in your mouth.", b, .5, 3.9); say(x, "What is it?", b, 4.15, 5.95, z=110); say(x, "Pop!", b, 6.05, 7.0, z=150, y=870); say(x, "A chestnut.", b, 7.0, 8, z=100)
    say(x, "But the wish was for an apple.", b, 8.15, 11.9); say(x, "Wrong food.", b, 14.3, 16.9, z=100); brush(x, "誤", b, 14.3, 16.9, W * .84, H * .42, 400, VERM)
    C.caption(x, "Now, find the apple.", b, 17.3, 19.45, 960); say(x, "Smaller…", b, 20.25, 21.2, z=96); say(x, "smaller…", b, 21.25, 22.2, z=84); say(x, "This one.", b, 22.25, 22.98, z=110)
    say(x, "Press the button.", b, 23.2, 24.6, z=92); say(x, "Pull it out!", b, 25.0, 26.95, z=150, y=880)
    for k, s in (("apple", "The apples are back!"), ("fish", "The fish are back!"), ("pumpkin", "The pumpkins are back!"), ("cow", "The cows are back!")): h = P.HIT[k]; C.caption(x, s, b, h + .3, min(h + 2.45, P.cut_at(round(h * F))[1]), 975); seal(x, "叶", b, h + .08, 1.35)
    if n == "crane": brush(x, "神の口", b, 43.3, 46.8, W * .865, H * .47, 200); say(x, "Mouth of God", b, 43.4, 47.2, y=790, z=170, cx=W * .43); say(x, "A VR game you play with your mouth.", b, 44.3, 47.2, y=930, z=62, cx=W * .43)
    # 一 どんな話か
    say(x, "A village has run out of food.", b, 49.2, 53.4); say(x, "The fields are bare. The sea is empty.", b, 54.4, 57.8); say(x, "So they hold up their wishes.", b, 58.3, 60.9); say(x, "Thirteen wishes, for one god.", b, 61.4, 64.8)
    say(x, "That god is you.", b, 67.6, 70.3, z=120); brush(x, "神", b, 67.3, 70.4, W * .85, H * .42, 460, VERM)
    # 二 どうやるか
    say(x, "Your fork swells inside your mouth.", b, 72, 75.8); say(x, "Device: concept image", b, 72, 75.8, y=1030, z=30, sh=.6)
    C.caption(x, "Welcome, our god. I am the village shrine maiden.", b, 76.1, 80.9, 975)
    step(x, "刺", "Pierce", b, 81.2, 83.95); C.caption(x, "Pierce a cloud with your fork.", b, 81.35, 83.95, 975); step(x, "含", "Taste", b, 84.15, 86.95); C.caption(x, "Bring it to your mouth.", b, 84.6, 86.95, 975)
    step(x, "感", "Feel", b, 87.2, 96.95); C.caption(x, "Can you feel it?", b, 88, 90.2, 975); say(x, "Six sizes. Six feels. Always changing.", b, 90.6, 94.1, y=975, z=62); C.caption(x, "When it feels right, press the button.", b, 94.4, 98.4, 975)
    if n == "six":
        i = max(k for k, v in enumerate(P.SIX) if b >= v - 1e-3); o = smooth(t * S / .3) * smooth((97 - b) * S / .2)
        for k in range(6): on = k == i; a = (b - P.SIX[k]) * S; q = .52 + .07 * k; L = text(NUM[k], MINCHO, 84, VERM if on else PAPER, 0); X = W * .945; Y = 210 + k * 108; shadow(x, L, X, Y, 1, 0, .8 * o, r=8, dy=2); stamp(x, L, X, Y, (1.15 + .5 * (1 - expo(a / .2))) if on else .72, 0, o * (1 if on else .55))
    step(x, "決", "Press", b, 97.1, 98.95); step(x, "抜", "Pull", b, 99.05, 100.9); C.caption(x, "Look! A blessing, born from your mouth!", b, 99.3, 100.95, 975)
    # 三 どこが面白いか
    say(x, "Now, one feel…", b, 101.8, 103.9, z=100)
    if n in PLACE:
        kj, en, fd = PLACE[n]; b0 = b - t; inset(x, b, b0); brush(x, kj, b, b0 + .05, b0 + 2.95, W * .875, H * .34, 360); say(x, en, b, b0 + .2, b0 + 2.95, H * .60, 60, cx=W * .875); say(x, fd, b, b0 + P.SAME_HIT + .1, b0 + 2.95, 930, 120, PAPER)
    say(x, "No picture. No answer on screen.", b, 116.3, 118.1, z=80); say(x, "Only your mouth knows.", b, 118.2, 119.95, z=104)
    if n == "seasons" and b >= 122:
        k = sum(b >= v for v in P.WISH.values()); a = (b - list(P.WISH.values())[k - 1]) * S if k else 9; o = smooth((b - 122) * S / .3); L = text(str(k), MINCHO, 190, PAPER, 0); M = text("/ 13 wishes", MINCHO, 56, PAPER, 1); shadow(x, L, W * .83, 190, 1, 0, .8 * o, r=14); stamp(x, L, W * .83, 190, 1 + .22 * (1 - expo(a / .2)), 0, o); shadow(x, M, W * .83, 310, 1, 0, .8 * o, r=10); stamp(x, M, W * .83, 310, 1, 0, o)
    say(x, "Two minutes. Walk around. Feed them all.", b, 122.4, 131.6)
    say(x, "Itadakimasu.", b, 137.6, 141.6, z=120, y=900); brush(x, "いただきます", b, 137.4, 141.6, W * .90, H * .46, 118)

if __name__ == "__main__":
    D = sys.argv[1]
    if "--still" in sys.argv:
        i = sys.argv.index("--still"); fs = [min(P.TOTAL - 1, math.ceil(float(b) * F - 1e-6)) for b in sys.argv[i + 1].split(",")]; k, m = 640, 3; sheet = Image.new("RGB", (m * k, -(-len(fs) // m) * 360))
        for j, f in enumerate(fs): sheet.paste(Image.fromarray(finish(frame(f), f)).resize((k, 360), Image.LANCZOS), (j % m * k, j // m * 360))
        sheet.save(sys.argv[i + 2]); sys.exit()
    out = sys.argv[2]; i, m = map(int, (sys.argv[sys.argv.index("--part") + 1] if "--part" in sys.argv else "0/1").split("/")); r = sys.argv[sys.argv.index("--beats") + 1].split(":") if "--beats" in sys.argv else (0, P.TOTAL / F); fs = np.array_split(np.arange(round(float(r[0]) * F), round(float(r[1]) * F)), m)[i]; cv2.setNumThreads(1 if m > 1 else 0)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(P.FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", out], stdin=subprocess.PIPE)
    for f in fs: p.stdin.write(finish(frame(int(f)), int(f)).tobytes())
    p.stdin.close(); sys.exit(p.wait())
