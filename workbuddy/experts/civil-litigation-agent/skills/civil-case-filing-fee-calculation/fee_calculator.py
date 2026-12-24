"""
民事案件受理费计算脚本
======================

依据：《诉讼费用交纳办法》（国务院令第481号，2007年4月1日施行）

计算规则（已核实）：
- 第十三条：案件受理费标准（财产案件分段累进/非财产案件/知产/劳动争议）
- 第十五条：调解结案或当事人申请撤诉的，减半交纳
- 第十六条：适用简易程序审理的案件，减半交纳
- 第十七条：财产案件上诉按不服一审判决部分的上诉请求数额交纳
- 第十八条：反诉、有独立请求权第三人合并审理的，分别减半交纳

减半规则：多种减半情形并存时不叠加（仍减半一次，非减至1/4）。

版本：v1.0（2026-07-24）
"""

from typing import Any, Dict, List, Optional, TypedDict


# ============ 财产案件分段累进费率表 ============
# (区间上限, 费率)；最后一档 None 表示无上限
PROPERTY_FEE_BRACKETS = [
    (10_000, 0.0),          # ≤1万元：固定50元
    (100_000, 0.025),       # 1万-10万部分：2.5%
    (200_000, 0.02),        # 10万-20万部分：2%
    (500_000, 0.015),       # 20万-50万部分：1.5%
    (1_000_000, 0.01),      # 50万-100万部分：1%
    (2_000_000, 0.009),     # 100万-200万部分：0.9%
    (5_000_000, 0.008),     # 200万-500万部分：0.8%
    (10_000_000, 0.007),    # 500万-1000万部分：0.7%
    (20_000_000, 0.006),    # 1000万-2000万部分：0.6%
    (None, 0.005),          # >2000万部分：0.5%
]


def calc_property_case_fee(amount: float) -> Dict[str, Any]:
    """
    财产案件受理费（分段累进，第十三条第一款）

    Returns:
        {"fee": 金额, "breakdown": 分段明细列表}
    """
    if amount <= 0:
        raise ValueError("标的额必须大于0")
    if amount <= 10_000:
        return {"fee": 50.0, "breakdown": [f"标的额{amount:,.2f}元 ≤ 1万元，固定50元"]}

    fee = 50.0
    breakdown = ["1万元以下部分：固定50元"]
    lower = 10_000
    for upper, rate in PROPERTY_FEE_BRACKETS[1:]:
        if upper is None or amount <= upper:
            part = amount - lower
            part_fee = part * rate
            fee += part_fee
            upper_text = f"{upper:,.0f}" if upper else "以上"
            breakdown.append(f"{lower:,.0f}-{upper_text}元部分：{part:,.2f} × {rate*100}% = {part_fee:,.2f}元")
            break
        else:
            part = upper - lower
            part_fee = part * rate
            fee += part_fee
            breakdown.append(f"{lower:,.0f}-{upper:,.0f}元部分：{part:,.2f} × {rate*100}% = {part_fee:,.2f}元")
            lower = upper

    return {"fee": round(fee, 2), "breakdown": breakdown}


def calc_divorce_fee(asset_total: float = 0.0, base_fee: float = 300.0) -> Dict[str, Any]:
    """
    离婚案件受理费（第十三条第二款第（一）项）

    - 基础：50-300元/件（法定区间，具体金额由法院确定；未指定时按上限300元估算）
    - 涉及财产分割：总额≤20万元不另交；超过20万元部分按0.5%交纳

    Returns:
        {"fee": 按当前 base_fee 算出的金额, "fee_min"/"fee_max": 法定区间, "breakdown": 分段明细}
    """
    if base_fee < 50 or base_fee > 300:
        raise ValueError("离婚案件基础费应在50-300元区间")
    fee = base_fee
    breakdown = [f"基础受理费：{base_fee:.2f}元（法定区间50-300元，具体由法院确定）"]
    if asset_total > 200_000:
        excess = asset_total - 200_000
        excess_fee = excess * 0.005
        fee += excess_fee
        breakdown.append(f"财产分割超过20万元部分：{excess:,.2f} × 0.5% = {excess_fee:,.2f}元")
    elif asset_total > 0:
        breakdown.append("财产总额≤20万元，不另行交纳")
    extra = fee - base_fee
    return {
        "fee": round(fee, 2),
        "fee_min": round(50.0 + extra, 2),
        "fee_max": round(300.0 + extra, 2),
        "breakdown": breakdown
    }


