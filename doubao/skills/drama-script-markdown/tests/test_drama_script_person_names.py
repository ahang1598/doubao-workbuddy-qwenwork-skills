"""Verify formal character names through the strict screenplay renderer."""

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
CHILD = "人物110"
FATHER = "人物109"
NICKNAME = "云宝"
FULL_NAME = "云枕宁"
DIALOGUE = 112
SEGMENT = 54


class PersonNameTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.work = Path(directory.name)
        self.output = self.work / "剧本.md"
        self.person = {
            "Id": CHILD,
            "Name": NICKNAME,
            "Names": [{"Name": NICKNAME, "Type": "昵称"}],
            "RealName": "",
        }
        self.dialogue = {
            "Id": DIALOGUE,
            "Vid": "video",
            "VideoIndex": 4,
            "StartInMillis": 372130,
            "EndInMillis": 372900,
            "PeopleId": "人声4_1",
            "People": NICKNAME,
            "Content": "宝宝，云枕宁",
            "DialoguesType": "dialogue",
        }
        self.segment = {
            "Id": SEGMENT,
            "Vid": "video",
            "Start": 368233,
            "End": 373900,
            "People": [{"Id": CHILD, "Name": NICKNAME}, {"Id": FATHER, "Name": "云宝父亲"}],
            "Plot": "云宝父亲抱着云宝坐下。云宝转头望向他，用稚嫩的声音回应：“宝宝，云枕宁。”",
        }
        self.scene = {
            "Id": 0,
            "StartTime": 368000,
            "EndTime": 383000,
            "People": self.segment["People"].copy(),
            "Plot": "云宝说出自己的名字云枕宁。",
            "Segments": [self.segment],
        }
        self.source = {
            "People": [self.person, {"Id": FATHER, "Name": "云宝父亲"}],
            "Videos": [{"Index": 4, "Vid": "video"}],
            "Scenes": [self.scene],
            "Dialogues": [self.dialogue],
        }
        self.layout = {
            "person_names": {CHILD: NICKNAME, FATHER: "云宝父亲"},
            "scenes": [{
                "source_scene_id": 0,
                "heading": "医院-病房 未标注 内",
                "people_ids": [CHILD, FATHER],
                "beats": [{"dialogue_ids": [DIALOGUE], "speaker_id": CHILD}],
            }],
        }

    def render(self, review=None):
        source = self.work / "source.json"
        draft = self.work / "draft.json"
        evidence = self.work / "name-review.json"
        for path, data in [(source, self.source), (draft, self.layout), (evidence, review or {})]:
            path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        self.output.unlink(missing_ok=True)
        return subprocess.run(
            [sys.executable, "-B", str(FORMATTER), str(source), str(draft),
             "--draft", "--verify-content", "--verify-people", "--name-review", str(evidence),
             "--output", str(self.output)],
            capture_output=True, text=True, encoding="utf-8", timeout=10,
        )

    def use_ordinary_dialogue(self):
        self.dialogue["Content"] = "爸，我饿了"
        self.segment["Plot"] = "云宝回头看向父亲，轻声说：“爸，我饿了。”"
        self.scene["Plot"] = "云宝回头向父亲说自己饿了。"

    def test_uses_a_unique_registered_full_name_without_dialogue_evidence(self):
        self.use_ordinary_dialogue()
        for named_fields in (
            {"Names": [{"Name": FULL_NAME, "Type": "全名"}], "RealName": ""},
            {"Names": [], "RealName": FULL_NAME},
            {"Names": [{"Name": FULL_NAME, "Type": "全名"}], "RealName": FULL_NAME},
        ):
            with self.subTest(named_fields=named_fields):
                self.person.update(named_fields)
                self.layout["person_names"][CHILD] = NICKNAME
                result = self.render()
                self.assertEqual(result.returncode, 1)
                self.assertIn(CHILD, result.stderr)
                self.assertIn(FULL_NAME, result.stderr)
                self.assertFalse(self.output.exists())

                self.layout["person_names"][CHILD] = FULL_NAME
                result = self.render()
                self.assertEqual(result.returncode, 0, result.stderr)
                screenplay = self.output.read_text(encoding="utf-8")
                self.assertIn("**人物：云枕宁、云宝父亲**", screenplay)
                self.assertIn("云枕宁：爸，我饿了。", screenplay)

    def test_binds_a_separate_voice_id_using_the_same_segment(self):
        result = self.render()
        self.assertEqual(result.returncode, 1)
        self.assertIn(CHILD, result.stderr)
        self.assertIn(FULL_NAME, result.stderr)
        self.assertIn(str(DIALOGUE), result.stderr)
        self.assertFalse(self.output.exists())

        self.layout["person_names"][CHILD] = FULL_NAME
        result = self.render({CHILD: {"name": FULL_NAME, "dialogue_id": DIALOGUE, "segment_id": SEGMENT}})
        self.assertEqual(result.returncode, 0, result.stderr)
        screenplay = self.output.read_text(encoding="utf-8")
        self.assertIn("**人物：云枕宁、云宝父亲**", screenplay)
        self.assertIn("云枕宁：宝宝，云枕宁。", screenplay)

    def test_conflicting_full_names_use_the_api_name(self):
        self.use_ordinary_dialogue()
        self.person["Names"].append({"Name": FULL_NAME, "Type": "全名"})
        self.person["RealName"] = "云芷宁"
        result = self.render()
        self.assertEqual(result.returncode, 0, result.stderr)
        screenplay = self.output.read_text(encoding="utf-8")
        self.assertIn("**人物：云宝、云宝父亲**", screenplay)

        self.layout["person_names"][CHILD] = FULL_NAME
        result = self.render()
        self.assertEqual(result.returncode, 1)
        self.assertIn(CHILD, result.stderr)
        self.assertIn(NICKNAME, result.stderr)
        self.assertFalse(self.output.exists())

    def test_conflicting_self_report_and_person_record_use_the_api_name(self):
        self.person["Names"].append({"Name": FULL_NAME, "Type": "全名"})
        self.dialogue.update(PeopleId=CHILD, Content="我的全名是云芷宁")
        result = self.render()
        self.assertEqual(result.returncode, 0, result.stderr)

        self.layout["person_names"][CHILD] = FULL_NAME
        result = self.render()
        self.assertEqual(result.returncode, 1)
        self.assertIn("全名证据有冲突", result.stderr)
        self.assertFalse(self.output.exists())

    def test_does_not_bind_a_voice_id_when_two_segment_people_share_the_same_name(self):
        other_person = {"Id": "人物999", "Name": NICKNAME}
        self.source["People"].append(other_person)
        self.segment["People"].append(other_person)
        self.scene["People"].append(other_person)
        self.layout["person_names"]["人物999"] = NICKNAME
        result = self.render()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("云宝：宝宝，云枕宁。", self.output.read_text(encoding="utf-8"))

    def test_a_bare_vocative_does_not_establish_a_full_name(self):
        self.dialogue["Content"] = "宝宝，不能吃"
        self.segment["Plot"] = "云宝低头看着拨浪鼓，提醒弟弟：“宝宝，不能吃。”"
        self.scene["Plot"] = "云宝提醒弟弟别把玩具放进嘴里。"
        result = self.render()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("云宝：宝宝，不能吃。", self.output.read_text(encoding="utf-8"))

    def test_a_question_is_not_a_full_name_declaration(self):
        self.dialogue.update(PeopleId=CHILD, Content="我的真名是什么？")
        result = self.render()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("云宝：我的真名是什么？", self.output.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
