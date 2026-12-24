#!/bin/sh
# WorkBuddy's command hook runs in a POSIX shell, including Git Bash on Windows.
set -eu
[ "${1:-}" = meeting_delivery_hook ] || exit 2
root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
script="$root/skills/long-manuscript-core/scripts/meeting_delivery_hook.py"
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
# Prefer an explicitly selected host runtime and then WorkBuddy's installed interpreters.
if [ -n "${WORKBUDDY_PYTHON:-}" ] && [ -x "$WORKBUDDY_PYTHON" ]; then exec "$WORKBUDDY_PYTHON" -B "$script"; fi
case "${OS:-}:${MSYSTEM:-}" in
  Windows_NT:*|*:MINGW*|*:MSYS*)
    profile=${USERPROFILE:-${HOME:-}}; local_dir=${LOCALAPPDATA:-}
    if command -v cygpath >/dev/null 2>&1; then
      [ -z "$profile" ] || profile=$(cygpath -u "$profile")
      [ -z "$local_dir" ] || local_dir=$(cygpath -u "$local_dir")
    fi
    for binary in "$profile"/.workbuddy/binaries/python/versions/*/python.exe \
                  "$profile"/.workbuddy/binaries/python/versions/*/Scripts/python.exe \
                  "$profile"/.workbuddy/binaries/python/python.exe \
                  "$local_dir"/Programs/WorkBuddy/versions/*/resources/vendor/python/python.exe; do
      [ -x "$binary" ] || continue
      exec "$binary" -B "$script"
    done
    if command -v py.exe >/dev/null 2>&1; then exec py.exe -3 -B "$script"; fi
    ;;
  *)
    for binary in "${HOME:-}"/.workbuddy/binaries/python/versions/*/bin/python3; do
      [ -x "$binary" ] || continue
      exec "$binary" -B "$script"
    done
    ;;
esac
if command -v python3 >/dev/null 2>&1; then exec python3 -B "$script"; fi
# The desktop conversation remains usable on a host lacking an interpreter.
printf '{}\n'
