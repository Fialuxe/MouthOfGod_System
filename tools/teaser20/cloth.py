"""服のしわです。上着は体の動きに合わせて布として計算し、ズボンは骨組みに沿わせて、1 コマごとの形を保存します。

bake(人物, 動きの関数, コマの数, 保存先) が計算し、Clothes が、保存した形を描くときに読みます。動きの関数は、時刻（秒）を受け取って人物の姿勢を決めます。
"""
from person import *
RUN, REST = 60, 14  # 休めの姿勢から最初の姿勢まで動かすコマの数と、布が落ち着くまで待つコマの数です

def garments(P):
    """シミュレーション用の上着とズボンです。上着は MPFB のセーター、ズボンは体の面をふくらませて作ります。"""
    dg = bpy.context.evaluated_depsgraph_get(); sw = next(o for o in P.objs if o.get("part") == "cloth"); me = P.body.data; kb = me.shape_keys.key_blocks; base = np.array([k.co for k in kb[0].data]); co = base + sum((np.array([k.co for k in q.data]) - base) * q.value for q in kb[1:]); gi = {g.index: g.name for g in P.body.vertex_groups}
    body = {v.index for v in me.vertices if any(gi[g.group] == "body" and g.weight > .5 for g in v.groups)}; arm = {v.index for v in me.vertices if any(gi[g.group].split("_")[0] in ("lowerarm", "hand", "upperarm", "index", "middle", "ring", "pinky", "thumb") and g.weight > .3 for g in v.groups)}; fs = [tuple(p.vertices) for p in me.polygons if all(i in body and i not in arm and .085 < co[i][2] < 1.045 for i in p.vertices)]; use = sorted({i for f in fs for i in f}); ix = {v: k for k, v in enumerate(use)}
    no = np.zeros_like(co); q = co[np.array([f[:3] for f in fs])]; fn = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); [np.add.at(no, np.array([f[k] for f in fs]), fn) for k in range(3)]; no /= np.linalg.norm(no, axis=1, keepdims=True) + 1e-12; z = co[:, 2]; puff = np.interp(z, [.08, .3, .6, .85, 1.0, 1.045], [.030, .026, .022, .014, .006, .005]); t = obj("Trousers", (co + no * puff[:, None])[use], [tuple(ix[i] for i in f) for f in fs], None); t["part"] = "cloth"
    for g in P.body.vertex_groups: t.vertex_groups.new(name=g.name)
    for k, i in enumerate(use): [t.vertex_groups[gi[g.group]].add([k], g.weight, "REPLACE") for g in me.vertices[i].groups]
    out = []
    for o, lv in ((sw, 1), (t, 1)):
        n = o.copy(); n.data = o.data.copy(); bpy.context.scene.collection.objects.link(n); n.parent = None; n.matrix_world = Matrix(); n.modifiers.clear(); n.shape_key_clear() if n.data.shape_keys else None; m = n.modifiers.new("s", "SUBSURF"); m.levels = m.render_levels = lv; bpy.context.view_layer.update(); e = bpy.data.meshes.new_from_object(n.evaluated_get(bpy.context.evaluated_depsgraph_get())); e.name = o.name + "Fine"; n.modifiers.clear(); n.data = e; n.name = "Sim_" + ("Top" if o is sw else "Trousers"); out.append(n)
    bpy.data.objects.remove(t); m = out[1].data; c = np.array([v.co for v in m.vertices]); n = np.array([v.normal for v in m.vertices]); z = c[:, 2]; b = np.round(z / .03).astype(int) * 2 + (c[:, 0] > 0); mid = np.zeros((b.max() + 1, 2)); np.add.at(mid, b, c[:, :2]); mid /= np.maximum(np.bincount(b, minlength=len(mid)), 1)[:, None]; an = np.arctan2(c[:, 0] - mid[b, 0], c[:, 1] - mid[b, 1]); sd = np.sign(c[:, 0]); E = lambda z0, w: np.exp(-((z - z0) / w) ** 2)  # ズボンのしわ: 足首のたるみ、ひざの裏、股、縦の折れです
    c += n * (.0065 * E(.14, .075) * np.sin(z * 165 + 1.6 * np.sin(an + sd)) + .0050 * E(.50, .10) * (.55 + .45 * np.cos(an)) * np.sin(z * 90 + 2.2 * np.sin(an * 2 + sd)) + .0045 * E(.84, .09) * np.sin(z * 62 + an * 2 * sd) + .0028 * np.clip((1. - z) / .2, 0, 1) * np.sin(an * 5 + z * 9 + sd))[:, None]; m.vertices.foreach_set("co", c.ravel()); m.update(); return out

