import importlib.util
import json
from pathlib import Path
import tempfile
import unittest


SKILL = Path(__file__).resolve().parents[1]


def load_script(name):
    path = SKILL / "scripts" / name
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


prepare = load_script("prepare_screenplay_review.py")
apply = load_script("apply_screenplay_decisions.py")
formatter = load_script("format_screenplay.py")


class ReviewWorkflowTest(unittest.TestCase):
    def setUp(self):
        self.data = {
            "Videos": [{"Index": 0, "Vid": "v0"}],
            "Scenes": [{
                "Id": 10,
                "StartTime": 0,
                "EndTime": 5000,
                "Title": "王宫大殿",
                "Desc": "白衣女子站在王宫大殿内",
                "Plot": "白衣女子拦住将军。",
                "People": [{"Name": "白衣女子"}, {"Name": "将军"}],
                "Segments": [
                    {"Id": 100, "Vid": "v0", "Start": 100, "Plot": "白衣女子抬手拦住将军。"},
                    {"Id": 101, "Vid": "v0", "Start": 3000, "Plot": "将军停下脚步。"},
                ],
            }],
            "Dialogues": [
                {"Id": 1, "VideoIndex": 0, "StartInMillis": 1000, "People": "白衣女子", "Content": "等等", "DialoguesType": "dialogue", "Emotion": "克制"},
                {"Id": 2, "VideoIndex": 0, "StartInMillis": 1500, "People": "白衣女子", "Content": "听我说", "DialoguesType": "dialogue", "Emotion": "克制"},
            ],
        }

    def test_prepare_apply_and_verify(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "raw.json"
            source.write_text(json.dumps(self.data, ensure_ascii=False), encoding="utf-8")
            baseline, review, manifest = prepare.build(self.data, source)
            self.assertEqual(manifest["baseline_scenes"], 1)
            self.assertIn("A[100]", review)
            self.assertIn("D[2]", review)

            decisions = {
                "aliases": {"白衣女子": "楚照雪", "将军": "裴时安"},
                "synopsis": "楚照雪在王宫大殿拦住裴时安。",
                "scenes": [{
                    "source_scene_id": 10,
                    "heading": "王宫大殿 日 内",
                    "people": ["楚照雪", "裴时安"],
                    "action_edits": [{
                        "action_segment_ids": [100],
                        "action": "楚照雪抬手拦住裴时安。",
                    }],
                    "dialogue_edits": [{
                        "dialogue_ids": [1, 2],
                        "speaker": "楚照雪",
                        "direction": "克制",
                    }],
                }],
                "omitted_dialogue_ids": [],
            }
            draft = apply.apply_episode(baseline, decisions, decisions["aliases"])
            output = formatter.format_draft(self.data, draft, verify_content=True)
            self.assertIn("**1-1 王宫大殿 日 内**", output)
            self.assertIn("楚照雪：（克制）等等，听我说", output)
            self.assertIn("▲楚照雪抬手拦住裴时安。", output)
            self.assertNotIn("剧情梗概", output)


if __name__ == "__main__":
    unittest.main()
