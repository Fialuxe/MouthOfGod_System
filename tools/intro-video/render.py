"""Mitama の導入動画を描き出す。設定は config.json、手順は README.md。

python render.py                     全部を書き出す (out/intro.mp4)
python render.py --still 8.0 16.0    その時刻の絵だけを out/still_*.png に書く
python render.py --range 7 10        一部だけを、音なしで書き出す
"""
import argparse, json, math, pathlib, subprocess, sys
import cv2, moderngl, numpy as np
from PIL import Image, ImageDraw, ImageFont
import shaders as G

HERE = pathlib.Path(__file__).parent
L = HERE / "layers"
DUR = 36.8          # 曲の節が終わり、次の節が鳴り出す直前
FADE = 35.6         # 曲の最後の音。ここから黒へ消える
ASPECT = 9 / 16

# 場面の切り替わり (秒)。すべて BGM の小節の頭にそろえてある。
CUT = [0.0, 3.2, 4.8, 8.0, 11.2, 14.4, 17.6, 22.4, 25.6, 28.8]
# つなぎ: 番号 → (種類, 始まり, 終わり, 中心)。種類は shaders.TRANS を参照。
# 霞・巻物・水彩は、画面の半分が入れ替わる瞬間を拍に置く。障子は閉じきる瞬間、光も同じ。墨は、覆った所に次の絵が開く瞬間を拍に置く。
TRANS = {1: (2, 2.90, 3.50, (.5, .5)), 2: (3, 4.52, 5.22, (.5, .5)), 3: (4, 7.88, 8.40, (.5, .62)), 4: (6, 10.94, 11.50, (1., .5)),
         5: (4, 14.28, 14.82, (.56, .42)), 6: (5, 17.30, 18.10, (.60, .47)), 7: (1, 22.14, 22.62, (.5, .5)), 8: (6, 25.34, 25.90, (.5, .5)),
         9: (2, 28.50, 29.10, (.5, .5))}
# 音の打点 (秒, 強さ)。曲の立ち上がりを測った値で、光と粒の強さを動かす。
HITS = [(0, 1.0), (.8, .5), (1.2, .5), (1.6, .8), (3.2, .6), (4.0, .6), (4.8, .6), (7.6, .5), (7.8, .5), (8.0, 1.2), (8.8, .6), (9.2, .9), (9.6, .7),
        (10.0, .6), (10.8, .5), (11.2, .8), (12.8, .8), (13.6, .5), (14.0, .5), (14.4, .6), (15.6, .5), (16.0, 1.3), (17.6, 1.1), (19.2, .5),
        (20.0, .5), (20.4, .5), (20.8, .6), (21.4, .6), (22.0, .5), (22.4, .7), (23.6, .5), (24.0, .7), (24.8, .8), (25.2, .5), (25.6, .7),
        (26.0, .7), (26.4, .6), (26.8, .5), (27.2, .5), (27.8, .6), (28.4, .5), (28.6, .5), (28.8, .8), (30.0, .7), (30.2, .7), (30.4, 1.2),
        (31.2, .5), (32.0, .9), (33.6, .6), (34.0, .6), (34.4, .6), (35.2, .8), (35.6, .6)]


def sm(a, b, t):
    x = min(max((t - a) / (b - a), 0.0), 1.0)
    return x * x * (3 - 2 * x)


def out(a, b, t, p=3.0):
    x = min(max((t - a) / (b - a), 0.0), 1.0)
    return 1 - (1 - x) ** p


def inn(a, b, t, p=3.0):
    return min(max((t - a) / (b - a), 0.0), 1.0) ** p


def mix(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b)) if isinstance(a, tuple) else a + (b - a) * k


def beat(t, decay=0.22):
    return sum(s * math.exp(-(t - b) / decay) for b, s in HITS if 0 <= t - b < 1.5)