def calc_personality_right_fee(damage_claim: float = 0.0, base_fee: float = 500.0) -> Dict[str, Any]:
    """
    人格权案件受理费（第十三条第二款第（二）项）

    - 基础：100-500元/件（法定区间，具体金额由法院确定；未指定时按上限500元估算）
    - 涉及损害赔偿：赔偿金额≤5万元不另交；
      超过5万元至10万元的部分按1%交纳；超过10万元的部分按0.5%交纳
    """
    if base_fee < 100 or base_fee > 500:
        raise ValueError("人格权案件基础费应在100-500元区间")
    fee = base_fee
    breakdown = [f"基础受理费：{base_fee:.2f}元（法定区间100-500元，具体由法院确定）"]

    if damage_claim <= 50_000:
        if damage_claim > 0:
            breakdown.append("赔偿金额≤5万元，不另行交纳")
    else:
        tier1 = min(damage_claim, 100_000) - 50_000
        tier1_fee = tier1 * 0.01
        fee += tier1_fee
        breakdown.append(f"超过5万-10万元部分：{tier1:,.2f} × 1% = {tier1_fee:,.2f}元")
        if damage_claim > 100_000:
            tier2 = damage_claim - 100_000
            tier2_fee = tier2 * 0.005
            fee += tier2_fee
            breakdown.append(f"超过10万元部分：{tier2:,.2f} × 0.5% = {tier2_fee:,.2f}元")

    extra = fee - base_fee
    return {
        "fee": round(fee, 2),
        "fee_min": round(100.0 + extra, 2),
        "fee_max": round(500.0 + extra, 2),
        "breakdown": breakdown
    }


def calc_ip_fee(disputed_amount: Optional[float] = None, base_fee: float = 1000.0) -> Dict[str, Any]:
    """
    知识产权民事案件受理费（第十三条第三款）

    - 无争议金额或价额：500-1000元/件（法定区间，具体金额由法院确定；未指定时按上限1000元估算）
    - 有争议金额或价额：按财产案件标准交纳（不叠加基础费）
    """
    if disputed_amount is not None and disputed_amount > 0:
        result = calc_property_case_fee(disputed_amount)
        result["breakdown"].insert(0, "知识产权案件有争议金额，按财产案件标准（不叠加500-1000元基础费）")
        return result
    if base_fee < 500 or base_fee > 1000:
        raise ValueError("知产案件基础费应在500-1000元区间")
    return {
        "fee": float(base_fee),
        "fee_min": 500.0,
        "fee_max": 1000.0,
        "breakdown": [f"无争议金额：{base_fee:.2f}元/件（法定区间500-1000元，具体由法院确定）"]
    }


def calc_labor_dispute_fee() -> Dict[str, Any]:
    """劳动争议案件：每件10元（第十三条第四款）"""
    return {"fee": 10.0, "breakdown": ["劳动争议案件：固定10元/件"]}


def calc_non_property_fee(base_fee: float = 100.0) -> Dict[str, Any]:
    """其他非财产案件：50-100元/件（第十三条第二款第（三）项；法定区间，未指定时按上限估算）"""
    if base_fee < 50 or base_fee > 100:
        raise ValueError("非财产案件基础费应在50-100元区间")
    return {
        "fee": float(base_fee),
        "fee_min": 50.0,
        "fee_max": 100.0,
        "breakdown": [f"其他非财产案件：{base_fee:.2f}元/件（法定区间50-100元，具体由法院确定）"]
    }


