"""Combine audited video support code with a separately supplied material package."""
from __future__ import annotations
import json
from pathlib import Path
import re
from audit_install import AuditError, safe_file
from release_manifest import FONT_FILES, MANIFEST_NAME, RELEASE_ID, SKILL_NAME, entry_release, entry_skill_name, sha_file
from material_pack import REFERENCES, SOURCE_ID, MaterialPackError, audit_materials

RUNTIME_ROOT = 'assets/approved-video-runtime'
# Compatibility alias denotes support code only; it no longer contains materials.
ASSET_ROOT = RUNTIME_ROOT
APPROVED_REFERENCES = {
    key: {**item, 'packageOverlay': f'{RUNTIME_ROOT}/packages/qiju-v1' if key == 'qiju-v1' else None}
    for key, item in REFERENCES.items()
}
SHARED_FILES = (
    'SKILL.md', 'scripts/approved_video_catalog.py', 'scripts/init_approved_video.py', 'scripts/material_pack.py',
    'scripts/audit_install.py', 'scripts/backend_catalog.py', 'scripts/release_manifest.py',
    'scripts/render_quality.py', 'scripts/delivery_requirements.py',
    'scripts/compose_media.py', 'scripts/audio_master.py', 'scripts/captions.py',
)
RUNTIME_REQUIRED = ('package.json', 'package-lock.json', 'scripts/build.mjs', 'scripts/render.mjs')


def fail(code, message):
    raise AuditError(code, message)


def read_json(file, code):
    try:
        value = json.loads(Path(file).read_text(encoding='utf-8'))
    except (OSError, ValueError, UnicodeError) as error:
        raise AuditError(code, f'Cannot read {Path(file).name}') from error
    if not isinstance(value, dict):
        fail(code, f'{Path(file).name} must contain an object')
    return value


def audit_source(skill: Path, reference: str, expected_release: str = RELEASE_ID, *, materials=None) -> dict:
    """Read support code and selected external materials, without re-signing either."""
    if reference not in APPROVED_REFERENCES:
        fail('APPROVED_REFERENCE_UNKNOWN', 'Choose a declared supported reference')
    try:
        material = audit_materials(materials, reference)
    except MaterialPackError as error:
        raise AuditError(error.code, error.message) from error
    skill = Path(skill).resolve()
    item = APPROVED_REFERENCES[reference]
    manifest_file = safe_file(skill, MANIFEST_NAME)
    if not manifest_file.is_file():
        fail('RELEASE_MANIFEST_MISSING', 'Restore the matching complete skill release')
    manifest = read_json(manifest_file, 'MANIFEST_INVALID')
    if (type(manifest.get('schemaVersion')) is not int or manifest['schemaVersion'] != 1
            or manifest.get('skillName') != SKILL_NAME or manifest.get('entrypoint') != 'SKILL.md'
            or not isinstance(manifest.get('files'), dict) or not isinstance(manifest.get('groups'), dict)):
        fail('MANIFEST_INVALID', 'Unsupported or incomplete skill release manifest')
    if manifest.get('releaseId') != expected_release:
        fail('RELEASE_MISMATCH', 'The skill release differs from the expected release')
    runtime_group = manifest['groups'].get('approved-runtime')
    common, fonts = manifest['groups'].get('common'), manifest['groups'].get('fonts')
    for name, entries in [('approved-runtime', runtime_group), ('common', common), ('fonts', fonts)]:
        if not isinstance(entries, list) or not entries or not all(isinstance(p, str) for p in entries):
            fail('MANIFEST_INVALID', f'Missing {name} audit group')
    if not set(SHARED_FILES) <= set(common) or not set(FONT_FILES) <= set(fonts):
        fail('MANIFEST_INVALID', 'Skill audit groups omit support scripts or fonts')
    if any(not p.startswith(RUNTIME_ROOT + '/') for p in runtime_group):
        fail('MANIFEST_INVALID', 'The approved-runtime group contains unrelated resources')
    runtime = sorted(p for p in runtime_group if not p.startswith(RUNTIME_ROOT + '/packages/'))
    required = {f'{RUNTIME_ROOT}/{name}' for name in RUNTIME_REQUIRED}
    overlay = item['packageOverlay']
    package_files = [f'{overlay}/{name}' for name in ('package.json', 'package-lock.json')] if overlay else []
    required.update(package_files)
    if not required <= set(runtime_group):
        fail('MANIFEST_INVALID', 'The runtime group omits selected support files')
    selected = sorted(set(SHARED_FILES) | set(FONT_FILES) | set(runtime) | required)
    checked = {}
    for relative in selected:
        file = safe_file(skill, relative)
        record = manifest['files'].get(relative)
        if (not isinstance(record, dict) or type(record.get('bytes')) is not int or record['bytes'] <= 0
                or not isinstance(record.get('sha256'), str) or not re.fullmatch(r'[a-f0-9]{64}', record['sha256'])):
            fail('MANIFEST_INVALID', f'No valid support digest for {relative}')
        if not file.is_file() or file.stat().st_size == 0:
            fail('APPROVED_RUNTIME_MISSING', f'Missing skill resource: {relative}')
        if file.stat().st_size != record['bytes'] or sha_file(file) != record['sha256']:
            fail('BUNDLE_DIGEST_MISMATCH', f'Skill resource changed: {relative}')
        checked[relative] = record['sha256']
    entry = (skill / 'SKILL.md').read_text(encoding='utf-8')
    if entry_release(entry) != expected_release or entry_skill_name(entry) != SKILL_NAME:
        fail('ENTRY_RELEASE_MISMATCH', 'SKILL.md does not identify the selected skill release')
    return {
        'schemaVersion': 1, 'status': 'skill-and-selected-material-audit-passed',
        'releaseId': manifest['releaseId'], 'sourceRoot': str(skill), 'reference': reference,
        'sourceId': material['sourceId'], 'entrySha256': checked['SKILL.md'],
        'manifestSha256': sha_file(manifest_file), 'sourceProfileSha256': material['sourceProfileSha256'],
        'sourceHashes': material['sourceHashes'], 'checkedFiles': selected, 'checkedSha256': checked,
        'runtimeFiles': runtime, 'packageFiles': package_files, 'fontFiles': list(FONT_FILES),
        'materialRoot': material['materialRoot'], 'materialPackId': material['materialPackId'],
        'materialPackVersion': material['materialPackVersion'], 'materialManifestSha256': material['materialManifestSha256'],
        'materialCheckedFiles': material['checkedFiles'], 'materialCheckedSha256': material['checkedSha256'],
        'recipe': material['recipe'], 'musicFile': material['musicFile'],
        'fullBundleVerified': False, 'dependenciesInstalled': False, 'rendered': False,
    }
