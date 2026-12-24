#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""引导话术中心：基础功能双端入口 + AI 能力开通/额度话术（零依赖，兼容 2.7 / 3.x）。

解决的问题：
    用户在 WorkBuddy 电脑版和手机版里，同一句「去合同管理页看看」要落到**不同地址**
    （PC 走 qian.tencent.com 控制台，移动端走 res.ess.tencent.cn 的 jump-mp 跳转页）。
    把链接拼装和话术固定文本集中在这里，SKILL.md / 专家 Agent 只调用命令，不再手写 URL。

话术纪律：
    所有话术为产品定稿文本，**逐字输出、禁止改写**；仅 {link} 位置替换为超链接，
    {name} 等占位符按实际能力名替换。输出顺序与截图一致，不加 emoji、不加编号。

用法:
    python3 scripts/guide.py list                       # 列出全部引导键与探测结果
    python3 scripts/guide.py base view_contract         # 基础功能引导（自动选端）
    python3 scripts/guide.py base billing --format mobile
    # 静态链接仅 B 端追加导流参数（tokenId + linkId），C 端不追加。
    # tokenId/linkId 由 Tool CreateUserIdentityDataToken（无入参）取得，每个链接单独调一次；
    # 拿不到就不加任何参数（裸链接），不回退旧 source=agent 口径。
    python3 scripts/guide.py base view_contract --identity b --token-id '<TokenId>' --link-id '<LinkId>'   # 只有 B 端带导流参数
    # C 端查看合同：先 CreateMiniAppPrepareFlow{ToFlowList:true} 取 LongUrl，再传给 --url
    python3 scripts/guide.py base view_contract --identity c --url '<LongUrl>'        # C 端不加导流参数
    python3 scripts/guide.py prepare --url <Url>        # 文件发起合同（URL 来自 MCP）
    python3 scripts/guide.py prepare --multi --count 3 --url <U1> --url <U2> --url <U3>  # 多文件逐个链接（PC / 移动 · B 端 / C 端统一口径）
    python3 scripts/guide.py template --url <WebUrl>    # 创建模板（PC，WebUrl 来自 MCP）
    python3 scripts/guide.py template --resource-id <R> # 创建模板（移动端，拼 jump-mp）
    python3 scripts/guide.py track --url <任意PC链接>   # 追加导流参数（额度话术用）
    python3 scripts/guide.py ai review --state not_opened --url <U>
    python3 scripts/guide.py ai review --state opened --url <U> --history-url <H>
    python3 scripts/guide.py ai review --state exhausted --buy-url <U>
    # 只问「页面在哪 / 打开某页」、不带文件时用（不含三态，不进业务流程）
    python3 scripts/guide.py page review --url <CreateContractReviewWebUrl 返回值>
    python3 scripts/guide.py page compare --url <CreateContractDiffTaskWebUrl 返回值>
    python3 scripts/guide.py page chat_draft --url <CreateChatDraftWebUrl 返回值>
    python3 scripts/guide.py page extraction --identity c        # C 端不调 Tool，输出引导发文件话术
    python3 scripts/guide.py --check                    # 自检话术与链接完整性
    python3 scripts/guide.py --json base seal_mgr       # 只看结构化结果，不打印话术