class Renderer:
    def __init__(self, cfg):
        self.cfg, (self.W, self.H) = cfg, cfg["size"]
        c = self.c = moderngl.create_standalone_context(require=330)
        c.enable(moderngl.PROGRAM_POINT_SIZE)
        P = lambda v, f: c.program(vertex_shader=v, fragment_shader=f)
        self.scene, self.trans, self.final = P(G.VERT, G.SCENE), P(G.VERT, G.TRANS), P(G.VERT, G.FINAL)
        self.points, self.sprite = P(G.POINTS_V, G.POINTS_F), P(G.SPRITE_V, G.SPRITE_F)
        self.va = {p: c.vertex_array(p, []) for p in (self.scene, self.trans, self.final, self.points, self.sprite)}
        self.fb = [c.framebuffer([self._t(c.texture((self.W, self.H), 4, dtype="f2"))]) for _ in range(3)]
        self.outfb = c.framebuffer([c.texture((self.W, self.H), 3)])
        self.tex, self.cap, self.txt = {}, None, {}
        self._words()

    def _t(self, t):
        t.repeat_x = t.repeat_y = False
        t.filter = (moderngl.LINEAR, moderngl.LINEAR)
        return t

    def img(self, name):
        if name not in self.tex:
            p = L / name
            im = cv2.imread(str(p), cv2.IMREAD_UNCHANGED)
            n = 1 if im.ndim == 2 else im.shape[2]
            if n >= 3:
                im = cv2.cvtColor(im, cv2.COLOR_BGR2RGB if n == 3 else cv2.COLOR_BGRA2RGBA)
            self.tex[name] = self._tex(im, n)
        return self.tex[name]

    def _tex(self, im, n):
        t = self._t(self.c.texture((im.shape[1], im.shape[0]), n, np.ascontiguousarray(im).tobytes(), alignment=1))
        t.build_mipmaps()
        t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
        t.anisotropy = 8
        t.repeat_x = t.repeat_y = False
        return t

    @staticmethod
    def put(prog, **kw):
        for k, v in kw.items():
            if k in prog:
                prog[k].value = v

    # ---- 文字 ----
    def _words(self):
        ja = self.cfg["lang"] == "ja"
        body = ImageFont.truetype(str(HERE / "fonts/shipporimincho_ShipporiMincho-SemiBold.ttf"), 62 if not ja else 58)
        self.blank = self._tex(np.zeros((4, 4, 3), np.uint8), 3)

        def canvas(rows, split=None):
            arr = np.zeros((self.H, self.W, 3), np.uint8)
            for i, (s, font, y, gap) in enumerate(rows):
                m = Image.new("L", (1920, 1080))
                d = ImageDraw.Draw(m)
                w = sum(d.textlength(ch, font=font) + gap for ch in s) - gap
                x = (1920 - w) / 2
                for j, ch in enumerate(s):
                    d.text((x, y), ch, font=font, fill=255, anchor="ls")
                    x += d.textlength(s[j:j + 2], font=font) - d.textlength(s[j + 1:j + 2], font=font) + gap
                a = np.asarray(m.resize((self.W, self.H)))
                arr[..., 0] = np.maximum(arr[..., 0], a)
                arr[..., 1][cv2.dilate(a, np.ones((5, 5), np.uint8)) > 0] = round(i * 127.5)
                if split:
                    head = sum(d.textlength(ch, font=font) + gap for ch in s[:split])
                    arr[:, round(((1920 - w) / 2 + head) * self.W / 1920):, 1] = 128
            return self._tex(arr, 3)

        # 字幕は [出る, 消える, 文, [続きが出る, 続きの文]]。続きは、同じ行の右に後から現れる。
        self.lines = []
        for a, b, s, *more in self.cfg["captions"][self.cfg["lang"]]:
            at, s2 = more[0] if more else (None, "")
            self.lines.append((a, b, at, canvas([(s + s2, body, 968, 1.5)], len(s) if s2 else None)))
        title = ImageFont.truetype(str(HERE / "fonts/yujisyuku_YujiSyuku-Regular.ttf"), 210)
        call = ImageFont.truetype(str(HERE / "fonts/shipporimincho_ShipporiMincho-SemiBold.ttf"), 76)
        self.end = canvas([(self.cfg["title"], title, 500, 6), (self.cfg["call"][self.cfg["lang"]], call, 660, 2)])

    # ---- 部品 ----
    def draw(self, name, t, cam, zoom, par=(0, 0), dolly=0.0, focus=.3, lays=(), **kw):
        im = self.img(name + ".jpg")
        asp = im.height / im.width
        zoom = max(zoom, ASPECT / asp * 1.03)
        hw, hh = .5 / zoom + .004, .5 * ASPECT / zoom + .003   # 絵の外が見えない範囲に止める
        cam = (min(max(cam[0], hw), 1 - hw), min(max(cam[1], hh), asp - hh))
        self.cam, self.zoom = cam, zoom
        p = self.scene
        u = dict(img=0, dep=1, lay0=2, lay1=3, cam=cam, zoom=zoom, par=par, dolly=dolly, focus=focus, aspect=asp, t=t, sat=1., bright=1., warm=0.,
                 waterK=(0., 0., 0.), wind=0., nlay=len(lays), pulse=(0., 0., 1., 0.), flicker=0., barren=0., bloom=[], dry=4, keepM=5)
        u.update(kw)
        u["bloom"] = (u["bloom"] + [(0., 0., 0.)] * 5)[:5]
        if u["barren"]:
            self.img(name + "_dry.jpg").use(4)
            (self.img(name + "_keep.png") if name == "08" else self.blank).use(5)
        im.use(0)
        self.img(name + "_d.png").use(1)
        for i, (nm, l, r) in enumerate(lays):
            self.img(nm).use(2 + i)
            u[f"l{i}"], u[f"r{i}"] = l, r
        self.put(p, **u)
        self.va[p].render(moderngl.TRIANGLES, 3)

    def dots(self, mode, n, t, amt, a=(0, 0), b=(0, 0), c=(0, 0), d=(0, 0), t0=0.):
        if amt <= 0:
            return
        self.c.enable(moderngl.BLEND)
        self.c.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA, moderngl.ZERO, moderngl.ONE
        self.put(self.points, mode=mode, t=t, t0=t0, amt=amt, beat=min(beat(self.now), 1.5), cam=self.cam, zoom=self.zoom, a=a, b=b, c=c, d=d)
        self.va[self.points].render(moderngl.POINTS, n)
        self.c.disable(moderngl.BLEND)

    def spr(self, name, pos, w, rot=0., alpha=1., glow=0.):
        if alpha <= 0 or w <= 0:
            return
        x = self.img(name)
        self.c.enable(moderngl.BLEND)
        self.c.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA, moderngl.ZERO, moderngl.ONE
        x.use(0)
        self.put(self.sprite, tex=0, pos=pos, size=(w, w * x.height / x.width), cam=self.cam, zoom=self.zoom, rot=rot, alpha=alpha, glow=glow)
        self.va[self.sprite].render(moderngl.TRIANGLE_STRIP, 4)
        self.c.disable(moderngl.BLEND)

    # ---- カット ----
    def s0(self, t):   # 恵みが消えていく: 緑の残る左から、枯れた右へ。鶏は 1.2、牛は 1.6 で金の粒になる
        k = sm(.3, 3.6, t)
        gone = [((.275, .450), .12, 1.2), ((.470, .350), .13, 1.6)]
        self.draw("11", t, mix((.38, .335), (.60, .325), k), 1.36 + .06 * k, (.012 * (k - .5), 0), .03, .2, sat=1.02, bright=1.04, barren=1.,
                  bloom=[(*c, r * (1 - sm(at - .1, at + .9, t))) for c, r, at in gone] + [(.05, .20, .42 - .12 * k), (.95, .47, .20 * (1 - sm(2.0, 3.2, t)))])
        for c, r, at in gone:
            self.dots(2, 260, t, 1.2, c, (.45, -.35), t0=at)
        self.dots(1, 420, t + 3, 1., (.90, .43), (.80, .36), (.68, .28), (.55, .02), 0.)
        self.dots(1, 300, t + 3, 1. * sm(1.2, 1.8, t), (.30, .44), (.34, .36), (.42, .26), (.56, .02), 0.)
        self.dots(1, 300, t + 3, 1. * sm(1.6, 2.2, t), (.47, .34), (.55, .28), (.62, .20), (.58, .02), 0.)

    def s1(self, t):   # 干ばつの村: ひび割れた地面と老人へ、重くゆっくり寄る
        k = (t - 2.7) / 2.6
        self.draw("04", t, mix((.48, .235), (.60, .262), sm(0, 1, k)), 1.28 + .16 * k, (.012 * (k - .5), 0), .05, .15, wind=.0016, sat=.82, bright=1.03)
        self.dots(0, 420, t, 1.)

    def s2(self, t):   # 供物: 正面から寄る。最後の 2 音で灯りが集まる
        k = (t - 4.5) / 3.5
        g = .35 * math.exp(-max(t - 7.6, 0) / .2) * (t >= 7.6) + .7 * math.exp(-max(t - 7.8, 0) / .3) * (t >= 7.8)
        self.draw("02", t, (.5, mix(.30, .40, sm(0, 1, k))), 1.04 + .34 * sm(0, 1.1, k), (0, .006 * (k - .5)), .035, .35, flicker=.16, bright=.95,
                  pulse=(.5, .47, .20, .10 + g), warm=.4)
        self.dots(4, 170, t, .9 * sm(5.0, 6.2, t), (.10, .50), (.92, .20))

    def s3(self, t):   # 絵巻: 巫女から神へ、流れる恵みを追って右へ。小節ごとに歩を進める
        k = .60 * out(7.9, 9.7, t, 2.2) + .40 * sm(9.4, 11.7, t)
        self.draw("01", t, mix((.35, .1234), (.72, .1234), k), 2.30 - .02 * k, (.007 * (.5 - k), 0), .0, .4, sat=1.06, bright=1.02, warm=.2,
                  pulse=(.655, .062, .045, .55 * math.exp(-max(t - 8, 0) / .8)))
        m = 1.2 * sm(8.0, 8.4, t)
        self.dots(1, 520, t, m, (.655, .065), (.57, .04), (.60, .20), (.44, .235), 8.0)
        self.dots(1, 260, t, m, (.655, .065), (.72, .17), (.80, .13), (.93, .19), 9.2)
        self.dots(3, 60, t, .6)

    def s4(self, t):   # 神の口: 12.8 (動画の 16.0、最も強い一打) で食べ、光が村へ流れ下るのを追う
        x = mix(.058, .020, sm(11.0, 12.0, t)) + (-.056 - .020) * inn(12.0, 12.8, t, 2.4) if t < 12.8 else mix(-.056, .030, sm(13.0, 14.6, t))
        e = out(12.72, 12.98, t, 2)
        fol = sm(12.95, 14.6, t)
        self.draw("07", t, mix(mix((.45, .26), (.40, .19), sm(10.7, 12.8, t)), (.66, .42), fol), 1.22 + .20 * sm(10.7, 12.8, t) + .12 * fol,
                  mix((.006, 0), (-.012, -.008), fol), .03, .3,
                  lays=(("07_arm.png", (x, .10 * x, 1., 1.), (.90, .70, 0., 0.)), ("07_puff.png", (x, .10 * x, 1 - e, 1. - .45 * e), (0., 0., .40, .165))), 
                  pulse=(.345 + .02 * e, .150 + .30 * fol, .07 + .06 * fol, .22 + .75 * math.exp(-max(t - 12.8, 0) / .45) * (t >= 12.8)))
        self.dots(2, 200, t, 1., (.340, .145), (.9, .6), t0=12.8)
        self.dots(1, 620, t, 1.15 * (t >= 12.8), (.345, .155), (.36, .29), (.58, .32), (.62, .52), 12.8)
        self.dots(3, 50, t, .5)

    def s5(self, t):   # フォークで雲を刺す: 村は枯れ、雲だけに色がある。溜めてから、16.0 (動画の 12.8) で刺す
        lift = sm(14.4, 15.5, t)
        dn = inn(15.62, 16.0, t, 2.6)
        rec = .10 * math.exp(-max(t - 16, 0) / .12) * math.sin(max(t - 16, 0) * 30) if t > 16 else 0.
        f = -.022 - .030 * lift + (.052 + .000 * lift) * dn + rec * .05
        hit = math.exp(-max(t - 16, 0) / .5) * (t >= 16)
        z = 1.30 + .10 * lift + .07 * out(16.0, 17.6, t)
        self.draw("08", t, mix((.60, .275), (.57, .240), sm(14.4, 16.2, t)), z, (.006 * (t - 16), 0), .03, .3,
                  lays=(("08_arm.png", (f, f * .72, 1., 1.), (.02, .20, 0., 0.)),), waterK=(.0012, .30, 3.), bright=1.02, barren=1., pulse=(.615, .232, .085, .10 + .85 * hit))
        self.dots(2, 320, t, 1.3, (.618, .232), (1., .5), t0=16.0)
        self.dots(5, 150, t, 1.0, (.615, .245), (.07, .17), t0=16.0)
        self.dots(3, 40, t, .5)

    def footage(self, t):
        path = pathlib.Path(self.cfg["game_footage"]).expanduser()
        if not path.is_absolute():
            path = HERE / path
        if self.cap is None:
            self.cap = cv2.VideoCapture(str(path))
            assert self.cap.isOpened(), f"ゲーム画面を開けません: {path}"
            self.capn, self.capf = -1, None
        want = int((t - TRANS[6][1] + self.cfg["game_footage_start"]) * self.cap.get(cv2.CAP_PROP_FPS) + .5)
        if want < self.capn or want > self.capn + 90:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, want)
            self.capn = want - 1
        while self.capn < want:
            ok, f = self.cap.read()
            if not ok:
                break                       # 尺が足りないときは最後の絵で止める
            self.capf, self.capn = f, self.capn + 1
        assert self.capf is not None, "ゲーム画面の開始位置が、動画の長さを超えています"
        f = self.capf
        h, w = f.shape[:2]                  # 16:9 に中央で切る
        if w * 9 > h * 16:
            x = (w - h * 16 // 9) // 2
            f = f[:, x:x + h * 16 // 9]
        else:
            y = (h - w * 9 // 16) // 2
            f = f[y:y + w * 9 // 16]
        x = self._tex(cv2.cvtColor(f, cv2.COLOR_BGR2RGB), 3)
        self.tex.setdefault("flat_d.png", self._tex(np.zeros((4, 4), np.uint8), 1))
        self.tex["flat.jpg"] = x
        self.draw("flat", t, (.5, .28), 1., sat=.92, warm=.35)     # 色は絵巻に少しだけ寄せる
        x.release()

    # ゲーム画面が来るまでの絵: 口元から出た食べ物が、ゆっくり出てから加速して村へ届く
    FOOD = [("02_apple.png", .070, 17.8, 19.2, (.735, .355), .9), ("01_green.png", .084, 18.6, 20.0, (.495, .375), -.6), ("01_orange.png", .078, 19.2, 20.4, (.60, .335), .5),
            ("01_green.png", .080, 20.0, 21.4, (.70, .425), -.7), ("02_apple.png", .070, 20.7, 22.0, (.53, .335), .8)]

    def s6(self, t):
        if self.cfg["game_footage"]:
            return self.footage(t)
        k = (t - 17.3) / 5.4
        self.draw("08", t, mix((.63, .395), (.60, .365), k), 1.86 + .14 * k, (-.014 * (k - .5), 0), .05, .3, waterK=(.0016, .30, 3.4), bright=1.16, barren=1.,
                  bloom=[(*to, r * out(b - .03, b + .9, t, 2.6)) for (_, _, _, b, to, _), r in zip(self.FOOD, (.13, .15, .15, .17, .60))], pulse=(.6, .23, .10, .15))
        for nm, w, a, b, to, r in self.FOOD:
            fr = (.60, .462)
            def path(u):
                m = .16 * sm(0, .45, u) + .84 * inn(.40, 1, u, 2.0)
                return m, mix(fr[0], to[0], m), mix(fr[1], to[1], m) - .075 * math.sin(math.pi * min(m * 1.02, 1)) - .015 * sm(0, .4, u)
            for q in range(22):                 # 通った跡に金の粒を残す
                u = .12 + .86 * q / 21
                self.dots(2, 7, t, .9 * (t < b + .8), path(u)[1:], (.05, .10), t0=a + u * (b - a))
            if a < t < b:
                u = (t - a) / (b - a)
                m, px, py = path(u)
                self.spr(nm, (px, py), w * (1.10 - .72 * m), r * (u * 1.6 - .5), sm(0, .10, u), .25 * (1 - u))
            self.dots(2, 150, t, 1.2, to, (.55, .35), t0=b)
        self.dots(3, 40, t, .5)

    def s7(self, t):   # 海と魚: 魚が跳ねた所から色が戻る。打点ごとに跳ね、見上げていく
        k = sm(20.4, 24.4, t)
        self.draw("10", t, mix((.60, .345), (.655, .215), k), 1.42 - .06 * k, (.010 * (k - .5), .006 * k), .03, .3, waterK=(.0026, .285, 3.2), bright=.96, barren=1.,
                  bloom=[(.64, .33, .16 * out(20.8, 21.4, t, 2.4) + .80 * sm(21.4, 22.9, t))], pulse=(.80, .06, .16, .10))
        from prep import FISH
        base = (.625, .345)
        for i, (x0, y0, x1, y1) in enumerate(FISH):
            at = [20.8, 21.2, 21.4, 22.0, 22.2, 22.4, 22.8, 23.2, 23.4][i]
            if t < at - .14:
                continue
            u = out(at - .14, at + .34, t, 2.4)
            cx, cy = (x0 + x1) / 2560, (y0 + y1) / 2560
            bob = .0035 * math.sin(t * 3.1 + i * 1.7) * sm(at + .2, at + .8, t)
            self.spr(f"10_fish{i}.png", (mix(base[0], cx, u), mix(base[1], cy, u) - .03 * math.sin(math.pi * u) + bob),
                     (x1 - x0 + 7.5) / 1280 * (.45 + .55 * u), .55 * (1 - u) + .05 * math.sin(t * 5 + i), sm(at - .14, at - .02, t), .35 * (1 - u))
            self.dots(2, 36, t, .8, (base[0] + .02 * (i % 3 - 1), base[1]), (.32, .5), t0=at - .1)
        self.dots(3, 60, t, .8)

    def s8(self, t):   # 村人の喜び: 手の高さから、雨と光の空へ
        k = (t - 23.6) / 4.1
        self.draw("09", t, mix((.36, .275), (.47, .235), sm(0, 1, k)), 1.42 - .17 * sm(0, 1, k), (.026 * (k - .5), .006 * (.5 - k)), .04, .45,
                  waterK=(.0012, .36, 4.), pulse=(.86, .03, .22, .22 + .16 * min(beat(self.now), 1.2)), sat=1.05, warm=.25)
        self.dots(3, 190, t, 1.15)

    def s9(self, t):   # 栄える村: 引いて、呼びかけが出る時に止まる
        k = out(26.7, 30.4, t, 2.6)
        self.draw("03", t, mix((.62, .27), (.50, .237), k), 1.60 - .37 * k, (.022 * (1 - k), 0), .04 * (1 - k), .2, waterK=(.0012, .30, 2.4),
                  wind=.0008, sat=1.10, bright=1.03, warm=.2, pulse=(.832, .066, .10, .16 + .10 * min(beat(self.now), 1.2)))
        self.dots(3, 110, t, .9)
        self.dots(2, 260, t, 1.2, (.50, .245), (1.5, .25), t0=28.77)   # 題 (動画の 30.4)
        self.dots(2, 120, t, 1.0, (.50, .285), (1.3, .25), t0=30.37)   # 呼びかけ (動画の 32.0)

    # ---- 1 枚 ----
    def paper(self):
        self.c.clear(.80, .70, .53, 1.)

    def frame(self, t):
        i = max(n for n, c in enumerate(CUT) if t >= c - 1e-6)
        self.now = t
        # (絵, ずらし)。各カットの中の時刻は、動画の時刻 + ずらし で書いてある。
        S = [lambda t, f=f, d=d: f(t + d) for f, d in ((self.s0, 0), (self.s1, 0), (self.s2, 0), (self.s3, 0), (self.s5, 3.2), (self.s4, -3.2),
                                                       (self.s6, 0), (self.s7, -1.6), (self.s8, -1.6), (self.s9, -1.6))]
        tr = next(((n, *v) for n, v in TRANS.items() if v[1] <= t < v[2]), None)
        if t < 1.5:                                   # 冒頭は、巻物が開く
            tr = (0, 1, -.25, 1.5, (.5, .5))
        if tr:
            n, kind, a, b, cen = tr
            self.fb[0].use()
            S[n - 1](t) if n else self.paper()
            self.fb[1].use()
            S[n](t)
            self.fb[2].use()
            for u, x in enumerate((self.fb[0].color_attachments[0], self.fb[1].color_attachments[0], self.img("roller.png"))):
                x.use(u)
            k = (t - a) / (b - a)
            k = {1: sm(0, 1, k), 2: k, 3: k, 4: out(0, 1, k, 1.7), 5: k, 6: sm(0, 1, k) * .5 + k * .5}[kind]
            if n == 0:
                k = out(-.25, 1.5, t, 2.2)
            self.put(self.trans, A=0, B=1, roller=2, kind=kind, k=k, t=t, cen=cen)
            self.va[self.trans].render(moderngl.TRIANGLES, 3)
            src = self.fb[2]
        else:
            self.fb[0].use()
            S[i](t)
            src = self.fb[0]
        self.outfb.use()
        src.color_attachments[0].use(0)
        txt, ink, mist = self.blank, [(0, 1)] * 3, (0., 1., 0., 0.)
        if t >= 29.9:
            txt = self.end
            ink = [(1.05 * out(30.22, 30.58, t, 1.8), 0.), (1.05 * out(31.82, 32.18, t, 1.8), 0.), (0, 1)]
            mist = (.24, .68, .80 * sm(29.9, 30.4, t), .42)
        else:
            for a, b, at, x in self.lines:
                if a - .08 <= t < b + .2:
                    txt, ink = x, [(1.05 * out(a - .08, a + .42, t, 1.6), sm(b, b + .2, t)),
                                    (1.05 * out(at - .08, at + .30, t, 1.6), sm(b, b + .2, t)) if at else (0, 1), (0, 1)]
                    mist = (.855, .915, .74 * sm(a - .08, a + .2, t) * (1 - sm(b, b + .2, t)), .42)
        txt.use(1)
        rain = sm(25.5, 26.2, t) * (1 - sm(28.5, 29.1, t))
        self.put(self.final, src=0, txt=1, t=t, rain=rain, mist=mist, ink=ink, fade=1 - sm(FADE, DUR - .08, t))
        self.va[self.final].render(moderngl.TRIANGLES, 3)
        return np.frombuffer(self.outfb.read(components=3, alignment=1), np.uint8).reshape(self.H, self.W, 3)[::-1]


# ---- 音 ----
def audio(cfg, dst):
    sr = 48000
    n = round(DUR * sr)

    def load(p, ss=0.):
        p = pathlib.Path(p).expanduser()
        p = p if p.is_absolute() else HERE / p
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(ss), "-i", str(p), "-f", "f32le", "-ac", "2", "-ar", str(sr), "-"], capture_output=True, check=True).stdout
        return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()

    mixd = np.zeros((n, 2))
    if cfg["bgm"]:
        x = load(cfg["bgm"], cfg["bgm_start"])[:n].astype(np.float64)
        T = np.arange(len(x)) / sr
        # 曲の節が引いていく所で終える。次の節の頭が混ざらないように、鳴り出す前に消しきる。
        mixd[:len(x)] = x * (np.interp(T, [0, .004], [0, 1]) * np.cos(np.pi / 2 * np.clip((T - FADE - .3) / (DUR - .06 - FADE - .3), 0, 1)))[:, None]
    if cfg["narration"]:
        v = load(cfg["narration"])
        a = round(cfg["narration_start"] * sr)
        voice = np.zeros((n, 2))
        v = v[:max(n - a, 0)]
        voice[a:a + len(v)] = v * 10 ** (cfg["narration_gain_db"] / 20)
        hop = sr // 50                      # 声がある間だけ BGM を下げる
        e = np.sqrt(np.add.reduceat((voice ** 2).mean(1), np.arange(0, n, hop)) / hop) > 10 ** (-45 / 20)
        e = np.convolve(e.astype(float), np.ones(20) / 20, "same")
        g = np.interp(np.arange(n), np.arange(len(e)) * hop, 10 ** (cfg["duck_db"] * np.clip(e * 1.5, 0, 1) / 20))
        mixd = mixd * g[:, None] + voice
    pk = np.abs(mixd).max()
    if pk > .84:
        mixd *= .84 / pk
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f64le", "-ar", str(sr), "-ac", "2", "-i", "-",
                    "-af", "volume=3dB,alimiter=limit=0.84:level=disabled:latency=1", str(dst)], input=mixd.tobytes(), check=True)


