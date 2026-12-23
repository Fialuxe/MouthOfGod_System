#!/bin/bash
# 完成した動画の 2 か所を、Unity の録画に差し替えます。元の動画は変えません。
# 使い方: ./build_unity.sh <録画の場所> <build.sh の書き出し先>
set -eu
cd "$(dirname "$0")"; export TEASER_FONTS="${TEASER_FONTS:-$(cd ..; pwd)/fonts}"
REC=$1; O=$2; N="$O/frames_unity"; p=()
python3 unity_frames.py "$REC" "$O/frames" "$N"
for j in 27:43 101:116; do for i in 0 1; do python3 finish.py "$N" "$O/u${j%%:*}_$i.mp4" --beats $j --part $i/2 & p+=($!); done; done
for q in "${p[@]}"; do wait "$q"; done
# 差し替える所は、405〜644 コマと 1515〜1739 コマです（1 拍は 15 コマ）
ffmpeg -y -loglevel error -i "$O/mouthofgod_teaser.mp4" -i "$O/u27_0.mp4" -i "$O/u27_1.mp4" -i "$O/u101_0.mp4" -i "$O/u101_1.mp4" -filter_complex \
 "[0:v]split=3[a][b][c];[a]trim=end_frame=405,setpts=PTS-STARTPTS[a1];[b]trim=start_frame=645:end_frame=1515,setpts=PTS-STARTPTS[b1];[c]trim=start_frame=1740,setpts=PTS-STARTPTS[c1];[a1][1:v][2:v][b1][3:v][4:v][c1]concat=n=7:v=1:a=0[v]" \
 -map "[v]" -map 0:a -c:v libx264 -preset medium -crf 16 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a copy -movflags +faststart "$O/mouthofgod_teaser_unity.mp4"
