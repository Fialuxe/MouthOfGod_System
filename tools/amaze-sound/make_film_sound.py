"""応募用の映像の音を、1 本にまとめます。

使い方: python make_film_sound.py 場面の動画のフォルダ 出力.wav
場面ごとの .csv（秒, 合図）に効果音を合わせ、音楽は 1 拍 0.5 秒の格子に置きます。
"""
import csv
import pathlib
import re
import subprocess
import sys

import numpy as np
import soundfile as sf
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from scipy.signal import resample_poly

import mouth as m

SR = m.SR
BEAT = 0.5
OPTIONAL = {"real"}  # 実写は、撮れたときだけ入れます。
SHOTS = ["hook", "title", "real", "play", "places", "wrong", "myth", "gift", "end"]
EFFECTS = pathlib.Path(__file__).resolve().parents[2] / "Assets/Audio/Effects"
LOUDNESS, PEAK_DB = -14.0, -1.2

_cache = {}


def once(key, make):
    if key not in _cache:
        _cache[key] = make()
    return _cache[key]


class Track:
    """1 つの場面の、音楽と効果音です。"""

    def __init__(self, seconds, cues):
        self.seconds, self.cues = seconds, cues
        self.n = int(round(seconds * SR))
        self.music = np.zeros((self.n, 2))
        self.sfx = np.zeros((self.n, 2))
        self.wet = np.zeros((self.n, 2))
        self.dark = (np.inf, np.inf)  # 口の中にいる間の、始まりと終わりの秒です。

    def times(self, name):
        return [t for t, cue in self.cues if cue == name]

    def first(self, name, fallback):
        found = self.times(name)
        return found[0] if found else fallback

    def put(self, sound, at, level=1.0, pan=0.5, bus="music", send=0.25):
        stereo = sound if sound.ndim == 2 else np.stack(
            [sound * np.cos(pan * np.pi / 2), sound * np.sin(pan * np.pi / 2)], 1) * 1.414
        start = int(round(at * SR))
        if start < 0 or start >= self.n:
            return
        part = stereo[: self.n - start] * level
        getattr(self, bus)[start : start + len(part)] += part
        self.wet[start : start + len(part)] += part * send

    def beat(self, sound, beat, level=1.0, pan=0.5, send=0.15):
        self.put(sound, beat * BEAT, level, pan, "music", send)

    def silence(self, start, end, release=0.03):
        """音楽と響きを切ります。間（ま）を作るためです。"""
        a, b, r = int(start * SR), int(end * SR), int(release * SR)
        gate = np.ones(self.n)
        gate[a:b] = 0
        gate[max(0, a - r) : a] = np.linspace(1, 0, min(a, r))
        self.music *= gate[:, None]
        self.gate = gate if not hasattr(self, "gate") else self.gate * gate

    def mix(self, space=1.8, amount=0.5):
        tail = m.room(self.wet, space, amount)[: self.n] - self.wet
        if hasattr(self, "gate"):
            tail *= self.gate[:, None]
        # 効果音が鳴る間、音楽を下げます。
        loud = maximum_filter1d(np.max(np.abs(self.sfx), 1), int(0.06 * SR))
        duck = 1 - 0.5 * np.clip(uniform_filter1d(loud, int(0.08 * SR)), 0, 1)
        return self.music * duck[:, None] + self.sfx + tail


# --- 音楽の部品 ---

def beatbox(track, start, end, kicks, snares, hats=0.5, level=1.0):
    """kicks・snares は、1 小節（4 拍）の中の位置です。"""
    beat = start
    while beat < end - 1e-6:
        place = round((beat - start) % 4, 3)
        if place in kicks:
            track.beat(once("kick", m.kick), beat, 0.8 * level, send=0.02)
        if place in snares:
            track.beat(once("snare", m.snare), beat, 0.5 * level, 0.45, send=0.12)
        if hats and abs((beat / hats) - round(beat / hats)) < 1e-6:
            track.beat(once("hat", m.hat), beat, (0.2 if beat % 1 else 0.11) * level, 0.62, send=0.03)
        beat += 0.25


def bass(track, notes, level=0.5, kind="d", vowel="u"):
    for beat, note, length in notes:
        sound = once(("bass", note, length, kind, vowel), lambda: m.syllable(
            kind, note, length * BEAT * 0.92, vowel, ending="m", vibrato=0, tilt=1.0, size=0.85, seed=int(note)))
        track.beat(sound, beat, level, send=0.05)


