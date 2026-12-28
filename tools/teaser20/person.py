"""体験者です。MPFB（MakeHuman、素材は CC0）で体を作り、Quest 3 と 1 本ずつの髪を付けて person.blend に保存します。

作る: blender -b -P person.py -- <MPFB の素材を置いたフォルダ> <保存先>。使う: Person(path) で読み込み、grip() と nod() で動かします。
"""
import cmath
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from real import *
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

def world_bone(a, n): return a.matrix_world @ a.data.bones[n].matrix_local
def turn(pb, ax, ang, add=False):
    """骨組みの座標の軸 ax で、休めの姿勢から ang（度）だけ回します。"""
    B = pb.bone.matrix_local.to_3x3(); q = Quaternion(B.inverted() @ V(ax), math.radians(ang)); pb.rotation_mode = "QUATERNION"; pb.rotation_quaternion = q @ pb.rotation_quaternion if add else q


class Person:
    FING = ("index", "middle", "ring", "pinky")
    def __init__(s, path, coll=None):
        with bpy.data.libraries.load(path) as (src, dst): dst.objects = src.objects
        c = coll or bpy.context.scene.collection; s.objs = [o for o in dst.objects if o]
        for o in s.objs: c.objects.link(o)
        s.arm = next(o for o in s.objs if o.type == "ARMATURE"); s.body = next(o for o in s.objs if o.get("skin")); s.pb = s.arm.pose.bones; s.floor = 0.; s.rest(); s.trim()
    def trim(s):
        """頭の骨だけで動く肌の上にある、うぶ毛だけを残します。首のうぶ毛は、うつむくと肌から離れて浮くためです。"""
        me = s.body.data; kb = me.shape_keys.key_blocks; at = lambda k: np.array([q.co for q in k.data]); co = at(kb[0]); co = co + sum((at(k) - co) * k.value for k in kb[1:]); g = s.body.vertex_groups["head"].index; w = np.array([next((x.weight for x in v.groups if x.group == g), 0) for v in me.vertices]); t = KDTree(len(co)); [t.insert(p, i) for i, p in enumerate(co)]; t.balance()
        h = next(o for o in s.objs if o.name.startswith("Fuzz")).data; r = [c.points[0].position for c in h.curves]; bad = [i for i, p in enumerate(r) if min(w[j] for _, j, _ in t.find_n(p, 4)) < .985]; h.remove_curves(indices=bad); print("fuzz", len(r), "->", len(h.curves))
    def rest(s):
        for b in s.pb: b.matrix_basis = Matrix()
    def h(s, n, tail=False): b = s.arm.data.bones[n]; return (b.tail_local if tail else b.head_local).copy()
    def frame(s, sd):
        """休めの姿勢の手の座標です。x は小指から人差し指、y は手首から指、z は手のひらの向きです。"""
        w = s.h("hand_" + sd); i, p, m = s.h("index_01_" + sd), s.h("pinky_01_" + sd), s.h("middle_01_" + sd); x = (i - p).normalized(); y = (m - w); y = (y - x * y.dot(x)).normalized(); z = x.cross(y)
        th = s.h("thumb_03_" + sd, True) - m
        return x, y, z if z.dot(V((0, -1, -.3) if sd else th)) > 0 or True else -z, w, (i + p) / 2
    def palm_sign(s, sd):
        """指を曲げる側が、z の + か - かを、休めの指の反りから決めます。"""
        x, y, z, w, k = s.frame(sd); d = (s.h("middle_03_" + sd, True) - s.h("middle_01_" + sd)).normalized(); return 1 if d.dot(z) > 0 else -1
    def nod(s, head=0, neck=0, spine=0, yaw=0, tilt=0):
        for n, a in (("spine_01", spine * .3), ("spine_02", spine * .35), ("spine_03", spine * .35), ("neck_01", neck), ("head", head)): turn(s.pb[n], (1, 0, 0), a)
        turn(s.pb["neck_01"], (0, 0, 1), yaw * .5, True); turn(s.pb["head"], (0, 0, 1), yaw * .5, True); turn(s.pb["head"], (0, 1, 0), tilt, True)
    OFF = (0, -.013, .0215)  # 手の筒の中心です。こぶしの付け根から見て、手首へ 13 mm、手のひら側へ 21.5 mm
    FAN = dict(grip=(-3, 0, 4, 9), open=(7, 1, -5, -12)); TILT = (-5, 0, 6, 12)  # 指の開き（度）と、曲げの軸の傾き（度）です。曲げた指先は、手首の親指側へ集まります
    OPEN = ((14, 16, 8), (18, 20, 10), (22, 24, 12), (24, 22, 10))  # 力を抜いて開いた手の、付け根・中・先の角度です
    def axes(s, sd): x, y, z, w, c = s.frame(sd); return x, y, z * s.palm_sign(sd), w, c
    def wrap(s, sd, r):
        """半径 r の柄を握る角度です。柄に触れ、付け根は 65 度、先の関節は中の関節の半分に近い組を選びます。"""
        x, y, z, w, c = s.axes(sd); c = c + y * s.OFF[1] + z * s.OFF[2]; out = []; G = np.stack(np.meshgrid(np.arange(36, 94, 2.), np.arange(50, 116, 2.), np.arange(10, 76, 3.), indexing="ij"), -1).reshape(-1, 3); A = np.cumsum(G, 1)
        for f, rad in zip(s.FING, ((.0100, .0092, .0070), (.0104, .0092, .0070), (.0102, .0085, .0068), (.0088, .0074, .0058))):
            q = [s.h(f"{f}_01_{sd}"), s.h(f"{f}_02_{sd}"), s.h(f"{f}_03_{sd}"), s.h(f"{f}_03_{sd}", True)]; q = [complex((v - c).dot(y), (v - c).dot(z)) for v in q]; at = np.full(len(G), q[0]); cost = .0000004 * ((G[:, 0] - 66) ** 2 * .5 + (G[:, 2] - .5 * G[:, 1]) ** 2)
            for j in range(3):
                e = (q[j + 1] - q[j]) * np.exp(1j * np.radians(A[:, j])); t = np.clip(-(at * e.conj()).real / abs(e) ** 2, 0, 1); g = abs(at + e * t) - r - rad[j]; cost = cost + (g * 1000) ** 2 * np.where(g < 0, 6e-4, 4e-5) * (.35 if j == 0 else 1); at = at + e
            out.append(tuple(float(v) for v in G[np.argmin(cost)]))
        return out
    def thumb_fit(s, sd, r):
        """親指の腹を柄に添え、先端の方へ伸ばす角度です。付け根の回転（軸と角度の 3 つ）と、2 つの関節の曲げを、最小二乗で求めます。"""
        x, y, z, w, c = s.axes(sd); L = lambda v: np.array([(v - c).dot(q) for q in (x, y, z)]) * 1000; J = [L(s.h(f"thumb_0{i}_{sd}")) for i in (1, 2, 3)] + [L(s.h(f"thumb_03_{sd}", True))]; b = [J[i + 1] - J[i] for i in range(3)]; ax = np.cross(b[0], b[2]); ax /= np.linalg.norm(ax)
        rot = lambda v: np.array(Quaternion(V(v).normalized(), V(v).length).to_matrix()) if np.linalg.norm(v) > 1e-9 else np.eye(3); yy = (s.OFF[1] - r) * 1000 - 8.2; zz = s.OFF[2] * 1000; T3, TT = np.array([52, yy - 2.5, zz + 1.]), np.array([77, yy + 1.5, zz + 2.])
        def res(p): R1 = rot(p[:3]); R2 = R1 @ rot(ax * p[3]); R3 = R2 @ rot(ax * p[4]); a = J[0] + R1 @ b[0]; e = a + R2 @ b[1]; f = e + R3 @ b[2]; return np.concatenate([e - T3, (f - TT) * 1.2, p[:3] * 4, (p[3:] - np.array([.35, .3])) * 26])
        p = np.zeros(5)
        for _ in range(40): r0 = res(p); K = np.stack([(res(p + 1e-4 * np.eye(5)[i]) - r0) / 1e-4 for i in range(5)], 1); p = p - .6 * np.linalg.lstsq(K, r0, rcond=None)[0]
        W_ = lambda v: x * float(v[0]) + y * float(v[1]) + z * float(v[2]); return W_(p[:3]), W_(ax), float(p[3]), float(p[4])
    def curl(s, sd, k=1., thumb=None, r=.0078, open_=None):
        """k は 0 が力を抜いて開いた手、1 が半径 r の柄を握った手です。"""
        x, y, z, w, _ = s.axes(sd); s.fit = getattr(s, "fit", {}); key = (sd, r); s.fit.setdefault(key, None); s.fit[key] = s.fit[key] or (s.wrap(sd, r), s.thumb_fit(sd, r)); G, (v1, ta, f2, f3) = s.fit[key]; O = open_ or s.OPEN; ks = lambda i: smooth(clamp(k * 1.24 - i * .08))
        for i, f in enumerate(s.FING):
            d = s.h(f"{f}_02_{sd}") - s.h(f"{f}_01_{sd}"); phi = math.degrees(math.atan2(d.dot(x), d.dot(y))); q = ks(3 - i); ab = phi - lerp(s.FAN["open"][i], s.FAN["grip"][i], q); sg = 1 if x.cross(y).dot(z) > 0 else -1; A = Quaternion(z, math.radians(ab * sg)); T = Quaternion(z, math.radians(s.TILT[i] * sg)) @ (y.cross(z)); T = T if (Quaternion(T, .1) @ y).dot(z) > 0 else -T; T2 = A.inverted() @ T
            turn(s.pb[f"{f}_01_{sd}"], z, ab * sg); turn(s.pb[f"{f}_01_{sd}"], T, lerp(O[i][0], G[i][0], q), True); [turn(s.pb[f"{f}_0{j + 1}_{sd}"], T2, lerp(O[i][j], G[i][j], q)) for j in (1, 2)]
        t = ks(0) if thumb is None else thumb; m = V(v1) * lerp(.35, 1, t); turn(s.pb[f"thumb_01_{sd}"], m.normalized(), math.degrees(m.length)); turn(s.pb[f"thumb_02_{sd}"], ta, math.degrees(lerp(.22, f2, t))); turn(s.pb[f"thumb_03_{sd}"], ta, math.degrees(lerp(.2, f3, t)))
    def reach(s, sd, axis, palm, at, off=OFF, pole=(0, .3, -1)):
        """手の筒（小指から人差し指）を axis に、手のひらを palm に向け、筒の中心を at（世界の座標）に置きます。腕は 2 本の骨で解きます。"""
        bpy.context.view_layer.update(); Wi = s.arm.matrix_world.inverted(); R = Wi.to_3x3(); X = (R @ V(axis)).normalized(); Z = R @ V(palm); Z = (Z - X * Z.dot(X)).normalized(); g = s.palm_sign(sd); rx, ry, rz, w, k = s.frame(sd); rz = rz * g; Y = rx.cross(rz); Y = Z.cross(X) if Y.dot(ry) < 0 else X.cross(Z)
        Y = (Z.cross(X) if rz.cross(rx).dot(ry) > 0 else X.cross(Z)); A = Matrix((X, Y, Z)).transposed(); B = Matrix((rx, ry, rz)).transposed(); Q = A @ B.inverted(); c = k + ry * off[1] + rz * off[2] + rx * off[0]; wrist = Wi @ V(at) - Q @ (c - w)
        up, lo, hd = (s.pb[n + sd] for n in ("upperarm_", "lowerarm_", "hand_")); S = up.parent.matrix @ up.parent.bone.matrix_local.inverted() @ s.h("upperarm_" + sd); l1, l2 = (s.h("lowerarm_" + sd) - s.h("upperarm_" + sd)).length, (w - s.h("lowerarm_" + sd)).length
        d = wrist - S; L = min(d.length, (l1 + l2) * .998); u = d.normalized(); a = math.acos(clamp((l1 * l1 + L * L - l2 * l2) / (2 * l1 * L), -1, 1)); P = R @ V(pole); P = (P - u * P.dot(u)).normalized(); E = S + (u * math.cos(a) + P * math.sin(a)) * l1; W_ = S + u * L
        def aim(pb, a0, b0, a1, b1, hint0, hint1):
            f = lambda p, q, h: (lambda y_: Matrix((y_, (h - y_ * h.dot(y_)).normalized(), y_.cross((h - y_ * h.dot(y_)).normalized()))).transposed())((q - p).normalized())
            M = f(a1, b1, hint1) @ f(a0, b0, hint0).inverted(); pb.matrix = Matrix.Translation(a1) @ M.to_4x4() @ Matrix.Translation(-a0) @ pb.bone.matrix_local; bpy.context.view_layer.update()
        h0 = V((0, 1, 0)); n1 = -P; aim(up, s.h("upperarm_" + sd), s.h("lowerarm_" + sd), S, E, V((0, -1, 0)), P * -.2 + (W_ - E).normalized())
        aim(lo, s.h("lowerarm_" + sd), w, E, W_, rz, (Q @ rz) * .6 + (Q @ rz - u * .2) * .4); hd.matrix = Matrix.Translation(W_) @ Q.to_4x4() @ Matrix.Translation(-w) @ hd.bone.matrix_local; bpy.context.view_layer.update()
    def leg(s, sd, ankle, yaw_, pitch=0., pole=(0, -1, 0)):
        """足首を ankle（世界の座標）に置き、つま先を yaw_（ラジアン、0 で -y）へ向けます。pitch は、かかとが上がる角度（度）です。"""
        bpy.context.view_layer.update(); Wi = s.arm.matrix_world.inverted(); R = Wi.to_3x3(); th, ca, ft = (s.pb[n + sd] for n in ("thigh_", "calf_", "foot_")); H, K, A = s.h("thigh_" + sd), s.h("calf_" + sd), s.h("foot_" + sd); S = th.parent.matrix @ th.parent.bone.matrix_local.inverted() @ H; W_ = Wi @ V(ankle); l1, l2 = (K - H).length, (A - K).length; d = W_ - S; L = min(d.length, (l1 + l2) * .9995); u = d.normalized(); a = math.acos(clamp((l1 * l1 + L * L - l2 * l2) / (2 * l1 * L), -1, 1)); F = R @ (Matrix.Rotation(yaw_, 3, "Z") @ V(pole)); P = (F - u * F.dot(u)).normalized(); E = S + (u * math.cos(a) + P * math.sin(a)) * l1; W_ = S + u * L
        fr = lambda q, h: (lambda y_, x_: Matrix((x_, y_, x_.cross(y_))).transposed())(q.normalized(), (h - q.normalized() * h.dot(q.normalized())).normalized())
        for pb, a0, b0, a1, b1 in ((th, H, K, S, E), (ca, K, A, E, W_)): pb.matrix = Matrix.Translation(a1) @ (fr(b1 - a1, F) @ fr(b0 - a0, V((0, -1, 0))).inverted()).to_4x4() @ Matrix.Translation(-a0) @ pb.bone.matrix_local; bpy.context.view_layer.update()
        Q = R @ Matrix.Rotation(yaw_, 3, "Z") @ Matrix.Rotation(math.radians(pitch), 3, "X"); ft.matrix = Matrix.Translation(W_) @ Q.to_4x4() @ Matrix.Translation(-A) @ ft.bone.matrix_local; bpy.context.view_layer.update()
    def walk(s, at, s_, sway=1.):
        """歩きです。at(p) は、p 歩目の体の位置（世界の xy）と向き（ラジアン）、s_ は今の歩数です。床に着いた足は、その場から動きません。"""
        z0 = s.floor; p, y = at(s_); st = math.cos(math.pi * (s_ - .31)); fwd = lambda q: Matrix.Rotation(q, 3, "Z"); s.arm.matrix_world = Matrix.Translation(V((p[0], p[1], z0)) + fwd(y) @ V((.017 * st * sway, 0, -.020 + .010 * math.cos(2 * math.pi * (s_ - .31))))) @ Matrix.Rotation(y, 4, "Z"); turn(s.pb["pelvis"], (0, 0, 1), -5 * math.sin(math.pi * (s_ - .31)) * sway)
        for k, sd in enumerate("lr"):
            q = (s_ + k) / 2; n = math.floor(q); f = q - n; side = V((.085 if sd == "l" else -.085, 0, 0)); w = lambda n_: (lambda c: (V((c[0][0], c[0][1], z0)) + fwd(c[1]) @ side, c[1]))(at(2 * (n_ + .31) - k)); (a, ya), (b, yb) = w(n), w(n + 1); g = clamp((f - .62) / .38); e = smooth(g); lift = .055 * math.sin(math.pi * g ** .8) if g else 0; heel = 24 * smooth((f - .46) / .16) * (1 - smooth(g / .55)) - 14 * smooth((g - .55) / .35) * (1 if g else 0) - 14 * (1 - smooth(f / .09)) * (f < .09); c = a.lerp(b, e); an = s.h("foot_" + sd).z; yy = lerp(ya, yb, e); s.leg(sd, c + V((0, 0, an + lift + max(0, heel) / 24 * .045)) + fwd(yy) @ V((0, .035 - max(0, heel) / 24 * .02, 0)), yy, heel)
    def mouth(s):
        """口の中心の位置と、顔の前（口から外へ）の向き、上の向きです。"""
        bpy.context.view_layer.update(); M = s.arm.matrix_world @ s.pb["head"].matrix @ s.pb["head"].bone.matrix_local.inverted(); return M @ V(s.arm["mouth"]), (M.to_3x3() @ V((0, -1, 0))).normalized(), (M.to_3x3() @ V((0, 0, 1))).normalized()
    def show(s, on=True, only=None):
        for o in s.objs: o.hide_render = bool(o.get("off")) or not (on and (only is None or o.get("part") in only))


