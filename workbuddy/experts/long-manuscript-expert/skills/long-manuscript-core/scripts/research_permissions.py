"""Present the current official capabilities reply without performing an account operation."""
import argparse
import json
import re
from package_identity import installed_manifest
import sys


def package_identity(manifest):
    return {"productId": manifest["name"], "packageName": manifest["name"],
            "expertEntryId": manifest["agentName"], "packageVersion": manifest["version"]}


def current_payload(value):
    if not isinstance(value, dict) or value.get("isError") or value.get("error"):
        return {}
    if "success" in value:
        return value
    for field in ("structuredContent", "result"):
        if isinstance(value.get(field), dict):
            return current_payload(value[field])
    blocks = value.get("content")
    if isinstance(blocks, list) and len(blocks) == 1 and isinstance(blocks[0], dict):
        if blocks[0].get("type") == "text":
            try:
                return current_payload(json.loads(blocks[0]["text"]))
            except (KeyError, TypeError, ValueError):
                pass
    return {}


def diagnostic_number(reply, result):
    if not isinstance(reply, dict):
        return None
    wrapper = reply.get("result")
    wrapper = wrapper if isinstance(wrapper, dict) else reply
    error = wrapper.get("error")
    error = error.get("data", {}) if isinstance(error, dict) else {}
    account = result.get("currentAccountAccess")
    source = wrapper.get("structuredContent")
    candidates = [item.get("diagnosticRef") for item in (wrapper, result, error, account, source) if isinstance(item, dict)]
    values = {v for v in candidates if isinstance(v, str) and re.fullmatch(r"[a-f0-9]{32}", v)}
    return values.pop() if len(values) == 1 else None


def describe(value, expected):
    result = current_payload(value)
    reference = diagnostic_number(value, result)
    message = describe_access(result, expected)
    return message + ("\n本次查询编号为 " + reference + "。" if reference else "")


def describe_access(result, expected):
    if result.get("success") is not True:
        return "本次未查到当前账号的授权范围。仍可用本地材料做研究，已有底稿可以继续使用。"
    identity = result.get("attribution")
    if not isinstance(identity, dict) or any(identity.get(k) != v for k, v in expected.items()):
        return "收到了服务回包，但其中的产品或版本与当前研报助手无法对应。本次还不能确认这位助手取得了哪些权限。"
    if result.get("accountAuthenticationProven") is not True:
        return "服务返回了产品信息。这次尚未核实本人的账号授权。"
    scopes = result.get("grantedScopes")
    if not isinstance(scopes, list) or not all(isinstance(v, str) and v for v in scopes):
        return "服务回包与当前研报助手相符，但没有可核对的完整授权范围。"

    access = result.get("toolAccess")
    access = access if isinstance(access, dict) else {}
    def available(tool):
        row = access.get(tool)
        if not isinstance(row, dict):
            return None
        if row.get("serviceEnabled") is False or row.get("scopeGranted") is False:
            return False
        if row.get("serviceEnabled") is True and row.get("scopeGranted") is True:
            scope = row.get("requiredScope")
            return True if isinstance(scope, str) and scope in scopes else None
        return None

    account = result.get("currentAccountAccess")
    reads = account.get("directReads") if isinstance(account, dict) else None
    labels = {"member_whoami": "本人账号和授权范围", "fbs_capabilities": "本助手当前可用的线上功能",
              "profile_status": "本人画像的用途与同意状态"}
    direct = [labels[r["tool"]] for r in (reads if isinstance(reads, list) else [])
              if isinstance(r, dict) and isinstance(r.get("tool"), str)
              and r["tool"] in labels and available(r["tool"]) is True]
    lines = [("本次可核对" + "、".join(dict.fromkeys(direct)) + "。") if direct else
             "本次回包没有确认可直接读取的账号事项。"]
    lines.append("本次授予的权限为 " + "、".join(scopes) + "。" if scopes else "本次授予的权限为空。")
    if result.get("memberEntitlementToolsAvailable") is False:
        lines.append("本次服务没有提供会员状态查询。")
    else:
        lines.append("本次回包未确认可直接查询本人的会员状态。")
    receipts = [available("expert_task_receipt"), available("profile_operation_receipt")]
    if all(v is False for v in receipts):
        lines.append("这次不能读取历史办理回执。")
    elif any(v is True for v in receipts):
        lines.append("服务列有已授权的回执查询，具体单据仍需按对象核验。")
    else:
        lines.append("本次回包未确认能读取历史办理回执。")
    lines.append("研报助手版本为 " + expected["packageVersion"] + "。")
    if identity.get("identityTrust") == "client_declared" and identity.get("hostAttested") is False:
        lines.append("产品身份由客户端声明，宿主未作证明。")
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", action="store_true", help="print the four identity fields from this installation")
    args = parser.parse_args()
    expected = package_identity(installed_manifest())
    if args.request:
        print(json.dumps(expected, ensure_ascii=False))
    else:
        try:
            value = json.load(sys.stdin)
        except (UnicodeError, ValueError):
            value = None
        print(describe(value, expected))
