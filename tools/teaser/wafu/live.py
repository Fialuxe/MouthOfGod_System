"""実写のように見せるカットです。器・絵馬・障子・道具・口の中を 3D で作ります。

人は、障子に映る影だけで見せます。道具の形は想像で、実物とは違います。
"""
import plan as P
from props import *
from curves import catmull, tri2d

vec = lambda *a: V(a)
S = P.SPB
rot2 = lambda d: Quaternion((0, 0, 1), math.radians(d))


# ---------- 質感 ----------
class Mat:
    """ノードを短く書くための部品です。"""
    def __init__(s, name): s.m, s.nt, s.b = new_mat(name); s.co = s.nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    def n(s, t, **k):
        x = s.nt.nodes.new("ShaderNode" + t)
        for a, v in k.items(): setattr(x, a, v)
        return x
    def link(s, a, b): s.nt.links.new(a, b)
    def set(s, **k):
        for a, v in k.items(): s.b.inputs[a.replace("_", " ")].default_value = v
        return s
    def noise(s, scale, detail=4, stretch=(1, 1, 1), warp=0.):
        mp = s.n("Mapping"); mp.inputs["Scale"].default_value = stretch; s.link(s.co, mp.inputs[0])
        x = s.n("TexNoise"); x.inputs["Scale"].default_value = scale; x.inputs["Detail"].default_value = detail; x.inputs["Distortion"].default_value = warp; s.link(mp.outputs[0], x.inputs["Vector"]); return x.outputs[0]
    def ramp(s, f, *stops):
        r = s.n("ValToRGB"); e = r.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for x, (p, c) in zip(e, stops): x.position = p; x.color = tuple(U.srgb(v) for v in c) + (1,)
        s.link(f, r.inputs[0]); return r.outputs[0]
    def color(s, c): s.link(c, s.b.inputs["Base Color"]); return s
    def bump(s, f, k, d=.001):
        x = s.n("Bump"); x.inputs["Strength"].default_value = k; x.inputs["Distance"].default_value = d; s.link(f, x.inputs["Height"])
        old = s.b.inputs["Normal"].links
        if old: s.link(old[0].from_socket, x.inputs["Normal"])
        s.link(x.outputs[0], s.b.inputs["Normal"]); return s

def wood(name, dark, light, scale=9, rough=.45, axis=0, coat=0.):
    st = [1.2, 14, 14]; st = [st[(i - axis) % 3] for i in range(3)]; m = Mat(name); g = m.noise(scale, 8, st, .6); f = m.noise(scale * 9, 3, st)
    m.color(m.ramp(g, (.30, dark), (.52, [(a + b) / 2 for a, b in zip(dark, light)]), (.72, light))).bump(g, .25, .002).bump(f, .2, .0006); m.set(Roughness=rough, Coat_Weight=coat, Coat_Roughness=.12); return m.m
def urushi(name, rgb, rough=.10):
    m = Mat(name); m.set(Base_Color=tuple(U.srgb(x) for x in rgb) + (1,), Roughness=rough, Coat_Weight=1., Coat_Roughness=.03, Specular_IOR_Level=.6); m.bump(m.noise(30, 2), .02, .0008); return m.m