def lead(track, notes, level=0.35, kind="b", vowel="a", pan=0.5, send=0.25, size=1.15, **options):
    for beat, note, length in notes:
        sound = once(("lead", note, length, kind, vowel, size, tuple(options)), lambda: m.syllable(
            kind, note, max(0.09, length * BEAT * 0.9), vowel, size=size, seed=int(note * 3), **options))
        track.beat(sound, beat, level, pan, send)


def chord(track, beat, notes, beats, level, path=((0, "a"), (1, "a")), singers=3, seed=1, send=0.45, **options):
    options = {"attack": 0.05, "release": 0.25, **options}
    track.beat(m.choir(notes, beats * BEAT, list(path), singers=singers, seed=seed, **options), beat, level, send=send)


# --- 合図に付ける、どの場面でも同じ音 ---

def common_cues(track):
    makers = {
        "open": (lambda: m.breath(0.7, True, 70), 0.32), "bite": (m.bite, 0.95), "last bite": (m.bite, 1.0),
        "moo": (m.moo, 0.75), "oink": (m.oink, 0.7), "spit": (m.spit, 0.75), "land": (lambda: m.tongue_click(0.42, 0.25), 0.7),
        "stab": (lambda: m.normalize(np.concatenate([m.tongue_click(1.7), m.wet(0.18, 71)])), 0.7),
        "press": (lambda: m.tongue_click(1.5), 0.8), "burp": (m.burp, 1.0),
        "gulp": (lambda: m.tongue_click(0.8, 0.1), 0.45), "puff": (lambda: m.tongue_click(0.5, 0.2), 0.8),
        "pull": (lambda: m.tongue_click(0.7, 0.12), 0.7),
        "text": (lambda: m.syllable("p", 60, 0.07, "a", vibrato=0), 0.13),
        "breath": (lambda: m.breath(1.9, True, 73), 0.5),
        "firm": (lambda: textures()[0], 1.0), "springy": (lambda: textures()[2], 0.85), "limp": (lambda: textures()[5], 1.5),
    }
    for at, cue in track.cues:
        if cue in makers:
            make, level = makers[cue]
            sound = once(cue, make)
            if track.dark[0] <= at < track.dark[1]:
                sound = 0.6 * m.normalize(m.lowpass(sound, 700))  # 閉じた口の中では、こもって聞こえます。
            track.put(sound, at, level, 0.5, "sfx", 0.12)


def textures():
    from make_game_sounds import textures as make
    return once("textures", make)


def cheers(track, limit=99, level=0.45):
    for index, at in enumerate(track.times("land")[:limit]):
        track.put(once(("cheer", index % 3), lambda: m.cheer(seed=80 + index * 11, base=65 + 2 * (index % 3))), at + 1.0, level, bus="sfx", send=0.2)


# --- 場面 ---

def hook(track):
    track.put(m.breath(0.95, True, 90), 0.0, 0.35, bus="sfx")
    for beat, tone in ((3, 0.8), (4, 0.8), (4.5, 1.1), (5, 0.8)):
        track.beat(m.tongue_click(tone), beat, 0.4, 0.4 + 0.2 * (tone > 1), send=0.4)
    chord(track, 7.5, [62, 65, 69], 2.3, 0.25, [(0, "m"), (0.3, "o"), (1, "m")], singers=2, seed=2)  # 祈りのハミング
    track.beat(m.tongue_click(0.6), 11, 0.45, send=0.5)  # 牛の前の、長い間
    fanfare = [(14, 62, 0.25), (14.25, 62, 0.25), (14.5, 62, 0.25), (15, 66, 0.5), (15.5, 64, 0.5), (16, 69, 1.8)]
    lead(track, fanfare, 0.4, "p", "a", 0.4)
    lead(track, [(b, n - 5, l) for b, n, l in fanfare], 0.28, "p", "a", 0.62)
    bass(track, [(15, 38, 0.5), (16, 38, 1.5)], 0.45)
    cheers(track)


