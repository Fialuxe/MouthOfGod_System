"""村人の色と柄の絵（Villager_Palette.png）を作ります。

横の 8 列が部分（肌・髪・着物・白い布・帯・股引・藁・重ね着）、縦の 4 段が染めの組です。
どの染めの組を使うかは、Unity のマテリアルの Base Map の Offset Y で選びます。
"""
import numpy as np
from PIL import Image

CELL = 256
ROWS = ("藍", "茜", "浅葱", "墨")


def rgb(code):
    return np.array([int(code[i:i + 2], 16) for i in (1, 3, 5)], float)


# 生成り・竹・木の色は、竹垣（VillageFence_Palette.png）と同じ値です。
KINARI, BAMBOO, BAMBOO_DARK, WOOD = "#f6f2e6", "#dec894", "#bca062", "#704e34"
EYE = "#241c1c"
#        肌          髪         着物       柄        帯        股引       重ね着     重ね着の柄
DYES = [("#e2b48c", "#2a2426", "#355078", KINARI, "#e9dcc0", "#26324f", "#a8432f", "#e9cfa6"),
        ("#e6bb96", "#2c2324", "#b4452f", "#e8b98c", "#2b3a63", "#4d3a34", "#33508a", KINARI),
        ("#ecc6a4", "#241f24", "#5f9fa8", "#dcefe8", "#c23b2c", "#3a4a63", "#e0a93c", KINARI),
        ("#d9a87f", "#e9e6df", "#6b6a70", "#a5a29f", "#8a5a34", "#40404a", "#c98f35", "#8a5a20")]


def cell(color, low=0.80, high=1.10):
    """下が暗く上が明るい、布 1 枚分の色です。"""
    shade = np.linspace(high, low, CELL)[:, None, None]
    return np.repeat(rgb(color)[None, None] * shade, CELL, axis=1)


def draw():
    image = np.zeros((CELL * 4, CELL * 8, 3))
    y, x = np.mgrid[0:CELL, 0:CELL] * 128 / CELL  # 柄は、1 マスを 128 と数えて決めます
    for row, (skin, hair, cloth, print_, obi, trouser, second, second_print) in enumerate(DYES):
        face = cell(skin, 0.94, 1.03)
        face[y >= 98] = rgb(EYE)
        locks = cell(hair, 0.86, 1.25 if row < 3 else 1.04)

        kimono = cell(cloth)
        if row == 0:  # 絣: 十字を互い違いに並べます
            cx, cy = (x + (y // 32 % 2) * 11) % 22 - 11, y % 32 - 16
            mark = (abs(cx) < 2) & (abs(cy) < 6) | (abs(cy) < 2) & (abs(cx) < 5)
        elif row == 1:  # 縦縞
            mark = x % 16 < 3
        elif row == 2:  # 水玉の絞り
            cx, cy = (x + (y // 24 % 2) * 12) % 24 - 12, y % 24 - 12
            mark = (cx ** 2 + cy ** 2 < 22) & (cx ** 2 + cy ** 2 > 5)
        else:  # 細い格子
            mark = (x % 20 < 2) | (y % 20 < 2)
        kimono[mark] = kimono[mark] * 0.25 + rgb(print_) * 0.75

        white = cell(KINARI, 0.90, 1.0)
        # 手ぬぐいでは縦が横の 2.4 倍に伸びるので、豆は横長に描きます
        cx, cy = (x + (y // 3.7 % 2) * 4.4) % 8.8 - 4.4, y % 3.7 - 1.85
        dots = (y < 58) & ((cx / 2.5) ** 2 + (cy / 1.05) ** 2 < 1)  # 上の半分は手ぬぐいの豆絞り、下の半分は無地です
        white[dots] = rgb("#35568c")

        over = cell(second)
        if row == 1:
            mark = (y % 40 < 5)
        elif row == 3:
            mark = ((x + y) % 24 < 3) | ((x - y) % 24 < 3)
        else:
            mark = x % 24 < 4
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
