#!/bin/bash
# プロジェクトの写しを作り、本編の場面を Unity に録画させます。元のプロジェクトには書き込みません。
# 使い方: ./record.sh <写しを置く場所> <録画の書き出し先> [食べ物,食べ物]
set -eu
HERE="$(cd "$(dirname "$0")"; pwd)"; ROOT="$(git -C "$HERE" rev-parse --show-toplevel)"; P=$1; mkdir -p "$P" "$2"; OUT="$(cd "$2"; pwd)"
V=$(sed -n 's/^m_EditorVersion: //p' "$ROOT/ProjectSettings/ProjectVersion.txt"); rm -f "$OUT/log.txt"
for d in Assets Packages ProjectSettings Library; do [ -e "$P/$d" ] || cp -cR "$ROOT/$d" "$P/$d"; done
mkdir -p "$P/Assets/Editor"; cp "$HERE/WafuStart.cs" "$P/Assets/Editor/"; cp "$HERE/WafuRec.cs" "$P/Assets/Scripts/"
WAFU_OUT="$OUT" WAFU_ONLY="${3:-}" "/Applications/Unity/Hub/Editor/$V/Unity.app/Contents/MacOS/Unity" -batchmode -projectPath "$P" -executeMethod WafuStart.Run -logFile "$P/record.log" || true   # 録画の後は、自分でプロセスを止めます
grep -q DONE "$OUT/log.txt" && echo "録画できました"
