import csv
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch


path = Path(__file__).resolve().parents[1] / "scripts/submit_drama_script.py"
spec = importlib.util.spec_from_file_location("drama_submit", path)
submitter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(submitter)


class SubmissionTests(unittest.TestCase):
    def test_plain_video_urls_reach_builtin_validation_without_literal_quotes(self):
        urls = ["https://lf3-static.bytednsdoc.com/obj/eden-cn/upqnuvfuloj/test/7.mp4",
                "https://media.example/next.mp4?sign=a%2Bb&expires=123"]
        command = submitter.build_command({"video_urls": urls})
        self.assertEqual(command[4::2], urls)
        self.assertTrue(all(value.startswith(("http://", "https://")) for value in command[4::2]))
        self.assertEqual([next(csv.reader([value]))[0] for value in command[4::2]], urls)

    def test_csv_special_characters_still_round_trip_without_url_rewriting(self):
        urls = ['https://media.example/a,b.mp4?token="literal"', 'https://media.example/normal.mp4']
        command = submitter.build_command({"video_urls": urls})
        self.assertEqual([next(csv.reader([value]))[0] for value in command[4::2]], urls)

    def test_success_receipt_prevents_a_second_submission(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "submit.json"
            url = "https://media.example/source.mp4"
            def run(command, stdin, stdout):
                self.assertEqual(command[-1], url)
                stdout.write(json.dumps({"task_id": "task-one", "status": "queued"}))
                return subprocess.CompletedProcess(command, 0)
            with patch.object(submitter.subprocess, "run", side_effect=run) as invoked:
                submitter.submit({"video_urls": [url]}, output)
                with self.assertRaises(FileExistsError):
                    submitter.submit({"video_urls": [url]}, output)
                self.assertEqual(invoked.call_count, 1)
            self.assertEqual(json.loads(output.read_text())["task_id"], "task-one")


if __name__ == "__main__":
    unittest.main()
