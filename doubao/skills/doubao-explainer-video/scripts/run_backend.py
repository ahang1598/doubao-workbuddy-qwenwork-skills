#!/usr/bin/env python3
"""Execute one explicitly selected backend and retain evidence for this run."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import uuid

from backend_catalog import BACKENDS, CAPABILITIES
from render_quality import read_profile, check_quality

BROWSER_BACKENDS = {"svg-canvas", "p5", "three"}
ENTRYPOINTS = {"remotion": "scripts/render-native.mjs", "manim": "scripts/render.py",
              "native-canvas": "scripts/render.mjs", **{name: "scripts/render.mjs" for name in BROWSER_BACKENDS}}
CONFIG_FILES = ("video-config.json", "video-plan.json", "audio-registry.json", "custom-renderers.json", "delivery-requirements.json",
                "package.json", "package-lock.json", "requirements.txt", "backend-project.json", "remotion.config.ts", "render-profile.json")
SCENE_FILES = ("src/scene.js", "scene.py", "scene.mjs", "layout/layout.mjs", "layout/layout.d.mts", "layout/geometry.py")


def project_source_names(capability=None):
    """Only the selected capability adds its configuration and module snapshots."""
    if capability is None:
        return CONFIG_FILES, SCENE_FILES
    item = CAPABILITIES[capability]
    return CONFIG_FILES + item['configFiles'], SCENE_FILES + item['sourceFiles']


class RunError(Exception):
    def __init__(self, message, record=None):
        super().__init__(message)
        self.record = record


def require(condition, message):
    if not condition:
        raise RunError(message)


def now():
    return datetime.now(timezone.utc).isoformat()


def sha256(file):
    digest = hashlib.sha256()
    with Path(file).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_json(file):
    with Path(file).open(encoding="utf-8") as handle:
        value = json.load(handle)
    require(isinstance(value, dict), "INVALID_RECEIPT: expected a JSON object")
    return value


def inside(root, relative):
    require(isinstance(relative, str) and relative and not Path(relative).is_absolute()
            and ".." not in Path(relative).parts and not any(c in relative for c in ("\\", ":", "\x00")),
            "INVALID_ARTIFACT_PATH: expected a local project-relative path")
    root = Path(root).resolve()
    result = (root / relative).resolve()
    require(root in result.parents, "INVALID_ARTIFACT_PATH: path leaves the project")
    return result


def fingerprint(file):
    file = Path(file)
    if not file.is_file():
        return None
    stat = file.stat()
    return {"sha256": sha256(file), "bytes": stat.st_size, "mtimeNs": stat.st_mtime_ns,
            "ctimeNs": stat.st_ctime_ns, "inode": stat.st_ino}


def fresh(file, previous):
    current = fingerprint(file)
    require(current is not None and current["bytes"] > 0, "ARTIFACT_MISSING: renderer did not produce a nonempty artifact")
    require(previous is None or current != previous, "STALE_ARTIFACT: unchanged output from a previous run cannot prove this run")
    return current


def source_hashes(project, names):
    return {name: sha256(inside(project, name)) for name in names if inside(project, name).is_file()}


def entry_evidence(skill, project, backend):
    relative = ENTRYPOINTS[backend]
    entry = inside(project, relative)
    require(entry.is_file(), "ENTRYPOINT_MISSING: selected project does not provide the supported entrypoint")
    template = skill / (BACKENDS[backend].get("runtime") or BACKENDS[backend]["template"]) / relative
    require(template.is_file(), "RELEASE_ENTRYPOINT_MISSING: audited release lacks the selected entrypoint")
    actual, expected = sha256(entry), sha256(template)
    return {"path": relative, "sha256": actual, "releaseSha256": expected, "matchesReleaseTemplate": actual == expected}


def validate_options(backend, frames, frames_only):
    require(backend in BACKENDS, "UNKNOWN_BACKEND: select a catalog backend")
    require(not frames_only or backend in BROWSER_BACKENDS | {"native-canvas"}, "UNSUPPORTED_OPTION: --frames-only is not supported by this backend")
    require(frames is None or backend in BROWSER_BACKENDS, "UNSUPPORTED_OPTION: --frames is supported only by browser frame backends")
    if frames is not None:
        match = re.fullmatch(r"(\d+)-(\d+)", frames)
        require(match is not None and int(match[1]) <= int(match[2]), "INVALID_FRAMES: use an inclusive START-END range")


def config(project, backend, frames):
    data = read_json(project / ("video-plan.json" if backend == "remotion" else "video-config.json"))
    video = data["video"] if backend == "remotion" else data
    expected = {key: video[key] for key in ("width", "height", "fps")}
    require(all(type(value) is int and value > 0 for value in expected.values()), "INVALID_CONFIG: positive integer dimensions/FPS are required")
    if backend != "remotion":
        total = video["frames"]
        require(type(total) is int and total > 0, "INVALID_CONFIG: positive frame count is required")
        start, end = (map(int, frames.split("-")) if frames else (0, total - 1))
        require(0 <= start <= end < total, "INVALID_FRAMES: selection must fit inside the configured timeline")
        expected.update(frames=end - start + 1, startFrame=start, endFrame=end, totalFrames=total)
    return expected


def command_for(backend, project, run_id, *, frames=None, frames_only=False):
    if backend == "manim":
        candidate = os.environ.get("PYTHON", sys.executable)
        executable = shutil.which(candidate)
        require(executable is not None, "PYTHON_UNAVAILABLE: PYTHON must name one executable")
    else:
        executable = shutil.which("node")
        require(executable is not None, "NODE_UNAVAILABLE: Node.js is required")
    command = [executable, ENTRYPOINTS[backend]]
    if backend in BROWSER_BACKENDS:
        command += [f"--out=out/runs/{run_id}", f"--requested-backend={backend}", f"--run-id={run_id}"]
        if frames:
            command.append(f"--frames={frames}")
        # Browser routes already produce only frames unless explicitly asked
        # otherwise. Do not invent an unsupported --frames-only child flag.
    elif backend == "native-canvas" and frames_only:
        command.append("--frames-only")
    return command


def receipt_path(project, backend, run_id):
    name = (f"out/runs/{run_id}/render-result.json" if backend in BROWSER_BACKENDS
            else "diagnostics/render-latest.json" if backend == "remotion" else "out/render-result.json")
    return inside(project, name)


def png(file, width, height):
    with Path(file).open("rb") as handle:
        header = handle.read(24)
    require(len(header) == 24 and header[:8] == b"\x89PNG\r\n\x1a\n" and header[12:16] == b"IHDR"
            and struct.unpack(">II", header[16:24]) == (width, height), "INVALID_FRAME: PNG dimensions/header disagree with the selected run")


def planned_video_path(project, backend):
    return inside(project, 'out/preview.mp4' if backend == 'remotion' and read_profile(project)['mode'] == 'preview' else 'out/video.mp4')


def verify_layout_report(project, receipt, before, expected=None):
    """Verify supplied measured geometry; never imply coverage of undeclared objects."""
    from check_layout import geometry
    path = inside(project, 'out/layout-frames.json')
    source = None
    if path.is_file():
        fresh(path, before.get(str(path)))
        data = read_json(path)
        frames = data.get('frames')
        source = 'out/layout-frames.json'
    else:
        frames = receipt.get('layoutFrames')
        if frames is None:
            evidence = receipt.get('backendEvidence')
            diagnostics = evidence.get('diagnostics') if isinstance(evidence, dict) else None
            frames = diagnostics.get('layoutFrames') if isinstance(diagnostics, dict) else None
        if frames is not None:
            source = 'backend-receipt'
    if source is None:
        return {'status': 'not-reported', 'coverage': 'none', 'checkedFrameCount': 0,
                'visualReviewPerformed': False}
    require(isinstance(frames, list) and frames, 'LAYOUT_INVALID_REPORT: frames must be a nonempty array')
    checked = 0
    for index, frame in enumerate(frames):
        require(isinstance(frame, dict) and type(frame.get('frame')) is int and frame['frame'] >= 0,
                'LAYOUT_INVALID_REPORT: each sample needs a nonnegative frame index')
        if expected and 'frames' in expected:
            first = expected.get('startFrame', 0)
            last = expected.get('endFrame', first + expected['frames'] - 1)
            require(first <= frame['frame'] <= last, 'LAYOUT_INVALID_REPORT: sample frame was not rendered in this run')
        try:
            result = geometry.assert_layout_frame(frame)
        except geometry.LayoutError as error:
            raise RunError(f"LAYOUT_CHECK_FAILED: frame {frame['frame']}: {error}") from error
        checked += len(result['checkedIds'])
    require(checked > 0, 'LAYOUT_NO_COVERAGE: no visible elements were checked')
    return {'status': 'passed', 'coverage': 'declared-only', 'checkedFrameCount': len(frames),
            'checkedElementInstances': checked, 'reportSource': source, 'visualReviewPerformed': False}


def verify_receipt(project, backend, run_id, expected, frames_only, before, expected_sources):
    file = receipt_path(project, backend, run_id)
    receipt_fingerprint = fresh(file, before.get(str(file)))
    receipt = read_json(file)
    artifacts = []
    if backend in BROWSER_BACKENDS:
        require(receipt.get("requestedBackend") == backend and receipt.get("backend") == backend,
                "BACKEND_MISMATCH: browser receipt does not identify the requested backend")
        require(receipt.get("runId") == run_id, "RUN_ID_MISMATCH: browser receipt is not for this execution")
        require(receipt.get("format") == "png-sequence" and receipt.get("status") == "frames-only",
                "UNSUPPORTED_RECEIPT: this entrypoint must return the browser frame receipt contract")
        for key in ("width", "height", "fps", "startFrame", "endFrame"):
            require(receipt.get(key) == expected[key], "OUTPUT_CONFIG_MISMATCH: browser receipt differs from the selected source configuration")
        require(receipt.get("frameCount") == expected["frames"], "FRAME_COUNT_MISMATCH: browser receipt does not cover the requested range")
        require(receipt.get("framePattern") == "frames/frame-%06d.png", "INVALID_FRAME_PATTERN: unsupported browser receipt pattern")
        evidence = receipt.get("backendEvidence", {})
        require(evidence.get("method") == "esbuild-metafile", "BACKEND_EVIDENCE_MISSING: browser did not report its bundled dependencies")
        if backend in {"p5", "three"}:
            require(evidence.get("requiredPackage") == backend and evidence.get("requiredPackageIncluded") is True,
                    "BACKEND_EVIDENCE_MISMATCH: requested graphics library did not contribute to the bundle")
        for key, source in (("configSha256", "video-config.json"), ("packageJsonSha256", "package.json"), ("packageLockSha256", "package-lock.json")):
            if source in expected_sources:
                require(receipt.get("fingerprints", {}).get(key) == expected_sources[source], "SOURCE_RECEIPT_MISMATCH: browser rendered different configuration/dependency declarations")
        for frame in range(expected["startFrame"], expected["endFrame"] + 1):
            artifact = inside(file.parent, f"frames/frame-{frame:06d}.png")
            details = fresh(artifact, None)
            png(artifact, expected["width"], expected["height"])
            artifacts.append({"path": str(artifact.relative_to(project)), **details})
        status, metadata_verified = "frames-produced", False
    elif backend == "native-canvas" and frames_only:
        require(receipt.get("backend") == backend and receipt.get("status") == "frames-only", "BACKEND_MISMATCH: expected a native-canvas frame receipt")
        require(receipt.get("framesRendered") == expected["frames"], "FRAME_COUNT_MISMATCH: native receipt count differs")
        manifest = inside(project, "out/frames/frames-manifest.json")
        fresh(manifest, before.get(str(manifest)))
        data = read_json(manifest)
        require(data.get("backend") == backend and data.get("pattern") == "frame-%06d.png" and data.get("startNumber") == 0,
                "INVALID_FRAME_MANIFEST: native frame manifest does not match the selected backend")
        require(all(data.get(k) == expected[k] for k in ("width", "height", "fps", "frames")), "OUTPUT_CONFIG_MISMATCH: native frame manifest differs from source configuration")
        for frame in range(expected["frames"]):
            artifact = inside(project, f"out/frames/frame-{frame:06d}.png")
            details = fresh(artifact, before.get(str(artifact)))
            png(artifact, expected["width"], expected["height"])
            artifacts.append({"path": str(artifact.relative_to(project)), **details})
        status, metadata_verified = "frames-produced", False
    else:
        if backend == "remotion":
            require(receipt.get("status") == "command-complete" and receipt.get("stage") == "complete"
                    and receipt.get("helpRequested") is False and receipt.get("forwardedArgumentsCount") == 0
                    and isinstance(receipt.get("runId"), str), "INVALID_REMOTION_RECEIPT: render command did not finish normally")
            require(all(receipt.get("plannedVideo", {}).get(k) == expected[k] for k in ("width", "height", "fps")), "OUTPUT_CONFIG_MISMATCH: Remotion planned a different composition")
            require(receipt.get('metadataVerified') is True and isinstance(receipt.get('actual'), dict),
                    'UNVERIFIED_VIDEO: Remotion must report decoded output dimensions')
            actual = receipt['actual']
            check_quality(actual, read_profile(project))
            if read_profile(project)['mode'] != 'preview':
                require(all(actual.get(k) == expected[k] for k in ('width', 'height', 'fps')),
                        'OUTPUT_CONFIG_MISMATCH: final Remotion pixels differ from its composition')
            metadata_verified = True
        else:
            require(receipt.get("backend") == backend and receipt.get("status") == "complete", "BACKEND_MISMATCH: video receipt does not identify the selected backend")
            require(receipt.get("metadataVerified") is True and receipt.get("output") == "out/video.mp4", "UNVERIFIED_VIDEO: backend did not verify the expected video")
            require(all(receipt.get("actual", {}).get(k) == expected[k] for k in ("width", "height", "fps", "frames")), "OUTPUT_CONFIG_MISMATCH: actual video differs from configuration")
            metadata_verified = True
        artifact = planned_video_path(project, backend)
        if backend == 'remotion':
            require(receipt.get('output') == str(artifact.relative_to(project)), 'OUTPUT_PATH_MISMATCH: unexpected Remotion output path')
        details = fresh(artifact, before.get(str(artifact)))
        with artifact.open("rb") as handle:
            header = handle.read(12)
        require(len(header) == 12 and header[4:8] == b"ftyp", "INVALID_VIDEO: missing MP4 file-type header")
        artifacts.append({"path": str(artifact.relative_to(project)), **details})
        status = "video-produced"
    return {"status": status, "metadataVerified": metadata_verified, "artifacts": artifacts,
            "resultManifest": {"path": str(file.relative_to(project)), **receipt_fingerprint},
            "receiptBackend": receipt.get("backend", "remotion" if backend == "remotion" else None),
            "receiptBackendMethod": "remotion-entrypoint-and-diagnostics" if backend == "remotion" else "backend-receipt",
            "backendReceipt": receipt}


def default_audit(skill, backend, expected_release, capability=None):
    from audit_install import audit
    return audit(skill, backend, expected_release=expected_release, capability=capability)


def default_check(backend, project, **kwargs):
    from check_environment import check
    return check(backend, project, **kwargs)


def save_record(project, record):
    directory = inside(project, "out/backend-runs")
    directory.mkdir(parents=True, exist_ok=True)
    content = json.dumps(record, ensure_ascii=False, indent=2) + "\n"
    for name in (record["runId"] + ".json", "latest.json"):
        target = directory / name
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=directory, delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(content)
        os.replace(temporary, target)


def run_backend(backend, project, *, expected_release, frames=None, frames_only=False,
                dry_run=False, existing_project=False, skill_root=None,
                capability=None, auditor=default_audit, checker=default_check, runner=subprocess.run):
    project = Path(project).resolve()
    skill = Path(skill_root).resolve() if skill_root else Path(__file__).resolve().parents[1]
    require(project.is_dir(), "PROJECT_MISSING: choose an existing backend project")
    run_id = str(uuid.uuid4())
    record = {"schemaVersion": 1, "runId": run_id, "requestedBackend": backend, "executedBackend": None,
              'requestedCapability': capability, 'capability': None,
              "expectedRelease": expected_release, "projectRoot": str(project), "startedAt": now(),
              "finishedAt": None, "status": "running", "stage": "options", "exitCode": None,
              "renderExecuted": False, "artifactProduced": False, "visualReviewPerformed": False}
    backups = {}
    backup_directory = None
    started = time.monotonic()
    try:
        validate_options(backend, frames, frames_only)
        record['stage'] = 'capability-selection'
        from check_environment import project_capability
        capability = project_capability(backend, project, capability)
        record['capability'] = capability
        record["stage"] = "source-audit"
        selection = {'capability': capability} if capability is not None else {}
        audit = auditor(skill, backend, expected_release=expected_release, **selection)
        require(audit.get("releaseId") == expected_release, "RELEASE_MISMATCH: audited source does not match the requested release")
        require(audit.get('capability', capability) == capability, 'CAPABILITY_MISMATCH: source audit selected another capability')
        record.update({key: audit.get(key) for key in ("releaseId", "sourceRoot", "entrySha256", "manifestSha256")})
        record['stage'] = 'quality-check'
        expected = config(project, backend, frames)
        quality = check_quality(expected, read_profile(project))
        record.update(renderProfile=quality['renderProfile'], pixelQuality=quality, deliveryReady=False)
        record['expectedOutput'] = expected
        record["stage"] = "environment-check"
        environment = checker(backend, project, frames_only=frames_only or backend in BROWSER_BACKENDS,
                              existing_project=existing_project, expected_release=expected_release, skill_root=skill, **selection)
        record["environment"] = environment
        require(environment.get("allPresent") is True, "ENVIRONMENT_NOT_READY: selected backend dependencies or project identity did not pass")
        require(environment.get("backend", backend) == backend, "BACKEND_MISMATCH: environment check selected another backend")
        require(environment.get("projectIdentity", {}).get("backend", backend) == backend, "BACKEND_MISMATCH: project identity belongs to another backend")
        require(environment.get('capability', capability) == capability,
                'CAPABILITY_MISMATCH: environment check selected another capability')
        record["stage"] = "entrypoint-check"
        entry = entry_evidence(skill, project, backend)
        record["selectedEntrypoint"] = entry
        record["executionBasis"] = "release-template-entrypoint" if entry["matchesReleaseTemplate"] else "modified-wrapper"
        record["projectMode"] = environment.get("projectIdentity", {}).get("projectMode", "legacy-existing" if existing_project else "release-initialized")
        config_names, scene_names = project_source_names(capability)
        source_config = source_hashes(project, config_names)
        scene_sources = source_hashes(project, scene_names)
        record["sourceConfigSha256"] = source_config
        record["sceneSourceSha256"] = scene_sources
        if capability is not None:
            item = CAPABILITIES[capability]
            required = set(item['configFiles']) | set(item['sourceFiles'])
            require(required <= (set(source_config) | set(scene_sources)),
                    'CAPABILITY_PROJECT_FILES_MISSING: selected capability configuration or modules are missing')
            record['capabilityEvidence'] = {
                'capability': capability, 'method': 'editable-project-source-snapshot', 'comparedToDemo': False,
                'configSha256': {name: source_config[name] for name in item['configFiles']},
                'sourceSha256': {name: scene_sources[name] for name in item['sourceFiles']},
            }
        command = command_for(backend, project, run_id, frames=frames, frames_only=frames_only)
        record["command"] = command
        if dry_run:
            return {**record, "status": "dry-run", "stage": "planned", "finishedAt": now(), "recordWritten": False}
        record["stage"] = "dispatch"
        save_record(project, record)
        result_file = receipt_path(project, backend, run_id)
        video = planned_video_path(project, backend)
        observed = [result_file, video, inside(project, 'out/layout-frames.json')]
        if backend == "native-canvas" and frames_only:
            observed += [inside(project, "out/frames/frames-manifest.json")]
            observed += [inside(project, f"out/frames/frame-{i:06d}.png") for i in range(expected["frames"])]
        before = {str(file): fingerprint(file) for file in observed}
        if backend in BROWSER_BACKENDS:
            require(not result_file.parent.exists(), "RUN_DIRECTORY_EXISTS: unique browser output directory must be new")
        else:
            # Keep the prior movie and receipt; frame directories can be huge
            # and are owned by the backend's own staging implementation.
            backup_directory = tempfile.TemporaryDirectory(prefix=".previous-", dir=inside(project, "out/backend-runs"))
            for index, file in enumerate((video, result_file)):
                if file.is_file():
                    backup = Path(backup_directory.name) / str(index)
                    shutil.copy2(file, backup)
                    backups[file] = backup
                else:
                    backups[file] = None
        env = dict(os.environ)
        if backend in {"manim", "native-canvas"}:
            env["PYTHON"] = os.environ.get("PYTHON", sys.executable)
        record["processInvocationStartedAt"] = now()
        save_record(project, record)
        result = runner(command, cwd=str(project), env=env, check=False)
        record["processFinishedAt"] = now()
        record["executedBackend"] = backend
        record["renderExecuted"] = True
        record["exitCode"] = result.returncode
        require(result.returncode == 0, "RENDER_COMMAND_FAILED: selected backend process exited unsuccessfully")
        record["stage"] = "receipt-verification"
        require(source_hashes(project, config_names) == source_config and source_hashes(project, scene_names) == scene_sources,
                "SOURCE_CHANGED_DURING_RUN: source/configuration changed while rendering")
        require(sha256(inside(project, ENTRYPOINTS[backend])) == entry["sha256"], "ENTRYPOINT_CHANGED_DURING_RUN: entrypoint changed while rendering")
        verified = verify_receipt(project, backend, run_id, expected, frames_only, before, source_config)
        record.update(verified)
        record['layoutValidation'] = verify_layout_report(project, verified['backendReceipt'], before, expected)
        receipt = verified['backendReceipt']
        checks = receipt.get('deliveryChecks')
        # Non-Remotion backends render visual inputs for the shared compositor.
        # Pixel quality and a successful encoder are never a final AV check.
        record['resolutionReady'] = quality['resolutionReady']
        record['deliveryReady'] = bool(
            backend == 'remotion' and quality['resolutionReady']
            and record.get('status') == 'video-produced'
            and receipt.get('deliveryReady') is True
            and isinstance(checks, dict) and checks.get('passed') is True
            and receipt.get('artifactRole') != 'visual-only'
            and receipt.get('deliveryStage') != 'intermediate'
            and receipt.get('artifactKind') != 'intermediate'
            and receipt.get('visualOnly') is not True)
        if record['deliveryReady']:
            record.update(artifactRole='final-video', deliveryStage='complete', deliveryChecks=checks)
        else:
            record.update(artifactRole='visual-only' if backend != 'remotion' else 'unverified-video',
                          deliveryStage='intermediate',
                          deliveryChecks={'passed': False, 'reason': 'Shared composition and final delivery checks required.'
                                          if backend != 'remotion' else 'No verified final delivery receipt.'})
        record['renderSucceeded'] = True
        record.update(artifactProduced=True, stage="complete", finishedAt=now(), elapsedSec=time.monotonic() - started)
        save_record(project, record)
        return record
    except Exception as error:
        for file, backup in backups.items():
            if backup is not None:
                file.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(backup, file)
            elif file.is_file():
                file.unlink()
        record.update(status="failed", artifactProduced=False, deliveryReady=False, finishedAt=now(), elapsedSec=time.monotonic() - started,
                      failure={"kind": type(error).__name__, "message": str(error)[:1500] if isinstance(error, (RunError, ValueError)) else "Selected backend preflight or execution failed; inspect its local environment."})
        if existing_project and record["stage"] in {"dispatch", "receipt-verification"}:
            record["originalEntrypoint"] = record.get("command", [])[:2]
            record["legacyCompatibilityNote"] = "If this legacy entrypoint uses a different argument or receipt contract, run its documented original entrypoint; this wrapper does not migrate it."
        if not dry_run:
            save_record(project, record)
        raise RunError(record["failure"]["message"], record) from error
    finally:
        if backup_directory is not None:
            backup_directory.cleanup()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", required=True, choices=tuple(BACKENDS))
    parser.add_argument('--capability', choices=tuple(CAPABILITIES))
    parser.add_argument("--project", required=True, type=Path)
    parser.add_argument("--expected-release", required=True)
    parser.add_argument("--frames")
    parser.add_argument("--frames-only", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--existing-project", action="store_true")
    args = parser.parse_args(argv)
    try:
        result = run_backend(args.backend, args.project, expected_release=args.expected_release, frames=args.frames,
                             frames_only=args.frames_only, dry_run=args.dry_run, existing_project=args.existing_project,
                             capability=args.capability)
    except RunError as error:
        print(json.dumps(error.record or {"status": "failed", "message": str(error)}, ensure_ascii=False, indent=2))
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
