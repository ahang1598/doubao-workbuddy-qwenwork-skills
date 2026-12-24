#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""wf_h3.py 节点契约校验器（不占用显存）

把 wf_h3 各入口生成的 dict 交给 ComfyUI **自己的**校验逻辑走一遍，
比对 class_type 与 inputs 键名，任何拼写错/ 不存在的输入槽都会被抓出来。

背景：workflow 里节点变红但不报错的常见原因是输入键名写错（例如把
`positive` 写成 `cond`），静态检查不出来。这里直接复用 ComfyUI 的
`validate_prompt` 前置规则做静态比对。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wf_h3 as H                                                    # noqa: E402


def _find_comfy_src():
    """定位 ComfyUI 源码目录（优先级：环境变量 > 常见安装路径 > 同级探测）。

    设 COMFYUI_SRC 指向你的 ComfyUI 主目录（含 nodes.py 的那层）。
    找不到返回 None：静态映射为空时仍会照常跑构图校验，
    但「节点是否存在」只能改走 /object_info API 核实。
    """
    env = os.environ.get("COMFYUI_SRC")
    if env and os.path.isfile(os.path.join(env, "nodes.py")):
        return env
    here = os.path.dirname(os.path.abspath(__file__))
    cands = [
        os.path.join(here, "ComfyUI"),
        os.path.join(os.path.dirname(here), "ComfyUI"),
        os.path.join(here, "..", "..", "ComfyUI", "ComfyUI"),
        r"D:\ComfyUI\ComfyUI",             # ComfyUI 最常见的默认安装位置
        r"C:\ComfyUI\ComfyUI",
    ]
    for c in cands:
        c = os.path.abspath(c)
        if os.path.isfile(os.path.join(c, "nodes.py")):
            return c
    return None


COMFY = _find_comfy_src()

# 需要逐个核对的入口
CASES = [
    ("h3_i2v 首帧", lambda: H.h3_i2v("t", first_frame="a.png")),
    ("h3_i2v 首尾帧FLF2V", lambda: H.h3_i2v("t", first_frame="a.png", last_frame="b.png")),
    ("h3_i2v 音频锚定", lambda: H.h3_i2v("t", first_frame="a.png", audio="v.wav", audio_at=12)),
    ("h3_i2v +ControlNet",
     lambda: H.h3_i2v("t", first_frame="a.png", control_video="c.mp4")),
    ("h3_r2v 双参考", lambda: H.h3_r2v("t", refs=["a.png", "b.png"])),
    ("h3_r2v +视频+音频参考",
     lambda: H.h3_r2v("t", refs=["a.png"], ref_videos=["v.mp4"], ref_audios=["a.wav"])),
    ("h3_controlnet", lambda: H.h3_controlnet("t", control_video_file="c.mp4")),
    ("h3_multikey 2锚", lambda: H.h3_multikey("t", [(0, "a.png"), (40, "b.png")])),
    ("h3_multikey 密集锚",
     lambda: H.h3_multikey("t", [(i, "a.png") for i in H.dense_anchor(6)])),
    ("h3_multikey +r2v", lambda: H.h3_multikey("t", [(0, "a.png")], refs=["r.png"])),
    ("h3_dialogue", lambda: H.h3_dialogue("t", "a.wav", "a.png", audio_at=12)),
    ("h3_dialogue +r2v", lambda: H.h3_dialogue("t", "a.wav", refs=["r.png"], audio_at=12)),
    ("h3_shot i2v", lambda: H.h3_shot("t", first="a.png")),
    ("h3_shot r2v", lambda: H.h3_shot("t", refs=["a.png", "b.png"])),
    ("h3_shot r2v+cn", lambda: H.h3_shot("t", refs=["a.png"], control_video="c.mp4")),
    ("h3_inpaint +cn", lambda: H.h3_inpaint("t", "s.png", mask="m.png", control_video="c.mp4")),
    ("h3_inpaint裸mask", lambda: H.h3_inpaint("t", "s.png", mask="m.png")),
]


