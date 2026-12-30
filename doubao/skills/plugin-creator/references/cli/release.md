# 版本交付与审核

商店和企业工程可[安装开发版](development.md)在账号内试用。商店发布或企业专属扩大到全租户时按平台流程提审。只要求准备材料时，交付已有材料和缺项。

## 个人资源

### 保存与状态查询

- 个人工作台开发阶段可用 `dbx dev` 本地预览。Takeover 首页优先用本地模拟器，需要验证 Overlay 原生组件或宿主上下文时用 `dbx dev --client`，见[开发调试](development.md#选择调试目标)。
- 个人工程用 `dbx upload --source personal` 保存到当前账号试用，免提审。首次上传创建资源并写回根目录 `project.json` 的 `resourceId` 与本地 `.dbx/` 同步基线，后续上传基于已同步版本保存新版本（乐观锁校验）。个人插件创建后由服务端自动安装并启用，后续保存保留已有安装和启用状态。试用见[标准协议插件体验](development.md#标准协议插件体验)或[工作台 PC 验收](../guides/workbench-ui.md#pc-验收)。
- 个人版本号由平台分配，上传时省略 `--version`。`dbx upload --source personal --id <工程ID>` 仅核对已有绑定，不创建或切换绑定。
- 用 [`dbx status --json`](#查询与撤回审核) 查询 `bound`、`resourceType`、`resourceId`、`baseVersion`、`remoteVersion` 和 `localDirty`；改动检测仅针对插件/工作台协议文件。
- 各发布域用途与命令见[确定发布类型](project.md#确定发布类型)。

### 拉取与同步

- `dbx pull` 不依赖 Git，仅覆盖和删除协议路径（`plugin.json`、`mcp.json`、`skills/`、`com.doubao/`）及线上包内路径，不动其他本地文件；`project.json` 与 `.dbx/` 自动排除在上传包外，不要手改 `.dbx/`。若旧包曾含非协议文件且线上已删，无论 `pull` 直接成功还是冲突合并，上传前都应对照拉取前基线或清单核对是否需从本地移除（切勿误删从未入包的文件）。
- **首次拉取**见[查询与首次拉取已有项目](project.md#查询与首次拉取已有项目)。
- **已有工程无本地改动**：运行 `dbx pull` 直接更新协议文件并打印 `A / M / D` 变更列表。从 Git 克隆已关联工程或清理 `.dbx/` 后，运行 `dbx pull` 会按 `project.json` 的 `resourceId` 重建基线：本地与线上一致时直接完成，存在差异时按下方冲突流程处理。
- **线上已是最新但本地有改动**：`dbx pull` 默认保留本地改动并退出，不覆盖文件；仅在明确要放弃本地改动、恢复为线上版本时运行 `dbx pull --force`。
- **切换关联资源**：已关联商店或企业时，在空目录拉取另一个个人资源。仅有个人绑定且同形态时，核对并获授权后可运行 `dbx pull --id <新工程ID> --rebind`。
- 含 Unix 可执行文件的个人包须在 macOS 或 Linux 上同步。

### 冲突与合并

当 `dbx upload` 报版本冲突（线上版本已更新），或在本地有未同步改动、缺少 `.dbx/` 基线、使用 `--rebind` 时运行 `dbx pull`：

1. CLI 在非交互环境下不会覆盖本地文件，而是打印 `A / M / D` 变更列表、将线上最新版本解压到 `.dbx/remote/` 后以**非零退出码**退出。**仅当本次命令输出明确提示目标线上版本已保存到 `.dbx/remote` 时**，才按冲突保护继续合并；若是网络、登录或下载报错导致的非零退出，须先排查该错误，不得复用旧的 `.dbx/remote/` 快照。
2. **未获用户明确确认放弃本地改动前，不得运行 `dbx pull --force`。**
3. **合并两边改动（默认保留用户工作）**：注意 `A / M / D` 是**用线上覆盖本地时将发生的变更**（`D` 表示仅本地存在，可能是本地新增文件也可能是线上已删除；`A` 表示仅线上存在），**绝不可见 `D` 即删除本地文件**。CLI 提示有共同基线时，读取输出指向的 ZIP，与本地文件和 `.dbx/remote/` 做三方比对。没有基线时优先查 Git 历史，遇到无法判定的删除或语义冲突时先向用户说明差异并确认合并方案。将合并结果直接写入当前工程文件（不要修改 `.dbx/remote/`）。
4. 合并完成后在目标工程根（或带相同 `--cwd <工程根>`）运行 `dbx pull --resolved`：CLI 校验线上未再产生新版本，保留当前本地文件，更新 `.dbx/` 基线并自动清理 `.dbx/remote/`。若线上版本又已更新，按 CLI 提示在同一工程根重拉刷新 `.dbx/remote/` 后再合并（保留 `--cwd` 与 `--source personal`；通过 `--rebind` 切换绑定且尚未提交时，须继续带 `--id <新工程ID> --rebind`）。
5. 基线更新成功后，在同一工程根运行 `dbx upload --source personal` 保存合并后的新版本。
6. **放弃本地改动**：用户明确要求直接以线上版本为准时，在目标工程根（或核对 `--cwd` 指向目标工程根后）执行 CLI 冲突提示打印的完整强覆盖命令（普通同步为 `dbx pull --force`，切换绑定尚未提交时须带 `--id <新工程ID> --rebind --force`），覆盖协议文件并清理 `.dbx/remote/`。

## 上传与预览

上传前用 `dbx config list --json` 核对发布域和工程 ID，按[两档授权规则](../../SKILL.md#开发前确认)确认整个工程都在授权范围内，包括个人版尚未保存的本地修改。没有源码时先在空目录[拉取已有项目](project.md#查询与首次拉取已有项目)。

若草稿可能已由其他开发者修改，请先在开放平台核对当前草稿。若草稿因审核而锁定，先[核对审核状态](#查询与撤回审核)。交付以平台返回的版本和链接为准。

按[本次用途](project.md#确定发布类型)选择发布域。查询、提审、补传、撤审和重试都显式指定同一发布域。以下以企业为例，商店用 `store`。

- **个人工程首次关联同名平台工程**。用 `dbx list` 查[工程 ID](../protocols/doubao/package/plugin-json.md#工程-id)，再到开放平台核对包名与本地 `plugin.json.name`。列表只显示展示名。用户确认在该工程创建或替换草稿后，运行 `dbx upload --source enterprise --id <平台工程ID>`。
- **商店或企业工程尚无 ID**。上传会按包名匹配可编辑草稿，先核对目标，上传时省略 `--id`。
- **已有目标发布域绑定**。按绑定更新。若草稿已保存但版本保存失败，保留绑定并先核对平台状态，从失败环节继续。

遇到同名工程且用户仅授权新建时，先与用户确定新包名。目标不明、无权限或超时时停止上传。不要手改 `plugin.json.id`、清除个人同步基线或把个人资源 ID 当作平台工程 ID。

```sh
dbx upload --source enterprise
dbx status --source enterprise
dbx versions --source enterprise
# 仅在另获提审授权后执行
dbx audit --source enterprise
```

交付时写明本次发布域、ID、版本、详情链接和提审状态。企业草稿首次默认仅本人，后续沿用已有范围。上传商店或企业不影响个人版。

豆包小程序插件通过 `dbx upload` 保存测试版本并等待云构建预览。含远端工具时，先在根目录 [`mcp.json`](../protocols/doubao/package/mcp-json.md#文件位置与最小示例) 核对真实已部署的端点。「上传成功」表示版本已保存；收到目标版本云构建成功后返回的预览码即可交付扫码体验（非交互模式直接交付命令保存的二维码 PNG），同版本已有有效预览码时直接复用。

- **豆包工作会话试用**。云构建成功后平台会尝试自动安装，用户可直接发送测试问题。收到安装成功回执或经授权在客户端核实后，才报告已安装。
- **安装异常**。安装报错时说明原因和解决办法。找不到测试版时，核对账号和租户并刷新管理页，仍未出现可通过本次版本链接或预览码安装。无需重复上传。`dbx preview --plugin` 不包含豆包小程序插件前端。
- **等待超时**：保留已保存的版本号和版本链接，先查原版本构建结果，避免重复上传产生冗余版本。内容变化或该版本确实无法继续时，按授权重新上传。
- **构建失败**：有明确的配置、权限或源码错误时，按回执修复后重试。确认是临时失败，或日志没有可操作的错误时，可在已有授权范围内重试一次。若生成了新版本，以实际返回的版本为准。再次失败时，提供失败版本链接和具体错误。

## 上传物料与图标

平台按单个插件包校验 ZIP 文件大小、整包解压总量（各 ≤16 MB）和 ZIP 条目数（≤1024）。Skill / MCP 服务数量限制以当前平台配置和校验回执为准。按返回的文件和字段修复。包目录见[路径与打包](project.md#路径与打包)。

| 图标 / 配图 | 要求 |
| --- | --- |
| 标准协议插件主图标、`chatIcon`、Skill 和 MCP 图标 | 可选，PNG / JPEG，512×512，单张 ≤500 KB |
| 豆包小程序插件主图标 | 首次创建豆包小程序插件时必填，GIF / JPEG / PNG / WebP，512×512，≤10 MiB，四角像素均不能完全透明 |
| 工作台详情页预览图（`banner.images`） | 商店工作台和企业自建工作台可选配一张 PNG 或 JPEG 图片。文件和尺寸要求见[工作台详情页预览图](../protocols/doubao/package/plugin-json.md#工作台详情页预览图) |

主图标和 `chatIcon` 可共用文件。

Takeover 工作台建议用实际首页做预览图，Overlay 工作台可按需配图。运行 `dbx workbench screenshot --write-manifest` 可启动本地模拟器、截图并把图片路径写入 `plugin.json`。截图会保留页面内容，上传前请确认图中没有敏感信息。

如果本机没有可用的 Chromium，可以运行 `dbx dev --agent`，在会话内用内置浏览器打开输出中的 `cleanUrl`，手动截取宽高比为 5:4 的图片（例如 1280 × 1024 px），再按[预览图配置说明](../protocols/doubao/package/plugin-json.md#工作台详情页预览图)填写图片路径。

如果 `plugin.json` 中还没有预览图，交互式 `dbx audit` 会提供自动截图、使用本地图片和跳过三个选项。选择图片后，CLI 会尝试打开预览。确认图片内容可公开后，CLI 会保存图片、重新上传整个项目以更新草稿，再继续提审。

## 提审当前草稿

商店上架、企业专属扩大到全租户时都需提审。按用户指定的目标选择入口。

- **指定已保存版本**时，从开放平台版本列表或上传时返回的链接打开目标版本详情，核对工程和版本号，使用该页的「提交审核」。该按钮按详情页的版本 ID 提交。无法确认目标或按钮不可用时，停止提审并说明原因。
- **提交当前草稿**时，确认草稿包含待审内容后用 `dbx audit --source <发布域>` 提交。要提交本地改动，先[上传到平台草稿](#上传与预览)。

豆包小程序插件的提审结果以云构建状态和审核回执为准。已有审核记录时，按[查询与撤回审核](#查询与撤回审核)核对目标。

复用草稿中的有效材料，只补缺项。按草稿发布域核对 `category_id`，商店插件用 `dbx categories`，企业插件用 `dbx categories --source enterprise`。工作台跳过类目查询，商店工作台含 MCP 时须通过平台连通性检查。

| 草稿模块 | `modules` 中对应的材料 |
| --- | --- |
| MCP / MCP Apps | `mcp.test_credential` 或 `mcp_app.mcp.test_credential`。商店插件或商店工作台中，OAuth 或含必填用户凭据字段的连接器**必填**（单字段填原文，多字段传 JSON 对象；已有脱敏凭据可沿用）；仅含可选用户凭据字段的连接器**可选**（可省略，或通过 `--input` 提供）；无鉴权、纯平台托管凭据及企业专属工程**无需填写** |
| 业务 Skill / 豆包小程序插件 | 分别在 `skill` / `mini_app` 下填写 `evaluation_report_url`（商店必填，企业专属选填；填写时须为真实 HTTP 或 HTTPS 评测报告）和 `example_prompts`（商店与豆包小程序插件必填 5–10 条业务提示词；企业专属 Skill 可省略） |
| CLI | `cli.instruction_document_url`（商店必填，企业专属选填；填写时须为 HTTP 或 HTTPS 使用说明文档地址） |

使用 `dbx audit --input` 补充材料时，`modules[].module_id` 取自当前草稿。仅填写缺失材料对应的已定义字段；临时的 `--input` 文件（尤其是含真实 `test_credential` 时）必须放在插件工程目录外（如 `../audit-input.json`）并在提审后清理，避免被 `dbx upload` 打包上传。

```json
{
  "category_id": "<category_id>",
  "modules": [
    { "module_id": "<mcp_module_id>", "mcp": { "test_credential": "<真实测试账号或Key>" } },
    { "module_id": "<skill_module_id>", "skill": { "evaluation_report_url": "https://example.com/report", "example_prompts": ["场景1", "场景2", "场景3", "场景4", "场景5"] } }
  ]
}
```

工作台省略 `category_id`。仅企业专属工程且用户明确要求变更可见范围时，才填写 `"visibility_config": { "type": 1 }`（仅本人）或 `{ "type": 2 }`（全企业）。参数组合见 `dbx audit -h`。

商店上架前按[根清单](../protocols/doubao/package/plugin-json.md#商店上架合规声明)补齐合规声明。更新草稿声明前按[上传与预览](#上传与预览)核对整包内容。

### 商店隐私政策生成与导出

商店提审缺少有效 HTTPS `privacyPolicyUrl` 时，先询问开发者是否已有现成隐私政策链接；已有则直接复用。缺失时优先通过 `dbx audit privacy` 基于开放平台法务模板生成正文并导出为公网可读飞书云文档（或引导开发者前往开放平台草稿页「基础信息 → 隐私合规声明 → 生成隐私政策」；选项详见 `dbx audit privacy --help`）。**未经开发者明确要求，不得擅自起草隐私政策正文或绕过 `dbx audit privacy` 直接创建云文档**；即便开发者明确要求自行起草，也不得替其编造主体名称、个人信息处理事实或联系方式，须逐项确认后再落地：

1. **提取已知并集中询问缺项**：结合 `plugin.json` 与 `skills/*/SKILL.md` 整理产品名称、业务场景和处理目的供开发者核对；**不得替开发者推测个人信息处理事实**，须一次集中确认以下问卷内容：
   - **个人信息处理（2.1）**：是否涉及个人信息（`involves_personal_info`）；涉及时确认信息类别（`personal_info_categories`）、普通字段（`personal_info_fields`）、敏感字段（`sensitive_info_fields`，渲染时自动加粗）、是否用于模型训练（`used_for_training`）及训练数据类型（`training_data_types`）和拒绝/撤回路径（`training_opt_out_path`）。
   - **向其他方提供（2.2）**：是否向第三方提供（`share_with_third_party`）；提供时逐项收集最多 5 个接收方（`third_parties[]`：`name`、`purpose`、`data_fields`、`collection_method`、`privacy_url`，禁止填插件自身链接）。
   - **存储与出境（2.3）**：是否部署在中国大陆（`deploy_in_mainland_china`）；在中国大陆时确认是否同时满足境内存储、不出境且必要期间后删除（`confirm_domestic_no_cross_border`，不满足时填 `storage_rules`）；不在中国大陆时填具体存储时限（`storage_duration`）与具体境外国家/地区（`overseas_region`，不能只填“非中国大陆”）。
   - **联系渠道（2.4）**：填写邮箱、电话或在线行权入口（`contact_channel`）；如服务面向未成年人，可补充 `minor_protection_terms`。
2. **生成并导出**：将问卷 JSON 写入工程目录外的临时文件（`base_info.ability_name` 可省略由 CLI 从 `plugin.json` 兜底，`business_scenario` 与 `processing_purpose` 可选，显式传入优先），使用 `--json` 执行导出（正文同样保存到工程目录外）：
   ```json
   {
     "base_info": {
       "ability_name": "中译英助手",
       "business_scenario": "将用户输入文本翻译为英文",
       "processing_purpose": "提供中译英翻译服务"
     },
     "answers": {
       "involves_personal_info": true,
       "personal_info_fields": ["用户主动输入的待翻译文本"],
       "used_for_training": false,
       "share_with_third_party": false,
       "deploy_in_mainland_china": true,
       "confirm_domestic_no_cross_border": true,
       "contact_channel": "privacy@example.com"
     }
   }
   ```
3. **按 `--json` 状态处理后续**：
   - `exported`：已生成公网可读 `document_url`（带 `--write` 时已写入 `plugin.json`），交付链接供开发者查看，确认后继续 `dbx upload --source store` → `dbx audit --source store`。
   - `need_auth`：将返回的 `auth_url` 交给开发者本人在浏览器中用同一开放平台账号完成飞书授权，授权完成后携带同一份已保存正文路径以 `--export <out_path>` 重试导出（无需重新生成）。
   - `restricted`：文档已创建但受组织或密级策略限制无法公网可读，**不得将未公开链接写入 `plugin.json`**；向开发者展示 `sharing_message`、`document_url` 和本地正文路径，引导其在飞书调整公开权限或复制正文自行托管为公开 HTTPS 页面后再补填。

企业专属工程若用户只说“给同事用”，先用业务语言确认是「仅自己可见」「全企业可见」还是「指定同事可见（名单在开放平台设置）」，不直接暴露参数名；要沿用当前范围，交互时选择标注为当前范围的选项，非交互时省略 `--visibility` 和 `visibility_config`。指定对象名单在平台管理。

## 查询与撤回审核

明确要求本地零写入时，直接读取已有文件或平台记录。

在个人工程中，`dbx status` 默认查个人版。查询企业审核时，用 `dbx status --source enterprise` 核对工程 ID、草稿、已发布版本和审核状态，用 `dbx versions --source enterprise` 查看历史版本及审核记录。商店用 `store`。

- **条件修改并重提审**（如“未通过则修改后重新提审”）：先核对目标版本及 `approval.pending` / `approval.status` / `approval.reply`（`status` 的 `approval` 优先返回待处理记录，也可能对应旧版本或为 `null`，必要时用 `dbx versions` 对齐版本）。仅明确 `rejected` 时按 `reply` 修改，上传和重提都显式指定原发布域。例如企业版依次执行 `dbx upload --source enterprise` 和 `dbx audit --source enterprise`。核对返回的审核 ID 与目标版本，说明是本次新提交还是已有待审。仍处 `pending` 时不得按驳回重传或擅自撤审。
- **并发重提审保护**：多人修改同一草稿导致无法确认待审包与本次上传一致时，停止自动提审；打开版本详情核对实际内容并排除覆盖后再提交，仍无法确认则停止并说明。
- **修改对外简介**时须同时核对根 `description` 与覆盖展示的 `extensions["com.doubao"].displayDescription`（见[展示字段](../protocols/doubao/package/plugin-json.md#展示字段)）。
- **只有名称**时，先[查本人创建的工程并确认 ID](project.md#查询与首次拉取已有项目)。缺少本地工程时，从开放平台查看记录，或在授权范围内拉取后查询。
- **撤回审核**前，确认首条待处理审核的 ID 与授权目标一致，且核对后未产生新的待处理审核，再按原发布域撤回，例如 `dbx cancel-audit --source enterprise`。撤回指定审核须在开放平台审核详情页操作。
- **版本冲突、构建失败或请求超时**时，先查平台已保存的草稿、版本和审核记录，从未完成的环节继续。

按平台记录区分已保存、已提审、审核通过和已发布。正式发布使用平台入口。
