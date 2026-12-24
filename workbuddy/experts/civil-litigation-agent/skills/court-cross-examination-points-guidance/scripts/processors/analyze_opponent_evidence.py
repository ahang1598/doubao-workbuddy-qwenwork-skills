#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
质证要点生成 - 对方证据分析处理器

功能：
1. 对对方证据进行三性分析（真实性/合法性/关联性）
2. 评估证明力
3. 生成质证要点和攻击策略
4. 标注优先级

来源：legal-skill-optimizer 自动生成（impl-output-level=full）
模板：rule_engine_template.py
替代：skill.md Step 3 对方证据分析
优先级：高
"""

import json
from typing import Dict, List, Any
from datetime import datetime


class OpponentEvidenceAnalyzer:
    """对方证据分析器"""
    
    # 证据类型与质证重点映射
    EVIDENCE_TYPE_FOCUS = {
        "书证": {
            "authenticity_checks": ["原件", "签名", "印章", "时间", "完整性"],
            "legality_checks": ["获取方式", "形式要件"],
            "common_weaknesses": ["非原件", "签名存疑", "印章模糊"]
        },
        "电子数据": {
            "authenticity_checks": ["原始载体", "数据完整性", "时间戳", "哈希值"],
            "legality_checks": ["获取方式", "隐私权"],
            "common_weaknesses": ["无原始载体", "数据片段", "时间戳中断"]
        },
        "证人证言": {
            "authenticity_checks": ["出庭情况", "利害关系", "证言一致性"],
            "legality_checks": ["作证程序", "诱导威胁"],
            "common_weaknesses": ["未出庭", "有利害关系", "证言矛盾"]
        },
        "鉴定意见": {
            "authenticity_checks": ["机构资质", "鉴定人资格", "方法可靠性"],
            "legality_checks": ["委托程序", "材料质证"],
            "common_weaknesses": ["超范围", "方法不科学"]
        },
        "物证": {
            "authenticity_checks": ["原物", "特征", "来源", "保管"],
            "legality_checks": ["提取程序", "保管程序"],
            "common_weaknesses": ["非原物", "污染", "保管不当"]
        },
        "勘验笔录": {
            "authenticity_checks": ["勘验程序", "内容完整性", "人员资格"],
            "legality_checks": ["程序合法性", "形式要件"],
            "common_weaknesses": ["程序违法", "内容遗漏"]
        }
    }
    
    # 案件类型特殊规则
    CASE_TYPE_RULES = {
        "合同纠纷": {
            "focus": ["合同真实性", "条款解释", "履行证明"],
            "special_checks": ["格式条款", "电子合同效力"]
        },
        "侵权纠纷": {
            "focus": ["侵权事实", "损害结果", "因果关系"],
            "special_checks": ["损害证明", "过错程度"]
        },
        "劳动争议": {
            "focus": ["用工关系", "工资支付", "解除原因"],
            "special_checks": ["举证责任倒置"]
        }
    }
    
    def __init__(self, case_type: str, user_role: str):
        self.case_type = case_type
        self.user_role = user_role
        self.cross_points = []
    
    def analyze(self, opponent_evidence: List[Dict]) -> List[Dict]:
        """
        分析对方证据
        
        Args:
            opponent_evidence: 对方证据清单
            
        Returns:
            质证要点列表
        """
        self.cross_points = []
        
        for evidence in opponent_evidence:
            cross_point = self._analyze_single_evidence(evidence)
            self.cross_points.append(cross_point)
        
        # 按优先级排序
        self.cross_points.sort(key=lambda x: self._priority_sort_key(x["priority"]))
        
        return self.cross_points
    
    def _analyze_single_evidence(self, evidence: Dict) -> Dict:
        """分析单个证据"""
        evidence_type = evidence.get("evidence_type", "其他")
        proof_purpose = evidence.get("proof_purpose", "")
        
        # 执行三性分析
        authenticity = self._analyze_authenticity(evidence)
        legality = self._analyze_legality(evidence)
        relevance = self._analyze_relevance(evidence)
        
        # 评估证明力
        probative_value = self._assess_probative_value(
            evidence, authenticity, legality, relevance
        )
        
        # 生成攻击策略
        attack_strategy = self._generate_attack_strategy(
            evidence, authenticity, probative_value
        )
        
        # 确定优先级
        priority = self._determine_priority(
            evidence, probative_value, proof_purpose
        )
        
        return {
            "evidence_id": evidence.get("evidence_id", ""),
            "evidence_name": evidence.get("evidence_name", ""),
            "evidence_type": evidence_type,
            "proof_purpose": proof_purpose,
            "priority": priority,
            "cross_analysis": {
                "authenticity": authenticity,
                "legality": legality,
                "relevance": relevance,
                "probative_value": probative_value
            },
            "attack_strategy": attack_strategy
        }
    
    def _analyze_authenticity(self, evidence: Dict) -> Dict:
        """分析真实性"""
        evidence_type = evidence.get("evidence_type", "其他")
        
        # 获取该类型证据的审查要点
        type_config = self.EVIDENCE_TYPE_FOCUS.get(evidence_type, {})
        checks = type_config.get("authenticity_checks", [])
        common_weaknesses = type_config.get("common_weaknesses", [])
        
        # 基于证据特征分析真实性（简化版规则引擎）
        status = "存疑"  # 默认存疑，需律师确认
        points = []
        questions = []
        counter_evidence = []
        
        if evidence_type == "书证":
            points = [
                "需核实是否为原件",
                "需核实签名/印章真实性",
                "需核实合同形成时间"
            ]
            questions = [
                "请出示该证据原件",
                "请说明签名人的身份和授权情况",
                "请说明该合同的形成时间和背景"
            ]
            counter_evidence = ["如有反驳证据，可质疑签名/印章真实性"]
            
        elif evidence_type == "电子数据":
            points = [
                "需核实原始载体",
                "需核实数据完整性",
                "需核实时间戳真实性"
            ]
            questions = [
                "请提供原始手机/电脑载体进行核对",
                "请说明电子数据的完整提取过程",
                "请解释是否存在删减或修改"
            ]
            counter_evidence = ["可申请电子数据司法鉴定"]
            
        elif evidence_type == "证人证言":
            points = [
                "需核实证人出庭情况",
                "需核实证人与当事人关系",
                "需核实证言真实性"
            ]
            questions = [
                "请说明证人与当事人的关系",
                "证言是否为证人亲身感知",
                "证人是否愿意出庭作证"
            ]
            counter_evidence = ["可申请证人出庭接受质询"]
            
        elif evidence_type == "鉴定意见":
            points = [
                "需核实鉴定机构资质",
                "需核实鉴定人资格",
                "需核实鉴定方法科学性"
            ]
            questions = [
                "请提供鉴定机构和鉴定人的资质证明",
                "请说明鉴定方法是否符合行业标准",
                "鉴定材料是否经过质证"
            ]
            counter_evidence = ["如存在程序问题，可申请重新鉴定"]
        
        else:
            points = ["需核实证据真实性"]
            questions = ["请说明该证据的来源和形成过程"]
        
        return {
            "status": status,
            "points": points,
            "questions": questions,
            "counter_evidence": counter_evidence
        }
    
    def _analyze_legality(self, evidence: Dict) -> Dict:
        """分析合法性"""
        evidence_type = evidence.get("evidence_type", "其他")
        
        points = []
        
        # 通用合法性审查
        points.append("需核实证据获取方式是否合法")
        points.append("需核实是否侵犯他人合法权益")
        
        if evidence_type == "电子数据":
            points.append("需核实是否符合《电子签名法》《网络安全法》规定")
        elif evidence_type == "证人证言":
            points.append("需核实作证程序是否合法")
        elif evidence_type == "鉴定意见":
            points.append("需核实鉴定程序是否符合规范")
        
        return {
            "status": "需审查",
            "points": points,
            "questions": [],
            "counter_evidence": []
        }
    
    def _analyze_relevance(self, evidence: Dict) -> Dict:
        """分析关联性"""
        proof_purpose = evidence.get("proof_purpose", "")
        
        points = [
            f"需核实与'{proof_purpose}'的关联程度",
            "需核实与争议焦点的关联性"
        ]
        
        return {
            "status": "需审查",
            "points": points,
            "questions": [
                f"该证据如何证明'{proof_purpose}'？",
                "该证据与本案争议焦点有何关联？"
            ],
            "counter_evidence": []
        }
    
    def _assess_probative_value(
        self,
        evidence: Dict,
        authenticity: Dict,
        legality: Dict,
        relevance: Dict
    ) -> Dict:
        """评估证明力"""
        evidence_type = evidence.get("evidence_type", "其他")
        
        # 基础评分
        score = 50  # 中等证明力起点
        factors = []
        
        # 根据证据类型调整
        if evidence_type == "书证":
            score += 10
            factors.append("书证通常具有较强的证明力")
        elif evidence_type == "电子数据":
            score -= 10
            factors.append("电子数据真实性易受质疑")
        elif evidence_type == "证人证言":
            score -= 15
            factors.append("证人证言证明力相对较弱")
        elif evidence_type == "鉴定意见":
            score += 15
            factors.append("鉴定意见通常具有较强证明力")
        
        # 根据三性状态调整
        if authenticity["status"] == "存疑":
            score -= 20
            factors.append("真实性存疑，影响证明力")
        
        # 确定证明力等级
        if score >= 70:
            strength = "强"
        elif score >= 40:
            strength = "中"
        else:
            strength = "弱"
        
        return {
            "strength": strength,
            "score": max(0, min(100, score)),
            "analysis": f"该证据证明力为{strength}，主要基于证据类型和相关性",
            "key_factors": factors
        }
    
    def _generate_attack_strategy(
        self,
        evidence: Dict,
        authenticity: Dict,
        probative_value: Dict
    ) -> str:
        """生成攻击策略"""
        strategy_parts = []
        
        # 真实性攻击
        if authenticity["status"] == "存疑":
            strategy_parts.append("重点攻击真实性")
            if evidence.get("evidence_type") == "书证":
                strategy_parts.append("申请笔迹/印章鉴定")
            elif evidence.get("evidence_type") == "电子数据":
                strategy_parts.append("要求提供原始载体")
        
        # 证明力攻击
        if probative_value["strength"] in ["中", "弱"]:
            strategy_parts.append("质疑证明力")
        
        # 原告/被告视角差异
        if self.user_role == "defendant":
            strategy_parts.append("关注举证责任")
        
        return "；".join(strategy_parts) if strategy_parts else "标准质证"
    
    def _determine_priority(
        self,
        evidence: Dict,
        probative_value: Dict,
        proof_purpose: str
    ) -> str:
        """确定优先级"""
        # 关键证据特征
        is_key_evidence = any([
            "合同" in proof_purpose,
            "付款" in proof_purpose,
            "交付" in proof_purpose,
            "违约" in proof_purpose,
            probative_value["strength"] == "强"
        ])
        
        if is_key_evidence:
            return "🔴高"
        elif probative_value["strength"] == "中":
            return "🟡中"
        else:
            return "🟢低"
    
    def _priority_sort_key(self, priority: str) -> int:
        """优先级排序键"""
        priority_map = {"🔴高": 0, "🟡中": 1, "🟢低": 2}
        return priority_map.get(priority, 3)


def main():
    """CLI入口"""
    import argparse
    
    parser = argparse.ArgumentParser(description="分析对方证据")
    parser.add_argument("input_file", help="输入JSON文件路径")
    parser.add_argument("-o", "--output", help="输出结果文件路径")
    parser.add_argument("--case-type", required=True, help="案件类型")
    parser.add_argument("--user-role", required=True, help="用户角色")
    
    args = parser.parse_args()
    
    # 读取输入
    with open(args.input_file, 'r', encoding='utf-8') as f:
        input_data = json.load(f)
    
    # 分析
    analyzer = OpponentEvidenceAnalyzer(args.case_type, args.user_role)
    result = analyzer.analyze(input_data.get("opponent_evidence", []))
    
    # 构建完整输出
    output = {
        "cross_points": result,
        "analysis_time": datetime.now().isoformat(),
        "case_type": args.case_type,
        "user_role": args.user_role,
        "total_evidence": len(result)
    }
    
    # 输出结果
    output_json = json.dumps(output, ensure_ascii=False, indent=2)
    
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            f.write(output_json)
        print(f"分析结果已保存: {args.output}")
    else:
        print(output_json)


if __name__ == "__main__":
    main()
