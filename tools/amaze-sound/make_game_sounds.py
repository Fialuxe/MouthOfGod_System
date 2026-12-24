"""遊ぶ版の音（食感 6 種・噛む・吐く）を、Assets/Audio/Amaze に書き出します。"""
import pathlib

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

import mouth as m

OUT = pathlib.Path(__file__).resolve().parents[2] / "Assets/Audio/Amaze"
SECONDS = 0.6


def fit(x):
    n = int(SECONDS * m.SR)
    return m.fade(np.pad(x, (0, max(0, n - len(x))))[:n], 0.001, 0.05)


def layer(*parts):
    """（音, 始まる秒, 大きさ）を重ねます。"""
    out = np.zeros(int(SECONDS * m.SR) + m.SR)
    for sound, at, level in parts:
        start = int(at * m.SR)
        out[start : start + len(sound)] += sound * level
    return m.normalize(fit(out))


def textures():
    """固い方から柔らかい方へ並べます。明るさ・長さ・湿り気がすべて違うので、暗闇でも聞き分けられます。"""
    return [
        layer((m.crunch(0.3, 1.0, 11), 0, 1), (m.crunch(0.28, 1.0, 12), 0.27, 0.8), (m.tongue_click(2.1), 0, 0.5)),
        layer((m.tongue_click(0.62, 0.2), 0, 1), (m.kick(0.2), 0, 0.7), (m.crunch(0.16, 0.3, 13), 0.02, 0.45),
              (m.tongue_click(0.55, 0.2), 0.27, 0.7)),
        layer((m.boing(0.6), 0, 1)),
        layer((m.syllable("b", [(0, 50), (1, 43)], 0.5, "o", ending="u", vibrato=0, tilt=1.7, release=0.25), 0, 1),
              (m.breath(0.45, False, 14), 0.02, 0.22)),
        layer((m.wet(0.55, 21, True, 60), 0, 1), (m.slurp(0.4, 22), 0.02, 0.5)),
        layer((m.raspberry(0.6, 32, 26, 9), 0, 1)),
    ]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    sounds = {f"Texture_{i}": x for i, x in enumerate(textures())}
    sounds["Bite"] = m.bite()
    sounds["Spit"] = m.spit()
    for name, x in sounds.items():
        # 48 kHz の計算を 44.1 kHz に直します。直すと山が少し伸びるので、余裕を残します。
        sf.write(OUT / f"{name}.wav", m.normalize(resample_poly(x, 147, 160), 0.85), 44100, subtype="PCM_16")
        spectrum = np.abs(np.fft.rfft(x)) ** 2
        centre = np.sum(spectrum * np.fft.rfftfreq(len(x), 1 / m.SR)) / np.sum(spectrum)
        print(f"{name:10s} {len(x) / m.SR:.2f}s rms {np.sqrt(np.mean(x**2)):.2f} centre {centre:5.0f} Hz")


if __name__ == "__main__":
    main()