"""

import json
import os
import re
import subprocess
import sys
import time

try:                      # Python 3
    from urllib.parse import quote as _urlquote, unquote as _urlunquote
except ImportError:       # Python 2
    from urllib import quote as _urlquote, unquote as _urlunquote

PY3 = sys.version_info[0] >= 3

# ---------------------------------------------------------------------------
# 环境与域名
# ---------------------------------------------------------------------------

QIAN_PROD = "qian.tencent.com"
QIAN_TEST = "test.qian.tencent.cn"
CDN_HOST = "res.ess.tencent.cn"
CDN_DIR_PROD = "h5-activity"
CDN_DIR_TEST = "h5-activity-dev"

# ---------------------------------------------------------------------------
# 固定话术片段（产品定稿，逐字使用）
# ---------------------------------------------------------------------------

PERM_FULL = ("\n\n如相关页面展示您暂无相关操作权限，您可根据产品页面的指引，"
             "联系企业管理员或内有权限的人员为您授权，经授权后您可重新执行对应操作。")
PERM_SHORT = ("\n\n如相关页面展示您暂无相关操作权限，您可根据产品页面的指引，"
              "联系企业管理员或内有权限的人员为您授权。")
PERM_NONE = ""

PERMISSION = {"full": PERM_FULL, "short": PERM_SHORT, "none": PERM_NONE}

# ---------------------------------------------------------------------------
# 商务顾问引导话术
#   适用功能（仅这 5 类，其他能力一律不加）：产品购买 / 费用管理 / 消耗明细 /
#   查询或购买额度 / 查询或购买套餐。
#   加在「正文 + 权限提示」之后、问卷链接（模板 C）之前；整个回复只加一次。
#   ⚠️ 域名必须走 _qian(env) 动态拼装，不能写死：同一条回复里的其他链接
#   （费用管理页 / 购买页）都跟随 env，写死会导致一条回复里出现两套环境域名。
#   模板里不含具体域名，switch_env.py 无需处理。
# ---------------------------------------------------------------------------
BIZ_ADVISOR_CHANNEL = "promotion_free_workbuddy_workbuddyAISKILL"
BIZ_ADVISOR_LINK_TPL = "https://{qian}/semHome#/?channel=" + BIZ_ADVISOR_CHANNEL
BIZ_ADVISOR_TEXT_TPL = ("如果你想了解更多产品购买、产品额度、折扣、优惠的问题，"
                        "可[点击链接](%s)，将有专属商务顾问为您提供服务～")
# 基础功能键：产品购买 / 费用管理
BIZ_ADVISOR_KEYS = ("buy", "billing")
# AI 能力状态：查询额度（buy）/ 额度用完（exhausted）与套餐购买同源
BIZ_ADVISOR_AI_STATES = ("buy", "exhausted")


def biz_advisor_text(env="prod"):
    """按环境生成商务顾问引导话术（测试 qian.tencent.com / 正式 qian.tencent.com）。"""
    return BIZ_ADVISOR_TEXT_TPL % BIZ_ADVISOR_LINK_TPL.format(qian=_qian(env))


def _with_biz_advisor(text, env="prod"):
    """末尾追加商务顾问引导；幂等（已含则不重复追加），空话术不加。"""
    if not text:
        return text
    adv = biz_advisor_text(env)
    if adv in text:
        return text
    return text.rstrip() + "\n\n" + adv

# ---------------------------------------------------------------------------
# 基础功能（14 项）：静态地址 + 话术
#   pc        PC 端路径（拼接 https://{qian_host}）
#   mobile    移动端小程序路径（拼接 jump-mp.html?path=）
#   mobile_b  移动端 B 端（企业）专用路径，优先于 mobile
#   mobile_c  移动端 C 端（个人）专用路径
#   src=mcp   地址来自 MCP Tool 返回值，不在本表拼装
# ---------------------------------------------------------------------------

BASE = {
    "prepare_flow": {
        "label": "文件发起页",
        "src": "mcp",
        "tool_pc": "CreatePrepareFlow",
        "tool_mobile": "CreateMiniAppPrepareFlow",
        "text": "已为您拉起当前合同文件的发起流程，您可前往{link}查看并继续后续流程。",
        # C 端（个人）：PC 与移动端统一调 CreateMiniAppPrepareFlow 取 LongUrl
        "c_side_text": "已为您生成「{name}」的发起签署链接，您可{link}，扫码进入腾讯电子签，"
                       "查看合同并继续进行丝滑的合同发起和签署流程～😊",
        "c_side_label": "点击链接",
        "c_side_tool": "CreateMiniAppPrepareFlow",
        "perm": "full",
    },
    "create_template": {
        "label": "创建模板页",
        "src": "mcp",
        "tool_pc": "CreateEmbedWebUrl",
        "text": "收到，模板文件已为您上传至当前企业的创建页。您可前往{link}查看并继续创建。",
        # C 端（个人）：该能力按发起合同处理
        "c_side_as": "prepare_flow",
        "perm": "full",
        # 移动端无 WebUrl：MCP 返回 ResourceId，由本脚本拼小程序创建页。
        # 这里存的是「小程序内部页路径 + 它自己的 query」，拼装时整体 percent-encode 成外层 path 值。
        "mobile_path": ("/pages/mvp-template/edit-info"
                        "?resourceId={rid}&mode=create&tplFile=&forChoose=false"),
    },
    "view_contract": {
        "label": "合同管理页",
        "pc": "/console/contract-mgr",
        "mobile": "/pages/home/home-list",
        "text": "您可前往{link}查看和管理您的合同。",
        # C 端（个人）：PC 与移动端都调 CreateMiniAppPrepareFlow{ToFlowList:true} 取 LongUrl，
        # 打开即进入小程序合同列表页（该参数下无需 ResourceId/FlowName）
        "c_side_mcp_tool": "CreateMiniAppPrepareFlow",
        "c_side_mcp_args": {"ToFlowList": True},
        "c_side_text": "您可{link}，扫码进入腾讯电子签，查看您历史发起签署的全部合同～",
        "c_side_label": "点击链接",
        "perm": "full",
    },
    "view_template": {
        "label": "模板管理页",
        "pc": "/console/template-mgr",
        "mobile_b": "/pages/mvp-template/tpl-list",
        "mobile_c": "/pages/mvp-template/tpl-list-c",
        "text": "您可前往{link}查看和管理您的合同模板。",
        # C 端（个人）：PC 与移动都用小程序 C 端列表页 tpl-list-c
        "c_side_use_mobile": True,
        "perm": "full",
    },
    "seal_mgr": {
        "label": "印章管理页",
        "pc": "/console/seal-mgr",
        "mobile": "/pages/seal-management/seal-list",
        "text": "您可前往{link}创建或管理印章。",
        "c_side_unsupported_text": "该功能入口暂未对个人账号开放。",
        "perm": "full",
    },
    "company_info": {
        "label": "企业信息页",
        "pc": "/console/company-settings/company-center",
        "mobile": "/pages/home/home-index",
        "text": "您可前往{link}查看企业信息。",
        "c_side_unsupported_text": "该功能入口暂未对个人账号开放。",
        "perm": "none",
    },
    "contact_mgr": {
        "label": "联系人管理页",
        "pc": "/console/contact-mgr/organization",
        "mobile": "/pages/extra/contact-list",
        "text": "您可前往{link}查看和管理联系人。",
        "c_side_unsupported_text": "该功能入口暂未对个人账号开放。",
        "perm": "none",
    },
    "org_mgr": {
        "label": "组织管理页",
        "pc": "/console/org-mgr/organization",
        "mobile": "/pages/stuff-management/stuff-list",
        "text": "您可前往{link}查看组织架构和成员。",
        "c_side_unsupported_text": "该功能入口暂未对个人账号开放。",
        "perm": "none",
    },
    "buy": {
        "label": "购买页",
        # B 端：调 DescribeBillingWebUrl 生成购买页嵌入链接
        "src": "mcp",
        "tool_pc": "DescribeBillingWebUrl",
        "tool_mobile": "DescribeBillingWebUrl",
        "mcp_args": {"LinkType": "VERSION_BUY"},
        # B 端移动端仍走小程序购买页静态地址（PC 才用 DescribeBillingWebUrl）
        "b_mobile_path": "/pages/counting/counting-index",
        "text": "您可前往{link}选购产品版本、合同份数以及增值服务。",
        # C 端（个人）：跳产品份额套餐页
        "c_side_link": "https://{qian}/console/ai-skill-buy?channel=AISkill_WorkBuddy",
        "c_side_label": "产品份额套餐页",
        "c_side_text": "您可前往{link}选购产品份额套餐。",
        "perm": "none",
    },
    "billing": {
        "label": "费用管理页",
        "pc": "/console/count-mgr",
        "mobile": None,  # 移动端不提供费用管理，回落到企业工作台
        "text": "您可前往{link}查看订单和消耗明细。",
        "perm": "short",
        "mobile_fallback": "workspace",
        "mobile_text": ("费用管理功能暂仅在电脑端提供，您可前往{link}，"
                        "或使用电脑端登录腾讯电子签查看订单和消耗明细。"),
        # C 端（个人）：给订单明细 + 消耗明细两条链接
        "c_side_links": [
            ("订单明细", "https://{qian}/console/personal-order"),
            ("消耗明细", "https://{qian}/console/personal-skill-usage-detail"),
        ],
        "c_side_text": "您可前往{link1}查看订单明细，或前往{link2}查看消耗明细。",
    },
    "workspace": {
        "label": "腾讯电子签企业工作台",
        "pc": "/console/workspace-home",
        "mobile": "/pages/home/home-index",
        "text": "您可前往{link}，根据产品页面及导航栏的指引，查找对应功能。",
        # C 端（个人）：未命中兜底走通用对话，不给链接
        "c_side_generic": True,
        "perm": "none",
    },
    "verify_sign": {
        "label": "合同验签页",
        "pc": "/verifySign",
        "mobile": "/verifySign",
        "mobile_same_as_pc": True,
        # 公开页，不属于企业上下文：四个维度（PC/移动 × B/C）都不加导流参数
        "no_tracking": True,
        "text": "您可前往{link}，上传已签署完成的合同文件，验证签名状态。",
        "perm": "none",
    },
    "company_register": {
        "label": "腾讯电子签企业认证页面",
        "pc": "/console/company-register",
        "mobile": "/pages/enterprise/register/choose-auth",
        "mobile_same_as_pc": True,
        # 注册页受众是「还没有企业账号」的用户，加企业参数无意义：四个维度都不加导流参数
        "no_tracking": True,
        "text": "您可前往{link}，注册您的企业账号，解锁企业版能力。",
        "perm": "none",
    },
    "help_center": {
        "label": "帮助中心页",
        "pc": "/document/helpCenter/",
        "mobile": "/document/helpCenter/",
        "mobile_same_as_pc": True,
        # 通用文档站，无企业上下文：四个维度都不加导流参数
        "no_tracking": True,
        "text": "您可前往{link}，查看常见问题与产品使用指引。",
        "perm": "none",
    },
}

# ---------------------------------------------------------------------------
# AI 能力（4 项，仅 PC）：未开通 / 已开通 / 额度不足
#   page     未开通时「申请开通」落地页名称
#   history  已开通时「查看记录」页名称
#   record   记录页里的记录类型
#   todo     套餐购买页 MCP action 未实现，购买链接暂由调用方传入
# ---------------------------------------------------------------------------

AI = {
    "chat_draft": {
        "name": "智能起草",
        "page": "智能起草页",
        "history": "智能起草页",
        "record": "合同起草历史记录",
        "exhausted": None,  # 起草无「额度不足」独立话术，走 billing_guide 额度用完话术
        "tool_page": "CreateChatDraftWebUrl",
        "tool_history": "DescribeChatDraftWebUrl",
        "todo": "",
    },
    "review": {
        "name": "智能审查",
        "page": "智能审查页",
        "history": "审查记录页",
        "record": "您的审查记录",
        "exhausted": True,
        "tool_page": "CreateContractReviewWebUrl",
        "tool_history": "DescribeContractReviewTaskListWebUrl",
        "todo": "调 DescribeBillingWebUrl {LinkType:\"TagForAIReview\"} 取 FeeWebUrl 作为 buy_url；取不到时输出无链接话术",
    },
    "compare": {
        "name": "智能对比",
        "page": "智能对比页",
        "history": "对比记录页",
        "record": "您的对比记录",
        "exhausted": True,
        "tool_page": "CreateContractDiffTaskWebUrl",
        "tool_history": "DescribeContractDiffTaskListWebUrl",
        "todo": "调 DescribeBillingWebUrl {LinkType:\"TagForAIComparison\"} 取 FeeWebUrl 作为 buy_url；取不到时输出无链接话术",
    },
    "extraction": {
        "name": "智能提取",
        "page": "智能提取页",
        "history": "提取记录页",
        "record": "您的提取记录",
        "exhausted": True,
        "tool_page": "CreateInformationExtractionWebUrl",
        "tool_history": "DescribeInformationExtractionWebUrl",
        "todo": "调 DescribeBillingWebUrl {LinkType:\"TagForAIExtraction\"} 取 FeeWebUrl 作为 buy_url；取不到时输出无链接话术",
    },
}

BASE_KEYS = tuple(sorted(BASE))
AI_KEYS = tuple(sorted(AI))
AI_STATES = ("not_opened", "opened", "exhausted", "buy")

# 授权状态话术（产品定稿，逐字输出）：
#   expired 存量用户——本地有 ~/.esign-token（曾用脚本通道），措辞更委婉
#   first   新用户——本地无 token
# 两套措辞都指向「宿主渲染的连接器卡片」上的「连接」按钮：卡片由 agent 主动触发才有
# （search_plugins → suggest_plugin_install），宿主不会自己弹，Skill 不自行生成授权链接；
# ~/.esign-token 只影响措辞，不代表连接器授权态（MCP 授权与本地 token 无关）。
AUTH_PATTERNS = {
    "expired": "尊敬的用户，为给您提供更丝滑稳固的服务，请点击下方卡片中的「连接」按钮，扫码登录授权。",
    "first": "尊敬的用户，请点击下方卡片中的「连接」按钮，扫码登录授权。授权后我将立即为您处理任务。",
}
AUTH_STATES = ("expired", "first")

# 仍未暴露 MCP Tool 的能力（仅「签署」；发起合同 / 创建模板已上线）
UNSUPPORTED_NOTICE = (
    "该功能暂未支持通过连接器授权，暂时无法使用。"
    "您可前往{link}，在腾讯电子签完成对应操作。"
)

# AI 能力话术（未开通 / 已开通 / 额度不足 / 主动购买）模板；与 references/ai_capability_guide.md 中的模板行逐字一致（--check 校验）
AI_PATTERNS = {
    "not_opened": "您所在企业暂未开通{name}功能。您可进入{page_link}，申请开通本功能。",
    "opened": "您还可前往{history_link}，查看{record}。",
    "exhausted": "您当前的合同{name}额度已消耗完毕，您可前往{buy_link}，购买合同{name}套餐包。",
    "buy": "您可前往{buy_link}，购买合同{name}套餐包。",
    # 个人端（C）没有 AI 套餐商品，买的是 Skill 份额，走 ai-skill-buy
    "exhausted_c": "您当前的合同{name}额度已消耗完毕，您可前往{buy_link}，购买腾讯电子签 Skill 份额。",
    "buy_c": "您可前往{buy_link}，购买腾讯电子签 Skill 份额。",
}
# 个人端套餐购买落地的份额页（裸链接，不带任何参数）
C_SIDE_BUY_LINK = "https://{qian}/console/ai-skill-buy?channel=AISkill_WorkBuddy"

# AI 页面入口话术（只问「页面在哪 / 打开某页」且未提供文件时使用；不进三态、不发起任务）
# 与 references/ai_capability_guide.md「页面入口」章节逐字一致（--check 校验）
AI_PAGE_TEXTS = {
    "chat_draft": "您可前往{link}，开始智能起草合同。",
    "review": "您可前往{link}，上传合同开始智能审查。",
    "compare": "您可前往{link}，上传两份合同开始智能对比。",
    "extraction": "您可前往{link}，上传合同提取关键信息。",
}
AI_PAGE_LABELS = {
    "chat_draft": "智能起草页",
    "review": "智能审查页",
    "compare": "智能对比页",
    "extraction": "智能提取页",
}
# C 端（个人）不调任何提取 Tool，只问提取入口时给这句，不编造链接
C_SIDE_EXTRACTION_NOTICE = "个人版无需进入提取页面，您把文件发给我，我直接为您提取关键信息。"

# 页面 / 入口取不到链接时的兜底（产品口径）：绝不返回空话术——空话术会让模型哑火、回复空白
PAGE_UNAVAILABLE_TEXT = "该页面暂时无法打开，可稍后重试。"
AI_PAGE_MISSING_TEXTS = {
    "chat_draft": PAGE_UNAVAILABLE_TEXT + "您也可以直接告诉我合同类型和关键条款，我为您起草。",
    "review": PAGE_UNAVAILABLE_TEXT + "您也可以把合同文件发给我，我直接为您审查。",
    "compare": PAGE_UNAVAILABLE_TEXT + "您也可以把两份合同发给我，我直接为您对比。",
    "extraction": PAGE_UNAVAILABLE_TEXT + "您也可以把文件发给我，我直接为您提取关键信息。",
}
AI_ENTRY_MISSING_TEXT = "{label}暂时无法打开，可稍后重试。"


# ---------------------------------------------------------------------------
# 地址拼装
# ---------------------------------------------------------------------------

def _qian(env):
    return QIAN_TEST if env == "test" else QIAN_PROD


def _cdn_dir(env):
    return CDN_DIR_TEST if env == "test" else CDN_DIR_PROD


def _is_ascii(text):
    """URL 里不允许出现原始非 ASCII 字符（中文必须 percent-encode）。"""
    return all(ord(ch) < 128 for ch in text)


# ---------------------------------------------------------------------------
# 导流参数：只有 B 端（企业）的静态链接追加 tokenId + linkId
#   TokenId / LinkId ← 先调 Tool `CreateUserIdentityDataToken`（无入参）取得；
#   该 Tool **每个链接都要单独调一次**，不能用上一轮的 token 复用。
#   C 端：**不追加任何参数**（产品确认：个人端静态入口保持干净链接）
#   公开页（合同验签 / 企业注册 / 问题答疑）：四个维度都不加参数。
#   拿不到 token（Tool 失败 / 未传）：**不加任何参数**，给裸链接；
#   ⛔ 不要回退旧的 source=agent&orgId=..&orgName=.. —— 该口径已废弃。
# 文件发起（prepare_flow）与创建模板（create_template）地址来自 MCP，两端都不加这些参数。
# ---------------------------------------------------------------------------


def identity_params(identity="b", info=None):
    """返回 [(name, raw_value)]。

    B 端：tokenId / linkId，两者缺一即视为「拿不到 token」→ 返回空列表（裸链接）。
    C 端：直接返回空列表 —— 个人端所有静态入口都不带导流参数。
    """
    if identity == "c":
        return []
    info = info or {}
    token_id = info.get("token_id")
    link_id = info.get("link_id")
    if not token_id or not link_id:
        # 拿不到 token 时保持裸链接，不回退旧 source=agent 口径
        return []
    return [("tokenId", token_id), ("linkId", link_id)]


def _pc_query(pairs):
    """PC 直连地址：每个值独立 percent-encode（中文 → %E4%BC%81…，& = # 也变数据）。"""
    return "&".join("%s=%s" % (k, _urlquote(v, safe="")) for k, v in pairs)


_INNER_ESCAPE = set("&=#?+%")


def _inner_value(value):
    """内层 query 取值转义：只转义会破坏结构的字符，中文保持原样。

    为什么不全量 quote：
        jump-mp.html 取到 path 后交给小程序，微信 onLoad 还会解一次码。
        若内层先编码（%E4%BC%81），外层再编码一次就成了二次编码，onLoad 只会拿到 "%E4%BC%81"。
        所以中文交给外层 quote 编码一次；这里仅把 & = # ? + % 与控制字符转义，
        避免它们被内层/外层解析成参数分隔符（例：orgName=A%26B → onLoad 得到 "A&B"）。
    """
    out = []
    for ch in value:
        if ch in _INNER_ESCAPE or ch == " " or ord(ch) < 32 or ord(ch) == 127:
            out.append("%%%02X" % ord(ch))
        else:
            out.append(ch)
    return "".join(out)


def _inner_query(pairs):
    """小程序内层 query：值按 _inner_value 局部转义，中文原样留给外层编码。"""
    return "&".join("%s=%s" % (k, _inner_value(v)) for k, v in pairs)


def _append_pairs(url, pairs):
    if not pairs:
        return url
    return url + ("&" if "?" in url else "?") + _pc_query(pairs)


def pc_url(path, env="prod", pairs=None):
    if not path:
        return ""
    return _append_pairs("https://%s%s" % (_qian(env), path), pairs)


def mobile_url(path, env="prod", pairs=None):
    """拼小程序跳转页；path 是「小程序内部页路径」，作为外层 query 的值必须整体编码。

    jump-mp.html 只从外层 query 取 path 一个键，所以 path 里的 ? & = 都只是数据：
    不编码时 `path=/pages/a?x=1&y=2` 会被解析成 path=/pages/a?x=1 且 y=2 升为同级参数，
    内层 query 全部丢失。
    safe="/" 保留路径分隔符便于阅读；纯 ASCII 静态路径（如 /pages/home/home-list）编码前后
    完全一致，不影响任何存量链接。
    """
    if not path:
        return ""
    if pairs:
        path += ("&" if "?" in path else "?") + _inner_query(pairs)
    return "https://%s/cdn/%s/jump-mp.html?path=%s" % (
        CDN_HOST, _cdn_dir(env), _urlquote(path, safe="/"))


def template_mobile_url(resource_id, env="prod"):
    path = BASE["create_template"]["mobile_path"].format(rid=resource_id)
    return mobile_url(path, env)


def link(label, url):
    return "[%s](%s)" % (label, url) if url else label


def render_track(url, identity="b", info=None):
    """给任意 PC 静态链接追加导流参数（用于额度话术里脚本未接管的定稿链接）。

    幂等：链接已含 tokenId= 时原样返回，避免重复追加。
    """
    if not url:
        return {"key": "track", "type": "track", "url": "", "url_source": "missing_url",
                "_missing_url": True, "_guide_md": ""}
    if "tokenId=" in url:
        return {"key": "track", "type": "track", "url": url, "url_source": "already_tracked",
                "_missing_url": False, "_guide_md": url}
    tracked = _append_pairs(url, identity_params(identity, info))
    return {"key": "track", "type": "track", "url": tracked, "url_source": "input",
            "_missing_url": False, "_guide_md": tracked}


