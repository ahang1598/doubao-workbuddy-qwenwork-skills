import gzip
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "screenplay_workflow.py"


def reviewed_scene(scene_id, actions, dialogue_id):
    return {"source_scene_id": scene_id, "heading": "门口 未标注 内",
            "keep_action_segment_ids": actions, "keep_action_reason": "原动作已为人物可见动作，无制作描述",
            "dialogue_edits": [{"dialogue_ids": [dialogue_id], "speaker": "阿雪", "direction": "", "voice_over": False}],
            "review_notes": {"heading": "门口动作，无时间依据", "identity": "对白明确名字阿雪",
                             "dialogue": "现场普通对白，无他人插话或明确画外音"}}


class WorkflowCliTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.directory = Path(self.temporary.name)
        self.source = self.directory / "raw.json.gz"
        self.work = self.directory / "work"
        self.output = self.directory / "screenplay.md"
        self.decisions = self.directory / "decisions.json"
        self.data = {
            "Videos": [{"Index": 0, "Vid": "v0"}],
            "Scenes": [{"Id": 10, "StartTime": 0, "EndTime": 5000,
                        "People": [{"Id": "p1", "Name": "女子", "RealName": "阿雪"}],
                        "Segments": [
                            {"Id": 100, "Start": 0, "Vid": "v0", "Plot": "女子推开门。"},
                            {"Id": 101, "Start": 3000, "Vid": "v0", "Plot": "女子抬起手。"}]}],
            "Dialogues": [{"Id": 1, "VideoIndex": 0, "StartInMillis": 1000,
                           "People": "女子", "PeopleId": "p1", "Content": "我叫阿雪"}],
        }
        self.decision = {"aliases": {"女子": "阿雪"}, "scenes": [reviewed_scene(10, [100, 101], 1)],
                         "omitted_dialogue_ids": [],
                         "performance_review": {"dialogue_ids": [1], "reason": "只有一句平直自报姓名，原动作和台词无情绪转折"}}
        self.save_source()

    def save_source(self):
        with gzip.open(self.source, "wt", encoding="utf-8") as target:
            json.dump(self.data, target, ensure_ascii=False)

    def run_stage(self, stage):
        command = [sys.executable, str(SCRIPT), stage, str(self.source), "--work-dir", str(self.work)]
        if stage == "finalize":
            self.decisions.write_text(json.dumps(self.decision, ensure_ascii=False), encoding="utf-8")
            command.extend(["--decisions", str(self.decisions), "--output", str(self.output)])
        return subprocess.run(command, capture_output=True, text=True)

    def prepare(self):
        result = self.run_stage("prepare")
        self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def test_review_once_and_summary_only_delivery(self):
        result = self.prepare()
        self.assertIn('"RealName":"阿雪"', result.stdout)
        self.assertIn("pid=p1", result.stdout)
        self.assertIn("D[1]", result.stdout)
        result = self.run_stage("finalize")
        self.assertEqual(result.returncode, 0, result.stderr)
        summary = json.loads(result.stdout)
        self.assertEqual(summary["actions"], {"expected": 2, "kept": 2, "omitted": 0})
        self.assertEqual(summary["dialogues"]["kept"], 1)
        self.assertNotIn("我叫阿雪", result.stdout)
        self.assertIn("阿雪：我叫阿雪。", self.output.read_text())

    def test_missing_action_from_split_is_rejected(self):
        self.prepare()
        self.decision["scenes"][0].update(include_action_segment_ids=[100], include_dialogue_ids=[1])
        result = self.run_stage("finalize")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("101", result.stderr)
        self.assertFalse(self.output.exists())

    def test_duplicate_action_from_split_is_rejected(self):
        self.prepare()
        self.decision["scenes"].append({"source_scene_id": 10, "heading": "门口 未标注 内",
                                        "include_action_segment_ids": [101], "include_dialogue_ids": []})
        result = self.run_stage("finalize")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("重复或无效", result.stderr)

    def test_explicit_action_omission_requires_reason(self):
        self.prepare()
        self.decision["scenes"][0]["action_edits"] = [{"action_segment_ids": [101], "omit": True}]
        result = self.run_stage("finalize")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("reason", result.stderr)
        self.decision["scenes"][0]["action_edits"][0]["reason"] = "重复画面"
        self.decision["scenes"][0]["keep_action_segment_ids"] = [100]
        result = self.run_stage("finalize")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["actions"]["omitted"], 1)

    def test_reordered_actions_from_split_are_rejected(self):
        self.prepare()
        self.decision["scenes"] = [
            {"source_scene_id": 10, "heading": "门口 未标注 内",
             "include_action_segment_ids": [101], "include_dialogue_ids": []},
            {"source_scene_id": 10, "heading": "门口 未标注 内",
             "include_action_segment_ids": [100], "include_dialogue_ids": [1]}]
        result = self.run_stage("finalize")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("动作须沿用基线顺序", result.stderr)

    def test_changed_dialogue_text_is_rejected(self):
        self.prepare()
        self.decision["scenes"][0]["dialogue_edits"] = [{"dialogue_ids": [1], "text": "我叫阿霜"}]
        result = self.run_stage("finalize")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("改动了原话", result.stderr)
        self.assertFalse(self.output.exists())

    def test_changed_source_and_baseline_are_rejected(self):
        self.prepare()
        self.data["Dialogues"][0]["Content"] = "改动"
        self.save_source()
        result = self.run_stage("finalize")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("原始结果已改变", result.stderr)
        self.prepare()
        (self.work / "baseline.json").write_text("{}")
        result = self.run_stage("finalize")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("基线已改变", result.stderr)

    def test_multiple_videos_and_missing_decision(self):
        self.data["Videos"].append({"Index": 1, "Vid": "v1"})
        self.data["Scenes"].append({"Id": 20, "StartTime": 5000, "EndTime": 10000,
                                    "Segments": [{"Id": 200, "Start": 5000, "Vid": "v1", "Plot": "阿雪走出门。"}]})
        self.data["Dialogues"].append({"Id": 2, "VideoIndex": 1, "StartInMillis": 6000,
                                      "People": "女子", "Content": "走吧"})
        self.save_source()
        self.prepare()
        self.decision = {"aliases": {"女子": "阿雪"}, "episodes": [
            {"video_index": 0, "scenes": self.decision["scenes"], "performance_review": self.decision["performance_review"]},
            {"video_index": 1, "scenes": [reviewed_scene(20, [200], 2)],
             "performance_review": {"dialogue_ids": [2], "reason": "一句平直招呼，无情绪依据"}}]}
        result = self.run_stage("finalize")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["dialogues"]["kept"], 2)
        self.assertIn("### 第2集", self.output.read_text())
        self.decision["episodes"].pop()
        result = self.run_stage("finalize")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stderr)["status"], "failed")

    def test_heading_only_decisions_cannot_be_delivered(self):
        self.prepare()
        self.decision = {"scenes": [{"source_scene_id": 10, "heading": "门口 未标注 内"}]}
        result = self.run_stage("finalize")
        self.assertNotEqual(result.returncode, 0)
        issue_codes = {item["code"] for item in json.loads(result.stderr)["issues"]}
        self.assertIn("unfinished_action_review", issue_codes)
        self.assertIn("unfinished_dialogue_review", issue_codes)
        self.assertFalse(self.output.exists())

    def test_reviewed_raw_music_and_camera_prose_is_rejected(self):
        self.data["Scenes"][0]["Segments"][0]["Plot"] = "镜头给到女子的特写，背景音乐响起，女子推开门。"
        self.save_source()
        self.prepare()
        result = self.run_stage("finalize")
        self.assertNotEqual(result.returncode, 0)
        issues = json.loads(result.stderr)["issues"]
        self.assertTrue(any(item["code"] == "production_commentary" and item["ids"] == [100] for item in issues))
        self.assertFalse(self.output.exists())
        self.decision["scenes"][0]["keep_action_segment_ids"] = [101]
        self.decision["scenes"][0]["action_edits"] = [{"action_segment_ids": [100], "action": "女子推开门。"}]
        result = self.run_stage("finalize")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("背景音乐", self.output.read_text())

    def test_real_environment_sound_is_preserved(self):
        self.data["Scenes"][0]["Segments"][0]["Plot"] = "门外传来枪声，女子推开门。"
        self.save_source()
        self.prepare()
        result = self.run_stage("finalize")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("枪声", self.output.read_text())

    def test_missing_performance_review_is_not_silently_accepted(self):
        self.prepare()
        self.decision.pop("performance_review")
        result = self.run_stage("finalize")
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(any(item["code"] == "performance_review_required"
                            for item in json.loads(result.stderr)["issues"]))

    def test_alias_does_not_change_role_noun_inside_authored_action(self):
        self.prepare()
        self.decision["aliases"] = {"国相": "秦高"}
        self.decision["scenes"][0]["people"] = ["国相"]
        self.decision["scenes"][0]["keep_action_segment_ids"] = [101]
        self.decision["scenes"][0]["action_edits"] = [
            {"action_segment_ids": [100], "action": "秦高自称国相，挥手示意。"}]
        self.decision["scenes"][0]["dialogue_edits"][0].update(speaker="国相", direction="自称国相")
        result = self.run_stage("finalize")
        self.assertEqual(result.returncode, 0, result.stderr)
        text = self.output.read_text()
        self.assertIn("秦高自称国相", text)
        self.assertIn("秦高：（自称国相）", text)
        self.assertIn("**人物：秦高**", text)
        self.assertNotIn("自称秦高", text)

    def test_voice_over_requires_sentence_specific_basis(self):
        self.data["Dialogues"][0]["VoiceDesc"] = "明确画外配音"
        self.save_source()
        self.prepare()
        self.decision["scenes"][0]["dialogue_edits"][0]["voice_over"] = True
        result = self.run_stage("finalize")
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(any(item["code"] == "missing_voice_over_basis"
                            for item in json.loads(result.stderr)["issues"]))
        self.decision["scenes"][0]["dialogue_edits"][0]["voice_over_reason"] = "D[1] 声音说明画外配音，无现场开口描写"
        result = self.run_stage("finalize")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_camera_facing_prose_is_rejected(self):
        self.data["Scenes"][0]["Segments"][0]["Plot"] = "女子转头对镜头微笑。"
        self.save_source()
        self.prepare()
        result = self.run_stage("finalize")
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(any(item["code"] == "production_commentary"
                            for item in json.loads(result.stderr)["issues"]))


if __name__ == "__main__":
    unittest.main()
