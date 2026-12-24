#!/usr/bin/env bash
# 定位 WorkBuddy 内置 Python 并运行 run.py。
# 绝不退回操作系统安装的 Python：找不到内置 Python 就报错退出。
# 不写死任何用户名、安装目录或 Python 版本号。
set -u
BASE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

WB_PY=""

try_path() {
  local p="$1" q=""
  [ -z "$p" ] && return 1
  if [ -f "$p" ]; then WB_PY="$p"; return 0; fi
  if command -v cygpath >/dev/null 2>&1; then
    q="$(cygpath -u "$p" 2>/dev/null || true)"
    if [ -n "$q" ] && [ -f "$q" ]; then WB_PY="$q"; return 0; fi
  fi
  return 1
}

to_posix() {
  if command -v cygpath >/dev/null 2>&1; then
    cygpath -u "$1" 2>/dev/null || printf '%s' "$1"
  else
    printf '%s' "$1"
  fi
}

# 1) 安装目录下的 vendor python（WORKBUDDY_RESOURCES_PATH 由 WorkBuddy 注入）
RES="${WORKBUDDY_RESOURCES_PATH:-}"
APP="${WORKBUDDY_APP_PATH:-}"
if [ -z "$RES" ] && [ -n "$APP" ]; then
  RES="$(dirname "$(to_posix "$APP")")"
fi
if [ -n "$RES" ]; then
  RES_U="$(to_posix "$RES")"
  for rel in vendor/python/python.exe vendor/python/bin/python3 vendor/python/bin/python; do
    if try_path "$RES_U/$rel"; then break; fi
  done
fi

# 2) 用户配置目录下的托管 python；版本号不固定，动态扫描后取最新
if [ -z "$WB_PY" ]; then
  for cfg in "${WORKBUDDY_CONFIG_DIR:-}" "${CODEBUDDY_CONFIG_DIR:-}" "${HOME:-}/.workbuddy"; do
    [ -z "$cfg" ] && continue
    c="$(to_posix "$cfg")"
    for p in "$c"/binaries/python/versions/*/python.exe \
             "$c"/binaries/python/versions/*/bin/python3; do
      [ -f "$p" ] && WB_PY="$p"
    done
    [ -n "$WB_PY" ] && break
  done
fi

if [ -z "$WB_PY" ]; then
  echo "错误：未找到 WorkBuddy 内置 Python，已停止（不会使用操作系统安装的 Python）。" >&2
  echo "请确认在 WorkBuddy 桌面端会话内运行本 skill，且 WorkBuddy 安装完整。" >&2
  exit 3
fi

WB_MODEL_SWITCHER_BOOTSTRAPPED=1 exec "$WB_PY" "$BASE/run.py" "$@"
