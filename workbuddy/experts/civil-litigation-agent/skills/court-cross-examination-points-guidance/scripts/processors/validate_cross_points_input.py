#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
质证要点生成 - 输入验证处理器

功能：
1. 验证输入数据格式是否符合规范
2. 检查必填字段是否齐全
3. 评估数据质量
4. 返回验证结果和错误列表

来源：legal-skill-optimizer 自动生成（impl-output-level=full）
模板：extractor_template.py
替代：skill.md Step 1 输入验证
优先级：高
"""

import json
from typing import Dict, List, Any, Tuple
from datetime import datetime


class CrossPointsInputValidator:
    """质证要点输入验证器"""
    
    # 必需字段定义
    REQUIRED_FIELDS = {
        "case_info": ["case_type", "user_role"],
        "opponent_evidence": ["evidence_id", "evidence_name", "evidence_type", "proof_purpose"],
        "self_evidence": ["evidence_id", "evidence_name", "evidence_type", "proof_purpose"]
    }
    
    # 有效值定义
    VALID_CASE_TYPES = ["合同纠纷", "侵权纠纷", "劳动争议", "其他"]
    VALID_USER_ROLES = ["plaintiff", "defendant"]
    VALID_EVIDENCE_TYPES = ["书证", "物证", "电子数据", "证人证言", "鉴定意见", "勘验笔录", "其他"]
    
    def __init__(self):
        self.errors = []
        self.warnings = []
        self.quality_score = 100
    
    def validate(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        验证输入数据
        
        Args:
            input_data: 原始输入数据
            
        Returns:
            验证结果字典
        """
        self.errors = []
        self.warnings = []
        self.quality_score = 100
        
        # 1. 基础结构验证
        self._validate_basic_structure(input_data)
        
        # 2. 案件信息验证
        if "case_info" in input_data:
            self._validate_case_info(input_data["case_info"])
        
        # 3. 对方证据验证
        if "opponent_evidence" in input_data:
            self._validate_evidence_list(
                input_data["opponent_evidence"],
                "opponent_evidence"
            )
        
        # 4. 己方证据验证
        if "self_evidence" in input_data:
            self._validate_evidence_list(
                input_data["self_evidence"],
                "self_evidence"
            )
        
        # 5. 推荐字段验证（仅警告）
        self._validate_recommended_fields(input_data)
        
        # 6. 计算质量评分
        self._calculate_quality_score(input_data)
        
        return {
            "is_valid": len(self.errors) == 0,
            "errors": self.errors,
            "warnings": self.warnings,
            "quality_score": self.quality_score,
            "validation_time": datetime.now().isoformat(),
            "data_summary": self._generate_data_summary(input_data)
        }
    
    def _validate_basic_structure(self, data: Dict[str, Any]):
        """验证基础结构"""
        if not isinstance(data, dict):
            self.errors.append("输入数据必须是JSON对象")
            return
        
        # 检查必需顶级字段
        if "case_info" not in data:
            self.errors.append("缺少必需字段: case_info")
        
        if "opponent_evidence" not in data:
            self.errors.append("缺少必需字段: opponent_evidence")
        
        if "self_evidence" not in data:
            self.warnings.append("缺少字段: self_evidence（建议提供以获得完整的应对策略）")
    
    def _validate_case_info(self, case_info: Dict[str, Any]):
        """验证案件信息"""
        if not isinstance(case_info, dict):
            self.errors.append("case_info 必须是对象类型")
            return
        
        # 检查必需字段
        for field in self.REQUIRED_FIELDS["case_info"]:
            if field not in case_info:
                self.errors.append(f"case_info 缺少必需字段: {field}")
        
        # 验证案件类型
        if "case_type" in case_info:
            if case_info["case_type"] not in self.VALID_CASE_TYPES:
                self.warnings.append(
                    f"case_type '{case_info['case_type']}' 不是标准值，"
                    f"建议使用: {', '.join(self.VALID_CASE_TYPES)}"
                )
        
        # 验证用户角色
        if "user_role" in case_info:
            if case_info["user_role"] not in self.VALID_USER_ROLES:
                self.errors.append(
                    f"user_role 必须是以下之一: {', '.join(self.VALID_USER_ROLES)}"
                )
    
    def _validate_evidence_list(self, evidence_list: List[Dict], field_name: str):
        """验证证据列表"""
        if not isinstance(evidence_list, list):
            self.errors.append(f"{field_name} 必须是数组类型")
            return
        
        if len(evidence_list) == 0:
            self.warnings.append(f"{field_name} 为空列表")
            return
        
        for idx, evidence in enumerate(evidence_list):
            self._validate_single_evidence(evidence, field_name, idx)
    
    def _validate_single_evidence(self, evidence: Dict, field_name: str, index: int):
        """验证单个证据"""
        if not isinstance(evidence, dict):
            self.errors.append(f"{field_name}[{index}] 必须是对象类型")
            return
        
        # 检查必需字段
        for field in self.REQUIRED_FIELDS["opponent_evidence"]:
            if field not in evidence:
                self.errors.append(f"{field_name}[{index}] 缺少必需字段: {field}")
        
        # 验证证据类型
        if "evidence_type" in evidence:
            if evidence["evidence_type"] not in self.VALID_EVIDENCE_TYPES:
                self.warnings.append(
                    f"{field_name}[{index}].evidence_type '{evidence['evidence_type']}' "
                    f"不是标准值，建议使用: {', '.join(self.VALID_EVIDENCE_TYPES)}"
                )
        
        # 验证证据ID格式
        if "evidence_id" in evidence:
            if not evidence["evidence_id"].startswith("E"):
                self.warnings.append(
                    f"{field_name}[{index}].evidence_id 建议使用 'E' 开头的格式（如 E001）"
                )
    
    def _validate_recommended_fields(self, data: Dict[str, Any]):
        """验证推荐字段（仅警告）"""
        recommended_fields = [
            "complaint_or_answer",
            "disputed_issues",
            "evidence_assessment"
        ]
        
        missing_recommended = [
            field for field in recommended_fields if field not in data
        ]
        
        if missing_recommended:
            self.warnings.append(
                f"缺少推荐字段，可能影响分析质量: {', '.join(missing_recommended)}"
            )
    
    def _calculate_quality_score(self, data: Dict[str, Any]):
        """计算数据质量评分"""
        score = 100
        
        # 错误扣分（每个错误扣20分）
        score -= len(self.errors) * 20
        
        # 警告扣分（每个警告扣5分）
        score -= len(self.warnings) * 5
        
        # 证据数量加分
        opponent_count = len(data.get("opponent_evidence", []))
        self_count = len(data.get("self_evidence", []))
        
        if opponent_count == 0:
            score -= 30
        elif opponent_count < 3:
            score -= 10
        
        if self_count == 0:
            score -= 10
        
        # 推荐字段加分
        if "disputed_issues" in data and data["disputed_issues"]:
            score += 5
        if "evidence_assessment" in data:
            score += 5
        
        self.quality_score = max(0, min(100, score))
    
    def _generate_data_summary(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """生成数据摘要"""
        return {
            "case_type": data.get("case_info", {}).get("case_type", "未指定"),
            "user_role": data.get("case_info", {}).get("user_role", "未指定"),
            "opponent_evidence_count": len(data.get("opponent_evidence", [])),
            "self_evidence_count": len(data.get("self_evidence", [])),
            "has_disputed_issues": "disputed_issues" in data and data["disputed_issues"],
            "has_evidence_assessment": "evidence_assessment" in data
        }


def main():
    """CLI入口"""
    import argparse
    
    parser = argparse.ArgumentParser(description="验证质证要点输入数据")
    parser.add_argument("input_file", help="输入JSON文件路径")
    parser.add_argument("-o", "--output", help="输出结果文件路径")
    
    args = parser.parse_args()
    
    # 读取输入
    with open(args.input_file, 'r', encoding='utf-8') as f:
        input_data = json.load(f)
    
    # 验证
    validator = CrossPointsInputValidator()
    result = validator.validate(input_data)
    
    # 输出结果
    output_json = json.dumps(result, ensure_ascii=False, indent=2)
    
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            f.write(output_json)
        print(f"验证结果已保存: {args.output}")
    else:
        print(output_json)
    
    # 返回退出码
    exit(0 if result["is_valid"] else 1)


if __name__ == "__main__":
    main()