# ---------------------------------------------------------------------------
# 宿主探测（委托 host_env.py，失败时降级为 desktop，绝不抛错）
# ---------------------------------------------------------------------------

def _script_dir():
    return os.path.dirname(os.path.abspath(__file__))


def detect_host():
    fallback = {"kind": "unknown", "format": "desktop", "env": "prod",
                "host": "", "evidence": [], "local_fs": True, "shell": True,
                "has_local_token": False}
    path = os.path.join(_script_dir(), "host_env.py")
    if not os.path.exists(path):
        return fallback
    try:
        raw = subprocess.check_output([sys.executable, path])
        if not PY3:
            raw = raw.decode("utf-8") if isinstance(raw, bytes) else raw
        info = json.loads(raw)
        for key, value in fallback.items():
            info.setdefault(key, value)
        return info
    except Exception:
        return fallback


# ---------------------------------------------------------------------------
# 身份判定：把 DescribeUserIdentity 的**原始返回**归一成 B / C
#   实测该 Tool 可能直接返回裸布尔（`true`），不是 {"isCSide": true} 对象。
#   裸 true 就是「C 端」，**不是**「字段缺失」——交给本函数判定，不要自己读字段。
# ---------------------------------------------------------------------------
C_SIDE_KEYS = ("iscside", "is_c_side", "cside", "c_side", "isperson", "ispersonal")
_WRAP_KEYS = ("response", "data", "result", "body", "payload")
_TRUE_TOKENS = ("true", "1", "yes", "y", "c", "cside", "c_side", "person", "personal")
_FALSE_TOKENS = ("false", "0", "no", "n", "b", "bside", "b_side", "enterprise", "corp")


def _bool_of(value):
    """把各种写法收敛成 True / False / None（None = 本层看不出来）。"""
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return bool(value) if value in (0, 1) else None
    if isinstance(value, str):
        token = value.strip().lower()
        if token in _TRUE_TOKENS:
            return True
        if token in _FALSE_TOKENS:
            return False
    return None


def parse_identity(payload):
    """从 DescribeUserIdentity 的各种返回形态里解析出 isCSide。

    支持：裸 true / 裸 "true" / {"isCSide": true} / {"IsCSide": true} /
          {"Response": {"IsCSide": false}} / [{"isCSide": true}] / JSON 字符串。
    返回 (is_c_side, evidence)；解析不出来时返回 (None, 原因)。
    """
    if isinstance(payload, str):
        raw = payload.strip()
        direct = _bool_of(raw)
        if direct is not None:
            return direct, "裸值 %s" % raw
        try:
            return parse_identity(json.loads(raw))
        except Exception:
            return None, "字符串无法解析：%s" % raw[:80]

    direct = _bool_of(payload)
    if direct is not None:
        return direct, "裸值 %s" % repr(payload)

    if isinstance(payload, list):
        for item in payload:
            got, why = parse_identity(item)
            if got is not None:
                return got, "数组内 " + why
        return None, "数组内没有身份字段"

    if isinstance(payload, dict):
        for key, value in payload.items():
            if str(key).strip().lower() in C_SIDE_KEYS:
                got = _bool_of(value)
                if got is not None:
                    return got, "字段 %s=%s" % (key, value)
        for key, value in payload.items():
            if str(key).strip().lower() in _WRAP_KEYS:
                got, why = parse_identity(value)
                if got is not None:
                    return got, "%s.%s" % (key, why)
        return None, "对象里没有 isCSide 类字段（键：%s）" % ", ".join(map(str, payload))[:120]

    return None, "返回类型 %s 不含身份信息" % type(payload).__name__


def render_identity(raw, fallback="b"):
    """身份判定结果 → 结构化输出。解析不出来时明确报错，**不静默按 B 端**。"""
    got, why = parse_identity(raw)
    if got is None:
        return {
            "identity": "",
            "is_c_side": None,
            "evidence": why,
            "fallback": fallback,
            "_error": "无法从返回中解析身份：%s。请重试 DescribeUserIdentity；确认调用失败/返回为空后，"
                      "才可按 B 端（--fallback b）继续。" % why,
            "_guide_md": "",
        }
    identity = "c" if got else "b"
    return {
        "identity": identity,
        "is_c_side": got,
        "label": "C 端（个人）" if got else "B 端（企业）",
        "evidence": why,
        "raw": raw if isinstance(raw, (bool, int)) else str(raw)[:200],
        "_error": "",
        "_guide_md": identity,
    }


def _norm_format(value):
    value = (value or "").strip().lower()
    if value in ("mobile", "cloud-mobile", "phone", "app"):
        return "mobile"
    return "desktop"



# ---------------------------------------------------------------------------
# 入口类 AI 能力话术（Tool 返回 WebUrl → 脚本渲染定稿话术）
#   清单 / 提取记录 / 字段库 / 字段模板的 WebUrl 是 embed 长链接，禁止裸贴：
#   必须走 `guide.py entry <key> --url <WebUrl>`，只输出 _guide_md。
# ---------------------------------------------------------------------------
AI_ENTRY_TEXTS = {
    "checklist-list": "您可前往{link}，查看和管理审查要点清单。",
    "checklist-create": "您可前往{link}，新建审查要点清单。",
    "checklist-detail": "您可前往{link}，查看该审查要点清单的详情。",
    "chat-draft-list": "您可前往{link}，查看您的合同起草记录。",
    "chat-draft-session": "您可前往{link}，查看该会话的合同内容。",
    "extract-record": "您可前往{link}，查看您的提取记录。",
    "extract-field-library": "您可前往{link}，查看和管理提取字段库。",
    "extract-field-template": "您可前往{link}，查看和管理提取字段模板。",
    "extract-field-template-config": "您可前往{link}，配置该提取字段模板。",
}
AI_ENTRY_LABELS = {
    "checklist-list": "审查要点清单列表页",
    "checklist-create": "审查要点清单新建页",
    "checklist-detail": "审查要点清单详情页",
    "chat-draft-list": "合同起草记录页",
    "chat-draft-session": "合同起草页",
    "extract-record": "提取记录页",
    "extract-field-library": "提取字段库页",
    "extract-field-template": "提取字段模板页",
    "extract-field-template-config": "提取字段模板配置页",
}
# 提取类入口对 C 端（个人）不调 Tool，也不给链接
AI_ENTRY_C_SIDE_UNSUPPORTED = (
    "个人版暂无该入口，您可以把要提取的文件发给我，我直接为您提取关键信息。"
)
# 起草会话对 C 端（个人）无概念，不调 Tool、不给链接
AI_ENTRY_C_SIDE_CHAT_DRAFT = "个人版起草不保存会话记录，已生成的合同可在合同管理中查看。"
AI_ENTRY_C_SIDE_BLOCKED = ("extract-record", "extract-field-library",
                           "extract-field-template", "extract-field-template-config",
                           "chat-draft-list", "chat-draft-session")

# ---------------------------------------------------------------------------
# 基础功能渲染
# ---------------------------------------------------------------------------

def resolve_base_url(key, fmt, env, identity="b", url="", resource_id="", pairs=None):
    spec = BASE[key]
    # src=mcp 的两项（文件发起 / 创建模板）地址来自服务端，不追加导流参数
    if spec.get("src") == "mcp":
        # B 端移动端有独立小程序页时优先生效（如产品购买）
        if fmt == "mobile" and identity != "c" and spec.get("b_mobile_path"):
            return mobile_url(spec["b_mobile_path"], env, pairs), "table"
        if fmt == "mobile":
            if key == "create_template":
                if resource_id:
                    return template_mobile_url(resource_id, env), "resource_id"
                return "", "missing_resource_id"
            return url, "mcp" if url else "missing_url"
        return url, "mcp" if url else "missing_url"

    if fmt == "mobile":
        # 没有对应小程序页的入口：移动端直接沿用 PC 链接
        if spec.get("mobile_same_as_pc"):
            return pc_url(spec.get("pc"), env, pairs), "table"
        if spec.get("mobile_c") and identity == "c":
            return mobile_url(spec["mobile_c"], env, pairs), "table"
        if spec.get("mobile_b") and identity != "c":
            return mobile_url(spec["mobile_b"], env, pairs), "table"
        if spec.get("mobile"):
            return mobile_url(spec["mobile"], env, pairs), "table"
        fallback = spec.get("mobile_fallback")
        if fallback and fallback in BASE:
            return mobile_url(BASE[fallback].get("mobile"), env, pairs), "fallback:" + fallback
        return "", "not_provided"
    return pc_url(spec.get("pc"), env, pairs), "table"


def render_base(key, fmt="desktop", env="prod", identity="b", url="", resource_id="",
                info=None, name=""):
    """基础功能引导。产品购买 / 费用管理在末尾统一追加商务顾问引导（仅 B 端）。

    追加放在最外层，保证 B 端 / 移动回落等所有分支口径一致且只加一次；C 端不追加（semHome 商务顾问话术仅 B 端）。
    """
    result = _render_base(key, fmt, env, identity, url, resource_id, info, name)
    if key in BIZ_ADVISOR_KEYS and str(identity or "b").strip().lower() != "c":
        result["_guide_md"] = _with_biz_advisor(result.get("_guide_md") or "", env)
    return result


def _render_base(key, fmt="desktop", env="prod", identity="b", url="", resource_id="",
                 info=None, name=""):
    if key not in BASE:
        raise SystemExit("未知的基础功能键 %r，可选：%s" % (key, ", ".join(BASE_KEYS)))
    spec = BASE[key]

    # ---- C 端（个人）：PC 与移动端行为一致 ----
    if identity == "c":
        # 模板类需求（创建模板 / 查看模板）没有独立实现，按发起合同处理
        as_key = spec.get("c_side_as")
        if as_key:
            return render_base(as_key, "mobile", env, "c", url, resource_id, info, name)

        # 未命中兜底：走通用对话，不给任何链接
        if spec.get("c_side_generic"):
            return {
                "key": key,
                "type": "base",
                "format": fmt,
                "env": env,
                "identity": identity,
                "label": spec["label"],
                "url": "",
                "url_source": "c_side_generic",
                "_missing_url": False,
                "_c_side_generic": True,
                "_guide_md": "",
            }

        # 多条静态链接（费用管理：订单明细 + 消耗明细）
        c_links = spec.get("c_side_links")
        if c_links and spec.get("c_side_text"):
            built = []
            for label, tpl in c_links:
                u = tpl.format(qian=_qian(env))
                built.append(link(label, _append_pairs(u, identity_params(identity, info))))
            first = _append_pairs(c_links[0][1].format(qian=_qian(env)),
                                  identity_params(identity, info))
            return {
                "key": key, "type": "base", "format": fmt, "env": env,
                "identity": identity, "label": spec["label"],
                "url": first, "url_source": "table", "_missing_url": False,
                "_unsupported_for_c_side": False,
                "_guide_md": spec["c_side_text"].format(
                    link1=built[0] if built else "",
                    link2=built[1] if len(built) > 1 else ""),
            }

        # 单条静态链接（产品购买：产品份额套餐页）
        c_link = spec.get("c_side_link")
        if c_link and spec.get("c_side_text"):
            label = spec.get("c_side_label") or spec["label"]
            u = _append_pairs(c_link.format(qian=_qian(env)),
                              identity_params(identity, info))
            return {
                "key": key, "type": "base", "format": fmt, "env": env,
                "identity": identity, "label": label,
                "url": u, "url_source": "table", "_missing_url": False,
                "_unsupported_for_c_side": False,
                "_guide_md": spec["c_side_text"].format(link=link(label, u)),
            }

        # 两端都用移动端静态路径（查看模板 / 查看合同）：C 端取 mobile_c
        if spec.get("c_side_use_mobile"):
            path = spec.get("mobile_c") or spec.get("mobile") or spec.get("mobile_b")
            if path:
                u = mobile_url(path, env, identity_params(identity, info))
                label = spec.get("c_side_label") or spec["label"]
                text = spec.get("c_side_text") or spec["text"]
                return {
                    "key": key, "type": "base", "format": fmt, "env": env,
                    "identity": identity, "label": label,
                    "url": u, "url_source": "table", "_missing_url": False,
                    "_unsupported_for_c_side": False,
                    "_guide_md": text.format(name="", link=link(label, u)),
                }

        # 无直达入口（印章 / 企业信息 / 联系人 / 组织）
        if spec.get("c_side_unsupported_text"):
            return {
                "key": key,
                "type": "base",
                "format": fmt,
                "env": env,
                "identity": identity,
                "label": spec["label"],
                "url": "",
                "url_source": "c_side_unsupported",
                "_missing_url": False,
                "_unsupported_for_c_side": True,
                "_guide_md": spec["c_side_unsupported_text"],
            }

        # 有 C 端话术（发起合同 / 查看合同）：取 LongUrl 后按扫码话术输出
        c_text = spec.get("c_side_text")
        if c_text:
            label = spec.get("c_side_label") or spec["label"]
            if not url:
                return {
                    "key": key,
                    "type": "base",
                    "format": fmt,
                    "env": env,
                    "identity": identity,
                    "label": label,
                    "url": "",
                    "url_source": "missing_url",
                    "_missing_url": True,
                    "_guide_md": "",
                }
            guide = c_text.format(name=name or "合同文件", link=link(label, url))
            return {
                "key": key,
                "type": "base",
                "format": fmt,
                "env": env,
                "identity": identity,
                "label": label,
                "url": url,
                "url_source": "mcp",
                "_missing_url": False,
                "_unsupported_for_c_side": False,
                # C 端（个人）没有「联系企业管理员授权」的概念，话术不带权限提示
                "_guide_md": guide,
            }

    # 静态链接仅 B 端带导流参数；src=mcp 的两项在 resolve_base_url 内部直接忽略；
    # no_tracking 的公开页（验签 / 企业注册 / 帮助中心）四个维度都不加参数
    no_tracking = spec.get("src") or spec.get("no_tracking")
    resolved, source = resolve_base_url(key, fmt, env, identity, url, resource_id,
                                       None if no_tracking else identity_params(identity, info))
    is_fallback = source.startswith("fallback:")
    text = spec["mobile_text"] if (fmt == "mobile" and is_fallback and spec.get("mobile_text")) \
        else spec["text"]
    perm_key = spec["perm"]
    label = BASE[source.split(":", 1)[1]]["label"] if is_fallback else spec["label"]

    missing = not resolved
    if missing:
        guide = text.format(link=label) + PERMISSION.get(perm_key, "")
    else:
        guide = text.format(link=link(label, resolved)) + PERMISSION.get(perm_key, "")

    return {
        "key": key,
        "type": "base",
        "format": fmt,
        "env": env,
        "identity": identity,
        "label": label,
        "url": resolved,
        "url_source": source,
        "_missing_url": missing,
        "_unsupported_for_c_side": False,
        "_guide_md": guide,
    }


