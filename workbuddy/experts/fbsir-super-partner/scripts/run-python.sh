#!/bin/sh
# WorkBuddy runs expert commands in a POSIX shell, including Git Bash on Windows.
set -eu
root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
case "${1:-}" in
  task_hook) script="$root/scripts/task_hook.py" ;;
  *) exit 2 ;;
esac
shift
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
if [ -n "${WORKBUDDY_PYTHON:-}" ]; then
  exec "$WORKBUDDY_PYTHON" -B "$script" "$@"
fi
case "${OS:-}:${MSYSTEM:-}" in
  Windows_NT:*|*:MINGW*|*:MSYS*)
    if [ -n "${LOCALAPPDATA:-}" ]; then
      local_dir=$LOCALAPPDATA
      if command -v cygpath >/dev/null 2>&1; then local_dir=$(cygpath -u "$local_dir"); fi
      vendor="$local_dir/Programs/WorkBuddy/versions"
      if [ -d "$vendor" ]; then
        for binary in "$vendor"/*/resources/vendor/python/python.exe; do
          [ -x "$binary" ] || continue
          # Prefer the host PATH when it names a bundled runtime. Otherwise use
          # the newest installed bundled version, with numeric version ordering.
          host_python=$(command -v python3.exe || :)
          case "$host_python" in "$vendor"/*/resources/vendor/python/python3.exe) exec "$host_python" -B "$script" "$@" ;; esac
          latest=$(printf '%s\n' "$vendor"/*/resources/vendor/python/python.exe | sort -V | tail -n 1)
          exec "$latest" -B "$script" "$@"
        done
      fi
    fi
    if command -v py.exe >/dev/null 2>&1; then exec py.exe -3 -B "$script" "$@"; fi
    ;;
esac
exec python3 -B "$script" "$@"
