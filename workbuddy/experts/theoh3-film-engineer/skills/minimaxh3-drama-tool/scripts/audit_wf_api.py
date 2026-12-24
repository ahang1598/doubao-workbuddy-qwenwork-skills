#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工作流 API 级校验器（最强验证）
=================================
与 `audit_wf_h3.py` 的区别：
  - audit_wf_h3.py：读源码/静态映射，能抓拼写错，但抓不到枚举值与组合规则
  - **本脚本**：走ComfyUI 运行中的 `/object_info` API，拿**服务真实注册的**
    INPUT_TYPES 校验，并可用 `/prompt` 做端到端提交验证

为什么必须走 API（2026-10-07 实测踩坑）
----------------------------------------
1. `NODE_CLASS_MAPPINGS` 只含旧式节点（65 个），新版走 ComfyExtension
   延迟注册（500+），静态查不到 → KeyError 不代表节点不存在
2. 组合型节点的输入是**枚举 + 动态组合**（如 `upscale_model` 是
   `['interpolation'] + upscale_model_names()`），静态无法知道合法值
3. 有些节点要求 `forceInput=True`（必须连线，不能填值），
   填错会在提交时才报错

⚠️ 本机代理会劫持 urllib/curl（502），脚本已强制绕过：
    os.environ.pop('http_proxy', ...) + ProxyHandler({})

用法
----
    # 1) 先起 ComfyUI（脚本会检测）
    python audit_wf_api.py --port 8192
    python audit_wf_api.py --port 8192 --submit# 连构图一起提交验证