# ---------- 作る ----------
def skin_mat(img):
    """皮膚です。色のむら・赤み・毛穴・脂の照りを、別々の層で重ねます。"""
    m = mat("Skin", (.8, .6, .5), .5, spec=.42, sss=1., coat=.16); nt = m.node_tree; b = nt.nodes["Principled BSDF"]; L = nt.links.new
    def N(k, **kw):
        n = nt.nodes.new("ShaderNode" + k)
        for q, v in kw.items(): setattr(n, q, v) if hasattr(n, q) else setattr(n.inputs[q.replace("_", " ")], "default_value", v)
        return n
    t = N("TexImage"); t.image = bpy.data.images.load(img); hs = N("HueSaturation", Saturation=.96, Value=.80); L(t.outputs[0], hs.inputs["Color"]); tc = N("TexCoord"); O = lambda n: (L(tc.outputs["Object"], n.inputs["Vector"]), n)[1]
    red = O(N("TexNoise", Scale=26., Detail=4.)); mr = N("MapRange"); [setattr(mr.inputs[i], "default_value", v) for i, v in ((1, .42), (2, .72), (3, 0), (4, .34))]; L(red.outputs[0], mr.inputs[0]); mx = N("Mix", data_type="RGBA", blend_type="MULTIPLY"); mx.inputs[7].default_value = (1., .66, .58, 1); L(mr.outputs[0], mx.inputs[0]); L(hs.outputs[0], mx.inputs[6])
    fr = O(N("TexNoise", Scale=430., Detail=3.)); m2 = N("MapRange"); [setattr(m2.inputs[i], "default_value", v) for i, v in ((1, .60), (2, .74), (3, 0), (4, .22))]; L(fr.outputs[0], m2.inputs[0]); m3 = N("Mix", data_type="RGBA", blend_type="MULTIPLY"); m3.inputs[7].default_value = (.66, .44, .34, 1); L(m2.outputs[0], m3.inputs[0]); L(mx.outputs[2], m3.inputs[6]); L(m3.outputs[2], b.inputs["Base Color"])
    b.subsurface_method = "RANDOM_WALK_SKIN"; b.inputs["Subsurface Radius"].default_value = (1, .36, .20); b.inputs["Subsurface Scale"].default_value = .0042; b.inputs["Subsurface Anisotropy"].default_value = .8; b.inputs["Coat Roughness"].default_value = .28; b.inputs["Coat IOR"].default_value = 1.4
    vo = O(N("TexVoronoi", Scale=1250.)); fine = O(N("TexNoise", Scale=700., Detail=5.)); b1, b2 = N("Bump", Distance=.00016, Strength=.55), N("Bump", Distance=.00022, Strength=.5); L(vo.outputs[0], b1.inputs["Height"]); L(fine.outputs[0], b2.inputs["Height"]); L(b1.outputs[0], b2.inputs["Normal"]); L(b2.outputs[0], b.inputs["Normal"]); L(b2.outputs[0], b.inputs["Coat Normal"])
    r = N("MapRange"); [setattr(r.inputs[i], "default_value", v) for i, v in ((1, .3), (2, .7), (3, .42), (4, .60))]; L(O(N("TexNoise", Scale=90., Detail=6.)).outputs[0], r.inputs[0]); L(r.outputs[0], b.inputs["Roughness"]); return m

