#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
可信度评估处理器 (D1-数值计算)

基于多维度计算事实节点的可信度评分。

来源: 本技能 SKILL.md（原设计名 civil-fact-multisource） Phase 5
脚本化信号: D1 数值计算 (置信度: 0.78)
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional
from enum import Enum


class CredibilityLevel(Enum):
    """可信度等级（阈值与 rules/credibility-framework.md 一致）"""
    HIGH = "high"           # 高可信 (80-100)：双方或多方确认，且有原件类证据支撑
    MEDIUM = "medium"       # 中等可信 (50-79)：有书证/电子数据/证人证言支撑，但来源或印证不足
    LOW = "low"             # 低可信 (20-49)：单方陈述，无证据或仅有当事人陈述、传来证据
    UNVERIFIED = "unverified"  # 待核实 (0-19)：来源不明且无证据，或经扣减后跌破 20


class SourceType(Enum):
    """来源类型"""
    MULTI_PARTY = "multi_party"              # 多方确认（3方及以上）
    DUAL_PARTY = "dual_party"                # 双方确认
    SINGLE_PARTY_THIRD = "single_party_third"  # 单方主张+第三方确认
    SINGLE_PARTY = "single_party"            # 单方主张
    UNKNOWN = "unknown"                      # 来源不明


class EvidenceForm(Enum):
    """证据形式"""
    ORIGINAL_DOCUMENT = "original_document"      # 书证原件
    ELECTRONIC_ORIGINAL = "electronic_original"  # 电子数据原件
    NOTARIZED = "notarized"                      # 公证书
    COPY = "copy"                                # 复印件/扫描件
    ELECTRONIC_SNAPSHOT = "electronic_snapshot"  # 电子截图
    WITNESS = "witness"                          # 证人证言
    STATEMENT = "statement"                      # 当事人陈述
    HEARSAY = "hearsay"                          # 传来证据


class SourceRelation(Enum):
    """来源关系"""
    NEUTRAL_OFFICIAL = "neutral_official"      # 中立官方机构
    NEUTRAL_THIRD = "neutral_third"            # 无利害关系第三方
    PROFESSIONAL = "professional"              # 专业机构
    GENERAL_WITNESS = "general_witness"        # 一般证人
    SELF_PARTY = "self_party"                  # 本方当事人
    OPPOSING_PARTY = "opposing_party"          # 对方当事人（自认）
    INTERESTED = "interested"                  # 利害关系方


class CorroborationLevel(Enum):
    """印证程度"""
    MULTI_SOURCE = "multi_source"      # 独立多源印证
    CHAIN_COMPLETE = "chain_complete"  # 证据链完整
    PARTIAL = "partial"                # 部分印证
    ISOLATED = "isolated"              # 孤证
    CONFLICTING = "conflicting"        # 与其他证据矛盾


@dataclass
class Source:
    """来源对象"""
    id: str
    type: SourceType
    relation: SourceRelation
    party: Optional[str] = None


@dataclass
class Evidence:
    """证据对象"""
    id: str
    form: EvidenceForm
    material_id: str
    is_original: bool = False


@dataclass
class CredibilityScore:
    """可信度评分"""
    score: int                          # 总分 (0-100)
    level: CredibilityLevel
    dimension_scores: Dict[str, int]    # 各维度得分
    adjustment_factors: List[str]       # 调整因子
    assessment_notes: List[str]         # 评估备注


@dataclass
class AssessmentResult:
    """评估结果"""
    fact_id: str
    credibility: CredibilityScore
    sources: List[Source]
    evidence: List[Evidence]


