"""Unity のシーンか Prefab を Blender で開き、.blend か .png に書き出します。

使い方（リポジトリの一番上で）:
    blender -b --python-exit-code 1 -P tools/unity-scene-loader/open_scene.py -- Scenes/Main.unity 出力.blend
    blender -b --python-exit-code 1 -P tools/unity-scene-loader/open_scene.py -- Prefabs/Village/Village.prefab 出力.png
1 つ目は Assets/ から見たパスです。.png では、全体が入る斜め上からの確認用の絵を描きます。
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector

source, out = sys.argv[sys.argv.index("--") + 1:][:2]
out = os.path.abspath(out)
bpy.ops.wm.read_factory_settings(use_empty=True)
import unity_scene as U

scene = bpy.context.scene
coll = bpy.data.collections.new("Unity"); scene.collection.children.link(coll)
roots = U.load(U.asset(source))
U.place(roots, coll)
bpy.context.view_layer.update()

meshes = [o for o in coll.all_objects if o.type == "MESH" and not o.hide_render]
print(f"[open_scene] {source}: 根 {len(roots)}、物 {len(coll.all_objects)}、表示する形 {len(meshes)}")
if not meshes: sys.exit("表示する形がありません。")

if out.endswith(".png"):
    corners = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    # 空や床のような大きな物に引っぱられないよう、端の 5% を除いて範囲を決めます。
    lo, hi = (Vector([sorted(c[i] for c in corners)[int((len(corners) - 1) * q)] for i in range(3)]) for q in (.05, .95))
    center, radius = (lo + hi) / 2, max((hi - lo).length / 2, .01)
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera")); scene.collection.objects.link(cam)
    toward = Vector((.6, -1, .8)).normalized()
    cam.location = center + toward * radius * 3
    cam.rotation_euler = (-toward).to_track_quat("-Z", "Y").to_euler()
    cam.data.clip_start, cam.data.clip_end = radius / 100, radius * 100
    scene.camera = cam
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"; scene.display.shading.color_type = "TEXTURE"
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
else:
    bpy.ops.wm.save_as_mainfile(filepath=out)
print(f"[open_scene] 書き出しました: {out}")