def build(data, out):
    from bl_ext.user_default.mpfb.services.humanservice import HumanService as H
    from bl_ext.user_default.mpfb.services.targetservice import TargetService as T
    import bl_ext.user_default.mpfb as mp; tg = os.path.join(os.path.dirname(mp.__file__), "data", "targets")
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete()
    b = H.create_human(macro_detail_dict=dict(gender=.92, age=.42, muscle=.46, weight=.40, proportions=.62, height=.70, cupsize=.5, firmness=.5, race=dict(asian=1., caucasian=0., african=0.)))
    for n, w in (("expression/units/asian/mouth-open", .36), ("expression/units/asian/mouth-pursing", .35), ("expression/units/asian/mouth-protusion", .3)): T.load_target(b, os.path.join(tg, n + ".target.gz"), weight=w, name=n.split("/")[-1])
    a = H.add_builtin_rig(b, "game_engine"); b["part"] = "body"; b["skin"] = 1
    grp = lambda n: [v.index for v in b.data.vertices if any(g.group == b.vertex_groups[n].index and g.weight > .5 for g in v.groups)] if n in b.vertex_groups else []
    print("GROUPS", [g.name for g in b.vertex_groups if not g.name.startswith(("helper", "joint")) and not g.name in a.data.bones])
    dg = bpy.context.evaluated_depsgraph_get(); kb = b.data.shape_keys.key_blocks; co = np.array([v.co for v in b.data.vertices], np.float64)
    base = np.array([k.co for k in kb[0].data]); co = base + sum((np.array([k.co for k in q.data]) - base) * q.value for q in kb[1:])
    eye = [co[grp(f"joint-{q}-eye")].mean(0) for q in "lr"]; lips = co[grp("lips")] if grp("lips") else None; mo = co[grp("joint-mouth")].mean(0) if grp("joint-mouth") else None
    print("EYE", eye, "MOUTH", mo, "LIPS", None if lips is None else (lips.min(0), lips.max(0)))
    E = V([float(x) for x in (eye[0] + eye[1]) / 2]); a["eye"] = list(E); a["mouth"] = [0, float(lips[:, 1].min()) if lips is not None else float(mo[1]) - .02, float(lips[:, 2].mean() if lips is not None else mo[2])]
    mh = os.path.join(data, "skins", "young_asian_male", "young_asian_male.mhmat"); im = os.path.normpath(os.path.join(os.path.dirname(mh), next(l.split()[1] for l in open(mh) if l.startswith("diffuseTexture"))))
    b.data.materials.clear(); b.data.materials.append(skin_mat(im)); b.data.materials.append(mat("Trousers", (.030, .032, .036), .9, spec=.2, sheen=.3, bump=("noise", 700, .0006))); b.data.polygons.foreach_set("material_index", [int(co[list(p.vertices)][:, 2].mean() < 1.06 and abs(co[list(p.vertices)][:, 0].mean()) < .30) for p in b.data.polygons])
    sw = next(os.path.join(r, f) for r, _, fs in os.walk(data) for f in fs if f == "toigo_fisherman_sweater.mhclo"); before = set(bpy.data.objects); H.add_mhclo_asset(sw, b, asset_type="Clothes", subdiv_levels=2)
    for o in set(bpy.data.objects) - before:
        o["part"] = "cloth"
        for m in o.data.materials:  # 編み目の絵を残して、墨色に染めます
            nt = m.node_tree; bs = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); l = bs.inputs["Base Color"].links
            if l: g = nt.nodes.new("ShaderNodeRGBToBW"); r = nt.nodes.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].position, r.color_ramp.elements[0].color = .02, (.040, .043, .050, 1); r.color_ramp.elements[1].position, r.color_ramp.elements[1].color = .60, (.088, .092, .102, 1); nt.links.new(l[0].from_socket, g.inputs[0]); nt.links.new(g.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], bs.inputs["Base Color"]); bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Distance"].default_value = .0014; nt.links.new(g.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], bs.inputs["Normal"])
            bs.inputs["Roughness"].default_value = .92; bs.inputs["Specular IOR Level"].default_value = .15; bs.inputs["Sheen Weight"].default_value = .5; bs.inputs["Sheen Roughness"].default_value = .4
    for kind in ("teeth/teeth_base/teeth_base", "tongue/tongue01/tongue01", "clothes/shoes01/shoes01"):
        before = set(bpy.data.objects); H.add_mhclo_asset(os.path.join(data, kind + ".mhclo"), b, asset_type=kind.split("/")[0].capitalize(), subdiv_levels=1)
        for o in set(bpy.data.objects) - before: o["part"] = "shoe" if "shoes" in kind else "body"
    s = b.modifiers.new("sub", "SUBSURF"); s.levels = 1; s.render_levels = 2; b.data.shade_smooth(); bpy.context.view_layer.update()
    wear(a, b, co, grp, E)
    bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=out, compress=False)

