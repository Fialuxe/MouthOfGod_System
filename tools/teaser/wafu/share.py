"""描いたコマを、別のマシンとやり取りします。コマをカットごとの動画にまとめて、git で運べる大きさにします。

使い方: python share.py list                     本編の村のカットの名前を、後ろから順に出します
        python share.py pack <コマの場所> <カット> <動画の場所>
        python share.py unpack <動画の場所> <コマの場所>   すでにあるコマは上書きしません
"""
import glob, os, shutil, subprocess, sys, tempfile
import plan as P

def files(name): c = next(c for c in P.CUTS + [P.DOORS] if c[2] == name); return [f"{f:05d}.png" for f in list(P.frames(c))[::c[4]]]
def ff(*a): subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *a], check=True)
def pack(src, name, dst):
    os.makedirs(dst, exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        for i, f in enumerate(files(name)): os.symlink(os.path.abspath(f"{src}/{name}/{f}"), f"{t}/{i:05d}.png")
        ff("-i", f"{t}/%05d.png", "-c:v", "libx264rgb", "-crf", "13", "-preset", "medium", f"{dst}/{name}.mkv")
def unpack(src, dst):
    for v in sorted(glob.glob(f"{src}/*.mkv")):
        name = os.path.basename(v)[:-4]; fs = files(name); os.makedirs(f"{dst}/{name}", exist_ok=True)
        if all(os.path.exists(f"{dst}/{name}/{f}") for f in fs): continue
        with tempfile.TemporaryDirectory() as t:
            ff("-i", v, "-start_number", "0", "-fps_mode", "passthrough", f"{t}/%05d.png"); got = sorted(os.listdir(t)); assert len(got) == len(fs), (name, len(got), len(fs))
            for g, f in zip(got, fs):
                if not os.path.exists(f"{dst}/{name}/{f}"): shutil.move(f"{t}/{g}", f"{dst}/{name}/{f}")
        print(name, len(fs))
if __name__ == "__main__":
    if sys.argv[1] == "list": print(*[c[2] for c in P.CUTS if c[3] == "main"][::-1])
    else: dict(pack=pack, unpack=unpack)[sys.argv[1]](*sys.argv[2:])
