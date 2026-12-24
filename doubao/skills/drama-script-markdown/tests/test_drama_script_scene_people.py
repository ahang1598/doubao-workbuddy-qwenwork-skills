"""Exercise the scene people check through the screenplay formatter CLI."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


FORMATTER = (
    Path(__file__).resolve().parents[1]
    / "scripts/format_screenplay.py"
)
YUN_BAO = "人物110"
WATER_SPIRIT = "人物107"


def scene(people_ids, beats):
    return {
        "source_scene_id": 0,
        "heading": "室内-床底 未标注 内",
        "people_ids": people_ids,
        "beats": beats,
    }


class ScenePeopleTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.work = Path(directory.name)
        self.output = self.work / "剧本.md"
        self.names = {YUN_BAO: "云宝", WATER_SPIRIT: "水母精灵"}
        snippets = [
            (WATER_SPIRIT, "救我"),
            (WATER_SPIRIT, "救我"),
            (YUN_BAO, "肉肉饼饼"),
            (WATER_SPIRIT, "多谢恩公，啊"),
            (WATER_SPIRIT, "不要咬我"),
        ]
        self.source = {
            "Scenes": [{"Id": 0, "People": [
                {"Id": person_id, "Name": name} for person_id, name in self.names.items()
            ]}],
            "Dialogues": [
                {"Id": index, "StartInMillis": index * 1000, "Content": line,
                 "PeopleId": person_id, "People": self.names[person_id], "DialoguesType": "dialogue"}
                for index, (person_id, line) in enumerate(snippets)
            ],
        }
        self.beats = [
            {"dialogue_ids": [index], "speaker_id": person_id}
            for index, (person_id, _) in enumerate(snippets)
        ]
        self.layout = {"person_names": self.names, "scenes": [scene([YUN_BAO], self.beats)]}

    def render(self, *, strict=True):
        source = self.work / "source.json"
        layout = self.work / "draft.json"
        source.write_text(json.dumps(self.source, ensure_ascii=False), encoding="utf-8")
        layout.write_text(json.dumps(self.layout, ensure_ascii=False), encoding="utf-8")
        command = [sys.executable, "-B", str(FORMATTER), str(source), str(layout), "--draft",
                   "--verify-content", "--output", str(self.output)]
        if strict:
            name_review = self.work / "name-review.json"
            name_review.write_text("{}", encoding="utf-8")
            command.extend(["--verify-people", "--name-review", str(name_review)])
        return subprocess.run(command, capture_output=True, text=True, encoding="utf-8", timeout=10)

    def test_reports_all_omitted_speaker_dialogues_then_accepts_corrected_scene(self):
        result = self.render()
        self.assertEqual(result.returncode, 1)
        self.assertIn("1-1", result.stderr)
        self.assertIn(WATER_SPIRIT, result.stderr)
        self.assertIn("水母精灵", result.stderr)
        for dialogue_id in (0, 1, 3, 4):
            self.assertRegex(result.stderr, rf"(?<![\w-])D?{dialogue_id}(?![\w-])")
        self.assertFalse(self.output.exists())

        self.layout["scenes"][0]["people_ids"].append(WATER_SPIRIT)
        result = self.render()
        self.assertEqual(result.returncode, 0, result.stderr)
        screenplay = self.output.read_text(encoding="utf-8")
        self.assertIn("**人物：云宝、水母精灵**", screenplay)
        self.assertEqual(screenplay.count("水母精灵："), 4)

    def test_voice_over_and_inner_monologue_alone_do_not_require_roster_entry(self):
        self.source["Dialogues"] = self.source["Dialogues"][:4]
        self.source["Dialogues"][0]["DialoguesType"] = "inner_monologue"
        self.layout["scenes"][0]["beats"] = [
            self.beats[0],
            {**self.beats[1], "voice_over": True},
            self.beats[2],
            {**self.beats[3], "direction": "内心OS"},
        ]

        result = self.render()
        self.assertEqual(result.returncode, 0, result.stderr)
        screenplay = self.output.read_text(encoding="utf-8")
        self.assertIn("**人物：云宝**", screenplay)
        self.assertIn("水母精灵（OS）：救我。", screenplay)
        self.assertIn("水母精灵（VO）：救我。", screenplay)
        self.assertIn("水母精灵（OS）：多谢恩公，啊。", screenplay)

    def test_roster_membership_is_checked_in_each_split_scene(self):
        self.source["Videos"] = [{"Index": 0, "Vid": "video"}]
        for dialogue in self.source["Dialogues"]:
            dialogue["VideoIndex"] = 0
        scenes = [
            scene([WATER_SPIRIT], self.beats[:2]),
            scene([YUN_BAO], self.beats[2:]),
        ]
        self.layout = {"person_names": self.names, "episodes": [{"video_index": 0, "scenes": scenes}]}
        result = self.render()
        self.assertEqual(result.returncode, 1)
        self.assertIn("1-2", result.stderr)
        self.assertIn(WATER_SPIRIT, result.stderr)
        self.assertFalse(self.output.exists())

    def test_content_only_check_preserves_existing_draft_behavior(self):
        result = self.render(strict=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        screenplay = self.output.read_text(encoding="utf-8")
        self.assertIn("**人物：云宝**", screenplay)
        self.assertIn("水母精灵：救我。", screenplay)


if __name__ == "__main__":
    unittest.main()
