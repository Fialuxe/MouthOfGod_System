"""村人が掲げる絵馬の形を作ります（Blender で動かします）。

使い方:
  blender -b -P tools/wish-plaque/make_plaque.py -- Assets/ArtisticResources/Original/WishPlaque.fbx

Board は絵馬です。幅 1 m で、原点は下の辺の真ん中です。Unity で好きな幅に縮めます。
Stick は絵馬を支える棒です。長さ 1 m で、原点は下の端です。Unity で長さに合わせて伸ばします。
色は頂点の色で持ちます。頂点の色の A が 1 の所だけ、木目を重ねます。
"""
import math
import sys

import bpy
import bmesh

WOOD = (1.0, 1.0, 1.0, 1)
EDGE = (0.74, 0.60, 0.45, 1)
VERMILION = (0.77, 0.22, 0.16, 0)
GOLD = (0.89, 0.70, 0.41, 0)
CORD_RED = (0.80, 0.16, 0.12, 0)
CORD_WHITE = (0.97, 0.94, 0.88, 0)
BAMBOO = (0.80, 0.66, 0.46, 0)

HALF, SHOULDER, PEAK, DEPTH = 0.5, 0.60, 0.80, 0.030


def srgb_to_linear(c):
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c[:3]) + (c[3],)


class Shape:
    """面ごとに頂点を分け、色がにじまないようにします。"""

    def __init__(self):
        self.verts, self.faces, self.colors, self.smooth = [], [], [], []

    def face(self, points, color, smooth=False):
        start = len(self.verts)
        self.verts += points
        self.colors += [srgb_to_linear(color)] * len(points)
        self.faces.append(tuple(range(start, start + len(points))))
        self.smooth.append(smooth)

    def slab(self, outline, y0, y1, bevel, front, side):
        """outline（X と Z、左回り）に厚みを付けます。手前の角は、光を拾うように少し落とします。"""
        cx = sum(p[0] for p in outline) / len(outline)
        cz = sum(p[1] for p in outline) / len(outline)
        inner = inset(outline, bevel)
        self.face([(x, y0, z) for x, z in inner], front)
        self.face([(x, y1, z) for x, z in reversed(outline)], side)
        for i in range(len(outline)):
            j = (i + 1) % len(outline)
            a, b, c, d = outline[i], outline[j], inner[j], inner[i]
            self.face([(a[0], y0 + bevel, a[1]), (b[0], y0 + bevel, b[1]), (c[0], y0, c[1]), (d[0], y0, d[1])], front if front != WOOD else EDGE)
            self.face([(a[0], y1, a[1]), (b[0], y1, b[1]), (b[0], y0 + bevel, b[1]), (a[0], y0 + bevel, a[1])], side)

    def tube(self, path, radius, colors, sides=8):
        rings = []
        for i, p in enumerate(path):
            a, b = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]
            t = norm(sub(b, a))
            u = norm(cross(t, (0, 1, 0) if abs(t[1]) < 0.9 else (1, 0, 0)))
            v = cross(u, t)
            rings.append([tuple(p[k] + radius * (math.cos(w) * u[k] + math.sin(w) * v[k]) for k in range(3))
                          for w in (2 * math.pi * s / sides for s in range(sides))])
        for i in range(len(rings) - 1):
            for s in range(sides):
                e = (s + 1) % sides
                self.face([rings[i][s], rings[i][e], rings[i + 1][e], rings[i + 1][s]], colors(i), True)
        self.face(list(reversed(rings[0])), colors(0))
        self.face(rings[-1], colors(len(rings) - 2))

    def build(self, name):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts, [], self.faces)
        layer = mesh.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
        for i, c in enumerate(self.colors):
            layer.data[i].color = c
        for p, s in zip(mesh.polygons, self.smooth):
            p.use_smooth = s
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
        bpy.context.collection.objects.link(bpy.data.objects.new(name, mesh))


