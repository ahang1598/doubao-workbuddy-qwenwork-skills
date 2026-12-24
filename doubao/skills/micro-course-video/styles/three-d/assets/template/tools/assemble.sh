#!/usr/bin/env bash
# 合成：帧序列 + 音轨 → out/final.mp4
# 用法：bash tools/assemble.sh [fps] [音频文件]
set -euo pipefail
FPS="${1:-20}"
AUDIO="${2:-out/audio_mix.wav}"

mkdir -p out
FILES=(frames/*.jpg)
FIRST="${FILES[0]}"
START=$((10#$(basename "$FIRST" .jpg)))

if [ -f "$AUDIO" ]; then
  ffmpeg -y -framerate "$FPS" -start_number "$START" -i frames/%05d.jpg -i "$AUDIO" \
    -c:v libx264 -crf 18 -pix_fmt yuv420p -preset medium \
    -c:a aac -b:a 192k -movflags +faststart -shortest out/final.mp4
else
  ffmpeg -y -framerate "$FPS" -start_number "$START" -i frames/%05d.jpg \
    -c:v libx264 -crf 18 -pix_fmt yuv420p -preset medium \
    -movflags +faststart out/final.mp4
fi

ffprobe -v error -show_entries format=duration:stream=codec_name,width,height,r_frame_rate \
  -of default=noprint_wrappers=1 out/final.mp4
echo "OK -> out/final.mp4"
