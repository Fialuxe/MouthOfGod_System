"""字幕の巻物の紙の絵を作ります。

使い方:
  python3 tools/subtitle-scroll/make_paper.py Paper001_1K-PNG_Color.png Assets/Prefabs/Miko/Subtitle/SubtitlePaper.png

元の絵は ambientCG の Paper 001（CC0 1.0）です。紙のざらつきは、この写真のものです。
その上に、和紙に見える長い繊維を描き足します。左右と上下は、つなげて並べられます。
"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SIZE = 1024
rng = np.random.default_rng(390)

grain = np.asarray(Image.open(sys.argv[1]).convert("L").crop((0, 0, 512, 512)), float)
grain = np.block([[grain, grain[:, ::-1]], [grain[::-1], grain[::-1, ::-1]]])
grain = (grain - grain.mean()) / grain.std()


def fibers(count, length, width, level):
    """つなぎ目をまたぐ線も切れないよう、3×3 に並べて描き、真ん中を使います。"""
    im = Image.new("L", (SIZE * 2, SIZE * 2), 0)
    d = ImageDraw.Draw(im)
    for _ in range(count):
        x, y = rng.uniform(0, SIZE, 2)
        a, bend = rng.uniform(0, 2 * np.pi), rng.normal(0, 0.05)
        pts = [(x, y)]
        for _ in range(int(length * rng.uniform(0.4, 1))):
            a += bend + rng.normal(0, 0.06)
            pts.append((pts[-1][0] + 5 * np.cos(a), pts[-1][1] + 5 * np.sin(a)))
        ink = int(level * rng.uniform(0.4, 1))
        for ox in (-SIZE, 0, SIZE):
            for oy in (-SIZE, 0, SIZE):
                d.line([((px + ox) * 2, (py + oy) * 2) for px, py in pts], fill=ink, width=width, joint="curve")
    return np.asarray(im.filter(ImageFilter.GaussianBlur(1)).resize((SIZE, SIZE), Image.LANCZOS), float) / 255


light, dark = fibers(260, 34, 4, 255), fibers(70, 22, 3, 255)
value = 0.94 + grain * 0.012 + light * 0.07 - dark * 0.18
Image.fromarray((np.clip(value, 0, 1) * 255).astype(np.uint8)).save(sys.argv[2])
