"""Build, revise, reopen and hand over a local working paper from a counted source table."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

from handover_scope import BLANK_SHEET, PRIVATE_MEDIA, SHARE_MANIFEST, SHARE_SCOPES, share_scope_args

import composition
import draft_head
import product_entry
import project_card as pc
import source_evidence as se


def copy_source(root, filename):
    original = Path(filename)
    raw = original.read_bytes()
    rel = "inputs/" + original.name
    target = pc._confined(root, rel)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.is_symlink():
        raise ValueError("资料位置必须是项目内的普通文件。")
    try:
        with target.open("xb") as dest:
            dest.write(raw)
    except FileExistsError:
        if target.read_bytes() != raw:
            raise ValueError("同名原件内容不同，请用能区分两次版本的资料名。")
    return rel


def verified_figures(sources, context):
    path = context["table"]
    if path not in sources.lines:
        raise se.EvidenceError("找不到项目卡指定的表格原件。")
    question = context["question"]
    supplements = context.get("supplements", [])
    facts = sources.facts(path, question, supplements)
    if not facts:
        raise se.EvidenceError("原件未定位到唯一的分组计数表，请指定表格和要比较的指标。")
    figures, calculations, issues = se.review_claims(sources, [f.claim() for f in facts], question, supplements)
    if issues:
        raise se.EvidenceError(str(issues))
    return figures, calculations


NUMBER_SECTION = re.compile(r"^## 数字依据[^\n]*\n.*?(?=^## |\Z)", re.M | re.S)


def extract_numbers(text):
    matches = list(NUMBER_SECTION.finditer(text))
    if len(matches) != 1:
        raise ValueError("当前稿须能唯一定位到数字依据章节。")
    return matches[0].group()


def open_project(root):
    card = pc.restore(root / "project-card.json", base_dir=root)
    if not card["_restore_verification"]["current_product_verified"]:
        raise pc.CardError("当前稿或历史稿已变化，请核对原件。")
    for source in card["material_coverage"]["actually_read"]:
        if pc._sha(pc._confined(root, source["path"]).read_bytes()) != source["sha256"]:
            raise pc.CardError("项目里的资料与引用时的摘要不一致。")
    return card


def delivery(root):
    card = open_project(root)
    rel = card["current_draft"]
    return {"state": "completed", "file": str(pc._confined(root, rel)), "current_draft": rel,
            "sha256": pc._sha((root / rel).read_bytes()), "project_card": str(root / "project-card.json"),
            "drafts": [d["path"] for d in card["deliverables"] if d["kind"] == "editable_draft"],
            "draft_revision": card["revisions"]["draft_revision"]}


def start(root, args):
    if (root / "project-card.json").exists():
        raise ValueError("该目录有项目卡，请重开已有项目或选择新的项目目录。")
    table = copy_source(root, args.table)
    for item in args.source:
        copy_source(root, item)
    context = {"table": table, "question": args.question, "supplements": [], "protected_texts": args.keep}
    sources = se.Sources(root)
    figures, _ = verified_figures(sources, context)
    claims = []
    groups = sources.table(table, args.question)
    source_rows = {n for group in groups for n in (group.part_line, group.total_line)}
    for loc, text in args.finding:
        ref = sources.anchor(loc)
        historical = (ref["locator"] == table and bool(source_rows.intersection(ref["line_numbers"]))
                      or re.search(r"(?:分母|签收|比例|比率|回单).{0,12}(?:待补|待核|不全|尚缺|未齐|未到|不能计算|算不出)", text))
        section = "首轮资料" if historical else "当前判断"
        claims.append({"text": text, "support": [ref], "section": section})
    for loc in args.cite:
        ref = sources.anchor(loc)
        claims.append({"text": ref["quote"], "support": [ref], "section": "首轮资料", "attributed_quote": True})
    for sentence in args.keep:
        refs = []
        for path, lines in sources.lines.items():
            refs.extend((path, i) for i, line in enumerate(lines, 1) if sentence in line)
        if len(refs) != 1:
            raise ValueError("须能在所选原件中唯一定位作者要保留的原句。")
        claims.append({"text": sentence, "support": [se.citation(*refs[0])]})
    result = product_entry.first_value(project_dir=root, user_text="数据报告 " + args.question,
            topic=args.title, reader=args.reader, decision=args.question, goal="decision_verification",
            track="source-record-review", explicit_recipe_id="source-data", data_ready=True,
            available_inputs={"typed_source_rows": [g.label for g in groups], "source_scope": table,
                              "source_bound_operands": [f["text"] for f in figures],
                              "explicit_author_choice": "可编辑数据底稿"},
            data_rows=[], claims=claims + figures, materials=[], table_context=context,
            input_declaration={"kind": "user_supplied"}, operation_id="open-paper")
    if result["state"] != "completed":
        raise ValueError(str(result.get("source_issues") or result.get("reason") or result["state"]))
    return delivery(root)


def revise(root, args):
    card = open_project(root)
    context = card.get("table_context")
    if not context:
        raise ValueError("该历史稿未记录底表与数字章节，请先核对要修订的原稿及表格。")
    source = copy_source(root, args.supplement)
    addition = {"group": args.group, "source": se.citation(source, args.line), "table": context["table"]}
    if addition in context["supplements"]:
        return delivery(root)
    context = {**context, "supplements": [*context["supplements"], addition]}
    figures, _ = verified_figures(se.Sources(root), context)
    current = card["current_draft"]
    original = (root / current).read_bytes().decode()
    old = extract_numbers(original)
    ending = old[len(old.rstrip("\r\n")):]
    fresh = "\n".join(composition.numeric_section(figures)).rstrip("\n") + ending
    updated = original.replace(old, fresh, 1)
    oid = "rev-" + sha256((current + "\n" + updated).encode()).hexdigest()[:20]
    result = product_entry.scoped_revision(project_dir=root, original_rel=current, revised_text=updated,
              authorized_sections=["## 数字依据"], protected_texts=context.get("protected_texts", []),
              operation_id=oid, table_context=context)
    if result["state"] != "completed":
        raise ValueError(str(result.get("reason") or result.get("scope_check") or result["state"]))
    return delivery(root)


def project_files(root, card):
    names = {"project-card.json", card["current_draft"]}
    current_sheet = None
    if card.get("research_desk", {}).get("working"):
        from research_working import checked_copy
        current_sheet = checked_copy(root, card["research_desk"])
        names.update(card["working_sheets"])
    for group in [card["deliverables"], *card["material_coverage"].values(),
                  card["protected"]["originals"], card["protected"]["hand_edits"]]:
        names.update(r["path"] for r in group if isinstance(r, dict) and r.get("path"))
    names.update(p.relative_to(root).as_posix() for p in (root / "cards").glob("*.json") if not p.is_symlink())
    names = {rel for rel in names if not rel.startswith("strategy/")}
    for rel in names:
        path = Path(rel)
        if path.suffix.lower() in PRIVATE_MEDIA or any(part.startswith(".") for part in path.parts):
            raise ValueError("完整底稿引用了录音、视频或本机私有文件。可以交仅原单包和空白表，或用已同意分享的摘录建立独立底稿。")
    working = card.get("research_desk", {}).get("working")
    members = {rel: current_sheet if rel == working else pc._confined(root, rel).read_bytes()
               for rel in sorted(names)}
    # Older hand-edited cards may have registered operational records as source material.
    # Preserve real source bindings, while exporting only the explicitly selected research.
    for name in ["project-card.json", *(n for n in members if n.startswith("cards/") and n.endswith(".json"))]:
        saved = json.loads(members[name])
        changed = False
        for group in [saved.get("deliverables", []), *saved.get("material_coverage", {}).values(),
                      *saved.get("protected", {}).values()]:
            filtered = [row for row in group if not (isinstance(row, dict) and str(row.get("path", "")).startswith("strategy/"))]
            if len(filtered) != len(group):
                group[:] = filtered
                changed = True
        if changed:
            members[name] = (json.dumps(saved, ensure_ascii=False, indent=2) + "\n").encode()
    for marker in root.glob("经营会一页-*/本次交付.json"):
        marker_rel = marker.relative_to(root).as_posix()
        manifest = pc._confined(root, marker_rel)
        if manifest.is_symlink():
            continue
        saved = json.loads(manifest.read_bytes())
        files = ["可编辑稿.html", "阅读稿.pdf"] if saved.get("pages") == 1 else ["可编辑稿.html"]
        batch = {}
        for name in files:
            rel = (manifest.parent / name).relative_to(root).as_posix()
            batch[rel] = pc._confined(root, rel).read_bytes()
        if [pc._sha(data) for data in batch.values()] != saved.get("deliveredSha256"):
            raise ValueError("该项目已有会议交件与原交付摘要不符，请核对后交接。")
        members.update(batch)
        members[marker_rel] = manifest.read_bytes()
    return members


def handover(root, target=None, *, original=None, output_dir=None, share_scope="full", preview=False, expected_head=None):
    import research_method
    from research_forms import FORMS, safe_csv
    if share_scope not in SHARE_SCOPES:
        raise ValueError("请选择分享范围。")
    with draft_head.locked(root):
        card = open_project(root)
        if not card.get("head_protocol"):
            raise ValueError("请先把历史项目的已核稿保存为当前版本再打包。")
        desk = card.get("research_desk", {})
        if expected_head and desk.get("head") != expected_head:
            raise ValueError("打包期间另有一次修订，请重开项目取回一致的交件。")
        track = desk.get("track")
        op = original or research_method.selected(root)
        method, records = research_method.package_records(root, op) if op else (None, {})
        if share_scope == "receipt-only":
            headers = FORMS[track][2] if track in FORMS else ["待核事项", "证据或原文", "所见结果"]
            members = {BLANK_SHEET: safe_csv([list(headers) + ["填写人", "日期"]])}
            disclosure = "随包带所选原单和一张全新的空白表。" if op else "随包带一张全新的空白表。"
            disclosure += "材料摘要、引文和手填内容留在原项目。核对材料原话须请原持有人查看原件。"
            introduction = "在接班空白记录表中登记新取得的证据。"
            label = "仅原单交接" if op else "空白交接"
        else:
            members = project_files(root, card)
            sources = desk.get("selection")
            if sources:
                selection = json.loads(members[sources])
                material_paths = selection.get("archived_sources", {})
            else:
                material_paths = {n:n for n in members if n.startswith("inputs/")}
            if not all(rel in members for rel in material_paths.values()):
                raise ValueError("交接包中找不到选定原件的对应路径。")
            disclosure = "随包带可编辑底稿、引用原件或所选摘要和当前可填写的工作表；已有手填按原字节保留。" if desk.get("working") else "随包带可编辑底稿及其依据。"
            if op:
                disclosure += "本次查询凭据随包。"
            introduction = ("[打开交接时的底稿](" + card["current_draft"] + ")。"
                            "从项目根目录重开可核对引文、保留手填内容并继续修订。")
            if track == "feasibility" and desk.get("working") in members:
                introduction += "\n\n[打开本版可填写试验表](" + desk["working"] + ")。按表中首列的项目名称续填末栏。"
                trial = selection.get("spec", {}).get("trial_record", {}) if sources else {}
                previous = trial.get("previous_working")
                if previous and previous in members:
                    introduction += "\n\n[核对旧版手填原件](" + previous + ")。旧表按原字节保留。"
            label = {"investment": "投研跟踪交接", "feasibility": "可研试验交接", "fieldwork": "调研走访交接"}.get(track, "底稿交接")
        members.update(records)
        if op:
            introduction += f"\n\n查询单号为 {op}。{method['message']}\n把项目解压到新目录，请研报助手按该原号核回当时的决定。"
        overview = {"schema": "paper.share.v1", "scope": share_scope, "original": op,
                    "disclosure": disclosure, "members": sorted([*members, SHARE_MANIFEST, "接手本次交付.md"])}
        if share_scope == "full":
            overview["materials"] = sorted(material_paths)
            overview["materialPaths"] = material_paths
            if material_paths:
                introduction += "\n\n材料名与包内文件\n" + "\n".join(f"- {name} → {rel}" for name,rel in sorted(material_paths.items()))
        result = {"members": overview["members"], "method": method, "share_manifest": overview,
                  "disclosure": disclosure, "share_scope": share_scope}
        if preview:
            return result
        members[SHARE_MANIFEST] = (json.dumps(overview, ensure_ascii=False, indent=2) + "\n").encode()
        members["接手本次交付.md"] = ("# 接手本次交付\n\n" + disclosure + "\n\n" + introduction + "\n").encode()
        automatic = target is None
        if automatic:
            fingerprints = [(rel, sha256(raw).hexdigest()) for rel, raw in sorted(members.items())]
            key = sha256(json.dumps(fingerprints, ensure_ascii=False).encode()).hexdigest()[:20]
            target = Path(output_dir) / "交接稿" / key / (label + "包.zip")
            target.parent.mkdir(parents=True, exist_ok=True)
        target = Path(target)
        with TemporaryDirectory(dir=target.parent) as tmp:
            stage = Path(tmp) / "handover.zip"
            if target.is_symlink():
                raise ValueError("请选择普通文件位置。")
            if not target.exists():
                with ZipFile(stage, "x", compression=ZIP_DEFLATED) as archive:
                    for rel, raw in sorted(members.items()):
                        archive.writestr(rel, raw)
            verify = stage if stage.exists() else target
            with ZipFile(verify) as check:
                if sorted(check.namelist()) != sorted(members) or any(check.read(rel) != raw for rel, raw in members.items()):
                    raise ValueError("已有同名文件的内容不同，请保留原件，另选交接包名称。")
                if method:
                    restored = Path(tmp) / "fresh"
                    for rel in records:
                        path = restored / rel
                        path.parent.mkdir(parents=True, exist_ok=True)
                        path.write_bytes(check.read(rel))
                    research_method.verify_portable(restored, method)
            if stage.exists():
                (os.rename if os.name == "nt" else os.link)(stage, target)
        if share_scope == "full":
            result.update(delivery(root))
        return {**result, "handover": str(target.resolve())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    start_p = subs.add_parser("start", help="从原件、逐行引文与采购等决策问题生成首稿")
    for flag in ("table", "title", "question"):
        start_p.add_argument("--" + flag, required=True)
    start_p.add_argument("--reader", default="负责人")
    start_p.add_argument("--source", action="append", default=[])
    start_p.add_argument("--finding", nargs=2, metavar=("文件名#L行号", "有依据的业务判断"), action="append", default=[])
    start_p.add_argument("--cite", action="append", default=[], metavar="文件名#L行号")
    start_p.add_argument("--keep", action="append", default=[])
    revise_p = subs.add_parser("revise", help="以新收到的原话补分母，只改数字章节")
    revise_p.add_argument("--supplement", required=True, help="逐字保存来信的新文件")
    revise_p.add_argument("--group", required=True)
    revise_p.add_argument("--line", required=True, type=int)
    open_p = subs.add_parser("open", help="从便携项目和实际文件恢复最新稿")
    hand_p = subs.add_parser("handover", help="生成同事可解压并继续使用的项目")
    hand_p.add_argument("--out", type=Path, help="新交接包的路径。预览时可省略。")
    hand_p.add_argument("--preview", action="store_true", help="列出分享范围及将携带的文件。")
    share_scope_args(hand_p)
    hand_p.add_argument("--original", help="本次交接选用的原查询单号")
    for sub in (start_p, revise_p, open_p, hand_p):
        sub.add_argument("--project", type=Path, required=True)
    args = parser.parse_args()
    root = args.project.resolve()
    try:
        if args.command == "start":
            root.mkdir(parents=True, exist_ok=True)
            result = start(root, args)
        elif args.command == "revise":
            result = revise(root, args)
        elif args.command == "handover":
            if not args.preview and args.out is None:
                parser.error("导出请指定 --out；预览可用 --preview。")
            result = handover(root, args.out, original=args.original, share_scope=args.share_scope, preview=args.preview)
        else:
            result = delivery(root)
        print(json.dumps(result, ensure_ascii=False))
    except (OSError, ValueError, KeyError) as err:
        parser.exit(2, f"{err}\n")


if __name__ == "__main__":
    main()
