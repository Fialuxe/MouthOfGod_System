# Unity なしでシーンを読み込む

`Assets/` のシーンと Prefab を読み、Blender の中に組み立てます。Unity は起動しません。配置を確かめるときや、絵や動画の素材を作るときに使います。

## 使い方

Blender が要ります。Windows の Blender 5.1 で、`Main.unity` と `Tutorial.unity` を読めることを確かめました。どちらも 13 秒ほどです。

最初に 1 回だけ、Blender の Python にパッケージを入れます。

```
<Blender のフォルダ>/5.1/python/bin/python -m pip install xxhash pyyaml UnityPy pillow
```

リポジトリの一番上で実行します。シーンのパスは `Assets/` から書きます。

```
blender -b --python-exit-code 1 -P tools/unity-scene-loader/open_scene.py -- Scenes/Main.unity main.blend
blender -b --python-exit-code 1 -P tools/unity-scene-loader/open_scene.py -- Scenes/Main.unity main.png
```

- `.blend` は、Blender で開いて自由に見られます。
- `.png` は、全体を斜め上から見た確認用の絵です。`Tutorial.unity` のような室内は、壁の外から写ります。室内は `.blend` で見ます。

書き出したファイルは、コミットしません。

## Unity と違う所

- スクリプトは動きません。Play 中に生まれる物は出ません。
- 水のような専用のシェーダーは再現しません。白い面になる所があります。
- 明かりと影は、Unity と違います。最後の見た目は Unity で確かめます。

## 自分のスクリプトから使う

`unity_scene.py` を import します。

| 関数 | 役割 |
|---|---|
| `load(path)` | シーンか Prefab を読み、物の木を返します |
| `place(roots, coll)` | 物の木を、Blender のコレクションに置きます |
| `asset(rel)` | `Assets/` からのパスを、完全なパスにします |
| `HOOK` | マテリアルの名前ごとに、作り方を差し替える表です |

使った例は、[アーカイブ](../archive/README.md)の動画のスクリプトにあります。
