"""ティザーの舞台です。Unity のシーンを復元し、水・空・口・フォークと、演出の部品を足します。

位置はすべて Unity の座標（メートル、y が上）で書きます。
"""
import math, os, random, tempfile
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Quaternion, Vector
import unity_scene as U

FIELD_STEP = "68c3756681ff4bc0ad182cea73c2133f"
V = Vector
FOODS = "apple carrot chestnut chicken cow fish mushroom pig pumpkin sheep shell shrimp tomato turnip".split()
OLD_SKIP = {"QuestRig", "DesktopRig", "AprilTagDetection", "Hud", "Mist Curtain", "Eye_ViewerLeft", "Eye_ViewerRight",
            "StandArea", "Footprint", "WorryMark", "CloudRing", "Glow", "Subtitle", "SubtitleScroll"}


def clamp(x, a=0., b=1.): return max(a, min(b, x))
def smooth(t): t = clamp(t); return t * t * (3 - 2 * t)
def out_cubic(t): return 1 - (1 - clamp(t)) ** 3
def out_expo(t): t = clamp(t); return 1 if t >= 1 else 1 - 2 ** (-10 * t)
def in_cubic(t): return clamp(t) ** 3
def in_out(t): t = clamp(t); return 4 * t ** 3 if t < .5 else 1 - (-2 * t + 2) ** 3 / 2
def out_back(t, s=1.9): t = clamp(t) - 1; return 1 + (s + 1) * t ** 3 + s * t * t
def lerp(a, b, t): return a + (b - a) * t
def look_rot(fwd, up=V((0, 1, 0))):
    """Unity の Quaternion.LookRotation と同じ向き（z が前、y が上）。"""
    f = V(fwd).normalized(); r = V(up).cross(f)
    r = r.normalized() if r.length > 1e-6 else V((1, 0, 0))
    u = f.cross(r)
    return Matrix((r, u, f)).transposed().to_quaternion()
def yaw(d): return Quaternion((0, 1, 0), math.radians(d))
def euler(x, y, z): return yaw(y) @ Quaternion((1, 0, 0), math.radians(x)) @ Quaternion((0, 0, 1), math.radians(z))


# ---------- マテリアル ----------
def new_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    return m, m.node_tree, m.node_tree.nodes["Principled BSDF"]

def flat(name, rgb, rough=.8, emit=0., spec=.2, metal=0.):
    m, nt, b = new_mat(name)
    c = tuple(U.srgb(x) for x in rgb) + (1,)
    b.inputs["Base Color"].default_value = c; b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = spec; b.inputs["Metallic"].default_value = metal
    if emit: b.inputs["Emission Color"].default_value = c; b.inputs["Emission Strength"].default_value = emit
    return m

