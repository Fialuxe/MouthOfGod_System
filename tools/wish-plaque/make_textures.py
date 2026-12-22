"""絵馬の木目の絵を作ります。

使い方:
  python3 tools/wish-plaque/make_textures.py <Wood048_1K-JPG_Color.jpg> Assets/Prefabs/Village/WishPlaque

木目は、明るさだけを取り出し、平均を白に近づけます。色は Unity の材質で決めます。
"""
import sys

import numpy as np
from PIL import Image, ImageFilter

wood_path, out = sys.argv[1:3]

wood = np.asarray(Image.open(wood_path).convert("L").resize((512, 512), Image.LANCZOS), np.float32) / 255
# 広いむらを消し、筋だけを残します。端がつながるよう、周りに同じ絵を並べてからぼかします。
tiled = Image.fromarray((np.tile(wood, (3, 3)) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(40))
wide = np.asarray(tiled, np.float32)[512:1024, 512:1024] / 255
grain = np.clip(0.90 + (wood - wide) * 0.95, 0, 1)
Image.fromarray((grain * 255).astype(np.uint8)).save(f"{out}/PlaqueWood.png")
