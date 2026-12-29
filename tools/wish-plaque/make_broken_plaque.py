"""願いが叶わなかったときの、2 つに割れた絵馬を作ります（Blender で動かします）。

使い方:
  blender -b -P tools/wish-plaque/make_broken_plaque.py -- <WishPlaque.fbx> <WishPlaqueBroken.fbx>

元の絵馬（WishPlaque.fbx の Board）を、木目に沿った縦のギザギザの線で切ります。
できる物は Left と Right です。見る人から見た左右です。
原点と大きさは元の Board と同じなので、重ねて置くと、割れる前の絵馬と同じ形になります。
紐は切らず、色ごとに片方へ付けます。割れた面には、表より暗い木の色で蓋をします。
"""
import sys

import bpy
import bmesh
from mathutils import Vector

# 割れ目です。(左右の位置, 高さ) で、絵馬の幅を 1 とします。
CRACK = [(-0.030, -0.10), (-0.055, 0.00), (0.050, 0.12), (-0.020, 0.21), (0.075, 0.36), (-0.045, 0.47),
         (0.030, 0.58), (-0.030, 0.70), (0.020, 1.00)]
RAW_WOOD = (0.62, 0.40, 0.22, 0)  # 割れ目が線として見えるよう、表より暗くします。A が 0 なので、木目は重ねません
RED_WOOD = (0.55, 0.13, 0.09, 0)
CORD_FRONT = -0.040  # これより手前にある物は、紐です


def srgb_to_linear(c):
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c[:3]) + (c[3],)


def crack_x(z):
    for (x0, z0), (x1, z1) in zip(CRACK, CRACK[1:]):
        if z0 <= z <= z1:
            return x0 + (x1 - x0) * (z - z0) / (z1 - z0)
    return CRACK[-1][0]


def islands(bm):
    """面のまとまりごとに分けます。元の面は頂点を共有していないので、同じ位置の頂点をつないで数えます。"""
    key = lambda v: tuple(round(c, 5) for c in v.co)
    parent = {}

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for f in bm.faces:
        keys = [key(v) for v in f.verts]
        for k in keys:
            parent.setdefault(k, k)
        for k in keys[1:]:
            parent[find(k)] = find(keys[0])
    groups = {}
    for f in bm.faces:
        groups.setdefault(find(key(f.verts[0])), []).append(f)
    return list(groups.values())


def half(source, name, side):
    """side が -1 なら見る人の左、1 なら右を残します。"""
    bm = bmesh.new()
    bm.from_mesh(source)
    tag = bm.faces.layers.int.new("wood")  # 層を足すと面の参照が無効になるので、面を集める前に作ります
    color = bm.verts.layers.float_color["Color"]

    drop, wood = [], []
    for faces in islands(bm):
        points = [v.co for f in faces for v in f.verts]
        if min(p.y for p in points) < CORD_FRONT - 0.005:
            middle = sum(p.x for p in points) / len(points)
            if (1 if middle >= -1e-4 else -1) != side:
                drop += faces
        else:
            wood.append(faces)
    # 切る前の形で、割れ目が部品の中を通る所を調べておきます。
    caps = []
    for faces in wood:
        ys = [v.co.y for f in faces for v in f.verts]
        caps.append((min(ys), max(ys), section(faces, min(ys), max(ys))))
    wood_faces = {f for fs in wood for f in fs}
    bmesh.ops.delete(bm, geom=drop, context="FACES")

    # 先に折れ目の高さで切ると、1 つの三角形が 2 本の線をまたがなくなります。
    for f in bm.faces:
        f[tag] = 1 if f in wood_faces else 0

    def cut(point, normal, z0=-9.0, z1=9.0):
        faces = [f for f in bm.faces if f[tag] and z0 - 1e-6 <= f.calc_center_median().z <= z1 + 1e-6]
        geom = faces + list({e for f in faces for e in f.edges}) + list({v for f in faces for v in f.verts})
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=point, plane_no=normal, dist=1e-6)

    for _, z in CRACK[1:-1]:
        cut(Vector((0, 0, z)), Vector((0, 0, 1)))
    for (x0, z0), (x1, z1) in zip(CRACK, CRACK[1:]):
        cut(Vector((x0, 0, z0)), Vector((z1 - z0, 0, x0 - x1)), z0, z1)
    far = [f for f in bm.faces if f[tag] and (f.calc_center_median().x - crack_x(f.calc_center_median().z)) * side < 0]
    bmesh.ops.delete(bm, geom=far, context="FACES")

    # 割れた面に蓋をします。木の部品ごとに、線に沿って手前から奥まで張ります。
    for y0, y1, spans in caps:
        is_board = abs(y0 + 0.015) < 1e-3
        for (xa, za), (xb, zb) in spans:
            quad = [(xa, y0, za), (xb, y0, zb), (xb, y1, zb), (xa, y1, za)]
            if side < 0:
                quad.reverse()
            verts = [bm.verts.new(p) for p in quad]
            for v in verts:
                v[color] = srgb_to_linear(RAW_WOOD if is_board else RED_WOOD)
            bm.faces.new(verts)

    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.faces.layers.int.remove(bm.faces.layers.int["wood"])
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    bpy.context.collection.objects.link(bpy.data.objects.new(name, mesh))


def section(faces, y0, y1):
    """割れ目の線のうち、部品の中を通る所だけを、短い線に分けて返します。部品の手前と奥の間の高さで調べます。"""
    middle = (y0 + y1) / 2
    walls = []
    for f in faces:
        points = [v.co for v in f.verts]
        hits = []
        for a, b in zip(points, points[1:] + points[:1]):
            if (a.y - middle) * (b.y - middle) < 0:
                t = (middle - a.y) / (b.y - a.y)
                hits.append((a.x + (b.x - a.x) * t, a.z + (b.z - a.z) * t))
        if len(hits) == 2:
            walls.append(hits)

    def inside(x, z):
        crossings = 0
        for (ax, az), (bx, bz) in walls:
            if (az > z) != (bz > z) and x < ax + (bx - ax) * (z - az) / (bz - az):
                crossings += 1
        return crossings % 2 == 1

    spans, start = [], None
    steps = sorted({round(-0.05 + 0.002 * i, 4) for i in range(500)} | {z for _, z in CRACK})
    bends = {z for _, z in CRACK}
    for z in steps:
        now = inside(crack_x(z), z + 1e-5)
        point = (crack_x(z), z)
        if start is not None and (not now or z in bends):
            spans.append((start, point))
            start = None
        if now and start is None:
            start = point
    return spans


source_path, target_path = sys.argv[sys.argv.index("--") + 1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=source_path, colors_type="LINEAR")
original = next(o for o in bpy.data.objects if o.name == "Board")
bpy.context.view_layer.update()  # 読み込んだ直後の向き（Z が上、手前が -Y）を、matrix_world に反映します
original.data.transform(original.matrix_world)
source = original.data
if source.color_attributes[0].domain != "POINT":
    point = source.color_attributes.new("Color.Point", "FLOAT_COLOR", "POINT")
    corner = source.color_attributes[0]
    for loop in source.loops:
        point.data[loop.vertex_index].color = corner.data[loop.index].color
    source.color_attributes.remove(corner)
source.color_attributes[0].name = "Color"
half(source, "Left", -1)
half(source, "Right", 1)
for o in list(bpy.data.objects):
    if o.name not in ("Left", "Right"):
        bpy.data.objects.remove(o)
bpy.ops.export_scene.fbx(filepath=target_path, object_types={"MESH"},
                         apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", bake_space_transform=True,
                         colors_type="LINEAR", use_mesh_modifiers=False)
