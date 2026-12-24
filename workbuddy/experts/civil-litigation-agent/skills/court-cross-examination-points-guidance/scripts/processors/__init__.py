"""
court-cross-examination-points-guidance 处理器脚本包

包含以下处理器：
- validate_cross_points_input: 输入验证
- analyze_opponent_evidence: 对方证据分析
- analyze_self_evidence_weaknesses: 己方弱点分析
- predict_evidence_surprise: 证据突袭预判
- generate_surprise_response_plan: 应对预案生成
- format_cross_points_output: 输出格式化
- export_pdf: PDF导出
"""

from .validate_cross_points_input import CrossPointsInputValidator
from .analyze_opponent_evidence import OpponentEvidenceAnalyzer
from .analyze_self_evidence_weaknesses import SelfEvidenceWeaknessAnalyzer
from .predict_evidence_surprise import EvidenceSurprisePredictor

__all__ = [
    'CrossPointsInputValidator',
    'OpponentEvidenceAnalyzer',
    'SelfEvidenceWeaknessAnalyzer',
    'EvidenceSurprisePredictor',
]

__version__ = '1.2.0-optimized'
