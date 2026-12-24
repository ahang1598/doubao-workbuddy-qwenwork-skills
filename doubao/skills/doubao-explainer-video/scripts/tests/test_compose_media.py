"""Offline fixture tests; real FFmpeg tests run only when tools are available."""

import copy
import json
import math
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import types
import unittest
from unittest.mock import patch
import wave
import zlib


SCRIPT = Path(__file__).resolve().parents[1] / "compose_media.py"
media = types.ModuleType("compose_media_test")
media.__file__ = str(SCRIPT)
exec(compile(SCRIPT.read_text(), str(SCRIPT), "exec"), media.__dict__)


def png(file, width=64, height=36, color=(230, 20, 20)):
    def chunk(name, payload):
        return struct.pack(">I", len(payload)) + name + payload + struct.pack(">I", zlib.crc32(name + payload) & 0xffffffff)
    raw = b"".join(b"\x00" + bytes(color) * width for _ in range(height))
    data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    Path(file).write_bytes(data + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def wav(file, duration=0.6, frequency=440, rate=48000):
    frames = round(duration * rate)
    with wave.open(str(file), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        handle.writeframes(b"".join(struct.pack("<h", int(5000 * math.sin(i * frequency * 2 * math.pi / rate))) for i in range(frames)))


def available_tools():
    return all(shutil.which(os.environ.get(name.upper() + "_PATH", name)) for name in ("ffmpeg", "ffprobe"))


class CompositionTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="compose-media-test-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        for name, color in (("red", (230, 20, 20)), ("blue", (20, 20, 230))):
            (self.root / name).mkdir()
            for i in range(12):
                png(self.root / name / f"frame-{i:06d}.png", color=color)
        png(self.root / "overlay.png", width=16, height=16, color=(20, 230, 20))
        wav(self.root / "voice.wav")
        self.file = self.root / "composition.json"
        self.requirements(audio="silent", captions=False, reason="Explicitly silent codec fixture.")
        self.plan = {
            "schemaVersion": 1, "video": {"width": 64, "height": 36, "fps": 24}, "audioMode": "silent",
            "renderProfile": {"mode": "preview"},
            "segments": [{"id": name, "frames": 12, "layers": [{"type": "sequence", "pattern": name + "/frame-%06d.png", "width": 64, "height": 36}]} for name in ("red", "blue")],
            "audio": [],
            "subtitles": {"enabled": False, "reason": "Audio/pixel fixtures explicitly exclude captions; separate tests cover captions."},
        }
        self.save()

    def save(self):
        self.file.write_text(json.dumps(self.plan), encoding="utf-8")

    def requirements(self, **overrides):
        (self.root / "delivery-requirements.json").write_text(json.dumps({
            "schemaVersion": 1, "purpose": "explanation", **overrides
        }), encoding="utf-8")

    def narration(self):
        self.requirements(captions=False, reason="Audio fixture explicitly excludes captions; separate test covers captions.")
        self.plan["audioMode"] = "narration"
        self.plan["audio"] = [{"id": "voice", "role": "narration", "file": "voice.wav", "startFrame": 6, "text": "Synthetic test tone, not speech."}]
        self.save()
        return media.load_plan(self.file)

    def caption_fixture(self):
        (self.root / "public/fonts").mkdir(parents=True)
        shutil.copy2(SCRIPT.parents[1] / "assets/remotion-template/public/fonts/NotoSansSC-Regular.otf",
                     self.root / "public/fonts/NotoSansSC-Regular.otf")
        png(self.root / "caption-bg.png", 640, 360, (0, 0, 0))
        self.plan["video"].update(width=640, height=360)
        self.plan["segments"] = [{"id": "captions", "frames": 24, "layers": [
            {"type": "image", "file": "caption-bg.png", "width": 640, "height": 360}]}]
        self.plan.pop("subtitles")

    def independent_captions(self):
        self.caption_fixture()
        self.requirements(purpose="showcase", audio="music", captions=True)
        self.plan["audioMode"] = "sound"
        self.plan["audio"] = [{"id": "bed", "role": "music", "file": "voice.wav", "startFrame": 6}]
        self.plan["subtitles"] = {"events": [
            {"text": "独立字幕", "startSec": .125, "endSec": .5, "timingSource": "authored"},
            {"text": "结束字幕", "startSec": .625, "endSec": .875, "timingSource": "authored"},
        ]}
        self.save()
        return media.load_plan(self.file)

    def test_independent_captions_use_video_clock_without_music_offset(self):
        prepared = self.independent_captions()
        self.assertTrue(prepared["subtitles"]["enabled"])
        self.assertEqual([(c["startSec"], c["endSec"]) for c in prepared["captionEvents"]],
                         [(.125, .5), (.625, .875)])
        self.assertEqual(prepared["audio"][0]["startFrame"], 6)
        self.assertEqual(media.check_delivery_plan(prepared)["narrationTracks"], 0)
        self.assertIn("subtitles=filename=captions.ass", str(media.render(prepared, dry_run=True)["commands"]))
        self.plan["subtitles"]["enabled"] = False
        self.save()
        with self.assertRaisesRegex(media.ComposeError, "DELIVERY_CAPTIONS_REQUIRED"):
            media.render(media.load_plan(self.file), dry_run=True)

    def test_silent_independent_captions_and_invalid_intervals(self):
        self.independent_captions()
        self.requirements(audio="silent", captions=True, reason="User requested silent subtitles.")
        self.plan["audioMode"] = "silent"
        self.plan["audio"] = []
        self.save()
        self.assertEqual(media.check_delivery_plan(media.load_plan(self.file))["captionEvents"], 2)
        original = copy.deepcopy(self.plan["subtitles"]["events"])
        for events in [[], [{"text": 42}], [original[1], original[0]],
                       [{**original[0], "endSec": 1.1}],
                       [original[0], {**original[1], "startSec": .4}]]:
            with self.subTest(events=events):
                self.plan["subtitles"]["events"] = events
                self.save()
                with self.assertRaises(media.ComposeError):
                    media.load_plan(self.file)

    def test_narration_caption_offset_is_applied_once_and_cannot_be_overridden(self):
        self.narration()
        self.caption_fixture()
        self.requirements()
        self.plan["audio"][0].update(text="观察。比较。", captions=[
            {"text": "观察。", "startSec": .1, "endSec": .25, "timingSource": "timestamps"},
            {"text": "比较。", "startSec": .3, "endSec": .6, "timingSource": "timestamps"},
        ])
        self.save()
        prepared = media.load_plan(self.file)
        self.assertEqual([(round(c["startSec"], 8), round(c["endSec"], 8))
                          for c in prepared["captionEvents"]], [(.35, .5), (.55, .85)])
        self.plan["subtitles"] = {"events": [
            {"text": "替换文本", "startSec": 0, "endSec": 1, "timingSource": "authored"}]}
        self.save()
        with self.assertRaisesRegex(media.ComposeError, "CAPTION_SOURCE_CONFLICT"):
            media.load_plan(self.file)

    @unittest.skipUnless(available_tools(), "FFmpeg and ffprobe are not available")
    def test_real_music_and_independent_captions_burn_at_authored_times(self):
        prepared = self.independent_captions()
        result = media.render(prepared, "out/music-captions.mp4")
        self.assertEqual(result["actual"]["audioStreams"], 1)
        self.assertEqual(result["deliveryChecks"]["narrationTracks"], 0)
        self.assertEqual(result["deliveryChecks"]["captionEvents"], 2)
        decoded = subprocess.run([media.tool("ffmpeg"), "-v", "error", "-i",
                                  str(self.root / "out/music-captions.mp4"), "-an",
                                  "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"],
                                 capture_output=True, check=True).stdout
        frame_bytes = 640 * 360 * 3
        sums = [sum(decoded[i * frame_bytes + 280 * 640 * 3:(i + 1) * frame_bytes])
                for i in (0, 4, 13, 17, 23)]
        self.assertLess(max(sums[i] for i in (0, 2, 4)), 1000)
        self.assertGreater(min(sums[i] for i in (1, 3)), 10000)

    @unittest.skipUnless(available_tools(), "FFmpeg and ffprobe are not available")
    def test_real_120fps_captions_preserve_exact_frames_and_audio_clock(self):
        self.independent_captions()
        self.plan["video"]["fps"] = 120
        self.plan["segments"][0]["frames"] = 120
        self.plan["subtitles"]["events"] = [
            {"text": "逐帧边界", "startSec": 1 / 120, "endSec": 13 / 120, "timingSource": "authored"}]
        self.save()
        prepared = media.load_plan(self.file)
        result = media.render(prepared, "out/120fps.mp4")
        self.assertEqual(result["actual"]["fps"], 120)
        self.assertEqual(result["actual"]["frames"], 120)
        self.assertAlmostEqual(result["actual"]["durationSec"], 1, delta=.025)
        self.assertEqual(result["actual"]["audioStreams"], 1)
        video = subprocess.run([media.tool("ffmpeg"), "-v", "error", "-i",
                                str(self.root / "out/120fps.mp4"), "-an", "-vf",
                                "crop=640:80:0:280,format=gray", "-f", "rawvideo", "pipe:1"],
                               capture_output=True, check=True).stdout
        frame_bytes = 640 * 80
        self.assertEqual(len(video), frame_bytes * 120)
        visible = [frame for frame in range(120)
                   if sum(video[frame * frame_bytes:(frame + 1) * frame_bytes]) > 10000]
        self.assertEqual(visible, list(range(1, 13)))
        audio = subprocess.run([media.tool("ffmpeg"), "-v", "error", "-i",
                                str(self.root / "out/120fps.mp4"), "-vn", "-ar", "48000",
                                "-ac", "1", "-f", "s16le", "pipe:1"],
                               capture_output=True, check=True).stdout
        samples = struct.unpack("<" + "h" * (len(audio) // 2), audio)
        # Six frames at 120 fps remain 50 ms, even though the temporary
        # subtitle clock runs at 100 Hz while rasterizing its overlay.
        self.assertLess(sum(abs(x) for x in samples[:1800]) / 1800, 10)
        self.assertGreater(sum(abs(x) for x in samples[8000:16000]) / 8000, 1000)

    def test_explanation_without_voice_fails_before_any_media_command(self):
        self.requirements()
        prepared = media.load_plan(self.file)
        with patch.object(media, "invoke", side_effect=AssertionError("must not render")):
            with self.assertRaisesRegex(media.ComposeError, "DELIVERY_NARRATION_REQUIRED"):
                media.render(prepared, dry_run=True)
        self.assertFalse(media.profile_receipt(prepared, completed=True)["deliveryReady"])

    def test_missing_task_file_does_not_infer_silent_intent_from_assets(self):
        (self.root / "delivery-requirements.json").unlink()
        prepared = media.load_plan(self.file)
        with self.assertRaisesRegex(media.ComposeError, "DELIVERY_REQUIREMENTS_MISSING"):
            media.render(prepared, dry_run=True)
        result = media.render(prepared, dry_run=True, visual_only=True)
        self.assertFalse(result["deliveryReady"])
        self.assertFalse(result["deliveryChecks"]["passed"])

    def test_missing_captions_and_muted_voice_cannot_pass_explanation(self):
        prepared = self.narration()
        self.requirements()
        with self.assertRaisesRegex(media.ComposeError, "DELIVERY_CAPTIONS_REQUIRED"):
            media.render(prepared, dry_run=True)
        prepared["audio"][0]["volume"] = 0
        with self.assertRaisesRegex(media.ComposeError, "DELIVERY_NARRATION_MUTED"):
            media.render(prepared, dry_run=True)

    def test_internal_visual_render_can_never_inherit_completed_receipt(self):
        prepared = media.load_plan(self.file)
        self.requirements()
        result = media.render(prepared, dry_run=True, visual_only=True)
        self.assertFalse(result["deliveryReady"])
        self.assertEqual(result["artifactRole"], "visual-only")
        self.assertEqual(result["output"], "out/visual-only.mp4")
        with self.assertRaisesRegex(media.ComposeError, "VISUAL_ONLY_OUTPUT_CONFLICT"):
            media.render(prepared, "out/composed.mp4", dry_run=True, visual_only=True)
        self.assertFalse(media.profile_receipt(prepared, completed=True,
                         delivery_checks={"passed": True}, visual_only=True)["deliveryReady"])

    def test_real_png_and_pcm_measurements_and_global_time(self):
        prepared = media.load_plan(self.file)
        self.assertEqual(prepared["frames"], 24)
        self.assertEqual(prepared["segments"][1]["startFrame"], 12)
        self.assertEqual(prepared["durationSec"], 1)
        self.assertEqual(media.png_size(self.root / "overlay.png"), (16, 16))
        self.assertAlmostEqual(media.wav_duration(self.root / "voice.wav"), 0.6)

    def test_default_caption_family_matches_the_bundled_font_metadata(self):
        # libass resolves the internal family name, not the font's filename.
        # A mismatch can silently choose a fallback that draws Chinese as boxes.
        data = (SCRIPT.parents[1] / "assets/remotion-template/public/fonts/NotoSansSC-Regular.otf").read_bytes()
        families = set()
        for i in range(struct.unpack_from(">H", data, 4)[0]):
            tag, _, offset, _ = struct.unpack_from(">4sIII", data, 12 + i * 16)
            if tag != b"name":
                continue
            _, count, strings = struct.unpack_from(">HHH", data, offset)
            for j in range(count):
                platform, _, _, name_id, length, start = struct.unpack_from(">HHHHHH", data, offset + 6 + j * 12)
                if name_id in (1, 16):
                    encoding = "utf-16-be" if platform in (0, 3) else "mac_roman"
                    families.add(data[offset + strings + start:offset + strings + start + length].decode(encoding))
        prepared = media.load_plan(self.file)
        self.assertIn(prepared["subtitles"]["fontFamily"], families)

    def image_plan(self, width=1920, height=1080, file="hd.png", layer_width=None, layer_height=None):
        self.plan["video"].update(width=width, height=height)
        self.plan.pop("renderProfile", None)
        self.plan["segments"] = [{"id": "still", "frames": 1, "layers": [
            {"type": "image", "file": file, "width": layer_width or width, "height": layer_height or height}
        ]}]
        self.save()

    def test_default_final_rejects_small_canvas_but_native_hd_passes(self):
        del self.plan["renderProfile"]
        self.save()
        with self.assertRaisesRegex(media.ComposeError, "FINAL_RESOLUTION_TOO_LOW"):
            media.load_plan(self.file)
        png(self.root / "hd.png", 1920, 1080)
        self.image_plan()
        prepared = media.load_plan(self.file)
        self.assertEqual(prepared["renderProfile"], {"mode": "final"})
        checks = prepared["sourcePixelChecks"]
        self.assertEqual(checks[0]["sourceSize"], {"width": 1920, "height": 1080})
        self.assertFalse(checks[0]["upscaled"])
        self.assertEqual(checks[0]["resampling"], "lanczos")
        self.assertFalse(media.render(prepared, dry_run=True)["deliveryReady"])

    def test_low_resolution_png_sequence_cannot_be_laundered_into_hd(self):
        self.plan.pop("renderProfile")
        self.plan["video"].update(width=1920, height=1080)
        for segment in self.plan["segments"]:
            segment["layers"][0].update(width=1920, height=1080)
        self.save()
        with self.assertRaisesRegex(media.ComposeError, "UPSCALE_REQUIRES_SOURCE_RENDER"):
            media.load_plan(self.file)

    def test_enlarging_either_axis_is_rejected_and_small_overlays_are_allowed(self):
        for width, height in ((1920, 540), (960, 1080)):
            with self.subTest(width=width, height=height):
                png(self.root / "hd.png", width, height)
                self.image_plan()
                with self.assertRaisesRegex(media.ComposeError, "UPSCALE_REQUIRES_SOURCE_RENDER"):
                    media.load_plan(self.file)
        png(self.root / "hd.png", 1920, 1080)
        self.plan["segments"][0]["layers"].append({"type": "image", "file": "overlay.png", "width": 8, "height": 8})
        self.save()
        prepared = media.load_plan(self.file)
        self.assertEqual(len(prepared["sourcePixelChecks"]), 2)
        self.assertEqual(prepared["sourcePixelChecks"][1]["sourceSize"], {"width": 16, "height": 16})
        self.assertFalse(prepared["sourcePixelChecks"][1]["upscaled"])

    def test_explicit_pixel_art_uses_nearest_neighbor_and_records_exception(self):
        self.image_plan(file="overlay.png")
        self.plan["segments"][0]["layers"][0]["resampling"] = "pixel-art"
        self.save()
        prepared = media.load_plan(self.file)
        result = media.render(prepared, dry_run=True)
        command = result["commands"][0]
        filters = command[command.index("-filter_complex") + 1]
        self.assertIn("scale=1920:1080:flags=neighbor", filters)
        self.assertNotIn("flags=lanczos", filters)
        self.assertTrue(result["sourcePixelChecks"][0]["upscaled"])
        self.assertEqual(result["sourcePixelChecks"][0]["exception"], "pixel-art")
        self.plan["segments"][0]["layers"][0]["resampling"] = "allow-upscale"
        self.save()
        with self.assertRaisesRegex(media.ComposeError, "INVALID_SCHEMA"):
            media.load_plan(self.file)

    def test_preview_is_explicit_and_never_delivery_ready(self):
        self.image_plan(file="overlay.png")
        self.plan["renderProfile"] = {"mode": "preview"}
        self.save()
        result = media.render(media.load_plan(self.file), dry_run=True)
        self.assertEqual(result["renderProfile"], {"mode": "preview"})
        self.assertEqual(result["mode"], "preview")
        self.assertFalse(result["deliveryReady"])
        self.assertTrue(result["sourcePixelChecks"][0]["upscaled"])
        self.assertEqual(result["sourcePixelChecks"][0]["exception"], "preview")

    def test_custom_requires_user_size_reason_and_still_forbids_upscaling(self):
        for profile in ({"mode": "custom"}, {"mode": "custom", "reason": " "}, {"mode": "other"}, {"mode": "preview", "allowUpscale": True}):
            with self.subTest(profile=profile):
                self.plan["renderProfile"] = profile
                self.save()
                with self.assertRaises(media.ComposeError):
                    media.load_plan(self.file)
        self.plan["renderProfile"] = {"mode": "custom", "reason": "User explicitly requested a 64 x 36 LED panel output."}
        self.save()
        prepared = media.load_plan(self.file)
        self.assertEqual(prepared["renderProfile"], self.plan["renderProfile"])
        self.plan["segments"][0]["layers"] = [{"type": "image", "file": "overlay.png", "width": 64, "height": 36}]
        self.save()
        with self.assertRaisesRegex(media.ComposeError, "UPSCALE_REQUIRES_SOURCE_RENDER"):
            media.load_plan(self.file)

    def test_missing_or_inconsistent_sequence_frame_is_rejected(self):
        (self.root / "red/frame-000005.png").unlink()
        with self.assertRaisesRegex(media.ComposeError, "MISSING_ASSET"):
            media.load_plan(self.file)
        png(self.root / "red/frame-000005.png", width=62)
        with self.assertRaisesRegex(media.ComposeError, "INVALID_SEQUENCE"):
            media.load_plan(self.file)

    def test_wav_streaming_header_and_truncation_are_rejected(self):
        file = self.root / "voice.wav"
        data = bytearray(file.read_bytes())
        data[4:8] = b"\xff\xff\xff\xff"
        file.write_bytes(data)
        with self.assertRaisesRegex(media.ComposeError, "INVALID_WAV"):
            media.wav_duration(file)
        file.write_bytes(data[:40])
        with self.assertRaises(media.ComposeError):
            media.wav_duration(file)

    def test_registration_detects_text_and_same_duration_byte_changes(self):
        prepared = self.narration()
        with self.assertRaisesRegex(media.ComposeError, "AUDIO_NOT_REGISTERED"):
            media.check_registry(prepared)
        media.register_audio(prepared, "voice")
        media.check_registry(media.load_plan(self.file))
        self.plan["audio"][0]["text"] = "Different text."
        self.save()
        with self.assertRaisesRegex(media.ComposeError, "STALE_NARRATION"):
            media.check_registry(media.load_plan(self.file))
        with self.assertRaisesRegex(media.ComposeError, "UNCHANGED_AUDIO_FOR_NEW_TEXT"):
            media.register_audio(media.load_plan(self.file), "voice")
        self.plan["audio"][0]["text"] = "Synthetic test tone, not speech."
        self.save()
        wav(self.root / "voice.wav", frequency=880)
        with self.assertRaisesRegex(media.ComposeError, "STALE_AUDIO"):
            media.check_registry(media.load_plan(self.file))

    def test_narration_registration_does_not_require_unrendered_visuals_or_other_audio(self):
        self.narration()
        shutil.rmtree(self.root / "red")
        shutil.rmtree(self.root / "blue")
        self.plan["segments"][0]["layers"].extend([
            {"type": "video", "file": "not-rendered/video.mp4", "width": 64, "height": 36},
            {"type": "image", "file": "not-rendered/image.jpg", "width": 64, "height": 36},
        ])
        self.plan["audio"].append({"id": "later", "role": "narration", "file": "not-generated/voice.wav", "text": "Future narration."})
        self.save()
        with patch.object(media, "probe", side_effect=AssertionError("registration must not probe unrendered visuals")):
            prepared = media.load_plan(self.file, register_id="voice")
            result = media.register_audio(prepared, "voice")
        self.assertEqual(result["id"], "voice")
        registry = json.loads((self.root / "composition-audio-registry.json").read_text())
        self.assertEqual(set(registry["audio"]), {"voice"})
        self.assertAlmostEqual(registry["audio"]["voice"]["durationSec"], 0.6)
        with self.assertRaisesRegex(media.ComposeError, "MEDIA_CHECK_REQUIRED"):
            media.render(prepared, dry_run=True)
        with self.assertRaisesRegex(media.ComposeError, "MISSING_ASSET"):
            media.load_plan(self.file)
        # Registration still validates visual structure and paths, even though
        # it intentionally postpones existence and video probing.
        self.plan["segments"][0]["layers"][0]["pattern"] = "../escape/frame-%06d.png"
        self.save()
        with self.assertRaisesRegex(media.ComposeError, "INVALID_PATH"):
            media.load_plan(self.file, register_id="voice")

    def test_narration_bounds_and_audio_mode_are_real_constraints(self):
        self.narration()
        self.plan["audio"][0]["startFrame"] = 12
        self.save()
        with self.assertRaisesRegex(media.ComposeError, "NARRATION_WOULD_BE_TRUNCATED"):
            media.load_plan(self.file)
        self.plan["audio"][0]["startFrame"] = 0
        self.plan["audioMode"] = "silent"
        self.save()
        with self.assertRaisesRegex(media.ComposeError, "AUDIO_MODE_MISMATCH"):
            media.load_plan(self.file)
        self.plan["audioMode"] = "narration"
        self.plan["audio"][0]["loop"] = True
        self.save()
        with self.assertRaisesRegex(media.ComposeError, "music only"):
            media.load_plan(self.file)

    def test_registration_measures_long_voice_before_visual_timing_is_final(self):
        self.narration()
        wav(self.root / "voice.wav", duration=1.25)
        prepared = media.load_plan(self.file, register_id="voice")
        result = media.register_audio(prepared, "voice")
        self.assertAlmostEqual(result["durationSec"], 1.25)
        with self.assertRaisesRegex(media.ComposeError, "NARRATION_WOULD_BE_TRUNCATED"):
            media.load_plan(self.file)

    def test_paths_unknown_fields_and_output_aliases_are_rejected(self):
        for path in ("../voice.wav", "https://example.test/voice.wav", "/tmp/voice.wav"):
            with self.assertRaises(media.ComposeError):
                media.local_path(self.root, path)
        outside = self.root.parent / (self.root.name + "-outside")
        outside.write_text("external", encoding="utf-8")
        self.addCleanup(lambda: outside.unlink(missing_ok=True))
        (self.root / "escape.wav").symlink_to(outside)
        with self.assertRaises(media.ComposeError):
            media.local_path(self.root, "escape.wav")
        self.plan["video"]["speed"] = 2
        self.save()
        with self.assertRaises(media.ComposeError):
            media.load_plan(self.file)
        del self.plan["video"]["speed"]
        self.save()
        prepared = media.load_plan(self.file)
        (self.root / "alias.mp4").symlink_to(self.root / "red/frame-000000.png")
        with self.assertRaises(media.ComposeError):
            media.output_path(prepared, "alias.mp4")

    def test_dry_run_makes_argument_arrays_and_does_not_spawn(self):
        prepared = self.narration()
        media.register_audio(prepared, "voice")
        with patch.object(media, "invoke", side_effect=AssertionError("must not execute")):
            result = media.render(prepared, dry_run=True)
        self.assertFalse(result["rendered"])
        self.assertFalse(result["deliveryReady"])
        self.assertEqual(len(result["commands"]), 3)
        self.assertEqual(result["concatLines"], ["file 'segment-0000.mkv'", "file 'segment-0001.mkv'"])
        first, final = result["commands"][0], result["commands"][-1]
        self.assertEqual(first[first.index("-c:v") + 1], "ffv1")
        self.assertEqual(final[final.index("-c:v") + 1], "libx264")
        self.assertNotIn("-frames:v", final)
        self.assertEqual(float(final[final.index("-t") + 1]), 1)
        self.assertNotIn("-shortest", final)
        self.assertIn("adelay=delays=12000S:all=1", final[final.index("-filter_complex") + 1])
        self.assertFalse((self.root / "out").exists())

    def test_old_output_survives_failed_render_and_requires_overwrite(self):
        prepared = media.load_plan(self.file)
        (self.root / "out").mkdir()
        target = self.root / "out/composed.mp4"
        target.write_bytes(b"existing artifact")
        with self.assertRaisesRegex(media.ComposeError, "OUTPUT_EXISTS"):
            media.render(prepared)
        with patch.object(media, "tool", return_value="mock-tool"), patch.object(media, "invoke", side_effect=media.ComposeError("intentional test failure")):
            with self.assertRaises(media.ComposeError):
                media.render(prepared, overwrite=True)
        self.assertEqual(target.read_bytes(), b"existing artifact")

    @unittest.skipUnless(available_tools(), "FFmpeg and ffprobe are not available")
    def test_real_silent_and_narrated_composites_frames_pixels_and_audio(self):
        self.plan["segments"][0]["layers"].append({"type": "image", "file": "overlay.png", "x": 8, "y": 8, "width": 16, "height": 16, "opacity": 1})
        self.save()
        silent = media.render(media.load_plan(self.file), "out/silent.mp4")
        self.assertEqual(silent["actual"]["frames"], 24)
        self.assertEqual(silent["actual"]["audioStreams"], 0)
        self.assertEqual(silent["mode"], "preview")
        self.assertFalse(silent["deliveryReady"])
        def pixel(frame, x, y):
            result = subprocess.run([media.tool("ffmpeg"), "-v", "error", "-i", str(self.root / "out/silent.mp4"), "-vf", f"select=eq(n\\,{frame})", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"], capture_output=True)
            self.assertEqual(result.returncode, 0)
            offset = (y * 64 + x) * 3
            return tuple(result.stdout[offset:offset + 3])
        red = pixel(0, 40, 20)
        green = pixel(0, 16, 16)
        blue = pixel(18, 40, 20)
        self.assertGreater(red[0], red[2] + 100)
        self.assertGreater(green[1], green[0] + 100)
        self.assertGreater(blue[2], blue[0] + 100)
        prepared = self.narration()
        media.register_audio(prepared, "voice")
        spoken = media.render(prepared, "out/narrated.mp4")
        self.assertEqual(spoken["actual"]["audioStreams"], 1)
        self.assertGreaterEqual(spoken["actual"]["audioDurationSec"], 0.85)
        decoded = subprocess.run([media.tool("ffmpeg"), "-v", "error", "-i", str(self.root / "out/narrated.mp4"), "-vn", "-ar", "48000", "-ac", "1", "-f", "s16le", "pipe:1"], capture_output=True)
        self.assertEqual(decoded.returncode, 0)
        samples = struct.unpack("<" + "h" * (len(decoded.stdout) // 2), decoded.stdout)
        early = samples[:8000]
        active = samples[16000:30000]
        self.assertLess(sum(abs(x) for x in early) / len(early), 10)
        self.assertGreater(sum(abs(x) for x in active) / len(active), 1000)
        # Reuse the actual encoded video as a seekable input. Its audio remains
        # separate: this silent plan must not accidentally inherit an input track.
        self.plan["audioMode"] = "silent"
        self.plan["audio"] = []
        self.requirements(audio="silent", captions=False, reason="Explicitly silent codec fixture.")
        self.plan["segments"] = [{"id": "video-section", "frames": 12, "layers": [{"type": "video", "file": "out/narrated.mp4", "sourceStartFrame": 12, "width": 64, "height": 36}]}]
        self.save()
        section = media.render(media.load_plan(self.file), "out/section.mp4")
        self.assertEqual(section["actual"]["frames"], 12)
        self.assertEqual(section["actual"]["audioStreams"], 0)
        self.plan["video"]["fps"] = 30
        self.save()
        with self.assertRaisesRegex(media.ComposeError, "FPS_MISMATCH"):
            media.load_plan(self.file)

    @unittest.skipUnless(available_tools(), "FFmpeg and ffprobe are not available")
    def test_real_native_hd_and_pixel_art_final_receipts(self):
        png(self.root / "hd.png", 1920, 1080)
        self.image_plan()
        native = media.render(media.load_plan(self.file), "out/native.mp4")
        self.assertEqual(native["actual"]["width"], 1920)
        self.assertEqual(native["actual"]["height"], 1080)
        self.assertEqual(native["actual"]["frames"], 1)
        self.assertEqual(native["renderProfile"], {"mode": "final"})
        self.assertTrue(native["deliveryReady"])
        self.assertTrue(native["sourcePixelsVerified"])
        self.assertFalse(native["sourcePixelChecks"][0]["upscaled"])
        self.plan["segments"][0]["layers"][0].update(file="overlay.png", resampling="pixel-art")
        self.save()
        pixels = media.render(media.load_plan(self.file), "out/pixels.mp4")
        self.assertTrue(pixels["deliveryReady"])
        self.assertEqual(pixels["sourcePixelChecks"][0]["exception"], "pixel-art")
        self.assertEqual(pixels["sourcePixelChecks"][0]["resampling"], "pixel-art")
        stored = json.loads((self.root / "out/pixels.mp4.render-result.json").read_text())
        self.assertEqual(stored, pixels)

    @unittest.skipUnless(available_tools(), "FFmpeg and ffprobe are not available")
    def test_real_video_and_jpeg_source_sizes_are_checked(self):
        # Tiny real inputs keep this a codec/validation fixture, not a full render.
        png(self.root / "tiny.png", 64, 36)
        self.image_plan(width=64, height=36, file="tiny.png")
        self.plan["renderProfile"] = {"mode": "custom", "reason": "User requested 64 x 36 fixture output."}
        self.save()
        custom = media.render(media.load_plan(self.file), "out/source.mp4")
        self.assertEqual(custom["mode"], "custom")
        self.assertEqual(custom["renderProfile"]["reason"], self.plan["renderProfile"]["reason"])
        self.assertTrue(custom["deliveryReady"])
        media.invoke([media.tool("ffmpeg"), "-v", "error", "-i", str(self.root / "tiny.png"), "-frames:v", "1", str(self.root / "tiny.jpg")])
        for kind, file in (("image", "tiny.jpg"), ("video", "out/source.mp4")):
            with self.subTest(kind=kind):
                self.image_plan(file=file)
                self.plan["segments"][0]["layers"][0]["type"] = kind
                self.save()
                with self.assertRaisesRegex(media.ComposeError, "UPSCALE_REQUIRES_SOURCE_RENDER"):
                    media.load_plan(self.file)

    @unittest.skipUnless(available_tools(), "FFmpeg and ffprobe are not available")
    def test_real_music_loop_sfx_and_fades_produce_one_mixed_audio_stream(self):
        self.requirements(purpose="showcase")
        wav(self.root / "music.wav", duration=0.2, frequency=220)
        wav(self.root / "effect.wav", duration=0.1, frequency=880)
        self.plan["audioMode"] = "sound"
        self.plan["audio"] = [
            {"id": "bed", "role": "music", "file": "music.wav", "loop": True, "volume": 0.25, "fadeInSec": 0.1, "fadeOutSec": 0.2},
            {"id": "effect", "role": "sfx", "file": "effect.wav", "startFrame": 18, "volume": 0.5},
        ]
        self.save()
        prepared = media.load_plan(self.file)
        self.assertEqual(prepared["audio"][0]["playbackSec"], 1)
        result = media.render(prepared, "out/sound.mp4")
        self.assertEqual(result["actual"]["audioStreams"], 1)
        self.assertGreaterEqual(result["actual"]["audioDurationSec"], 1)

    @unittest.skipUnless(available_tools(), "FFmpeg and ffprobe are not available")
    def test_delayed_narration_remains_audible_at_the_last_samples(self):
        self.requirements(captions=False, reason="Explicit audio boundary fixture without subtitles.")
        # Audio ending on the video boundary catches early encoder termination,
        # unlike metadata-only duration checks or speech followed by silence.
        self.plan["segments"] = [{"id": "tail", "frames": 48, "layers": [
            {"type": "image", "file": "overlay.png", "width": 16, "height": 16}
        ]}]
        wav(self.root / "voice.wav", duration=.75)
        self.plan["audioMode"] = "narration"
        self.plan["audio"] = [{"id": "voice", "role": "narration", "file": "voice.wav",
                               "startFrame": 30, "text": "Boundary test."}]
        self.save()
        prepared = media.load_plan(self.file)
        media.register_audio(prepared, "voice")
        result = media.render(prepared)
        decoded = subprocess.run([media.tool("ffmpeg"), "-v", "error", "-i", str(self.root / "out/composed.mp4"),
                                  "-vn", "-ar", "48000", "-ac", "1", "-f", "s16le", "pipe:1"], capture_output=True, check=True)
        samples = struct.unpack("<" + "h" * (len(decoded.stdout) // 2), decoded.stdout)
        self.assertGreater(len(samples), 95000)
        tail = samples[93600:95520]
        self.assertGreater(sum(abs(x) for x in tail) / len(tail), 1000)
        self.assertTrue(result["audioMaster"]["verified"])
        self.assertAlmostEqual(result["audioMaster"]["outputLUFS"], -14, delta=1)
        self.assertLessEqual(result["audioMaster"]["outputDBTP"], -1)

    @unittest.skipUnless(available_tools(), "FFmpeg and ffprobe are not available")
    def test_real_default_captions_burn_into_final_pixels(self):
        self.requirements()
        (self.root / "public/fonts").mkdir(parents=True)
        bundle = SCRIPT.parents[1]
        shutil.copy2(bundle / "assets/remotion-template/public/fonts/NotoSansSC-Regular.otf",
                     self.root / "public/fonts/NotoSansSC-Regular.otf")
        png(self.root / "caption-bg.png", 640, 360, (0, 0, 0))
        self.plan["video"].update(width=640, height=360)
        self.plan["renderProfile"] = {"mode": "custom", "reason": "User-requested 640 x 360 codec fixture."}
        self.plan.pop("subtitles")
        self.plan["audioMode"] = "narration"
        self.plan["segments"] = [{"id": "caption-test", "frames": 48, "layers": [
            {"type": "image", "file": "caption-bg.png", "width": 640, "height": 360}]}]
        wav(self.root / "voice.wav", duration=1.8)
        self.plan["audio"] = [{"id": "voice", "role": "narration", "file": "voice.wav", "text": "观察变化，比较结果。"}]
        self.save()
        prepared = media.load_plan(self.file)
        media.register_audio(prepared, "voice")
        result = media.render(prepared)
        self.assertTrue(result["deliveryReady"])
        self.assertTrue(result["deliveryChecks"]["passed"])
        self.assertEqual(result["deliveryChecks"]["audioStreams"], 1)
        self.assertEqual(result["deliveryChecks"]["captionEvents"], 1)
        self.assertFalse(result["deliveryChecks"]["listeningVerified"])
        self.assertTrue(result["subtitles"]["enabled"])
        pixels = subprocess.run([media.tool("ffmpeg"), "-v", "error", "-ss", "0.5", "-i", str(self.root / "out/composed.mp4"),
                                 "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"], capture_output=True, check=True).stdout
        self.assertGreater(sum(pixels[280 * 640 * 3:]), 10000)


if __name__ == "__main__":
    unittest.main()