class CredibilityAssessor:
    """可信度评估器"""
    
    # 各维度满分（即规则文档中的"权重"），满分合计 100。
    # 总分 = 四个维度得分直接相加，不得再乘以 0.30/0.35/0.20/0.15
    # （各维度满分已是按权重折算后的分值，重复相乘会使总分上限跌到 27.5，
    #   导致任何事实都评不出"中"以上等级）。
    DIMENSION_MAX = {
        "source_count": 30,
        "evidence_form": 35,
        "source_relation": 20,
        "corroboration": 15
    }
    
    # 来源数量评分
    SOURCE_COUNT_SCORES = {
        SourceType.MULTI_PARTY: 30,
        SourceType.DUAL_PARTY: 25,
        SourceType.SINGLE_PARTY_THIRD: 22,
        SourceType.SINGLE_PARTY: 15,
        SourceType.UNKNOWN: 5
    }
    
    # 证据形式评分
    EVIDENCE_FORM_SCORES = {
        EvidenceForm.ORIGINAL_DOCUMENT: 35,
        EvidenceForm.NOTARIZED: 35,
        EvidenceForm.ELECTRONIC_ORIGINAL: 32,
        EvidenceForm.COPY: 25,
        EvidenceForm.ELECTRONIC_SNAPSHOT: 22,
        EvidenceForm.WITNESS: 20,
        EvidenceForm.STATEMENT: 15,
        EvidenceForm.HEARSAY: 10
    }
    
    # 来源关系评分
    SOURCE_RELATION_SCORES = {
        SourceRelation.NEUTRAL_OFFICIAL: 20,
        SourceRelation.NEUTRAL_THIRD: 18,
        SourceRelation.PROFESSIONAL: 16,
        SourceRelation.GENERAL_WITNESS: 14,
        SourceRelation.SELF_PARTY: 12,
        SourceRelation.OPPOSING_PARTY: 10,
        SourceRelation.INTERESTED: 8
    }
    
    # 印证程度评分
    CORROBORATION_SCORES = {
        CorroborationLevel.MULTI_SOURCE: 15,
        CorroborationLevel.CHAIN_COMPLETE: 13,
        CorroborationLevel.PARTIAL: 10,
        CorroborationLevel.ISOLATED: 6,
        CorroborationLevel.CONFLICTING: 2
    }
    
    # 调整因子（键 → (名称, 调整值)），与 rules/credibility-framework.md「调整因子」表一致。
    # admission 与 conflict 可由输入自动识别，其余因子由调用方经 adjustment_flags 显式给出。
    ADJUSTMENT_FACTORS = {
        "admission": ("对方自认", 10),
        "estoppel": ("违反禁反言", 8),
        "plausible": ("明显符合常理", 5),
        "self_contradiction": ("前后矛盾", -10),
        "implausible": ("明显不合常理", -8),
        "conflict": ("与书证或其他证据冲突", -15),
        "witness_evasion": ("证人回避质证", -12),
    }

    def assess_credibility(self,
                          fact_id: str,
                          sources: List[Source],
                          evidence: List[Evidence],
                          has_conflict: bool = False,
                          adjustment_flags: Optional[Dict[str, bool]] = None
                          ) -> AssessmentResult:
        """
        评估事实节点的可信度
        
        Args:
            fact_id: 事实节点ID
            sources: 来源列表
            evidence: 证据列表
            has_conflict: 是否存在冲突（按"与书证或其他证据冲突"扣 15 分）
            adjustment_flags: 调整因子显式开关，可选键见 ADJUSTMENT_FACTORS；
                "admission" 显式给出时优先于按来源关系自动识别
        
        Returns:
            评估结果对象
        """
        # 计算各维度得分
        source_count_score = self._calc_source_count_score(sources)
        evidence_form_score = self._calc_evidence_form_score(evidence)
        source_relation_score = self._calc_source_relation_score(sources)
        corroboration_score = self._calc_corroboration_score(sources, evidence, has_conflict)
        
        # 计算总分：四个维度得分直接相加（各维度满分 30/35/20/15，合计 100）
        raw_score = (
            source_count_score +
            evidence_form_score +
            source_relation_score +
            corroboration_score
        )
        
        # 应用调整因子
        final_score, adjustments = self._apply_adjustments(
            int(round(raw_score)), sources, evidence, has_conflict,
            adjustment_flags
        )
        
        # 确定等级
        level = self._get_credibility_level(final_score)
        
        # 生成评估备注
        notes = self._generate_notes(sources, evidence, adjustments)
        
        credibility_score = CredibilityScore(
            score=final_score,
            level=level,
            dimension_scores={
                "source_count": source_count_score,
                "evidence_form": evidence_form_score,
                "source_relation": source_relation_score,
                "corroboration": corroboration_score
            },
            adjustment_factors=adjustments,
            assessment_notes=notes
        )
        
        return AssessmentResult(
            fact_id=fact_id,
            credibility=credibility_score,
            sources=sources,
            evidence=evidence
        )
    
    def _calc_source_count_score(self, sources: List[Source]) -> int:
        """计算来源数量得分"""
        if not sources:
            return self.SOURCE_COUNT_SCORES[SourceType.UNKNOWN]
        
        # 根据来源方数量确定类型
        parties = set(s.party for s in sources if s.party)
        litigants = set(
            s.party for s in sources
            if s.party and s.relation in (
                SourceRelation.SELF_PARTY, SourceRelation.OPPOSING_PARTY
            )
        )
        
        if len(parties) >= 3:
            return self.SOURCE_COUNT_SCORES[SourceType.MULTI_PARTY]
        elif len(litigants) >= 2:
            return self.SOURCE_COUNT_SCORES[SourceType.DUAL_PARTY]
        elif len(parties) == 2:
            # 一方当事人 + 另一来源（第三方）
            return self.SOURCE_COUNT_SCORES[SourceType.SINGLE_PARTY_THIRD]
        else:
            return self.SOURCE_COUNT_SCORES[SourceType.SINGLE_PARTY]
    
    def _calc_evidence_form_score(self, evidence: List[Evidence]) -> int:
        """计算证据形式得分"""
        if not evidence:
            return 0
        
        # 取最高分的证据形式
        best_score = 0
        for e in evidence:
            score = self.EVIDENCE_FORM_SCORES.get(e.form, 0)
            if e.is_original:
                score = min(35, score + 3)  # 原件加分
            best_score = max(best_score, score)
        
        return best_score
    
    def _calc_source_relation_score(self, sources: List[Source]) -> int:
        """计算来源关系得分"""
        if not sources:
            return 0
        
        # 取最高分的来源关系
        best_score = 0
        for s in sources:
            score = self.SOURCE_RELATION_SCORES.get(s.relation, 0)
            best_score = max(best_score, score)
        
        return best_score
    
    def _calc_corroboration_score(self, 
                                   sources: List[Source], 
                                   evidence: List[Evidence],
                                   has_conflict: bool) -> int:
        """计算印证程度得分"""
        if has_conflict:
            return self.CORROBORATION_SCORES[CorroborationLevel.CONFLICTING]
        
        # 根据来源数量和证据情况判断
        source_count = len(set(s.party for s in sources if s.party))
        evidence_count = len(evidence)
        
        if source_count >= 3:
            return self.CORROBORATION_SCORES[CorroborationLevel.MULTI_SOURCE]
        elif evidence_count >= 3:
            return self.CORROBORATION_SCORES[CorroborationLevel.CHAIN_COMPLETE]
        elif source_count >= 2 or evidence_count >= 2:
            return self.CORROBORATION_SCORES[CorroborationLevel.PARTIAL]
        else:
            return self.CORROBORATION_SCORES[CorroborationLevel.ISOLATED]
    
    def _apply_adjustments(self,
                          raw_score: int,
                          sources: List[Source],
                          evidence: List[Evidence],
                          has_conflict: bool,
                          adjustment_flags: Optional[Dict[str, bool]] = None
                          ) -> tuple:
        """应用调整因子"""
        flags = dict(adjustment_flags or {})
        adjustments = []
        score = raw_score

        # 增强因子
        # 对方自认：显式开关优先，否则按来源关系自动识别
        admission = flags.get("admission")
        if admission is None:
            admission = any(
                s.relation == SourceRelation.OPPOSING_PARTY for s in sources
            )
        if admission:
            name, delta = self.ADJUSTMENT_FACTORS["admission"]
            score += delta
            adjustments.append(f"{name}({delta:+d})")
        for key in ("estoppel", "plausible"):
            if flags.get(key):
                name, delta = self.ADJUSTMENT_FACTORS[key]
                score += delta
                adjustments.append(f"{name}({delta:+d})")

        # 减损因子
        if has_conflict or flags.get("conflict"):
            name, delta = self.ADJUSTMENT_FACTORS["conflict"]
            score += delta
            adjustments.append(f"{name}({delta:+d})")
        for key in ("self_contradiction", "implausible", "witness_evasion"):
            if flags.get(key):
                name, delta = self.ADJUSTMENT_FACTORS[key]
                score += delta
                adjustments.append(f"{name}({delta:+d})")

        # 未知键不静默吞掉，记入调整因子列表供调用方排查
        for key in sorted(set(flags) - set(self.ADJUSTMENT_FACTORS)):
            adjustments.append(f"未知调整因子已忽略: {key}")

        # 确保分数在有效范围内
        score = max(0, min(100, score))
        
        return score, adjustments
    
    def _get_credibility_level(self, score: int) -> CredibilityLevel:
        """根据分数确定可信度等级"""
        if score >= 80:
            return CredibilityLevel.HIGH
        elif score >= 50:
            return CredibilityLevel.MEDIUM
        elif score >= 20:
            return CredibilityLevel.LOW
        else:
            return CredibilityLevel.UNVERIFIED
    
    def _generate_notes(self, 
                       sources: List[Source], 
                       evidence: List[Evidence],
                       adjustments: List[str]) -> List[str]:
        """生成评估备注"""
        notes = []
        
        # 来源情况
        parties = set(s.party for s in sources if s.party)
        if len(parties) >= 2:
            notes.append(f"多方确认: {len(parties)}方")
        else:
            notes.append("单方主张")
        
        # 证据情况
        if evidence:
            original_count = sum(1 for e in evidence if e.is_original)
            notes.append(f"证据: {len(evidence)}项，其中原件{original_count}项")
        else:
            notes.append("无证据支撑")
        
        # 调整因子
        if adjustments:
            notes.extend(adjustments)
        
        return notes


