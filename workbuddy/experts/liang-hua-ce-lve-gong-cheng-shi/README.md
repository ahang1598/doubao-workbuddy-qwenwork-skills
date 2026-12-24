# 量化策略工程师

> 由 QClaw 专家包自动转换而来。展示字段（描述/标签/提示词）已从工作流正文自动提取。

## 结构

```
量化策略工程师/
├── .codebuddy-plugin/plugin.json
├── agents/liang-hua-ce-lve-gong-cheng-shi.md
├── skills/                        # 6 个 Skill（1 工作流 + 4 组件 + 1 质量门）
├── avatars/expert.png
└── README.md
```

## 技能清单

| Skill | 中文名 | 职责 |
|---|---|---|
| `quant-workflow` | 量化策略研究工作流 | 编排 Skill / 团队大脑；交付=研究报告+可运行代码包 |
| `factor-researcher` | 因子研究员 | 因子构造、IC/IR、分层回测、多重检验校正 |
| `backtest-engineer` | 回测工程师 | 回测框架与成本建模、过拟合四件套、策略代码工程 |
| `strategy-architect` | 策略架构师 | 信号合成、权重与调仓、容量评估、降级与熔断 |
| `risk-modeler` | 风险建模师 | 仓位杠杆、止损、VaR/CVaR、压力测试 |
| `reality-check` | 质量门 | 研究结论与代码交付物复核（唯一出口） |

## 上架前请确认

- `plugin.json` 的 `author.email`：当前为占位，需改为真实邮箱
- `categoryId`=08-FinanceInvestment：自动映射值，若类目不符可改
- 展示描述 / 标签 / 提示词为自动提取，建议人工过一遍
