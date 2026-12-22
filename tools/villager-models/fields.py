"""海・草原・山の人 14 人の FBX と、色の絵を作ります。

使い方（リポジトリの一番上で動かします）:
  python tools/villager-models/fields.py [名前]

体・着物・髪の部品は、村の村人（build.py）と同じです。ここでは、仕事の道具と頭の形を足します。
頭の高さは 335 cm より低くします。頭上の印と重ならないようにするためです。
"""
import math
import sys

import numpy as np

import build
import fbx_io
import palette
from build import HEAD, OUT, PACK, TAU, Villager
from parts import ACCENT, CLOTH, HAIR, SECOND, STRAW, TROUSER, WHITE, bone, oval, smooth, unit

TORSO = bone("Torso")


class Worker(Villager):
    # ---------- 着付け ----------
    def working(self, sleeve=90, flare=21, hem=82, gaiters=WHITE, sandals=True, brow=(0.28, 1.0), collar=TROUSER):
        """股引をはいた、仕事着の一式です。"""
        self.skin(sleeve=sleeve, trousers=17, brow=brow)
        self.top(sleeve=sleeve, flare=flare)
        self.trousers(17)
        if gaiters is not None:
            self.gaiters(role=gaiters)
        if sandals:
            self.sandals()
        self.skirt(hem=hem)
        self.collar(role=collar, under=WHITE if collar != WHITE else None)
        self.obi(114, 131)

    def fringe(self, hem, length=9, role=STRAW, wide=(47.5, 35.5), gap=0.42):
        """藁や毛皮の、ぎざぎざの裾です。vest の裾に重ねます。"""
        for a in np.linspace(gap + 0.12, TAU - gap - 0.12, 22):
            x, z = oval(a, *wide)
            x1, z1 = oval(a, wide[0] + 2.5, wide[1] + 2.5)
            low = hem - length * (0.75 + 0.25 * math.cos(a * 11))
            weight = build.skirt_weight(118, 60)
            self.leaf((x * 0.985, hem + 7, z * 0.985 - 4.5), (x1, low, z1 - 4.5), 13, role, weight, (math.sin(a), 0, math.cos(a)), bend=0.5, tip=0.25, thickness=1.5)

    # ---------- 頭 ----------
    def bangs(self, spread=62):
        """額にかかる、短い前髪と横の髪です。"""
        self.combed(21, lambda a: -30 + 52 * smooth((0.5 + 0.5 * math.cos(math.radians(a))) * 1.15), (180, 62), 19, 4.2, lambda a: 1.5)

    def under_hat(self):
        """笠からはみ出さない、すその髪だけです。"""
        for i in range(21):
            a = 360 * (i + 0.5) / 21 - 180
            low = -30 + 52 * smooth((0.5 + 0.5 * math.cos(math.radians(a))) * 1.15)
            self.lock((a, 31), (a, min(low, 21)), 20, 4.0, lift=1.2, puff=1.0, steps=5)

    def ponytail(self, tie=ACCENT):
        """後ろで 1 つに束ねた髪です。"""
        root = self.scalp(180, 40, 2)
        path = [root, root + [0, 5, -10], root + [0, -6, -21], root + [0, -30, -25], root + [0, -54, -20]]
        self.mesh.tube(path, [(9, 8), (11, 9), (14, 10), (11, 8), (2.5, 2)], HAIR, bone("Head"), sides=10, up=(1, 0, 0), uv=((0, 0.95), (1, 0.2)))
        self.mesh.tube([root + [0, 0, -1], root + [0, 5.5, -8]], [(11, 10), (11, 10)], tie, bone("Head"), sides=10, up=(1, 0, 0), uv=((0, 0.3), (1, 0.8)))

    def bun(self):
        """低い位置で丸めた髪です。"""
        self.combed(27, lambda a: 33 - 28 * smooth(abs(a) / 80) - 40 * smooth((abs(a) - 70) / 80), (180, 28), 23, 4.6, lambda a: 2.5)
        at = self.scalp(180, 26, 8)
        self.ribbed(at, (17, 15, 13), HAIR, bone("Head"), ribs=7, sides=24)
        self.mesh.tube([at + [-25, 5, -4], at + [25, -3, -4]], [(1.5, 1.5)] * 2, STRAW, bone("Head"), sides=5)

    def cheek_wrap(self, role=WHITE, plain=False):
        """頬被りです。手ぬぐいで頭と頬を包み、あごの下で結びます。"""
        self.hood(front=30.0, side=-24.0, back=-40.0, role=role, plain=plain)
        chin = self.scalp(0, -58, 3)
        for s in (1, -1):
            path = [self.scalp(s * a, e, 4.5) for a, e in ((82, -16), (72, -34), (52, -50), (20, -59))]
            self.mesh.tube(path, [(9, 2.6), (7.5, 2.6), (5.5, 2.4), (4, 2.4)], role, bone("Head"), sides=6, uv=((0, 0.1), (1, 0.4)))
            self.leaf(chin, chin + [s * 13, -9, 7], 9, role, bone("Head"), (0, 0.3, 1), bend=1.5, uv=((0.3, 0.1), (0.4, 0.4)) if plain else ((0.3, 0.7), (0.4, 0.82)), thickness=1.4)
        self.ribbed(chin, (5.5, 5, 4.5), role, bone("Head"), ribs=3, sides=10, uv=((0, 0.1), (1, 0.45)))

    def worn_kasa(self, radius=69.0, low=282.0, peak=333.0):
        """かぶった菅笠と、あごのひもです。"""
        rows = []
        for r, t in ((0.02, 0.0), (0.22, 0.10), (0.5, 0.40), (0.78, 0.74), (1.0, 1.0)):
            y = peak + (low - peak) * t
            rows.append([[math.sin(a) * radius * r * (1 - 0.018 * (k % 2)), y + 5 * r * math.cos(a), math.cos(a) * radius * r - 1] for k, a in enumerate(np.linspace(0, TAU, 28, endpoint=False))])
        self.mesh.sheet(rows, STRAW, bone("Head"), thickness=2.4, closed=True, uv=((0, 0.05), (1, 0.98)), out=(0, 240, 0))
        for s in (1, -1):
            path = [self.scalp(s * a, e, 1.8) for a, e in ((84, 22), (82, -8), (70, -34), (38, -56), (0, -62))]
            self.mesh.tube(path, [(2.4, 1.6)] * 5, ACCENT, bone("Head"), sides=5, uv=((0, 0.4), (1, 0.6)))

    def tokin(self):
        """山伏が額に付ける、小さな黒い頭襟です。"""
        base = self.scalp(0, 47, 2)
        axis = unit(base - HEAD)
        side, up = np.array([1.0, 0, 0]), unit(np.cross(axis, (1, 0, 0)))
        ring = lambda h, r: [base + axis * h + (side * math.sin(a) + up * math.cos(a)) * r * (1 - 0.10 * (k % 2)) for k, a in enumerate(np.linspace(0, TAU, 12, endpoint=False))]
        self.mesh.sheet([ring(15, 0.1), ring(14, 8), ring(6, 13), ring(-3, 13.5)], HAIR, bone("Head"), closed=True, uv=((0, 0.1), (1, 0.9)), out=base - axis * 5)
        for s in (1, -1):
            path = [self.scalp(s * a, e, 6.5) for a, e in ((8, 43), (45, 36), (90, 20), (135, 4), (180, -6))]
            self.mesh.tube(path, [(2.4, 1.8)] * 5, ACCENT, bone("Head"), sides=5, uv=((0, 0.4), (1, 0.6)))

    # ---------- 道具 ----------
    def straps(self, role=STRAW):
        for s in (1, -1):
            self.strip([(s * 24, 196, -16), (s * 25, 207, 0), (s * 25, 194, 15), (s * 29, 172, 18), (s * 36, 154, 2), (s * 30, 146, -20)], 5.0, role, lift=5.0, thickness=1.8, steps=3, uv=((0, 0.8), (1, 0.95)))

    def back_basket(self, load=None):
        """背負い籠です。load は、中に入れる物の色です。"""
        c = np.array([0, 0, -48.0])
        ring = lambda y, a, b: [[c[0] + (x := oval(t, a, b, 3.0))[0] * (1 - 0.02 * (k % 2)), y, c[2] + x[1] * (1 - 0.02 * (k % 2))] for k, t in enumerate(np.linspace(0, TAU, 24, endpoint=False))]
        self.mesh.sheet([ring(192, 33, 21), ring(160, 29, 18.5), ring(128, 23, 15), ring(121, 20, 13), ring(121, 0.2, 0.2)], STRAW, TORSO, thickness=2.0, closed=True, uv=((0, 0.02), (1, 0.98)), out=(0, 158, -48))
        path = [ring(192, 33.5, 21.5)[k] for k in list(range(0, 24, 2)) + [0]]
        self.mesh.tube(path, [(3.0, 3.0)] * len(path), STRAW, TORSO, sides=6, cap=False, uv=((0, 0.85), (1, 0.95)))
        self.straps()
        if load == "魚":
            for x, turn, lean in ((-19, 0.3, -9), (-6, -1.2, -3), (7, 1.0, 4), (20, 0.15, 9)):
                self.fish(np.array([x, 214, -48 + 5 * turn]), np.array([-lean, -34, -4 * turn]))
        elif load == "草":
            for k in range(23):
                a = k * 2.399
                r = math.sqrt((k + 0.5) / 23)
                start = c + [math.sin(a) * r * 25, 182, math.cos(a) * r * 15]
                self.leaf(start, start + [math.sin(a) * r * 17, 34 - 10 * r, math.cos(a) * r * 14], 11, STRAW, TORSO, (math.sin(a), 0.2, math.cos(a) + 0.01), bend=3, tip=0.2, thickness=1.2, uv=((0.1, 0.1 + 0.05 * (k % 9)), (0.2, 0.4 + 0.05 * (k % 9))))

    def fish(self, tail, body, role=WHITE, weight=TORSO):
        """尾を下にした魚です。"""
        path = [tail + body * t for t in (0, 0.18, 0.45, 0.75, 1.0)]
        self.mesh.tube(path, [(1.6, 1.2), (4.0, 2.6), (7.6, 4.4), (6.6, 4.0), (1.6, 1.4)], role, weight, sides=8, uv=((0, 0.05), (1, 0.45)))
        self.leaf(tail + body * 0.1, tail - body * 0.24, 14, role, weight, (0, 0, 1), bend=0.5, thickness=1.2, uv=((0, 0.05), (1, 0.4)))
        self.mesh.tube([tail + body * t + [0, 0, -2.4] for t in (0.15, 0.5, 0.8)], [(1.6, 1.4), (4.4, 2.8), (2, 2)], ACCENT, weight, sides=6, uv=((0, 0.2), (1, 0.8)))

    def creel(self, side=-1):
        """腰に下げた魚籠です。"""
        weight = lambda p: {"Hips": 0.8, "Abdomen": 0.2}
        c = np.array([side * 41.0, 0, -17.0])
        ring = lambda y, r: [[c[0] + math.sin(a) * r * 0.8, y, c[2] + math.cos(a) * r] for a in np.linspace(0, TAU, 14, endpoint=False)]
        self.mesh.sheet([ring(121, 8), ring(116, 7), ring(110, 12), ring(98, 14), ring(90, 11), ring(89, 0.2)], STRAW, weight, thickness=1.5, closed=True, uv=((0, 0.05), (1, 0.98)), out=(c[0], 104, c[2]))
        self.mesh.tube([c + [0, 119, 7], c + [-side * 3, 126, 3], c + [0, 119, -7]], [(1.6, 1.6)] * 3, TROUSER, weight, sides=5, uv=((0, 0.4), (1, 0.6)))
        self.fish(c + [0, 114, 0], np.array([side * 3.0, 19, 2]), weight=weight)

    def coil(self, turns=3, role=STRAW, thick=3.4):
        """肩から反対の腰へ掛けた、縄や網の束です。"""
        base = np.array([(20, 206, 2), (10, 190, 18), (-6, 166, 25), (-24, 146, 24), (-38, 137, 4), (-31, 141, -22), (-8, 160, -28), (12, 184, -24), (22, 203, -10)], float)
        for k in range(turns):
            shift = (k - (turns - 1) / 2) * thick * 2.15
            loop = np.concatenate([base, base[:1]])
            tangent = np.gradient(np.concatenate([base[-1:], loop, base[1:2]]), axis=0)[1:-1]
            line = []
            for p, t in zip(loop, tangent):
                n = unit(np.array(self.cloth.tree.find_nearest(p)[1]))
                q = p + unit(np.cross(n, t)) * shift
                near, n, _, _ = self.cloth.tree.find_nearest(q)
                line.append(np.array(near) + unit(np.array(n)) * (thick + 1.5))
            dense = np.array([line[i] + (line[i + 1] - line[i]) * t / 5 for i in range(len(line) - 1) for t in range(5)] + [line[-1]])
            for _ in range(3):
                dense[1:-1] = (dense[:-2] + 2 * dense[1:-1] + dense[2:]) / 4
            twist = lambda i, a: 1 + 0.26 * math.cos(2 * (a - i * 0.62))
            self.mesh.tube(dense, [(thick, thick)] * len(dense), role, self.cloth.weight, sides=6, cap=False, uv=((0.1, 0.1), (0.9, 0.42)), section=twist)

    def firewood(self):
        """背負った薪の束です。"""
        for row, count in enumerate((5, 4, 3)):
            for k in range(count):
                x = 0.0
                y, z = 150 + row * 9.5, -30 - (k + row * 0.5) * 8.6
                tilt = 2.0 * math.sin(row * 5 + k * 3)
                self.mesh.tube([[x - 37 + tilt, y, z], [x + 37 + tilt, y + tilt * 0.6, z]], [(4.9, 4.9)] * 2, TROUSER if (row + k) % 3 == 0 else ACCENT, TORSO, sides=7, up=(0, 1, 0), uv=((0, 0.3), (1, 0.9)))
        for x in (-20, 20):
            loop = [(x, 144, -29), (x, 144, -72), (x, 158, -75), (x, 176, -62), (x, 178, -40), (x, 162, -27), (x, 144, -29)]
            self.mesh.tube(loop, [(2.2, 2.0)] * 7, STRAW, TORSO, sides=5, up=(1, 0, 0), cap=False, uv=((0, 0.8), (1, 0.95)))
        self.straps()

    def axe(self):
        """背中に差した斧です。"""
        a, b = np.array([-22.0, 196, -32]), np.array([24.0, 124, -38])
        self.mesh.tube([a, (a + b) / 2, b], [(3.0, 3.0)] * 3, ACCENT, TORSO, sides=7, up=(0, 0, 1), uv=((0, 0.2), (1, 0.7)))
        along = unit(b - a)
        side = np.array([-along[1], along[0], 0])
        head = b - along * 8
        grid = [[head + along * w * h + side * s + np.array([0, 0, d]) for h in (-1, 1)] for s, w, d in ((-7, 6, 0), (7, 7, 0), (25, 15, 0))]
        for d in (2.6, -2.6):
            taper = [[p + [0, 0, d * (1 - 0.8 * i / 2)] for p in line] for i, line in enumerate(grid)]
            self.mesh.sheet(taper, TROUSER if d > 0 else WHITE, TORSO, thickness=1.0, uv=((0, 0.1), (1, 0.4)), out=head - np.array([0, 0, d * 20]))

    def pompoms(self):
        """山伏の結袈裟です。首から下げた布に、丸い房を付けます。"""
        for s in (1, -1):
            self.strip([(s * 10, 209, -13), (s * 19, 207, 0), (s * 20, 190, 17), (s * 19, 165, 23), (s * 18, 140, 25)], 9.0, ACCENT, lift=4.0, thickness=2.0, steps=3)
            for x, y, z in ((21, 188, 24), (20, 160, 30)):
                self.ribbed((s * x, y, z), (8.5, 8.5, 7.5), SECOND, self.cloth.weight, ribs=9, sides=18, depth=0.14, uv=((0, 0.3), (0.12, 1)))
        self.strip([(0, 211, -14), (0, 190, -21), (0, 160, -24)], 10.0, ACCENT, lift=3.0, thickness=2.0, steps=3)
        self.ribbed((0, 172, -30), (8.5, 8.5, 7.5), SECOND, self.cloth.weight, ribs=9, sides=18, depth=0.14, uv=((0, 0.3), (0.12, 1)))

    def short_beard(self):
        """あごを覆う、短いひげです。"""
        for x in np.linspace(-1, 1, 11):
            end = self.scalp(x * 50, -50 - 8 * (1 - x * x), 5.5)
            path = [self.scalp(x * 66, -22 - 9 * (1 - x * x), 0.5), self.scalp(x * 58, -38 - 7 * (1 - x * x), 4.0), end + [0, -5 - 5 * (1 - x * x), 3]]
            self.mesh.tube(path, [(5.5, 2.5), (7.5, 4), (2.0, 1.5)], HAIR, bone("Head"), sides=6, uv=((0, 0.9), (1, 0.3)))


