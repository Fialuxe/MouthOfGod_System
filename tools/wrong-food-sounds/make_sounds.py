"""失敗の演出の音を 3 つ作ります。外部の音は使いません。

使い方:
  python3 tools/wrong-food-sounds/make_sounds.py Assets/Audio/Effects

WrongFoodBurn.wav     食べ物が燃える音です。火の Prefab と同じ 2.6 秒で燃え尽きます。
WishPlaqueBreak.wav   絵馬の板が割れる音です。
VillagerCollapse.wav  村人が膝をつく音と、倒れる音です。Villager_Collapse.anim の時刻に合わせています。
"""
import sys
import wave

import numpy as np

RATE = 44100
KNEES_SECONDS, LYING_SECONDS = 1.10, 2.03  # Villager_Collapse.anim で、体の高さがいちばん速く下がり終わる時刻です


def times(seconds):
    return np.arange(int(RATE * seconds)) / RATE


def noise(rng, count, low, high):
    """low から high（Hz）の間だけを残した雑音です。大きさは 1 にそろえます。"""
    spectrum = np.fft.rfft(rng.standard_normal(count))
    hz = np.fft.rfftfreq(count, 1 / RATE)
    spectrum *= 1 / (1 + (low / np.maximum(hz, 1)) ** 4) / (1 + (hz / high) ** 4)
    sound = np.fft.irfft(spectrum, count)
    return sound / np.abs(sound).max()


def add(target, sound, seconds):
    start = int(seconds * RATE)
    end = min(len(target), start + len(sound))
    target[start:end] += sound[:end - start]


def burn(rng):
    t = times(3.0)
    swell = np.interp(t, [0, .10, .45, 1.8, 2.6, 3.0], [0, 1, .62, .5, .12, 0])
    flicker = 1 + .35 * noise(rng, len(t), 1, 9)
    sound = swell * flicker * (.55 * noise(rng, len(t), 60, 420) + .22 * noise(rng, len(t), 500, 2600))
    # 薪がはぜる音です。間隔をばらつかせ、火が小さくなるほど減らします。
    at = .12
    while at < 2.5:
        length = rng.uniform(.006, .022)
        snap = times(length * 5)
        pop = noise(rng, len(snap), 900, rng.uniform(3500, 8000)) * np.exp(-snap / length)
        add(sound, pop * rng.uniform(.25, .8) * np.interp(at, [0, 2.5], [1, .4]), at)
        at += rng.exponential(.075 + .05 * at)
    return sound


def plaque_break(rng):
    sound = np.zeros(int(RATE * .6))
    # 板が鳴ってから、繊維がちぎれます。1 回の音だと、板を打っただけに聞こえます。
    for at, size, pitch in ((0, 1, 1), (.028, .55, 1.31), (.061, .8, .83), (.105, .3, 1.6)):
        t = times(.22)
        body = sum(a * np.sin(2 * np.pi * f * pitch * t) * np.exp(-t * d) for f, a, d in ((410, .5, 42), (1130, .45, 70), (2470, .25, 120)))
        add(sound, size * (body + .8 * noise(rng, len(t), 700, 7000) * np.exp(-t * 95)), at)
    return sound


def collapse(rng):
    sound = np.zeros(int(RATE * 2.6))
    for at, size, pitch in ((KNEES_SECONDS, .55, 1.25), (LYING_SECONDS, 1, 1)):
        t = times(.45)
        phase = 2 * np.pi * np.cumsum(58 + 70 * np.exp(-t * 38)) * pitch / RATE
        thud = np.sin(phase) * np.exp(-t * 13) + .45 * noise(rng, len(t), 90, 700) * np.exp(-t * 26)
        add(sound, size * thud * np.minimum(t / .003, 1), at)
        rustle = times(.3)
        add(sound, .10 * size * noise(rng, len(rustle), 1500, 6000) * np.sin(np.pi * rustle / .3) ** 2, at - .22)
    return sound


def save(path, sound, peak):
    fade = np.minimum(1, np.arange(len(sound))[::-1] / (RATE * .01))
    data = sound * fade
    data = (data / np.abs(data).max() * peak * 32767).astype("<i2")
    with wave.open(path, "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes(data.tobytes())


folder = sys.argv[1]
save(folder + "/WrongFoodBurn.wav", burn(np.random.default_rng(3)), .7)
save(folder + "/WishPlaqueBreak.wav", plaque_break(np.random.default_rng(5)), .8)
save(folder + "/VillagerCollapse.wav", collapse(np.random.default_rng(7)), .8)
