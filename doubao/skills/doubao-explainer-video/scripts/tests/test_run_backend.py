"""Routing/receipt tests with explicit fake children, never claimed as renders."""
from __future__ import annotations

import json
import os
from pathlib import Path
import struct
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import run_backend as run

from release_manifest import RELEASE_ID
RELEASE = RELEASE_ID


def write_json(file, data):
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps(data), encoding="utf-8")


def fake_png(file, width=64, height=36):
    # Header-only test artifact; the wrapper checks identity/header, not pixel
    # decoding or visual quality. This fixture is deliberately not a real PNG.
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", width, height))


def fake_mp4(file, payload=b"fake child output"):
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(struct.pack(">I", 24) + b"ftypisom" + payload)


class BackendRunTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="run-backend-test-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.skill = self.root / "skill"
        self.project = self.root / "project"
        self.project.mkdir()
        self.calls = []

    def fixture(self, backend):
        entry = run.ENTRYPOINTS[backend]
        source = self.skill / (run.BACKENDS[backend].get("runtime") or run.BACKENDS[backend]["template"]) / entry
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_text("// fixture entry, never actually executed\n", encoding="utf-8")
        project_entry = self.project / entry
        project_entry.parent.mkdir(parents=True, exist_ok=True)
        project_entry.write_bytes(source.read_bytes())
        write_json(self.project / "package.json", {"codeVideoBackend": backend})
        write_json(self.project / "render-profile.json", {"mode": "preview"})
        if backend == "remotion":
            write_json(self.project / "video-plan.json", {"video": {"width": 64, "height": 36, "fps": 24}})
        else:
            write_json(self.project / "video-config.json", {"width": 64, "height": 36, "fps": 24, "frames": 2})

    def audit(self, skill, backend, *, expected_release, capability=None):
        self.assertEqual(skill, self.skill)
        self.assertEqual(expected_release, RELEASE)
        return {"releaseId": RELEASE, 'capability': capability, "sourceRoot": str(self.skill), "entrySha256": "entry", "manifestSha256": "manifest"}

    def check(self, backend, project, **kwargs):
        self.assertEqual(project, self.project)
        self.assertEqual(kwargs["expected_release"], RELEASE)
        return {"backend": backend, 'capability': kwargs.get('capability'), "allPresent": True,
                "projectIdentity": {"projectMode": "release-initialized", 'backend': backend, 'capability': kwargs.get('capability')}}

    def call(self, backend, **kwargs):
        with patch.object(run.shutil, "which", side_effect=lambda name: str(name)):
            return run.run_backend(backend, self.project, expected_release=RELEASE, skill_root=self.skill,
                                   auditor=self.audit, checker=self.check, **kwargs)

    def child(self, backend, *, stale=False, bad_backend=False, bad_run_id=False):
        def execute(command, **kwargs):
            self.calls.append((command, kwargs))
            if stale:
                return SimpleNamespace(returncode=0)
            settings = {"width": 64, "height": 36, "fps": 24, "frames": 2}
            if backend in run.BROWSER_BACKENDS:
                output = next(arg.split("=", 1)[1] for arg in command if arg.startswith("--out="))
                run_id = next(arg.split("=", 1)[1] for arg in command if arg.startswith("--run-id="))
                range_arg = next((arg.split("=", 1)[1] for arg in command if arg.startswith("--frames=")), "0-1")
                start, end = map(int, range_arg.split("-"))
                directory = self.project / output
                for i in range(start, end + 1):
                    fake_png(directory / f"frames/frame-{i:06d}.png")
                sources = run.source_hashes(self.project, run.CONFIG_FILES)
                receipt = {"schemaVersion": 2, "runId": "wrong" if bad_run_id else run_id,
                           "requestedBackend": backend, "backend": "remotion" if bad_backend else backend,
                           "status": "frames-only", "format": "png-sequence", "width": 64, "height": 36,
                           "fps": 24, "startFrame": start, "endFrame": end, "frameCount": end - start + 1,
                           "framePattern": "frames/frame-%06d.png",
                           "backendEvidence": {"method": "esbuild-metafile", "requiredPackage": backend, "requiredPackageIncluded": True},
                           "fingerprints": {"configSha256": sources["video-config.json"], "packageJsonSha256": sources["package.json"]}}
                write_json(directory / "render-result.json", receipt)
            elif backend == "native-canvas" and "--frames-only" in command:
                for i in range(2):
                    fake_png(self.project / f"out/frames/frame-{i:06d}.png")
                write_json(self.project / "out/frames/frames-manifest.json", {"backend": backend, **settings, "pattern": "frame-%06d.png", "startNumber": 0})
                write_json(self.project / "out/render-result.json", {"backend": backend, "status": "frames-only", "framesRendered": 2})
            elif backend == "remotion":
                target = run.planned_video_path(self.project, backend)
                fake_mp4(target)
                write_json(self.project / "diagnostics/render-latest.json", {"runId": "child-run", "status": "command-complete", "stage": "complete", "helpRequested": False, "forwardedArgumentsCount": 0, "plannedVideo": settings,
                    'metadataVerified': True, 'actual': settings, 'output': str(target.relative_to(self.project))})
            else:
                fake_mp4(self.project / "out/video.mp4")
                write_json(self.project / "out/render-result.json", {"backend": "remotion" if bad_backend else backend, "status": "complete", "output": "out/video.mp4", "metadataVerified": True, "actual": settings})
            return SimpleNamespace(returncode=0)
        return execute

    def test_every_backend_uses_its_selected_entrypoint_and_produces_distinct_evidence(self):
        self.assertEqual(set(run.BACKENDS), {'svg-canvas', 'remotion', 'p5', 'three', 'manim', 'native-canvas'})
        for backend in run.BACKENDS:
            with self.subTest(backend=backend):
                self.fixture(backend)
                result = self.call(backend, runner=self.child(backend))
                command, options = self.calls[-1]
                self.assertEqual(command[1], run.ENTRYPOINTS[backend])
                self.assertEqual(result["requestedBackend"], backend)
                self.assertEqual(result["executedBackend"], backend)
                self.assertEqual(result["expectedRelease"], RELEASE_ID)
                self.assertEqual(result["releaseId"], RELEASE_ID)
                self.assertTrue(result["renderExecuted"])
                self.assertTrue(result["artifactProduced"])
                self.assertFalse(result["visualReviewPerformed"])
                self.assertEqual(result["status"], "frames-produced" if backend in run.BROWSER_BACKENDS else "video-produced")
                self.assertEqual(options["cwd"], str(self.project))
                self.assertIs(options["check"], False)
                stored = json.loads((self.project / "out/backend-runs" / (result["runId"] + ".json")).read_text())
                self.assertEqual(stored["command"], command)
        self.assertEqual(len(list((self.project / "out/backend-runs").glob("*.json"))), len(run.BACKENDS) + 1)

    def test_removed_backend_never_audits_probes_or_dispatches(self):
        auditor, checker, runner = Mock(), Mock(), Mock()
        with patch.object(run.shutil, 'which') as probe, self.assertRaisesRegex(run.RunError, 'UNKNOWN_BACKEND') as raised:
            run.run_backend('blender', self.project, expected_release=RELEASE, skill_root=self.skill,
                            auditor=auditor, checker=checker, runner=runner)
        auditor.assert_not_called()
        checker.assert_not_called()
        runner.assert_not_called()
        probe.assert_not_called()
        self.assertFalse(raised.exception.record['renderExecuted'])
        self.assertIsNone(raised.exception.record['executedBackend'])

    def test_browser_range_and_native_frames_only_do_not_turn_into_remotion(self):
        self.fixture("p5")
        result = self.call("p5", frames="1-1", frames_only=True, runner=self.child("p5"))
        self.assertEqual(len(result["artifacts"]), 1)
        self.assertIn("--frames=1-1", result["command"])
        self.assertNotIn("--frames-only", result["command"])
        self.fixture("native-canvas")
        result = self.call("native-canvas", frames_only=True, runner=self.child("native-canvas"))
        self.assertIn("--frames-only", result["command"])
        self.assertEqual(result["status"], "frames-produced")

    def test_dry_run_never_dispatches_or_writes_a_success_record(self):
        self.fixture("three")
        result = self.call("three", dry_run=True, runner=lambda *a, **k: self.fail("must not render"))
        self.assertEqual(result["status"], "dry-run")
        self.assertFalse(result["renderExecuted"])
        self.assertFalse(result["recordWritten"])
        self.assertFalse((self.project / "out").exists())

    def test_all_routes_reject_low_resolution_before_dependency_checks(self):
        for backend in run.BACKENDS:
            with self.subTest(backend=backend):
                self.fixture(backend)
                (self.project / 'render-profile.json').unlink()
                checker, runner = Mock(), Mock()
                with self.assertRaisesRegex(run.RunError, 'FINAL_RESOLUTION_TOO_LOW'):
                    run.run_backend(backend, self.project, expected_release=RELEASE, skill_root=self.skill,
                                    auditor=self.audit, checker=checker, runner=runner)
                checker.assert_not_called(); runner.assert_not_called()

    def test_preview_cannot_be_reported_as_final_delivery(self):
        self.fixture('native-canvas')
        result = self.call('native-canvas', runner=self.child('native-canvas'))
        self.assertFalse(result['deliveryReady'])
        self.assertEqual(result['renderProfile']['mode'], 'preview')

    def layout_sample(self, *, bad=False, number=0):
        return {'frame':number,'viewport':{'width':64,'height':36},
                'boxes':[{'id':'panel','x':5,'y':5,'width':54,'height':26},
                         {'id':'label','x':10,'y':26 if bad else 10,'width':40,'height':12}],
                'containments':[{'child':'label','parent':'panel','padding':2}]}

    def test_layout_failures_abort_success_and_restore_previous_movie(self):
        self.fixture('native-canvas')
        self.call('native-canvas', runner=self.child('native-canvas'))
        old=(self.project/'out/video.mp4').read_bytes()
        def bad(command, **kwargs):
            result=self.child('native-canvas')(command, **kwargs)
            fake_mp4(self.project/'out/video.mp4',b'new wrong-layout movie')
            write_json(self.project/'out/layout-frames.json',{'frames':[self.layout_sample(bad=True)]})
            return result
        with self.assertRaisesRegex(run.RunError,'LAYOUT_CHECK_FAILED'):
            self.call('native-canvas',runner=bad)
        self.assertEqual((self.project/'out/video.mp4').read_bytes(),old)

    def test_layout_reports_are_fresh_and_declared_only(self):
        self.fixture('native-canvas')
        def good(command, **kwargs):
            result=self.child('native-canvas')(command, **kwargs)
            write_json(self.project/'out/layout-frames.json',{'frames':[self.layout_sample(),self.layout_sample(number=1)]})
            return result
        result=self.call('native-canvas',runner=good)
        self.assertEqual(result['layoutValidation']['coverage'],'declared-only')
        self.assertEqual(result['layoutValidation']['checkedFrameCount'],2)
        with self.assertRaisesRegex(run.RunError,'STALE_ARTIFACT'):
            self.call('native-canvas',runner=self.child('native-canvas'))

    def test_inline_layout_checks_and_missing_coverage_are_distinct(self):
        self.assertEqual(run.verify_layout_report(self.project,{'backendEvidence':{'diagnostics':None}}, {})['status'],'not-reported')
        result=run.verify_layout_report(self.project,{'backendEvidence':{'diagnostics':{'layoutFrames':[self.layout_sample()]}}},{})
        self.assertEqual(result['status'],'passed')
        with self.assertRaisesRegex(run.RunError,'LAYOUT_NO_COVERAGE'):
            run.verify_layout_report(self.project,{'layoutFrames':[{'frame':0,'viewport':{'width':64,'height':36},'boxes':[]}]},{})
        with self.assertRaisesRegex(run.RunError,'LAYOUT_INVALID_REPORT'):
            run.verify_layout_report(self.project,{'layoutFrames':[self.layout_sample(number=100)]},{},{'frames':2})

    def test_custom_dimensions_require_an_explicit_reason(self):
        self.fixture('native-canvas')
        write_json(self.project / 'render-profile.json', {'mode': 'custom'})
        with self.assertRaisesRegex(run.RunError, 'CUSTOM_RESOLUTION_REASON_REQUIRED'):
            self.call('native-canvas', runner=Mock())
        write_json(self.project / 'render-profile.json', {'mode': 'custom', 'reason': 'User requests a 64x36 icon video'})
        result = self.call('native-canvas', runner=self.child('native-canvas'))
        self.assertTrue(result['resolutionReady'])
        self.assertFalse(result['deliveryReady'])
        self.assertEqual(result['artifactRole'], 'visual-only')

    def test_native_and_manim_cannot_promote_visual_outputs_even_if_child_claims_ready(self):
        for backend in ('native-canvas', 'manim'):
            with self.subTest(backend=backend):
                self.fixture(backend)
                write_json(self.project / 'render-profile.json', {'mode': 'custom', 'reason': 'User requests test dimensions'})
                child = self.child(backend)
                def encoded(command, **kwargs):
                    result = child(command, **kwargs)
                    target = self.project / 'out/video.mp4'
                    fake_mp4(target, backend.encode())
                    report = self.project / 'out/render-result.json'
                    data = json.loads(report.read_text())
                    data.update(deliveryReady=True, deliveryChecks={'passed': True})
                    write_json(report, data)
                    return result
                result = self.call(backend, runner=encoded)
                self.assertTrue(result['renderSucceeded'])
                self.assertTrue(result['resolutionReady'])
                self.assertFalse(result['deliveryReady'])
                self.assertFalse(result['deliveryChecks']['passed'])
                self.assertEqual(result['deliveryStage'], 'intermediate')

    def test_remotion_requires_final_delivery_checks_and_never_promotes_visual_only(self):
        cases = [
            ({}, False),
            ({'deliveryReady': True}, False),
            ({'deliveryChecks': {'passed': True}}, False),
            ({'deliveryReady': True, 'deliveryChecks': {'passed': False}}, False),
            ({'deliveryReady': True, 'deliveryChecks': {'passed': 1}}, False),
            ({'deliveryReady': True, 'deliveryChecks': {'passed': True}}, True),
            ({'deliveryReady': True, 'deliveryChecks': {'passed': True}, 'visualOnly': True}, False),
            ({'deliveryReady': True, 'deliveryChecks': {'passed': True}, 'artifactKind': 'intermediate'}, False),
            ({'deliveryReady': True, 'deliveryChecks': {'passed': True}, 'artifactRole': 'visual-only'}, False),
            ({'deliveryReady': True, 'deliveryChecks': {'passed': True}, 'deliveryStage': 'intermediate'}, False),
        ]
        for index, (fields, ready) in enumerate(cases):
            with self.subTest(fields=fields):
                self.fixture('remotion')
                write_json(self.project / 'render-profile.json', {'mode': 'custom', 'reason': 'User requests test dimensions'})
                child = self.child('remotion')
                def rendered(command, **kwargs):
                    result = child(command, **kwargs)
                    fake_mp4(run.planned_video_path(self.project, 'remotion'), str(index).encode())
                    report = self.project / 'diagnostics/render-latest.json'
                    data = json.loads(report.read_text()); data.update(fields)
                    write_json(report, data)
                    return result
                result = self.call('remotion', runner=rendered)
                self.assertEqual(result['deliveryReady'], ready)
                self.assertEqual(result['deliveryChecks']['passed'], ready)

    def test_preview_cannot_be_promoted_by_a_remotion_delivery_claim(self):
        self.fixture('remotion')
        child = self.child('remotion')
        def preview(command, **kwargs):
            result = child(command, **kwargs)
            report = self.project / 'diagnostics/render-latest.json'
            data = json.loads(report.read_text())
            data.update(deliveryReady=True, deliveryChecks={'passed': True})
            write_json(report, data)
            return result
        result = self.call('remotion', runner=preview)
        self.assertFalse(result['deliveryReady'])
        self.assertFalse(result['resolutionReady'])

    def test_stale_video_and_receipt_cannot_be_used_as_new_success(self):
        self.fixture("native-canvas")
        self.call("native-canvas", runner=self.child("native-canvas"))
        previous = (self.project / "out/video.mp4").read_bytes()
        with self.assertRaisesRegex(run.RunError, "STALE_ARTIFACT") as error:
            self.call("native-canvas", runner=self.child("native-canvas", stale=True))
        self.assertEqual(error.exception.record["stage"], "receipt-verification")
        self.assertEqual((self.project / "out/video.mp4").read_bytes(), previous)
        latest = json.loads((self.project / "out/backend-runs/latest.json").read_text())
        self.assertEqual(latest["status"], "failed")
        self.assertFalse(latest["artifactProduced"])

    def test_fresh_receipt_without_a_new_video_is_still_a_failure(self):
        self.fixture("native-canvas")
        self.call("native-canvas", runner=self.child("native-canvas"))
        old_receipt = json.loads((self.project / "out/render-result.json").read_text())
        def receipt_only(command, **kwargs):
            write_json(self.project / "out/render-result.json", old_receipt)
            return SimpleNamespace(returncode=0)
        with self.assertRaisesRegex(run.RunError, "STALE_ARTIFACT"):
            self.call("native-canvas", runner=receipt_only)

    def test_nonzero_process_restores_prior_video_and_receipt_and_records_failure(self):
        self.fixture("manim")
        self.call("manim", runner=self.child("manim"))
        movie = (self.project / "out/video.mp4").read_bytes()
        receipt = (self.project / "out/render-result.json").read_bytes()
        def fails(command, **kwargs):
            fake_mp4(self.project / "out/video.mp4", b"bad replacement")
            write_json(self.project / "out/render-result.json", {"status": "bad replacement"})
            return SimpleNamespace(returncode=7)
        with self.assertRaises(run.RunError) as error:
            self.call("manim", runner=fails)
        self.assertEqual(error.exception.record["exitCode"], 7)
        self.assertEqual(error.exception.record["stage"], "dispatch")
        self.assertEqual((self.project / "out/video.mp4").read_bytes(), movie)
        self.assertEqual((self.project / "out/render-result.json").read_bytes(), receipt)

    def test_receipt_backend_and_run_id_are_enforced(self):
        self.fixture("p5")
        for kwargs in ({"bad_backend": True}, {"bad_run_id": True}):
            with self.assertRaises(run.RunError):
                self.call("p5", runner=self.child("p5", **kwargs))
        self.fixture("native-canvas")
        with self.assertRaisesRegex(run.RunError, "BACKEND_MISMATCH"):
            self.call("native-canvas", runner=self.child("native-canvas", bad_backend=True))

    def test_p5_label_without_p5_bundle_evidence_is_not_accepted(self):
        self.fixture("p5")
        normal_child = self.child("p5")
        def no_engine(command, **kwargs):
            result = normal_child(command, **kwargs)
            output = next(arg.split("=", 1)[1] for arg in command if arg.startswith("--out="))
            file = self.project / output / "render-result.json"
            receipt = json.loads(file.read_text())
            receipt["backendEvidence"]["requiredPackageIncluded"] = False
            write_json(file, receipt)
            return result
        with self.assertRaisesRegex(run.RunError, "BACKEND_EVIDENCE_MISMATCH"):
            self.call("p5", runner=no_engine)

    def test_modified_wrapper_and_authored_scene_are_recorded_without_forced_migration(self):
        self.fixture("p5")
        (self.project / "scripts/render.mjs").write_text("// user-modified compatible wrapper", encoding="utf-8")
        (self.project / "src").mkdir()
        (self.project / "src/scene.js").write_text("// user-authored scene", encoding="utf-8")
        result = self.call("p5", existing_project=True, runner=self.child("p5"))
        self.assertEqual(result["executionBasis"], "modified-wrapper")
        self.assertIn("src/scene.js", result["sceneSourceSha256"])
        self.assertEqual(result["status"], "frames-produced")

    def test_rejected_options_and_failed_preflight_never_dispatch(self):
        self.fixture("remotion")
        for kwargs in ({"frames_only": True}, {"frames": "0-1"}):
            with self.assertRaisesRegex(run.RunError, "UNSUPPORTED_OPTION"):
                self.call("remotion", runner=lambda *a, **k: self.fail("must not run"), **kwargs)
        with patch.object(run.shutil, "which", return_value="node"):
            with self.assertRaisesRegex(run.RunError, "ENVIRONMENT_NOT_READY") as error:
                run.run_backend("remotion", self.project, expected_release=RELEASE, skill_root=self.skill,
                                auditor=self.audit, checker=lambda *a, **k: {"allPresent": False},
                                runner=lambda *a, **k: self.fail("must not run"))
        self.assertIsNone(error.exception.record["executedBackend"])
        self.assertFalse(error.exception.record["renderExecuted"])

    def test_spawn_failure_never_claims_that_the_backend_executed(self):
        self.fixture("native-canvas")
        def missing_process(*args, **kwargs):
            raise FileNotFoundError("test-only missing interpreter")
        with self.assertRaises(run.RunError) as error:
            self.call("native-canvas", runner=missing_process)
        self.assertFalse(error.exception.record["renderExecuted"])
        self.assertIsNone(error.exception.record["executedBackend"])
        self.assertIsNone(error.exception.record["exitCode"])

    def test_configuration_change_during_execution_is_not_a_matching_success(self):
        self.fixture("three")
        normal_child = self.child("three")
        def changed(command, **kwargs):
            result = normal_child(command, **kwargs)
            write_json(self.project / "video-config.json", {"width": 64, "height": 36, "fps": 24, "frames": 3})
            return result
        with self.assertRaisesRegex(run.RunError, "SOURCE_CHANGED_DURING_RUN"):
            self.call("three", runner=changed)

    def capability_fixture(self, capability='three-product-motion'):
        item = run.CAPABILITIES[capability]
        backend = item['backend']
        self.fixture(backend)
        write_json(self.project / 'backend-project.json', {'backend': backend, 'capability': capability})
        for name in item['configFiles']:
            write_json(self.project / name, {'effect': 'authored-user-variation'})
        for name in ('src/scene.js', *run.CAPABILITIES[capability]['sourceFiles']):
            file = self.project / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text('// authored source, deliberately not a template snapshot\n')
        return capability

    def test_frame_effect_plans_and_modules_are_snapshotted_by_the_standard_runner(self):
        for capability in ('flow-field-2d', 'spatial-scene-3d'):
            with self.subTest(capability=capability):
                self.capability_fixture(capability)
                item = run.CAPABILITIES[capability]
                result = self.call(item['backend'], runner=self.child(item['backend']))
                self.assertEqual(result['capability'], capability)
                self.assertTrue(set(item['configFiles']) <= set(result['sourceConfigSha256']))
                self.assertTrue(set(item['sourceFiles']) <= set(result['sceneSourceSha256']))
                self.assertEqual(result['status'], 'frames-produced')
                self.assertFalse(result['deliveryReady'])

    def test_frame_effect_plan_change_during_render_is_rejected(self):
        self.capability_fixture('flow-field-2d')
        child = self.child('svg-canvas')
        def changed(command, **kwargs):
            result = child(command, **kwargs)
            write_json(self.project / 'flow-plan.json', {'changed-during-run': True})
            return result
        with self.assertRaisesRegex(run.RunError, 'SOURCE_CHANGED_DURING_RUN'):
            self.call('svg-canvas', runner=changed)

    def test_run_infers_capability_and_records_editable_data_and_sources(self):
        capability = self.capability_fixture()
        result = self.call('three', runner=self.child('three'))
        self.assertEqual(result['capability'], capability)
        self.assertIsNone(result['requestedCapability'])
        self.assertIn('product-motion.json', result['sourceConfigSha256'])
        self.assertIn('src/product-motion/motion.mjs', result['sceneSourceSha256'])
        self.assertFalse(result['capabilityEvidence']['comparedToDemo'])
        self.assertEqual(result['executedBackend'], 'three')

    def test_unselected_capability_data_is_not_inspected_by_base_run(self):
        self.fixture('three')
        (self.project / 'product-motion.json').write_text('not valid JSON and not selected')
        result = self.call('three', runner=self.child('three'))
        self.assertIsNone(result['capability'])
        self.assertNotIn('product-motion.json', result['sourceConfigSha256'])
        self.assertNotIn('capabilityEvidence', result)

    def test_wrong_capability_backend_never_dispatches(self):
        self.fixture('p5')
        with self.assertRaisesRegex(run.RunError, 'CAPABILITY_BACKEND_MISMATCH'):
            self.call('p5', capability='three-product-motion', runner=lambda *a, **k: self.fail('must not run'))

    def test_capability_data_change_during_render_invalidates_receipt(self):
        self.capability_fixture()
        child = self.child('three')
        def changed(command, **kwargs):
            result = child(command, **kwargs)
            write_json(self.project / 'product-motion.json', {'changed-during-run': True})
            return result
        with self.assertRaisesRegex(run.RunError, 'SOURCE_CHANGED_DURING_RUN'):
            self.call('three', runner=changed)


if __name__ == "__main__":
    unittest.main()
