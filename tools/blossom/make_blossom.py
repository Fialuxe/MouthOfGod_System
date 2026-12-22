"""届いたときに舞う花びらと、足もとに咲く花の形を作ります（Blender で動かします）。

使い方:
  blender -b -P tools/blossom/make_blossom.py -- Assets/ArtisticResources/Original/Blossom.fbx

Petal は花びら 1 枚です。長さ 1 m で、原点は真ん中です。
Flower は 5 枚の花びらの花です。幅 1 m で、原点は裏の真ん中です。
どちらも粒として出すので、Unity で 1〜2 cm に縮めます。
色は Blossom_Palette.png から取ります。左の 3/4 が花びらの根元から先への色、右の 1/4 が花の芯の色です。
"""
import math
import sys

import bpy

# 花びらの半分の輪郭です（根元からの長さ、中心からの幅）。先に切れ込みを入れ、桜だと分かるようにします。
HALF_OUTLINE = [(0.0, 0.05), (0.25, 0.24), (0.55, 0.36), (0.80, 0.30), (1.0, 0.14)]
NOTCH = 0.88


def petal(cup):
    """花びらの頂点・面・根元からの割合を返します。cup は、先を持ち上げる高さです。"""
    points = [(0.0, 0.0)] + [(-w, y) for y, w in HALF_OUTLINE] + [(0.0, NOTCH)] + [(w, y) for y, w in reversed(HALF_OUTLINE)]
    # 真ん中の筋を少し下げて、舞うときに明暗が変わるようにします。
    verts = [(x, y, cup * y * y + 0.18 * abs(x)) for x, y in points]
    spine = len(verts)
    verts.append((0.0, 0.5, cup * 0.25 - 0.02))
    n = len(points)
    faces = [(spine, (i + 1) % n, i) for i in range(n)]
    return verts, faces, [y for _, y in points] + [0.5]


def build(name, verts, faces, uvs):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    layer = mesh.uv_layers.new(name="UVMap")
    for loop in mesh.loops:
        layer.data[loop.index].uv = uvs[loop.vertex_index]
    mesh.update()
    bpy.context.collection.objects.link(bpy.data.objects.new(name, mesh))


bpy.ops.wm.read_factory_settings(use_empty=True)

verts, faces, along = petal(cup=0.22)
build("Petal", [(x, y - 0.5, z - 0.05) for x, y, z in verts], faces, [(0.35, 0.03 + 0.94 * t) for t in along])

all_verts, all_faces, all_uvs = [], [], []
for k in range(5):
    turn = 2 * math.pi * k / 5
    verts, faces, along = petal(cup=0.30)
    start = len(all_verts)
    for (x, y, z), t in zip(verts, along):
        x, y, z = x * 0.52, 0.04 + y * 0.46, z * 0.5
        all_verts.append((x * math.cos(turn) - y * math.sin(turn), x * math.sin(turn) + y * math.cos(turn), z + 0.02))
        all_uvs.append((0.35, 0.03 + 0.94 * t))
    all_faces += [tuple(i + start for i in f) for f in faces]
start = len(all_verts)
all_verts += [(0, 0, 0.13)] + [(0.10 * math.cos(math.pi * i / 3), 0.10 * math.sin(math.pi * i / 3), 0.07) for i in range(6)]
all_uvs += [(0.88, 0.5)] * 7
all_faces += [(start, start + 1 + i, start + 1 + (i + 1) % 6) for i in range(6)]
build("Flower", all_verts, all_faces, all_uvs)

bpy.ops.export_scene.fbx(filepath=sys.argv[sys.argv.index("--") + 1], object_types={"MESH"},
                         apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", bake_space_transform=True)
