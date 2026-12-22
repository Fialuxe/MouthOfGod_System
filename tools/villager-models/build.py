"""和風の村人 4 人の FBX と、色の絵を作ります。

使い方（リポジトリの一番上で動かします）:
  pip install bpy numpy pillow
  python tools/villager-models/build.py

顔・手足・上半身の服の土台は、Quaternius の Kimono_Male と BaseCharacter（CC0 1.0）です。
骨組みは Casual_Male.fbx のままにします。Villager.controller の動きが、この骨組みに合わせてあるためです。
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fbx_io
import palette
from parts import (ACCENT, CLOTH, HAIR, SECOND, SKIN, STRAW, TROUSER, WHITE, Mesh, Surface, bone, oval, skirt_weight, smooth, unit)

PACK = "Assets/ArtisticResources/ThirdParty/Quaternius/Ultimate Animated Character Pack - Nov 2019/FBX"
OUT = "Assets/ArtisticResources/Original"
HEAD = np.array([0, 258.0, 0])
TAU = 2 * math.pi


class Villager:
    def __init__(self):
        self.kimono = fbx_io.read(f"{PACK}/Kimono_Male.fbx")[1]
        self.body = fbx_io.read(f"{PACK}/BaseCharacter.fbx")[1]
        self.mesh = Mesh()
        self.head = Surface(*self._subset(self.body, lambda c, m: m == "Skin" and c[1] > 205))
        self.legs = Surface(*self._subset(self.body, lambda c, m: m == "Skin" and c[1] < 100))
        self.cloth = Surface(*self._subset(self.kimono, lambda c, m: m == "Clothes" or m == "Band" and c[1] < 200))

    @staticmethod
    def _subset(source, keep):
        faces = [f for f, m in zip(source["f"], source["m"]) if keep(source["v"][f].mean(axis=0), m)]
        used = sorted({i for f in faces for i in f})
        to = {i: k for k, i in enumerate(used)}
        return source["v"][used], [[to[i] for i in f] for f in faces], [source["w"][i] for i in used]

    def _copy(self, source, keep, role, uv, move=lambda p: p):
        v, faces, w = self._subset(source, keep)
        moved = np.array([move(p.copy()) for p in v])
        lookup = {tuple(p): x for p, x in zip(moved, w)}
        self.mesh.add(moved, faces, role, [uv(p) for p in moved], lambda p: lookup[tuple(p)])

    # ---------- 体 ----------
    def skin(self, sleeve, trousers, brow=(0.0, 1.0), brow_role=SKIN):
        """見えている肌と、目・眉です。sleeve は袖口の位置、trousers は股引の裾の高さです。"""
        tone = lambda p: (0.5, 0.35 + 0.6 * smooth(p[1] / 320))
        self._copy(self.kimono, lambda c, m: m == "Skin" and (c[1] > 100 or trousers < 25), SKIN, tone)
        self._copy(self.body, lambda c, m: m == "Skin" and sleeve - 14 < abs(c[0]) < 126 and c[1] > 150, SKIN, tone)
        if trousers >= 25:
            self._copy(self.body, lambda c, m: m == "Skin" and c[1] < trousers + 12, SKIN, tone)
        turn, scale = brow

        def soften(p):
            """怒って見える眉を、外側が下がったやさしい形にします。"""
            if p[1] < 266:
                return p
            side = math.copysign(1, p[0])
            along = abs(p[0]) - 25.5
            return np.array([side * (25.5 + along * scale), 271.5 + (p[1] - 271.5) * scale - turn * along - 1, p[2] + (scale - 1) * 6])

        self._copy(self.kimono, lambda c, m: m == "Face" and c[1] < 266, SKIN, lambda p: (0.5, 0.06))
        self._copy(self.kimono, lambda c, m: m == "Face" and c[1] > 266, brow_role, lambda p: (0.5, 0.06 if brow_role == SKIN else 0.8), soften)

    def top(self, sleeve, flare, role=CLOTH):
        """着物の上半身です。sleeve は袖口の位置、flare は袖口の広がりです。"""

        def shape(p):
            x = abs(p[0])
            if x > 40:
                t = (min(x, 122) - 40) / (122 - 40)
                q = p.copy()
                q[0] = math.copysign(40 + t * (sleeve - 40), p[0])
                ring = np.array([p[1] - 189, p[2]])
                angle = math.atan2(ring[1], ring[0])
                r = 14.5 + (flare - 14.5) * smooth(t)
                q[1], q[2] = 189 + math.cos(angle) * r, math.sin(angle) * r * 0.95
                k = smooth((x - 40) / 14)
                return p * (1 - k) + q * k
            if p[1] < 175:
                p[[0, 2]] *= 1.05
            return p

        # 柄は前後で折り返し、継ぎ目を出しません。身頃と袖は、縫い目で分けます。
        on_body = lambda p: (abs(math.atan2(p[0], p[2])) / math.pi, (p[1] - 90) / 125)
        on_sleeve = lambda p: (abs(math.atan2(p[2], p[1] - 189)) / math.pi * 0.7, 0.93 - (abs(p[0]) - 30) / 125)

        chest = lambda c: c[2] > 0 and abs(c[0]) < (c[1] - 166) * 0.42
        self._copy(self.kimono, lambda c, m: m == "Clothes" and c[1] > 125 and abs(c[0]) < 36 and not chest(c), role, on_body, shape)
        self._copy(self.kimono, lambda c, m: m == "Clothes" and c[1] > 125 and abs(c[0]) >= 36, role, on_sleeve, shape)
        self._copy(self.kimono, lambda c, m: m == "Clothes" and c[1] > 125 and chest(c), SKIN, lambda p: (0.5, 0.75), shape)
        for side in (1, -1):  # 袖口の裏地です。中が空洞に見えないよう、奥まで続けます
            ring = lambda x, r: [[side * x, 189 + math.cos(a) * r, math.sin(a) * r * 0.95] for a in np.linspace(0, TAU, 14, endpoint=False)]
            self.mesh.sheet([ring(sleeve - 1, flare * 1.04), ring(sleeve + 2.5, flare * 1.06), ring(sleeve + 2.5, flare * 0.9), ring(sleeve - 10, 12.0)],
                            WHITE, lambda p: self.cloth.weight(np.array([math.copysign(min(abs(p[0]), 119), p[0]), 189, 0])),
                            closed=True, uv=((0, 0.1), (1, 0.4)), out=(side * (sleeve - 5), 189, 0))

    def trousers(self, hem, role=TROUSER):
        """股引です。元のズボンの広がった裾を、脚に沿わせて細くします。"""

        def shape(p):
            if p[1] > 78:
                return p
            axis = np.array([math.copysign(26.2, p[0]), -2.5])
            k = smooth((78 - p[1]) / 25)
            d = np.array([p[0], p[2]]) - axis
            slim = axis + d / max(np.linalg.norm(d), 1e-6) * (8.6 + 4.4 * smooth((p[1] - 46) / 25))
            y = max(p[1], hem + (p[1] - 17) * 0.4) if p[1] < hem + 10 else p[1]
            xz = np.array([p[0], p[2]]) * (1 - k) + slim * k
            return np.array([xz[0], y, xz[1]])

        self._copy(self.kimono, lambda c, m: m == "Clothes" and c[1] < 125, role, lambda p: (0.5, p[1] / 125), shape)

    def gaiters(self, role=WHITE):
        """脚絆です。すねに巻いた布と、上下のひもです。"""
        for side, name in ((1, "L"), (-1, "R")):
            def ring(y, r):
                return [[side * 26.6 + math.sin(a) * r, y, -3 + math.cos(a) * r * 1.02] for a in np.linspace(0, TAU, 12, endpoint=False)]
            weight = lambda p, n=name: {f"LowerLeg.{n}": 1.0} if p[1] > 20 else {f"LowerLeg.{n}": 0.5, f"Foot.{n}": 0.5}
            self.mesh.sheet([ring(46, 10.5), ring(47, 12.6), ring(34, 13.0), ring(18, 11.8), ring(17, 9.0)], role, weight,
                            closed=True, uv=((0, 0.05), (1, 0.45)), out=(side * 26.6, 32, -3))
            for y, r in ((42, 14.3), (22, 13.8)):
                self.mesh.sheet([ring(y + 2, r - 1.5), ring(y + 1.5, r), ring(y - 1.5, r), ring(y - 2, r - 1.5)], TROUSER, weight,
                                closed=True, uv=((0, 0.4), (1, 0.6)), out=(side * 26.6, y, -3))

    def sandals(self):
        """草鞋です。底と、甲で交わる緒です。"""
        for side, name in ((1, "L"), (-1, "R")):
            weight = bone(f"Foot.{name}")
            x = side * 26.6
            ring = lambda y, s: [[x + oval(a, 10.5 * s, 1)[0], y, -2.5 + oval(a, 1, 16.5 * s)[1]] for a in np.linspace(0, TAU, 14, endpoint=False)]
            self.mesh.sheet([ring(2.5, 0.01), ring(2.5, 0.92), ring(1.5, 1.0), ring(-1.2, 1.0), ring(-1.9, 0.92), ring(-1.9, 0.01)], STRAW, weight,
                            closed=True, uv=((0, 0), (1, 1)), out=(x, 0.3, -2.5))
            for start, end in (((-8, 3, -6), (4, 9, 8)), ((8, 3, -6), (-4, 9, 8))):
                path = [np.array([x, 0, -2.5]) + np.array(start) * (1 - t) + np.array(end) * t + np.array([0, 9 * math.sin(math.pi * t) * 0.6, 0]) for t in np.linspace(0, 1, 5)]
                self.mesh.tube(path, [(1.9, 1.6)] * 5, TROUSER, weight, sides=5, uv=((0.1, 0.3), (0.9, 0.7)))

    # ---------- 着物 ----------
    def skirt(self, hem, flare=1.0, overlap=0.42, role=CLOTH, top=127.0, split=0.0):
        """帯から下の布です。本人の左側（+X）を上に重ねます。右が上だと、死に装束の着方になるためです。"""
        rows, cols = max(4, int((top - hem) / 16) + 2), 27
        grid = []
        for r in range(rows):
            t = r / (rows - 1)
            y = top + (hem - top) * t
            wide = 38.5 + (7.5 * smooth(t * 1.7) + 2.5 * t) * flare
            deep = 27.5 + (4.5 * smooth(t * 1.5) + 1.0 * t) * flare
            line = []
            for c in range(cols):
                s = c / (cols - 1)
                a = overlap - s * (TAU + 2 * overlap)
                lift = -2.2 * (1 - smooth(s / 0.14)) + 2.2 * smooth((s - 0.84) / 0.14)
                fold = (1.3 * math.cos(a * 7) + 0.7 * math.cos(a * 11 + 1)) * smooth(t * 1.2)
                x, z = oval(a, wide + lift + fold, deep + lift + fold)
                raise_ = 3.0 * smooth((s - 0.9) / 0.1) * t  # 上前の端は、少し引き上げて着ます
                line.append([x, y + raise_, z - 5.0 + 3.0 * smooth((y - 95) / 30) * -0.6])
            grid.append(line)
        self.mesh.sheet(grid, role, skirt_weight(top - 6, hem), thickness=2.0, inner=WHITE, uv=((0, 0.02), (1, 0.55)), out=(0, (top + hem) / 2, -5), mirror=True)

    def strip(self, points, width, role, lift=2.0, thickness=2.0, steps=6, uv=((0, 0.1), (1, 0.45)), surface=None, weight=None, up=None):
        """表面に沿った帯状の布です。衿・たすき・ひもに使います。点は、体の外から見た位置で渡します。"""
        surface = surface or self.cloth
        points = np.asarray(points, float)
        dense = [points[i] + (points[i + 1] - points[i]) * k / steps for i in range(len(points) - 1) for k in range(steps)] + [points[-1]]
        dense = np.array(dense)
        for _ in range(2):
            dense[1:-1] = (dense[:-2] + dense[1:-1] * 2 + dense[2:]) / 4
        tangent = np.gradient(dense, axis=0)
        left, right = [], []
        for p, t in zip(dense, tangent):
            hit, normal, _, _ = surface.tree.find_nearest(p)
            normal = unit(normal) if up is None else unit(up)
            side = unit(np.cross(normal, unit(t)))
            for bucket, sign in ((left, 1), (right, -1)):
                q = p + side * sign * width / 2
                near, n, _, _ = surface.tree.find_nearest(q)
                bucket.append(np.array(near) + unit(n) * (lift + thickness))
        self.mesh.sheet([left, right], role, weight or surface.weight, thickness=thickness, uv=uv, out=(0, 160, 0))

    def collar(self, role=TROUSER, width=9.0, under=WHITE):
        """右前の衿です。正面から見て「y」の字に重なります。under は、内側からのぞく襦袢の衿です。"""
        upper = [(13, 207, 2), (12, 199, 15), (6, 183, 21), (-3, 167, 22), (-13, 149, 22), (-20, 131, 23)]
        lower = [(-x, y, z) for x, y, z in upper[:3]] + [(-1, 174, 22)]
        neck = [(13, 207, 2), (13, 208, -6), (8, 209, -13), (0, 210, -15), (-8, 209, -13), (-13, 208, -6), (-13, 207, 2)]
        if under is not None:
            inside = lambda line: [(x - math.copysign(4.2, line[0][0]), y + 2.0, z) for x, y, z in line]
            self.strip(inside(lower), width * 0.8, under, lift=0.0, thickness=1.2, steps=3)
            self.strip(inside(upper[:4]), width * 0.8, under, lift=0.5, thickness=1.2, steps=3)
        self.strip(lower, width, role, lift=0.8, steps=4)
        self.strip(upper, width, role, lift=2.0, steps=4)
        self.strip(neck, width, role, lift=1.2, steps=2)

    def obi(self, low, high, role=ACCENT, bulge=2.0):
        """帯です。"""
        def ring(y, extra):
            return [[(x := oval(a, 39 + extra, 27.5 + extra))[0], y, x[1] - 4.5] for a in np.linspace(0, TAU, 24, endpoint=False)]
        middle = (low + high) / 2
        self.mesh.sheet([ring(high - 0.5, -7), ring(high, bulge), ring(middle, bulge + 1.6), ring(low, bulge), ring(low + 0.5, -7)], role,
                        lambda p: self.cloth.weight(np.array([p[0] * 0.9, p[1], p[2] * 0.9])), closed=True, uv=((0, 0.2), (1, 0.9)), out=(0, middle, -5))

    def leaf(self, start, end, width, role, weight, normal, bend=4.0, uv=((0, 0.2), (1, 0.8)), tip=1.0, thickness=2.0):
        """ひもや手ぬぐいの端です。先へ広がる、少し曲がった布です。"""
        start, end = np.asarray(start, float), np.asarray(end, float)
        normal = unit(normal)
        side = unit(np.cross(normal, end - start))
        grid = []
        for t in np.linspace(0, 1, 5):
            p = start + (end - start) * t + normal * bend * math.sin(math.pi * t)
            w = width * (0.6 + (tip - 0.6) * smooth(t * 1.6)) / 2
            grid.append([p - side * w, p + normal * 0.8, p + side * w])
        self.mesh.sheet(grid, role, weight, thickness=thickness, uv=uv, out=np.mean(grid, axis=(0, 1)) - normal * 9)

    # ---------- 頭 ----------
    def scalp(self, azimuth, elevation, lift):
        a, e = math.radians(azimuth), math.radians(elevation)
        direction = (math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e))
        return self.head.ray(HEAD, direction, lift)

    def lock(self, start, end, width, height, lift=1.0, puff=0.0, steps=7, tip=0.45, role=HAIR, shade=(0.1, 0.95)):
        """頭に沿った、断面が山形の髪の束です。start と end は（正面から左回りの角度, 仰角）です。"""
        def direction(at):
            a, e = map(math.radians, at)
            return np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)])
        d0, d1 = direction(start), direction(end)
        omega = math.acos(np.clip(np.dot(d0, d1), -1, 1))
        path = []
        for t in np.linspace(0, 1, steps):
            d = (d0 * math.sin((1 - t) * omega) + d1 * math.sin(t * omega)) / math.sin(omega)
            path.append(self.head.ray(HEAD, d, lift + puff * math.sin(math.pi * min(t * 1.25, 1))))
        path = np.array(path)
        tangent = np.gradient(path, axis=0)
        grid = []
        for i, t in enumerate(np.linspace(0, 1, steps)):
            n = unit(path[i] - HEAD)
            side = unit(np.cross(n, tangent[i]))
            w = width / 2 * (0.55 + 0.45 * smooth(t * 5)) * (1 - (1 - tip) * smooth((t - 0.35) / 0.65))
            h = height * (0.35 + 0.65 * smooth(t * 5))
            grid.append([path[i] - side * w - n * 4.0, path[i] - side * w * 0.62 + n * h * 0.72, path[i] + n * h, path[i] + side * w * 0.62 + n * h * 0.72, path[i] + side * w - n * 4.0])
        self.mesh.sheet(grid, role, bone("Head"), uv=((0, shade[0]), (1, shade[1])), out=HEAD)

    def ribbed(self, center, radii, role, weight, ribs=9, depth=0.09, tilt=0.0, uv=((0, 0.2), (1, 1)), sides=36):
        """筋の入った丸い塊です。まげに使います。"""
        rows = []
        for e in np.linspace(math.pi / 2 - 0.05, -math.pi / 2 + 0.05, 9 if sides > 12 else 6):
            line = []
            for a in np.linspace(0, TAU, sides, endpoint=False):
                k = 1 - depth * abs(math.sin(a * ribs / 2)) * math.cos(e)
                p = np.array([math.sin(a) * math.cos(e) * radii[0] * k, math.sin(e) * radii[1], math.cos(a) * math.cos(e) * radii[2] * k])
                p[1], p[2] = p[1] * math.cos(tilt) - p[2] * math.sin(tilt), p[1] * math.sin(tilt) + p[2] * math.cos(tilt)
                line.append(np.asarray(center) + p)
            rows.append(line)
        self.mesh.sheet(rows, role, weight, closed=True, uv=uv, out=center)

    def headband(self, height=19.0, slope=8.0):
        """ねじり鉢巻です。2 本をより合わせた形にし、結び目を額の横に出します。"""
        path = []
        for a in np.linspace(0, TAU, 37):
            e = height + slope * math.cos(a)
            path.append(self.scalp(math.degrees(a), e, 4.4))
        twist = lambda i, a: 1 + 0.30 * math.cos(2 * (a - i * math.pi * 9 / 36))
        self.mesh.tube(path, [(5.6, 5.6)] * len(path), WHITE, bone("Head"), sides=6, cap=False, uv=((0.1, 0.08), (0.9, 0.42)), section=twist)
        knot = self.scalp(28, height + slope + 1, 9)
        self.ribbed(knot, (7, 6.5, 6), WHITE, bone("Head"), ribs=3, sides=10, uv=((0, 0.1), (1, 0.45)))
        for end in ((14, 19, 5), (22, 8, 2)):
            self.leaf(knot, knot + np.array(end), 11, WHITE, bone("Head"), (0, 0.2, 1), bend=2, uv=((0, 0.1), (1, 0.45)), thickness=1.6)

    def topknot(self, at, length=1.0):
        """まげです。元結で縛った根元から、前へ倒します。"""
        at = np.asarray(at, float)
        path = [at + np.array(p) * length for p in ((0, 0, 0), (0, 9, -3), (0, 15, 1), (0, 15, 10), (0, 11, 18))]
        self.mesh.tube(path, [(6, 5), (5.2, 4.6), (6.8, 5), (7.6, 4.4), (5.4, 2.6)], HAIR, bone("Head"), sides=10, uv=((0, 0.3), (1, 1)))
        self.mesh.tube([at + np.array([0, 5, -2]), at + np.array([0, 9.5, -3])], [(6.9, 6.1), (6.9, 6.1)], WHITE, bone("Head"), sides=10, uv=((0, 0.1), (1, 0.4)))

    def combed(self, count, hairline, target, width, height, puff, skip=lambda a: False):
        """生え際から target へなで上げた髪です。hairline は、角度から生え際の仰角を返します。"""
        for i in range(count):
            a = 360 * (i + 0.5) / count - 180
            if not skip(a):
                self.lock((a, hairline(a)), target, width, height, lift=1.2, puff=puff(a))

    def hood(self, front=30.0, side=0.0, back=-38.0, role=WHITE, plain=False):
        """姉さん被りの手ぬぐいです。額で折り返し、後ろへ垂らして、うなじで結びます。plain なら無地です。"""
        cols, grid = 28, []
        for r, t in enumerate(np.linspace(0, 1, 9)):
            line = []
            for a in np.linspace(-180, 180, cols, endpoint=False):
                f = math.cos(math.radians(a))
                low = side + (front - side) * smooth(f) if f > 0 else side + (back - side) * smooth(-f)
                e = 89.8 + (low - 89.8) * t
                bun = 13 * math.exp(-((abs(a) - 180) / 48) ** 2 - ((e - 30) / 24) ** 2)
                crease = 3.0 * math.cos(math.radians(a * 7 + 20)) * smooth(t * 1.2) * (0.35 + 0.65 * smooth(-f + 0.4))
                gather = -2.0 * smooth(-f) * smooth((t - 0.72) / 0.2)
                line.append(self.scalp(a, e, 6.5 + bun + crease + gather + 2.0 * smooth((t - 0.75) / 0.25) * smooth(f + 0.3)))
            grid.append(line)
        # 柄は、頭のてっぺんから平らに広げます。体験者は上から見るので、つむじで柄が伸びないようにするためです。
        def dots(p):
            d = p - HEAD
            flat = math.hypot(d[0], d[2]) or 1.0
            reach = math.atan2(flat, d[1]) / math.radians(150)
            return 0.5 + 0.5 * reach * d[0] / flat, (0.3 + 0.12 * reach * d[2] / flat if plain else 0.77 + 0.21 * reach * d[2] / flat)

        self.mesh.sheet(grid, role, bone("Head"), thickness=1.8, closed=True, uv=dots, out=HEAD)
        fold = [self.scalp(a, side + (front - side) * smooth(math.cos(math.radians(a))) + 5, 7.5) for a in np.linspace(-88, 88, 15)]
        self.mesh.tube(fold, [(5.0, 2.4)] * 15, role, bone("Head"), sides=6, uv=((0, 0.1), (1, 0.4)))
        nape = self.scalp(180, back + 6, 7)
        self.ribbed(nape, (8, 6, 6), role, bone("Head"), ribs=3, sides=10, uv=((0, 0.1), (1, 0.45)))
        for x in (-1, 1):
            self.leaf(nape, nape + [x * 25, -14, -12], 19, role, bone("Head"), (0, 0.4, -1), bend=3, uv=((0.3, 0.1), (0.45, 0.4)) if plain else ((0.3, 0.7), (0.45, 0.86)), thickness=1.6)

    def tasuki(self):
        """袖をからげる、たすきです。背中で交わります。"""
        for s in (1, -1):
            path = [(s * 34, 158, 6), (s * 35, 172, 15), (s * 30, 192, 15), (s * 27, 207, 0), (s * 22, 196, -17), (0, 172, -21), (-s * 20, 152, -22), (-s * 33, 150, -12), (-s * 36, 158, 4)]
            self.strip(path, 6.5, WHITE, lift=1.0 + (s > 0) * 1.2, thickness=2.0, steps=3)

    def apron(self, hem, role=SECOND):
        """前掛けです。帯の上から結び、膝の上まで下げます。"""
        grid = []
        for t in np.linspace(0, 1, 6):
            y = 126 + (hem - 126) * t
            line = []
            for a in np.linspace(-1.0, 1.0, 11):
                x, z = oval(a, 38 + 8.5 * smooth(t * 1.7) + 3.6, 27.5 + 6 * smooth(t * 1.5) + 4.6 + 0.9 * math.cos(a * 9) * t)
                line.append([x, y, z - 4.5])
            grid.append(line)
        self.mesh.sheet(grid, role, skirt_weight(121, hem), thickness=1.8, uv=((0, 0.02), (1, 0.98)), out=(0, 95, -5))

    def back_bow(self, y=126.0, role=ACCENT):
        """帯の背中の結びです。"""
        weight = lambda p: {"Abdomen": 0.75, "Hips": 0.25}
        c = np.array([0, y, -35.0])
        for s in (1, -1):
            self.mesh.tube([c, c + [s * 9, 4, -4], c + [s * 20, 7, -4], c + [s * 27, 5, -1]], [(4, 4), (8, 5.5), (12, 5.5), (10.5, 3)], role, weight,
                           sides=8, up=(0, 0, 1), uv=((0, 0.3), (1, 1)))
            self.leaf(c + [s * 3, -3, -3], c + [s * 11, -31, -5], 13, role, weight, (0, 0, -1), bend=2.5)
        self.ribbed(c + [0, 2, -4], (6.5, 8, 5.5), role, weight, ribs=3, sides=10)

    def vest(self, hem=100.0, role=SECOND):
        """袖無しです。前を開け、帯の上へ羽織ります。"""
        v, faces, w = self._subset(self.kimono, lambda c, m: m == "Clothes" and c[1] > 125 and abs(c[0]) < 37 and not (c[2] > 0 and abs(c[0]) < 13))
        normal = np.zeros_like(v)
        for f in faces:
            p = v[f]
            for i in f:
                normal[i] += np.cross(p, np.roll(p, -1, axis=0)).sum(axis=0)
        normal /= np.linalg.norm(normal, axis=1, keepdims=True)
        sign = 1 if (normal * (v - [0, 165, -2])).sum() > 0 else -1
        outer = v * [1.05, 1, 1.05] + normal * sign * 5.0
        lookup = {tuple(p): x for p, x in zip(np.concatenate([outer, v]), w + w)}
        coords = [(abs(math.atan2(p[0], p[2])) / math.pi, (p[1] - 85) / 130) for p in outer]
        self.mesh.add(outer, faces, role, coords, lambda p: lookup[tuple(p)])
        count = {}
        for f in faces:
            for a, b in zip(f, f[1:] + f[:1]):
                count[(a, b)] = count.get((a, b), 0) + 1
        rim = [(a, b) for a, b in count if (b, a) not in count]
        self.mesh.add(np.concatenate([outer, v]), [[b, a, a + len(v), b + len(v)] for a, b in rim], role, [(0.5, 0.3)] * (2 * len(v)), lambda p: lookup[tuple(p)])
        grid = []
        for t in np.linspace(0, 1, 5):
            y = 140 + (hem - 140) * t
            line = []
            for a in np.linspace(0.42, TAU - 0.42, 25):
                x, z = oval(a, 40.5 + 7 * smooth(t * 1.4), 29.5 + 6 * smooth(t * 1.4))
                line.append([x, y, z - 4.5])
            grid.append(line)
        hips = skirt_weight(118, 60)
        self.mesh.sheet(grid, role, lambda p: hips(p) if p[1] < 116 else self.cloth.weight(p * [0.9, 1, 0.9]), thickness=2.0, inner=WHITE,
                        uv=((0, 0.1), (1, 0.45)), out=(0, 120, -5), mirror=True)

    def kasa(self, center=(0, 158, -31), radius=41.0):
        """背負った菅笠と、そのひもです。"""
        axis = unit((0, 0.16, -1))
        side, up = np.array([1.0, 0, 0]), unit(np.cross(axis, (1, 0, 0)))
        rows = []
        for r, h in ((0.02, 19), (0.3, 14.5), (0.62, 8), (1.0, 0)):
            rows.append([np.asarray(center) + axis * h + (side * math.sin(a) + up * math.cos(a)) * radius * r * (1 - 0.022 * (k % 2)) for k, a in enumerate(np.linspace(0, TAU, 24, endpoint=False))])
        self.mesh.sheet(rows, STRAW, bone("Torso"), thickness=1.8, closed=True, uv=((0, 0.05), (1, 0.98)), out=np.asarray(center) - axis * 30)
        for s in (1, -1):
            self.strip([(s * 24, 200, -14), (s * 25, 207, 0), (s * 24, 194, 15), (s * 27, 172, 20), (s * 34, 156, 8)], 4.0, STRAW, lift=5.5, thickness=1.6, steps=3, uv=((0, 0.8), (1, 0.95)))

    def beard(self):
        """翁のあごひげと口ひげです。"""
        for x in np.linspace(-1, 1, 9):
            path = [self.scalp(x * 62, -20 - 10 * (1 - x * x), 0.0), self.scalp(x * 46, -36 - 6 * (1 - x * x), 3.5)]
            tip = np.array([x * 12, 184 + 20 * x * x, 42 - 8 * x * x])
            path += [path[1] * 0.45 + tip * 0.55 + [0, 0, 5 * (1 - x * x)], tip]
            self.mesh.tube(path, [(5, 2.5), (8, 5), (6, 4), (1.5, 1.2)], HAIR, bone("Head"), sides=6, uv=((0, 0.95), (1, 0.4)))
        for s in (1, -1):
            path = [self.scalp(s * 3, -14, 1.5), self.scalp(s * 14, -17, 2.8), self.scalp(s * 26, -26, 1.5)]
            self.mesh.tube(path, [(3.2, 3), (4, 3.4), (1.2, 1)], HAIR, bone("Head"), sides=6, uv=((0, 0.95), (1, 0.6)))

    def save(self, name, source):
        v, faces, normals, weights = self.mesh.result()
        uvs = [palette.place(role, u, w) for role, corners in zip(self.mesh.role, self.mesh.uv) for u, w in corners]
        fbx_io.write(source, f"{OUT}/{name}.fbx", v, faces, normals, uvs, weights, "Villager")
        print(f"{name}: {len(v)} 頂点, {sum(len(f) - 2 for f in faces)} 三角形, マテリアル 1")



def farmer(v):
    """畑の男です。藍の絣の野良着に、股引・脚絆・草鞋、頭はねじり鉢巻です。"""
    v.skin(sleeve=92, trousers=17, brow=(0.28, 1.0))
    v.top(sleeve=92, flare=21)
    v.trousers(17)
    v.gaiters()
    v.sandals()
    v.skirt(hem=80)
    v.collar()
    v.obi(114, 131)
    for x in (-24, -8):
        v.leaf((-16, 124, 25), (x, 99, 33), 9, ACCENT, v.cloth.weight, (0, 0.1, 1), bend=2)
    v.ribbed((-16, 124, 28), (7, 6, 5), ACCENT, v.cloth.weight, ribs=3, sides=10)
    v.combed(21, lambda a: -34 + 54 * smooth((0.5 + 0.5 * math.cos(math.radians(a))) * 1.15), (180, 72), 19, 4.2, lambda a: 1.5)
    v.ribbed((0, 311, -13), (10, 6, 10), HAIR, bone("Head"), ribs=5, sides=20)
    v.topknot((0, 312, -16))
    v.headband()


def farm_woman(v):
    """畑の女です。茜の縞の着物をたすきでからげ、前掛けを締め、手ぬぐいを姉さん被りにします。"""
    v.skin(sleeve=80, trousers=17, brow=(0.22, 0.85))
    v.top(sleeve=80, flare=22)
    v.trousers(17)
    v.gaiters()
    v.sandals()
    v.skirt(hem=62)
    v.collar(role=WHITE, under=None)
    v.obi(114, 132)
    v.apron(hem=68)
    v.back_bow(role=SECOND)
    v.tasuki()
    for s in (1, -1):  # 手ぬぐいからのぞく、分けた前髪です
        for k in range(4):
            v.lock((s * (4 + k * 3), 43 - k * 2), (s * (40 + k * 17), 20 - k * 13), 15, 4, lift=1.0, puff=2.5, tip=0.3)
    v.hood()


def maiden(v):
    """井戸の娘です。浅葱の絞りの長着に、朱の帯を背で結び、髪を結い上げます。"""
    v.skin(sleeve=108, trousers=34, brow=(0.22, 0.8))
    v.top(sleeve=108, flare=28)
    v.sandals()
    v.skirt(hem=24, flare=0.9)
    v.collar(role=WHITE, under=ACCENT)
    v.obi(108, 137)
    v.obi(120.5, 125.5, role=SECOND, bulge=4.0)
    v.ribbed((0, 123, 30), (4.5, 4, 3), SECOND, v.cloth.weight, ribs=3, sides=10)
    v.back_bow()
    back = lambda a: smooth((abs(a) - 70) / 80)
    v.combed(22, lambda a: 33 - 28 * smooth(abs(a) / 80) - 42 * back(a), (180, 66), 19, 5.0, lambda a: 4 + 6 * math.exp(-((abs(a) - 80) / 32) ** 2))
    v.ribbed((0, 326, -15), (29, 16, 21), HAIR, bone("Head"), ribs=9)
    v.mesh.tube([(0, 309, -14), (0, 315, -14)], [(21, 17), (21, 17)], ACCENT, bone("Head"), sides=14, up=(1, 0, 0))
    v.mesh.tube([(-39, 334, -9), (0, 328, -7), (39, 322, -5)], [(1.4, 1.4)] * 3, STRAW, bone("Head"), sides=5, up=(0, 0, 1))
    v.ribbed((40, 322, -5), (5.5, 5.5, 5.5), ACCENT, bone("Head"), ribs=5, sides=10)
    v.ribbed((0, 320, 10), (14, 8, 3.0), SECOND, bone("Head"), ribs=1, sides=12, depth=0.0)


def elder(v):
    """戸口の翁です。墨の格子の着物に芥子色の袖無しを羽織り、菅笠を背負います。"""
    v.skin(sleeve=106, trousers=17, brow=(0.42, 1.4), brow_role=HAIR)
    v.top(sleeve=106, flare=20)
    v.trousers(17)
    v.gaiters(role=TROUSER)
    v.sandals()
    v.skirt(hem=58)
    v.collar(role=WHITE, under=None)
    v.obi(114, 131)
    v.vest()
    v.combed(24, lambda a: -30 + 24 * smooth((150 - abs(a)) / 70), (180, 40), 15, 4.0, lambda a: 2.0, skip=lambda a: abs(a) < 72)
    v.topknot(v.scalp(180, 42, 3), length=0.8)
    v.beard()
    v.kasa()


VILLAGERS = {"Villager_Farmer": farmer, "Villager_FarmWoman": farm_woman, "Villager_Maiden": maiden, "Villager_Elder": elder}

if __name__ == "__main__":
    palette.draw(palette.VILLAGE).save(f"{OUT}/Villager_Palette.png")
    for name, build in VILLAGERS.items():
        if len(sys.argv) > 1 and name not in sys.argv[1:]:
            continue
        villager = Villager()
        build(villager)
        villager.save(name, fbx_io.read(f"{PACK}/Casual_Male.fbx")[0])
