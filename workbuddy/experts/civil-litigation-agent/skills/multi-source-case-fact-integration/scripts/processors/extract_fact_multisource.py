#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
多源事实提取处理器 (D4-结构化提取)

从多来源案件材料中提取法律事实节点，建立事实与来源的追溯关系。

来源: 本技能 SKILL.md（原设计名 civil-fact-multisource） Phase 1-2
脚本化信号: D4 结构化提取 (置信度: 0.85)
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
from enum import Enum
import re
from datetime import datetime


class MaterialType(Enum):
    """材料类型"""
    STATEMENT = "陈述"          # 当事人陈述
    DOCUMENT = "书证"           # 合同、函件等书证
    ELECTRONIC = "电子数据"      # 聊天记录、邮件等
    TESTIMONY = "证人证言"       # 证人证言


class TimestampPrecision(Enum):
    """时间精度"""
    EXACT = "exact"             # 精确日期
    APPROXIMATE = "approximate"  # 大概时间
    FUZZY = "fuzzy"             # 模糊时间
    UNKNOWN = "unknown"         # 未知


class ExtractionConfidence(Enum):
    """提取置信度"""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class Material:
    """材料对象"""
    id: str
    type: MaterialType
    source: str
    content: str
    party: Optional[str] = None
    metadata: Dict = field(default_factory=dict)


@dataclass
class FactNode:
    """事实节点"""
    id: str
    event: str
    timestamp: Optional[str] = None
    timestamp_precision: TimestampPrecision = TimestampPrecision.UNKNOWN
    entities: List[str] = field(default_factory=list)
    legal_significance: Optional[str] = None
    source_refs: List[str] = field(default_factory=list)
    raw_excerpts: List[str] = field(default_factory=list)
    confidence: ExtractionConfidence = ExtractionConfidence.MEDIUM
    material_ids: List[str] = field(default_factory=list)


@dataclass
class ExtractionResult:
    """提取结果"""
    fact_nodes: List[FactNode]
    total_materials: int
    extracted_facts: int
    extraction_log: List[str] = field(default_factory=list)