# ---------- 海 ----------
def ama(v):
    """海女です。白い磯着と朱の腰巻に、手ぬぐいをかぶり、魚籠を下げます。"""
    v.skin(sleeve=84, trousers=60, brow=(0.22, 0.85))
    v.top(sleeve=84, flare=21)
    v.skirt(hem=62, role=SECOND)
    v.skirt(hem=92, flare=1.35)
    v.collar(role=ACCENT, under=None)
    v.obi(115, 130)
    v.back_bow()
    for s in (1, -1):
        for k in range(4):
            v.lock((s * (4 + k * 3), 43 - k * 2), (s * (40 + k * 17), 20 - k * 13), 15, 4, lift=1.0, puff=2.5, tip=0.3)
    v.hood(plain=True)
    v.creel()


def boatman(v):
    """船頭です。菅笠をかぶり、藁の蓑を着ます。"""
    v.working()
    v.vest(hem=100, role=STRAW)
    v.fringe(136, wide=(43.5, 32.5))
    v.fringe(100)
    v.under_hat()
    v.worn_kasa()


def fisher(v):
    """漁師です。青海波の仕事着に、ねじり鉢巻をして、魚籠を下げます。"""
    v.working(sleeve=78, hem=88, gaiters=None, sandals=False, collar=WHITE)
    v.bangs()
    v.topknot((0, 312, -16))
    v.headband()
    v.creel()


