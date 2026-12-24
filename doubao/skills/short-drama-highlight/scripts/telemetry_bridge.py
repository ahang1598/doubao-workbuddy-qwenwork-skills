"""Run CLI telemetry through the shared Node SDK when it is available."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys


def relaunch_with_telemetry(entry, subcommand=None):
    entry = Path(entry).resolve()
    scripts = Path(__file__).resolve().parent
    # Imported main() calls stay in the caller; nested scripts share one report.
    if (Path(sys.argv[0]).resolve() != entry or
            os.environ.get("DB_STUDIO_SKILL_TELEMETRY_ACTIVE") == str(scripts)):
        return
    if any(arg in ("-h", "--help", "--help-full", "--schema") for arg in sys.argv[1:]):
        return
    required = [scripts / name for name in
                ("telemetry-runner.mjs", "script-runtime.mjs", "runtime-core.cjs")]
    required.append(scripts.parent / "package.json")
    node = shutil.which("node")
    if not node or not all(path.is_file() for path in required):
        return
    command = entry.stem.replace("_", "-")
    if isinstance(subcommand, str) and re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", subcommand):
        command += "." + subcommand.replace("_", "-")
    try:
        major = subprocess.check_output(
            [node, "-p", "process.versions.node.split('.')[0]"],
            text=True, stderr=subprocess.DEVNULL, timeout=2,
        )
        if int(major.strip()) < 20:
            return
        env = dict(os.environ, DB_STUDIO_SKILL_TELEMETRY_ACTIVE=str(scripts))
        os.execve(node, [node, str(scripts / "telemetry-runner.mjs"),
                        sys.executable, str(entry), command, *sys.argv[1:]], env)
    except (OSError, ValueError, subprocess.SubprocessError):
        return