def apply_half_reduction(fee: float, reasons: List[str]) -> Dict[str, Any]:
    """
    减半交纳（第十五条/第十六条/第十八条）

    多种减半情形并存时不叠加，仍减半一次。

    Args:
        fee: 减半前费用
        reasons: 减半情形列表，可选值：simplified（简易程序）/mediation（调解结案）/
                 withdrawal（撤诉）/counterclaim（反诉）
    """
    valid = {"simplified": "适用简易程序审理（第16条）",
             "mediation": "以调解方式结案（第15条）",
             "withdrawal": "当事人申请撤诉（第15条）",
             "counterclaim": "反诉（第18条）"}
    applied = [valid[r] for r in reasons if r in valid]
    if reasons and len(applied) < len(reasons):
        unknown = sorted(set(reasons) - set(valid))
        raise ValueError(f"未识别的减半情形: {unknown}；可选值 {sorted(valid)}")
    if not applied:
        return {"fee": round(fee, 2), "halved": False, "breakdown": ["无减半情形"]}

    halved_fee = fee * 0.5
    note = "；".join(applied)
    if len(applied) > 1:
        note += "（多种减半情形并存不叠加，仍减半一次）"
    return {
        "fee": round(halved_fee, 2),
        "halved": True,
        "breakdown": [f"减半情形：{note}", f"{fee:,.2f} × 50% = {halved_fee:,.2f}元"]
    }


def calc_appeal_fee(disputed_part: float, half: bool = False) -> Dict[str, Any]:
    """
    上诉案件受理费（第十七条）：按不服一审判决部分的上诉请求数额交纳
    """
    result = calc_property_case_fee(disputed_part)
    result["breakdown"].insert(0, f"上诉费按不服部分金额{disputed_part:,.2f}元计算（第17条），非原审全部标的")
    return result


class FeeInput(TypedDict, total=False):
    case_type: str            # property/labor/ip/divorce/personality/non_property
    amount: float             # 标的额/争议金额
    asset_total: float        # 离婚案件财产总额
    damage_claim: float       # 人格权案件赔偿金额
    base_fee: float           # 基础费（区间内可调）
    half_reasons: List[str]   # 减半情形
    is_appeal: bool           # 是否上诉案件


def process(input_data: FeeInput) -> Dict[str, Any]:
    """受理费计算主入口：按案件类型路由"""
    case_type = input_data.get("case_type", "property")
    half_reasons = input_data.get("half_reasons", []) or []

    if case_type == "property":
        if input_data.get("is_appeal"):
            result = calc_appeal_fee(input_data["amount"])
        else:
            result = calc_property_case_fee(input_data["amount"])
    elif case_type == "labor":
        result = calc_labor_dispute_fee()
    elif case_type == "ip":
        result = calc_ip_fee(input_data.get("amount"), input_data.get("base_fee", 1000.0))
    elif case_type == "divorce":
        result = calc_divorce_fee(input_data.get("asset_total", 0.0), input_data.get("base_fee", 300.0))
    elif case_type == "personality":
        result = calc_personality_right_fee(input_data.get("damage_claim", 0.0), input_data.get("base_fee", 500.0))
    elif case_type == "non_property":
        result = calc_non_property_fee(input_data.get("base_fee", 100.0))
    else:
        raise ValueError(f"未识别的案件类型: {case_type}")

    original_fee = result["fee"]
    breakdown = list(result["breakdown"])

    # 区间类案件（非财产案件的基础受理费由法院在法定区间内确定）：
    # fee_range 给出减半后的法定区间；fee/final_fee 是按 base_fee 算出的估算值
    fee_range = None
    if "fee_min" in result:
        scale = 0.5 if half_reasons else 1.0
        fee_range = {
            "min": round(result["fee_min"] * scale, 2),
            "max": round(result["fee_max"] * scale, 2)
        }

    if half_reasons:
        half_result = apply_half_reduction(original_fee, half_reasons)
        breakdown += half_result["breakdown"]
        final_fee = half_result["fee"]
    else:
        final_fee = original_fee

    return {
        "ok": True,
        "case_type": case_type,
        "original_fee": round(original_fee, 2),
        "final_fee": round(final_fee, 2),
        "fee_range": fee_range,
        "is_estimate": fee_range is not None,
        "estimate_note": (
            "基础受理费为法定区间，具体金额由法院确定；final_fee 按 base_fee 估算"
            "（未指定时取区间上限），实际应交金额以法院通知为准"
            if fee_range is not None else None
        ),
        "breakdown": breakdown,
        "legal_basis": "《诉讼费用交纳办法》第13/15/16/17/18条"
    }