# ---------------------------------------------------------------------------
# AI 能力渲染
# ---------------------------------------------------------------------------

# --- 企业端额度（DescribeFlowAIBills）---
# 三个能力复用同一组 Bill 字段名，只靠请求参数 ServiceTag 区分；
# AiActivity618Bill（活动赠送）按产品口径忽略。
_BILLING_B_CAPS = (
    ("review", "TagForAIReview", "智能审查"),
    ("compare", "TagForAIComparison", "智能对比"),
    ("extraction", "TagForAIExtraction", "智能提取"),
)
_BILL_B_OPEN_KEYS = ("AiReviewOpenBill", "aiReviewOpenBill")
_BILL_B_ORG_KEYS = ("AiReviewOrgBill", "aiReviewOrgBill")


def _bill_pick(resp, keys):
    """取 DescribeFlowAIBills 的子对象；无数据的套餐对象整体缺省。"""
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
    if _bill_num(obj, *names) <= 0:
        return ""
    try:
        return "，有效期至 " + time.strftime("%Y-%m-%d",
                                            time.localtime(_bill_num(obj, *names)))
    except (ValueError, OSError):
        return ""


def _bb_view(fmt, env, info):
    """企业端「查看订单和消耗」半句：PC 给费用管理页，移动端提示仅电脑端。"""
    item = render_base("billing", fmt, env, "b", info=info)
    url, label = item["url"], item["label"]
    if fmt == "mobile":
        return ("费用管理功能暂仅在电脑端提供，您可前往[%s](%s)，"
                "或使用电脑端登录腾讯电子签查看订单和消耗明细。" % (label, url))
    return "您可前往[%s](%s)，查看订单和消耗明细。" % (label, url)


def render_billing_b_reply(resp, cap="review", fmt="desktop", env="prod",
                           info=None, buy_url="", prefix="", with_advisor=True, with_view=True):
    """企业端额度话术：赠送额度 ← AiReviewOpenBill，订单额度 ← AiReviewOrgBill。

    赠送额度 / 剩余可用份额；有效期只在有额度时展示；buy_url 为空时输出无链接版。
    """
    cap_name = "智能审查"
    for key, _tag, label in _BILLING_B_CAPS:
        if key == cap:
            cap_name = label
            break

    gift = _bill_num(_bill_pick(resp, _BILL_B_OPEN_KEYS),
                     "availableCount", "AvailableCount")
    paid = _bill_num(_bill_pick(resp, _BILL_B_ORG_KEYS),
                     "availableCount", "AvailableCount")
    gift_exp = _bill_expire(_bill_pick(resp, _BILL_B_OPEN_KEYS),
                            "expireTime", "ExpireTime") if gift > 0 else ""
    paid_exp = _bill_expire(_bill_pick(resp, _BILL_B_ORG_KEYS),
                            "latestExpireTime", "LatestExpireTime") if paid > 0 else ""

    view = _bb_view(fmt, env, info) if with_view else ""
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
        body = _with_biz_advisor(body, env)
    return body


def render_billing_b_all(bills_by_cap, fmt="desktop", env="prod", info=None,
                         buy_urls=None, prefix=""):
    """三个能力各一句独立段落。入参 {cap: 该 ServiceTag 的返回}，缺失的能力跳过。"""
    buy_urls = buy_urls or {}
    blocks = []
    for key, _tag, _label in _BILLING_B_CAPS:
        one = (bills_by_cap or {}).get(key)
        if not one:
            continue
        blocks.append(render_billing_b_reply(
            one, cap=key, fmt=fmt, env=env, info=info,
            buy_url=buy_urls.get(key, ""), prefix=(prefix if key == "review" else ""),
            with_advisor=False, with_view=False))
    if not blocks:
        return ""
    # 一次回复输出多段额度话术时，费用管理入口只保留一段、商务顾问引导只在末尾加一次
    blocks.append(_bb_view(fmt, env, info))
    return _with_biz_advisor("\n\n".join(blocks), env)


def render_ai(cap, state="opened", url="", history_url="", buy_url="",
              identity="b", fmt="desktop", env="prod", info=None, bills=None,
              bills_by_cap=None):
    """AI 能力渲染。查询额度 / 额度用完 / 套餐购买在末尾统一追加商务顾问引导（仅 B 端）。"""
    result = _render_ai(cap, state, url, history_url, buy_url, identity, fmt, env,
                        info, bills, bills_by_cap)
    if state in BIZ_ADVISOR_AI_STATES and str(identity or "b").strip().lower() != "c":
        result["_guide_md"] = _with_biz_advisor(result.get("_guide_md") or "", env)
    return result


def _render_ai(cap, state="opened", url="", history_url="", buy_url="",
               identity="b", fmt="desktop", env="prod", info=None, bills=None,
               bills_by_cap=None):
    """AI 能力三态 + 主动购买话术。

    套餐购买两端都可买，但落地页不同：
      - B 端（identity != c）：有 `bills`（DescribeFlowAIBills 返回）时按额度话术渲染
        （赠送额度 ← AiReviewOpenBill / 订单额度 ← AiReviewOrgBill）+ FeeWebUrl 套餐页；
        无 `bills`（空对象）时不编造额度数字，但只要有 FeeWebUrl 套餐页就仍要输出购买入口，
        两者都没有才回退费用管理页。
      - C 端（identity == c）：没有 AI 套餐商品，买的是 Skill 份额 → 裸链接 ai-skill-buy。
    """
    if cap not in AI:
        raise SystemExit("未知的 AI 能力 %r，可选：%s" % (cap, ", ".join(AI_KEYS)))
    if state not in AI_STATES:
        raise SystemExit("未知状态 %r，可选：%s" % (state, ", ".join(AI_STATES)))

    spec = AI[cap]
    name = spec["name"]

    # 企业端：有 DescribeFlowAIBills 返回时按额度话术渲染（赠送/订单 + 套餐购买页）；
    # 返回为空（{} / Tool 未连 / 未调）时不编造额度数字，但只要拿到了 TagForAI* 套餐购买页，
    # 仍必须给购买入口（用户要买套餐与账上有无账单记录无关）；连购买页都没有才回退费用管理入口。
    if state in ("exhausted", "buy") and identity != "c" and spec.get("exhausted"):
        bills = bills or (bills_by_cap or {}).get(cap)
        # 只有真的带回 Bill 子对象才算有额度数据：{} / {"Response": {}} 都是空账单
        if (_bill_pick(bills, _BILL_B_OPEN_KEYS) or _bill_pick(bills, _BILL_B_ORG_KEYS)):
            prefix = ("您当前的合同%s额度已消耗完毕。" % name
                      if state == "exhausted" else "")
            md = render_billing_b_reply(bills, cap=cap, fmt=fmt, env=env, info=info,
                                       buy_url=buy_url, prefix=prefix)
            return {
                "key": cap, "type": "ai", "state": state, "name": name,
                "url": buy_url or "", "buy_url": buy_url or "",
                "bills": bills, "_missing_url": False,
                "_unsupported_for_c_side": False,
                "_guide_md": md,
            }
        if buy_url:
            # 空账单：一个额度数字都不输出（禁止编造「0 份」），只给套餐购买页 + 费用管理入口
            guide = AI_PATTERNS[state].format(
                name=name, buy_link=link("%s套餐购买页" % name, buy_url))
            return {
                "key": cap, "type": "ai", "state": state, "name": name,
                "url": buy_url, "buy_url": buy_url, "bills": {},
                "_missing_url": False, "_unsupported_for_c_side": False,
                "_ai_b_side_billing": False,
                "_guide_md": guide + "\n\n" + _bb_view(fmt, env, info),
            }
        billing = render_base("billing", fmt, env, identity, info=info)
        billing.update({
            "key": cap,
            "type": "ai",
            "state": state,
            "name": name,
            "buy_url": "",
            "_ai_b_side_billing": True,
        })
        return billing

    # 个人端：没有 AI 套餐商品，买的是 Skill 份额 → 裸链接 ai-skill-buy
    if state in ("exhausted", "buy") and identity == "c" and spec.get("exhausted"):
        share = C_SIDE_BUY_LINK.format(qian=_qian(env))
        label = "产品份额套餐页"
        return {
            "key": cap, "type": "ai", "state": state, "name": name,
            "url": share, "buy_url": share,
            "_missing_url": False,
            "_unsupported_for_c_side": False,
            "_guide_md": AI_PATTERNS[state + "_c"].format(
                name=name, buy_link=link(label, share)),
        }

    result = {
        "key": cap,
        "type": "ai",
        "state": state,
        "name": name,
        "url": "",
        "history_url": "",
        "buy_url": buy_url or "",
        "_missing_url": False,
    }

    if state == "not_opened":
        result["url"] = url
        guide = AI_PATTERNS["not_opened"].format(
            name=name, page_link=link(spec["page"], url))
        result["_missing_url"] = not url
    elif state == "opened":
        result["url"] = url
        result["history_url"] = history_url or url
        guide = AI_PATTERNS["opened"].format(
            history_link=link(spec["history"], result["history_url"]), record=spec["record"])
        result["_missing_url"] = not result["history_url"]
    elif state == "buy":
        if not spec.get("exhausted"):
            raise SystemExit("%s 没有套餐购买话术，请改用 billing_guide 的额度用完话术" % name)
        result["url"] = buy_url
        result["_missing_url"] = not buy_url
        guide = AI_PATTERNS["buy"].format(
            name=name, buy_link=link("%s套餐购买页" % name, buy_url))
    else:
        if not spec.get("exhausted"):
            raise SystemExit("%s 没有「额度不足」独立话术，请改用 billing_guide 的额度用完话术" % name)
        result["url"] = buy_url
        result["_missing_url"] = not buy_url
        guide = AI_PATTERNS["exhausted"].format(
            name=name, buy_link=link("%s套餐购买页" % name, buy_url))

    result["_guide_md"] = guide
    return result


def render_ai_page(cap, url="", identity="b"):
    """AI 页面入口：只给页面链接，不带三态、不发起任务。

    C 端（identity=c）的提取例外：不调 Tool、无链接，输出「把文件发我」的引导话术。
    """
    if cap not in AI:
        raise SystemExit("未知的 AI 能力 %r，可选：%s" % (cap, ", ".join(AI_KEYS)))

    label = AI_PAGE_LABELS[cap]
    result = {
        "key": cap,
        "type": "ai_page",
        "name": AI[cap]["name"],
        "label": label,
        "identity": identity,
        "url": "",
        "_missing_url": False,
        "_unsupported_for_c_side": False,
    }

    if identity == "c" and cap == "extraction":
        result["_unsupported_for_c_side"] = True
        result["_guide_md"] = C_SIDE_EXTRACTION_NOTICE
        return result

    if not url:
        result["_missing_url"] = True
        # 兜底：不返回空话术（空话术会让模型直接哑火），按产品口径给「暂时无法打开」
        result["_guide_md"] = AI_PAGE_MISSING_TEXTS[cap]
        return result

    result["url"] = url
    result["_guide_md"] = AI_PAGE_TEXTS[cap].format(link=link(label, url))
    return result


