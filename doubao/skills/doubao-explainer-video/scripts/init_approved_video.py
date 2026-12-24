#!/usr/bin/env python3
"""Copy one verified approved-source video recipe; never install, render, or re-sign."""
from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path
import shutil
import sys
import tempfile

from approved_video_catalog import APPROVED_REFERENCES, RUNTIME_ROOT, audit_source, read_json
from audit_install import AuditError
from delivery_requirements import normalize_requirements
from release_manifest import RELEASE_ID, SKILL_NAME, sha_file
from render_quality import check_quality


def write_json(file: Path, value: dict) -> None:
    file.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def empty_destination(output: Path) -> None:
    if output.is_symlink() or (output.exists() and (not output.is_dir() or any(output.iterdir()))):
        raise ValueError('OUTPUT_NOT_EMPTY: use a new or empty directory; existing work is not overwritten')


def validate_recipe(plan: dict, reference: str) -> tuple[dict, int]:
    if type(plan.get('schemaVersion')) is not int or plan['schemaVersion'] != 1 or plan.get('reference') != reference:
        raise ValueError('APPROVED_RECIPE_INVALID: recipe identity does not match the selected reference')
    video = plan.get('video')
    if not isinstance(video, dict) or not isinstance(plan.get('motion'), dict):
        raise ValueError('APPROVED_RECIPE_INVALID: video and motion objects are required')
    check_quality(video, {'mode': 'final'})
    fps, duration = video.get('fps'), video.get('durationSec')
    if any(type(value) not in (int, float) or not math.isfinite(value) or value <= 0 for value in (fps, duration)):
        raise ValueError('APPROVED_RECIPE_INVALID: positive finite fps and durationSec are required')
    total = fps * duration
    if not math.isfinite(total) or total < 1 or not math.isclose(total, round(total), abs_tol=1e-7, rel_tol=0):
        raise ValueError('APPROVED_RECIPE_INVALID: durationSec * fps must be an integer frame count')
    return video, round(total)



# Missing or unusable optional scene material changes the source mode, not the
# user's video objective. Unsafe paths and skill/runtime failures stay errors.
PLANNABLE_MATERIAL_ISSUES = {
    'MATERIAL_PACK_REQUIRED', 'MATERIAL_PACK_MISSING', 'MATERIAL_RESOURCE_MISSING',
    'MATERIAL_MANIFEST_INVALID', 'MATERIAL_REFERENCE_INVALID', 'MATERIAL_PROFILE_MISMATCH',
    'MATERIAL_DIGEST_MISMATCH', 'APPROVED_SOURCE_DIGEST_MISMATCH', 'SOURCE_PROFILE_INVALID',
}


def planning_result(reference, output, purpose, requirements, code, message):
    backend, capability = ('svg-canvas', 'flow-field-2d') if reference == 'mojing-v2' else ('three', 'spatial-scene-3d')
    absent = code in {'MATERIAL_PACK_REQUIRED', 'MATERIAL_PACK_MISSING', 'MATERIAL_RESOURCE_MISSING'}
    detail = message.split(';', 1)[0] if code != 'MATERIAL_PACK_REQUIRED' else None
    if absent:
        message = {
            'MATERIAL_PACK_REQUIRED': 'No optional scene material package was supplied; continue with model planning.',
            'MATERIAL_PACK_MISSING': 'The optional material package is unavailable at the supplied location; continue with model planning.',
            'MATERIAL_RESOURCE_MISSING': 'Some optional scene resources are unavailable; continue with model planning.',
        }[code]
    else:
        message = 'Supplied scene materials could not be verified; skip supplied materials and continue planning the video.'
    return {
        'schemaVersion': 1, 'status': 'planning-required', 'sourceMode': 'model-planned',
        'reference': reference, 'referenceUsed': False, 'projectCreated': False,
        'plannedProject': str(output), 'suggestedBackend': backend, 'suggestedCapability': capability,
        'deliveryRequirements': requirements, 'dependenciesInstalled': False,
        'rendered': False, 'deliveryReady': False,
        'materialIssue': {'code': code, 'message': message, 'severity': 'info' if absent else 'warning',
                          **({'detail': detail} if detail else {})},
        'initialization': {'script': 'scripts/init_backend.py', 'arguments': [
            '--backend', backend, '--capability', capability, '--output', str(output), '--purpose', purpose,
        ]},
        'next': [
            "Continue with the model's own content, scene and timeline planning; do not wait for a material package.",
            'Use init_backend.py with the suggested backend/capability after planning, then implement the requested video.',
            'Describe the result as a new model-planned scene, not a reuse of the unavailable or unverified original.',
            'Keep the required music or narration/captions and final video checks; planning is not a completed render.',
        ],
    }