def title(track, grand=True):
    start = track.first("choir", track.first("title", 0)) / BEAT
    chord(track, start, [38, 50, 57, 62, 66, 69, 74], 4, 1.0, [(0, "o"), (0.12, "a"), (1, "a")], singers=4, seed=3)
    if not grand:
        return
    chord(track, 4, [34, 46, 58, 62, 65, 70], 2, 0.85, singers=3, seed=4)
    chord(track, 6, [36, 48, 60, 64, 67, 72], 2, 0.85, singers=3, seed=5)
    chord(track, 8, [38, 50, 57, 62, 66, 74], 0.7, 1.0, singers=3, seed=6, release=0.05)
    track.beat(m.kick(0.4), start, 0.9)
    beatbox(track, 4, 8, {0, 0.75, 1.5, 2, 2.75, 3.5}, {1, 3}, 0.25)
    bass(track, [(4, 34, 0.5), (4.75, 34, 0.5), (5.5, 34, 0.5), (6, 36, 0.5), (6.75, 36, 0.5), (7.5, 37, 0.5)], 0.5)
    lead(track, [(4, 74, 0.5), (4.5, 77, 0.5), (5, 74, 1), (6, 76, 0.5), (6.5, 79, 0.5), (7, 76, 1)], 0.22, "w", "a", 0.6)


GROOVE = [(0, 38, 0.5), (0.75, 38, 0.25), (1.5, 41, 0.5), (2, 43, 0.5), (2.75, 41, 0.25), (3.5, 36, 0.4)]


def real(track):
    """実写です。映像の中の音は使わず、題名と遊び方をつなぐ、軽い調子だけを敷きます。"""
    beats = track.seconds / BEAT
    beatbox(track, 0, beats - 0.5, {0, 1.5, 2}, {1, 3}, 0.5, 0.8)
    bass(track, [(lap + b, n, l) for lap in range(0, int(beats), 4) for b, n, l in GROOVE if lap + b < beats - 0.5], 0.5)


