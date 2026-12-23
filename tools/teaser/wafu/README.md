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
| `unity_frames.py` | Unity の録画を、曲の拍に合わせて並べ直します |

## 実物と違う所

- ゲームの場面は、Blender で組み立て直した絵です。Unity の画面を録画したものではありません。次の節の版だけは、一部が録画です。
- 器具の形は想像で作りました。
- 膨らみの大きさは、仮の値に合わせています。
- 絵馬が割れる演出は、develop に入っている実装を元に組み立てました。`broken/` の素材も、そこから写しました。

## Unity の録画に差し替える

次の 2 か所を、Unity で動かした本編の録画に差し替えた版も作れます。

- 17〜27 秒: 食べ物が村人に届いて、桜が舞う所
- 65〜73 秒: 同じ膨らみから、場所ごとに違う食べ物が生まれる所

上の `build.sh` を終えてから、次の順に実行します。録画には 4 分ほどかかります。

```
tools/teaser/wafu/unity/record.sh ~/Movies/mouthofgod/unity_project ~/Movies/mouthofgod/unity_rec
tools/teaser/wafu/build_unity.sh ~/Movies/mouthofgod/unity_rec ~/Movies/mouthofgod
```

`~/Movies/mouthofgod/mouthofgod_teaser_unity.mp4` ができます。`record.sh` はプロジェクトの写しを作り、その中だけで録画します。食べ物は、口の向きを自動で合わせて飛ばします。判定・桜・村の変化は、ゲームの動きのままです。明るさと、届く前の速さは、動画に合わせて変えています。
