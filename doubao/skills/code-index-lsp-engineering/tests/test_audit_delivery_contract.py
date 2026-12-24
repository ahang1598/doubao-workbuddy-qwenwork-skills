import hashlib
import importlib.util
import json
import os
import sys
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).parents[1]
AUDIT_SCRIPT = ROOT / "scripts" / "audit_delivery_contract.py"
RUNNER_SCRIPT = ROOT / "scripts" / "run_validation.py"

spec = importlib.util.spec_from_file_location("audit_delivery_contract", AUDIT_SCRIPT)
audit_module = importlib.util.module_from_spec(spec)
assert spec.loader
spec.loader.exec_module(audit_module)
audit = audit_module.audit

runner_spec = importlib.util.spec_from_file_location("run_validation", RUNNER_SCRIPT)
runner_module = importlib.util.module_from_spec(runner_spec)
assert runner_spec.loader
runner_spec.loader.exec_module(runner_module)
run_validation = runner_module.run_validation
validate_command = runner_module._validate_command
resolve_output = runner_module._resolve_output


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def artifact(artifact_id, path, role, root, validation_ids=None):
    target = root / path
    return {
        "artifact_id": artifact_id,
        "path": path,
        "role": role,
        "size": target.stat().st_size,
        "sha256": sha256(target),
        "requirement_ids": ["RQ-001"],
        "validation_ids": validation_ids or ["VAL-001"],
    }


