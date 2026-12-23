"""仕上げです。動きのぶれ・色・光・文字・効果を重ね、題を描き、動画に書き出します。

使い方: python comp.py <3D のコマの場所> <書き出し先.mp4> <音.wav> [--part i/n] [--still 拍,拍 出力先]
"""
import math, os, random, subprocess, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
import timeline as T

W, H, S = T.W, T.H, T.SPB
HERE = os.path.dirname(os.path.abspath(__file__)); FONTS = os.environ.get("TEASER_FONTS", os.path.join(HERE, "fonts"))
MINCHO, MINB, ANTON = "ShipporiMinchoB1-ExtraBold.ttf", "ShipporiMinchoB1-Bold.ttf", "Anton-Regular.ttf"
VERM, INK, CREAM, GOLD, NAVY = (224, 52, 30), (27, 18, 26), (255, 245, 224), (250, 190, 52), (22, 44, 96)
clamp = lambda x, a=0., b=1.: max(a, min(b, x))
smooth = lambda t: (lambda t: t * t * (3 - 2 * t))(clamp(t))
expo = lambda t: 1. if t >= 1 else 1 - 2 ** (-10 * max(0, t))
def back(t, s=1.9): t = clamp(t) - 1; return 1 + (s + 1) * t ** 3 + s * t * t
_f, _txt = {}, {}
def font(n, z): return _f.setdefault((n, z), ImageFont.truetype(os.path.join(FONTS, n), z))

def text(s, fn, z, col, track=0, stroke=0, scol=INK):
    """文字の絵（RGBA、乗算済みの float）です。"""
    k = (s, fn, z, col, track, stroke, scol)
    if k not in _txt:
        f = font(fn, z); ws = [f.getlength(c) for c in s]; w = int(sum(ws) + track * (len(s) - 1)) + 2 * stroke + z // 2; h = int(z * 1.6) + 2 * stroke
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = stroke + z / 4
        if track == 0: d.text((x, h / 2), s, font=f, fill=col + (255,), anchor="lm", stroke_width=stroke, stroke_fill=scol + (255,))
        else:
            for c, cw in zip(s, ws): d.text((x, h / 2), c, font=f, fill=col + (255,), anchor="lm", stroke_width=stroke, stroke_fill=scol + (255,)); x += cw + track
        _txt[k] = premul(im)
    return _txt[k]
def premul(im): a = np.asarray(im.convert("RGBA"), np.float32) / 255; a = a.copy(); a[..., :3] *= a[..., 3:]; return a

def stamp(dst, lay, cx, cy, k=1., rot=0., op=1., kx=None, shear=0., anchor=(.5, .5)):
    """乗算済みの絵を、位置・大きさ・傾きをつけて重ねます。"""
    if op <= .003 or k <= .001: return
    h, w = lay.shape[:2]; kx = k if kx is None else kx; c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    A = np.array([[c * kx, -s * k + shear * k, 0], [s * kx, c * k, 0]], np.float64); o = A[:, :2] @ np.array([w * anchor[0], h * anchor[1]]); A[:, 2] = (cx - o[0], cy - o[1])
    P = A[:, :2] @ np.array([[0, w, w, 0], [0, 0, h, h]]) + A[:, 2:]; x0, y0 = np.floor(P.min(1)).astype(int); x1, y1 = np.ceil(P.max(1)).astype(int) + 1
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(dst.shape[1], x1), min(dst.shape[0], y1)
    if x1 <= x0 or y1 <= y0: return
    A[:, 2] -= (x0, y0); L = cv2.warpAffine(lay, A, (int(x1 - x0), int(y1 - y0)), flags=cv2.INTER_AREA if min(k, kx) < .5 else cv2.INTER_LINEAR); r = dst[y0:y1, x0:x1]
    r *= 1 - L[..., 3:] * op; r += L[..., :dst.shape[2]] * op

def shadow(dst, lay, cx, cy, k=1., rot=0., op=.5, r=14, dy=8, **kw):
    key = (id(lay), r)
    if key not in _txt: p = np.pad(lay[..., 3], 3 * r); a = cv2.GaussianBlur(p, (0, 0), r); z = np.zeros(a.shape + (4,), np.float32); z[..., 3] = a; z[..., :3] = a[..., None] * np.array(INK, np.float32) / 255; _txt[key] = z
    stamp(dst, _txt[key], cx, cy + dy, k, rot, op, **kw)

