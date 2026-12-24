#!/usr/bin/env python3
"""Copy exactly one backend into a new project; never install or render."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import shutil
import sys
from backend_catalog import BACKENDS, CAPABILITIES
from audit_install import AuditError, audit
from release_manifest import FONT_FILES, RELEASE_ID, SKILL_NAME
from render_quality import validate_profile, check_quality
from delivery_requirements import normalize_requirements


def initialize(skill: Path, backend: str, output: Path, expected_release: str = RELEASE_ID, *, capability: str | None = None,
               profile: str = 'final', profile_reason: str | None = None,
               purpose: str = 'explanation', audio_mode: str | None = None,
               captions: bool | None = None, delivery_reason: str | None = None) -> dict:
    skill, output = skill.resolve(), output.resolve()
    if backend not in BACKENDS:
        raise ValueError('Unknown backend')
    quality_profile = validate_profile({'mode': profile, **({'reason': profile_reason} if profile_reason else {})})
    # The task's requirements are independent of the template's silent demo.
    # Missing assets must never silently change what the user is owed.
    delivery_requirements = normalize_requirements({
        'schemaVersion': 1, 'purpose': purpose,
        **({'audio': audio_mode} if audio_mode is not None else {}),
        **({'captions': captions} if captions is not None else {}),
        **({'reason': delivery_reason} if delivery_reason is not None else {}),
    })
    if output == skill or skill in output.parents:
        raise ValueError('Create the project outside the skill bundle')
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        raise ValueError('Output must be a new or empty directory; existing work is not overwritten')
    source_audit = audit(skill, backend, expected_release, capability=capability)
    item = BACKENDS[backend]
    sources = [skill / item[key] for key in ('runtime', 'template') if key in item]
    if capability is not None:
        # Apply the selected capability last so its scene/config override base smoke.
        sources.append(skill / CAPABILITIES[capability]['template'])
    output.mkdir(parents=True, exist_ok=True)
    # Copy only audited release files, never unknown leftovers or local caches.
    selected = source_audit['checkedFiles'] + [entry['path'] for entry in source_audit['checkedAssets']]
    for source in sources:
        for relative in selected:
            file = skill / relative
            if source not in file.parents:
                continue
            destination = output / file.relative_to(source)
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(file, destination)
    # Shared layout helpers contain no renderer dependencies; copy the selected language only.
    layout_names = ('geometry.py',) if backend == 'manim' else ('layout.mjs', 'layout.d.mts')
    layout_dir = output / 'layout'
    layout_dir.mkdir(exist_ok=True)
    for name in layout_names:
        relative = 'assets/layout-runtime/' + name
        if relative not in selected:
            raise ValueError('LAYOUT_HELPER_NOT_AUDITED: ' + relative)
        shutil.copy2(skill / relative, layout_dir / name)
    if backend == 'remotion':
        # Standalone renders retain the same mastering implementation.
        shutil.copy2(skill / 'scripts/audio_master.py', output / 'scripts/audio_master.py')
    # Preview is an explicit, isolated project choice; template defaults remain HD.
    config_file = output / ('video-plan.json' if backend == 'remotion' else 'video-config.json')
    data = json.loads(config_file.read_text(encoding='utf-8'))
    video = data['video'] if backend == 'remotion' else data
    if profile == 'preview':
        video.update(width=640, height=360)
        if backend != 'remotion' and capability is None:
            video.update(fps=24, frames=48)
        config_file.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    check_quality(video, quality_profile)
    (output / 'render-profile.json').write_text(json.dumps(quality_profile, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (output / 'delivery-requirements.json').write_text(json.dumps(delivery_requirements, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    if backend != 'remotion':
        fonts = output / 'public/fonts'
        fonts.mkdir(parents=True, exist_ok=True)
        for relative in FONT_FILES:
            shutil.copy2(skill / relative, fonts / Path(relative).name)
    composition_template = bool(capability and CAPABILITIES[capability].get('compositionTemplate'))
    if composition_template:
        # This is an intentionally incomplete sound plan, never a silent final.
        # The selected task requirements remain authoritative until real audio
        # is connected and the shared compositor validates the final output.
        mode = {'narration': 'narration', 'music': 'sound', 'silent': 'silent'}[delivery_requirements['audio']]
        composition = {
            'schemaVersion': 1,
            'video': {key: video[key] for key in ('width', 'height', 'fps')},
            'renderProfile': quality_profile,
            'audioMode': mode,
            'segments': [{'id': 'visual-effect', 'frames': video['frames'], 'layers': [{
                'type': 'video', 'file': 'out/render.mp4',
                'width': video['width'], 'height': video['height'],
            }]}],
            'audio': [],
            'subtitles': {'enabled': delivery_requirements['captions'],
                          **({'reason': delivery_requirements['reason']} if 'reason' in delivery_requirements else {})},
        }
        (output / 'composition.json').write_text(json.dumps(composition, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    record = {'schemaVersion': 1, 'backend': backend, 'capability': capability, 'status': 'initialized',
              'releaseId': source_audit['releaseId'], 'sourceRoot': source_audit['sourceRoot'],
              'entrySha256': source_audit['entrySha256'], 'manifestSha256': source_audit['manifestSha256'],
              'sourceAuditStatus': source_audit['status'], 'dependenciesInstalled': False, 'rendered': False,
              'deliveryRequirements': delivery_requirements, 'deliveryReady': False,
              'compositionTemplate': 'composition.json' if composition_template else None,
              'audioConnectionPending': composition_template and delivery_requirements['audio'] != 'silent',
              'renderProfile': quality_profile, 'plannedResolution': {'width': video['width'], 'height': video['height']},
              'layoutHelpers': ['layout/' + name for name in layout_names]}
    (output / 'backend-project.json').write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
    return {**record, 'project': str(output), 'reference': item['reference'],
            **({'next': ['npm ci', 'npm run render -- --mp4',
                        'Connect the required audio and captions in composition.json; use the shared compositor.']} if composition_template else {}),
            'capabilityReference': CAPABILITIES[capability]['reference'] if capability else None}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--list', action='store_true', help='List routing metadata only')
    parser.add_argument('--backend', choices=tuple(BACKENDS))
    parser.add_argument('--capability', choices=tuple(CAPABILITIES))
    parser.add_argument('--output', type=Path)
    parser.add_argument('--expected-release', default=RELEASE_ID)
    parser.add_argument('--profile', choices=('final', 'preview', 'custom'), default='final')
    parser.add_argument('--profile-reason', help="Required for a user's explicitly requested custom resolution")
    parser.add_argument('--purpose', choices=('explanation', 'showcase'), default='explanation',
                        help='Task purpose: explanation requires narration/captions; showcase requires music')
    parser.add_argument('--audio-mode', choices=('narration', 'music', 'silent'),
                        help='Override the purpose default only when requested by the user')
    parser.add_argument('--no-captions', action='store_const', const=False, default=None, dest='captions',
                        help='Record a user-requested caption exception; requires --delivery-reason with narration')
    parser.add_argument('--delivery-reason', help='Record the user request for a sound/caption exception')
    args = parser.parse_args(argv)
    if args.list:
        print(json.dumps({'status': 'routing-metadata-only', 'skillName': SKILL_NAME, 'releaseId': RELEASE_ID,
                          'sourceRoot': str(Path(__file__).resolve().parents[1]), 'installationAudited': False,
                          'backends': BACKENDS, 'capabilities': CAPABILITIES}, ensure_ascii=False, indent=2))
        return 0
    if not args.backend or not args.output:
        parser.error('--backend and --output are required unless --list is used')
    try:
        print(json.dumps(initialize(Path(__file__).resolve().parents[1], args.backend, args.output, args.expected_release,
                                    capability=args.capability, profile=args.profile, profile_reason=args.profile_reason,
                                    purpose=args.purpose, audio_mode=args.audio_mode,
                                    captions=args.captions, delivery_reason=args.delivery_reason), ensure_ascii=False, indent=2))
    except AuditError as exc:
        print(json.dumps({'status': 'failed', 'backend': args.backend, 'rendered': False,
                          'error': {'code': exc.code, 'message': exc.message}}, ensure_ascii=False), file=sys.stderr)
        return 1
    except (ValueError, OSError) as exc:
        print(f'INIT_FAILED: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
