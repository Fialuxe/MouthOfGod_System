"""村人の服・髪・小物を、頂点の並びから組み立てる部品です。

座標は、腕を横に広げた姿勢（骨を付けたときの姿勢）です。
Y が上、+Z が正面、+X が本人の左で、単位は cm です。
"""
import math

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# パレットの列です。palette.py と同じ順です。
SKIN, HAIR, CLOTH, WHITE, ACCENT, TROUSER, STRAW, SECOND = range(8)


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def unit(v):
    v = np.asarray(v, float)
    return v / max(np.linalg.norm(v), 1e-9)


class Mesh:
    """頂点・面・パレットの位置・骨の重みをためます。"""

    def __init__(self):
        self.v, self.w, self.f, self.uv, self.role = [], [], [], [], []

    def add(self, points, faces, role, uv, weight):
        """uv は点ごとの (0〜1, 0〜1) です。weight は、点を受け取って {骨: 重み} を返す関数です。"""
        base = len(self.v)
        for p in points:
            self.v.append(np.asarray(p, float))
            self.w.append(weight(np.asarray(p, float)))
        for face in faces:
            face = [i for k, i in enumerate(face) if i != face[k - 1]]
            if len(face) < 3:
                continue
            self.f.append([base + i for i in face])
            self.uv.append([uv[i] for i in face])
            self.role.append(role)

    def sheet(self, grid, role, weight, thickness=0.0, closed=False, inner=None, uv=((0, 0), (1, 1)), out=None, mirror=False):
        """格子の点から布を作ります。grid は [行][列] の点で、行は上から下です。

        thickness があると、裏の面とふちを足します。inner は裏地の色です。
        out は内側の目安の点で、面の向きをそろえるために使います。
        mirror があると、柄を左右で折り返し、合わせ目をそろえます。
        uv を関数にすると、点の位置から柄の位置を決めます。
        """
        grid = np.asarray(grid, float)
        rows, cols = grid.shape[:2]
        if closed:
            grid = np.concatenate([grid, grid[:, :1]], axis=1)
            cols += 1
        du = np.gradient(grid, axis=1)
        dv = np.gradient(grid, axis=0) if rows > 1 else np.zeros_like(grid)
        if closed:
            du[:, 0] = du[:, -1] = (grid[:, 1] - grid[:, -2]) / 2
        normal = np.cross(dv, du)
        normal /= np.maximum(np.linalg.norm(normal, axis=2, keepdims=True), 1e-9)
        center = grid.mean(axis=(0, 1)) if out is None else np.asarray(out, float)
        if (normal * (grid - center)).sum() < 0:
            normal = -normal
        if callable(uv):
            coords = [uv(p) for p in grid.reshape(-1, 3)]
        else:
            (u0, v0), (u1, v1) = uv
            across = lambda c: abs(2 * c / max(cols - 1, 1) - 1) if mirror else c / max(cols - 1, 1)
            coords = [(u0 + (u1 - u0) * across(c), v1 + (v0 - v1) * r / max(rows - 1, 1)) for r in range(rows) for c in range(cols)]
        at = lambda r, c: r * cols + c
        quads = [[at(r, c), at(r + 1, c), at(r + 1, c + 1), at(r, c + 1)] for r in range(rows - 1) for c in range(cols - 1)]
        a, b, c = (grid.reshape(-1, 3)[quads[len(quads) // 2][k]] for k in range(3))
        r0, c0 = divmod(quads[len(quads) // 2][0], cols)
        flip = np.dot(np.cross(b - a, c - b), normal[r0, c0]) < 0
        self.add(grid.reshape(-1, 3), [q[::-1] if flip else q for q in quads], role, coords, weight)
        if thickness <= 0:
            return
        back = grid - normal * thickness
        self.add(back.reshape(-1, 3), [q if flip else q[::-1] for q in quads], role if inner is None else inner, coords, weight)
        edges = [] if closed else [([(r, 0) for r in range(rows)], (0, 1)), ([(r, cols - 1) for r in range(rows)], (0, -1))]
        edges += [([(0, c) for c in range(cols)], (1, 0)), ([(rows - 1, c) for c in range(cols)], (-1, 0))]
        for edge, (dr, dc) in edges:
            pts = [grid[i] for i in edge] + [back[i] for i in edge]
            n = len(edge)
            faces = []
            for k in range(n - 1):
                # ふちの面は、布の内側と反対へ向けます。
                r, c = edge[k]
                facing = np.dot(np.cross(pts[k + n] - pts[k], pts[k + 1] - pts[k]), grid[r, c] - grid[r + dr, c + dc])
                face = [k, k + n, k + n + 1, k + 1]
                faces.append(face if facing > 0 else face[::-1])
            self.add(pts, faces, role, [coords[at(*i)] for i in edge] * 2, weight)

    def tube(self, path, radii, role, weight, sides=8, up=(0, 1, 0), cap=True, uv=((0, 0), (1, 1)), section=None):
        """道に沿った管です。radii は点ごとの (横, 縦) の半径です。section で断面の形を変えられます。"""
        path = np.asarray(path, float)
        tangent = np.gradient(path, axis=0)
        rows = []
        side = None
        for i, p in enumerate(path):
            t = unit(tangent[i])
            s = np.cross(up, t) if side is None else side - t * np.dot(side, t)
            if np.linalg.norm(s) < 1e-3:
                s = np.cross((0, 0, 1), t)
            side = unit(s)
            n = np.cross(t, side)
            rx, ry = radii[i]
            ring = []
            for k in range(sides):
                a = 2 * math.pi * k / sides
                m = section(i, a) if section else 1.0
                ring.append(p + side * math.cos(a) * rx * m + n * math.sin(a) * ry * m)
            rows.append(ring)
        rows = np.array(rows)
        n, s = len(rows), sides
        points = rows.reshape(-1, 3)
        faces = [[i * s + k, i * s + (k + 1) % s, (i + 1) * s + (k + 1) % s, (i + 1) * s + k] for i in range(n - 1) for k in range(s)]
        if cap:
            faces += [list(range(s))[::-1], [(n - 1) * s + k for k in range(s)]]
        (u0, v0), (u1, v1) = uv
        coords = [(u0 + (u1 - u0) * abs(2 * k / s - 1), v0 + (v1 - v0) * i / (n - 1)) for i in range(n) for k in range(s)]
        self.add(points, faces, role, coords, weight)

    def result(self, crease=48):
        """書き出し用の配列にします。近い点をまとめ、crease 度より折れた所だけ角を立てます。"""
        faces = [np.array(f) for f in self.f]
        v = np.array(self.v)
        normals = []
        for f in faces:
            p = v[f]
            n = np.cross(p, np.roll(p, -1, axis=0)).sum(axis=0)
            normals.append(n)
        around = {}
        key = [tuple(np.round(p, 2)) for p in v]
        for i, f in enumerate(faces):
            for a in f:
                around.setdefault(key[a], []).append(i)
        limit = math.cos(math.radians(crease))
        unit_n = [unit(n) for n in normals]
        corner = [unit(sum((normals[j] for j in around[key[a]] if np.dot(unit_n[i], unit_n[j]) >= limit), np.zeros(3))) for i, f in enumerate(faces) for a in f]
        weights = []
        for w in self.w:
            w = dict(sorted(w.items(), key=lambda x: -x[1])[:4])
            total = sum(w.values())
            weights.append({b: x / total for b, x in w.items() if x / total > 0.001})
        return v, [f.tolist() for f in faces], np.array(corner), weights


class Surface:
    """元のモデルの表面です。服を体に沿わせ、近い所の骨の重みを借ります。"""

    def __init__(self, vertices, faces, weights):
        self.v, self.w = np.asarray(vertices), weights
        self.tree = BVHTree.FromPolygons([Vector(p) for p in self.v], faces)

    def ray(self, origin, direction, lift=0.0):
        """origin から direction へ進み、表面から lift だけ浮いた点を返します。"""
        direction = unit(direction)
        hit = self.tree.ray_cast(Vector(origin), Vector(direction))[0]
        return None if hit is None else np.array(hit) + direction * lift

    def weight(self, p):
        """近い 4 点の重みを、距離で混ぜます。"""
        d = np.linalg.norm(self.v - p, axis=1)
        out = {}
        for i in np.argsort(d)[:4]:
            for bone, w in self.w[i].items():
                out[bone] = out.get(bone, 0) + w / (d[i] + 0.5) ** 2
        return out


def bone(name):
    return lambda p: {name: 1.0}


def skirt_weight(top, bottom):
    """腰から下の布の重みです。裾ほど脚に付き、真ん中は両脚の間を取ります。"""

    def weight(p):
        down = smooth((top - p[1]) / 55)
        left = smooth(p[0] / 44 + 0.5)
        knee = smooth((66 - p[1]) / 34) * 0.8
        out = {"Hips": 1 - 0.88 * down}
        for side, share in (("L", left), ("R", 1 - left)):
            out[f"UpperLeg.{side}"] = 0.88 * down * share * (1 - knee)
            out[f"LowerLeg.{side}"] = 0.88 * down * share * knee
        return out

    return weight


def oval(angle, a, b, power=2.5):
    """角ばった楕円の点 (x, z) です。angle は正面が 0 で、本人の左（+X）へ進みます。"""
    s, c = math.sin(angle), math.cos(angle)
    return a * math.copysign(abs(s) ** (2 / power), s), b * math.copysign(abs(c) ** (2 / power), c)
