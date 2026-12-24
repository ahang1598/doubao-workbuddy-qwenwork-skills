#!/usr/bin/env bash
# 用模板起一个新的微课工程
# 用法：bash new_course.sh <目标目录> <模板目录>
set -euo pipefail

TARGET="${1:?用法: bash new_course.sh <目标目录> <模板目录>}"
TPL="${2:?用法: bash new_course.sh <目标目录> <模板目录>}"
SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if [ ! -d "$TPL" ]; then
  echo "模板目录不存在：$TPL" >&2
  exit 1
fi
if [ -e "$TARGET" ]; then
  echo "目标已存在，拒绝覆盖：$TARGET" >&2
  exit 1
fi

mkdir -p "$TARGET"
cp -R "$TPL"/. "$TARGET"/

COURSE_ID="$(basename "$TARGET")"
# 把模板里的占位符替换成课程 id
if [ -f "$TARGET/src/course.config.ts" ]; then
  if sed --version >/dev/null 2>&1; then
    sed -i "s/__COURSE_ID__/${COURSE_ID}/g" "$TARGET/src/course.config.ts"
  else
    sed -i '' "s/__COURSE_ID__/${COURSE_ID}/g" "$TARGET/src/course.config.ts"
  fi
fi

cat <<EOF
已创建：$TARGET
下一步：
  cd $TARGET
  npm install
  编辑 src/course.config.ts 定义分镜（kind 可选 science3d / geometry2d / explainer2d）
  npx remotion studio --no-open

开工前请先跑合规自检：
  python3 $SKILL_DIR/scripts/compliance_check.py --path $TARGET --org-type <主体> --headcount <人数> --usage creator
EOF