def sub(a, b): return tuple(x - y for x, y in zip(a, b))
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def norm(a):
    n = math.sqrt(sum(x * x for x in a)) or 1
    return tuple(x / n for x in a)


def inset(outline, d):
    """左回りの、へこみのない形を、d だけ内側に縮めます。"""
    out = []
    n = len(outline)
    for i in range(n):
        p, q, r = outline[i - 1], outline[i], outline[(i + 1) % n]
        e1, e2 = norm((q[0] - p[0], q[1] - p[1])), norm((r[0] - q[0], r[1] - q[1]))
        n1, n2 = (-e1[1], e1[0]), (-e2[1], e2[0])
        k = d / (1 + n1[0] * n2[0] + n1[1] * n2[1])
        out.append((q[0] + (n1[0] + n2[0]) * k, q[1] + (n1[1] + n2[1]) * k))
    return out


bpy.ops.wm.read_factory_settings(use_empty=True)
front, back = -DEPTH / 2, DEPTH / 2

board = Shape()
board.slab([(-HALF + .03, 0), (HALF - .03, 0), (HALF - .03, SHOULDER - .01), (0, PEAK - .02), (-HALF + .03, SHOULDER - .01)], front, back, 0.008, WOOD, EDGE)
# 屋根です。鳥居と同じ朱の板を 2 枚、板より手前に張り出させます。下の縁に金の線を入れます。
slope = norm((HALF, 0, PEAK - SHOULDER))
down = (slope[2], -slope[0])
for side in (-1, 1):
    def bar(t0, t1, over):
        a = (side * (HALF + over), SHOULDER - over * (PEAK - SHOULDER) / HALF)
        p = [(0, PEAK - t0 / slope[0]), (0, PEAK - t1 / slope[0]),
             (a[0] + side * down[0] * -t1 * 0, a[1] - t1 / slope[0]), (a[0], a[1] - t0 / slope[0])]
        return p if side > 0 else list(reversed(p))
    board.slab(bar(-0.045, 0.040, 0.055), front - 0.022, back + 0.022, 0.010, VERMILION, VERMILION)
    board.slab(bar(0.040, 0.054, 0.040), front - 0.012, back + 0.012, 0.004, GOLD, GOLD)
# 紅白の紐です。棟の前で輪を 2 つ作って結びます。
# 細かい縞にすると、離れて見たときにちらつくので、左右で色を分けます。
y = front - 0.040
for side in (-1, 1):
    cord = CORD_RED if side > 0 else CORD_WHITE
    loop = []
    for i in range(25):
        a = 2 * math.pi * i / 24
        r = 0.125 * math.sin(a / 2)
        loop.append((side * r * math.cos(0.25 + 0.5 * (a / (2 * math.pi) - 0.5) * 2.2), y - 0.012 * math.sin(a / 2),
                     PEAK - 0.005 + r * math.sin(0.25 + 0.5 * (a / (2 * math.pi) - 0.5) * 2.2)))
    board.tube(loop, 0.016, lambda i: cord)
    board.tube([(side * 0.075 * t, y - 0.008 * t, PEAK - 0.005 - 0.115 * t + 0.02 * math.sin(3 * t)) for t in (i / 8 for i in range(9))], 0.016, lambda i: cord)
board.tube([(-0.022, y - 0.012, PEAK - 0.005), (0.022, y - 0.012, PEAK - 0.005)], 0.022, lambda i: CORD_RED)
board.build("Board")

stick = Shape()
R = 0.5
rings = [(0, 1), (0.02, 1), (1, 1)]
stick.tube([(0, 0, z) for z, _ in rings], R, lambda i: BAMBOO, sides=10)
stick.build("Stick")

bpy.ops.export_scene.fbx(filepath=sys.argv[sys.argv.index("--") + 1], object_types={"MESH"},
                         apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", bake_space_transform=True,
                         colors_type="LINEAR", use_mesh_modifiers=False)
