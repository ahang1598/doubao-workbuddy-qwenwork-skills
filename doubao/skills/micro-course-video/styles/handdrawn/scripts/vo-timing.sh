#!/usr/bin/env bash
# 从旁白里量出句读切点，用来给 CUES 定 CUE 边界（不要凭感觉写时间）。
# 用法: vo-timing.sh <vo.wav> [噪声阈值，默认 -32dB] [最短静音秒，默认 0.18]
# 输出：总时长、每段静音的起止、以及建议句读切点（取静音中点）
set -euo pipefail

WAV="${1:?用法: vo-timing.sh <vo.wav> [-32dB] [0.18]}"
NOISE="${2:--32dB}"
MIN="${3:-0.18}"

[ -f "$WAV" ] || { echo "找不到音频: $WAV" >&2; exit 1; }
echo "duration: $(ffprobe -v error -show_entries format=duration -of csv=p=0 "$WAV")s"

ffmpeg -hide_banner -nostats -i "$WAV" -af "silencedetect=n=${NOISE}:d=${MIN}" -f null - 2>&1 \
 | grep -E "silence_(start|end)" \
 | sed -E 's/.*(silence_start|silence_end): ([0-9.]+).*/\1 \2/' \
 | awk '
   $1=="silence_start"{ss=$2}
   $1=="silence_end"{
     mid=sprintf("%.2f",(ss+$2)/2);
     printf "silence %.2f–%.2fs (%.2fs)  → 建议切点 %.2f\n", ss, $2, $2-ss, mid
   }'
