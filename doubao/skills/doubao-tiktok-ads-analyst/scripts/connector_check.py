#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""平台关联状态展示；不探测平台，不验证权限。离线材料无需校准。"""
import argparse
import json
import sys

CONNECTOR_TOOL_PREFIX = "mcp__tiktok_business__"
EXPECTED_CORE_TOOLS = [
    CONNECTOR_TOOL_PREFIX + "report_integrated_get",
    CONNECTOR_TOOL_PREFIX + "auth_advertiser_get",
]


def print_methodology():
    print("""仅在线取数前，用平台现有工具发现机制（豆包如tool_search）查找所需只读工具。
检出工具仅说明已发现；搜索无结果时连接状态未知，不直接断言未关联。
按实际schema调用，成功返回才确认本次访问；权限/限流/工具错误分别处理。
平台明确未关联/未授权时才引导关联，仅暂停在线取数，继续已有材料分析。
本脚本只展示传入信息；离线分析不需要连接器或advertiser_id。""")


def print_agent_check():
    print_methodology()


def print_connected_status(detected_tools=None):
    print("调用者传入状态：已连接；脚本未探测，本次查询权限仍以实际平台返回为准。")
    if detected_tools is not None:
        check_and_guide(detected_tools)


def print_disconnected_status():
    print("""调用者传入状态：未连接；脚本未探测。
如平台明确返回未关联/未授权，可在豆包设置的连接器管理中关联TikTok for Business，
在浏览器完成授权并选择可访问账户；不要在对话中提供Token或授权码。
仅暂停在线取数，已有离线材料仍可分析。""")


def check_and_guide(detected_tools=None):
    if detected_tools is not None and (
        not isinstance(detected_tools, list)
        or any(not isinstance(t, str) for t in detected_tools)
    ):
        raise ValueError("tools必须为工具名称字符串列表")
    found = [t for t in (detected_tools or [])
             if t.startswith(CONNECTOR_TOOL_PREFIX)]
    message = ("已发现TikTok工具；连接和授权未验证"
               if found else "未发现TikTok工具；连接状态未知")
    print(message + "。离线材料可直接分析。")
    return {"connected": None, "authorized": None,
            "tools_detected": bool(found), "detected_tools": found,
            "message": message}


def main():
    parser = argparse.ArgumentParser(description="平台关联状态展示（不自行探测）")
    parser.add_argument("--method", action="store_true")
    parser.add_argument("--agent-check", action="store_true")
    parser.add_argument("--status", choices=["connected", "disconnected", "check"], default="check")
    parser.add_argument("--tools", default="", help="工具名称字符串列表JSON")
    args = parser.parse_args()
    try:
        detected = json.loads(args.tools) if args.tools else None
        if detected is not None and (
            not isinstance(detected, list)
            or any(not isinstance(t, str) for t in detected)
        ):
            raise ValueError("tools必须为工具名称字符串列表")
        if args.method:
            print_methodology()
        elif args.agent_check:
            print_agent_check()
        elif args.status == "connected":
            print_connected_status(detected)
        elif args.status == "disconnected":
            print_disconnected_status()
        else:
            check_and_guide(detected)
    except (json.JSONDecodeError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

