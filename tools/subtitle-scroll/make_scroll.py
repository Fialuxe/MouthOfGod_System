"""字幕の巻物の、軸の形を作ります（Blender で動かします）。

使い方:
  blender -b -P tools/subtitle-scroll/make_scroll.py -- Assets/ArtisticResources/Original/SubtitleScroll.fbx

Roll は巻いた紙です。高さ 1 m で作り、Unity で紙の高さに合わせて伸ばします。
Finial は軸の先です。大きさは変えません。色は頂点の色で持ちます。
寸法はメートルです。
"""
import math
import sys

import bpy

SIDES = 32
PAPER = (0.93, 0.86, 0.74, 1)
GOLD = (0.89, 0.70, 0.41, 1)
LACQUER = (0.13, 0.09, 0.085, 1)


def srgb_to_linear(c):
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c[:3]) + (c[3],)


def lathe(name, rings):
    """rings は (高さ, 半径, 色) の並びです。色が変わる所では、同じ高さに 2 つ置きます。"""
    verts, faces, colors = [], [], []
    for z, r, color in rings:
        for i in range(SIDES):
            a = 2 * math.pi * i / SIDES
            verts.append((r * math.cos(a), r * math.sin(a), z))
            colors.append(srgb_to_linear(color))
    for k in range(len(rings) - 1):
        if rings[k][2] != rings[k + 1][2]:
            continue
        for i in range(SIDES):
            j = (i + 1) % SIDES
            faces.append((k * SIDES + i, k * SIDES + j, (k + 1) * SIDES + j, (k + 1) * SIDES + i))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    layer = mesh.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
    for i, c in enumerate(colors):
        layer.data[i].color = c
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)


def arc(z0, r0, z1, r1, bulge, color, steps=6):
    """2 点の間を、外へふくらませてつなぎます。"""
    out = []
    for i in range(steps + 1):
        t = i / steps
        out.append((z0 + (z1 - z0) * t, r0 + (r1 - r0) * t + bulge * math.sin(math.pi * t), color))
    return out


bpy.ops.wm.read_factory_settings(use_empty=True)

# 朱の布と金の線は、紙と高さがそろうよう、シェーダーが描きます。
lathe("Roll", [(-0.5, 0.0072, PAPER), (0.5, 0.0072, PAPER)])
# 軸の先です。細い首、金の輪、ふくらんだ黒塗りの頭の順です。
lathe("Finial", [(-0.004, 0.0036, LACQUER), (0.0025, 0.0036, LACQUER)]
      + arc(0.0025, 0.0044, 0.0045, 0.0044, 0.0006, GOLD)
      + arc(0.0045, 0.0038, 0.0135, 0.0046, 0.0009, LACQUER)
      + arc(0.0135, 0.0046, 0.0162, 0.0004, 0.0016, LACQUER))

bpy.ops.export_scene.fbx(filepath=sys.argv[sys.argv.index("--") + 1], object_types={"MESH"},
                         apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", bake_space_transform=True,
                         colors_type="LINEAR", use_mesh_modifiers=False)
