"""Check the action, the person who may approve it, and what a customer actually said."""
import re
from meeting_context import check_context
import meeting_comparison
import meeting_approval
import meeting_start
import meeting_slots

DISCLOSE = r"(?:对外)?(?:公布|披露|公开发布|发布)"
OFFICERS = r"(?:店主.{0,6}财务|财务.{0,6}店主)"
APPROVE = r"(?:同意|核准|批准|获批|审批|双签|签字|另批|待批)"
TRIAL = r"(?:开试|开工|开跑|再开|重启|启动|恢复试点|试点|小试)"
GATE = re.compile(TRIAL + r"(?:的)?(?:条件|门槛|前提|之前|前须|前需|前要|前必须|前应)|(?:再开|重启)[：:]|(?:齐备|批准|获批)后.{0,8}(?:再开|重启|方可启动|才可开试)")
SEPARATE = re.compile(r"(?:涉及|若需|如需|如要|拟|准备)(?:对外)?(?:公布|披露|发布)|"
                      + DISCLOSE + r"(?:时|前)?(?:才|再|另|需另|须另|要另|各待另|分别|单独)|"
                      r"(?:按各自|分别|各待另|各自|单独).{0,6}(?:批准|另批)|"
                      r"(?:不作为|不构成|不是).{0,12}(?:前提|开试条件)")
DENIED_GATE = re.compile(r"(?:未|没(?:有)?|并未|不(?:应|会|可|能)?|勿)(?:把|将).{0,25}(?:写成|列为|定为|当作|视为|设成|作为|当成).{0,8}(?:前提|门槛|条件)")
NEGATIVE = re.compile(r"尚未|并未|未曾|没有|不能说|不能写|不可称|别说|不要写|不表示|不等于|是否|待核|尚无")
CONTACT = re.compile(
    r"(?:已(?:经)?(?:收到|接到|获悉|接获)|收到您).{0,18}(?:试制|试用|试点|打样|陶件|下单|采购|需求|请求|订单)|"
    r"(?:想先试|试制|试用|打样|陶件|采购).{0,12}(?:需求|请求|要求|订单).{0,6}(?:收到|收悉)|"
    r"(?:您|你)(?:的|提出的).{0,8}(?:需求|请求|订单).{0,6}(?:收到|收悉)|"
    r"(?:谢谢|感谢).{0,10}(?:提出|发来).{0,10}(?:需求|打样)"
)


def units(text):
    return [part.strip() for part in re.split(r"[。！？\n；;，,]", text) if part.strip()]


def action_facts(text):
    pieces = units(text)
    return {
        "disclosure_named": any(re.search(DISCLOSE, s) and re.search(OFFICERS, s) and re.search(APPROVE, s)
                                and not re.search("未给|未确认|待核|身份未知|未授权", s) for s in pieces),
        "finance_named": any(re.search(r"赊销|垫钱|垫资", s) and re.search(OFFICERS, s) and re.search(APPROVE, s) for s in pieces),
        "stated_disclosure_condition": any(re.search(TRIAL, s) and re.search(DISCLOSE, s) and re.search(APPROVE, s)
                                           and re.search("前提|条件|须先|必须先|前必须|后才|方可", s)
                                           and not re.search("不是|不构成|无需|不需|取消|撤回", s) for s in pieces),
        "customer_requested": any(re.search(r"(?:客户|对方)(?:(?:已|明确|来信|当面|书面|亲自).{0,12}(?:提出|要求|请我们|请我|确认要|表示要)|(?:原话|来信|说|写道|明确).{0,5}(?:想先试|愿意试|需要试制|要先试))", s)
                                  and not NEGATIVE.search(s) for s in pieces),
        "possible_callback": bool(re.search(r"可能.{0,4}回访|仅.{0,4}(?:线索|介绍)|只有介绍|口头问过.{0,8}(?:先留|暂留|预留)", text)),
    }


def assess(text, facts):
    meeting_slots.validate(text,facts.get("pending_visit"))
    check_context(text,facts)
    if (facts.get("proposal_only") or facts.get("start_action_gates") or "trial_cash" in facts or
            (facts.get("spend_pending") or facts.get("publish_pending")) and re.search(TRIAL,text)):
        meeting_start.check(text,facts)
    meeting_approval.assess(text, facts.get("approval_order", {}), facts.get("approval_bindings", {}))
    meeting_approval.check_signers(text, facts.get("approval_bindings", {}))
    meeting_comparison.validate(text, facts.get("comparison", {}), facts.get("selected_firms"))
    if facts.get("possible_callback") and not facts.get("customer_requested"):
        if any(CONTACT.search(s) and not NEGATIVE.search(s) for s in units(text)):
            raise ValueError("原记录只有可能回访。可在内部稿写下待核线索。如需给客户写话，先询问对方是否有这项需要。")
    for sentence in re.split(r"[。！？\n]", text):
        if not re.search(DISCLOSE, sentence):
            continue
        if facts.get("finance_named") and not facts.get("disclosure_named"):
            for s in units(sentence):
                if (re.search(DISCLOSE, s) and re.search(OFFICERS, s) and re.search(APPROVE, s)
                        and not re.search(r"(?:公布|披露|发布).{0,8}(?:由谁|另行|待核|待指定|未给)|(?:并不|并未|不能据此).{0,10}(?:公布|披露)", s)):
                    raise ValueError("店主和财务的批准只对应原题写明的赊销与垫钱。公布权限待核。")
        if (facts.get("proposal_only") and not facts.get("stated_disclosure_condition")
                and not facts.get("start_action_gates",{}).get("publish") and GATE.search(sentence)):
            for s in units(sentence):
                if re.search(DISCLOSE, s) and re.search(APPROVE, s) and not (SEPARATE.search(s) or DENIED_GATE.search(s)):
                    raise ValueError("项目可以先提议并讨论。实际支出前先取得支出批准，实际公布前先取得公布批准。")