class FactExtractor:
    """事实提取器"""
    
    # 法律事实关键词模式
    LEGAL_FACT_PATTERNS = [
        r"(签订|签署|订立).{0,10}(合同|协议)",
        r"(支付|收取|收到|给付|退还|返还|转账).{0,10}(款|货款|费用|定金|订金|违约金|利息|租金)",
        r"(交付|发货|收货)",
        r"(违约|违反|未履行)",
        r"(通知|催告|函告)",
        r"(解除|终止|撤销)",
        r"(损害|损失|赔偿)",
        r"(起诉|诉讼|仲裁)",
    ]
    
    # 日期模式
    DATE_PATTERNS = [
        (r"(\d{4})年(\d{1,2})月(\d{1,2})日", "exact"),
        (r"(\d{4})-(\d{2})-(\d{2})", "exact"),
        (r"(\d{4})年(\d{1,2})月", "approximate"),
        (r"(\d{4})[\.\-/](\d{1,2})", "approximate"),
    ]
    
    def __init__(self):
        self.extraction_log: List[str] = []
        self.fact_counter = 0
    
    def extract_facts(self, materials: List[Material], case_type: str) -> ExtractionResult:
        """
        从多源材料中提取事实节点
        
        Args:
            materials: 材料列表
            case_type: 案件类型（如：合同纠纷/侵权纠纷）
        
        Returns:
            提取结果对象
        """
        self.extraction_log.append(f"开始提取: 共{len(materials)}份材料, 案件类型:{case_type}")
        
        all_facts: List[FactNode] = []
        
        for material in materials:
            facts = self._extract_from_material(material)
            all_facts.extend(facts)
            self.extraction_log.append(f"从 {material.source} 提取 {len(facts)} 个事实节点")
        
        # 去重和整合
        integrated_facts = self._integrate_similar_facts(all_facts)
        
        self.extraction_log.append(f"提取完成: 原始{len(all_facts)}个, 整合后{len(integrated_facts)}个")
        
        return ExtractionResult(
            fact_nodes=integrated_facts,
            total_materials=len(materials),
            extracted_facts=len(integrated_facts),
            extraction_log=self.extraction_log
        )
    
    def _extract_from_material(self, material: Material) -> List[FactNode]:
        """从单份材料中提取事实"""
        facts: List[FactNode] = []
        content = material.content
        
        # 按句子分割
        sentences = re.split(r'[。；!！?？\n]', content)
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
            
            # 检查是否包含法律事实关键词
            if self._is_legal_fact(sentence):
                fact = self._create_fact_node(sentence, material)
                if fact:
                    facts.append(fact)
        
        return facts
    
    def _is_legal_fact(self, text: str) -> bool:
        """判断文本是否包含法律事实"""
        for pattern in self.LEGAL_FACT_PATTERNS:
            if re.search(pattern, text):
                return True
        return False
    
    def _create_fact_node(self, sentence: str, material: Material) -> Optional[FactNode]:
        """创建事实节点"""
        self.fact_counter += 1
        
        # 提取时间
        timestamp, precision = self._extract_timestamp(sentence)
        
        # 提取主体（简化实现）
        entities = self._extract_entities(sentence)
        
        # 判断法律意义
        legal_significance = self._determine_legal_significance(sentence)
        
        # 确定置信度
        confidence = self._determine_confidence(material)
        
        return FactNode(
            id=f"FN-{self.fact_counter:03d}",
            event=sentence[:100],  # 限制长度
            timestamp=timestamp,
            timestamp_precision=precision,
            entities=entities,
            legal_significance=legal_significance,
            source_refs=[material.source],
            raw_excerpts=[sentence],
            confidence=confidence,
            material_ids=[material.id]
        )
    
    def _extract_timestamp(self, text: str) -> Tuple[Optional[str], TimestampPrecision]:
        """提取时间信息"""
        for pattern, precision_str in self.DATE_PATTERNS:
            match = re.search(pattern, text)
            if match:
                # 标准化为 YYYY-MM-DD 或 YYYY-MM
                groups = match.groups()
                if len(groups) >= 3:
                    timestamp = f"{groups[0]}-{int(groups[1]):02d}-{int(groups[2]):02d}"
                else:
                    timestamp = f"{groups[0]}-{int(groups[1]):02d}"
                
                precision = TimestampPrecision.EXACT if precision_str == "exact" else TimestampPrecision.APPROXIMATE
                return timestamp, precision
        
        return None, TimestampPrecision.UNKNOWN
    
    def _extract_entities(self, text: str) -> List[str]:
        """提取涉及主体（简化实现）"""
        # TODO: 实现更复杂的实体识别
        # 目前简单匹配常见的当事人称谓
        entities = []
        patterns = [
            r"原告[为是]?([^，。；]+?)(?=[与和]被告|起诉|诉至)",
            r"被告[为是]?([^，。；]+?)(?=[与和]原告|答辩|辩称)",
        ]
        for pattern in patterns:
            matches = re.findall(pattern, text)
            entities.extend(matches)
        return list(set(entities))[:5]  # 去重，限制数量
    
    def _determine_legal_significance(self, text: str) -> Optional[str]:
        """判断法律意义"""
        significance_map = {
            r"签订.*合同": "合同成立",
            r"支付.*款项": "履行付款义务",
            r"交付.*货物": "履行交货义务",
            r"违约": "违约行为",
            r"解除.*合同": "合同解除",
            r"损害": "损害发生",
        }
        
        for pattern, significance in significance_map.items():
            if re.search(pattern, text):
                return significance
        
        return None
    
    def _determine_confidence(self, material: Material) -> ExtractionConfidence:
        """确定提取置信度"""
        if material.type == MaterialType.DOCUMENT:
            return ExtractionConfidence.HIGH
        elif material.type == MaterialType.ELECTRONIC:
            return ExtractionConfidence.MEDIUM
        else:
            return ExtractionConfidence.MEDIUM
    
    def _integrate_similar_facts(self, facts: List[FactNode]) -> List[FactNode]:
        """整合相似事实（去重）"""
        # TODO: 实现更复杂的相似度计算和整合
        # 目前简单返回所有事实
        return facts


