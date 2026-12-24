#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""MCP 通道桥接：文件上传 + MCP 结果预渲染（支持 Python 2.7+ / 3.x，零第三方依赖）。

为什么需要本脚本：
    连接「腾讯电子签」连接器（MCP）后，业务能力由 MCP Tool 提供，脚本退化为两个
    MCP 本身做不了的本地动作：
      1. upload —— 模型先调 CreateUploadToken 拿 AccessToken，再由本脚本把文件
                   传到资源服务换 ResourceId（MCP 端点不接收文件流）；
      2. render —— MCP 返回的是原始 JSON（camelCase、零值省略），而 SKILL.md 要求
                   「预渲染内容原样输出」。这里把 JSON 渲染成 _links_md / _risks_md /
                   _billing_reply 等定稿文案，保证对用户说的话逐字一致。
                   draft / review / review-links / compare 会把导出文件（合同 docx、
                   审查批注与摘要、对比报告与明细）自动下载到技能根目录 downloads/，
                   输出 _downloaded_files（本地绝对路径列表），文案改为「已下载到本地」；
                   下载失败静默回退为 20 分钟下载链接。

凭据：
    - 本技能只走 MCP 连接器授权，本脚本不读取、不保存任何本地凭证；
    - 除 upload 的 AccessToken 外不持有任何凭据，AccessToken 只走命令行参数，不落盘；
    - 上传地址取自 scripts/config.json 的 fileUploadUrl。

用法:
    python3 scripts/mcp_bridge.py upload <file...> --access-token <T> [--url <URL>]
    python3 scripts/mcp_bridge.py render <kind> --input resp.json [--limit 10] [--offset 0]
                                    [--name <原文件名>] [--revision] [--no-download]
    echo '<json>' | python3 scripts/mcp_bridge.py render review --name 采购合同.pdf

    --name        审查/对比时传原合同文件名，下载文件命名为「原文件名_审查批注」等
    --no-download 关闭自动下载（仅排障用，正常流程不要加）
    --url         列表类（flow-list / template-list / draft-conversations）传入口页链接，
                  渲染为文末「您可前往…」话术；不传则只输出表格
    --detail-urls flow-list 专用：JSON 对象 {"<FlowId>":"<WebUrl>"}，补齐「合同详情」列
                  （Tool 未返回详情链接时，逐条调 CreateEmbedWebUrl{PREVIEW_FLOW_DETAIL} 生成，
                  链接 3 小时有效）
    --offset / --limit
                  review 用于本地翻页风险项；列表类必须与调用 Tool 时的 Offset / Limit
                  保持一致（Tool 已按服务端分页返回当前页，脚本不再二次切片）
    python3 scripts/mcp_bridge.py kinds          # 列出全部 render kind

render 额外参数（按 kind 选用）：
    --identity b|c      billing-* / flow-list / template-list 判身份
    --format desktop|mobile   billing-* 落地页（默认 desktop）
    --cap <review|compare|extraction>  billing-quota 的套餐类型
    --buy-url <FeeWebUrl>      billing-quota 的套餐购买页
    --token-id / --link-id     B 端导流参数（来自 CreateUserIdentityDataToken）
