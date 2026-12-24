# deadline-alerts - 优化记录

## 2026-12-10 v1.1.2 法定口径修正（全面核查修复）

依据：《民事诉讼法》2023年修正文本及全国人大常委会2023年修改决定（新增第194—197条，其后条文序号后移4位）；《民事诉讼证据规定》2019年修正文本；《民诉解释》2022年修正文本。

- 公告送达期：六十日 → 三十日（第95条；2021年修正已改）
- 条号换算为现行条号：再审申请期限 205/216 → 216；再审审查期限 211 → 215；申请执行期间 246 → 250；示例中 170→177、207→211、208（再审依据）→216、215→220、232→236
- 申请执行期间条文原文：分期履行"从最后一期履行期限届满之日起计算"（原引旧版"每次履行期间"）
- 旧《证据规定》（2001年）口径删除：第33条举证通知书 → 第50条；"申请调查收集证据不得迟于举证期限届满前七日" → 现行第20条"举证期限届满前提交书面申请"；补充第25条证据保全申请期限、民诉解释第100条延长举证期限
- `date_deadline_alerts.py`：月/年期间改按自然月计算（到期月对应日，无对应日取月末日），不再按30天/月、365天/年折算；启用 `date_type` 筛选相关期限；输出增加 `count_start`/`nominal_deadline`；节假日数据标注为近似值并支持调休上班日
- `citation_deadline_alerts.py`：法条库改为现行条号并补充第211/215/227/236/238/250/252条；未收录的第194条以后条号只给换算提示，不做旧号自动替换（旧号与现行号同号异义）
- 自测断言扩充（按日/月/年计算、顺延、`date_type` 筛选与回退、旧条号提示）

## 基本信息
- 优化时间: 2026-03-14
- 优化工具: LSO-Lite v3.1.0
- 复杂度等级: complex
- 法律风险等级: high
- 依赖性: standalone

## 主要变更

### 1. 添加版本信息
- 添加 `version: 1.1.0-optimized`
- 添加 `optimized_at: 2026-03-14`
- 添加 `optimizer: LSO-Lite v3.1.0`

### 2. 添加处理器脚本引用
- 检测到 D2 日期推算（置信度: 95%）→ 添加 [SCRIPT CALL] 标记
- 检测到 D5 法律依据引用（置信度: 82%）→ 添加 [SCRIPT CALL] 标记
- 生成处理器骨架: `date_deadline_alerts.py`
- 生成处理器骨架: `citation_deadline_alerts.py`

### 3. 强化风险提示
- 已存在高风险声明，保持完整
- 添加 "需律师复核项" 明确标记
- 强调节假日顺延需人工确认

### 4. 优化工作流程
- 在步骤3、5、7中添加 [SCRIPT CALL] 标记
- 明确调用日期计算处理器和法律依据校验处理器

### 5. 补充完整法律条文 (v1.1.1)
- **新增**: 补充完整的期限计算法律依据
  - 《民法典》第188-195条（诉讼时效）
  - 《民事诉讼法》（2024）第85-86条、第128条、第171条、第205条、第211条、第246条、第95条
  - 《民诉解释》第99条、第487条
- **更新**: date_deadline_alerts.py 处理器
  - 添加完整的 DEADLINE_RULES 期限规则
  - 添加 STATUTE_OF_LIMITATIONS 诉讼时效规则
  - 添加 PERIOD_CALCULATION_RULES 期间计算规则
  - 添加 LAW_CITATIONS 法条原文引用
- **更新**: citation_deadline_alerts.py 处理器
  - 扩充 KNOWN_CITATIONS 法条库
  - 添加 DEADLINE_CATEGORIES 期限类型映射
- **更新**: skill.md 法律依据章节
  - 分章节整理民法典、民诉法、司法解释相关条文
  - 添加实务计算规则说明

## 发现的问题

| ID | 类别 | 严重级别 | 问题描述 | 建议 |
|----|------|----------|----------|------|
| LEG-01 | legal | high | 期限计算涉及节假日顺延规则复杂 | 添加处理器脚本处理节假日逻辑 |
| LEG-02 | legal | medium | 起算点判断存在多种情形 | 在处理器中实现起算点判断逻辑 |
| IMP-01 | implementation | high | 日期计算逻辑可脚本化 | 生成 date_deadline_alerts.py 处理器 |
| IMP-02 | implementation | medium | 法条引用可结构化校验 | 生成 citation_deadline_alerts.py 处理器 |

## 脚本化候选

| 检测器 | 置信度 | 建议动作 | 目标文件 |
|--------|--------|----------|----------|
| D2_date_calculation | 95% | generate_stub | scripts/processors/date_deadline_alerts.py |
| D5_citation_validation | 82% | generate_stub | scripts/processors/citation_deadline_alerts.py |

## 安全标记

- **substantive_legal_change**: false
- **requires_human_review**: true
- **review_reasons**: 
  - high_legal_risk
  - date_calculation_with_holiday
  - citation_requirement

## 限制说明

- 未读取 examples/，因主文件未声明引用
- 未验证外部法条来源实时有效性
- 处理器脚本为骨架实现，需人工补全核心逻辑
- 节假日数据需接入官方数据源或定期更新

## Token 消耗

- 预估消耗: ~15K Token
- 传统优化器预估: ~20K Token
- 节省比例: 25%

## 输出文件

- skill.md (优化版，含完整法条)
- CHANGELOG.md (本文件)
- optimization_manifest.yaml (机器可读清单)
- scripts/processors/date_deadline_alerts.py (含完整期限规则)
- scripts/processors/citation_deadline_alerts.py (含完整法条库)
- scripts/processors/README.md (处理器说明)

---

## 版本历史

### v1.1.1 (2026-03-14) - 法律条文更新
- 补充完整的《民法典》《民事诉讼法》期限计算法条
- 更新处理器脚本，添加完整规则配置
- 更新 skill.md 法律依据章节

### v1.1.0 (2026-03-14) - 初始优化
- 由 LSO-Lite v3.1.0 自动生成
- 添加版本信息
- 添加处理器脚本引用
- 生成处理器骨架
