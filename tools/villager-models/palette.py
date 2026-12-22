"""村人の色と柄の絵を作ります。村の 4 組が Villager_Palette.png、海・草原・山の 4 組が Villager_Palette_Fields.png です。

横の 8 列が部分（肌・髪・着物・白い布・帯・股引・藁・重ね着）、縦の 4 段が染めの組です。
どの染めの組を使うかは、Unity のマテリアルの Base Map の Offset Y で選びます。
"""
import numpy as np
from PIL import Image

CELL = 256


def rgb(code):
    return np.array([int(code[i:i + 2], 16) for i in (1, 3, 5)], float)


# 生成り・竹・木の色は、竹垣（VillageFence_Palette.png）と同じ値です。
KINARI, BAMBOO, BAMBOO_DARK, WOOD = "#f6f2e6", "#dec894", "#bca062", "#704e34"
EYE = "#241c1c"
# 柄の名前は、着物と重ね着の順です。
#        肌          髪         着物       柄        帯        股引       重ね着     重ね着の柄  柄の名前
VILLAGE = [("#e2b48c", "#2a2426", "#355078", KINARI, "#e9dcc0", "#26324f", "#a8432f", "#e9cfa6", "絣", "太縞"),  # 藍
           ("#e6bb96", "#2c2324", "#b4452f", "#e8b98c", "#2b3a63", "#4d3a34", "#33508a", KINARI, "縦縞", "横縞"),  # 茜
           ("#ecc6a4", "#241f24", "#5f9fa8", "#dcefe8", "#c23b2c", "#3a4a63", "#e0a93c", KINARI, "絞り", "太縞"),  # 浅葱
           ("#d9a87f", "#e9e6df", "#6b6a70", "#a5a29f", "#8a5a34", "#40404a", "#c98f35", "#8a5a20", "格子", "斜め格子")]  # 墨
# 日に焼けた海の人は、肌を少し濃くします。草原では緑と、山では雪と見分けられる色を選びます。
FIELDS = [("#d29a6c", "#2a2426", "#2c6a94", KINARI, "#c8412e", "#223049", "#e6dcc4", "#2c6a94", "青海波", "横縞"),  # 潮
          ("#dba77c", "#2a2224", "#ece4d0", "#7f9cb4", "#2f5a86", "#2f4668", "#cf5a34", "#f0c9a0", "刺し子", "太縞"),  # 生成り
          ("#dfae84", "#2c2220", "#cc6a2c", "#f0d3a4", "#33405e", "#4a372c", "#3f5d8a", KINARI, "縦縞", "横縞"),  # 柿
          ("#d8a67c", "#e9e6df", "#4d6b4e", "#b9c79c", "#a5472f", "#3d3a34", "#84603f", "#5c3f28", "格子", "毛皮")]  # 松葉


def cell(color, low=0.80, high=1.10):
    """下が暗く上が明るい、布 1 枚分の色です。"""
    shade = np.linspace(high, low, CELL)[:, None, None]
    return np.repeat(rgb(color)[None, None] * shade, CELL, axis=1)


def pattern(name, x, y):
    """柄の所だけ True の絵です。x と y は 0〜128 です。"""
    if name == "絣":  # 十字を互い違いに並べます
        cx, cy = (x + (y // 32 % 2) * 11) % 22 - 11, y % 32 - 16
        return (abs(cx) < 2) & (abs(cy) < 6) | (abs(cy) < 2) & (abs(cx) < 5)
    if name == "絞り":
        cx, cy = (x + (y // 24 % 2) * 12) % 24 - 12, y % 24 - 12
        return (cx ** 2 + cy ** 2 < 22) & (cx ** 2 + cy ** 2 > 5)
    if name == "青海波":  # 半円を、下の段が上に重なるように並べます
        mark = np.zeros(x.shape, bool)
        for row in range(-1, 10):
            cx, cy = (x + (row % 2) * 13) % 26 - 13, y - (row + 1) * 14
            r = np.hypot(cx, cy)
            inside = (r < 13) & (cy <= 0)
            mark = np.where(inside, (r > 11) | (abs(r - 6) < 1), mark)
        return mark
    if name == "刺し子":
        return (y % 16 < 2) & (x % 12 < 6) | (x % 24 < 2) & (y % 12 < 6)
    if name == "毛皮":
        return ((x * 7 + (y // 12 % 2) * 40) % 23 < 6) & (y % 12 < 8)
    return {"縦縞": x % 16 < 3, "格子": (x % 20 < 2) | (y % 20 < 2), "横縞": y % 40 < 5, "太縞": x % 24 < 4,
            "斜め格子": ((x + y) % 24 < 3) | ((x - y) % 24 < 3)}[name]


def draw(dyes):
    image = np.zeros((CELL * 4, CELL * 8, 3))
    y, x = np.mgrid[0:CELL, 0:CELL] * 128 / CELL  # 柄は、1 マスを 128 と数えて決めます
    for row, (skin, hair, cloth, print_, obi, trouser, second, second_print, kimono_mark, over_mark) in enumerate(dyes):
        face = cell(skin, 0.94, 1.03)
        face[y >= 98] = rgb(EYE)
        locks = cell(hair, 0.86, 1.04 if rgb(hair).mean() > 128 else 1.25)

        kimono = cell(cloth)
        mark = pattern(kimono_mark, x, y)
        kimono[mark] = kimono[mark] * 0.25 + rgb(print_) * 0.75

        white = cell(KINARI, 0.90, 1.0)
        # 手ぬぐいでは縦が横の 2.4 倍に伸びるので、豆は横長に描きます
        cx, cy = (x + (y // 3.7 % 2) * 4.4) % 8.8 - 4.4, y % 3.7 - 1.85
        dots = (y < 58) & ((cx / 2.5) ** 2 + (cy / 1.05) ** 2 < 1)  # 上の半分は手ぬぐいの豆絞り、下の半分は無地です
        white[dots] = rgb("#35568c")

        over = cell(second)
        mark = pattern(over_mark, x, y)
        over[mark] = over[mark] * 0.4 + rgb(second_print) * 0.6

        straw = cell(BAMBOO, 0.82, 1.04)
        straw[y % 16 < 3] = rgb(BAMBOO_DARK)
        cells = (face, locks, kimono, white, cell(obi), cell(trouser), straw, over)
        for column, part in enumerate(cells):
            image[row * CELL:(row + 1) * CELL, column * CELL:(column + 1) * CELL] = part
    return Image.fromarray(np.clip(image, 0, 255).astype(np.uint8))


def place(role, u, v):
    """パレットの列と、その中の位置から、いちばん上の段の UV を返します。となりの色がにじまないよう、端を空けます。"""
    pad = 0.05
    return (role + pad + (1 - 2 * pad) * min(max(u, 0), 1)) / 8, 0.75 + (pad + (1 - 2 * pad) * min(max(v, 0), 1)) / 4
