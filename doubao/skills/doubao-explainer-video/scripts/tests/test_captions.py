import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("captions", Path(__file__).resolve().parents[1] / "captions.py")
captions = importlib.util.module_from_spec(spec)
spec.loader.exec_module(captions)


class CaptionTests(unittest.TestCase):
    def test_complete_short_track_and_measured_intervals(self):
        result = captions.prepare("先观察，再比较。", 2.125)
        self.assertEqual(result[0]["endSec"], 2.125)
        self.assertEqual(result[0]["timingSource"], "track")
        self.assertEqual(captions.prepare("甲。乙。", 4, [
            {"text": "甲。", "startSec": .1, "endSec": 1, "timingSource": "listening"},
            {"text": "乙。", "startSec": 1.2, "endSec": 3, "timingSource": "timestamps"},
        ])[1]["startSec"], 1.2)

    def test_missing_reordered_duplicate_text_and_unmeasured_sources_are_rejected(self):
        for text, source in [("甲。", "listening"), ("乙。甲。", "timestamps"), ("甲。甲。乙。", "listening"), ("甲。乙。", "estimated")]:
            with self.subTest(text=text, source=source):
                with self.assertRaises(ValueError):
                    captions.prepare("甲。乙。", 2, [{"text": text, "startSec": 0, "endSec": 2, "timingSource": source}])
        with self.assertRaisesRegex(ValueError, "TIMING_REQUIRED"):
            captions.prepare("很长的讲解" * 20, 20)

    def test_overlap_and_changed_audio_duration_are_rejected(self):
        for end, start in [(2.5, 2), (1.5, 1)]:
            with self.assertRaisesRegex(ValueError, "OUT_OF_RANGE"):
                captions.prepare("甲。乙。", 2, [
                    {"text": "甲。", "startSec": 0, "endSec": end, "timingSource": "timestamps"},
                    {"text": "乙。", "startSec": start, "endSec": 2, "timingSource": "timestamps"},
                ])

    def test_ass_text_cannot_inject_style_or_events(self):
        text = "{\\pos(0,0)}\n中文"
        ass = captions.ass_document(captions.prepare(text, 2), {"width": 1920, "height": 1080}, "Noto Sans SC")
        self.assertNotIn(r"{\pos", ass)
        self.assertIn("\\{\\\u2060pos(0,0)\\}", ass)
        self.assertNotIn("｛", ass)
        self.assertNotIn("＼", ass)
        self.assertEqual(ass.count("Dialogue:"), 1)
        with self.assertRaisesRegex(ValueError, "FONT"):
            captions.ass_document([], {"width": 1920, "height": 1080}, "Font\nInjected")


    def test_newlines_cannot_create_unbounded_rows_at_either_aspect(self):
        original = "\n".join("中" * 42)
        normalized = captions.prepare(original, 4)[0]["text"]
        self.assertEqual(normalized, "中" * 42)
        for width, height, max_lines, expected_size in [(1920, 1080, 2, 52), (1080, 1920, 3, 54)]:
            layout = captions.layout_caption(normalized, {"width": width, "height": height})
            self.assertLessEqual(len(layout["lines"]), max_lines)
            self.assertEqual("".join(layout["lines"]), "中" * 42)
            self.assertEqual(layout["fontSize"], expected_size)
            self.assertGreater(height - layout["marginBottom"] - len(layout["lines"]) * layout["fontSize"] * layout["lineHeight"], 0)
        self.assertEqual(captions.presentation_text("  Newton\n and\tgravity  "), "Newton and gravity")

    def test_frame_boundaries_preserve_half_open_sampled_intervals(self):
        self.assertEqual(captions.frame_boundary(.01, 30), 1)
        self.assertEqual(captions.frame_boundary(1.01, 30), 31)
        self.assertEqual(captions.frame_boundary(.1 + .2, 30), 9)
        def ass_seconds(value):
            h, m, seconds = value.split(":")
            return int(h) * 3600 + int(m) * 60 + float(seconds)
        for fps in (24, 30, 60):
            for start, end in [(.01, 1.01), (1 / fps, 3 / fps), (.0667, .201), (.001, .099)]:
                a, b = ass_seconds(captions.ass_time(start, fps)), ass_seconds(captions.ass_time(end, fps))
                for frame in range(80):
                    sample = frame / fps
                    self.assertEqual(a <= sample < b, start <= sample < end, (fps, start, end, frame, a, b))

    def test_independent_caption_source_and_measured_sentence_source(self):
        event = {"text": "只要配乐和字幕", "startSec": .2, "endSec": 1.8, "timingSource": "authored"}
        self.assertEqual(captions.prepare(event["text"], 2, [event], independent=True), [event])
        with self.assertRaisesRegex(ValueError, "SOURCE"):
            captions.prepare(event["text"], 2, [event])
        measured = {**event, "timingSource": "sentence-audio"}
        self.assertEqual(captions.prepare(measured["text"], 2, [measured]), [measured])
        with self.assertRaisesRegex(ValueError, "SOURCE"):
            captions.prepare(measured["text"], 2, [measured], independent=True)
        with self.assertRaisesRegex(ValueError, "TIMING_REQUIRED"):
            captions.prepare("必须编排显示时段", 2, independent=True)

    def test_layout_never_crops_or_splits_common_graphemes(self):
        text = "中" * 29 + "👩🏽‍💻" + "e\u0301" + "中文。"
        layout = captions.layout_caption(text, {"width": 1920, "height": 1080})
        self.assertEqual(captions.plain("".join(layout["lines"])), captions.plain(text))
        self.assertTrue(any("👩🏽‍💻" in line for line in layout["lines"]))
        self.assertTrue(any("é" in line for line in layout["lines"]))
        with self.assertRaisesRegex(ValueError, "LAYOUT_OVERFLOW"):
            captions.layout_caption("中" * 100, {"width": 1080, "height": 1920})
        for invalid in (0, float("nan"), float("inf"), -1, True):
            with self.assertRaisesRegex(ValueError, "OUT_OF_RANGE"):
                captions.prepare("文字", invalid)
        with self.assertRaisesRegex(ValueError, "OUT_OF_RANGE"):
            captions.prepare("文字", 2, [{"text": "文字", "startSec": -1e-10, "endSec": 1, "timingSource": "timestamps"}])

if __name__ == "__main__":
    unittest.main()