TIME = []  # 水のように時間で動くマテリアルの Value ノード
def water_material(m, *_):
    """Uber Stylized Water（Wavy）の色を移した水です。浅い所は青緑、深い所は青、岸と水面に白い泡が出ます。"""
    m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; N = nt.nodes.new; L = nt.links.new
    at = N("ShaderNodeAttribute"); at.attribute_name = "depth"
    ramp = N("ShaderNodeValToRGB"); e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0, (.13, .72, .66, 1); e[1].position, e[1].color = 1, (.01, .30, .58, 1)
    x = e.new(.35); x.color = (.03, .55, .70, 1)
    L(at.outputs["Fac"], ramp.inputs[0])
    t = N("ShaderNodeValue"); TIME.append(t)
    co = N("ShaderNodeTexCoord"); 
    def foam(scale, speed, lo, hi, warp):
        mp = N("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale, scale, scale)
        L(co.outputs["Object"], mp.inputs[0])
        cz = N("ShaderNodeCombineXYZ"); mt = N("ShaderNodeMath"); mt.operation = "MULTIPLY"; mt.inputs[1].default_value = speed
        L(t.outputs[0], mt.inputs[0]); L(mt.outputs[0], cz.inputs[0]); L(mt.outputs[0], cz.inputs[2]); L(cz.outputs[0], mp.inputs[1])
        ns = N("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 1.1; L(mp.outputs[0], ns.inputs["Vector"])
        ad = N("ShaderNodeMix"); ad.data_type = "VECTOR"; ad.inputs[0].default_value = warp; L(mp.outputs[0], ad.inputs[4]); L(ns.outputs["Color"], ad.inputs[5])
        vo = N("ShaderNodeTexVoronoi"); vo.feature = "DISTANCE_TO_EDGE"; vo.inputs["Scale"].default_value = 1; L(ad.outputs[1], vo.inputs["Vector"])
        mr = N("ShaderNodeMapRange"); mr.inputs[1].default_value = lo; mr.inputs[2].default_value = hi; mr.inputs[3].default_value = 1; mr.inputs[4].default_value = 0
        L(vo.outputs[0], mr.inputs[0]); return mr.outputs[0]
    f1, f2 = foam(26, .5, .015, .05, .25), foam(11, .3, .0, .03, .35)
    # 岸の泡
    sh = N("ShaderNodeMapRange"); sh.inputs[1].default_value = .0; sh.inputs[2].default_value = .16; sh.inputs[3].default_value = 1; sh.inputs[4].default_value = 0
    L(at.outputs["Fac"], sh.inputs[0])
    nz = N("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 40; L(co.outputs["Object"], nz.inputs["Vector"])
    ad = N("ShaderNodeMath"); ad.operation = "ADD"; L(sh.outputs[0], ad.inputs[0]); L(nz.outputs[0], ad.inputs[1])
    st = N("ShaderNodeMapRange"); st.inputs[1].default_value = 1.1; st.inputs[2].default_value = 1.2; L(ad.outputs[0], st.inputs[0])
    m1 = N("ShaderNodeMath"); m1.operation = "MULTIPLY"; L(f1, m1.inputs[0]); m1.inputs[1].default_value = .22
    m2 = N("ShaderNodeMath"); m2.operation = "MULTIPLY"; L(f2, m2.inputs[0]); m2.inputs[1].default_value = .38
    mx1 = N("ShaderNodeMath"); mx1.operation = "MAXIMUM"; L(m1.outputs[0], mx1.inputs[0]); L(m2.outputs[0], mx1.inputs[1])
    mx2 = N("ShaderNodeMath"); mx2.operation = "MAXIMUM"; L(mx1.outputs[0], mx2.inputs[0]); L(st.outputs[0], mx2.inputs[1])
    mix = N("ShaderNodeMix"); mix.data_type = "RGBA"; L(mx2.outputs[0], mix.inputs[0]); L(ramp.outputs[0], mix.inputs[6]); mix.inputs[7].default_value = (.95, 1, 1, 1)
    L(mix.outputs[2], b.inputs["Base Color"]); L(mix.outputs[2], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = .22
    b.inputs["Roughness"].default_value = .18; b.inputs["Specular IOR Level"].default_value = .5
    bp = N("ShaderNodeBump"); bp.inputs["Strength"].default_value = .15; bp.inputs["Distance"].default_value = .004; L(f1, bp.inputs["Height"]); L(bp.outputs[0], b.inputs["Normal"])

U.HOOK["UWa-Template-Wavy"] = water_material


# ---------- 舞台 ----------
class World:
    def __init__(s, room=False, main=True):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.sc = bpy.context.scene; s.coll = bpy.data.collections.new("world"); s.sc.collection.children.link(s.coll)
        s.steps, s.villagers, s.time_fns = [], [], []
        s.main = s.room = None
        s.setup_render()
        chars = [p for p in U.GUID.values() if p.endswith("/Casual_Male.fbx") and "Animated Character" in p][0]
        s.act = {a.name.split("|")[-1]: a for a in U.model(chars).actions}
        if main: s.load_main()
        if room: s.load_room()
        s.cam_setup()

    def setup_render(s):
        r = s.sc.render; r.engine = "CYCLES"; c = s.sc.cycles
        c.samples = 6; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
        c.max_bounces = 3; c.diffuse_bounces = 2; c.glossy_bounces = 1; c.transmission_bounces = 1; c.transparent_max_bounces = 6
        c.caustics_reflective = c.caustics_refractive = False; c.use_adaptive_sampling = False; c.sample_clamp_indirect = 4
        c.blur_glossy = 1; r.use_persistent_data = True
        r.image_settings.file_format = "PNG"; r.image_settings.compression = 15
        s.sc.view_settings.view_transform = "Standard"

    # --- 本編の村 ---
    def load_main(s):
        roots = U.load(U.asset("Scenes/Main.unity"))
        s.main = U.place(roots, s.coll, skip=lambda n: n.name in OLD_SKIP)
        s.nodes = {n.fid: n for n in s.main.nodes}
        base = next(n for n in s.main.nodes if n.name == "MinitureBase"); s.base = base
        by_go = {}
        for r in roots:
            for n in r.walk(): by_go[n.fid] = n
        s.by_go = by_go
        comp_node = {}
        objs = U.flatten(U.asset("Scenes/Main.unity"))
        for k, o in objs.items():
            g = (o.d.get("m_GameObject") or {}).get("fileID")
            if g in by_go: comp_node[k] = by_go[g]
        for n in s.main.nodes:
            for c in n.comps:
                if c.cls != 114 or (c.d.get("m_Script") or {}).get("guid") != FIELD_STEP: continue
                food = U.GUID.get((c.d.get("wantedFood") or {}).get("guid"), "")
                field = next(f for f in ("Village", "Sea", "Grass", "Mount") if f in n.path.split("/")[2])
                hide = [by_go.get(r.get("fileID")) for r in c.d.get("hideWhenDone") or []]
                helped = [comp_node.get(r.get("fileID")) for r in c.d.get("helped") or []]
                s.steps.append(dict(field=field, name=n.name, food=os.path.basename(food)[:-7], node=n,
                                    kids=[k for k in n.kids if k in s.main.empty], hide=[h for h in hide if h in s.main.empty],
                                    helped=[h for h in helped if h in s.main.empty]))
        for n in s.main.nodes:
            for c in n.comps:
                if c.cls == "MODEL" and "Villager_" in c.d["path"]:
                    arm = next(o for o in s.main.objs[n] if o.type == "ARMATURE")
                    s.villagers.append(dict(node=n, arm=arm, pos=n.world.to_translation(), seed=len(s.villagers) * 7.3))
        s.fix_water()
        s.base_mats = {n: s.main.empty[n].matrix_basis.copy() for n in s.main.nodes}
        s.miko = next((n for n in s.main.nodes if n.name == "Miko"), None)

    def all_objs(s, node):
        out = []
        for n in node.walk(): out += s.main.objs.get(n, [])
        return out

    def fix_water(s):
        """水の板を、岸からの深さを持つ細かい格子に置き換えます。"""
        bpy.context.view_layer.update()
        ws = [o for n in s.main.nodes for o in s.main.objs[n] if o.type == "MESH" and any(sl.material and sl.material.name == "UWa-Template-Wavy" for sl in o.material_slots)]
        terr = next(o for n in s.main.nodes for o in s.main.objs[n] if n.name == "Terrain_sea" and o.type == "MESH")
        inv = terr.matrix_world.inverted()
        for w in ws:
            bb = [U.B2U @ w.matrix_world @ V(c) for c in w.bound_box]
            x0, x1 = min(b.x for b in bb), max(b.x for b in bb); z0, z1 = min(b.z for b in bb), max(b.z for b in bb); y = max(b.y for b in bb)
            print("water", w.name, x0, x1, z0, z1, y)
            x0, x1, z0, z1 = max(x0, .036), min(x1, .576), max(z0, -.567), min(z1, -.027)
            n = 90; xs, zs = np.linspace(x0, x1, n), np.linspace(z0, z1, n)
            v = np.array([(x, y, z) for z in zs for x in xs], np.float32)
            i = np.array([(a * n + b) for a in range(n - 1) for b in range(n - 1)])
            tris = np.concatenate([np.stack([i, i + n, i + n + 1], 1), np.stack([i, i + n + 1, i + 1], 1)])
            me = U.make_mesh("water", v, tris, smooth=True)
            dep = []
            for p in v:
                hit, loc, *_ = terr.ray_cast(inv @ (U.U2B @ V((float(p[0]), 1, float(p[2])))), inv.to_3x3() @ V((0, 0, -1)))
                dep.append(clamp((y - (U.B2U @ terr.matrix_world @ loc).y) / .035) if hit else 1.)
            at = me.attributes.new("depth", "FLOAT", "POINT"); at.data.foreach_set("value", dep)
            me.materials.append(U.material(next(p for p in U.GUID.values() if p.endswith("UWa-Template-Wavy.mat"))))
            o = bpy.data.objects.new("Water", me); s.coll.objects.link(o); o.matrix_world = U.U2B
            w.hide_render = True; s.water = o; s.water_y = y

    # --- 稽古の部屋 ---
    def load_room(s):
        roots = U.load(U.asset("Scenes/Tutorial.unity"))
        skip = OLD_SKIP | {"Flow", "Food Shadow", "VideoScreen", "Fields"}
        s.room = U.place([r for r in roots if r.name == "Tutorial Room" or "Room" in r.name], s.coll, skip=lambda n: n.name in skip)
        s.room_objs = [o for n in s.room.nodes for o in s.room.objs[n]]

    # --- 部品 ---
    def prefab(s, rel, skip=lambda n: False, hidden=False):
        """Prefab を 1 つ置き、根の Empty を返します。put() で動かします。"""
        P = U.place(U.load(U.asset("Prefabs/" + rel)), s.coll, skip=skip, show_hidden=hidden)
        root = P.empty[P.nodes[0]]; root["local"] = 1
        root_scale = P.nodes[0].local.to_scale()
        return Thing(root, [o for v in P.objs.values() for o in v], root_scale, P)

    def mesh_part(s, fbx, part, mat):
        m = U.model(U.asset("ArtisticResources/Original/" + fbx + ".fbx"))
        o = next(o for o in m.all if m.name[o] == part)
        e = bpy.data.objects.new(part, None); s.coll.objects.link(e)
        c = bpy.data.objects.new(part, o.data); s.coll.objects.link(c); c.parent = e; c.matrix_basis = U.MIRROR @ Matrix.Scale(m.file_scale(), 4)
        while len(c.data.materials) < 1: c.data.materials.append(None)
        c.material_slots[0].link = "OBJECT"; c.material_slots[0].material = mat if not isinstance(mat, str) else U.material(U.asset(mat))
        return Thing(e, [c], V((1, 1, 1)))

    def mesh_thing(s, me, mat=None):
        if mat: me.materials.append(mat)
        e = bpy.data.objects.new(me.name, None); s.coll.objects.link(e)
        o = bpy.data.objects.new(me.name, me); s.coll.objects.link(o); o.parent = e
        return Thing(e, [o], V((1, 1, 1)))

    def card(s, image, rect=(0, 0, 1, 1)):
        """絵を貼った、透ける板（1 m 四方、z が正面）です。"""
        me = U.make_mesh("card", np.array([(-.5, -.5, 0), (.5, -.5, 0), (.5, .5, 0), (-.5, .5, 0)], np.float32), np.array([(0, 2, 1), (0, 3, 2)]), np.array([(rect[0], rect[1]), (rect[2], rect[1]), (rect[2], rect[3]), (rect[0], rect[3])], np.float32))
        m, nt, b = new_mat("card"); t = nt.nodes.new("ShaderNodeTexImage"); t.image = U.image(image)
        tr = nt.nodes.new("ShaderNodeBsdfTransparent"); em = nt.nodes.new("ShaderNodeEmission"); mx = nt.nodes.new("ShaderNodeMixShader")
        mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 1; mul.name = "fade"
        nt.links.new(t.outputs[0], em.inputs[0]); nt.links.new(t.outputs[1], mul.inputs[0]); nt.links.new(mul.outputs[0], mx.inputs[0])
        nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], nt.nodes["Material Output"].inputs[0])
        t = s.mesh_thing(me, m); t.fade = mul.inputs[1]; t.emit = em; t.objs[0].visible_shadow = False
        return t

    # --- カメラ・光・空 ---
    def cam_setup(s):
        s.cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); s.coll.objects.link(s.cam); s.sc.camera = s.cam
        s.cam.data.sensor_fit = "VERTICAL"; s.cam.data.clip_start = .004; s.cam.data.clip_end = 200
        s.sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); s.coll.objects.link(s.sun); s.sun.data.angle = .02
        s.light()
        w = bpy.data.worlds.new("w"); s.sc.world = w; w.use_nodes = True; nt = w.node_tree
        s.bg = nt.nodes["Background"]
        lp = nt.nodes.new("ShaderNodeLightPath"); s.bg2 = nt.nodes.new("ShaderNodeBackground"); mx = nt.nodes.new("ShaderNodeMixShader")
        env = nt.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(sky_image()); s.sky_mix = nt.nodes.new("ShaderNodeMix"); s.sky_mix.data_type = "RGBA"
        s.sky_mix.blend_type = "MULTIPLY"; s.sky_mix.inputs[0].default_value = 1; s.sky_mix.inputs[7].default_value = (1, 1, 1, 1)
        nt.links.new(env.outputs[0], s.sky_mix.inputs[6]); nt.links.new(s.sky_mix.outputs[2], s.bg2.inputs[0])
        nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0]); nt.links.new(s.bg.outputs[0], mx.inputs[1]); nt.links.new(s.bg2.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], nt.nodes["World Output"].inputs[0])
        s.ambient((.62, .78, 1.0), .75)

    def ambient(s, rgb, k): s.bg.inputs[0].default_value = tuple(rgb) + (1,); s.bg.inputs[1].default_value = k
    def light(s, to=(.55, -1, .62), rgb=(1, .93, .82), k=4.2):
        s.sun.data.color = rgb; s.sun.data.energy = k
        d = U.U2B.to_3x3() @ V(to).normalized(); s.sun.matrix_world = d.to_track_quat("-Z", "Y").to_matrix().to_4x4()

    def look(s, eye, at, fov=50, roll=0, focus=None, fstop=0):
        p, q = U.U2B @ V(eye), U.U2B @ V(at)
        s.cam.matrix_world = Matrix.Translation(p) @ (q - p).to_track_quat("-Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(math.radians(roll), 4, "Z")
        s.cam.data.angle = math.radians(fov)
        s.cam.data.dof.use_dof = bool(fstop)
        if fstop: s.cam.data.dof.focus_distance = (focus if isinstance(focus, float) else ((U.U2B @ V(focus or at)) - p).length); s.cam.data.dof.aperture_fstop = fstop
        s.eye, s.fwd = V(eye), (V(at) - V(eye)).normalized()

    # --- 村の状態 ---
    def show_node(s, n, on):
        for o in s.all_objs(n): o.hide_render = not on or bool(o.get("never"))

    def pop(s, n, k):
        """出る物を、大きさ k で置きます（0 なら消します）。"""
        e = s.main.empty[n]; on = k > .001
        s.show_node(n, on)
        if on: e.matrix_basis = s.base_mats[n] @ Matrix.Scale(k, 4)

    def state(s, done):
        """done(step) は、済んでからの秒数です。None なら、まだ済んでいません。"""
        ages = [(st, done(st)) for st in s.steps]
        for st, a in ages:
            for i, k in enumerate(st["kids"]): s.pop(k, 0 if a is None else out_back((a - i * .03) / .28))
        hid = {}
        for st, a in ages:
            for h in st["hide"]: hid[h] = min(hid.get(h, 9), 9 if a is None else 0)
        for h, v in hid.items(): s.show_node(h, v > 0)

    def pose(s, vil, name, t):
        a = s.act[name]; f0, f1 = a.frame_range
        vil["arm"].pose.apply_pose_from_action(a, evaluation_time=f0 + (t * 24) % (f1 - f0) if name != "Defeat" else min(f0 + t * 24, f1))

    def set_time(s, t):
        for n in TIME: n.outputs[0].default_value = t

    def render(s, path, w=1920, h=1080, spp=6):
        s.sc.render.resolution_x, s.sc.render.resolution_y = w, h; s.sc.cycles.samples = spp; s.sc.render.filepath = path
        bpy.ops.render.render(write_still=True)


class Thing:
    def __init__(s, root, objs, scale, placed=None): s.root, s.objs, s.scale, s.placed = root, objs, scale, placed
    def put(s, pos, rot=None, k=1.):
        k = V((k, k, k)) if isinstance(k, (int, float)) else V(k)
        s.show(min(k) > 1e-4)
        s.root.matrix_basis = U.U2B @ Matrix.LocRotScale(V(pos), rot or Quaternion(), V([a * b for a, b in zip(s.scale, k)]))
        return s
    def show(s, on=True):
        for o in s.objs: o.hide_render = not on
        return s
    def hide(s): return s.show(False)


def sky_image():
    """Mat_Sky の 6 枚の絵から、全天の絵を作ります。"""
    out = os.path.join(tempfile.gettempdir(), "teaser_sky.png")
    if os.path.exists(out): return out
    from PIL import Image
    d = next(os.path.dirname(p) for p in U.GUID.values() if p.endswith("/sky_FR.png"))
    f = {k: np.asarray(Image.open(os.path.join(d, f"sky_{k}.png")).convert("RGB").resize((1024, 1024)), np.float32) for k in ("FR", "BK", "LF", "RT", "UP", "DN")}
    h, w = 1024, 2048
    v, u = np.mgrid[0:h, 0:w]; lat = (.5 - (v + .5) / h) * np.pi; lon = ((u + .5) / w - .5) * 2 * np.pi
    x, y, z = np.cos(lat) * np.sin(lon), np.sin(lat), np.cos(lat) * np.cos(lon)
    img = np.zeros((h, w, 3), np.float32); ax, ay, az = abs(x), abs(y), abs(z)
    def put(mask, key, a, b, m):
        i = np.clip(((a[mask] / m[mask]) * .5 + .5) * 1023, 0, 1023).astype(int); j = np.clip((.5 - (b[mask] / m[mask]) * .5) * 1023, 0, 1023).astype(int)
        img[mask] = f[key][j, i]
    zz = (az >= ax) & (az >= ay); xx = (ax > az) & (ax >= ay); yy = ~zz & ~xx
    put(zz & (z > 0), "FR", x, y, az); put(zz & (z <= 0), "BK", -x, y, az); put(xx & (x > 0), "LF", -z, y, ax); put(xx & (x <= 0), "RT", z, y, ax)
    put(yy & (y > 0), "UP", x, -z, ay); put(yy & (y <= 0), "DN", x, z, ay)
    Image.fromarray(img.astype(np.uint8)).save(out); return out


# ---------- 口とフォーク ----------
def lathe_tube(pts, radii, seg=16):
    """点の列に沿った、太さの変わる管です。(頂点, 三角形) を返します。"""
    pts = [V(p) for p in pts]; vs, ts = [], []
    nrm = V((0, 1, 0))
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        a = t.cross(nrm); a = a.normalized() if a.length > 1e-4 else t.cross(V((1, 0, 0))).normalized(); b = a.cross(t).normalized()
        r = radii[i]; ra, rb = r if isinstance(r, tuple) else (r, r)
        for k in range(seg): c = 2 * math.pi * k / seg; vs.append(tuple(p + a * math.cos(c) * ra + b * math.sin(c) * rb))
    for i in range(len(pts) - 1):
        for k in range(seg):
            q = [i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k]
            ts += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
    for base, flip in ((0, 1), ((len(pts) - 1) * seg, 0)):
        for k in range(1, seg - 1): ts.append((base, base + k + flip, base + k + 1 - flip))
    return vs, ts

def merge(parts):
    vs, ts = [], []
    for v, t in parts: n = len(vs); vs += v; ts += [tuple(i + n for i in q) for q in t]
    return np.array(vs, np.float32), np.array(ts)

def solid(name, parts, smooth=True):
    v, t = merge(parts); me = U.make_mesh(name, v, t, smooth=smooth)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    if smooth: me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    return me

def make_fork(w):
    """先が z+ を向く、真鍮のフォークです。原点は先端で、長さは 0.2 m です。形は導入の動画の絵に合わせます。"""
    P = []
    for x in (-.0085, 0, .0085):
        P.append(lathe_tube([(x * .9, .0, -.0), (x, -.0012, -.012), (x, -.0025, -.026), (x * .95, -.002, -.042), (x * .5, .0, -.052)], [.0003, .0013, .0017, .002, .0024], 10))
    P.append(lathe_tube([(-.0088, -.0015, -.043), (0, .001, -.05), (.0088, -.0015, -.043)], [.0021, .0032, .0021], 10))
    zs = [-.048, -.056, -.062, -.066, -.07, -.09, -.12, -.15, -.175, -.182, -.188, -.196, -.2]
    rs = [.004, .0034, .0027, .0042, .0026, .0024, .003, .0038, .0042, .0058, .0045, .0055, .001]
    P.append(lathe_tube([(0, .001 + .006 * smooth((-z - .05) / .15), z) for z in zs], rs, 14))
    g = flat("Brass", (.86, .66, .30), .28, spec=.6, metal=.85)
    return w.mesh_thing(solid("Fork", P), g)

def rounded_box(c, h, r, seg=3):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=2)
    for v in bm.verts: v.co = V((v.co.x * h[0], v.co.y * h[1], v.co.z * h[2]))
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=r, segments=seg, affect="EDGES", profile=.6)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    vs = [tuple(v.co + V(c)) for v in bm.verts]; bm.verts.index_update()
    ts = [tuple(v.index for v in f.verts) for f in bm.faces]; bm.free(); return vs, ts

