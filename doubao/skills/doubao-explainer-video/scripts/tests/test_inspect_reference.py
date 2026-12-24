import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import inspect_reference as reference


def metadata(duration=20, count=600):
    return reference.parse_metadata({"streams": [{"index": 0, "codec_type": "video", "codec_name": "h264", "width": 1920, "height": 1080,
        "duration": str(duration), "nb_frames": str(count), "avg_frame_rate": "30/1", "r_frame_rate": "30/1", "start_time": "0"}],
        "format": {"duration": str(duration + 1), "start_time": "0", "format_name": "mp4"}})


class ReferenceValidationTests(unittest.TestCase):
    def test_remote_urls_and_protocol_inputs_are_rejected(self):
        for value in ["https://example.com/video.mp4", "http:video", "file:///tmp/a.mp4", "data:video/mp4;base64,AAAA"]:
            with self.subTest(value=value), self.assertRaises(reference.ReferenceError):
                reference.input_file(value)

    def test_nonfinite_negative_and_out_of_range_positions_fail(self):
        data = metadata()
        for value in ["nan", "inf", "-1", "", "20", "0,20"]:
            with self.subTest(value=value), self.assertRaises(reference.ReferenceError):
                reference.make_selection(data, times=value)
        for value in ["-1", "1.5", "600", "0,600"]:
            with self.subTest(value=value), self.assertRaises(reference.ReferenceError):
                reference.make_selection(data, frames=value)
        with self.assertRaises(reference.ReferenceError):
            reference.make_selection(data, times="0", frames="0")

    def test_selection_is_small_chronological_and_never_requests_duration_endpoint(self):
        for duration, expected in [(2, 6), (20, 7), (90, 8)]:
            selection = reference.make_selection(metadata(duration=duration, count=round(duration * 30)))
            values = selection["requestedTimesSec"]
            self.assertEqual(len(values), expected)
            self.assertEqual(values[0], 0)
            self.assertLess(values[-1], duration)
            self.assertEqual(values, sorted(set(values)))
        self.assertEqual(reference.make_selection(metadata(), times="3,0,3,1")["requestedTimesSec"], [0, 1, 3])
        self.assertEqual(reference.make_selection(metadata(), frames="599,0")["requestedFrameIndices"], [0, 599])
        self.assertEqual(reference.make_selection(metadata(duration=1 / 30, count=1))["requestedTimesSec"], [0.0])

    def test_probe_ignores_cover_art_and_does_not_invent_cfr_or_listening(self):
        raw = {"streams": [
            {"index": 0, "codec_type": "video", "disposition": {"attached_pic": 1}},
            {"index": 1, "codec_type": "audio", "codec_name": "aac", "channels": 2},
            {"index": 2, "codec_type": "video", "codec_name": "h264", "width": 1280, "height": 720,
             "duration": "2", "start_time": "7.25", "avg_frame_rate": "30000/1001", "r_frame_rate": "30000/1001"}],
             "format": {"duration": "5", "start_time": "7"}}
        data = reference.parse_metadata(raw)
        self.assertEqual(data["video"]["streamIndex"], 2)
        self.assertEqual(data["video"]["durationSec"], 2)
        self.assertEqual(data["video"]["startTimeSec"], 7.25)
        self.assertFalse(data["video"]["constantFrameRateVerified"])
        self.assertTrue(data["audioStreamsPresent"])
        self.assertIsNone(reference.frame_rate("0/0"))
        with self.assertRaises(reference.ReferenceError):
            reference.parse_metadata({"streams": [{"codec_type": "audio"}]})

    def test_overwrite_cannot_touch_original_or_unrelated_directory(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); source = root / "input.mp4"; source.write_bytes(b"original")
            with self.assertRaises(reference.ReferenceError):
                reference.validate_output(root, source, True)
            output = root / "result"; output.mkdir(); (output / "notes.txt").write_text("keep")
            with self.assertRaises(reference.ReferenceError):
                reference.validate_output(output, source, False)
            with self.assertRaises(reference.ReferenceError):
                reference.validate_output(output, source, True)
            self.assertEqual(source.read_bytes(), b"original")
            self.assertEqual((output / "notes.txt").read_text(), "keep")

    def test_png_must_have_a_complete_header_and_end_marker(self):
        with tempfile.TemporaryDirectory() as temporary:
            file = Path(temporary) / "still-001.png"; file.write_bytes(reference.PNG_SIGNATURE + b"truncated")
            with self.assertRaises(reference.ReferenceError):
                reference.png_info(file)


