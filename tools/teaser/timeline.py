"""拍とカットの表です。映像・音・合成が、同じ表を読みます。"""
BPM = 145.0; FPS = 24; SPB = 60 / BPM
BEATS = 114; TAIL = 1.6  # 最後の拍の後に、余韻を足す秒数
W, H = 1920, 1080

# (始まりの拍, 終わりの拍, カットの名前, 舞台)。舞台が無い所は、合成だけで作ります
CUTS = [
    (0, 4, "wake", "main"), (4, 5, "sad_pumpkin", "main"), (5, 6, "sad_fish", "main"), (6, 7, "sad_apple", "main"), (7, 8, "sad_cow", "main"),
    (8, 12, "miko", "room"),
    (12, 14, "scroll1", "room"), (14, 16, "pierce", "room"), (16, 20, "bite", "room"),
    (20, 22, "scroll2", "room"), (22, 28, "feel", "iso"), (28, 29, "scroll3", "room"), (29, 30, "scroll4", "room"), (30, 32, "gather", "main"),
    (32, 34, "launch_apple", "main"), (34, 36, "land_apple", "main"), (36, 37, "launch_pumpkin", "main"), (37, 38, "land_pumpkin", "main"),
    (38, 40, "land_fish", "main"), (40, 42, "land_cow", "main"),
    (42, 43, "land_carrot", "main"), (43, 44, "land_turnip", "main"), (44, 45, "land_shrimp", "main"), (45, 46, "land_sheep", "main"), (46, 48, "rise", "main"),
    (48, 52, "numbers", "iso"), (52, 56, "chase", "main"), (56, 60, "combo", "main"), (60, 64, "wrong", "main"),
    (64, 65, "pierce2", "room"), (65, 66, "bite2", "room"), (66, 67, "launch_pig", "main"), (67, 68, "land_pig", "main"),
    (68, 68.5, "pierce3", "room"), (68.5, 69, "bite3", "room"), (69, 70, "launch_many", "main"), (70, 72, "rain", "main"),
    (72, 80, "timelapse", "main"), (80, 84, "orbit", "main"), (84, 85, "joy_village", "main"), (85, 86, "joy_sea", "main"), (86, 87, "joy_mount", "main"), (87, 88, "joy_miko", "main"),
    (88, 92, "close", "main"),
]
# 食べ物が届く拍
HIT = dict(apple=35, pumpkin=37.25, fish=39, cow=41, carrot=42.25, turnip=43.25, shrimp=44.25, sheep=45.25, tomato=55, shell=57, mushroom=58, chestnut=59, pig=67.25)
WRONG = 61
# 口の中で感じ取れるのは膨らみなので、食感の名前は出しません
FEEL = [(22, "tomato", "IT"), (23, "carrot", "SWELLS"), (24, "mushroom", "IN"), (24.5, "shell", "YOUR"), (25, "turnip", "MOUTH"), (25.5, "fish", "BIGGER"), (26, "apple", "BIGGER!")]
NUMBERS = [(48, "4", "LANDS", "tomato"), (49, "13", "WISHES", "sheep"), (50, "2", "MINUTES", "pumpkin"), (51, "1", "MOUTH", "apple")]
CHOMPS = [18, 65.6, 68.85, 91]

def frames(cut):
    a, b = cut[0], cut[1]
    return range(round(a * SPB * FPS), round(b * SPB * FPS))
TOTAL = round((BEATS * SPB + TAIL) * FPS)
def beat(f): return f / FPS / SPB
def cut_at(f): return next((c for c in CUTS if f in frames(c)), None)