def netter(v):
    """網を引く漁師です。髪を束ね、網の縄を肩に掛けます。"""
    v.working(sleeve=78, hem=88, gaiters=None, sandals=False)
    v.bangs()
    v.ponytail()
    v.coil(turns=3, role=WHITE, thick=3.4)


def old_fisher(v):
    """老いた漁師です。頬被りと白ひげで、縄を肩に掛けます。"""
    v.working(sleeve=92, hem=76, gaiters=None, brow=(0.42, 1.3), collar=WHITE)
    v.cheek_wrap(role=TROUSER, plain=True)
    v.beard()
    v.coil(turns=3)


def fishwife(v):
    """魚売りです。前掛けをして、魚を入れた籠を背負います。"""
    v.working(sleeve=80, flare=22, hem=62, brow=(0.22, 0.85), collar=WHITE)
    v.apron(hem=68)
    v.bun()
    v.headband()
    v.back_basket("魚")


def headman(v):
    """網元です。長着に袖無しを羽織り、短いひげがあります。"""
    v.skin(sleeve=106, trousers=17, brow=(0.12, 1.25))
    v.top(sleeve=106, flare=22)
    v.trousers(17)
    v.sandals()
    v.skirt(hem=58)
    v.collar(role=WHITE, under=None)
    v.obi(114, 131)
    v.vest(hem=92)
    v.bangs()
    v.topknot((0, 312, -16), length=1.1)
    v.short_beard()


