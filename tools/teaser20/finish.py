"""描いたコマをつなぎ、現実と VR の切り替え、光のにじみ、粒子、字幕、題字を足して、mitama_teaser.mp4 に書き出します。"""
import subprocess, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter, maximum_filter, zoom
from cuts import *
W, H = 1920, 1080; NF = round(DUR * FPS); Y, X = np.mgrid[0:H, 0:W].astype(np.float32); smooth = lambda x: (lambda c: c * c * (3 - 2 * c))(np.clip(x, 0, 1)); REAL = {"walk", "face", "push", "mouth", "birth", "petal", "tour"}; GOLD = np.array((1, .76, .38), np.float32)
load = lambda n, i: np.asarray(Image.open(f"frames/{n}/{i:04d}.png").convert("RGB"), np.float32) / 255
def soft(shape, s, seed): return gaussian_filter(np.random.default_rng(seed).standard_normal(shape), s)
CLOUDY = sum(zoom(soft((H // 8 + 2, W // 8 + 2), s, s), 8, order=1)[:H, :W] * s for s in (3, 7, 15)).astype(np.float32); CLOUDY /= np.abs(CLOUDY).max()
TITLE = np.asarray(Image.open("cache/title.png").convert("RGB").resize((W + 1, H + 1), Image.LANCZOS).crop((0, 0, W, H)), np.float32) / 255
PAPER = np.stack([zoom(gaussian_filter(maximum_filter(gaussian_filter(TITLE[::8, ::8, c], .8), 25), 14), 8, order=1) for c in range(3)], 2); PAPER *= np.median(TITLE[60:300, 700:900] / PAPER[60:300, 700:900], (0, 1))  # 墨と金を除いた、紙の地
def bloom(a, thr, k, tint=(1, 1, 1)): s = a[::4, ::4]; b = s * smooth((s.max(2, keepdims=True) - thr) / (1 - thr)); g = sum(gaussian_filter(b, (r, r, 0)) for r in (4, 12, 34)) / 3 * np.array(tint, np.float32); g = np.stack([zoom(g[..., c], 4, order=1) for c in range(3)], 2); return 1 - (1 - a) * (1 - np.clip(g * k, 0, 1))
def lens(a, f):
    """現実のカメラの写りです。明るい所の赤いにじみ、隅の落ち込み、暗い所ほど目立つ粒を足します。"""
    a = bloom(a, .90, .20, (1, .72, .52)); a = a * (1 - .24 * np.clip((((X / W - .5) * 1.1) ** 2 + (Y / H - .5) ** 2) * 2, 0, 1)[..., None]); g = gaussian_filter(np.random.default_rng(f).standard_normal((H, W, 3), np.float32) * (.8, .7, .9), (.65, .65, 0)); return a + g * (.030 - .016 * a.mean(2, keepdims=True))
def eye(a, thr=.86, k=.30): return bloom(a, thr, k) * (1 - .08 * np.clip((((X / W - .5) * 1.1) ** 2 + (Y / H - .5) ** 2) * 2, 0, 1)[..., None])
def iris(a, b, k, cx=.5, cy=.56):
    """a の上に、金の縁のある円で b を開きます。k は 0〜1 です。"""
    d = np.hypot((X - W * cx) / H, (Y - H * cy) / H) + CLOUDY * .16; e = 1.42 * smooth(k * .5 + k * k * .5) - .14 - d; m = smooth(e / .012 + .5)[..., None]; rim = np.exp(-(e / .010) ** 2) + .45 * np.exp(-np.clip(e, 0, 9) / .045) * (e > 0) + .28 * np.exp(np.clip(e, -9, 0) / .035) * (e < 0); c = a * (1 - m) + b * m; return bloom(1 - (1 - c) * (1 - np.clip(rim[..., None] * GOLD, 0, 1)), .8, .45)
def words(text, size=58, gap=17):
    f = ImageFont.truetype("C:/Windows/Fonts/pala.ttf", size * 2); x = [0]
    for c in text: x.append(x[-1] + f.getlength(c) + gap * 2)
    im = Image.new("L", (W * 2, 400)); d = ImageDraw.Draw(im); x0 = W - (x[-1] - gap * 2) / 2; [d.text((x0 + q, 240), c, 255, font=f, anchor="ls") for c, q in zip(text, x)]; return np.asarray(im.resize((W, 200), Image.LANCZOS), np.float32) / 255
WORDS = {n: words(t.replace("- ", "\u2013 ")) for n, t, _, _ in CAPTION}
def caption(a, n, u):
    """字幕を、真ん中から左右へ、にじみが晴れるように出します。"""
    for m, _, t0, t1 in CAPTION:
        if m != n or not t0 - .05 < u < t1: continue
        k = smooth((u - t0) / .55 * 1.5 - np.abs(X[:200] / W - .5) * 1.4) * smooth((t1 - u) / .25); w = WORDS[n]; y = 850; halo = gaussian_filter(w, 22) * 1.6 + gaussian_filter(w, 5) * .7; z = a[y:y + 200] * (1 - np.clip(halo * k * .62, 0, .72)[..., None]); q = (w * (.75 + .25 * k) * k)[..., None]; a[y:y + 200] = z * (1 - q) + np.array((1, .975, .92), np.float32) * q + np.clip(gaussian_filter(w, 9) * k * (.35 + .8 * np.exp(-max(0, u - t0 - .1) * 5)), 0, 1)[..., None] * GOLD * .35
    return a
def frame(f):
    t = f / FPS; n = next(n for n in reversed(START) if t >= START[n] - 1e-6); u = t - START[n]; i = f - round(START[n] * FPS); gold = lambda a, k: 1 - (1 - a) * (1 - GOLD * k)
    if n == "title": a = title(u)
    elif n == "push": k = (u - WIPE[0]) / (WIPE[1] - WIPE[0]); a = lens(load("push", i), f) if k < 0 else eye(load("push_vr", i)) if k > 1 else iris(lens(load("push", i), f), eye(load("push_vr", i)), k)
    elif n == "tour":
        _, s0, s1, _ = next(x for x in TOUR if u < x[3] - 1e-6); k = (u - s1) / OVER; a = lens(load("tour", i), f) if k < -1e-6 else eye(load("tour_vr", i)) if k >= 1 - 1e-6 else iris(lens(load("tour", i), f), eye(load("tour_vr", i)), max(k, 0) * .9 + .1, .5, .62)
        a = gold(a, .30 * np.exp(-(u - s1) * 12)) if u >= s1 else a
    elif n in REAL: a = lens(load(n, i), f)
    elif n == "feel": a = bloom(load(n, i), .55, .55, (1, .86, .66))
    else: a = eye(load(n, i))
    if n == "mouth": k = smooth((u - LEN[n] + .22) / .22); a = a * (1 - k) + np.array((.006, .007, .016), np.float32) * k
    if n == "feel": a = gold(a * smooth(u / .25 + .2), .55 * smooth((u - LEN[n] + .20) / .20) + .22 * np.exp(-max(0, u - CLICK) * 7) * (u >= CLICK))
    if n == "birth": a = gold(gold(a, .55 * np.exp(-u * 10)), .80 * smooth((u - LEN[n] + .22) / .22))
    if n == "born": a = gold(a, .80 * np.exp(-u * 8))
    if n == "petal":
        if u < .5: a = iris(eye(load("world", round(LEN["world"] * FPS) - 1)), a, .08 + .92 * u / .5, .5, .55)
        k = smooth((u - LEN[n] + .5) / .5); m = smooth(k * 1.9 - .9 + CLOUDY * .5 + (Y / H - .5) * .3)[..., None]; a = a * (1 - m) + np.array((.955, .95, .935), np.float32) * m
    if n in WORDS: a = caption(np.array(a), n, u)
    a = a + gaussian_filter(np.random.default_rng(f + 9000).standard_normal((H, W, 1), np.float32), (.6, .6, 0)) * .006; return (np.clip(a * min(1, (f + 1) / 6), 0, 1) * 255 + .5).astype(np.uint8).tobytes()
def title(u):
    """紙の地の上に、円、題字、副題、まわりの絵の順で出します。"""
    z = 1.045 - .045 * (1 - np.exp(-u * 1.3)); w, h = W / z, H / z; grow = lambda a: np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).resize((W, H), Image.BICUBIC, box=((W - w) / 2, (H - h) / 2, (W + w) / 2, (H + h) / 2)), np.float32) / 255; im, paper = grow(TITLE), grow(PAPER)
    x, y = (X - W / 2) / H / z, (Y - H / 2) / H / z + .007; r = np.hypot(x, y); an = (np.arctan2(x, -y) / (2 * np.pi)) % 1; e = u * 1.15 - .05; ring = smooth((e - an) / .05); word = smooth((u - .28) / .40 * 1.7 - np.abs(x) * 1.3 + CLOUDY * .4); sub = smooth((u - .85) / .45 - np.abs(x) * .3); side = smooth((u - .35) / 1.1 - np.abs(r - .4) * .3 + CLOUDY * .3)
    letters = np.maximum(smooth((.065 - np.abs(y + .015)) / .015), smooth((.045 - np.abs(x + .15)) / .015) * smooth((.11 - np.abs(y + .14)) / .015)); low = smooth((.022 - np.abs(y - .112)) / .008) * (np.abs(x) < .30); band = smooth((.075 - np.abs(r - .30)) / .02)
    m = side * (1 - band) + ring * band; m = m * (1 - letters) + word * letters; m = (m * (1 - low) + sub * low)[..., None]; a = paper * (1 - m) + im * m
    d = np.hypot(x - .297 * np.sin(2 * np.pi * e), y + .297 * np.cos(2 * np.pi * e)); s = (np.exp(-(d / .006) ** 2) + .35 * np.exp(-(d / .022) ** 2)) * smooth(e / .05) * smooth((1.02 - e) / .06); a = a * (1 - s[..., None] * np.array((.04, .26, .62))); k = np.exp(-max(0, u - .18) * 7) * (u >= .18); return a + (1 - a) * k * .6
if __name__ == "__main__":
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", "build/audio.wav", "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "mitama_teaser.mp4"], stdin=subprocess.PIPE)
    with Pool(6) as p:
        for i, b in enumerate(p.imap(frame, range(NF), 4)):
            ff.stdin.write(b)
            if i % 120 == 0: print("frame", i, "/", NF, file=sys.stderr, flush=True)
    ff.stdin.close(); assert ff.wait() == 0