def encode(cfg, a, b, dst):
    r, fps = Renderer(cfg), cfg["fps"]
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{r.W}x{r.H}", "-r", str(fps), "-i", "-",
           "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-profile:v", "high", "-preset", "veryfast", "-crf", "21",
           "-maxrate", "7M", "-bufsize", "10M", "-g", str(fps), "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", str(dst)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(a, b):
        p.stdin.write(r.frame(i / fps).tobytes())
    p.stdin.close()
    assert p.wait() == 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(HERE / "config.json"))
    ap.add_argument("--set", nargs="*", default=[], help="config の値を一時的に変える。例: lang=ja")
    ap.add_argument("--still", nargs="*", type=float)
    ap.add_argument("--range", nargs=2, type=float)
    ap.add_argument("--part", nargs=3, help=argparse.SUPPRESS)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("-o", default=str(HERE / "out/intro.mp4"))
    o = ap.parse_args()
    cfg = json.loads(pathlib.Path(o.config).read_text())
    for s in o.set:
        k, v = s.split("=", 1)
        try:
            v = json.loads(v)
        except ValueError:
            pass
        cfg[k] = v
    dst = pathlib.Path(o.o)
    dst.parent.mkdir(parents=True, exist_ok=True)
    fps = cfg["fps"]
    if o.still:
        r = Renderer(cfg)
        for t in o.still:
            cv2.imwrite(str(dst.parent / f"still_{t:05.2f}.png"), r.frame(t)[:, :, ::-1])
        return
    if o.part:
        return encode(cfg, int(o.part[0]), int(o.part[1]), o.part[2])
    if o.range:
        return encode(cfg, round(o.range[0] * fps), round(o.range[1] * fps), dst)
    # 区間に分けて同時に描き、つなぐ。粒も動きも時刻だけで決まるので、継ぎ目は出ない。
    n = round(DUR * fps)
    edge = [round(n * i / o.jobs / fps) * fps for i in range(o.jobs)] + [n]
    parts = [dst.with_name(f"{dst.stem}_part{i}.mp4") for i in range(o.jobs)]
    ps = [subprocess.Popen([sys.executable, __file__, "--config", o.config, "--set", *o.set, "--part", str(edge[i]), str(edge[i + 1]), str(parts[i])]) for i in range(o.jobs)]
    wav = dst.with_suffix(".wav")
    audio(cfg, wav)
    assert all([p.wait() == 0 for p in ps]), "描画に失敗しました"
    lst = dst.with_suffix(".txt")
    lst.write_text("".join(f"file '{p.resolve()}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-i", str(wav), "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(dst)], check=True)
    for p in [*parts, lst, wav]:
        p.unlink()
    print(dst)


if __name__ == "__main__":
    main()
