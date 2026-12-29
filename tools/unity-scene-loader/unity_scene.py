"""Unity の .unity / .prefab を Blender（bpy）の中に復元します。

Transform・入れ子の Prefab・上書き・モデル（FBX / OBJ / glTF）・YAML の Mesh・Terrain・
マテリアルを読みます。Unity の座標 (x, y, z) は、Blender の (-x, -z, y) に置きます。
この置き方だと、FBX を Blender に読み込んだ向きのまま、Unity と同じ向きになります。
"""
import copy, glob, os, re, struct
import bpy, xxhash, yaml, UnityPy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ASSETS = os.path.join(ROOT, "Assets")
MASK = 0x7FFFFFFFFFFFFFFF
ROOT_GO, ROOT_TF = 919132149155446097, -8679921383154817045
B2U = Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))  # Blender の世界 → Unity の世界
U2B = B2U.inverted()
MIRROR = Matrix.Diagonal((-1, 1, 1, 1))  # FBX の頂点 → Unity の頂点
Loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)

GUID = {}
for _m in glob.glob(os.path.join(ASSETS, "**", "*.meta"), recursive=True):
    with open(_m, encoding="utf-8", errors="ignore") as _f:
        _g = re.search(r"^guid: (\w+)", _f.read(400), re.M)
    if _g: GUID[_g.group(1)] = _m[:-5].replace(os.sep, "/")
MODEL_EXT = (".fbx", ".obj", ".gltf", ".glb")


def asset(rel): return os.path.join(ASSETS, rel).replace(os.sep, "/")
def signed_hash(text):
    v = xxhash.xxh64(text.encode()).intdigest()
    return v - (1 << 64) if v >> 63 else v


class Obj:
    __slots__ = ("cls", "d", "kids", "world", "active")
    def __init__(s, cls, d): s.cls, s.d, s.kids, s.world, s.active = cls, d, [], None, True


_docs = {}
def read_docs(path):
    if path not in _docs:
        text = open(path, encoding="utf-8", errors="ignore").read()
        parts = re.split(r"^--- !u!(\d+) &(-?\d+)( stripped)?[^\n]*\n", text, flags=re.M)
        out = []
        for i in range(1, len(parts), 4):
            body = yaml.load(parts[i + 3], Loader=Loader)
            out.append((int(parts[i]), int(parts[i + 1]), bool(parts[i + 2]), next(iter(body.values())) or {}))
        _docs[path] = out
    return copy.deepcopy(_docs[path])


# ---------- モデル ----------
_files = {}
def fix_images():
    """読めない画像を、Unity と同じように、同じ名前のファイルを Assets から探してつなぎます。"""
    if not _files:
        for p in GUID.values():
            if p.lower().endswith((".png", ".jpg", ".jpeg", ".tga")): _files.setdefault(os.path.basename(p).lower().replace(" ", "_"), p)
    for im in bpy.data.images:
        if im.source != "FILE" or not im.filepath: continue
        if os.path.exists(bpy.path.abspath(im.filepath)): continue
        base = re.split(r"[\\/]", im.filepath)[-1].lower().replace(" ", "_")
        if base in _files: im.filepath = _files[base]; im.reload()
