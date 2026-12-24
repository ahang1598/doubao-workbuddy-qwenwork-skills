"""Verify timing and submission safety for the drama script Skill entry point."""

from contextlib import redirect_stdout
from datetime import datetime, timezone
from decimal import Decimal
import fcntl
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import poll_drama_script as poller
import run_drama_script as workflow


class TaskDeadlineTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.work = Path(directory.name)
        self.request = {"video_urls": ["https://example.test/01.mp4", "https://example.test/02.mp4"]}
        self.accepted = 10_000_000_000_000
        self.budget = 6_000_000_000_000
        self.retry_delay = 17_000_000_000
        self.submissions = []

    def submit(self, request, path, *, echo=False):
        self.submissions.append(request)
        task_id = "first" if path.name == "submit.json" else "retry"
        timestamp = self.accepted if task_id == "first" else self.accepted + self.budget + self.retry_delay
        receipt = {"task_id": task_id}
        path.write_text(json.dumps(receipt), encoding="utf-8")
        os.utime(path, ns=(timestamp, timestamp))
        return receipt

    def start_batch(self, durations=(Decimal("600.123"), Decimal("599.877"))):
        duration_by_url = dict(zip(self.request["video_urls"], durations))
        with patch.object(workflow, "probe_duration", side_effect=duration_by_url.__getitem__), \
                patch.object(workflow, "submit", side_effect=self.submit), \
                patch.object(poller.time, "time_ns", return_value=self.accepted):
            return workflow.run_round(self.request, self.work, 1)

    def run_at(self, when, *responses):
        with patch.object(poller.time, "time_ns", return_value=when), \
                patch.object(poller.time, "sleep"), \
                patch.object(poller, "query_task", side_effect=responses), \
                patch.object(workflow, "submit", side_effect=self.submit):
            return workflow.run_round(self.request, self.work, 1)

    def test_one_minute_batch_uses_five_minutes_for_progress_and_retry(self):
        self.request["video_urls"] = self.request["video_urls"][:1]
        self.budget = 300_000_000_000
        submitted = self.start_batch(durations=(Decimal("60"),))
        self.assertEqual(submitted["wait_ns"], self.budget)
        running = {"task_id": "first", "status": "running"}
        for elapsed, percent in ((60_000_000_000, 20), (self.budget - 1, 99)):
            with patch.object(poller.time, "monotonic", side_effect=[0, 0, 2, 2]):
                result = self.run_at(self.accepted + elapsed, running)
            self.assertEqual((result["next_action"], result["task_id"]), ("continue", "first"))
            self.assertEqual(result["estimated_progress_percent"], percent)
        self.assertEqual(self.submissions, [self.request])

        result = self.run_at(self.accepted + self.budget, {**running, "status": "queued"})
        self.assertEqual((result["task_id"], result["original_task_id"]), ("retry", "first"))
        self.assertEqual(result["elapsed_seconds"], 0)
        self.assertEqual(result["estimated_progress_percent"], 0)

    def test_20_minute_batch_does_not_retry_one_nanosecond_before_deadline(self):
        submitted = self.start_batch()
        self.assertEqual(submitted["wait_ns"], self.budget)
        self.assertEqual(submitted["input_total_duration_seconds"], 1200)
        self.assertEqual(submitted["estimated_processing_seconds"], 6000)
        self.assertEqual(submitted["estimated_progress_percent"], 0)
        result = self.run_at(self.accepted + self.budget - 1,
                             {"task_id": "first", "status": "running"},
                             {"task_id": "first", "status": "completed"})
        self.assertEqual(result["next_action"], "completed")
        self.assertEqual(result["estimated_progress_percent"], 100)
        self.assertEqual(result["submitted_at"], submitted["submitted_at"])
        self.assertEqual(self.submissions, [self.request])

    def test_deadline_rechecks_and_creates_at_most_one_new_task(self):
        submitted = self.start_batch()
        queued = {"task_id": "first", "status": "queued"}
        first_deadline = self.accepted + self.budget
        result = self.run_at(first_deadline, queued)
        self.assertEqual((result["task_id"], result["original_task_id"]), ("retry", "first"))
        accepted_retry = datetime.fromtimestamp((first_deadline + self.retry_delay) / 1e9, timezone.utc)
        self.assertEqual(result["submitted_at"], accepted_retry.isoformat(timespec="milliseconds"))
        self.assertNotEqual(result["submitted_at"], submitted["submitted_at"])
        self.assertEqual(result["elapsed_seconds"], 0)
        self.assertEqual(result["estimated_progress_percent"], 0)
        self.assertEqual(result["input_total_duration_seconds"], submitted["input_total_duration_seconds"])
        self.assertEqual(self.submissions[1]["video_urls"], self.request["video_urls"])
        self.assertIn("client_token", self.submissions[1])

        running = {"task_id": "retry", "status": "running"}
        second_deadline = first_deadline + self.retry_delay + self.budget
        with patch.object(poller.time, "monotonic", side_effect=[0, 0, 2, 2]):
            result = self.run_at(second_deadline - 1, running)
        self.assertEqual(result["next_action"], "continue")
        result = self.run_at(second_deadline, running)
        self.assertEqual(result["next_action"], "expired")
        self.assertEqual((result["task_id"], result["original_task_id"]), ("retry", "first"))
        self.assertIn("请停止本地轮询", poller.agent_receipt(result)["message"])
        self.assertEqual(self.run_at(second_deadline + 10, running)["next_action"], "expired")
        self.assertEqual(len(self.submissions), 2)

    def test_pending_estimate_stays_at_99_until_a_state_change(self):
        submitted = self.start_batch()
        running = {"task_id": "first", "status": "running"}
        with patch.object(poller.time, "monotonic", side_effect=[0, 0, 2, 2]):
            result = self.run_at(self.accepted + self.budget - 1, running)
        self.assertEqual(result["estimated_progress_percent"], 99)
        self.assertIn("处理进度 99%", poller.describe_round(result))
        self.assertIn("立即用原命令前台续查一轮", poller.describe_round(result))

        with patch.object(poller.time, "monotonic", side_effect=[0, 0, 2, 2]):
            result = self.run_at(self.accepted + self.budget, poller.QueryError("query_timeout"))
        self.assertEqual(result["next_action"], "continue")
        self.assertEqual(result["estimated_progress_percent"], 99)
        self.assertEqual(result["submitted_at"], submitted["submitted_at"])
        self.assertEqual(poller.agent_receipt(result)["query_error"], "query_timeout")
        self.assertEqual(self.submissions, [self.request])

    def test_pending_reply_only_exposes_continuation_fields(self):
        submitted = self.start_batch()
        self.assertEqual(poller.agent_receipt(submitted)["input_total_duration_seconds"], 1200)
        running = {"task_id": "first", "status": "running", "request_id": "query-request"}
        with patch.object(poller.time, "monotonic", side_effect=[0, 0, 2, 2]):
            result = self.run_at(self.accepted + 244_000_000_000, running)
        output = poller.agent_receipt(result)
        self.assertEqual(output, {
            "next_action": "continue",
            "task_id": "first",
            "status": "running",
            "estimated_progress_percent": 4,
            "message": "处理进度 4%。请立即用原命令前台续查一轮。",
        })
        self.assertEqual(json.loads((self.work / "poll.json").read_text())["result"], running)

        completed = {"task_id": "first", "status": "completed", "result_url": "https://example.test/result"}
        result = self.run_at(self.accepted + 245_000_000_000, completed)
        output = poller.agent_receipt(result)
        self.assertEqual(output["result"], completed)
        self.assertEqual(output["message"], "处理进度 100%。请读取结果链接并下载原始结果。")

    def test_failed_reply_keeps_media_status_and_error(self):
        self.start_batch()
        canceled = {"task_id": "first", "status": "canceled", "error": {"code": "task_canceled"}}
        output = poller.agent_receipt(self.run_at(self.accepted, canceled))
        self.assertEqual(output["next_action"], "failed")
        self.assertEqual(output["status"], "canceled")
        self.assertEqual(output["result"], canceled)
        self.assertEqual(output["message"], "请报告任务的实际失败或取消状态，以及可用的错误信息。")

    def test_legacy_wait_budget_is_upgraded_once_without_resubmitting(self):
        self.start_batch()
        state_path = self.work / "task-budget.json"
        state = json.loads(state_path.read_text(encoding="utf-8"))
        del state["input_total_duration_seconds"]
        legacy_budget = 3_600_000_000_000
        state["wait_ns"] = legacy_budget
        state_path.write_text(json.dumps(state), encoding="utf-8")
        running = {"task_id": "first", "status": "running"}
        for _ in range(2):
            with patch.object(poller.time, "monotonic", side_effect=[0, 0, 2, 2]):
                result = self.run_at(self.accepted + legacy_budget, running)
            self.assertEqual(result["estimated_progress_percent"], 60)
            self.assertEqual(result["input_total_duration_seconds"], 1200)
            self.assertEqual(json.loads(state_path.read_text(encoding="utf-8"))["wait_ns"], self.budget)
        self.assertEqual(self.submissions, [self.request])

    def test_query_error_at_deadline_does_not_use_previous_pending_status(self):
        self.start_batch()
        result = self.run_at(self.accepted + self.budget,
                             poller.QueryError("query_timeout"),
                             {"task_id": "first", "status": "completed"})
        self.assertEqual(result["next_action"], "completed")
        self.assertEqual(len(self.submissions), 1)

    def test_missing_duration_keeps_polling_original_task(self):
        submitted = self.start_batch(durations=(Decimal("600.123"), None))
        self.assertIsNone(submitted["wait_ns"])
        self.assertIsNone(submitted["estimated_progress_percent"])
        self.assertEqual(submitted["duration_probe_failed_count"], 1)
        self.assertEqual(poller.describe_round(submitted), "处理进度暂不可用。请立即用原命令前台续查一轮。")
        result = self.run_at(self.accepted + 100 * self.budget,
                             {"task_id": "first", "status": "running"},
                             {"task_id": "first", "status": "completed"})
        self.assertEqual(result["next_action"], "completed")
        self.assertEqual(len(self.submissions), 1)

    def test_exactly_300_minutes_can_submit(self):
        self.request["video_urls"].append("https://example.test/03.mp4")
        result = self.start_batch(durations=(Decimal("6000"),) * 3)
        self.assertEqual(result["wait_ns"], 90_000_000_000_000)
        self.assertEqual(self.submissions, [self.request])

    def test_over_300_minutes_returns_input_durations_without_submitting(self):
        self.request["video_urls"].append("https://example.test/03.mp4")
        durations = (Decimal("6000"), Decimal("6000.001"), Decimal("6000"))
        result = self.start_batch(durations)
        self.assertEqual(result, {
            "next_action": "split_required",
            "video_durations_seconds": ["6000", "6000.001", "6000"],
        })
        self.assertIn("视频总时长超过 300 分钟", poller.agent_receipt(result)["message"])
        self.assertEqual(self.submissions, [])
        self.assertFalse((self.work / "submit.json").exists())

    def test_over_100_videos_blocks_before_probing_or_submitting(self):
        self.request["video_urls"] = [self.request["video_urls"][0]] * 101
        request_path = self.work / "request.json"
        request_path.write_text(json.dumps(self.request), encoding="utf-8")
        with patch.object(workflow, "probe_durations") as probe, patch.object(workflow, "submit") as submit, \
                patch.object(sys, "argv", ["run_drama_script.py", str(request_path)]), \
                redirect_stdout(StringIO()) as stdout:
            self.assertEqual(workflow.main(), 1)
        probe.assert_not_called()
        submit.assert_not_called()
        self.assertEqual(json.loads(stdout.getvalue()), {
            "next_action": "blocked",
            "detail": "video_urls 超过 100 项上限",
            "max_video_count": 100,
            "message": "视频数量超过 100 个。请按原顺序拆批，每批使用独立目录。",
        })

    def test_interrupted_retry_with_empty_receipt_blocks_another_submission(self):
        self.start_batch()
        (self.work / "retry-submit.json").touch()
        result = self.run_at(self.accepted + self.budget)
        self.assertEqual(result["next_action"], "blocked")
        self.assertTrue(result["retry_attempted"])
        self.assertIn("请保留回执并核实受理状态", poller.agent_receipt(result)["message"])
        self.assertEqual(len(self.submissions), 1)

    def test_existing_legacy_receipt_blocks_submit_via_managed_entry_point(self):
        (self.work / "submit.json").write_text('{"task_id":"legacy"}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "已有提交回执"):
            self.run_at(self.accepted + self.budget)
        self.assertEqual(self.submissions, [])

    def test_concurrent_process_cannot_enter_active_work_directory(self):
        request_path = self.work / "request.json"
        request_path.write_text(json.dumps(self.request), encoding="utf-8")
        with (self.work / ".drama-script.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            result = subprocess.run([sys.executable, str(SCRIPTS / "run_drama_script.py"), str(request_path)],
                                    capture_output=True, text=True, check=True, timeout=5)
        receipt = json.loads(result.stdout)
        self.assertEqual(receipt["next_action"], "busy")
        self.assertEqual(list(receipt)[-1], "message")
        self.assertIn("等它结束，再用原命令前台续查", receipt["message"])
        self.assertFalse((self.work / "submit.json").exists())

    def test_duration_probe_accepts_metadata_envelope_and_decimal_strings(self):
        payload = {"result": {"format_meta": {"duration": "11.25"}, "video_stream_meta": {"duration": "11"}}}
        with patch.object(workflow, "probe_json", return_value=payload) as probe:
            self.assertEqual(workflow.probe_duration(self.request["video_urls"][0]), Decimal("11.25"))
        probe.assert_called_once()

    def test_duration_probe_falls_back_to_ffprobe(self):
        asset = self.request["video_urls"][0]
        invalid = {"format_meta": {"duration": "N/A"}, "video_stream_meta": {}}
        fallback = {"format": {"duration": "13.25"}, "streams": [{"codec_type": "video", "duration": "13.2"}]}
        with patch.object(workflow, "probe_json", side_effect=[invalid, fallback]) as probe:
            self.assertEqual(workflow.probe_duration(asset), Decimal("13.25"))
        self.assertEqual([call.args[0][0] for call in probe.call_args_list], ["mediakit-cli", "ffprobe"])
        self.assertEqual(probe.call_args.args[0][-1], asset)


if __name__ == "__main__":
    unittest.main()