# ---------- 草原 ----------
def herder(v):
    """牛飼いです。菅笠をかぶり、牛を引く縄を肩に掛けます。"""
    v.working()
    v.coil(turns=3)
    v.under_hat()
    v.worn_kasa()


def herd_girl(v):
    """牧の娘です。髪を後ろで束ね、短い前掛けをします。"""
    v.working(sleeve=84, flare=23, hem=60, brow=(0.22, 0.8), collar=WHITE)
    v.apron(hem=84)
    v.back_bow(role=SECOND)
    v.combed(22, lambda a: 33 - 28 * smooth(abs(a) / 80) - 40 * smooth((abs(a) - 70) / 80), (180, 44), 19, 4.8, lambda a: 3.0)
    v.ponytail(tie=WHITE)


def grass_cutter(v):
    """草刈りの人です。頬被りをして、草を入れた籠を背負います。"""
    v.working(hem=78)
    v.cheek_wrap()
    v.back_basket("草")


def groom(v):
    """馬子です。紺の袖無しを着て、束ねた髪に鉢巻をします。"""
    v.working(sleeve=86, hem=84)
    v.vest(hem=98)
    v.bangs()
    v.ponytail()
    v.headband()


# ---------- 山 ----------
def woodcutter(v):
    """木こりです。毛皮の袖無しを着て、頬被りをし、斧を背負います。"""
    v.working(hem=80)
    v.vest(hem=100)
    v.fringe(100, length=7, role=SECOND)
    v.cheek_wrap(role=ACCENT, plain=True)
    v.axe()


