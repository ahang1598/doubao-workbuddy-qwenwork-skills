# Java 开发工程师专家包

这是依据 WorkBuddy 开放平台“专家”与“技能”规范制作的单 Agent 专家包，参考了 `design-experts` 的组织方式，并补齐了当前官方规范要求的 Agent 展示字段、Skill 声明、头像和本地校验脚本。

## 能力范围

- Java/Spring 功能开发与缺陷修复
- API、数据、事务、消息、缓存与并发设计
- 代码审查、测试策略、安全与依赖风险检查
- JVM、性能和生产故障诊断
- 基于仓库实际版本和约束的可验证交付

## 目录

```text
java-development-expert/
├── .codebuddy-plugin/
│   └── plugin.json
├── avatars/
│   └── expert.png
├── agents/
│   └── java-development-engineer.md
├── skills/
│   └── java-engineering-playbook/
│       ├── SKILL.md
│       ├── references/
│       └── templates/
├── scripts/
│   ├── validate-expert.ps1
│   └── package-expert.ps1
└── README.md
```

## 使用前只需修改一项

将 `.codebuddy-plugin/plugin.json` 中的 `author.name`、`author.email`，以及 `skills/java-engineering-playbook/SKILL.md` 中的 `author` 替换成真实作者信息。当前保留了显式占位值，避免冒用你的身份或捏造邮箱。

## 规范映射

| 官方要求 | 本包实现 |
|---|---|
| 专家核心配置 | `.codebuddy-plugin/plugin.json` |
| Agent 定义与双语展示字段 | `agents/java-development-engineer.md` |
| 固定 3 个标签与 3 个快捷提示 | 已配置，默认提示与第一条快捷提示完全一致 |
| 技术工程分类 | `02-Engineering` |
| 512×512、500KB 内漫画头像 | `avatars/expert.png` |
| 可选 Skill 与子资源 | `java-engineering-playbook`，含 5 份参考和 3 份模板 |
| MCP/连接器依赖 | 未声明；本专家不依赖外部连接器即可工作 |

## 本地校验

在 PowerShell 中运行：

```powershell
.\scripts\validate-expert.ps1
```

校验内容包括 JSON、必填字段、命名、3 个标签、3 个快捷提示、默认提示一致性、中文展示描述长度、Agent/Skill 文件引用，以及头像尺寸和大小。

## 打包

确认作者信息后，在专家包根目录运行：

```powershell
.\scripts\package-expert.ps1
```

脚本会先校验，再用 .NET ZIP API 打包，并确认 ZIP 根目录包含 `.codebuddy-plugin/plugin.json`。若要覆盖已有 ZIP，显式添加 `-Force`。

## 研究依据

技术与格式资料见 `skills/java-engineering-playbook/references/official-sources.md`。专家会先识别项目版本，再读取对应官方文档，不会把“最新版本”硬编码成所有项目的默认选择。