def assess_credibility(fact_data: Dict) -> Dict:
    """
    外部调用接口
    
    Args:
        fact_data: 包含 fact_id, sources, evidence, has_conflict 的字典；
            可选 adjustment_flags（键见 CredibilityAssessor.ADJUSTMENT_FACTORS）
    
    Returns:
        评估结果字典
    """
    # 转换输入
    raw_sources = fact_data.get("sources", []) or []
    valid_types = [t.value for t in SourceType]
    invalid_types = sorted(
        {str(s.get("type")) for s in raw_sources
         if s.get("type") is not None and s.get("type") not in valid_types}
    )
    if invalid_types:
        raise ValueError("sources.type 取值非法: " + ", ".join(invalid_types))
    sources = [
        Source(
            id=s.get("id", ""),
            type=SourceType(s.get("type", "single_party")),
            relation=SourceRelation(s.get("relation", "self_party")),
            party=s.get("party")
        )
        for s in raw_sources
    ]
    
    evidence = [
        Evidence(
            id=e.get("id", ""),
            form=EvidenceForm(e.get("form", "statement")),
            material_id=e.get("material_id", ""),
            is_original=e.get("is_original", False)
        )
        for e in fact_data.get("evidence", []) or []
    ]
    
    # 执行评估
    assessor = CredibilityAssessor()
    result = assessor.assess_credibility(
        fact_id=fact_data.get("fact_id", ""),
        sources=sources,
        evidence=evidence,
        has_conflict=fact_data.get("has_conflict", False),
        adjustment_flags=fact_data.get("adjustment_flags")
    )
    
    # 转换为字典返回
    return {
        "fact_id": result.fact_id,
        "credibility": {
            "score": result.credibility.score,
            "level": result.credibility.level.value,
            "dimension_scores": result.credibility.dimension_scores,
            "adjustment_factors": result.credibility.adjustment_factors,
            "assessment_notes": result.credibility.assessment_notes
        },
        "sources_count": len(result.sources),
        "evidence_count": len(result.evidence)
    }


