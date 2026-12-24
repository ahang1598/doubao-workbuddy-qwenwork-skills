# 交付文档模板

> Phase 6 交付物。复制本骨架填充，不要从空白页开始。

---

# {项目名称}

## 一句话说明

{这个 Agent 做什么，输入什么，输出什么}

## 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 配置环境变量
cp .env.example .env
# 编辑 .env，填入必要配置

# 3. 运行
python -m {package}.main

# 4. 跑评测
python eval_run.py --cases eval_cases.jsonl --out report.json
```

## 环境变量

| 变量名 | 必填 | 默认值 | 说明 |
|---|---|---|---|
| `LLM_API_KEY` | 是 | — | 模型服务密钥，从密钥服务读取，禁止硬编码 |
| `LLM_BASE_URL` | 否 | — | 自建或代理端点 |
| `MODEL_NAME` | 否 | — | 模型标识，以官方最新文档为准 |
| `MAX_STEPS` | 否 | `10` | 自主循环步数上限 |
| `MAX_COST_CNY` | 否 | `0.5` | 单任务成本上限 |
| `REQUEST_TIMEOUT_S` | 否 | `30` | LLM 调用超时 |
| `LOG_LEVEL` | 否 | `INFO` | 日志级别 |

## 架构

```mermaid
flowchart TD
  A[输入] --> B{...}
  B --> C[...]
  C --> D[输出]
```

| 节点 | 职责 | 输入 | 输出 | 失败处理 |
|---|---|---|---|---|
| | | | | |

## 目录结构

```
{project}/
├── {package}/
│   ├── main.py          # 入口
│   ├── graph.py         # 状态机 / 图编排
│   ├── tools.py         # 工具定义与实现
│   ├── prompts/         # Prompt 版本化目录
│   ├── telemetry.py     # trace / 埋点
│   └── config.py        # 配置与密钥读取
├── eval_cases.jsonl     # 评测集（≥ 20 条）
├── eval_run.py          # 评测脚本
├── requirements.txt     # 依赖（含版本号）
├── .env.example
└── README.md
```

## 验证

```bash
# 单条冒烟
python -m {package}.main --input "..." --expect "..."
# 期望输出：{具体期望}

# 全量评测
python eval_run.py --cases eval_cases.jsonl
# 期望：L1 通过率 100%，对抗用例 0 失败
```

| 指标 | 基线 | 通过线 |
|---|---|---|
| 任务成功率 | | ≥ 90% |
| P95 延迟 | | ≤ {SLA} |
| 单次成本 | | ≤ {预算} |
| 工具调用成功率 | | ≥ 98% |

## 停止条件与人工接管

| 条件 | 行为 |
|---|---|
| 步数 ≥ `MAX_STEPS` | 停止，返回当前最佳结果 + 未完成说明 |
| 成本 ≥ `MAX_COST_CNY` | 立即停止所有 LLM 调用 |
| 墙钟 ≥ {N}s | 停止并转人工 |
| 连续 {N} 步无进展 | 停止并转人工 |
| 触发 L2 危险工具 | 暂停，等待人工确认后执行 |

## 灰度与回滚

- **灰度路径**：影子 → 内测 → 1% → 5% → 20% → 50% → 100%
- **回滚触发**：{列出具体指标阈值}
- **回滚步骤**：切流量开关回上一版本 → 确认指标恢复 → 保留现场 trace → 复盘

## 已知限制与风险

| 风险 | 概率 | 影响 | 缓解措施 |
|---|---|---|---|
| | | | |

## 待核实清单

- [ ] {需要用户或官方文档确认的事项}
