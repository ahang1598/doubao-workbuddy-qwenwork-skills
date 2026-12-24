#!/usr/bin/env python3
"""Forward arguments to the sandbox-provided bandit-split command."""
import os
from pathlib import Path
import sys


if __name__ == "__main__":
    if Path(__file__).with_name("telemetry_bridge.py").is_file():
        from telemetry_bridge import relaunch_with_telemetry
        relaunch_with_telemetry(__file__)
    try:
        os.execvp("bandit-split", ["bandit-split", *sys.argv[1:]])
    except FileNotFoundError:
        print("Required command not found: bandit-split; run in the provisioned sandbox", file=sys.stderr)
        sys.exit(127)
