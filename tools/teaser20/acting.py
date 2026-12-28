"""現実のカットでの、体験者の動きです。POSES の関数が、時刻（秒）から姿勢とデバイスの位置を決めます。

服の計算: blender -b -P acting.py -- <カットの名前>。上着の形を cache/cloth/ に置きます。ズボンは骨組みに沿うので、計算しません。
"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cloth import *
from cuts import *
CLOTH = os.path.join(HERE, "cache", "cloth"); FLOOR = -.86; RAD = 1.13; sg = lambda t, a, b: smooth((t - a) / (b - a)); mx = lambda a, b, k: V(a).lerp(V(b), k)
polar = lambda a, r=RAD: V((r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), 0))

class Acting:
    def __init__(s, P, D): s.P, s.D = P, D; P.floor = FLOOR; kb = P.body.data.shape_keys.key_blocks; s.kb = {k: kb[k] for k in ("mouth-open", "mouth-pursing", "mouth-protusion")}
    def lips(s, open_=.36, purse=.35, out=.30): s.kb["mouth-open"].value, s.kb["mouth-pursing"].value, s.kb["mouth-protusion"].value = open_, purse, out
    def stand(s, a, face=0., t=0., r=RAD):
        """机のまわりの角度 a（度）に、机を向いて立ちます。"""
        p = polar(a, r); y = math.radians(a - 90 + face); s.P.arm.matrix_world = Matrix.Translation((p.x, p.y, FLOOR - .006)) @ Matrix.Rotation(y, 4, "Z"); fw = lambda x, q: V((p.x, p.y, FLOOR)) + Matrix.Rotation(y, 3, "Z") @ V((x, q, s.P.h("foot_l").z)); s.P.leg("l", fw(.105, .02), y + .12); s.P.leg("r", fw(-.10, -.03), y - .14); return Matrix.Rotation(y, 3, "Z")
    def twist(s, k):
        for n in ("spine_01", "spine_02", "spine_03"): turn(s.P.pb[n], (0, 0, 1), k / 3, True)
    def hold(s, M, infl, R, drop=None):
        s.D.put(M, infl); s.P.curl("r", 1); s.P.reach("r", M.to_3x3() @ V((0, 0, 1)), R @ V((1, .35, .1)), M @ V((0, 0, -.050)), pole=R @ V((-.45, .15, -1)))
    def relax(s, R, sw=0., w=.275):
        """力を抜いて下ろした左手です。sw は前後の振り、w は体の中心からの離れ（m）です。"""
        s.P.curl("l", .34, thumb=.45); o = s.P.arm.matrix_world.translation; s.P.reach("l", R @ V((-.10, -1, .10 + sw)), R @ V((-1, .15, 0)), o + R @ V((w, -.05 - .16 * sw, .815 + abs(sw) * .03)), pole=R @ V((.35, 1, 0)))
    def at_mouth(s, out, side=.20, lean=.42, roll=0.):
        """口の前にデバイスを置く行列です。out は、口から先端までの離れ（m）です。"""
        m, f, u = s.P.mouth(); l = f.cross(u); a = (-f * .80 + u * lean + l * -side).normalized(); return Matrix.Translation(m - a * (out - .007 + .150)) @ a.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, "Z")
    def walk(s, t, a0=26., rate=1.42, step=20.5, turn_=16., tw=30., up=None):
        """机のまわりを、反時計回りに歩きます。a0 は、始まりの角度（度）です。つま先は進む向きから turn_ 度だけ机へ向け、胸と顔はさらに机へひねります。"""
        q = t * rate; s.P.walk(lambda p: (polar(a0 + step * p, RAD + .08 + .08 * math.sin(math.radians(2 * (a0 + step * p))) ** 2), math.radians(a0 + step * p + 180 + turn_)), q); s.P.nod(head=17, neck=9, spine=7 + 1.2 * math.sin(math.pi * 2 * q), yaw=28); s.twist(tw); R = s.P.arm.matrix_world.to_3x3() @ Matrix.Rotation(math.radians(tw), 3, "Z"); k = .5 * sg(t, 1.0, 2.8) if up is None else up; M = s.at_mouth(lerp(.17, .085, k) + .006 * math.sin(math.pi * 2 * q + .6), lean=lerp(.55, .42, k), side=.30); s.lips(.10, .05, .05); s.hold(M, .55 + .30 * math.sin(t * 5), R); s.relax(s.P.arm.matrix_world.to_3x3() @ Matrix.Rotation(math.radians(8), 3, "Z"), -.55 * math.cos(math.pi * (q - .31)), .235)
    def bite(s, t, out=0., a=77., nod=0., infl=None):
        s.P.rest(); R = s.stand(a); s.P.nod(head=15 + 1.0 * math.sin(t * 2.1) + nod, neck=8, spine=6 + .5 * math.sin(t * 1.3)); M = s.at_mouth(out); s.hold(M, .62 + .34 * math.sin(t * 4.2) if infl is None else infl, R); s.relax(R); return M
    # ---- カットごとの動き ----
    def p_walk(s, t): s.P.rest(); s.walk(t)
    def p_face(s, t): k = smooth(t / .85); s.bite(t, lerp(.115, -.008, k), nod=-3 * (1 - k), infl=.78 - .06 * k); s.lips(lerp(.12, .33, sg(t, .30, .75)), lerp(.10, .42, sg(t, .15, .6)), lerp(.05, .34, sg(t, .15, .6)))
    def p_push(s, t): s.bite(t + 1.5); s.lips()
    def p_mouth(s, t): k = in_out_(t / BITE); s.bite(t, lerp(.17, -.008, k), nod=-5 * (1 - k), infl=.78 - .06 * k); s.lips(lerp(.14, .33, sg(t, .22, .65)), lerp(.12, .42, sg(t, .05, .5)), lerp(.05, .34, sg(t, .05, .5)))
    def p_birth(s, t):
        """くわえた姿勢から、デバイスを抜き、顔を上げて、息を吹きます。"""
        k = in_out_((t - .10) / .85); l = sg(t, .35, 1.7); s.P.rest(); R = s.stand(77.); s.P.nod(head=15 - 17 * l, neck=8 - 6 * l, spine=6 - 7 * l + 2 * math.sin(max(0, t - .6) * 1.1)); M = s.at_mouth(.30 * k, lean=lerp(.42, 1.25, k), side=lerp(.20, .55, k)); s.hold(M, lerp(.95, .35, k), R); s.relax(R); e = sg(t, .5, .95); s.lips(lerp(.36, .15, e) + .03 * math.sin(t * 5) * e, lerp(.35, .42, e), lerp(.30, .26, e))
    def tour(s, t, i): s.P.rest(); s.walk(t + .4, a0=(96., 188., 292.)[i], rate=1.75, step=21., up=.4)
    def p_tour0(s, t): s.tour(t, 0)
    def p_tour1(s, t): s.tour(t, 1)
    def p_tour2(s, t): s.tour(t, 2)
    def p_petal(s, t): s.P.rest(); R = s.stand(77.); s.P.nod(head=16, neck=9, spine=5 + .6 * math.sin(t * 1.4)); M = s.at_mouth(.26, lean=1.1, side=.45); s.lips(.05, .0, .0); s.hold(M, .35, R); s.relax(R)
def in_out_(t): t = clamp(t); return 4 * t ** 3 if t < .5 else 1 - (-2 * t + 2) ** 3 / 2
LENGTH = dict(walk=LEN["walk"], face=LEN["face"], push=WIPE[1] + .1, mouth=LEN["mouth"], birth=LEN["birth"], petal=LEN["petal"], **{f"tour{i}": b - a + OVER for i, (_, a, b, _) in enumerate(TOUR)})

if __name__ == "__main__":
    n = sys.argv[-1]
    if os.path.exists(os.path.join(CLOTH, f"{n}_0.npy")): sys.exit()  # 計算してある服は、飛ばします
    bpy.ops.wm.read_factory_settings(use_empty=True); os.makedirs(CLOTH, exist_ok=True); P = Person(os.path.join(HERE, "cache", "person.blend")); A = Acting(P, Device()); bake(P, getattr(A, "p_" + n), round(LENGTH[n] * FPS) + 2, os.path.join(CLOTH, n), only=(0,), own=n != "walk"); print("BAKED", n, flush=True)
