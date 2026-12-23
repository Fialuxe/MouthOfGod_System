#!/bin/bash
# Apple シリコンの Mac に、動画を作るのに必要な物を入れます。使い方: ./setup_mac.sh
set -e; cd "$(dirname "$0")/.."
command -v brew >/dev/null || { echo "先に Homebrew を入れてください: https://brew.sh"; exit 1; }
for p in python@3.13 ffmpeg git-lfs; do brew list $p >/dev/null 2>&1 || brew install $p; done
"$(brew --prefix)/bin/python3.13" -m venv .venv; .venv/bin/pip install -q bpy==5.3.1 numpy scipy pillow UnityPy pyyaml xxhash pedalboard soundfile opencv-python-headless
mkdir -p fonts; B=https://raw.githubusercontent.com/google/fonts/main/ofl
for f in anton/Anton-Regular bebasneue/BebasNeue-Regular kaiseidecol/KaiseiDecol-Bold reggaeone/ReggaeOne-Regular shipporiminchob1/ShipporiMinchoB1-Bold shipporiminchob1/ShipporiMinchoB1-ExtraBold yujisyuku/YujiSyuku-Regular; do
  [ -s "fonts/$(basename $f).ttf" ] || curl -fsSL "$B/$f.ttf" -o "fonts/$(basename $f).ttf"; done
git lfs pull
echo "準備ができました。次: source tools/teaser/.venv/bin/activate && SIZE=1920x1080 caffeinate -i tools/teaser/wafu/build.sh ~/Movies/mouthofgod"
