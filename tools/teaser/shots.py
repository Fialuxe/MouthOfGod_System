"""3D のカットです。1 コマずつ描きます。

使い方: python shots.py <出力先> [--size 1920x1080] [--spp 3] [--only 名前,名前] [--step 1] [--scene main|room|iso]
描き終わったコマは飛ばすので、途中で止めても続きから描けます。
"""
import argparse, sys, time
from props import *
import timeline as T

S = T.SPB
vec = lambda *a: V(a)
MOUTH_EYE, MOUTH_AT = vec(-.06, .66, -1.12), vec(-.02, .08, -.08)


class Stage:
    def __init__(s, scene):
        s.scene = scene; s.w = w = World(main=scene == "main", room=scene == "room")
        s.mouth = Mouth(w); s.all = [s.mouth]
        def add(x): s.all.append(x); return x
        s.food = {n: add(Food(w, n)) for n in (FOODS if scene != "room" else ["apple"])}
        s.cloud = [add(w.mesh_part("Cloud", "Cloud_A", "Prefabs/Fork/Cloud.mat")) for _ in range(9)]
        s.glow()
        if scene == "main":
            s.fly = [add(FlyCloud(w)) for _ in range(5)]; s.blossom = [add(Blossom(w)) for _ in range(3)]; s.big = add(Blossom(w, 16, 70, ring=False, k=.42)); s.ink = add(Ink(w))
            s.sky = Clouds(w, [(vec(-1.15, .0, -.35), .42), (vec(1.1, .12, .2), .5), (vec(-1.0, .3, .75), .5), (vec(.35, -.3, -.95), .4), (vec(.9, .42, 1.2), .6), (vec(-.4, .5, 1.5), .7), (vec(-.55, -.25, -.9), .3), (vec(.85, -.12, -.75), .35), (vec(1.6, .5, .9), .8), (vec(-1.7, .55, 1.0), .8)])
            s.plaque = {f: add(Plaque(w, f)) for f in ("pumpkin", "fish", "apple", "cow", "pig")}
            s.v = {v["node"].name: v for v in w.villagers}
            s.by_food = {}
            for st in w.steps:
                for h in st["helped"]:
                    v = next((v for v in w.villagers if v["node"] is h), None)
                    if v: s.by_food.setdefault(st["food"], v)
            w.show_node(w.miko, False)
        if scene != "iso": s.miko = add(Miko(w))
        if scene == "room": s.fork = add(make_fork(w))
        if scene == "iso":
            w.sc.render.film_transparent = True; w.sc.render.image_settings.color_mode = "RGBA"; w.light((.5, -1, .7), (1, .95, .88), 4); w.ambient((.8, .85, 1), .9)

    def glow(s):
        """フォークで刺す雲は、ゲームと同じように、内側から淡く光ります。"""
        m = flat("GlowCloud", (.96, .97, 1.), .9, .55); m.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1, .86, .62, 1)
        bb = [V(c) for c in s.cloud[0].objs[0].bound_box]; s.ck = 1 / (max(v.x for v in bb) - min(v.x for v in bb)) / abs(s.cloud[0].objs[0].matrix_basis.to_scale().x)
        for c in s.cloud: c.scale = V((s.ck,) * 3); c.objs[0].material_slots[0].material = m

    # --- 共通 ---
    def clear(s):
        for x in s.all: x.hide()
    def mood(s, k):
        """0 は飢えた村、1 は恵みの戻った村の光です。"""
        w = s.w; m = lambda a, b: tuple(lerp(x, y, k) for x, y in zip(a, b))
        w.sky_mix.inputs[7].default_value = m((.42, .40, .44), (1, 1, 1)) + (1,)
        w.light((.55, -1, .62), m((.92, .86, .82), (1, .93, .82)), lerp(2.3, 4.2, k)); w.ambient(m((.66, .68, .78), (.62, .78, 1.)), lerp(.62, .75, k))
    def village(s, b, done=None, cheer=None):
        """b 拍での村の様子です。届いた物から、戻ります。"""
        w = s.w; hit = done or T.HIT
        age = lambda f: (b - hit[f]) * S if f in hit and b >= hit[f] else None
        w.state(lambda st: age(st["food"]) if st["food"] else (9 if cheer else None))
        for f, v in s.by_food.items():
            a = age(f)
            if cheer or a is not None: w.pose(v, "Victory", (a or 0) + v["seed"] + (b * S if cheer else 0))
            else: w.pose(v, "Defeat", 1.2 + .08 * math.sin(b * 1.5 + v["seed"]))
        for v in w.villagers:
            if v not in s.by_food.values(): w.pose(v, "Victory" if cheer else "Idle", b * S + v["seed"])
        s.sky.put(b * S); w.set_time(b * S)
    def view(s, eye, at, fov, roll=0, **k): s.w.look(eye, at, fov, roll, **k)
    def shake(s, amp, b, at):
        """b が at を過ぎた直後だけ揺れる、短い揺れです。"""
        a = b - at
        if a < 0 or a > 1: return vec(0, 0, 0)
        e = amp * (1 - a) ** 3; return vec(math.sin(a * 47) * e, math.cos(a * 59) * e, 0)
    def mouth_view(s, push=0., fov=60, sh=vec(0, 0, 0)):
        d = (MOUTH_AT - MOUTH_EYE).normalized(); s.view(MOUTH_EYE + d * push + sh, MOUTH_AT + d * push + sh * .5, fov)
        return look_rot(s.w.fwd)
    def shot_food(s, name, i, src, dst, t, size, rot, arc=.22, tail=None, spin=0.):
        """src から dst へ飛ぶ食べ物と、飛雲です。t は 0〜1 です。"""
        t = clamp(t); p = src.lerp(dst, t) + vec(0, arc * 4 * t * (1 - t), 0); f = s.food[name]; c = s.fly[i]
        p2 = src.lerp(dst, max(0, t - .22)) + vec(0, arc * 4 * max(0, t - .22) * (1 - max(0, t - .22)), 0)
        if t >= 1: f.hide(); c.hide(); return p
        f.put(p, size, rot @ euler(spin * 40, 90 + spin * 160, 0)); c.ride(p, size * f.dim.y * .9, size * 1.5, rot, tail or p2, 1, 0); return p

    # --- 掴み ---
    def wake(s, b, t):
        s.mood(0); s.village(b); o = .52 * out_back((t * S - .55) / .55, 1.3) if t * S > .55 else .05 * smooth(t * S / .4) * abs(math.sin(t * 7))
        q = s.mouth_view(.16 * smooth(t / 4), 60); s.mouth.put(max(0, o) + .012 * math.sin(t * 2.2))
    def sad(s, b, t, food, eye, h=.105, fov=46):
        v = s.by_food[food]; p = v["pos"]; w = s.w; s.mood(0); s.village(b)
        w.pose(v, "Defeat", lerp(.75, 1.35, smooth(t)))
        f = v["node"].world.to_quaternion() @ vec(0, 0, 1); f.y = 0; r = vec(f.z, 0, -f.x); e = p + f * eye[0] + r * eye[1] + vec(0, eye[2], 0)
        e = e.lerp(p + vec(0, .08, 0), .12 * out_cubic(t)); s.view(e, p + vec(0, .100, 0), fov, 2.5 * (1 - t), fstop=2.2, focus=p + vec(0, .06, 0))
        bp = p - f * .035 + r * .035 + vec(0, h, 0); s.plaque[food].put(bp, .085, look_rot(e - bp) , foot=p - f * .02 + vec(0, .02, 0), k=out_back((t * S + .06) / .2))
    def sad_pumpkin(s, b, t): s.sad(b, t, "pumpkin", (.23, .06, .10))
    def sad_fish(s, b, t): s.sad(b, t, "fish", (.24, -.05, .09))
    def sad_apple(s, b, t): s.sad(b, t, "apple", (.23, .05, .10))
    def sad_cow(s, b, t): s.sad(b, t, "cow", (.24, .06, .10))

    # --- 稽古の部屋 ---
    def room_light(s, dark=False):
        if dark: s.w.light((.5, -1, .55), (1, .80, .60), 1.15); s.w.ambient((.52, .56, .95), .20)
        else: s.w.light((.35, -1, .75), (1, .92, .80), 3.0); s.w.ambient((.80, .84, 1), .55)
        s.w.sky_mix.inputs[7].default_value = (.15, .13, .25, 1) if dark else (1, 1, 1, 1)
    def miko_(s, b, t):
        s.room_light(); p = vec(-3.05, 1.36 + .015 * math.sin(t * 1.2) - .30 * (1 - out_back(t * S / .4, 1.4)), 1.35)
        e = p + vec(.02 + .05 * smooth(t / 4), .075, -.42 + .05 * out_cubic(t / 3)); s.view(e, p + vec(.11, .055, 0), 40, 2, fstop=2.0, focus=p)
        face = "Normal" if t < 2 else "Wink" if t < 3 else "Happy"; blink = .9 < t < 1.12
        s.miko.put(p, look_rot(vec(e.x, p.y, e.z) - p) @ euler(0, 6 * math.sin(t), 7 * out_back((t - 2) * S / .2) if t > 2 else 0), "Idle", t * S, "Sleep" if blink else face)
    def scroll(s, t, i, n):
        s.room_light(); x = (-1.62, -.58, .58, 1.62)[i]; k = out_expo(t * S / .35); c = vec(x, 1.42, 1.9)
        e = vec(x * .55 + .3, 1.38, .35).lerp(vec(x + .05, 1.40, .72), k) + vec(0, 0, .06 * t); s.view(e, c.lerp(vec(x, 1.40, 1.9), k), lerp(62, 50, k), 5 * (1 - k))
    def scroll1(s, b, t): s.scroll(t, 0, 2)
    def scroll2(s, b, t): s.scroll(t, 1, 2)
    def scroll3(s, b, t): s.scroll(t, 2, 1)
    def scroll4(s, b, t): s.scroll(t, 3, 1)
    CL = vec(0, 1.20, .15)
    def cloud_field(s, t, k0=1.):
        spots = [(0, 0, 0), (-.26, .05, .20), (.29, -.03, .24), (-.42, -.06, -.02), (.46, .08, .05), (.02, .13, .48), (-.62, .1, .4), (.7, -.02, .5), (.25, .2, .7)]
        for i, (c, p) in enumerate(zip(s.cloud, spots)):
            if i or k0: c.put(s.CL + vec(*p) + vec(0, .008 * math.sin(t * 2 + i), 0), yaw(190 + i * 40 if i else 180), .15 * (k0 if not i else 1))
    def pierce(s, b, t, hit=1., n=2.):
        s.room_light(True); d = vec(-.62, -.34, .55).normalized(); q = look_rot(d); go = in_cubic(t / hit) if t < hit else 1
        back = .26 * (1 - go) ** 1 if t < hit else -.018 * math.exp(-(t - hit) * 9) * math.cos((t - hit) * 30)
        lift = vec(-.02, .05, -.07) * in_out((t - hit - .35) / max(.2, n - hit - .35)) if t > hit + .35 else vec(0, 0, 0)
        tip = s.CL + d * .028 - d * back + lift; s.fork.put(tip, q, 1.15); hk = 1 + (.28 * math.exp(-(t - hit) * 6) * math.sin((t - hit) * 18) if t > hit else .04 * math.sin(t * 9)); s.cloud_field(b, 0)
        s.cloud[0].put(s.CL + lift, yaw(180), (.17 * hk, .17 / max(.6, hk), .17 * hk))
        e = vec(.10 - .05 * t, 1.235, -.24 + .07 * out_cubic(t / hit)) + s.shake(.006, t, hit); s.view(e, s.CL + vec(.03, .012, 0) + lift * .7, 46, -6 + 3 * t, fstop=1.6, focus=s.CL + lift)
    def bite(s, b, t, chomp=2., n=4.):
        s.room_light(True); e = vec(0, 1.34, -.62); s.view(e, vec(0, 1.22, .8), 62); q = look_rot(s.w.fwd); k = in_out(t / (chomp * .92))
        p = (e + q @ vec(.05, -.16, .85)).lerp(e + q @ vec(0, -.012, .10), k); d = (q @ vec(-.55, .50, -.70)).normalized(); s.cloud_field(b, 0)
        op = lerp(.62, .75, k) if t < chomp - .12 else lerp(.75, 0, in_cubic((t - chomp + .12) / .12)); jaw = 0 if t < chomp else .05 * max(0, math.sin((t - chomp) * math.pi * 2 - .3)) * (t > chomp + .3)
        if t < chomp: s.cloud[0].put(p, q @ yaw(180), .085 + .05 * (1 - k)); s.fork.put(p - d * .0, look_rot(d), 1.0)
        else: s.cloud[0].hide(); s.fork.hide()
        s.w.look(e + s.shake(.004, t, chomp), vec(0, 1.22, .8), 62); s.mouth.put(max(0, op) + jaw)
        if t > chomp: s.w.light((.35, -1, .75), (1, .7, .55), 3 * math.exp(-(t - chomp) * 2.5) + .5); s.w.ambient((1, .55, .5), .30)
    def pierce2(s, b, t): s.pierce(b, t + .55, 1., 2)
    def pierce3(s, b, t): s.pierce(b, t + .75, 1., 2)
    def bite2(s, b, t): s.bite(b, t * 1.0 + .0, .6, 1)
    def bite3(s, b, t): s.bite(b, t, .35, .5)

    # --- 食感と数字（背景は合成で敷きます） ---
    def iso(s, name, t, size=.30, rot=0., tilt=12):
        s.view((0, 0, -1), (0, 0, 0), 34); s.food[name].put((0, 0, 0), size, euler(tilt, rot, 0))
    def feel(s, b, t):
        i = max(k for k, x in enumerate(T.FEEL) if b >= x[0] - 1e-6); b0, n, _ = T.FEEL[i]; a = (b - b0) * S; e = out_back(a / .16, 2.6)
        s.iso(n, a, .34 * (.55 + .45 * e) * (1 + .06 * math.exp(-a * 8) * math.sin(a * 60)), (150 if n == 'fish' else 205) + (30 if n == 'fish' else 60) * out_expo(a / .5) + a * 40, 14)
    def numbers(s, b, t):
        i = min(3, int(t + 1e-6)); n = T.NUMBERS[i][3]; a = (t - i) * S; s.iso(n, a, .30 * out_back(a / .18, 2.2), 170 + 80 * out_expo(a / .4) + a * 50, 12)

    # --- 生む ---
    def gather(s, b, t):
        s.mood(0); s.village(b); k = smooth(t / 2); s.mouth_view(.16 - .05 * k, 60 - 6 * k); s.mouth.put(.012 + .05 * k + .012 * k * math.sin(t * 40)); s.w.sky_mix.blend_type = 'MIX'; s.w.sky_mix.inputs[7].default_value = (5 * k + .3, 2.7 * k + .15, .6 * k, 1)
        s.w.light((.2, -.25, -1), (1, .74, .35), 1 + 7 * k); s.w.ambient((1, .6, .35), .25 + .5 * k)
    TARGET = dict(apple=vec(-.42, .27, .22), pumpkin=vec(-.25, .15, -.42), fish=vec(.36, .11, -.40), cow=vec(.30, .14, .30), pig=vec(.45, .14, .38), tomato=vec(-.17, .13, -.47), shell=vec(.20, .13, -.42), mushroom=vec(-.22, .24, .40), chestnut=vec(-.44, .20, .42), carrot=vec(-.24, .13, -.45), turnip=vec(-.20, .13, -.40), shrimp=vec(.40, .11, -.36), sheep=vec(.24, .16, .36))
    SIZE = dict(apple=.13, pumpkin=.17, fish=.22, cow=.22, pig=.17, tomato=.13, shell=.12, mushroom=.12, chestnut=.10, carrot=.16, turnip=.14, shrimp=.14, sheep=.17)
    def launch(s, b, t, food, n, T0, land, i=0, opening=True):
        q = s.mouth_view(.16 + .05 * out_expo(t), 60 + 9 * math.exp(-t * 3), s.shake(.010, t, 0.)); src = V(s.w.eye) + q @ vec(.0, -.10, .16)
        o = .66 * out_back((t * S) / .16, 1.6) if opening else .6; s.mouth.put(o)
        k = (t - T0) / (land - T0); k = clamp(k) ** 1.25; dst = s.TARGET[food]
        p = s.shot_food(food, i, src, dst, k, lerp(s.SIZE[food] * 1.0, s.SIZE[food] * .8, k), q, .16, tail=src - q @ vec(0, .05, .1) if k < .5 else None, spin=k)
        s.fly[i].burst(src + q @ vec(0, .02, .12), q, .20, (t - T0) * S); return q
    def launch_apple(s, b, t):
        s.mood(.25 + .5 * out_cubic(t / 2)); s.village(b); s.launch(b, t, "apple", 2, 0, 2.6)
    def launch_pumpkin(s, b, t): s.mood(.8); s.village(b); s.launch(b, t, "pumpkin", 1, -.1, 1.25)
    def launch_pig(s, b, t): s.mood(1); s.village(b); s.launch(b, t, "pig", 1, -.1, 1.25)
    def launch_many(s, b, t):
        s.mood(1); s.village(b); q = s.launch(b, t, "cow", 1, -.1, 1.6)
        for i, f in enumerate(("fish", "pumpkin", "apple", "sheep")): s.shot_food(f, i + 1, V(s.w.eye) + q @ vec((i - 1.5) * .06, -.08, .16), s.TARGET[f], clamp((t - .12 * i) / 1.5) ** 1.2, s.SIZE[f] * .9, q, .16, spin=t)
    def land(s, b, t, food, eye, at=None, fov=44, roll=0, size=1.):
        """食べ物が届いて、恵みが戻るカットです。"""
        h = T.HIT[food] - (b - t); a = (t - h) * S; dst = s.TARGET[food]; v = s.by_food.get(food); at = at or vec(0, .05, 0)
        s.mood(1); s.village(b); e = dst + eye; c = dst + at; push = .10 * out_expo(max(0, t - h) * S / .5) - .05 * clamp(1 - t / max(h, .1))
        s.view(e.lerp(c, push) + s.shake(.010, t, h), c, fov, roll * (1 - .5 * t))
        r = look_rot(s.w.fwd); src = V(s.w.eye) + r @ vec(-.13 if roll > 0 else .13, -.09, .12)
        if t < h: s.shot_food(food, 0, src, dst, clamp(t / h) ** 1.3 if h > .5 else clamp(t / h), s.SIZE[food] * lerp(.55, .9, clamp(t / h)), r, .06, spin=t)
        else:
            s.arrive(food, dst, a, r); s.blossom[0].put(dst, .15 * size, a, seed=len(food))
            if v and food not in ("fish", "shrimp"): s.blossom[1].put(v["pos"] + vec(0, .02, 0), .10 * size, a - .12, seed=5)
            if v: s.w.pose(v, "Jump" if a < .5 else "Victory", a)
            if food in ("fish", "shrimp"): s.splash(dst, a)
    def splash(s, p, a):
        """水しぶきです。白い雲の粒を、輪のように跳ね上げます。"""
        for i, c in enumerate(s.cloud[:9]):
            g = 2 * math.pi * i / 9; r = .05 + .16 * out_cubic(a / .5); c.put(p + vec(math.cos(g) * r, .10 * math.sin(clamp(a / .55) * math.pi) + .005, math.sin(g) * r), yaw(-math.degrees(g)), .075 * (1 - smooth(a / .6)))
    def arrive(s, food, dst, a, r):
        """届いた食べ物が、1 度跳ねてから村に溶けます。"""
        s.food[food].put(dst + vec(0, .03 + .045 * math.sin(clamp(a / .5) * math.pi), 0), s.SIZE[food] * .85 * (1 - smooth((a - .35) / .3)) * (1 + .3 * math.exp(-a * 9)) + 1e-6, r @ yaw(90 + a * 260))
    def land_apple(s, b, t): s.land(b, t, "apple", vec(-.05, .16, -.50), vec(.03, -.03, 0), roll=-5)
    def land_pumpkin(s, b, t): s.land(b, t, "pumpkin", vec(.10, .14, -.42), roll=5)
    def land_fish(s, b, t): s.land(b, t, "fish", vec(-.12, .16, -.44), roll=5)
    def land_cow(s, b, t): s.land(b, t, "cow", vec(.12, .20, -.46), roll=-5)
    def land_carrot(s, b, t): s.land(b, t, "carrot", vec(-.16, .13, -.32), roll=7)
    def land_turnip(s, b, t): s.land(b, t, "turnip", vec(.22, .15, -.30), roll=-7)
    def land_shrimp(s, b, t): s.land(b, t, "shrimp", vec(.14, .15, -.38), roll=7)
    def land_sheep(s, b, t): s.land(b, t, "sheep", vec(-.14, .18, -.36), roll=-7)
    def land_pig(s, b, t): s.land(b, t, "pig", vec(.05, .17, -.42), roll=6)
    def orbit_view(s, a, r, h, at=vec(0, .08, 0), fov=46, roll=0): s.view(at + vec(math.sin(math.radians(a)) * r, h, -math.cos(math.radians(a)) * r), at, fov, roll)
    def rise(s, b, t):
        s.mood(1); s.village(b); k = out_expo(t / 1.6); s.orbit_view(lerp(-60, -18, k) + 4 * t, lerp(.75, 1.5, k), lerp(.22, .72, k), fov=48, roll=4 * (1 - k)); s.big.put(vec(0, .15, 0), .5, t * S)
    def chase(s, b, t):
        """食べ物の後ろを、口から村まで追いかけます。"""
        s.mood(1); s.village(b); h = 3.; src, dst = vec(.12, .78, -1.42), s.TARGET["tomato"]; g = lambda k: src.lerp(dst, k) + vec(.16 * math.sin(k * math.pi), .10 * math.sin(k * math.pi), 0)
        k = lerp(.02, 1, clamp(t / h) ** 1.15); p = g(k); d = (g(min(1, k + .02)) - g(k - .02)).normalized(); r = look_rot(d)
        if t < h:
            s.food["tomato"].put(p, .12, r @ euler(t * 200, 20, 0)); s.fly[0].ride(p, .11, .19, r, p - d * .22); s.view(p - d * .34 + vec(0, .075, 0) + s.shake(.004, t % .5, 0), p + d * .3, 74, 10 * math.sin(k * math.pi * 2))
            s.hold = (V(s.w.eye), dst + vec(0, .05, 0))
        else:
            a = (t - h) * S; s.view(dst + vec(-.02, .19, -.34) + s.shake(.014, t, h) - vec(0, 0, .16 * out_expo(a / .5)), dst + vec(0, .05, 0), lerp(74, 52, out_expo(a / .4))); s.arrive("tomato", dst, a, yaw(0)); s.blossom[0].put(dst, .19, a, 2); v = s.by_food["tomato"]; s.blossom[1].put(v["pos"], .12, a - .15, 7); s.big.put(dst, .3, a - .05, 9)
    def combo(s, b, t):
        s.mood(1); s.village(b); q = s.mouth_view(.24 + .03 * t, 58); s.mouth.put(.72 + .02 * math.sin(t * 6)); src = V(s.w.eye) + q @ vec(0, -.10, .14)
        for i, f in enumerate(("shell", "mushroom", "chestnut")):
            h = T.HIT[f] - (b - t); g = (t - h + 1.05) / 1.05
            if 0 < g < 1: s.shot_food(f, i, src, s.TARGET[f], g ** 1.1, s.SIZE[f], q, .07, spin=g)
            elif g >= 1: s.blossom[i].put(s.TARGET[f], .17, (t - h) * S, i)
    def wrong(s, b, t):
        h = T.WRONG - (b - t); a = (t - h) * S; dst = vec(.33, .12, -.34); s.mood(1 - .35 * smooth((t - h) / .3) if t > h else 1); s.village(b)
        k = clamp(t / h); s.view(vec(.18, .34, -.86) + vec(0, 0, .10 * smooth(max(0, t - h) / 3)) + s.shake(.012, t, h), vec(.31, .13, -.30), 42, 0 if t < h else -4)
        r = look_rot(s.w.fwd)
        if t < h: s.shot_food("pig", 0, V(s.w.eye) + r @ vec(-.13, -.08, .14), dst, k ** 1.2, .16, r, .06, spin=k)
        else:
            s.ink.put(dst, .20, a)
            for n in ("Pirate_Female", "Pirate_Male", "OldClassy_Female", "Viking_Male (1)", "Viking_Male", "VikingHelmet"): s.w.pose(s.v[n], "RecieveHit" if a < .45 else "Defeat", a if a < .45 else a - .45)
    def rain(s, b, t):
        s.mood(1); s.village(b, cheer=True); s.orbit_view(20 + 14 * t, 1.18 + .1 * t, .50 + .08 * t, fov=52, roll=-5)
        fs = ["apple", "pumpkin", "fish", "cow", "carrot"]; q = look_rot(s.w.fwd)
        for i, f in enumerate(fs):
            g = (t - .22 * i + .5) / .9; d = s.TARGET[f]
            if 0 < g < 1: s.shot_food(f, i, d + vec(-.5, 1.0, -.5), d, g, s.SIZE[f], q, 0, spin=g)
        for i, f in enumerate(("apple", "fish", "cow")): s.blossom[i].put(s.TARGET[f], .2, (t - (.4 + .44 * i)) * S, i)
    ORDER = ["pumpkin", "carrot", "turnip", "tomato", "fish", "shell", "shrimp", "pig", "sheep", "cow", "mushroom", "chestnut", "apple"]
    def timelapse(s, b, t):
        """飢えた村から、13 の願いが 1 つずつかなうまでを、1 周しながら見せます。"""
        done = {f: (b - t) + .5 * i + .5 for i, f in enumerate(s.ORDER)}; n = sum(b >= v for v in done.values()); s.mood(smooth(t / 6)); s.village(b, done)
        e = out_cubic((t * 2) % 1); a = -75 + 150 * (int(t * 2) + e) / 16; s.orbit_view(a, 1.12 - .02 * t, .46 + .02 * t, vec(0, .10, 0), 50, 3)
        last = [f for f in s.ORDER if b >= done[f]][-3:]
        for i, f in enumerate(last): s.blossom[(n - len(last) + i) % 3].put(s.TARGET[f], .15, (b - done[f]) * S, i)
    def orbit(s, b, t):
        s.mood(1); s.village(b, cheer=True); k = smooth(t / 4); s.orbit_view(lerp(-52, 42, k), lerp(1.0, 1.30, k), lerp(.26, .56, k), vec(0, .12, 0), 50, 4 - 8 * k); s.big.put(vec(0, .12, .0), .62, t * S * .8 + .05, 1); s.blossom[0].put(vec(-.3, .13, -.4), .25, t * S - .25, 2); s.blossom[1].put(vec(.3, .13, .3), .25, t * S - .5, 3)
    def joy(s, b, t, names, dist, side, h, fov=44):
        """喜ぶ村人の正面から、低い位置で見上げます。"""
        s.mood(1); s.village(b, cheer=True); v = s.v[names[0]]; p = v["pos"]; f = v["node"].world.to_quaternion() @ vec(0, 0, 1); f.y = 0; f.normalize(); r = vec(f.z, 0, -f.x)
        for i, n in enumerate(names): s.w.pose(s.v[n], "Jump" if i % 2 == 0 else "Victory", (t * S + .12 * i) % .8)
        s.view(p + f * (dist - .03 * t) + r * side + vec(0, h, 0), p + vec(0, .065, 0), fov, 5 - 4 * t, fstop=3.2, focus=p + vec(0, .06, 0)); s.blossom[0].put(p - f * .16, .16, t * S + .12, len(names[0]))
    def joy_village(s, b, t): s.joy(b, t, ["Worker_Male", "Casual_Female", "Worker_Female"], .23, .06, .10)
    def joy_sea(s, b, t): s.joy(b, t, ["Pirate_Male", "Pirate_Female"], .23, -.05, .07)
    def joy_mount(s, b, t): s.joy(b, t, ["Cowboy_Male"], .22, .06, .06)
    def joy_miko(s, b, t):
        s.mood(1); s.village(b, cheer=True); p = vec(-.02, .62, -.35); e = p + vec(.10, .03, -.62); s.view(e, p + vec(0, .02, 0), 42, -3); s.miko.put(p + vec(0, .03 * abs(math.sin(t * 3)), 0), look_rot(vec(e.x, p.y, e.z) - p), "Idle", t * S, "Happy" if t < .5 else "Love"); s.blossom[0].put(p - vec(0, .2, 0), .25, t * S + .2, 4)
    def close(s, b, t):
        s.mood(1); s.village(b, cheer=True); k = smooth(t / 3); s.mouth_view(lerp(.62, .0, k), lerp(46, 62, k), s.shake(.012, t, 3)); op = .95 if t < .4 else lerp(.95, .60, smooth((t - .4) / 2.2)); op = op if t < 2.78 else lerp(.60, 0, in_cubic((t - 2.78) / .22)); s.mouth.put(max(0, op)); s.big.put(vec(0, .12, 0), .5, t * S, 3)
        if t > 3: s.w.light((.35, -1, .75), (1, .7, .55), 3 * math.exp(-(t - 3) * 3)); s.w.ambient((1, .5, .45), .28 * math.exp(-(t - 3) * 2) + .02)

    def draw(s, cut, b):
        b = max(b, cut[0]); s.clear(); s.w.sky_mix.blend_type = 'MULTIPLY'; getattr(s, "miko_" if cut[2] == "miko" else cut[2])(b, b - cut[0])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--size", default="1920x1080"); ap.add_argument("--spp", type=int, default=3); ap.add_argument("--only"); ap.add_argument("--step", type=int, default=1); ap.add_argument("--scene")
    A = ap.parse_args(); os.makedirs(A.out, exist_ok=True); wd, ht = map(int, A.size.split("x"))
    if not A.scene:  # Blender の物は舞台をまたげないので、舞台ごとに別のプロセスで描きます
        import subprocess
        for k in ("iso", "room", "main"): subprocess.run([sys.executable, *sys.argv, "--scene", k], check=True)
        sys.exit()
    for scene in [A.scene]:
        todo = [(f, c) for c in T.CUTS if c[3] == scene and (not A.only or c[2] in A.only.split(",")) for f in list(T.frames(c))[::A.step] if not os.path.exists(f"{A.out}/{f:05d}.png")]
        if not todo: continue
        st = Stage(scene); t0 = time.time()
        for i, (f, c) in enumerate(todo):
            st.draw(c, T.beat(f)); tmp = f"{A.out}/.tmp_{scene}.png"; st.w.render(tmp, wd, ht, A.spp); os.replace(tmp, f"{A.out}/{f:05d}.png")
            if i % 20 == 0: print(f"PROG {scene} {c[2]} {i + 1}/{len(todo)} {(time.time() - t0) / (i + 1):.2f}s/frame", flush=True)
