"""A MAZE. 向けのティザー（和風）の、カットの順番と長さです。96 BPM なので、1 拍はちょうど 15 コマです。

舞台: live は実写のように作った 3D、main は本編の村、room は稽古の間です。
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import timeline as T

BPM, FPS, BEATS, TAIL = 96, 24, 125, 2.4
F = 15                       # 1 拍のコマ数
W, H = 1920, 1080
SPB = 60 / BPM
TOTAL = BEATS * F + round(TAIL * FPS)
# (始まりの拍, 終わりの拍, 名前, 舞台, 描くコマの間隔)。間隔が 2 の所は、間のコマを合成で補います
CUTS = [
    # 一 願い: 空の器。村人が 1 つのりんごを願う。神とは、あなたのこと
    (0, 6, "bowl", "live", 2), (6, 10, "hush", "main", 2), (10, 14, "wish", "main", 1), (14, 18, "emakake", "live", 1), (18, 24, "wake", "live", 2),
    # 二 口: 道具・巫女・雲。先が口の中で膨らむ。早く抜いて、間違える
    (24, 29, "device", "live", 2), (29, 31.5, "greet", "room", 1), (31.5, 34, "scrolls", "room", 1), (34, 37, "stab", "room", 1), (37, 40, "sip", "live", 1),
    (40, 44, "swell_a", "live", 2), (44, 45.5, "early", "live", 1), (45.5, 49, "burn", "main", 1), (49, 52, "split", "live", 1), (52, 55, "fall", "main", 1),
    # 三 もう一度: 当てずに、感じる。大きくなるまで待って、抜く
    (55, 57.5, "again", "live", 1), (57.5, 60, "swell_b", "live", 2), (60, 66, "swell_c", "live", 2), (66, 68, "pull", "live", 1),
    # 四 恵み
    (68, 70, "descend", "main", 1), (70, 74, "give_apple", "main", 1),
    (74, 75, "shade_fish", "live", 1), (75, 78, "give_fish", "main", 1), (78, 79, "shade_pumpkin", "live", 1), (79, 82, "give_pumpkin", "main", 1), (82, 83, "shade_cow", "live", 1), (83, 86, "give_cow", "main", 1),
    (86, 98, "seasons", "main", 1), (98, 102, "crane", "main", 2), (102, 104, "joy_apple", "main", 1), (104, 106, "joy_miko", "main", 1),
    (106, 113, "feast", "live", 2), (113, BEATS + TAIL / SPB, "title", "comp", 1),
]
DOORS = (86, 88, "doors", "live", 1)   # seasons の上に重ねる、開く障子です
HIT = dict(apple=71, fish=76, pumpkin=80, cow=84)
WRONG = 47.   # 早く抜いて生まれた栗が、りんごを待つ人に届く拍です
ORDER = ["pumpkin", "carrot", "turnip", "tomato", "fish", "shell", "shrimp", "pig", "sheep", "cow", "mushroom", "chestnut", "apple"]
WISH = {f: 88 + .75 * i for i, f in enumerate(ORDER)}   # seasons で願いがかなう拍です
FED = {**{f: 999 for f in ORDER}, **HIT}

frames = lambda c: range(round(c[0] * F), round(c[1] * F))
beat = lambda f: f / F
def cut_at(f): return next(c for c in CUTS if f in frames(c))

T.BPM, T.SPB, T.FPS, T.BEATS, T.TAIL, T.TOTAL, T.CUTS, T.HIT, T.WRONG = BPM, SPB, FPS, BEATS, TAIL, TOTAL, [c[:4] for c in CUTS], FED, WRONG
T.frames, T.beat, T.cut_at = frames, beat, cut_at