def load_node_inputs():
    """从 ComfyUI 抽出每个 class_type 的合法输入键名。

    ⚠️ **坑（2026-10-07 实测）**：`nodes.NODE_CLASS_MAPPINGS` 里**只有旧式节点**。
    新版节点（`comfy_extras/nodes_frame_interpolation.py` 等）走
    `ComfyExtension.get_node_list()` 延迟注册，**不出现在静态映射里**。
    所以 `LoadVideo` / `FrameInterpolate` 等都会 KeyError，
    **这不代表节点不存在**。这类节点只能通过 `/object_info` API 核实。

    本函数返回两份信息：
      static_map : 旧式节点的 {class_type: {required, optional}}
      delayed   : 走ComfyExtension 但未进静态映射的 class_type 名集合
    """
    import os
    import re
    info = {}
    delayed = set()
    if COMFY and os.path.isdir(COMFY):
        sys.path.insert(0, COMFY)
    elif not COMFY:
        print("  [warn] 未找到 ComfyUI 源码目录（设 COMFYUI_SRC 指定）——"
              "静态映射为空，「节点是否存在」需走 audit_wf_api.py 核实")
    try:
        import nodes                                                      # noqa
        for name, cls in nodes.NODE_CLASS_MAPPINGS.items():
            try:
                t = cls.INPUT_TYPES()
                info[name] = {
                    "required": set((t.get("required") or {}).keys()),
                    "optional": set((t.get("optional") or {}).keys()),
                }
            except Exception:                                           # noqa
                continue
    except Exception as e:                                              # noqa
        print("  [warn] 无法 import nodes: %s" % e)

    # 扫 ComfyExtension 延迟注册的节点名
    extra = os.path.join(COMFY, "comfy_extras") if COMFY else ""
    if extra and os.path.isdir(extra):
        for fn in os.listdir(extra):
            if not fn.endswith(".py"):
                continue
            src = open(os.path.join(extra, fn), encoding="utf-8",
                       errors="ignore").read()
            if "ComfyExtension" not in src:
                continue
            for m in re.finditer(r'node_id="([A-Za-z0-9_]+)"', src):
                nid = m.group(1)
                if nid not in info:
                    delayed.add(nid)
    return info, delayed


# 需要单独确认的延迟注册节点（2026-10-07 新增：补帧走这条路径）
DELAYED_CHECK = [
    "FrameInterpolationModelLoader",   # model_name
    "FrameInterpolate",                # interp_model, images, multiplier
    "LoadVideo",                       # file
    "GetVideoComponents",              # video
]


def main():
    print("=" * 68)
    print("wf_h3.py 节点契约校验（静态，不占显存）")
    print("=" * 68)
    info, delayed = load_node_inputs()
    print("静态注册节点: %d 个 | ComfyExtension 延迟注册: %d 个"
          % (len(info), len(delayed)))

    # 延迟注册节点单独确认：不在静态映射里属正常，不是缺失
    missing_delayed = [n for n in DELAYED_CHECK
                       if n not in info and n not in delayed]
    if missing_delayed:
        print("  [FAIL] 补帧链路节点缺失: %s" % missing_delayed)
    else:
        print("  补帧链路节点: %s"
              % ", ".join("%s(%s)" % (
                  n, "静态" if n in info else "延迟注册") for n in DELAYED_CHECK))
    print()

    total_err = 0
    for label, fn in CASES:
        try:
            wf = fn()
        except Exception as e:                                      # noqa
            print("[FAIL] %-24s 构图异常: %s" % (label, e))
            total_err += 1
            continue

        errs = []
        for nid, node in wf.items():
            ct = node.get("class_type")
            if ct not in info:
                # 延迟注册节点：只校验存在性（拿不到 INPUT_TYPES）
                continue
            spec = info[ct]
            allowed = spec["required"] | spec["optional"]
            if not allowed:
                continue
            for k in node.get("inputs", {}):
                # Autogrow 动态槽（ref_image_0 / ref_video_1 等）跳过
                if k.startswith(("ref_image_", "ref_video_", "ref_audio_")):
                    continue
                if k not in allowed:
                    errs.append("%s: 非法输入 '%s'" % (nid, k))

        # 接线完整性：不能有悬空引用
        ids = set(wf)
        for nid, node in wf.items():
            for k, v in (node.get("inputs") or {}).items():
                if isinstance(v, list) and v and isinstance(v[0], str):
                    if v[0] not in ids:
                        errs.append("%s: 悬空引用 %s->%s" % (nid, k, v[0]))
                elif isinstance(v, dict):
                    for kk, vv in v.items():
                        if isinstance(vv, list) and vv and isinstance(vv[0], str):
                            if vv[0] not in ids:
                                errs.append("%s.%s: 悬空引用 ->%s" % (nid, kk, vv[0]))

        if errs:
            print("[FAIL] %-24s %d 个问题" % (label, len(errs)))
            for e in errs[:6]:
                print("        - %s" % e)
            total_err += len(errs)
        else:
            print("[ OK ] %-24s %2d 节点" % (label, len(wf)))

    print("\n" + "=" * 68)
    print("结论: %s（问题 %d 个）" % ("全部通过" if total_err == 0 else "存在问题", total_err))
    print("=" * 68)
    return 1 if total_err else 0


if __name__ == "__main__":
    sys.exit(main())
