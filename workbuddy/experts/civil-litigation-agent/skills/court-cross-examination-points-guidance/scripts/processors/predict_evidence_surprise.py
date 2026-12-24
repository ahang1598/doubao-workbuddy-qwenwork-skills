#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
质证要点生成 - 证据突袭预判处理器

功能：
1. 评估证据突袭风险等级
2. 预判可能的突袭场景
3. 生成风险指标分析
4. 提供预警提示

来源：legal-skill-optimizer 自动生成（impl-output-level=full）
模板：calculator_template.py
替代：skill.md Step 5 证据突袭预判
优先级：中
"""

import json
from typing import Dict, List, Any, Tuple
from datetime import datetime


class EvidenceSurprisePredictor:
    """证据突袭预判器"""
    
    # 风险指标权重
    RISK_WEIGHTS = {
        "evidence_list_completeness": 0.30,
        "disputed_issues_coverage": 0.25,
        "history_of_surprise": 0.20,
        "case_complexity": 0.15,
        "opponent_strategy": 0.10
    }
    
    # 突袭场景库
    SURPRISE_SCENARIOS = {
        "evidence_list_incomplete": {
            "name": "庭前突然提交关键证据",
            "description": "对方在开庭前1-2天突然提交关键证据",
            "risk_level": "high",
            "trigger": "evidence_list_completeness < 0.7"
        },
        "witness_surprise": {
            "name": "庭审中突然申请证人出庭",
            "description": "对方在庭审中突然申请证人出庭作证",
            "risk_level": "high",
            "trigger": "disputed_issues_coverage < 0.8"
        },
        "electronic_data_surprise": {
            "name": "庭审中突然提交电子数据证据",
            "description": "对方在庭审中突然提交电子数据且未提供原始载体",
            "risk_level": "high",
            "trigger": "history_of_surprise == true"
        },
        "claim_change": {
            "name": "庭审中突然变更诉讼请求",
            "description": "对方在庭审中突然变更诉讼请求或答辩意见",
            "risk_level": "high",
            "trigger": "case_complexity > 0.7"
        },
        "appraisal_surprise": {
            "name": "庭审中突然提交鉴定申请",
            "description": "对方在庭审中突然申请对关键证据进行鉴定",
            "risk_level": "medium",
            "trigger": "case_complexity > 0.5"
        }
    }
    
    def __init__(self):
        self.risk_score = 0.0
        self.risk_level = "low"
        self.anticipated_scenarios = []
    
    def predict(
        self,
        opponent_evidence: List[Dict],
        disputed_issues: List[str],
        case_type: str,
        case_indicators: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        预判证据突袭风险
        
        Args:
            opponent_evidence: 对方证据清单
            disputed_issues: 争议焦点列表
            case_type: 案件类型
            case_indicators: 案件指标（可选）
            
        Returns:
            风险评估结果
        """
        # 使用默认值
        if case_indicators is None:
            case_indicators = {}
        
        # 计算各项指标
        indicators = self._calculate_indicators(
            opponent_evidence,
            disputed_issues,
            case_type,
            case_indicators
        )
        
        # 计算风险分数
        self.risk_score = self._calculate_risk_score(indicators)
        
        # 确定风险等级
        self.risk_level = self._determine_risk_level(self.risk_score)
        
        # 预判突袭场景
        self.anticipated_scenarios = self._predict_scenarios(indicators)
        
        # 生成风险指标列表
        risk_indicators_list = self._generate_risk_indicators_list(indicators)
        
        return {
            "risk_level": self.risk_level,
            "risk_score": round(self.risk_score, 2),
            "indicators": indicators,
            "anticipated_scenarios": self.anticipated_scenarios,
            "risk_indicators": risk_indicators_list,
            "assessment_time": datetime.now().isoformat()
        }
    
    def _calculate_indicators(
        self,
        opponent_evidence: List[Dict],
        disputed_issues: List[str],
        case_type: str,
        case_indicators: Dict[str, Any]
    ) -> Dict[str, Any]:
        """计算各项指标"""
        indicators = {}
        
        # 1. 证据清单完整性 (0-1)
        evidence_count = len(opponent_evidence)
        expected_evidence = self._estimate_expected_evidence(case_type, disputed_issues)
        completeness = min(1.0, evidence_count / max(1, expected_evidence))
        indicators["evidence_list_completeness"] = round(completeness, 2)
        
        # 2. 争议焦点匹配度 (0-1)
        covered_issues = self._count_covered_issues(opponent_evidence, disputed_issues)
        coverage = covered_issues / max(1, len(disputed_issues))
        indicators["disputed_issues_coverage"] = round(coverage, 2)
        
        # 3. 历史行为模式 (布尔值转0-1)
        has_history = case_indicators.get("history_of_surprise", False)
        indicators["history_of_surprise"] = 1.0 if has_history else 0.0
        
        # 4. 案件复杂度 (0-1)
        complexity = self._assess_case_complexity(case_type, disputed_issues, evidence_count)
        indicators["case_complexity"] = round(complexity, 2)
        
        # 5. 对方诉讼策略 (字符串转0-1)
        strategy = case_indicators.get("opponent_strategy", "balanced")
        strategy_score = {"aggressive": 1.0, "balanced": 0.5, "defensive": 0.2}
        indicators["opponent_strategy"] = strategy_score.get(strategy, 0.5)
        
        return indicators
    
    def _estimate_expected_evidence(self, case_type: str, disputed_issues: List[str]) -> int:
        """估算预期证据数量"""
        base_count = 3  # 基础证据数
        
        # 根据案件类型调整
        case_multipliers = {
            "合同纠纷": 2,
            "侵权纠纷": 3,
            "劳动争议": 2
        }
        multiplier = case_multipliers.get(case_type, 2)
        
        # 根据争议焦点数量调整
        issues_count = len(disputed_issues) if disputed_issues else 1
        
        return base_count * multiplier + issues_count
    
    def _count_covered_issues(
        self,
        opponent_evidence: List[Dict],
        disputed_issues: List[str]
    ) -> int:
        """计算被证据覆盖的争议焦点数"""
        if not disputed_issues:
            return 0
        
        covered = 0
        for issue in disputed_issues:
            # 简化判断：检查是否有证据的证明目的包含争议焦点关键词
            for evidence in opponent_evidence:
                proof_purpose = evidence.get("proof_purpose", "")
                if any(keyword in proof_purpose for keyword in issue.split()[:2]):
                    covered += 1
                    break
        
        return covered
    
    def _assess_case_complexity(
        self,
        case_type: str,
        disputed_issues: List[str],
        evidence_count: int
    ) -> float:
        """评估案件复杂度"""
        complexity = 0.5  # 基础复杂度
        
        # 根据案件类型调整
        type_complexity = {
            "合同纠纷": 0.6,
            "侵权纠纷": 0.7,
            "劳动争议": 0.5
        }
        complexity = type_complexity.get(case_type, 0.5)
        
        # 根据争议焦点数量调整
        issues_count = len(disputed_issues) if disputed_issues else 1
        if issues_count > 3:
            complexity += 0.1
        
        # 根据证据数量调整
        if evidence_count > 10:
            complexity += 0.1
        elif evidence_count < 3:
            complexity -= 0.1
        
        return min(1.0, max(0.0, complexity))
    
    def _calculate_risk_score(self, indicators: Dict[str, Any]) -> float:
        """计算风险分数"""
        score = 0.0
        
        # 证据清单完整性（反向计分）
        if indicators["evidence_list_completeness"] < 0.7:
            score += (1 - indicators["evidence_list_completeness"]) * self.RISK_WEIGHTS["evidence_list_completeness"]
        
        # 争议焦点匹配度（反向计分）
        if indicators["disputed_issues_coverage"] < 0.8:
            score += (1 - indicators["disputed_issues_coverage"]) * self.RISK_WEIGHTS["disputed_issues_coverage"]
        
        # 历史行为模式
        score += indicators["history_of_surprise"] * self.RISK_WEIGHTS["history_of_surprise"]
        
        # 案件复杂度
        score += indicators["case_complexity"] * self.RISK_WEIGHTS["case_complexity"]
        
        # 对方诉讼策略
        score += indicators["opponent_strategy"] * self.RISK_WEIGHTS["opponent_strategy"]
        
        return score
    
    def _determine_risk_level(self, risk_score: float) -> str:
        """确定风险等级"""
        if risk_score >= 0.6:
            return "🔴高风险"
        elif risk_score >= 0.3:
            return "🟡中风险"
        else:
            return "🟢低风险"
    
    def _predict_scenarios(self, indicators: Dict[str, Any]) -> List[Dict]:
        """预判突袭场景"""
        scenarios = []
        
        # 证据清单不完整 → 可能庭前提交关键证据
        if indicators["evidence_list_completeness"] < 0.7:
            scenarios.append({
                "type": "庭前突然提交关键证据",
                "probability": "高",
                "impact": "可能导致无法充分准备质证",
                "preparation": "提前准备延期质证申请"
            })
        
        # 争议焦点覆盖不足 → 可能申请证人出庭
        if indicators["disputed_issues_coverage"] < 0.8:
            scenarios.append({
                "type": "庭审中突然申请证人出庭",
                "probability": "中",
                "impact": "证人证言可能影响关键事实认定",
                "preparation": "准备证人退庭申请和质询要点"
            })
        
        # 有突袭历史 → 可能电子数据突袭
        if indicators["history_of_surprise"] > 0.5:
            scenarios.append({
                "type": "庭审中突然提交电子数据证据",
                "probability": "高",
                "impact": "电子数据真实性难以当庭核实",
                "preparation": "准备要求原始载体和延期质证申请"
            })
        
        # 案件复杂 → 可能变更诉讼请求
        if indicators["case_complexity"] > 0.7:
            scenarios.append({
                "type": "庭审中突然变更诉讼请求或答辩意见",
                "probability": "中",
                "impact": "需要重新准备答辩/反驳",
                "preparation": "准备延期审理申请"
            })
        
        # 对方激进 → 可能提交鉴定申请
        if indicators["opponent_strategy"] > 0.7:
            scenarios.append({
                "type": "庭审中突然提交鉴定申请",
                "probability": "中",
                "impact": "延长审理周期，增加诉讼成本",
                "preparation": "准备审查鉴定必要性和程序合法性"
            })
        
        return scenarios
    
    def _generate_risk_indicators_list(self, indicators: Dict[str, Any]) -> List[str]:
        """生成风险指标列表"""
        risk_list = []
        
        if indicators["evidence_list_completeness"] < 0.7:
            risk_list.append("对方证据清单不完整，存在证据缺口")
        
        if indicators["disputed_issues_coverage"] < 0.8:
            risk_list.append("部分争议焦点无相应证据支持")
        
        if indicators["history_of_surprise"] > 0.5:
            risk_list.append("对方有证据突袭历史")
        
        if indicators["case_complexity"] > 0.7:
            risk_list.append("案件复杂度高，变数较多")
        
        if indicators["opponent_strategy"] > 0.7:
            risk_list.append("对方采取激进诉讼策略")
        
        if not risk_list:
            risk_list.append("暂未发现明显风险指标")
        
        return risk_list


def main():
    """CLI入口"""
    import argparse
    
    parser = argparse.ArgumentParser(description="预判证据突袭风险")
    parser.add_argument("input_file", help="输入JSON文件路径")
    parser.add_argument("-o", "--output", help="输出结果文件路径")
    parser.add_argument("--case-type", required=True, help="案件类型")
    
    args = parser.parse_args()
    
    # 读取输入
    with open(args.input_file, 'r', encoding='utf-8') as f:
        input_data = json.load(f)
    
    # 预判
    predictor = EvidenceSurprisePredictor()
    result = predictor.predict(
        input_data.get("opponent_evidence", []),
        input_data.get("disputed_issues", []),
        args.case_type,
        input_data.get("case_indicators", {})
    )
    
    # 输出结果
    output_json = json.dumps(result, ensure_ascii=False, indent=2)
    
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            f.write(output_json)
        print(f"预判结果已保存: {args.output}")
    else:
        print(output_json)


if __name__ == "__main__":
    main()