def valid_contract(root: Path):
    src = root / "src" / "definition.ts"
    test = root / "tests" / "check.py"
    version = root / "versions.json"
    package = root / "package.json"
    report = root / "reports" / "assertions.json"
    log = root / "logs" / "VAL-001.json"
    src.parent.mkdir(parents=True)
    test.parent.mkdir(parents=True)
    report.parent.mkdir(parents=True)
    log.parent.mkdir(parents=True)
    package.write_text(json.dumps({"scripts": {"test": "python3 tests/check.py"}}), encoding="utf-8")
    version.write_text(json.dumps({"component": "fixture-lsp", "observed_version": "1.0.0", "source_locator": "attachment:versions/fixture-schema.json", "coordinate_kind": "source-line"}), encoding="utf-8")
    src.write_text(
        "export const targetUri = 'file:///workspace/lib.ts';\n"
        "export const rangeEncoding = 'utf16-left-closed-right-open';\n"
        "export const symbolIdentity = 'module#declaration@scope';\n",
        encoding="utf-8",
    )
    test.write_text(
        "import json, subprocess, sys\n"
        "from pathlib import Path\n"
        "text=Path('src/definition.ts').read_text()\n"
        "checks={\n"
        " 'ASSERT-PROTOCOL-URI': 'file:///workspace/lib.ts' in text,\n"
        " 'ASSERT-PROTOCOL-RANGE': 'utf16-left-closed-right-open' in text,\n"
        " 'ASSERT-SEMANTIC-IDENTITY': 'module#declaration@scope' in text,\n"
        " 'ASSERT-FAIL-CLOSED': subprocess.run([sys.executable,'-c','raise SystemExit(3)']).returncode != 0,\n"
        " 'ASSERT-DISTRIBUTION-COMMAND': True,\n"
        " 'ASSERT-VERSION-PINNED-FACTS': True,\n"
        " 'ASSERT-EFFECTIVE-WORKSPACE': True,\n"
        " 'ASSERT-DOCUMENT-GENERATION': True,\n"
        "}\n"
        "assert all(checks.values())\n"
        "Path('reports/assertions.json').write_text(json.dumps({'assertions':[{'assertion_id':k,'passed':v,'evidence':'runtime-check'} for k,v in checks.items()]}))\n",
        encoding="utf-8",
    )
    record = run_validation(
        validation_id="VAL-001",
        validation_scope="distribution",
        artifact_root=root,
        cwd=".",
        command_argv=[Path(sys.executable).name, "tests/check.py"],
        assertion_report_relative="reports/assertions.json",
        assertion_report_artifact_id="ART-ASSERT",
        artifact_map={"ART-IMPL": "src/definition.ts", "ART-TEST": "tests/check.py", "ART-PKG": "package.json", "ART-VERSION": "versions.json"},
        timeout_seconds=30,
        approved=True,
    )
    log.write_text(json.dumps(record, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    artifacts = [
        artifact("ART-IMPL", "src/definition.ts", "implementation", root),
        artifact("ART-TEST", "tests/check.py", "test", root),
        artifact("ART-PKG", "package.json", "dependency", root),
        artifact("ART-VERSION", "versions.json", "version-evidence", root),
        artifact("ART-ASSERT", "reports/assertions.json", "assertion-report", root),
        artifact("ART-LOG", "logs/VAL-001.json", "validation-log", root),
    ]
    validation = {
        "validation_id": "VAL-001",
        "requirement_ids": ["RQ-001"],
        "status": "PASS",
        "executed": True,
        "runner_id": record["runner_id"],
        "validation_scope": record["validation_scope"],
        "run_id": record["run_id"],
        "command_argv": record["command_argv"],
        "cwd": record["cwd"],
        "exit_code": record["exit_code"],
        "assertion_ids": record["assertion_ids"],
        "artifact_hashes": record["artifact_hashes"],
        "assertion_report_artifact_id": "ART-ASSERT",
        "distribution_command_source_artifact_id": "ART-PKG",
        "record_artifact_id": "ART-LOG",
    }
    gates = [
        {"gate_id": gate, "status": "PASS", "evidence_ids": ["VAL-001"]}
        for gate in ["fail_closed_verification", "distribution_reproducibility", "version_pinned_facts", "effective_workspace", "document_generation", "semantic_identity", "protocol_uri", "protocol_range"]
    ]
    gates.append({"gate_id": "artifact_integrity", "status": "PASS", "evidence_ids": [a["artifact_id"] for a in artifacts]})
    return {
        "capabilities": ["definition"],
        "requirements": [{
            "requirement_id": "RQ-001", "mandatory": True, "status": "PASS",
            "user_request": "definition must return a legal URI", "capability": "definition",
            "expected_behavior": "returns a file URI with protocol-correct range",
            "implementation_refs": ["SRC-REF-001"],
            "artifact_ids": ["ART-IMPL", "ART-TEST", "ART-PKG", "ART-VERSION", "ART-ASSERT", "ART-LOG"],
            "validation_ids": ["VAL-001"],
        }],
        "artifacts": artifacts,
        "validations": [validation],
        "gates": gates,
        "summary": {"delivery_status": "PASS"},
    }


class AuditDeliveryContractTests(unittest.TestCase):
    def run_with(self, mutate=None):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = valid_contract(root)
            if mutate:
                mutate(data, root)
            return audit(data, root)

    def test_valid_contract_runs_real_command_and_passes(self):
        self.assertEqual(self.run_with(), [])

    def test_same_named_artifact_executable_cannot_replace_resolved_tool(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fake = root / Path(sys.executable).name
            fake.write_text("#!/bin/sh\nexit 99\n", encoding="utf-8")
            fake.chmod(0o755)
            source = root / "check.py"
            report = root / "assertions.json"
            source.write_text(
                "import json\nfrom pathlib import Path\n"
                "Path('assertions.json').write_text(json.dumps({'assertions':[{'assertion_id':'ASSERT-FAIL-CLOSED','passed':True,'evidence':'test'}]}))\n",
                encoding="utf-8",
            )
            with patch.dict(os.environ, {"PATH": str(root)}):
                record = run_validation(
                    validation_id="VAL-BIND",
                    validation_scope="focused",
                    artifact_root=root,
                    cwd=".",
                    command_argv=[Path(sys.executable).name, "check.py"],
                    assertion_report_relative="assertions.json",
                    assertion_report_artifact_id="ART-ASSERT",
                    artifact_map={"ART-CHECK": "check.py"},
                    timeout_seconds=30,
                    approved=True,
                )
            self.assertEqual(record["exit_code"], 0)
            self.assertNotEqual(record["executable_sha256"], sha256(fake))

    def test_false_assertion_report_cannot_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = root / "check.py"
            script.write_text(
                "import json\nfrom pathlib import Path\n"
                "Path('assertions.json').write_text(json.dumps({'assertions':[{'assertion_id':'ASSERT-PROTOCOL-URI','passed':False,'evidence':'failed'}]}))\n",
                encoding="utf-8",
            )
            record = run_validation(
                validation_id="VAL-ASSERT",
                validation_scope="focused",
                artifact_root=root,
                cwd=".",
                command_argv=[Path(sys.executable).name, "check.py"],
                assertion_report_relative="assertions.json",
                assertion_report_artifact_id="ART-ASSERT",
                artifact_map={"ART-CHECK": "check.py"},
                timeout_seconds=30,
                approved=True,
            )
            self.assertEqual(record["exit_code"], 2)
            self.assertEqual(record["assertion_ids"], [])

    def test_secret_like_command_argument_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = root / "check.py"
            script.write_text("assert True\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                run_validation(
                    validation_id="VAL-SECRET",
                    validation_scope="focused",
                    artifact_root=root,
                    cwd=".",
                    command_argv=[Path(sys.executable).name, "check.py", "--" + "token" + "=SYNTHETIC"],
                    assertion_report_relative="assertions.json",
                    assertion_report_artifact_id="ART-ASSERT",
                    artifact_map={"ART-CHECK": "check.py"},
                    timeout_seconds=30,
                    approved=True,
                )

    def test_output_symlink_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            outside = root / "outside.json"
            outside.write_text("safe", encoding="utf-8")
            link = root / "record.json"
            link.symlink_to(outside)
            with self.assertRaises(ValueError):
                resolve_output(root, "record.json")
            self.assertEqual(outside.read_text(encoding="utf-8"), "safe")

    def test_symlink_artifact_root_is_rejected_by_runner(self):
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp)
            real = parent / "real"
            real.mkdir()
            script = real / "check.py"
            script.write_text("assert True\n", encoding="utf-8")
            link = parent / "root-link"
            link.symlink_to(real, target_is_directory=True)
            with self.assertRaises(ValueError):
                run_validation(
                    validation_id="VAL-ROOT",
                    validation_scope="focused",
                    artifact_root=link,
                    cwd=".",
                    command_argv=[Path(sys.executable).name, "check.py"],
                    assertion_report_relative="assertions.json",
                    assertion_report_artifact_id="ART-ASSERT",
                    artifact_map={"ART-CHECK": "check.py"},
                    timeout_seconds=30,
                    approved=True,
                )

    def test_false_assertion_report_remains_rejected_after_hash_sync(self):
        def mutate(data, root):
            report_path = root / "reports" / "assertions.json"
            report = json.loads(report_path.read_text(encoding="utf-8"))
            for item in report["assertions"]:
                item["passed"] = False
            report_path.write_text(json.dumps(report), encoding="utf-8")
            report_hash = sha256(report_path)
            report_artifact = next(a for a in data["artifacts"] if a["artifact_id"] == "ART-ASSERT")
            report_artifact.update(size=report_path.stat().st_size, sha256=report_hash)
            validation = data["validations"][0]
            validation["artifact_hashes"]["ART-ASSERT"] = report_hash
            log_path = root / "logs" / "VAL-001.json"
            log = json.loads(log_path.read_text(encoding="utf-8"))
            log["artifact_hashes"]["ART-ASSERT"] = report_hash
            log["assertion_report_sha256"] = report_hash
            log_path.write_text(json.dumps(log), encoding="utf-8")
            log_artifact = next(a for a in data["artifacts"] if a["artifact_id"] == "ART-LOG")
            log_artifact.update(size=log_path.stat().st_size, sha256=sha256(log_path))
        errors = self.run_with(mutate)
        self.assertTrue(any("must come from the passed assertion report" in e for e in errors))

    def test_forged_executable_hash_is_rejected(self):
        def mutate(data, root):
            log_path = root / "logs" / "VAL-001.json"
            log = json.loads(log_path.read_text(encoding="utf-8"))
            log["executable_sha256"] = "0" * 64
            executed = ["/forged/python3", *log["command_argv"][1:]]
            log["executed_argv_sha256"] = hashlib.sha256(
                json.dumps(executed, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            ).hexdigest()
            log_path.write_text(json.dumps(log), encoding="utf-8")
            log_artifact = next(a for a in data["artifacts"] if a["artifact_id"] == "ART-LOG")
            log_artifact.update(size=log_path.stat().st_size, sha256=sha256(log_path))
        errors = self.run_with(mutate)
        self.assertTrue(any("not valid runner evidence" in e for e in errors))

    def test_nonexistent_root_fails_even_for_fail_delivery(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "missing"
            data = {"capabilities": [], "requirements": [], "artifacts": [], "validations": [], "gates": [], "summary": {"delivery_status": "FAIL"}}
            self.assertTrue(any("root is missing" in e for e in audit(data, root)))

    def test_empty_forged_contract_cannot_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = {"capabilities": [], "requirements": [], "artifacts": [], "validations": [], "gates": [], "summary": {"delivery_status": "PASS"}}
            errors = audit(data, Path(tmp))
            self.assertTrue(any("requires at least one requirement" in e for e in errors))

    def test_non_string_capability_is_structured_error(self):
        errors = self.run_with(lambda data, root: data.update(capabilities=[{"name": "definition"}]))
        self.assertTrue(any("capabilities[0]" in e for e in errors))

    def test_duplicate_capability_fails(self):
        errors = self.run_with(lambda data, root: data.update(capabilities=["definition", "definition"]))
        self.assertTrue(any("duplicates" in e for e in errors))

    def test_top_level_ids_are_strict(self):
        errors = self.run_with(lambda data, root: data["requirements"][0].update(requirement_id=" bad "))
        self.assertTrue(any("valid string ID" in e for e in errors))

    def test_malformed_nested_id_is_structured_error(self):
        def mutate(data, root):
            next(g for g in data["gates"] if g["gate_id"] == "semantic_identity")["evidence_ids"] = [{}]
        errors = self.run_with(mutate)
        self.assertTrue(any("string ID" in e for e in errors))

    def test_false_is_not_exit_code_zero(self):
        errors = self.run_with(lambda data, root: data["validations"][0].update(exit_code=False))
        self.assertTrue(any("integer exit_code 0" in e for e in errors))

    def test_traversal_cwd_fails(self):
        errors = self.run_with(lambda data, root: data["validations"][0].update(cwd="../outside"))
        self.assertTrue(any("safe relative" in e for e in errors))

    def test_symlink_cwd_fails(self):
        def mutate(data, root):
            outside = root / "outside"
            outside.mkdir()
            (root / "linked").symlink_to(outside, target_is_directory=True)
            data["validations"][0]["cwd"] = "linked"
        errors = self.run_with(mutate)
        self.assertTrue(any("cwd must not contain symlinks" in e for e in errors))

    def test_missing_artifact_fails(self):
        errors = self.run_with(lambda data, root: (root / "src" / "definition.ts").unlink())
        self.assertTrue(any("missing" in e for e in errors))

    def test_symlink_artifact_fails(self):
        def mutate(data, root):
            real = root / "real.txt"
            real.write_text("target", encoding="utf-8")
            target = root / "src" / "definition.ts"
            target.unlink()
            target.symlink_to(real)
        errors = self.run_with(mutate)
        self.assertTrue(any("symlink" in e for e in errors))

    def test_unsafe_path_fails(self):
        errors = self.run_with(lambda data, root: data["artifacts"][0].update(path="../secret"))
        self.assertTrue(any("safe relative" in e for e in errors))

    def test_changed_artifact_invalidates_hash(self):
        def mutate(data, root):
            (root / "src" / "definition.ts").write_text("changed\n", encoding="utf-8")
        errors = self.run_with(mutate)
        self.assertTrue(any("sha256" in e or "size" in e for e in errors))

    def test_empty_code_artifact_fails(self):
        def mutate(data, root):
            target = root / "src" / "definition.ts"
            target.write_bytes(b"")
            data["artifacts"][0].update(size=0, sha256=sha256(target))
            data["validations"][0]["artifact_hashes"]["ART-IMPL"] = sha256(target)
        errors = self.run_with(mutate)
        self.assertTrue(any("must not be empty" in e for e in errors))

    def test_pass_validation_must_be_executed(self):
        errors = self.run_with(lambda data, root: data["validations"][0].update(executed=False))
        self.assertTrue(any("must be executed" in e for e in errors))

    def test_pass_validation_requires_approved_runner(self):
        errors = self.run_with(lambda data, root: data["validations"][0].update(runner_id="self-authored"))
        self.assertTrue(any("approved validation runner" in e for e in errors))

    def test_fake_command_cannot_replace_runner_record(self):
        errors = self.run_with(lambda data, root: data["validations"][0].update(command_argv=["python3", "missing.py"]))
        self.assertTrue(any("not valid runner evidence" in e for e in errors))

    def test_pass_validation_must_fail_closed(self):
        errors = self.run_with(lambda data, root: data["validations"][0].update(exit_code=1))
        self.assertTrue(any("integer exit_code 0" in e for e in errors))

    def test_stale_validation_hash_fails(self):
        errors = self.run_with(lambda data, root: data["validations"][0]["artifact_hashes"].update({"ART-IMPL": "0" * 64}))
        self.assertTrue(any("stale artifact hash" in e for e in errors))

    def test_validation_log_must_match(self):
        errors = self.run_with(lambda data, root: data["validations"][0].update(run_id=str(uuid.uuid4())))
        self.assertTrue(any("not valid runner evidence" in e for e in errors))

    def test_pass_requirement_needs_all_links(self):
        errors = self.run_with(lambda data, root: data["requirements"][0].update(validation_ids=[]))
        self.assertTrue(any("PASS requires validation_ids" in e for e in errors))

    def test_requirement_artifact_link_is_bidirectional(self):
        errors = self.run_with(lambda data, root: data["artifacts"][0].update(requirement_ids=[]))
        self.assertTrue(any("requirement_ids" in e or "does not link back" in e for e in errors))

    def test_artifact_requirement_reverse_link_is_required(self):
        errors = self.run_with(lambda data, root: data["requirements"][0]["artifact_ids"].remove("ART-TEST"))
        self.assertTrue(any("does not link back to artifact" in e for e in errors))

    def test_validation_requirement_reverse_link_is_required(self):
        errors = self.run_with(lambda data, root: data["validations"][0].update(requirement_ids=[]))
        self.assertTrue(any("requirement_ids" in e or "does not link back" in e for e in errors))

    def test_artifact_validation_reverse_link_is_required(self):
        errors = self.run_with(lambda data, root: data["artifacts"][0].update(validation_ids=[]))
        self.assertTrue(any("does not link back to validation" in e or "does not link back to artifact" in e for e in errors))

    def test_pass_requirement_artifact_must_be_validated(self):
        def mutate(data, root):
            data["validations"][0]["artifact_hashes"].pop("ART-IMPL")
        errors = self.run_with(mutate)
        self.assertTrue(any("not covered" in e or "does not link back" in e for e in errors))

    def test_capability_requires_all_protocol_gates(self):
        def mutate(data, root):
            data["gates"] = [g for g in data["gates"] if g["gate_id"] != "protocol_range"]
        errors = self.run_with(mutate)
        self.assertTrue(any("protocol_range" in e for e in errors))

    def test_gate_requires_specific_assertion(self):
        def mutate(data, root):
            data["validations"][0]["assertion_ids"].remove("ASSERT-PROTOCOL-URI")
        errors = self.run_with(mutate)
        self.assertTrue(any("ASSERT-PROTOCOL-URI" in e for e in errors))

    def test_forged_gate_evidence_fails(self):
        def mutate(data, root):
            next(g for g in data["gates"] if g["gate_id"] == "semantic_identity")["evidence_ids"] = ["FORGED"]
        errors = self.run_with(mutate)
        self.assertTrue(any("unknown evidence_id" in e for e in errors))

    def test_lsp_server_requires_complete_artifact_roles(self):
        def mutate(data, root):
            data["capabilities"].append("lsp-server")
        errors = self.run_with(mutate)
        self.assertTrue(any("missing required artifact role" in e for e in errors))

    def test_distribution_scope_rejects_npm_selector(self):
        with self.assertRaises(ValueError):
            validate_command(["npm", "test", "--", "one.test.ts"], "distribution")
        self.assertEqual(validate_command(["npm", "test", "--", "one.test.ts"], "focused"), ["npm", "test", "--", "one.test.ts"])

    def test_pass_delivery_requires_distribution_validation(self):
        def mutate(data, root):
            data["validations"][0]["validation_scope"] = "focused"
            log_path = root / "logs" / "VAL-001.json"
            log = json.loads(log_path.read_text(encoding="utf-8"))
            log["validation_scope"] = "focused"
            log_path.write_text(json.dumps(log), encoding="utf-8")
            log_artifact = next(a for a in data["artifacts"] if a["artifact_id"] == "ART-LOG")
            log_artifact.update(size=log_path.stat().st_size, sha256=sha256(log_path))
        errors = self.run_with(mutate)
        self.assertTrue(any("requires trusted distribution validation" in e for e in errors))

    def test_patch_artifact_requires_patch_check_evidence(self):
        def mutate(data, root):
            patch_path = root / "change.patch"
            patch_path.write_text("diff --git a/a b/a\n", encoding="utf-8")
            patch_artifact = artifact("ART-PATCH", "change.patch", "patch", root)
            data["artifacts"].append(patch_artifact)
            data["requirements"][0]["artifact_ids"].append("ART-PATCH")
            data["validations"][0]["artifact_hashes"]["ART-PATCH"] = sha256(patch_path)
        errors = self.run_with(mutate)
        self.assertTrue(any("patch_applicability" in e or "patch-check" in e for e in errors))

    def test_distribution_requires_command_source_artifact(self):
        errors = self.run_with(lambda data, root: data["validations"][0].pop("distribution_command_source_artifact_id"))
        self.assertTrue(any("command source artifact" in e for e in errors))

    def test_document_backed_definition_requires_generation_and_effective_workspace(self):
        def mutate(data, root):
            data["gates"] = [g for g in data["gates"] if g["gate_id"] not in {"document_generation", "effective_workspace"}]
        errors = self.run_with(mutate)
        self.assertTrue(any("document_generation" in e or "effective_workspace" in e for e in errors))

    def test_invalid_patch_content_fails_before_patch_check(self):
        def mutate(data, root):
            patch_path = root / "change.patch"
            patch_path.write_text("THIS IS NOT A PATCH\n", encoding="utf-8")
            patch_artifact = artifact("ART-PATCH", "change.patch", "patch", root)
            data["artifacts"].append(patch_artifact)
            data["requirements"][0]["artifact_ids"].append("ART-PATCH")
            data["validations"][0]["artifact_hashes"]["ART-PATCH"] = sha256(patch_path)
        errors = self.run_with(mutate)
        self.assertTrue(any("valid unified git patch" in e for e in errors))

    def test_empty_or_incomplete_version_evidence_fails(self):
        def mutate(data, root):
            target = root / "versions.json"
            target.write_text("{}", encoding="utf-8")
            digest = sha256(target)
            version_artifact = next(a for a in data["artifacts"] if a["artifact_id"] == "ART-VERSION")
            version_artifact.update(size=target.stat().st_size, sha256=digest)
            data["validations"][0]["artifact_hashes"]["ART-VERSION"] = digest
            log_path = root / "logs" / "VAL-001.json"
            log = json.loads(log_path.read_text(encoding="utf-8"))
            log["artifact_hashes"]["ART-VERSION"] = digest
            log_path.write_text(json.dumps(log), encoding="utf-8")
            log_artifact = next(a for a in data["artifacts"] if a["artifact_id"] == "ART-LOG")
            log_artifact.update(size=log_path.stat().st_size, sha256=sha256(log_path))
        errors = self.run_with(mutate)
        self.assertTrue(any("version-evidence must contain" in e for e in errors))

    def test_pass_delivery_rejects_partial_mandatory(self):
        errors = self.run_with(lambda data, root: data["requirements"][0].update(status="PARTIAL"))
        self.assertTrue(any("non-PASS mandatory" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