def rig(P, g, top, own=True):
    """布の設定です。襟・袖口・裾を留め、ほかはゆるくします。ズボンは、骨組みに沿わせるだけです。own は、布どうしをぶつけるかどうかです。"""
    bm = bmesh.new(); bm.from_mesh(g.data); bm.verts.ensure_lookup_table(); edge = {v.index for e in bm.edges if e.is_boundary for v in e.verts}; near = dict.fromkeys(edge, 0); front = list(edge)
    for d in range(1, 5):
        nx = []
        for i in front:
            for e in bm.verts[i].link_edges:
                j = e.other_vert(bm.verts[i]).index
                if j not in near: near[j] = d; nx.append(j)
        front = nx
    bm.free(); pin, loose = g.vertex_groups.new(name="pin"), g.vertex_groups.new(name="loose")
    arm = {q.index: k for q in g.vertex_groups for n, k in (("lowerarm", .60), ("upperarm", .35)) if q.name.startswith(n)}  # 袖は、胸の布に引っかかって裂けないように、骨組みへ弱く留めます
    for v in g.data.vertices:
        z, d = v.co.z, near.get(v.index, 9); low = z < (1.12 if top else .3) and abs(v.co.x) < .30
        w = ((.75, .6, .4, .2, .05)[d] if d < 5 else 0) if top and low else (0 if low else (1, 1, .8, .4, .1)[d] if d < 5 else 0); w = max(w, .25 * (z > 1.42 and abs(v.co.x) < .13), min(.60, sum(arm.get(x.group, 0) * x.weight for x in v.groups))) if top else w
        if w: pin.add([v.index], w, "REPLACE")
        loose.add([v.index], 1 if d > 4 else d / 5, "REPLACE")
    a = g.modifiers.new("arm", "ARMATURE"); a.object = P.arm
    if not top: return
    c = g.modifiers.new("cloth", "CLOTH"); s = c.settings; s.quality = 10; s.mass = .30; s.tension_stiffness = s.compression_stiffness = 22; s.shear_stiffness = 9; s.bending_stiffness = .35; s.tension_damping = s.compression_damping = 12; s.shear_damping = 8; s.bending_damping = .6; s.air_damping = 1.4; s.vertex_group_mass = "pin"; s.pin_stiffness = 1.; s.vertex_group_shrink = "loose"; s.shrink_min = 0; s.shrink_max = -.13
    k = c.collision_settings; k.collision_quality = 5; k.distance_min = .004; k.use_self_collision = own; k.self_distance_min = .0025; k.self_friction = 5; c.point_cache.frame_start = 1; c.point_cache.frame_end = 2000

