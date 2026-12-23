"""カットを 1 コマずつ描きます。描き終わったコマは飛ばすので、途中から続けられます。

使い方: python render.py <出力先> --scene live|main|room [--only 名前,名前] [--size 1920x1080] [--spp N] [--step N] [--at 拍,拍]
"""
import argparse, os, sys, time
import plan as P

ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--scene", required=True); ap.add_argument("--only"); ap.add_argument("--size", default="1920x1080"); ap.add_argument("--spp", type=int); ap.add_argument("--step", type=int); ap.add_argument("--at"); A = ap.parse_args(); wd, ht = map(int, A.size.split("x"))
if A.scene == "live": from live import Live; st = Live()
else: from game import Game; st = Game(A.scene)
spp = A.spp or st.spp
def use_gpu(sc):
    """使える GPU があれば、描画に使います。なければ CPU で描きます。TEASER_CPU=1 で CPU に固定できます。"""
    if os.environ.get("TEASER_CPU"): return "CPU"
    import bpy
    try:
        if "cycles" not in bpy.context.preferences.addons: import addon_utils; addon_utils.enable("cycles")
        pr = bpy.context.preferences.addons["cycles"].preferences
        for kind in ("METAL", "OPTIX", "CUDA"):
            try: pr.compute_device_type = kind
            except TypeError: continue
            pr.get_devices(); gpu = [d for d in pr.devices if d.type == kind]
            if gpu:
                for d in pr.devices: d.use = d.type == kind
                sc.cycles.device = "GPU"; sc.cycles.denoising_use_gpu = True; return f"{kind} {gpu[0].name}"
    except Exception as e: print("GPU を使えません:", e, flush=True)
    return "CPU"
print("DEVICE", use_gpu(st.w.sc), flush=True)
todo = []
for c in P.CUTS + [P.DOORS]:
    if c[3] != A.scene or (A.only and c[2] not in A.only.split(",")): continue
    fs = [round(float(x) * P.F) for x in A.at.split(",")] if A.at else list(P.frames(c))[::A.step or c[4]]
    todo += [(f, c) for f in fs if f in P.frames(c) and not os.path.exists(f"{A.out}/{c[2]}/{f:05d}.png")]
t0 = time.time()
for i, (f, c) in enumerate(todo):
    os.makedirs(f"{A.out}/{c[2]}", exist_ok=True); st.draw(c[2], P.beat(f), c[0]); tmp = f"{A.out}/.tmp_{A.scene}{os.getpid()}.png"; st.w.render(tmp, wd, ht, spp); os.replace(tmp, f"{A.out}/{c[2]}/{f:05d}.png")
    if i % 10 == 0 or i == len(todo) - 1: print(f"PROG {c[2]} {i + 1}/{len(todo)} {(time.time() - t0) / (i + 1):.2f}s", flush=True)
