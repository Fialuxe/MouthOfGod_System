"""カットの順番と長さ（秒）です。絵（film.py）、服の計算（acting.py）、音（audio.py）、仕上げ（finish.py）が、同じ表を読みます。"""
FPS = 24
CUTS = [("walk", 3.0), ("face", 1.5), ("push", 2.5), ("hunger", 2.75), ("gift", 2.75), ("pierce", 2.0), ("mouth", 1.25), ("feel", 3.0), ("birth", 3.5), ("born", 1.875), ("tour", 4.5), ("world", 2.25), ("petal", 1.875), ("title", 2.75)]
START = {n: sum(d for _, d in CUTS[:i]) for i, (n, _) in enumerate(CUTS)}; LEN = dict(CUTS); DUR = sum(LEN.values())
WIPE = (1.25, 1.95)  # push の中で、現実から VR に変わる時刻です
PLAQUES = [("Village", "pumpkin", 1.15), ("Sea", "fish", 1.32), ("Grass", "cow", 1.49), ("Mount", "apple", 1.66)]  # hunger で、4 つの土地に絵馬が立つ時刻です
GRASP = 1.85; HIT = 1.0; BITE = .80; CLICK = 2.35; BREATH = .85  # gift, pierce, mouth, feel, birth の中での時刻です
TOUR = [("Sea", 0., .75, 1.5), ("Grass", 1.5, 2.25, 3.), ("Mount", 3., 3.75, 4.5)]; OVER = .25  # 土地の名前、現実で歩き始める時刻、VR に変わる時刻、次の土地へ移る時刻です。OVER は、現実と VR が重なる長さです
CAPTION = [("feel", "FEEL THE CHOICES.", .35, 2.9), ("birth", "CREATE BLESSINGS.", 1.35, 3.4), ("world", "SAVE THE WORLD.", .35, 2.15), ("petal", "- WITH YOUR MOUTH", .25, 1.7)]
BEAT = .375  # born から world までの、曲の 1 拍です（テンポ 160）
