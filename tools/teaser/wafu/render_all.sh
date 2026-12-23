#!/bin/bash
# 全部のカットを描きます。描き終わったコマは飛ばすので、止めても続きから描けます。使い方: ./render_all.sh <出力先>（大きさは SIZE=1920x1080 のように変えられます。ぼけた絵が多い live だけは LIVE_SIZE です）
cd "$(dirname "$0")"; O=$1; SIZE=${SIZE:-1440x810}; LIVE_SIZE=${LIVE_SIZE:-1440x810}
one() { for k in 1 2 3; do python3 render.py "$O" --scene $1 --only $2 --size $3 >> "$O/$1.log" 2>&1 && return; done; echo "NG $2" >> "$O/ng.log"; }
mkdir -p "$O"
for c in room live; do for n in $(python3 -c "import plan as P; print(*dict.fromkeys(c[2] for c in P.CUTS + [P.DOORS] if c[3] == '$c'))"); do one $c $n $([ $c = live ] && echo $LIVE_SIZE || echo $SIZE); done; done
one main "$(python3 -c "import plan as P; print(*[c[2] for c in P.CUTS if c[3] == 'main'], sep=',')")" $SIZE