def play(track):
    bites = track.times("bite")
    inside = min([t for t in bites if 11 * BEAT < t < 15 * BEAT], default=14.2 * BEAT)
    stab, dark = track.first("stab", 9 * BEAT), track.first("dark", 25.5 * BEAT)
    press, pull, born = track.first("press", 33.5 * BEAT), track.first("pull", 37 * BEAT), track.first("spit", 38 * BEAT)
    land = track.first("land", 40 * BEAT)
    track.dark = (dark, pull)

    chord(track, 0.4, [62, 65, 69], 3.4, 0.24, [(0, "m"), (0.4, "o"), (1, "m")], singers=2, seed=2)

    # 1. 刺す。弾む調子で始め、刺した瞬間に合いの手を入れます。
    bass(track, [(5 + s + b, n, l) for s in (0, 4) for b, n, l in GROOVE if 5 + s + b < 10.5], 0.5)
    beatbox(track, 5, 10.5, {0, 1.5, 2}, {1, 3}, 0.5, 0.8)
    lead(track, [(5.5, 65, 0.4), (6, 67, 0.4), (7, 69, 0.4), (7.5, 67, 0.4)], 0.25, "d", "u", 0.6)
    lead(track, [(stab / BEAT + 0.5, 74, 0.7)], 0.32, "w", "a", 0.6)
    # 2. 口に入れる。半音ずつ上がり、噛んで断ち切ります。
    climb = inside / BEAT - 10.5
    for step in range(int(climb * 2)):
        beat = 10.5 + step * 0.5
        lead(track, [(beat, 62 + step, 0.42)], 0.2 + 0.035 * step, "d", "u", 0.5)
        track.beat(once("kick", m.kick), beat, 0.4 + 0.06 * step, send=0.02)
    chord(track, 10.5, [50, 57], climb, 0.3, [(0, "m"), (0.5, "u"), (1, "a")], singers=2, seed=10, gain=[(0, 0.2), (1, 1)], release=0.02)
    track.silence(inside, 15 * BEAT, 0.01)
    # 3. 先が変わる。食感の音を主役にするので、伴奏は指を鳴らすくらいにします。
    beatbox(track, 15, dark / BEAT, {0}, set(), 1, 0.35)
    bass(track, [(at, n, 0.4) for at, n in ((15, 38), (15.5, 41), (18, 43), (18.5, 41), (21, 43), (21.5, 41), (24, 38), (24.5, 36)) if at < dark / BEAT], 0.25)
    # 4. 暗闇。聞こえるのは、鼓動と、口の中の音だけです。
    beat = dark / BEAT
    while beat * BEAT < press:
        track.beat(m.lowpass(m.kick(0.3), 160), beat, 0.8, send=0)
        track.beat(m.lowpass(m.kick(0.3), 130), beat + 0.45, 0.5, send=0)
        beat += 2
    track.put(m.lowpass(m.wet(press - dark, 92, bubbles=5), 900), dark, 0.16, send=0)
    found = max([t for t in track.times("springy") if t > dark], default=32 * BEAT)
    track.put(m.lowpass(m.voice([(0, 60), (0.35, 67), (1, 65)], 0.42, [(0, "m"), (1, "m")], seed=97, vibrato=0), 1400), found + 0.38, 0.9, bus="sfx", send=0.03)
    at, step = press + 0.25, 0.25
    while at < pull - 0.02:  # だんだん細かくなる太鼓です。
        near = (at - press) / (pull - press)
        track.put(m.lowpass(once("kick", m.kick), 250 + 900 * near), at, 0.25 + 0.3 * near, send=0)
        step = 0.25 if near < 0.35 else 0.125 if near < 0.75 else 0.0625
        at += step
    track.put(m.lowpass(m.choir([50, 56, 62], pull - press, [(0, "m"), (0.7, "u"), (1, "o")], singers=2, seed=11, attack=0.3, release=0.02, gain=[(0, 0.2), (1, 1)]), 1500), press, 0.3)
    track.silence(pull, born, 0.01)
    # 5. 生まれる。飛んでいる間は声を伸ばし、届いて歓声を受けてから伴奏に入ります。
    chord(track, born / BEAT, [50, 57, 62, 66, 69], (land - born) / BEAT + 0.4, 1.0, [(0, "a"), (0.5, "o"), (1, "a")], singers=2, seed=12, attack=0.01)
    start = np.ceil((land + 0.9) / BEAT)
    stop = max([t for t in bites if t > born], default=track.seconds) / BEAT
    chord(track, start, [38, 50, 57, 62, 66, 69, 74], 2, 0.75, [(0, "o"), (0.15, "a"), (1, "a")], singers=3, seed=3)
    cheers(track, 1, 0.6)
    bass(track, [(s + b, n, l) for s in (start, start + 4) for b, n, l in
                 [(0, 38, 0.5), (0.75, 38, 0.25), (1.5, 42, 0.5), (2, 45, 0.5), (3, 47, 0.5)] if s + b < stop], 0.5)
    beatbox(track, start, stop, {0, 0.75, 2}, {1, 3}, 0.25, 0.85)
    lead(track, [(born / BEAT + b, n, l) for b, n, l in ((5, 74, 0.25), (5.25, 74, 0.25), (5.5, 74, 0.25), (5.75, 78, 0.6), (6.5, 76, 0.4), (7, 81, 1), (8, 78, 0.8))], 0.36, "p", "a", 0.42)
    chord(track, born / BEAT + 7, [38, 50, 57, 62, 66, 74], 1.8, 0.7, singers=3, seed=6, release=0.05)


def places(track):
    """食感の音は毎回同じにし、和音だけを場所ごとに 1 段ずつ上げます。"""
    stops = track.times("place")
    chord(track, 0.4, [62, 65, 69], 2.4, 0.26, [(0, "m"), (0.4, "o"), (1, "m")], singers=2, seed=21)
    for index, at in enumerate(stops):
        beat, up = at / BEAT, (0, 2, 4, 7)[index % 4]
        chord(track, beat, [50 + up, 57 + up, 62 + up, 66 + up], 1.6, 0.55, [(0, "o"), (0.15, "a"), (1, "a")], singers=2, seed=22 + index, release=0.1)
        bass(track, [(beat + b, 38 + up, 0.4) for b in (0, 0.75, 1.5, 2.5)], 0.4)
        beatbox(track, beat, beat + 3.25, {0, 1.5}, {1, 3}, 0.5, 0.6)
        lead(track, [(beat + 2, 74 + up, 0.4), (beat + 2.5, 78 + up, 0.6)], 0.28, "p", "a", 0.45)


