# 热力机械动态建模助手 — 来源与审计

- 类型：MIT 规范化衍生版，非上游原版；检索日期 2026-10-09。
- Skill：thermal-machinery-dynamic-modeling
- 独立源入口：https://github.com/YYch89/thermal-machinery-ai-skills/blob/14a2c4549e80fd1734cee861b0d2d116c7652cf1/skills/thermal-machinery-dynamic-modeling/SKILL.md
- 仓库：https://github.com/YYch89/thermal-machinery-ai-skills
- 固定提交：14a2c4549e80fd1734cee861b0d2d116c7652cf1
- MIT证据：https://github.com/YYch89/thermal-machinery-ai-skills/blob/14a2c4549e80fd1734cee861b0d2d116c7652cf1/LICENSE；LICENSE原文字节未修改，SHA-256 `079283fd7a4434c9d4275374ff807f1a2426588a43622edb299fca44dfa3a4af`。
- 来源仓库 GitHub Stars：2（2026-10-09）；证据 `search-skill-control-systems-license-mit.json`。不是Skill收藏人数。
- 类别/关键词：工程 / engineering
- 语言：英文及中文配套；地域/标准：物理方程与项目验收条件，无地区强制规范；数值假设须逐项目核对。
- 准入：入口、许可、独立边界和依赖静态审计通过；有具体工作步骤、专业规则和可核验产物。
- 输入：热力系统拓扑、工质物性、部件数据、边界条件与控制目标
- 流程：拓扑→流股台账→部件契约→设计/稳态→动态初值→守恒与瞬态验证
- 输出：流股台账、部件契约、动态初值映射及质量/能量残差报告
- 相似度：中（基于用户名称/简述的初筛）；最近项 fluidsim / matlab-solve-pde。聚焦热力循环部件、集中参数动态状态与守恒账本，区别于流场CFD或通用PDE求解。
- 确认门禁：已具备（本规范化版）；纯分析无需额外确认，具体高风险执行必须即时确认。
- 边界置信度：高（独立SKILL.md与配套逐路径核对）；文件/名称冲突：无。
- 验证边界：本次不运行下载的脚本、测试、商业求解器、机器人或实验；Python仅AST语法检查。

## 实质修改

- description规范为单行普通标量且不超过200字符；保留原name。
- 新增OPERATING-BOUNDS.md及入口强制引用，明确依赖、即时确认、失败恢复和证据边界。
- 新增SOURCE.md、逐文件来源与SHA-256清单；保留原MIT许可证原文。
- agents默认Prompt缩短至100字符内，保持入口身份。
- 随包专业参考/README/测试说明页增加操作边界链接；原科学内容与历史记录除列明项外保留。

## External dependency findings

依赖审计分类：通过（本包已声明并设置执行控制；外部环境可用性须使用时核对）。
本Skill没有强制API/MCP服务；可选平台和工具如下，不能解释为无依赖。

| 依赖 | 必要性 | 用途 | 认证 | 数据外发 | 网络与费用 | 访问方式 | 副作用 | 控制 | 失败行为 | 证据 |
|---|---|---|---|---|---|---|---|---|---|---|
| 用户提供的本地工单、台账、照片或模型文件 | 必需输入 | 按任务读取并生成分析/计划草稿 | 无需账号，不读取凭据 | 包内无外发代码；如宿主使用云模型，其传输受宿主配置控制，需对敏感数据脱敏 | Skill 无强制联网及新增服务费用 | 读输入；仅在批准工作区新建产物 | 可创建报告/配置；不自动回写业务系统 | OPERATING-BOUNDS.md；覆盖/上传/发布须即时确认 | 缺数据列缺口，不伪造；局部产物标未完成，不自动覆盖重试 | SKILL.md；OPERATING-BOUNDS.md |
| MATLAB/Simulink；项目选定物性/求解库 | 实现或求解时条件必需 | 构建和运行热力动态模型；文档台账可独立完成 | 商业安装许可；物性库权限按项目声明 | 本地模型默认不外传；浮动许可可能访问许可证服务 | 本地算力与许可；云求解另行确认 | 创建模型/日志，启动求解 | 占用许可证、写产物；修改既有模型有覆盖风险 | 新目录草稿；求解/覆盖先确认；先验证稳态与初值 | 缺许可/物性证据停在方程与台账，不捏造结果 | SKILL.md；references/simulink-implementation-standards.md；references/dynamic-initialization.md |


## Entrypoint map

独立根 `thermal-machinery-dynamic-modeling/`，唯一入口 `thermal-machinery-dynamic-modeling/SKILL.md`。
保持原配套子目录；共享LICENSE明确继承自仓库根。
原始文件映射：

- `LICENSE` ← `LICENSE`
- `SKILL.md` ← `skills/thermal-machinery-dynamic-modeling/SKILL.md`
- `agents/openai.yaml` ← `skills/thermal-machinery-dynamic-modeling/agents/openai.yaml`
- `references/artifact-templates.md` ← `skills/thermal-machinery-dynamic-modeling/references/artifact-templates.md`
- `references/component-contracts.md` ← `skills/thermal-machinery-dynamic-modeling/references/component-contracts.md`
- `references/dynamic-initialization.md` ← `skills/thermal-machinery-dynamic-modeling/references/dynamic-initialization.md`
- `references/simulink-implementation-standards.md` ← `skills/thermal-machinery-dynamic-modeling/references/simulink-implementation-standards.md`
- `references/skill-validation-tasks.md` ← `skills/thermal-machinery-dynamic-modeling/references/skill-validation-tasks.md`
- `references/thermodynamic-node-stream-ledger.md` ← `skills/thermal-machinery-dynamic-modeling/references/thermodynamic-node-stream-ledger.md`
- `references/validation-and-deliverables.md` ← `skills/thermal-machinery-dynamic-modeling/references/validation-and-deliverables.md`
- `references/workflow-and-scope.md` ← `skills/thermal-machinery-dynamic-modeling/references/workflow-and-scope.md`

本包列出的省略项见 omitted-files.json；逐文件原始/交付哈希及修改状态见 file-manifest.json。