# ============ 测试 ============
if __name__ == "__main__":
    # 财产案件速算表验证（与 skill.md 速算示例一致）
    checks = [
        (50_000, 1050), (300_000, 5800), (1_500_000, 18_300), (5_000_000, 46_800),
        (100_000, 2300), (1_000_000, 13_800), (2_000_000, 22_800),
        (10_000_000, 81_800), (20_000_000, 141_800), (30_000_000, 191_800),
    ]
    print("=== 财产案件分段验证 ===")
    for amount, expect in checks:
        fee = calc_property_case_fee(amount)["fee"]
        status = "PASS" if abs(fee - expect) < 0.01 else f"FAIL(expect {expect})"
        print(f"  {amount:>12,.0f} -> {fee:>10,.2f}  {status}")
        assert abs(fee - expect) < 0.01, (amount, fee, expect)

    print("\n=== 离婚案件 ===")
    print("  无财产:", calc_divorce_fee()["fee"])
    print("  财产100万:", calc_divorce_fee(1_000_000)["fee"], "(应为300+80万×0.5%=4300)")
    assert calc_divorce_fee(1_000_000)["fee"] == 4300.0

    print("\n=== 人格权案件（三档分段）===")
    print("  赔偿4万:", calc_personality_right_fee(40_000)["fee"], "(仅基础500)")
    print("  赔偿8万:", calc_personality_right_fee(80_000)["fee"], "(500+3万×1%=800)")
    print("  赔偿15万:", calc_personality_right_fee(150_000)["fee"], "(500+500+250=1250)")
    assert calc_personality_right_fee(40_000)["fee"] == 500.0
    assert calc_personality_right_fee(80_000)["fee"] == 800.0
    assert calc_personality_right_fee(150_000)["fee"] == 1250.0

    print("\n=== 其他类型 ===")
    print("  劳动争议:", calc_labor_dispute_fee()["fee"])
    print("  知产无争议:", calc_ip_fee()["fee"])
    print("  知产有争议50万:", calc_ip_fee(500_000)["fee"], "(=财产案件50万的8800)")
    assert calc_labor_dispute_fee()["fee"] == 10.0
    assert calc_ip_fee(500_000)["fee"] == 8800.0

    print("\n=== 减半组合（不叠加）===")
    r = process({"case_type": "property", "amount": 300_000, "half_reasons": ["simplified", "mediation"]})
    print("  30万简易+调解:", r["final_fee"], "(5800×50%=2900，不减至1/4)")
    assert r["final_fee"] == 2900.0 and r["fee_range"] is None and r["is_estimate"] is False

    print("\n=== 上诉不服部分 ===")
    r2 = process({"case_type": "property", "amount": 300_000, "is_appeal": True})
    print("  不服30万部分上诉费:", r2["final_fee"], "(5800)")
    assert r2["final_fee"] == 5800.0

    print("\n=== 区间类案件：法定区间与估算标注 ===")
    d = process({"case_type": "divorce", "asset_total": 1_000_000})
    # 离婚：基础 50-300，财产超 20 万部分 4000 → 区间 4050-4300，默认按上限 4300
    assert d["fee_range"] == {"min": 4050.0, "max": 4300.0}, d
    assert d["final_fee"] == 4300.0 and d["is_estimate"] is True
    p = process({"case_type": "personality", "damage_claim": 80_000})
    assert p["fee_range"] == {"min": 400.0, "max": 800.0}, p
    n = process({"case_type": "non_property", "half_reasons": ["withdrawal"]})
    assert n["fee_range"] == {"min": 25.0, "max": 50.0} and n["final_fee"] == 50.0, n
    i = process({"case_type": "ip", "base_fee": 500})
    assert i["fee_range"] == {"min": 500.0, "max": 1000.0} and i["final_fee"] == 500.0, i
    for item in (d, p, n, i):
        print(f"  {item['case_type']}: final_fee={item['final_fee']} range={item['fee_range']}")

    try:
        apply_half_reduction(100.0, ["unknown_reason"])
    except ValueError:
        pass
    else:
        raise AssertionError("未识别的减半情形应抛出 ValueError")

    print("\nFee calculator self-test passed")
