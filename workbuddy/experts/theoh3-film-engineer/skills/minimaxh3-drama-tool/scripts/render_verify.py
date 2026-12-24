#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""提交工作流到 ComfyUI /prompt 并轮询历史，输出成片路径。"""
import glob
import json
import os
import sys
import re

def _load_json_any(path):
    """读工作流 JSON：兼容 .json 与 .md（从 ```json 代码块提取）。"""
    txt = open(path, "r", encoding="utf-8").read()
    if path.lower().endswith(".md"):
        m = re.search(r"```json\s*\n(.*?)\n```", txt, re.DOTALL)
        if m:
            return json.loads(m.group(1))
    return json.loads(txt)

import time
import urllib.request

COMFY = os.environ.get("COMFYUI_BASE_URL", "http://127.0.0.1:8189")


def _find_ffmpeg():
    """ffmpeg 定位：环境变量 FFMPEG_PATH → imageio_ffmpeg → PATH，都不中则返回 'ffmpeg' 交给系统。"""
    env = os.environ.get("FFMPEG_PATH")
    if env and os.path.exists(env):
        return env
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        pass
    try:
        import shutil
        found = shutil.which("ffmpeg")
        if found:
            return found
    except Exception:
        pass
    return "ffmpeg"


FFMPEG = _find_ffmpeg()


def post(path, payload):
    req = urllib.request.Request(
        COMFY + path,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST")
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def get(path):
    with urllib.request.urlopen(COMFY + path, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def _resolve_wf(wf_file):
    """定位工作流 JSON：H3_WORKFLOW_DIR > 脚本同级 > skill 的 references/ > 当前目录。"""
    if os.path.isabs(wf_file) and os.path.exists(wf_file):
        return wf_file
    here = os.path.dirname(os.path.abspath(__file__))
    cands = []
    env = os.environ.get("H3_WORKFLOW_DIR")
    if env:
        cands.append(os.path.join(env, wf_file))
    cands.append(os.path.join(here, wf_file))
    cands.append(os.path.normpath(os.path.join(here, "..", "references", wf_file)))
    cands.append(wf_file)
    for c in cands:
        if os.path.exists(c):
            return c
    avail = sorted(os.path.basename(p) for p in
                   glob.glob(os.path.join(here, "..", "references", "wf_*.md")))
    raise SystemExit("找不到工作流文件 %r；references/ 下可用：%s"
                     % (wf_file, ", ".join(avail) or "(空)"))


def run(wf_file, label, wait=None, use_real_image=None):
    # 默认等待 60 分钟：FunControlNet 无 TeaCache 加速，竖屏 768x1344 单条约 30-40 分钟。
    wait = wait or 60 * 60
    path = _resolve_wf(wf_file)
    wf = _load_json_any(path)

    # 用真实素材替换 placeholder：按顺序轮流填入多个 LoadImage
    if use_real_image:
        # 支持逗号/分号分隔的多素材，也支持列表
        if isinstance(use_real_image, list):
            imgs = use_real_image
        else:
            imgs = [x.strip() for x in str(use_real_image).replace(";", ",").split(",") if x.strip()]
        slots = [nid for nid, n in wf.items() if n.get("class_type") == "LoadImage"]
        for i, nid in enumerate(sorted(slots, key=lambda x: int(x))):
            wf[nid]["inputs"]["image"] = imgs[i % len(imgs)]

    print("=" * 66)
    print("提交 %s  (%s)" % (label, wf_file))
    try:
        res = post("/prompt", {"prompt": wf, "client_id": "h3mise-verify"})
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        print("  提交失败 HTTP %s" % e.code)
        print("  " + body[:900])
        return None
    pid = res.get("prompt_id")
    print("  prompt_id=%s" % pid)

    t0 = time.time()
    while time.time() - t0 < wait:
        time.sleep(6)
        hist = get("/history/%s" % pid)
        item = hist.get(pid)
        if not item:
            continue
        st = item.get("status", {})
        msgs = st.get("messages", []) or []
        # 先检查错误，避免把失败误判为"完成"
        for m in msgs:
            if len(m) > 1 and m[0] == "execution_error":
                info = m[1] or {}
                print("  执行失败 节点=%s(%s)" % (info.get("node_id"), info.get("node_type")))
                print("  原因: %s" % (info.get("exception_message") or "")[:500])
                tb = info.get("traceback") or []
                for line in tb[-3:]:
                    print("    " + line.strip()[:160])
                return "ERROR"
        if st.get("completed") or st.get("status_str") in ("success", "error"):
            outputs = item.get("outputs", {})
            vids = []
            for _nid, out in outputs.items():
                for _k, lst in (out or {}).items():
                    if isinstance(lst, list):
                        for f in lst:
                            if not isinstance(f, dict):
                                continue
                            fn = f.get("filename", "")
                            if fn.lower().endswith((".mp4", ".webm", ".mov", ".mkv", ".gif")):
                                vids.append(((f or {}).get("subfolder", ""), fn))
            if vids:
                sub, fn = vids[0]
                print("  成功 用时 %.0fs" % (time.time() - t0))
                print("  输出: %s/%s" % (sub, fn))
                return "/view?filename=%s&subfolder=%s&type=output" % (
                    urllib.parse.quote(fn), urllib.parse.quote(sub))
            print("  完成但无视频输出: %s" % json.dumps(outputs, ensure_ascii=False)[:400])
            return None
    # 超时不等于失败：任务可能仍在 ComfyUI 队列里跑。
    # 必须明确区分「脚本等不到」与「任务失败」，否则会误判。
    try:
        with urllib.request.urlopen(
                COMFY + "/history/%s" % pid, timeout=30) as r:
            hist = json.loads(r.read().decode())
        if pid in hist:
            print("  超时，但任务已有历史记录（可能刚完成）——请查 /history/%s" % pid)
            return "DONE"
    except Exception:
        pass
    try:
        with urllib.request.urlopen(COMFY + "/queue", timeout=30) as r:
            q = json.loads(r.read().decode())
        running = [x[1] for x in q.get("queue_running", [])]
        pending = [x[1] for x in q.get("queue_pending", [])]
        if pid in running:
            print("  脚本等待超时，但任务仍在运行中（GPU 仍在算）。")
            print("  这不是失败——竖屏 768x1344 + 多参考图的单条渲染可能超过 1 小时。")
            print("  查进度: curl http://127.0.0.1:8189/history/%s" % pid)
            return "RUNNING"
        if pid in pending:
            print("  脚本等待超时，任务在队列中等待（前面还有别的任务）。")
            print("  查队列: curl http://127.0.0.1:8189/queue")
            return "PENDING"
    except Exception:
        pass
    print("  脚本等待超时，且任务已不在队列中——请查 /history/%s 确认最终状态" % pid)
    return "TIMEOUT"


if __name__ == "__main__":
    import urllib.parse
    globals()["urllib"].parse = urllib.parse
    wf = sys.argv[1]
    label = sys.argv[2]
    img = sys.argv[3] if len(sys.argv) > 3 else None
    out = run(wf, label, use_real_image=img)
    if out:
        print("  URL: %s%s" % (COMFY, out))
