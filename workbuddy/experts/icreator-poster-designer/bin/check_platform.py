#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""专家层平台检查(流程第 1 步): 本机是不是 Intel 平台。

用法:
    python bin/check_platform.py

只输出一行 JSON:
    {"os": "windows", "cpu": "intel", "cpu_model": "Intel(R) Core(TM) Ultra 7 258V", "is_intel": true}

    os         windows | mac | linux
    cpu        CPU 厂商(小写): intel | amd | qualcomm | apple | arm | unknown
    cpu_model  CPU 型号原文, 取不到时为空串
    is_intel   cpu 为 intel 时为 true (流程图的 "cpu == Intel?", 不看操作系统)

本脚本只报告事实, 不拦人: 非 Intel 平台由专家提示"无法保证结果质量"后让用户决定是否继续。

退出码: 0 已输出判定结果(不论是否 Intel), 2 参数错误。

只用标准库, 不起子进程: Windows 上读注册表, 不依赖 PowerShell(脚本执行策略)、
wmic(新版 Windows 已移除)或任何第三方包。是否 Intel AI PC 不在这里判定,
那是 local-txt2img 技能内部的事(scripts/preflight.py)。

文件名不能叫 platform.py: 脚本所在目录排在 sys.path 最前, 会顶掉标准库的 platform。

--test-cpu / --test-os 仅供维护者验证判定逻辑, 专家运行时不带任何参数。
"""

import argparse
import json
import os
import platform
import subprocess
import sys

VENDORS = (
    ("intel", "intel"),          # GenuineIntel, "Genuine Intel(R) 0000"(工程样品)
    ("amd", "amd"),              # AuthenticAMD
    ("qualcomm", "qualcomm"),
    ("snapdragon", "qualcomm"),
    ("apple", "apple"),
    ("arm", "arm"),
)


def host_os():
    if sys.platform.startswith("win"):
        return "windows"
    if sys.platform == "darwin":
        return "mac"
    return "linux"


def _windows_cpu():
    """返回 (厂商标识, 型号)。注册表是系统启动时写入的真实硬件信息,
    x64 仿真下的 ARM 机器读到的也是真实厂商。"""
    vendor, model = "", ""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                            r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
            for name in ("VendorIdentifier", "ProcessorNameString"):
                try:
                    value = str(winreg.QueryValueEx(key, name)[0]).strip()
                except OSError:
                    value = ""
                if name == "VendorIdentifier":
                    vendor = value
                else:
                    model = value
    except Exception:
        pass
    if not vendor:
        # 形如 "Intel64 Family 6 Model 189 Stepping 1, GenuineIntel"
        vendor = os.environ.get("PROCESSOR_IDENTIFIER", "")
    return vendor, model


def _mac_cpu():
    try:
        out = subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"],
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                             timeout=10, text=True, errors="replace").stdout.strip()
    except Exception:
        out = ""
    return out, out


def _linux_cpu():
    vendor, model = "", ""
    try:
        with open("/proc/cpuinfo", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                key, _, value = line.partition(":")
                key = key.strip()
                if key == "vendor_id" and not vendor:
                    vendor = value.strip()
                elif key == "model name" and not model:
                    model = value.strip()
                if vendor and model:
                    break
    except OSError:
        pass
    return vendor, model


def cpu_info(os_name):
    if os_name == "windows":
        vendor, model = _windows_cpu()
    elif os_name == "mac":
        vendor, model = _mac_cpu()
    else:
        vendor, model = _linux_cpu()
    if not vendor and not model:
        vendor = platform.processor() or ""
    return vendor, model


def vendor_name(*texts):
    for text in texts:
        low = (text or "").lower()
        for key, name in VENDORS:
            if key in low:
                return name
    return "unknown"


def main():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass
    ap = argparse.ArgumentParser(description="专家层平台检查: 是否 Intel 平台")
    ap.add_argument("--test-cpu", help="(仅维护者) 用这个 CPU 型号/厂商字符串代替实际查询")
    ap.add_argument("--test-os", choices=["windows", "mac", "linux"],
                    help="(仅维护者) 用这个系统名代替实际查询")
    args = ap.parse_args()

    os_name = args.test_os or host_os()
    if args.test_cpu is not None:
        vendor, model = args.test_cpu, args.test_cpu
    else:
        vendor, model = cpu_info(host_os())
    cpu = vendor_name(vendor, model)
    print(json.dumps({
        "os": os_name,
        "cpu": cpu,
        "cpu_model": model,
        "is_intel": cpu == "intel",
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
