"""Missing required sound/captions must not become a successful delivery."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("delivery", Path(__file__).resolve().parents[1] / "delivery_requirements.py")
delivery = importlib.util.module_from_spec(spec)
spec.loader.exec_module(delivery)


class DeliveryTests(unittest.TestCase):
    def test_defaults_come_from_task_purpose(self):
        for purpose, audio, captions in [("explanation", "narration", True), ("showcase", "music", False)]:
            result = delivery.normalize_requirements({"schemaVersion": 1, "purpose": purpose})
            self.assertEqual((result["audio"], result["captions"]), (audio, captions))

    def test_missing_invalid_or_unjustified_requirement_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaisesRegex(delivery.DeliveryError, "REQUIREMENTS_MISSING"):
                delivery.read_requirements(temp)
        for override in [{"audio": "silent"}, {"audio": "music"}, {"captions": False},
                         {"captions": "false"}, {"schemaVersion": True}, {"unknown": 1}]:
            with self.subTest(override=override), self.assertRaises(delivery.DeliveryError):
                delivery.normalize_requirements({"schemaVersion": 1, "purpose": "explanation", **override})

    def test_explicit_silence_and_no_captions_remain_supported(self):
        silent = {"schemaVersion": 1, "purpose": "explanation", "audio": "silent", "reason": "User requested silence."}
        checked = delivery.check_output(silent, [], False, [], {"audioStreams": 0}, None)
        self.assertTrue(checked["passed"])
        voice = {"schemaVersion": 1, "purpose": "explanation", "captions": False, "reason": "User requested no subtitles."}
        checked = delivery.check_output(voice, [{"role": "narration"}], False, [], {"audioStreams": 1}, {"verified": True})
        self.assertTrue(checked["passed"])

    def test_existing_stream_without_requested_role_is_insufficient(self):
        explanation = {"schemaVersion": 1, "purpose": "explanation"}
        with self.assertRaisesRegex(delivery.DeliveryError, "NARRATION_REQUIRED"):
            delivery.check_plan(explanation, [{"role": "music"}], True, [{}])
        showcase = {"schemaVersion": 1, "purpose": "showcase"}
        with self.assertRaisesRegex(delivery.DeliveryError, "MUSIC_REQUIRED"):
            delivery.check_plan(showcase, [{"role": "sfx"}], False, [])

    def test_captions_are_independent_of_requested_sound_role(self):
        music = {"schemaVersion": 1, "purpose": "showcase", "captions": True}
        checked = delivery.check_output(music, [{"role": "music"}], True,
                                        [{"text": "Independent caption"}],
                                        {"audioStreams": 1}, {"verified": True})
        self.assertTrue(checked["passed"])
        self.assertEqual(checked["narrationTracks"], 0)
        self.assertEqual(checked["captionRendering"], "burned-in")
        silent = {"schemaVersion": 1, "purpose": "explanation", "audio": "silent",
                  "captions": True, "reason": "User requested a silent captioned clip."}
        self.assertTrue(delivery.check_output(silent, [], True, [{}],
                                             {"audioStreams": 0}, None)["passed"])
        for enabled, events in [(False, []), (True, [])]:
            with self.subTest(enabled=enabled), self.assertRaisesRegex(delivery.DeliveryError, "CAPTIONS_REQUIRED"):
                delivery.check_plan(music, [{"role": "music"}], enabled, events)
        # Independent caption capability must not weaken an explanation's
        # separate, default narration requirement.
        with self.assertRaisesRegex(delivery.DeliveryError, "NARRATION_REQUIRED"):
            delivery.check_plan({"schemaVersion": 1, "purpose": "explanation"}, [], True, [{}])

    def test_post_encode_audio_loss_or_skipped_mastering_fails(self):
        requirement = {"schemaVersion": 1, "purpose": "explanation"}
        for actual, master, code in [({"audioStreams": 0}, {"verified": True}, "STREAM_MISSING"),
                                     ({"audioStreams": 1}, None, "UNVERIFIED")]:
            with self.subTest(code=code), self.assertRaisesRegex(delivery.DeliveryError, code):
                delivery.check_output(requirement, [{"role": "narration"}], True, [{}], actual, master)
        result = delivery.check_output(requirement, [{"role": "narration"}], True, [{}], {"audioStreams": 1}, {"verified": True})
        self.assertTrue(result["passed"])
        self.assertFalse(result["listeningVerified"])


if __name__ == "__main__":
    unittest.main()
