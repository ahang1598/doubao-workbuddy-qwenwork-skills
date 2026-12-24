"""Pick the runtime profile (model + venv + openvino_genai build) for this machine.

Two profiles exist because the model and the openvino_genai build are locked
together (verified 2026-11-30 on Core Ultra 7 258V / Arc 140V):

* ``bundled`` -- the openvino_genai 2026.2 "z-image" build shipped in
  ``runtime/bin`` + ``snake7gun/Z-Image-Turbo-int4-ov``. That build fails on the
  aiplayground model (5D vs 4D ``hidden_states``).
* ``genai``   -- openvino-genai 2026.4.1 from pip + ``aiplayground/z-image-
  turbo-int4-ov``. That build fails on the snake7gun model (no
  ``encoder_attention_mask`` port).

Rule: a machine that already holds a *complete* legacy (snake7gun) model keeps
the ``bundled`` profile, so nobody re-downloads 5.4 GB; every other machine,
including one whose legacy download is unfinished, gets ``genai``.

The choice is made only here, by the scripts. ``LOCAL_TXT2IMG_RUNTIME_PROFILE``
can force a profile for support/testing; it is not part of the agent contract.

Pure standard library: imported by the system Python (provision.py / run.py)
as well as by the venv (client.py / server.py).
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

PROFILE_ENV = "LOCAL_TXT2IMG_RUNTIME_PROFILE"
HOME = Path(os.environ.get("USERPROFILE") or Path.home())
OPENVINO_ROOT = HOME / ".openvino"
MODELS_ROOT = OPENVINO_ROOT / "models"
VENV_ROOT = OPENVINO_ROOT / "venv"


@dataclass(frozen=True)
class Profile:
    name: str
    venv_name: str
    python_version: str
    requirements: str
    bundled_genai: bool
    model_id: str
    dir_name: str
    required_files: tuple = field(default_factory=tuple)
    allow_patterns: tuple | None = None
    disclaimer: str = "docs/disclaimer.md"

    @property
    def model_dir(self) -> Path:
        return MODELS_ROOT / self.dir_name

    @property
    def venv_dir(self) -> Path:
        return VENV_ROOT / self.venv_name

    @property
    def venv_python(self) -> Path:
        return self.venv_dir / "Scripts" / "python.exe"

    def model_info(self) -> dict:
        """The ``models[]`` entry shape that model_download.load_model_infos expects."""
        info = {
            "model_id": self.model_id,
            "dir_name": self.dir_name,
            "required_files": list(self.required_files),
        }
        if self.allow_patterns:
            info["allow_patterns"] = list(self.allow_patterns)
        return info


def _read(info_json: Path) -> dict:
    return json.loads(Path(info_json).read_text(encoding="utf-8"))


def load_profiles(info_json: Path) -> tuple[dict, str, str]:
    """Return ({name: Profile}, default_name, legacy_name) from info.json."""
    data = _read(info_json)
    profiles = {}
    for name, raw in (data.get("profiles") or {}).items():
        model = raw["model"]
        profiles[name] = Profile(
            name=name,
            venv_name=raw["venv_name"],
            python_version=str(raw.get("python_version") or "3.11"),
            requirements=raw.get("requirements") or "requirements.txt",
            bundled_genai=bool(raw.get("bundled_genai")),
            model_id=model["model_id"],
            dir_name=model["dir_name"],
            required_files=tuple(model.get("required_files") or ()),
            allow_patterns=tuple(model["allow_patterns"]) if model.get("allow_patterns") else None,
            disclaimer=raw.get("disclaimer") or "docs/disclaimer.md",
        )
    default = data.get("default_profile")
    legacy = data.get("legacy_profile")
    if default not in profiles:
        raise RuntimeError(f"info.json default_profile {default!r} is not a defined profile")
    return profiles, default, legacy


def model_complete(model_dir: Path, required_files) -> bool:
    """A model counts as present only when every required file is on disk.

    modelscope downloads each file into a temp folder and moves it into place
    when it is complete, so a file that exists is a whole file; the full
    required_files list in info.json is therefore enough to reject a
    half-finished download.
    """
    model_dir = Path(model_dir)
    if not model_dir.is_dir() or not required_files:
        return False
    return all((model_dir / rel).is_file() for rel in required_files)


def resolve_profile(info_json: Path) -> Profile:
    profiles, default, legacy = load_profiles(info_json)
    forced = (os.environ.get(PROFILE_ENV) or "").strip()
    if forced in profiles:
        return profiles[forced]
    if legacy in profiles:
        p = profiles[legacy]
        if model_complete(p.model_dir, p.required_files):
            return p
    return profiles[default]


def profile_by_name(info_json: Path, name: str) -> Profile:
    profiles, _default, _legacy = load_profiles(info_json)
    return profiles[name]


__all__ = [
    "PROFILE_ENV",
    "Profile",
    "load_profiles",
    "model_complete",
    "profile_by_name",
    "resolve_profile",
]