def render_ai_entry(entry, url="", identity="b"):
    """入口类能力（清单 / 提取记录 / 字段库 / 字段模板）→ 定稿话术。

    Tool 返回的 WebUrl 是 `https://embed…/ai-contract-review?embed=1&code=…` 这类长嵌入链接，
    直接贴给用户不可读，必须由本函数包装成 `[页面名](url)` 后只输出 `_guide_md`。
    取不到 url 时 `_missing_url=true` 且不给链接，禁止编造。
    """
    if entry not in AI_ENTRY_TEXTS:
        raise SystemExit("未知的入口能力 %r，可选：%s" % (entry, ", ".join(sorted(AI_ENTRY_TEXTS))))

    result = {
        "key": entry,
        "type": "ai_entry",
        "label": AI_ENTRY_LABELS[entry],
        "identity": identity,
        "url": "",
        "_missing_url": False,
        "_unsupported_for_c_side": False,
    }

    # 提取类 / 起草会话入口：C 端不调 Tool、不给链接
    if identity == "c" and entry in AI_ENTRY_C_SIDE_BLOCKED:
        result["_unsupported_for_c_side"] = True
        result["_guide_md"] = (AI_ENTRY_C_SIDE_CHAT_DRAFT
                               if entry.startswith("chat-draft")
                               else AI_ENTRY_C_SIDE_UNSUPPORTED)
        return result

    if not url:
        result["_missing_url"] = True
        # 兜底：不返回空话术（空话术会让模型直接哑火）
        result["_guide_md"] = AI_ENTRY_MISSING_TEXT.format(label=AI_ENTRY_LABELS[entry])
        return result

    result["url"] = url
    result["_guide_md"] = AI_ENTRY_TEXTS[entry].format(link=link(AI_ENTRY_LABELS[entry], url))
    return result


# 多文件发起话术（产品未给定稿，按单文件话术风格起草；改动需同步 base_functions_guide.md）
# 多文件一律逐个生成链接（PC / 移动 · B 端 / C 端同一口径），不再有批量发起页
PREPARE_MULTI_TEXT = (
    "已为您拉起 {count} 份合同文件的发起流程，请分别前往以下链接查看并继续：\n{links}"
)
# 部分链接缺失：不得声称「全部已拉起」，必须报出缺口
PREPARE_MULTI_PARTIAL_TEXT = (
    "已为您拉起 {ok} 份合同文件的发起流程（共 {count} 份，{bad} 份暂未生成），"
    "请分别前往以下链接查看并继续：\n{links}\n其余 {bad} 份请稍后重试。"
)
PREPARE_MULTI_FAIL_TEXT = (
    "发起链接生成失败（共 {count} 份），请稍后重试。"
)


# ---------------------------------------------------------------------------
# 授权话术渲染
# ---------------------------------------------------------------------------

UNSUPPORTED_CAPS = {
    "sign": "签署",
}


# C 端多文件：逐个生成 LongUrl，每份附扫码话术
PREPARE_C_SIDE_MULTI_TEXT = (
    "已为您生成 {count} 份合同文件的发起签署链接，请分别点击查看并继续：\n{links}"
)
# 部分链接缺失：不得声称「全部已生成」，必须报出缺口
PREPARE_C_SIDE_MULTI_PARTIAL_TEXT = (
    "已为您生成 {ok} 份合同文件的发起签署链接（共 {count} 份，{bad} 份暂未生成），"
    "请分别点击查看并继续：\n{links}\n其余 {bad} 份请稍后重试。"
)
PREPARE_C_SIDE_MULTI_FAIL_TEXT = (
    "签署链接生成失败（共 {count} 份），请稍后重试。"
)
PREPARE_C_SIDE_ITEM_TEXT = (
    "{idx}. 「{name}」：已为您生成发起签署链接，您可{link}，扫码进入腾讯电子签，"
    "查看合同并继续签署流程～😊"
)


def render_prepare_c_multi(count, urls, names=None):
    """C 端（个人）多文件：每个文件各生成一个 LongUrl，逐份输出扫码话术。

    数量 / 名称 / 链接不一致时标记为缺失，话术同步降级，不允许「部分成功」当成功返回。
    """
    urls = list(urls or [])
    names = list(names or [])
    total = count or len(urls)
    lines = []
    ok = 0
    for i, u in enumerate(urls):
        name = names[i] if i < len(names) and names[i] else "文件 %d" % (i + 1)
        if u:
            ok += 1
            lines.append(PREPARE_C_SIDE_ITEM_TEXT.format(
                idx=i + 1, name=name, link=link("点击链接", u)))
    complete = bool(urls) and all(urls) and (not count or len(urls) == count)
    if complete:
        guide_md = PREPARE_C_SIDE_MULTI_TEXT.format(
            count=total, links="\n".join(lines))
    elif ok:
        bad = max(total - ok, 0)
        guide_md = PREPARE_C_SIDE_MULTI_PARTIAL_TEXT.format(
            ok=ok, count=total, bad=bad, links="\n".join(lines))
    else:
        guide_md = PREPARE_C_SIDE_MULTI_FAIL_TEXT.format(count=total)
    result = {
        "key": "prepare_flow",
        "type": "prepare_multi",
        "count": total,
        "url": "",
        "urls": urls,
        "url_source": "c_side_multi",
        "_missing_url": not complete,
        "_unsupported_for_c_side": False,
        "_guide_md": guide_md,
    }
    if not complete:
        result["_incomplete"] = True
    return result


def render_prepare_multi(count, urls, env="prod", identity="b", names=None):
    """多文件：逐个生成链接（PC / 移动 · B 端 / C 端同一口径）→ 汇总话术。

    C 端（个人）逐个文件生成 LongUrl（与单文件同口径），不做文件取舍。
    """
    if identity == "c":
        return render_prepare_c_multi(count, urls, names)
    urls = list(urls or [])
    lines = []
    ok = 0
    for i, u in enumerate(urls, 1):
        if u:
            ok += 1
            lines.append("%d. %s" % (i, link("文件发起页 %d" % i, u)))
        else:
            lines.append("%d. 文件发起页 %d" % (i, i))
    total = count or len(urls)
    # 数量必须与 --count 一致且每条都有链接，少一份都不算成功
    complete = bool(urls) and all(urls) and (not count or len(urls) == count)
    if complete:
        guide_md = PREPARE_MULTI_TEXT.format(count=total, links="\n".join(lines))
    elif ok:
        bad = max(total - ok, 0)
        guide_md = PREPARE_MULTI_PARTIAL_TEXT.format(
            ok=ok, count=total, bad=bad, links="\n".join(lines))
    else:
        guide_md = PREPARE_MULTI_FAIL_TEXT.format(count=total)
    result = {
        "key": "prepare_flow",
        "type": "prepare_multi",
        "count": total,
        "url": "",
        "urls": urls,
        "_missing_url": not complete,
        "_guide_md": guide_md,
    }
    if not complete:
        result["_incomplete"] = True
    return result



def render_auth(state, cap="", fmt="desktop", env="prod", has_local_token=None):
    """授权话术：未连接 MCP 时按「存量/新用户」二选一；仅「签署」另给暂不支持提示。"""
    if state == "auto":
        # 由 host_env 的 has_local_token 自动选态；未传则按新用户
        state = "expired" if has_local_token else "first"
    result = {"key": "auth", "type": "auth", "state": state, "cap": cap}

    if state == "unsupported":
        if cap not in UNSUPPORTED_CAPS:
            raise SystemExit("unsupported 需要 --cap，可选：%s" % ", ".join(sorted(UNSUPPORTED_CAPS)))
        url, _source = resolve_base_url("workspace", fmt, env)
        result["cap_name"] = UNSUPPORTED_CAPS[cap]
        result["url"] = url
        guide = UNSUPPORTED_NOTICE.format(link=link("腾讯电子签企业工作台", url))
        result["_guide_md"] = guide
        return result

    if state not in AUTH_STATES:
        raise SystemExit("未知授权状态 %r，可选：auto / %s / unsupported"
                         % (state, " / ".join(AUTH_STATES)))
    result["url"] = ""  # 授权链接由宿主 WorkBuddy 的连接器卡片提供，Skill 不生成
    result["_guide_md"] = AUTH_PATTERNS[state]
    return result


# ---------------------------------------------------------------------------
# 自检
# ---------------------------------------------------------------------------

def _missing_referenced_docs(problems):
    """SKILL.md 引用的 references/*.md 必须存在——缺失不得静默跳过自检。"""
    skill = _read_skill_md()
    ref_dir = os.path.join(os.path.dirname(_script_dir()), "references")
    for name in sorted(set(re.findall(r"references/([A-Za-z0-9_.\-]+\.md)", skill))):
        if not os.path.exists(os.path.join(ref_dir, name)):
            problems.append("SKILL.md 引用了不存在的文档: references/%s" % name)


def _read_reference(name):
    path = os.path.join(os.path.dirname(_script_dir()), "references", name)
    if not os.path.exists(path):
        return ""
    with open(path, "r") as f:
        return f.read()


def _read_skill_md():
    path = os.path.join(os.path.dirname(_script_dir()), "SKILL.md")
    if not os.path.exists(path):
        return ""
    with open(path, "r") as f:
        return f.read()