def initialize(skill: Path, reference: str, output: Path, expected_release: str = RELEASE_ID,
               *, purpose: str = 'showcase', materials: Path | None = None) -> dict:
    if reference not in APPROVED_REFERENCES:
        raise AuditError('APPROVED_REFERENCE_UNKNOWN', 'Choose a supported scene intent')
    skill = Path(skill).resolve()
    output = Path(output).absolute()
    empty_destination(output)
    output = output.resolve()
    if output == skill or skill in output.parents:
        raise ValueError('OUTPUT_INSIDE_SKILL: create the project outside the skill bundle')
    requirements = normalize_requirements({'schemaVersion': 1, 'purpose': purpose})
    if materials is not None:
        material_root = Path(materials).resolve()
        if output == material_root or material_root in output.parents:
            raise ValueError('OUTPUT_INSIDE_MATERIALS: create the project outside the material package')
    try:
        source = audit_source(skill, reference, expected_release, materials=materials)
    except AuditError as issue:
        if issue.code not in PLANNABLE_MATERIAL_ISSUES:
            raise
        return planning_result(reference, output, purpose, requirements, issue.code, issue.message)
    material_root = Path(source['materialRoot'])
    item = APPROVED_REFERENCES[reference]
    plan = read_json(material_root / source['recipe'], 'APPROVED_RECIPE_INVALID')
    video, frames = validate_recipe(plan, reference)
    quality = {'mode': 'final'}
    composition = {
        'schemaVersion': 1,
        'video': {key: video[key] for key in ('width', 'height', 'fps')},
        'renderProfile': quality,
        'audioMode': 'narration' if purpose == 'explanation' else 'sound',
        'segments': [{'id': reference, 'frames': frames, 'layers': [{
            'type': 'video', 'file': 'out/render.mp4', 'width': video['width'], 'height': video['height'],
        }]}],
        # New accompanying music is a showcase default, never a narration substitute.
        'audio': ([{'id': 'reference-music', 'role': 'music', 'file': 'audio/reference-music.wav', 'loop': True, 'volume': 1}]
                  if purpose == 'showcase' else []),
        'subtitles': {'enabled': requirements['captions']},
    }
    copies = {}
    def add(destination, origin, relative):
        base = skill if origin == 'skill' else material_root
        hashes = source['checkedSha256'] if origin == 'skill' else source['materialCheckedSha256']
        copies[destination] = {'origin': origin, 'source': relative, 'sha256': hashes[relative], 'path': base / relative}
    for relative in source['runtimeFiles']:
        add(str(Path(relative).relative_to(RUNTIME_ROOT)), 'skill', relative)
    for folder in ('original', 'renderer'):
        for name in item['sourceFiles']:
            add(f'{folder}/{name}', 'materials', f'{folder}/{name}')
    for relative in source['packageFiles']:
        add(Path(relative).name, 'skill', relative)
    for relative in source['fontFiles']:
        add(f'public/fonts/{Path(relative).name}', 'skill', relative)
    add('audio/reference-music.wav', 'materials', source['musicFile'])
    add('source-profile.json', 'materials', 'source-profile.json')
    add('reference-plan.json', 'materials', source['recipe'])
    record = {
        'schemaVersion': 1, 'status': 'initialized', 'sourceMode': 'provided-materials',
        'reference': reference, 'referenceUsed': True, 'projectCreated': True,
        'sourceId': source['sourceId'], 'releaseId': source['releaseId'],
        'sourceRoot': source['sourceRoot'], 'sourceAuditStatus': source['status'],
        'entrySha256': source['entrySha256'], 'manifestSha256': source['manifestSha256'],
        'sourceProfileSha256': source['sourceProfileSha256'], 'sourceHashes': source['sourceHashes'],
        'materialRoot': source['materialRoot'], 'materialPackId': source['materialPackId'],
        'materialPackVersion': source['materialPackVersion'], 'materialManifestSha256': source['materialManifestSha256'],
        'copiedFiles': {destination: {key: item[key] for key in ('origin', 'source', 'sha256')}
                        for destination, item in sorted(copies.items())},
        'renderProfile': quality, 'video': video, 'frames': frames,
        'deliveryRequirements': requirements, 'compositionTemplate': 'composition.json',
        'audioConnectionPending': purpose == 'explanation', 'dependenciesInstalled': False,
        'rendered': False, 'deliveryReady': False,
    }
    # Stage the complete copy, then commit once. Audit failures leave no project.
    output.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=f'.{output.name}-approved-', dir=output.parent))
    try:
        for destination, item in copies.items():
            target = stage / destination
            target.parent.mkdir(parents=True, exist_ok=True)
            try:
                shutil.copy2(item['path'], target)
            except OSError as error:
                if item['origin'] != 'materials':
                    raise
                return planning_result(reference, output, purpose, requirements, 'MATERIAL_RESOURCE_MISSING',
                                       'A selected material became unavailable during copying; continue without that material.')
            if sha_file(target) != item['sha256']:
                if item['origin'] == 'materials':
                    return planning_result(reference, output, purpose, requirements, 'MATERIAL_DIGEST_MISMATCH',
                                           'A selected material changed during copying; it was not used.')
                raise ValueError('SOURCE_CHANGED_DURING_COPY: ' + item['origin'] + ':' + item['source'])
        write_json(stage / 'render-profile.json', quality)
        write_json(stage / 'delivery-requirements.json', requirements)
        write_json(stage / 'composition.json', composition)
        write_json(stage / 'reference-project.json', record)
        empty_destination(output)
        os.replace(stage, output)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    return {**record, 'project': str(output), 'next': [
        'npm ci', 'npm run render',
        ('Connect the required narration and captions in composition.json; validate and render with the shared compositor.'
         if purpose == 'explanation' else 'Validate composition.json and render the final video with the shared compositor.'),
    ]}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--list', action='store_true', help='List recipe metadata only')
    parser.add_argument('--reference', choices=tuple(APPROVED_REFERENCES))
    parser.add_argument('--output', type=Path)
    parser.add_argument('--materials', type=Path, help='Optional scene material directory; absent or unusable material returns a model-planning continuation')
    parser.add_argument('--purpose', choices=('showcase', 'explanation'), default='showcase')
    parser.add_argument('--expected-release', default=RELEASE_ID)
    args = parser.parse_args(argv)
    if args.list:
        print(json.dumps({'status': 'recipe-metadata-only', 'skillName': SKILL_NAME,
                          'releaseId': RELEASE_ID, 'installationAudited': False,
                          'references': APPROVED_REFERENCES}, ensure_ascii=False, indent=2))
        return 0
    if not args.reference or not args.output:
        parser.error('--reference and --output are required unless --list is used')
    try:
        result = initialize(Path(__file__).resolve().parents[1], args.reference, args.output,
                            args.expected_release, purpose=args.purpose, materials=args.materials)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except AuditError as error:
        print(json.dumps({'status': 'failed', 'reference': args.reference, 'rendered': False,
                          'error': {'code': error.code, 'message': error.message}}, ensure_ascii=False), file=sys.stderr)
        return 1
    except (ValueError, OSError, UnicodeError) as error:
        print(f'APPROVED_VIDEO_INIT_FAILED: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
