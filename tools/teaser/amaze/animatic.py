"""動く絵コンテを書き出します。実写の所は絵、ゲームの所は 1 本目の動画のコマを使います。

使い方: python animatic.py <3D のコマの場所> <出力.mp4> <音.wav> [--part i/n] [--still 拍,拍] [--clean]
"""
import math, os, subprocess, sys
import plan, boards
import cv2, numpy as np
import comp as K
T = plan.T; W, H, S = T.W, T.H, T.SPB; CLEAN = "--clean" in sys.argv
JP = K.MINB; _n = {}

def say(x, b):
    for b0, b1, s, y in plan.TEXT:
        if b0 <= b < b1:
            a, z = (b - b0) * S, (b1 - b) * S; L = K.text(s, K.MINB, 62 if y > .6 else 92, K.CREAM, 2); op = K.smooth(a / .35) * K.smooth(z / .2); band = np.exp(-((K.yy - H * y) / (120 if y > .6 else 170)) ** 2)[..., None]; x *= 1 - (.62 if y > .6 else .55) * op * band; K.shadow(x, L, W / 2, H * y, 1, 0, .8 * op, r=18, dy=3); K.stamp(x, L, W / 2, H * y, 1 + .006 * a, 0, op)
def tag(x, kind, no, l1, l2):
    if CLEAN: return
    k = (kind, no, l1, l2)
    if k not in _n:
        im = K.Image.new("RGBA", (1100, 118), (0, 0, 0, 0)); d = K.ImageDraw.Draw(im); col = K.VERM if kind == "実写" else (28, 84, 150); d.rounded_rectangle((0, 0, 210, 60), 8, fill=col + (255,)); d.text((105, 28), f"{kind} {no}".strip(), font=K.font(JP, 34), fill=(255, 255, 255, 255), anchor="mm")
        for s, y, z in ((l1, 28, 34), (l2, 84, 27)): d.text((226 if y < 60 else 4, y), s, font=K.font(JP, z), fill=(255, 245, 224, 255), anchor="lm", stroke_width=3, stroke_fill=(10, 8, 10, 255))
        _n[k] = K.premul(im)
    K.stamp(x, _n[k], 40, 36, anchor=(0, 0))

GAME = [(16, 20, "口が閉じる"), (32, 34, "リンゴが生まれる"), (34, 36, "山に届く"), (38, 40, "海に届く"), (40, 42, "草原に届く"), (42, 46, "次々に届く"), (46, 48, "島の全景"), (52, 56, "食べ物を追う"), (56, 60, "続けて届ける"), (60, 64, "間違えて墨になる"), (64, 66, "雲を刺して口へ"), (66, 68, "豚が生まれて届く"), (68, 72, "降りそそぐ"), (72, 80, "村が戻る"), (80, 84, "島の全景"), (84, 88, "喜ぶ人"), (88, 92, "口が閉じる")]
def title(b):
    t = (b - 200) * S; x = np.zeros((H, W, 3), np.float32); x[:] = np.array((224, 52, 30), np.float32) / 255 * (1 - .10 * K.R2[..., None]); o = K.smooth(t / .5) * (.72 + .05 * math.sin(t * 1.7)) * (1 - max(0, 1 - abs(b - 228) / .5))
    m = K.sun_mouth(max(.02, o), 330); K.stamp(x, m, W / 2, 400, 1.18 + .008 * t); x = np.ascontiguousarray(x)
    for i, (s, z, c, y, d) in enumerate((("MOUTH OF GOD", 170, K.CREAM, 800, .5), ("A VR ritual for one mouth.", 50, K.CREAM, 935, 2.2))): a = t - d; K.stamp(x, K.text(s, K.MINCHO if i == 0 else K.MINB, z, c, 10 if i == 0 else 3), W / 2, y, 1 + .002 * t, 0, K.smooth(a / .5))
    K.stamp(x, K.text("神の口", K.MINCHO, 64, K.CREAM, 14), W / 2, 1010, 1, 0, K.smooth((t - 3.4) / .5)); return x * K.smooth((232 - b) * S / .5)

def frame(d, f):
    b = f / T.FPS / S + 1e-6; c = plan.cut_at(f); k = c[2]; t = (b - c[0]) * S; u = (b - c[0]) / (c[1] - c[0]); x = np.zeros((H, W, 3), np.float32)
    if k == "TITLE": return title(b)
    if k in plan.SHOTS:
        x = np.ascontiguousarray(boards.render(k, t, u, plan.CUTS.index(c))); s = plan.SHOTS[k]; say(x, b); tag(x, "実写", k, s[0], s[2])
    elif k == "G":
        src = c[3] + (b - c[0]); g = math.floor(src * S * T.FPS + 1e-6); cut = T.cut_at(g); im = K.read(d, g, cut); im = K.motion(d, g, cut, im); n = cut[2]; q = {"timelapse": K.smooth((src - 72) / 5)}.get(n, 1); x = K.bloom(K.grade(im[..., :3], .62 + .52 * q if n != "wrong" else .7, 1.12, (1.03, 1, .96)), .84, .3); a = t; x = K.punch(x, 1 + .05 * (1 - K.expo(a / .25))); x = np.ascontiguousarray(np.clip(x, 0, 1).astype(np.float32)); say(x, b); tag(x, "ゲーム", "", next(l for a0, z0, l in GAME if a0 <= src < z0), "VR の画面を撮り直すか、1 本目の映像を使います")
    else: say(x, b)
    return x * K.VIG

if __name__ == "__main__":
    d = sys.argv[1]
    if "--still" in sys.argv:
        bs = [float(v) for v in sys.argv[sys.argv.index("--still") + 1].split(",")]; im = K.Image.new("RGB", (4 * 640, -(-len(bs) // 4) * 360))
        for j, b in enumerate(bs): f = math.ceil(b * S * T.FPS); im.paste(K.Image.fromarray(K.finish(frame(d, f), f)).resize((640, 360)), (j % 4 * 640, j // 4 * 360))
        im.save(sys.argv[2]); sys.exit()
    out = sys.argv[2]; i, n = map(int, sys.argv[sys.argv.index("--part") + 1].split("/")); cv2.setNumThreads(1)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(T.FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-maxrate", "14M", "-bufsize", "20M", "-pix_fmt", "yuv420p", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", out], stdin=subprocess.PIPE)
    for f in np.array_split(np.arange(T.TOTAL), n)[i]: p.stdin.write(K.finish(frame(d, int(f)), int(f)).tobytes())
    p.stdin.close(); sys.exit(p.wait())
