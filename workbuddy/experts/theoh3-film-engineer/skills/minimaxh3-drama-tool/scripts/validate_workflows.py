#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用 ComfyUI 的真实节点 schema 校验工作流：节点存在性、必填项、端口类型、连线合法性。

直接复用 ComfyUI 自身的节点定义，不做猜测。任何不合法接线都会在这里暴露。
"""
import json
import os
import re
import sys
import glob

# 可选：设置 COMFYUI_SRC 指向 ComfyUI 源码目录时，才把 comfy/ 加入导入路径
# （当前校验走 /object_info 实时拉取 + 本地缓存，不依赖重导入，故默认不加）
_COMFY_SRC = os.environ.get("COMFYUI_SRC")
if _COMFY_SRC:
    sys.path.insert(0, _COMFY_SRC)
    sys.path.insert(0, os.path.join(_COMFY_SRC, "comfy_extras"))

WORKFLOW_DIR = (os.environ.get("H3_WORKFLOW_DIR")
                or os.path.normpath(os.path.join(
                    os.path.dirname(os.path.abspath(__file__)),
                    "..", "references")))

# 手工维护的期望签名（来自 object_info 实测，避免加载整个 ComfyUI 的重依赖）
# type -> {input_name: type}
SIG = {}

def _is_pseudo_type(t):
    """ComfyUI 的动态类型伪类型：静态 schema 无法判定，运行时才解析。

    典型例子是 `ComfySwitchNode` 的输出 `COMFY_MATCHTYPE_V3`——它会依据
    接入的分支类型（此处是 INT）决定实际类型。把它当普通类型比对会产生
    大量误报，掩盖真正的接线错误。
    """
    return isinstance(t, str) and (t.startswith("COMFY_") or t == "*")


def load_sig(path):
    """读本地 object_info 缓存；缺失/损坏返回 {}（由调用方决定是否中止）。"""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_sig(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)


def main():
    # object_info 优先实时拉取（签名会随 ComfyUI 升级变化，用旧快照会漏判），
    # 失败再回退本地缓存。
    cache = os.environ.get("H3_OBJECT_INFO") or os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "object_info.json")
    base = os.environ.get("COMFYUI_BASE_URL", "http://127.0.0.1:8189").rstrip("/")
    oi = None
    try:
        import urllib.request
        with urllib.request.urlopen(base + "/object_info", timeout=120) as r:
            oi = json.loads(r.read().decode("utf-8"))
        print("[info] object_info 实时获取：%s（%d 节点）" % (base, len(oi)))
        try:
            save_sig(cache, oi)
        except Exception:
            pass
    except Exception as e:
        print("[warn] 拉取 object_info 失败（%s），回退本地缓存 %s" % (e, cache))
        oi = load_sig(cache)

    if not oi:
        # 没有节点 schema 时，逐节点校验会把每个节点误报成"类不存在"——
        # 那是假失败；也不能静默跳过（那就是假通过）。明确中止并给出解法。
        print("[error] 拿不到 object_info：实时拉取失败且本地缓存缺失/为空。")
        print("        解法：① 先启动 ComfyUI（默认 %s）再跑本脚本；" % base)
        print("        ② 或用环境变量 H3_OBJECT_INFO 指向一份已有的 object_info.json。")
        return 2

    files = sorted(glob.glob(os.path.join(WORKFLOW_DIR, "wf_*_api.json")))
    if not files:
        print("未找到工作流")
        return 1

    all_ok = True
    for path in files:
        name = os.path.basename(path)
        with open(path, "r", encoding="utf-8") as f:
            wf = json.load(f)
        errs = []
        warns = []

        # 重复节点 ID 检测：JSON 里同名 key 会被后写入的静默覆盖，
        # 导致连线指向错误节点（例如加速链 42 被 AddGuide 42 覆盖，
        # BasicGuider.model 与 .conditioning 双双指向 SageAttention）。
        # object_info 校验无法发现这类错误，必须单独查。
        raw_text = open(path, "r", encoding="utf-8").read()
        dup = {}
        def _scan(m):
            dup[m.group(1)] = dup.get(m.group(1), 0) + 1
        for m in re.finditer(r'^\s{2}"(\d+)"\s*:\s*\{\s*\n\s*"class_type"', raw_text, re.M):
            _scan(m)
        for nid_s, cnt in sorted(dup.items()):
            if cnt > 1:
                errs.append("节点 ID %s 在文件中出现 %d 次（JSON 同名 key 会静默覆盖，"
                            "导致连线指向错误节点）" % (nid_s, cnt))

        # 已知结构性冲突：TeaCache 与依赖 args["layout"] 的节点不能共存。
        #   comfy_extras/nodes_minimax_h3.py L509（FunControlNet.after_block）读 args["layout"]
        #     并用 args["layout"].audio_pos；
        #   ComfyUI-DaSiWa-Nodes/nodes/nodes_minimax_h3_cache.py L199 构造的 args 不含 layout。
        # 实测叠加后报 KeyError: 'layout'，无法靠参数规避，只能禁用 TeaCache。
        LAYOUT_DEPENDENT = {
            "MiniMaxH3FunControlNetApply",
            "MiniMaxH3InpaintLatent",
            "MiniMaxH3SetGenerationMask",
            "MiniMaxH3TimelineSelfLiftSampler",
            "MiniMaxH3FiniteLatentContinuation",
        }
        types_here = set(n.get("class_type") for n in wf.values())
        if "MiniMaxH3Cache" in types_here:
            clash = sorted(types_here & LAYOUT_DEPENDENT)
            if clash:
                errs.append("TeaCache(MiniMaxH3Cache) 与 %s 结构性冲突："
                            "TeaCache 的 args 字典不含 layout，会抛 KeyError: 'layout'。"
                            "请在该链禁用 TeaCache" % ", ".join(clash))

        for nid, node in wf.items():
            ct = node.get("class_type")
            spec = oi.get(ct)
            if spec is None:
                errs.append("节点 %s: 类 %s 不存在" % (nid, ct))
                continue
            req = (spec.get("input", {}) or {}).get("required", {}) or {}
            opt = (spec.get("input", {}) or {}).get("optional", {}) or {}
            inputs = node.get("inputs", {}) or {}

            for name_in, meta in req.items():
                # names/prefix 型动态槽在 API Format 下以「外层名.槽名」出现，
                # 不存在裸名，因此不参与「缺必填项」判定。
                if isinstance(meta, list) and meta and meta[0] == "COMFY_AUTOGROW_V3":
                    continue
                if name_in not in inputs:
                    errs.append("节点 %s(%s): 缺必填项 %s" % (nid, ct, name_in))
                    continue
                want = meta[0] if isinstance(meta, list) and meta else meta
                got = inputs[name_in]
                # 连线值是 [nodeId, idx]
                if isinstance(got, list) and len(got) == 2 and isinstance(got[0], str):
                    src_id, src_idx = got
                    if src_id not in wf:
                        errs.append("节点 %s(%s): %s 连线指向不存在的节点 %s"
                                    % (nid, ct, name_in, src_id))
                    else:
                        src_spec = oi.get(wf[src_id].get("class_type"))
                        if src_spec:
                            # 注意：object_info 里 output_name 是「显示名」
                            # （如 AddGuide 的 ['positive']），
                            # 真实「类型」在 output 数组（如 ["CONDITIONING"]）。
                            # 必须读 output，否则会把显示名当类型比对而误报。
                            outs = src_spec.get("output") or []
                            if src_idx >= len(outs):
                                errs.append("节点 %s(%s): %s 取 src[%d] 但 %s 只有 %d 个输出"
                                            % (nid, ct, name_in, src_idx,
                                               wf[src_id].get("class_type"), len(outs)))
                            elif want != outs[src_idx] and not _is_pseudo_type(outs[src_idx]):
                                errs.append("节点 %s(%s): %s 期望 %s 实得 %s"
                                            % (nid, ct, name_in, want, outs[src_idx]))
                else:
                    # 字面量：校验枚举/数值范围
                    if want == "COMBO" and isinstance(meta, list) and len(meta) > 1:
                        opts = (meta[1] or {}).get("options") or []
                        if opts and got not in opts:
                            errs.append("节点 %s(%s): %s 值 %r 不在枚举 %s"
                                        % (nid, ct, name_in, got, opts[:6]))
                    if want == "INT" and isinstance(meta, list) and len(meta) > 1:
                        rng = meta[1] or {}
                        if "min" in rng and got is not None and got < rng["min"]:
                            errs.append("节点 %s(%s): %s=%r 小于 min %s"
                                        % (nid, ct, name_in, got, rng["min"]))
                        if "max" in rng and got is not None and got > rng["max"]:
                            errs.append("节点 %s(%s): %s=%r 大于 max %s"
                                        % (nid, ct, name_in, got, rng["max"]))
                        if "step" in rng and isinstance(rng["step"], int) and rng["step"] > 1:
                            if got % rng["step"] != 0:
                                warns.append("节点 %s(%s): %s=%r 不是 step %d 的倍数"
                                             % (nid, ct, name_in, got, rng["step"]))
                        warns.append("   （H3 align_frame_count 向上对齐到 17k+5，此为网格偏移提示，非错误）")

            # 未声明的输入项（拼写错误 / 动态槽）
            # COMFY_AUTOGROW_V3 动态槽在 API Format 下的真实参数名分两类：
            #  prefix 型：「外层输入名.展开名」，如 ref_images.ref_image_0
            #    （comfy_api/latest/_io.py L2044 handle_prefix + L1076 '.'.join）
            #  names 型：槽名直接就是 names 列表里的名字，如 values.a / expression 的 a
            #    （L1180 走 is_names 分支，槽名不加点号）
            autogen_prefixes = {}
            autogen_names = set()
            for _k, _meta in list(req.items()) + list(opt.items()):
                if isinstance(_meta, list) and _meta and _meta[0] == "COMFY_AUTOGROW_V3":
                    tpl = (_meta[1] or {}).get("template") or {}
                    if tpl.get("names"):
                        # names 型：外层名.a / 外层名.b / ...
                        autogen_names.add(_k)
                    pfx = (tpl.get("prefix") or "").strip("_")
                    if pfx:
                        autogen_prefixes[_k] = pfx

            for k in inputs:
                if k in req or k in opt or k == "_meta":
                    continue
                # names 型合法形式： 外层名单字母
                if any(re.match(r"^%s\.[a-z]$" % re.escape(o), str(k))
                       for o in autogen_names):
                    continue
                # 错误形式：裸字母（漏了点号）
                if any(re.match(r"^[a-z]$", str(k)) for _ in autogen_names):
                    outer = sorted(autogen_names)[0]
                    errs.append("节点 %s(%s): %s 是 names 型动态槽裸名，"
                                "API Format 必须写成 %s.%s" % (nid, ct, k, outer, k))
                    continue
                # prefix 型合法形式： 外层名.展开名
                matched = False
                for outer, pfx in autogen_prefixes.items():
                    if re.match(r"^%s\.%s_?\d+$" % (re.escape(outer), re.escape(pfx)), str(k)):
                        matched = True
                        break
                if matched:
                    continue
                # 错误形式：裸展开名（无点号），会在执行期失败
                for outer, pfx in autogen_prefixes.items():
                    if re.match(r"^%s_?\d+$" % re.escape(pfx), str(k)):
                        errs.append("节点 %s(%s): %s 是动态槽裸名，API Format 必须写成 %s.%s"
                                    % (nid, ct, k, outer, k))
                        matched = True
                        break
                if matched:
                    continue
                errs.append("节点 %s(%s): 存在未声明输入 %s（拼写错误或版本不匹配）"
                            % (nid, ct, k))

        # 孤立 LoadImage 检测：提供了图片节点却没接到任何消费节点的输入上，
        # 这类错误 signature 校验抓不到（每个节点单独看都合法），
        # 但会让 Profile 绑定的 refImages 槽指向不存在的连线，或让 preflight
        # 报「节点 N 没有输入字段 ref_images.ref_image_K」。
        consumed = set()
        for node in wf.values():
            for v in (node.get("inputs", {}) or {}).values():
                if isinstance(v, list) and len(v) >= 2 and isinstance(v[0], str):
                    consumed.add(v[0])
        for nid, node in wf.items():
            if node.get("class_type") == "LoadImage" and nid not in consumed:
                warns.append("节点 %s(LoadImage, %s) 未接入任何消费节点——"
                             "该图片不会生效，且 Profile 的 refImages 槽会指向缺失的连线"
                             % (nid, (node.get("_meta") or {}).get("title", "")))

        status = "OK" if not errs else "FAIL"
        print("=" * 68)
        print("[%s] %s  节点=%d" % (status, name, len(wf)))
        for e in errs:
            print("   ERROR  " + e)
        for w in warns:
            print("   WARN   " + w)
        if not errs:
            print("   全部通过")
        if errs:
            all_ok = False

    print("=" * 68)
    print("总判定：" + ("全部通过" if all_ok else "存在错误，需修复"))
    return 0 if all_ok else 2


if __name__ == "__main__":
    sys.exit(main())
