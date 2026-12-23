"""Unity の録画のコマを、カットのコマの名前に並べ直します。差し替えないカットは、元のコマへのリンクにします。

使い方: python unity_frames.py <録画の場所> <元のコマの場所> <新しいコマの場所>
"""
import os, sys
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np
import plan as P

ANSWER = 57   # 録画の中で、願いがかなうコマです
GAIN = 1.22   # 録画は合成の版より暗いので、明るさをそろえます
USE = dict(descend=("apple", "chase"), give_apple=("apple", "close"), give_fish=("fish", "close"), give_pumpkin=("pumpkin", "close"), give_cow=("cow", "close"),
           at_mount=("apple", "mid"), at_village=("carrot", "mid"), at_sea=("fish", "mid"), at_grass=("pig", "mid"))

def source(cut, f):
    """動画のコマに当たる、録画のコマの番号です。かなう瞬間を曲の拍に合わせ、その前だけを速めます。"""
    first = P.frames(cut)[0]
    if cut[2] == "descend": return 7 + f - first
    hit = round((cut[0] + P.SAME_HIT if cut[2] in P.SAME else P.HIT[cut[2][5:]]) * P.F)
    return ANSWER + f - hit if f >= hit else ANSWER - round((hit - f) * 30 / (hit - first))

def convert(job):
    src, dst = job
    im = cv2.imread(src)
    if im is None: raise SystemExit(f"録画のコマがありません: {src}")
    x = im.astype(np.float32) / 255 * GAIN
    x = np.where(x > .8, .8 + .2 * (1 - np.exp(-(x - .8) / .2)), x)   # 白飛びを防ぎます
    cv2.imwrite(dst, (x * 255).round().astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 1])

if __name__ == "__main__":
    rec, old, new = map(os.path.abspath, sys.argv[1:4]); os.makedirs(new, exist_ok=True); jobs = []
    for name in os.listdir(old):
        if name not in USE and os.path.isdir(f"{old}/{name}") and not os.path.lexists(f"{new}/{name}"): os.symlink(f"{old}/{name}", f"{new}/{name}")
    for cut in P.CUTS:
        if cut[2] not in USE: continue
        food, cam = USE[cut[2]]; os.makedirs(f"{new}/{cut[2]}", exist_ok=True)
        jobs += [(f"{rec}/{food}_{cam}/{source(cut, f):04d}.jpg", f"{new}/{cut[2]}/{f:05d}.png") for f in P.frames(cut)]
    with ThreadPoolExecutor(4) as ex: list(ex.map(convert, jobs))
    print(len(jobs), "コマを置き換えました")
