#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
冲突检测处理器 (D3-规则判断)

检测事实节点间的冲突，分类冲突类型，评估严重程度。

来源: 本技能 SKILL.md（原设计名 civil-fact-multisource） Phase 4
脚本化信号: D3 规则判断 (置信度: 0.80)
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
from enum import Enum
from datetime import datetime


class ConflictType(Enum):
    """冲突类型"""
    TIME = "time_conflict"          # 时间冲突
    CONTENT = "content_conflict"     # 内容冲突
    EXISTENCE = "existence_conflict" # 存在冲突
    CAUSAL = "causal_conflict"       # 因果冲突
    EVIDENCE = "evidence_conflict"   # 证据冲突


class SeverityLevel(Enum):
    """严重程度"""
    HIGH = "high"       # 高
    MEDIUM = "medium"   # 中
    LOW = "low"         # 低


class ConflictStatus(Enum):
    """冲突状态"""
    UNRESOLVED = "unresolved"       # 未解决
    RESOLVED = "resolved"            # 已解决
    PENDING_REVIEW = "pending_review" # 待复核


@dataclass
class FactNode:
    """事实节点（简化版本）"""
    id: str
    event: str
    timestamp: Optional[str] = None
    timestamp_precision: str = "unknown"
    entities: List[str] = field(default_factory=list)
    source_refs: List[str] = field(default_factory=list)
    material_ids: List[str] = field(default_factory=list)


@dataclass
class ConflictVersion:
    """冲突版本"""
    source: str
    description: str
    evidence: List[str] = field(default_factory=list)
    timestamp: Optional[str] = None


@dataclass
class Conflict:
    """冲突对象"""
    id: str
    type: ConflictType
    severity: SeverityLevel
    description: str
    involved_facts: List[str]
    versions: List[ConflictVersion]
    resolution_hint: Optional[str] = None
    requires_review: bool = True
    status: ConflictStatus = ConflictStatus.UNRESOLVED


@dataclass
class DetectionResult:
    """检测结果"""
    conflicts: List[Conflict]
    total_facts: int
    conflict_count: int
    detection_log: List[str] = field(default_factory=list)


