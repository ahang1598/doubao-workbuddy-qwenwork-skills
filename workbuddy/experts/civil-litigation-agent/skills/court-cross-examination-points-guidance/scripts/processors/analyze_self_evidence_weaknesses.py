#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
质证要点生成 - 己方证据弱点分析处理器

功能：
1. 分析己方证据可能存在的弱点
2. 预测对方可能的攻击方向
3. 生成应对策略和解释口径
4. 提供备用方案

来源：legal-skill-optimizer 自动生成（impl-output-level=full）
模板：rule_engine_template.py
替代：skill.md Step 4 己方证据弱点分析
优先级：高
"""

import json
from typing import Dict, List, Any
from datetime import datetime


class SelfEvidenceWeaknessAnalyzer:
    """己方证据弱点分析器"""
    
    # 弱点类型定义
    WEAKNESS_TYPES = {
        "证明力不足": {
            "indicators": ["间接证据", "孤证", "证据链不完整"],
            "risk_level": "🔴高",
            "counter_attack_prediction": "对方可能质疑证据链完整性"
        },
        "真实性存疑": {
            "indicators": ["非原件", "签名瑕疵", "印章模糊"],
            "risk_level": "🟡中",
            "counter_attack_prediction": "对方可能申请鉴定或要求提供原件"
        },
        "合法性风险": {
            "indicators": ["获取方式瑕疵", "程序违法"],
            "risk_level": "🔴高",
            "counter_attack_prediction": "对方可能申请排除该证据"
        },
        "关联性弱": {
            "indicators": ["与待证事实关联度低", "间接关联"],
            "risk_level": "🟢低",
            "counter_attack_prediction": "对方可能质疑证据与案件的相关性"
        }
    }
    
    # 应对策略库
    DEFENSE_STRATEGIES = {
        "证明力不足": [
            {
                "strategy": "补充证据",
                "actions": ["寻找补强证据", "完善证据链", "提供间接证据组合"]
            },
            {
                "strategy": "解释口径",
                "explanation": "虽然该证据为间接证据，但与其他证据相互印证，足以证明待证事实"
            }
        ],
        "真实性存疑": [
            {
                "strategy": "说明瑕疵原因",
                "actions": ["提供瑕疵说明", "提供佐证材料", "解释形成过程"]
            },
            {
                "strategy": "准备解释口径",
                "explanation": "该证据虽存在瑕疵，但不影响其真实性和证明力"
            }
        ],
        "合法性风险": [
            {
                "strategy": "说明获取背景",
                "actions": ["说明获取必要性", "引用合法依据", "提供程序补正材料"]
            },
            {
                "strategy": "合法性抗辩",
                "explanation": "该证据获取方式虽有瑕疵，但不影响证据的真实性和关联性"
            }
        ],
        "关联性弱": [
            {
                "strategy": "重新梳理证明目的",
                "actions": ["补充背景说明", "建立逻辑链条", "提供关联性解释"]
            }
        ]
    }
    
    def __init__(self, case_type: str, user_role: str):
        self.case_type = case_type
        self.user_role = user_role
        self.defense_table = []
    
    def analyze(self, self_evidence: List[Dict]) -> List[Dict]:
        """
        分析己方证据弱点
        
        Args:
            self_evidence: 己方证据清单
            
        Returns:
            应对策略列表
        """
        self.defense_table = []
        
        for evidence in self_evidence:
            defense_item = self._analyze_single_evidence(evidence)
            self.defense_table.append(defense_item)
        
        return self.defense_table
    
    def _analyze_single_evidence(self, evidence: Dict) -> Dict:
        """分析单个证据"""
        evidence_type = evidence.get("evidence_type", "其他")
        evidence_name = evidence.get("evidence_name", "")
        proof_purpose = evidence.get("proof_purpose", "")
        
        # 识别弱点
        weaknesses = self._identify_weaknesses(evidence)
        
        # 生成应对策略
        defense_strategies = self._generate_defense_strategies(weaknesses)
        
        # 生成备用方案
        backup_plan = self._generate_backup_plan(weaknesses, evidence)
        
        return {
            "evidence_id": evidence.get("evidence_id", ""),
            "evidence_name": evidence_name,
            "evidence_type": evidence_type,
            "proof_purpose": proof_purpose,
            "weaknesses": weaknesses,
            "defense_strategies": defense_strategies,
            "backup_plan": backup_plan
        }
    
    def _identify_weaknesses(self, evidence: Dict) -> List[Dict]:
        """识别弱点"""
        weaknesses = []
        evidence_type = evidence.get("evidence_type", "其他")
        
        # 基于证据类型识别常见弱点
        if evidence_type == "证人证言":
            weaknesses.append({
                "type": "证明力不足",
                "description": "证人证言证明力相对较弱，易受质疑",
                "risk_level": "🟡中",
                "counter_attack_prediction": "对方可能质疑证人与当事人的利害关系"
            })
        
        elif evidence_type == "电子数据":
            weaknesses.append({
                "type": "真实性存疑",
                "description": "电子数据易被篡改，真实性难以保证",
                "risk_level": "🟡中",
                "counter_attack_prediction": "对方可能要求提供原始载体并质疑数据完整性"
            })
        
        elif evidence_type == "书证":
            # 检查是否为复印件
            weaknesses.append({
                "type": "真实性存疑",
                "description": "如无法提供原件，真实性可能受到质疑",
                "risk_level": "🟡中",
                "counter_attack_prediction": "对方可能要求提供原件"
            })
        
        # 添加通用弱点分析
        weaknesses.append({
            "type": "关联性弱",
            "description": "需充分说明证据与待证事实的关联性",
            "risk_level": "🟢低",
            "counter_attack_prediction": "对方可能质疑证据与本案的关联性"
        })
        
        return weaknesses
    
    def _generate_defense_strategies(self, weaknesses: List[Dict]) -> List[Dict]:
        """生成应对策略"""
        strategies = []
        
        for weakness in weaknesses:
            weakness_type = weakness["type"]
            if weakness_type in self.DEFENSE_STRATEGIES:
                strategies.extend(self.DEFENSE_STRATEGIES[weakness_type])
        
        # 去重
        seen = set()
        unique_strategies = []
        for strategy in strategies:
            key = strategy["strategy"]
            if key not in seen:
                seen.add(key)
                unique_strategies.append(strategy)
        
        return unique_strategies
    
    def _generate_backup_plan(self, weaknesses: List[Dict], evidence: Dict) -> str:
        """生成备用方案"""
        backup_plans = []
        
        # 检查是否有高风险的弱点
        high_risk = any(w["risk_level"] == "🔴高" for w in weaknesses)
        
        if high_risk:
            backup_plans.append("准备备用证据，以防该证据被排除")
        
        # 证据类型特定的备用方案
        evidence_type = evidence.get("evidence_type", "其他")
        if evidence_type == "电子数据":
            backup_plans.append("如原始载体无法提供，准备其他佐证材料")
        elif evidence_type == "证人证言":
            backup_plans.append("准备书面证言作为备用，或寻找其他证人")
        
        backup_plans.append("准备详细的书面说明，解释证据的形成过程和证明目的")
        
        return "；".join(backup_plans) if backup_plans else "暂无特定备用方案"


def main():
    """CLI入口"""
    import argparse
    
    parser = argparse.ArgumentParser(description="分析己方证据弱点")
    parser.add_argument("input_file", help="输入JSON文件路径")
    parser.add_argument("-o", "--output", help="输出结果文件路径")
    parser.add_argument("--case-type", required=True, help="案件类型")
    parser.add_argument("--user-role", required=True, help="用户角色")
    
    args = parser.parse_args()
    
    # 读取输入
    with open(args.input_file, 'r', encoding='utf-8') as f:
        input_data = json.load(f)
    
    # 分析
    analyzer = SelfEvidenceWeaknessAnalyzer(args.case_type, args.user_role)
    result = analyzer.analyze(input_data.get("self_evidence", []))
    
    # 构建完整输出
    output = {
        "defense_table": result,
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
