"""Mastering failures never publish unverified bytes over an existing video."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("audio_master", Path(__file__).resolve().parents[1] / "audio_master.py")
audio = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audio)


class MasterTests(unittest.TestCase):
    def test_rejected_encoded_peak_preserves_original_and_video_copy(self):
        with tempfile.TemporaryDirectory() as temporary:
            video = Path(temporary) / "video.mp4"
            video.write_bytes(b"existing delivery")
            before = dict(input_i=-28, input_tp=-16, input_lra=1, input_thresh=-38, target_offset=0)
            after = dict(before, input_i=-14, input_tp=0)
            commands = []
            def encode(args):
                commands.append(args)
                Path(args[-1]).write_bytes(b"unverified")
            with patch.object(audio, "measure", side_effect=[before, after]), patch.object(audio, "run", side_effect=encode), patch.object(audio, "executable", return_value="ffmpeg"):
                with self.assertRaisesRegex(ValueError, "OUT_OF_RANGE"):
                    audio.master(video)
            self.assertEqual(video.read_bytes(), b"existing delivery")
            args = commands[0]
            self.assertEqual(args[args.index("-c:v") + 1], "copy")
            self.assertNotIn("-shortest", args)

    def test_silent_measurement_failure_preserves_original(self):
        with tempfile.TemporaryDirectory() as temporary:
            video = Path(temporary) / "video.mp4"
            video.write_bytes(b"original")
            with patch.object(audio, "measure", side_effect=ValueError("AUDIO_UNMEASURABLE")), patch.object(audio, "run") as run:
                with self.assertRaisesRegex(ValueError, "UNMEASURABLE"):
                    audio.master(video)
                run.assert_not_called()
            self.assertEqual(video.read_bytes(), b"original")
