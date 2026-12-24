#!/usr/bin/env bash
# 抽关键帧做逐帧验收
# 用法：bash render_frames.sh <composition-id> <输出目录> <帧号逗号分隔>
set -euo pipefail

CID="${1:?用法: bash render_frames.sh <composition-id> <输出目录> 0,150,330}"
OUTDIR="${2:?用法: bash render_frames.sh <composition-id> <输出目录> 0,150,330}"
FRAMES="${3:-0}"

mkdir -p "$OUTDIR"
IFS=',' read -ra LIST <<< "$FRAMES"
fail=0

for f in "${LIST[@]}"; do
  f_trim="$(echo "$f" | tr -d '[:space:]')"
  [ -z "$f_trim" ] && continue
  echo "渲染帧 $f_trim ..."
  if ! npx remotion still "$CID" "$OUTDIR/frame-${f_trim}.png" --frame="$f_trim"; then
    echo "帧 $f_trim 渲染失败" >&2
    fail=1
  fi
done

echo "关键帧已输出到：$OUTDIR"
ls -1 "$OUTDIR" 2>/dev/null || true
exit $fail
