"""ゲームの中のカットです。Unity のシーンから組み立てた村と稽古の間を、新しいカメラで撮ります。"""
import plan as P
from shots import *
S = P.SPB
HERE = os.path.dirname(os.path.abspath(__file__))


def flame_mat():
    """WrongFoodFlame の色の帯を、上に行くほど透ける炎にします。"""
    m, nt, b = new_mat("Honoo"); N, L = nt.nodes.new, nt.links.new; tc = N("ShaderNodeTexCoord"); sp = N("ShaderNodeSeparateXYZ"); L(tc.outputs["Generated"], sp.inputs[0]); r = N("ShaderNodeValToRGB"); e = r.color_ramp.elements
    e[0].position, e[0].color = 0, (1, .62, .16, 1); e[1].position, e[1].color = 1, (.55, .015, .01, 1); x = e.new(.45); x.color = (1, .20, .02, 1); em = N("ShaderNodeEmission"); em.inputs[1].default_value = 2.2; L(r.outputs[0], em.inputs[0]); L(em.outputs[0], nt.nodes["Material Output"].inputs[0]); m["up"] = 1; return m, sp, r, L


class Broken:
    """割れた絵馬です。絵は板に直接写します。"""
    def __init__(s, w, food):
        m = U.model(os.path.join(HERE, "broken", "WishPlaqueBroken.fbx")); s.whole = Plaque(w, food); mat = s.whole.board.objs[0].material_slots[0].material.copy(); nt = mat.node_tree; L = nt.links.new; bs = nt.nodes["Principled BSDF"]; wh = s.whole.wh
        tc, mp, tx, mz = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeMix"); mp.inputs["Scale"].default_value = (1 / wh[0], 1 / wh[1], 1); mp.inputs["Location"].default_value = (.5, .5 - .33 / wh[1], 0); tx.image = U.image(outlined(ICON(food))); tx.extension = "CLIP"; mz.data_type = "RGBA"
        src = bs.inputs["Base Color"].links[0].from_socket; L(tc.outputs["Object"], mp.inputs[0]); L(mp.outputs[0], tx.inputs[0]); L(src, mz.inputs[6]); L(tx.outputs[0], mz.inputs[7]); L(tx.outputs[1], mz.inputs[0]); L(mz.outputs[2], bs.inputs["Base Color"]); L(mz.outputs[2], bs.inputs["Emission Color"]); s.h = []
        for part in ("Right", "Left"):
            o = next(o for o in m.all if m.name[o] == part); e = bpy.data.objects.new(part, None); w.coll.objects.link(e); c = bpy.data.objects.new(part, o.data.copy()); w.coll.objects.link(c); c.parent = e; c.matrix_basis = U.MIRROR @ Matrix.Scale(m.file_scale(), 4); c.data.materials.clear(); c.data.materials.append(mat); s.h.append(Thing(e, [c], V((1, 1, 1))))
    def put(s, pos, size, rot, foot, ground, q):
        """q は割れてからの秒数です。動きの長さは WishPlaque.cs に合わせています。"""
        if q < 0: [x.hide() for x in s.h]; s.whole.put(pos, size, rot, foot); return
        s.whole.hide(); k = smooth(q / .10); f = clamp((q - .6) / .5); fy = f * f
        for h, sg in zip(s.h, (-1, 1)):
            c = V((sg * .27, .36, 0)) * size; a = 5.5 * k * -sg * (1 - f); tip = Quaternion((1, 0, 0), math.radians(-84 * fy)); r = rot @ yaw(sg * 24 * f) @ tip @ euler(0, 0, a); g = V((pos.x, ground + .006, pos.z)) + rot @ (V((sg * (.27 + .4 * .5), 0, 0)) * size); mid = (V(pos) + rot @ (c + V((sg * .02 * k * size, 0, 0)))).lerp(g, f); mid.y = lerp((V(pos) + rot @ c).y, ground + .006, fy); h.put(mid - r @ c, r, size)
    def hide(s): s.whole.hide(); [x.hide() for x in s.h]


