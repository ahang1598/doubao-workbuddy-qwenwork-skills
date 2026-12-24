"""Commit the current editable draft and follow verified receipts in pre-upgrade projects."""
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile

import project_card as pc
import scoped_writer as sw


@contextmanager
def locked(project):
    root = Path(project).resolve()
    lock = pc._confined(root, "receipts/.draft-head.lock")
    lock.parent.mkdir(parents=True, exist_ok=True)
    with lock.open("a+b") as stream:
        if os.name == "nt":
            import msvcrt
            if stream.seek(0, os.SEEK_END) == 0:
                stream.write(b"0")
                stream.flush()
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(stream, fcntl.LOCK_EX)
        try:
            yield
        finally:
            if os.name == "nt":
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(stream, fcntl.LOCK_UN)


def recover_legacy(card, root):
    """An unambiguous chain of completed edits can be read back without modifying the old card."""
    path = card.get("current_draft")
    if not path:
        return
    receipts = pc._confined(root, "receipts")
    if not receipts.is_dir():
        return
    known = {row["path"]: row["sha256"] for row in card.get("deliverables", [])}
    candidates = []
    for item in receipts.glob("write-*.json"):
        if item.is_symlink():
            continue
        try:
            row = json.loads(item.read_bytes())
            oid = sw.validate_operation_id(row["operation_id"])
            if (item.name != f"write-{oid}.json" or row.get("state") != "completed"
                    or row.get("label") != "scoped_revision" or not row.get("readback_verified_at_write_time")):
                continue
            claim = json.loads(pc._confined(root, f"receipts/claim-{oid}.json").read_bytes())
            if (claim.get("operation_id") == oid and claim.get("kind") == "operation_claim"
                    and claim.get("path") == row["path"] and claim.get("content_sha256") == row["sha256"]
                    and claim.get("content_bytes") == row["bytes"]):
                candidates.append((row, claim["baselines"]))
        except (KeyError, OSError, ValueError, sw.GuardError):
            continue
    while path in known:
        children = [row for row, baseline in candidates if baseline.get(path) == known[path]]
        if not children:
            break
        if len(children) != 1 or children[0]["path"] in known:
            raise pc.CardError("有并行修订记录，须选择要接续的稿件。")
        row = children[0]
        actual = pc._confined(root, row["path"]).read_bytes()
        if len(actual) != row["bytes"] or pc._sha(actual) != row["sha256"]:
            raise pc.CardError("最近一次修订的回执与文件不一致，请核对归档原件。")
        path = row["path"]
        pc.add_deliverable(card, path=path, kind="editable_draft", data=actual, readback=True)
        pc.add_receipt(card, row)
        pc.bump(card, "draft_revision", reason="按已完成的局改回执接续")
        known[path] = row["sha256"]


def publish(card, root, preimage, closure):
    """Caller holds the project lock. Archive the exact prior card, then atomically advance it."""
    current = pc._confined(root, "project-card.json")
    card.pop("_restore_verification", None)
    card["head_protocol"] = 1
    if preimage is None:
        return pc.save(card, current, closure=closure)
    if current.read_bytes() != preimage:
        raise pc.CardPreimageChanged("项目卡已有新修订，请重新打开。")
    archive = pc._confined(root, f"cards/{sha256(preimage).hexdigest()}.json")
    archive.parent.mkdir(exist_ok=True)
    try:
        with archive.open("xb") as out:
            out.write(preimage)
            out.flush()
            os.fsync(out.fileno())
    except FileExistsError:
        if archive.read_bytes() != preimage:
            raise pc.CardError("历史项目卡与原摘要不符。")
    raw = (json.dumps(card, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=root, prefix=".card-", delete=False) as out:
            temp = Path(out.name)
            out.write(raw)
            out.flush()
            os.fsync(out.fileno())
        drift = pc._verify_closure_at_write(closure)
        if drift:
            raise pc.CardSourceChanged(drift)
        if current.read_bytes() != preimage:
            raise pc.CardPreimageChanged("提交前项目卡已变化。")
        os.replace(temp, current)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)
    if current.read_bytes() != raw:
        raise pc.CardError("最新项目卡回读失败。")
    return {"path": str(current), "sha256": pc._sha(raw), "readback_verified": True}