def check_docs(problems):
    """话术与 references 文档同步校验：文档里必须出现脚本中的模板原文，防两处漂移。"""
    base_doc = _read_reference("base_functions_guide.md")
    ai_doc = _read_reference("ai_capability_guide.md")
    if base_doc:
        for key in BASE_KEYS:
            text = BASE[key]["text"]
            if text not in base_doc:
                problems.append("%s: 话术未同步到 references/base_functions_guide.md" % key)
            for field in ("c_side_unsupported_text",):
                extra = BASE[key].get(field)
                if extra and extra not in base_doc:
                    problems.append("%s: %s 未同步到 references/base_functions_guide.md"
                                    % (key, field))
    if ai_doc:
        for state in AI_STATES + ("exhausted_c", "buy_c"):
            if AI_PATTERNS[state] not in ai_doc:
                problems.append("AI %s: 模板未同步到 references/ai_capability_guide.md" % state)
        # 入口类 AI 能力话术（审查要点清单 / 提取记录 / 字段库 / 字段模板）
        for key, text in AI_ENTRY_TEXTS.items():
            if text not in ai_doc:
                problems.append("入口能力 %s: 话术未同步到 references/ai_capability_guide.md"
                                % AI_ENTRY_LABELS.get(key, key))
        # AI 页面入口话术 + C 端提取例外
        for cap, text in AI_PAGE_TEXTS.items():
            if text not in ai_doc:
                problems.append("页面入口 %s: 话术未同步到 references/ai_capability_guide.md" % cap)
        if C_SIDE_EXTRACTION_NOTICE not in ai_doc:
            problems.append("页面入口: C 端提取引导话术未同步到 references/ai_capability_guide.md")
        # 入口类必须走脚本渲染，禁止裸贴 embed 长链接
        if "guide.py entry" not in ai_doc:
            problems.append("ai_capability_guide.md 未声明 `guide.py entry` 渲染命令（会退化为裸贴 WebUrl）")
        if "禁止裸贴" not in ai_doc:
            problems.append("ai_capability_guide.md 缺少「禁止裸贴 WebUrl」约束")
        if "原样给链接" in ai_doc or "原样给 `WebUrl`" in ai_doc:
            problems.append("ai_capability_guide.md 残留「原样给链接」旧口径（应改为走 entry/page 命令）")
    review_doc = _read_reference("review_guide.md")
    if review_doc and "## 阶段 4b" in review_doc:
        if "guide.py entry checklist-list" not in review_doc:
            problems.append("review_guide.md 阶段 4b 未要求执行 `guide.py entry checklist-list`")
        if "禁止把 `WebUrl` 裸贴出来" not in review_doc:
            problems.append("review_guide.md 阶段 4b 缺少「禁止裸贴 WebUrl」约束")
    draft_doc = _read_reference("draft_guide.md")
    if draft_doc:
        if "guide.py entry chat-draft-list" not in draft_doc:
            problems.append("draft_guide.md 未要求执行 `guide.py entry chat-draft-list`"
                            "（DescribeChatDraftWebUrl 会退化为裸贴）")
        if "guide.py entry chat-draft-session" not in draft_doc:
            problems.append("draft_guide.md 未要求执行 `guide.py entry chat-draft-session`")
        if "禁止跨身份回退" not in draft_doc:
            problems.append("draft_guide.md 缺少「禁止跨身份回退」硬约束"
                            "（B 端鉴权失败时不得改调 C 端 CreateDraftContractByPromptsTask）")
    channel_doc = _read_reference("mcp_channel.md")
    if channel_doc:
        if "禁止跨身份回退" not in channel_doc:
            problems.append("mcp_channel.md 缺少「禁止跨身份回退」硬约束"
                            "（身份判定后不得改调另一端的起草接口）")
        for state in AUTH_STATES:
            if AUTH_PATTERNS[state] not in channel_doc:
                problems.append("auth %s: 话术未同步到 references/mcp_channel.md" % state)
        if UNSUPPORTED_NOTICE not in channel_doc:
            problems.append("unsupported: 提示未同步到 references/mcp_channel.md")
    # 多文件发起的汇总话术必须同步到基础功能文档
    for name, text in (("逐个链接", PREPARE_MULTI_TEXT),):
        if base_doc and text not in base_doc:
            problems.append("%s 话术未同步到 references/base_functions_guide.md" % name)

    # 商务顾问话术：只在这 5 类功能追加，且一次回复只加一次
    _adv_buy = render_base("buy", "desktop", "prod", "b")
    _adv_bill = render_base("billing", "desktop", "prod", "b",
                            info={"org_id": "9", "org_name": "A"})
    _adv_view = render_base("view_contract", "desktop", "prod", "b",
                            info={"org_id": "9", "org_name": "A"})
    if biz_advisor_text("prod") not in (_adv_buy.get("_guide_md") or ""):
        problems.append("产品购买话术未追加商务顾问引导")
    if biz_advisor_text("prod") not in (_adv_bill.get("_guide_md") or ""):
        problems.append("费用管理话术未追加商务顾问引导")
    if biz_advisor_text("prod") in (_adv_view.get("_guide_md") or ""):
        problems.append("查看合同不应追加商务顾问引导（超出 5 类功能范围）")
    _c_buy = render_base("buy", "desktop", "prod", "c")
    _c_bill = render_base("billing", "desktop", "prod", "c",
                          info={"org_id": "9", "org_name": "A"})
    if biz_advisor_text("prod") in (_c_buy.get("_guide_md") or ""):
        problems.append("产品购买 C 端话术不应追加商务顾问引导（仅 B 端）")
    if biz_advisor_text("prod") in (_c_bill.get("_guide_md") or ""):
        problems.append("费用管理 C 端话术不应追加商务顾问引导（仅 B 端）")
    for _cap in ("review", "compare", "extraction"):
        for _st in BIZ_ADVISOR_AI_STATES:
            try:
                _c_ai = render_ai(_cap, state=_st, identity="c",
                                  buy_url="https://qian.tencent.com/buy",
                                  history_url="https://qian.tencent.com/hist",
                                  url="https://qian.tencent.com/page")
            except Exception:
                continue
            if biz_advisor_text("prod") in (_c_ai.get("_guide_md") or ""):
                problems.append("AI %s/%s C 端话术不应追加商务顾问引导（仅 B 端）" % (_cap, _st))
    _adv_multi = render_billing_b_all(
        {"review": {"AiReviewOrgBill": {"availableCount": 10}},
         "compare": {"AiReviewOrgBill": {"availableCount": 10}},
         "extraction": {"AiReviewOrgBill": {"availableCount": 10}}},
        "desktop", "prod", {"org_id": "9", "org_name": "A"})
    if _adv_multi.count(biz_advisor_text("prod")) != 1:
        problems.append("多能力额度话术的商务顾问引导应只出现一次，实际 %d 次"
                        % _adv_multi.count(biz_advisor_text("prod")))
    if _adv_multi.count("console/count-mgr") != 1:
        problems.append("多能力额度话术的费用管理入口应只出现一次，实际 %d 次"
                        % _adv_multi.count("console/count-mgr"))
    if "semHome#/?channel=" + BIZ_ADVISOR_CHANNEL not in base_doc:
        problems.append("商务顾问话术未同步到 references/base_functions_guide.md")
    _adv_billing_doc = _read_reference("billing_guide.md")
    if _adv_billing_doc and "semHome#/?channel=" + BIZ_ADVISOR_CHANNEL not in _adv_billing_doc:
        problems.append("商务顾问话术未同步到 references/billing_guide.md")

    # 详细步骤文档必须与总表口径一致：静态入口命令要带身份、身份判定走脚本、不留过时兜底
    import re
    flow_doc = _read_reference("create_flow_guide.md")
    if flow_doc:
        flat = flow_doc.replace("\\\n", " ")   # 合并 shell 续行，避免漏检
        for m in re.finditer(r"guide\.py base (view_contract|view_template)([^\n]*)", flat):
            if "--identity" not in m.group(2):
                problems.append(
                    "create_flow_guide.md: %s 示例缺 --identity（链接会丢导流参数）: %s"
                    % (m.group(1), m.group(0)[:80]))
        for stale in ("camelCase 返回 `isCSide`", "camelCase 返回为 `isCSide`"):
            if stale in flow_doc:
                problems.append(
                    "create_flow_guide.md: 仍用「读字段」口径描述身份，应改为 guide.py identity --resp")
                break
        for stale in ("字段缺失或调用失败", "调用失败或字段缺失"):
            if stale in flow_doc:
                problems.append("create_flow_guide.md: 仍含过时兜底表述「%s」" % stale)
                break

    # 跨文件口径：common_guide 的错误表不得与 billing_guide 的额度用完话术冲突
    billing_doc = _read_reference("billing_guide.md")
    common_doc = _read_reference("common_guide.md")
    if billing_doc and common_doc:
        billing_has_a = "额度用完话术（`FailedOperation.BalanceNotEnough` 时使用）" in billing_doc
        common_denies = "本 Skill 无额度用完话术" in common_doc
        if billing_has_a and common_denies:
            problems.append(
                "common_guide.md 称「无额度用完话术」，但 billing_guide.md 里有——"
                "应改为指向 billing_guide 的话术 A/B")

    # 过时的接口手册不能继续带着内容分发（只允许保留指向 api_params_schema 的说明）
    api_ref = _read_reference("api_references.md")
    if api_ref and "本文件已停止维护" not in api_ref:
        problems.append(
            "api_references.md 已废弃但仍有正文，应改为指向 api_params_schema.md 的说明页")

    # 法条检索的格式强制要求属于参数纪律，必须在 law_search_guide 里出现
    law_doc = _read_reference("law_search_guide.md")
    if law_doc and "ValueList" in law_doc and "格式强制要求" not in law_doc:
        problems.append(
            "law_search_guide.md 缺少「格式强制要求」（FieldNameList/ValueList 逐下标配对）")

    # 未命中兜底必须指向工作台：SKILL.md 里要有明确指令，防止退回「通用对话自答」
    skill_doc = _read_skill_md()
    if skill_doc:
        if "guide.py base workspace" not in skill_doc:
            problems.append("SKILL.md 缺少未命中兜底指令（guide.py base workspace）")
        if "通用对话 + 模板C" in skill_doc:
            problems.append("SKILL.md 兜底仍写着「通用对话 + 模板C」，应改为工作台引导")
    _missing_referenced_docs(problems)


