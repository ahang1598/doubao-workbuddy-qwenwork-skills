#!/usr/bin/env python3
"""电商短剧画布确定性分组排版脚本（纯标准库）。

解决直接调用 `jimeng-novel group arrange` 未传 `origin` 与 `cellWidth/cellHeight`
导致多个分组叠在同一原点互相遮挡的问题。

用法：
  python3 canvas_layout.py --project <剧目录> [--relayout]
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

CLI = os.environ.get("JIMENG_NOVEL_BIN", "jimeng-novel")
LAYOUT_STATE_FILE = ".canvas-layout.json"

GAP = 40
FRAME_GAP = 200
ROW_SLOTS = {"剧本": 5}
ROW_SLOTS_DEFAULT = 3
SHOT_COLUMNS = 6
GROUP_ORDER = ("剧本", "商品", "角色", "场景", "道具")

# 每类节点的最小槽位（确保生成出图/视频后不互相挤叠；画布上更大的节点由 CLI 按实际尺寸算）
SLOT = {
    "text": (420, 360),
    "image": (380, 420),
    "role": (362, 468),
    "scene": (420, 372),
    "video": (420, 380),
}

SHOT_KEY = re.compile(r"E(\d+)/(.+)|shots/E(\d+)\.(.+)")
SHOT_GROUP = re.compile(r"第(\d+)集分镜")
FINAL_SEG = "成片"
FULL_KEY = re.compile(r"全剧/.+")
FULL_GROUP = "全剧成片"


def utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8")
            except Exception:
                pass


def natural(text: str) -> list:
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", text)]


def jn(project: Path, *args: str) -> dict:
    exe = shutil.which(CLI) or CLI
    r = subprocess.run(
        [exe, *args, "-j"],
        cwd=str(project),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    try:
        env = json.loads(r.stdout)
    except ValueError:
        env = {"status": "error", "error": {"message": (r.stdout + r.stderr).strip()[-400:]}}
    env["ok"] = env.get("status") in ("ok", "success")
    if not env["ok"] and not env.get("error"):
        env["error"] = {"message": (r.stderr or r.stdout).strip()[-400:]}
    return env


def canvas_nodes(project: Path, runner=jn) -> dict[str, dict]:
    nodes: dict[str, dict] = {}
    cursor = None
    while True:
        cmd = ["node", "list", "--full", "--config", "--limit", "100"]
        if cursor:
            cmd.extend(["--cursor", cursor])
        env = runner(project, *cmd)
        if not env.get("ok"):
            raise RuntimeError(json.dumps({"ok": False, "error": env.get("error")}, ensure_ascii=False))
        data = env.get("data") or {}
        for item in data.get("items") or []:
            key = item.get("key")
            if key:
                nodes[key] = item
        cursor = data.get("nextCursor")
        if not cursor:
            return nodes


def canvas_view(project: Path, runner=jn) -> tuple[dict[str, dict], list[dict], dict[str, dict]]:
    nodes = canvas_nodes(project, runner=runner)
    env = runner(project, "canvas", "get", "--full")
    if not env.get("ok"):
        raise RuntimeError(json.dumps({"ok": False, "error": env.get("error")}, ensure_ascii=False))
    data = env.get("data") or {}
    return nodes, data.get("groups") or [], (data.get("document") or {}).get("nodes") or {}


def _story_sort_key(key: str) -> tuple:
    if key == "story/setting":
        return (0, [])
    if key == "story/outline":
        return (1, [])
    return (2, natural(key))


def _cast_sort_key(key: str) -> tuple:
    base, _, suffix = key.rpartition(".")
    # 原图排在默认卡前，默认卡排在变体卡前，便于对照
    rank = 0 if suffix == "原图" else (1 if suffix == "默认" else 2)
    return (natural(base), rank, natural(suffix))


def classify_nodes(nodes: dict[str, dict]) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
    """按固定组序划分资产组（横向）与分镜/成片组（右侧纵向）。"""
    buckets: dict[str, list[str]] = {name: [] for name in GROUP_ORDER}
    role_prefixes = {
        k.rsplit(".", 1)[0]
        for k, n in nodes.items()
        if k.startswith("cast/") and n.get("type") == "role"
    }
    eps: dict[int, list[tuple]] = {}
    full: list[str] = []

    for key, node in nodes.items():
        ntype = node.get("type") or ""
        if key.startswith("story/"):
            buckets["剧本"].append(key)
        elif key.startswith("product/"):
            buckets["商品"].append(key)
        elif key.startswith("cast/"):
            prefix = key.rsplit(".", 1)[0]
            if ntype == "role" or (ntype == "image" and (key.endswith(".原图") or prefix in role_prefixes)):
                buckets["角色"].append(key)
            elif ntype == "scene":
                buckets["场景"].append(key)
            else:
                buckets["道具"].append(key)
        elif key.startswith("prop/"):
            buckets["道具"].append(key)
        elif FULL_KEY.fullmatch(key):
            full.append(key)
        else:
            m = SHOT_KEY.fullmatch(key)
            if m:
                ep = int(m.group(1) or m.group(3))
                seg = m.group(2) or m.group(4)
                eps.setdefault(ep, []).append(
                    (seg != FINAL_SEG, natural(seg), not key.startswith("shots/"), key)
                )

    asset_groups: dict[str, list[str]] = {}
    if buckets["剧本"]:
        asset_groups["剧本"] = sorted(buckets["剧本"], key=_story_sort_key)
    if buckets["商品"]:
        asset_groups["商品"] = sorted(buckets["商品"], key=natural)
    if buckets["角色"]:
        asset_groups["角色"] = sorted(buckets["角色"], key=_cast_sort_key)
    if buckets["场景"]:
        asset_groups["场景"] = sorted(buckets["场景"], key=_cast_sort_key)
    if buckets["道具"]:
        asset_groups["道具"] = sorted(buckets["道具"], key=natural)

    shot_groups: dict[str, list[str]] = {}
    if full:
        shot_groups[FULL_GROUP] = sorted(full, key=natural)
    for ep in sorted(eps):
        shot_groups[f"第{ep}集分镜"] = [k for *_, k in sorted(eps[ep])]

    return asset_groups, shot_groups


def chunks_of(group: str, keys: list[str]) -> list[list[str]]:
    """同一商品/角色/场景的不同视角或版本、同一段的分镜图和视频挨着放。"""
    out: list[tuple[str, list[str]]] = []
    for key in keys:
        if group in ("商品", "角色", "场景"):
            tag = key.rsplit(".", 1)[0]
        elif SHOT_GROUP.fullmatch(group):
            m = SHOT_KEY.fullmatch(key)
            tag = (m.group(2) or m.group(4)) if m else key
        else:
            tag = group
        if out and out[-1][0] == tag:
            out[-1][1].append(key)
        else:
            out.append((tag, [key]))
    return [chunk for _, chunk in out]


def layout_canvas(project: Path, relayout: bool = False, runner=jn) -> dict:
    if not (project / ".jimeng" / "config.json").exists():
        return {"ok": False, "error": "剧目录还没绑定画布：先在剧目录下执行 jimeng-novel init"}

    state_path = project / LAYOUT_STATE_FILE
    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {}

    nodes, groups, doc = canvas_view(project, runner=runner)
    asset_groups, shot_groups = classify_nodes(nodes)
    wanted: dict[str, list[str]] = {**asset_groups, **shot_groups}
    if not wanted:
        return {"ok": True, "groups": [], "message": "画布上暂无可编组节点"}

    # group arrange resolves a bare name against ALL canvas groups. Pick a free
    # name when a manual group occupies it, and reuse eligible groups by ID.
    saved = state.setdefault("managed_groups", {})
    by_id = {g["groupId"]: g for g in groups}
    occupied = {g.get("name") for g in groups}
    keep: dict[str, str] = {}
    titles: dict[str, str] = {}
    for name, keys in wanted.items():
        refs = set(keys) | {nodes[key]["nodeId"] for key in keys}
        previous = saved.get(name, {})
        group = by_id.get(previous.get("id"))
        if (group and group.get("name") == previous.get("title")
                and not doc.get(group["groupId"], {}).get("parentId")
                and set(group.get("members") or []) <= refs):
            keep[name] = group["groupId"]
            titles[name] = group["name"]
            continue
        title = name
        suffix = 1
        while title in occupied:
            title = f"{name}（电商短剧{suffix if suffix > 1 else ''}）"
            suffix += 1
        titles[name] = title

    saved_by_id = {record["id"]: bucket for bucket, record in saved.items()}
    mine_ids = set(keep.values())
    protected = set()
    done: list[dict] = []
    for group in groups:
        gid = group["groupId"]
        if gid in mine_ids:
            continue
        members = group.get("members") or []
        name = group.get("name") or ""
        bucket = saved_by_id.get(gid)
        if (not members and bucket and SHOT_GROUP.fullmatch(bucket)
                and name == saved[bucket]["title"] and not doc.get(gid, {}).get("parentId")):
            env = runner(project, "group", "dissolve", "--group-id", gid)
            done.append({"group": name, "action": "dissolve", "ok": bool(env.get("ok"))})
            if env.get("ok"):
                del saved[bucket]
                mine_ids.add(gid)
        protected.update(members)

    for name, keys in wanted.items():
        wanted[name] = [k for k in keys if k not in protected and nodes[k]["nodeId"] not in protected]
    ours_ids = {nodes[k]["nodeId"] for keys in wanted.values() for k in keys}
    # A saved origin may now be occupied, particularly when upgrading projects
    # whose old state did not record group ownership. Include protected frames
    # on ordinary runs too. Only an explicit relayout may move the origin left.
    right_edges = (v.get("x", 0) + v.get("w", 0) for node_id, v in doc.items()
                   if not v.get("parentId") and node_id not in ours_ids and node_id not in mine_ids)
    rightmost = max(right_edges, default=None)
    origin = state.get("layout_origin", [0, 0])
    if relayout:
        origin = [0 if rightmost is None else rightmost + FRAME_GAP, 0]
    elif rightmost is not None:
        origin = [max(origin[0], rightmost + FRAME_GAP), origin[1]]
    state["layout_origin"] = origin

    x, y = state["layout_origin"]
    all_ok = all(item["ok"] for item in done)
    for name, keys in wanted.items():
        if not keys:
            continue
        is_shots = name in shot_groups
        cells = [SLOT[t] for t in {nodes[k].get("type") for k in keys} if t in SLOT]
        columns = SHOT_COLUMNS if is_shots else ROW_SLOTS.get(name, ROW_SLOTS_DEFAULT)
        spec: dict = {
            "name": titles[name],
            "columns": columns,
            "origin": {"x": x, "y": y},
            "gap": GAP,
            "nodes": [c if len(c) > 1 else c[0] for c in chunks_of(name, keys)],
        }
        if cells:
            spec["cellWidth"] = max(w for w, _ in cells)
            spec["cellHeight"] = max(h for _, h in cells)
        if name in keep:
            spec["groupId"] = keep[name]

        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tmp:
            json.dump(spec, tmp, ensure_ascii=False)
            tmp_path = tmp.name
        try:
            env = runner(project, "group", "arrange", "--input-file", tmp_path)
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass

        if not env.get("ok"):
            all_ok = False
            done.append(
                {
                    "group": name,
                    "action": "arrange",
                    "ok": False,
                    "error": (env.get("error") or {}).get("message"),
                }
            )
            break

        data = env.get("data") or {}
        saved[name] = {"id": data["groupId"], "title": titles[name]}
        if data.get("changed"):
            done.append(
                {
                    "group": name,
                    "action": "create" if data.get("created") else "arrange",
                    "keys": len(keys),
                    "ok": True,
                }
            )
        frame = data["frame"]
        if is_shots:
            y = frame["y"] + frame["height"] + FRAME_GAP
        else:
            x = frame["x"] + frame["width"] + FRAME_GAP

    state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"ok": all_ok, "origin": state["layout_origin"], "groups": done}


def main(argv: list[str] | None = None) -> int:
    utf8_stdio()
    parser = argparse.ArgumentParser(description="电商短剧画布确定性分组排版（避免分组重叠）")
    parser.add_argument("--project", type=Path, default=Path("."), help="剧项目目录（默认当前目录）")
    parser.add_argument("--relayout", action="store_true", help="重新计算画布起点并重排全部本剧分组")
    args = parser.parse_args(argv)

    try:
        result = layout_canvas(args.project.resolve(), relayout=args.relayout)
    except RuntimeError as exc:
        print(str(exc))
        return 1

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