def bake(P, pose, frames, out, fps=24, only=None, own=True):
    """pose(t) を 0 コマ目から frames コマ目まで動かし、世界の座標の頂点を (コマ, 頂点, 3) で保存します。"""
    sc = bpy.context.scene; P.rest(); pose(0); base = {q.name: q.matrix_basis.decompose() for q in P.pb}; keys = []
    for f in range(frames): pose(f / fps); keys.append(({q.name: q.matrix_basis.copy() for q in P.pb}, P.arm.matrix_world.copy()))
    P.rest(); P.arm.matrix_world = Matrix(); bpy.context.view_layer.update(); tops = garments(P); keep = [i for i in range(len(tops)) if only is None or i in only]; [bpy.data.objects.remove(g) for i, g in enumerate(tops) if i not in keep]; gs = [tops[i] for i in keep]
    b = P.body.copy(); b.data = P.body.data.copy(); b.name = "Hit"; sc.collection.objects.link(b); [b.modifiers.remove(m) for m in list(b.modifiers) if m.type == "SUBSURF"]; b.modifiers.new("hit", "COLLISION"); b.collision.thickness_outer = .005; b.collision.cloth_friction = 14; b.collision.damping = .4
    for i, g in zip(keep, gs): g.parent = P.arm; g.matrix_parent_inverse = Matrix(); g.matrix_basis = Matrix(); rig(P, g, i == 0, own)  # 骨組みの子にしないと、体が歩いても布が付いてきません
    sc.frame_set(1); res = [[] for _ in gs]
    for f in range(1 if 0 in keep else RUN + REST + 1, RUN + REST + frames + 1):
        if f <= RUN + REST:
            k = smooth(min(1, f / RUN))
            for q in P.pb: l, r, s_ = base[q.name]; q.rotation_mode = "QUATERNION"; q.matrix_basis = Matrix.LocRotScale(l * k, Quaternion().slerp(r, k), V((1, 1, 1)))
        else:
            K_, W = keys[f - RUN - REST - 1]  # 姿勢は先に全部求めておきます。布は体の座標の中で計算し、保存するときに、歩いた位置へ移します
            for q in P.pb: q.matrix_basis = K_[q.name]
        sc.frame_set(f)
        if f > RUN + REST:
            dg = bpy.context.evaluated_depsgraph_get()
            for g, r in zip(gs, res): e = g.evaluated_get(dg); c = np.empty(len(e.data.vertices) * 3, np.float32); e.data.vertices.foreach_get("co", c); M = np.array(W @ e.matrix_world, np.float32); r.append(c.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
    for i, g, r in zip(keep, gs, res): np.save(f"{out}_{i}.npy", np.stack(r).astype(np.float32))

class Clothes:
    """保存した布の形を読み、描くための上着とズボンに移します。"""
    def __init__(s, P):
        s.o = garments(P); s.data = {}; q = s.o[1]; q.parent = P.arm; q.matrix_parent_inverse = Matrix(); q.matrix_basis = Matrix(); q.modifiers.new("arm", "ARMATURE").object = P.arm
        for o in s.o: o["part"] = "cloth"; o.data.shade_smooth(); o.shape_key_add(name="Basis"); o.shape_key_add(name="shut"); m = o.modifiers.new("s", "SUBSURF"); m.levels, m.render_levels = 0, 1; P.objs.append(o)
        t = mat("Chino", (.060, .056, .050), .88, spec=.25, sheen=.25, bump=("noise", 1700, .00025)); s.o[1].data.materials.clear(); s.o[1].data.materials.append(t)
        for o in P.objs:
            if o.get("part") == "cloth" and o not in s.o: o["off"] = 1
        b = P.body; gi = {g.index: g.name for g in b.vertex_groups}; show = b.vertex_groups.new(name="bare"); hide = ("upperarm", "lowerarm", "spine", "pelvis", "thigh", "calf", "clavicle", "foot", "ball"); wr = [P.h("hand_" + q) for q in "lr"]  # 服の下の肌は描きません
        for v in b.data.vertices:
            g = max(v.groups, key=lambda g: g.weight if not gi[g.group].startswith(("helper", "joint", "body", "scalp", "lips", "Mid", "Left", "Right", "bare")) else -1, default=None); n = gi[g.group].split("_")[0] if g else ""
            if n not in hide or min((v.co - q).length for q in wr) < .115 or v.co.z > 1.36 and abs(v.co.x) < .145: show.add([v.index], 1, "REPLACE")
        m = b.modifiers.new("bare", "MASK"); m.vertex_group = "bare"; m.threshold = .5; b.modifiers.move(len(b.modifiers) - 1, 0)
    def load(s, path): s.data[path] = s.data.get(path) or [np.load(f"{path}_0.npy")]; return s.data[path]
    def put(s, path, t, h=0., fps=24):
        """時刻 t の形です。h は、シャッターが開いている時間の半分（秒）です。"""
        for o, A in zip(s.o, s.load(path)):
            at = lambda q: (lambda f: A[int(f)] * (1 - f % 1) + A[min(int(f) + 1, len(A) - 1)] * (f % 1))(clamp(q * fps, 0, len(A) - 1)); a, b = at(t - h), at(t + h); kb = o.data.shape_keys.key_blocks; o.data.vertices.foreach_set("co", a.ravel().astype(np.float32)); [k.data.foreach_set("co", x.ravel().astype(np.float32)) for k, x in zip(kb, (a, b))]; o.data.update(); o.matrix_world = Matrix()
            kb["shut"].value = .5 if h == 0 else 0; o.data.shape_keys.animation_data_clear()
            if h:
                for f, v in ((1, 0), (2, 1)): kb["shut"].value = v; kb["shut"].keyframe_insert("value", frame=f)
