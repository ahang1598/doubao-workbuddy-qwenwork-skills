# 元宝搜索 Skill — 安装与配置指南（通用 / 多 Agent）

本 Skill 遵循 **Agent Skills 开放标准（SKILL.md 格式，agentskills.io）**，由
`SKILL.md` + `scripts/` + `references/` 组成，可被市面主流 Agent 直接发现与安装。

使用它仅需两步：**① 将 Skill 放入您的 Agent 的技能目录 → ② 配置环境变量
`TENCENTCLOUD_WSA_APIKEY`**。脚本无需任何改动。

---

## 一、安装本 Skill

以下两种方式任选其一。**方式一**需要本 Skill 已发布到可访问的 git 仓库；**仅本地使用**可直接用方式二（手动安装）。

### 方式一：自然语言一行命令（推荐，跨 Agent）

在支持 Agent Skills 的 Agent（Claude Code、Codex、Cursor、OpenClaw、CodeBuddy、Gemini CLI、DeepSeek Harness 等）对话框中，直接告诉它：

> 帮我安装这个 skill：[https://github.com/Tencent/TencentYuanbaoSearch.git](https://github.com/Tencent/TencentYuanbaoSearch.git)

Agent 会自动识别当前 runtime，并将 Skill 放入对应的技能目录。

### 方式二：手动安装（放入对应目录）

请将整个 `tencent-yuanbao-search/`（含 `SKILL.md`、`scripts/`、`references/`）放入下表对应目录。
目录层级需为 `<技能根目录>/tencent-yuanbao-search/SKILL.md`（Skill 作为技能根目录的**直接子目录**）。

| Agent | 项目级目录 | 用户级（全局）目录 |
|---|---|---|
| **DeepSeek Harness (DSH)** | `.dsh/skills/` 或 `.agents/skills/` | `~/.dsh/skills/` 或 `~/.agents/skills/` |
| **Claude Code** | `.claude/skills/` | `~/.claude/skills/` |
| **Cursor** | `.cursor/skills/` 或 `.agents/skills/` | `~/.cursor/skills/` |
| **OpenAI Codex** | `.codex/skills/` 或 `.agents/skills/` | `~/.codex/skills/` 或 `~/.agents/skills/` |
| **CodeBuddy** | `.codebuddy/skills/` | `~/.codebuddy/skills/` |
| **Gemini CLI** | 原生 skills（`gemini skills install <path>`） | 同左 |
| **GitHub Copilot** | `.github/skills/`（遵循 Agent Skills 标准） | — |
| **OpenCode** | `.opencode/skills/` | `~/.config/opencode/skills/` |
| **Cline / Roo Code（VS Code）** | 各自的 skills 目录（遵循 Agent Skills 标准） | — |
| **Windsurf** | 通过其 rules 机制引用 Skill 内容 | — |

> **通用目录建议**：`.agents/skills/`（项目级）与 `~/.agents/skills/`（用户级）
> 是 DSH、Cursor、Codex 等共同兼容的中立通用目录。若希望一份 Skill 同时被多个 Agent
> 发现，建议优先放置于此。

### 各 Agent 注意事项

- **DeepSeek Harness (DSH)**：按 rank 扫描多级目录（项目 `.dsh/skills` → `.agents/skills`
  → 自定义 `customSkillDirs` → 用户 `~/.dsh/skills` → `~/.agents/skills` → 内置），
  rank 数值越小优先级越高。**仅发现一层深度**：Skill 必须正好是扫描根目录的直接子目录，
  请勿将整个仓库目录放入，以免 `SKILL.md` 嵌套在两层之下而无法被发现。DSH 以「最近含
  `.git` 的上层目录」作为项目根；新增或修改 Skill 后无需重启。
- **Cursor / Codex**：除各自目录外，亦会兼容读取 `.claude/skills/`、`.agents/skills/` 等，
  便于跨工具共享。
- **CodeBuddy**：放入 `.codebuddy/skills/` 后即被识别，无需额外注册。
- 放置完成后，部分 Agent 需**重启或重新加载窗口**方可发现新 Skill。

> 若不确定您的 Agent 使用哪个目录，建议优先尝试 `.agents/skills/`（通用），或查阅该 Agent
> 官方文档的「Skills / Agent Skills」章节。目前已有 60 余款 Agent 支持该开放标准。

---

## 二、获取 API Key

请访问 https://console.cloud.tencent.com/wsapi/index?tab=apikey

1. 登录腾讯云账号，开通元宝搜索服务。
2. 查看您的 API Key；如尚未创建，请新建并保存。
3. 复制需要使用的 API Key（形如 `sk-xxxxxxxx`）。

> 免费额度规则请见：https://console.cloud.tencent.com/wsapi/activity （以页面信息为准）

---

## 三、配置环境变量 `TENCENTCLOUD_WSA_APIKEY`

### 方式 A：系统 / Shell 环境变量（推荐，适用于所有 Agent）

此为最通用、最可靠的方式——绝大多数 Agent 在执行 Skill 脚本时都会**继承启动进程 /
Shell 的环境变量**。配置后**需重启 Agent（或从已设置该变量的终端重新启动）**方可生效。

**macOS / Linux**

```bash
# bash 用户写入 ~/.bashrc，zsh 用户写入 ~/.zshrc
echo 'export TENCENTCLOUD_WSA_APIKEY="sk-xxxxxxxx"' >> ~/.zshrc
source ~/.zshrc
# 随后重启您的 Agent / IDE
```

**Windows（PowerShell，持久化至用户环境变量）**

```powershell
setx TENCENTCLOUD_WSA_APIKEY "sk-xxxxxxxx"
# setx 写入后需新开终端 / 重启 Agent 方可生效
```

> 提示：部分 Agent 在 IDE 内新开的终端未必能继承您在其他窗口临时 `export` 的变量，
> 因此建议优先采用「写入 Shell 配置文件 + 重启 Agent」，或「在已 export 的同一终端中启动 Agent」。

### 方式 B：各 Agent 专属配置入口（可选）

若您的 Agent 提供了独立的环境变量 / 密钥配置入口，亦可用其进行管理（便于隔离、避免写入全局 Shell）：

| Agent | 配置方式 |
|---|---|
| **DeepSeek Harness (DSH)** | 支持 `.env` / 环境变量注入；亦可使用方式 A 的系统环境变量。 |
| **Claude Code** | 在其 `settings.json` 的 `env` 配置项中加入 `TENCENTCLOUD_WSA_APIKEY`；或直接使用方式 A。 |
| **CodeBuddy** | 未提供独立的 env 文件，**继承系统 / Shell 环境变量**，请使用方式 A（写入 Shell 配置文件后重启 CodeBuddy）。 |
| **OpenClaw** | 见下方「OpenClaw 详细配置」。 |
| **Cursor / Codex / 其他** | 在其设置的「环境变量 / Environment」项中加入；若无此项，请使用方式 A 的系统环境变量。 |

> 若不确定您的 Agent 是否提供专属入口，**采用方式 A 适用于所有情况**。

#### OpenClaw 详细配置

- **可视化界面**：在 OpenClaw 管理界面中配置 `TENCENTCLOUD_WSA_APIKEY`。
- **`.env` 文件**（推荐，避免明文散落）：
  - Linux/macOS：`~/.openclaw/.env`
  - Windows：`%USERPROFILE%/.openclaw/.env`
  ```
  TENCENTCLOUD_WSA_APIKEY=sk-xxxxxxxx
  ```
- **`openclaw.json`**：
  - Linux/macOS：`~/.openclaw/openclaw.json`
  - Windows：`%USERPROFILE%/.openclaw/openclaw.json`
  ```json
  {
    "env": {
      "vars": {
        "TENCENTCLOUD_WSA_APIKEY": "sk-xxxxxxxx"
      }
    }
  }
  ```

  配置后请**重启 OpenClaw**。

---

## 四、验证配置

请在 Skill 目录下执行以下命令（能返回结果即表示配置成功）：

```bash
python3 scripts/websearch.py --query="测试"
```

- 成功：输出 `## 查询词:测试, 搜索结果:N条` 及结果列表。
- 失败并提示「未授权 / api-key not set」：表示环境变量未被读取，请返回第三步检查。

> 运行环境需 **Python ≥ 3.7**（脚本使用了 `@dataclass`）。

---

## 安全建议

- **请勿将 API Key 写入会提交至代码仓库的文件**；若使用 `.env`，请将其加入 `.gitignore`。
- 请勿在聊天、日志、截图中明文粘贴完整 Key。
- Key 一旦泄露，请立即在腾讯云控制台**吊销并重建**。

---

## 故障排除

**API 密钥无效 / 未授权**
- 确认 Key 完整复制，无多余空格或换行。
- 在腾讯云控制台确认 Key 状态、服务是否已开通、账号是否欠费。

**环境变量不生效**
- macOS / Linux：确认修改的是当前 Shell 对应的配置文件（bash 为 `~/.bashrc`，zsh 为 `~/.zshrc`），并已 `source` 或重启。
- Windows：`setx` 后需新开终端 / 重启应用；部分系统需完全重启。
- 关键：**配置完成后请务必重启 Agent**，使其重新继承环境变量。
- 快速自检：在 Agent 的终端中执行 `echo $TENCENTCLOUD_WSA_APIKEY`（Windows PowerShell：`$Env:TENCENTCLOUD_WSA_APIKEY`），若能正常打印，说明 Agent 进程可正确读取。

**Skill 未被 Agent 发现**
- 确认目录层级正确：`<技能根目录>/tencent-yuanbao-search/SKILL.md`（Skill 为技能根目录的直接子目录，DSH 等不支持递归发现深层嵌套）。
- 确认已放入该 Agent 支持的目录（见第一节表格），并在放置后重启 / 重新加载 Agent。
- 确认 `SKILL.md` 的 YAML frontmatter 含 `name`（小写字母、数字、连字符）与 `description`。

---

## 五、声明

- 本指南中列出的第三方 Agent 产品名称（DeepSeek Harness、Claude Code、Cursor、OpenAI Codex、CodeBuddy、OpenClaw、Gemini CLI、GitHub Copilot、OpenCode、Cline、Roo Code、Windsurf 等）归各自权利人所有，仅用于说明安装路径与兼容性，**不代表腾讯与上述产品存在官方合作、认证或背书关系**。
- 本 Skill 依 **Apache-2.0** 开源，版权、第三方归属与商标说明见仓库根目录 `LICENSE` / `NOTICE` / `THIRD_PARTY_LICENSES.md`。
- 后端「腾讯云元宝搜索 WSA」为商业 API 服务，不在开源授权范围内，使用前须自行申请 API Key 并遵守腾讯云服务条款。