def word(dst, s, b, b0, b1, cx, cy, z=200, col=CREAM, fn=ANTON, rot=0., track=4, sh=.75, slide=(0, 0), out=.18, pop=1.55):
    """拍 b0 で飛び込み、b1 で抜ける言葉です。"""
    if not b0 - .001 <= b < b1: return
    a = (b - b0) * S; k = 1 + (pop - 1) * (1 - expo(a / .16)); op = clamp(a / .035 + .4); e = expo(a / .22); drift = 1 + .018 * a
    q = clamp((b1 - b) / out) if out else 1.; op *= smooth(q) if q < 1 else 1; L = text(s, fn, z, col, track)
    x, y = cx + slide[0] * (1 - e), cy + slide[1] * (1 - e)
    if sh: shadow(dst, L, x, y, k * drift, rot, sh * op)
    stamp(dst, L, x, y, k * drift, rot, op)

def kanji(dst, c, b, b0, b1, x, y, z=620, col=VERM, op=.95):
    if not b0 - .001 <= b < b1: return
    a = (b - b0) * S; e = expo(a / .2); L = text(c, MINCHO, z, col); shadow(dst, L, x, y, 1.25 - .25 * e + .03 * a, 0, .45 * clamp(a / .04), r=18); stamp(dst, L, x, y, 1.25 - .25 * e + .03 * a, 0, op * clamp(a / .04 + .3) * smooth((b1 - b) / .15))

def caption(dst, s, b, b0, b1, y=930):
    """巫女の声の字幕です。ゲームの字幕と同じく、紙の巻物が左右に開きます。"""
    if not b0 - .001 <= b < b1: return
    a, z = (b - b0) * S, (b1 - b) * S; L = text(s, MINB, 50, INK); w = L.shape[1] + 70; o = min(expo(a / .28), smooth(z / .14)); ww = int(max(16, w * o)); h = 96; x0 = W // 2 - ww // 2; y0 = y - h // 2
    im = Image.new("RGBA", (ww + 60, h + 60), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rectangle((30, 30, 30 + ww, 30 + h), fill=(250, 241, 220, 250)); d.rectangle((30, 34, 30 + ww, 37), fill=VERM + (255,)); d.rectangle((30, 23 + h, 30 + ww, 26 + h), fill=VERM + (255,))
    for x in (30, 30 + ww): d.rounded_rectangle((x - 9, 18, x + 9, 42 + h), 8, fill=(118, 66, 38, 255)); d.rounded_rectangle((x - 6, 8, x + 6, 20), 5, fill=GOLD + (255,)); d.rounded_rectangle((x - 6, 40 + h, x + 6, 52 + h), 5, fill=GOLD + (255,))
    P = premul(im); shadow(dst, P, W / 2, y, op=.35, r=12); stamp(dst, P, W / 2, y); _txt.pop((id(P), 12), None); stamp(dst, L, W / 2, y - 3, 1, 0, smooth((o - .8) / .2))


# ---------- 映像の処理 ----------
def read(d, f, cut):
    p = f"{d}/{f:05d}.png"
    if not os.path.exists(p):
        r = [g for g in T.frames(cut) if os.path.exists(f"{d}/{g:05d}.png")]
        if not r: return np.zeros((H, W, 4), np.float32)
        p = f"{d}/{min(r, key=lambda g: abs(g - f)):05d}.png"
    im = cv2.imread(p, cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
    if im.shape[:2] != (H, W): im = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC)
    return cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA) if im.shape[2] == 4 else cv2.cvtColor(im, cv2.COLOR_BGR2RGBA)

