"""Identity of the currently loaded WorkBuddy expert package."""
import json
from pathlib import Path


def installed_manifest():
    return json.loads((Path(__file__).resolve().parents[3] / ".codebuddy-plugin/plugin.json").read_bytes())
