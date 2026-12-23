#!/bin/bash
# 動く絵コンテを書き出します。使い方: ./build.sh <作業フォルダ>（<作業フォルダ>/final に 1 本目のコマがある前提です）
set -e
cd "$(dirname "$0")"; O=$1; N=4
python3 score.py "$O/amaze.wav" > "$O/amaze_score.log"
pids=(); for i in 0 1 2 3; do python3 animatic.py "$O/final" "$O/amaze$i.mp4" - --part $i/$N & pids+=($!); done
for p in "${pids[@]}"; do wait "$p"; done
for i in 0 1 2 3; do echo "file '$O/amaze$i.mp4'"; done > "$O/amaze.txt"
D=$(python3 -c "import plan; print(plan.T.TOTAL / plan.T.FPS)")
ffmpeg -y -loglevel error -f concat -safe 0 -i "$O/amaze.txt" -i "$O/amaze.wav" -map 0:v -map 1:a -c:v copy -af "volume=1dB,alimiter=limit=0.84:level=0,apad" -c:a aac -b:a 320k -ar 48000 -t "$D" -movflags +faststart "$O/MouthOfGod_AMAZE_Animatic.mp4"