class Game(Stage):
    def __init__(s, scene):
        super().__init__(scene); s.spp = 3
        if scene == "main":
            s.ema = Broken(s.w, "apple"); s.all.append(s.ema); m, sp, r, L = flame_mat(); L(sp.outputs[2], r.inputs[0])
            s.fire = [s.w.mesh_part("WrongFoodFlame", "Flame_" + "ABC"[i % 3], m) for i in range(5)]; s.all += s.fire; s.hero = s.by_food["apple"]
            for o in s.food["apple"].t.objs:
                for sl in getattr(o, "material_slots", []):
                    m = sl.material and sl.material.copy()
                    if not m: continue
                    q = m.node_tree.nodes.get("Principled BSDF"); i = q.inputs["Base Color"]; e = q.inputs["Emission Color"]
                    hs = m.node_tree.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = 1.5; hs.inputs["Value"].default_value = 1.25
                    if i.links: m.node_tree.links.new(i.links[0].from_socket, hs.inputs["Color"])
                    else: hs.inputs["Color"].default_value = i.default_value
                    m.node_tree.links.new(hs.outputs[0], i); m.node_tree.links.new(hs.outputs[0], e); q.inputs["Emission Strength"].default_value = .45; sl.link = "OBJECT"; sl.material = m; s.glowl = bpy.data.objects.new("hi", bpy.data.lights.new("hi", "POINT")); s.w.coll.objects.link(s.glowl); s.glowl.data.color = (1, .42, .12); s.glowl.data.shadow_soft_size = .02
    def face(s, v):
        f = v["node"].world.to_quaternion() @ vec(0, 0, 1); f.y = 0; f.normalize(); return f, vec(f.z, 0, -f.x)
    def ground_y(s, p): return p.y

    # --- 一 願い ---
    def hush(s, b, t):
        """飢えた村の中を、低い目線で進みます。"""
        s.mood(0); s.village(b, P.NONE); k = t / 4; e = vec(-.02, .175, -.80).lerp(vec(-.13, .165, -.66), k); s.view(e, vec(-.27, .135, -.30), 38, 1.5 - 2 * k, fstop=2.4, focus=vec(-.18, .13, -.38))
    def hero_ema(s, t, q=-1, rot=None, lift=0.):
        p = s.hero["pos"]; f, r = s.face(s.hero); bp = p + f * .045 + r * .058 + vec(0, .062 + lift, 0); eye = s.w.eye; d = eye - bp; d.y *= .3; s.ema.put(bp, .080, rot or look_rot(d), p + f * .045 + r * .058 + vec(0, .004, 0), p.y, q)
    def wish(s, b, t):
        """りんごを願う村人です。絵馬から顔へ、ピントが移ります。"""
        s.mood(.05); s.village(b, P.NONE); p = s.hero["pos"]; f, r = s.face(s.hero); k = smooth(t / 4); s.w.pose(s.hero, "Idle", t * S * .5); g = smooth((t - 1.5) / 1.1)
        e = p + f * lerp(.30, .245, k) + r * lerp(.13, .06, k) + vec(0, lerp(.085, .072, k), 0); s.view(e, p + r * .022 + vec(0, .072, 0), 36, 0, fstop=1.6, focus=(p + f * .05 + r * .06 + vec(0, .08, 0)).lerp(p + vec(0, .1, 0), g)); s.hero_ema(t)

    # --- 稽古の間 ---
    def greet(s, b, t):
        """巫女です。後ろに掛け軸が見えます。"""
        s.room_light(); p = vec(-.40, 1.22 + .012 * math.sin(t * 1.5), .75); e = vec(-.30 + .06 * t, 1.33, -.02); s.view(e, p + vec(.16, .10, 0), 40, 0, fstop=3.2, focus=p); face = "Sleep" if .7 < t < .95 else "Normal" if t < 1.4 else "Happy"; bow = 16 * math.sin(math.pi * clamp((t - .1) / 1.1)); s.miko.put(p, look_rot(vec(e.x, p.y, e.z) - p) @ euler(bow, 0, 0), "Idle", t * S, face)
    def scrolls(s, b, t):
        """4 本の掛け軸の前を、止まらずに横切ります。"""
        s.room_light(); k = in_out(t / 2.5) * .75 + .25 * t / 2.5; x = lerp(-1.35, 1.35, k); s.view(vec(x * .86, 1.38, .30), vec(x, 1.43, 1.9), 50, 2 - 4 * k)
    def stab(s, b, t):
        """雲を刺します。真横から撮ります。"""
        h = 1.5; s.room_light(True); d = vec(-.86, -.18, .30).normalized(); q = look_rot(d); go = in_cubic(clamp((t + .1) / (h + .1))); lift = vec(.03, .07, -.06) * in_out((t - h - .45) / 1.1); back = .30 * (1 - go) if t < h else -.016 * math.exp(-(t - h) * 8) * math.cos((t - h) * 28)
        s.cloud_field(b, 0); s.fork.put(s.CL + d * .030 - d * back + lift, q, 1.2); hk = 1 + (.26 * math.exp(-(t - h) * 5) * math.sin((t - h) * 16) if t > h else .03 * math.sin(t * 8)); s.cloud[0].put(s.CL + lift, yaw(200), (.18 * hk, .18 / max(.6, hk), .18 * hk))
        s.view(vec(-.10 + .02 * t, 1.17, -.46 + .03 * t) + s.shake(.005, t, h), s.CL + vec(.045, .012, 0) + lift * .6, 32, 0, fstop=1.8, focus=s.CL + lift)

    # --- 二 間違い ---
    def fire_at(s, p, a, k=1.):
        up = smooth(a / .25) * (1 - smooth((a - 2.0) / .6)); s.glowl.location = U.U2B @ (p + vec(0, .06, 0)); s.glowl.data.energy = .10 * up * (1 + .3 * math.sin(a * 31))
        for i, x in enumerate(s.fire):
            g = i * 1.257 + .4; r = .018 * k * (i > 0); fl = 1 + .22 * math.sin(a * 17 + i * 2.1) + .12 * math.sin(a * 29 + i); x.put(p + vec(math.cos(g) * r, 0, math.sin(g) * r), euler(6 * math.sin(a * 11 + i), i * 72 + a * 40, 5 * math.cos(a * 13 + i)), (.075 * k * up, .135 * k * up * fl * (1 if i == 0 else .72), .075 * k * up) if up > .01 else 0)
    def off(s):
        if s.scene == "main": s.glowl.data.energy = 0
    def burn(s, b, t):
        """違う食べ物が届き、燃えます。絵馬が割れ、村人が倒れ始めます。"""
        h = P.WRONG - (b - t); a = (t - h) * S; p = s.hero["pos"]; f, r = s.face(s.hero); s.mood(lerp(.45, .1, smooth(a / .5))); s.village(b, P.NONE); dst = p + f * .095 - r * .045 + vec(0, .004, 0); e = p + f * .33 + r * .02 + vec(0, .115, 0) - f * .02 * t
        s.view(e + s.shake(.006, t, h), p + f * .03 + vec(0, .062, 0), 42, -2 if t > h else 0, fstop=3.2, focus=p + f * .05 + vec(0, .06, 0))
        s.w.pose(s.hero, "Jump" if .7 < t < h else "Idle" if t < h else "RecieveHit" if a < .4 else "Defeat", (t * S) % .8 if t < h else a if a < .4 else a - .4); s.hero_ema(t, a - .2 if a > 0 else -1)
        if t < h: k = clamp(t / h); s.shot_food("chestnut", 0, dst + vec(0, .42, 0) + f * .25 - r * .12, dst + vec(0, .03, 0), k ** 1.3, .050, look_rot(-f), .04, spin=k)
        else: s.food["chestnut"].put(dst + vec(0, .026 + .014 * abs(math.sin(a * 9)) * math.exp(-a * 5), 0), .050 * (1 - .8 * smooth((a - 1.6) / .9)), yaw(40 + 60 * a)); s.fire_at(dst, a, .8)
    def fall(s, b, t):
        """倒れた村人と、割れて落ちた絵馬です。カメラは静かに離れます。"""
        s.mood(-.0); s.village(b, P.NONE); p = s.hero["pos"]; f, r = s.face(s.hero); s.w.pose(s.hero, "Defeat", 1.0 + t * S * .5); e = p + f * (.20 + .035 * t) + r * .11 + vec(0, .10 + .035 * t, 0); s.view(e, p + f * .02 + vec(0, .03, 0), 40, 3, fstop=2.4, focus=p + f * .03 + vec(0, .03, 0)); s.hero_ema(t, 2.0, look_rot(f))

    # --- 四 恵み ---
    def descend(s, b, t):
        """村人の目線です。空から、りんごが降りてきます。"""
        s.mood(.25 + .3 * t); s.village(b); p = s.hero["pos"]; f, r = s.face(s.hero); s.w.pose(s.hero, "Idle", t * S); e = p - f * .16 + r * .045 + vec(0, .045, 0); k = clamp((t + .15) / 2.4); dst = p + f * .11 + vec(0, .16, 0); src = p + f * .75 + r * .12 + vec(0, .95, 0)
        q = src.lerp(dst, k ** .8); s.view(e, (p + f * .10 + vec(0, .135, 0)).lerp(q, .5), 58, 4 - 3 * t); c = look_rot(s.w.fwd); s.food["apple"].put(q, .13, c @ euler(t * 60, 30 + t * 90, 0)); s.fly[0].ride(q, .12, .20, look_rot(vec(-f.x, 0, -f.z)), src + vec(0, .2, 0) + f * .2, 1, 0); s.big.put(p + f * .3 + vec(0, .35, 0), .34, t * S * .5 + .15, 5)
    def seal_view(s, v): pass
    def clear_view(s):
        """主役の手前に生える木を隠します。生えた木が、カメラとの間に入るためです。"""
        p = s.hero["pos"]; f, _ = s.face(s.hero)
        for st in s.w.steps:
            if st["food"] in ("apple", "chestnut", "mushroom"):
                for n in st["kids"]:
                    for q in n.walk():
                        for o in s.w.main.objs.get(q, []):
                            c = U.B2U @ (o.matrix_world @ (sum((V(x) for x in o.bound_box), V()) / 8)); d = c - p; d.y = 0
                            if d.dot(f) > -.015 and d.length < .45 and abs(d.dot(vec(f.z, 0, -f.x))) < .02 + .45 * max(0, d.dot(f)) + .06: o.hide_render = True
    def carry(s, food, src, dst, g, size, rot, arc, tail_to=None, spin=0.):
        """飛雲に乗って飛ぶ食べ物です。尾は、口を離れるまでだけ見せます。"""
        p = src.lerp(dst, g) + vec(0, arc * 4 * g * (1 - g), 0); f = s.food[food]; f.put(p, size, rot @ euler(spin * 30, 90 + spin * 120, 0)); s.fly[0].ride(p, size * f.dim.y * .9, size * 1.15, rot, tail_to or src, 1, 0)
        if tail_to is None: s.fly[0].tail.hide()
        return p
    def give(s, b, t, food, eye, at, fov, land=None, size=None):
        """食べ物が静かに降り、村に戻ります。模型のように、手前と奥をぼかします。"""
        h = P.HIT[food] - (b - t); a = (t - h) * S; v = s.by_food[food]; p = v["pos"]; f, r = s.face(v); dst = land or s.TARGET[food]; s.mood(1 if food != "apple" else lerp(.7, 1, smooth(t / 1.4))); s.village(b); k = smooth(t / (4 if food == "apple" else 3)); E, A_ = eye(p, f, r, k), at(p, f, r, k); s.view(E + s.shake(.006, t, h), A_, fov, 0, fstop=4., focus=p + vec(0, .06, 0) if a > -.1 else dst)
        s.w.pose(v, "Idle" if a < 0 else "Jump" if a < 1.1 else "Victory", max(0, a) % .8 if a < 1.1 else a); sz = size or s.SIZE[food] * .75; c = look_rot(vec(s.w.fwd.x, 0, s.w.fwd.z))
        if a < 0: g = clamp(t / h); s.carry(food, E + (A_ - E) * .15 + vec(0, .12, 0), dst + vec(0, .03, 0), g ** 1.2, sz, c, .05, spin=g * .6)
        else:
            s.food[food].put(dst + vec(0, .03 + .05 * math.sin(clamp(a / .5) * math.pi), 0), sz * (1 + .3 * math.exp(-a * 9)) * (1 - smooth((a - .55) / .35)) + 1e-6, c @ yaw(60 + 120 * a)); s.blossom[0].put(dst, .15, a, seed=len(food)); s.blossom[1].put(p + vec(0, .02, 0), .10, a - .18, seed=5)
            if food == "fish": s.splash(dst, a)
            if food == "apple": s.clear_view()
    def give_apple(s, b, t): s.give(b, t, "apple", lambda p, f, r, k: p + f * (.34 + .06 * k) + r * .06 + vec(0, .10 + .05 * k, 0), lambda p, f, r, k: p + f * .04 + vec(0, .075 + .02 * k, 0), 44, s.hero["pos"] + s.face(s.hero)[0] * .085 - s.face(s.hero)[1] * .035, .06)
    def give_fish(s, b, t): s.give(b, t, "fish", lambda p, f, r, k: vec(.36 - .16 * k, .24 + .03 * k, -1.02), lambda p, f, r, k: vec(.35, .13, -.42), 34)
    def give_pumpkin(s, b, t): s.give(b, t, "pumpkin", lambda p, f, r, k: vec(-.40 + .18 * k, .27, -.92), lambda p, f, r, k: vec(-.25, .14, -.40), 34)
    def give_cow(s, b, t): s.give(b, t, "cow", lambda p, f, r, k: vec(.98, .34, .62 - .22 * k), lambda p, f, r, k: vec(.34, .15, .29), 34)
    def seasons(s, b, t):
        """飢えた村に、願いが 1 つずつ戻ります。空高くから、らせんを描いて降ります。"""
        done = P.WISH; n = sum(b >= v for v in done.values()); s.mood(smooth((t - 2) / 7)); s.village(b, done); k = smooth(clamp((t - .6) / 11.4)) * .8 + .2 * t / 12; a = lerp(-150, 62, k); s.orbit_view(a, lerp(1.15, 1.22, k), lerp(1.25, .42, k), vec(0, .08, 0), lerp(46, 48, k), 0)
        last = [f for f in P.ORDER if b >= done[f]][-3:]
        for i, f in enumerate(last): s.blossom[(n - len(last) + i) % 3].put(s.TARGET[f], .16, (b - done[f]) * S, i)
    def crane(s, b, t):
        s.mood(1); s.village(b, cheer=True); k = smooth(t / 5); s.orbit_view(62 + 46 * t / 5, lerp(.95, 1.45, k), lerp(.22, .62, k), vec(0, .13, 0), 44, 0); s.big.put(vec(0, .12, 0), .62, t * S * .8 + .05, 1)
    def joy_apple(s, b, t):
        """最初の村人が、踊ります。"""
        s.mood(1); s.village(b, cheer=True); p = s.hero["pos"]; f, r = s.face(s.hero); s.w.pose(s.hero, "Jump" if t < 1 else "Victory", (t * S * 1.1) % .8); s.view(p + f * (.27 - .02 * t) - r * .05 + vec(0, .085, 0), p + vec(0, .070, 0), 38, 3 - 3 * t, fstop=2.4, focus=p + vec(0, .07, 0)); s.blossom[0].put(p - f * .12, .16, t * S + .15, 5); s.w.ambient((.80, .88, 1.), 1.35); s.clear_view(); s.food["apple"].put(p + f * .03 + r * .055 + vec(0, .022, 0), .045, yaw(40))
    def at(s, t, name, eye):
        """体験者の目の高さから、台を見下ろします。口から出た食べ物が、雲に乗って飛びます。"""
        food = P.SAME[name]; h = P.SAME_HIT; a = (t - h) * S; dst = s.TARGET[food]; v = s.by_food[food]; s.mood(1); s.village(t, {food: h}); k = smooth(t / 3); E = vec(*eye); A_ = dst + vec(0, .02, 0); E = E.lerp(A_, .34 * out_cubic(clamp((t - .15) / 1.7)) + .03 * k); s.view(E + s.shake(.008, t, h), A_, 44, 0, fstop=9., focus=dst); c = look_rot(s.w.fwd); src = V(s.w.eye) + c @ vec(0, -.085, .20); sz = s.SIZE[food] * .72
        if a < 0: g = clamp((t - .1) / (h - .1)); s.carry(food, src, dst + vec(0, .03, 0), g ** 1.35, lerp(.08, sz, g), c, .08, src - c @ vec(0, .05, .1) if g < .45 else None, spin=g)
        else: s.arrive(food, dst, a, yaw(0)); s.blossom[0].put(dst, .12, a, 3); s.blossom[1].put(v["pos"] + vec(0, .02, 0), .10, a - .15, 5); s.w.pose(v, "Jump" if a < 1. else "Victory", a % .8); food == "fish" and s.splash(dst, a)
    def at_mount(s, b, t): s.at(t, "at_mount", (-1.05, .72, .86))
    def at_village(s, b, t): s.at(t, "at_village", (-.62, .72, -1.18))
    def at_sea(s, b, t): s.at(t, "at_sea", (.72, .72, -1.18))
    def at_grass(s, b, t): s.at(t, "at_grass", (1.20, .72, .72))
    def draw(s, name, b, b0): s.clear(); s.off(); s.w.sky_mix.blend_type = "MULTIPLY"; s.w.set_time(b * S); getattr(s, name)(b, b - b0)
