import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from render_quality import read_render_profile, validate_render_quality, protect_final_from_preview, verify_source_frames


class NativeQualityTests(unittest.TestCase):
    def test_modes_and_explicit_user_size(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.assertEqual(read_render_profile(root), {"mode": "final"})
            with self.assertRaisesRegex(ValueError, "FINAL_RESOLUTION_TOO_LOW"):
                validate_render_quality({"width": 640, "height": 360}, read_render_profile(root))
            self.assertFalse(validate_render_quality({"width": 640, "height": 360}, {"mode": "preview"})["resolutionReady"])
            (root / "render-profile.json").write_text('{"mode":"custom"}')
            with self.assertRaisesRegex(ValueError, "INVALID_RENDER_PROFILE"):
                read_render_profile(root)
            (root / "render-profile.json").write_text('{"mode":"custom","reason":"User requested 720p"}')
            self.assertTrue(validate_render_quality({"width": 1280, "height": 720}, read_render_profile(root))["resolutionReady"])

    def test_source_png_cannot_be_upscaled_by_encoder(self):
        with tempfile.TemporaryDirectory() as directory:
            frame = Path(directory) / "frame-000000.png"
            frame.write_bytes(b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", 640, 360))
            verify_source_frames([frame], {"width": 640, "height": 360})
            with self.assertRaisesRegex(ValueError, "SOURCE_FRAME_SIZE_MISMATCH"):
                verify_source_frames([frame], {"width": 1920, "height": 1080})

    def test_preview_cannot_overwrite_unclassified_or_final_movie(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); (root / "out").mkdir()
            (root / "out/video.mp4").write_bytes(b"preserve")
            with self.assertRaisesRegex(ValueError, "PREVIEW_WOULD_REPLACE_FINAL"):
                protect_final_from_preview(root, {"mode": "preview"})
            (root / "out/render-result.json").write_text(json.dumps({"renderProfile": {"mode": "preview"}}))
            protect_final_from_preview(root, {"mode": "preview"})


if __name__ == "__main__":
    unittest.main()
