#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""一键配置 H3Mise 的 ComfyUI Provider：导入 Profile → verify → 确认 configured。

关键点（均为实测踩过的坑）：
  1. H3Mise 的 ComfyUI provider.configured 要求 verification.status ∈
     {nodes_detected, verified}，光导入 Profile 不够，必须跑一次 verify。
  2. PUT /profile 会把 verification 重置为 unconfigured，所以顺序必须是
     先 PUT 再 verify。
  3. verify 会用 hasOwnProperty(node.inputs, inputName) 逐个校验映射，
     所以 refImages 的 nodeId 必须指向持有动态槽的节点（ReferenceToVideo），
     不能指向提供图片的 LoadImage。
  4. 写操作需要 h3mise_session cookie（HttpOnly），须先 GET /api/session。
"""
import json
import os
import sys
import urllib.request
import urllib.error
import re

def _load_json_any(path):
    """读工作流 JSON：兼容 .json 与 .md（从 ```json 代码块提取）。"""
    txt = open(path, "r", encoding="utf-8").read()
    if path.lower().endswith(".md"):
        m = re.search(r"```json\s*\n(.*?)\n```", txt, re.DOTALL)
        if m:
            return json.loads(m.group(1))
    return json.loads(txt)


H3MISE = "http://127.0.0.1:4789"
WF_DIR = (os.environ.get("H3_WORKFLOW_DIR")
          or os.path.normpath(os.path.join(
              os.path.dirname(os.path.abspath(__file__)),
              "..", "references")))


def get_session():
    req = urllib.request.Request(H3MISE + "/api/session", method="GET")
    with urllib.request.urlopen(req, timeout=30) as r:
        ck = r.headers.get("Set-Cookie", "").split("h3mise_session=")[-1].split(";")[0]
    if not ck:
        raise RuntimeError("未取得 h3mise_session cookie")
    return ck


def api(method, path, payload=None, timeout=180):
    ck = get_session()
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        H3MISE + path, data=data,
        headers={"Content-Type": "application/json", "Cookie": "h3mise_session=%s" % ck},
        method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read().decode("utf-8", "replace")
            try:
                return r.status, json.loads(body)
            except Exception:
                return r.status, body
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")


def status_report(tag):
    code, res = api("GET", "/api/providers")
    if not isinstance(res, list):
        print("  [%s] 无法读取 provider 列表: %s" % (tag, str(res)[:200]))
        return False
    ok = False
    for p in res:
        v = p.get("verification", {})
        print("  %-10s configured=%-6s verify=%s" % (p["id"], p.get("configured"), v.get("status")))
        if p["id"] == "comfyui":
            ok = bool(p.get("configured"))
            note = v.get("note") or ""
            if note:
                print("       note: %s" % note[:120])
    return ok


def main():
    wf_file = sys.argv[1] if len(sys.argv) > 1 else "wf_ref2va_api.md"
    path = os.path.join(WF_DIR, wf_file)
    if not os.path.exists(path):
        print("找不到工作流: %s" % path)
        return 1

    wf = _load_json_any(path)

    def find(title):
        for nid, n in wf.items():
            if n.get("_meta", {}).get("title") == title:
                return nid
        return None

    def find_type(ct):
        for nid, n in wf.items():
            if n.get("class_type") == ct:
                return nid
        return None

    prompt_id = find("H3mise Prompt")
    # 画幅开关（节点 91/92）：aspectRatio 绑到它的 switch 布尔量，
    # 由此成对控制 width 与 height。找不到就退回绑 width（单槽，缺陷）。
    aspect_sw = find("H3 Aspect Width") or prompt_id
    aspect_in = "switch" if aspect_sw != prompt_id else "width"
    aspect_map = ({"9:16": True, "16:9": False} if aspect_sw != prompt_id
                  else {"9:16": "768", "16:9": "1344"})
    out_id = find_type("SaveVideo")
    unet = wf["1"]["inputs"]["unet_name"]
    is_r2v = "ref2va" in unet
    is_tiled = find_type("MiniMaxH3TiledSampler") is not None
    is_timeline = find_type("MiniMaxH3TimelinePlanner") is not None

    GRID = [5 + 17 * k for k in range(0, 22)]

    def align(sec):
        raw = int(round(float(sec) * 24)) + 1
        for g in GRID:
            if g >= raw:
                return g
        return GRID[-1]

    inputs = {
        "prompt": {"nodeId": prompt_id, "inputName": "prompt"},
        # 画幅：H3Mise 的 aspectRatio 只有**一个** inputName（comfyui.ts L120
        # 只调一次 setInput），无法同时写 width 和 height。若只绑 width，
        # 切到 16:9 会得到 1344 x 1344 正方形——像素量多 75%，实测从
        # 17 分钟涨到 78 分钟。
        # 解法：工作流里用两个 ComfySwitchNode（节点 91/92）成对控制
        # width 与 height，把 aspectRatio 绑到它们的 switch 布尔量上，
        # 由 valueMap 把 "9:16" / "16:9" 映射成 true / false。
        "aspectRatio": {"nodeId": aspect_sw, "inputName": aspect_in,
                        "valueMap": aspect_map},
        "duration": {"nodeId": prompt_id, "inputName": "length",
                     "valueMap": {str(s): align(s) for s in (5, 6, 8, 10, 12, 15)}},
        "refImages": [],
    }
    if find("H3mise First Frame"):
        inputs["firstFrame"] = {"nodeId": find("H3mise First Frame"), "inputName": "image"}
    if find("H3mise Last Frame"):
        inputs["lastFrame"] = {"nodeId": find("H3mise Last Frame"), "inputName": "image"}
    if is_r2v:
        # ref2va 的参考图绑定必须指向 **LoadImage 的 image 输入**，不能指向
        # ReferenceToVideo 的 `ref_images.ref_image_N` 槽。
        #
        # 原因（实测报错 'str' object has no attribute 'shape'）：
        #   - LoadImage.image 是 COMBO（文件名），ComfyUI 加载后输出 IMAGE 张量；
        #   - ReferenceToVideo.ref_images.ref_image_N 是 IMAGE 张量槽
        #     （object_info 的 template.input.required.ref_image = ['IMAGE', ...]）。
        # H3Mise 写入的是**上传后的文件名字符串**，写进 IMAGE 槽就会在执行期
        # 报 'str' has no attribute 'shape'。绑到 LoadImage 才走正确路径：
        # 文件名字符串 → LoadImage 加载 → 张量 → ReferenceToVideo。
        #
        # 槽位数按实际 LoadImage 节点数决定，H3 本身支持到 9 个。
        ref_nodes = []
        for title in ("H3mise Ref Image 1", "H3mise Ref Image 2",
                      "H3mise Ref Image 3", "H3mise Ref Image 4"):
            nid = find(title)
            if nid:
                ref_nodes.append(nid)
        inputs["refImages"] = [
            {"nodeId": nid, "inputName": "image"} for nid in ref_nodes
        ]

    params = {"width": {"nodeId": prompt_id, "inputName": "width"},
              "height": {"nodeId": prompt_id, "inputName": "height"}}
    for nid, n in wf.items():
        ct = n["class_type"]
        if ct == "BasicScheduler" and n.get("_meta", {}).get("title") == "H3mise Steps":
            params["steps"] = {"nodeId": nid, "inputName": "steps"}
        if ct == "RandomNoise":
            params["seed"] = {"nodeId": nid, "inputName": "noise_seed"}
        if ct == "KSamplerSelect":
            params["sampler"] = {"nodeId": nid, "inputName": "sampler_name"}
        if ct == "LoraLoaderModelOnly":
            params["lora"] = {"nodeId": nid, "inputName": "lora_name"}
            params["strength"] = {"nodeId": nid, "inputName": "strength_model"}
        if ct == "MiniMaxH3TiledSampler":
            params["steps"] = {"nodeId": nid, "inputName": "steps"}
            params["cfg"] = {"nodeId": nid, "inputName": "cfg"}
            params["sampler"] = {"nodeId": nid, "inputName": "sampler_name"}
            params["scheduler"] = {"nodeId": nid, "inputName": "scheduler"}
            params["tile_width"] = {"nodeId": nid, "inputName": "tile_width"}
            params["tile_height"] = {"nodeId": nid, "inputName": "tile_height"}
            params["tile_overlap"] = {"nodeId": nid, "inputName": "tile_overlap"}
        if ct == "MiniMaxH3ReferenceToVideo":
            params["ref_image_size"] = {"nodeId": nid, "inputName": "ref_image_size"}
        if ct == "MiniMaxH3TimelinePlanner":
            params["gen_seconds"] = {"nodeId": nid, "inputName": "generation_seconds"}
            params["timeline_data"] = {"nodeId": nid, "inputName": "timeline_data"}

    if is_timeline:
        modes = ["t2va", "i2va", "fl2va", "l2va"]
    elif is_r2v:
        # ReferenceToVideo 无 first_frame/last_frame 输入，申报 i2va 会静默失效
        modes = ["ref2va", "vref2va"]
    elif is_tiled:
        modes = ["t2va", "i2va", "fl2va", "l2va"]
    else:
        modes = ["t2va", "i2va", "l2va", "fl2va"]

    ref_count = len(ref_nodes) if is_r2v else 0
    caps = {"supportedModes": modes, "maxImageRefs": ref_count,
            "maxVideoRefs": 0, "maxAudioRefs": 0,
            "maxTotalRefs": ref_count, "audioSupported": False}

    payload = {
        "provider": "comfyui",
        "baseUrl": "http://127.0.0.1:8189",
        "apiPrefix": "",
        "allowRemote": False,
        "concurrency": 1,
        "workflow": wf,
        "inputs": inputs,
        "outputNodeId": out_id,
        "providerParamBindings": params,
        "capabilities": caps,
    }

    print("配置目标: %s" % wf_file)
    print("  模式=%s  tiled=%s  timeline=%s  r2v=%s" % (modes, is_tiled, is_timeline, is_r2v))

    code, res = api("PUT", "/api/providers/comfyui/profile", payload)
    print("  PUT /profile -> %s" % code)
    if code != 200:
        print("  %s" % str(res)[:600])
        return 2

    code, res = api("POST", "/api/providers/comfyui/verify", timeout=240)
    print("  POST /verify -> %s" % code)
    if isinstance(res, dict):
        v = res.get("verification", {})
        print("  校验状态: %s" % v.get("status"))
        if v.get("status") == "failed":
            print("  失败原因: %s" % (v.get("note") or "")[:300])
            return 3

    print("\n最终状态:")
    ok = status_report("final")
    code, h = api("GET", "/api/health")
    if isinstance(h, dict):
        print("\n  comfyUiConfigured = %s" % h.get("comfyUiConfigured"))
        print("  providerMode      = %s" % h.get("providerMode"))
    if ok:
        print("\n✅ ComfyUI 已配置完成，可提交真实任务（首次成功渲染后状态会升级为 verified）")
    return 0 if ok else 3


if __name__ == "__main__":
    sys.exit(main())
