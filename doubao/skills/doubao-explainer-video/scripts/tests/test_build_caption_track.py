import importlib.util
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
import wave

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
spec = importlib.util.spec_from_file_location("build_caption_track", SCRIPTS / "build_caption_track.py")
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


def wav(file, sample, count, rate=8000, width=2):
    with wave.open(str(file), "wb") as audio:
        audio.setparams((1, width, rate, count, "NONE", "not compressed"))
        audio.writeframes((bytes([sample]) if width == 1 else struct.pack("<h", sample)) * count)


class SentenceTrackTests(unittest.TestCase):
    def test_actual_samples_and_captions_share_clock(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            wav(root / "one.wav", 1234, 8001)
            wav(root / "two.wav", -2345, 4567)
            manifest = root / "sentences.json"
            manifest.write_text(json.dumps({"initialSilenceSec": .1, "sentences": [
                {"text": "先观察。", "file": "one.wav", "pauseAfterSec": .2},
                {"text": "再比较。", "file": "two.wav"}]}))
            result = builder.build(manifest, root / "out")
            events = json.loads((root / "out/captions.json").read_text())
            self.assertEqual(events[0]["startSec"], 800 / 8000)
            self.assertEqual(events[0]["endSec"], 8801 / 8000)
            self.assertEqual(events[1]["startSec"], 10401 / 8000)
            self.assertEqual(events[1]["endSec"], result["durationSec"])
            with wave.open(str(root / "out/narration.wav"), "rb") as audio:
                samples = struct.unpack("<" + "h" * audio.getnframes(), audio.readframes(audio.getnframes()))
            self.assertEqual(samples[:800], (0,) * 800)
            self.assertEqual(samples[800:8801], (1234,) * 8001)
            self.assertEqual(samples[8801:10401], (0,) * 1600)
            self.assertEqual(samples[10401:], (-2345,) * 4567)
            self.assertFalse(result["speechContentVerified"])
            self.assertEqual("".join(e["text"] for e in events), "先观察。再比较。")
            with self.assertRaisesRegex(ValueError, "OUTPUT_EXISTS"):
                builder.build(manifest, root / "out")

    def test_format_mismatch_has_no_deliverable_output(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            wav(root / "one.wav", 10, 80)
            wav(root / "two.wav", 20, 160, rate=16000)
            manifest = root / "sentences.json"
            manifest.write_text(json.dumps({"sentences": [
                {"text": "甲。", "file": "one.wav"}, {"text": "乙。", "file": "two.wav"}]}))
            with self.assertRaisesRegex(ValueError, "FORMAT_MISMATCH"):
                builder.build(manifest, root / "out")
            self.assertFalse((root / "out/narration.wav").exists())

    def test_unsigned_pcm_pause_is_real_silence(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            wav(root / "one.wav", 140, 80, width=1)
            manifest = root / "sentences.json"
            manifest.write_text(json.dumps({"initialSilenceSec": .01, "sentences": [
                {"text": "甲。", "file": "one.wav"}]}))
            builder.build(manifest, root / "out")
            with wave.open(str(root / "out/narration.wav"), "rb") as audio:
                self.assertEqual(audio.readframes(80), b"\x80" * 80)


if __name__ == "__main__":
    unittest.main()
