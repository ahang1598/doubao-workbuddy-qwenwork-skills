"""The final archive must contain exactly the bytes described by its manifest."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import zipfile
from release_fixtures import make_release
from release_manifest import main, generate, MANIFEST_NAME


class ArchiveTests(unittest.TestCase):
    def test_archive_hashes_final_bytes_and_excludes_caches(self):
        with tempfile.TemporaryDirectory() as temporary:
            parent = Path(temporary)
            root = parent / "skill"
            make_release(root)
            (root / "SKILL.md").write_text((root / "SKILL.md").read_text() + "\nFinal publication edit.\n")
            (root / "__pycache__").mkdir()
            (root / "__pycache__/discard.pyc").write_bytes(b"cache")
            archive = parent / "release.zip"
            self.assertEqual(main([str(root), "--archive", str(archive)]), 0)
            with zipfile.ZipFile(archive) as bundle:
                manifest = json.loads(bundle.read(MANIFEST_NAME))
                self.assertEqual(manifest, generate(root, write=False))
                self.assertEqual(set(bundle.namelist()), set(manifest["files"]) | {MANIFEST_NAME})
                for relative, record in manifest["files"].items():
                    data = bundle.read(relative)
                    self.assertEqual(len(data), record["bytes"])
                    self.assertEqual(hashlib.sha256(data).hexdigest(), record["sha256"])
            original = archive.read_bytes()
            self.assertEqual(main([str(root), "--archive", str(archive)]), 1)
            self.assertEqual(archive.read_bytes(), original)
