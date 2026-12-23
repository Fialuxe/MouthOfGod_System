"""A MAZE. 向けのティザー（和風）の、カットの順番と長さです。96 BPM なので、1 拍はちょうど 15 コマです。

舞台: live は実写のように作った 3D、main は本編の村、room は稽古の間です。
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import timeline as T

BPM, FPS, BEATS, TAIL = 96, 24, 152, 2.4
F = 15                       # 1 拍のコマ数
W, H = 1920, 1080
SPB = 60 / BPM
TOTAL = BEATS * F + round(TAIL * FPS)
# (始まりの拍, 終わりの拍, 名前, 舞台, 描くコマの間隔)。間隔が 2 の所は、間のコマを合成で補います
CUTS = [
    # つかみ（48 拍 = 30 秒）: 口の中で膨らむ物を当てる遊びを、1 回通して見せます。大きい所で抜くと栗で失敗、小さい所で抜くとりんごで成功です
    (0, 4, "rise", "live", 2), (4, 6, "hold", "live", 2), (6, 8, "early", "live", 1), (8, 12, "burn", "main", 1), (12, 14, "split", "live", 1), (14, 17, "fall", "main", 1),
    (17, 19.5, "again", "live", 1), (19.5, 23, "shrink", "live", 2), (23, 25, "press", "live", 2), (25, 27, "pull", "live", 1),
    (27, 29, "descend", "main", 1), (29, 32.5, "give_apple", "main", 1), (32.5, 33.5, "shade_fish", "live", 1), (33.5, 36, "give_fish", "main", 1),
    (36, 37, "shade_pumpkin", "live", 1), (37, 39.5, "give_pumpkin", "main", 1), (39.5, 40.5, "shade_cow", "live", 1), (40.5, 43, "give_cow", "main", 1), (43, 48, "crane", "main", 2),
    # 一 どんな話か
    (48, 54, "bowl", "live", 2), (54, 58, "hush", "main", 2), (58, 61, "wish", "main", 1), (61, 65, "emakake", "live", 1), (65, 71, "wake", "live", 2),
    # 二 どうやるか
    (71, 76, "device", "live", 2), (76, 78.5, "greet", "room", 1), (78.5, 81, "scrolls", "room", 1), (81, 84, "stab", "room", 1), (84, 87, "sip", "live", 1), (87, 97, "six", "live", 2), (97, 99, "press2", "live", 2), (99, 101, "pull2", "live", 1),
    # 三 どこが面白いか: 同じ膨らみでも、向いた場所で生まれる物が変わる
    (101, 104, "same", "live", 2), (104, 107, "at_mount", "main", 1), (107, 110, "at_village", "main", 1), (110, 113, "at_sea", "main", 1), (113, 116, "at_grass", "main", 1), (116, 120, "dark", "live", 2),
    (120, 132, "seasons", "main", 1), (132, 134, "joy_apple", "main", 1), (134, 136, "joy_miko", "main", 1),
    (136, 142, "feast", "live", 2), (142, BEATS + TAIL / SPB, "title", "comp", 1),
]
DOORS = (120, 122, "doors", "live", 1)   # seasons の上に重ねる、開く障子です
HIT = dict(apple=30, fish=34.5, pumpkin=38, cow=41.5)
WRONG = 9.5   # 大きい所で抜いて生まれた栗が、りんごを待つ人に届く拍です
SIX = [87 + 10 / 6 * i for i in range(6)]
# 同じ食感 placeholder-e から、場所ごとに生まれる物です（Assets/Prefabs/Food の FoodItem の表）
SAME = dict(at_mount="apple", at_village="carrot", at_sea="fish", at_grass="pig")
SAME_HIT = 1.5
ORDER = ["pumpkin", "carrot", "turnip", "tomato", "fish", "shell", "shrimp", "pig", "sheep", "cow", "mushroom", "chestnut", "apple"]
WISH = {f: 122 + .7 * i for i, f in enumerate(ORDER)}   # seasons で願いがかなう拍です
NONE = {"-": 999}
# 内容量（%）は DeviceActuator の Texture Amounts、大きさは見せ方のための換算です
SIZE = lambda pct: .80 + 1.15 * pct / 100

frames = lambda c: range(round(c[0] * F), round(c[1] * F))
beat = lambda f: f / F
def cut_at(f): return next(c for c in CUTS if f in frames(c))

T.BPM, T.SPB, T.FPS, T.BEATS, T.TAIL, T.TOTAL, T.CUTS, T.HIT, T.WRONG = BPM, SPB, FPS, BEATS, TAIL, TOTAL, [c[:4] for c in CUTS], HIT, WRONG
T.frames, T.beat, T.cut_at = frames, beat, cut_at
