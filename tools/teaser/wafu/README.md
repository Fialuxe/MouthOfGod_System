# 和風ティザー

A MAZE. の審査員に見せる、約 97 秒のティザー動画を作るスクリプトです。最初の 30 秒でゲームの楽しさを見せます。残りで、話・遊び方・面白い所を説明します。

## 作り方

Apple シリコンの Mac では、次の順に実行します。リポジトリの一番上で実行してください。

```
tools/teaser/wafu/setup_mac.sh
source tools/teaser/.venv/bin/activate
SIZE=1920x1080 caffeinate -i tools/teaser/wafu/build.sh ~/Movies/mouthofgod
```

`~/Movies/mouthofgod/mouthofgod_teaser.mp4` ができます。途中で止めても、同じコマンドで続きから描けます。

`render.py` は、使える GPU を自動で選びます。どれを使ったかは、`frames` の中のログの `DEVICE` の行に出ます。M1 の Mac の GPU で動くことを確かめました。1920x1080 で 1 コマに 8〜13 秒かかります。GPU で描けないときは、`TEASER_CPU=1` を付けると CPU で描きます。GPU がない 4 コアのマシンでは、3 時間ほどかかる見込みです。

曲は `score.m4a` に入っています。作り直すときだけ、fluidsynth と音源を用意して `score.py` を実行します。

| ファイル | 役割 |
|---|---|
| `plan.py` | カットの順番と長さを決めます |
| `live.py` | 口の中・障子の影・器具・ご飯を 3D で作ります |
| `game.py` | ゲームの場面を、リポジトリのモデルで組み立てます |
| `render.py` | コマを描きます |
| `score.py` | 曲と効果音を作ります |
| `finish.py` | 色・文字・霞を重ねます |

## 実物と違う所

- ゲームの場面は、Blender で組み立て直した絵です。Unity の画面を録画したものではありません。
- 器具の形は想像で作りました。
- 膨らみの大きさは、仮の値に合わせています。
- 絵馬が割れる演出は、まだ develop に入っていないブランチの実装を元にしています。`broken/` の素材も、そのブランチから写しました。