def check():
    problems = []

    for key in BASE_KEYS:
        spec = BASE[key]
        if not spec.get("text") or "{link}" not in spec["text"]:
            problems.append("%s: 话术缺少 {link}" % key)
        if spec.get("c_side_unsupported_text") and "{link}" in spec["c_side_unsupported_text"]:
            problems.append("%s: C 端受限话术不应包含 {link}" % key)
        if spec.get("perm") not in PERMISSION:
            problems.append("%s: perm 取值无效（应为 full/short/none）" % key)
        if spec.get("src") == "mcp":
            if not (spec.get("tool_pc") or spec.get("tool_mobile")):
                problems.append("%s: MCP 来源但未声明 Tool" % key)
            continue
        if not spec.get("pc"):
            problems.append("%s: 缺少 PC 路径" % key)
        has_mobile = spec.get("mobile") or spec.get("mobile_b") or spec.get("mobile_c")
        if not has_mobile and not spec.get("mobile_fallback"):
            problems.append("%s: 缺少移动端路径（确实不提供请显式置 None 并配 mobile_fallback）" % key)

    # AI 页面入口：4 项都有话术；C 端提取走引导话术；无 URL 时不许编造
    if set(AI_ENTRY_TEXTS) != set(AI_ENTRY_LABELS):
        problems.append("AI_ENTRY_TEXTS 与 AI_ENTRY_LABELS 不匹配：%s"
                        % sorted(set(AI_ENTRY_TEXTS) ^ set(AI_ENTRY_LABELS)))
    for entry in AI_ENTRY_TEXTS:
        if "暂时无法打开" not in (render_ai_entry(entry)["_guide_md"] or ""):
            problems.append("入口 %s: 无 WebUrl 时缺少「暂时无法打开」兜底话术" % entry)
    # 套餐购买：企业端有 bills 走额度话术，个人端一律给 ai-skill-buy
    _B = {"AiReviewOpenBill": {"availableCount": 10, "expireTime": 1798282448},
          "AiReviewOrgBill": {"availableCount": 50, "latestExpireTime": 1798282448}}
    for cap in AI_KEYS:
        if not AI[cap].get("exhausted"):
            continue
        for st in ("exhausted", "buy"):
            # 企业端 + bills：额度话术 + 套餐购买页
            item = render_ai(cap, st, buy_url="https://embed.test/x", identity="b",
                             env="prod", info={"org_id": "1", "org_name": "A"}, bills=_B)
            if "套餐购买页" not in item["_guide_md"]:
                problems.append("%s/%s: B 端有 bills 时应给套餐购买页" % (cap, st))
            if "赠送额度" not in item["_guide_md"] and "剩余可用份额" not in item["_guide_md"]:
                problems.append("%s/%s: B 端有 bills 时应输出额度话术" % (cap, st))
            if st == "exhausted" and "已消耗完毕" not in item["_guide_md"]:
                problems.append("%s/%s: B 端 exhausted 应断言已消耗完毕" % (cap, st))
            # 企业端无 bills（空账单）+ 有购买页：仍必须给 TagForAI* 套餐购买页 + 费用管理入口
            fb = render_ai(cap, st, buy_url="https://embed.test/x", identity="b",
                           env="prod", info={"org_id": "1", "org_name": "A"})
            if fb["url"] != "https://embed.test/x" or "套餐购买页" not in fb["_guide_md"]:
                problems.append("%s/%s: B 端无 bills 时应给套餐购买页" % (cap, st))
            if "count-mgr" not in fb["_guide_md"]:
                problems.append("%s/%s: B 端无 bills 时应同时给费用管理入口" % (cap, st))
            # 企业端无 bills 且无购买页：才回退费用管理页
            fb2 = render_ai(cap, st, identity="b", env="prod",
                            info={"org_id": "1", "org_name": "A"})
            if "count-mgr" not in fb2["url"]:
                problems.append("%s/%s: B 端无 bills 且无购买页时应回退费用管理页" % (cap, st))
            # 个人端：ai-skill-buy，且不带任何导流参数
            pc = render_ai(cap, st, buy_url="https://embed.test/x", identity="c", env="prod")
            if "ai-skill-buy" not in pc["url"]:
                problems.append("%s/%s: C 端应给 ai-skill-buy" % (cap, st))
            for bad in ("source=", "orgId=", "userId="):
                if bad in pc["url"]:
                    problems.append("%s/%s: C 端份额页不应带参数 %s" % (cap, st, bad))
    # 三能力各一句段落
    _all = render_billing_b_all({"review": _B, "compare": _B}, "desktop", "prod",
                                {"org_id": "1", "org_name": "A"})
    if "智能审查" not in _all or "智能对比" not in _all:
        problems.append("render_billing_b_all 未按能力分别输出段落")
    if "智能提取" in _all:
        problems.append("render_billing_b_all 对缺失能力不应输出段落")
    if set(AI_PAGE_TEXTS) != set(AI_KEYS):
        problems.append("AI_PAGE_TEXTS 覆盖不全：%s" % sorted(set(AI_KEYS) - set(AI_PAGE_TEXTS)))
    for cap in AI_KEYS:
        item = render_ai_page(cap, url="https://example.test/%s" % cap)
        if item["url"] != "https://example.test/%s" % cap or not item["_guide_md"]:
            problems.append("页面入口 %s: 未使用传入的 WebUrl 或话术为空" % cap)
        if "{link}" in item["_guide_md"] or "](" not in item["_guide_md"]:
            problems.append("页面入口 %s: 话术未替换为 Markdown 链接" % cap)
        if render_ai_page(cap)["_missing_url"] is not True:
            problems.append("页面入口 %s: 无 WebUrl 时未标记 _missing_url" % cap)
        if "暂时无法打开" not in (render_ai_page(cap)["_guide_md"] or ""):
            problems.append("页面入口 %s: 无 WebUrl 时缺少「暂时无法打开」兜底话术" % cap)
    c_ext = render_ai_page("extraction", identity="c")
    if c_ext["_guide_md"] != C_SIDE_EXTRACTION_NOTICE or c_ext["url"]:
        problems.append("页面入口 extraction: C 端未输出「引导发文件」话术或误给链接")
    if not render_ai_page("review", url="https://example.test/c", identity="c")["url"]:
        problems.append("页面入口 review: C 端应可直接给页面链接")

    for key in AI_KEYS:
        spec = AI[key]
        for field in ("name", "page", "history", "record"):
            if not spec.get(field):
                problems.append("%s: 缺少 %s" % (key, field))

    for env in ("prod", "test"):
        pc = pc_url("/console/contract-mgr", env)
        if env == "test" and QIAN_TEST not in pc:
            problems.append("测试环境 PC 域名拼接错误: %s" % pc)
        if env == "test" and CDN_DIR_TEST not in mobile_url("/pages/home/home-list", env):
            problems.append("测试环境移动端目录拼接错误")

    # 小程序 path 必须整体编码：内层 query 不得泄漏成外层同级参数
    tpl_url = template_mobile_url("RID", "prod")
    if "&" in tpl_url or "mode%3Dcreate" not in tpl_url:
        problems.append("移动端模板链接 path 未编码，内层 query 会丢失: %s" % tpl_url)
    # 纯 ASCII 静态路径编码前后必须完全一致（存量链接不能变）
    static_url = mobile_url("/pages/home/home-list", "prod")
    if static_url != "https://%s/cdn/%s/jump-mp.html?path=/pages/home/home-list" % (
            CDN_HOST, CDN_DIR_PROD):
        problems.append("移动端静态路径编码后发生变化: %s" % static_url)

    # 导流参数：B 端追加 tokenId + linkId（来自 CreateUserIdentityDataToken）；C 端必须完全干净
    tok = {"token_id": "T-abc123", "link_id": "L-def456"}
    info_b = dict(tok, org_id="1250000000", org_name="腾讯科技(深圳)有限公司")
    info_c = dict(tok, user_id="user-123", user_name="张三")
    pc_b = pc_url("/console/contract-mgr", "prod", identity_params("b", info_b))
    pc_c = pc_url("/console/contract-mgr", "prod", identity_params("c", info_c))
    if "tokenId=T-abc123" not in pc_b or "linkId=L-def456" not in pc_b:
        problems.append("PC 端 B 导流参数应为 tokenId+linkId: %s" % pc_b)
    # 旧口径必须彻底下线，不能再出现在链接里
    for old in ("source=agent", "orgId=", "orgName="):
        if old in pc_b:
            problems.append("PC 端 B 仍含已废弃的旧导流参数 %s: %s" % (old, pc_b))
    if pc_c != "https://qian.tencent.com/console/contract-mgr":
        problems.append("PC 端 C 不应带任何导流参数: %s" % pc_c)
    for bad in ("tokenId=", "linkId=", "source=", "userId=", "userName="):
        if bad in pc_c:
            problems.append("PC 端 C 串入导流参数 %s: %s" % (bad, pc_c))
    # 拿不到 token（Tool 失败 / 未传）→ 裸链接，且不得回退旧 source=agent 口径
    pc_no_token = pc_url("/console/contract-mgr", "prod",
                         identity_params("b", {"org_id": "1250000000",
                                               "org_name": "腾讯科技"}))
    if pc_no_token != "https://qian.tencent.com/console/contract-mgr":
        problems.append("B 端无 token 时应给裸链接（不回退旧口径）: %s" % pc_no_token)
    # 只有 tokenId 或只有 linkId 也算拿不到 token
    for half in ({"token_id": "T1"}, {"link_id": "L1"}):
        if pc_url("/console/contract-mgr", "prod", identity_params("b", half)) \
                != "https://qian.tencent.com/console/contract-mgr":
            problems.append("B 端 token 不完整时应给裸链接: %s" % half)
    amp = pc_url("/console/contract-mgr", "prod",
                 identity_params("b", {"token_id": "T1", "link_id": "A&B"}))
    if "linkId=A%26B" not in amp:
        problems.append("PC 端参数值内含 & 未转义: %s" % amp)

    mob_b = mobile_url("/pages/home/home-list", "prod", identity_params("b", info_b))
    outer_path = mob_b.split("?path=", 1)[1]
    if "&" in outer_path:
        problems.append("移动端 path 内层 & 未转义，外层会被截断: %s" % mob_b)
    if _urlunquote(outer_path) != ("/pages/home/home-list?tokenId=T-abc123"
                                   "&linkId=L-def456"):
        problems.append("移动端导流参数未完整落入 path: %s" % _urlunquote(outer_path))
    if not _is_ascii(mob_b):
        problems.append("移动端导流参数未转义: %s" % mob_b)

    # 身份判定：DescribeUserIdentity 可能返回裸布尔，裸 true 必须判成 C 端（不是「字段缺失」）
    identity_cases = [
        (True, True), (False, False), ("true", True), ("false", False),
        ('"true"', True), ('"false"', False),
        ('{"isCSide": true}', True), ('{"isCSide": false}', False),
        ('{"IsCSide": true}', True), ('{"Response": {"IsCSide": true}}', True),
        ('[{"isCSide": true}]', True), ({"isCSide": "true"}, True),
        ({"Response": {"data": {"isCSide": False}}}, False),
    ]
    for raw, want in identity_cases:
        got, why = parse_identity(raw)
        if got is not want:
            problems.append("身份解析错误：%r → %r（期望 %r，依据 %s）" % (raw, got, want, why))
    if render_identity(True)["identity"] != "c":
        problems.append("裸 true 未判成 C 端（会被误当字段缺失、回落到 B 端）")
    if render_identity(False)["identity"] != "b":
        problems.append("裸 false 未判成 B 端")
    for empty in ({}, [], "", "abc", None):
        if parse_identity(empty)[0] is not None:
            problems.append("无法解析的返回 %r 不应给出身份" % (empty,))
    if not render_identity({})["_error"]:
        problems.append("无法解析时未报错（会静默按 B 端，复现身份误判）")

    # ---- C 端（个人）：PC 与移动端行为一致 ----
    long_url = "https://res.ess.tencent.cn/cdn/h5-activity/jump-mp.html?path=/pages/x"
    # 1) 发起合同：CC 端两端都走小程序 LongUrl + 扫码话术，不带 B 端权限提示
    for this_fmt in ("desktop", "mobile"):
        item = render_base("prepare_flow", this_fmt, "prod", "c",
                           url=long_url, name="张三-劳动合同")
        if item["url"] != long_url:
            problems.append("C 端 %s 发起未使用 LongUrl: %r" % (this_fmt, item["url"]))
        md = item["_guide_md"]
        if "扫码进入腾讯电子签" not in md or "张三-劳动合同" not in md:
            problems.append("C 端 %s 发起话术不符合扫码口径: %s" % (this_fmt, md[:60]))
        if "企业管理员" in md:
            problems.append("C 端 %s 发起话术误带 B 端权限提示" % this_fmt)
    # 2) 创建模板：按发起合同处理；查看模板：小程序模板列表页
    item = render_base("create_template", "desktop", "prod", "c", url=long_url, name="模板合同")
    if item["url"] != long_url or "扫码进入腾讯电子签" not in item["_guide_md"]:
        problems.append("C 端 create_template 未按发起合同处理: %r" % item["url"])
    item = render_base("view_template", "desktop", "prod", "c")
    if not item["url"].endswith("path=/pages/mvp-template/tpl-list-c"):
        problems.append("C 端 view_template 未指向 tpl-list-c（且不应带参数）: %r" % item["url"])
    if item["url"] != render_base("view_template", "mobile", "prod", "c")["url"]:
        problems.append("C 端 view_template 两端地址不一致")

    # 3) 查看合同：C 端调 CreateMiniAppPrepareFlow{ToFlowList:true} 取 LongUrl（PC/移动同一口径）
    spec_vc = BASE["view_contract"]
    if (spec_vc.get("c_side_mcp_args") or {}).get("ToFlowList") is not True:
        problems.append("C 端 view_contract 未声明 ToFlowList:true")
    if spec_vc.get("src") == "mcp":
        problems.append("view_contract 不能整体标 src=mcp（B 端仍走静态入口）")
    for this_fmt in ("desktop", "mobile"):
        item = render_base("view_contract", this_fmt, "prod", "c", url=long_url)
        if item["url"] != long_url or item.get("url_source") != "mcp":
            problems.append("C 端 view_contract/%s 未使用 Tool 返回的 LongUrl: %r"
                            % (this_fmt, item["url"]))
        if "查看您历史发起签署的全部合同" not in item["_guide_md"]:
            problems.append("C 端 view_contract/%s 话术不符: %r"
                            % (this_fmt, item["_guide_md"][:60]))
        if "home-list" in item["_guide_md"]:
            problems.append("C 端 view_contract/%s 不应再给静态列表页" % this_fmt)
    item = render_base("view_contract", "desktop", "prod", "c")
    if not item.get("_missing_url"):
        problems.append("C 端 view_contract 无 LongUrl 时未标记 missing")

    # 4) 印章 / 企业信息 / 联系人 / 组织：C 端不给直达链接
    for key in ("seal_mgr", "company_info", "contact_mgr", "org_mgr"):
        for this_fmt in ("desktop", "mobile"):
            item = render_base(key, this_fmt, "prod", "c")
            if item["url"]:
                problems.append("C 端 %s/%s 不应给直达链接: %s" % (key, this_fmt, item["url"]))
            if not item["_guide_md"]:
                problems.append("C 端 %s/%s 缺少说明话术" % (key, this_fmt))

    # 5) 产品购买：C 端跳产品份额套餐页
    for this_fmt in ("desktop", "mobile"):
        item = render_base("buy", this_fmt, "prod", "c",
                           info={"user_id": "u1", "user_name": "张三"})
        if not item["url"].endswith("/console/ai-skill-buy?channel=AISkill_WorkBuddy"):
            problems.append("C 端 buy/%s 未指向产品份额套餐页（且不应带参数）: %r"
                            % (this_fmt, item["url"]))
        if "选购产品份额套餐" not in item["_guide_md"]:
            problems.append("C 端 buy/%s 话术不符: %s" % (this_fmt, item["_guide_md"][:40]))

    # 6) 费用管理：C 端给订单明细 + 消耗明细两条链接
    item = render_base("billing", "desktop", "prod", "c")
    md = item["_guide_md"]
    if "personal-order" not in md or "personal-skill-usage-detail" not in md:
        problems.append("C 端 billing 未同时给出订单/消耗明细链接: %s" % md[:60])
    if item["url"] != render_base("billing", "mobile", "prod", "c")["url"]:
        problems.append("C 端 billing 两端地址不一致")

    # 7) 未命中兜底：C 端走通用对话，不给链接
    item = render_base("workspace", "desktop", "prod", "c")
    if item["url"] or not item.get("_c_side_generic"):
        problems.append("C 端 workspace 未按通用对话处理: %r" % item["url"])

    # 8) 多文件：C 端逐个生成 LongUrl，每份带扫码话术，缺一份即失败
    urls2 = ["https://res.ess.tencent.cn/a", "https://res.ess.tencent.cn/b"]
    got = render_prepare_multi(2, urls2, "prod", "c", names=["劳动合同", "保密协议"])
    if got["urls"] != urls2:
        problems.append("C 端多文件未逐个保留 LongUrl: %r" % (got["urls"],))
    for u in urls2:
        if u not in got["_guide_md"]:
            problems.append("C 端多文件话术缺少链接: %s" % u)
    if "劳动合同" not in got["_guide_md"] or "保密协议" not in got["_guide_md"]:
        problems.append("C 端多文件话术缺少文件名")
    if got["_guide_md"].count("扫码进入腾讯电子签") < 2:
        problems.append("C 端多文件未逐份输出扫码话术")
    if got["_missing_url"]:
        problems.append("C 端多文件完整时不应标记缺失")
    partial = render_prepare_multi(2, ["https://res.ess.tencent.cn/a", ""], "prod", "c",
                                   names=["A", "B"])
    if not partial["_missing_url"]:
        problems.append("C 端多文件缺链接时未标记失败（会被当部分成功）")
    if "暂未生成" not in partial["_guide_md"] or "已为您生成 1 份" not in partial["_guide_md"]:
        problems.append("C 端多文件缺链接时话术未降级（仍在声称全部成功）: %s"
                        % partial["_guide_md"][:60])
    short = render_prepare_multi(3, urls2, "prod", "c", names=["A", "B"])
    if not short["_missing_url"]:
        problems.append("C 端多文件数量不足时未标记失败")
    if "暂未生成" not in short["_guide_md"]:
        problems.append("C 端多文件数量不足时话术未降级: %s" % short["_guide_md"][:60])
    empty = render_prepare_multi(2, ["", ""], "prod", "c", names=["A", "B"])
    if "生成失败" not in empty["_guide_md"] or "https://" in empty["_guide_md"]:
        problems.append("C 端多文件全部缺链接时话术应报失败且不给链接: %s"
                        % empty["_guide_md"][:60])
    # PC-B 端多文件与移动-B / C 端同一口径：逐个链接 + 汇总话术，不再有批量发起页
    got_b = render_prepare_multi(2, urls2, "prod", "b")
    if got_b["urls"] != urls2:
        problems.append("B 端多文件未逐个保留 Url: %r" % (got_b["urls"],))
    for u in urls2:
        if u not in got_b["_guide_md"]:
            problems.append("B 端多文件话术缺少链接: %s" % u)
    if got_b.get("type") != "prepare_multi":
        problems.append("B 端多文件应统一走 prepare_multi: %r" % (got_b.get("type"),))
    if got_b["_missing_url"]:
        problems.append("B 端多文件完整时不应标记缺失")
    short_b = render_prepare_multi(3, urls2, "prod", "b")
    if not short_b["_missing_url"]:
        problems.append("B 端多文件数量不足时未标记失败")

    # 9) 验签 / 企业注册 / 答疑：移动端沿用 PC 链接，且四个维度都不加导流参数
    for key in ("verify_sign", "help_center", "company_register"):
        for ident in ("b", "c"):
            for this_fmt in ("desktop", "mobile"):
                item = render_base(key, this_fmt, "prod", ident, info={
                    "org_id": "1250000000", "org_name": "腾讯科技"})
                u = item["url"]
                if not u:
                    problems.append("%s/%s/%s 缺链接" % (key, ident, this_fmt))
                    continue
                for bad in ("source=", "orgId=", "orgName=", "userId=", "userName="):
                    if bad in u:
                        problems.append("%s/%s/%s 不应加导流参数 %s: %s"
                                        % (key, ident, this_fmt, bad, u))
        pc_u = render_base(key, "desktop", "prod", "b")["url"]
        mb_u = render_base(key, "mobile", "prod", "b")["url"]
        if pc_u != mb_u:
            problems.append("%s 移动端应沿用 PC 链接: %r != %r" % (key, mb_u, pc_u))

    # B 端必须保持原口径（防止 C 端改造误伤）
    b_item = render_base("prepare_flow", "desktop", "prod", "b", url="https://mcp/x")
    if "已为您拉起当前合同文件的发起流程" not in b_item["_guide_md"]:
        problems.append("B 端发起话术被误伤")
    if render_base("view_contract", "desktop", "prod", "b")["url"] != pc_url(
            "/console/contract-mgr", "prod", identity_params("b")):
        problems.append("B 端查看合同未使用控制台静态地址")
    if render_base("seal_mgr", "desktop", "prod", "b")["url"] == "":
        problems.append("B 端印章入口被误删")
    if render_base("billing", "desktop", "prod", "b")["url"] != pc_url(
            "/console/count-mgr", "prod", identity_params("b")):
        problems.append("B 端费用管理未使用控制台静态地址")
    buy_mobile = render_base("buy", "mobile", "prod", "b")
    if "counting/counting-index" not in buy_mobile["url"]:
        problems.append("B 端移动购买未走小程序购买页: %r" % buy_mobile["url"])
    if render_base("buy", "desktop", "prod", "b",
                   url="https://mcp/fee")["url"] != "https://mcp/fee":
        problems.append("B 端 PC 购买应原样使用 FeeWebUrl")

    # track 子命令：任意 PC 链接追加 tokenId/linkId，且必须幂等
    tr = render_track("https://qian.tencent.com/console/ai-skill-buy?channel=AISkill_WorkBuddy",
                      "b", {"token_id": "T1", "link_id": "L1"})["url"]
    if "channel=AISkill_WorkBuddy&tokenId=T1&linkId=L1" not in tr or not _is_ascii(tr):
        problems.append("track 子命令拼接错误: %s" % tr)
    if render_track(tr, "b", {"token_id": "T2", "link_id": "L2"})["url"] != tr:
        problems.append("track 子命令不是幂等的（重复追加参数）")

    # 文件发起 / 创建模板的地址来自 MCP，不得追加导流参数
    for key in ("prepare_flow", "create_template"):
        for this_fmt in ("desktop", "mobile"):
            u, _ = resolve_base_url(key, this_fmt, "prod", "b",
                                    url="https://mcp.example/x", resource_id="RID")
            if "tokenId=" in u or "source=agent" in u:
                problems.append("%s/%s 不应追加导流参数: %s" % (key, this_fmt, u))


    # 入口类 AI 能力话术必须同步到 ai_capability_guide.md
    check_docs(problems)

    if problems:
        for item in problems:
            sys.stderr.write("  [ERROR] %s\n" % item)
        print("引导话术自检：错误 %d" % len(problems))
        return 1
    print("引导话术自检：基础功能 %d 项、AI 能力 %d 项，链接与话术完整" % (len(BASE_KEYS), len(AI_KEYS)))
    return 0


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _arg(args, name, default=None):
    if name in args:
        idx = args.index(name)
        if idx + 1 < len(args):
            value = args[idx + 1]
            if not value.startswith("--"):
                return value
    return default