DIS = None
def motion(d, f, cut, im, amount=.5):
    """次のコマまでの動きを測り、その半分の長さだけ、ぶれをつけます。"""
    global DIS
    r = T.frames(cut); g, sg = (f + 1, 1) if f + 1 in r else (f - 1, -1)
    if g not in r: return im
    if DIS is None: DIS = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST)
    o = read(d, g, cut); q = lambda x: cv2.resize(cv2.cvtColor((np.clip(x[..., :3], 0, 1) * 255).astype(np.uint8), cv2.COLOR_RGB2GRAY), (W // 3, H // 3), interpolation=cv2.INTER_AREA)
    fl = cv2.GaussianBlur(DIS.calc(q(im), q(o), None), (0, 0), 3) * sg; fl = cv2.resize(fl, (W, H)) * 3 * amount; m = np.hypot(fl[..., 0], fl[..., 1])
    if m.max() < 1.5: return im
    lim = np.minimum(1, 90 / np.maximum(m, 1e-3))[..., None]; fl *= lim; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); acc = np.zeros_like(im); ts = np.linspace(-.5, .5, int(np.clip(np.percentile(m, 95) / 3, 9, 25)))
    fl = fl.astype(np.float32)
    for t in ts.astype(np.float32): acc += cv2.remap(im, xx - fl[..., 0] * t, yy - fl[..., 1] * t, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return acc / len(ts)

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); R2 = ((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2; VIG = (1 - .24 * np.clip(R2 / 2, 0, 1) ** 1.3)[..., None]; ANG = np.arctan2(yy - H / 2, xx - W / 2)
def grade(x, sat=1.12, con=1.08, tint=(1, 1, 1), lift=0.):
    l = x @ np.array([.3, .59, .11], np.float32); x = l[..., None] + (x - l[..., None]) * sat; x = np.clip(x * np.array(tint, np.float32) + lift, 0, 1); s = x * x * (3 - 2 * x); return x + (s - x) * (con - 1) * 2.2
def bloom(x, th=.86, k=.32):
    s = cv2.resize(x, (W // 4, H // 4), interpolation=cv2.INTER_AREA); s = np.maximum(s - th, 0) / (1 - th); s = cv2.GaussianBlur(s, (0, 0), 6) * .6 + cv2.GaussianBlur(s, (0, 0), 24) * .7; return 1 - (1 - np.clip(x, 0, 1)) * (1 - np.clip(cv2.resize(s, (W, H)) * k * np.array([1, .95, .85], np.float32), 0, 1))
def punch(x, k, dx=0, dy=0):
    if abs(k - 1) < 1e-3 and not dx and not dy: return x
    return cv2.warpAffine(x, np.array([[k, 0, W / 2 * (1 - k) + dx], [0, k, H / 2 * (1 - k) + dy]], np.float64), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
def aberr(x, a):
    if a < .4: return x
    y = x.copy(); k = a / W; y[..., 0] = punch(x[..., 0], 1 + 2 * k); y[..., 2] = punch(x[..., 2], 1 - 2 * k + 2.2 * k * 2); return y
def rays(n, rot, w=.5, soft=30): return np.clip((np.cos(ANG * n + rot) - (1 - 2 * w)) * soft / n + .5, 0, 1)[..., None]
def speedlines(x, seed, op, col=1., inner=.55):
    r = np.random.default_rng(seed); a = ((ANG + math.pi) / (2 * math.pi) * 420).astype(int) % 420; v = (r.random(420) > .80) * r.uniform(.3, 1, 420); m = v[a].astype(np.float32) * np.clip((np.sqrt(R2) - inner) * 1.6, 0, 1); m = cv2.GaussianBlur(m, (0, 0), 1.2)[..., None] * op; return x * (1 - m) + col * m
def particles(x, b, b0, b1, n=260, seed=1):
    """決めた後に、金の粒が口の中へ集まります。"""
    t = clamp((b - b0) / (b1 - b0)); L = np.zeros((H // 2, W // 2, 3), np.float32); r = random.Random(seed)
    for _ in range(n):
        d = r.random() * .72; g = clamp((t - d) / .28); a0 = r.uniform(0, 6.283); 
        if g <= 0 or g >= 1: continue
        e = g ** 1.8; rad = (1 - e) * r.uniform(420, 760); a = a0 + e * 2.6; p = lambda e_: (int(W / 4 + math.cos(a0 + e_ * 2.6) * (1 - e_) * rad / (1 - e + 1e-6)), int(H / 4 + math.sin(a0 + e_ * 2.6) * (1 - e_) * rad / (1 - e + 1e-6) * .6))
        cv2.line(L, p(e), p(max(0, e - .05)), (1., .78, .30), max(1, int(r.uniform(2, 7) * (1.3 - e))), cv2.LINE_AA)
    g = cv2.GaussianBlur(L, (0, 0), 7); core = math.exp(-((1 - t) * 2.2) ** 2) * t; gl = np.exp(-(((xx[::2, ::2] - W / 2) / (520 * (.4 + t))) ** 2 + ((yy[::2, ::2] - H / 2) / (120 * (.3 + t))) ** 2))[..., None] * np.array([1., .74, .3], np.float32) * core * 1.1
    return 1 - (1 - np.clip(x, 0, 1)) * (1 - np.clip(cv2.resize(L + g * 2.6 + gl * 1.3, (W, H)), 0, 1))

def hexc(h): return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255
CARD = {"tomato": ("F6C445", "F9D877"), "carrot": ("1F6F5C", "2A8570"), "mushroom": ("E0341E", "EB5238"), "shell": ("1D3C86", "2A4FA6"), "turnip": ("F28FA6", "F7ABBC"), "fish": ("1697C9", "35B1DE"), "apple": ("FFF1D6", "FFE3AE"), "sheep": ("E0341E", "EB5238"), "pumpkin": ("1D3C86", "2A4FA6")}

def flat_card(im, b, name, b0, word_, num=None):
    """色の面と大きな文字の上に、3D の食べ物を置きます。"""
    a = (b - b0) * S; c0, c1 = map(hexc, CARD[name]); ry = rays(14, a * 1.2 + b0); x = np.ones((H, W, 3), np.float32) * c0 * (1 - ry) + c1 * ry; light = name in ("tomato", "apple", "turnip"); col = INK if light else CREAM; e = expo(a / .2)
    if num:
        L = text(num, ANTON, 900, VERM if name == "apple" else col); stamp(x, L, W * .30 - 260 * (1 - e), H * .47, .98 + .06 * a, -4); M = text(word_, ANTON, 230, col, 6); stamp(x, M, W * .70 + 420 * (1 - e), H * .80, 1 + .03 * a, -4); im = punch(im, 1.0, W * .20, -90)
    else:
        L = text(word_, ANTON, 560, col, 0); k = min(1., (W * .97) / L.shape[1]); stamp(x, L, W / 2, H * (.37 if len(word_) > 2 else .30), k * (1.18 - .18 * e + .05 * a), 0, clamp(a / .03 + .5))
        kick = math.exp(-a * 9) * 14; g = .72 + .50 * smooth((b - 22) / 5.5) + .10 * a; q = math.sin(a * 26) * math.exp(-a * 7) * .10; im = cv2.warpAffine(im, np.array([[g * (1 + q), 0, W / 2 * (1 - g * (1 + q)) + math.sin(a * 90) * kick], [0, g * (1 - q), H / 2 * (1 - g * (1 - q)) + 215]], np.float64), (W, H), flags=cv2.INTER_LINEAR)
    if num == "1":  # 口は、題と同じ赤い日の口で見せます
        im = np.zeros((H, W, 4), np.float32); o = abs(math.cos(a / S * math.pi * 1.5)); stamp(im, sun_mouth(.15 + .6 * o, 290), W * .70, H * .37, back(a / .2)); al = im[..., 3:]; return np.ascontiguousarray(x * (1 - al) + im[..., :3])
    al = im[..., 3:]; g = np.zeros((H, W), np.float32); g = cv2.warpAffine(al[..., 0], np.array([[1, 0, 26], [0, 1, 34]], np.float64), (W, H)); x *= 1 - .30 * cv2.GaussianBlur(g, (0, 0), 14)[..., None]
    fg = grade(im[..., :3], 1.42, 1.10, (1.10, 1.03, 1.0)); return x * (1 - al) + fg * al


# ---------- 題 ----------
_paper = {}
def paper():
    if "p" not in _paper:
        r = np.random.default_rng(3); n = sum(cv2.resize(r.standard_normal((H // k, W // k)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC) * w for k, w in ((2, .006), (6, .007), (40, .010), (160, .012))); fib = cv2.GaussianBlur((r.random((H, W)) > .9994).astype(np.float32), (0, 0), sigmaX=14, sigmaY=1) * .5
        _paper["p"] = np.clip((np.array(CREAM, np.float32) / 255 * .985)[None, None] + n[..., None] - fib[..., None], 0, 1) * (1 - .10 * np.clip(R2 / 2, 0, 1))[..., None]
    return _paper["p"].copy()
def sun_mouth(o, r=300):
    """赤い日の形をした口です。o は 0（閉）から 1（開）です。"""
    k = 2; z = int(r * 2.3) * k; c = z / 2; im = Image.new("RGBA", (z, z), (0, 0, 0, 0)); d = ImageDraw.Draw(im); R = r * k; d.ellipse((c - R, c - R, c + R, c + R), fill=VERM + (255,))
    w, h = R * .80, R * (.07 + .56 * o); inner = Image.new("L", (z, z), 0); q = ImageDraw.Draw(inner); q.rounded_rectangle((c - w, c - h, c + w, c + h), min(w, h) * .96, fill=255); m = Image.new("RGBA", (z, z), (62, 8, 14, 255)); q = ImageDraw.Draw(m); q.ellipse((c - w * .62, c + h * .28, c + w * .62, c + h * 1.9), fill=(238, 96, 88, 255)); n = 8; tw = 2 * w / n; th = min(h * 1.02, R * .27)
    for i in range(n):
        x = c - w + i * tw; e = 1 - .10 * abs(i - 3.5)
        for s in (-1, 1): y0, y1 = (c - h, c - h + th * e) if s < 0 else (c + h - th * e * .92, c + h); y0, y1 = (y0 - 40, y1) if s < 0 else (y0, y1 + 40); q.rounded_rectangle((x + 2 * k, y0, x + tw - 2 * k, y1), 13 * k, fill=(255, 250, 238, 255))
    im.paste(m, (0, 0), inner); return premul(im.resize((z // k, z // k), Image.LANCZOS))
def petal2d(seed):
    k = ("petal", seed % 3)
    if k not in _txt: im = Image.new("RGBA", (120, 160), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = [(246, 168, 186), (250, 190, 204), (240, 148, 172)][seed % 3]; d.ellipse((20, 10, 100, 150), fill=c + (255,)); d.polygon([(48, 0), (72, 0), (60, 34)], fill=(0, 0, 0, 0)); _txt[k] = premul(im)
    return _txt[k]
def title(b):
    x = paper(); t = (b - 94) * S; mouth = lambda: .62 + .05 * math.sin(t * 2.2)
    bite = lambda c, d=.30: max(0, 1 - abs(b - c) / d); o = mouth() * (1 - max(bite(108.0, .45), bite(111.1, .3), bite(111.7, .3))) * smooth(t / .18 + .2)
    ry = rays(18, .1 + t * .05); x *= 1 - .035 * ry; e = back(t / .32, 1.6); sy = 372; stamp(x, sun_mouth(o), W / 2, sy, 1.02 * e * (1 + .012 * math.sin(t * 2.2) + .05 * bite(108, .5)))
    r = random.Random(4)
    for i in range(26):
        v = r.uniform(60, 150); px = (r.uniform(0, W) + t * r.uniform(20, 70) + 40 * math.sin(t * r.uniform(.6, 1.4) + i)) % (W + 200) - 100; py = (r.uniform(-H, H) + t * v) % (H + 260) - 130; front = i % 5 == 0; stamp(x, petal2d(i), px, py, (.50 if front else .22) * r.uniform(.8, 1.2), t * r.uniform(-60, 60) + i * 40, .95 * smooth(t / 1.2), kx=.3 * (.35 + .65 * abs(math.cos(t * 1.6 + i))))
    ws = [sum(font(MINCHO, z).getlength(c) for c in s) + 4 * (len(s) - 1) for s, z in (("MOUTH", 220), ("OF", 116), ("GOD", 220))]; gap = 46; x0 = W / 2 - (sum(ws) + 2 * gap) / 2; TX = [x0 + ws[0] / 2, x0 + ws[0] + gap + ws[1] / 2, x0 + ws[0] + ws[1] + 2 * gap + ws[2] / 2]
    for i, (s, c) in enumerate((("MOUTH", INK), ("OF", VERM), ("GOD", INK))):
        a = t - (.0, .10, .20)[i]; L = text(s, MINCHO, 220 if s != "OF" else 116, c, 4); k = 1.35 - .35 * expo(a / .22); stamp(x, L, TX[i], 800 + (18 if s == "OF" else 0), k, 0, clamp(a / .05))
    a = (b - 98) * S; L = text("A VR game you play with your mouth.", MINB, 54, INK, 3); stamp(x, L, W / 2, 962 + 24 * (1 - expo(a / .5)), 1, 0, smooth(a / .35))
    a = (b - 102) * S
    if a > 0:
        if "beta" not in _txt:
            im = Image.new("RGBA", (420, 180), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle((12, 12, 408, 168), 20, outline=VERM + (255,), width=10); d.text((210, 88), "BETA", font=font(ANTON, 116), fill=VERM + (255,), anchor="mm"); L = premul(im); rr = np.random.default_rng(2); q = cv2.resize(rr.random((90, 210)).astype(np.float32), (420, 180)); _txt["beta"] = L * (.72 + .28 * (q > .30))[..., None].astype(np.float32)
        stamp(x, _txt["beta"], W * .845, 190, .82 * (1.9 - .9 * expo(a / .14)), 9, clamp(a / .04)); stamp(x, text("神の口", MINCHO, 74, INK, 12), W * .135, 190, 1, 0, clamp(a / .1))
    out = clamp((T.TOTAL / T.FPS - b * S) / .7); return x * smooth(out)


# ---------- 1 コマ ----------
FAMINE = {"wake", "sad_pumpkin", "sad_fish", "sad_apple", "sad_cow", "gather"}
def frame(d, f):
    b = T.beat(f) + 1e-6; c = T.cut_at(f)
    if c is None:
        if b >= 94 - .02: return title(max(b, 94))
        return np.zeros((H, W, 3), np.float32)
    n = c[2]; im = read(d, f, c); b = max(b, c[0]); t = b - c[0]
    if n == "feel":
        i = max(k for k, x in enumerate(T.FEEL) if b >= x[0] - 1e-6); x = flat_card(im, b, T.FEEL[i][1], T.FEEL[i][0], T.FEEL[i][2])
        if b >= 27.5: ry = rays(14, b); x = np.ascontiguousarray(hexc("E0341E") * (1 - ry) + hexc("EB5238") * ry).astype(np.float32); word(x, "NOW!", b, 27.5, 28, W / 2, H / 2, 640, CREAM, sh=.5, out=0)
    elif n == "numbers":
        i = min(3, int(b - 48)); b0, num, lab, fd = T.NUMBERS[i]; x = flat_card(im, b, fd, b0, lab, num)
    else:
        im = motion(d, f, c, im); x = im[..., :3]
        if n in FAMINE: x = grade(x, .58 if n != "gather" else 1.15, 1.10, (1.05, 1.0, .92))
        elif n == "wrong": k = smooth((b - T.WRONG) / .4); x = grade(x, 1.15 - .75 * k, 1.1, (1, 1 - .02 * k, 1 + .02 * k))
        elif n == "timelapse": k = smooth(t / 5); x = grade(x, .62 + .56 * k, 1.1, (1.04 - .02 * k, 1, .94 + .06 * k))
        elif n == "launch_apple": x = grade(x, .8 + .38 * smooth(t / .8), 1.1)
        else: x = grade(x, 1.18, 1.10, (1.02, 1.0, .985))
        # 切り替わりの勢い
        a = t * S; hit = None
        for v in list(T.HIT.values()) + T.CHOMPS + [T.WRONG, 15, 64.45, 68.25]:
            if 0 <= b - v < 1.2 and c[0] <= v + .01: hit = (b - v) * S
        k = 1 + .07 * (1 - expo(a / .22)) + (.055 * math.exp(-hit * 14) if hit is not None else 0); sh = 16 * math.exp(-hit * 11) if hit is not None else 0; x = punch(x, k + sh / 900, math.sin(f * 2.4) * sh, math.cos(f * 3.1) * sh)
        x = aberr(x, 9 * math.exp(-hit * 12) if hit is not None else 0); x = bloom(x, .84, .34 if n != "gather" else .6)
        if n == "gather": x = particles(x, b, 30, 31.9)
        if n.startswith("launch") or n == "chase" and b < 55 or n == "combo": x = speedlines(x, f // 2, (.55 if n != "combo" else .22) * (math.exp(-t * .9) if n != "chase" else .75))
        if n.startswith("land"): x = speedlines(x, f // 2, .45 * (math.exp(-hit * 6) if hit is not None else .5), 1., .72)
        if hit is not None and hit < .10 and n != "wrong": x = x + (1 - x) * (.62 * (1 - hit / .10)) * (np.array([1, .95, .8], np.float32) if b not in T.CHOMPS else 1)
    x = np.ascontiguousarray(np.clip(x, 0, 1).astype(np.float32)) * VIG
    overlay(x, b, n)
    if f == T.frames(c)[0] and n in ("launch_apple", "orbit", "pierce2"): x = x * .25 + .75
    return x

def tag(x, b, b0, b1, kj, en, side):
    """届いた先の名前です。"""
    X = W * (.115 if side < 0 else .885); kanji(x, kj, b, b0, b1, X, H * .40, 330, CREAM, .97); word(x, en, b, b0 + .12, b1, X, H * .66, 78, GOLD, track=6, sh=.8, out=.15)

def overlay(x, b, n):
    C = W / 2
    if n == "wake": word(x, "YOU ARE", b, 2, 4, C, 420, 230, sh=.9, slide=(0, 60)); word(x, "A GOD.", b, 3, 4, C, 690, 330, sh=.9, slide=(0, 60))
    for i, s in enumerate(("THE", "PEOPLE", "ARE", "HUNGRY.")): word(x, s, b, 4 + i, 5 + i, W * (.79, .79, .79, .795)[i], (850, 870, 850, 890)[i], (300, 240, 300, 220)[i], VERM if i == 3 else CREAM, sh=.85, out=0, pop=1.3)
    if n == "miko": word(x, "FEED", b, 8.5, 12, W * .70, 270, 230, INK, sh=0, slide=(160, 0)); word(x, "THEM", b, 9, 12, W * .70, 500, 230, INK, sh=0, slide=(160, 0)); word(x, "WITH YOUR", b, 10, 12, W * .70, 690, 110, INK, sh=0, slide=(160, 0)); word(x, "MOUTH.", b, 10.5, 12, W * .70, 860, 230, VERM, sh=0, pop=1.8)
    kanji(x, "刺", b, 15, 16, W * .16, H * .47, 520); word(x, "PIERCE", b, 15, 16, W * .17, 900, 170, out=0)
    word(x, "BITE.", b, 18, 20, C, H / 2, 470, sh=.8, pop=1.9)
    if 32.5 < b < 34: word(x, "CREATE!", b, 33, 34, C, 890, 230, GOLD, sh=.9, out=0)
    caption(x, "Look! A blessing, born from your mouth!", b, 34.0, 37.0, 985)
    tag(x, b, 35, 36, "山", "MOUNTAIN", 1); tag(x, b, 37.25, 38, "村", "VILLAGE", -1); tag(x, b, 39, 40, "海", "SEA", 1); tag(x, b, 41, 42, "草", "GRASSLAND", -1)
    if n == "rise": word(x, "BRING IT", b, 46.5, 48, C, 800, 170, sh=.9, out=0, slide=(0, 50)); word(x, "ALL BACK.", b, 47, 48, C, 960, 170, GOLD, sh=.9, out=0, slide=(0, 50))
    word(x, "AIM.", b, 52.5, 53.75, W * .17, 850, 300, sh=.8, slide=(-120, 0)); word(x, "SHOOT.", b, 53.75, 55, W * .745, 850, 300, sh=.8, slide=(120, 0)); word(x, "SAVE!", b, 55, 56, C, 900, 330, GOLD, sh=.9, out=0, pop=1.9)
    for i, v in enumerate((57, 58, 59)): word(x, ("NICE!", "COMBO x2", "COMBO x3")[i], b, v, v + 1, C, 905, 190 + 45 * i, GOLD, sh=.9, out=0, rot=-3)
    caption(x, "Not quite…", b, 61.75, 63.7, 960)
    for s, a, z, kj in (("PIERCE", 64.45, 65, "刺"), ("BITE", 65.6, 66, "噛"), ("CREATE", 66.1, 67, "生"), ("DELIVER", 67.25, 68, "届"), ("PIERCE", 68.25, 68.5, "刺"), ("BITE", 68.85, 69, "噛"), ("CREATE", 69.1, 70, "生"), ("DELIVER", 70.4, 72, "届")):
        X = C if kj in "刺噛" else W * (.80 if kj == "生" else .17); kanji(x, kj, b, a, z, X, H * (.43 if X == C else .50), 640 if X == C else 470, CREAM if X == C and kj == "噛" else VERM, .96); word(x, s, b, a, z, X, 930 if X == C else 900, 170, out=0, sh=.9)
    if n == "timelapse":
        k = sum(b >= 72.5 + .5 * i for i in range(13)); a = (b - 72.5 - .5 * (k - 1)) * S if k else 9; board(x, k, a, b)
    if n == "orbit": word(x, "SAVE", b, 81, 84, W * .20, 905, 270, sh=.85, slide=(-80, 0)); word(x, "THEM ALL.", b, 82, 84, W * .645, 905, 270, GOLD, sh=.85, slide=(80, 0))
    if n == "close": word(x, "BON APPÉTIT.", b, 88.5, 90.85, C, H / 2 + 30, 270, sh=.85, out=.1)

def board(x, k, a, b):
    """本編の点数の板と同じ、紺の地に金の縁です。"""
    if "board" not in _txt:
        im = Image.new("RGBA", (1300, 440), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle((10, 10, 1290, 430), 60, fill=GOLD + (255,)); d.rounded_rectangle((24, 24, 1276, 416), 48, fill=NAVY + (242,)); _txt["board"] = premul(im)
    e = expo((b - 72) * S / .35); y = 150 - 260 * (1 - e); shadow(x, _txt["board"], W / 2, y, .56, op=.5); stamp(x, _txt["board"], W / 2, y, .56); L = text("WISHES", ANTON, 62, CREAM, 6); stamp(x, L, W / 2 - 215, y - 18, 1); L = text(f"{k}", ANTON, 122, GOLD, 0); stamp(x, L, W / 2 + 50, y - 16, 1 + .30 * (1 - expo(a / .2))); L = text("/ 13", ANTON, 84, CREAM, 0); stamp(x, L, W / 2 + 235, y + 6, 1)
    w = 610 * clamp(1 - (b - 72) / 8); x0 = int(W / 2 - 305); y0 = int(y + 78); 
    if y0 > 0: x[y0:y0 + 16, x0:x0 + 610] = np.array((60, 84, 140), np.float32) / 255; x[y0:y0 + 16, x0:x0 + int(w)] = np.array((108, 214, 92) if w > 200 else VERM, np.float32) / 255

def finish(x, f):
    r = np.random.default_rng(f % 24); g = cv2.resize(r.standard_normal((H // 2, W // 2)).astype(np.float32), (W, H)) * .010; return (np.clip(x + g[..., None], 0, 1) * 255 + .5).astype(np.uint8)

if __name__ == "__main__":
    d = sys.argv[1]
    if "--still" in sys.argv:
        i = sys.argv.index("--still"); fs = [math.ceil(float(b) * S * T.FPS - 1e-6) for b in sys.argv[i + 1].split(",")]; k = 640; n = 4; sheet = Image.new("RGB", (n * k, -(-len(fs) // n) * 360))
        for j, f in enumerate(fs): sheet.paste(Image.fromarray(finish(frame(d, f), f)).resize((640, 360), Image.LANCZOS), (j % n * 640, j // n * 360))
        sheet.save(sys.argv[i + 2]); sys.exit()
    out, wav = sys.argv[2:4]; i, n = map(int, (sys.argv[sys.argv.index("--part") + 1] if "--part" in sys.argv else "0/1").split("/")); fs = np.array_split(np.arange(T.TOTAL), n)[i]
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(T.FPS), "-i", "-"] + ([] if n > 1 else ["-i", wav, "-c:a", "aac", "-b:a", "320k", "-shortest"]) + ["-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE); cv2.setNumThreads(1 if n > 1 else 0)
    for f in fs: p.stdin.write(finish(frame(d, int(f)), int(f)).tobytes())
    p.stdin.close(); sys.exit(p.wait())