def batch_assess(facts_data: List[Dict]) -> List[Dict]:
    """
    批量评估接口
    
    Args:
        facts_data: 事实数据列表
    
    Returns:
        评估结果列表
    """
    return [assess_credibility(f) for f in facts_data]


# 自测：python credibility_assessor.py
if __name__ == "__main__":
    def _src(sid, relation, party):
        return {"id": sid, "relation": relation, "party": party}

    # 用例1：双方确认 + 合同原件 + 对方来源（自认）→ 25+35+12+10+10 = 92 高可信
    case_dual_party = {
        "fact_id": "FN-001",
        "sources": [
            _src("S001", "self_party", "原告"),
            _src("S002", "opposing_party", "被告")
        ],
        "evidence": [
            {"id": "E001", "form": "original_document",
             "material_id": "M001", "is_original": True}
        ],
        "has_conflict": False
    }

    # 用例2：规则文档「示例2」单方主张 + 两份电子截图 + 部分印证 → 15+22+12+10 = 59 中等
    case_single_party = {
        "fact_id": "FN-002",
        "sources": [_src("S001", "self_party", "原告")],
        "evidence": [
            {"id": "E001", "form": "electronic_snapshot", "material_id": "M001"},
            {"id": "E002", "form": "electronic_snapshot", "material_id": "M002"}
        ]
    }

    # 用例3：来源不明且无证据 → 5+0+0+6 = 11 待核实
    case_unknown = {"fact_id": "FN-003", "sources": [], "evidence": []}

    # 用例4：用例1 存在冲突 → 25+35+12+2 = 74，+10-15 = 69 中等
    case_conflict = dict(case_dual_party, fact_id="FN-004", has_conflict=True)

    # 用例5：单方主张 + 中立第三方确认（22 档），证人回避质证
    # → 22+20+18+10 = 70，显式关闭自认，-12 = 58 中等
    case_with_third_party = {
        "fact_id": "FN-005",
        "sources": [
            _src("S001", "self_party", "原告"),
            _src("S002", "neutral_third", "证人王某")
        ],
        "evidence": [
            {"id": "E001", "form": "witness", "material_id": "M001"}
        ],
        "adjustment_flags": {"witness_evasion": True, "admission": False}
    }

    expectations = [
        (case_dual_party, 92, "high"),
        (case_single_party, 59, "medium"),
        (case_unknown, 11, "unverified"),
        (case_conflict, 69, "medium"),
        (case_with_third_party, 58, "medium")
    ]

    for fact, exp_score, exp_level in expectations:
        result = assess_credibility(fact)
        got = (result["credibility"]["score"], result["credibility"]["level"])
        print(f"{result['fact_id']}: score={got[0]} level={got[1]} "
              f"dims={result['credibility']['dimension_scores']} "
              f"adjust={result['credibility']['adjustment_factors']}")
        assert got == (exp_score, exp_level), (result["fact_id"], got, exp_score, exp_level)

    print("Credibility assessor self-test passed")
