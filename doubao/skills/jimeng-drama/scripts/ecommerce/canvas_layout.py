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
GROUP_PADDING = 40
AUTO_HORIZONTAL_GAP = 240
AUTO_VERTICAL_GAP = FRAME_GAP
AUTO_LAYOUT_STRATEGIES = (
    "horizontal-directed-cluster",
    "vertical-directed-cluster",
    "dag-layered",
    "incremental-stress",
    "component-packing",
    "grid",
)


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


_LAST_CANVAS_EDGES: dict[str, dict] = {}


def document_groups(doc: dict[str, dict]) -> list[dict]:
    """兼容旧 CLI 摘要漏掉 builtin/group 的场景，从原始 document 提取顶层与嵌套分组。"""
    return [
        {
            "groupId": gid,
            "name": (node.get("data") or {}).get("title") or "",
            "members": list(node.get("children") or []),
        }
        for gid, node in (doc or {}).items()
        if isinstance(node, dict) and node.get("type") in ("group", "builtin/group")
    ]


def canvas_view(project: Path, runner=jn) -> tuple[dict[str, dict], list[dict], dict[str, dict]]:
    global _LAST_CANVAS_EDGES
    nodes = canvas_nodes(project, runner=runner)
    env = runner(project, "canvas", "get", "--full")
    if not env.get("ok"):
        raise RuntimeError(json.dumps({"ok": False, "error": env.get("error")}, ensure_ascii=False))
    data = env.get("data") or {}
    document = data.get("document") or {}
    doc = document.get("nodes") or {}
    _LAST_CANVAS_EDGES = document.get("edges") or {}
    # 合并摘要 groups 与 document_groups（保留摘要里可能出现的 mock 组，同时补全 builtin/group）
    by_id: dict[str, dict] = {}
    for g in data.get("groups") or []:
        if g.get("groupId"):
            by_id[g["groupId"]] = g
    for dg in document_groups(doc):
        by_id.setdefault(dg["groupId"], dg)
    return nodes, list(by_id.values()), doc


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
    scene_prefixes = {
        k.rsplit(".", 1)[0]
        for k, n in nodes.items()
        if k.startswith("cast/") and n.get("type") == "scene"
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
            if ntype == "scene" or (ntype == "image" and prefix in scene_prefixes):
                buckets["场景"].append(key)
            elif ntype == "role" or (ntype == "image" and (prefix in role_prefixes or key.endswith(".原图"))):
                buckets["角色"].append(key)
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
                is_sb = key.startswith("shots/")
                base, _, variant = (FINAL_SEG, "", "") if seg == FINAL_SEG else seg.partition(".")
                eps.setdefault(ep, []).append(
                    (base == FINAL_SEG, natural(base), not is_sb, bool(variant), natural(variant), key)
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
    for ep in sorted(eps):
        shot_groups[f"第{ep}集分镜"] = [k for *_, k in sorted(eps[ep])]
    if full:
        shot_groups[FULL_GROUP] = sorted(full, key=natural)

    return asset_groups, shot_groups


def _shot_parts(key: str) -> tuple[int, str, str, bool] | None:
    m = SHOT_KEY.fullmatch(key)
    if not m:
        return None
    ep = int(m.group(1) or m.group(3))
    seg = m.group(2) or m.group(4)
    is_sb = key.startswith("shots/")
    if seg == FINAL_SEG:
        return ep, FINAL_SEG, "", is_sb
    base, _, variant = seg.partition(".")
    return ep, base, variant, is_sb


def _node_box(card: dict | None) -> dict[str, float] | None:
    """读取节点/分组的展开态包围盒（折叠分组优先取 expandedSize，容忍 null 字段）。"""
    if not isinstance(card, dict):
        return None
    x, y = card.get("x"), card.get("y")
    if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
        return None
    data = card.get("data") or {}
    exp = data.get("expandedSize") if data.get("collapsed") else None
    w = exp.get("w") if isinstance(exp, dict) and isinstance(exp.get("w"), (int, float)) else card.get("w")
    h = exp.get("h") if isinstance(exp, dict) and isinstance(exp.get("h"), (int, float)) else card.get("h")
    if not isinstance(w, (int, float)) or not isinstance(h, (int, float)):
        return None
    return {"x": float(x), "y": float(y), "w": float(w), "h": float(h)}


def _boxes_overlap(a: dict[str, float], b: dict[str, float]) -> bool:
    return a["x"] < b["x"] + b["w"] and a["x"] + a["w"] > b["x"] and a["y"] < b["y"] + b["h"] and a["y"] + a["h"] > b["y"]


def _find_free_origin(
    x: float,
    y: float,
    width: float,
    height: float,
    obstacles: list[dict[str, float]],
    gap: float = FRAME_GAP,
) -> tuple[float, float]:
    cx, cy = float(x), float(y)
    for _ in range(256):
        cand = {"x": cx, "y": cy, "w": width, "h": height}
        hit = next((o for o in obstacles if _boxes_overlap(cand, o)), None)
        if hit is None:
            return cx, cy
        cy = max(cy + 1.0, hit["y"] + hit["h"] + gap)
    return cx, cy


def _move_nodes(project: Path, node_ids: list[str], dx: float, dy: float, runner=jn) -> dict:
    payload = {"nodeIds": list(node_ids), "delta": {"x": round(float(dx), 2), "y": round(float(dy), 2)}}
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tmp:
        json.dump(payload, tmp, ensure_ascii=False)
        tmp_path = tmp.name
    try:
        return runner(project, "layout", "move", "--input-file", tmp_path)
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass


def _card_size(key: str, nodes: dict[str, dict], doc: dict[str, dict]) -> tuple[float, float]:
    nid = (nodes.get(key) or {}).get("nodeId")
    card = (doc or {}).get(nid) or {}
    w, h = card.get("w"), card.get("h")
    if isinstance(w, (int, float)) and isinstance(h, (int, float)) and w > 0 and h > 0:
        return float(w), float(h)
    return tuple(float(v) for v in SLOT.get((nodes.get(key) or {}).get("type", "video"), (270, 480)))


def _plan_shot_pipeline(
    keys: list[str],
    nodes: dict[str, dict],
    doc: dict[str, dict],
    origin_x: float,
    origin_y: float,
) -> list[dict] | None:
    ordered: dict[str, dict] = {}
    for key in keys:
        parts = _shot_parts(key)
        if not parts:
            ordered.setdefault(key, {"top": [], "videos": []})["videos"].append((False, key))
            continue
        _, base, variant, is_sb = parts
        col = ordered.setdefault(base, {"top": [], "videos": []})
        if is_sb:
            col["top"].append(key)
        else:
            col["videos"].append((bool(variant), key))
    has_2d_col = any(
        (col["top"] and col["videos"]) or len(col["top"]) > 1 or len(col["videos"]) > 1
        for col in ordered.values()
    )
    cols = []
    for base, col in ordered.items():
        top = sorted(col["top"], key=natural)
        videos = sorted(col["videos"], key=lambda item: (item[0], natural(item[1])))
        if videos:
            cols.append({"base": base, "top": top, "main": videos[0][1], "variants": [k for _, k in videos[1:]]})
        elif top and not has_2d_col:
            cols.append({"base": base, "top": [], "main": top[0], "variants": top[1:]})
        elif top:
            cols.append({"base": base, "top": top, "main": None, "variants": []})
    regular_cols = [c for c in cols if c["base"] != FINAL_SEG]
    final_cols = [c for c in cols if c["base"] == FINAL_SEG]
    if not any(c["top"] or c["variants"] for c in cols) and not (final_cols and len(regular_cols) >= SHOT_COLUMNS):
        return None
    if not regular_cols:
        regular_cols, final_cols = cols, []

    placements: list[dict] = []
    band_y = origin_y + GROUP_PADDING
    first_main_y: float | None = None
    max_band_right = origin_x + GROUP_PADDING
    for start in range(0, len(regular_cols), SHOT_COLUMNS):
        band = regular_cols[start:start + SHOT_COLUMNS]
        top_h = 0.0
        main_h = 0.0
        col_sizes = []
        for col in band:
            t_sizes = [_card_size(k, nodes, doc) for k in col["top"]]
            m_size = _card_size(col["main"], nodes, doc) if col["main"] else None
            v_sizes = [_card_size(k, nodes, doc) for k in col["variants"]]
            col_top_h = sum(h for _, h in t_sizes) + GAP * max(0, len(t_sizes) - 1) if t_sizes else 0.0
            top_h = max(top_h, col_top_h)
            if m_size:
                main_h = max(main_h, m_size[1])
            widths = [*(w for w, _ in t_sizes), *(w for w, _ in v_sizes)]
            if m_size:
                widths.append(m_size[0])
            col_w = max(widths) if widths else float(SLOT["video"][0])
            col_sizes.append((col, col_w, t_sizes, m_size, v_sizes, col_top_h))
        main_y = band_y + (top_h + GAP if top_h > 0 else 0.0)
        if first_main_y is None:
            first_main_y = main_y
        col_x = origin_x + GROUP_PADDING
        band_bottom = main_y + main_h
        for col, col_w, t_sizes, m_size, v_sizes, col_top_h in col_sizes:
            if col["top"]:
                ty = main_y - GAP - col_top_h
                for tk, (_, th) in zip(col["top"], t_sizes):
                    placements.append({"key": tk, "x": round(col_x, 2), "y": round(ty, 2)})
                    ty += th + GAP
            if col["main"]:
                placements.append({"key": col["main"], "x": round(col_x, 2), "y": round(main_y, 2)})
            vy = main_y + main_h + GAP
            for vk, (_, vh) in zip(col["variants"], v_sizes):
                placements.append({"key": vk, "x": round(col_x, 2), "y": round(vy, 2)})
                vy += vh + GAP
                band_bottom = max(band_bottom, vy - GAP)
            max_band_right = max(max_band_right, col_x + col_w)
            col_x += col_w + GAP
        band_y = band_bottom + GAP * 2

    if final_cols:
        fx = max_band_right + GAP
        fy_main = first_main_y if first_main_y is not None else (origin_y + GROUP_PADDING)
        for col in final_cols:
            t_sizes = [_card_size(k, nodes, doc) for k in col["top"]]
            m_size = _card_size(col["main"], nodes, doc) if col["main"] else None
            v_sizes = [_card_size(k, nodes, doc) for k in col["variants"]]
            col_top_h = sum(h for _, h in t_sizes) + GAP * max(0, len(t_sizes) - 1) if t_sizes else 0.0
            widths = [*(w for w, _ in t_sizes), *(w for w, _ in v_sizes)]
            if m_size:
                widths.append(m_size[0])
            col_w = max(widths) if widths else float(SLOT["video"][0])
            if col["top"]:
                ty = max(origin_y + GROUP_PADDING, fy_main - GAP - col_top_h)
                for tk, (_, th) in zip(col["top"], t_sizes):
                    placements.append({"key": tk, "x": round(fx, 2), "y": round(ty, 2)})
                    ty += th + GAP
            if col["main"]:
                placements.append({"key": col["main"], "x": round(fx, 2), "y": round(fy_main, 2)})
            vy = fy_main + (m_size[1] if m_size else 0.0) + GAP
            for vk, (_, vh) in zip(col["variants"], v_sizes):
                placements.append({"key": vk, "x": round(fx, 2), "y": round(vy, 2)})
                vy += vh + GAP
            fx += col_w + GAP
    return placements


def _group_box_estimate(name: str, keys: list[str], is_shots: bool, nodes: dict[str, dict], doc: dict[str, dict]) -> tuple[float, float]:
    if SHOT_GROUP.fullmatch(name):
        placements = _plan_shot_pipeline(keys, nodes, doc, 0.0, 0.0)
        if placements:
            max_x = max(p["x"] + _card_size(p["key"], nodes, doc)[0] for p in placements)
            max_y = max(p["y"] + _card_size(p["key"], nodes, doc)[1] for p in placements)
            min_x = min(p["x"] for p in placements)
            min_y = min(p["y"] for p in placements)
            return (max_x - min_x) + 2 * GROUP_PADDING, (max_y - min_y) + 2 * GROUP_PADDING
    cols = SHOT_COLUMNS if is_shots else ROW_SLOTS.get(name, ROW_SLOTS_DEFAULT)
    sizes = {k: _card_size(k, nodes, doc) for k in keys}
    if not sizes:
        return 400.0, 400.0
    # 与 group arrange / Go flowGridLayout.plan 共用分块换行与最小槽位规则，避免原图+默认成对换行低估组高
    cells = [SLOT[t] for t in {nodes[k].get("type") for k in keys} if t in SLOT]
    cell_w = max([*(w for w, _ in sizes.values()), *(w for w, _ in cells)])
    cell_h = max([*(h for _, h in sizes.values()), *(h for _, h in cells)])
    uniform_h = bool(cells)
    slot, y, row_h, max_x, max_y = 0, 0.0, 0.0, 0.0, 0.0
    for block in chunks_of(name, keys):
        if slot > 0 and slot + len(block) > cols:
            y += (cell_h if uniform_h else row_h) + GAP
            slot, row_h = 0, 0.0
        for key in block:
            if slot == cols:
                y += (cell_h if uniform_h else row_h) + GAP
                slot, row_h = 0, 0.0
            w, h = sizes[key]
            max_x = max(max_x, slot * (cell_w + GAP) + w)
            max_y = max(max_y, y + h)
            row_h = max(row_h, h)
            slot += 1
    return max_x + 2 * GROUP_PADDING, max_y + 2 * GROUP_PADDING


def chunks_of(group: str, keys: list[str]) -> list[list[str]]:
    """同一商品/角色/场景的不同视角或版本、同一段的分镜图和视频挨着放。"""
    out: list[tuple[str, list[str]]] = []
    for key in keys:
        if group in ("商品", "角色", "场景"):
            tag = key.rsplit(".", 1)[0]
        elif SHOT_GROUP.fullmatch(group):
            parts = _shot_parts(key)
            tag = parts[1] if parts else key
        else:
            tag = group
        if out and out[-1][0] == tag:
            out[-1][1].append(key)
        else:
            out.append((tag, [key]))
    return [chunk for _, chunk in out]


def _group_edge_owners(group_ids: list[str], doc: dict[str, dict], edges: dict[str, dict] | None) -> set[str]:
    if not edges or len(group_ids) < 2:
        return set()
    target = set(group_ids)
    parents = {nid: card.get("parentId") for nid, card in (doc or {}).items() if isinstance(card, dict) and card.get("parentId")}
    for gid in group_ids:
        for cid in ((doc or {}).get(gid) or {}).get("children") or []:
            parents[cid] = gid  # 以最新分组 children 为准，覆盖重排前的旧 parentId

    def owner(nid: str | None) -> str | None:
        cur, seen = nid, set()
        while cur and cur not in seen:
            if cur in target:
                return cur
            seen.add(cur)
            cur = parents.get(cur)
        return None

    linked: set[str] = set()
    for e in edges.values():
        s, t = owner(e.get("source")), owner(e.get("target"))
        if s and t and s != t:
            linked.add(s)
            linked.add(t)
    return linked


def _has_cross_group_edges(group_ids: list[str], doc: dict[str, dict], edges: dict[str, dict] | None) -> bool:
    return bool(_group_edge_owners(group_ids, doc, edges))


def _push_colliding_managed(
    project: Path,
    moved_gid: str,
    live_boxes: dict[str, dict[str, float]],
    managed_gids: list[str],
    locked_boxes: list[dict[str, float]],
    runner=jn,
) -> None:
    """增量扩组或落位撞到其他已托管顶层组时，沿最小位移推开并确保已定稿的被推组之间互不重叠。"""
    queue = [moved_gid]
    anchored = {moved_gid}
    for _ in range(len(managed_gids) * 4 + 4):
        if not queue:
            break
        src_id = queue.pop(0)
        src_box = live_boxes.get(src_id)
        if not src_box:
            continue
        candidates = sorted(
            (oid for oid in managed_gids if oid != src_id and oid not in anchored and live_boxes.get(oid)),
            key=lambda oid: (live_boxes[oid]["x"], live_boxes[oid]["y"]),
        )
        for other_id in candidates:
            other_box = live_boxes[other_id]
            if not _boxes_overlap(src_box, other_box):
                continue
            shift_right = (src_box["x"] + src_box["w"] + FRAME_GAP) - other_box["x"]
            shift_down = (src_box["y"] + src_box["h"] + FRAME_GAP) - other_box["y"]
            settled_obs = [*locked_boxes, *(live_boxes[k] for k in anchored if k in live_boxes)]
            order = [("x", shift_right), ("y", shift_down)] if (0 < shift_right <= shift_down or shift_down <= 0) else [("y", shift_down), ("x", shift_right)]
            chosen: tuple[float, float] | None = None
            for axis, step in order:
                if step <= 0:
                    continue
                cx = other_box["x"] + (step if axis == "x" else 0.0)
                cy = other_box["y"] + (step if axis == "y" else 0.0)
                for _ in range(64):
                    cand = {"x": cx, "y": cy, "w": other_box["w"], "h": other_box["h"]}
                    hit = next((o for o in settled_obs if _boxes_overlap(cand, o)), None)
                    if hit is None:
                        chosen = (cx, cy)
                        break
                    if axis == "x":
                        cx = max(cx + 1.0, hit["x"] + hit["w"] + FRAME_GAP)
                    else:
                        cy = max(cy + 1.0, hit["y"] + hit["h"] + FRAME_GAP)
                if chosen is not None:
                    break
            if chosen is None:
                all_obs = [*locked_boxes, *(b for k, b in live_boxes.items() if k != other_id)]
                chosen = _find_free_origin(other_box["x"], other_box["y"], other_box["w"], other_box["h"], all_obs)
            dx, dy = chosen[0] - other_box["x"], chosen[1] - other_box["y"]
            if abs(dx) > 1e-6 or abs(dy) > 1e-6:
                env = _move_nodes(project, [other_id], dx, dy, runner=runner)
                if env.get("ok"):
                    live_boxes[other_id] = {
                        "x": chosen[0],
                        "y": chosen[1],
                        "w": other_box["w"],
                        "h": other_box["h"],
                    }
                    anchored.add(other_id)
                    queue.append(other_id)


def _finalize_pipeline_semantics(
    project: Path,
    managed_by_name: dict[str, str],
    strategy: str,
    linked_gids: set[str],
    runner=jn,
) -> list[dict]:
    """在 SDK layout auto 后兜底业务语义顺序：全部分集按集号单调递增、无边资产回资产列、全剧成片永居末端。返回移动失败列表。"""
    all_ep_count = sum(1 for n in managed_by_name if SHOT_GROUP.fullmatch(n))
    has_unlinked_non_script = any(gid not in linked_gids and n != "剧本" for n, gid in managed_by_name.items())
    if all_ep_count < 2 and not has_unlinked_non_script and FULL_GROUP not in managed_by_name:
        return []
    get_env = runner(project, "canvas", "get", "--full")
    if not get_env.get("ok"):
        return [{"group": "*", "groupId": None, "error": (get_env.get("error") or {}).get("message") or "canvas get failed"}]
    raw_nodes = ((get_env.get("data") or {}).get("document") or {}).get("nodes") or {}
    boxes: dict[str, dict[str, float]] = {}
    for name, gid in managed_by_name.items():
        box = _node_box(raw_nodes.get(gid))
        if box:
            boxes[name] = box
    if not boxes:
        return []
    is_vertical = strategy == "vertical-directed-cluster"
    errors: list[dict] = []

    def try_move(group_name: str, gid: str, fx: float, fy: float) -> bool:
        b = boxes[group_name]
        dx, dy = fx - b["x"], fy - b["y"]
        if abs(dx) <= 1e-6 and abs(dy) <= 1e-6:
            return True
        res = _move_nodes(project, [gid], dx, dy, runner=runner)
        if res.get("ok"):
            boxes[group_name] = {"x": fx, "y": fy, "w": b["w"], "h": b["h"]}
            return True
        errors.append({
            "group": group_name,
            "groupId": gid,
            "error": (res.get("error") or {}).get("message") or "layout move failed",
        })
        return False

    all_eps = sorted(
        (int(SHOT_GROUP.fullmatch(n).group(1)), n)
        for n in managed_by_name
        if SHOT_GROUP.fullmatch(n) and n in boxes
    )
    linked_eps = [(num, n) for num, n in all_eps if managed_by_name[n] in linked_gids]
    ep_name_set = {n for _, n in all_eps}

    # 1. 未参与 layout auto 的无边资产组（如未被引用的道具/商品）放回资产列底端，绝不落到剧本左侧
    non_ep_placed = [
        boxes[n] for n, gid in managed_by_name.items()
        if n in boxes and n not in ep_name_set and n != FULL_GROUP and (gid in linked_gids or n == "剧本")
    ]
    asset_names = [n for n in ("商品", "角色", "场景", "道具") if n in boxes]
    linked_assets = [boxes[n] for n in asset_names if managed_by_name[n] in linked_gids]
    script_box = boxes.get("剧本")
    for name in asset_names:
        gid = managed_by_name[name]
        if gid in linked_gids:
            continue
        b = boxes[name]
        if linked_assets:
            tx = min(a["x"] for a in linked_assets) if not is_vertical else max(a["x"] + a["w"] for a in linked_assets) + FRAME_GAP
            ty = max(a["y"] + a["h"] for a in linked_assets) + FRAME_GAP if not is_vertical else min(a["y"] for a in linked_assets)
        elif script_box:
            tx, ty = script_box["x"] + script_box["w"] + FRAME_GAP, script_box["y"]
        else:
            tx, ty = b["x"], b["y"]
        obs = [*non_ep_placed, *(boxes[n] for _, n in linked_eps)]
        fx, fy = _find_free_origin(tx, ty, b["w"], b["h"], obs)
        try_move(name, gid, fx, fy)
        non_ep_placed.append(boxes[name])
        linked_assets.append(boxes[name])

    # 2. 合并有边与无边分集组，统一按集号（第1集 -> 第2集 -> 第3集...）单调排布，避免出现 1, 3, 2 乱序
    has_unlinked_eps = len(linked_eps) < len(all_eps)
    need_ep_reorder = has_unlinked_eps
    if not need_ep_reorder and len(linked_eps) >= 2:
        coords = [boxes[n]["x"] if is_vertical else boxes[n]["y"] for _, n in linked_eps]
        need_ep_reorder = coords != sorted(coords)
    placed_ep_boxes: list[dict[str, float]] = []
    if need_ep_reorder and all_eps:
        if not is_vertical:
            target_x = min(boxes[n]["x"] for _, n in linked_eps) if linked_eps else max((p["x"] + p["w"] for p in non_ep_placed), default=0.0) + FRAME_GAP
            cur_y = min(boxes[n]["y"] for _, n in linked_eps) if linked_eps else min((p["y"] for p in non_ep_placed), default=0.0)
            for _, ep_name in all_eps:
                b = boxes[ep_name]
                fx, fy = _find_free_origin(target_x, cur_y, b["w"], b["h"], [*non_ep_placed, *placed_ep_boxes])
                moved = try_move(ep_name, managed_by_name[ep_name], fx, fy)
                placed_ep_boxes.append(boxes[ep_name])
                cur_y = (boxes[ep_name]["y"] if moved else fy) + b["h"] + FRAME_GAP
        else:
            cur_x = min(boxes[n]["x"] for _, n in linked_eps) if linked_eps else min((p["x"] for p in non_ep_placed), default=0.0)
            target_y = min(boxes[n]["y"] for _, n in linked_eps) if linked_eps else max((p["y"] + p["h"] for p in non_ep_placed), default=0.0) + FRAME_GAP
            for _, ep_name in all_eps:
                b = boxes[ep_name]
                obs = [*non_ep_placed, *placed_ep_boxes]
                fx, fy = float(cur_x), float(target_y)
                for _ in range(128):
                    cand = {"x": fx, "y": fy, "w": b["w"], "h": b["h"]}
                    hit = next((o for o in obs if _boxes_overlap(cand, o)), None)
                    if hit is None:
                        break
                    fx = max(fx + 1.0, hit["x"] + hit["w"] + FRAME_GAP)
                moved = try_move(ep_name, managed_by_name[ep_name], fx, fy)
                placed_ep_boxes.append(boxes[ep_name])
                cur_x = (boxes[ep_name]["x"] if moved else fx) + b["w"] + FRAME_GAP
    else:
        placed_ep_boxes = [boxes[n] for _, n in all_eps]

    # 3. 无论全剧成片是否有连线，均在分集定稿后校验其位于最末且不与任何组重叠
    placed_boxes = [*non_ep_placed, *placed_ep_boxes]
    if FULL_GROUP in boxes:
        gid = managed_by_name[FULL_GROUP]
        b = boxes[FULL_GROUP]
        overlaps_any = any(_boxes_overlap(b, p) for p in placed_boxes)
        if placed_ep_boxes:
            if is_vertical:
                tx = min(e["x"] for e in placed_ep_boxes)
                ty = max(e["y"] + e["h"] for e in placed_ep_boxes) + FRAME_GAP
                misplaced = b["y"] < ty - 1e-6
            else:
                tx = max(e["x"] + e["w"] for e in placed_ep_boxes) + FRAME_GAP
                ty = min(e["y"] for e in placed_ep_boxes)
                misplaced = b["x"] < tx - 1e-6
        else:
            tx = max((p["x"] + p["w"] for p in placed_boxes), default=0.0) + FRAME_GAP
            ty = min((p["y"] for p in placed_boxes), default=0.0)
            misplaced = b["x"] < tx - 1e-6
        if gid not in linked_gids or overlaps_any or misplaced:
            fx, fy = _find_free_origin(tx, ty, b["w"], b["h"], placed_boxes)
            try_move(FULL_GROUP, gid, fx, fy)
    return errors


def layout_canvas(
    project: Path,
    relayout: bool = False,
    runner=jn,
    strategy: str = "horizontal-directed-cluster",
) -> dict:
    if not (project / ".jimeng" / "config.json").exists():
        return {"ok": False, "error": "剧目录还没绑定画布：先在剧目录下执行 jimeng-novel init"}

    state_path = project / LAYOUT_STATE_FILE
    had_state = state_path.exists()
    state = json.loads(state_path.read_text(encoding="utf-8")) if had_state else {}

    nodes, groups, doc = canvas_view(project, runner=runner)
    edges = _LAST_CANVAS_EDGES if (relayout and strategy != "grid") else None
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
                and not (doc.get(group["groupId"]) or {}).get("parentId")
                and set(group.get("members") or []) <= refs):
            keep[name] = group["groupId"]
            titles[name] = group["name"]
            continue
        # 首次对存量画布运行（无 .canvas-layout.json）时，接管唯一同名且成员全属本桶的顶层标准组
        if not had_state:
            adoptable = [
                g for g in groups
                if g.get("name") == name
                and not (doc.get(g["groupId"]) or {}).get("parentId")
                and set(g.get("members") or []) <= refs
            ]
            if len(adoptable) == 1:
                keep[name] = adoptable[0]["groupId"]
                titles[name] = adoptable[0]["name"]
                # 首次接管存量标准组后即刻登记，避免本次成员未变跳过重排时丢失托管记录
                saved[name] = {"id": adoptable[0]["groupId"], "title": adoptable[0]["name"]}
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
                and name == saved[bucket]["title"] and not (doc.get(gid) or {}).get("parentId")):
            env = runner(project, "group", "dissolve", "--group-id", gid)
            done.append({"group": name, "action": "dissolve", "ok": bool(env.get("ok"))})
            if env.get("ok"):
                del saved[bucket]
                mine_ids.add(gid)
        protected.update(members)

    for name, keys in wanted.items():
        wanted[name] = [k for k in keys if k not in protected and nodes[k]["nodeId"] not in protected]
    ours_ids = {nodes[k]["nodeId"] for keys in wanted.values() for k in keys}
    unmanaged_roots = [
        v for node_id, v in doc.items()
        if isinstance(v, dict) and not v.get("parentId") and node_id not in ours_ids and node_id not in mine_ids
    ]
    unmanaged_root_boxes = [b for v in unmanaged_roots if (b := _node_box(v)) is not None]
    rightmost = max((b["x"] + b["w"] for b in unmanaged_root_boxes), default=None)
    origin = state.get("layout_origin", [0, 0])
    if relayout:
        origin = [0 if rightmost is None else rightmost + FRAME_GAP, 0]
    elif rightmost is not None:
        origin = [max(origin[0], rightmost + FRAME_GAP), origin[1]]
    state["layout_origin"] = origin

    x, y = state["layout_origin"]
    all_ok = all(item["ok"] for item in done)
    live_managed_boxes: dict[str, dict[str, float]] = {}
    for gid in mine_ids:
        b = _node_box(doc.get(gid))
        if b is not None:
            live_managed_boxes[gid] = b
    managed_by_name: dict[str, str] = {}
    managed_group_ids: list[str] = []
    doc_after = dict(doc)
    for name, keys in wanted.items():
        if not keys:
            continue
        is_shots = name in shot_groups
        existing_gid = keep.get(name)
        group_doc = doc.get(existing_gid) if existing_gid else None
        # 优先读取已被本轮前置分组推开后的实时坐标，避免用运行初的旧 doc 覆盖
        group_box = live_managed_boxes.get(existing_gid) or (_node_box(group_doc) if group_doc is not None else None)
        target_member_ids = {nodes[k]["nodeId"] for k in keys}
        existing_children = group_doc.get("children") if isinstance(group_doc, dict) else None
        existing_members = set(existing_children) if isinstance(existing_children, list) else None
        if (not relayout and existing_gid and group_box is not None
                and existing_members == target_member_ids
                and not any(_boxes_overlap(group_box, lock) for lock in unmanaged_root_boxes)):
            saved[name] = {"id": existing_gid, "title": titles[name]}
            managed_group_ids.append(existing_gid)
            managed_by_name[name] = existing_gid
            live_managed_boxes[existing_gid] = group_box
            if is_shots:
                y = max(y, group_box["y"] + group_box["h"] + FRAME_GAP)
            else:
                x = max(x, group_box["x"] + group_box["w"] + FRAME_GAP)
            continue

        if not relayout and existing_gid and group_box is not None:
            est_w, est_h = _group_box_estimate(name, keys, is_shots, nodes, doc)
            cand = {"x": group_box["x"], "y": group_box["y"], "w": est_w, "h": est_h}
            if any(_boxes_overlap(cand, lock) for lock in unmanaged_root_boxes):
                other_obs = [*unmanaged_root_boxes, *(b for k, b in live_managed_boxes.items() if k != existing_gid)]
                gx, gy = _find_free_origin(x, y, est_w, est_h, other_obs)
            else:
                gx, gy = group_box["x"], group_box["y"]
        elif not relayout:
            est_w, est_h = _group_box_estimate(name, keys, is_shots, nodes, doc)
            other_obs = [*unmanaged_root_boxes, *(b for k, b in live_managed_boxes.items() if k != existing_gid)]
            gx, gy = _find_free_origin(x, y, est_w, est_h, other_obs)
        else:
            gx, gy = x, y

        placements = _plan_shot_pipeline(keys, nodes, doc, gx, gy) if SHOT_GROUP.fullmatch(name) else None
        if placements is not None:
            spec: dict = {"name": titles[name], "nodes": placements}
        else:
            cells = [SLOT[t] for t in {nodes[k].get("type") for k in keys} if t in SLOT]
            columns = SHOT_COLUMNS if is_shots else ROW_SLOTS.get(name, ROW_SLOTS_DEFAULT)
            spec = {
                "name": titles[name],
                "columns": columns,
                "origin": {"x": gx, "y": gy},
                "gap": GAP,
                "nodes": [c if len(c) > 1 else c[0] for c in chunks_of(name, keys)],
            }
            if cells:
                spec["cellWidth"] = max(w for w, _ in cells)
                spec["cellHeight"] = max(h for _, h in cells)
        if existing_gid:
            spec["groupId"] = existing_gid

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
        gid = data["groupId"]
        saved[name] = {"id": gid, "title": titles[name]}
        managed_group_ids.append(gid)
        managed_by_name[name] = gid
        frame = data["frame"]
        new_box = {"x": float(frame["x"]), "y": float(frame["y"]), "w": float(frame["width"]), "h": float(frame["height"])}
        live_managed_boxes[gid] = new_box
        doc_after[gid] = {**(doc_after.get(gid) or {}), "children": list(target_member_ids)}
        if not relayout:
            _push_colliding_managed(project, gid, live_managed_boxes, list(live_managed_boxes.keys()), unmanaged_root_boxes, runner=runner)
        if data.get("changed"):
            done.append(
                {
                    "group": name,
                    "action": "create" if data.get("created") else "arrange",
                    "keys": len(keys),
                    "ok": True,
                }
            )
        if is_shots:
            y = max(y, new_box["y"] + new_box["h"] + FRAME_GAP)
        else:
            x = max(x, new_box["x"] + new_box["w"] + FRAME_GAP)

    if all_ok and relayout and strategy != "grid" and not unmanaged_roots:
        linked_gids = _group_edge_owners(managed_group_ids, doc_after, edges)
        if linked_gids:
            auto_ids = [
                gid for name, gid in managed_by_name.items()
                if gid in linked_gids or name == "剧本"
            ]
            if len(auto_ids) >= 2:
                payload = {
                    "nodeIds": auto_ids,
                    "strategy": strategy,
                    "isolatedPlacement": "left",
                    "horizontalGap": AUTO_HORIZONTAL_GAP,
                    "verticalGap": AUTO_VERTICAL_GAP,
                }
                with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tmp:
                    json.dump(payload, tmp, ensure_ascii=False)
                    tmp_path = tmp.name
                try:
                    auto_env = runner(project, "layout", "auto", "--input-file", tmp_path)
                finally:
                    try:
                        os.unlink(tmp_path)
                    except OSError:
                        pass
                if auto_env.get("ok"):
                    finalize_errors = _finalize_pipeline_semantics(project, managed_by_name, strategy, linked_gids, runner=runner)
                    entry = {"group": "*", "action": "layout_auto", "strategy": strategy,
                             "groups": len(auto_ids), "ok": not finalize_errors}
                    if finalize_errors:
                        all_ok = False
                        entry["errors"] = finalize_errors
                    done.append(entry)
                else:
                    done.append({"group": "*", "action": "layout_auto_skipped", "strategy": strategy,
                                 "warning": (auto_env.get("error") or {}).get("message"), "ok": True})

    state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"ok": all_ok, "origin": state["layout_origin"], "groups": done}


def main(argv: list[str] | None = None) -> int:
    utf8_stdio()
    parser = argparse.ArgumentParser(description="电商短剧画布确定性分组排版（避免分组重叠）")
    parser.add_argument("--project", type=Path, default=Path("."), help="剧项目目录（默认当前目录）")
    parser.add_argument("--relayout", action="store_true", help="重新计算画布起点并按流水线重排全部本剧分组")
    parser.add_argument("--strategy", choices=AUTO_LAYOUT_STRATEGIES, default="horizontal-directed-cluster",
                        help="--relayout 时跨组自动布局策略（默认 horizontal-directed-cluster）")
    args = parser.parse_args(argv)

    try:
        result = layout_canvas(args.project.resolve(), relayout=args.relayout, strategy=args.strategy)
    except RuntimeError as exc:
        print(str(exc))
        return 1

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