class Model:
    """1 つのモデルファイルを、部品（元の Blender の物）の一覧として持ちます。"""
    def __init__(s, path):
        s.path, s.parts, s._fs = path, [], None
        before = set(bpy.data.objects)
        before_act = set(bpy.data.actions)
        ext = os.path.splitext(path)[1].lower()
        if ext == ".fbx": bpy.ops.wm.fbx_import(filepath=path, use_anim=True, ignore_leaf_bones=False)
        elif ext == ".obj": bpy.ops.wm.obj_import(filepath=path, forward_axis="NEGATIVE_Z", up_axis="Y")
        else: bpy.ops.import_scene.gltf(filepath=path)
        for o in [o for o in bpy.data.objects if o not in before and o.type in ("LIGHT", "CAMERA")]:
            for c in o.children: w = c.matrix_world.copy(); c.parent = None; c.matrix_world = w
            bpy.data.objects.remove(o)
        new = [o for o in bpy.data.objects if o not in before]
        fix_images()
        s.actions = [a for a in bpy.data.actions if a not in before_act]
        s.all = new
        bpy.context.view_layer.update()
        base = lambda o: re.sub(r"\.\d{3}$", "", o.name)
        s.name = {o: base(o) for o in new}
        s.roots = [o for o in new if o.parent not in new]
        s.world = {o: o.matrix_world.copy() for o in new}
        s.skinned = any(o.type == "ARMATURE" for o in new)
        s.remap, s.old = {}, {}
        meta = open(path + ".meta", encoding="utf-8", errors="ignore").read()
        try:
            body = yaml.load(meta, Loader=Loader)
            imp = body.get("ModelImporter") or {}
            for k, v in (imp.get("fileIDToRecycleName") or {}).items(): s.old[int(k)] = v
            for e in (imp.get("internalIDToNameTable") or []): s.old[int(next(iter(e["first"].values())))] = e["second"]
            for e in (imp.get("externalObjects") or []):
                if "Material" in e["first"]["type"]: s.remap[e["first"]["name"]] = e["second"].get("guid")
        except Exception as e: print("meta", path, e)
        # 骨付きの FBX は、体と骨組みが並んで根に入っている（Blender は体を骨組みの子に移す）
        s.collapsed = ext in (".fbx", ".obj") and len(s.roots) == 1 and not s.skinned
        s.unit = 1.0
        # Unity の fileID（名前の道筋のハッシュ）→ 部品
        s.ids = {}
        def walk(o, trail):
            p = "//RootNode/" + "/".join(trail)
            for t in ("GameObject", "Transform", "MeshRenderer", "SkinnedMeshRenderer", "MeshFilter"):
                s.ids[signed_hash(f"Type:{t}->{p}0")] = (t, o)
            if o.type == "MESH": s.ids[signed_hash(f"Type:Mesh->{s.name[o]}0")] = ("Mesh", o)
            for c in o.children: walk(c, trail + [s.name[c]])
        for r in s.roots: walk(r, ["root"] if s.collapsed else [s.name[r]])
        for k, v in s.old.items():
            o = next((o for o in new if s.name[o] == v and (o.type == "MESH" or k // 100000 != 43)), None)
            if o: s.ids[k] = ({1: "GameObject", 4: "Transform", 43: "Mesh", 23: "MeshRenderer"}.get(k // 100000, "?"), o)
        for r in s.roots:
            for t in ("MeshRenderer", "SkinnedMeshRenderer"): s.ids[signed_hash(f"Type:{t}->//RootNode/root0")] = (t, r)
        for o in new:
            for c in list(o.users_collection): c.objects.unlink(o)

    def unity_world(s, o):
        """モデルの中での、Unity から見た部品の行列（大きさの単位は Unity の Transform と同じ）。"""
        m = B2U @ s.world[o] @ MIRROR
        return m @ Matrix.Scale(1 / s.file_scale(), 4)
    def file_scale(s):
        if s._fs is None:
            s._fs = 1.0
            if s.path.lower().endswith(".fbx"):
                b = open(s.path, "rb").read(); i = b.find(b"UnitScaleFactor")
                m = re.search(rb"UnitScaleFactor.{0,60}?D(.{8})", b[i:i + 200], re.S)
                s._fs = (struct.unpack("<d", m.group(1))[0] if m else 1.0) / 100
        return s._fs


_models = {}
def model(path):
    if path not in _models: _models[path] = Model(path)
    return _models[path]


# ---------- Prefab をほどく ----------
def set_prop(d, path, val, ref):
    parts = re.findall(r"[^.\[\]]+|\[\d+\]", path.replace(".Array.data", ""))
    cur = d
    for i, p in enumerate(parts):
        last = i == len(parts) - 1
        if p.startswith("["):
            k = int(p[1:-1])
            while len(cur) <= k: cur.append({} if not last else None)
        else: k = p
        if last:
            old = cur[k] if isinstance(cur, list) else cur.get(k) if isinstance(cur, dict) else None
            if ref and ref.get("fileID"): cur[k] = ref
            else:
                try: cur[k] = float(val) if re.fullmatch(r"-?[\d.]+(e-?\d+)?", str(val)) and not isinstance(old, str) else val
                except (TypeError, ValueError): cur[k] = val
        else:
            if isinstance(cur, dict) and (k not in cur or cur[k] is None): cur[k] = [] if parts[i + 1].startswith("[") else {}
            cur = cur[k]


def flatten(path):
    """{fileID: Obj}。入れ子の Prefab の fileID は、Unity と同じ XOR で作ります。"""
    if path.lower().endswith(MODEL_EXT):
        m = model(path)
        d = {ROOT_GO: Obj(1, {"m_Name": os.path.splitext(os.path.basename(path))[0], "m_IsActive": 1}),
             ROOT_TF: Obj(4, {"m_GameObject": {"fileID": ROOT_GO}, "m_Father": {"fileID": 0}})}
        if m.collapsed: loc, rot, scl = m.unity_world(m.roots[0]).decompose()
        else: loc, rot, scl = Vector(), Quaternion(), Vector((1, 1, 1))
        t = d[ROOT_TF].d
        t["m_LocalPosition"], t["m_LocalScale"] = dict(zip("xyz", loc)), dict(zip("xyz", scl))
        t["m_LocalRotation"] = {"x": rot.x, "y": rot.y, "z": rot.z, "w": rot.w}
        d["MODEL"] = Obj("MODEL", {"m_GameObject": {"fileID": ROOT_GO}, "path": path, "mats": {}, "hidden": set(), "tf": {}, "init": (loc.copy(), rot.copy(), scl.copy())})
        return d
    docs = read_docs(path)
    out = {}
    inst = []
    for cls, fid, stripped, d in docs:
        if cls == 1001: inst.append((fid, d))
        elif not stripped: out[fid] = Obj(cls, d)
    for fid, d in inst:
        src = GUID.get((d.get("m_SourcePrefab") or {}).get("guid", ""))
        if not src or not os.path.exists(src): continue
        sub = flatten(src)
        is_model = src.lower().endswith(MODEL_EXT)
        mod = d["m_Modification"]
        mods = mod.get("m_Modifications") or []
        if is_model:
            m = model(src); mo = sub["MODEL"].d
            gl = src.lower().endswith((".gltf", ".glb"))
            pos_t = [x["target"]["fileID"] for x in mods if x["propertyPath"].startswith("m_LocalPosition")]
            root_t = pos_t[0] if gl and pos_t else ROOT_TF
            nm_t = [x["target"]["fileID"] for x in mods if x["propertyPath"] == "m_Name"]
            root_g = nm_t[0] if gl and nm_t else ROOT_GO
            mo["root_alias"] = {root_t, root_g}
        for x in mods:
            t, p = x["target"]["fileID"], x["propertyPath"]
            ref = x.get("objectReference")
            if is_model:
                if t in (root_t, ROOT_TF, 400000): t = ROOT_TF
                elif t in (root_g, ROOT_GO, 100000): t = ROOT_GO
                elif "m_Materials" in p:
                    i = int(re.search(r"\[(\d+)\]", p).group(1))
                    o = m.ids.get(t, (None, None))[1]
                    mo["mats"][(o, i)] = ref; continue
                elif t in m.ids:
                    kind, o = m.ids[t]
                    if p in ("m_IsActive", "m_Enabled") and str(x["value"]) == "0": mo["hidden"].add(o)
                    elif p.startswith("m_Local") and "Hint" not in p: mo["tf"].setdefault(o, {})[p] = float(x["value"])
                    continue
                else: continue
            if t in sub:
                try: set_prop(sub[t].d, p, x.get("value"), ref)
                except Exception as e: print("mod", p, e)
        dead = {r["fileID"] for r in (mod.get("m_RemovedComponents") or [])} | {r["fileID"] for r in (mod.get("m_RemovedGameObjects") or [])}
        for r in dead: sub.pop(r, None)
        ren = {}
        for k in sub: ren[k] = (f"{fid}/{k}" if isinstance(k, str) else (fid ^ k) & MASK)
        if is_model:
            for h in m.ids: ren.setdefault(h, (fid ^ h) & MASK)
        def fix(v):
            if isinstance(v, dict):
                if "fileID" in v and "guid" not in v:
                    if v["fileID"] in ren: v["fileID"] = ren[v["fileID"]]
                else: [fix(x) for x in v.values()]
            elif isinstance(v, list): [fix(x) for x in v]
        for k, o in sub.items():
            if o.cls == 114: [fix(v) for kk, v in o.d.items() if kk not in ("m_GameObject", "m_Script")]
            for f in ("m_GameObject", "m_Father"):
                r = o.d.get(f)
                if isinstance(r, dict) and r.get("fileID") in ren: r["fileID"] = ren[r["fileID"]]
            if o.cls in (4, 224) and (o.d.get("m_Father") or {}).get("fileID", 0) == 0:
                o.d["m_Father"] = {"fileID": (mod.get("m_TransformParent") or {}).get("fileID", 0)}
            if o.cls == "MODEL":
                if "alias" not in o.d: o.d["alias"] = {}
                if is_model: o.d["alias"] = {ren[h]: ("root" if v[1] in m.roots and m.collapsed else v[1]) for h, v in m.ids.items() if v[0] == "Transform"}; o.d["root_id"] = ren[ROOT_TF]
                else: o.d["alias"] = {(fid ^ a) & MASK: b for a, b in o.d["alias"].items()}; o.d["root_id"] = ren.get(o.d["root_id"], o.d["root_id"])
                if is_model and gl:
                    for a in mo["root_alias"]: o.d["alias"][(fid ^ a) & MASK] = "root"
            out[ren[k]] = o
    return out


def local_matrix(d):
    v = lambda k, ax, df: [float((d.get(k) or {}).get(a, df[i]) or 0) for i, a in enumerate(ax)]
    p, q, s = v("m_LocalPosition", "xyz", (0, 0, 0)), v("m_LocalRotation", "xyzw", (0, 0, 0, 1)), v("m_LocalScale", "xyz", (1, 1, 1))
    r = Quaternion((q[3], q[0], q[1], q[2])).normalized() if any(q) else Quaternion()
    return Matrix.LocRotScale(Vector(p), r, Vector(s))


# ---------- 組み立て ----------
class Node:
    def __init__(s, fid, name): s.fid, s.name, s.parent, s.kids, s.local, s.comps, s.active = fid, name, None, [], Matrix(), [], True; s.rect = None; s.size = None
    @property
    def world(s): return s.parent.world @ s.local if s.parent else s.local
    @property
    def visible(s): return s.active and (s.parent.visible if s.parent else True)
    @property
    def path(s): return (s.parent.path + "/" if s.parent else "") + s.name
    def walk(s):
        yield s
        for k in s.kids: yield from k.walk()
    def find(s, name): return next((n for n in s.walk() if n.name == name), None)
    def find_all(s, name): return [n for n in s.walk() if n.name == name]


def load(path):
    """Unity のシーンか Prefab を、Node の木にして返します（根の一覧）。"""
    objs = flatten(path)
    go_node, tf_node, alias = {}, {}, {}
    for k, o in objs.items():
        if o.cls == 1:
            n = Node(k, str(o.d.get("m_Name"))); n.active = str(o.d.get("m_IsActive", 1)) not in ("0", "0.0"); go_node[k] = n
    for k, o in objs.items():
        if o.cls in (4, 224):
            n = go_node.get((o.d.get("m_GameObject") or {}).get("fileID"))
            if n: tf_node[k] = n; n.local = local_matrix(o.d)
        elif o.cls == "MODEL":
            for a, b in o.d["alias"].items(): alias[a] = (o.d["root_id"], b)
    for k, o in objs.items():
        if o.cls in (4, 224) and k in tf_node:
            f = (o.d.get("m_Father") or {}).get("fileID", 0)
            n = tf_node[k]
            if f in tf_node: n.parent = tf_node[f]
            elif f in alias and alias[f][0] in tf_node: n.parent = tf_node[alias[f][0]]; n.bone = alias[f][1]
            if n.parent: n.parent.kids.append(n)
            if o.cls == 224: n.rect = o.d
        elif o.cls not in (1,):
            n = go_node.get((o.d.get("m_GameObject") or {}).get("fileID"))
            if n: n.comps.append(o)
    roots = [n for n in go_node.values() if n.parent is None]
    for r in roots:
        for n in r.walk(): layout(n)
    return roots


# ---------- 画面部品（uGUI・TextMeshPro） ----------
def layout(n):
    """RectTransform の錨から、位置と大きさを求めます。親を先に呼びます。"""
    if not n.rect: return
    g = lambda k, df: Vector([float((n.rect.get(k) or {}).get(a, df)) for a in "xy"])
    a0, a1, piv, size, pos = g("m_AnchorMin", .5), g("m_AnchorMax", .5), g("m_Pivot", .5), g("m_SizeDelta", 0), g("m_AnchoredPosition", 0)
    ps, pp = n.parent.size if n.parent and n.parent.size else (Vector((0, 0)), Vector((.5, .5)))
    mul = lambda a, b: Vector((a.x * b.x, a.y * b.y))
    n.size = (mul(ps, a1 - a0) + size, piv)
    ref = mul(ps, a0 - pp) + mul(mul(ps, a1 - a0), piv)
    l, r, s = n.local.decompose(); n.local = Matrix.LocRotScale(Vector((ref.x + pos.x, ref.y + pos.y, l.z)), r, s)

FONT = os.path.join(ASSETS, "ArtisticResources/ThirdParty/FONTDASU/Shippori Mincho B1/ShipporiMinchoB1-Bold-Subset.ttf")
def text_image(d, w, h, unit):
    """TextMeshPro の文字を、透ける絵にします。unit は、字の大きさ 1 が占める長さです。"""
    from PIL import Image, ImageDraw, ImageFont
    fs = float(d["m_fontSize"]) * unit; k = 1400 / max(w, h)
    runs, cur = [[]], 1.0
    for tok in re.split(r"(<[^>]+>|\n)", str(d["m_text"])):
        if tok == "\n": runs.append([])
        elif tok.startswith("<size="): cur = float(re.search(r"[\d.]+", tok).group()) / 100
        elif tok.startswith("<"): cur = 1.0
        elif tok: runs[-1].append((tok, ImageFont.truetype(FONT, max(1, round(fs * k * cur)))))
    im = Image.new("RGBA", (max(1, round(w * k)), max(1, round(h * k))), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    c = d["m_fontColor"]; col = tuple(round(255 * float(c[x])) for x in "rgb") + (255,)
    lh = fs * k * (1.45 + float(d.get("m_lineSpacing") or 0) / 100)
    y = im.height / 2 - lh * (len(runs) - 1) / 2
    for line in runs:
        x = im.width / 2 - sum(f.getlength(t) for t, f in line) / 2
        for t, f in line: dr.text((x, y), t, font=f, fill=col, anchor="lm"); x += f.getlength(t)
        y += lh
    p = os.path.join(bpy.app.tempdir, f"text_{xxhash.xxh64(repr((d['m_text'], w, h)).encode()).hexdigest()}.png"); im.save(p); return p

def ui_card(n, path, w, h, piv, e, coll):
    x0, y0 = -w * piv.x, -h * piv.y
    v = np.array([(x0, y0, 0), (x0 + w, y0, 0), (x0 + w, y0 + h, 0), (x0, y0 + h, 0)], np.float32)
    me = make_mesh(n.name, v, np.array([(0, 2, 1), (0, 3, 2)]), np.array([(0, 0), (1, 0), (1, 1), (0, 1)], np.float32))
    m = bpy.data.materials.new("UI_" + n.name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = image(path); t.extension = "CLIP"
    nt.links.new(t.outputs[0], b.inputs["Base Color"]); nt.links.new(t.outputs[1], b.inputs["Alpha"])
    nt.links.new(t.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = .25; b.inputs["Roughness"].default_value = 1; b.inputs["Specular IOR Level"].default_value = 0
    me.materials.append(m); o = bpy.data.objects.new(n.name, me); o.visible_shadow = False
    attach(o, e, Matrix.Translation((0, 0, -.004 / max(1e-6, n.world.to_scale().z))), coll); return o


# ---------- マテリアル ----------
_mats, _imgs = {}, {}
def image(path, data=False):
    if path not in _imgs:
        _imgs[path] = bpy.data.images.load(path)
    im = _imgs[path]
    if data: im.colorspace_settings.name = "Non-Color"
    return im

def mat_data(path):
    d = next(d for c, _, _, d in read_docs(path) if c == 21)
    p = d["m_SavedProperties"]
    flat = lambda l: {k: v for e in (p.get(l) or []) for k, v in e.items()}
    return d["m_Name"], flat("m_TexEnvs"), flat("m_Floats"), flat("m_Colors")

def srgb(c): return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
def lin(c): return tuple(srgb(max(0, float(c[k]))) for k in "rgb") + (float(c.get("a", 1)),)

HOOK = {}  # マテリアル名 → 作り直す関数
def material(path):
    if path in _mats: return _mats[path]
    name, tex, fl, col = mat_data(path)
    m = bpy.data.materials.new(name); _mats[path] = m
    if name in HOOK: HOOK[name](m, tex, fl, col); return m
    m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    c = col.get("_BaseColor") or col.get("_Color") or {"r": 1, "g": 1, "b": 1, "a": 1}
    b.inputs["Base Color"].default_value = lin(c)
    b.inputs["Roughness"].default_value = 1 - .6 * float(fl.get("_Smoothness", .3))
    b.inputs["Specular IOR Level"].default_value = .25
    if float(fl.get("_Surface", 0)) > 0 and float(c.get("a", 1)) < 1: b.inputs["Alpha"].default_value = float(c["a"])
    tx = next((tex[k] for k in ("_BaseMap", "_MainTex", "_Gradient", "_Palette") if k in tex and (tex[k].get("m_Texture") or {}).get("guid") in GUID), None)
    if tx:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = image(GUID[tx["m_Texture"]["guid"]])
        if max(t.image.size) <= 256: t.interpolation = "Closest" if "alette" in t.image.name else "Linear"
        mul = nt.nodes.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs[0].default_value = 1
        mul.inputs[7].default_value = lin(c)
        nt.links.new(t.outputs[0], mul.inputs[6]); nt.links.new(mul.outputs[2], b.inputs["Base Color"])
        if float(fl.get("_AlphaClip", 0)) > 0: nt.links.new(t.outputs[1], b.inputs["Alpha"])
    e = col.get("_EmissionColor")
    if e and max(float(e[k]) for k in "rgb") > .01:
        b.inputs["Emission Color"].default_value = lin(e); b.inputs["Emission Strength"].default_value = 1
    return m


# ---------- Mesh ----------
_mesh = {}
def yaml_mesh(path):
    if path in _mesh: return _mesh[path]
    d = next(d for c, _, _, d in read_docs(path) if c == 43)
    vd = d["m_VertexData"]; n = vd["m_VertexCount"]; raw = bytes.fromhex(str(vd["_typelessdata"]))
    ch = vd["m_Channels"]
    size = {0: 4, 1: 2, 2: 1, 3: 1}
    streams = {}
    for c in ch:
        if c["dimension"] & 15: streams[c["stream"]] = max(streams.get(c["stream"], 0), c["offset"] + size.get(c["format"], 4) * (c["dimension"] & 15))
    off, start = 0, {}
    for s in sorted(streams): start[s] = off; off = (off + streams[s] * n + 15) & ~15
    def get(i):
        c = ch[i]; dim = c["dimension"] & 15
        if not dim: return None
        st = streams[c["stream"]]; a = np.frombuffer(raw, np.uint8)[start[c["stream"]]:start[c["stream"]] + st * n].reshape(n, st)
        t = {0: np.float32, 1: np.float16}[c["format"]]
        w = size[c["format"]] * dim
        return np.frombuffer(a[:, c["offset"]:c["offset"] + w].tobytes(), t).reshape(n, dim).astype(np.float32)
    ib = bytes.fromhex(str(d["m_IndexBuffer"])); fmt = np.uint32 if d.get("m_IndexFormat") else np.uint16
    idx = np.frombuffer(ib, fmt)
    tris, mi = [], []
    for k, sm in enumerate(d["m_SubMeshes"]):
        f = sm["firstByte"] // idx.itemsize
        t = idx[f:f + sm["indexCount"]].reshape(-1, 3).astype(int) + sm.get("baseVertex", 0)
        tris.append(t); mi += [k] * len(t)
    me = make_mesh(d["m_Name"], get(0), np.concatenate(tris), get(4), mi)
    _mesh[path] = me
    return me

def make_mesh(name, v, tris, uv=None, mi=None, smooth=False):
    """Unity の頂点から Blender の Mesh を作ります。頂点は Unity の座標のままです。"""
    me = bpy.data.meshes.new(name)
    me.from_pydata(v.tolist(), [], tris[:, ::-1].tolist())  # Unity は左手系なので面の向きを返す
    if uv is not None:
        l = me.uv_layers.new(); vi = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", vi)
        l.data.foreach_set("uv", uv[vi][:, :2].astype(np.float32).ravel())
    if mi: me.polygons.foreach_set("material_index", mi)
    if smooth: me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()
    return me

def primitive(fid):
    k = f"prim{fid}"
    if k in _mesh: return _mesh[k]
    import bmesh
    bm = bmesh.new()
    if fid == 10202: bmesh.ops.create_cube(bm, size=1)
    elif fid == 10207: bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=.5)
    elif fid == 10206: bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=.5, radius2=.5, depth=2)
    elif fid == 10208: bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=.5); [setattr(v.co, "z", v.co.z + (.5 if v.co.z > 0 else -.5)) for v in bm.verts]
    elif fid == 10209: bmesh.ops.create_grid(bm, x_segments=10, y_segments=10, size=5)
    else: bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=.5)
    if fid in (10206, 10207, 10208, 10209):
        for v in bm.verts: v.co = Vector((v.co.x, v.co.z, v.co.y))
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    me = bpy.data.meshes.new(k); bm.to_mesh(me); bm.free()
    if fid in (10206, 10207, 10208): me.polygons.foreach_set("use_smooth", [len(p.vertices) < 5 for p in me.polygons])
    _mesh[k] = me
    return me


# ---------- Terrain ----------
def terrain(path, step=2):
    env = UnityPy.load(path); td = tex = None
    for o in env.objects:
        if o.type.name == "TerrainData": td = o.read_typetree(); af = o.assets_file
        if o.type.name == "Texture2D": tex = o.read()
    hm = td["m_Heightmap"]; r = hm["m_Resolution"]
    h = np.array(hm["m_Heights"], np.float32).reshape(r, r)[::step, ::step] / 32766 * hm["m_Scale"]["y"]
    n = h.shape[0]; sx, sz = hm["m_Scale"]["x"] * step, hm["m_Scale"]["z"] * step
    zz, xx = np.mgrid[0:n, 0:n]
    v = np.stack([xx * sx, h, zz * sz], -1).reshape(-1, 3)
    i = (zz[:-1, :-1] * n + xx[:-1, :-1]).ravel()
    tris = np.concatenate([np.stack([i, i + n, i + n + 1], 1), np.stack([i, i + n + 1, i + 1], 1)])
    uv = np.stack([xx / (n - 1), zz / (n - 1)], -1).reshape(-1, 2)
    me = make_mesh(os.path.basename(path)[:-6], v, tris, uv, smooth=True)
    layers = []
    sp = td["m_SplatDatabase"]
    for ref in sp["m_TerrainLayers"]:
        g = af.externals[ref["m_FileID"] - 1].guid if ref["m_FileID"] else None
        g = g if isinstance(g, str) else (g.hex() if g else None)
        layers.append(g)
    return me, tex, layers, (n - 1) * sx

def swap_guid(g):  # バイナリの中の GUID は、半分ずつ入れ替わっていることがある
    return g if g in GUID else "".join(g[i + 1] + g[i] for i in range(0, 32, 2))

_terr = {}
def terrain_mesh(path):
    if path in _terr: return _terr[path]
    me, tex, layers, size = terrain(path)
    m = bpy.data.materials.new("Terrain_" + me.name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = .95; b.inputs["Specular IOR Level"].default_value = .1
    ctl = None
    if tex and len(layers) > 1:
        img = tex.image.convert("RGBA"); p = os.path.join(bpy.app.tempdir, me.name + "_splat.png"); img.save(p)
        ctl = nt.nodes.new("ShaderNodeTexImage"); ctl.image = image(p, True)
        sep = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(ctl.outputs[0], sep.inputs[0])
    prev = None
    uvn = nt.nodes.new("ShaderNodeUVMap")
    for i, g in enumerate(layers[:3]):
        g = swap_guid(g)
        if g not in GUID: print("no layer", g); continue
        d = next(iter(yaml.load(re.split(r"^--- .*\n", open(GUID[g]).read(), flags=re.M)[1], Loader=Loader).values()))
        t = nt.nodes.new("ShaderNodeTexImage")
        dg = (d.get("m_DiffuseTexture") or {}).get("guid")
        if dg in GUID: t.image = image(GUID[dg])
        mp = nt.nodes.new("ShaderNodeMapping"); ts = d["m_TileSize"]
        mp.inputs["Scale"].default_value = (size / float(ts["x"]), size / float(ts["y"]), 1)
        nt.links.new(uvn.outputs[0], mp.inputs[0]); nt.links.new(mp.outputs[0], t.inputs[0])
        print("  layer", os.path.basename(GUID[g]), os.path.basename(GUID.get(dg, "-")), ts, d.get("m_DiffuseRemapMax"))
        if prev is None: prev = t.outputs[0]
        else:
            mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
            col = t.outputs[0]
            if "Caustic" in GUID.get(dg, ""):  # 小川です。白黒の波の絵なので、海と同じ水の色を足します
                w = nt.nodes.new("ShaderNodeMix"); w.data_type = "RGBA"; nt.links.new(col, w.inputs[0]); w.inputs[6].default_value = (.03, .42, .62, 1); w.inputs[7].default_value = (.8, 1, 1, 1); col = w.outputs[2]
            nt.links.new(sep.outputs[i], mx.inputs[0]); nt.links.new(prev, mx.inputs[6]); nt.links.new(col, mx.inputs[7]); prev = mx.outputs[2]
    if prev: nt.links.new(prev, b.inputs["Base Color"])
    me.materials.append(m); _terr[path] = me
    return me


# ---------- Blender に置く ----------
class Placed:
    """置いた Node と、Blender の物の対応。"""
    def __init__(s): s.empty, s.objs, s.nodes = {}, {}, []

def place(roots, coll, skip=lambda n: False, show_hidden=False):
    """Node の木を、Empty の親子と物にして coll に置きます。{Node: Empty} と {Node: [物]} を返します。"""
    P = Placed()
    def go(n, par):
        if skip(n): return
        e = bpy.data.objects.new(n.name, None); e.empty_display_size = .01; coll.objects.link(e)
        e.parent = par
        loc, rot, scl = n.local.decompose()
        # 親子は Unity の座標のまま組み、いちばん上だけ U2B を掛ける
        e.matrix_basis = (U2B @ n.local) if par is None else n.local
        P.empty[n] = e; P.nodes.append(n)
        vis = show_hidden or n.visible
        made = build(n, e, coll) if vis else []
        P.objs[n] = made
        for k in n.kids: go(k, e)
    for r in roots: go(r, None)
    return P

def attach(o, e, m, coll):
    coll.objects.link(o); o.parent = e; o.matrix_parent_inverse = Matrix(); o.matrix_basis = m

def build(n, e, coll):
    made = []
    mf = next((c for c in n.comps if c.cls == 33), None); mr = next((c for c in n.comps if c.cls == 23), None)
    if mr and mf and str(mr.d.get("m_Enabled", 1)) not in ("0", "0.0"):
        ref = mf.d.get("m_Mesh") or {}; g = ref.get("guid", ""); fid = ref.get("fileID"); mats = [m for m in (mr.d.get("m_Materials") or [])]
        p = GUID.get(g); me = None; mtx = Matrix()
        if g.startswith("0000000000000000e"): me = primitive(fid)
        elif p and p.endswith(".asset"): me = yaml_mesh(p)
        elif p and p.lower().endswith(MODEL_EXT):
            m = model(p); hit = m.ids.get(fid)
            src = hit[1] if hit else next((o for o in m.all if o.type == "MESH"), None)
            if not hit and sum(o.type == "MESH" for o in m.all) > 1: print("mesh?", n.path, p, fid)
            if src: me = src.data; mtx = B2U.copy() if p.lower().endswith((".gltf", ".glb")) else MIRROR @ Matrix.Scale(m.file_scale(), 4)
        if me:
            o = bpy.data.objects.new(n.name, me); attach(o, e, mtx, coll); made.append(o); set_mats(o, mats)
    for c in n.comps:
        if c.cls == 218 or c.cls == 154:
            g = (c.d.get("m_TerrainData") or {}).get("guid")
            if g in GUID and c.cls == 218:
                o = bpy.data.objects.new(n.name, terrain_mesh(GUID[g])); coll.objects.link(o)
                o.matrix_world = U2B @ Matrix.Translation(n.world.to_translation())  # Terrain は回転と拡大を無視する
                made.append(o)
        if c.cls == "MODEL": made += build_model(n, c.d, e, coll)
        if c.cls == 114 and n.size:
            (w, h), piv = n.size
            pic = GUID.get((c.d.get("m_Texture") or c.d.get("m_Sprite") or {}).get("guid"))
            if "m_text" in c.d and c.d["m_text"]: made.append(ui_card(n, text_image(c.d, w, h, .1 if mr else 1), w, h, piv, e, coll))
            elif pic and pic.endswith(".png"): made.append(ui_card(n, pic, w, h, piv, e, coll))
    return made

def set_mats(o, refs):
    for i, r in enumerate(refs):
        p = GUID.get((r or {}).get("guid", "")) if isinstance(r, dict) else None
        if p and p.endswith(".mat"):
            if i >= len(o.data.materials):
                if o.data.users > 1 and len(o.data.materials) <= i: 
                    while len(o.data.materials) <= i: o.data.materials.append(None)
                else:
                    while len(o.data.materials) <= i: o.data.materials.append(None)
            o.material_slots[i].link = "OBJECT"; o.material_slots[i].material = material(p)

_order = {}
def first_use(o):
    k = o.data.name
    if k not in _order:
        a = np.empty(len(o.data.polygons), np.int32); o.data.polygons.foreach_get("material_index", a)
        u, f = np.unique(a, return_index=True); _order[k] = [int(x) for x in u[np.argsort(f)]]
    return _order[k]

def build_model(n, d, e, coll):
    m = model(d["path"]); made = []; new = {}
    # 根の Transform は Node 側が持つので、モデルの中では根の行列を打ち消す
    base = Matrix()
    if m.collapsed: base = m.unity_world(m.roots[0]).inverted()
    hold = bpy.data.objects.new(n.name + "_model", None); hold.empty_display_size = .01
    attach(hold, e, base @ B2U, coll); made.append(hold)
    for o in m.all:
        c = o.copy(); new[o] = c; coll.objects.link(c)
        if c.animation_data: c.animation_data_clear()
    for o, c in new.items():
        if o.parent in new:
            c.parent = new[o.parent]; c.parent_type = o.parent_type; c.parent_bone = o.parent_bone; c.matrix_parent_inverse = o.matrix_parent_inverse
            c.matrix_basis = o.matrix_basis
        else: c.parent = hold; c.matrix_parent_inverse = Matrix(); c.matrix_basis = o.matrix_basis
        t = d["tf"].get(o)
        if t:
            l, r, s = c.matrix_basis.decompose()
            f = m.file_scale(); s2 = [t.get(f"m_LocalScale.{a}", None) for a in "xyz"]
            if all(v is not None for v in s2) and max(s2) < 1e-4: c.hide_render = True
        for md in c.modifiers:
            if md.type == "ARMATURE" and md.object in new: md.object = new[md.object]
        if o in d["hidden"]: c.hide_render = True; c.hide_viewport = True
        if c.type == "MESH":
            while len(c.data.materials) < max([1] + [i + 1 for (q, i) in d["mats"] if q in (o, None)]): c.data.materials.append(None)
            order = first_use(o)
            for j, sl in enumerate(c.material_slots):
                i = order.index(j) if j in order else j  # Unity の材質の順番は、面に初めて使われた順です
                nm = re.sub(r"\.\d{3}$", "", sl.material.name) if sl.material else ""
                ref = d["mats"].get((o, i)) or d["mats"].get((None, i) if len([x for x in m.all if x.type == "MESH"]) == 1 else "-")
                g = (ref or {}).get("guid") or m.remap.get(nm)
                if g in GUID and GUID[g].endswith(".mat"): sl.link = "OBJECT"; sl.material = material(GUID[g])
        made.append(c)
    return made
