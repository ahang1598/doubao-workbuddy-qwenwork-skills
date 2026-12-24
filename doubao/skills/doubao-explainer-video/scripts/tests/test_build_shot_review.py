import base64
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build_shot_review as review


# A real, tiny raster; tests do not need a media decoder or network access.
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRZkAAAAASUVORK5CYII=")


class Page(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.tags, self.text = [], []
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def handle_data(self, data):
        self.text.append(data)


class ShotReviewTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.plan_dir = self.root / "plan"
        self.plan_dir.mkdir()
        self.image = self.plan_dir / 'frame & "quoted".png'
        self.image.write_bytes(PNG)
        self.plan_path = self.plan_dir / "shots.json"
        self.output = self.root / "review"
        self.plan = {"version": 1, "shots": [{"id": "scene-1", "intendedEffect": "Clearly reveal the front edge.",
                                               "referenceImage": self.image.name, "outputImage": self.image.name}]}

    def save(self):
        self.plan_path.write_text(json.dumps(self.plan, ensure_ascii=False), encoding="utf-8")

    def build(self):
        self.save()
        return review.build_shot_review(self.plan_path, self.output)

    def test_relative_paths_copies_hashes_and_review_status(self):
        evidence = self.build()
        self.assertEqual(evidence["status"], "review-required")
        self.assertEqual(evidence["plan"]["sha256"], hashlib.sha256(self.plan_path.read_bytes()).hexdigest())
        self.assertEqual(evidence["plan"]["sourcePath"], str(self.plan_path))
        self.assertTrue(all(value is False for value in evidence["assessment"].values()))
        shot = evidence["shots"][0]
        self.assertEqual(shot["status"], "review-required")
        for field in ("referenceImage", "outputImage"):
            media = shot[field]
            self.assertEqual((self.output / media["file"]).read_bytes(), PNG)
            self.assertEqual(media["sha256"], hashlib.sha256(PNG).hexdigest())
            self.assertEqual(media["byteLength"], len(PNG))
            self.assertEqual(media["sourcePath"], str(self.image))
        self.assertEqual(json.loads((self.output / "shot-review-evidence.json").read_text()), evidence)
        self.assertEqual(self.image.read_bytes(), PNG)
        self.assertFalse(list(self.root.glob(".shot-review-*")))

    def test_html_treats_text_as_data_and_uses_only_copied_media(self):
        injection = '<script src="https://invalid.test/a.js">alert("x")</script> & <img src=x onerror=bad()>'
        self.plan["shots"][0].update(id=injection, intendedEffect=injection, notes=injection)
        self.build()
        page = Page((self.output / "shot-review.html").read_text())
        tags = [tag for tag, _ in page.tags]
        self.assertNotIn("script", tags)
        self.assertEqual(tags.count("img"), 2)
        self.assertIn(injection, "".join(page.text))
        for tag, attrs in page.tags:
            self.assertFalse(any(name.startswith("on") for name in attrs))
            for name in ("src", "href", "poster"):
                if name in attrs:
                    self.assertTrue(attrs[name].startswith("media/"))
                    self.assertTrue((self.output / attrs[name]).is_file())
        policies = [attrs["content"] for tag, attrs in page.tags if tag == "meta" and attrs.get("http-equiv") == "Content-Security-Policy"]
        self.assertEqual(len(policies), 1)
        self.assertIn("default-src 'none'", policies[0])

    def test_missing_media_or_plan_fails_without_output(self):
        with self.assertRaises(review.ReviewError):
            review.build_shot_review(self.plan_path, self.output)
        for field in ("referenceImage", "outputImage", "referenceClip", "outputClip"):
            with self.subTest(field=field):
                original = self.plan["shots"][0].copy()
                self.plan["shots"][0][field] = "missing.png" if field.endswith("Image") else "missing.mp4"
                with self.assertRaises(review.ReviewError):
                    self.build()
                self.assertFalse(self.output.exists())
                self.plan["shots"][0] = original

    def test_duplicate_ids_and_empty_targets_fail(self):
        self.plan["shots"].append(dict(self.plan["shots"][0], id=" scene-1 "))
        with self.assertRaises(review.ReviewError):
            self.build()
        self.assertFalse(self.output.exists())
        self.plan["shots"].pop()
        for target in ("", "  \n", None, 1):
            with self.subTest(target=target):
                self.plan["shots"][0]["intendedEffect"] = target
                with self.assertRaises(review.ReviewError):
                    self.build()
                self.assertFalse(self.output.exists())

    def test_submitted_pass_flags_cannot_create_a_passing_review(self):
        for container in (self.plan, self.plan["shots"][0]):
            for field, value in (("passed", True), ("status", "passed"), ("score", 100)):
                with self.subTest(field=field):
                    container[field] = value
                    with self.assertRaises(review.ReviewError):
                        self.build()
                    self.assertFalse(self.output.exists())
                    del container[field]
        self.plan["shots"][0]["notes"] = "passed: true is a supplied note, not a verified result."
        evidence = self.build()
        self.assertEqual(evidence["status"], "review-required")
        self.assertEqual(evidence["shots"][0]["status"], "review-required")
        self.assertNotIn("passed", evidence)
        self.assertNotIn("passed", evidence["shots"][0])

    def test_network_and_protocol_paths_are_rejected(self):
        for value in ("https://invalid.test/a.png", "file:///tmp/a.png", "data:image/png;base64,AAAA", "pipe:0", "//host/a.png", "\\\\host\\a.png"):
            with self.subTest(value=value):
                self.plan["shots"][0]["referenceImage"] = value
                with self.assertRaises(review.ReviewError):
                    self.build()
                self.assertFalse(self.output.exists())
        self.save()
        with self.assertRaises(review.ReviewError):
            review.build_shot_review("https://invalid.test/plan.json", self.output)
        self.plan["shots"][0]["referenceImage"] = self.image.name
        self.save()
        with self.assertRaises(review.ReviewError):
            review.build_shot_review(self.plan_path, "file:///tmp/output")

    def test_nonempty_output_files_and_links_are_preserved(self):
        self.output.mkdir()
        keep = self.output / "user.txt"
        keep.write_text("preserve")
        with self.assertRaises(review.ReviewError):
            self.build()
        self.assertEqual(keep.read_text(), "preserve")
        keep.unlink()
        self.build()  # An existing empty directory is supported.
        snapshot = (self.output / "shot-review-evidence.json").read_bytes()
        with self.assertRaises(review.ReviewError):
            review.build_shot_review(self.plan_path, self.output)
        self.assertEqual((self.output / "shot-review-evidence.json").read_bytes(), snapshot)
        link = self.root / "link"
        link.symlink_to(self.output, target_is_directory=True)
        with self.assertRaises(review.ReviewError):
            review.build_shot_review(self.plan_path, link)
        self.assertTrue(link.is_symlink())
        with self.assertRaises(review.ReviewError):
            review.build_shot_review(self.plan_path, self.image)
        self.assertEqual(self.image.read_bytes(), PNG)

    def test_active_documents_and_disguised_media_fail_cleanly(self):
        for name in ("active.svg", "active.png"):
            with self.subTest(name=name):
                (self.plan_dir / name).write_text('<svg onload="bad()" xmlns="http://www.w3.org/2000/svg"/>')
                self.plan["shots"][0]["referenceImage"] = name
                with self.assertRaises(review.ReviewError):
                    self.build()
                self.assertFalse(self.output.exists())
                self.assertFalse(list(self.root.glob(".shot-review-*")))

    def test_file_arriving_in_output_during_build_is_not_overwritten(self):
        self.output.mkdir()
        keep = self.output / "shot-review.html"
        original_copy = review.copy_media

        def copy_then_add_user_file(*arguments):
            media = original_copy(*arguments)
            keep.write_text("another process created this file")
            return media

        with patch.object(review, "copy_media", side_effect=copy_then_add_user_file):
            with self.assertRaises(review.ReviewError):
                self.build()
        self.assertEqual(keep.read_text(), "another process created this file")
        self.assertEqual(list(self.output.iterdir()), [keep])
        self.assertFalse(list(self.root.glob(".shot-review-*")))

    def test_optional_action_windows_are_copied_without_claiming_playability(self):
        # Deliberately only a format header: this tool packages, it does not decode.
        clip = self.plan_dir / "window.mp4"
        clip.write_bytes(b"\x00\x00\x00\x18ftypisom\x00\x00\x02\x00isomiso2")
        self.plan["shots"][0].update(referenceClip=clip.name, outputClip=str(clip))
        evidence = self.build()
        page = Page((self.output / "shot-review.html").read_text())
        videos = [attrs for tag, attrs in page.tags if tag == "video"]
        self.assertEqual(len(videos), 2)
        self.assertTrue(all("controls" in attrs and "autoplay" not in attrs for attrs in videos))
        self.assertFalse(evidence["assessment"]["motionReviewed"])
        for field in ("referenceClip", "outputClip"):
            media = evidence["shots"][0][field]
            self.assertEqual((self.output / media["file"]).read_bytes(), clip.read_bytes())
            self.assertEqual(media["sha256"], hashlib.sha256(clip.read_bytes()).hexdigest())

    def test_cli_returns_pending_result_and_invalid_json_is_an_error(self):
        self.save()
        command = [sys.executable, "-B", str(Path(review.__file__)), "--plan", str(self.plan_path), "--output", str(self.output)]
        result = subprocess.run(command, capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["status"], "review-required")
        for invalid in ('{"version":1,"version":1,"shots":[]}',
                        '{"version":' + "9" * 5000 + ',"shots":[]}'):
            self.plan_path.write_text(invalid, encoding="utf-8")
            result = subprocess.run(command, capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 2)
            self.assertFalse(result.stdout)
            self.assertTrue(result.stderr)


if __name__ == "__main__":
    unittest.main()
