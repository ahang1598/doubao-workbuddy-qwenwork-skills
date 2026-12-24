"""Voice-view export tests use local fixtures and never call external services."""
from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPTS = Path(__file__).resolve().parents[1]


def load_module(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


exporter = load_module("export_voice_plan")
builder = load_module("build_voice_request")


class ExportVoicePlanTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="voice-view-test-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source = self.root / "composition.json"
        self.output = self.root / "work" / "voice-view"
        self.text = "  Cafe\u0301\r\n先看几何关系。  "
        self.plan = {
            "audioMode": "narration",
            "segments": [{"file": "missing/not-rendered-yet.mp4", "backend": "not-inspected"}],
            "audio": [
                {"id": "intro", "role": "narration", "text": self.text,
                 "file": "voices/intro.wav", "startFrame": 0},
                {"id": "music", "role": "music", "file": "missing/music.wav"},
                {"id": "finish", "role": "narration", "text": "由此得到结论。",
                 "file": "voices/finish.wav"},
            ],
        }
        self.save()
        self.registries = [self.root / "audio-registry.json", self.root / "composition-audio-registry.json"]
        for registry in self.registries:
            registry.write_text("unchanged registry bytes", encoding="utf-8")

    def save(self):
        self.source.write_text(json.dumps(self.plan, ensure_ascii=False), encoding="utf-8")

    def export(self):
        return exporter.export_voice_plan(self.source, self.output)

    def test_selects_only_narration_preserves_order_text_and_source_paths(self):
        before = {path: path.read_bytes() for path in [self.source, *self.registries]}
        destination, count = self.export()
        self.assertEqual(count, 2)
        self.assertEqual(destination, self.output / "video-plan.json")
        self.assertEqual(json.loads(destination.read_text()), {
            "audioMode": "narration",
            "scenes": [
                {"id": "intro", "narration": {"text": self.text, "audioFile": "voices/intro.wav"}},
                {"id": "finish", "narration": {"text": "由此得到结论。", "audioFile": "voices/finish.wav"}},
            ],
        })
        self.assertEqual(list(self.output.iterdir()), [destination])
        self.assertEqual(before, {path: path.read_bytes() for path in before})
        self.assertFalse((self.root / "voices").exists())

    def test_exported_view_is_consumed_by_existing_batch_builder(self):
        self.export()
        reference = builder.DEFAULT_PROFILE.parent / "reference-doubao.m4a"
        before = reference.read_bytes()
        requests, metadata, _ = builder.build_requests(
            self.output,
            [{"referenceId": "doubao", "url": "https://voice-cdn.acme.net/reference-doubao.m4a"}],
        )
        self.assertEqual([item["sceneId"] for item in requests["requests"]], ["intro", "finish"])
        self.assertTrue(all("duration" not in item["request"] for item in requests["requests"]))
        self.assertTrue(metadata["localOnly"])
        self.assertFalse(metadata["generationTested"])
        for record in metadata["scenes"]:
            self.assertEqual(record["voiceId"], "bundled-doubao-voice")
            self.assertEqual(record["references"], [{
                "referenceId": "doubao",
                "sha256": "da94666273173edc268af156a83979ffb9032bfd701fdeeb8f730dc29adc4be5",
            }])
        self.assertEqual(reference.read_bytes(), before)
        self.assertEqual(hashlib.sha256(before).hexdigest(), metadata["scenes"][0]["references"][0]["sha256"])

    def test_audio_mode_and_absent_narration_fail_before_writing(self):
        for mode in [None, "silent", "sound", "music"]:
            with self.subTest(mode=mode):
                self.plan["audioMode"] = mode
                self.save()
                with self.assertRaisesRegex(exporter.ExportError, "INVALID_AUDIO_MODE"):
                    self.export()
                self.assertFalse(self.output.exists())
        self.plan["audioMode"] = "narration"
        for audio in [[], [{"id": "music", "role": "music"}]]:
            with self.subTest(audio=audio):
                self.plan["audio"] = audio
                self.save()
                with self.assertRaisesRegex(exporter.ExportError, "NO_NARRATION"):
                    self.export()
                self.assertFalse(self.output.exists())

    def test_duplicate_ids_including_non_narration_are_rejected(self):
        for duplicate in [dict(self.plan["audio"][0]), {"id": "intro", "role": "sfx"}]:
            with self.subTest(role=duplicate["role"]):
                bad = {**self.plan, "audio": [*self.plan["audio"], duplicate]}
                with self.assertRaisesRegex(exporter.ExportError, "DUPLICATE_AUDIO_ID"):
                    exporter.voice_view(bad)

    def test_empty_text_and_invalid_paths_are_rejected_without_echoing_text(self):
        for text in [None, "", " \n\t", 1]:
            with self.subTest(text=text):
                self.plan["audio"][0]["text"] = text
                with self.assertRaisesRegex(exporter.ExportError, "MISSING_NARRATION_TEXT"):
                    exporter.voice_view(self.plan)
        self.plan["audio"][0]["text"] = self.text
        for path in [None, "", " ", "../private.wav", "/tmp/private.wav", "https://voice-cdn.acme.net/a.wav", "a\\b.wav"]:
            with self.subTest(path=path):
                self.plan["audio"][0]["file"] = path
                with self.assertRaisesRegex(exporter.ExportError, "INVALID_AUDIO_FILE") as error:
                    exporter.voice_view(self.plan)
                self.assertNotIn(self.text, str(error.exception))

    def test_malformed_json_and_audio_entries_do_not_create_output(self):
        for value in [None, [], {}, {"audioMode": "narration", "audio": None},
                      {"audioMode": "narration", "audio": [None]},
                      {"audioMode": "narration", "audio": [{"id": "bad/id", "role": "narration"}]}]:
            with self.subTest(value=value), self.assertRaises(exporter.ExportError):
                exporter.voice_view(value)
        self.source.write_text("broken JSON", encoding="utf-8")
        with self.assertRaisesRegex(exporter.ExportError, "INVALID_JSON"):
            self.export()
        self.assertFalse(self.output.exists())

    def test_existing_view_is_not_overwritten_after_source_changes(self):
        destination, _ = self.export()
        before = destination.read_bytes()
        self.plan["audio"][0]["text"] = "修改过的旁白正文。"
        self.save()
        with self.assertRaisesRegex(exporter.ExportError, "OUTPUT_EXISTS"):
            self.export()
        self.assertEqual(destination.read_bytes(), before)

    def test_output_cannot_replace_source_even_with_nonstandard_source_name(self):
        source = self.root / "video-plan.json"
        source.write_bytes(self.source.read_bytes())
        before = source.read_bytes()
        with self.assertRaisesRegex(exporter.ExportError, "PROTECTED_INPUT"):
            exporter.export_voice_plan(source, self.root)
        self.assertEqual(source.read_bytes(), before)

    def test_symlink_and_hardlink_to_registry_cannot_be_overwritten(self):
        for registry in self.registries:
            for mode in ("symlink", "hardlink"):
                with self.subTest(registry=registry.name, mode=mode):
                    directory = self.root / f"{registry.stem}-{mode}"
                    directory.mkdir()
                    target = directory / "video-plan.json"
                    if mode == "symlink":
                        target.symlink_to(registry)
                    else:
                        os.link(registry, target)
                    before = registry.read_bytes()
                    with self.assertRaises(exporter.ExportError):
                        exporter.export_voice_plan(self.source, directory)
                    self.assertEqual(registry.read_bytes(), before)

    def test_cli_produces_only_view_and_reports_no_audio_generation(self):
        result = subprocess.run([
            sys.executable, "-B", str(SCRIPTS / "export_voice_plan.py"), str(self.source),
            "--output-directory", str(self.output),
        ], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("generated_audio=false", result.stdout)
        self.assertNotIn(self.text, result.stdout + result.stderr)
        self.assertEqual(len(list(self.output.iterdir())), 1)

    def test_cli_validation_failure_is_nonzero_and_does_not_create_output(self):
        self.plan["audio"][0]["text"] = ""
        self.save()
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            status = exporter.main([str(self.source), "--output-directory", str(self.output)])
        self.assertEqual(status, 2)
        self.assertIn("MISSING_NARRATION_TEXT", stderr.getvalue())
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
