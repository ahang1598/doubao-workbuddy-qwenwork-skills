# court-cross-examination-points-guidance 处理器脚本

本目录包含质证要点生成技能的处理器脚本。本目录下 4 个脚本已实现；输出格式化与 PDF 导出位于上级目录 `scripts/format_output.py`、`scripts/export_pdf.py`；"应对预案生成"未实现，由模型按 SKILL.md 规则直办。

## 脚本清单

| 脚本名称 | 功能 | CLI可用 | 输入 | 输出 |
|---------|------|---------|------|------|
| `validate_cross_points_input.py` | 输入验证 | ✅ | JSON文件 | 验证结果 |
| `analyze_opponent_evidence.py` | 对方证据分析 | ✅ | JSON文件 | 质证要点表 |
| `analyze_self_evidence_weaknesses.py` | 己方弱点分析 | ✅ | JSON文件 | 应对策略表 |
| `predict_evidence_surprise.py` | 证据突袭预判 | ✅ | JSON文件 | 风险评估 |
| （应对预案生成） | 应对预案生成 | ❌ 未实现 | — | 由模型直办 |
| `../format_output.py` | 输出格式化 | ✅ | 一个或多个JSON文件 | Markdown文档 |
| `../export_pdf.py` | PDF导出 | ✅（依赖外部 pandoc + wkhtmltopdf） | Markdown文件 | PDF文件 |

## 使用方式

### 命令行调用

以下命令的参数均已实测（2026-12-10；PDF 导出只验证了依赖缺失时的退出行为，转换成功路径因本机未装 pandoc/wkhtmltopdf 未实测）。请在工作目录（案件目录或输出目录）下运行，脚本路径写绝对路径或相对工作目录的路径，不要在技能目录内运行，以免把产物写进技能包。

```bash
# 输入验证
python validate_cross_points_input.py input.json -o validation_result.json

# 对方证据分析
python analyze_opponent_evidence.py input.json --case-type "合同纠纷" --user-role defendant -o cross_points.json

# 己方弱点分析
python analyze_self_evidence_weaknesses.py input.json --case-type "合同纠纷" --user-role defendant -o defense.json

# 证据突袭预判
python predict_evidence_surprise.py input.json --case-type "合同纠纷" -o risk_assessment.json

# 输出格式化：把上面三个输出合并成一份 Markdown（可只传其中若干个，缺的部分在文档中标注"略"）
# 未给 -o 时写入当前工作目录的 cross_points_output.md
python ../format_output.py cross_points.json defense.json risk_assessment.json -o output.md

# PDF导出：缺少 pandoc 或 wkhtmltopdf 时退出码为 2，此时保留 Markdown 交付
python ../export_pdf.py output.md -o output.pdf --template chinese
```

`format_output.py` 会自动识别三个分析脚本的输出键名（`cross_points`、`defense_table`、扁平的 `risk_level`/`risk_indicators`/`anticipated_scenarios`），无需手工改名。

### Python API 调用

```python
from processors import (
    CrossPointsInputValidator,
    OpponentEvidenceAnalyzer,
    SelfEvidenceWeaknessAnalyzer,
    EvidenceSurprisePredictor
)

# 输入验证
validator = CrossPointsInputValidator()
result = validator.validate(input_data)

# 对方证据分析
analyzer = OpponentEvidenceAnalyzer(case_type="合同纠纷", user_role="defendant")
cross_points = analyzer.analyze(opponent_evidence)

# 己方弱点分析
weakness_analyzer = SelfEvidenceWeaknessAnalyzer(case_type="合同纠纷", user_role="defendant")
defense_strategies = weakness_analyzer.analyze(self_evidence)

# 证据突袭预判
predictor = EvidenceSurprisePredictor()
risk_assessment = predictor.predict(
    opponent_evidence,
    disputed_issues,
    case_type,
    case_indicators
)
```

## 输入数据格式

### 最小输入示例

```json
{
  "case_info": {
    "case_type": "合同纠纷",
    "user_role": "defendant"
  },
  "opponent_evidence": [
    {
      "evidence_id": "E001",
      "evidence_name": "合同原件",
      "evidence_type": "书证",
      "proof_purpose": "证明合同关系成立"
    }
  ],
  "self_evidence": [
    {
      "evidence_id": "E002",
      "evidence_name": "付款凭证",
      "evidence_type": "电子数据",
      "proof_purpose": "证明已履行付款义务"
    }
  ],
  "disputed_issues": ["合同是否有效", "是否存在违约行为"]
}
```

## 输出格式

### 质证要点表输出

```json
{
  "cross_points": [
    {
      "evidence_id": "E001",
      "evidence_name": "合同原件",
      "evidence_type": "书证",
      "priority": "🔴高",
      "cross_analysis": {
        "authenticity": {...},
        "legality": {...},
        "relevance": {...},
        "probative_value": {...}
      },
      "attack_strategy": "重点攻击真实性，申请笔迹鉴定"
    }
  ],
  "total_evidence": 1,
  "analysis_time": "2026-03-14T10:30:00"
}
```

## 依赖

- Python 3.8+
- 标准库：json, typing, datetime, argparse

### PDF导出额外依赖

- pandoc
- wkhtmltopdf

安装方法：
```bash
# macOS
brew install pandoc wkhtmltopdf

# Ubuntu/Debian
sudo apt-get install pandoc wkhtmltopdf

# Windows
# 下载安装包：https://pandoc.org/installing.html
# https://wkhtmltopdf.org/downloads.html
```

## 版本历史

| 版本 | 日期 | 变更 |
|------|------|------|
| 1.2.0-optimized | 2026-03-14 | 优化版，完善处理器脚本 |
| 1.1 | 2026-03-09 | 新增格式化输出脚本 |
| 1.0 | 2026-03-09 | 初始版本 |