def gold(name="Makie"): m = Mat(name); m.set(Base_Color=(.86, .52, .16, 1), Metallic=1., Roughness=.24); m.bump(m.noise(300, 2), .15, .0004); return m.m
def cloth(name, rgb, lo):
    m = Mat(name); k = []
    for ax in (0, 2):
        w = m.n("TexWave", bands_direction="XZ"[ax // 2] if False else ("X" if ax == 0 else "Z")); w.inputs["Scale"].default_value = 260; w.inputs["Distortion"].default_value = .6; m.link(m.co, w.inputs[0]); k.append(w.outputs[1])
    mx = m.n("Math", operation="MULTIPLY"); m.link(k[0], mx.inputs[0]); m.link(k[1], mx.inputs[1]); g = m.noise(14, 5)
    m.color(m.ramp(g, (.3, lo), (.75, rgb))).bump(mx.outputs[0], .5, .0006).bump(g, .3, .004); m.set(Roughness=.92, Sheen_Weight=.08); return m.m
def emit(name, rgb, k, alpha=1.):
    m = Mat(name); e = m.n("Emission"); e.inputs[0].default_value = tuple(U.srgb(x) for x in rgb) + (1,); e.inputs[1].default_value = k; m.link(e.outputs[0], m.nt.nodes["Material Output"].inputs[0]); m.e = e; return m.m, e

def revolve(prof, seg=96, axis="y"):
    """(半径, 高さ) の列を回した立体です。"""
    v = [(r * math.cos(2 * math.pi * k / seg), y, r * math.sin(2 * math.pi * k / seg)) for r, y in prof for k in range(seg)]
    if axis == "x": v = [(y, x, z) for x, y, z in v]
    t = []
    for i in range(len(prof) - 1):
        for k in range(seg): a, b, c, d = i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k; t += [(a, b, c), (a, c, d)]
    return v, t
def smooth_prof(pts, n=6): return catmull(pts, n, closed=False)
def box(c, h, bev=.002, seg=2): return rounded_box(c, h, bev, seg)
def grid(name, fn, nu, nv, mat, w):
    v = np.array([fn(i / (nu - 1), j / (nv - 1)) for j in range(nv) for i in range(nu)], np.float32); a = np.array([j * nu + i for j in range(nv - 1) for i in range(nu - 1)])
    return w.mesh_thing(U.make_mesh(name, v, np.concatenate([np.stack([a, a + nu, a + nu + 1], 1), np.stack([a, a + nu + 1, a + 1], 1)]), smooth=True), mat)


class Live:
    def __init__(s, w=None, h=None):
        s.w = World(main=False); s.w.sc.view_settings.view_transform = "AgX"; s.w.sc.view_settings.look = "AgX - Medium High Contrast"
        c = s.w.sc.cycles; c.max_bounces = 5; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.transmission_bounces = 4; c.sample_clamp_indirect = 6; s.spp = 8
        s.w.sky_mix.inputs[7].default_value = (0, 0, 0, 1); s.sets, s.now, s.lights = {}, None, []
    # --- 舞台の切り替え ---
    def use(s, name, build):
        """カットの組を 1 度だけ作り、ほかの組を隠します。"""
        if s.now == name: return s.sets[name]
        for o in s.w.coll.all_objects: o.hide_render = True
        if name not in s.sets:
            old = set(s.w.coll.all_objects); d = {}; build(d); s.sets[name] = d; d["_objs"] = [(o, o.hide_render) for o in s.w.coll.all_objects if o not in old]
        for o, h in s.sets[name]["_objs"]: o.hide_render = False
        s.w.cam.hide_render = False; s.now = name; s.w.sc.render.film_transparent = name == "doors"; s.w.sc.render.image_settings.color_mode = "RGBA" if name == "doors" else "RGB"
        s.w.sun.data.energy = 0; s.w.ambient((1, 1, 1), 0); s.w.sc.view_settings.exposure = 0; return s.sets[name]
    def area(s, pos, at, size, k, rgb=(1, 1, 1), shape=None):
        l = bpy.data.lights.new("a", "AREA"); l.energy = k; l.color = rgb; l.size = size
        if shape: l.shape = "RECTANGLE"; l.size_y = shape
        o = bpy.data.objects.new("a", l); s.w.coll.objects.link(o); s.aim(o, pos, at); return o
    def aim(s, o, pos, at):
        p, q = U.U2B @ V(pos), U.U2B @ V(at); o.matrix_world = Matrix.Translation(p) @ (q - p).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    def point(s, pos, k, rgb, r=.04):
        l = bpy.data.lights.new("p", "POINT"); l.energy = k; l.color = rgb; l.shadow_soft_size = r; o = bpy.data.objects.new("p", l); s.w.coll.objects.link(o); o.location = U.U2B @ V(pos); return o
    def add(s, name, parts, mat, smooth=True):
        t = s.w.mesh_thing(solid(name, parts, smooth), mat); t.put((0, 0, 0)); return t
    def move(s, t, pos, rot=None, k=1.):
        t.root.matrix_basis = U.U2B @ Matrix.LocRotScale(V(pos), rot or Quaternion(), V((k, k, k) if isinstance(k, (int, float)) else k))

    # --- 器 ---
    def build_bowl(s, d, full):
        w = s.w; tab = wood("Table", (.055, .032, .026), (.21, .12, .075), 5, .34, 0, .35)
        s.add("table", [box((0, -.02, 0), (1.2, .02, .6), .002)], tab)
        out = smooth_prof([(.0005, .006), (.022, .006), (.0245, .001), (.027, 0), (.0285, .003), (.029, .008), (.045, .016), (.058, .034), (.0635, .058), (.0642, .068)], 8)
        inn = smooth_prof([(.0642, .068), (.0634, .0692), (.0622, .068), (.0605, .056), (.054, .034), (.040, .0185), (.020, .0128), (.0005, .012)], 8)
        s.add("bowl", [revolve(out)], urushi("Kuro", (.018, .014, .016))); s.add("bowl_in", [revolve(inn)], urushi("Shu", (.62, .075, .035), .16))
        s.add("rim", [revolve([(.0644 + .0006 * math.cos(a), .0683 + .0008 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9)])], gold())
        # 箸と箸置き
        ch = urushi("Hashi", (.30, .03, .025), .18)
        for i in (0, 1): s.add("hashi", [lathe_tube([(-.115 + .001 * i, .0125, -.098 - .009 * i), (-.05, .0125, -.099 - .0086 * i), (.10, .0108 - .004, -.101 - .007 * i)], [.0032, .0030, .0011], 12)], ch)
        s.add("rest", [box((-.075, .0045, -.103), (.009, .0046, .017), .003, 3)], Mat("Yakimono").set(Base_Color=(.35, .42, .40, 1), Roughness=.3).m)
        # 奥の障子の明かり
        lit, _ = emit("FarPaper", (1, .72, .42) if full else (.62, .70, .86), 1.1 if full else .5)
        for x in range(-3, 4): s.add("far", [box((x * .30, .42, 1.5), (.143, .34, .002), .001)], lit)
        s.area((-.55, .55, .45), (0, .02, 0), .22, 9 if full else 5.5, (1, .80, .56) if full else (.80, .87, 1)); s.area((.5, .35, .5), (0, .04, 0), .5, 2.2 if full else .8, (1, .72, .45) if full else (.6, .7, 1)); s.area((-.1, .5, -.7), (0, .03, 0), .5, 1.6 if full else .35, (1, .9, .8))
        rice = Mat("Rice"); rice.set(Base_Color=(.86, .83, .75, 1), Roughness=.28, Subsurface_Weight=.35, Subsurface_Scale=.003, Subsurface_Radius=(1, .8, .6), Coat_Weight=.4, Coat_Roughness=.15); d["rice"] = rice.m
        r = rnd(5); gv, gt = revolve([(max(1e-5, .00125 * math.sin(a) ** .8), -.0031 * math.cos(a)) for a in np.linspace(0, math.pi, 8)], 8); gv = np.array(gv, np.float32); gt = np.array(gt)
        if not full: d["grain"] = s.w.mesh_thing(U.make_mesh("grain", gv, gt, smooth=True), rice.m); return
        vs, ts, n = [], [], 0; pts = []
        for i in range(5200):  # 山盛りの面に、米粒を並べます
            rr = .0605 * math.sqrt(r.random()); a = r.uniform(0, 6.2832); y = .060 + .036 * (1 - (rr / .0605) ** 2.4) + r.uniform(-.0024, .0012) + .0022 * math.sin(rr * 260 + a * 3) * math.cos(a * 2)
            nrm = V((math.cos(a) * rr * 14, 1, math.sin(a) * rr * 14)).normalized(); tan = nrm.cross(V((r.uniform(-1, 1), r.uniform(-.25, .25), r.uniform(-1, 1)))).normalized(); tan = (tan + nrm * r.uniform(-.35, .35)).normalized()
            m = np.array(V((0, 1, 0)).rotation_difference(tan).to_matrix(), np.float32); vs.append(gv @ m.T * r.uniform(.88, 1.1) + np.array((math.cos(a) * rr, y, math.sin(a) * rr), np.float32)); ts.append(gt + n); n += len(gv)
        s.w.mesh_thing(U.make_mesh("rice", np.concatenate(vs), np.concatenate(ts), smooth=True), rice.m).put((0, 0, 0)); s.add("core", [revolve(smooth_prof([(.0605, .056), (.055, .066), (.035, .084), (.0005, .0935)], 6))], rice.m)
        pm = Mat("Petal").set(Base_Color=(.93, .50, .58, 1), Roughness=.6, Subsurface_Weight=.4, Subsurface_Scale=.004).m
        fn = lambda u, v: ((u - .5) * .019 * math.sin(math.pi * min(1, .12 + v * .95)) ** .7, .0045 * (4 * (u - .5) ** 2) + .003 * (v - .5) ** 2 * 4, (v - .5) * .021 - (.0025 * (1 - abs(u - .5) * 6) if v > .97 and abs(u - .5) < .16 else 0))
        d["petal"] = [grid("petal", fn, 13, 13, pm, s.w) for _ in range(7)]
    def bowl(s, b, t):
        d = s.use("bowl", lambda d: s.build_bowl(d, False)); w = s.w; k = smooth(t / 6)
        w.look(vec(.05 - .03 * k, .245 - .02 * k, -.30 + .045 * k), vec(.004, .030, .0), 27, fstop=3.2, focus=vec(0, .035, -.015))
        h = 4.; g = d["grain"]; f = (t - h) * S  # 4 拍目に、1 粒が落ちて跳ねます
        y0 = .0142
        if f < 0: y = y0 + .5 * 9.8 * .10 * f * f * 10 ; y = y0 + 4.9 * f * f * .55
        else:
            y = y0; tt_, a_ = f, .010
            for dur in (.13, .08, .05):
                if tt_ < dur: y = y0 + a_ * 4 * (tt_ / dur) * (1 - tt_ / dur); break
                tt_ -= dur; a_ *= .35
        sl = .009 * out_cubic(max(0, f) / .5); s.move(g, (sl - .003, y, -.004 - sl * .5), euler(80 + 300 * min(f, 0) + 60 * out_cubic(max(0, f) / .4), 40 + 90 * out_cubic(max(0, f) / .5), 0), 1.25)
    def feast(s, b, t):
        d = s.use("feast", lambda d: s.build_bowl(d, True)); w = s.w; k = smooth(t / 7)
        w.look(vec(-.10 + .07 * k, .215 - .035 * k, -.34 + .05 * k), vec(0, .062, 0), 27, fstop=2.8, focus=vec(0, .082, -.03))
        for i, p in enumerate(d["petal"]):
            r = rnd(i + 3); land = (3.2, 5.4, 4.6, 6.4, 5.9, 3.9, 7.4)[i]; e = ((.006, .0965, -.016), (.105, .002, -.05), (-.085, .002, .03), (-.13, .002, -.07), (.07, .002, .11), (.16, .002, .04), (.03, .002, -.13))[i]
            q = (land - t) * S; fl = max(0, q); sw = math.sin(fl * 3.2 + i); s.move(p, vec(*e) + vec(.028 * sw * smooth(fl), .115 * fl, .014 * math.cos(fl * 2.3 + i) * smooth(fl) + .02 * fl), euler(8 + 46 * sw * smooth(fl * 2), r.uniform(0, 360) + 80 * fl, 30 * math.cos(fl * 3 + i) * smooth(fl * 2)), .95 if i == 0 else 1.05)

    # --- 絵馬の掛け所 ---
    def build_ema(s, d):
        w = s.w; beam = wood("Beam", (.10, .055, .035), (.34, .20, .12), 4, .6); red = Mat("Himo").set(Base_Color=(.52, .03, .02, 1), Roughness=.8).m; cord = lathe_tube
        d["ema"] = []; f = list(P.ORDER); rr = rnd(2); rr.shuffle(f)
        for row, (y, z) in enumerate(((1.62, .0), (1.36, .035), (1.10, .0), (1.50, .75), (1.22, .75))):
            s.add("beam", [box((0, y + .015, z), (2.2, .012, .014), .003)], beam)
            for i in range(13 if row < 3 else 9):
                x = (i - 6) * .185 + (.09 if row % 2 else 0) + rr.uniform(-.012, .012); x = x if row < 3 else (i - 4) * .30; pl = Plaque(w, f[(i * 5 + row * 4) % 13]); pl.stick.hide()
                c = s.w.mesh_thing(solid("himo", [cord([(-.022, -.055, 0), (-.012, -.02, .001), (0, 0, 0), (.012, -.02, .001), (.022, -.055, 0)], [.0016] * 5, 8), cord([(0, .004, .018), (0, .006, 0), (0, .004, -.018)], [.0016] * 3, 8)]), red); d["ema"].append((pl, c, vec(x, y, z - .02), rr.uniform(0, 6), rr.uniform(.8, 1.2), rr.uniform(-9, 9)))
        r = rnd(8)
        for i in range(26):
            m, _ = emit("bokeh", (1, .62 + r.random() * .15, .28), r.uniform(5, 14)); o = s.add("lamp", [revolve([(1e-4, -.03), (.022, -.018), (.026, 0), (.022, .018), (1e-4, .03)], 16)], m); s.move(o, (r.uniform(-2.6, 2.6), r.uniform(.5, 2.5), r.uniform(2.6, 5)), None, r.uniform(.6, 1.5))
        s.area((-1.0, 2.2, -1.1), (0, 1.3, 0), .5, 38, (1, .78, .52)); s.area((1.2, 1.6, .9), (0, 1.3, 0), .4, 26, (1, .55, .28)); s.area((.3, .4, -1.3), (0, 1.3, 0), .8, 5, (.5, .62, 1))
    def emakake(s, b, t):
        d = s.use("ema", s.build_ema); w = s.w; k = t / 4; gust = 5 + 9 * math.exp(-((t - 1.6) / .8) ** 2)
        for pl, c, p, ph, sp, yw in d["ema"]:
            a = gust * (.55 + math.sin(t * S * 3.4 * sp + ph + p.x * 1.5)) * .8; q = yaw(yw * (1 + .3 * math.sin(t + ph))) @ Quaternion((1, 0, 0), math.radians(-a)) @ rot2(2.2 * math.sin(t * S * 2.6 + ph)); s.move(c, p, q); sz = .155; bp = p + q @ vec(0, -.05 - .84 * sz, 0)
            pl.board.put(bp, q, sz); pl.pic.put(bp + q @ V((0, .33 * sz, -.075 * sz)), q, (pl.wh[0] * sz, pl.wh[1] * sz, sz)); pl.stick.hide(); pl.pic.emit.inputs[1].default_value = .75
        w.look(vec(-.42 + .34 * k, 1.27, -.74), vec(-.10 + .28 * k, 1.36, 0), 34, 0, fstop=1.8, focus=vec(-.05 + .28 * k, 1.36, -.01))

    # --- 障子と影 ---
    def sil(s, name, pts, z, n=8, mat=None):
        """横顔などの、厚みの無い影の形です。点は cm で書きます。"""
        c = catmull(pts, n) if n else pts; v, t = tri2d([(x / 100, y / 100) for x, y in c]); me = U.make_mesh(name, np.array([(x, y, 0) for x, y in v], np.float32), np.array(t)); th = s.w.mesh_thing(me, mat or s.black); th.z = z; return th
    def shoji_panel(s, d, wood_m, paper_m, x, y0=0., W=.90, H=1.85, z=0., koshi=.34):
        """障子 1 枚です。紙は奥、桟は手前にあります。"""
        fr = .032; parts = [box((-W / 2 + fr / 2, H / 2, 0), (fr / 2, H / 2, .015)), box((W / 2 - fr / 2, H / 2, 0), (fr / 2, H / 2, .015)), box((0, H - fr / 2, 0), (W / 2, fr / 2, .015)), box((0, fr / 2, 0), (W / 2, fr / 2, .015)), box((0, koshi, 0), (W / 2, .02, .014)), box((0, koshi / 2, .004), (W / 2 - .02, koshi / 2, .004))]
        for i in range(1, 4): parts.append(box((-W / 2 + W * i / 4, (H + koshi) / 2, -.002), (.0045, (H - koshi) / 2, .007), .001))
        for i in range(1, 7): parts.append(box((0, koshi + (H - koshi) * i / 7, -.001), (W / 2, .0045, .006), .001))
        f = s.w.mesh_thing(solid("shoji", parts, False), wood_m); p = s.w.mesh_thing(solid("washi", [box((0, (H + koshi) / 2, .010), (W / 2 - .01, (H - koshi) / 2, .0002), .0001, 1)], False), paper_m); t = (f, p)
        for o in t: s.move(o, (x, y0, z))
        return t
    def washi_mat(s):
        m = Mat("Washi"); tr = m.n("BsdfTranslucent"); df = m.n("BsdfDiffuse"); mx = m.n("MixShader"); mx.inputs[0].default_value = .22; g = m.noise(7, 4, (1, 1, 1), .3); f = m.noise(120, 2, (1, .10, 1), .8); ad = m.n("Math", operation="ADD"); m.link(g, ad.inputs[0]); m.link(f, ad.inputs[1]); av = m.n('Math', operation='MULTIPLY'); av.inputs[1].default_value = .5; m.link(ad.outputs[0], av.inputs[0]); ad = av
        c = m.ramp(ad.outputs[0], (.35, (.86, .83, .76)), (1.5 / 2, (.97, .95, .90)))
        for x in (tr, df): m.link(c, x.inputs[0])
        m.link(tr.outputs[0], mx.inputs[1]); m.link(df.outputs[0], mx.inputs[2]); m.link(mx.outputs[0], m.nt.nodes["Material Output"].inputs[0]); return m.m
    def build_shoji(s, d):
        s.black = flat("Kage", (0, 0, 0), 1, 0, 0); wd = wood("Kumiko", (.09, .05, .03), (.25, .15, .09), 5, .55, 1); pa = s.washi_mat()
        for i in range(-2, 3): s.shoji_panel(d, wd, pa, i * .885, z=.03 * (i % 2))
        # 畳
        m = Mat("Tatami"); wv = m.n("TexWave", bands_direction="X"); wv.inputs["Scale"].default_value = 60; m.link(m.co, wv.inputs[0]); m.color(m.ramp(m.noise(8, 5, (1, 1, 12)), (.3, (.38, .34, .18)), (.7, (.60, .54, .32)))).bump(wv.outputs[1], .6, .002); m.set(Roughness=.7); s.add("tatami", [box((0, -.02, -1.5), (3, .02, 1.6))], m.m)
        for x in (-1.32, .45, 2.2): s.add("heri", [box((x, .001, -1.5), (.03, .001, 1.6), .0005, 1)], cloth("Heri", (.05, .10, .10), (.02, .04, .05)))
        d["key"] = s.point((0, 1.25, 1.5), 60, (1, .55, .25), .035); d["fill"] = s.area((0, 1.6, 2.6), (0, 1.1, 0), 2.6, 30, (1, .45, .2)); d["front"] = s.area((-1.2, 1.9, -2.2), (0, .8, 0), 1., 3, (.35, .45, 1))
        # 体験する人の影です。原点は首の付け根です
        z = .16
        d["torso"] = s.sil("torso", [(-4.4, 3), (-6.2, -3), (-13, -9), (-19, -15), (-22, -28), (-24, -44), (-29, -62), (-30, -80), (30, -80), (27, -66), (17, -52), (13, -36), (12.5, -22), (9, -11), (5.5, -5), (4.2, 1), (2, 5)], z)
        d["head"] = s.sil("head", [(-4.6, -2), (-5.6, 3), (-8.2, 6.5), (-10.6, 11.5), (-11, 16.5), (-8.6, 21.5), (-3, 24.6), (3, 24.2), (7.6, 21.8), (9.3, 18.6), (9.3, 14.5), (8.9, 12.6), (10.8, 10.4), (12.6, 9.0), (12.0, 8.2), (10.0, 7.9), (10.7, 7.4), (10.8, 6.8), (9.6, 6.45), (6.4, 6.3), (3.2, 5.6), (2.2, 2), (3.6, -2)], z, 10)
        d["bun"] = s.sil("bun", [(-7, 24), (-10.5, 25.4), (-12.6, 22.8), (-11.8, 19.6), (-8, 19)], z)
        d["jaw"] = s.sil("jaw", [(-1.5, 7.4), (3, 7.6), (6.6, 6.7), (9.3, 6.1), (10.0, 5.5), (9.7, 4.7), (8.8, 4.0), (9.2, 3.0), (8.9, 1.7), (7.4, .7), (4.6, .6), (1.4, 1.6), (-1.2, 3.6)], z, 10)
        d["hmd"] = s.sil("hmd", [(6.2, 10.2), (5.8, 14), (6.0, 18.0), (7.4, 18.9), (15.6, 18.6), (17.8, 17.4), (18.2, 14.2), (17.6, 11.0), (15.8, 9.9), (11, 9.7)], z - .004, 3)
        d["strap"] = s.sil("strap", [(7, 14.2), (7, 17.0), (0, 18.0), (-7, 17.0), (-12.0, 15.4), (-12.2, 12.8), (-7, 14.4), (0, 15.4)], z - .004, 4)
        d["strap2"] = s.sil("strap2", [(8.6, 19), (4, 25.0), (-2, 26.0), (-8.6, 23.0), (-12.2, 15.6), (-10.8, 15.4), (-8, 21.5), (-2, 24.6), (3.4, 23.6), (7, 19)], z - .004, 4)
        d["upper"] = s.sil("upper", [(-5.4, 1), (0, 5.6), (5.6, 1), (4.2, -27), (0, -31), (-4.2, -27)], z - .02); d["fore"] = s.sil("fore", [(-4.4, 1), (0, 4.6), (4.4, 1), (2.7, -22), (0, -24), (-2.7, -22)], z - .02)
        d["hand"] = s.sil("hand", [(-4.8, -2.6), (-5.0, 1.2), (-4.2, 3.0), (-2.4, 2.7), (-1.3, 3.5), (.4, 2.9), (1.6, 3.4), (3.2, 2.4), (4.6, 2.6), (5.2, .6), (4.4, -1.6), (3.6, -4.4), (0, -5.6), (-3.2, -4.8)], z - .02, 6)
        d["tool"] = s.sil("tool", [(-20.4, 0), (-20.0, .95), (-18.6, 1.25), (-17.2, .95), (-16.4, .5), (-14, .45), (-13.6, 1.1), (-6.4, 1.1), (-6, 1.4), (2, 1.5), (8.6, 1.1), (9.4, .5), (9.4, -.5), (8.6, -1.1), (2, -1.5), (-6, -1.4), (-6.4, -1.1), (-13.6, -1.1), (-14, -.45), (-16.4, -.5), (-17.2, -.95), (-18.6, -1.25), (-20.0, -.95)], z - .015, 4)
        # 竹の葉の影
        r = rnd(12); vs, ts = [], []
        for i in range(70):
            a = math.radians(r.uniform(-120, -20) if i % 2 else r.uniform(200, 300)); L = r.uniform(.10, .19); c = V((r.uniform(-.45, .45), r.uniform(-.35, .35), r.uniform(-.1, .1))); u = V((math.cos(a), math.sin(a), 0)); p = V((-u.y, u.x, 0)) * L * .075; n = len(vs); vs += [tuple(c), tuple(c + u * L * .35 + p), tuple(c + u * L), tuple(c + u * L * .35 - p)]; ts += [(n, n + 1, n + 2), (n, n + 2, n + 3)]
        for i in range(5): v, t = lathe_tube([(-.6 + i * .2, .7, 0), (-.1 + i * .06, .1, 0), (.35 - i * .1, -.5, 0)], [.004, .003, .001], 6); n = len(vs); vs += v; ts += [tuple(x + n for x in q) for q in t]
        me = U.make_mesh("bamboo", np.array(vs, np.float32), np.array(ts)); d["bamboo"] = [s.w.mesh_thing(me if i == 0 else me.copy(), s.black) for i in range(2)]
        d["food"] = {f: Food(s.w, f) for f in P.ORDER}
        for f in d["food"].values():
            for o in f.t.objs:
                if o.type == "MESH":
                    for sl in o.material_slots: sl.link = "OBJECT"; sl.material = s.black
    PERSON = ("torso", "head", "bun", "jaw", "hmd", "strap", "strap2", "upper", "fore", "hand", "tool")
    def shoji(s, t, person=True, rgb=(1, .50, .20), k=60):
        d = s.use("shoji", s.build_shoji)
        for f in d["food"].values(): f.hide()
        for n in s.PERSON: d[n].show(person)
        d["key"].data.color = rgb; d["key"].data.energy = k * .62; d["fill"].data.color = rgb; d["fill"].data.energy = k * .22; d["key"].location = U.U2B @ vec(.12, 1.22, .95)
        for i, x in enumerate(d["bamboo"]): x.show(person); s.move(x, (-.98 + 1.98 * i, 1.62 - .1 * i, .42), rot2(4 * math.sin(t * .9 + i * 2)) @ yaw(180 * i), 1.); 
        return d
    def person(s, d, base, nod, jaw, hand=None, tilt=0., k=1.):
        """nod は頭の傾き（度、下向きが負）、hand は道具を握る手の位置と、道具の傾きです。"""
        base = vec(*base); s.move(d["torso"], base + vec(0, 0, .16), None, k); q = rot2(nod)
        for n in ("head", "bun", "hmd", "strap", "strap2"): s.move(d[n], base + vec(0, 0, d[n].z), q, k)
        pv = vec(-.005, .080, 0); s.move(d["jaw"], base + q @ (pv * k) - (q @ rot2(-jaw)) @ (pv * k) + vec(0, 0, .16), q @ rot2(-jaw), k)
        if hand is None:
            for n in ("upper", "fore", "hand", "tool"): d[n].hide()
            return
        (hx, hy), a = hand; sh = base + vec(-.03, -.155, 0) * k; hp = vec(hx, hy, 0); L1, L2 = .27 * k, .235 * k; dv = hp - sh; dv.z = 0; D = min(dv.length, L1 + L2 - .003); th = math.atan2(dv.y, dv.x); c = clamp((L1 ** 2 + D ** 2 - L2 ** 2) / (2 * L1 * D), -1, 1); e1 = th - math.acos(c); el = sh + vec(math.cos(e1), math.sin(e1), 0) * L1; e2 = math.atan2(hp.y - el.y, hp.x - el.x)
        s.move(d["upper"], sh + vec(0, 0, .14), rot2(math.degrees(e1) + 90), k); s.move(d["fore"], el + vec(0, 0, .14), rot2(math.degrees(e2) + 90), k); s.move(d["hand"], hp + vec(0, 0, .14), rot2(a), k); s.move(d["tool"], hp + vec(0, 0, .145), rot2(a), k)
    def mouth_at(s, base, nod, k=1.): return vec(*base) + rot2(nod) @ (vec(.098, .0635, 0) * k)
    def wake(s, b, t):
        g = in_out((t - 2.2) / 2.2); d = s.shoji(t * S, True, tuple(lerp(x, y, g) for x, y in zip((.42, .52, .9), (1, .46, .16))), lerp(16, 74, g)); s.person(d, (-.06, 1.06 + .012 * g, 0), lerp(-30, 5, out_back((t - 2.2) / 2.2, .8)), 0, None, k=1.12)
        s.w.look(vec(.05, 1.12, -2.55 + .10 * t), vec(.0, 1.13, 0), 34 - 1.2 * t)
    DAY, NIGHT = (1, .46, .16), (.34, .46, .95)
    def sip(s, b, t, rgb=DAY, k_=74):
        base, nod, k = (-.13, 1.03, 0), 4, 1.12; d = s.shoji(t * S, True, rgb, k_); m = s.mouth_at(base, nod, k); g = in_out(t / 1.7); shut = smooth((t - 1.75) / .25)
        tip = m + vec(lerp(.20, -.035, g), lerp(-.10, 0, g), 0); a = lerp(-24, -7, g); h = tip + rot2(a) @ (vec(.204, 0, 0) * k); s.person(d, base, nod + 2 * math.sin(math.pi * clamp((t - 1.7) / .8)), lerp(2, 24, smooth(t / 1.1)) * (1 - .78 * shut), ((h.x, h.y), a), k=k)
        s.w.look(vec(.03, 1.13, -1.62 + .07 * t), vec(.02, 1.12, 0), 28)
    def again(s, b, t):
        """夜の障子です。うつむいた頭が上がり、もう一度、口に入れます。"""
        base, k = (-.13, 1.03, 0), 1.12; up = smooth(t / .8); nod = lerp(-14, 4, up); g = in_out((t - .45) / 1.45); shut = smooth((t - 1.95) / .25); w = smooth((t - 1.4) / 1.); d = s.shoji(t * S, True, tuple(lerp(x, y, w) for x, y in zip(s.NIGHT, s.DAY)), lerp(26, 70, w)); m = s.mouth_at(base, nod, k)
        tip = m + vec(lerp(.24, -.035, g), lerp(-.24, 0, g), 0); a = lerp(-44, -7, g); h = tip + rot2(a) @ (vec(.204, 0, 0) * k); s.person(d, base, nod, lerp(2, 24, smooth((t - .4) / 1.)) * (1 - .78 * shut), ((h.x, h.y), a), k=k); s.w.look(vec(.03, 1.13, -1.75 + .06 * t), vec(.02, 1.12, 0), 28)
    def yank(s, t, foods, power):
        """抜くと、口から食べ物が飛び出します。foods は (名前, 角度, 大きさ, 遅れ, 向き) の列です。"""
        base, nod, k = (-.30, 1.03, 0), 4, 1.12; g = out_expo((t - .04) / .5); fl = math.exp(-t * 2.2) * power; d = s.shoji(t * S, True, (1, .46 + .2 * fl, .16 + .2 * fl), 74 + 90 * fl); nod += 6 * g; m = s.mouth_at(base, nod, k)
        tip = m + vec(lerp(-.035, .22, g), lerp(0, -.20, g), 0); a = lerp(-7, -46, g); h = tip + rot2(a) @ (vec(.204, 0, 0) * k); s.person(d, base, nod, lerp(6, 27, out_expo(t / .25)), ((h.x, h.y), a), k=k)
        for f, an, sz, dl, yw in foods:
            q = t - .05 - dl
            if q > 0: e = out_cubic(q / 1.5); an = math.radians(an); p = m + vec(math.cos(an), math.sin(an), 0) * (.60 * e + .06 * q) - vec(0, .05 * q * q, 0); d["food"][f].put(p + vec(0, 0, .22), lerp(.03, sz, out_cubic(q / .7)), euler(8, yw + 40 * q, 16 * q))
        sh = .012 * power * math.exp(-t * 5); s.w.look(vec(.03 + sh * math.sin(t * 60), 1.13 + sh * math.cos(t * 71), -2.05), vec(.10, 1.13, 0), 32)
    def hold(s, b, t, zoom=0.):
        """くわえて、確かめています。"""
        base, nod, k = (-.13, 1.03, 0), 4, 1.12; d = s.shoji(t * S, True, s.DAY, 74); nod += 3 * math.sin(t * 2.4); m = s.mouth_at(base, nod, k); tip = m + vec(-.035, 0, 0); a = -7 + 1.5 * math.sin(t * 2.4 + 1); h = tip + rot2(a) @ (vec(.204, 0, 0) * k); s.person(d, base, nod, 5 + 3 * math.sin(t * 5), ((h.x, h.y), a), k=k); s.w.look(vec(.03 + .03 * zoom, 1.13, -1.55 + .05 * t + .35 * zoom), vec(.02 + .05 * zoom, 1.12, 0), 28)
    def press(s, b, t): s.hold(b, t, .6)
    def press2(s, b, t): s.hold(b, t, .6)
    def pull2(s, b, t): s.yank(t, [("carrot", 30, .26, 0, 60), ("fish", 8, .34, .22, 0), ("apple", 48, .24, .44, 40)], .8)
    def early(s, b, t): s.yank(t, [("chestnut", 14, .24, 0, 60)], .45)
    def pull(s, b, t): s.yank(t, [("apple", 18, .30, 0, 40)], 1.)
    def shade(s, t, foods, rgb, size, y=1.10):
        d = s.shoji(t, False, rgb, 95); d["key"].location = U.U2B @ vec(.0, y, 1.2)
        for i, f in enumerate(foods):
            q = t - .12 * i; e = out_back(q / .5, 1.3) if q > 0 else 0; x = (0,) if len(foods) == 1 else (-.55, 0, .55); d["food"][f].put((x[i] - .10 + .22 * q, y + .02 * math.sin(q * 6), .30), max(1e-4, size * e), euler(6, dict(fish=-10, cow=80).get(f, 40) + 26 * q, 10 - 16 * q))
        s.w.look(vec(0, y, -2.0 + .10 * t), vec(0, y, 0), 28)
    def shade_fish(s, b, t): s.shade(t, ["fish"], (.18, .55, 1), .46)
    def shade_pumpkin(s, b, t): s.shade(t, ["pumpkin"], (1, .62, .18), .40)
    def shade_cow(s, b, t): s.shade(t, ["cow"], (.46, .95, .30), .48)
    # --- 開く障子（透ける背景つき） ---
    def build_doors(s, d):
        wd = wood("Kumiko2", (.09, .05, .03), (.27, .16, .10), 5, .5, 1); pa = s.washi_mat(); d["p"] = [s.shoji_panel(d, wd, pa, x, z=z) for x, z in ((-1.33, .035), (-.4475, 0), (.4475, 0), (1.33, .035))]; s.area((0, 1.5, 2.2), (0, 1.1, 0), 3, 190, (1, .80, .50)); s.area((-.8, 1.9, -2.2), (0, 1, 0), 1.2, 26, (1, .8, .62))
    def doors(s, b, t):
        d = s.use("doors", s.build_doors); g = in_out((t - .12) / 1.6)
        for (f, p), x, z in zip(d["p"], (-1.33, -.4475, .4475, 1.33), (.035, 0, 0, .035)):
            for o in (f, p): s.move(o, (x + (.99 * g * (1 if x > 0 else -1) if abs(x) < 1 else .02 * g * x), 0, z))
        s.w.look(vec(0, 1.12, -2.0 + 1.2 * smooth(t / 2.) ** 2), vec(0, 1.12, 0), 32)

    # --- 道具 ---
    def build_device(s, d):
        w = s.w; c = cloth("Fukusa", (.07, .10, .27), (.02, .03, .11))
        def fold(u, v): x, z = (u - .5) * .9, (v - .5) * .6; return (x, .004 * math.sin(x * 23 + z * 9) * math.sin(z * 17 - x * 5) + .0022 * math.sin(x * 61 + z * 30) - .006, z)
        grid("fukusa", fold, 160, 110, c, w).put((0, 0, 0)); s.add("tray", [box((0, -.045, 0), (.60, .012, .40), .004)], urushi("Bon", (.02, .015, .017)))
        d["g"] = []; add = lambda n, parts, m: d["g"].append(s.add(n, parts, m)); ur, au = urushi("Nuri", (.42, .035, .022), .12), gold()
        add("grip", [revolve(smooth_prof([(.0005, .098), (.006, .097), (.0105, .092), (.0118, .078), (.0125, .045), (.0145, .010), (.0140, -.018), (.0118, -.032), (.0115, -.036)], 8), 64, "x")], ur)
        for x, r in ((-.036, .0124), (-.030, .0126), (.086, .0122)): add("ring", [revolve([(r - .0006 + .0012 * math.cos(a), x + .0014 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 13)], 64, "x")], au)
        # 蒔絵の青海波
        P_ = []
        for i in range(5):
            for j in range(-3, 4):
                for rr in (.0052, .0035, .0018):
                    pts = []
                    for a in np.linspace(0, math.pi, 12):
                        x = -.012 + i * .0104 + (.0052 if j % 2 else 0) + rr * math.cos(a); th = (j * .0045 + rr * math.sin(a)) / .0140; R = np.interp(x, [-.032, -.018, .010, .045], [.0118, .0140, .0145, .0125]) + .00012; pts.append((x, R * math.cos(th + .75), -R * math.sin(th + .75)))
                    P_.append(lathe_tube(pts, [.00022] * 12, 6))
        add("seigaiha", P_, au)
        gl = Mat("Glass"); tr = gl.n("BsdfTransparent"); gs = gl.n("BsdfGlossy"); gs.inputs["Roughness"].default_value = .04; mx = gl.n("MixShader"); lw = gl.n("LayerWeight"); lw.inputs[0].default_value = .16; gl.link(lw.outputs[1], mx.inputs[0]); gl.link(tr.outputs[0], mx.inputs[1]); gl.link(gs.outputs[0], mx.inputs[2]); gl.link(mx.outputs[0], gl.nt.nodes["Material Output"].inputs[0]); tr.inputs[0].default_value = (.93, .96, .97, 1)
        add("barrel", [revolve([(.0102, -.036), (.0102, -.096), (.0096, -.100), (.0045, -.104), (.0036, -.114)], 64, "x")], gl.m); milk = Mat("Milk").set(Base_Color=(.93, .90, .84, 1), Roughness=.35).m; d["milk"] = s.add("milk", [revolve([(.0005, 0), (.0092, 0), (.0092, -1), (.0005, -1)], 48, "x")], milk); d["g"].append(d["milk"])
        d["piston"] = s.add("piston", [revolve([(.0005, .004), (.0094, .004), (.0096, 0), (.0094, -.004), (.0005, -.004)], 48, "x"), revolve([(.0016, .06), (.0016, 0)], 16, "x")], Mat("Gomu").set(Base_Color=(.03, .03, .035, 1), Roughness=.5).m); d["g"].append(d["piston"])
        for x in np.linspace(-.05, -.09, 6): add("scale", [lathe_tube([(x, .01035 * math.cos(a), -.01035 * math.sin(a)) for a in np.linspace(.35, .95, 6)], [.00022] * 6, 5)], au)
        d["bulb"] = s.add("bulb", [revolve(smooth_prof([(.0040, .024), (.0046, .018), (.0066, .010), (.0092, .002), (.0098, -.005), (.0082, -.0115), (.0045, -.0152), (.0020, -.0161), (.00002, -.0162)], 8), 72, "x")], s.silicone()); d["g"].append(d["bulb"])
        s.add("okidai", [box((.045, .003, 0), (.006, .010, .020), .003, 3), box((-.055, .001, 0), (.006, .009, .018), .003, 3)], wood("Dai", (.20, .11, .06), (.42, .26, .15), 20, .4))
        s.area((-.35, .30, .30), (0, 0, 0), .16, 3.2, (1, .84, .64), .5); d["sweep"] = s.area((0, .35, .1), (0, 0, 0), .05, 3.2, (1, .95, .88), .55); s.area((.4, .2, -.3), (0, 0, 0), .3, .5, (.55, .66, 1))
    def silicone(s): return Mat("Silicone").set(Base_Color=(.92, .90, .85, 1), Roughness=.24, Subsurface_Weight=.5, Subsurface_Scale=.0025, Subsurface_Radius=(1, .75, .6), Coat_Weight=.5, Coat_Roughness=.12).m
    def device(s, b, t):
        d = s.use("device", s.build_device); w = s.w; k = t / 5; h = vec(.0, .0235, 0); q = rot2(-3.2); br = .5 + .5 * math.sin((t - 1.7) * math.pi / 1.65) if t > .9 else 0; br = smooth(br)
        for x in d["g"]: s.move(x, h, q)
        px = lerp(-.050, -.076, br); s.move(d["piston"], h + q @ vec(px, 0, 0), q); s.move(d["milk"], h + q @ vec(px, 0, 0), q, (px + .098, 1, 1)); g = lerp(1, 1.72, br); s.move(d["bulb"], h + q @ vec(-.128 - .002 * (g - 1), 0, 0), q, (lerp(1, 1.45, br), g, g)); s.aim(d["sweep"], (-.38 + .76 * smooth(t / 3.2), .26, .16), (-.30 + .60 * smooth(t / 3.2), 0, 0))
        w.look(vec(.10 - .17 * k, .155 - .02 * k, -.235 + .02 * k), vec(lerp(.0, -.055, smooth(k)), .012, 0), 30 - 4 * k, 4 - 5 * k, fstop=3.4, focus=vec(lerp(-.02, -.12, smooth(k)), .03, -.008))

    # --- 口の中 ---
    def build_mouth(s, d):
        w = s.w; d["n"] = (120, 90)
        def flesh(name, a, b_, sc, bk):
            m = Mat(name); g = m.noise(sc, 5, (1, 1, 1), .4); vo = m.n("TexVoronoi"); vo.inputs["Scale"].default_value = sc * 3.2; m.link(m.co, vo.inputs["Vector"]); m.color(m.ramp(g, (.3, a), (.72, b_))).bump(vo.outputs[0], bk, .0005).bump(g, .35, .0012); m.set(Roughness=.30, Subsurface_Weight=.35, Subsurface_Scale=.0022, Subsurface_Radius=(1, .22, .12), Coat_Weight=.75, Coat_Roughness=.09); return m.m
        d["tm"], d["pm"] = flesh("Tongue", (.50, .10, .10), (.82, .30, .28), 330, .55), flesh("Palate", (.50, .09, .09), (.74, .22, .20), 120, .12)
        X, Z = .115, .085
        d["X"], d["Z"] = np.meshgrid(np.linspace(-X / 2, X / 2, d["n"][0]), np.linspace(-Z / 2, Z / 2, d["n"][1])); d["t"] = grid("tongue", lambda u, v: ((u - .5) * X, 0, (v - .5) * Z), *d["n"], d["tm"], w); d["p"] = grid("palate", lambda u, v: ((u - .5) * X, .03, (v - .5) * Z), *d["n"], d["pm"], w)
        tooth = Mat("Enamel").set(Base_Color=(.88, .82, .70, 1), Roughness=.18, Subsurface_Weight=.4, Subsurface_Scale=.003, Coat_Weight=.6, Coat_Roughness=.06).m
        for sg in (1, -1):
            parts = []
            for i in range(-4, 4):
                a = (i + .5) * .30; wd = .0043 if i in (-1, 0) else .0037; c = vec(.018 + .026 * math.cos(a), (.0165 + .011) if sg > 0 else -.009, .027 * math.sin(a)); bv, bt = rounded_box((0, 0, 0), (.0024, .0078, wd), .0019, 4); cs, sn = math.cos(a), math.sin(a)
                parts.append(([(c.x + p[0] * cs * (1 + .25 * sg * p[1] / .0078) - p[2] * sn, c.y + p[1], c.z + p[0] * sn + p[2] * cs) for p in bv], bt))
            t = s.add("teeth", parts, tooth); d["up" if sg > 0 else "low"] = t
        d["bulb"] = s.w.mesh_thing(solid("bulb", [revolve(smooth_prof([(.0030, .040), (.0034, .020), (.0042, .0125), (.0074, .0070), (.0098, .0005), (.0088, -.0060), (.0050, -.0092), (.0022, -.0099), (.00002, -.0100)], 9), 80, "x")]), s.silicone())
        d["stem"] = s.add("stem", [revolve([(.0034, 0), (.0034, .09)], 40, "x")], Mat("Stem").set(Base_Color=(.80, .76, .70, 1), Roughness=.2, Coat_Weight=.6).m)
        d["open"] = s.area((.105, .014, -.012), (0, .010, 0), .045, .34, (1, .80, .60), .03); d["in"] = s.area((-.02, .028, -.055), (0, .010, 0), .02, .035, (1, .55, .45)); d["back"] = s.area((-.075, .02, .03), (0, .012, 0), .03, .11, (1, .16, .10)); s.add("cave", [box((0, .01, .075), (.2, .1, .002), .001, 1)], flat("Yami", (.05, .008, .01), 1))
    def mouth(s, r, t, cam, amp=0.):
        """r は先端の膨らみ（1 が元の大きさ）です。舌と上あごは、膨らみに押されて形が変わります。"""
        d = s.use("mouth", s.build_mouth); X, Z = d["X"], d["Z"]; R = .0098 * r; c = vec(-.012, .0065 + .0052 * (r - 1), 0); rr = np.sqrt(((X - c.x) / 1.05) ** 2 + Z ** 2); hill = np.sqrt(np.maximum(0, R * R - rr * rr)); ring = np.exp(-((rr - R * 1.12) / (.0045 + .002 * r)) ** 2)
        base = .0022 * np.cos(Z * 75) - .0030 * np.exp(-(Z / .0028) ** 2) * (1 - .75 * np.exp(-(rr / (R * 1.4)) ** 4)) - 6.5 * X ** 2 - np.where(Z < 0, 5., 0) * Z ** 2 + .0006 * np.sin(X * 330 + t * 3) + .0009 * math.sin(t * 2.2); y = base + .0030 * ring * min(1.4, r - .4); low = c.y - hill - .0002; m = rr < R; y = np.where(m, np.minimum(y, low), y); y = y - .0015
        pal = .0245 - np.where(Z > 0, 5.5, -2.0) * Z ** 2 + .0009 * np.sin(X * 520 + np.abs(Z) * 160) * np.clip((X + .04) / .04, 0, 1) - .9 * np.maximum(0, X - .01) ** 2 * 6 + .002; up = c.y + hill + .0002; pal = np.where(m, np.maximum(pal, up), pal) - .0014 * ring * max(0, r - 1.6)
        for k, h in (("t", y), ("p", pal)): me = d[k].objs[0].data; me.vertices.foreach_set("co", np.stack([X, h, Z], -1).astype(np.float32).ravel()); me.update()
        d["t"].put((0, 0, 0)); d["p"].put((0, 0, 0)); d["up"].put((0, .0015, 0)); d["low"].put((0, -.0035, 0)); sq = 1 + .05 * amp; q = rot2(3); s.move(d["bulb"], c, q, (r * .5 + .5 * r * sq, r / math.sqrt(sq), r / math.sqrt(sq))); s.move(d["stem"], c + q @ vec(.036 * r, 0, 0), q); cam(c, R)
    def steps(s, t, seq):
        """(拍, 内容量 %) の列に沿って、弾むように大きさを変えます。"""
        r = P.SIZE(seq[0][1])
        for (a, p), q in zip(seq[1:], seq):
            u = (t - a) * S
            if u > 0: r0, r1 = P.SIZE(q[1]), P.SIZE(p); r = r0 + (r1 - r0) * (1 - math.exp(-u * 8) * math.cos(u * 15))
        return r * (1 + .008 * math.sin(t * S * 6))
    def side(s, r, t, x=0., pushin=0.): s.mouth(r, t * S, lambda c, R: s.w.look(vec(-.020 + x, .0170, -.106 + pushin), vec(.004, .0115, 0), 31, 1.5, fstop=5, focus=c - vec(0, 0, R * .8)), math.sin(t * 5) * .3)
    def rise(s, b, t): s.side(s.steps(t, [(0, 20), (.5, 40), (1.5, 60), (2.25, 80), (3, 100)]), t, -.006 + .003 * t, .004 * t)
    def shrink(s, b, t): s.side(s.steps(t, [(0, 60), (.75, 40), (1.75, 20)]), t + 5, .004 - .003 * t, .006 * t)
    def six(s, b, t): s.side(s.steps(t, [(0, 0)] + [(10 / 6 * i, 20 * i) for i in range(1, 6)]), t + 9, .004 - .0012 * t, .0010 * t)
    def same(s, b, t):
        r = s.steps(t, [(0, 0), (.5, 20)]); s.mouth(r, t * S + 3, lambda c, R: s.w.look(vec(-.074 + .002 * t, .0165, -.034 + .003 * t), vec(.006, .0100, .002), 36, -3, fstop=5, focus=c - vec(R * .8, 0, 0)), math.sin(t * 5) * .3)
    def dark(s, b, t):
        """光を落とし、縁だけを見せます。"""
        r = s.steps(t, [(0, 60), (1, 80), (2, 60), (3, 40)]); s.side(r, t + 2, 0, .004 * t); k = .30 + .12 * math.sin(t * S * 6)
        d = s.sets["mouth"]; e = [d["open"].data.energy, d["in"].data.energy, d["back"].data.energy]
        if "e0" not in d: d["e0"] = e
        d["open"].data.energy, d["in"].data.energy, d["back"].data.energy = d["e0"][0] * .10, d["e0"][1] * .2, d["e0"][2] * 1.6 * k / .3
    def light_mouth(s):
        d = s.sets.get("mouth")
        if d and "e0" in d: d["open"].data.energy, d["in"].data.energy, d["back"].data.energy = d["e0"]

    # --- 割れる絵馬 ---
    def build_split(s, d):
        w = s.w; m = U.model(os.path.join(os.path.dirname(os.path.abspath(__file__)), "broken", "WishPlaqueBroken.fbx")); wm = Plaque(w, "apple"); d["pl"] = wm; mat = wm.board.objs[0].material_slots[0].material; d["h"] = []
        pm = mat.copy(); nt = pm.node_tree; tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (-1 / wm.wh[0], 1 / wm.wh[1], 1); mp.inputs["Location"].default_value = (.5, .5 - .33 / wm.wh[1], 0); tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = U.image(outlined(ICON("apple"))); tx.extension = "CLIP"
        mz = nt.nodes.new("ShaderNodeMix"); mz.data_type = "RGBA"; bs = nt.nodes["Principled BSDF"]; src = bs.inputs["Base Color"].links[0].from_socket; L = nt.links.new; L(tc.outputs["Object"], mp.inputs[0]); L(mp.outputs[0], tx.inputs[0]); L(src, mz.inputs[6]); L(tx.outputs[0], mz.inputs[7]); L(tx.outputs[1], mz.inputs[0]); L(mz.outputs[2], bs.inputs["Base Color"]); L(mz.outputs[2], bs.inputs["Emission Color"]); mat = pm
        for part in ("Right", "Left"):
            o = next(o for o in m.all if m.name[o] == part); e = bpy.data.objects.new(part, None); w.coll.objects.link(e); c = bpy.data.objects.new(part, o.data.copy()); w.coll.objects.link(c); c.parent = e; c.matrix_basis = U.MIRROR @ Matrix.Scale(m.file_scale(), 4); c.data.materials.clear(); c.data.materials.append(mat); d["h"].append(Thing(e, [c], V((1, 1, 1))))
        r = rnd(9); d["chip"] = [(s.w.mesh_thing(solid("chip", [box((0, 0, 0), (r.uniform(.002, .007), r.uniform(.001, .003), r.uniform(.001, .002)), .0004, 1)]), mat), vec(r.uniform(-.25, .25), r.uniform(-.05, .30), r.uniform(-.25, .02)), r.uniform(0, 360)) for _ in range(40)]
        s.add("ground", [box((0, -.02, 0), (2, .02, 2))], wood("Yuka", (.045, .028, .024), (.15, .09, .06), 4, .4, 0, .2)); d["fire"] = s.area((-.25, .12, -.35), (0, .20, 0), .25, 3.4, (1, .60, .34)); d["fire2"] = s.area((.35, .3, .35), (0, .2, 0), .25, 3.4, (1, .52, .22)); s.area((0, .8, -.6), (0, .2, 0), .5, 3.6, (.82, .88, 1))
    def split(s, b, t):
        """絵馬が 2 つに割れ、落ちます。動きの長さは WishPlaque.cs に合わせています。"""
        d = s.use("split", s.build_split); q = t * S - .25; sz = .24; k = smooth(q / .10); fall = clamp((q - .55) / .42) ** 2; fk = 1 + .25 * math.sin(t * 23) + .15 * math.sin(t * 41); d["fire"].data.energy = 3.4 * fk; d["fire2"].data.energy = 3.4 * (2 - fk)
        up = vec(0, .125, 0); whole = q < 0; pl = d["pl"]
        for x in d["h"]: x.show(not whole)
        pl.board.show(whole); pl.pic.show(whole); pl.stick.show(False)
        if whole: pl.board.put(up, None, sz); pl.pic.put(up + vec(0, .33 * sz, -.075 * sz), None, (pl.wh[0] * sz, pl.wh[1] * sz, sz)); pl.pic.emit.inputs[1].default_value = .8
        else:
            for i, (h, sg) in enumerate(zip(d["h"], (-1, 1))):
                rest = fall; a = lerp(5.5 * k * -sg, 0, rest); sh = vec(sg * (.03 * k * sz + .16 * sz * rest), lerp(0, 0, rest), 0); ctr = vec(sg * .27 * sz, .36 * sz, 0); tip = Quaternion((1, 0, 0), math.radians(82 * rest)); q_ = yaw(sg * 20 * rest) @ tip @ rot2(a); y = lerp(.125, .010 - .0, rest); bounce = .012 * math.sin(clamp((q - .97) / .16) * math.pi); pos = vec(0, y + bounce, 0) + sh + ctr - q_ @ ctr if rest < 1e-4 else vec(sh.x, y + bounce, 0) + ctr * (1 - rest) + vec(sg * .27 * sz, 0, 0) * rest - q_ @ (ctr * (1 - rest) + vec(sg * .27 * sz, 0, 0) * rest)
                h.put(pos, q_, sz)
        for c, v, a in d["chip"]:
            if whole: c.hide()
            else: p = vec(0, .215, -.01) + v * (.9 * q) - vec(0, 1.6 * q * q, 0); c.put(vec(p.x, max(.003, p.y), p.z), euler(a + 500 * q * (p.y > .003), a * 2, 0), 1)
        w = s.w; sh = .004 * math.exp(-max(0, q) * 7) * (q > 0); w.look(vec(.05 + sh * math.sin(q * 70), .235 + sh * math.cos(q * 83) - .03 * fall, -.62 + .03 * t), vec(0, lerp(.205, .09, smooth((q - .5) / .7)), 0), 30, -2, fstop=2.8, focus=vec(0, .15, -.02))

    def draw(s, name, b, b0): s.light_mouth(); getattr(s, name)(b, b - b0)