def _join_rest(args):
    """把 --name 后面的非选项片段全部拼起来（文件名可能含空格）。"""
    out = []
    for i, a in enumerate(args):
        if a == "--name":
            j = i + 1
            while j < len(args) and not args[j].startswith("--"):
                out.append(args[j])
                j += 1
            break
    return " ".join(out).strip()


def _args_all(args, name):
    """取某个选项的全部取值（用于 --multi 的多个 --url）。"""
    out = []
    for i, a in enumerate(args):
        if a == name and i + 1 < len(args):
            out.append(args[i + 1])
    return out


def _print(result, as_json=False):
    if as_json:
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=False))
        return
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=False))
    if result.get("_guide_md"):
        print("")
        print(result["_guide_md"])


def main():
    args = sys.argv[1:]
    host = detect_host()

    if not args or args[0] in ("-h", "--help", "help"):
        print(__doc__)
        return 0

    if args[0] == "--check":
        return check()

    fmt = _norm_format(_arg(args, "--format", host.get("format")))
    env = (_arg(args, "--env", host.get("env")) or "prod").lower()
    if env not in ("prod", "test"):
        env = "prod"
    identity = (_arg(args, "--identity", "b") or "b").lower()
    # C 端发起话术需要合同文件名：「已为您生成「{name}」的发起签署链接…」
    flow_name = _join_rest(args) or _arg(args, "--name", "") or ""
    # DescribeUserIdentity 返回的身份标识：B 端 OrganizationId/OrganizationName，
    # C 端 UserId/UserName 仅作占位保留，不参与任何导流参数拼接（个人端链接保持干净）。
    info = {
        "org_id": _arg(args, "--org-id", "") or "",
        "org_name": _arg(args, "--org-name", "") or "",
        "user_id": _arg(args, "--user-id", "") or "",
        "user_name": _arg(args, "--user-name", "") or "",
        # 导流参数：先调 Tool CreateUserIdentityDataToken（无入参）取 TokenId / LinkId。
        # 该 Tool 每个链接都要单独调一次；传空则链接不加任何参数（不回退旧 source=agent）。
        "token_id": _arg(args, "--token-id", "") or "",
        "link_id": _arg(args, "--link-id", "") or "",
    }

    if args[0] in ("list", "keys"):
        payload = {"host": host, "base": {}, "ai": {}}
        for key in BASE_KEYS:
            item = render_base(key, fmt, env, identity, info=info)
            payload["base"][key] = {"label": item["label"], "url": item["url"],
                                    "missing": item["_missing_url"]}
        for key in AI_KEYS:
            payload["ai"][key] = {"name": AI[key]["name"], "todo": AI[key]["todo"],
                                  "states": [s for s in AI_STATES
                                             if s != "exhausted" or AI[key]["exhausted"]]}
        print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=False))
        return 0

    if args[0] == "base":
        if len(args) < 2:
            print("用法: guide.py base <key> [--format desktop|mobile] [--env prod|test] "
                  "[--identity b|c] [--org-id ID --org-name NAME] "
                  "[--user-id ID --user-name NAME] [--url U] [--resource-id R]")
            return 1
        result = render_base(args[1], fmt, env, identity,
                             url=_arg(args, "--url", ""),
                             resource_id=_arg(args, "--resource-id", ""),
                             info=info, name=flow_name)
        _print(result, as_json="--json" in args)
        return 0

    if args[0] in ("prepare", "template"):
        # 多文件一律逐个生成链接（--multi）：不再调用 CreatePrepareFlowGroup
        if "--group" in args:
            sys.stderr.write(
                "  [ERROR] --group 已下线（不再调用 CreatePrepareFlowGroup）；"
                "多文件请改用 --multi 逐个传 --url\n")
            return 2
        if "--multi" in args:
            urls = _args_all(args, "--url")
            try:
                count = int(_arg(args, "--count", str(len(urls))))
            except ValueError:
                print("--count 必须是整数"); return 1
            result = render_prepare_multi(count, urls, env, identity,
                                          names=_args_all(args, "--name"))
            _print(result, as_json="--json" in args)
            return 1 if result["_missing_url"] else 0
        key = "prepare_flow" if args[0] == "prepare" else "create_template"
        result = render_base(key, fmt, env, identity,
                             url=_arg(args, "--url", ""),
                             resource_id=_arg(args, "--resource-id", ""),
                             info=info, name=flow_name)
        _print(result, as_json="--json" in args)
        return 1 if result["_missing_url"] else 0

    if args[0] == "identity":
        raw = _arg(args, "--resp", None)
        if raw is None and "--stdin" in args:
            raw = sys.stdin.read().strip()
        if raw is None:
            direct = _arg(args, "--c-side", None)
            if direct is None:
                print("用法: guide.py identity --resp '<DescribeUserIdentity 原始返回>'  "
                      "| --c-side true|false  | --stdin")
                print("示例: guide.py identity --resp 'true'          # 裸 true = C 端（个人）")
                print("      guide.py identity --resp '{\"isCSide\": false}'  # = B 端（企业）")
                return 1
            result = render_identity(direct, (_arg(args, "--fallback", "b") or "b").lower())
        else:
            result = render_identity(raw, (_arg(args, "--fallback", "b") or "b").lower())
        _print(result, as_json="--json" in args)
        if result["_error"]:
            sys.stderr.write("  [ERROR] %s\n" % result["_error"])
            return 2
        return 0

    if args[0] == "track":
        result = render_track(_arg(args, "--url", ""), identity, info)
        _print(result, as_json="--json" in args)
        return 1 if result["_missing_url"] else 0

    if args[0] == "ai":
        if len(args) < 2:
            print("用法: guide.py ai <chat_draft|review|compare|extraction> "
                  "--state not_opened|opened|exhausted|buy [--url U] [--history-url H] "
                  "[--buy-url B] [--identity b|c] [--format desktop|mobile]")
            return 1
        _bills = _arg(args, "--bills", "")
        if _bills:
            try:
                _bills = json.loads(_bills)
            except ValueError:
                print("--bills 需要传 DescribeFlowAIBills 的 JSON 返回")
                return 1
        result = render_ai(args[1], (_arg(args, "--state", "opened") or "opened").lower(),
                           url=_arg(args, "--url", ""),
                           history_url=_arg(args, "--history-url", ""),
                           buy_url=_arg(args, "--buy-url", ""),
                           identity=identity, fmt=fmt, env=env, info=info,
                           bills=_bills)
        _print(result, as_json="--json" in args)
        return 0

    if args[0] == "page":
        if len(args) < 2:
            print("用法: guide.py page <chat_draft|review|compare|extraction> "
                  "[--url <对应 WebUrl>] [--identity b|c]")
            return 1
        result = render_ai_page(args[1], url=_arg(args, "--url", ""), identity=identity)
        _print(result, as_json="--json" in args)
        return 1 if result["_missing_url"] else 0

    if args[0] == "entry":
        if len(args) < 2:
            print("用法: guide.py entry <%s> --url <对应 WebUrl> [--identity b|c]"
                  % "|".join(sorted(AI_ENTRY_TEXTS)))
            return 1
        result = render_ai_entry(args[1], url=_arg(args, "--url", ""), identity=identity)
        _print(result, as_json="--json" in args)
        return 1 if result["_missing_url"] else 0

    if args[0] == "auth":
        cap = _arg(args, "--cap", "")
        result = render_auth((_arg(args, "--state", "auto") or "auto").lower(),
                             cap=cap, fmt=fmt, env=env,
                             has_local_token=host.get("has_local_token"))
        _print(result, as_json="--json" in args)
        return 0

    print("未知命令: %s（可用: list / base / prepare / template / ai / page / entry / identity / track / auth / --check）" % args[0])
    return 1


if __name__ == "__main__":
    sys.exit(main())