HAS_MEDIA_TOOLS = bool((os.environ.get("FFMPEG_PATH") or shutil.which("ffmpeg"))
                       and (os.environ.get("FFPROBE_PATH") or shutil.which("ffprobe")))


@unittest.skipUnless(HAS_MEDIA_TOOLS, "Set FFMPEG_PATH and FFPROBE_PATH for real local-media integration tests")
class ReferenceMediaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory()
        cls.root = Path(cls.temporary.name)
        cls.source = cls.root / "reference sample.mp4"
        subprocess.run([str(reference.executable("ffmpeg")), "-hide_banner", "-loglevel", "error", "-nostdin", "-n",
                        "-f", "lavfi", "-i", "testsrc2=size=96x64:rate=10", "-t", "2", "-an", "-c:v", "mpeg4",
                        "-q:v", "3", str(cls.source)], check=True, capture_output=True, timeout=60)
        cls.original_hash = hashlib.sha256(cls.source.read_bytes()).hexdigest()

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def test_timestamp_artifacts_are_real_and_overwrite_is_explicit(self):
        output = self.root / "timestamp-output"
        result = reference.inspect_reference(self.source, output, times="1.99,0,0.7")
        self.assertEqual(len(result["stills"]), 3)
        self.assertEqual(result["stills"][0]["requestedTimeSec"], 0)
        self.assertEqual(result["stills"][-1]["requestedTimeSec"], 1.99)
        self.assertTrue(all(not item["timestampVerified"] for item in result["stills"]))
        self.assertTrue((output / "contact-sheet.png").is_file())
        self.assertIn("requested", (output / "contact-sheet.html").read_text())
        self.assertFalse(result["verification"]["wholeVideoViewed"])
        self.assertFalse(result["verification"]["audioListened"])
        self.assertEqual(reference.file_hash(self.source), self.original_hash)
        original_receipt = (output / "reference-evidence.json").read_bytes()
        with self.assertRaises(reference.ReferenceError):
            reference.inspect_reference(self.source, output, times="0")
        self.assertEqual((output / "reference-evidence.json").read_bytes(), original_receipt)
        replaced = reference.inspect_reference(self.source, output, frames="0,19", overwrite=True)
        self.assertEqual(len(replaced["stills"]), 2)
        self.assertFalse((output / "still-003.png").exists(), "Old stills must not survive replacement")
        self.assertEqual(reference.file_hash(self.source), self.original_hash)
        (output / "user-notes.txt").write_text("preserve")
        with self.assertRaises(reference.ReferenceError):
            reference.inspect_reference(self.source, output, frames="0", overwrite=True)
        self.assertEqual((output / "user-notes.txt").read_text(), "preserve")

    def test_decoded_frame_selection_extracts_the_requested_frames(self):
        output = self.root / "frame-output"
        result = reference.inspect_reference(self.source, output, frames="19,0,9")
        self.assertEqual([item["frameIndex"] for item in result["stills"]], [0, 9, 19])
        self.assertEqual(len({item["sha256"] for item in result["stills"]}), 3)
        self.assertTrue(all(item["width"] == 96 and item["height"] == 64 for item in result["stills"]))
        recorded = json.loads((output / "reference-evidence.json").read_text())
        self.assertEqual(recorded["source"]["sha256"], self.original_hash)
        self.assertTrue(recorded["verification"]["sourceHashUnchanged"])

    def test_invalid_local_media_leaves_no_success_directory(self):
        source = self.root / "not-a-video.mp4"; source.write_text("not media")
        output = self.root / "bad-output"
        with self.assertRaises(reference.ReferenceError):
            reference.inspect_reference(source, output)
        self.assertFalse(output.exists())
        self.assertEqual(source.read_text(), "not media")


if __name__ == "__main__":
    unittest.main()
