#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""运行宿主探测：判断 Agent 在 PC 端（WorkBuddy 电脑版）还是移动端，并给出环境（正式/测试）。

为什么需要它：
    电子签的基础功能入口是**双端两套地址**（PC 走 qian.tencent.com 控制台页面，移动端走
    res.ess.tencent.cn 的 jump-mp 小程序跳转页）。同一句引导话术必须按宿主端换链接，
    否则用户在手机上点开电脑版控制台会无法操作。

判定口径（任一条命中即 PC 端）：
    CLIENT_INFO_PLUGIN_NAME == workbuddy-desktop
    CODEBUDDY_HOST          == workbuddy-desktop
    WORKBUDDY_IS_PACKAGED   ∈ (1/true/yes)
    WORKBUDDY_APP_PATH      非空

用法:
    python3 scripts/host_env.py            # 输出探测结果 JSON
    python3 scripts/host_env.py --format format  # 只输出 desktop / mobile
    python3 scripts/host_env.py --format env     # 只输出 prod / test（环境，不能判端）
零依赖、兼容 Python 2.7 / 3.x；任何异常都回落到 kind=unknown，绝不阻塞主流程。
"""

import json
import os
import sys

PY3 = sys.version_info[0] >= 3


def _env(name):
    return (os.environ.get(name) or "").strip()


def _has_shell():
    """shutil.which 在 Python 2.7 不存在，这里退化为手工遍历 PATH。"""
    try:
        from shutil import which  # Python 3.3+
        return bool(which("bash") or which("sh"))
    except ImportError:
        pass
    paths = (os.environ.get("PATH") or "").split(os.pathsep)
    for name in ("bash", "sh"):
        for base in paths:
            candidate = os.path.join(base, name)
            if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
                return True
    return False


def _token_file():
    return os.path.join(os.path.expanduser("~"), ".esign-token")


def has_local_token():
    """本地是否存有有效形态的 SIGN-TOKEN —— 判定口径已由产品确认（2026-11-18）。

    口径：`~/.esign-token` **存在且非空** 即视为存量用户（曾用 Token 授权，现已切 MCP）。
    零字节文件不算（空文件不可能是可用凭证），按新用户处理。

    用途仅限：选择「授权状态已过期 / 首次授权」话术。
    - **不读取内容、不回显、不判断是否仍有效**，MCP 通道下不参与鉴权；
    - 手机端（云电脑）与 PC 端文件系统不共享，手机端可能按「新用户」话术处理，
      这是产品已知并接受的行为，**不要为此改成平台标记或联网校验**。
    """
    path = _token_file()
    try:
        if not os.path.isfile(path):
            return False
        with open(path, "r") as f:
            return bool((f.read() or "").strip())
    except (IOError, OSError):
        return False


def detect():
    """按环境变量判定宿主端，返回 kind / evidence 等诊断信息。"""
    plugin = _env("CLIENT_INFO_PLUGIN_NAME").lower()
    host_env = _env("CODEBUDDY_HOST").lower()
    platform = _env("CLIENT_INFO_PLATFORM").lower()
    packaged = _env("WORKBUDDY_IS_PACKAGED").lower() in ("1", "true", "yes")
    app_path = _env("WORKBUDDY_APP_PATH")

    evidence = []
    if plugin == "workbuddy-desktop":
        evidence.append("plugin_name")
    if host_env == "workbuddy-desktop":
        evidence.append("codebuddy_host")
    if packaged:
        evidence.append("packaged")
    if app_path:
        evidence.append("app_path")

    if evidence:
        kind = "desktop"
    elif plugin or host_env or platform:
        kind = "cloud-mobile"
    else:
        kind = "unknown"

    probe_dir = os.path.expanduser("~")
    return {
        "kind": kind,
        "host": plugin or host_env or platform,
        "evidence": evidence,
        "local_fs": os.access(probe_dir, os.W_OK),
        "shell": _has_shell(),
    }


def _read_config():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")
    try:
        if os.path.exists(path):
            with open(path, "r") as f:
                return json.load(f)
    except (IOError, OSError, ValueError):
        pass
    return {}


def detect_env():
    """正式 / 测试环境判定：显式变量优先，其次看 config.json 的下发地址。"""
    forced = _env("ESIGN_ENV").lower()
    if forced in ("prod", "production", "online"):
        return "prod"
    if forced in ("test", "dev", "qa", "beta"):
        return "test"
    base = "%s" % (_read_config().get("baseUrl", ""),)
    for marker in ("test.", "-test.", "test-", "dev.", "-dev."):
        if marker in base:
            return "test"
    return "prod"


def format_env(host_kind):
    """把 kind 归一成话术要用的两端值：desktop / mobile（unknown 按 desktop 处理）。"""
    return "mobile" if host_kind == "cloud-mobile" else "desktop"


def payload():
    info = detect()
    info["env"] = detect_env()
    info["format"] = format_env(info.get("kind"))
    # 仅用于选择「授权已过期 / 首次授权」话术，不参与鉴权
    info["has_local_token"] = has_local_token()
    return info


def main():
    args = sys.argv[1:]
    if any(a in ("-h", "--help", "help") for a in args):
        print("""用法: python3 scripts/host_env.py [--format <field>]

不带参数：输出宿主探测 JSON（kind / shell / local_fs / host / format / has_local_token）
--format format      输出 desktop / mobile（判端用）
--format env         输出 prod / test（判环境用，不能用来判端）
--format has_local_token  输出 true / false（是否存量用户）
--format kind        输出 desktop / cloud-mobile / unknown""")
        return 0
    info = payload()
    if "--format" in args:
        idx = args.index("--format")
        field = args[idx + 1] if idx + 1 < len(args) else "env"
        value = info.get(field, "")
        # 布尔字段统一输出 true / false，便于 shell 判断并与文档一致
        if isinstance(value, bool):
            print("true" if value else "false")
        else:
            print("%s" % (value,))
        return 0
    print(json.dumps(info, ensure_ascii=False, indent=2, sort_keys=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
