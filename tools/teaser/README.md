# ベータ版のティザー動画を作るスクリプト

Unity のシーンとプレハブのデータを読み、Blender で描いて、約 49 秒の動画にします。Unity 本体は使いません。そのため、画面は実機の録画ではありません。

## 作り方

必要な物は、Python 3・ffmpeg・`pip install bpy numpy scipy pillow UnityPy xxhash pedalboard soundfile opencv-python-headless` です。音には、fluidsynth と、下の表の音源も使います。

文字の書体は `fonts/` に置きます。別の場所に置くときは、環境変数 `TEASER_FONTS` で指定します。

```
python3 shots.py /作業フォルダ/final --spp 3
./build.sh /作業フォルダ
```

`shots.py` は 3D のコマを描きます。4 コアの CPU で約 1 時間半かかります。途中で止めても、同じコマンドで続きから描けます。`build.sh` は文字と音を重ね、`MouthOfGod_Beta_Teaser.mp4` を書き出します。

別の動画を作るときの手順は、[RECIPE.md](RECIPE.md) に書いています。

A MAZE. 用の動画の撮影表は、[amaze/SHOTS.md](amaze/SHOTS.md) にあります。動く絵コンテは `amaze/build.sh` で書き出します。必要な物は、上の物に加えて `pip install skia-python` です。

## ファイル

| ファイル | 役割 |
|---|---|
| `timeline.py` | カットの順番と長さを、曲の拍で決めます |
| `unity_scene.py` | Unity のシーン・プレハブ・材質・画面の文字を読み、Blender の中に組み立てます |
| `world.py` | 島・稽古の間・口の中などの舞台を作ります |
| `props.py` | 巫女の表情・食べ物・絵馬・飛雲・花・墨を作ります |
| `shots.py` | カメラと動きを決めて、コマを描きます |
| `music.py` | 曲と効果音を作ります |
| `comp.py` | 色・動きのぶれ・文字・題を重ねます |

## 外の素材

書体と音源は、このリポジトリに入れていません。曲は `music.py` で作ったオリジナルです。

| 素材 | 使う所 | ライセンス |
|---|---|---|
| Shippori Mincho B1（ExtraBold・Bold） | 題・漢字・字幕 | SIL OFL 1.1 |
| Anton | 英語の大きな文字 | SIL OFL 1.1 |
| MuseScore General（`musescore-general-soundfont`） | 楽器と太鼓の音 | MIT |

巫女の声と効果音の一部は、`Assets/` にある物を使います。
