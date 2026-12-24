# GEO Diagnosis Report Skill

品牌 GEO 可见度诊断报告 Skill，用于评估品牌在 AI 搜索与生成式回答中的曝光、提及、基建、竞品和舆情表现，并输出结构化诊断报告。

当前版本：`4.0.0`

## 能力概览

- 搜索增强诊断：优先使用真实搜索结果，搜索不足时降级为虚拟推理并标注来源。
- 4 阶段流水线：基础调研、AI 收录与可见性、舆情分析、AIVO 评分与建议。
- 多平台评估：支持 DeepSeek、豆包、元宝、通义千问、文心一言、纳米搜索、Kimi、智谱清言。
- 双输出模式：可生成完整 HTML 报告，也可通过 `lark-cli` 生成飞书云文档。
- 脚本化渲染：AI 只负责生成 JSON，脚本负责合并阶段数据、渲染 HTML 或构建飞书文档。
- 品牌联系入口：默认展示前排 GEO 署名与官网，公众号承接内容关注，合伙人微信承接 GEO 诊断咨询。

## 目录结构

```text
.
├── SKILL.md                         # Skill 入口与完整编排规则
├── references/                      # Prompt、评分、搜索策略、平台参数等引用文件
├── scripts/
│   ├── merge-stages.js              # 合并阶段 JSON
│   ├── build-report.js              # 生成 HTML 报告
│   ├── build-feishu-doc.js          # 生成飞书云文档 XML 并调用 lark-cli
│   ├── report-branding.js           # 加载统一品牌文案与二维码
│   └── assets/
│       ├── geo-diag-renderer.html
│       ├── branding.json           # 前排 GEO 品牌与联系入口配置
│       ├── qpaigeo-public-account.jpg
│       └── qpaigeo-partner-wechat.png
└── diag-output/                     # 示例输出与调试产物
```

## 使用方式

在 Codex / Agents 的 Skill 环境中安装后，可直接用自然语言触发：

```text
帮我诊断格力空调的 GEO 效果
```

最少需要提供：

- 品牌名称，例如 `格力`
- 产品类型，例如 `空调`

可选提供：

- 官网地址
- 指定 AI 平台
- 输出方式：HTML 或飞书云文档

如果信息缺失，Skill 会在执行前补问必要参数。

## 本地脚本

脚本均使用 Node.js CommonJS 编写，无需安装 npm 依赖。

合并四个阶段文件：

```bash
node scripts/merge-stages.js diag-output <品牌> <产品>
```

从完整 JSON 生成 HTML：

```bash
node scripts/build-report.js diag-output/<品牌><产品>-diag-report.json
```

生成飞书文档 XML，但不调用飞书接口：

```bash
node scripts/build-feishu-doc.js diag-output/<品牌><产品>-diag-report.json --dry-run
```

直接创建飞书云文档：

```bash
node scripts/build-feishu-doc.js diag-output/<品牌><产品>-diag-report.json
```

飞书输出依赖 `lark-cli`，使用前需完成本地安装与授权。

## 品牌与联系入口

报告默认在首屏展示 **前排 GEO** 署名与 [官网](https://www.qpaigeo.com)，在诊断概览末尾提供轻提示，并在报告末尾展示两个独立入口：

- **关注公众号**：获取更多 GEO 内容。
- **添加合伙人微信**：咨询更深入、更有针对性的 GEO 品牌诊断与优化方案。

文案、官网和二维码路径统一维护在 [scripts/assets/branding.json](./scripts/assets/branding.json)，设置 `enabled: false` 可关闭推广模块及相关入口。两张二维码原图随 skill 保存，HTML 将图片嵌入文件，可单独转发。更换二维码时保留公众号与合伙人微信的正确对应。

飞书正式生成时通过 `lark-cli docs +media-insert` 上传本地二维码原图；`--dry-run` 只生成 XML 并打包原图与 `promotion-media.json` 插入清单，不上传图片或创建文档。

品牌信息由构建脚本加载，不需要写进诊断 JSON，也不影响诊断评分或数据来源标注。公众号名称、微信号以及免费或效果承诺仅在获得确认后填写。

## 输出数据

完整诊断 JSON 的顶层结构如下：

```json
{
  "version": "4.0",
  "brand": "<品牌名称>",
  "category": "<产品类型>",
  "stages": {
    "OVERVIEW": {},
    "AIVO_SCORE": {},
    "USER_PROFILE": {},
    "AI_SEARCH": {},
    "INFRA_EVAL": {},
    "COMPETITOR": {},
    "GEO_EFFECT": {},
    "SENTIMENT": {},
    "SUGGESTION": {}
  }
}
```

其中 `stages` 必须使用固定的大写 `stageCode`，详见 [SKILL.md](./SKILL.md)。

## 开发验证

可用仓库内示例数据验证 HTML 渲染：

```bash
node scripts/build-report.js diag-output/华为汽车-diag-report.json
```

也可验证飞书文档 XML 生成：

```bash
node scripts/build-feishu-doc.js diag-output/华为汽车-diag-report.json --dry-run
```

## 版本记录

详细变更见 [references/changelog.md](./references/changelog.md)。