"""
import argparse
import json
import os
import sys
import urllib.request

# 🔴 必须清掉代理，否则连127.0.0.1 也会 502（本机实测）
for _k in ("http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY",
           "all_proxy", "ALL_PROXY"):
    os.environ.pop(_k, None)
os.environ["NO_PROXY"] = "127.0.0.1,localhost"
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

SCRIPTS = os.path.dirname(os.path.abspath(__file__))


def api_get(port, path, timeout=25):
    with _OPENER.open("http://127.0.0.1:%d%s" % (port, path),
                      timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def api_post(port, path, payload, timeout=60):
    req = urllib.request.Request(
        "http://127.0.0.1:%d%s" % (port, path),
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST")
    with _OPENER.open(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _merge_face_refine(base_wf, images_ref):
    """把人脸精修片段合并进完整工作流（用于 API 校验）。

    `h3_face_refine_chain()` 设计成**片段返回** —— 它要插在 `_core()` 之后、
    采样之前，单独提交必然「悬空引用」。校验时必须补齐上游节点。
    """
    wf = dict(base_wf)
    wf["gvc"] = {"class_type": "GetVideoComponents",
                 "inputs": {"video": ["sv", 0]}}
    import wf_h3 as _H
    # ⚠️ `h3_i2v` 的H3 节点 id 是 **"cond"**（不是 "i2v"），
    #    latent 取它的第 2 出口 —— 名字写错会报「悬空引用」。
    h3_node = "cond" if "cond" in base_wf else "i2v"
    frag, _model_out, _img_out = _H.h3_face_refine_chain(
        ["lora", 0], [h3_node, 1], images_ref)
    wf.update(frag)
    return wf


def collect_cases():
    """收集要校验的工作流用例。"""
    cases = []
    if SCRIPTS not in sys.path:
        sys.path.insert(0, SCRIPTS)
    try:
        import wf_h3 as H
        cases += [
            ("wf_h3.i2v", lambda: H.h3_i2v("t", first_frame="a.png")),
            ("wf_h3.i2v+尾帧", lambda: H.h3_i2v("t", first_frame="a.png",
                                            last_frame="b.png")),
            ("wf_h3.r2v", lambda: H.h3_r2v("t", refs=["a.png", "b.png"])),
            ("wf_h3.multikey", lambda: H.h3_multikey("t", [(0, "a.png"),
                                                          (40, "b.png")])),
            ("wf_h3.dialogue", lambda: H.h3_dialogue("t", "a.wav", "a.png",
                                                      audio_at=12)),
            ("wf_h3.shot+cn", lambda: H.h3_shot("t", refs=["a.png"],
                                              control_video="c.mp4")),
            # H3 原生人脸精修（ComfyUI-H3-FaceRefine）
            # ⚠️ h3_face_refine_chain 返回的是**片段**，要嵌进已有工作流，
            #    所以这里造一个完整图再合并，否则会报「悬空引用」。
            ("wf_h3.人脸精修链",
             lambda: _merge_face_refine(
                 H.h3_i2v("t", first_frame="a.png"),
                 ["gvc", 0])),
            # R2V 参考 LoRA（锁身份关键）
            ("wf_h3.r2v+ref_lora",
             lambda: H.h3_r2v("t", refs=["a.png", "b.png"], ref_lora=True)),
            ("wf_h3.r2v+ref_lora+accel",
             lambda: H.h3_r2v("t", refs=["a.png"], ref_lora=True,
                              accel="sage_chunk")),
            # 三层加速（宣传四大能力之一）
            ("wf_h3.accel=sage", lambda: H.h3_i2v("t", first_frame="a.png",
                                                  accel="sage")),
            ("wf_h3.accel=sage_chunk",
             lambda: H.h3_i2v("t", first_frame="a.png", accel="sage_chunk")),
            ("wf_h3.accel=max", lambda: H.h3_i2v("t", first_frame="a.png",
                                                accel="max")),
        ]
    except Exception as e:                                          # noqa
        print("[warn] 无法导入 wf_h3: %s" % e)
    try:
        import wf_h3_director as D
        cases += [
            ("director.t2va", lambda: D.director_t2va("t", sec=5)),
            ("director.i2va", lambda: D.director_i2va("t", "a.png", sec=5)),
            ("director.r2va", lambda: D.director_r2va("t", ["a.png"], sec=5)),
            ("director.multikey", lambda: D.director_multikey(
                "t", [(0, "a.png"), (40, "b.png")], sec=3)),
            ("director.audio", lambda: D.director_audio_drive(
                "t", "a.wav", sec=3, audio_at=12)),
            # 三大能力组合
            ("director.accel+二采",
             lambda: D.director_t2va("t", sec=5, accel="sage_chunk", upscale=2.0)),
            ("director.人脸精修",
             lambda: D.director_i2va("t", "a.png", sec=5,
                                     face_model="GFPGANv1.4.pth")),
            ("director.全开",
             lambda: D.director_t2va("t", sec=5, accel="max", upscale=2.0,
                                     face_model="codeformer.pth")),
        ]
    except Exception as e:                                          # noqa
        print("[warn] 无法导入 wf_h3_director: %s" % e)
    try:
        import krea2_to_h3 as K
        cases += [
            ("K2单图→I2VA",
             lambda: K.krea2_to_h3_i2v("k2.png", "p", sec=5)),
            ("K2多图→R2V",
             lambda: K.krea2_to_h3_r2v(["a.png", "b.png"], "p", sec=5)),
            ("K2四视图→R2V",
             lambda: K.character_sheet_to_h3(
                 "f.png", "s.png", "b.png", "c.png", "p", sec=5)),
        ]
    except Exception as e:                                          # noqa
        print("[warn] 无法导入 krea2_to_h3: %s" % e)
    return cases


def check(port, submit=False):
    try:
        stats = api_get(port, "/system_stats", timeout=20)
    except Exception as e:                                          # noqa
        print("✗ 连不上 ComfyUI（端口 %d）：%s" % (port, str(e)[:70]))
        print("  先启动：start_comfyui.bat（默认 8189）或指定 --port")
        return 2

    print("=" * 72)
    print("工作流 API 级校验")
    print("=" * 72)
    print("ComfyUI %s | RAM %.1f GB 空闲 %.1f GB" % (
        stats["system"].get("comfyui_version", "?"),
        stats["system"]["ram_total"] / 1024 ** 3,
        stats["system"]["ram_free"] / 1024 ** 3))
    print()

    # 一次性拉全部节点定义，避免逐个请求
    info = api_get(port, "/object_info", timeout=90)
    print("服务已注册节点: %d 个\n" % len(info))

    total_err = 0
    for label, fn in collect_cases():
        try:
            wf = fn()
        except Exception as e:                                      # noqa
            print("[FAIL] %-22s 构图异常: %s" % (label, e))
            total_err += 1
            continue

        errs = []
        unknown = set()
        for nid, node in wf.items():
            ct = node["class_type"]
            if ct not in info:
                unknown.add(ct)
                continue
            spec = info[ct]["input"]
            allowed = set(spec.get("required", {})) | set(spec.get("optional", {}))
            # Autogrow 动态槽
            allowed |= {k for k in allowed if k.endswith("_")}
            for k in (node.get("inputs") or {}):
                if k.startswith(("ref_image_", "ref_video_", "ref_audio_")):
                    continue
                if k not in allowed:
                    errs.append("%s: 非法输入 '%s'（合法: %s）"
                                % (nid, k, sorted(allowed)[:8]))

        # 悬空引用
        ids = set(wf)
        for nid, node in wf.items():
            for k, v in (node.get("inputs") or {}).items():
                if isinstance(v, list) and v and isinstance(v[0], str) \
                        and v[0] not in ids:
                    errs.append("%s: 悬空引用 %s -> %s" % (nid, k, v[0]))
                elif isinstance(v, dict):
                    for kk, vv in v.items():
                        if isinstance(vv, list) and vv and isinstance(vv[0], str) \
                                and vv[0] not in ids:
                            errs.append("%s.%s: 悬空引用 -> %s" % (nid, kk, vv[0]))

        if unknown:
            errs.append("未注册节点: %s" % ", ".join(sorted(unknown)))

        # 端到端提交（会真正跑起来，慎用）
        if submit and not errs:
            payload = {"prompt": wf, "client_id": "audit"}
            try:
                r = api_post(port, "/prompt", payload, timeout=90)
                if "error" in r:
                    errs.append("提交被拒: %s" % json.dumps(
                        r["error"], ensure_ascii=False)[:220])
                elif "node_errors" in r and r["node_errors"]:
                    errs.append("节点错误: %s" % json.dumps(
                        r["node_errors"], ensure_ascii=False)[:220])
                else:
                    print("       [提交成功 prompt_id=%s]" % r.get("prompt_id"))
            except Exception as e:                                  # noqa
                errs.append("提交异常: %s" % str(e)[:150])

        if errs:
            print("[FAIL] %-22s %d 个问题" % (label, len(errs)))
            for e in errs[:5]:
                print("        - %s" % e)
            total_err += len(errs)
        else:
            print("[ OK ] %-22s %2d 节点" % (label, len(wf)))

    print("\n" + "=" * 72)
    print("结论: %s（问题 %d）" % ("全部通过" if total_err == 0 else "有问题", total_err))
    print("=" * 72)
    return 1 if total_err else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8189)
    ap.add_argument("--submit", action="store_true",
                    help="额外做 /prompt 端到端提交（会真的开始渲染）")
    a = ap.parse_args()
    sys.exit(check(a.port, a.submit))
