"""演出の部品です。絵馬・飛雲・花・墨・金の粒を、ゲームの素材と色で組みます。"""
from world import *
import world as W

FOOD_SIZE = {}
ICON = lambda f: U.asset(f"Art/Icons/Food/{f}.png")


def rnd(seed): return random.Random(seed)

def tint_mat(name, rgb, emit=0.):
    return flat(name, rgb, .85, emit)


def tint(card, rgb, k=1.):
    """板の絵を、1 色で塗り替えます。透け方だけを絵から取ります。"""
    nt = card.objs[0].data.materials[0].node_tree
    for l in list(card.emit.inputs[0].links): nt.links.remove(l)
    card.emit.inputs[0].default_value = tuple(U.srgb(x) for x in rgb) + (1,); card.emit.inputs[1].default_value = k


class Miko:
    """巫女です。目は MikoFace.cs と同じく、Miko_Eyes.png の 8 つの絵から選んで、顔の前に置きます。"""
    EYES = dict(Normal=(0, 0), Happy=(2, 2), Squint=(3, 4), Love=(5, 5), Sleep=(1, 1), Wink=(1, 6), Tired=(7, 7))
    def __init__(s, w):
        s.w = w; s.t = w.prefab("Miko/Miko.prefab", skip=lambda n: n.name.startswith("Eye_") or n.name == "WorryMark" or "Subtitle" in n.name)
        s.arm = next(o for o in s.t.objs if o.type == "ARMATURE"); s.body = next(o for o in s.t.objs if o.type == "MESH" and o.find_armature() == s.arm)
        # 元の顔（眉と目）は、ゲームと同じように隠します。Unity と Blender は材質の順番が違うので、名前で探します
        hid = flat("Hidden", (1, 1, 1)); hid.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0; v = {}
        for i, sl in enumerate(s.body.material_slots):
            nm = s.body.data.materials[i].name.split(".")[0]
            sl.link = "OBJECT" if nm == "Face" else "DATA"
            if nm == "Face": sl.material = hid; v = {k for p in s.body.data.polygons if p.material_index == i for k in p.vertices}
        co = [s.body.data.vertices[k].co for k in v]; low = min(c.z for c in co); eye = [c for c in co if c.z < low + .16]
        s.at = [V((sx * .205, min(c.y for c in eye) , 2.375)) for sx in (1, -1)]
        s.eyes = [w.card(U.asset("Prefabs/Miko/Miko_Eyes.png")) for _ in range(2)]
        for e in s.eyes:
            nt = e.objs[0].data.materials[0].node_tree; tx = next(n for n in nt.nodes if n.type == "TEX_IMAGE"); mp = nt.nodes.new("ShaderNodeMapping"); co = nt.nodes.new("ShaderNodeUVMap")
            mp.inputs["Scale"].default_value = (.25, .5, 1); nt.links.new(co.outputs[0], mp.inputs[0]); nt.links.new(mp.outputs[0], tx.inputs[0]); e.map = mp
            e.objs[0].parent = None
    def put(s, pos, rot, act="Idle", t=0., face="Normal", size=1.):
        s.t.put(pos, rot, size); a = s.w.act[act]; f0, f1 = a.frame_range
        s.arm.pose.apply_pose_from_action(a, evaluation_time=f0 + min(t * 24, f1 - f0) if act in ("Shoot_OneHanded", "Defeat") else f0 + (t * 24) % (f1 - f0))
        bpy.context.view_layer.update(); hb = s.arm.pose.bones["Head"]; H = s.arm.matrix_world @ hb.matrix @ hb.bone.matrix_local.inverted()
        M = H @ (s.arm.matrix_world.inverted() @ s.body.matrix_world); up = (M.to_3x3() @ V((0, 0, 1))).normalized(); nn = (M.to_3x3() @ V((0, -1, 0))).normalized(); x = up.cross(nn).normalized()
        for e, c, i in zip(s.eyes, s.at, s.EYES[face]):
            p = M @ c + nn * .0012 * size; k = .028 * size
            e.objs[0].matrix_world = Matrix.Translation(p) @ Matrix((x, up, nn)).transposed().to_4x4() @ Matrix.Scale(k, 4)
            e.map.inputs["Location"].default_value = ((i % 4) / 4, (1 - i // 4) / 2, 0); e.objs[0].hide_render = False
        return s
    def hide(s): s.t.hide(); [e.hide() for e in s.eyes]


# 横に寝ている食べ物を、見やすい向きに起こします
BASE = dict(fish=euler(90, 0, 0), mushroom=euler(-90, 0, 0))

class Food:
    """Prefab の食べ物を、長い辺が 1 になるようにそろえ、中心を原点に合わせます。"""
    def __init__(s, w, name):
        s.w, s.name = w, name; s.t = w.prefab(f"Food/{name}.prefab"); s.t.put((0, 0, 0)); bpy.context.view_layer.update()
        s.base = BASE.get(name, Quaternion());
        pts = [U.B2U @ o.matrix_world @ V(c) for o in s.t.objs if o.type == "MESH" and not o.hide_render for c in o.bound_box]
        lo, hi = [min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)]
        s.c = V([(a + b) / 2 for a, b in zip(lo, hi)]); s.long = max(b - a for a, b in zip(lo, hi)); s.dim = s.base @ V([(b - a) / s.long for a, b in zip(lo, hi)]); s.dim = V([abs(x) for x in s.dim])
        s.vis = [o for o in s.t.objs if not o.hide_render]; s.hide()
    def put(s, pos, size, rot=None):
        rot = (rot or Quaternion()) @ s.base; k = size / s.long
        s.t.root.matrix_basis = U.U2B @ Matrix.LocRotScale(V(pos) - rot @ (s.c * k), rot, V([a * k for a in s.t.scale]))
        for o in s.vis: o.hide_render = size < 1e-5
    def hide(s):
        for o in s.vis: o.hide_render = True


class Plaque:
    """絵馬です。原点は板の下の辺の真ん中で、棒が foot まで伸びます。"""
    def __init__(s, w, food):
        s.w = w; m = U.model(U.asset("ArtisticResources/Original/WishPlaque.fbx"))
        wood, nt, b = new_mat("PlaqueWood"); vc = nt.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "Color"
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1
        nt.links.new(vc.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = tuple(U.srgb(x) for x in (.96, .86, .68)) + (1,)
        nt.links.new(mx.outputs[2], b.inputs["Base Color"]); nt.links.new(mx.outputs[2], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = .18; b.inputs["Roughness"].default_value = .8
        s.board = w.mesh_part("WishPlaque", "Board", wood); s.stick = w.mesh_part("WishPlaque", "Stick", flat("Stick", (.62, .46, .28)))
        s.pic = w.card(outlined(ICON(food))); im = U.image(ICON(food)); k = min(.74 / im.size[0], .52 / im.size[1]); s.wh = (im.size[0] * k * 1.08, im.size[1] * k * 1.08)
    def put(s, pos, size, rot, foot=None, k=1.):
        k = max(k, 1e-5); pos = V(pos); sz = size * k
        s.board.put(pos, rot, sz)
        s.pic.put(pos + rot @ V((0, .33 * sz, .095 * sz)), rot @ yaw(180), (s.wh[0] * sz, s.wh[1] * sz, sz))
        if foot is not None:
            d = pos - V(foot); L = d.length
            s.stick.put(foot, V((0, 1, 0)).rotation_difference(d), (.03 * size, L + .03 * size, .03 * size))
        if k < 1e-3: s.hide()
    def hide(s): s.board.hide(); s.pic.hide(); s.stick.hide()

def outlined(path):
    """絵のまわりに、墨の縁取りを足します。"""
    from PIL import Image, ImageFilter
    out = os.path.join(tempfile.gettempdir(), "plaque_" + os.path.basename(path))
    im = Image.open(path).convert("RGBA"); im = im.resize((im.width * 3, im.height * 3), Image.LANCZOS)
    p = round(max(im.size) * .04); big = Image.new("RGBA", (im.width + 2 * p, im.height + 2 * p)); big.alpha_composite(im, (p, p))
    a = big.getchannel("A").filter(ImageFilter.MaxFilter(2 * (p // 2) + 1)).filter(ImageFilter.GaussianBlur(1.2))
    ink = Image.new("RGBA", big.size, (41, 28, 23, 255)); ink.putalpha(a); ink.alpha_composite(big); ink.save(out); return out


class FlyCloud:
    """飛雲です。FoodCloud.cs と同じく、頭の雲が食べ物を支え、尾が口まで伸びます。"""
    def __init__(s, w):
        mat = "Prefabs/Effects/FoodCloud.mat"; s.w = w
        s.head, s.tail = w.mesh_part("FoodCloud", "FoodCloud_Head", mat), w.mesh_part("FoodCloud", "FoodCloud_Tail", mat)
        s.wisps = [w.mesh_part("FoodCloud", "FoodCloud_Wisp", mat) for _ in range(8)]
    def ride(s, food_pos, food_h, width, rot, tail_to, opened=1., broken=0.):
        up = rot @ V((0, 1, 0)); bot = V(food_pos) - up * food_h * .5; k = smooth(opened)
        s.head.put(bot - up * width * .065, rot, max(1e-5, width * k * (1 - broken)))
        f = bot - up * width * .16; d = f - V(tail_to)
        if d.length > 1e-3 and k > .01: s.tail.put(f, look_rot(d, up), (width * k, width * k, d.length))
        else: s.tail.hide()
    def burst(s, pos, rot, width, age):
        if age is None or age < 0 or age > .9: [x.hide() for x in s.wisps]; return
        r = rnd(4); e = out_expo(age / .7)
        for i, x in enumerate(s.wisps):
            a = 2 * math.pi * i / len(s.wisps) + r.uniform(-.2, .2); d = V((math.cos(a), math.sin(a) * .8, r.uniform(-.5, .1)))
            x.put(V(pos) + rot @ (d * width * (.35 + 1.3 * e) * r.uniform(.8, 1.2)), rot @ euler(0, 0, r.uniform(-18, 18)), width * .42 * (1 - in_cubic(age / .9)) * r.uniform(.7, 1.1))
    def hide(s): s.head.hide(); s.tail.hide(); [x.hide() for x in s.wisps]


class Blossom:
    """正解の花です。金の輪が広がり、花と花びらが吹き上がります。"""
    def __init__(s, w, flowers=9, petals=26, ring=True, k=1.):
        s.k = k
        pal = "Prefabs/Effects/BlossomPetal.mat"
        s.f = [w.mesh_part("Blossom", "Flower", pal) for _ in range(flowers)]; s.p = [w.mesh_part("Blossom", "Petal", pal) for _ in range(petals)]
        s.ring = w.card(U.asset("ArtisticResources/Original/BlossomRing.png")) if ring else None
        if ring: tint(s.ring, (1, .74, .22), 1.6)
    def put(s, pos, size, age, seed=0):
        """size は、花が広がる半径（m）です。"""
        if age is None or age < 0 or age > 2.2: s.hide(); return
        r = rnd(seed + 11); pos = V(pos)
        for i, x in enumerate(s.f):
            a = 2 * math.pi * (i + r.random() * .5) / len(s.f); rad = size * r.uniform(.6, 1.35); h = size * r.uniform(.35, 1.5); t = clamp(age / r.uniform(.45, .7))
            e = out_cubic(t); q = pos + V((math.cos(a) * rad * e, h * e - size * .25 * max(0, age - .5) ** 2, math.sin(a) * rad * e))
            x.put(q, euler(-60 + r.uniform(-25, 25), math.degrees(-a) + 90 + age * r.uniform(-120, 120), 0), size * s.k * .27 * out_back(age / .22) * (1 - smooth((age - .9) / .5)) + 1e-6)
        for i, x in enumerate(s.p):
            a = r.uniform(0, 2 * math.pi); v = r.uniform(.5, 1.5) * size; up = r.uniform(.9, 2.2) * size; e = out_cubic(age / 1.1)
            q = pos + V((math.cos(a + age) * v * e, up * e - .55 * size * age ** 2 * r.uniform(.6, 1.2), math.sin(a + age) * v * e))
            x.put(q, euler(r.uniform(0, 360) + age * r.uniform(200, 520), r.uniform(0, 360) + age * 200, age * 150), size * s.k * r.uniform(.12, .2) * smooth(age / .08) * (1 - smooth((age - 1.2) / .9)) + 1e-6)
        if s.ring:
            t = age / .5; s.ring.put(pos + V((0, size * .06, 0)), euler(90, 0, 0), size * (.4 + 2.6 * out_expo(t)) if t < 1.2 else 0); s.ring.fade.default_value = .75 * clamp(1.2 - t)
    def hide(s): [x.hide() for x in s.f + s.p]; s.ring and s.ring.hide()


class Ink:
    """間違いの墨です。墨が板のように弾け、輪が広がり、しずくが落ちます。"""
    def __init__(s, w):
        A = "ArtisticResources/Original/"; s.w = w
        s.splash, s.ring = w.card(U.asset(A + "InkSplash.png"), (0, .5, .5, 1)), w.card(U.asset(A + "InkRing.png"))
        s.drops = [w.card(U.asset(A + ("InkDrop.png"))) for i in range(22)]
        for c in s.drops + [s.splash, s.ring]: tint(c, (.06, .05, .08))
    def put(s, pos, size, age):
        if age is None or age < 0: s.hide(); return
        r = rnd(3); pos = V(pos); q = look_rot(s.w.fwd); up = q @ V((0, 1, 0)); rt = q @ V((1, 0, 0)); near = -s.w.fwd * size * .3
        s.splash.put(pos + near + up * size * .25, q, size * 1.9 * out_back(age / .18, 1.2)); s.splash.fade.default_value = 1 - smooth((age - .7) / .8)
        s.ring.put(pos + V((0, size * .04, 0)), euler(90, 0, 0), size * (.5 + 3 * out_expo(age / .7))); s.ring.fade.default_value = clamp(1.1 - age / .9)
        for i, d in enumerate(s.drops):
            a = r.uniform(0, 2 * math.pi); v = r.uniform(.8, 2.4) * size; p = pos + near + (rt * math.cos(a) + up * (abs(math.sin(a)) * 1.2 + .2)) * v * out_cubic(age / .9) - V((0, 1.7 * size * age ** 2, 0))
            d.put(p, q @ euler(0, 0, r.uniform(0, 360)), size * r.uniform(.1, .34) * smooth(age / .05)); d.fade.default_value = clamp(1.6 - age * 1.2)
    def hide(s): [x.hide() for x in s.drops + [s.splash, s.ring]]


class Clouds:
    """島のまわりに浮かぶ雲です。"""
    def __init__(s, w, spots):
        s.c = [(w.mesh_part("Cloud", "Cloud_" + "ABC"[i % 3], "Prefabs/Fork/Cloud.mat"), V(p), k) for i, (p, k) in enumerate(spots)]
    def put(s, t=0.):
        for i, (x, p, k) in enumerate(s.c): x.put(p + V((math.sin(t * .4 + i) * .02, math.sin(t * .7 + i * 2) * .01, 0)), yaw(i * 137 % 360), k)
    def hide(s): [x.hide() for x, *_ in s.c]
