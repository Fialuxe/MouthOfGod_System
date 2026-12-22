#!/bin/sh
# 道具と書体をそろえる。最初の 1 回だけ流す。ffmpeg は別に入れておく (brew install ffmpeg)。
set -e
cd "$(dirname "$0")"
python3 -m venv .venv
.venv/bin/pip -q install -r requirements.txt
mkdir -p fonts
base=https://raw.githubusercontent.com/google/fonts/main/ofl
get() { [ -f "fonts/$2" ] || curl -sfL "$base/$1" -o "fonts/$2"; }
get yujisyuku/YujiSyuku-Regular.ttf yujisyuku_YujiSyuku-Regular.ttf
get yujisyuku/OFL.txt yujisyuku_OFL.txt
get shipporimincho/ShipporiMincho-SemiBold.ttf shipporimincho_ShipporiMincho-SemiBold.ttf
get shipporimincho/OFL.txt shipporimincho_OFL.txt
echo "準備ができました。.venv/bin/python render.py で書き出せます。"
