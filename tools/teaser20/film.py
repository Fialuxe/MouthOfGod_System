"""約 35 秒のティザーです。SHOTS の順に、frames/<カット>/ へコマを描きます。描いてあるコマは飛ばします。

現実のカットは Blender の座標、村は Unity の座標で置きます。uv() で、Unity の座標を Blender に直します。
現実の側には、村人・食べ物・絵馬を出しません。どれも、HMD をかぶった体験者にだけ見える物だからです。
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from props import *
import world as WD
from acting import *
from fx import *
from world import lerp, smooth, clamp
CACHE = os.path.join(HERE, "cache"); FRAMES = os.path.join(HERE, "frames")
uv = lambda x, y, z: V((-x, -z, y)); un = lambda p: V((-p[0], p[2], -p[1])); seg = sg; mix = mx

w = World(); sc = w.sc; gpu(sc, 80); vr = sc.world; ROT = math.radians(13.9); real = env_world("loft", os.path.join(CACHE, "loft_8k.exr"), ROT, .85); void = bpy.data.worlds.new("void"); void.use_nodes = True; void.node_tree.nodes["Background"].inputs[0].default_value = (.006, .007, .016, 1)
cam = bpy.data.objects.new("film", bpy.data.cameras.new("film")); sc.collection.objects.link(cam); sc.camera = cam
P, D = Person(os.path.join(CACHE, "person.blend")), Device(); A = Acting(P, D); G = Ghost(P); K = Clothes(P); F = Fork(); hall = room(next(i for i in bpy.data.images if "loft" in i.name), ROT, FLOOR); hall_k = next(n for n in hall.data.materials[0].node_tree.nodes if n.type == "EMISSION").inputs[1]
_nt = hall.data.materials[0].node_tree; _e = hall_k.node; _m = _nt.nodes.new("ShaderNodeMix"); _m.data_type = "RGBA"; _m.blend_type = "MULTIPLY"; _m.inputs[0].default_value = 1; _nt.links.new(_e.inputs[0].links[0].from_socket, _m.inputs[6]); _nt.links.new(_m.outputs[2], _e.inputs[0]); hall_c = _m.inputs[7]; hall_f = _nt.nodes["Foot"]; hall_c.default_value = (1, 1, 1, 1); sc.cycles.transparent_max_bounces = 48
land = [o for n in w.main.nodes for o in w.main.objs[n] if o.type == "MESH"]; bpy.context.view_layer.update(); LOW = min(min((o.matrix_world @ V(c)).z for c in o.bound_box) for o in land if not o.hide_render)

# 机
tm = bpy.data.materials.new("Table"); tm.use_nodes = True; nt = tm.node_tree; b = nt.nodes["Principled BSDF"]; tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (.7, .7, .7); nt.links.new(tc.outputs["Object"], mp.inputs[0])
for k, i, cs in (("diff", "Base Color", 1), ("rough", "Roughness", 0)):
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(CACHE, f"wood_table_001_{k}.jpg")); t.projection = "BOX"; nt.links.new(mp.outputs[0], t.inputs[0]); o = t.outputs[0]
    if not cs: t.image.colorspace_settings.name = "Non-Color"
    if cs: g = nt.nodes.new("ShaderNodeGamma"); g.inputs[1].default_value = 1.5; hs = nt.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = .8; nt.links.new(o, g.inputs[0]); nt.links.new(g.outputs[0], hs.inputs["Color"]); o = hs.outputs[0]
    nt.links.new(o, b.inputs[i])
r_ = lambda h, z: [(x * h, y * h, z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
table = obj("TableTop", *loft([r_(.70, LOW - .040), r_(.70, LOW + .004)]), tm, smooth_=False); bv = table.modifiers.new("b", "BEVEL"); bv.width = .004; bv.segments = 3
legs = [obj("Leg", *loft([[(x + a * .032, y + c * .032, z) for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z in (FLOOR, LOW - .040)]), tm, smooth_=False) for x in (-.64, .64) for y in (-.64, .64)] + [obj("Apron", *loft([[(x * .64 + a, y * .64 + c, z) for a, c in (((-.58, -.012), (.58, -.012), (.58, .012), (-.58, .012)) if x == 0 else ((-.012, -.58), (.012, -.58), (.012, .58), (-.012, .58)))] for z in (LOW - .12, LOW - .040)]), tm, smooth_=False) for x, y in ((0, 1), (0, -1), (1, 0), (-1, 0))]
lamp = [area("spot", (-.15, -.1, 1.75), (0, 0, 0), .30, 20, (1, .84, .64)), area("fill", (-1.9, -1.2, 1.5), (.2, .8, .5), 1.4, 11, (1, .93, .84))]; LAMP = [o.data.energy for o in lamp]; night = [area("moon", (1.6, 1.9, .95), (0, 1., .55), .5, 1, (.45, .62, 1)), area("key", (-.55, .15, 1.15), (0, .45, .60), .35, 1, (1, .80, .58))]; studio = [area("rimL", (-.34, .02, 6.10), (0, -.20, 5.99), .16, 1.6, (.62, .78, 1)), area("rimR", (.30, -.02, 6.02), (0, -.20, 5.99), .12, 1.1, (1, .66, .34)), area("top", (-.08, -.55, 6.30), (0, -.20, 5.99), .22, .9, (1, .92, .84))]

# 演出の部品
glow = bpy.data.lights.new("glow", "POINT"); glow.color = (1, .60, .22); glow.shadow_soft_size = .03; go = bpy.data.objects.new("glow", glow); sc.collection.objects.link(go); glow2 = glow.copy(); go2 = bpy.data.objects.new("glow2", glow2); sc.collection.objects.link(go2); glow2.shadow_soft_size = .12
def halo_mat():
    """中心ほど明るい、奥が透ける丸い光です。"""
    m = bpy.data.materials.new("Halo"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes.new, nt.links.new; tc = N("ShaderNodeTexCoord"); le = N("ShaderNodeVectorMath"); le.operation = "LENGTH"; r = N("ShaderNodeMapRange"); r.inputs[1].default_value, r.inputs[2].default_value, r.inputs[3].default_value, r.inputs[4].default_value = 0, 1, 1, 0; pw = N("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 3.2; at = N("ShaderNodeAttribute"); at.attribute_type = "OBJECT"; at.attribute_name = "power"; mu = N("ShaderNodeMath"); mu.operation = "MULTIPLY"; e = N("ShaderNodeEmission"); e.inputs[0].default_value = (1, .56, .20, 1); t = N("ShaderNodeBsdfTransparent"); a = N("ShaderNodeAddShader")
    L(tc.outputs["Object"], le.inputs[0]); L(le.outputs["Value"], r.inputs[0]); L(r.outputs[0], pw.inputs[0]); L(pw.outputs[0], mu.inputs[0]); L(at.outputs["Fac"], mu.inputs[1]); L(mu.outputs[0], e.inputs[1]); L(t.outputs[0], a.inputs[0]); L(e.outputs[0], a.inputs[1]); L(a.outputs[0], N("ShaderNodeOutputMaterial").inputs[0]); return m
hm = halo_mat(); halos = []
for _ in range(34): o = obj("Halo", [(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [(0, 1, 2, 3)], hm); [setattr(o, "visible_" + k, False) for k in ("diffuse", "glossy", "shadow")]; halos.append(o)
def halo(i, at, r, k): o = halos[i]; o["power"] = float(k); o.hide_render = k < .001; o.matrix_basis = Matrix.Translation(at) @ (cam.matrix_world.translation - V(at)).to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Scale(r, 4); o.update_tag()
em, _ = glow_mat("Spark", (1, .40, .06), (1, .72, .30), 3.2); sparks = Strands(170, 2, em); SR = np.random.default_rng(3).random((170, 8))
def spark(c, rad, t, k, up=.1, size=.0008):
    """c のまわりに舞う、金の粒です。"""
    q = SR; y = ((q[:, 0] + t * up * (.5 + q[:, 1]) / rad) % 1) * 2 - 1; a = q[:, 2] * TAU + t * (.4 + q[:, 3]); d = np.sqrt(q[:, 4]) * rad; p = np.stack([np.cos(a) * d, np.sin(a) * d, y * rad * 1.2], 1) + np.array(c); z = size * (.3 + .5 * q[:, 5] + 1.5 * q[:, 5] ** 8) * k * (1 - np.abs(y) ** 3) * (.55 + .45 * np.sin(t * 7 * (.5 + q[:, 6]) + q[:, 7] * 60)); e = np.array([0, 0, .0009]); sparks.put(np.stack([p - e, p + e], 1), np.stack([z, z], 1))
miko = Miko(w); FN = ("fish", "pig", "cow", "pumpkin", "carrot", "apple", "chicken", "sheep", "tomato", "turnip", "shrimp"); foods = {n: Food(w, n) for n in FN}; rides = {n: FlyCloud(w) for n in FN}
for n, x in foods.items():  # 生まれたばかりの食べ物は、金色に光ります
    for m in {sl.material for o in x.vis if o.type == "MESH" for sl in o.material_slots if sl.material}:
        nt = m.node_tree; out = next(q for q in nt.nodes if q.type == "OUTPUT_MATERIAL" and q.is_active_output)
        if any(q.name == "Aura" for q in nt.nodes): continue
        N, L = nt.nodes.new, nt.links.new; src = out.inputs[0].links[0].from_socket; a = N("ShaderNodeAttribute"); a.attribute_type = "OBJECT"; a.attribute_name = "glow"; e = N("ShaderNodeEmission"); lw = N("ShaderNodeLayerWeight"); lw.inputs[0].default_value = .55; cr = N("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color, cr.color_ramp.elements[1].color = (1, .24, .008, 1), (1, .66, .16, 1); L(lw.outputs["Facing"], cr.inputs[0]); L(cr.outputs[0], e.inputs[0]); e.inputs[1].default_value = 1.5; mxs = N("ShaderNodeMixShader"); mxs.name = "Aura"; L(a.outputs["Fac"], mxs.inputs[0]); L(src, mxs.inputs[1]); L(e.outputs[0], mxs.inputs[2]); L(mxs.outputs[0], out.inputs[0])
def aura(x, k):
    for o in x.vis: o["glow"] = float(k) * .86; o.update_tag()
HERD = []  # 牛・羊・豚は骨つきの Prefab で、地形の読み込みに形が入りません。同じ場所に、食べ物の Prefab を置きます
for st in w.steps:
    for i, k in enumerate(x for x in st["kids"] if x.name.split()[0] in ("Cow", "Sheep", "Pig")): f = Food(w, st["food"]); l, r, _ = k.world.decompose(); HERD.append((st, f, l, look_rot(V((math.sin(i * 2.1 + len(HERD)), 0, math.cos(i * 2.1 + len(HERD))))), {"cow": .085, "pig": .062, "sheep": .066}[st["food"]], i))
def herd(done, t):
    """done(食べ物) は、生まれてからの秒数です。None なら、まだいません。"""
    for st, f, l, r, z, i in HERD:
        a = done(st); hop = abs(math.sin(t * 5.5 + i * 1.7)) * .010
        if a is None: f.hide()
        else: f.put(l + V((0, f.dim.y * z * .5 + hop, 0)), max(1e-4, z * out_back((a - i * .06) / .30)), r)
def grow(done, t): w.state(done); herd(done, t)
forms = {}
for n in ("carrot", "tomato", "pumpkin"): foods[n].put((0, 0, 0), 1.); bpy.context.view_layer.update(); forms[n] = sample(foods[n].vis, 9000); foods[n].hide()
shapes, breath = Shapes(forms), Breath()
cloud = lambda i: w.mesh_part("Cloud", "Cloud_" + "ABC"[i % 3], "Prefabs/Fork/Cloud.mat"); piece, target, puffs = cloud(2), cloud(1), [cloud(i) for i in range(12)]
for x in [piece, target] + puffs: x.scale = V((1, 1, 1)) / max((max(c[i] for c in x.objs[0].bound_box) - min(c[i] for c in x.objs[0].bound_box)) * abs(x.objs[0].matrix_basis.to_scale()[i]) for i in range(3))
sky = Clouds(w, [((-1.15, .0, -.35), .42), ((1.1, .12, .2), .5), ((-1.0, .3, .75), .5), ((.9, .42, 1.2), .6), ((-.4, .5, 1.5), .7), ((.85, -.12, -.75), .35), ((1.6, .5, .9), .8), ((-1.7, .55, 1.0), .8), ((-1.5, .35, -1.0), .6), ((1.4, .4, -1.1), .7), ((.1, .5, -1.7), .7)])
plaques = {f: Plaque(w, p) for f, p, _ in PLAQUES}; flowers = [Blossom(w, 9, 26, ring=i == 0) for i in range(4)]; big = Blossom(w, 16, 60, ring=False, k=.42); VIL = {v["node"].name: v for v in w.villagers}; w.show_node(w.miko, False); petal, *petals = [w.mesh_part("Blossom", "Petal", "Prefabs/Effects/BlossomPetal.mat") for _ in range(27)]
STEP = {s["food"] or "chicken": s for s in w.steps}; FIELD = {f: [s["food"] or "chicken" for s in w.steps if s["field"].startswith(f[:4])] for f in ("Sea", "Village", "Grass", "Mount")}
def spot(f): k = [n.world.to_translation() for n in STEP[f]["kids"]]; return sum(k, V()) / len(k)
MID = {f: sum((spot(x) for x in v), V()) / len(v) for f, v in FIELD.items()}

def stage(is_real, person=False, cloth=None, t=0., dim=1.):
    """現実か VR かを切り替え、演出の部品を全部しまいます。dim は、現実の部屋の明るさです。"""
    sc.world = real if is_real else vr; sc.view_settings.view_transform = "AgX" if is_real else "Khronos PBR Neutral"; sc.view_settings.look = "AgX - Medium High Contrast" if is_real else "None"; sc.view_settings.exposure = -.15 if is_real else 0
    for o in [table, hall] + legs + lamp: o.hide_render = not is_real
    for o in land: o["keep"] = o.get("keep", int(o.hide_render)); o.hide_render = bool(o["keep"])
    real.node_tree.nodes["Background"].inputs[1].default_value = .85 * dim; hall_k.default_value = .85 * dim; hall_c.default_value = (*V((.40, .62, 1.)).lerp(V((1, 1, 1)), dim ** .5), 1)
    for o, k in zip(lamp, LAMP): o.data.energy = k * (dim ** .5)
    w.sun.hide_render = is_real; go.hide_render = go2.hide_render = True
    for o in halos + studio + night: o.hide_render = True
    for x in [miko, piece, target, sky, big, F, G, sparks, shapes, breath, petal] + petals + puffs + flowers + list(foods.values()) + list(rides.values()) + list(plaques.values()): x.hide()
    for x in list(foods.values()): aura(x, 0)
    for v in w.villagers: w.show_node(v["node"], not is_real)
    P.show(person); D.show(person); grow(lambda s: None, 0)
    global WORN; WORN = cloth and (os.path.join(CLOTH, cloth), t)  # 服の場所と、そのカットの中での時刻
    if cloth: K.put(*WORN)
WORN = None
def mood(act, t):
    """村人の動きです。Defeat は、頭を抱えた所で小さく揺らします。"""
    for v in w.villagers: w.pose(v, act, 1.05 + .16 * math.sin(t * 2.3 + v["seed"] * 7) if act == "Defeat" else t + v["seed"] % 1.7)
def joy(t, wake=0., only=None):
    for i, v in enumerate(w.villagers):
        near = only is None or (v["pos"] - MID[only]).length < .30; a = ("Jump", "Victory", "Run", "Victory", "Jump")[i % 5]; w.pose(v, a if near and t > wake + i * .03 else "Idle", max(0, t * 1.15 + v["seed"] % 1.7))
def day(k=3.4, sky_=.8, rgb=(1, .94, .85), to=(.55, -1, .55)): w.light(to, rgb, k); w.ambient((.60, .74, .98), sky_)
def aimed(tip, ax, L, roll=0.): ax = V(ax).normalized(); return Matrix.Translation(V(tip) - ax * L) @ ax.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, "Z")
def shake(t, k=1.): return V((math.sin(t * 1.9 + 1) + .5 * math.sin(t * 4.3), math.sin(t * 2.3) + .4 * math.sin(t * 5.1 + 2), math.sin(t * 1.6 + 4) + .5 * math.sin(t * 3.7))) * .0022 * k  # 手で持ったカメラの、小さな揺れ


def s_walk(t, T):
    stage(True, True, "walk", t); A.p_walk(t); head = P.mouth()[0] + V((0, 0, .05)); k = smooth(t / T) * .5 + t / T * .5; e = mix((-1.18, -1.02, .30), (-1.36, -.42, .36), k) + shake(t, 1.6); f = seg(t, .75, 1.5); cam_at(cam, e, mix((.12, .10, .13), head + V((.02, -.10, -.20)), .30 + .55 * k), 34, 2.2, focus=mix((-.30, -.28, .10), head, f))
def s_face(t, T):
    stage(True, True, "face", t); lamp[1].data.energy *= 1.7; A.p_face(t); m, f, u = P.mouth(); k = t / T; cam_at(cam, m + mix((-.80, -.60, -.10), (-.68, -.55, -.09), k) + shake(t), m + V((.01, -.075, -.075)), 48, 2.2, focus=m + V((-.045, -.05, .0)))
def push(t, T, is_real):
    k = in_out(t / T) * .75 + .25 * smooth(t / T); a, b_, c = V((-1.10, 1.00, .84)), V((-.62, 1.02, .62)), V((.04, .68, .24)); e = a.lerp(b_, k).lerp(b_.lerp(c, k), k) + shake(t, 1 - k)
    if is_real: stage(True, True, "push", t); A.p_push(t)
    else: stage(False); mood("Defeat", t); sky.put(t); day(3.0, .8)
    cam_at(cam, e, mix((.16, .80, .50), (.285, .33, .135), smooth(k * 1.2)), 32 + 8 * k, 3.0 + 3 * k)
def s_push(t, T): push(t, T, True)
def s_push_vr(t, T): push(t, T, False)

def s_hunger(t, T):
    stage(False); mood("Defeat", t); sky.put(t); day(2.7, .65, (1, .88, .74), (.7, -.8, .35)); c = uv(*VIL["Worker_Male"]["pos"]); k = in_out((t - .55) / 1.25); d = seg(t, 1.6, T + .4)
    a = c + mix((-.19, .34, .075), (-.15, .31, .08), t / .8); e = a.lerp(V((-.05, 1.02, .50)), k).lerp(V((-.06, 1.16, .82)), k * k) + V((0, .05, .03)) * d; cam_at(cam, e, (c + V((-.01, 0, .078))).lerp(V((.0, -.03, .07)), k), lerp(42, 31, k), 5.6, focus=(c + V((0, .01, .05))).lerp(V((0, .1, .1)), k)); eye = un(cam.matrix_world.translation)
    for i, (n, _, t0) in enumerate(PLAQUES): q = MID[n] + V((0, .115, 0)); f = eye - q; f.y *= .45; u = (t - t0) / .32; plaques[n].put(q + V((0, .006 * math.sin(t * 2 + i * 2), 0)), .135, look_rot(f) @ euler(0, 0, 3 * math.sin(t * 2.4 + i)), foot=q - V((0, .10, 0)), k=out_back(u) if u > 0 else 0)

GP = V((.085, .455, .455))
def s_gift(t, T):
    """巫女の前に神器が降り、青い手が柄を握って受け取ります。"""
    stage(False); mood("Defeat", t); sky.put(t); day(3.0, .7, (1, .90, .74), (.35, -1, .30)); d = 1 - (1 - clamp(t / 1.6)) ** 3; g = seg(t, GRASP - .30, GRASP + .10); up = seg(t, GRASP + .05, T + .2); ax = V((.10 * (1 - d) - .16 * up, .10 * math.sin(t * 1.3) * (1 - g) + .06 + .10 * up, 1)).normalized(); c = GP + V((0, 0, .20 * (1 - d) + .006 * math.sin(t * 2.4) * (1 - g))) + V((-.02, .035, .035)) * up; M = Matrix.Translation(c) @ ax.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(math.radians(188 - 170 * d + 200 * (1 - d)), 4, "Z"); F.put(M, t, 1 + 1.6 * math.exp(-((t - GRASP) / .16) ** 2)); G.show(); P.arm.matrix_world = Matrix.Translation((.16, 1.02, -.80))
    h = seg(t, .55, GRASP - .10); at = mix(GP + V((-.10, .09, -.20)), c + ax * -.030, h); P.rest(); P.curl("r", g, r=.0100); P.reach("r", mix((-.25, .1, 1), ax, h), (1, -.18, .1), at, pole=(-.55, .25, -.9)); eye = V((.135, 1.03, .635)) + V((0, -.05, .0)) * smooth(t / T)
    q = V((.232, .270, .385 + .012 * math.sin(t * 1.9))); miko.put(un(q), look_rot(un(eye) - un(q) - V((0, un(eye).y - un(q).y, 0))), "Idle" if t > GRASP + .15 else "Walk_Carry", t * .25, "Happy" if t > GRASP else "Normal", 1.0); go.hide_render = False; go.location = c + ax * .083 + V((0, .03, 0)); glow.energy = .55 + 1.6 * math.exp(-((t - GRASP) / .18) ** 2); cam_at(cam, eye, mix((.13, .36, .60), (.115, .36, .525), in_out(t / 1.8)), 40, 3.2, focus=c + V((0, 0, .06))); halo(0, c + ax * .083 - V((0, .05, 0)), .26, .30 + .9 * math.exp(-((t - GRASP) / .16) ** 2)); spark(c + V((0, 0, .08)), .15, t, 1)

CLOUD = V((.03, .30, .61))
def s_pierce(t, T):
    """ためらってから、雲を突きます。かけらが穂に付き、口元へ引き寄せられます。"""
    stage(False); mood("Defeat", t); sky.put(t); day(3.6, .75, (1, .93, .82), (.35, -1, .30)); G.show(); P.arm.matrix_world = Matrix.Translation((.24, 1.03, -.86)); a = V((-.06, -.76, .55)); wob = (1 - seg(t, HIT - .30, HIT - .15)) * seg(t, 0, .2); a = (a + V((.22 * math.sin(t * 5.2) * wob, 0, .20 * math.sin(t * 3.7 + 1) * wob + .22 * (1 - seg(t, 0, .6))))).normalized(); back = lerp(.135, .11, seg(t, 0, .6)) + .045 * seg(t, HIT - .34, HIT - .13); k = out_expo((t - HIT + .10) / .20) if t > HIT - .10 else 0; pull = seg(t, HIT + .42, T); tip = CLOUD - a * (back * (1 - k)) + a * .030 * k + V((-.10, .20, .02)) * pull ** 1.4
    a = (a + V((-.25, .30, .35)) * pull).normalized(); M = aimed(tip, a, .196, 1.05); F.put(M, t, 1 + seg(t, HIT, HIT + .1), swing=(0, .3 * math.sin((t - HIT) * 9) * math.exp(-max(0, t - HIT) * 3) * (t > HIT))); P.rest(); P.curl("r", 1, r=.0100); P.reach("r", a, (1, .1, 0), M @ V((0, 0, -.030)), pole=(-.45, .1, -.9)); eye = mix((-.60, .70, .70), (-.47, .62, .68), seg(t, 0, 1.6)); ce = un(eye)
    age = t - HIT; sq = math.exp(-age * 5) * math.sin(age * 22) * .20 if age > 0 else 0; gone = seg(t, HIT + .40, HIT + .75); bob = V((0, 0, .006 * math.sin(t * 2.2))); target.put(un(CLOUD + bob), look_rot(ce - un(CLOUD)), [.22 * (1 - .55 * gone) * q for q in (1 + sq, 1 - sq, 1 + sq * .5)])
    if age > .40: piece.put(un(tip - a * .012), look_rot(ce - un(tip)) @ euler(0, 0, 8 * math.sin(t * 6)), .095 * out_back((age - .40) / .25))
    if age > 0:
        r = rnd(5); e = out_expo(age / .8)
        for i, x in enumerate(puffs): th = i * .5236 + r.uniform(-.2, .2); v = V((math.cos(th), r.uniform(-.4, .4), math.sin(th))) * (.05 + .13 * e * r.uniform(.6, 1.2)); x.put(un(CLOUD + v), look_rot(ce - un(CLOUD)) @ euler(0, 0, i * 40), max(0, .045 * r.uniform(.6, 1.2) * (1 - smooth(age / 1.)) * smooth(age / .06)))
        spark(CLOUD, .11 + .05 * out_cubic(age), t, 1 - seg(age, .5, 1.1))
    kick = math.exp(-max(0, age) * 9) * math.sin(age * 46) * .010 if age > 0 else 0; eye = eye + a * .035 * seg(t, HIT - .12, HIT + .05) + V((0, 0, kick))
    cam_at(cam, eye, mix((.02, .40, .575), mix(CLOUD + V((0, .06, -.03)), tip, pull), seg(t, .1, 1.2)) + V((0, 0, kick * .5)), 38, 3.5, focus=mix(tip, CLOUD, seg(t, .5, .9) * (1 - pull)))

def s_mouth(t, T):
    stage(True, True, "mouth", t); lamp[1].data.energy *= 1.7; A.p_mouth(t); m, f, u = P.mouth(); k = seg(t, 0, T); cam_at(cam, m + mix((-.40, -.42, -.10), (-.30, -.33, -.085), k) + shake(t), m + mix((.0, -.075, -.03), (.0, -.045, -.008), k), 62, 2.5, focus=mix(D.root.matrix_world @ V((0, 0, .15)), m + V((-.02, -.02, 0)), seg(t, .35, .75))); g = seg(t, BITE, T)
    if g > 0: go.hide_render = False; go.location = m + f * .022 - V((.012, .02, .006)); glow.energy = .035 * g

O5 = V((0, 0, 6))
def s_feel(t, T):
    """口の中で大きさが変わる先端と、霧の中に浮かぶ形です。小さいとニンジン、大きいとカボチャになります。"""
    stage(True); sc.world = void; hall.hide_render = table.hide_render = True
    for o in legs + lamp + land: o.hide_render = True
    for o in studio: o.hide_render = False
    a, b_, k = ("carrot", "tomato", seg(t, .85, 1.25)) if t < 1.3 else ("tomato", "pumpkin", seg(t, 1.50, 1.95)); size = lerp(lerp(.12, .52, seg(t, .85, 1.25)), 1., seg(t, 1.50, 1.95)); beat = .05 * math.sin(t * 9); hit = t - CLICK; fl = math.exp(-max(0, hit) * 3.2) if hit > 0 else 0; D.show(True); M = aimed(O5 + V((0, -.20, .012)), (.05, .04, 1), .168, .6); D.put(M, clamp(size + beat)); S0, S1 = ((.15, .17) if t < 1.3 else (.17, .30)); at = O5 + V((0, .20, .115)); app = seg(t, .10, .5); shapes.put(at, a, b_, k, (S0, S1 * (1 + .10 * fl)), t, Matrix.Rotation(.35 * math.sin(t * .9), 3, "Z"), (.25 + .75 * app) * (1 + 1.3 * fl), loose=lerp(.5, .055, app)); shapes.k.default_value = 1.0 + 7 * fl
    cam_at(cam, O5 + V((.03 * math.sin(t * .6), -.62 + .05 * t / T, .035)), O5 + V((0, .1, .052)), 46, 5.6, focus=O5 + V((0, -.05, .03))); go.hide_render = go2.hide_render = False; go.location = O5 + V((0, .10, .07)); glow.energy = .9 * app * (1 + 3 * fl); glow2.energy = 0; halo(0, at + V((0, .10, 0)), .34 * (.6 + .4 * size), (.16 + .10 * size) * app + .9 * fl); spark(O5 + V((0, .05, .05)), .20, t, 1.1, size=.0007)

LIFE = [("apple", .00, 25, .058), ("fish", .15, 95, .150), ("carrot", .33, 5, .100), ("tomato", .50, 170, .056), ("pig", .66, 125, .125), ("turnip", .84, 20, .085), ("cow", 1.00, 70, .165), ("pumpkin", 1.18, 155, .110), ("chicken", 1.36, 15, .090), ("sheep", 1.54, 105, .130), ("shrimp", 1.70, 35, .090)]  # 名前、出る時刻、流れのどこを通るか（0 が上、90 がカメラの側、180 が下）、大きさです
def bez(p, s): s = np.asarray(s)[..., None]; a, b_, c, d = (np.array(q) for q in p); return a * (1 - s) ** 3 + 3 * b_ * s * (1 - s) ** 2 + 3 * c * s * s * (1 - s) + d * s ** 3
def s_birth(t, T):
    """デバイスを抜いて息を吹くと、部屋が暮れ、金の息の中から命が泳ぎ出します。"""
    dusk = seg(t, .30, 1.35); stage(True, True, "birth", t, dim=lerp(1, .012, dusk ** .5)); A.p_birth(t); m, f, u = P.mouth(); on = seg(t, BREATH - .15, BREATH + .5); C = (m + f * .004, m + f * .26 + u * .02, V((.10, .40, .93)), V((.02, -.25, .55))); path = lambda s: bez(C, s)
    def frame(s): d = path(np.asarray(s) + .01) - path(np.asarray(s) - .01); d = d / np.linalg.norm(d, axis=-1, keepdims=True); e1 = np.cross(d, np.array([1., 0, .15])); e1 /= np.linalg.norm(e1, axis=-1, keepdims=True); return e1, np.cross(d, e1)
    k = in_out((t - 1.0) / 2.6); eye = m + mix((-.66, -.20, .015), (-.66, -.40, .03), seg(t, 0, 1.4)) + V((-.10, -.34, .07)) * k + shake(t); cam_at(cam, eye, m + mix((0, -.085, .015), (0, -.135, .02), seg(t, 0, 1.2)) + V((.0, -.30, .085)) * k, lerp(46, 40, k), 2.8, focus=m + V((-.03, -.02, 0)) + V((-.05, -.24, .06)) * k)
    for o, e in zip(night, (16, 5.5)): o.hide_render = False; o.data.energy = e * (dusk if o is night[0] else on * seg(t, 1.0, 1.8))
    if t > BREATH - .1: breath.tone(.95, 1, 6); breath.put(path, frame, t, BREATH, T + .3, wide=.16, speed=.60)
    def swim(q, ph, r0, sp=.52):
        """流れに乗って進む物の、位置と進む向きです。帯に隠れないように、カメラの側を通します。"""
        def at(q): s_ = 1.15 * (1 - math.exp(-max(0, q) * sp)); e1, e2 = (V(x) for x in frame(s_)); an = ph + .28 * math.sin(ph * 3 + s_ * 5); return V(path(s_)) + (e1 * math.cos(an) + e2 * math.sin(an)) * (.004 + r0 * s_ ** 1.1)
        return at(q), at(q + .05) - at(q - .01)
    for i, (n, t0, ph, size) in enumerate(LIFE):
        q = t - BREATH - .18 - t0
        if q <= 0: continue
        p, d = swim(q, math.radians(ph), .15); R = look_rot(un(d)) @ euler(8 * math.sin(t * 3 + i), 14 * math.sin(t * 5 + i * 2), 16 * math.sin(t * 1.8 + i)); foods[n].put(un(p), max(size * smooth(q / 1.05) ** 1.1, 1e-4), R); aura(foods[n], 1 - seg(q, .40, 1.25))
    for i, x in enumerate(petals):  # 花びらも、流れに混ぜます
        q = t - BREATH - .10 - i * .085
        if q > 0: p, d = swim(q, i * 2.4 % 3.4, .10 + .12 * ((i * 7) % 10) / 10, .5 + .02 * (i % 5)); x.put(un(p), euler(t * 160 + i * 50, t * 90 + i * 77, i * 40), .016 * smooth(q / .5) * (.7 + .5 * ((i * 3) % 7) / 7))
    go.hide_render = go2.hide_render = False; go.location = m + f * .040 - u * .004; glow.energy = .30 * on * (1 + .06 * math.sin(t * 23)); go2.location = V(path(min(1, .10 + .22 * max(0, t - BREATH)))) + V((-.05, 0, .03)); glow2.energy = 1.5 * on; halo(0, m + f * .012, .075, .55 * on)
    for i in range(30):  # 息のまわりの、金の霧
        s_ = ((i * .618) % 1) * 1.1; hd = 1.25 * (1 - math.exp(-max(0, t - BREATH) * .6)); e1, e2 = (V(x) for x in frame(s_)); an = i * 2.4 + t * .4; halo(3 + i, V(path(s_)) + (e1 * math.cos(an) + e2 * math.sin(an)) * .09 * s_, .03 + .19 * s_, .10 * smooth((hd - s_) / .15) * (1 - .55 * s_))

FLY = [("pumpkin", .00, .70), ("carrot", .14, .84), ("turnip", .28, .98), ("tomato", .42, 1.12)]; LANDED = {f: b_ for f, _, b_ in FLY}
def fly(n, src, d, q, width=1.):
    """飛雲に乗って、src から d まで飛びます。q は 0〜1 です。"""
    if not 0 < q < 1: return
    k = q ** .9; at = lambda k: src.lerp(d, k) + V((0, 0, .11 * math.sin(math.pi * k))); p, nx = at(k), at(min(1, k + .05)); z = lerp(.125, .066, k) * smooth(q / .12) * width; R = look_rot(un(nx) - un(p)); foods[n].put(un(p), z, R); aura(foods[n], .55 * (1 - q)); rides[n].ride(un(p), foods[n].dim.y * z, z * .85, R, un(p.lerp(src, .22)), 1.)
def stream(src, d, t, t0, t1, wide=.055, speed=2.1, size=.85):
    """口元から土地へ、金の息を流します。"""
    C = (src, src.lerp(d, .30) + V((0, 0, .10)), src.lerp(d, .75) + V((0, 0, .12)), d); path = lambda s: bez(C, np.minimum(s, 1.02))
    def frame(s): q = np.minimum(np.asarray(s), 1.0); v = path(q + .01) - path(q - .01); v = v / np.linalg.norm(v, axis=-1, keepdims=True); e1 = np.cross(v, np.array([.3, .2, 1.])); e1 /= np.linalg.norm(e1, axis=-1, keepdims=True); return e1, np.cross(v, e1)
    breath.tone(.34, .70, 2.2, (1, .52, .07), (1, .78, .28)); breath.put(path, frame, t, t0, t1, wide=wide, speed=speed, size=size)
def s_born(t, T):
    stage(False); grow(lambda s: (lambda a: a if a > 0 else None)(t - LANDED.get(s["food"], 99)), t); joy(t, .75, "Village"); sky.put(t); day(lerp(3.0, 4.2, seg(t, .5, 1.5)), .85, (1, .95, .86)); src = V((.16, .98, .66))
    for n, a, b_ in FLY: fly(n, src, uv(*spot(n)) + V((0, 0, .03)), (t - a) / (b_ - a))
    stream(src + V((.02, .02, .03)), V((.24, .47, .14)), t, -.55, .5, wide=.075, size=.7)
    for i, ((n, _, b_), x) in enumerate(zip(FLY, flowers)): x.put(spot(n) + V((0, .02, 0)), .12, t - b_, i)
    k = smooth(t / T); cam_at(cam, mix((-.10, 1.02, .56), (.03, .80, .33), k), mix((.20, .58, .33), (.30, .36, .125), smooth(t / 1.1)), 30, 5., focus=mix((.25, .5, .2), (.30, .36, .12), seg(t, .2, .8))); spark(mix(src, (.3, .4, .15), .6), .28, t, 1)

HERO = ("fish", "cow", "apple"); CAM_T = {"Sea": 131., "Grass": 226., "Mount": 322.}
def tour(t, i, is_real):
    """体験者が歩いた先の土地で、その土地の食べ物が生まれます。現実と VR は、同じカメラで撮ります。"""
    n, a, b_, c = TOUR[i]; u = t - a; ph = CAM_T[n]; r = (t - a) / (c - a)
    if is_real: stage(True, True, f"tour{i}", u); getattr(A, f"p_tour{i}")(u)
    else:
        stage(False); q = t - b_; done = [f for g in ("Village",) + tuple(x[0] for x in TOUR[:i]) for f in FIELD[g]]; grow(lambda s: 9 if (s["food"] or "chicken") in done else (lambda x: x if x > 0 else None)(q - .24 - .07 * FIELD[n].index(s["food"] or "chicken")) if (s["food"] or "chicken") in FIELD[n] else None, t); joy(t, b_ + .28, n); sky.put(t); day(3.9, .85, (1, .94, .84)); [flowers[j].put(spot(f) + V((0, .02, 0)), .15, q - .24 - .07 * j, i + j) for j, f in enumerate(FIELD[n][:4])]; spark(uv(*MID[n]) + V((0, 0, .06)), .22, t, 1 - seg(q, .5, .9)); h_ = HERO[i]; fly(h_, polar(ph + 13, 1.04) + V((0, 0, .62)), uv(*spot(h_)) + V((0, 0, .04)), (q + .10) / .42, (1.5, 1.5, .8)[i]); stream(polar(ph + 14, 1.06) + V((0, 0, .63)), uv(*MID[n]) + V((0, 0, .03)), t, b_ - .75, b_ + .10)
    q = smooth((r - .58) / .36); e = polar(ph + 180 - 34 + 24 * r, lerp(.46, .06, q)) + V((0, 0, lerp(.665, .50, q))); cam_at(cam, e + shake(t, 1.5), polar(ph + 3 * r, lerp(.78, .54, q)) + V((0, 0, lerp(.445, .12, q))), 21, 2.8 if is_real else 3.5, focus=polar(ph, 1.) + V((0, 0, .5)) if is_real else polar(ph, .5) + V((0, 0, .1)))
def s_tour(t, T): tour(t, next(i for i, x in enumerate(TOUR) if x[1] - .5 / FPS < t < x[2] + OVER), True)
def s_tour_vr(t, T): tour(t, next(i for i, x in enumerate(TOUR) if t < x[3]), False)

def s_world(t, T):
    """4 つの土地がすべて実った世界を、引いて見せます。"""
    stage(False); grow(lambda s: 9, t); joy(t); sky.put(t); day(4.4, .85, (1, .89, .70), (.70, -.62, .50)); k = t / T; e = smooth(k) * .5 + k * .5; big.put((-.06, .12, .20), .55, .20 + t * .55, 2); flowers[0].put((.30, .13, -.30), .22, .2 + t * .6, 4); foods["pumpkin"].hide(); c = V((.27, .33, .13)); an = lerp(1.02, 1.62, e); rad = lerp(.38, 1.22, e); cam_at(cam, c + V((-.20 * e, -.22 * e, 0)) + V((-math.cos(an) * rad, math.sin(an) * rad, lerp(.075, .58, e))), c + V((-.25 * e, -.33 * e, lerp(.035, .0, e))), lerp(38, 31, e), 5.6); spark(V((0, .1, .2)), .5, t, 1, size=.0018)

def s_petal(t, T):
    """現実に戻ります。村人のいない静かな模型に、花びらが 1 枚だけ落ちます。"""
    stage(True, True, "petal", t); A.p_petal(t); end = V((-.030, -.040, .2875)); k = clamp((t + .1) / 1.35); h = (1 - k) ** 1.15; p = end + V((-.060 * math.sin(t * 4.2 + .6) * h, .05 * math.cos(t * 3.1) * h, .15 * h)); petal.put(un(p), euler(lerp(70 + 60 * math.sin(t * 5), 8, smooth(k)), 40 + t * 90 * h, 50 * math.sin(t * 4.2) * h), .021)
    e = mix((-.085, -.47, .352), (-.080, -.43, .348), t / T) + shake(t); cam_at(cam, e, e + V((.17, .90, .028)), 30, 2.2, focus=mix(p, end, .6))

def span(n): return {"push": (0, WIPE[1]), "push_vr": (WIPE[0], 9)}.get(n, (0, 99))
SHOTS = [(n, globals()["s_" + n], LEN[n.split("_")[0]]) for n in ("walk", "face", "push", "push_vr", "hunger", "gift", "pierce", "mouth", "feel", "birth", "born", "tour", "tour_vr", "world", "petal")]
def needed(n, t):
    """そのコマを描くかどうかです。現実と VR が重なる所だけ、両方を描きます。"""
    if n == "tour": return any(a - 1e-6 <= t < b_ + OVER for _, a, b_, _ in TOUR)
    if n == "tour_vr": return any(b_ - 1e-6 <= t < c for _, _, b_, c in TOUR)
    a, b_ = span(n); return a - 1e-6 <= t <= b_

def snap(): return {o: o.matrix_basis.copy() for o in sc.objects if not o.hide_render and o.type in ("MESH", "CAMERA", "EMPTY", "ARMATURE", "LIGHT")}, {(o, b_.name): b_.matrix_basis.copy() for o in sc.objects if o.type == "ARMATURE" and not o.hide_render for b_ in o.pose.bones}
def popped(m0, m1):
    """現れた直後や、飛び移った物です。ぶれを付けると、もやになります。"""
    a, b = (max(abs(x) for x in m.to_scale()) for m in (m0, m1)); return min(a, b) < .6 * max(a, b) or (m0.translation - m1.translation).length > .06
def feet():
    """足元の陰の中心を、今の立ち位置に合わせます。"""
    for i, v in enumerate(P.arm.matrix_world.translation[:2]): hall_f.inputs[i].default_value = v
def draw(fn, t, T, path, blur=True):
    """シャッターが開く時と閉じる時の 2 つの姿勢を求め、動いた物にだけキーを打ってぶれを付けます。"""
    for o in keyed: o.animation_data_clear()
    keyed.clear(); sc.frame_set(1); h = .25 / FPS
    if blur:
        fn(t - h, T); fn(t - h, T); a = snap(); fn(t + h, T); c = snap(); feet(); near = lambda p, q: all(abs(x - y) < 1e-6 for r, s_ in zip(p, q) for x, y in zip(r, s_))
        for i in (0, 1):
            for key, m1 in c[i].items():
                m0 = a[i].get(key)
                if m0 is None or near(m0, m1) or i == 0 and popped(m0, m1): continue
                o = key if i == 0 else key[0]; x = o if i == 0 else o.pose.bones[key[1]]; path_r = "rotation_quaternion"; x.rotation_mode = "QUATERNION"; q0 = None
                for f_, m in ((1, m0), (2, m1)):
                    l, r, s_ = m.decompose(); r = r if q0 is None or r.dot(q0) >= 0 else -r; q0 = r; x.location, x.rotation_quaternion, x.scale = l, r, s_; [x.keyframe_insert(k_, frame=f_) for k_ in ("location", path_r, "scale")]
                keyed.add(o)
        if WORN: K.put(WORN[0], WORN[1] - h, h)
        sc.render.motion_blur_position = "START"; sc.render.motion_blur_shutter = 1.; sc.frame_set(1)
    else: fn(t, T); fn(t, T); feet()
    sc.render.use_motion_blur = blur; w.set_time(t); sc.cycles.seed = int(t * FPS) ; sc.render.filepath = path; bpy.ops.render.render(write_still=True)
keyed = set()

if __name__ == "__main__":
    only = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [n for n, *_ in SHOTS]
    for name, fn, T in SHOTS:
        d = os.path.join(FRAMES, name); os.makedirs(d, exist_ok=True)
        for i in range(round(T * FPS)):
            t = i / FPS; f = os.path.join(d, f"{i:04d}.png")
            if name not in only or os.path.exists(f) or not needed(name, t): continue
            draw(fn, t, T, f); print("FRAME", name, i, file=sys.stderr, flush=True)
