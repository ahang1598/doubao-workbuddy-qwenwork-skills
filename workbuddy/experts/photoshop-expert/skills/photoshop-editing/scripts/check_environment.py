# -*- coding: utf-8 -*-
"""Photoshop 修图技能的环境检查脚本。

检查前置依赖是否就绪：本机 Adobe Photoshop 是否可连接。
用法：python check_environment.py
"""

import json


def check_photoshop():
    """尝试连接本机 Photoshop，返回 (available, message)。"""
    try:
        import win32com.client
    except ImportError:
        return False, "未安装 pywin32，请先安装依赖：python -m pip install pywin32"
    try:
        app = win32com.client.dynamic.Dispatch("Photoshop.Application")
        try:
            version = str(app.Version)
        except Exception:
            version = "未知"
        return True, "已连接 Photoshop " + version
    except Exception as exc:
        return False, "无法连接 Photoshop：" + str(exc)


def main():
    available, message = check_photoshop()
    result = {
        "skill": "photoshop-editing",
        "connector": "photoshop-mcp",
        "photoshop": {"available": available, "message": message},
        "hint": "请在 WorkBuddy 连接器管理页确认 photoshop-mcp 已启用，并已启动 Photoshop。",
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if available else 1


if __name__ == "__main__":
    raise SystemExit(main())