def yamabushi(v):
    """山伏です。白い装束に、頭襟と、丸い房の結袈裟を着けます。"""
    v.working(sleeve=108, flare=27, hem=66, gaiters=ACCENT, brow=(0.05, 1.25), collar=WHITE)
    v.pompoms()
    v.combed(24, lambda a: 44 - 30 * smooth(abs(a) / 90) - 40 * smooth((abs(a) - 80) / 80), (180, 58), 20, 4.4, lambda a: 2.0)
    v.tokin()
    v.short_beard()


def charcoal_woman(v):
    """炭焼きの老女です。白髪を丸め、薪の束を背負います。"""
    v.skin(sleeve=88, trousers=17, brow=(0.36, 1.1), brow_role=HAIR)
    v.top(sleeve=88, flare=21)
    v.trousers(17)
    v.gaiters(role=TROUSER)
    v.sandals()
    v.skirt(hem=58)
    v.collar(role=WHITE, under=None)
    v.obi(114, 131)
    v.apron(hem=72)
    v.bun()
    v.firewood()


# 名前: (作り方, 染め)。染めは、Villager_<染め>.mat の名前です。
PEOPLE = {
    "Sea_Ama": (ama, "Kinari"), "Sea_Boatman": (boatman, "Indigo"), "Sea_Fisher": (fisher, "Tide"), "Sea_Netter": (netter, "Tide"),
    "Sea_OldFisher": (old_fisher, "Ink"), "Sea_Fishwife": (fishwife, "Madder"), "Sea_Headman": (headman, "Teal"),
    "Grass_Herder": (herder, "Persimmon"), "Grass_HerdGirl": (herd_girl, "Madder"), "Grass_Cutter": (grass_cutter, "Indigo"), "Grass_Groom": (groom, "Persimmon"),
    "Mount_Woodcutter": (woodcutter, "Pine"), "Mount_Yamabushi": (yamabushi, "Kinari"), "Mount_CharcoalWoman": (charcoal_woman, "Ink"),
}

if __name__ == "__main__":
    palette.draw(palette.FIELDS).save(f"{OUT}/Villager_Palette_Fields.png")
    for name, (make, _) in PEOPLE.items():
        if len(sys.argv) > 1 and name not in sys.argv[1:]:
            continue
        person = Worker()
        make(person)
        person.save(f"Villager_{name}", fbx_io.read(f"{PACK}/Casual_Male.fbx")[0])
