"""花びらの色と、足もとに広がる光の輪の絵を作ります。

使い方（Pillow と numpy が要ります）:
  python tools/blossom/make_textures.py Assets/ArtisticResources/Original
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

out = Path(sys.argv[1])

# 根元は桜色、先は白です。下の行が根元です。粒の色を掛けて、桜・白・稲穂の金に分けます。
rows = np.linspace(1, 0, 64)[:, None]
root, tip, core = np.array([240, 138, 170.0]), np.array([255, 244, 246.0]), np.array([240, 178, 46.0])
image = np.zeros((64, 64, 3))
image[:, :48] = (root + (tip - root) * np.clip(rows * 1.35 - 0.05, 0, 1))[:, None]
image[:, 48:] = core
Image.fromarray(image.round().astype(np.uint8)).save(out / "Blossom_Palette.png")

# 光の輪です。外の縁をはっきりさせ、内側へ薄く消します。水面の波紋のように、細い輪を内側に 1 本足します。
size = 256
y, x = (np.mgrid[0:size, 0:size] + 0.5) / size * 2 - 1
r = np.hypot(x, y)
edge = np.clip((0.97 - r) / 0.04, 0, 1)
glow = np.clip((r - 0.45) / 0.45, 0, 1) ** 2.2 * edge
inner = np.exp(-((r - 0.62) / 0.018) ** 2) * 0.55
alpha = np.clip(glow + inner, 0, 1)
rgba = np.full((size, size, 4), 255, np.uint8)
rgba[..., 3] = (alpha * 255).round().astype(np.uint8)
Image.fromarray(rgba, "RGBA").save(out / "BlossomRing.png")