def wear(a, b, co, grp, E):
    """Quest 3 と帯と髪を、休めの姿勢の頭に合わせて作り、頭の骨に付けます。"""
    fs = [p.vertices[:] for p in b.data.polygons]; body = set(grp("body")); vs = [V(c) for c in co.tolist()]; fs = [f for f in fs if all(i in body for i in f)]; skin = BVHTree.FromPolygons(vs, fs)
    before = set(bpy.data.objects); q, band, dark = quest3(); front = skin.ray_cast(V((0, E.y - .3, E.z + .012)), V((0, 1, 0)))[0]; q.matrix_world = M = Matrix.Translation((0, front.y - .001, E.z - .004)) @ Matrix.Rotation(math.radians(-4), 4, "X"); bpy.context.view_layer.update(); Mi = M.inverted()
    # 顔に当たる黒い枠: 輪郭の各点から顔へ光線を飛ばし、触れた所まで伸ばします
    n = 96; cont = []
    for k in range(n):
        an = TAU * k / n; c_, s_ = math.cos(an), math.sin(an); x = .0800 * math.copysign(abs(c_) ** .74, c_); z = (.050 if s_ > 0 else .053) * math.copysign(abs(s_) ** .80, s_) - .001; z += .030 * math.exp(-(x / .0165) ** 2) * (z < 0); h = skin.ray_cast(M @ V((x, -.3, z)), V((0, 1, 0)))[0]; cont.append(V((x, min((Mi @ h).y, .046) if h else .046, z)))
    for _ in range(6): cont = [V((p.x, (cont[k - 1].y + 2 * p.y + cont[(k + 1) % n].y) / 4, p.z)) for k, p in enumerate(cont)]
    bk = qring(.0905, .0465, -.022, n=n); mid = [bk[k].lerp(cont[k], .5) + V((bk[k].x * .055, 0, bk[k].z * .06)) for k in range(n)]; off = lambda k_, dy: [V((p.x * k_, p.y + dy, p.z * k_)) for p in cont]
    obj("Face", *loft([qring(.086, .044, -.030, n=n), bk, [bk[k].lerp(mid[k], .5) for k in range(n)], mid, off(1.03, -.012), off(1.045, -.0055), off(1.03, -.0008), off(.985, .0015), off(.94, .0005), off(.90, -.008)], (0, 0)), dark, q, sub=1)
    C = V((0, E.y + .085, E.z + .03)); hit = lambda d, off: (lambda r: r[0] + d.normalized() * off)(skin.ray_cast(C + d.normalized() * .4, -d.normalized())); inside = lambda p, gap: (lambda h: h[0] + h[1] * gap if (p - h[0]).dot(h[1]) < gap else p)(skin.find_nearest(p))
    def taut(P, fix, gap, it=260):
        """両端を留めた帯を、頭にぴんと張ります。"""
        for _ in range(it): P = [p if i < fix or i >= len(P) - fix else inside((P[i - 1] + P[i + 1]) / 2, gap) for i, p in enumerate(P)]
        return P
    side = [M @ V(p) for p in ((.0962, -.0470, .0125), (.0965, -.0445, .0125), (.0968, -.0400, .0125), (.0970, -.0330, .0124), (.0972, -.0230, .0120), (.0966, -.0080, .0110), (.0950, .0100, .0100))]; bz = E.z - .022
    arc = [V((.092 * math.cos(t), C.y + .02 + .135 * math.sin(t), lerp(side[-1].z, bz, smooth(t / 1.4)))) for t in np.linspace(.0, math.pi / 2, 16)]; half = side + arc; path = half + [V((-p.x, p.y, p.z)) for p in reversed(half[:-1])]; zs = [p.z for p in path]; P = [V((p.x, p.y, z)) for p, z in zip(taut(path, 7, .0105), zs)]; P = [p if i < 7 or i >= len(P) - 7 else inside(p, .0105) for i, p in enumerate(P)]
    nr = [V((p.x, 0, 0)).normalized() if i < 7 or i >= len(P) - 7 else skin.find_nearest(p)[1] for i, p in enumerate(P)]; nr = [V((v.x, v.y, v.z * .25)).normalized() for v in nr]; wd = [.0075, .0128, .0160, .0178, .0180, .0176, .0170]; wd = wd + [.0160] * (len(P) - 14) + wd[::-1]; strap("StrapBack", P, nr, wd, band, None, th=.0019)
    for s in (-1, 1):  # 横の帯の付け根にある、細長い穴
        obj("Slot", *loft([[M @ V((s * (.0972 + d), -.026 + (.0048 * (1 if math.cos(a) > 0 else -1) + (.0030 + e) * math.cos(a)), .0122 + (.0030 + e) * math.sin(a))) for a in np.linspace(0, TAU, 32, endpoint=False)] for e, d in ((.0012, .0024), (.0006, .0031), (.0, .0029), (-.0004, .0016), (-.0028, .0016))], (0, 1)), dark if s == 9 else mat("QSlot", (.55, .55, .54), .5), None)
        obj("SlotIn", *loft([[M @ V((s * (.0972 + d), -.026 + (.0048 * (1 if math.cos(a) > 0 else -1) + (.0026 - e) * math.cos(a)), .0122 + (.0026 - e) * math.sin(a))) for a in np.linspace(0, TAU, 32, endpoint=False)] for e, d in ((0, .0017), (.0024, .0018))], (0, 1)), dark, None)
    top = [M @ V((0, -.036, .0475)), M @ V((0, -.026, .0505))] + [C + V((0, .125 * math.cos(t), .135 * math.sin(t))) for t in np.linspace(2.35, -.02, 16)]; e_ = P[len(P) // 2]; top[-1] = V((0, e_.y, e_.z + .014)); top = taut(top, 1, .0125, 200); strap("StrapTop", top, [V((0, -.2, 1))] * 2 + [(p - C).normalized() for p in top[2:]], .0125, band, None, th=.0016); hmd = [o for o in set(bpy.data.objects) - before]
    # 髪: 頭皮の面に毛根をまき、つむじから流します
    sc = set(grp("scalp")); tris = [(f[0], f[i], f[i + 1]) for f in fs if all(v in sc for v in f) for i in (1, 2) if i + 1 < len(f)]; T = np.array([[co[i] for i in t] for t in tris]); ar = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1); r = np.random.default_rng(7); n, K = 60000, 9
    k = r.choice(len(T), n, p=ar / ar.sum()); u, v = r.random((2, n)); fl = u + v > 1; u[fl], v[fl] = 1 - u[fl], 1 - v[fl]; root = T[k, 0] + (T[k, 1] - T[k, 0]) * u[:, None] + (T[k, 2] - T[k, 0]) * v[:, None]
    crown = hit(V((.012, .55, 1)), 0); zt, zb = root[:, 2].max(), root[:, 2].min(); pts = np.zeros((n, K, 3)); press = lambda p: min([1.] + [clamp(((p - x).length - .017) / .03) for x in P[1:-1:2] + top[1:-1:2]])
    cl = root[r.choice(n, 900)]; kd = KDTree(len(cl)); [kd.insert(c, i) for i, c in enumerate(cl.tolist())]; kd.balance(); cj = r.normal(0, 1, (len(cl), 3))
    for i in range(n):
        p = V(root[i]); _, nn, _, _ = skin.find_nearest(p); up = (p.z - zb) / (zt - zb); side = 1 - smooth((up - .25) / .4); L = (.030 + .055 * (1 - side)) * r.uniform(.75, 1.12) * (1.25 if p.y < C.y - .03 and up > .5 else 1)
        f = p - crown; f = (f - nn * f.dot(nn)); f = f.normalized() if f.length > 1e-4 else V((0, 1, 0)); j = kd.find(p)[1]; f = (f + V((0, 0, -.5)) + V(cj[j]) * .26 + V(r.normal(0, .07, 3))).normalized(); lift = r.uniform(.5, 1.) * (.013 * (1 - side) + .0035); pr = press(p); q_ = p.copy(); pts[i, 0] = q_
        for m in range(1, K):
            t = m / (K - 1); d = (f * .9 + nn * (.55 * (1 - t) ** 2) + V((0, 0, -.35 * t))).normalized(); q_ = q_ + d * L / (K - 1); loc, n2, _, dist = skin.find_nearest(q_); out = (q_ - loc).dot(n2); want = (.0012 + lift * math.sin(math.pi * min(1, t * .8 + .1))) * (.12 + .88 * min(pr, press(q_))); q_ = loc + n2 * (want if out < want else min(out, want * 1.8 + .002 * t)); pts[i, m] = q_
    ok = np.array([(lambda h: h[3] < .032)(skin.find_nearest(V(q[-1]))) and q[-1][2] > E.z - .115 for q in pts.tolist()]) & (np.linalg.norm(np.diff(pts, axis=1), axis=2).max(1) < .02); pts = pts[ok]; n = len(pts)
    hc = bpy.data.hair_curves.new("Hair"); hc.add_curves([K] * n); hc.attributes["position"].data.foreach_set("vector", pts.astype(np.float32).ravel()); rad = hc.attributes.get("radius") or hc.attributes.new("radius", "FLOAT", "POINT"); rad.data.foreach_set("value", np.tile(np.linspace(1, .35, K) * .000048, n).astype(np.float32))
    hm = bpy.data.materials.new("Hair"); hm.use_nodes = True; nt = hm.node_tree; h = nt.nodes.new("ShaderNodeBsdfHairPrincipled"); h.parametrization = "MELANIN"; h.inputs["Melanin"].default_value = .93; h.inputs["Melanin Redness"].default_value = .35; h.inputs["Roughness"].default_value = .28; h.inputs["Radial Roughness"].default_value = .38; h.inputs["Random Color"].default_value = .15; h.inputs["Random Roughness"].default_value = .2; nt.links.new(h.outputs[0], nt.nodes["Material Output"].inputs[0]); hc.materials.append(hm)
    ho = bpy.data.objects.new("Hair", hc); bpy.context.scene.collection.objects.link(ho); ho["part"] = "hair"; hb = a.data.bones["head"]; fz = fuzz(skin, fs, co, E, a["mouth"], hm)
    for o in hmd + [ho, fz]:
        if o not in (ho, fz): o["part"] = "hmd"
        if o.parent: continue
        w = o.matrix_world.copy(); o.parent = a; o.parent_type = "BONE"; o.parent_bone = "head"; o.matrix_parent_inverse = (a.matrix_world @ hb.matrix_local @ Matrix.Translation((0, hb.length, 0))).inverted(); o.matrix_world = w

