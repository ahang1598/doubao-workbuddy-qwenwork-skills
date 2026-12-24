import json
from pathlib import Path
import sys
import tempfile
import unittest

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import export_sidebar_snapshot as snapshot_script


class ExportSidebarSnapshotTest(unittest.TestCase):
    def test_extracts_characters_checks_and_markdown(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            (work / "decisions.json").write_text(
                json.dumps({"aliases": {"白衣女子": "楚照雪"}}, ensure_ascii=False),
                encoding="utf-8",
            )
            (work / "draft.json").write_text(
                json.dumps({
                    "episodes": [{
                        "video_index": 0,
                        "scenes": [{
                            "source_scene_id": 0,
                            "heading": "城楼 夜 外",
                            "people": ["裴时安", "楚照雪"],
                            "beats": [
                                {"action": "风雪大作。"},
                                {"dialogue_ids": [1], "speaker": "楚照雪"},
                                {"dialogue_ids": [2], "speaker": "裴时安"},
                            ],
                        }],
                    }],
                }, ensure_ascii=False),
                encoding="utf-8",
            )
            (work / "validation.json").write_text(
                json.dumps({
                    "episodes": 1,
                    "scenes": 1,
                    "actions": {"expected": 1, "kept": 1, "omitted": 0},
                    "checks": {"dialogue_text_and_order": True, "scene_order_and_transitions": True},
                }, ensure_ascii=False),
                encoding="utf-8",
            )
            md_path = work / "分场剧本.md"
            md_path.write_text("### 第1集\n\n**1-1 城楼 夜 外**\n", encoding="utf-8")

            snap = snapshot_script.build_snapshot(work, markdown_path=md_path)
            self.assertEqual(snap["episodeCount"], 1)
            self.assertEqual(snap["sceneCount"], 1)
            self.assertEqual(snap["checks"]["actionCoverage"], "100% (1/1)")
            self.assertEqual(snap["checks"]["dialogueFidelity"], "原话 100% 保留")
            self.assertIn("**1-1 城楼 夜 外**", snap["markdown"])

            chuzhaoxue = next(c for c in snap["characters"] if c["canonicalName"] == "楚照雪")
            self.assertEqual(chuzhaoxue["rawName"], "白衣女子")
            self.assertTrue(chuzhaoxue["confirmed"])


if __name__ == "__main__":
    unittest.main()