class ConflictDetector:
    """冲突检测器"""
    
    # 时间差异阈值（天）
    TIME_DIFF_THRESHOLD = 3
    
    # 内容相似度阈值（用于判断是否为同一事件）
    CONTENT_SIM_THRESHOLD = 0.6
    
    def __init__(self):
        self.detection_log: List[str] = []
        self.conflict_counter = 0
    
    def detect_conflicts(self, fact_nodes: List[FactNode]) -> DetectionResult:
        """
        检测事实节点间的冲突
        
        Args:
            fact_nodes: 事实节点列表
        
        Returns:
            检测结果对象
        """
        self.detection_log.append(f"开始检测: 共{len(fact_nodes)}个事实节点")
        
        conflicts: List[Conflict] = []
        
        # 检测各类冲突
        time_conflicts = self._detect_time_conflicts(fact_nodes)
        content_conflicts = self._detect_content_conflicts(fact_nodes)
        existence_conflicts = self._detect_existence_conflicts(fact_nodes)
        
        conflicts.extend(time_conflicts)
        conflicts.extend(content_conflicts)
        conflicts.extend(existence_conflicts)
        
        self.detection_log.append(f"检测完成: 发现{len(conflicts)}个冲突")
        self.detection_log.append(f"  - 时间冲突: {len(time_conflicts)}个")
        self.detection_log.append(f"  - 内容冲突: {len(content_conflicts)}个")
        self.detection_log.append(f"  - 存在冲突: {len(existence_conflicts)}个")
        
        return DetectionResult(
            conflicts=conflicts,
            total_facts=len(fact_nodes),
            conflict_count=len(conflicts),
            detection_log=self.detection_log
        )
    
    def _detect_time_conflicts(self, facts: List[FactNode]) -> List[Conflict]:
        """检测时间冲突"""
        conflicts: List[Conflict] = []
        
        # 按事件描述分组，找出描述相似的事实
        groups = self._group_by_similarity(facts)
        
        for group in groups:
            if len(group) < 2:
                continue
            
            # 检查组内时间差异
            for i in range(len(group)):
                for j in range(i + 1, len(group)):
                    fact1, fact2 = group[i], group[j]
                    
                    if self._has_time_conflict(fact1, fact2):
                        conflict = self._create_time_conflict(fact1, fact2)
                        conflicts.append(conflict)
        
        return conflicts
    
    def _detect_content_conflicts(self, facts: List[FactNode]) -> List[Conflict]:
        """检测内容冲突"""
        conflicts: List[Conflict] = []
        
        # 按时间和主体分组
        groups = self._group_by_time_and_entities(facts)
        
        for group in groups:
            if len(group) < 2:
                continue
            
            # 检查组内内容矛盾
            for i in range(len(group)):
                for j in range(i + 1, len(group)):
                    fact1, fact2 = group[i], group[j]
                    
                    if self._has_content_conflict(fact1, fact2):
                        conflict = self._create_content_conflict(fact1, fact2)
                        conflicts.append(conflict)
        
        return conflicts
    
    def _detect_existence_conflicts(self, facts: List[FactNode]) -> List[Conflict]:
        """检测存在冲突"""
        conflicts: List[Conflict] = []
        
        # 简化实现：检测一方主张存在，另一方完全未提及或否认
        # TODO: 实现更复杂的存在冲突检测
        
        return conflicts
    
    def _group_by_similarity(self, facts: List[FactNode]) -> List[List[FactNode]]:
        """按相似度分组"""
        groups: List[List[FactNode]] = []
        used = set()
        
        for i, fact1 in enumerate(facts):
            if fact1.id in used:
                continue
            
            group = [fact1]
            used.add(fact1.id)
            
            for j, fact2 in enumerate(facts[i+1:], start=i+1):
                if fact2.id in used:
                    continue
                
                if self._calculate_similarity(fact1, fact2) >= self.CONTENT_SIM_THRESHOLD:
                    group.append(fact2)
                    used.add(fact2.id)
            
            groups.append(group)
        
        return groups
    
    def _group_by_time_and_entities(self, facts: List[FactNode]) -> List[List[FactNode]]:
        """按时间和主体分组"""
        groups: Dict[str, List[FactNode]] = {}
        
        for fact in facts:
            key_parts = []
            if fact.timestamp:
                key_parts.append(fact.timestamp[:7])  # 年月
            key_parts.extend(sorted(fact.entities))
            
            key = "|".join(key_parts) if key_parts else "unknown"
            
            if key not in groups:
                groups[key] = []
            groups[key].append(fact)
        
        return list(groups.values())
    
    def _calculate_similarity(self, fact1: FactNode, fact2: FactNode) -> float:
        """计算两个事实的相似度"""
        # 简化实现：基于实体重叠和关键词匹配
        # TODO: 实现更复杂的相似度计算（如使用文本嵌入）
        
        entity_overlap = len(set(fact1.entities) & set(fact2.entities))
        entity_union = len(set(fact1.entities) | set(fact2.entities))
        
        if entity_union == 0:
            return 0.0
        
        entity_sim = entity_overlap / entity_union
        
        # 关键词匹配（简化）
        keywords1 = set(self._extract_keywords(fact1.event))
        keywords2 = set(self._extract_keywords(fact2.event))
        
        keyword_overlap = len(keywords1 & keywords2)
        keyword_union = len(keywords1 | keywords2)
        
        keyword_sim = keyword_overlap / keyword_union if keyword_union > 0 else 0
        
        return (entity_sim * 0.4 + keyword_sim * 0.6)
    
    def _extract_keywords(self, text: str) -> List[str]:
        """提取关键词"""
        # 简单实现：提取法律相关词汇
        legal_keywords = [
            "合同", "协议", "签订", "签署", "付款", "支付", "交货", "交付",
            "违约", "赔偿", "损害", "解除", "终止", "履行", "义务", "权利"
        ]
        
        found = []
        for keyword in legal_keywords:
            if keyword in text:
                found.append(keyword)
        
        return found
    
    def _has_time_conflict(self, fact1: FactNode, fact2: FactNode) -> bool:
        """判断是否存在时间冲突"""
        if not fact1.timestamp or not fact2.timestamp:
            return False
        
        try:
            # 尝试解析日期
            date1 = self._parse_date(fact1.timestamp)
            date2 = self._parse_date(fact2.timestamp)
            
            if date1 and date2:
                diff_days = abs((date2 - date1).days)
                return diff_days > self.TIME_DIFF_THRESHOLD
            
            # 如果无法解析完整日期，比较年月
            if fact1.timestamp[:7] != fact2.timestamp[:7]:
                return True
            
        except Exception:
            # 解析失败，比较字符串
            return fact1.timestamp != fact2.timestamp
        
        return False
    
    def _parse_date(self, date_str: str) -> Optional[datetime]:
        """解析日期字符串"""
        formats = [
            "%Y-%m-%d",
            "%Y-%m",
        ]
        
        for fmt in formats:
            try:
                return datetime.strptime(date_str, fmt)
            except ValueError:
                continue
        
        return None
    
    def _has_content_conflict(self, fact1: FactNode, fact2: FactNode) -> bool:
        """判断是否存在内容冲突"""
        # 简化实现：基于关键词反义词和否定词检测
        # TODO: 实现更复杂的内容冲突检测
        
        # 检测数值差异（如金额、数量）
        nums1 = self._extract_numbers(fact1.event)
        nums2 = self._extract_numbers(fact2.event)
        
        if nums1 and nums2:
            # 如果数值差异较大，可能存在冲突
            for n1 in nums1:
                for n2 in nums2:
                    if abs(n1 - n2) / max(n1, n2) > 0.1:  # 差异超过10%
                        return True
        
        # 检测否定关系
        negation_words = ["未", "没有", "不", "无", "否认"]
        has_neg1 = any(w in fact1.event for w in negation_words)
        has_neg2 = any(w in fact2.event for w in negation_words)
        
        if has_neg1 != has_neg2:
            # 一个肯定一个否定，可能存在冲突
            return True
        
        return False
    
    def _extract_numbers(self, text: str) -> List[float]:
        """提取文本中的数字"""
        import re
        numbers = []
        matches = re.findall(r'(\d+(?:\.\d+)?)\s*(万元|元|万)?', text)
        for num, unit in matches:
            value = float(num)
            if unit in ['万元', '万']:
                value *= 10000
            numbers.append(value)
        return numbers
    
    def _create_time_conflict(self, fact1: FactNode, fact2: FactNode) -> Conflict:
        """创建时间冲突对象"""
        self.conflict_counter += 1
        
        return Conflict(
            id=f"C-{self.conflict_counter:03d}",
            type=ConflictType.TIME,
            severity=SeverityLevel.HIGH,
            description=f"时间冲突: '{fact1.event[:30]}...' 的时间描述不一致",
            involved_facts=[fact1.id, fact2.id],
            versions=[
                ConflictVersion(
                    source=fact1.source_refs[0] if fact1.source_refs else "未知",
                    description=f"时间: {fact1.timestamp}",
                    timestamp=fact1.timestamp
                ),
                ConflictVersion(
                    source=fact2.source_refs[0] if fact2.source_refs else "未知",
                    description=f"时间: {fact2.timestamp}",
                    timestamp=fact2.timestamp
                )
            ],
            resolution_hint="优先采信有书面记录或中立第三方记录的时间",
            requires_review=True
        )
    
    def _create_content_conflict(self, fact1: FactNode, fact2: FactNode) -> Conflict:
        """创建内容冲突对象"""
        self.conflict_counter += 1
        
        return Conflict(
            id=f"C-{self.conflict_counter:03d}",
            type=ConflictType.CONTENT,
            severity=SeverityLevel.MEDIUM,
            description=f"内容冲突: 对同一事件的描述存在差异",
            involved_facts=[fact1.id, fact2.id],
            versions=[
                ConflictVersion(
                    source=fact1.source_refs[0] if fact1.source_refs else "未知",
                    description=fact1.event[:100]
                ),
                ConflictVersion(
                    source=fact2.source_refs[0] if fact2.source_refs else "未知",
                    description=fact2.event[:100]
                )
            ],
            resolution_hint="对比各方证据支撑情况，优先采信有书证支撑的内容",
            requires_review=True
        )


