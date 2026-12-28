#!/usr/bin/env bash
# 約 35 秒のティザーを mitama_teaser.mp4 に書き出します。描画には、Blender 5.1 と OptiX の使える GPU が要ります。
# Blender の Python には、pyyaml・xxhash・UnityPy・pillow・scipy を入れておきます。
# 先に、題字の絵を cache/title.png に置きます。このリポジトリには入れていません。
# cache/ のほかの素材は入っています: loft_8k.exr と wood_table_001_{diff,rough}.jpg（どちらも Poly Haven、CC0）、person.blend（person.py で作った体験者）。
# デバイスの形は device_body.stl を読みます。本物の STL（単位は mm、先端が +z）に差し替えられます。
# 計算してある服（cache/cloth）と、描いてあるコマ（frames）は飛ばします。作り直すときは、そのファイルを消します。
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p build
export BLENDER="${BLENDER:-blender}"
printf '%s\n' walk face push mouth birth tour0 tour1 tour2 petal | xargs -P 4 -L 1 "$BLENDER" -b -t 3 --python-exit-code 1 -P acting.py --
"$BLENDER" -b --python-exit-code 1 -P film.py -- petal  # ほかの場面と続けて描くと花びらが黒くなることがあるので、別に起動します
"$BLENDER" -b --python-exit-code 1 -P film.py
python audio.py
python finish.py
ffmpeg -nostdin -v error -y -i mitama_teaser.mp4 -vf scale=1280:-2:flags=lanczos -c:v libx264 -preset slow -crf 25 -pix_fmt yuv420p -c:a aac -b:a 160k -movflags +faststart mitama_teaser_720p.mp4  # スマートフォンでも開きやすい軽い版です
ffmpeg -nostdin -v error -y -ss 20.9 -i mitama_teaser.mp4 -frames:v 1 -update 1 -q:v 3 poster.jpg
