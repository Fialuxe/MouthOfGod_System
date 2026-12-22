"""Quaternius の人物 FBX を読み、骨組みを変えずにメッシュだけを差し替えて書き出します。

Blender で読み書きすると骨の向きが変わり、今あるアニメーションが使えなくなります。
そのため、FBX の中の Geometry・Skin の重み・Material だけを直接書き換えます。
読み書きの部品は、pip の bpy に入っている Blender の FBX アドオンから借ります。
"""
import importlib.util
import os
import sys
import types

import bpy
import numpy as np

_ADDON = os.path.join(bpy.utils.system_resource("SCRIPTS"), "addons_core", "io_scene_fbx")
_package = types.ModuleType("fbx_addon")
_package.__path__ = [_ADDON]
sys.modules["fbx_addon"] = _package


def _load(name):
    spec = importlib.util.spec_from_file_location(f"fbx_addon.{name}", os.path.join(_ADDON, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    sys.modules[f"fbx_addon.{name}"] = module
    spec.loader.exec_module(module)
    return module


data_types = _load("data_types")
parse_fbx = _load("parse_fbx")
encode_bin = _load("encode_bin")

# メッシュの座標（Z 上、1 = 1 m）を、作業用の座標（Y 上、+Z が正面、+X が本人の左、1 = 1 cm）に直す行列です。
TO_WORK = np.array([[100.0, 0, 0], [0, 0, 100.0], [0, -100.0, 0]])


def child(elem, name):
    return next((c for c in elem.elems if c.id == name.encode()), None)


def name_of(obj):
    return obj.props[1].split(b"\0")[0].decode()


def read(path):
    """読んだ FBX の木と、作業用の座標のメッシュ（1 つ目）を返します。"""
    root, version = parse_fbx.parse(path)
    objects = {o.props[0]: o for o in child(root, "Objects").elems}
    links = [c.props for c in child(root, "Connections").elems]
    geometry = next(o for o in objects.values() if o.id == b"Geometry")
    gid = geometry.props[0]
    model = next(c[2] for c in links if c[1] == gid)

    faces, face = [], []
    for i in child(geometry, "PolygonVertexIndex").props[0]:
        face.append(~i if i < 0 else i)
        if i < 0:
            faces.append(face)
            face = []
    names = [name_of(objects[c[1]]) for c in links if c[2] == model and c[1] in objects and objects[c[1]].id == b"Material"]
    slots = child(child(geometry, "LayerElementMaterial"), "Materials").props[0]
    slots = [slots[0]] * len(faces) if len(slots) == 1 else list(slots)
    vertices = np.array(child(geometry, "Vertices").props[0]).reshape(-1, 3) @ TO_WORK.T

    weights = [{} for _ in vertices]
    skin = next(c[1] for c in links if c[2] == gid and objects[c[1]].props[-1] == b"Skin")
    for c in links:
        if c[2] != skin:
            continue
        bone = next(name_of(objects[l[1]]) for l in links if l[2] == c[1] and l[1] in objects)
        if child(objects[c[1]], "Indexes"):
            for i, w in zip(child(objects[c[1]], "Indexes").props[0], child(objects[c[1]], "Weights").props[0]):
                weights[i][bone] = w
    return (root, version), dict(v=vertices, f=faces, m=[names[s] for s in slots], w=weights)


class _Raw:
    """書き出す節です。props は (型の文字, 値) の列です。"""

    def __init__(self, name, props=(), elems=()):
        self.id, self.props, self.elems = name.encode(), [v for _, v in props], list(elems)
        self.props_type = [ord(t) for t, _ in props]


_ADD = {"B": "add_bool", "C": "add_char", "Z": "add_int8", "Y": "add_int16", "I": "add_int32", "F": "add_float32", "D": "add_float64", "L": "add_int64",
        "S": "add_string", "R": "add_bytes", "i": "add_int32_array", "l": "add_int64_array", "f": "add_float32_array",
        "d": "add_float64_array", "b": "add_bool_array", "c": "add_byte_array"}


def _encode(elem):
    out = encode_bin.FBXElem(elem.id)
    for kind, value in zip(elem.props_type, elem.props):
        kind = chr(kind)
        if kind in "ilfd":
            value = np.asarray(value, dtype={"i": np.int32, "l": np.int64, "f": np.float32, "d": np.float64}[kind])
        getattr(out, _ADD[kind])(value)
    out.elems = [_encode(c) for c in elem.elems]
    return out


def write(source, path, vertices, faces, normals, uvs, weights, material):
    """source の骨組みのまま、メッシュを差し替えて書き出します。

    normals と uvs は面の角ごと、weights は頂点ごとの {骨の名前: 重み} です。アニメーションは入れません。
    """
    root, version = source
    objects, links = child(root, "Objects"), child(root, "Connections")
    by_id = {o.props[0]: o for o in objects.elems}
    geometry = next(o for o in objects.elems if o.id == b"Geometry")
    materials = [o for o in objects.elems if o.id == b"Material"]
    drop = {o.props[0] for o in objects.elems if o.id.startswith(b"Animation")} | {m.props[0] for m in materials[1:]}

    materials[0].props[1] = material.encode() + b"\0\x01Material"
    for p in child(materials[0], "Properties70").elems:
        if p.props[0] in (b"DiffuseColor", b"Diffuse"):
            p.props[4:7] = [1.0, 1.0, 1.0]

    index = [i for f in faces for i in (*f[:-1], ~f[-1])]
    layer = lambda kind, extra: _Raw(kind, [("I", 0)], [
        _Raw("Version", [("I", 101)]), _Raw("Name", [("S", b"UVMap" if kind == "LayerElementUV" else b"")]), *extra])
    text = lambda name, value: _Raw(name, [("S", value)])
    flat_uvs = np.asarray(uvs, float).reshape(-1, 2)
    geometry.elems[:] = [e for e in geometry.elems if e.id in (b"Properties70", b"GeometryVersion")] + [
        _Raw("Vertices", [("d", (np.asarray(vertices) @ np.linalg.inv(TO_WORK).T).ravel())]),
        _Raw("PolygonVertexIndex", [("i", index)]),
        layer("LayerElementNormal", [text("MappingInformationType", b"ByPolygonVertex"), text("ReferenceInformationType", b"Direct"),
              _Raw("Normals", [("d", (np.asarray(normals) @ np.array([[1.0, 0, 0], [0, 0, 1], [0, -1, 0]])).ravel())])]),
        layer("LayerElementUV", [text("MappingInformationType", b"ByPolygonVertex"), text("ReferenceInformationType", b"IndexToDirect"),
              _Raw("UV", [("d", flat_uvs.ravel())]), _Raw("UVIndex", [("i", np.arange(len(flat_uvs)))])]),
        layer("LayerElementMaterial", [text("MappingInformationType", b"AllSame"), text("ReferenceInformationType", b"IndexToDirect"),
              _Raw("Materials", [("i", [0])])]),
        _Raw("Layer", [("I", 0)], [_Raw("Version", [("I", 100)])] + [
            _Raw("LayerElement", [], [text("Type", t), _Raw("TypedIndex", [("I", 0)])])
            for t in (b"LayerElementNormal", b"LayerElementUV", b"LayerElementMaterial")]),
    ]

    for c in links.elems:
        cluster, bone = by_id.get(c.props[2]), by_id.get(c.props[1])
        if cluster is None or bone is None or cluster.props[-1] != b"Cluster":
            continue
        pairs = [(i, w[name_of(bone)]) for i, w in enumerate(weights) if w.get(name_of(bone), 0) > 0]
        cluster.elems[:] = [e for e in cluster.elems if e.id not in (b"Indexes", b"Weights")]
        if pairs:
            at = next(i for i, e in enumerate(cluster.elems) if e.id == b"Transform")
            cluster.elems[at:at] = [_Raw("Indexes", [("i", [p[0] for p in pairs])]), _Raw("Weights", [("d", [p[1] for p in pairs])])]

    objects.elems[:] = [o for o in objects.elems if o.props[0] not in drop]
    links.elems[:] = [c for c in links.elems if c.props[1] not in drop and c.props[2] not in drop]
    takes = child(root, "Takes")
    takes.elems[:] = [e for e in takes.elems if e.id == b"Current"]
    definitions = child(root, "Definitions")
    counts = {}
    for o in objects.elems:
        counts[o.id] = counts.get(o.id, 0) + 1
    definitions.elems[:] = [d for d in definitions.elems
                         if d.id != b"ObjectType" or d.props[0] == b"GlobalSettings" or counts.get(d.props[0])]
    for d in definitions.elems:
        if d.id == b"ObjectType" and d.props[0] in counts:
            child(d, "Count").props[0] = counts[d.props[0]]
    child(definitions, "Count").props[0] = sum(counts.values()) + 1

    top = encode_bin.FBXElem(b"")
    top.elems = [_encode(e) for e in root.elems]
    encode_bin.write(path, top, version)
