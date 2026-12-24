"""Offline tests using the unchanged bundled reference and isolated bundle copies."""
from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


SPEC = importlib.util.spec_from_file_location("build_voice_request", Path(__file__).resolve().parents[1] / "build_voice_request.py")
builder = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(builder)
BUNDLED_PROFILE = builder.DEFAULT_PROFILE
BUNDLED_REFERENCE = BUNDLED_PROFILE.parent / "reference-doubao.m4a"
ORIGINAL_SHA256 = "da94666273173edc268af156a83979ffb9032bfd701fdeeb8f730dc29adc4be5"


class VoiceRequestTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="voice-request-test-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.project = self.root / "project"
        self.profile_dir = self.root / "bundle" / "assets" / "voice-profiles" / "default"
        self.project.mkdir()
        self.profile_dir.mkdir(parents=True)
        self.profile_path = self.profile_dir / "profile.json"
        self.profile = json.loads(BUNDLED_PROFILE.read_text(encoding="utf-8"))
        self.reference = self.profile_dir / "reference-doubao.m4a"
        shutil.copyfile(BUNDLED_REFERENCE, self.reference)
        patcher = mock.patch.object(builder, "DEFAULT_PROFILE", self.profile_path)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.plan = {
            "audioMode": "narration",
            "video": {"fps": 24, "width": 1920, "height": 1080},
            "scenes": [{"id": "intro", "timing": {"leadSec": 0.5, "tailSec": 1}, "narration": {"text": "先看输入。\r\n再看变化。", "audioFile": "audio/intro.wav"}}],
        }
        self.save_profile()
        self.save_plan()
        self.registry_path = self.project / "audio-registry.json"
        self.registry_path.write_text('{"schemaVersion":1,"scenes":{}}', encoding="utf-8")

    def save_profile(self):
        self.profile_path.write_text(json.dumps(self.profile, ensure_ascii=False), encoding="utf-8")

    def save_plan(self):
        (self.project / "video-plan.json").write_text(json.dumps(self.plan, ensure_ascii=False), encoding="utf-8")

    def binding(self, ref_id="doubao", signature="first"):
        return {"referenceId": ref_id, "url": f"https://voice-cdn.acme.net/{ref_id}.m4a?signature={signature}"}

    def build(self, bindings=None, duration=None):
        return builder.build_request(self.project, "intro", bindings if bindings is not None else [self.binding()], duration, profile_path=self.profile_path)

    def test_duration_is_omitted_and_body_is_json_quoted(self):
        request, meta, _ = self.build()
        self.assertEqual(set(request), {"prompt", "audio_reference_url_list"})
        text = "先看输入。\n再看变化。"
        self.assertTrue(request["prompt"].endswith(json.dumps(text, ensure_ascii=False)))
        self.assertEqual(request["prompt"].count("@音频1"), 1)
        self.assertNotIn("@音频2", request["prompt"])
        self.assertEqual(meta["normalizedTextSha256"], hashlib.sha256(text.encode()).hexdigest())
        self.assertFalse(meta["durationProvided"])
        self.assertEqual(meta["tool"]["runtimeScope"], "unverified")
        self.assertFalse(meta["generationTested"])
        self.assertFalse(meta["remoteReferenceBytesVerified"])
        self.assertNotIn("https://", json.dumps(meta))

    def test_duration_is_only_an_explicit_positive_integer(self):
        request, meta, _ = self.build(duration=20)
        self.assertEqual(set(request), {"prompt", "audio_reference_url_list", "duration"})
        self.assertEqual(request["duration"], 20)
        self.assertNotEqual(meta["requestFingerprint"], self.build()[1]["requestFingerprint"])
        for value in [0, -1, 1.5, True, "20"]:
            with self.subTest(value=value), self.assertRaisesRegex(builder.RequestError, "INVALID_AUDIO_DURATION"):
                self.build(duration=value)

    def test_single_request_is_pinned_to_one_bundled_reference(self):
        request, meta, protected = self.build()
        self.assertEqual(request["audio_reference_url_list"], [self.binding()["url"]])
        self.assertEqual(meta["voiceId"], "bundled-doubao-voice")
        self.assertEqual(meta["references"], [{"referenceId": "doubao", "sha256": ORIGINAL_SHA256}])
        self.assertIn(self.reference.resolve(), protected)

    def test_rotating_signed_urls_does_not_change_the_request_fingerprint(self):
        first, first_meta, _ = self.build([self.binding(signature="secret-one")])
        second, second_meta, _ = self.build([self.binding(signature="secret-two")])
        self.assertNotEqual(first["audio_reference_url_list"], second["audio_reference_url_list"])
        self.assertEqual(first_meta, second_meta)

    def test_changed_text_or_effective_instruction_changes_fingerprint(self):
        original = self.build()[1]["requestFingerprint"]
        self.plan["scenes"][0]["narration"]["text"] = "这里是不同的正文。"
        self.save_plan()
        text_changed = self.build()[1]["requestFingerprint"]
        self.assertNotEqual(original, text_changed)
        with mock.patch.object(builder, "PROMPT_INSTRUCTIONS", builder.PROMPT_INSTRUCTIONS + "\n保持平稳。"):
            instruction_changed = self.build()[1]["requestFingerprint"]
        self.assertNotEqual(text_changed, instruction_changed)

    def test_alternate_profile_path_is_rejected_even_with_identical_contents(self):
        copied_profile = self.root / "other-profile.json"
        shutil.copyfile(self.profile_path, copied_profile)
        for prepare in [
            lambda: builder.build_request(self.project, "intro", [self.binding()], profile_path=copied_profile),
            lambda: builder.build_requests(self.project, [self.binding()], profile_path=copied_profile),
        ]:
            with self.assertRaisesRegex(builder.RequestError, "FIXED_PROFILE_REQUIRED"):
                prepare()

    def test_changed_profile_voice_or_backup_selection_is_rejected(self):
        for field, value in [("id", "another-voice"), ("preferredReferenceIds", ["alternate"]),
                             ("backupReferenceIds", ["alternate"])]:
            with self.subTest(field=field):
                previous = self.profile[field]
                self.profile[field] = value
                self.save_profile()
                with self.assertRaisesRegex(builder.RequestError, "FIXED_VOICE_REQUIRED"):
                    self.build()
                self.profile[field] = previous

    def test_text_normalization_matches_nfc_and_crlf_policy(self):
        self.plan["scenes"][0]["narration"]["text"] = "Cafe\u0301\r\n第二句"
        self.save_plan()
        first = self.build()
        self.plan["scenes"][0]["narration"]["text"] = "Café\n第二句"
        self.save_plan()
        second = self.build()
        self.assertEqual(first[:2], second[:2])

    def test_wrong_unknown_duplicate_and_too_many_reference_ids_are_rejected(self):
        for bindings in [[], [self.binding("alternate")], [self.binding(), self.binding()],
                         [self.binding(), self.binding("alternate")], [self.binding()] * 3,
                         [{**self.binding(), "voiceId": "alternate"}]]:
            for prepare in [lambda: self.build(bindings), lambda: builder.build_requests(self.project, bindings)]:
                with self.subTest(bindings=bindings), self.assertRaises(builder.RequestError):
                    prepare()

    def test_extra_registered_reference_is_rejected_even_if_not_selected(self):
        self.profile["references"].append(dict(self.profile["references"][0], id="alternate"))
        self.save_profile()
        with self.assertRaisesRegex(builder.RequestError, "FIXED_REFERENCE_REQUIRED"):
            self.build()

    def test_empty_local_placeholder_and_userinfo_urls_are_rejected_without_echoing_them(self):
        urls = ["", "  ", "/Users/private/reference.wav", "file:///private/ref.wav", "reference.wav", "https://...", "https://example.com/reference.wav", "https://voice-cdn.acme.net/{AUDIO_URL}.wav", "https://secret-user:secret-password@voice-cdn.acme.net/audio.wav?token=secret-token", "http://127.0.0.1/audio.wav", "http://0.0.0.0/audio.wav", "http://[::1]/audio.wav"]
        for url in urls:
            with self.subTest(kind=url.split(":", 1)[0]), self.assertRaises(builder.RequestError) as raised:
                self.build([{"referenceId": "doubao", "url": url}])
            self.assertNotIn("secret-password", str(raised.exception))
            self.assertNotIn("secret-token", str(raised.exception))

    def test_optional_binding_hash_and_actual_profile_hash_are_checked(self):
        good = self.binding()
        good["sha256"] = self.profile["references"][0]["sha256"]
        self.build([good])
        bad = {**good, "sha256": "0" * 64}
        with self.assertRaisesRegex(builder.RequestError, "BINDING_HASH_MISMATCH"):
            self.build([bad])
        self.reference.write_bytes(b"changed without updating the profile")
        with self.assertRaisesRegex(builder.RequestError, "REFERENCE_HASH_MISMATCH"):
            self.build()

    def test_alternate_reference_identity_file_or_digest_is_rejected(self):
        reference = self.profile["references"][0]
        for field, value in [("id", "alternate"), ("file", "another.m4a"),
                             ("file", "../outside.m4a"), ("sha256", "0" * 64)]:
            with self.subTest(field=field, value=value):
                previous = reference[field]
                reference[field] = value
                self.save_profile()
                with self.assertRaisesRegex(builder.RequestError, "FIXED_REFERENCE_REQUIRED"):
                    self.build()
                reference[field] = previous

    def test_replacing_audio_and_its_profile_digest_cannot_change_the_voice(self):
        replacement = b"a different voice recording"
        self.reference.write_bytes(replacement)
        self.profile["references"][0]["sha256"] = hashlib.sha256(replacement).hexdigest()
        self.save_profile()
        with self.assertRaisesRegex(builder.RequestError, "FIXED_REFERENCE_REQUIRED"):
            self.build()

    def test_reference_symlink_cannot_escape_the_profile_directory(self):
        outside = self.root / "outside.m4a"
        shutil.copyfile(self.reference, outside)
        self.reference.unlink()
        self.reference.symlink_to(outside)
        with self.assertRaisesRegex(builder.RequestError, "INVALID_REFERENCE_FILE"):
            self.build()

    def test_audio_markers_in_body_report_ambiguity_without_rewriting_text(self):
        self.plan["scenes"][0]["narration"]["text"] = "正文中有@音频1，请保留。"
        self.save_plan()
        before = (self.project / "video-plan.json").read_bytes()
        with self.assertRaisesRegex(builder.RequestError, "AMBIGUOUS_REFERENCE"):
            self.build()
        self.assertEqual((self.project / "video-plan.json").read_bytes(), before)

    def test_unknown_duplicate_scene_and_empty_narration_fail(self):
        with self.assertRaisesRegex(builder.RequestError, "INVALID_SCENE"):
            builder.build_request(self.project, "a" * 65, [self.binding()], profile_path=self.profile_path)
        with self.assertRaisesRegex(builder.RequestError, "INVALID_SCENE"):
            builder.build_request(self.project, "missing", [self.binding()], profile_path=self.profile_path)
        self.plan["scenes"].append(dict(self.plan["scenes"][0]))
        self.save_plan()
        with self.assertRaisesRegex(builder.RequestError, "INVALID_SCENE"):
            self.build()
        self.plan["scenes"] = [self.plan["scenes"][0]]
        self.plan["scenes"][0]["narration"] = None
        self.save_plan()
        with self.assertRaisesRegex(builder.RequestError, "MISSING_NARRATION_TEXT"):
            self.build()

    def test_silent_music_or_missing_audio_mode_cannot_prepare_stale_narration(self):
        for mode in ["silent", "music", None]:
            with self.subTest(mode=mode):
                if mode is None:
                    self.plan.pop("audioMode", None)
                else:
                    self.plan["audioMode"] = mode
                self.save_plan()
                with self.assertRaisesRegex(builder.RequestError, "INVALID_AUDIO_MODE"):
                    self.build()

    def test_cli_writes_only_request_and_url_free_sidecar_without_registering_audio(self):
        bindings = self.root / "bindings.json"
        bindings.write_text(json.dumps([self.binding(signature="private-signed-token")]), encoding="utf-8")
        output = self.root / "requests" / "intro.json"
        inputs = [self.project / "video-plan.json", self.registry_path, self.profile_path, bindings, self.reference]
        before = {file: file.read_bytes() for file in inputs}
        stdout, stderr = io.StringIO(), io.StringIO()
        with mock.patch.object(builder, "DEFAULT_PROFILE", self.profile_path), contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            status = builder.main(["--project", str(self.project), "--scene", "intro", "--bindings", str(bindings), "--out", str(output), "--audio-duration", "20"])
        self.assertEqual(status, 0, stderr.getvalue())
        self.assertEqual(json.loads(output.read_text())["duration"], 20)
        metadata = Path(str(output) + ".outmeta.json").read_text()
        self.assertNotIn("private-signed-token", metadata + stdout.getvalue() + stderr.getvalue())
        self.assertNotIn("https://", metadata)
        self.assertTrue(json.loads(metadata)["localOnly"])
        self.assertEqual(before, {file: file.read_bytes() for file in inputs})

    def test_cli_inline_bindings_and_sensitive_error_output(self):
        output = self.root / "request.json"
        with mock.patch.object(builder, "DEFAULT_PROFILE", self.profile_path), contextlib.redirect_stdout(io.StringIO()):
            status = builder.main(["--project", str(self.project), "--scene", "intro", "--bindings", json.dumps([self.binding()]), "--out", str(output)])
        self.assertEqual(status, 0)
        self.assertNotIn("duration", json.loads(output.read_text()))
        invalid = [{"referenceId": "doubao", "url": "https://name:secret-password@voice-cdn.acme.net/a.m4a?token=private-token"}]
        stderr = io.StringIO()
        with mock.patch.object(builder, "DEFAULT_PROFILE", self.profile_path), contextlib.redirect_stderr(stderr):
            status = builder.main(["--project", str(self.project), "--scene", "intro", "--bindings", json.dumps(invalid), "--out", str(self.root / "invalid.json")])
        self.assertEqual(status, 2)
        self.assertNotIn("secret-password", stderr.getvalue())
        self.assertNotIn("private-token", stderr.getvalue())
        self.assertFalse((self.root / "invalid.json").exists())

    def test_cli_rejects_profile_override_for_every_selector(self):
        self.narrated_pair()
        for selector in [["--scene", "intro"], ["--all"], ["--scenes", "outro,intro"]]:
            with self.subTest(selector=selector):
                output = self.root / "custom.request.json"
                result = subprocess.run([
                    sys.executable, "-B", str(Path(builder.__file__)),
                    "--project", str(self.project), *selector,
                    "--profile", str(self.profile_path),
                    "--bindings", json.dumps([self.binding()]), "--out", str(output),
                ], capture_output=True, text=True)
                self.assertEqual(result.returncode, 2)
                self.assertIn("unrecognized arguments: --profile", result.stderr)
                self.assertFalse(output.exists())
                self.assertFalse(Path(str(output) + ".outmeta.json").exists())

    def test_real_bundle_cli_pins_single_and_batch_requests_and_preserves_original(self):
        # Subprocesses use the actual installed-relative paths, without mocks.
        self.narrated_pair()
        before = {path: path.read_bytes() for path in [BUNDLED_PROFILE, BUNDLED_REFERENCE]}
        self.assertEqual(hashlib.sha256(before[BUNDLED_REFERENCE]).hexdigest(), ORIGINAL_SHA256)
        for selector, ids in [(["--scene", "intro"], ["intro"]),
                              (["--all"], ["intro", "outro"]),
                              (["--scenes", "outro,intro"], ["outro", "intro"])]:
            with self.subTest(selector=selector):
                output = self.root / "actual-bundle.request.json"
                result = subprocess.run([
                    sys.executable, "-B", str(Path(builder.__file__)),
                    "--project", str(self.project), *selector,
                    "--bindings", json.dumps([self.binding()]), "--out", str(output),
                ], capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                artifact = json.loads(output.read_text())
                metadata = json.loads(Path(str(output) + ".outmeta.json").read_text())
                requests = [artifact] if selector[0] == "--scene" else [item["request"] for item in artifact["requests"]]
                records = [metadata] if selector[0] == "--scene" else metadata["scenes"]
                self.assertEqual([record["sceneId"] for record in records], ids)
                for request, record in zip(requests, records):
                    self.assertEqual(request["audio_reference_url_list"], [self.binding()["url"]])
                    self.assertNotIn("duration", request)
                    self.assertEqual(record["voiceId"], "bundled-doubao-voice")
                    self.assertEqual(record["references"], [{"referenceId": "doubao", "sha256": ORIGINAL_SHA256}])
                    self.assertFalse(record["generationTested"])
                    self.assertFalse(record["remoteReferenceBytesVerified"])
                self.assertIn("generated_audio=false", result.stdout)
        self.assertEqual(before, {path: path.read_bytes() for path in before})

    def test_request_destination_cannot_overwrite_the_project_registry(self):
        before = self.registry_path.read_bytes()
        with mock.patch.object(builder, "DEFAULT_PROFILE", self.profile_path), contextlib.redirect_stderr(io.StringIO()):
            status = builder.main(["--project", str(self.project), "--scene", "intro", "--bindings", json.dumps([self.binding()]), "--out", str(self.registry_path)])
        self.assertEqual(status, 2)
        self.assertEqual(self.registry_path.read_bytes(), before)

    def test_output_and_sidecar_cannot_replace_fixed_voice_inputs_through_links(self):
        for source in [self.reference, self.profile_path, self.registry_path, self.project / "video-plan.json"]:
            for link_kind, sidecar in [("direct", False), ("symlink", False), ("symlink", True),
                                       ("hardlink", False), ("hardlink", True)]:
                with self.subTest(source=source.name, link_kind=link_kind, sidecar=sidecar):
                    output = self.root / f"protected-{source.name}-{link_kind}-{sidecar}.json"
                    target = Path(str(output) + ".outmeta.json") if sidecar else output
                    if link_kind == "direct":
                        output = source
                    elif link_kind == "symlink":
                        target.symlink_to(source)
                    else:
                        os.link(source, target)
                    before = source.read_bytes()
                    stderr = io.StringIO()
                    with contextlib.redirect_stderr(stderr):
                        status = builder.main(["--project", str(self.project), "--scene", "intro",
                                               "--bindings", json.dumps([self.binding()]), "--out", str(output)])
                    self.assertEqual(status, 2)
                    self.assertIn("PROTECTED_INPUT", stderr.getvalue())
                    self.assertEqual(source.read_bytes(), before)
                    if sidecar:
                        self.assertFalse(output.exists())

    def narrated_pair(self):
        self.plan["scenes"].extend([
            {"id": "silent", "narration": None},
            {"id": "outro", "narration": {"text": "最后回看完整过程。"}},
        ])
        self.save_plan()

    def test_batch_matches_individual_requests_and_omits_silent_scenes(self):
        self.narrated_pair()
        manifest, metadata, _ = builder.build_requests(self.project, [self.binding()], profile_path=self.profile_path)
        self.assertEqual([item["sceneId"] for item in manifest["requests"]], ["intro", "outro"])
        for item, record in zip(manifest["requests"], metadata["scenes"]):
            single, single_meta, _ = builder.build_request(self.project, item["sceneId"], [self.binding()], profile_path=self.profile_path)
            self.assertEqual(item["request"], single)
            self.assertEqual(record, single_meta)
            self.assertNotIn("duration", item["request"])
        self.assertNotIn("https://", json.dumps(metadata))

    def test_batch_hashes_fixed_reference_once_and_rechecks_next_invocation(self):
        self.narrated_pair()
        with mock.patch.object(builder, "file_digest", wraps=builder.file_digest) as hashes, mock.patch.object(builder, "read_json", wraps=builder.read_json) as reads:
            builder.build_requests(self.project, [self.binding()], profile_path=self.profile_path)
        self.assertEqual(hashes.call_count, 1)
        self.assertEqual(reads.call_count, 2)
        self.reference.write_bytes(b"changed between invocations")
        with self.assertRaisesRegex(builder.RequestError, "REFERENCE_HASH_MISMATCH"):
            builder.build_requests(self.project, [self.binding()], profile_path=self.profile_path)

    def test_batch_subset_uses_only_explicit_scenes_and_rejects_bad_selections(self):
        self.narrated_pair()
        manifest, _, _ = builder.build_requests(self.project, [self.binding()], ["outro"], profile_path=self.profile_path)
        self.assertEqual([item["sceneId"] for item in manifest["requests"]], ["outro"])
        for ids in [[], ["intro", "intro"], ["missing"], ["silent"], ["bad/id"]]:
            with self.subTest(ids=ids), self.assertRaises(builder.RequestError):
                builder.build_requests(self.project, [self.binding()], ids, profile_path=self.profile_path)

    def test_batch_cli_preflights_all_scenes_before_writing(self):
        self.narrated_pair()
        self.plan["scenes"][-1]["narration"]["text"] = "歧义@音频1"
        self.save_plan()
        output = self.root / "batch.json"
        output.write_text("previous request artifact")
        with mock.patch.object(builder, "DEFAULT_PROFILE", self.profile_path), contextlib.redirect_stderr(io.StringIO()):
            status = builder.main(["--project", str(self.project), "--all", "--bindings", json.dumps([self.binding()]), "--out", str(output)])
        self.assertEqual(status, 2)
        self.assertEqual(output.read_text(), "previous request artifact")
        self.assertFalse(Path(str(output) + ".outmeta.json").exists())

    def test_batch_cli_and_explicit_subset_write_local_manifests(self):
        self.narrated_pair()
        for selector, ids in [(["--all"], ["intro", "outro"]), (["--scenes", "outro,intro"], ["outro", "intro"])]:
            output = self.root / "batch.json"
            stdout = io.StringIO()
            registry_before = self.registry_path.read_bytes()
            with mock.patch.object(builder, "DEFAULT_PROFILE", self.profile_path), contextlib.redirect_stdout(stdout):
                status = builder.main(["--project", str(self.project), *selector, "--bindings", json.dumps([self.binding(signature="private-batch-token")]), "--out", str(output)])
            self.assertEqual(status, 0)
            manifest = json.loads(output.read_text())
            self.assertEqual([item["sceneId"] for item in manifest["requests"]], ids)
            self.assertTrue(all(set(item["request"]) == {"prompt", "audio_reference_url_list"} for item in manifest["requests"]))
            self.assertNotIn("private-batch-token", stdout.getvalue() + Path(str(output) + ".outmeta.json").read_text())
            self.assertEqual(self.registry_path.read_bytes(), registry_before)

    def test_batch_duration_and_protected_output_are_rejected(self):
        self.narrated_pair()
        for extra in [["--audio-duration", "20"], []]:
            before = self.registry_path.read_bytes()
            with mock.patch.object(builder, "DEFAULT_PROFILE", self.profile_path), contextlib.redirect_stderr(io.StringIO()):
                status = builder.main(["--project", str(self.project), "--all", "--bindings", json.dumps([self.binding()]), "--out", str(self.registry_path), *extra])
            self.assertEqual(status, 2)
            self.assertEqual(self.registry_path.read_bytes(), before)

    def test_batch_does_not_prepare_silent_or_music_tasks(self):
        for mode in ["silent", "music"]:
            self.plan["audioMode"] = mode
            self.save_plan()
            with self.assertRaisesRegex(builder.RequestError, "INVALID_AUDIO_MODE"):
                builder.build_requests(self.project, [self.binding()], profile_path=self.profile_path)


if __name__ == "__main__":
    unittest.main()
