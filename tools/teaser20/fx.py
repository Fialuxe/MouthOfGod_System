"""VR の側だけにある物です。神器・光の手・金の息・粒の絵を作ります。座標は Blender（z が上）です。"""
from person import *
GOLD = (1, .66, .24)

def glow_mat(name, c0, c1, k, clear=False):
    """1 本ごとに色が c0 から c1 まで違う、光る線の材質です。clear なら、奥が透けて光が重なります。返す値は、材質と強さの入力です。"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes.new, nt.links.new; i = N("ShaderNodeHairInfo"); r = N("ShaderNodeValToRGB"); r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (*c0, 1), (*c1, 1); e = N("ShaderNodeEmission"); e.inputs[1].default_value = k; L(i.outputs["Random"], r.inputs[0]); L(r.outputs[0], e.inputs[0]); out = e.outputs[0]
    if clear: ad = N("ShaderNodeAddShader"); L(out, ad.inputs[0]); tr = N("ShaderNodeBsdfTransparent"); L(tr.outputs[0], ad.inputs[1]); out = ad.outputs[0]
    L(out, N("ShaderNodeOutputMaterial").inputs[0]); return m, e.inputs[1]

class Strands:
    """n 本の線を、1 本につき k 個の点で描きます。粒は、2 点の短い線で描きます。"""
    def __init__(s, n, k, m):
        s.n, s.k = n, k; h = s.h = bpy.data.hair_curves.new("Strands"); h.add_curves([k] * n); h.attributes.get("radius") or h.attributes.new("radius", "FLOAT", "POINT"); h.materials.append(m); s.o = bpy.data.objects.new("Strands", h); bpy.context.scene.collection.objects.link(s.o); s.o.visible_shadow = False; s.hide()
    def put(s, pos, rad): s.h.attributes["position"].data.foreach_set("vector", np.nan_to_num(pos).astype(np.float32).ravel()); s.h.attributes["radius"].data.foreach_set("value", np.maximum(rad, 0).astype(np.float32).ravel()); s.h.update_tag(); s.o.hide_render = False
    def hide(s): s.o.hide_render = True

_r = np.random.default_rng(21); _K = _r.normal(0, 1, (7, 3)); _K *= (np.geomspace(5, 26, 7) / np.linalg.norm(_K, axis=1))[:, None]; _A = _r.normal(0, 1, (7, 3)); _C = np.cross(_K, _A); _C *= (1 / np.geomspace(1, 4.2, 7) / np.linalg.norm(_C, axis=1))[:, None]; _P = _r.uniform(0, TAU, 7)
def curl(p, t):
    """発散のない、なめらかな渦の流れです。"""
    a = p @ _K.T + _P + t * np.linspace(.5, 1.6, 7); return np.cos(a) @ _C

class Breath:
    """口から流れ出る金の息です。絹のように並んだ細い光の帯と、光の粉でできています。path(s) が芯の道筋で、s は 0 が口、1 が流れの終わりです。"""
    T0 = (0, .03, .10, .30, .52, .75, 1.0, 1.28, 1.58, 1.9, 2.2)
    def __init__(s, ns=96, k=44, dust=3400):
        r = np.random.default_rng(5); nb = len(s.T0); n = nb * ns; a, s.p1 = glow_mat("Silk", (1, .30, .006), (1, .50, .045), .95, True); b, s.p2 = glow_mat("Dust", (1, .40, .03), (1, .70, .22), 6); s.a, s.b = Strands(n, k, a), Strands(dust, 2, b); s.i = np.repeat(np.arange(nb), ns); s.h = np.tile(np.linspace(-1, 1, ns), nb) + r.normal(0, .012, n)
        B = lambda lo, hi: r.uniform(lo, hi, nb)[s.i]; s.g = dict(a=(np.arange(nb) * 2.4 + r.uniform(0, .5, nb))[s.i], tw=B(2.5, 5.5), q=B(.25, 1.0), v=B(.85, 1.2) * r.normal(1, .02, n), d=B(.75, 1.35) + r.normal(0, .10, n), w=B(.6, 1.35), j=r.uniform(0, .13, n), z=r.uniform(.35, 1.25, n)); m = dust
        s.e = dict(t=r.random(m), a=r.uniform(0, TAU, m), q=r.random(m) ** .6, v=r.uniform(.7, 1.35, m), w=r.uniform(.3, 1., m) + 1.5 * (r.random(m) > .97), z=r.random(m))
    def tone(s, k, thru, dust, c0=(1, .30, .006), c1=(1, .50, .045)):
        """帯の強さ、帯の奥が透ける割合、粉の強さです。明るい空の前では、奥を少し隠さないと金色に見えません。"""
        s.p1.default_value, s.p2.default_value = k, dust; next(n for n in s.a.h.materials[0].node_tree.nodes if n.type == "BSDF_TRANSPARENT").inputs[0].default_value = (thru, thru, thru, 1); r = next(n for n in s.a.h.materials[0].node_tree.nodes if n.type == "VALTORGB").color_ramp.elements; r[0].color, r[1].color = (*c0, 1), (*c1, 1)
    def put(s, path, frame, t, t0, t1, wide=.16, speed=.62, size=1.):
        """t0 から t1 まで息を吐きます。frame(s) は、芯に直角な 2 方向です。"""
        g = s.g; go = lambda age, v: 1.25 * (1 - np.exp(-np.maximum(age, 0) * speed * v)); age = t - t0 - np.array(s.T0)[s.i] - g["j"]; head, tail = go(age, g["v"]), go(age - g["d"], g["v"]); u = np.linspace(0, 1, s.a.k); sv = tail[:, None] + (head - tail)[:, None] * u; c = path(sv); e1, e2 = frame(sv); A, B2 = e1, e2
        an = g["a"][:, None] + sv * g["tw"][:, None] + t * .30; R = (.0015 + wide * .72 * sv ** 1.15 * g["q"][:, None])[..., None]; c = c + (A * np.cos(an)[..., None] + B2 * np.sin(an)[..., None]) * R; c = c + curl(c, t * .7) * (.045 * sv ** .9)[..., None]
        bn = g["a"][:, None] * 1.7 + sv * 5.5 + t * .8; wd = A * np.cos(bn)[..., None] + B2 * np.sin(bn)[..., None]; nd = B2 * np.cos(bn)[..., None] - A * np.sin(bn)[..., None]; hw = (.0022 + .062 * sv ** .95 * g["w"][:, None] * (.62 + .38 * np.sin(sv * 8 + g["a"][:, None] * 3 - t * 1.4))); h = s.h[:, None]; p = c + (wd * (h * hw)[..., None] + nd * (hw * .42 * np.sin(h * 2.6 + sv * 7 - t * 1.8))[..., None])
        life = np.clip(age / .10, 0, 1)[:, None] * np.clip((1.22 - sv) / .40, 0, 1) * np.clip(sv / .035 + .25, 0, 1); s.a.put(p, .00030 * np.sin(np.pi * np.clip(u, .01, .99)) ** .55 * (1 - .75 * np.abs(h) ** 4) * g["z"][:, None] * life * size)
        g = s.e; age = t - t0 - (t1 - t0) * g["t"]; head = np.where(age > 0, go(age, g["v"]), -1); sv = np.clip(head[:, None] - np.array([.0018, 0]), 0, 1.25); c = path(sv); e1, e2 = frame(sv); an = g["a"][:, None] + sv * 4.5 + t * .35; R = (.002 + wide * 1.35 * sv ** 1.2) * g["q"][:, None]; p = c + (e1 * np.cos(an)[..., None] + e2 * np.sin(an)[..., None]) * R[..., None]; p = p + curl(p, t * .8) * (.055 * sv ** .9)[..., None]
        life = np.clip(age / .2, 0, 1) * np.clip((1.2 - head) / .35, 0, 1) * (head > .01) * (.5 + .5 * np.sin(t * 8 * g["v"] + g["z"] * 40)) ** 1.5; s.b.put(p, .00052 * (.45 + .9 * sv ** .7) * (g["w"] * life)[:, None] * size)
    def hide(s): s.a.hide(); s.b.hide()

class Shapes:
    """金の粒が集まって、食べ物の形になります。forms は {名前: (点の数, 3) の座標} です。"""
    def __init__(s, forms, n=9000):
        m, s.k = glow_mat("Mote", (1, .30, .03), (1, .62, .20), 7); s.S = Strands(n, 2, m); s.f = forms; r = np.random.default_rng(9); s.w = r.uniform(.5, 1.5, n); s.z = r.random(n); s.d = r.normal(0, 1, (n, 3))
    def put(s, at, a, b, k, size, t, rot, k_all=1., loose=.03):
        """形 a から形 b へ、k（0〜1）で移ります。途中では、渦に乗って散ります。"""
        q = np.clip(k * 1.6 - s.z * .6, 0, 1); q = q * q * (3 - 2 * q); p = s.f[a] * (1 - q[:, None]) * (size[0]) + s.f[b] * q[:, None] * size[1]; mid = np.sin(np.pi * q)[:, None]; p = p @ np.array(rot.to_matrix() if hasattr(rot, "to_matrix") else rot).T; p = p + (curl(p * 1.6 + s.d * .02, t) * .06 + s.d * .012) * mid + curl(p * 2 + 3, t) * loose * .22 + np.array(at); d = curl(p * 2, t) * .0010 + 1e-5; w = .00040 * s.w * (.6 + .4 * np.sin(t * 6 + s.z * 60)) * k_all; s.S.put(np.stack([p - d, p + d], 1), np.stack([w, w], 1))
    def hide(s): s.S.hide()
def sample(objs, n, seed=1):
    """物の表面に、面積に合わせて n 個の点をまきます。大きさは、長い辺を 1 にそろえます。"""
    dg = bpy.context.evaluated_depsgraph_get(); T = []
    for o in objs:
        if o.type != "MESH": continue
        e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles(); co = np.array([tuple(e.matrix_world @ v.co) for v in me.vertices]); ix = np.array([t.vertices[:] for t in me.loop_triangles]); T.append(co[ix]) if len(ix) else None; e.to_mesh_clear()
    T = np.concatenate(T); ar = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1); r = np.random.default_rng(seed); k = r.choice(len(T), n, p=ar / ar.sum()); u, v = r.random((2, n)); f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]; p = T[k, 0] + (T[k, 1] - T[k, 0]) * u[:, None] + (T[k, 2] - T[k, 0]) * v[:, None]; lo, hi = p.min(0), p.max(0); return (p - (lo + hi) / 2) / (hi - lo).max()

class Fork:
    """御魂の神器です。朱の柄、鏡の輪、輪の中の御魂の玉、3 本の金の穂、鈴と房でできています。先端が +z、握りの中心が原点です。"""
    TIP = V((0, 0, .196))
    def __init__(s):
        s.root = r = empty("Fork"); s.o = []; gold = mat("Gold", (1., .62, .22), .20, metal=1., bump=("noise", 420, .00012)); red = mat("Urushi", (.42, .018, .010), .16, spec=.6, coat=1.); jade = mat("Jade", (.05, .36, .22), .14, sss=.5, coat=1.); cord = mat("Cord", (.86, .82, .74), .8, sheen=.4, bump=("noise", 2600, .0003)); paper = mat("Shide", (.93, .92, .88), .8, sss=.2); tas = mat("Tassel", (.50, .022, .014), .7, sheen=.6)
        add = lambda n, g, m, par=r, **k: (lambda o: (s.o.append(o), o)[1])(obj(n, *g, m, par, **k)); L = lambda prof, seg=48, cap=(1, 1): loft(lathe(prof, seg), cap)
        add("Handle", L([(.0001, -.118), (.0085, -.118), (.0098, -.112), (.0100, -.090), (.0092, -.050), (.0088, -.010), (.0092, .020), (.0104, .034), (.0085, .046), (.0060, .054)]), red, sub=1)
        for z, a in ((-.112, .0112), (-.086, .0110), (.026, .0108), (.034, .0118), (.041, .0112)): add("Band", L([(a - .0025, z - .0032), (a - .0004, z - .0030), (a, z - .0016), (a + .0004, z), (a, z + .0016), (a - .0004, z + .0030), (a - .0025, z + .0032)], cap=(0, 0)), gold, sub=1)
        for h in (1, -1): add("Wrap", loft(tube([((.0103 - .0006 * math.sin(math.pi * k / 160)) * math.cos(h * k * .245), (.0103 - .0006 * math.sin(math.pi * k / 160)) * math.sin(h * k * .245), -.080 + .100 * k / 160) for k in range(161)], .00125, 8)), cord)
        add("Pommel", L([(.0001, -.140), (.0040, -.1395), (.0072, -.135), (.0088, -.128), (.0084, -.121), (.0060, -.1165), (.0030, -.115)]), gold, sub=1)
        R, zc = .0275, .083; add("Mirror", loft([[V((math.cos(a) * (R + q * math.cos(b)), q * .8 * math.sin(b), zc + math.sin(a) * (R + q * math.cos(b)))) for b in np.linspace(0, TAU, 16, endpoint=False)] for a in np.linspace(0, TAU, 97) for q in (.0030 + .0006 * math.cos(a * 16),)], (0, 0)), gold)
        add("Rim", loft([[V((math.cos(a) * (R - .0055 + .0011 * math.cos(b)), .0011 * math.sin(b), zc + math.sin(a) * (R - .0055 + .0011 * math.cos(b)))) for b in np.linspace(0, TAU, 10, endpoint=False)] for a in np.linspace(0, TAU, 73)], (0, 0)), red); add("Neck", L([(.0060, .050), (.0072, .053), (.0050, .057), (.0036, .061)]), gold, sub=1)
        orb = bpy.data.materials.new("Mitama"); orb.use_nodes = True; nt = orb.node_tree; b = nt.nodes["Principled BSDF"]; n = nt.nodes.new("ShaderNodeTexNoise"); n.noise_dimensions = "4D"; n.inputs["Scale"].default_value = 85; n.inputs["Distortion"].default_value = 2.2; s.orb_t = n.inputs["W"]; cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].position, cr.color_ramp.elements[1].position = .38, .66; cr.color_ramp.elements[0].color, cr.color_ramp.elements[1].color = (.02, .20, .42, 1), (1, .80, .42, 1); tc = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["Object"], n.inputs["Vector"]); nt.links.new(n.outputs[0], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs["Emission Color"]); nt.links.new(cr.outputs[0], b.inputs["Base Color"]); s.orb_k = b.inputs["Emission Strength"]; s.orb_k.default_value = 1.6; b.inputs["Roughness"].default_value = .05; b.inputs["Coat Weight"].default_value = 1
        add("Mitama", loft([[V((.0125 * math.sin(p) * math.cos(a), .0125 * math.sin(p) * math.sin(a), zc + .0125 * math.cos(p))) for a in np.linspace(0, TAU, 40, endpoint=False)] for p in np.linspace(.001, math.pi - .001, 24)]), orb)
        for k in range(3):  # 勾玉
            a0 = math.pi / 2 + k * TAU / 3; c = V((math.cos(a0), 0, math.sin(a0))) * .0182; pts = [c + V((math.cos(a0 + q) * .0040, 0, math.sin(a0 + q) * .0040)) for q in np.linspace(-.4, 3.5, 14)]; add("Magatama", loft(tube([p + V((0, 0, zc)) for p in pts], [.0002 + .0030 * math.sin(math.pi * (.93 - .86 * i / 13)) ** .55 * (1 - .5 * i / 13) for i in range(14)], 14)), jade, sub=1)
        def tine(pts, r0): n_ = 26; P = [V(p) for p in pts]; bz = lambda u: sum((P[i] * math.comb(len(P) - 1, i) * (1 - u) ** (len(P) - 1 - i) * u ** i for i in range(len(P))), V()); add("Tine", loft([[p + (q - p) * V((1, .62, 1)).length * .6 if 0 else q for q in rg] for p, rg in zip([bz(u) for u in np.linspace(0, 1, n_)], tube([bz(u) for u in np.linspace(0, 1, n_)], [r0 * (1 - .93 * u ** 2.4) + .00025 for u in np.linspace(0, 1, n_)], 14))]), gold)
        tine([(0, 0, .108), (0, .002, .135), (0, -.001, .165), (0, 0, .196)], .0030)
        for q in (1, -1): tine([(q * .012, 0, .106), (q * .046, 0, .118), (q * .030, 0, .152), (q * .017, 0, .160), (q * .020, 0, .186)], .0027); tine([(q * .020, 0, .101), (q * .044, 0, .104), (q * .046, 0, .122), (q * .036, 0, .126)], .0015)
        s.bells = []
        for q in (1, -1):
            e = empty("Hang"); e.parent = r; e.location = (q * R * .98, 0, zc - .006); s.bells.append((e, q)); add("Bell", L([(.0001, -.0245), (.0036, -.0240), (.0056, -.0205), (.0060, -.0180), (.0054, -.0150), (.0032, -.0122), (.0010, -.0112), (.0009, -.004), (.0004, 0)], 32), gold, e, sub=1)
            zz = [(0, -.024), (.004, -.031), (-.003, -.033), (.0045, -.042), (-.003, -.044), (.0045, -.055)]; add("Shide", ([V((x + d, .0004 * i, z)) for i, (x, z) in enumerate(zz) for d in (-.0036, .0036)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(zz) - 1)]), paper, e, smooth_=False)
        cv = bpy.data.curves.new("Tassel", "CURVE"); cv.dimensions = "3D"; cv.bevel_depth = .00042; cv.bevel_resolution = 1; cv.materials.append(tas); s.sp = []
        for k in range(110): q = cv.splines.new("NURBS"); q.points.add(4); q.use_endpoint_u = True; q.order_u = 3; s.sp.append(q)
        s.cv = bpy.data.objects.new("Tassel", cv); bpy.context.scene.collection.objects.link(s.cv); s.o.append(s.cv); s.knot = add("Knot", L([(.0002, 0), (.0040, -.001), (.0050, -.006), (.0042, -.011), (.0046, -.0125), (.0002, -.013)]), gold, None, sub=1); s.show(False)
    def put(s, M, t=0., power=1., swing=(0, 0)):
        s.root.matrix_world = M; Q = M.to_3x3().normalized(); s.orb_t.default_value = t * .5; s.orb_k.default_value = .75 * power; dn = V((.10 * math.sin(t * 2.6) + swing[0], .06 * math.cos(t * 2.1) + swing[1], -1)).normalized(); ld = Q.inverted() @ dn
        for e, q in s.bells: d = (ld + V((.05 * math.sin(t * 3.4 + q), 0, 0))).normalized(); e.rotation_mode = "QUATERNION"; e.rotation_quaternion = V((0, 0, -1)).rotation_difference(d)
        a = M @ V((0, 0, -.139)); s.knot.matrix_world = Matrix.Translation(a - dn * .0015) @ V((0, 0, -1)).rotation_difference(dn).to_matrix().to_4x4(); r = np.random.default_rng(4); x = dn.orthogonal().normalized(); y = dn.cross(x)
        for sp in s.sp:
            an, q, L = r.uniform(0, TAU), r.random() ** .5, r.uniform(.050, .058); o = (x * math.cos(an) + y * math.sin(an)) * q; b0 = a + dn * .009; w = V((math.sin(t * 2.9 - 1), math.cos(t * 2.3 - 1), 0)) * .006
            for p, (l, sp_, k) in zip(sp.points, ((0, .0040, 0), (.25, .0062, .1), (.5, .0068, .35), (.78, .0066, .7), (1, .0074, 1.2))): p.co = (*(b0 + dn * L * l + o * sp_ + w * k), 1)
        s.show(True); return s
    def show(s, on=True):
        for o in s.o: o.hide_render = not on
    def hide(s): s.show(False)

class Ghost:
    """VR の中に見える、体験者の右手です。体の手と同じ骨で動く、青く透ける手です。"""
    def __init__(s, P):
        b = s.o = P.body.copy(); b.data = P.body.data.copy(); b.name = "Ghost"; bpy.context.scene.collection.objects.link(b); [b.modifiers.remove(m) for m in list(b.modifiers) if m.type == "MASK"]; gi = {g.index: g.name for g in b.vertex_groups}; w, e = P.h("hand_r"), P.h("lowerarm_r"); u = (e - w).normalized(); at = b.data.attributes.new("fade", "FLOAT", "POINT"); g = b.vertex_groups.new(name="ghost"); me = b.data; kb = me.shape_keys.key_blocks; base = np.array([k.co for k in kb[0].data])
        names = ("hand_r", "lowerarm_r") + tuple(f"{f}_0{i}_r" for f in ("thumb", "index", "middle", "ring", "pinky") for i in (1, 2, 3)); val = np.zeros(len(me.vertices), np.float32)
        for v in me.vertices:
            if any(gi[q.group] in names and q.weight > .3 for q in v.groups) and any(gi[q.group] == "body" for q in v.groups): d = (V(base[v.index]) - w).dot(u); val[v.index] = 1 - smooth((d + .01) / .12); g.add([v.index], 1, "REPLACE") if d < .13 else None
        at.data.foreach_set("value", val); m = b.modifiers.new("ghost", "MASK"); m.vertex_group = "ghost"; b.modifiers.move(len(b.modifiers) - 1, 0); m = bpy.data.materials.new("Ghost"); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes.new, nt.links.new; p = nt.nodes["Principled BSDF"]; p.inputs["Base Color"].default_value = (.20, .46, .92, 1); p.inputs["Roughness"].default_value = .38; p.inputs["Coat Weight"].default_value = .5; p.inputs["Subsurface Weight"].default_value = .6; p.inputs["Subsurface Scale"].default_value = .01
        lw = N("ShaderNodeLayerWeight"); lw.inputs[0].default_value = .42; e_ = N("ShaderNodeEmission"); e_.inputs[0].default_value = (.55, .82, 1, 1); e_.inputs[1].default_value = 1.15; mx = N("ShaderNodeMixShader"); L(lw.outputs["Facing"], mx.inputs[0]); L(p.outputs[0], mx.inputs[1]); L(e_.outputs[0], mx.inputs[2]); a = N("ShaderNodeAttribute"); a.attribute_name = "fade"; ge = N("ShaderNodeNewGeometry"); nb = N("ShaderNodeMath"); nb.operation = "SUBTRACT"; nb.inputs[0].default_value = 1; L(ge.outputs["Backfacing"], nb.inputs[1]); mu = N("ShaderNodeMath"); mu.operation = "MULTIPLY"; L(a.outputs["Fac"], mu.inputs[0]); L(nb.outputs[0], mu.inputs[1]); m2 = N("ShaderNodeMath"); m2.operation = "MULTIPLY"; m2.inputs[1].default_value = .93; L(mu.outputs[0], m2.inputs[0]); tr = N("ShaderNodeBsdfTransparent"); mm = N("ShaderNodeMixShader"); L(m2.outputs[0], mm.inputs[0]); L(tr.outputs[0], mm.inputs[1]); L(mx.outputs[0], mm.inputs[2]); L(mm.outputs[0], nt.nodes["Material Output"].inputs[0]); b.data.materials.clear(); b.data.materials.append(m); me.polygons.foreach_set("material_index", [0] * len(me.polygons)); s.hide()
    def show(s): s.o.hide_render = False
    def hide(s): s.o.hide_render = True