"""

import json
import os
import re
import socket
import ssl
import sys
import time
import uuid

PY3 = sys.version_info[0] >= 3

if PY3:
    from http.client import HTTPSConnection, HTTPConnection
    from urllib.parse import urlparse, urljoin
else:
    from httplib import HTTPSConnection, HTTPConnection
    from urlparse import urlparse, urljoin

try:                      # Python 3
    from urllib.parse import quote as _urlquote
except ImportError:       # Python 2
    from urllib import quote as _urlquote

_DEFAULT_UPLOAD_URL = "https://file.ess.tencent.cn/upload/"

# 模板 C：产品定稿，禁止改动措辞
TEMPLATE_C = ("\U0001F339 欢迎您通过 [问卷链接](https://wj.qq.com/s2/26467809/403a) "
              "向我们提交反馈或意见，您的建议对我们非常宝贵！")

# 模板 C 问卷链接之后按身份追加的导流句（本函数仅面向 C 端）
_TEMPLATE_C_SUFFIX_C = ("如您想了解如何购买腾讯电子签Skill份额，您可"
                        "[点击链接](https://qian.tencent.com/console/ai-skill-buy?channel=AISkill_WorkBuddy)"
                        "查看，优惠多多，即买即用～")

# 商务顾问引导话术
#   适用功能（仅这 5 类，其他能力一律不加）：产品购买 / 费用管理 / 消耗明细 /
#   查询或购买额度 / 查询或购买套餐。
#   位置：正文（含权限提示）之后、问卷链接（模板 C）之前；整个回复只加一次。
#   域名由 switch_env.py 整体切换（测试 qian.tencent.com / 正式 qian.tencent.com）。
BIZ_ADVISOR_CHANNEL = "promotion_free_workbuddy_workbuddyAISKILL"
BIZ_ADVISOR_LINK = ("https://qian.tencent.com/semHome#/?channel="
                    + BIZ_ADVISOR_CHANNEL)
BIZ_ADVISOR_TEXT = ("如果你想了解更多产品购买、产品额度、折扣、优惠的问题，"
                    "可[点击链接](%s)，将有专属商务顾问为您提供服务～" % BIZ_ADVISOR_LINK)


def _with_biz_advisor(text):
    """末尾追加商务顾问引导；幂等（已含则不重复追加），空话术不加。"""
    if not text or BIZ_ADVISOR_TEXT in text:
        return text
    return text.rstrip() + "\n\n" + BIZ_ADVISOR_TEXT
_BILLING_BUY_LINK = "https://qian.tencent.com/console/ai-skill-buy?channel=AISkill_WorkBuddy"
_BILLING_ORDER_LINK = "https://qian.tencent.com/console/personal-order"
_BILLING_USAGE_LINK = "https://qian.tencent.com/console/personal-skill-usage-detail"

# 额度查询 / 消耗明细按身份分流：C 端查 DescribeAISkillBillInfo；
# B 端额度查询查 DescribeFlowAIBills（走 render_billing_b_reply）、消耗明细给费用管理入口；
# 身份未判定直接报错
# 企业端统一落到费用管理页：PC 给 count-mgr，移动端提示「仅电脑端」并回落企业工作台。
# 消耗明细的 B 端落地（额度查询另走 render_billing_b_reply / render_billing_b_all）。
_BILLING_B_TEXT = "您可前往{link}查看订单和消耗明细。"
_BILLING_B_MOBILE_TEXT = ("费用管理功能暂仅在电脑端提供，您可前往{link}，"
                          "或使用电脑端登录腾讯电子签查看订单和消耗明细。")
_BILLING_B_PERM = ("\n\n如相关页面展示您暂无相关操作权限，您可根据产品页面的指引，"
                   "联系企业管理员或内有权限的人员为您授权。")
_BILLING_B_LINK = {
    "desktop": "https://qian.tencent.com/console/count-mgr",
    "mobile": "/pages/home/home-index",
    "desktop_label": "费用管理页",
    "mobile_label": "腾讯电子签企业工作台",
}


def _inner_escape(value):
    """小程序内层 query 取值转义：只转义会破坏结构的字符，中文原样交给外层编码一次。"""
    out = []
    for ch in value:
        if ch in "&=#?+%" or ch == " " or ord(ch) < 32 or ord(ch) == 127:
            out.append("%%%02X" % ord(ch))
        else:
            out.append(ch)
    return "".join(out)


def _billing_b_link(fmt="desktop", info=None):
    """企业端额度/消耗明细的落地链接：PC 费用管理页，移动端小程序首页。"""
    pairs = _tracking_pairs("b", info)
    if fmt == "mobile":
        path = _BILLING_B_LINK["mobile"]
        if pairs:
            path += "?" + "&".join("%s=%s" % (k, _inner_escape(v)) for k, v in pairs)
        url = ("https://res.ess.tencent.cn/cdn/h5-activity/jump-mp.html?path="
               + _urlquote(path, safe="/"))
        return url, _BILLING_B_LINK["mobile_label"]
    url = _BILLING_B_LINK["desktop"]
    if pairs:
        url += "?" + "&".join("%s=%s" % (k, _urlquote(v, safe="")) for k, v in pairs)
    return url, _BILLING_B_LINK["desktop_label"]
# --- 企业端额度（DescribeFlowAIBills，字段 camelCase）---
# 三个能力复用同一组 Bill 字段名，只靠 ServiceTag 区分；AiActivity618Bill 按口径忽略。
BILLING_B_CAPS = (
    ("review", "TagForAIReview", "智能审查"),
    ("compare", "TagForAIComparison", "智能对比"),
    ("extraction", "TagForAIExtraction", "智能提取"),
)
_BILL_B_OPEN_KEYS = ("AiReviewOpenBill", "aiReviewOpenBill")
_BILL_B_ORG_KEYS = ("AiReviewOrgBill", "aiReviewOrgBill")


def _bill_pick(resp, keys):
    if not isinstance(resp, dict):
        return {}
    if isinstance(resp.get("Response"), dict):
        resp = resp["Response"]
    for k in keys:
        v = resp.get(k)
        if isinstance(v, dict):
            return v
    return {}


def _bill_num(obj, *names):
    for n in names:
        if n in (obj or {}):
            try:
                return int((obj or {}).get(n) or 0)
            except (TypeError, ValueError):
                return 0
    return 0


def _bill_expire(obj, *names):
    ts = _bill_num(obj, *names)
    if ts <= 0:
        return ""
    try:
        return "，有效期至 " + time.strftime("%Y-%m-%d", time.localtime(ts))
    except (ValueError, OSError):
        return ""


def render_billing_b_reply(resp, cap="review", fmt="desktop", info=None,
                           buy_url="", prefix="", with_advisor=True):
    """企业端额度话术：赠送额度 ← AiReviewOpenBill，订单额度 ← AiReviewOrgBill。"""
    cap_name = "智能审查"
    for key, _tag, label in BILLING_B_CAPS:
        if key == cap:
            cap_name = label
            break

    open_bill = _bill_pick(resp, _BILL_B_OPEN_KEYS)
    org_bill = _bill_pick(resp, _BILL_B_ORG_KEYS)
    gift = _bill_num(open_bill, "availableCount", "AvailableCount")
    paid = _bill_num(org_bill, "availableCount", "AvailableCount")
    gift_exp = _bill_expire(open_bill, "expireTime", "ExpireTime") if gift > 0 else ""
    paid_exp = (_bill_expire(org_bill, "latestExpireTime", "LatestExpireTime")
                if paid > 0 else "")

    url, label = _billing_b_link(fmt, info)
    if fmt == "mobile":
        view = ("费用管理功能暂仅在电脑端提供，您可前往[%s](%s)，"
                "或使用电脑端登录腾讯电子签查看订单和消耗明细。" % (label, url))
    else:
        view = "您可前往[%s](%s)，查看订单和消耗明细。" % (label, url)

    buy = ("您可前往[%s套餐购买页](%s)，购买合同%s套餐包。" % (cap_name, buy_url, cap_name)
           if buy_url else "您可前往%s套餐购买页，购买合同%s套餐包。" % (cap_name, cap_name))

    if gift > 0 and paid <= 0:
        body = ("您当前的合同%s赠送额度为 **%d 份**%s。如您想要增购使用额度，%s"
                % (cap_name, gift, gift_exp, buy))
    else:
        lines = ["当前您的合同%s剩余可用份额为 **%d 份**%s。%s"
                 % (cap_name, paid, paid_exp, view)]
        if gift > 0:
            lines.append("")
            lines.append("同时，您还享有 **%d 份**的赠送额度可使用%s。" % (gift, gift_exp))
        lines.append("")
        lines.append("如您想要增购使用额度，%s" % buy)
        body = "\n".join(lines)

    if prefix:
        body = prefix + "\n\n" + body
    if with_advisor:
        body = _with_biz_advisor(body)
    return body


def render_billing_b_buy_only(buy_url, cap="review", fmt="desktop", info=None):
    """B 端无额度记录（DescribeFlowAIBills 返回空对象）时的购买话术。

    不输出任何额度数字（禁止编造「0 份」），只给该能力的 TagForAI* 套餐购买页
    + 费用管理入口。
    """
    cap_name = "智能审查"
    for key, _tag, label in BILLING_B_CAPS:
        if key == cap:
            cap_name = label
            break
    url, label = _billing_b_link(fmt, info)
    if fmt == "mobile":
        view = ("费用管理功能暂仅在电脑端提供，您可前往[%s](%s)，"
                "或使用电脑端登录腾讯电子签查看订单和消耗明细。" % (label, url))
    else:
        view = "您可前往[%s](%s)，查看订单和消耗明细。" % (label, url)
    body = ("您可前往[%s套餐购买页](%s)，购买合同%s套餐包。\n\n%s"
            % (cap_name, buy_url, cap_name, view))
    return _with_biz_advisor(body)


_C_SIDE_TOKENS = ("c", "cside", "c_side", "person", "personal")
_B_SIDE_TOKENS = ("b", "bside", "b_side", "enterprise", "corp")


def _billing_side(identity):
    """归一身份。只有明确 c 才放行；明确 b 走费用管理入口；空/非法抛错（不许静默按 B 端）。"""
    side = str(identity or "").strip().lower()
    if side in _C_SIDE_TOKENS:
        return "c"
    if side in _B_SIDE_TOKENS:
        return "b"
    raise ValueError(
        "额度查询 / 消耗明细需要先判身份：请传 --identity c|b（先用 guide.py identity 判定），"
        "当前取值 %r 无法确定身份。" % (identity,))



def _tracking_pairs(identity="b", info=None):
    """导流参数：只有 B 端拼 tokenId + linkId；C 端不追加任何参数。

    TokenId / LinkId ← 先调 Tool CreateUserIdentityDataToken（无入参）取得，
    该 Tool **每个链接都要单独调一次**。
    拿不到 token（Tool 失败 / 未传）时返回空列表 → 裸链接；
    不要回退旧的 source=agent&orgId=..&orgName=.. —— 该口径已废弃。
    """
    if str(identity or "b").strip().lower() == "c":
        return []
    info = info or {}
    token_id = info.get("token_id")
    link_id = info.get("link_id")
    if not token_id or not link_id:
        return []
    return [("tokenId", token_id), ("linkId", link_id)]


def _tracked_link(url, identity="b", info=None):
    """PC 静态链接追加导流参数；值逐个 percent-encode（orgName 可能含中文）。

    C 端不追加任何参数（_tracking_pairs 返回空），此时原样返回，不能留下多余的 ? / &。
    """
    pairs = _tracking_pairs(identity, info)
    if not pairs:
        return url
    sep = "&" if "?" in url else "?"
    return url + sep + "&".join(
        "%s=%s" % (k, _urlquote(v, safe="")) for k, v in _tracking_pairs(identity, info))


# ---------------------------------------------------------------------------
# 通用工具
# ---------------------------------------------------------------------------

def out(payload):
    print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=False))


def _load_config():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    config_file = os.path.join(script_dir, "config.json")
    try:
        if os.path.exists(config_file):
            with open(config_file, "r") as f:
                return json.load(f)
    except (IOError, ValueError, OSError) as e:
        sys.stderr.write("Warning: config.json 读取失败 (%s)，使用默认上传地址\n" % str(e))
    return {}


def _pick(src, *names):
    """按候选名取值，兼容 MCP 的 camelCase 与云 API 的 PascalCase。"""
    if not isinstance(src, dict):
        return None
    for name in names:
        if name in src and src[name] is not None:
            return src[name]
    lowered = dict((str(k).lower(), v) for k, v in src.items())
    for name in names:
        value = lowered.get(name.lower())
        if value is not None:
            return value
    return None


def _num(value):
    """protojson 把 int64 序列化成字符串（如 "-1"），这里统一成 int。"""
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _text(value):
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return "%s" % (value,)


def _escape_cell(value):
    return _text(value).replace("|", "\\|").replace("\n", " ")


def _truncate(value, limit):
    text = _text(value)
    if limit and len(text) > limit:
        return text[:limit - 3] + "..."
    return text


# ---------------------------------------------------------------------------
# upload：CreateUploadToken 换到的 AccessToken → 资源服务
# ---------------------------------------------------------------------------

def build_multipart(file_paths, business_type="DOCUMENT", access_token=None):
    boundary = "----EsignBoundary" + uuid.uuid4().hex
    parts = [(
        "--%s\r\n"
        "Content-Disposition: form-data; name=\"business_type\"\r\n"
        "\r\n"
        "%s\r\n" % (boundary, business_type)
    ).encode("utf-8")]

    # B 端 RequestToken 走表单字段 token；AccessToken 头是 C 端口径，不能用
    if access_token:
        parts.append((
            "--%s\r\n"
            "Content-Disposition: form-data; name=\"token\"\r\n"
            "\r\n"
            "%s\r\n" % (boundary, access_token)
        ).encode("utf-8"))

    for fp in file_paths:
        fname = os.path.basename(fp).replace('"', '\\"').replace("\n", "_")
        with open(fp, "rb") as f:
            data = f.read()
        header = (
            "--%s\r\n"
            "Content-Disposition: form-data; name=\"file\"; filename=\"%s\"\r\n"
            "Content-Type: application/octet-stream\r\n"
            "\r\n" % (boundary, fname)
        ).encode("utf-8")
        parts.append(header + data + b"\r\n")

    parts.append(("--%s--\r\n" % boundary).encode("utf-8"))
    return b"".join(parts), "multipart/form-data; boundary=%s" % boundary


def post(url, body, headers, timeout=300):
    parsed = urlparse(url)
    if parsed.scheme == "https":
        if PY3:
            conn = HTTPSConnection(parsed.hostname, parsed.port, timeout=timeout,
                                   context=ssl.create_default_context())
        else:
            conn = HTTPSConnection(parsed.hostname, parsed.port, timeout=timeout)
    else:
        conn = HTTPConnection(parsed.hostname, parsed.port, timeout=timeout)
    path = parsed.path or "/"
    if parsed.query:
        path += "?" + parsed.query
    try:
        conn.request("POST", path, body=body, headers=headers)
        resp = conn.getresponse()
        raw = resp.read()
        try:
            return json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return {"error": "上传响应不是合法 JSON", "status": resp.status,
                    "body": raw[:500].decode("utf-8", "replace")}
    except Exception as e:  # 网络异常统一成可读错误，交由模型展示
        return {"error": "上传请求失败: %s" % str(e)}
    finally:
        try:
            conn.close()
        except Exception:
            pass


def cmd_upload(file_paths, access_token, url=None, business_type="DOCUMENT"):
    if not access_token:
        out({"error": "缺少 --access-token。MCP 通道请先调用 CreateUploadToken 工具取得 AccessToken。"})
        sys.exit(1)
    for fp in file_paths:
        if not os.path.exists(fp):
            out({"error": "文件不存在: " + fp})
            sys.exit(1)

    if not url:
        url = _load_config().get("fileUploadUrl", _DEFAULT_UPLOAD_URL)

    resource_ids = []
    details = []
    for fp in file_paths:
        try:
            body, content_type = build_multipart([fp, ], business_type, access_token)
        except (IOError, OSError) as e:
            out({"error": "读取文件失败 (%s): %s" % (fp, str(e))})
            sys.exit(1)
        result = post(url, body, {
            "Content-Type": content_type,
        })
        details.append(result)
        rid = _pick(_pick(result, "Response") or {}, "ResourceId")
        if not rid:
            out({"error": "上传 %s 失败" % fp, "detail": result})
            sys.exit(1)
        resource_ids.append(rid)
        sys.stderr.write("已上传: %s -> %s\n" % (os.path.basename(fp), rid))

    if len(resource_ids) == 1:
        out({"Response": {"ResourceId": resource_ids[0], "TotalCount": 1,
                          "Details": details}})
    else:
        out({"Response": {"ResourceIds": resource_ids, "TotalCount": len(resource_ids),
                          "Details": details}})


# ---------------------------------------------------------------------------
# 导出文件自动下载
#   - 合同 docx / 审查批注与摘要 / 对比报告与明细下载到技能根目录 downloads/
#   - 成功 → 文案改为「已下载到本地：`路径`」并输出 _downloaded_files
#   - 失败 → 静默回退为原 20 分钟下载链接（原因只写 stderr，不向用户暴露）
#   - --no-download 可关闭（仅排障用）
# ---------------------------------------------------------------------------

_DOWNLOAD_MAX_REDIRECTS = 5
_DOWNLOAD_RETRIES = 3
_CONTENT_TYPE_EXT = {
    "application/pdf": ".pdf",
    "application/msword": ".doc",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
    "application/vnd.ms-excel": ".xls",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": ".xlsx",
}
_KNOWN_EXTS = (".pdf", ".doc", ".docx", ".xls", ".xlsx")
_FILENAME_UNSAFE_RE = re.compile(r'[\\/:*?"<>|\r\n\t]')

_DOWNLOAD_ENABLED = True


def _sanitize_filename(name):
    cleaned = _FILENAME_UNSAFE_RE.sub("_", (name or "").strip()).strip(" .")
    return cleaned[:80] if cleaned else "file"


def _strip_known_ext(name):
    low = (name or "").lower()
    for e in _KNOWN_EXTS:
        if low.endswith(e):
            return (name or "")[:-len(e)]
    return name or ""


def _download_dir():
    skill_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    d = os.path.join(skill_root, "downloads")
    if not os.path.exists(d):
        os.makedirs(d)
    return d


def _unique_path(directory, filename):
    candidate = os.path.join(directory, filename)
    base, ext = os.path.splitext(filename)
    i = 1
    while os.path.exists(candidate):
        candidate = os.path.join(directory, "%s(%d)%s" % (base, i, ext))
        i += 1
    return candidate


def _is_internal_host(host):
    """SSRF 防护：拒绝内网/私有网段地址；解析失败视为不安全。"""
    if not host:
        return True
    h = host.strip().lower()
    if h == "localhost" or h.endswith(".local") or h.endswith(".internal"):
        return True
    try:
        ip = socket.gethostbyname(h)
    except Exception:
        return True
    parts = ip.split(".")
    if len(parts) != 4:
        return True
    try:
        a, b = int(parts[0]), int(parts[1])
    except ValueError:
        return True
    if a in (0, 9, 10, 11, 21, 30, 127) or a >= 224:
        return True
    if a == 169 and b == 254:
        return True
    if a == 192 and b == 168:
        return True
    if a == 172 and 16 <= b <= 31:
        return True
    return False


def _open_conn(parsed, timeout=120):
    if parsed.scheme == "https":
        if PY3:
            return HTTPSConnection(parsed.hostname, parsed.port, timeout=timeout,
                                   context=ssl.create_default_context())
        return HTTPSConnection(parsed.hostname, parsed.port, timeout=timeout)
    if parsed.scheme == "http":
        return HTTPConnection(parsed.hostname, parsed.port, timeout=timeout)
    raise IOError("不支持的协议: %s" % parsed.scheme)


def download_file(url, base_name, default_ext=".bin"):
    """下载 url 到技能目录 downloads/。返回 (本地绝对路径, None) 或 (None, 错误信息)。"""
    if not url:
        return None, "URL 为空"
    if not _DOWNLOAD_ENABLED:
        return None, "已通过 --no-download 关闭下载"
    last_err = None
    for attempt in range(_DOWNLOAD_RETRIES):
        current = url
        conn = None
        try:
            for _ in range(_DOWNLOAD_MAX_REDIRECTS + 1):
                parsed = urlparse(current)
                if _is_internal_host(parsed.hostname or ""):
                    return None, "目标地址为内网/无效主机，已拒绝下载: %s" % (parsed.hostname or "")
                conn = _open_conn(parsed)
                path = parsed.path or "/"
                if parsed.query:
                    path += "?" + parsed.query
                conn.request("GET", path, headers={"Accept": "*/*"})
                resp = conn.getresponse()
                if resp.status in (301, 302, 303, 307, 308):
                    loc = resp.getheader("Location") or ""
                    resp.read()
                    conn.close()
                    if not loc:
                        return None, "HTTP %d 且缺少 Location" % resp.status
                    current = urljoin(current, loc)
                    continue
                if resp.status == 200:
                    ctype = (resp.getheader("Content-Type") or "").split(";")[0].strip().lower()
                    url_ext = os.path.splitext(os.path.basename(urlparse(current).path))[1].lower()
                    if not (url_ext and 1 < len(url_ext) <= 6 and url_ext[1:].isalnum()):
                        url_ext = ""
                    ext = url_ext or _CONTENT_TYPE_EXT.get(ctype, "") or default_ext
                    filename = _sanitize_filename(_strip_known_ext(base_name)) + ext
                    final_path = _unique_path(_download_dir(), filename)
                    with open(final_path, "wb") as f:
                        while True:
                            chunk = resp.read(65536)
                            if not chunk:
                                break
                            f.write(chunk)
                    conn.close()
                    return final_path, None
                resp.read()
                if resp.status >= 500:
                    raise IOError("HTTP %d" % resp.status)
                return None, "HTTP %d" % resp.status
            return None, "重定向次数超限（>%d 次）" % _DOWNLOAD_MAX_REDIRECTS
        except Exception as e:
            last_err = e
            if attempt < _DOWNLOAD_RETRIES - 1:
                time.sleep(min(2 ** attempt, 5))
        finally:
            try:
                if conn is not None:
                    conn.close()
            except Exception:
                pass
    return None, "下载失败 (重试 %d 次后): %s" % (_DOWNLOAD_RETRIES, str(last_err))


def _export_line(url, local_path, link_text, local_text, fail_text):
    """导出行三态：已下载→本地路径文案；有 URL→原链接文案；无 URL→失败提示（产品定稿措辞）。"""
    if local_path:
        return local_text % local_path
    if url:
        return link_text % url
    return fail_text


def _try_download(url, base_name, default_ext, label):
    if not url:
        return None
    path, err = download_file(url, base_name, default_ext)
    if err:
        sys.stderr.write("[WARN] %s自动下载失败，回退为链接输出: %s\n" % (label, err))
    return path


# ---------------------------------------------------------------------------
# render：MCP 原始 JSON → 预渲染文案
# ---------------------------------------------------------------------------

def _draft_next_steps(is_revision):
    if is_revision:
        return ("还需要继续调整吗？\n"
                "- **a. 继续修改** — 告诉我需要调整的内容\n"
                "- **b. 下载保存** — 直接使用\n"
                "- **c. 签署合同** — 直接发起和签署合同")
    return ("接下来你可以：\n"
            "- **a. 修改合同** — 告诉我需要调整的内容\n"
            "- **b. 下载保存** — 直接使用\n"
            "- **c. 签署合同** — 直接发起和签署合同\n"
            "- **d. 刷新链接** — 重新获取下载链接（链接过期时使用）")


def _review_links_block(web_url, annotation_url, summary_url, base_name=None):
    """审查三链接；批注与摘要自动下载到本地，返回 (文案, 已下载文件列表)。"""
    base = _strip_known_ext(base_name) if base_name else "合同审查"
    dl1 = _try_download(annotation_url, base + "_审查批注", ".docx", "审查批注文件")
    dl2 = _try_download(summary_url, base + "_审查摘要", ".xlsx", "审查摘要")
    links = [
        "\U0001F4CA [在线查看审查结果](%s)（3小时内有效）" % web_url
        if web_url else "\U0001F4CA 在线查看审查结果：获取失败，请选择「刷新链接」重试",
        _export_line(annotation_url, dl1,
                     "\U0001F4DD [下载带风险批注的文件](%s)（20 分钟内有效）",
                     "\U0001F4DD 批注文件已下载到本地：`%s`（请前往该目录查看）",
                     "\U0001F4DD 下载带风险批注的文件：获取失败，请选择「刷新链接」重试"),
        _export_line(summary_url, dl2,
                     "\U0001F4CB [下载审查结果摘要（Excel）](%s)（20 分钟内有效）",
                     "\U0001F4CB 审查摘要（Excel）已下载到本地：`%s`（请前往该目录查看）",
                     "\U0001F4CB 下载审查结果摘要（Excel）：获取失败，请选择「刷新链接」重试"),
    ]
    return "\n".join(links), [p for p in (dl1, dl2) if p]


_REVIEW_NEXT_STEPS = (
    "你可以：\n"
    "- **a. 重新审查** — 补充重点审查要求后重新审查\n"
    "- **b. 按建议重新起草** — 基于风险建议和原合同重新生成一份合同\n"
    "- **c. 刷新链接** — 重新获取预览和下载链接（链接过期时使用）\n"
    "- **d. 查看审查记录** — 对历史合同审查任务进行查看"
)

_COMPARE_NEXT_STEPS = (
    "你可以：\n"
    "- **a. 审查新版合同** — 对修改后的版本进行风险审查\n"
    "- **b. 刷新链接** — 重新获取预览和下载链接（链接过期时使用）\n"
    "- **c. 查看对比记录** — 对历史合同对比任务进行查看"
)


def _render_risks(task, limit, offset):
    risks = task.get("risks") or _pick(task, "Risks") or []
    if not isinstance(risks, list):
        risks = []
    total = _num(_pick(task, "totalRiskCount", "TotalRiskCount"))
    high = _num(_pick(task, "highRiskCount", "HighRiskCount"))
    if not total:
        total = len(risks)

    level_order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2, "INFO": 3}
    risks = sorted(
        risks,
        key=lambda r: level_order.get(
            _text(_pick(r, "riskLevel", "RiskLevel")).upper(), 99))

    page = risks[offset:offset + limit]
    has_more = (offset + limit) < len(risks)
    level_map = {"HIGH": "\U0001F534 高", "MEDIUM": "\U0001F7E1 中",
                 "LOW": "\U0001F535 低", "INFO": "\u2139\uFE0F 提示"}

    lines = ["| 序号 | 风险名称 | 等级 | 原文 | 描述 | 修改建议 |",
             "|------|----------|------|------|------|----------|"]
    for i, risk in enumerate(page, offset + 1):
        level = _text(_pick(risk, "riskLevel", "RiskLevel")).upper()
        lines.append("| %d | %s | %s | %s | %s | %s |" % (
            i,
            _escape_cell(_pick(risk, "riskName", "RiskName")),
            level_map.get(level, level),
            _escape_cell(_truncate(_pick(risk, "content", "Content"), 80)),
            _escape_cell(_truncate(_pick(risk, "riskDescription", "RiskDescription"), 100)),
            _escape_cell(_truncate(_pick(risk, "riskAdvice", "RiskAdvice"), 100)),
        ))

    risks_md = "\n".join(lines)
    if has_more:
        remaining = len(risks) - (offset + limit)
        if offset == 0:
            risks_md += ("\n\n> 风险项共 **%d** 项，已按等级排序（高风险 → 中风险 → 低风险 → 提示）"
                         "展示前 %d 项，其余已折叠。需要查看完整风险列表吗？回复「查看更多」继续。"
                         % (total, len(page)))
        else:
            risks_md += "\n\n> 还有 **%d** 项风险未显示，回复「查看更多」继续。" % remaining

    summary = "共发现 **%d** 项风险，其中高风险 **%d** 项。" % (total, high)
    return {
        "_summary": summary,
        "_risks_md": risks_md,
        "_has_more": has_more,
        "_total": total,
        "_shown": len(page),
        "_offset": offset,
        "_empty": not risks,
    }


def _billing_b_reply(fmt="desktop", info=None):
    """企业端**消耗明细**的话术（额度查询另走 render_billing_b_reply）。"""
    url, label = _billing_b_link(fmt, info)
    text = _BILLING_B_MOBILE_TEXT if fmt == "mobile" else _BILLING_B_TEXT
    body = text.format(link="[%s](%s)" % (label, url)) + _BILLING_B_PERM
    return _with_biz_advisor(body)


def render_billing_reply(kind, payload, identity="", info=None, fmt="desktop"):
    """按身份分流：c → 正常渲染；b → 费用管理入口；未判定 → 抛 ValueError。"""
    side = _billing_side(identity)
    if side == "b":
        return _billing_b_reply(fmt, info)
    buy_link = _tracked_link(_BILLING_BUY_LINK, "c", info)
    order_link = _tracked_link(_BILLING_ORDER_LINK, "c", info)
    usage_link = _tracked_link(_BILLING_USAGE_LINK, "c", info)
    free = _num(_pick(payload, "remainingFreeQuota", "RemainingFreeQuota"))
    paid = _num(_pick(payload, "totalAvailableCount", "TotalAvailableCount"))
    if kind == "quota":
        if free > 0 and paid <= 0:
            body = ("您当前的体验额度为 **%d 份**，如您想要增购使用额度，您可点击购买"
                    "[产品份额套餐页](%s)进行产品购买。\n"
                    "\n"
                    "您尚在免费体验额度内，如您的免费体验额度已耗尽，我们会进一步提醒您～"
                    % (free, buy_link))
        else:
            lines = ["当前您的剩余可用份额为 **%d 份**。您可[点击链接](%s)，"
                     "登录查看您的订单明细，并通过订单详情查看具体对应剩余份额。"
                     % (paid, order_link)]
            if free > 0:
                lines.append("")
                lines.append("同时，您还享有 **%d 份**的体验额度可使用，体验额度当月有效，不结转至下月。"
                             % free)
            lines.append("")
            lines.append("如您想要增购使用额度，您可点击购买[产品份额套餐页](%s)进行产品购买。"
                         % buy_link)
            body = "\n".join(lines)
    else:
        if paid > 0 and free > 0:
            body = ("您的免费体验额度尚未消耗完毕，如您的免费体验额度已耗尽，针对您购买的份额，"
                    "您可[点击链接](%s)，登录查看您的消耗明细。" % usage_link)
        elif paid > 0:
            body = ("您可就您购买的份额查询消耗。如您有购买的份额，您可[点击链接](%s)，"
                    "登录查看您的消耗明细。" % usage_link)
        elif free > 0:
            body = "您尚在免费体验额度内，如您的免费体验额度已耗尽，我们会进一步提醒您～"
        else:
            body = ("您可就您购买的份额查询消耗。如您有购买的份额，您可[点击链接](%s)，"
                    "登录查看您的消耗明细。" % usage_link)
    # 顺序：正文 → 问卷链接 → 问卷链接后导流句（C 端不追加商务顾问话术，semHome 文案仅 B 端）
    # 去重：正文已含 ai-skill-buy 购买链接（如额度查询的「产品份额套餐页」）时，不再追加 C 端导流句
    tail = TEMPLATE_C
    if _BILLING_BUY_LINK not in body:
        tail = tail + "\n" + _TEMPLATE_C_SUFFIX_C
    return body + "\n\n" + tail


def _render_law(payload):
    docs = _pick(payload, "documentList", "DocumentList") or []
    if not isinstance(docs, list):
        docs = []
    results = []
    for doc in docs:
        title = _text(_pick(doc, "title", "Title"))
        href = _text(_pick(doc, "href", "Href"))
        title_md = "**\U0001F4DC [%s](%s)**" % (title, href) if href else "**\U0001F4DC %s**" % title
        segments = _pick(doc, "highlightSegmentList", "HighlightSegmentList") or []
        seg_lines = []
        for seg in segments[:3]:
            seg_lines.append("**%s**：%s" % (
                _text(_pick(seg, "segmentType", "SegmentType")),
                _text(_pick(seg, "text", "Text"))))
        results.append({
            "title_md": title_md,
            "law_no": _text(_pick(doc, "lawNo", "LawNo")),
            "segments": seg_lines,
        })
    total = _num(_pick(payload, "total", "Total"))
    return {
        "success": True,
        "total": total if total else len(results),
        "shown": len(results),
        "_results_list": results,
        "_results_md": "\n\n".join(
            ["%s\n%s%s" % (r["title_md"],
                           ("%s\n" % r["law_no"]) if r["law_no"] else "",
                           "\n".join(r["segments"])) for r in results]),
        "_next_steps": (
            "你可以：\n"
            "- **a. 继续查看更多结果** — 加载下一页\n"
            "- **b. 缩小范围重新检索** — 提供更具体的关键词\n"
            "- **c. 将相关法条应用到合同** — 基于检索结果起草或审查合同"
        ),
    }


_OPEN_GUIDE = ("该能力尚未开通。请先在腾讯电子签控制台开通对应服务后再使用"
               "（MCP 通道下由用户在企业/个人账号内完成开通）。")


# ---------------------------------------------------------------------------
# 列表类渲染：合同列表（DescribeSearchOrganizationConsoleFlows）
#              模板列表（DescribeFlowTemplates）
#   只做「字段搬运 + 排版」，不猜测枚举语义：服务端返回什么就展示什么。
# ---------------------------------------------------------------------------

def _format_ts(value):
    """时间戳（秒，可能是字符串）→ 本地时间；非数字原样返回，空值回退 '-'。"""
    if value is None or value == "" or value == []:
        return "-"
    text = _text(value)
    if not text:
        return "-"
    try:
        num = int(float(text))
    except (TypeError, ValueError):
        return text
    if num <= 0:
        return "-"
    try:
        return time.strftime("%Y-%m-%d %H:%M", time.localtime(num))
    except (ValueError, OSError):
        return text


def _cell(value, limit=40):
    """单元格：空值回退 '-'，超长截断，转义竖线。"""
    text = _text(value)
    if not text:
        return "-"
    return _escape_cell(_truncate(text, limit))


def _server_page(items, inner, limit, offset):
    """列表类 Tool 自身按 Offset/Limit 分页，返回值即「当前页」，不能再本地切片。

    --offset / --limit 必须与调用 Tool 时传入的 Offset / Limit 一致，这里只用于：
      - 序号从 offset+1 起编；
      - 判断是否还有下一页（优先用 TotalCount，缺失时按「本页是否满页」推断）。
    返回 (page, total, has_more, total_known)。
    """
    page = items[:limit] if limit > 0 else items
    total = _num(_pick(inner, "TotalCount", "totalCount", "Total", "total"))
    if total:
        return page, total, offset + len(items) < total, True
    return page, offset + len(items), limit > 0 and len(items) >= limit, False


def _list_heading(total, total_known, unit, noun, offset, shown, has_more):
    """列表标题 + 翻页提示。总数未知（服务端未返回 TotalCount）时不写「共 N」。"""
    if total_known:
        head = "共 **%d** %s%s，当前展示第 %d–%d 条：" % (total, unit, noun, offset + 1, offset + shown)
        summary = "共 **%d** %s%s。" % (total, unit, noun)
    else:
        head = "当前展示第 %d–%d 条%s：" % (offset + 1, offset + shown, noun)
        summary = "已展示第 %d–%d 条%s。" % (offset + 1, offset + shown, noun)
    tail = ""
    if has_more:
        tail = "\n\n> 还有更多%s未显示，回复「查看更多」继续。" % noun
    return head, summary, tail


# 签署状态以 ShowStatus 为准（产品实测口径，2026-11-30）：
# 只映射下表收录的值；未收录的值原样展示数字，不猜语义。
_FLOW_SHOW_STATUS = {
    1: "待我补充信息",
    2: "待他人补充信息",
    3: "待我签署",
    4: "待他人签署",
    5: "已完成签署",
    6: "过期未完成签署",
    7: "已拒绝签署",
    8: "已撤销",
    9: "已撤销",          # 未发起，复用撤销文案
    10: "已拒绝填写",
    11: "处理中",
    16: "已终止",
    17: "已终止",
    22: "已解除",
    26: "已失效",
    27: "已转他人处理",
    28: "待领取",
}

# ShowStatus 缺失时的兜底：服务端若返回文字状态就用文字
_FLOW_STATUS_TEXT_KEYS = ("FlowStatusDesc", "flowStatusDesc", "FlowStatusName", "flowStatusName",
                          "StatusName", "statusName", "StatusText", "statusText",
                          "FlowStatusText", "flowStatusText", "StatusDesc", "statusDesc")

# 合同详情链接：只用合同相关的字段名，避免误取缩略图等无关地址
_FLOW_URL_KEYS = ("FlowUrl", "flowUrl", "DetailUrl", "detailUrl", "WebUrl", "webUrl",
                  "PreviewUrl", "previewUrl", "ContractUrl", "contractUrl")

# 模板预览链接：DescribeFlowTemplates 需带 WithPreviewUrl=true
_TPL_URL_KEYS = ("PreviewUrl", "previewUrl", "PreviewURL", "PreviewFileUrl", "previewFileUrl",
                 "PreviewPdfUrl", "previewPdfUrl", "PdfUrl", "pdfUrl")


def _recent_heading(noun, offset, shown, has_more):
    """清单标题：首屏写「已为您展示最近 N 条…记录」，翻页时给区间。"""
    if offset:
        head = "已为您展示第 %d–%d 条%s记录：" % (offset + 1, offset + shown, noun)
    else:
        head = "已为您展示最近 %d 条%s记录：" % (shown, noun)
    summary = "已为您展示 %d 条%s记录。" % (shown, noun)
    tail = ""
    if has_more:
        tail = "\n\n> 还有更多%s未显示，回复「查看更多」继续。" % noun
    return head, summary, tail


def _safe_link(url, label="点击查看"):
    """列表里的操作链接：只接受 http(s)，缺失/异常回退 '-'，避免展示无效地址。"""
    text = _text(url)
    if not text or not text.lower().startswith(("http://", "https://")):
        return "-"
    text = text.replace("(", "%28").replace(")", "%29")
    return "[%s](%s)" % (label, text)


def _flow_status(flow):
    """签署状态：取 ShowStatus 映射中文；未收录的值原样展示，不猜语义。"""
    raw = _text(_pick(flow, "ShowStatus", "showStatus")).strip()
    if raw:
        try:
            code = int(float(raw))
        except (TypeError, ValueError):
            code = None
        if code in _FLOW_SHOW_STATUS:
            return _FLOW_SHOW_STATUS[code]
        for key in _FLOW_STATUS_TEXT_KEYS:
            value = _text(_pick(flow, key))
            if value:
                return _cell(value, 16)
        return _cell(raw, 16)
    for key in _FLOW_STATUS_TEXT_KEYS:
        value = _text(_pick(flow, key))
        if value:
            return _cell(value, 16)
    return _cell(_pick(flow, "FlowStatus", "flowStatus", "Status", "status"), 16)


def _render_flow_list(inner, limit, offset, entry_url="", detail_urls=None):
    flows = _pick(inner, "Flows", "flows") or []
    if not isinstance(flows, list):
        flows = []
    page, total, has_more, total_known = _server_page(flows, inner, limit, offset)
    detail_urls = detail_urls if isinstance(detail_urls, dict) else {}

    lines = ["| 合同名称 | 签署状态 | 发起时间 | 合同详情 |",
             "|----------|----------|----------|----------|"]
    missing = []
    for flow in page:
        if not isinstance(flow, dict):
            continue
        flow_id = _text(_pick(flow, "FlowId", "flowId"))
        url = _text(_pick(flow, *_FLOW_URL_KEYS)) or _text(detail_urls.get(flow_id))
        if not url and flow_id:
            missing.append(flow_id)
        lines.append("| %s | %s | %s | %s |" % (
            _cell(_pick(flow, "FlowName", "flowName"), 40),
            _flow_status(flow),
            _format_ts(_pick(flow, "StartTime", "startTime", "CreateTime", "createTime",
                             "CreatedOn", "createdOn", "CreatedTime", "createdTime")),
            _safe_link(url),
        ))

    head, summary, tail = _recent_heading("合同", offset, len(page), has_more)
    if not page:
        body = "暂未查询到合同记录。"
    else:
        body = "%s\n\n%s%s" % (head, "\n".join(lines), tail)

    links = []
    if entry_url:
        links.append("您可前往[合同管理页](%s)查看和管理您的合同。" % entry_url)

    result = {
        "_summary": summary if page else "暂未查询到合同记录。",
        "_list_md": body,
        "_has_more": has_more,
        "_total": total,
        "_shown": len(page),
        "_offset": offset,
        "_empty": not page,
    }
    if missing:
        result["_missing_detail_flow_ids"] = missing
        result["_detail_hint"] = (
            "合同详情链接缺失（%d 条）：对每个 FlowId 调 CreateEmbedWebUrl"
            "（EmbedType=PREVIEW_FLOW_DETAIL，BusinessId=<FlowId>）取 WebUrl，"
            "再用 --detail-urls '{\"<FlowId>\":\"<WebUrl>\"}' 重渲染；"
            "链接 3 小时内有效，取不到就展示 '-'，不要编造链接。" % len(missing))
    if links:
        result["_links_output"] = "\n".join(links)
    printable = "\n\n".join([body] + links)
    return result, printable


def _render_template_list(inner, limit, offset, entry_url=""):
    templates = _pick(inner, "Templates", "templates") or []
    if not isinstance(templates, list):
        templates = []
    page, total, has_more, total_known = _server_page(templates, inner, limit, offset)

    lines = ["| 模板名称 | 创建时间 | 模板预览 |",
             "|----------|----------|----------|"]
    missing = []
    for tpl in page:
        if not isinstance(tpl, dict):
            continue
        url = _text(_pick(tpl, *_TPL_URL_KEYS))
        if not url:
            template_id = _text(_pick(tpl, "TemplateId", "templateId"))
            if template_id:
                missing.append(template_id)
        lines.append("| %s | %s | %s |" % (
            _cell(_pick(tpl, "TemplateName", "templateName"), 40),
            _format_ts(_pick(tpl, "CreateTime", "createTime", "CreatedOn", "createdOn")),
            _safe_link(url),
        ))

    head, summary, tail = _recent_heading("模板", offset, len(page), has_more)
    if not page:
        body = "暂未查询到模板记录。"
    else:
        body = "%s\n\n%s%s" % (head, "\n".join(lines), tail)

    links = []
    if entry_url:
        links.append("您可前往[模板管理页](%s)查看和管理您的合同模板。" % entry_url)

    result = {
        "_summary": summary if page else "暂未查询到模板记录。",
        "_list_md": body,
        "_has_more": has_more,
        "_total": total,
        "_shown": len(page),
        "_offset": offset,
        "_empty": not page,
    }
    if missing:
        result["_missing_preview_template_ids"] = missing
        result["_preview_hint"] = (
            "模板预览链接为空（%d 条）：调 DescribeFlowTemplates 时必须带 WithPreviewUrl=true，"
            "拿到 PreviewUrl 再渲染；取不到就展示 '-'，不要编造链接。" % len(missing))
    if links:
        result["_links_output"] = "\n".join(links)
    printable = "\n\n".join([body] + links)
    return result, printable


def _render_draft_conversations(inner, limit, offset, entry_url=""):
    """智能起草会话列表（DescribeChatDraftConversations）。

    服务端未在 actions.json 声明返回结构，这里只做「有则展示、无则占位」的保守渲染：
    会话名优先 Title/Subject，缺失时退化为会话 ID；轮次字段缺失显示 '-'。
    """
    convs = _pick(inner, "Conversations", "conversations") or []
    if not isinstance(convs, list):
        convs = []
    page, total, has_more, total_known = _server_page(convs, inner, limit, offset)

    lines = ["| 序号 | 会话 | 轮次 | 更新时间 |",
             "|------|------|------|----------|"]
    for i, conv in enumerate(page, offset + 1):
        if not isinstance(conv, dict):
            continue
        title = _text(_pick(conv, "Title", "title", "Subject", "subject"))
        conv_id = _text(_pick(conv, "ConversationId", "conversationId", "Id", "id"))
        name = title or conv_id or "-"
        lines.append("| %d | %s | %s | %s |" % (
            i,
            _cell(name, 40),
            _cell(_pick(conv, "TurnCount", "turnCount", "MessageCount", "messageCount"), 8),
            _format_ts(_pick(conv, "UpdateTime", "updateTime",
                             "CreateTime", "createTime", "CreatedOn", "createdOn")),
        ))

    head, summary, tail = _list_heading(total, total_known, "个", "起草会话",
                                        offset, len(page), has_more)
    if not page:
        body = "暂未查询到起草会话。"
    else:
        body = "%s\n\n%s%s" % (head, "\n".join(lines), tail)

    links = []
    if entry_url:
        links.append("您还可前往[智能起草页](%s)，查看合同起草历史记录。" % entry_url)

    result = {
        "_summary": summary if page else "暂未查询到起草会话。",
        "_list_md": body,
        "_has_more": has_more,
        "_total": total,
        "_shown": len(page),
        "_offset": offset,
        "_empty": not page,
    }
    if links:
        result["_links_output"] = "\n".join(links)
    printable = "\n\n".join([body] + links)
    return result, printable


_CLARIFY_LABELS = {
    0: ("合同类型", "CLARIFY_CONTRACT_TYPE"),
    1: ("内容形式", "CLARIFY_PRODUCT_TYPE"),
    2: ("签署方", "CLARIFY_SIGNATORIES"),
    3: ("标的", "CLARIFY_SUBJECT_MATTER"),
    4: ("金额", "CLARIFY_CONTRACT_AMOUNT"),
    5: ("开始期限", "CLARIFY_START_TIME"),
    6: ("结束期限", "CLARIFY_END_TIME"),
    7: ("参考模板", "CLARIFY_FORMAT_TEMPLATE"),
    8: ("内容规范", "CLARIFY_CONTENT_SPEC"),
    9: ("附件", "CLARIFY_ATTACHMENT"),
}
_CLARIFY_BY_NAME = dict((v[1], k) for k, v in _CLARIFY_LABELS.items())

_PRODUCT_OPTIONS = [
    ("a", "通用模板", "带 ____ 占位符的通用文本，具体主体信息在签署时填写"),
    ("b", "完整合同", "把标的、金额、期限等信息直接写进合同，可直接使用"),
]


def _clarify_index(raw):
    """把 field 归一成 0-9 的序号：数字、数字字符串、枚举名都接。"""
    text = _text(raw)
    if not text:
        return None
    if text.isdigit():
        num = int(text)
        return num if num in _CLARIFY_LABELS else None
    return _CLARIFY_BY_NAME.get(text.upper())


def _render_clarify(inner, limit=10, offset=0):
    """B 端起草追问（CreateChatDraftMessage Status=1）→ 一次性追问卡片文本。

    结构与 web 端 AiClarifyCard 对齐：合同类型只展示不提问；内容形式必须由用户二选一；
    完整合同才问标的/金额/期限；签署方单独列出；其余字段按识别值确认。
    """
    fields = _pick(inner, "clarifyFields", "ClarifyFields") or []
    if not isinstance(fields, list):
        fields = []
    recognized = _text(_pick(inner, "recognizedContractType", "RecognizedContractType"))

    parsed = []
    for item in fields:
        if not isinstance(item, dict):
            continue
        idx = _clarify_index(_pick(item, "field", "Field"))
        if idx is None:
            continue
        parsed.append((idx, item))
    parsed.sort(key=lambda x: x[0])

    blocks = []
    if recognized:
        blocks.append("识别到这是一份 **%s**。起草前请确认以下信息：" % recognized)
    else:
        blocks.append("起草前请确认以下信息：")

    need_product = False
    seq = 0
    for idx, item in parsed:
        label = _CLARIFY_LABELS[idx][0]
        values = _pick(item, "values", "Values") or []
        if not isinstance(values, list):
            values = [values]
        values = [_text(v) for v in values if _text(v)]

        # 合同类型：后端已识别，只展示，不问
        if idx == 0:
            shown = values[0] if values else recognized
            if shown:
                blocks.append("**合同类型**：%s（已识别，如需更换请直接说明）" % shown)
            continue

        # 内容形式：必须二选一，无默认值
        if idx == 1:
            need_product = True
            seq += 1
            lines = ["**%d. 内容形式**（必选，请二选一）" % seq]
            for key, name, hint in _PRODUCT_OPTIONS:
                mark = "（引擎识别）" if ("template" in values and key == "a") or \
                                       ("full" in values and key == "b") else ""
                lines.append("- **%s. %s**%s — %s" % (key, name, mark, hint))
            blocks.append("\n".join(lines))
            continue

        # 签署方：列出代称/名称，可增删改
        if idx == 2:
            seq += 1
            companies = _pick(item, "signCompanies", "SignCompanies") or []
            lines = ["**%d. 签署方**（选填，可增删或改代称）" % seq]
            if isinstance(companies, list) and companies:
                for c in companies:
                    if not isinstance(c, dict):
                        continue
                    k = _text(_pick(c, "key", "Key")) or "-"
                    v = _text(_pick(c, "value", "Value")) or "-"
                    lines.append("- %s：%s" % (k, v))
            else:
                lines.append("- 引擎未识别到签署方，可提供「甲方：XX 公司、乙方：XX」")
            blocks.append("\n".join(lines))
            continue

        # 标的 / 金额 / 期限：仅完整合同时生效
        if idx in (3, 4, 5, 6):
            seq += 1
            hint = "（仅「完整合同」需要，选通用模板可跳过）"
            if idx in (5, 6) and values:
                blocks.append("**%d. %s**%s：%s" % (seq, label, hint, _format_ts(values[0])))
            else:
                blocks.append("**%d. %s**%s：%s" % (seq, label, hint, values[0] if values else "未识别，可留空"))
            continue

        # 7/8/9 附件类
        seq += 1
        att = _pick(item, "attachment", "Attachment") or {}
        name = _text(_pick(att, "resourceName", "ResourceName")) if isinstance(att, dict) else ""
        blocks.append("**%d. %s**（选填）：%s" % (seq, label, name or "未提供"))

    if seq == 0:
        body = "引擎未返回可展示的追问项，请让用户补充合同类型与内容形式后再发起。"
    else:
        tail = ["", "> 回复示例：`1b`、`2 甲方：深圳XX科技，乙方：张三`、`3 宠物`。"]
        if need_product:
            tail.append("> 第 1 项必选，未选不能提交。")
        body = "\n\n".join(blocks) + "\n" + "\n".join(tail)

    result = {
        "_clarify_md": body,
        "_need_product_type": need_product,
        "_field_count": seq,
        "_empty": seq == 0,
    }
    return result, body


def render(kind, payload, limit=10, offset=0, is_revision=False, base_name=None,
           entry_url="", identity="", info=None, fmt="desktop",
           cap="", buy_url="", detail_urls=None):
    payload = payload if isinstance(payload, dict) else {}
    # 允许把 Tool 返回值包在 Response / result 里
    inner = payload.get("Response") if isinstance(payload.get("Response"), dict) else payload

    if kind == "draft":
        name = _text(_pick(inner, "contractName", "ContractName"))
        url = _text(_pick(inner, "contractUrl", "ContractUrl"))
        shown = name if name else "合同"
        local = _try_download(url, shown + "_起草合同", ".docx", "合同文件")
        if local:
            links_md = "\U0001F4C4 合同《%s》已下载到本地：`%s`（请前往该目录查看）" % (shown, local)
        elif url:
            links_md = "\U0001F4C4 [点击下载《%s》](%s)（链接 20 分钟内有效）" % (shown, url)
        else:
            links_md = ""
        result = {"_links_md": links_md, "_next_steps": _draft_next_steps(is_revision)}
        if local:
            result["_downloaded_files"] = [local]
        return result, result["_links_md"]

    if kind in ("review", "review-links"):
        block, downloaded = _review_links_block(
            _text(_pick(inner, "webUrl", "WebUrl")),
            _text(_pick(inner, "annotationUrl", "AnnotationUrl")),
            _text(_pick(inner, "summaryUrl", "SummaryUrl")),
            base_name)
        if kind == "review-links":
            result = {"_links_output": block}
            if downloaded:
                result["_downloaded_files"] = downloaded
            return result, block
        result = _render_risks(inner, limit, offset)
        result["_links_output"] = block
        result["_next_steps"] = _REVIEW_NEXT_STEPS
        if downloaded:
            result["_downloaded_files"] = downloaded
        printable = "\n".join([result["_summary"], "", result["_risks_md"], "",
                               result["_links_output"]])
        return result, printable

    if kind == "compare":
        web_url = _text(_pick(inner, "webUrl", "WebUrl"))
        pdf_url = _text(_pick(inner, "pdfUrl", "PdfUrl", "resourceUrl", "ResourceUrl"))
        excel_url = _text(_pick(inner, "excelUrl", "ExcelUrl"))
        base = _strip_known_ext(base_name) if base_name else "合同对比"
        dl0 = _try_download(pdf_url, base + "_对比报告", ".pdf", "对比报告")
        dl1 = _try_download(excel_url, base + "_差异明细", ".xlsx", "对比差异明细")
        links = [
            "\U0001F4CA [在线预览对比结果](%s)（3 小时内有效）" % web_url
            if web_url else "\U0001F4CA 在线预览对比结果：获取失败，请选择「刷新链接」重试",
            _export_line(pdf_url, dl0,
                         "\U0001F4DD [下载带批注的结果文件（PDF）](%s)（20 分钟内有效）",
                         "\U0001F4DD 批注报告（PDF）已下载到本地：`%s`（请前往该目录查看）",
                         "\U0001F4DD 下载带批注的结果文件（PDF）：获取失败，请选择「刷新链接」重试"),
            _export_line(excel_url, dl1,
                         "\U0001F4CB [下载差异明细（Excel）](%s)（20 分钟内有效）",
                         "\U0001F4CB 差异明细（Excel）已下载到本地：`%s`（请前往该目录查看）",
                         "\U0001F4CB 下载差异明细（Excel）：获取失败，请选择「刷新链接」重试"),
        ]
        block = "\n".join(links)
        result = {"_links_block": block, "_next_steps": _COMPARE_NEXT_STEPS}
        downloaded = [p for p in (dl0, dl1) if p]
        if downloaded:
            result["_downloaded_files"] = downloaded
        return result, block

    if kind == "law":
        result = _render_law(inner)
        return result, result["_results_md"]

    if kind in ("billing-quota", "billing-usage"):
        # 企业端额度：payload 是 DescribeFlowAIBills 的返回（含 AiReview*Bill）时走额度话术
        is_bills = any(k in inner for k in _BILL_B_OPEN_KEYS + _BILL_B_ORG_KEYS)
        one_cap = (cap or "").strip().lower()
        if one_cap not in [c[0] for c in BILLING_B_CAPS]:
            one_cap = "review"
        if kind == "billing-quota" and is_bills:
            # cap / buy_url 来自 CLI 参数：DescribeFlowAIBills 的返回里没有这两个字段
            body = render_billing_b_reply(inner, cap=one_cap, fmt=fmt, info=info,
                                          buy_url=buy_url or "")
            return {"_billing_reply": body}, body
        if kind == "billing-quota" and identity in _B_SIDE_TOKENS and buy_url:
            # 空账单（{}）：不输出额度数字，但仍给 TagForAI* 套餐购买页 + 费用管理入口
            body = render_billing_b_buy_only(buy_url, cap=one_cap, fmt=fmt, info=info)
            return {"_billing_reply": body}, body
        try:
            body = render_billing_reply("quota" if kind == "billing-quota" else "usage",
                                        inner, identity, info, fmt)
        except ValueError as e:
            raise SystemExit("%s（当前 identity=%r）" % (e, identity))
        return {"_billing_reply": body}, body

    if kind == "review-list":
        url = _text(_pick(inner, "webUrl", "WebUrl"))
        line = ("您可立即[点击链接](%s)，进入腾讯电子签，查看您的合同审查历史记录\U0001F339" % url
                if url else "该页面暂时无法打开，可稍后重试。")
        return {"success": bool(url), "_links_md": line}, line

    if kind == "compare-list":
        url = _text(_pick(inner, "webUrl", "WebUrl"))
        line = ("您可立即[点击链接](%s)，进入腾讯电子签，查看您的合同对比历史记录\U0001F339" % url
                if url else "该页面暂时无法打开，可稍后重试。")
        return {"success": bool(url), "_links_md": line}, line

    if kind == "flow-list":
        return _render_flow_list(inner, limit, offset, entry_url, detail_urls=detail_urls)

    if kind == "template-list":
        return _render_template_list(inner, limit, offset, entry_url)

    if kind == "draft-conversations":
        return _render_draft_conversations(inner, limit, offset, entry_url)

    if kind == "clarify":
        return _render_clarify(inner, limit, offset)

    if kind == "service-status":
        open_time = _num(_pick(inner, "openTime", "OpenTime"))
        # 审查/对比/起草用 -1 表示未开通，信息提取用 0
        opened = open_time > 0
        notice = "" if opened else _OPEN_GUIDE
        return ({"_opened": opened, "_open_time": open_time, "_notice_md": notice}, notice)

    raise SystemExit("未知的渲染类型 %r，可选：%s" % (kind, ", ".join(KINDS)))


KINDS = ("draft", "review", "review-links", "compare", "law",
         "billing-quota", "billing-usage", "review-list", "compare-list",
         "flow-list", "template-list", "draft-conversations", "clarify",
         "service-status")


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def _arg_value(args, name, default=None):
    if name in args:
        idx = args.index(name)
        if idx + 1 < len(args):
            return args[idx + 1]
    return default


_FLAGS_WITH_VALUE = ("--access-token", "--url", "--business-type", "--input",
                     "--limit", "--offset", "--name", "--detail-urls")


def _split_args(args):
    """拆成位置参数与带值选项，避免把选项值误当成文件名。"""
    positional = []
    i = 0
    while i < len(args):
        arg = args[i]
        if arg in _FLAGS_WITH_VALUE:
            i += 2
            continue
        if arg.startswith("--"):
            i += 1
            continue
        positional.append(arg)
        i += 1
    return positional


def _read_input(args):
    path = _arg_value(args, "--input")
    if path and path != "-":
        with open(path, "r") as f:
            return json.load(f)
    data = sys.stdin.read()
    if not data.strip():
        out({"error": "缺少 MCP 返回内容。用法: render <kind> --input resp.json，或从 stdin 传入 JSON。"})
        sys.exit(1)
    return json.loads(data)


def print_usage():
    print(__doc__)


def main():
    if len(sys.argv) < 2:
        print_usage()
        sys.exit(1)
    cmd = sys.argv[1]
    args = sys.argv[2:]

    if cmd == "kinds":
        print("\n".join(KINDS))
        sys.exit(0)
    if cmd in ("--help", "-h", "help"):
        print_usage()
        sys.exit(0)

    if cmd == "upload":
        files = _split_args(args)
        if not files:
            out({"error": "缺少文件路径参数"})
            sys.exit(1)
        cmd_upload(files,
                   _arg_value(args, "--access-token"),
                   _arg_value(args, "--url"),
                   _arg_value(args, "--business-type", "DOCUMENT"))
        sys.exit(0)

    if cmd == "render":
        if not args or args[0].startswith("--"):
            out({"error": "用法: render <kind> [--input f] [--limit N] [--offset N]"})
            sys.exit(1)
        kind = args[0]
        try:
            limit = int(_arg_value(args, "--limit", 10))
            offset = int(_arg_value(args, "--offset", 0))
        except ValueError:
            out({"error": "--limit / --offset 必须是整数"})
            sys.exit(1)
        detail_urls = {}
        raw_detail_urls = _arg_value(args, "--detail-urls", "")
        if raw_detail_urls:
            try:
                parsed_detail_urls = json.loads(raw_detail_urls)
            except ValueError:
                parsed_detail_urls = None
            if not isinstance(parsed_detail_urls, dict):
                out({"error": "--detail-urls 必须是 JSON 对象，"
                             "如 '{\"<FlowId>\":\"<WebUrl>\"}'"})
                sys.exit(1)
            detail_urls = dict((str(k), _text(v)) for k, v in parsed_detail_urls.items())
        global _DOWNLOAD_ENABLED
        if "--no-download" in args:
            _DOWNLOAD_ENABLED = False
        payload = _read_input(args)
        info = {
            "org_id": _arg_value(args, "--org-id", ""),
            "org_name": _arg_value(args, "--org-name", ""),
            "user_id": _arg_value(args, "--user-id", ""),
            "user_name": _arg_value(args, "--user-name", ""),
            # 导流参数：先调 Tool CreateUserIdentityDataToken（无入参）取 TokenId / LinkId；
            # 每个链接单独调一次；传空则不加任何参数（不回退旧 source=agent）。
            "token_id": _arg_value(args, "--token-id", ""),
            "link_id": _arg_value(args, "--link-id", ""),
        }
        result, printable = render(kind, payload, limit=limit, offset=offset,
                                   is_revision="--revision" in args,
                                   base_name=_arg_value(args, "--name"),
                                   entry_url=_arg_value(args, "--url", ""),
                                   identity=(_arg_value(args, "--identity", "") or "").strip().lower(),
                                   fmt=(_arg_value(args, "--format", "desktop") or "desktop").lower(),
                                   cap=_arg_value(args, "--cap", ""),
                                   buy_url=_arg_value(args, "--buy-url", ""),
                                   info=info, detail_urls=detail_urls)
        out(result)
        if printable:
            print("")
            print(printable)
        sys.exit(0)

    out({"error": "未知命令: %s（可用: upload / render / kinds）" % cmd})
    sys.exit(1)


if __name__ == "__main__":
    main()
