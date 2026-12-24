#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
质证要点输出格式化脚本

功能：
1. 将质证要点JSON数据格式化为可读的Markdown文档
2. 支持导出为HTML格式
3. 支持自定义模板
"""

import json
import os
from datetime import datetime
from typing import Dict, List, Any


class CrossPointsFormatter:
    """质证要点格式化器"""
    
    def __init__(self, output_dir: str = "./output"):
        """
        初始化格式化器
        
        Args:
            output_dir: 输出目录
        """
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
    
    def format_to_markdown(self, data: Dict[str, Any]) -> str:
        """
        将质证要点数据格式化为Markdown文档
        
        Args:
            data: 质证要点数据
            
        Returns:
            Markdown文档内容
        """
        md_content = []
        data = self._normalize_keys(data)
        empty_note = "（本次输入未提供该部分数据，略）\n\n"
        
        # 标题
        md_content.append("# 民事一审质证要点清单\n")
        md_content.append(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        md_content.append(f"**案件类型**: {data.get('case_info', {}).get('case_type', '未指定')}\n")
        md_content.append(f"**用户角色**: {data.get('case_info', {}).get('user_role', '未指定')}\n\n")
        
        # 对方证据质证要点
        md_content.append("## 一、对方证据质证要点\n\n")
        if not data.get("opponent_evidence_cross_points"):
            md_content.append(empty_note)
        for idx, evidence in enumerate(data.get('opponent_evidence_cross_points', []), 1):
            md_content.append(f"### {idx}. {evidence['evidence_name']}（{evidence['evidence_type']}）\n\n")
            
            # 优先级
            priority = evidence.get('priority', '中')
            md_content.append(f"**质证优先级**: {priority}\n\n")
            
            # 三性分析
            cross_analysis = evidence.get('cross_analysis', {})
            
            # 真实性
            authenticity = cross_analysis.get('authenticity', {})
            md_content.append("#### 真实性质证\n\n")
            md_content.append(f"- **状态**: {authenticity.get('status', '无异议')}\n")
            
            if authenticity.get('points'):
                md_content.append("\n**质证要点**:\n")
                for point in authenticity['points']:
                    md_content.append(f"  - {point}\n")
            
            if authenticity.get('questions'):
                md_content.append("\n**质证提问**:\n")
                for question in authenticity['questions']:
                    md_content.append(f"  - {question}\n")
            
            if authenticity.get('counter_evidence'):
                md_content.append("\n**反证建议**:\n")
                for ce in authenticity['counter_evidence']:
                    md_content.append(f"  - {ce}\n")
            
            md_content.append("\n")
            
            # 合法性
            legality = cross_analysis.get('legality', {})
            md_content.append("#### 合法性质证\n\n")
            md_content.append(f"- **状态**: {legality.get('status', '合法')}\n")
            
            if legality.get('points'):
                md_content.append("\n**质证要点**:\n")
                for point in legality['points']:
                    md_content.append(f"  - {point}\n")
            
            md_content.append("\n")
            
            # 关联性
            relevance = cross_analysis.get('relevance', {})
            md_content.append("#### 关联性质证\n\n")
            md_content.append(f"- **状态**: {relevance.get('status', '相关')}\n")
            
            if relevance.get('points'):
                md_content.append("\n**质证要点**:\n")
                for point in relevance['points']:
                    md_content.append(f"  - {point}\n")
            
            md_content.append("\n")
            
            # 证明力
            probative_value = cross_analysis.get('probative_value', {})
            md_content.append("#### 证明力评估\n\n")
            md_content.append(f"- **证明力强度**: {probative_value.get('strength', '中')}\n")
            md_content.append(f"- **综合评价**: {probative_value.get('analysis', '证明力适中')}\n")
            
            if probative_value.get('key_factors'):
                md_content.append("\n**关键因素**:\n")
                for factor in probative_value['key_factors']:
                    md_content.append(f"  - {factor}\n")
            
            md_content.append("\n")
            
            # 攻击策略
            if evidence.get('attack_strategy'):
                md_content.append(f"**攻击策略**: {evidence['attack_strategy']}\n\n")
            
            md_content.append("---\n\n")
        
        # 己方证据应对策略
        md_content.append("## 二、己方证据应对策略\n\n")
        if not data.get("self_evidence_defense"):
            md_content.append(empty_note)
        for idx, evidence in enumerate(data.get('self_evidence_defense', []), 1):
            md_content.append(f"### {idx}. {evidence['evidence_name']}\n\n")
            
            # 弱点识别
            weaknesses = evidence.get('weaknesses', [])
            if weaknesses:
                md_content.append("#### 弱点识别\n\n")
                for weakness in weaknesses:
                    md_content.append(f"- **弱点类型**: {weakness['type']}\n")
                    md_content.append(f"  - **描述**: {weakness['description']}\n")
                    md_content.append(f"  - **风险等级**: {weakness['risk_level']}\n")
                    md_content.append(f"  - **对方可能攻击点**: {weakness.get('counter_attack_prediction', '暂无')}\n\n")
            
            # 应对策略
            defense_strategies = evidence.get('defense_strategies', [])
            if defense_strategies:
                md_content.append("#### 应对策略\n\n")
                for strategy in defense_strategies:
                    md_content.append(f"**策略**: {strategy['strategy']}\n\n")
                    
                    if strategy.get('actions'):
                        md_content.append("具体行动:\n")
                        for action in strategy['actions']:
                            md_content.append(f"  - {action}\n")
                        md_content.append("\n")
                    
                    if strategy.get('explanation'):
                        md_content.append(f"**解释口径**: {strategy['explanation']}\n\n")
            
            # 备用方案
            if evidence.get('backup_plan'):
                md_content.append(f"**备用方案**: {evidence['backup_plan']}\n\n")
            
            md_content.append("---\n\n")
        
        # 证据突袭预案
        surprise_plan = data.get('evidence_surprise_plan', {})
        md_content.append("## 三、证据突袭预案\n\n")
        if surprise_plan:
            
            risk_assessment = surprise_plan.get('risk_assessment', {})
            md_content.append("### 风险评估\n\n")
            md_content.append(f"- **风险等级**: {risk_assessment.get('risk_level', '低')}\n")
            
            if risk_assessment.get('indicators'):
                md_content.append("\n**风险指标**:\n")
                for indicator in risk_assessment['indicators']:
                    md_content.append(f"  - {indicator}\n")
            
            md_content.append("\n")
            
            # 预判突袭类型
            anticipated_types = surprise_plan.get('anticipated_surprise_types', [])
            if anticipated_types:
                md_content.append("### 预判突袭类型\n\n")
                for surprise_type in anticipated_types:
                    md_content.append(f"#### {surprise_type['type']}\n\n")
                    md_content.append(f"- **可能性**: {surprise_type['probability']}\n")
                    md_content.append(f"- **影响**: {surprise_type['impact']}\n\n")
                    
                    response_plan = surprise_type.get('response_plan', {})
                    
                    if response_plan.get('immediate_actions'):
                        md_content.append("**立即行动**:\n")
                        for action in response_plan['immediate_actions']:
                            md_content.append(f"  - {action}\n")
                        md_content.append("\n")
                    
                    if response_plan.get('cross_examination_points'):
                        md_content.append("**质证要点**:\n")
                        for point in response_plan['cross_examination_points']:
                            md_content.append(f"  - {point}\n")
                        md_content.append("\n")
                    
                    if response_plan.get('procedural_rights'):
                        md_content.append("**程序权利**:\n")
                        for right in response_plan['procedural_rights']:
                            md_content.append(f"  - {right}\n")
                        md_content.append("\n")
            
            # 一般应对策略
            general_strategies = surprise_plan.get('general_response_strategies', [])
            if general_strategies:
                md_content.append("### 一般应对策略\n\n")
                for strategy in general_strategies:
                    md_content.append(f"- {strategy}\n")
                md_content.append("\n")
        else:
            md_content.append(empty_note)
        
        # 质证顺序建议
        sequence = data.get('cross_examination_sequence', {})
        md_content.append("## 四、质证顺序建议\n\n")
        if sequence:
            
            recommended_order = sequence.get('recommended_order', [])
            if recommended_order:
                md_content.append("### 推荐质证顺序\n\n")
                for item in recommended_order:
                    md_content.append(f"{item['sequence']}. **{item['evidence_id']}** - {item['reason']}\n")
                md_content.append("\n")
            
            key_evidence = sequence.get('key_evidence_highlight', [])
            if key_evidence:
                md_content.append("### 重点证据提示\n\n")
                for item in key_evidence:
                    md_content.append(f"- **{item['evidence_id']}**: {item['importance']}\n")
                    md_content.append(f"  - {item['time_allocation']}\n")
                md_content.append("\n")
        else:
            md_content.append(empty_note)
        
        # 注意事项
        md_content.append("## 五、注意事项\n\n")
        md_content.append("1. 本清单仅供参考，请根据庭审实际情况灵活调整。\n")
        md_content.append("2. 遇到证据突袭时，充分利用程序权利（延期质证申请权、证据核实权等）。\n")
        md_content.append("3. 保持冷静，不要被突袭打乱阵脚。\n")
        md_content.append("4. 庭后及时提交书面质证意见和反驳证据。\n\n")
        
        return "".join(md_content)
    
    @staticmethod
    def _normalize_keys(data: Dict[str, Any]) -> Dict[str, Any]:
        """
        归一化各处理器 CLI 输出的顶层键名，使其与本格式化器读取的键一致
        
        - analyze_opponent_evidence.py 输出 cross_points / case_type / user_role
        - analyze_self_evidence_weaknesses.py 输出 defense_table
        - predict_evidence_surprise.py 输出扁平的 risk_level / risk_indicators / anticipated_scenarios
        """
        if not isinstance(data, dict):
            return {}

        d = dict(data)
        if not d.get("opponent_evidence_cross_points") and d.get("cross_points"):
            d["opponent_evidence_cross_points"] = d["cross_points"]
        if not d.get("self_evidence_defense") and d.get("defense_table"):
            d["self_evidence_defense"] = d["defense_table"]

        case_info = dict(d.get("case_info") or {})
        case_info.setdefault("case_type", d.get("case_type", "未指定"))
        case_info.setdefault("user_role", d.get("user_role", "未指定"))
        d["case_info"] = case_info

        if not d.get("evidence_surprise_plan") and (
            "risk_level" in d or "anticipated_scenarios" in d
        ):
            indicators = d.get("risk_indicators") or d.get("indicators") or []
            if isinstance(indicators, dict):
                indicators = [f"{k}：{v}" for k, v in indicators.items()]
            indicators = [i if isinstance(i, str) else json.dumps(i, ensure_ascii=False)
                          for i in indicators]
            anticipated = []
            for s in d.get("anticipated_scenarios") or []:
                if not isinstance(s, dict):
                    continue
                item = {
                    "type": s.get("type", ""),
                    "probability": s.get("probability", ""),
                    "impact": s.get("impact", ""),
                }
                if s.get("preparation"):
                    item["response_plan"] = {"immediate_actions": [s["preparation"]]}
                anticipated.append(item)
            d["evidence_surprise_plan"] = {
                "risk_assessment": {
                    "risk_level": d.get("risk_level", "低"),
                    "indicators": indicators,
                },
                "anticipated_surprise_types": anticipated,
            }
        return d

    def save_to_file(self, content: str, filename: str, format: str = "md"):
        """
        保存格式化内容到文件
        
        Args:
            content: 格式化内容
            filename: 文件名（不含扩展名）
            format: 文件格式（md/html）
        """
        filepath = os.path.join(self.output_dir, f"{filename}.{format}")
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"已保存文件: {filepath}")
        return filepath


def _load_sample_data() -> Dict[str, Any]:
    """示例数据（仅用于自测）"""
    return {
        "case_info": {
            "case_type": "合同纠纷",
            "user_role": "被告"
        },
        "opponent_evidence_cross_points": [
            {
                "evidence_id": "E001",
                "evidence_name": "合同原件",
                "evidence_type": "书证",
                "priority": "高",
                "cross_analysis": {
                    "authenticity": {
                        "status": "存疑",
                        "points": [
                            "合同签名与当事人笔迹不符",
                            "合同印章模糊，无法辨认"
                        ],
                        "questions": [
                            "请说明合同签订的具体时间和地点",
                            "请出示合同签订时的在场人员证言"
                        ],
                        "counter_evidence": [
                            "申请对合同签名进行笔迹鉴定"
                        ]
                    },
                    "legality": {
                        "status": "合法",
                        "points": [
                            "证据获取方式合法",
                            "证据形式符合法律规定"
                        ]
                    },
                    "relevance": {
                        "status": "相关",
                        "points": [
                            "合同与本案争议焦点直接相关"
                        ]
                    },
                    "probative_value": {
                        "strength": "中",
                        "analysis": "合同原件证明力较强，但签名和印章存在瑕疵",
                        "key_factors": [
                            "合同原件保存完好",
                            "签名和印章存在瑕疵，影响证明力"
                        ]
                    }
                },
                "attack_strategy": "重点攻击真实性和证明力，申请笔迹鉴定"
            }
        ],
        "self_evidence_defense": [
            {
                "evidence_id": "E002",
                "evidence_name": "付款凭证",
                "weaknesses": [
                    {
                        "type": "证明力不足",
                        "description": "仅能证明转账行为，无法证明转账用途",
                        "risk_level": "中",
                        "counter_attack_prediction": "对方可能主张转账系其他用途"
                    }
                ],
                "defense_strategies": [
                    {
                        "strategy": "补充证据",
                        "actions": [
                            "提供转账附言截图",
                            "提供与对方的聊天记录证明转账用途"
                        ]
                    },
                    {
                        "strategy": "解释口径",
                        "explanation": "转账时间与合同约定付款时间吻合，金额一致，足以证明系履行合同义务"
                    }
                ],
                "backup_plan": "如对方否认，申请调取对方账目，证明款项用途"
            }
        ],
        "evidence_surprise_plan": {
            "risk_assessment": {
                "risk_level": "中",
                "indicators": [
                    "对方证据清单基本完整",
                    "案件争议焦点明确"
                ]
            }
        },
        "cross_examination_sequence": {
            "recommended_order": [
                {
                    "sequence": 1,
                    "evidence_id": "E001",
                    "reason": "合同是本案基础证据，质证重点"
                }
            ]
        }
    }


def merge_inputs(paths: List[str]) -> Dict[str, Any]:
    """合并多个处理器输出文件：列表键拼接，其余键以后出现的非空值为准"""
    merged: Dict[str, Any] = {}
    for path in paths:
        with open(path, 'r', encoding='utf-8') as f:
            part = json.load(f)
        if not isinstance(part, dict):
            print(f"跳过非对象 JSON：{path}")
            continue
        for key, value in part.items():
            if isinstance(value, list) and isinstance(merged.get(key), list):
                merged[key] = merged[key] + value
            elif value not in (None, [], {}):
                merged[key] = value
    return merged


def main():
    """CLI 入口：把质证要点 JSON 格式化为 Markdown"""
    import argparse

    parser = argparse.ArgumentParser(
        description="将质证要点JSON数据格式化为Markdown文档"
    )
    parser.add_argument(
        "input_files",
        nargs="+",
        help="质证要点JSON文件，可传多个（对方证据分析/己方弱点分析/突袭预判的输出）；传 --sample 则忽略"
    )
    parser.add_argument(
        "-o", "--output",
        help="输出Markdown文件路径（默认写入当前工作目录 cross_points_output.md）"
    )
    parser.add_argument(
        "--sample",
        action="store_true",
        help="使用内置示例数据自测（input_files 仍需占位，如 --sample -）"
    )
    args = parser.parse_args()

    data = _load_sample_data() if args.sample else merge_inputs(args.input_files)
    output_path = args.output or os.path.join(os.getcwd(), "cross_points_output.md")
    out_dir = os.path.dirname(os.path.abspath(output_path))
    os.makedirs(out_dir, exist_ok=True)

    formatter = CrossPointsFormatter(output_dir=out_dir)
    markdown_content = formatter.format_to_markdown(data)
    formatter.save_to_file(markdown_content, os.path.splitext(os.path.basename(output_path))[0])

if __name__ == "__main__":
    main()
