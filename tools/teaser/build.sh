#!/bin/bash
# 3D のコマ・文字・音を合わせて、動画に書き出します。
# 使い方: ./build.sh <作業フォルダ>（<作業フォルダ>/final に shots.py のコマがある前提です）
set -e
cd "$(dirname "$0")"; O=$1; N=4
[ -f "$O/music.wav" ] || python3 music.py "$O/music.wav"
pids=(); for i in $(seq 0 $((N-1))); do python3 comp.py "$O/final" "$O/part$i.mp4" - --part $i/$N & pids+=($!); done
for p in "${pids[@]}"; do wait "$p"; done
for i in $(seq 0 $((N-1))); do echo "file '$O/part$i.mp4'"; done > "$O/parts.txt"
D=$(python3 -c "import timeline as T; print(T.TOTAL / T.FPS)")
L=$(ffmpeg -hide_banner -i "$O/music.wav" -af "highshelf=f=5000:g=2,ebur128" -f null - 2>&1 | grep 'I:' | tail -1 | awk '{print $2}')
G=$(python3 -c "print(-14 - ($L))")
ffmpeg -y -loglevel error -f concat -safe 0 -i "$O/parts.txt" -i "$O/music.wav" -map 0:v -map 1:a -c:v copy \
  -af "highshelf=f=5000:g=2,volume=${G}dB,alimiter=limit=0.84:level=0,apad" -c:a aac -b:a 320k -ar 48000 -t "$D" -movflags +faststart "$O/MouthOfGod_Beta_Teaser.mp4"