def fuzz(skin, fs, co, E, mo, hm):
    """顔のうぶ毛と、口のまわりの短いひげです。逆光で輪郭が光り、肌が作り物に見えなくなります。"""
    F = np.array([(f[0], f[i], f[i + 1]) for f in fs for i in (1, 2) if i + 1 < len(f)]); T = co[F]; c = T.mean(1); keep = (c[:, 2] > mo[2] - .13) & (c[:, 2] < E.z - .012) & (abs(c[:, 0]) < .10); T = T[keep]; ar = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1); r = np.random.default_rng(3); n = 52000; k = r.choice(len(T), n, p=ar / ar.sum()); u, v = r.random((2, n)); fl = u + v > 1; u[fl], v[fl] = 1 - u[fl], 1 - v[fl]; R = T[k, 0] + (T[k, 1] - T[k, 0]) * u[:, None] + (T[k, 2] - T[k, 0]) * v[:, None]; pts, rad = [], []
    for p in R.tolist():
        p = V(p); _, nn, _, _ = skin.find_nearest(p); d = p - V(mo); lip = abs(d.z) < .0085 + .004 * (abs(d.x) < .012) and abs(d.x) < .027 and d.y < .03
        if lip: continue
        up_ = math.exp(-((d.z - .0165) / .0045) ** 2 - (d.x / .021) ** 4); chin = math.exp(-((d.z + .034) / .014) ** 2 - (d.x / .020) ** 2); beard = max(up_, .75 * chin) * (d.y < .05); is_b = r.random() < beard * .62; L = r.uniform(.0006, .0016) if is_b else r.uniform(.0010, .0026); g = (nn * (.9 if is_b else .55) + V((r.normal(0, .25), .25 + r.normal(0, .2), -.8))).normalized(); q = [p + g * L * j / 3 + V((0, 0, -.18 * L * (j / 3) ** 2)) for j in range(4)]; pts.append(q); rad.append((.000034 if is_b else .0000105) * np.array([1, .9, .7, .3]))
    h = bpy.data.hair_curves.new("Fuzz"); h.add_curves([4] * len(pts)); h.attributes["position"].data.foreach_set("vector", np.array(pts, np.float32).ravel()); q = h.attributes.get("radius") or h.attributes.new("radius", "FLOAT", "POINT"); q.data.foreach_set("value", np.concatenate(rad).astype(np.float32)); m = hm.copy(); m.name = "Fuzz"; b = next(x for x in m.node_tree.nodes if x.type == "BSDF_HAIR_PRINCIPLED"); b.inputs["Melanin"].default_value = .62; h.materials.append(m); o = bpy.data.objects.new("Fuzz", h); bpy.context.scene.collection.objects.link(o); o["part"] = "hair"; return o

if __name__ == "__main__" and "--" in sys.argv and os.path.basename(__file__) == "person.py":
    build(*sys.argv[sys.argv.index("--") + 1:][:2])