def detect_conflicts(fact_nodes: List[Dict]) -> Dict:
    """
    外部调用接口
    
    Args:
        fact_nodes: 事实节点字典列表
    
    Returns:
        检测结果字典
    """
    # 转换输入
    node_objects = []
    for node in fact_nodes:
        node_objects.append(FactNode(
            id=node.get("id", ""),
            event=node.get("event", ""),
            timestamp=node.get("timestamp"),
            timestamp_precision=node.get("timestamp_precision", "unknown"),
            entities=node.get("entities", []),
            source_refs=node.get("source_refs", []),
            material_ids=node.get("material_ids", [])
        ))
    
    # 执行检测
    detector = ConflictDetector()
    result = detector.detect_conflicts(node_objects)
    
    # 转换为字典返回
    return {
        "conflicts": [
            {
                "id": c.id,
                "type": c.type.value,
                "severity": c.severity.value,
                "description": c.description,
                "involved_facts": c.involved_facts,
                "versions": [
                    {
                        "source": v.source,
                        "description": v.description,
                        "evidence": v.evidence,
                        "timestamp": v.timestamp
                    }
                    for v in c.versions
                ],
                "resolution_hint": c.resolution_hint,
                "requires_review": c.requires_review,
                "status": c.status.value
            }
            for c in result.conflicts
        ],
        "total_facts": result.total_facts,
        "conflict_count": result.conflict_count,
        "detection_log": result.detection_log
    }


# 测试用例
if __name__ == "__main__":
    test_facts = [
        {
            "id": "FN-001",
            "event": "2023年5月15日签订合同",
            "timestamp": "2023-05-15",
            "entities": ["甲方", "乙方"],
            "source_refs": ["合同文本"]
        },
        {
            "id": "FN-002",
            "event": "2023年5月20日签订合同",
            "timestamp": "2023-05-20",
            "entities": ["甲方", "乙方"],
            "source_refs": ["原告陈述"]
        },
        {
            "id": "FN-003",
            "event": "支付货款20万元",
            "timestamp": "2023-06-01",
            "entities": ["甲方"],
            "source_refs": ["原告陈述"]
        },
        {
            "id": "FN-004",
            "event": "支付货款18万元",
            "timestamp": "2023-06-01",
            "entities": ["甲方"],
            "source_refs": ["被告答辩"]
        }
    ]
    
    result = detect_conflicts(test_facts)
    print(f"检测到的冲突数量: {result['conflict_count']}")
    print(f"检测日志: {result['detection_log']}")
    for conflict in result['conflicts']:
        print(f"- {conflict['id']}: {conflict['type']} (严重程度: {conflict['severity']})")
        print(f"  描述: {conflict['description']}")
