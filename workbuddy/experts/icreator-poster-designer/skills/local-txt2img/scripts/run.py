#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""local-txt2img 的无 PowerShell 入口。

只做三件事: 按 runtime/scripts/model_profile.py 选定运行时档位并定位其 venv -> 切到技能自带的
runtime/ -> 启动 client.py。档位(旧模型+打包 genai / 新模型+pip genai)全由脚本自动决定。
模型下载、常驻服务、设备选择都由 client.py 自己负责, 此处不重复实现。

首次装配用 scripts/provision.py(同样无 PowerShell); 之后用本入口。

用法:
    python scripts/run.py "<提示词>" [--image-size 720x960] [--json-out 结果.json]
    python scripts/run.py --continue
"""

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import preflight  # 同目录; 以 python scripts/run.py 运行时 scripts/ 在 sys.path[0]


# 与 runtime/client.py、上游 jsonio 一致: 输出一律 UTF-8。管道默认按系统代码页(GBK)
# 编码, 中文会被按 UTF-8 读取的宿主读成乱码, 进度条的 ░ 在 GBK 里也不存在。
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except Exception:
        pass

# 运行组件随技能自带且版本固定(1.0.10), client.py 的命令行不会在背后漂移。
HOME = Path(os.environ.get("USERPROFILE") or Path.home())
RUNTIME = Path(__file__).resolve().parent.parent / "runtime"
sys.path.insert(0, str(RUNTIME / "scripts"))
import model_profile  # noqa: E402  纯标准库, 系统 Python 也能导入


def say(msg, err=False):
    """窄编码控制台(GBK)下不得因为打印崩掉。"""
    stream = sys.stderr if err else sys.stdout
    try:
        print(msg, file=stream, flush=True)
    except UnicodeEncodeError:
        enc = getattr(stream, "encoding", None) or "ascii"
        print(msg.encode(enc, "replace").decode(enc, "replace"), file=stream, flush=True)


def fail(code, msg, hint):
    say("ERROR[%s] %s" % (code, msg), err=True)
    say("  next: " + hint, err=True)
    sys.exit(1)


def current_profile():
    return model_profile.resolve_profile(RUNTIME / "info.json")


def main():
    ap = argparse.ArgumentParser(description="local-txt2img 无 PowerShell 入口")
    ap.add_argument("prompt", nargs="?", help="提示词")
    ap.add_argument("--image-size", dest="image_size",
                    help="输出尺寸, 如 720x960; 宽高均不小于 128。右下角固定带 AI生成 水印")
    ap.add_argument("--continue", dest="cont", action="store_true", help="续跑上次未完成的下载")
    ap.add_argument("--json-out", dest="json_out", help="把结果写入该 JSON 文件")
    args = ap.parse_args()

    if not args.prompt and not args.cont:
        ap.error("需要提示词, 或使用 --continue")

    # 只有明确判定为不支持时才中止; 无法判定时继续, 与 provision.py 一致。
    if os.environ.get("LOCAL_TXT2IMG_SKIP_AIPC_CHECK") != "1" and preflight.aipc_verdict() == "0":
        fail("not_aipc", preflight.NOT_AIPC_MESSAGE,
             "不要重试; 本技能返回失败(not_aipc), 后续方案由调用方决定。")
    if not preflight.disclaimer_accepted():
        fail("disclaimer_required", "用户尚未接受当前版本的免责声明",
             "向用户原样展示 %s 全文并请其选择; 用户明确接受后运行"
             " python scripts/preflight.py --accept-disclaimer, 再重试。" % preflight.DISCLAIMER)

    if not (RUNTIME / "scripts" / "client.py").is_file():
        fail("runtime_missing", "技能自带的运行组件不完整: %s" % RUNTIME,
             "技能包已损坏, 重新安装本专家包; 不要自行下载替代组件。")
    profile = current_profile()
    py = profile.venv_python
    if not py.is_file():
        fail("venv_missing", "Python 环境不存在: %s" % py,
             "先以宿主后台任务启动 python scripts/provision.py, 用 python scripts/status.py 查询到 success 后再生成。")

    cmd = [str(py), "scripts/client.py"]
    if args.cont:
        cmd.append("--continue")
    else:
        cmd += ["-i", args.prompt]
        if args.image_size:
            cmd += ["--image-size", args.image_size]

    # 把本次选定的档位传给 client.py, 两边按同一结果行事。
    env = dict(os.environ, PYTHONIOENCODING="utf-8", **{model_profile.PROFILE_ENV: profile.name})
    # 逐行透传: 首次下载会持续打印进度, 不能等进程结束再输出。
    proc = subprocess.Popen(cmd, cwd=str(RUNTIME), stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True,
                            encoding="utf-8", errors="replace", env=env)
    lines = []
    for line in proc.stdout:
        line = line.rstrip("\n")
        lines.append(line)
        say(line)
    code = proc.wait()

    if args.json_out:
        out = "\n".join(lines)
        image = re.search(r"图片已生成[:：]\s*(.+?)\s*$", out, re.M)
        payload = {"ok": code == 0, "exit_code": code,
                   "image": image.group(1).strip() if image else None}
        for key, pat in (("seed", r"种子[:：]\s*(\S+)"), ("device", r"设备[:：]\s*(\S+)"),
                         ("params", r"参数[:：]\s*(.+?)\s*$"), ("elapsed", r"耗时[:：]\s*(.+?)\s*$")):
            m = re.search(pat, out, re.M)
            if m:
                payload[key] = m.group(1).strip()
        if code != 0 or not payload["image"]:
            payload["output_tail"] = "\n".join(lines[-15:])
        try:
            p = Path(args.json_out)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception as exc:
            say("WARNING 无法写入 --json-out %s: %s" % (args.json_out, exc), err=True)

    sys.exit(code)


if __name__ == "__main__":
    main()
