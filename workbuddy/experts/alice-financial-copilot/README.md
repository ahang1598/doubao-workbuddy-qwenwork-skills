# WindAlice万得金融专家（alice-financial-copilot）

WorkBuddy 专家包 · Agent 型 · 行业分类 `08-FinanceInvestment`

将万得 Wind Alice「金融专家 Copilot」（A2A SSE 协议）封装为 WorkBuddy 专家。专家把用户的**原话**直接透传给服务端。Wind官方金融AI专家，连接Wind行情、全资产数据、财报研报和金融工具。智能拆解需求，可查数据、盯市场、分析股债基金、研究黄金外汇、做资产配置，并完成研究报告、策略回测、财务建模，直接交付成果。

## 目录结构

```
alice-financial-copilot/
├── .codebuddy-plugin/
│   └── plugin.json              # 专家配置（核心）
├── avatars/
│   └── expert.png               # 专家头像（512×512，占位图，请替换为正式插画）
├── agents/
│   └── alice-financial-copilot.md   # Agent 定义 = 系统提示词（执行契约）
├── skills/
│   └── alice-financial-copilot/
│       ├── SKILL.md             # 技能定义（产品与参数细节）
│       └── scripts/             # CLI 与依赖模块（ESM）
│           ├── cli.mjs          # 入口
│           ├── request.js       # 核心请求 + SSE 解析
│           ├── afcop.ps1        # Windows 包装（UTF-8 codepage）
│           ├── generate_chart_html.py
│           ├── package.json     # {"type":"module"}，使 .js 以 ESM 加载
│           └── ...              # encoding/dataDir/sessionState/... 等模块
└── README.md
```

## 工作原理

1. 用户提问 → 专家把**原话**作为 `--prompt` 透传给 `scripts/cli.mjs`（`--no-wait` 自旋直到完成）。
2. CLI 通过 A2A SSE 调用万得 Alice 服务端，返回 `agentResult.value` 正文（可能附 `reportFullFile=` 报告路径）。所有附件（报告 / 数据 / 图片）**统一下载到当前工作空间 `process.cwd()`**（`-d` 保留兼容、不影响下载目录）。
3. 专家**亲自把 `agentResult.value` 全文逐字复述为正文**输出给用户（宿主 UI 会折叠工具输出，必须由 Agent 打字输出才不被折叠）。
4. 同会话追问用 `--context-id <上一轮 contextId>` 续接（从上一轮 DONE 行的 `contextId=` 取值，CLI 不读不写共享文件、按会话隔离防串号）；完全无关新话题才加 `--new-session`。详见 `agents/alice-financial-copilot.md`。

## 登录授权

- 凭据存于 `~/.wind-aifinmarket/config.env`（dotenv，macOS/Linux 自动 600 权限，stdout 脱敏），
- **备选（手动 API Key）**：无法使用连接器时，可在 Wind Alice 市场（https://market.windalice.com/#/user/overview）获取 API Key，再执行 `node scripts/cli.mjs apikey-set <KEY>` 写入本机凭据文件。
  字段为 `WIND_ALICE_TOKEN` / `WIND_ALICE_REFRESH_TOKEN` / `WIND_ALICE_TOKEN_EXPIRES_AT`，到期自动续期。
- **首选 `login --from-connector`**：WorkBuddy 的 `wind-finance` 连接器与本专家使用**同一个 OAuth 应用**，
  只要用户在本机 WorkBuddy「连接器」中绑定过 wind-finance，CLI 就能**只读地**解出该令牌并自动续期，
  **用户零交互**（每次主调用前也会自动静默尝试）。
- 未绑定连接器：引导用户在 WorkBuddy「连接器」中绑定「Wind Alice 万得金融数据」(wind-finance)。
- 备选手动 API Key（`apikey-set <KEY>`）：在 Wind Alice 市场（https://market.windalice.com/#/user/overview）获取 API Key 后写入本机凭据。
- 专家包内**不硬编码**任何真实 Token / Key。

## 调用示例

Windows（推荐，避免中文乱码）：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "<SKILL_DIR>\scripts\afcop.ps1" --prompt "<用户原话>" --no-wait -d "<工作空间目录>"
```

macOS / Linux：

```bash
node "<SKILL_DIR>/scripts/cli.mjs" --prompt "<用户原话>" --no-wait -d "<工作空间目录>"
```

`<SKILL_DIR>` = 本包内 `skills/alice-financial-copilot/` 的绝对路径。

## 打包提交

```bash
zip -r alice-financial-copilot.zip alice-financial-copilot/
```

按《WorkBuddy 专家开发规范 v2.3》第十节提交审核。

## 注意

- `avatars/expert.png` 当前为占位图，**请替换为 512×512、≤500KB 的正式漫画 / 插画风格头像**后再提交。
- `plugin.json` 中 `author.email` 为占位邮箱，请替换为真实联系邮箱。
