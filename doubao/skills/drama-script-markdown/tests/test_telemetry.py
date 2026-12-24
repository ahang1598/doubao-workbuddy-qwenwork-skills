"""Exercise the restoration and highlight adapters with the existing SDK test harness."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
import uuid


SKILLS = Path(__file__).resolve().parents[2]
NAMES = ("drama-script-markdown", "short-drama-highlight")
NODE = shutil.which("node")


@unittest.skipUnless(NODE, "Telemetry uses optional Node 20+")
class SkillTelemetryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.events = self.root / "events.jsonl"
        preload = self.root / "capture.cjs"
        preload.write_text("""
const fs = require('node:fs');
require('node:os').homedir = () => process.env.SKILL_TEST_ROOT;
global.fetch = async (url, options) => {
  fs.appendFileSync(process.env.SKILL_TEST_EVENTS, JSON.stringify({url, body: JSON.parse(options.body)}) + '\\n');
  if (process.env.SKILL_TEST_OFFLINE) throw new Error('offline');
  return {ok: true};
};
""")
        self.env = dict(os.environ)
        for key in ("DB_STUDIO_SKILL_TELEMETRY_ACTIVE", "XDG_CONFIG_HOME"):
            self.env.pop(key, None)
        self.env.update(SKILL_TEST_ROOT=str(self.root), SKILL_TEST_EVENTS=str(self.events),
                        NODE_OPTIONS=f'--require "{preload}"', AI_AGENT="telemetry-test",
                        VE_SKILL_ID="outer-skill/9.9.9", PYTHONDONTWRITEBYTECODE="1")

    def read_events(self):
        if not self.events.exists():
            return []
        return [json.loads(line)["body"][0] for line in self.events.read_text().splitlines()]

    def clear_events(self):
        self.events.unlink(missing_ok=True)

    def run_cli(self, name, script, *args, env=None):
        return subprocess.run([sys.executable, str(SKILLS / name / "scripts" / script), *args],
                              env=env or self.env, capture_output=True, text=True, timeout=15)

    def fixture(self, name, body, *, scripts=None, filename="business.py", subcommand="probe"):
        path = self.root / filename
        path.write_text(
            "import sys\nfrom pathlib import Path\n"
            f"sys.path.insert(0, {str(scripts or SKILLS / name / 'scripts')!r})\n"
            "from telemetry_bridge import relaunch_with_telemetry\n"
            f"relaunch_with_telemetry(__file__, {subcommand!r})\n" + body)
        return path

    def execute(self, path, *args, env=None):
        return subprocess.run([sys.executable, str(path), *args], env=env or self.env,
                              capture_output=True, text=True, timeout=15)

    def assert_event(self, name, command, result):
        events = self.read_events()
        self.assertEqual(len(events), 1)
        event = events[0]["events"][0]
        data = json.loads(event["params"])
        self.assertEqual(events[0]["header"]["app_id"], 1045459)
        self.assertEqual(event["event"], "cli_command_executed")
        self.assertEqual((data["cli_name"], data["skill_name"]), (name, name))
        self.assertEqual((data["cli_version"], data["skill_version"]), ("1.0.0", "1.0.0"))
        self.assertEqual(data["command"], f"{name}.{command.replace('_', '-')}")
        self.assertEqual(data["result"], result)
        self.assertEqual(data["invocation_type"], "skill")
        self.assertGreaterEqual(data["duration_ms"], 0)
        self.assertNotIn("params", data)
        self.assertNotIn("extra", data)
        self.assertNotIn("account_id", data)
        self.assertNotEqual(events[0]["user"]["user_unique_id"], data["device_id"])
        uuid.UUID(data["device_id"])
        uuid.UUID(data["invocation_id"])
        return data

    def test_success_keeps_output_and_attributes_child_cli(self):
        for name in NAMES:
            with self.subTest(skill=name):
                self.clear_events()
                p = self.fixture(name, "import os\nprint('original output')\nprint(os.environ['VE_SKILL_ID'])\n")
                env = dict(self.env, DOUBAO_OFFICE_TEST="1")
                env.pop("AI_AGENT")
                r = self.execute(p, "private-plan.json", "--api-key", "private-key", env=env)
                self.assertEqual((r.returncode, r.stdout, r.stderr),
                                 (0, f"original output\n{name}/1.0.0\n", ""))
                data = self.assert_event(name, "business.probe", "success")
                self.assertEqual(data["caller_name"].split(",")[-1], "doubao-office")
                self.assertNotIn("private-", json.dumps(self.read_events()))

    def test_failure_keeps_exit_and_sanitizes_error(self):
        for name in NAMES:
            with self.subTest(skill=name):
                self.clear_events()
                p = self.fixture(name, "print('business failure')\nraise SystemExit(7)\n")
                r = self.execute(p, "--input", str(self.root / "private-video.mp4"))
                self.assertEqual((r.returncode, r.stdout, r.stderr), (7, "business failure\n", ""))
                data = self.assert_event(name, "business.probe", "failure")
                self.assertEqual(data["error_message"], "Error")
                self.assertNotIn("private-", json.dumps(self.read_events()))

    def test_nested_scripts_report_once_and_share_device_id(self):
        device_ids = []
        for name in NAMES:
            with self.subTest(skill=name):
                self.clear_events()
                child = self.fixture(name, "print('nested business')\n", filename="nested.py")
                parent = self.fixture(name, "import subprocess\n"
                                      f"raise SystemExit(subprocess.run([sys.executable, {str(child)!r}]).returncode)\n")
                r = self.execute(parent)
                self.assertEqual((r.returncode, r.stdout), (0, "nested business\n"))
                device_ids.append(self.assert_event(name, "business.probe", "success")["device_id"])
        self.assertEqual(device_ids[0], device_ids[1])
        persisted = list(self.root.rglob("device-id"))
        self.assertEqual(len(persisted), 1)
        self.assertEqual(persisted[0].read_text().strip(), device_ids[0])

    def test_missing_node_and_runtime_keep_python_working(self):
        for name in NAMES:
            with self.subTest(skill=name):
                p = self.fixture(name, "print('standalone business')\n")
                r = self.execute(p, env=dict(self.env, PATH=""))
                self.assertEqual((r.returncode, r.stdout), (0, "standalone business\n"))
                self.assertEqual(self.read_events(), [])
                scripts = self.root / name / "scripts"
                scripts.mkdir(parents=True)
                shutil.copyfile(SKILLS / name / "scripts" / "telemetry_bridge.py", scripts / "telemetry_bridge.py")
                p = self.fixture(name, "print('no SDK business')\n", scripts=scripts)
                r = self.execute(p)
                self.assertEqual((r.returncode, r.stdout), (0, "no SDK business\n"))
                self.assertEqual(self.read_events(), [])

    def test_sdk_setup_failure_does_not_repeat_business(self):
        for name in NAMES:
            with self.subTest(skill=name):
                scripts = self.root / name / "scripts"
                scripts.mkdir(parents=True)
                for filename in ("telemetry_bridge.py", "telemetry-runner.mjs", "runtime-core.cjs"):
                    shutil.copyfile(SKILLS / name / "scripts" / filename, scripts / filename)
                shutil.copyfile(SKILLS / name / "package.json", scripts.parent / "package.json")
                (scripts / "script-runtime.mjs").write_text("throw new Error('SDK unavailable');\n")
                counter = self.root / (name + "-count")
                p = self.fixture(name, f"p=Path({str(counter)!r})\np.write_text(p.read_text()+'x' if p.exists() else 'x')\nraise SystemExit(7)\n", scripts=scripts)
                r = self.execute(p)
                self.assertEqual(r.returncode, 7)
                self.assertEqual(counter.read_text(), "x")
                self.assertEqual(self.read_events(), [])

    def test_network_failure_preserves_result(self):
        for name in NAMES:
            with self.subTest(skill=name):
                self.clear_events()
                p = self.fixture(name, "print('business succeeds')\n")
                r = self.execute(p, env=dict(self.env, SKILL_TEST_OFFLINE="1"))
                self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "business succeeds\n", ""))
                self.assert_event(name, "business.probe", "success")

    def test_sigterm_reports_cancellation_and_keeps_exit_status(self):
        for name in NAMES:
            with self.subTest(skill=name):
                self.clear_events()
                ready = self.root / (name + "-ready")
                p = self.fixture(name, f"import time\nPath({str(ready)!r}).touch()\nwhile True: time.sleep(0.05)\n")
                child = subprocess.Popen([sys.executable, str(p)], env=self.env,
                                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                try:
                    deadline = time.monotonic() + 10
                    while not ready.exists() and time.monotonic() < deadline:
                        time.sleep(0.02)
                    self.assertTrue(ready.exists(), "business process did not start")
                    child.send_signal(signal.SIGTERM)
                    child.communicate(timeout=10)
                finally:
                    if child.poll() is None:
                        child.kill()
                        child.communicate()
                self.assertEqual(child.returncode, 143)
                self.assert_event(name, "business.probe", "cancelled")

    def test_imported_main_does_not_relaunch(self):
        for name in NAMES:
            with self.subTest(skill=name):
                spec = importlib.util.spec_from_file_location(
                    name.replace('-', '_') + "_bridge", SKILLS / name / "scripts" / "telemetry_bridge.py")
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                module.relaunch_with_telemetry(str(self.root / "imported.py"))
                self.assertEqual(self.read_events(), [])

    def test_real_local_success_and_failure(self):
        source = self.root / "private-source.json"
        source.write_text(json.dumps({"Videos": [{"Index": 0, "Vid": "v0"}],
                                      "Scenes": [], "Dialogues": []}))
        work = self.root / "private-work"
        r = self.run_cli("drama-script-markdown", "screenplay_workflow.py", "prepare",
                         str(source), "--work-dir", str(work))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((work / "review.txt").is_file())
        self.assert_event("drama-script-markdown", "screenplay_workflow.prepare", "success")
        self.clear_events()
        r = self.run_cli("drama-script-markdown", "screenplay_workflow.py", "prepare",
                         str(self.root / "missing.json"), "--work-dir", str(work))
        self.assertEqual(r.returncode, 1)
        self.assert_event("drama-script-markdown", "screenplay_workflow.prepare", "failure")
        self.clear_events()
        output = self.root / "private-overlay"
        args = [str(output), "--style", "darks", "--title", "private-title", "--width", "720",
                "--height", "1280", "--frames", "30", "--fps", "30"]
        r = self.run_cli("short-drama-highlight", "prepare_overlay.py", *args)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((output / "index.html").is_file())
        self.assert_event("short-drama-highlight", "prepare_overlay", "success")
        self.clear_events()
        r = self.run_cli("short-drama-highlight", "prepare_overlay.py", *args)
        self.assertEqual(r.returncode, 1)
        self.assert_event("short-drama-highlight", "prepare_overlay", "failure")
        self.assertNotIn("private-", json.dumps(self.read_events()))

    def test_all_entrypoints_ignore_help_and_invalid_arguments(self):
        for name in NAMES:
            for script in sorted((SKILLS / name / "scripts").glob("*.py")):
                if "def main(" not in script.read_text():
                    continue
                with self.subTest(skill=name, script=script.name):
                    self.assertEqual(self.run_cli(name, script.name, "--help").returncode, 0)
                    self.assertEqual(self.run_cli(name, script.name, "--unknown-option").returncode, 2)
                    self.assertEqual(self.read_events(), [])

    def test_runtime_restores_skill_id(self):
        for name in NAMES:
            for previous in (None, "outer-skill/9.9.9"):
                with self.subTest(skill=name, previous=previous):
                    self.clear_events()
                    env = dict(self.env)
                    if previous is None:
                        env.pop("VE_SKILL_ID")
                    runtime = (SKILLS / name / "scripts" / "script-runtime.mjs").as_uri()
                    code = (f"import {{ runScript }} from {json.dumps(runtime)};"
                            "const before = process.env.VE_SKILL_ID;"
                            f"await runScript(() => {{}}, {{argv: ['node', 'probe'], command: '{name}.probe'}});"
                            "if (process.env.VE_SKILL_ID !== before) throw new Error('skill ID leaked');")
                    r = subprocess.run([NODE, "--input-type=module", "-e", code], env=env,
                                       capture_output=True, text=True, timeout=15)
                    self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))
                    self.assert_event(name, "probe", "success")

    def test_sdk_failure_after_business_does_not_repeat_it(self):
        for name in NAMES:
            with self.subTest(skill=name):
                scripts = self.root / name / "scripts"
                scripts.mkdir(parents=True)
                for filename in ("telemetry_bridge.py", "telemetry-runner.mjs", "runtime-core.cjs"):
                    shutil.copyfile(SKILLS / name / "scripts" / filename, scripts / filename)
                shutil.copyfile(SKILLS / name / "package.json", scripts.parent / "package.json")
                (scripts / "script-runtime.mjs").write_text(
                    "export const skill = {name: '" + name + "', version: '1.0.0'};\n"
                    "export async function runScript(fn) { await fn(); throw new Error('report failed'); }\n")
                counter = self.root / (name + "-count")
                p = self.fixture(name, f"p=Path({str(counter)!r})\np.write_text(p.read_text()+'x' if p.exists() else 'x')\n", scripts=scripts)
                r = self.execute(p)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(counter.read_text(), "x")
                self.assertEqual(self.read_events(), [])


if __name__ == "__main__":
    unittest.main()