def wrong(track):
    slow_from, slow_to, slowness = 9.75, 13.25, 0.6

    def on_film(land, after):
        """落ちてからのゲームの秒数を、スローモーションを含む映像の秒に直します。"""
        at = land + after
        if land >= slow_from or at <= slow_from:
            return at
        return slow_from + (at - slow_from) / slowness

    chord(track, 11, [62, 65, 69], 3.8, 0.28, [(0, "m"), (0.4, "o"), (1, "m")], singers=2, seed=13)
    track.silence(15 * BEAT, 16 * BEAT)
    effects = {}
    for name in ("WishPlaqueBreak", "VillagerCollapse", "WrongFoodBurn"):
        x, rate = sf.read(EFFECTS / f"{name}.wav", always_2d=True)
        effects[name] = m.normalize(resample_poly(np.repeat(x, 2, 1)[:, :2], SR // np.gcd(SR, rate), rate // np.gcd(SR, rate)))
    lands = track.times("land")
    for index, land in enumerate(lands):
        main = index == len(lands) - 1  # いちばん大きな失敗は、最後の豚です。
        slowed = main and land < slow_from
        for name, after, level in (("WrongFoodBurn", 1.0, 0.32), ("WishPlaqueBreak", 1.2, 1.5), ("VillagerCollapse", 1.4, 0.6)):
            sound = effects[name]
            if slowed and on_film(land, after) >= slow_from - 0.3:
                sound = np.stack([np.interp(np.arange(0, len(sound), slowness), np.arange(len(sound)), sound[:, c]) for c in (0, 1)], 1)
            track.put(sound, on_film(land, after), level * (1 if main else 0.6), bus="sfx", send=0.15)
        track.put(m.gasp(44 + index), on_film(land, 0.75), 0.5 if main else 0.35, 0.4 + 0.1 * index, "sfx", 0.2)
        if index < 4:
            ouch = m.voice([(0, 70 + index), (0.2, 72 + index), (1, 60 + index)], 0.6, [(0, "o"), (0.4, "o"), (1, "u")], seed=95 + index, size=1.35, breath=0.1)
            track.put(ouch, on_film(land, 1.5), 0.3, 0.6, "sfx", 0.2)
    chord(track, 19.5, [38, 41, 44, 50], 8.6, 0.4, [(0, "u"), (0.5, "o"), (1, "u")], singers=2, seed=14, attack=0.4)  # 祈りが割れる間の、不吉な声
    for lap, shift in ((3, 0), (7, 1)):  # 失敗のたびに、半音ずつ上がって焦ります。
        bass(track, [(lap + b, n + shift, 0.24) for b, n in ((0, 38), (0.5, 44), (1, 41), (1.5, 39), (2, 38), (2.5, 44), (3, 41), (3.25, 42), (3.5, 43))], 0.5)
        beatbox(track, lap, lap + 3.75, {0, 0.75, 1.25, 2, 2.75}, {1, 2.5, 3, 3.5}, 0.25, 0.85)
        lead(track, [(lap + 1, 74 + shift, 0.24), (lap + 1.25, 73 + shift, 0.24), (lap + 1.5, 74 + shift, 0.24), (lap + 2.5, 80 + shift, 0.4), (lap + 3, 79 + shift, 0.4)],
             0.28, "y", "a", 0.6)
    lead(track, [(28.75, 65, 0.6), (29.5, 64, 0.6), (30.25, 63, 1.3)], 0.42, "w", "a", 0.5, 0.3, vibrato=0.6)  # 「ワ・ワ・ワー」
    bass(track, [(28.75, 41, 0.6), (29.5, 40, 0.6), (30.25, 39, 1.2)], 0.45, "b", "o")


def myth(track):
    moon, job = track.first("moon", 10 * BEAT), track.first("job", 19 * BEAT)
    killed = track.first("killed", 15 * BEAT)
    # 都節の音階（レ・ミ♭・ソ・ラ・シ♭）です。のどを鳴らす低音の上で、1 人が唱えます。
    drone = m.choir([38, 45], moon + 0.2, [(0, "o"), (0.2, "u"), (0.4, "o"), (0.6, "i"), (0.8, "o"), (1, "u")], singers=2, seed=7, attack=0.4, release=0.3)
    track.put(drone, 0, 0.26, send=0.3)
    lead(track, [(0.5, 69, 0.9), (1.5, 70, 0.4), (2, 67, 0.9), (3, 62, 0.9), (4, 63, 0.8)], 0.34, "h", "o", 0.45, 0.6, tilt=1.3)
    for beat in (0, 1, 2, 2.5, 3, 4, 4.4, 4.65, 4.85):
        track.beat(m.tongue_click(0.55), beat, 0.4, 0.35, send=0.6)
    for at, note in zip((track.times("spit") + [2.5, 3.25, 4.0])[:3], (67, 70, 74)):  # 一品出すたびに、唱える声が上がります。
        lead(track, [(at / BEAT + 0.3, note, 1.0)], 0.38, "h", "a", 0.45, 0.6)
        track.put(m.syllable("p", [(0, note + 7), (1, note)], 0.16, "o"), at, 0.3, 0.62)
    night = max(1.0, killed - moon)
    track.put(m.choir([38, 39, 45, 51], night, [(0, "u"), (0.6, "o"), (1, "a")], singers=3, seed=8, attack=0.4, gain=[(0, 0.25), (1, 1)]), moon, 0.7, send=0.5)
    track.beat(m.voice([(0, 50), (0.5, 47), (1, 44)], 0.8, [(0, "m"), (0.5, "e"), (1, "u")], seed=98, tilt=0.8), moon / BEAT + 2, 0.5, 0.65)  # 月の「うげえ」
    track.silence(killed, job)
    track.put(m.bite(47), killed, 1.0, bus="sfx", send=0)
    beat = job / BEAT
    lead(track, [(beat, 62, 0.4), (beat + 0.5, 66, 0.4), (beat + 1, 69, 0.4), (beat + 1.5, 74, 0.5), (beat + 2, 69, 0.4), (beat + 2.5, 74, 0.4), (beat + 3, 78, 1.6)], 0.42, "p", "a", 0.45)
    bass(track, [(beat, 38, 0.5), (beat + 1, 45, 0.5), (beat + 1.5, 38, 0.5), (beat + 2, 43, 0.5), (beat + 2.5, 45, 0.4), (beat + 3, 38, 1.5)], 0.5)
    beatbox(track, beat, beat + 3.25, {0, 1, 2}, {0.5, 1.5, 2.5}, 0.25, 0.8)
    chord(track, beat + 3, [50, 57, 62, 66, 69], 1.8, 0.6, singers=3, seed=6)


def gift(track):
    end = track.seconds / BEAT
    gives, bloom = track.first("gives", 10 * BEAT) / BEAT, track.first("bloom", 20.5 * BEAT) / BEAT
    # ひとりの声で始め、1 つ配るたびに合唱が増えます。
    alone = [(1.5, 62, 1.5), (3, 66, 1), (4, 69, 1.5), (5.5, 66, 0.5), (6, 64, 1), (7, 62, 1.8)]
    for beat, note, length in alone:
        track.beat(m.voice(note, length * BEAT + 0.12, [(0, "u"), (0.4, "o"), (1, "u")], seed=int(beat * 10), breath=0.12, attack=0.08, release=0.15), beat, 0.15, send=0.9)
    given = [t / BEAT for t in track.times("spit")] or [10, 12.5, 15, 17.5]
    steps = [[50, 57, 62, 66], [47, 54, 62, 66, 71], [43, 55, 59, 62, 67, 71], [45, 52, 57, 61, 64, 69, 73]]
    for index, (start, notes) in enumerate(zip(given, steps)):
        stop = given[index + 1] if index + 1 < min(len(given), len(steps)) else bloom
        chord(track, start, notes, stop - start + 0.15, 0.3 + 0.08 * index, [(0, "o"), (0.2, "a"), (1, "a")], singers=1 + index, seed=16 + index)
    lead(track, [(gives, 74, 1.5), (gives + 2.5, 78, 1.5), (gives + 5, 79, 1.5), (gives + 7.5, 81, 1), (gives + 8.5, 80, 1.5), (bloom, 81, 1.4), (bloom + 1.5, 86, 1.9)],
         0.25, "", "a", 0.55, 0.6, 1.2, vibrato=0.4)
    beatbox(track, gives + 5, bloom, {0, 2}, {1, 3}, 0.5, 0.45)
    chord(track, bloom, [38, 50, 57, 62, 66, 69, 74, 78], end - bloom - 0.3, 1.25, [(0, "o"), (0.12, "a"), (1, "a")], singers=4, seed=20, release=0.3)
    track.beat(m.kick(0.4), bloom, 0.9)
    beatbox(track, bloom + 0.5, end - 1, {0, 1, 2}, {0.5, 1.5, 2.5}, 0.25, 0.6)
    cheers(track, 4, 0.24)
    for index in range(3):
        track.beat(m.cheer(1.1, 12, 200 + index, 65 + 2 * index), bloom + 0.15 + index * 0.9, 0.42, send=0.2)


def end(track):
    title(track, grand=False)
    chord(track, 4, [34, 46, 58, 62, 65, 70], 2, 0.8, singers=3, seed=4)
    chord(track, 6, [36, 48, 60, 64, 67, 72], 2, 0.8, singers=3, seed=5)
    beatbox(track, 4, 8, {0, 0.75, 1.5, 2, 2.75, 3.5}, {1, 3}, 0.25, 0.9)
    bass(track, [(4, 34, 0.5), (4.75, 34, 0.5), (5.5, 34, 0.5), (6, 36, 0.5), (6.75, 36, 0.5), (7.5, 37, 0.5)], 0.5)
    bite = track.first("last bite", 8 * BEAT + 0.1)
    last = track.first("last title", 15 * BEAT)
    track.silence(bite, last, 0.02)
    chord(track, last / BEAT, [38, 50, 57, 62, 66, 74], 5.5, 1.0, [(0, "o"), (0.12, "a"), (1, "m")], singers=4, seed=6, release=1.6)
    track.beat(m.kick(0.4), last / BEAT, 0.9)
    sorry = track.first("sorry", 7.2) + 0.1
    for at, note, vowel in ((sorry, 67, "m"), (sorry + 0.3, 62, "m")):
        track.put(m.voice(note, 0.27, [(0, "m"), (1, vowel)], seed=note, size=1.25, vibrato=0), at, 0.3, bus="sfx", send=0.02)


SCENES = {f.__name__: f for f in (hook, title, real, play, places, wrong, myth, gift, end)}


def read_cues(path):
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as lines:
        return [(float(row[0]), row[1].strip()) for row in csv.reader(lines) if len(row) >= 2]


def length_of(path):
    found = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True, check=True)
    return float(found.stdout)


def measure(x):
    """ffmpeg で、全体の大きさ（LUFS）と、本当の山（dB）を測ります。"""
    run = subprocess.run(["ffmpeg", "-hide_banner", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-af", "ebur128=peak=true", "-f", "null", "-"],
                         input=x.astype(np.float32).tobytes(), capture_output=True, check=True)
    tail = run.stderr.decode()[-900:]
    return float(re.search(r"I:\s+(-?[\d.]+) LUFS", tail)[1]), float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", tail)[1])


def limit(x, ceiling):
    top = np.max(np.abs(x), 1)
    need = np.minimum(1, ceiling / np.maximum(top, 1e-9))
    held = -maximum_filter1d(-need, int(0.008 * SR))
    return x * uniform_filter1d(held, int(0.004 * SR))[:, None]


def master(x):
    x = m.highpass(x, 28)
    x = x + 0.55 * m.highpass(x, 1800)  # 母音と子音を、小さなスピーカーでも聞き取れるようにします。
    gain = 1.0
    ceiling = 10 ** (PEAK_DB / 20) * 0.97
    for _ in range(5):
        out = limit(np.tanh(x * gain * 0.8) / 0.8, ceiling)
        loudness, peak = measure(out)
        if abs(loudness - LOUDNESS) < 0.2:
            break
        gain *= 10 ** ((LOUDNESS - loudness) / 20)
    print(f"全体 {len(out) / SR:.2f} 秒 {loudness:.1f} LUFS 山 {peak:.1f} dB")
    return out


def main():
    folder, output = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    parts = []
    at = 0.0
    for shot in SHOTS:
        if shot in OPTIONAL and not (folder / f"{shot}.mp4").exists():
            continue
        seconds = length_of(folder / f"{shot}.mp4")
        track = Track(seconds, read_cues(folder / f"{shot}.csv"))
        SCENES[shot](track)
        common_cues(track)
        part = track.mix()
        rms = 20 * np.log10(np.sqrt(np.mean(part**2)) + 1e-9)
        print(f"{shot:6s} {at:6.2f}〜{at + seconds:6.2f} 秒 合図 {len(track.cues):2d} 個 {rms:5.1f} dB")
        parts.append(part)
        at += seconds
    sf.write(output, master(np.concatenate(parts)), SR, subtype="PCM_24")


if __name__ == "__main__":
    main()
