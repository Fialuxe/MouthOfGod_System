#!/bin/bash
# 場面の動画に音を付けて、応募用の映像 1 本にします。
# 使い方: assemble_film.sh 場面の動画のフォルダ 出力.mp4 [実写の動画] [green]
# 実写を渡すと、題名のすぐ後に入れます。長さは 0.5 秒の倍数に切り詰め、8 秒までにします。
#   背景が透明な動画（ProRes 4444 の .mov など）: 人だけを、水玉の背景に重ねます。
#   緑の布の前で撮った動画: 最後に green を付けると、緑を消して重ねます。
#   それ以外: 画面いっぱいに映します。
set -euo pipefail
folder=$1
output=$2
here=$(cd "$(dirname "$0")" && pwd)
fade_seconds=1.5
rm -f "$folder/real.mp4"
if [ $# -ge 3 ]; then
  person=$3
  layout="scale=-2:900,setsar=1"
  encode=(-an -r 30 -c:v libx264 -crf 14 -pix_fmt yuv420p)
  seconds=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$person" | awk '{s = int($1 * 2) / 2; print (s > 8 ? 8 : s)}')
  pixels=$(ffprobe -v error -select_streams v:0 -show_entries stream=pix_fmt -of csv=p=0 "$person")
  if [ "${4:-}" = green ]; then
    cut="chromakey=0x00FF00:0.18:0.06,despill=green,$layout"
  elif [[ $pixels == *a* && $pixels != gray* ]]; then
    cut="$layout"
  else
    cut=""
  fi

  if [ -n "$cut" ]; then
    ffmpeg -loglevel error -y -i "$folder/realback.mp4" -i "$person" -t "$seconds" \
      -filter_complex "[1:v]fps=30,$cut[person];[0:v][person]overlay=(W-w)/2:H-h" "${encode[@]}" "$folder/real.mp4"
  else
    ffmpeg -loglevel error -y -i "$person" -t "$seconds" \
      -vf "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,setsar=1" "${encode[@]}" "$folder/real.mp4"
  fi
fi

inputs=()
count=0
for shot in hook title real play places wrong myth gift end; do
  if [ -f "$folder/$shot.mp4" ]; then
    inputs+=(-i "$folder/$shot.mp4")
    count=$((count + 1))
  fi
done

"${PYTHON:-python3}" "$here/make_film_sound.py" "$folder" "$folder/sound.wav"
length=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$folder/sound.wav")
fade="t=out:st=$(awk "BEGIN {print $length - $fade_seconds}"):d=$(awk "BEGIN {print $fade_seconds - 0.2}")"
ffmpeg -loglevel error -y "${inputs[@]}" -i "$folder/sound.wav" \
  -filter_complex "concat=n=$count:v=1:a=0,fade=$fade[v];[$count:a]afade=$fade[a]" -map "[v]" -map "[a]" \
  -c:v libx264 -preset fast -crf 17 -maxrate 24M -bufsize 28M -pix_fmt yuv420p \
  -c:a aac -b:a 256k -movflags +faststart "$output"
