#!/bin/bash
# クラウドで、本編の村のカットを後ろから順に描きます。1 カット描くごとに、いまのブランチの share/ にプッシュします。使い方: ./cloud_part.sh <コマの場所>
cd "$(dirname "$0")"; O=$1; mkdir -p "$O"; B=$(git branch --show-current)
for n in $(python3 share.py list); do
  [ -s share/$n.mkv ] && continue
  for k in 1 2 3; do python3 render.py "$O" --scene main --only $n --size 1920x1080 >> "$O/main.log" 2>&1 && break; done
  python3 share.py pack "$O" $n share && git add share/$n.mkv && git commit -qm "ティザーのコマを運ぶ: $n" || { echo "NG $n"; continue; }
  for k in 1 2 3 4; do git push -q -u origin "$B" && break; sleep 10; done; echo "OK $n"
done
echo ALLDONE
