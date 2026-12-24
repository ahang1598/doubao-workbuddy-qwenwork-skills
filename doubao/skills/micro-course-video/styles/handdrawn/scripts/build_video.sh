#!/usr/bin/env bash
# 逐帧渲染 + 合成音轨，一步出片。
# 用法: build_video.sh <项目目录> [vo.wav] [输出.mp4]
#   项目目录需包含 index.html、tools/capture.mjs（可从 assets/template 复制）
#   不带 vo.wav 时出无声版；环境变量 FPS / STILLS / LIMIT_FRAMES 会透传给 capture.mjs
set -euo pipefail

PROJ="$(cd "${1:?用法: build_video.sh <项目目录> [vo.wav] [输出.mp4]}" && pwd)"
VO="${2:-$PROJ/audio/vo.wav}"
OUT="${3:-$PROJ/out/video.mp4}"
FPS="${FPS:-25}"

cd "$PROJ"
mkdir -p frames out
rm -f frames/*.png

FPS="$FPS" node tools/capture.mjs
NB=$(ls frames/*.png 2>/dev/null | wc -l)
[ "$NB" -gt 0 ] || { echo "没有渲染出帧，检查 index.html 的 __seek/__ready" >&2; exit 1; }
DUR=$(awk -v n="$NB" -v f="$FPS" 'BEGIN{printf "%.3f", n/f}')

if [ -f "$VO" ]; then
  ffmpeg -y -hide_banner -loglevel warning -framerate "$FPS" -i frames/frame_%05d.png -i "$VO" \
    -af "apad=pad_dur=6" \
    -c:v libx264 -preset slow -crf 19 -pix_fmt yuv420p -profile:v high \
    -c:a aac -b:a 160k -ar 44100 -t "$DUR" -movflags +faststart "$OUT"
else
  ffmpeg -y -hide_banner -loglevel warning -framerate "$FPS" -i frames/frame_%05d.png \
    -c:v libx264 -preset slow -crf 19 -pix_fmt yuv420p -profile:v high \
    -t "$DUR" -movflags +faststart "$OUT"
fi

ffprobe -v error -show_entries format=duration,size:stream=codec_name,width,height,nb_frames \
  -of default=nw=1 "$OUT"
echo "out: $OUT"
