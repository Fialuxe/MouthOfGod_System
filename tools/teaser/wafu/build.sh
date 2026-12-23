#!/bin/bash
# 絵・曲・仕上げを順に作り、1 本の動画にします。使い方: ./build.sh <作業場所>（書体の場所は TEASER_FONTS）
set -e; cd "$(dirname "$0")"; O=$1; mkdir -p "$O"
./render_all.sh "$O/frames"; python3 score.py "$O/score.wav"
for i in 0 1 2 3; do python3 finish.py "$O/frames" "$O/part$i.mp4" --part $i/4 & p[$i]=$!; done; for q in "${p[@]}"; do wait $q; done
for i in 0 1 2 3; do echo "file '$O/part$i.mp4'"; done > "$O/parts.txt"
ffmpeg -y -loglevel error -f concat -safe 0 -i "$O/parts.txt" -i "$O/score.wav" -c:v copy -c:a aac -b:a 320k -shortest -movflags +faststart "$O/mouthofgod_teaser.mp4"
