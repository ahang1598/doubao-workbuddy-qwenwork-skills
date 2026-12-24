#!/usr/bin/env bash
# 出片
# 用法：bash render_video.sh <composition-id> <输出mp4> [额外参数...]
set -euo pipefail

CID="${1:?用法: bash render_video.sh <composition-id> <输出mp4>}"
OUT="${2:?用法: bash render_video.sh <composition-id> <输出mp4>}"
shift 2 || true

mkdir -p "$(dirname "$OUT")"
echo "开始渲染 $CID -> $OUT（长任务，请耐心等待）"
npx remotion render "$CID" "$OUT" --loglevel=info "$@"
echo "已完成：$OUT"

if command -v ffprobe >/dev/null 2>&1; then
  echo "--- 成片元数据 ---"
  ffprobe -v error -select_streams v:0 \
    -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames,duration \
    -show_entries format=size \
    -of default=noprint_wrappers=1 "$OUT"
fi
