"""Shared delivery. Run from the writing skill directory. Never overwrite a pre-existing user file."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys


def digest(data):
    return hashlib.sha256(data).hexdigest()


def save(path, obj):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf8")
    tmp.replace(path)


def cli(wf, *args, xml=False):
    proc = subprocess.run(["lark-cli", *args], cwd=wf, capture_output=True, timeout=120)
    if proc.returncode:
        (wf/"lark_error.log").write_bytes(proc.stderr)
        raise ValueError("飞书命令失败，检查 lark_error.log 和登录状态")
    if xml:
        value = proc.stdout.decode("utf-8-sig").strip()
        if value.startswith("{"):
            data = json.loads(value).get("data") or {}
            value = data.get("content") or data.get("xml") or (data.get("document") or {}).get("content") or ""
        if not value.startswith("<"):
            raise ValueError("未取得 XML 正文")
        return value
    data = json.loads(proc.stdout)
    if data.get("ok") is False or data.get("code", 0) not in (0, "0"):
        raise ValueError("飞书接口未返回成功状态")
    return data


def deliver(wf, public, origin):
    target = json.loads((wf/"meta.json").read_bytes())["output_target"]
    if target == "markdown_only":
        return
    en = target == "lark"
    report = wf/"lark_check.json"
    report.unlink(missing_ok=True)
    receipt = wf/"lark_receipt.json"
    snapshot = wf/("lark_permission.json" if en else "permission-result.json")
    info = {}
    step = "permission_contract"
    try:
        if target not in ("lark", "markdown_and_lark") or public not in ("0", "1"):
            raise ValueError("无效目标或授权参数")
        if public == "1" and origin != "command line":
            raise ValueError("公开授权必须由本次命令行明确传入")
        source = (wf/"paper_final.md").read_text(encoding="utf-8-sig")
        key = [digest(source.encode()), target, public]
        mode = "public_anyone_readable" if public == "1" else "non_public"
        step = "create"
        opts = ["--json"] if en else ["--format", "json"]
        state = json.loads(receipt.read_bytes()) if receipt.exists() else {}
        if state.get("key") != key:
            title = re.search(r"(?m)^#\s+(.+?)\s*$", source)
            if not title:
                raise ValueError("源稿缺少一级标题")
            response = cli(wf, "docs", "+create", "--title", title[1], *opts)
            doc = response["data"]["document"]
            if not doc.get("document_id") or not doc.get("url"):
                raise ValueError("新建文档缺少标识或链接，核对后再操作")
            state = dict(key=key, document_id=doc["document_id"], document_url=doc["url"], phase="empty")
            save(receipt, state)
        doc_id = state["document_id"]
        info.update(document_id=doc_id, document_url=state["document_url"], permission_mode=mode)
        # Only an empty document created for this exact payload may receive a write.
        if public == "1" and state["phase"] == "empty":
            step = "permission_patch"
            cli(wf, "drive", "permission.public", "patch", "--token", doc_id, "--type", "docx",
                "--data", json.dumps({"external_access": True, "link_share_entity": "anyone_readable"}),
                "--yes", "--format", "json")
            state["phase"] = "authorized"
            save(receipt, state)
        step = "permission_read"
        settings = cli(wf, "drive", "+permission-get-setting", "--token", doc_id, "--type", "docx", "--format", "json")
        save(snapshot, settings)
        perm = settings["data"]["permission_public"]
        expected = "anyone_readable" if public == "1" else "closed"
        if perm.get("external_access") is not (public == "1") or perm.get("link_share_entity") != expected:
            raise ValueError("实际权限与授权范围不一致，停止写入。")
        info.update(permission_snapshot_file=snapshot.name, permission_public=perm,
                    permission_snapshot_sha256=digest(snapshot.read_bytes()))
        if state["phase"] in ("empty", "authorized"):
            step = "write"
            state["phase"] = "attempted"
            save(receipt, state)
            cli(wf, "docs", "+update", "--doc", doc_id, "--command", "overwrite",
                "--doc-format", "markdown", "--content", "@paper_final.md", *opts)
        step = "readback"
        xml = cli(wf, "docs", "+fetch", "--api-version", "v2", "--doc", state["document_url"],
                  "--doc-format", "xml", xml=True)
        xml_path = wf/"doc_fetch.xml"
        xml_path.write_text(xml, encoding="utf-8")
        step = "check_lark"
        proc = subprocess.run([sys.executable, "scripts/check_lark.py", "--xml", str(xml_path),
                               "--source", str(wf/"paper_final.md"), "--meta", str(wf/"meta.json")],
                              capture_output=True, timeout=60)
        payload = json.loads(proc.stdout)
        if proc.returncode or payload.get("status") != "pass":
            raise ValueError(" | ".join(payload.get("failures", [])) or "内容读回不一致")
        payload["result"].update(info)
        save(report, payload)
        print("文档链接", info["document_url"])
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError) as exc:
        info["failure_step"] = step
        save(report, dict(status="fail", stage="deliver", failures=[step + " " + str(exc)], result=info))
        if info.get("document_url"):
            print("待核对文档", info["document_url"], "写入结果不明时只读回，不自动再次覆盖。")


if __name__ == "__main__":
    deliver(Path(sys.argv[1]), sys.argv[2], sys.argv[3])
