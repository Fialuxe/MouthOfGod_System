"""書き出した動画を測る。 python check.py out/intro.mp4

1. 画面が急に変わる時刻と、BGM の小節の頭 (0.4 秒の拍) とのずれ
2. カットごとの色 (Lab) と、隣のカットとの差
"""
import subprocess, sys
import cv2, numpy as np
from render import CUT, HITS, DUR

W, H, FPS = 320, 180, 30
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", sys.argv[1], "-vf", f"scale={W}:{H}:flags=area,format=rgb24", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
v = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
au = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", sys.argv[1], "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32)
hop = 80                                       # 5 ms
S = np.log1p(30 * np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(np.pad(au, 256), 512)[::hop] * np.hanning(512), axis=1)))
on = np.r_[0, 0, np.maximum(S[2:] - S[:-2], 0).mean(1)]
g = v.astype(np.float32).mean(3)
d = np.r_[0, np.abs(np.diff(g, axis=0)).mean((1, 2))]
print(f"長さ {len(v) / FPS:.2f} 秒 / 音 {len(au) / 16000:.2f} 秒")
print("予定の拍 | 音の立ち上がり | 画面変化の重心 | 最大の変化 | 前後の平常時との比")
for t in [*CUT[1:], 12.8, 16.0, 30.4, 32.0]:
    a = np.arange(max(int((t - .08) * 200), 0), int((t + .08) * 200))
    ta = a[on[a].argmax()] / 200
    i = np.arange(round((t - .5) * FPS), min(round((t + .5) * FPS) + 1, len(d)))
    base = np.median(d[max(i[0] - 25, 0):i[-1] + 25])
    e = np.maximum(d[i] - base * 1.5, 0)
    print(f"{t:6.2f} | {ta:6.3f} | {(e * i).sum() / max(e.sum(), 1e-6) / FPS:6.2f} | {i[d[i].argmax()] / FPS:6.2f} | {d[i].max() / base:5.1f}")
print("カット | L | a | b | 隣との差 ΔE")
prev = None
for n, a in enumerate(CUT):
    b = CUT[n + 1] if n + 1 < len(CUT) else 30.4      # 最後は、文字の霞が出る前まで
    f = v[round((a + .6) * FPS):round((b - .55) * FPS):6]
    lab = cv2.cvtColor(f.reshape(-1, W, 3).astype(np.float32) / 255, cv2.COLOR_RGB2LAB).reshape(-1, 3).mean(0)
    print(n + 1, *(f"{x:6.1f}" for x in lab), "" if prev is None else f"{np.linalg.norm(lab - prev):6.1f}")
    prev = lab
print("静止への近さ (1 コマの平均変化) 29.2〜29.8:", d[876:894].mean().round(2), " 最後の 2 秒:", d[-58:].mean().round(2))
db = lambda a, b: 20 * np.log10(np.sqrt((au[int(a * 16000):int(b * 16000)] ** 2).mean()) + 1e-9)
print("音量 dB 0-0.3:", db(0, .3).round(1), "30.4-30.7:", db(30.4, 30.7).round(1), "36.0-36.3:", db(36.0, 36.3).round(1), "最後 0.1:", db(DUR - .1, DUR).round(1))
b = g.mean((1, 2))
print("明るさの急変 (1 秒に 10% 以上の上下) 最大回数:", max(int((np.abs(np.diff(b[i:i + 31:3])) > 25).sum()) for i in range(0, len(b) - 31, 5)))