class Mouth:
    """神の口です。中から外を見る向きで、カメラの前に置きます。open は 0（閉）から 1（開）です。"""
    def __init__(s, w):
        s.w = w; tooth = flat("Tooth", (.97, .94, .86), .25, spec=.5); gum = flat("Gum", (.72, .20, .22), .35, spec=.5); lip = flat("Lip", (.52, .10, .12), .45, spec=.4)
        dark = flat("Throat", (.10, .015, .03), .9)
        tongue = flat("Tongue", (.80, .28, .30), .4, spec=.5)
        s.jaws = []
        for sign in (1, -1):
            teeth, n = [], 16
            for i in range(n):
                a = (i - (n - 1) / 2) / ((n - 1) / 2); th = a * 1.35
                x, z = 1.95 * math.sin(th), .55 * math.cos(th)
                wd = (.172 if i in (7, 8) else .176) - .004 * abs(a); ht = (.30 if i in (7, 8) else .25 if i in (6, 9) else .29 if i in (5, 10) else .24) * (1 if sign > 0 else .85)
                bv, bt = rounded_box((0, 0, 0), (wd, ht, .07), .045)
                c, sn = math.cos(-th), math.sin(-th)
                bv = [(x + p[0] * c - p[2] * -sn * -1, sign * ht * .82 + p[1], z + p[0] * sn + p[2] * c) for p in bv]
                teeth.append((bv, bt))
            arch = [(2.05 * math.sin(k), sign * .56, .56 * math.cos(k)) for k in np.linspace(-1.9, 1.9, 40)]
            g = lathe_tube(arch, [(.20, .17)] * 40, 14)
            big = [(2.5 * math.sin(k), sign * (.86 - .42 * abs(math.sin(k)) ** 3), .62 * math.cos(k) + .06) for k in np.linspace(-1.75, 1.75, 40)]
            l = lathe_tube(big, [(.34, .30)] * 40, 16)
            hood = [(x * 2.6, sign * (1.9), z) for x, z in ((-1, -1.5), (1, -1.5), (1, .75), (-1, .75))]
            hv, ht_ = rounded_box((0, sign * 1.75, -.2), (5.2, .78, 1.0), .1)
            j = [w.mesh_thing(solid("teeth", teeth), tooth), w.mesh_thing(solid("gum", [g]), gum), w.mesh_thing(solid("lip", [l]), lip), w.mesh_thing(solid("hood", [(hv, ht_)]), dark)]
            if sign < 0: j.append(w.mesh_thing(solid("tongue", [lathe_tube([(0, -.62, -.9), (0, -.42, -.4), (0, -.40, .05), (0, -.46, .32), (0, -.52, .42)], [(.85, .16), (.8, .17), (.7, .15), (.5, .11), (.15, .04)], 20)]), tongue))
            s.jaws.append((sign, j))
        side = []
        for sx in (-1, 1): side.append(lathe_tube([(sx * 3.1, y, .1 - .25 * (y / 2) ** 2) for y in np.linspace(-2.4, 2.4, 20)], [.72 + .25 * (abs(y) / 2.4) ** 2 for y in np.linspace(-2.4, 2.4, 20)], 24))
        s.side = w.mesh_thing(solid("cheek", side), flat("Cheek", (.42, .07, .10), .45, spec=.4))
        s.things = [t for _, j in s.jaws for t in j] + [s.side]
    def put(s, open_, size=.05, dist=1.3, bite=0.):
        """今のカメラに合わせて置きます。"""
        eye, q = s.w.eye, look_rot(s.w.fwd)
        o = eye + q @ V((0, 0, dist * size))
        for sign, j in s.jaws:
            r = q @ Quaternion((1, 0, 0), math.radians(-sign * open_ * 14))
            for t in j: t.put(o + q @ V((0, sign * (open_ * .95) * size, 0)), r, size)
        s.side.put(o, q, size)
    def hide(s): [t.hide() for t in s.things]
