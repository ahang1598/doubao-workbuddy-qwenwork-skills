"""Font-size translation and real glyph bounds at the libass boundary."""
import importlib.util
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "captions.py"
spec = importlib.util.spec_from_file_location("caption_fonts", SCRIPT)
captions = importlib.util.module_from_spec(spec)
spec.loader.exec_module(captions)
FONT = SCRIPT.parents[1] / "assets/remotion-template/public/fonts/NotoSansSC-Regular.otf"
FFMPEG = os.environ.get("FFMPEG_PATH", "ffmpeg")


def sfnt(units=1000, ascent=900, descent=300):
    head, os2 = bytearray(54), bytearray(78)
    struct.pack_into(">H", head, 18, units)
    struct.pack_into(">HH", os2, 74, ascent, descent)
    directory = b"OTTO" + struct.pack(">HHHH", 2, 0, 0, 0)
    directory += struct.pack(">4sIII", b"head", 0, 44, len(head))
    directory += struct.pack(">4sIII", b"OS/2", 0, 44 + len(head), len(os2))
    return directory + head + os2


class CaptionFontTests(unittest.TestCase):
    def test_sfnt_metrics_and_explicit_native_fallback(self):
        with tempfile.TemporaryDirectory() as temp:
            file = Path(temp) / "font.otf"
            file.write_bytes(sfnt())
            metrics = captions.ass_font_metrics(file)
            self.assertEqual(metrics["scale"], 1.2)
            self.assertEqual(metrics["status"], "measured")
            for raw in [b"wOFF" + bytes(100), sfnt()[:50], sfnt(units=0), b"OTTO" + bytes(8)]:
                with self.subTest(raw=raw[:12]):
                    file.write_bytes(raw)
                    result = captions.ass_font_metrics(file)
                    self.assertEqual(result["status"], "native-fallback")
                    self.assertEqual(result["scale"], 1)
                    self.assertTrue(result["reason"])
        self.assertEqual(captions.ass_font_metrics()["reason"], "font-file-not-provided")

    def test_bundled_font_size_translation_preserves_logical_layout(self):
        metrics = captions.ass_font_metrics(FONT)
        self.assertEqual((metrics["unitsPerEm"], metrics["winAscent"], metrics["winDescent"]),
                         (1000, 1160, 288))
        self.assertEqual(metrics["scale"], 1.448)
        event = captions.prepare("字号与布局", 1)
        video = {"width": 1920, "height": 1080, "fps": 30}
        native = captions.ass_document(event, video, "Noto Sans CJK SC")
        adjusted = captions.ass_document(event, video, "Noto Sans CJK SC", font_file=FONT)
        self.assertIn("Style: Default,Noto Sans CJK SC,52.0000,", native)
        self.assertIn("Style: Default,Noto Sans CJK SC,75.2960,", adjusted)
        self.assertEqual(captions.layout_caption(event[0]["text"], video)["fontSize"], 52)

    @unittest.skipUnless(shutil.which(FFMPEG), "FFmpeg not available")
    def test_actual_bundled_glyphs_fit_landscape_and_portrait(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "caption-fonts").mkdir()
            shutil.copy2(FONT, root / "caption-fonts/font.otf")
            for width, height in [(1920, 1080), (1080, 1920)]:
                with self.subTest(width=width, height=height):
                    video = {"width": width, "height": height, "fps": 30}
                    events = captions.prepare("\n".join("中" * 42), 1)
                    (root / "captions.ass").write_text(captions.ass_document(
                        events, video, "Noto Sans CJK SC", font_file=FONT), encoding="utf-8")
                    output = subprocess.run([FFMPEG, "-v", "error", "-f", "lavfi", "-i",
                                             f"color=c=black:s={width}x{height}:r=30", "-vf",
                                             "subtitles=filename=captions.ass:fontsdir=caption-fonts",
                                             "-frames:v", "1", "-pix_fmt", "gray", "-f", "rawvideo", "pipe:1"],
                                            cwd=root, capture_output=True, check=True).stdout
                    self.assertEqual(len(output), width * height)
                    pixels = [i for i, value in enumerate(output) if value > 200]
                    self.assertGreater(len(pixels), 1000)
                    x = [i % width for i in pixels]
                    y = [i // width for i in pixels]
                    self.assertGreaterEqual(min(x), width * .05)
                    self.assertLess(max(x), width * .95)
                    self.assertGreaterEqual(min(y), height * .75)
                    self.assertLess(max(y), height * .95)


if __name__ == "__main__":
    unittest.main()
