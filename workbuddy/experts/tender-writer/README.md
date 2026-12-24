# tender-writer · tender-writer（WorkBuddy 专家包）

> **版本**：v5.0.0 ｜ **生成日期**：2026-09-13 ｜ **作者**：清风明月（809277254@qq.com）
> **平台**：WorkBuddy / CodeBuddy 开放平台 ｜ **专家类型**：agent

## 一、专家简介

标书编制专家(政府类/市政工程类投标文件技术标编制)。当用户上传招标文件、招标公告,或提到投标、技术标、投标文件、响应文件、评分办法、评标办法、废标条款、实质性响应、★条款、政府采购、竞争性磋商、单一来源采购、标书编制、标书撰写、施工组织设计、技术方案应答等关键词时触发。触发词(中英):投标、技术标、标书编制、评分办法、废标条款、实质性响应、★条款、政府采购、竞争性磋商、施工组织设计、tender

## 二、能力概览

- 技能目录：`skills/tender-writer/`（含 SKILL.md、references×8、scripts×33）
- 定位：tender-writer
- 触发方式：直接描述你的需求，专家自动匹配工作流

## 三、目录结构

```
tender-writer/
├── .codebuddy-plugin/
│   └── plugin.json          # 平台元数据（i18n 双语）
├── avatars/
│   └── expert.png           # 512×512 头像
├── agents/
│   └── tender-writer.md     # 智能体定义（frontmatter 禁 tools）
├── skills/
│   └── tender-writer/       # 完整技能包
│       ├── SKILL.md
│       ├── references/      # 8 份专家件
│       └── scripts/         # 33 个脚本
└── README.md
```

## 四、上架发布

1. 打开 WorkBuddy【专家中心 → 我的专家】
2. 上传本 zip
3. 检查头像/名称/描述/标签/推荐提示词展示效果
4. 确认无误后点击发布

如遇解析报错，可邮件 `openworkbuddy@tencent.com`。

## 五、版本历史

- **v5.0.0**（2026-09-13）：首次 WorkBuddy 专家包化