MATERIAL_TYPE_ALIASES = {
    "statement": MaterialType.STATEMENT,
    "document": MaterialType.DOCUMENT,
    "electronic": MaterialType.ELECTRONIC,
    "testimony": MaterialType.TESTIMONY,
}


def parse_material_type(value) -> MaterialType:
    """
    解析材料类型。

    接受英文键（README 约定的 STATEMENT/DOCUMENT/ELECTRONIC/TESTIMONY，不区分大小写）
    和枚举自身的中文值（陈述/书证/电子数据/证人证言）。取值非法时抛出 ValueError。
    """
    if isinstance(value, MaterialType):
        return value
    key = str(value).strip().lower()
    if key in MATERIAL_TYPE_ALIASES:
        return MATERIAL_TYPE_ALIASES[key]
    for member in MaterialType:
        if key == member.value:
            return member
    raise ValueError(
        f"type 取值非法: {value!r}；应为 STATEMENT/DOCUMENT/ELECTRONIC/TESTIMONY "
        "或 陈述/书证/电子数据/证人证言"
    )


def extract_facts(materials: List[Dict], case_type: str) -> Dict:
    """
    外部调用接口
    
    Args:
        materials: 材料字典列表
        case_type: 案件类型（如：合同纠纷/侵权纠纷）
        
    Returns:
        提取结果字典
    """
    # 转换输入为 Material 对象
    material_objects = []
    for i, m in enumerate(materials):
        material_objects.append(Material(
            id=m.get("id", f"M{i+1:03d}"),
            type=parse_material_type(m.get("type", "STATEMENT")),
            source=m.get("source", f"source-{i+1}"),
            content=m.get("content", ""),
            party=m.get("party"),
            metadata=m.get("metadata", {})
        ))
    
    # 执行提取
    extractor = FactExtractor()
    result = extractor.extract_facts(material_objects, case_type)
    
    # 转换为字典返回
    return {
        "fact_nodes": [
            {
                "id": f.id,
                "event": f.event,
                "timestamp": f.timestamp,
                "timestamp_precision": f.timestamp_precision.value,
                "entities": f.entities,
                "legal_significance": f.legal_significance,
                "source_refs": f.source_refs,
                "confidence": f.confidence.value,
                "material_ids": f.material_ids
            }
            for f in result.fact_nodes
        ],
        "total_materials": result.total_materials,
        "extracted_facts": result.extracted_facts,
        "extraction_log": result.extraction_log
    }


# 测试用例
if __name__ == "__main__":
    test_materials = [
        {
            "id": "M001",
            "type": "DOCUMENT",
            "source": "合同文本",
            "content": "2023年5月15日，甲方与乙方签订买卖合同，约定价款50万元。",
            "party": "中立"
        },
        {
            "id": "M002",
            "type": "STATEMENT",
            "source": "原告陈述-1",
            "content": "我公司于2023年6月1日向被告支付了首付款20万元。",
            "party": "原告"
        },
        {
            "id": "M003",
            "type": "STATEMENT",
            "source": "被告答辩-1",
            "content": "我方确实收到款项，但金额应为18万元而非20万元。",
            "party": "被告"
        }
    ]
    
    result = extract_facts(test_materials, "合同纠纷")
    print(f"提取事实数量: {result['extracted_facts']}")
    print(f"提取日志: {result['extraction_log']}")
    for node in result['fact_nodes']:
        print(f"- {node['id']}: {node['event'][:50]}... (可信度: {node['confidence']})")

    # 自测断言
    assert result["total_materials"] == 3
    assert result["extracted_facts"] == 3, result["extracted_facts"]
    by_material = {n["material_ids"][0]: n for n in result["fact_nodes"]}
    assert by_material["M001"]["timestamp"] == "2023-05-15"
    assert by_material["M002"]["timestamp"] == "2023-06-01"
    assert by_material["M001"]["confidence"] == "high"
    assert by_material["M002"]["confidence"] == "medium"
    assert parse_material_type("书证") is MaterialType.DOCUMENT
    assert parse_material_type("document") is MaterialType.DOCUMENT
    try:
        parse_material_type("AUDIO")
    except ValueError:
        pass
    else:
        raise AssertionError("非法材料类型应抛出 ValueError")

    print("Fact extractor self-test passed")
