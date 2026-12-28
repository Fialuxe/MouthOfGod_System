"""現実側の部品です。デバイス・Quest 3・部屋・机を作ります。単位はメートル、Blender の座標（z が上）です。

デバイスの柄は device_body.stl を読み込みます。本物の CAD から書き出した STL（ミリ、先端が +z、握りの中心が原点）に置き換えられます。
"""
import math, os
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Quaternion, Vector as V
HERE = os.path.dirname(os.path.abspath(__file__)); STL = os.path.join(HERE, "device_body.stl")
TAU = 2 * math.pi
def clamp(x, a=0., b=1.): return max(a, min(b, x))
def lerp(a, b, k): return a + (b - a) * k
def smooth(t): t = clamp(t); return t * t * (3 - 2 * t)


def mat(name, rgb, rough=.5, metal=0., spec=.5, sss=0., trans=0., coat=0., bump=None, sheen=0.):
    """bump は (種類, 細かさ, 深さ m) です。noise は細かな凹凸、layer は 3D プリントの積層です。"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; I = b.inputs
    I["Base Color"].default_value = (*rgb, 1); I["Roughness"].default_value = rough; I["Metallic"].default_value = metal; I["Specular IOR Level"].default_value = spec
    I["Subsurface Weight"].default_value = sss; I["Subsurface Scale"].default_value = .004; I["Transmission Weight"].default_value = trans; I["Coat Weight"].default_value = coat; I["Sheen Weight"].default_value = sheen
    if bump:
        kind, k, d = bump; tc = nt.nodes.new("ShaderNodeTexCoord"); bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Distance"].default_value = d; bp.inputs["Strength"].default_value = 1
        if kind == "layer": t = nt.nodes.new("ShaderNodeTexWave"); t.bands_direction = "Z"; t.inputs["Distortion"].default_value = .15
        else: t = nt.nodes.new("ShaderNodeTexNoise"); t.inputs["Detail"].default_value = 6
        t.inputs["Scale"].default_value = k; nt.links.new(tc.outputs["Object"], t.inputs["Vector"]); nt.links.new(t.outputs[1 if kind == "layer" else 0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], I["Normal"])
    return m

def obj(name, vs, fs, m=None, par=None, smooth_=True, sub=0, coll=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in vs], [], fs)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    if smooth_: me.shade_smooth()
    if m: me.materials.append(m)
    o = bpy.data.objects.new(name, me); (coll or bpy.context.scene.collection).objects.link(o); o.parent = par
    if sub: s = o.modifiers.new("s", "SUBSURF"); s.levels = s.render_levels = sub
    return o

def loft(rings, cap=(1, 1)):
    """同じ数の点を持つ輪の列から、面を張ります。"""
    n = len(rings[0]); vs = [p for r in rings for p in r]; fs = []
    for i in range(len(rings) - 1):
        for k in range(n): fs.append((i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k))
    for on, i in zip(cap, (0, len(rings) - 1)):
        if on: fs.append(tuple(i * n + k for k in (range(n) if i else reversed(range(n)))))
    return vs, fs
def lathe(prof, seg=64, at=(0, 0)): return [[(at[0] + r * math.cos(TAU * k / seg), at[1] + r * math.sin(TAU * k / seg), z) for k in range(seg)] for r, z in prof]
def tube(pts, r, seg=12):
    pts = [V(p) for p in pts]; out = []; a = None
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); a = (a or t.orthogonal()); a = (a - t * a.dot(t)).normalized(); b = t.cross(a); rr = r[i] if hasattr(r, "__len__") else r
        out.append([p + (a * math.cos(TAU * k / seg) + b * math.sin(TAU * k / seg)) * rr for k in range(seg)])
    return out
def empty(name, coll=None): e = bpy.data.objects.new(name, None); e.empty_display_size = .02; (coll or bpy.context.scene.collection).objects.link(e); return e


# ---------- デバイス ----------
def write_stl():
    """サイトの CAD の画像と、手に持った映像の比から起こした柄です。"""
    parts = [loft(lathe([(7.8, -105), (7.8, 44)])), *[loft(lathe([(7.8, 0), (7.8, 41)], at=(s * 25.5, 0))) for s in (-1, 1)]]
    bx = lambda x0, x1, y0, y1, z0, z1: loft([[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)] for z in (z0, z1)])
    parts += [bx(-25.5, 25.5, -5, 5, 0, 10)] + [bx(*(sorted((s * 7, s * 18)) if a else (-2.5, 2.5)), *((-2.5, 2.5) if a else sorted((s * 7, s * 18))), 38, 44) for s in (-1, 1) for a in (0, 1)]
    ring = lathe([(19.5, 36), (19.5, 47), (16.2, 47), (16.2, 36), (19.5, 36)]); parts.append(loft(ring, (0, 0)))
    bm = bmesh.new()
    for vs, fs in parts:
        me = bpy.data.meshes.new("p"); me.from_pydata(vs, [], fs); b2 = bmesh.new(); b2.from_mesh(me); bmesh.ops.recalc_face_normals(b2, faces=b2.faces); b2.to_mesh(me); b2.free(); bm.from_mesh(me)
    me = bpy.data.meshes.new("body"); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new("body", me); bpy.context.scene.collection.objects.link(o)
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.ops.wm.stl_export(filepath=STL, export_selected_objects=True, forward_axis="Y", up_axis="Z"); bpy.data.objects.remove(o)

class Device:
    """先端が +z を向き、握りの中心が原点です。TIP は先端の位置です。"""
    TIP = V((0, 0, .168)); MOUTH = V((0, 0, .150))
    def __init__(s, coll=None):
        if not os.path.exists(STL): write_stl()
        s.root = empty("Device", coll); c = coll or bpy.context.scene.collection
        bpy.ops.wm.stl_import(filepath=STL, forward_axis="Y", up_axis="Z"); o = bpy.context.selected_objects[0]
        for k in list(o.users_collection): k.objects.unlink(o)
        c.objects.link(o); o.parent = s.root; o.scale = (.001,) * 3; o.data.shade_smooth_by_angle(angle=.6) if hasattr(o.data, "shade_smooth_by_angle") else None
        s.pla = mat("PLA", (.27, .32, .37), .42, bump=("layer", 1.6, .035)); s.pla2 = mat("PLA2", (.42, .44, .45), .42); o.data.materials.clear(); o.data.materials.append(s.pla); bv = o.modifiers.new("b", "BEVEL"); bv.width = .5; bv.segments = 2; bv.limit_method = "ANGLE"
        s.acr = mat("Acrylic", (.86, .88, .88), .34, trans=.80, spec=.5); s.acr.node_tree.nodes["Principled BSDF"].inputs["IOR"].default_value = 1.2
        s.parts = [o, obj("Tube", *loft(lathe([(.0155, .040), (.0155, .113), (.0140, .113), (.0140, .040), (.0155, .040)]), (0, 0)), s.acr, s.root, coll=coll)]
        s.hose = mat("Hose", (.82, .84, .84), .35, sss=.3); s.rub = mat("Silicone", (.012, .012, .013), .46, spec=.42, bump=("noise", 900, .00005)); thread = mat("Thread", (.52, .40, .24), .85, bump=("layer", 1500, .0002))
        s.parts.append(obj("Collar", *loft(lathe([(.0158, .1105), (.0190, .1108), (.0193, .1115), (.0193, .1165), (.0188, .1172), (.0150, .1172)]), (0, 0)), s.pla2, s.root, coll=coll))
        s.parts.append(obj("Thread", *loft(lathe([(.0158, .1040), (.0172, .1045), (.0176, .1070), (.0172, .1100), (.0158, .1105)]), (0, 0)), thread, s.root, coll=coll))
        s.parts.append(obj("InnerHose", *loft(tube([(0, 0, z) for z in np.linspace(.04, .112, 12)], .0032)), s.hose, s.root, coll=coll))
        n, seg = 26, 72; full, flat = [], []
        for i in range(n):
            u = i / (n - 1); z = .1165 + .0515 * u; r = .0145 + .0040 * math.sin(math.pi * min(1, u * 1.75 + .02) * .5) if u < .30 else .0184 * math.sqrt(max(0, 1 - ((u - .30) / .70) ** 2.15)); r = max(r, 1e-5)
            for k in range(seg):
                a = TAU * k / seg; full.append((r * math.cos(a), r * math.sin(a), z)); w = smooth(u * 2.2); q = r * (1 - w * (.42 + .20 * math.cos(3 * a + 5 * u) + .10 * math.sin(7 * a - 9 * u)))
                flat.append((q * math.cos(a) * (1 + .25 * w), q * math.sin(a) * (1 - .35 * w), .1165 + .0515 * u * (1 - .22 * w) + .002 * w * math.sin(2 * a)))
        fs = [(i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k) for i in range(n - 1) for k in range(seg)]
        t = s.tip = obj("Tip", full, fs, s.rub, s.root, sub=1, coll=coll); t.shape_key_add(name="Basis"); k = t.shape_key_add(name="flat"); k.data.foreach_set("co", np.array(flat, np.float32).ravel()); s.parts.append(t)
        cv = bpy.data.curves.new("Hose", "CURVE"); cv.dimensions = "3D"; cv.bevel_depth = .0034; cv.bevel_resolution = 5; s.sp = cv.splines.new("NURBS"); s.sp.points.add(5); s.sp.use_endpoint_u = True; s.sp.order_u = 4; cv.materials.append(s.hose)
        s.cable = bpy.data.objects.new("Hose", cv); c.objects.link(s.cable)
        s.k = []
        for m in (s.pla, s.pla2, s.acr, s.rub, s.hose, thread):  # 神器として光る状態。gold() で混ぜます
            nt = m.node_tree; out = nt.nodes["Material Output"]; src = out.inputs[0].links[0].from_socket; g = nt.nodes.new("ShaderNodeBsdfPrincipled"); g.inputs["Base Color"].default_value = (1, .62, .20, 1); g.inputs["Metallic"].default_value = 1; g.inputs["Roughness"].default_value = .22; g.inputs["Emission Color"].default_value = (1, .55, .14, 1); g.inputs["Emission Strength"].default_value = .55
            mx = nt.nodes.new("ShaderNodeMixShader"); mx.inputs[0].default_value = 0; nt.links.new(src, mx.inputs[1]); nt.links.new(g.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0]); s.k.append(mx.inputs[0])
    def put(s, m, inflate=1., drop=((0, 0, -.16), (.02, .02, -.26), (.05, .05, -.42), (.08, .10, -.8))):
        """m は、握りの中心と向きの行列です。ホースは、柄の後ろから世界の下へ垂れます。"""
        s.root.matrix_world = m; s.tip.data.shape_keys.key_blocks["flat"].value = 1 - inflate; e = m @ V((0, 0, -.104)); d = (m.to_3x3() @ V((0, 0, -1))).normalized(); pts = [e, e + d * .035, *[e + V(p) + V((0, 0, .10)) for p in drop]]
        for p, q in zip(s.sp.points, pts): p.co = (*q, 1)
        return s
    def gold(s, k):
        for i in s.k: i.default_value = k
    def show(s, on=True):
        for o in s.parts + [s.cable]: o.hide_render = not on


# ---------- Quest 3 ----------
def qring(w, h, y, n=96, e=2.75, curve=.024, notch=.009):
    """正面が横に長い、角の丸い輪です。横の端ほど顔の側（+y）へ回り込みます。"""
    out = []
    for k in range(n):
        a = TAU * k / n; c, q = math.cos(a), math.sin(a); x = w * math.copysign(abs(c) ** (2 / e), c); z = h * math.copysign(abs(q) ** (2 / e), q)
        if z < 0: z += notch * math.exp(-(x / .024) ** 2) * min(1, -z / .049) ** 4
        out.append(V((x, y + curve * (x / .092) ** 2 + .006 * (z / .049) ** 2 * (h / .049), z)))
    return out
def quest3(coll=None):
    """顔の前が -y、上が +z です。原点は、顔に当たる面の中心です。幅 184 mm と高さ 98 mm は公称値で、ほかは写真の比から求めました。"""
    root = empty("Quest3", coll); white = mat("QWhite", (.70, .695, .68), .46, spec=.45, bump=("noise", 5200, .000012)); dark = mat("QFoam", (.016, .016, .018), .58, spec=.4, sheen=.12, bump=("noise", 2600, .00005)); glass = mat("QGlass", (.004, .004, .005), .07, coat=1.); lens = mat("QLens", (.010, .012, .028), .04, coat=1.); band = mat("QStrap", (.66, .655, .635), .88, spec=.25, sheen=.25)
    nt = band.node_tree; tc = nt.nodes.new("ShaderNodeTexCoord"); bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Distance"].default_value = .00035; mx = nt.nodes.new("ShaderNodeMath"); mx.operation = "MULTIPLY"; nt.links.new(mx.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], nt.nodes["Principled BSDF"].inputs["Normal"])
    for i, r in enumerate(((.6, 0, .75), (-.6, 0, .75))):  # 斜めに交わる織り目
        mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = r; w = nt.nodes.new("ShaderNodeTexWave"); w.bands_direction = "Z"; w.inputs["Scale"].default_value = 260; nt.links.new(tc.outputs["Object"], mp.inputs[0]); nt.links.new(mp.outputs[0], w.inputs["Vector"]); nt.links.new(w.outputs[1], mx.inputs[i])
    W, H = .092, .049; R = lambda kw, kh, y: qring(W * kw, H * kh, y)
    shell = [R(.90, .87, -.020), R(.965, .945, -.0215), R(.99, .982, -.026), R(1, 1, -.034), R(1, 1, -.048), R(.994, .991, -.0555), R(.978, .970, -.0615), R(.962, .950, -.0648), R(.957, .944, -.0650), R(.955, .942, -.0640), R(.949, .935, -.0640), R(.947, .933, -.0652), R(.940, .925, -.0662), R(.90, .88, -.0688), R(.80, .78, -.0718), R(.62, .60, -.0742), R(.40, .38, -.0755), R(.2, .19, -.0760), R(.02, .02, -.0762)]
    o = obj("Shell", *loft(shell, (0, 1)), white, root, sub=1, coll=coll); from mathutils.bvhtree import BVHTree; vs, fs = loft(shell, (0, 1)); T = BVHTree.FromPolygons(vs, fs); face = lambda x, z: T.ray_cast(V((x, -.3, z)), V((0, 1, 0)))[0].y
    def slot(cx, cz, r, hh, prof, m, name):
        rr = []
        for e, d in prof: rr.append([V((cx + (r + e) * math.cos(a), 0, cz + math.copysign(hh - r, math.sin(a)) * min(1, abs(math.sin(a)) * 9) + (r + e) * math.sin(a))) for a in np.linspace(0, TAU, 64, endpoint=False)]); rr[-1] = [V((p.x, face(p.x, p.z) - d, p.z)) for p in rr[-1]]
        return obj(name, *loft(rr, (0, 1)), m, root, coll=coll)
    for x in (-.0395, 0, .0395):  # 3 つの縦長の窓。中央より下に寄っています
        z = -.0175; slot(x, z, .0062, .0163, ((.0022, -.0008), (.0017, .0003), (.0010, .0014), (.0003, .0018), (-.0003, .0017), (-.0007, .0010), (-.0008, -.0004)), white, "Rim"); slot(x, z, .0055, .0156, ((0, .0009), (-.0006, .0011), (-.003, .0011), (-.0053, .0011)), glass, "Pill")
        for dz, rl in (((.0072, .0036), (-.0072, .0036)) if x else ((.0050, .0014), (-.0055, .0026))):
            y = face(x, z + dz) - .0011; obj("Lens", *loft([[V((x + r * math.cos(TAU * k / 32), y - d, z + dz + r * math.sin(TAU * k / 32))) for k in range(32)] for r, d in ((rl, .00005), (rl * .94, .00025), (rl * .80, .0002), (rl * .74, -.0002), (rl * .4, .0), (.00005, .0001))], (0, 1)), lens, root, coll=coll)
    for s in (-1, 1):  # 横の下にある、丸いカメラとボタン
        for (y, z), r, m in (((-.052, -.0225), .0042, glass), ((-.036, -.0120), .0046, white)):
            h = T.ray_cast(V((s * .3, y, z)), V((-s, 0, 0)))[0]; obj("Side", *loft([[V((h.x + s * d, y + q * math.cos(TAU * k / 32), z + q * math.sin(TAU * k / 32))) for k in range(32)] for q, d in ((r, -.004), (r, .0014), (r * .88, .0019), (.0001, .0019))], (0, 1)), m, root, coll=coll)
    return root, band, dark

def strap(name, path, normals, w, m, par, th=.0022, coll=None):
    """道筋に沿った帯です。normals は外向きです。"""
    P = [V(p) for p in path]; rr = []
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); n = V(normals[i]).normalized(); b = t.cross(n).normalized(); ww = w[i] if hasattr(w, "__len__") else w
        rr.append([p + b * ww * x + n * th * y for x, y in ((-1, .3), (-.9, 1), (0, 1.25), (.9, 1), (1, .3), (.9, -.2), (0, 0), (-.9, -.2))])
    return obj(name, *loft(rr), m, par, sub=2, coll=coll)


# ---------- 描き方・部屋 ----------
def gpu(sc, spp=64, w=1920, h=1080):
    p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "OPTIX"; p.get_devices()
    for d in p.devices: d.use = d.type == "OPTIX"
    r = sc.render; r.engine = "CYCLES"; c = sc.cycles; c.device = "GPU"; c.samples = spp; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_use_gpu = True; c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    c.max_bounces = 8; c.diffuse_bounces = 3; c.glossy_bounces = 4; c.transmission_bounces = 8; c.transparent_max_bounces = 12; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 6; c.use_adaptive_sampling = True; c.adaptive_threshold = .02
    r.use_persistent_data = True; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100; r.image_settings.file_format = "PNG"; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
    r.film_transparent = False; r.use_motion_blur = True; r.motion_blur_shutter = .5

def env_world(name, path, rot=0., k=1.):
    w = bpy.data.worlds.new(name); w.use_nodes = True; nt = w.node_tree; e = nt.nodes.new("ShaderNodeTexEnvironment"); e.image = bpy.data.images.load(path, check_existing=True); m = nt.nodes.new("ShaderNodeMapping"); t = nt.nodes.new("ShaderNodeTexCoord"); b = nt.nodes["Background"]
    m.inputs["Rotation"].default_value = (0, 0, rot); b.inputs[1].default_value = k; nt.links.new(t.outputs["Generated"], m.inputs[0]); nt.links.new(m.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], b.inputs[0]); return w
def room(env, rot, floor, eye=1.55, walls=(2.12, 3.07, -5.4, -2.53)):
    """全天球の写真を、撮った位置から壁と床に映した部屋です。カメラが動くと、背景が奥行きどおりにずれます。床は、物の近くを暗くします。"""
    x1, y1, x0, y0 = walls; zc = floor + eye; top = zc + 2.12; m = bpy.data.materials.new("Room"); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes.new, nt.links.new; g = N("ShaderNodeNewGeometry"); sb = N("ShaderNodeVectorMath"); sb.operation = "SUBTRACT"; sb.inputs[1].default_value = (0, 0, zc); mp = N("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, rot); t = N("ShaderNodeTexEnvironment"); t.image = env; e = N("ShaderNodeEmission"); L(g.outputs["Position"], sb.inputs[0]); L(sb.outputs[0], mp.inputs[0]); L(mp.outputs[0], t.inputs[0])
    M = lambda op, *q: (lambda n: (setattr(n, "operation", op), [L(v, n.inputs[i]) if hasattr(v, "node") else setattr(n.inputs[i], "default_value", v) for i, v in enumerate(q)], n.outputs[0])[2])(N("ShaderNodeMath")); xyz = N("ShaderNodeSeparateXYZ"); L(g.outputs["Position"], xyz.inputs[0]); X_, Y_, Z_ = xyz.outputs; foot = N("ShaderNodeCombineXYZ"); foot.name = "Foot"
    far = lambda x, y: M("SQRT", M("ADD", M("MULTIPLY", x, x), M("MULTIPLY", y, y))); fx = N("ShaderNodeSeparateXYZ"); L(foot.outputs[0], fx.inputs[0]); soft = lambda d, r, k: M("SUBTRACT", 1., M("MULTIPLY", k, M("EXPONENT", M("MULTIPLY", -1. / r, M("MAXIMUM", d, 0.)))))
    d1 = far(M("MAXIMUM", M("SUBTRACT", M("ABSOLUTE", X_), .62), 0.), M("MAXIMUM", M("SUBTRACT", M("ABSOLUTE", Y_), .62), 0.)); d2 = far(M("SUBTRACT", X_, fx.outputs[0]), M("SUBTRACT", Y_, fx.outputs[1])); on = M("LESS_THAN", Z_, floor + .02)
    k = M("MULTIPLY", soft(d1, .30, .72), soft(M("SUBTRACT", d2, .10), .16, .62)); pw = N("ShaderNodeMath"); pw.operation = "ADD"; L(M("MULTIPLY", k, on), pw.inputs[0]); L(M("SUBTRACT", 1., on), pw.inputs[1]); mx = N("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1; L(t.outputs[0], mx.inputs[6]); L(pw.outputs[0], mx.inputs[7]); L(mx.outputs[2], e.inputs[0]); L(e.outputs[0], nt.nodes["Material Output"].inputs[0])
    c = [(x, y, z) for z in (floor, top) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]; o = obj("Room", c, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, smooth_=False); [setattr(o, "visible_" + k, False) for k in ("diffuse", "glossy", "transmission", "volume_scatter", "shadow")]; return o
def area(name, loc, at, size, k, rgb=(1, 1, 1), coll=None):
    l = bpy.data.lights.new(name, "AREA"); l.size = size; l.energy = k; l.color = rgb; o = bpy.data.objects.new(name, l); (coll or bpy.context.scene.collection).objects.link(o); o.matrix_world = Matrix.Translation(loc) @ (V(at) - V(loc)).to_track_quat("-Z", "Y").to_matrix().to_4x4(); return o
def cam_at(c, eye, at, mm=50, f=2.8, focus=None, roll=0.):
    e, a = V(eye), V(at); c.matrix_world = Matrix.Translation(e) @ (a - e).to_track_quat("-Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(math.radians(roll), 4, "Z"); d = c.data; d.sensor_fit = "HORIZONTAL"; d.sensor_width = 36; d.lens = mm; d.clip_start = .005; d.clip_end = 200; d.dof.use_dof = f > 0; d.dof.aperture_fstop = max(f, .1); d.dof.focus_distance = (V(focus) - e).length if focus else (a - e).length; d.dof.aperture_blades = 9
