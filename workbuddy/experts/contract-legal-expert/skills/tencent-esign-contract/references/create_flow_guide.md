# 合同发起 / 签署 / 模板 / 查看 — 详细操作指南

本文档为合同发起签署、创建模板、查看合同、查看模板的详细操作指南，由 SKILL.md 中「合同发起 / 创建模板 / 合同查看 / 查看模板」意图引用（全能技能第 6/7/10/12 项，发起签署技能第 3/4/4b/5/6 项）。

> **双端差异**：发起合同与创建模板的地址，PC 端与移动端来自**不同接口**；查看合同/模板是**静态地址**，由 `scripts/guide.py` 按宿主端拼装。宿主端判定见 `references/base_functions_guide.md` §1，话术原文见同文档 §3。

## 一、合同发起和签署

### 触发词

发起、发合同、签署、签合同、怎么签、如何签、要签、帮我签、签名、合同上签名、想跟 xxx 签合同

### 阶段 0：先判身份（必须最先做）

MCP 通道下调一次 `DescribeUserIdentity`，把**原始返回**交给脚本判定，不要自己读字段：

```bash
python3 scripts/guide.py identity --resp 'true'      # → identity=c（C 端）
python3 scripts/guide.py identity --resp '{"isCSide": false}'   # → identity=b
```

> 该 Tool **可能直接返回裸布尔 `true`**；裸 `true` 就是 `IsCSide=true`（C 端），**不是「字段缺失」**；一律以 `python3 scripts/guide.py identity` 的归一结果为准。曾因把 `true` 当字段缺失而回落到 B 端，导致个人用户被走完整个企业端发起流程。

| `IsCSide` | 身份 | 发起合同 |
|-----------|------|----------|
| `false` | B 端（企业） | 继续阶段 1 |
| `true` | **C 端（个人）** | 继续阶段 1，但**阶段 2 走小程序链路**（PC 也用 `CreateMiniAppPrepareFlow`） |

C 端关键差异：

| 项 | C 端做法 |
|---|---|
| 宿主端 | **不区分 PC / 移动**，两端都用 `LongUrl` |
| 接口 | 只调 `CreateMiniAppPrepareFlow`（`ResourceId` / `ResourceType:2` / `FlowName`），**不调 `CreatePrepareFlow` / `CreatePrepareFlowGroup`** |
| 交付 | 阶段 3 用 `guide.py prepare --identity c --name '<文件名>' --url <LongUrl>`，输出扫码话术，**不带权限提示** |
| 多文件 | **逐个生成 `LongUrl`**：每份文件各调一次 `CreateMiniAppPrepareFlow`，逐条列出（见阶段 1c） |
| 模板诉求 | 创建模板 / 查看模板都**按发起合同处理**（见本文「二、创建模板」） |
- **「按 B 端处理」只适用于真正的失败**：Tool 调用报错、返回为空、或 `guide.py identity` 报错且重试后仍无结果。**返回里有 `true` / `false` 就属于正常结果**，不是字段缺失。
- 脚本通道（`kind=unknown`）没有身份 Tool：**发起合同 / 创建模板**按 B 端处理（脚本侧也调不到 `CreateChatDraft*`，与这里无关）；**智能起草例外**——脚本侧统一走 C 端接口 `CreateDraftContractByPromptsTask`，不查开通状态。

### 阶段 1：确认文件

**确认文件**：
- 文件来源：1. 起草合同 2. 上传新文件
- 用户提供了路径 → 直接上传；未提供 → 引导「请提供需要签署的合同文件路径（支持 PDF / Word，每份 ≤60M）。」
- 多个候选 → 向用户确认用哪一个发起

**文件格式**：上传支持 PDF / Word / Excel / PPT / 图片 / html 等（单个文件 ≤60M），**不需要让用户先自行转格式**。

> 上传拿到 `ResourceId` 后**不一定是 PDF**：发起与创建模板只接受 PDF，**任何非 PDF 一律按「阶段 1b」自动转换**，转换后的 `ResourceId` 才是可用的资源 ID。

> 我将为您发起签署「合同文件名」，您是否确认？

### 阶段 1b：文件转 PDF（非 PDF 必做）

`CreatePrepareFlow` / `CreateMiniAppPrepareFlow` / `CreateEmbedWebUrl` 只接受 **PDF** 资源。上传拿到 `ResourceId` 后只看一件事——**是不是 PDF**：

| 上传文件 | 处理 |
|---|---|
| `.pdf` | **直接用**上传得到的 `ResourceId`，跳过本节 |
| **非 PDF**（Word / Excel / PPT / 图片 / html 等） | 调 `CreateFileConvertTask` 转成 PDF，**用转换后的** `ResourceId` |

- **不要按扩展名白名单限制用户**：转换接口支持任意非 PDF 格式，`.docx`、`.doc`、`.html`、`.xlsx`、`.pptx`、`.png`、`.jpg` 等都直接转，不需要让用户先手工另存。
- 只在转换**真的报错**时才提示用户（见下方失败判据），不要预先拒绝。

**创建转换任务**（MCP 通道）：

```json
{"ResourceId":"<上传拿到的 ResourceId>","ResourceType":"docx","ResourceName":"劳动合同.docx"}
```

- 必填 `ResourceId` + `ResourceType`；可选 `SceneTypeOversea`（`0` 普通 / `1` 海外）。
- `ResourceType` 是**小写字符串**（不带点），填**源文件真实格式**：`docx` / `doc` / `html` / `xlsx` / `pptx` / `png` / `jpg` …
- **PDF 不要传**（本身就无需转换）；也**不要传数字**。
- 返回 `TaskId`，进入轮询。

**轮询**（`DescribeFileConvertTask`，传 `TaskId`，`SceneTypeOversea` 与创建时保持一致）：

- 首次 3s，之后每次 +2s 至 10s 封顶；封顶后 10±2s 抖动（8~12s），总计 ≤60s。
- **成功判据：返回的 `ResourceId` 非空** —— 这就是转换后的 PDF 资源 ID，后续用它发起 / 建模板。
- **失败判据：`TaskMessage` 非空** —— 原样展示原因并停止，**不要重试、不要改用页面内上传或本地转换兜底**；此时才建议用户另存为 PDF 后重试。
- 服务端 Tool 契约**没有声明 `TaskStatus` 的枚举值**，不要按数字硬编码状态判断，只认上面两条。
- 等待期间可给一句进度提示（如「正在转换文件格式，请稍候」），**不要重复创建转换任务**（非幂等，会重复转换）。

> 转换是内部步骤，**用户话术不变**：最终仍输出「已为您拉起当前合同文件的发起流程…」/「收到，模板文件已为您上传至当前企业的创建页…」。进度提示只是中间状态，不要写进固定话术。

---

### 阶段 1c：多文件（≥2）→ 逐个生成链接

**多文件不分宿主端、不分身份，一律每个文件各调一次接口（N 份就调 N 次，拿到 N 个链接），不调 `CreatePrepareFlowGroup`**：

| 宿主端 · 身份 | 每份文件调用的 Tool | 取字段 | 汇总命令 |
|---|---|---|---|
| PC · **B 端**（`IsCSide=false`） | `CreatePrepareFlow`（`FlowName` 必填，建议带 `ResourceId` + `ResourceType:2`） | `Url` | `guide.py prepare --multi --count N --url U1 --url U2 …` |
| 移动 · **B 端** | `CreateMiniAppPrepareFlow`（`ResourceId` / `ResourceType:2` / `FlowName`） | `LongUrl` | 同上 |
| PC / 移动 · **C 端** | `CreateMiniAppPrepareFlow`（同上） | `LongUrl` | `guide.py prepare --multi --count N --name A --url U1 …` |

B 端（PC / 移动同一套话术，`--multi` 汇总）：

```
已为您拉起 {count} 份合同文件的发起流程，请分别前往以下链接查看并继续：
1. [文件发起页 1](<链接1>)
2. [文件发起页 2](<链接2>)
```

C 端（PC / 移动，`--multi --identity c --name` 逐份扫码话术）：

```
已为您生成 {count} 份合同文件的发起签署链接，请分别点击查看并继续：
1. 「<文件名1>」：已为您生成发起签署链接，您可[点击链接](<LongUrl1>)，扫码进入腾讯电子签，查看合同并继续签署流程～😊
2. 「<文件名2>」：…
```

- 非 PDF 仍先按「阶段 1b」**逐个**转成 PDF，链接用**转换后**的 `ResourceId` 生成。
- **数量必须齐全**：`count` 与 `--url` 条数一一对应，少任何一份都算失败，话术自动降级为「已为您拉起 K 份（共 N 份，M 份暂未生成）…其余 M 份请稍后重试」，不要按部分成功回复。
- 链接时效：PC `Url` 3 小时、移动 / C 端 `LongUrl` 90 天；某一份过期就**只重调那一份**，不要整批重跑，也不要复用上一轮的链接。
- **不要重复发起**：同一批文件不要因为补链接而把已生成的链接全部重跑，避免产生重复合同。

---

### 阶段 2：按宿主端生成链接

```bash
python3 scripts/host_env.py --format format    # 输出 desktop / mobile
```

> 判端必须用 `--format format`；`--format env` 返回的是 `prod` / `test`（环境），不能用来选端。

| 宿主端 · 身份 | MCP Tool | 必填入参 | 取字段 |
|---------------|----------|----------|--------|
| PC · **B 端**（`IsCSide=false`） | `CreatePrepareFlow` | `FlowName`（建议同时传 `ResourceId` + `ResourceType:2` 定位文件） | `Url`（3 小时有效） |
| 移动 · **B 端** | `CreateMiniAppPrepareFlow` | `ResourceId`、`ResourceType:2`、`FlowName` | `LongUrl`（90 天有效） |
| PC / 移动 · **C 端**（`IsCSide=true`） | `CreateMiniAppPrepareFlow`（**PC 也用这条**） | `ResourceId`、`ResourceType:2`、`FlowName` | `LongUrl`（90 天有效） |

调用要点：

- **先判身份**：把 `DescribeUserIdentity` 的**原始返回**交给 `guide.py identity --resp '<原始返回>'` 判定（见阶段 0）。该 Tool **可能直接返回裸布尔 `true`**，**裸 `true` 就是 C 端，不是「字段缺失」**。**C 端（个人）PC 与移动端都调 `CreateMiniAppPrepareFlow`**，不要调 `CreatePrepareFlow`。
- **`FlowName` 必填**（最长 200 字符），直接取合同文件名（去掉扩展名）；不要传空。
- PC 端 `ResourceType`：`1`=模板、`2`=文件（默认）、`3`=草稿；发起文件必须显式传 `2` 并带 `ResourceId`。
- 移动端 `ResourceType` 是**必填**且只有 `1`（模板）/`2`（文件），不要照抄 PC 的 `3`。
- 可选入参（`Approvers` / `CcInfos` / `Unordered` / `Deadline` / `FlowOption` 等）**只在用户明确要求时传**，不要自行编造签署人。字段名照 `references/api_params_schema.md`，嵌套对象用小写 camelCase。
- PC 链接**3 小时有效**，用户说"链接过期了"就重新调一次，不要复用上一轮的 URL。

Tool 不可用时按宿主端分流：

- **WorkBuddy（`kind=desktop` / `cloud-mobile`）**：未连接连接器时**先触发连接器卡片**（`search_plugins` → `suggest_plugin_install`），再输出授权话术（存量/新用户两套措辞，`guide.py auth --state auto`）；**不要再声称该功能暂不支持**——Tool 已上线，授权后即可用。
- **非 WorkBuddy 平台（`kind=unknown`）**：走脚本通道 `call <Action>`，按下方「鉴权」流程引导 SIGN-TOKEN。

无论哪种情况都**不要编造链接**，也不要用模型自身能力生成合同后声称已发起。

### 阶段 3：输出话术

```bash
# B 端
python3 scripts/guide.py prepare --url <Url 或 LongUrl> --identity b
# C 端（个人）：PC / 移动都用 LongUrl，话术需带合同文件名
python3 scripts/guide.py prepare --identity c --name '<合同文件名>' --url <LongUrl>
```

B 端输出下面这句（含权限提示），**原样输出**：

```
已为您拉起当前合同文件的发起流程，您可前往{link}查看并继续后续流程。
```

> ⚠️ `{link}` 由脚本替换为 `[文件发起页](URL)`。回复前必须完成替换，禁止保留占位符，禁止改写其余文字。

C 端输出（**无权限提示**）：

```
已为您生成「{name}」的发起签署链接，您可{link}，扫码进入腾讯电子签，查看合同并继续进行丝滑的合同发起和签署流程～😊
```

---

## 二、创建模板

### 触发词

创建模板、新建模板、上传模板、做模板、把这个文件做成模板（「有没有模板 / 有没有现成的模板」属于查看模板）

### 步骤

1. **先判身份**：`IsCSide=true`（C 端 / 个人）时，**创建模板按「文件发起合同」处理**——上传 → 调 `CreateMiniAppPrepareFlow` → 输出发起签署扫码话术，**不调 `CreateEmbedWebUrl`、不拼模板创建页**：

   ```bash
   python3 scripts/guide.py template --identity c --name '<文件名>' --url <LongUrl>
   ```

   > 已为您生成「{name}」的发起签署链接，您可{link}，扫码进入腾讯电子签，查看合同并继续进行丝滑的合同发起和签署流程～😊

   > ⚠️ C 端没有模板能力，不要因此声称「C 端可创建模板」。

2. **B 端**才继续：确认文件（同阶段 1 的格式与路径规则）。
3. 上传拿 `ResourceId`（脚本通道 `upload`；MCP 通道**每次上传前都要重新调 `CreateUploadToken`** 取新 `accessToken`，再 `mcp_bridge.py upload --access-token`；一个凭证只能上传一个文件）。
4. **非 PDF 先转 PDF**：模板创建页只接受 PDF 资源，按「阶段 1b」转换后**用转换后的 `ResourceId`**（这是能否预填模板的关键）。
5. 按宿主端取地址：

```bash
# PC 端：调 CreateEmbedWebUrl（EmbedType=CREATE_TEMPLATE，BusinessId=文件 ResourceId）→ WebUrl
python3 scripts/guide.py template --url <WebUrl>

# 移动端：直接用本次上传的 ResourceId 拼小程序创建页
python3 scripts/guide.py template --resource-id <ResourceId>
```

PC 端调用要点：

- `EmbedType` 必须是 `CREATE_TEMPLATE`（不是 `MODIFY_TEMPLATE`）。
- `BusinessId` 传**转换后的 PDF** `ResourceId`（服务端仅支持 PDF 预填）；非 PDF 文件必须先按「阶段 1b」转换，**不要因为原文件是 Word 就不传 `BusinessId`**。
- 链接**3 小时有效**，每次回复都重新生成，不要复用。
- 返回 `WebUrl`；拿不到就说明「当前无法直接拉起创建页，可在模板管理中手动上传」，并给 `guide.py base view_template --identity b --token-id '<TokenId>' --link-id '<LinkId>'`，**不要编造链接**。

移动端地址由 `guide.py` 拼装（**不要手写**）。`path` 的值是「小程序内部页路径 + 它自己的 query」**整体 percent-encode** 的结果：

```text
https://res.ess.tencent.cn/cdn/h5-activity/jump-mp.html?path=%2Fpages%2Fmvp-template%2Fedit-info%3FresourceId%3D<ResourceId>%26mode%3Dcreate%26tplFile%3D%26forChoose%3Dfalse
```

反例（**错误**）：`?path=/pages/mvp-template/edit-info?resourceId=x&mode=create&tplFile=&forChoose=false`。外层解析后 `path` 只到 `resourceId=x` 为止，`mode` / `tplFile` / `forChoose` 会升为 `jump-mp` 跳转页 URL 的同级参数，进不了小程序页。

6. 原样输出话术：

```
收到，模板文件已为您上传至当前企业的创建页。您可前往{link}查看并继续创建。
```

+ `PERM_FULL` 权限提示。

---

## 三、合同查看

### 触发词

我的合同、合同列表、合同在哪看、看合同、咋查合同、签完了在哪看、我有哪些合同、列一下合同

### 两种模式（先判用户要「入口」还是「清单」）

| 用户意图 | 做法 |
|----------|------|
| 只问入口（"合同在哪看"） | 只给静态链接话术，**不要**额外调列表接口 |
| 要看清单（"有哪些合同""列一下我的合同""最近签的合同"） | 先调 `DescribeSearchOrganizationConsoleFlows` 取列表，再附入口链接 |

**清单模式（MCP 通道）**：

1. 调 `DescribeSearchOrganizationConsoleFlows`，入参 `{"Offset":0,"Limit":10}`（**默认展示 10 条**）；用户有筛选条件时按 `Filters: [{"key":"...","values":["..."]}]` 传（嵌套字段小写）。C 端同样调用该 Tool（服务端按身份返回个人数据）；若返回权限错误，只给列表页入口，**不要编造清单**。
2. 把返回值交给桥接脚本渲染，**不要自己拼表格**（表格固定 4 列：合同名称 / 签署状态 / 发起时间 / 合同详情）：

```bash
# 只有 B 端追加导流参数；C 端不加任何参数（规则见 base_functions_guide.md「导流参数」）
python3 scripts/guide.py base view_contract --json --identity b \
    --token-id '<TokenId>' --link-id '<LinkId>' | grep '"url"'
# C 端：--identity c 即可，链接保持干净
echo '<DescribeSearchOrganizationConsoleFlows 的返回>' \
  | python3 scripts/mcp_bridge.py render flow-list --url <入口链接> --limit 10
```

3. 原样输出 `_list_md`（首行「已为您展示最近 10 条合同记录：」，`_has_more` 为 true 时已自带「回复『查看更多』继续」）与 `_links_output`（入口话术）。
4. **合同详情列**：脚本优先取返回里的 `FlowUrl` / `DetailUrl` / `WebUrl` / `PreviewUrl` / `ContractUrl`；某条缺失时 `_missing_detail_flow_ids` 会列出 `FlowId` —— 逐条调 `CreateEmbedWebUrl`（`EmbedType=PREVIEW_FLOW_DETAIL`、`BusinessId=<FlowId>`）取 `WebUrl`，再用 `--detail-urls '{"<FlowId>":"<WebUrl>"}'` 重渲染。**链接 3 小时有效，取不到就展示 `-`，不要编造链接。**
5. **签署状态列**：取返回里的 `ShowStatus`（`showStatus`），按下表映射中文：1 待我补充信息 / 2 待他人补充信息 / 3 待我签署 / 4 待他人签署 / 5 已完成签署 / 6 过期未完成签署 / 7 已拒绝签署 / 8 已撤销 / 9 已撤销（未发起，复用撤销文案）/ 10 已拒绝填写 / 11 处理中 / 16 已终止 / 17 已终止 / 22 已解除 / 26 已失效 / 27 已转他人处理 / 28 待领取。**未收录的值原样展示数字，不要猜语义**；`ShowStatus` 缺失时才回退服务端文字状态（`FlowStatusDesc` / `FlowStatusName` / `StatusName` / `StatusText`），再回退 `FlowStatus`。
6. 用户说「查看更多」：**重新调用 Tool**，`Offset` 加 10（如 `{"Offset":10,"Limit":10}`），再以 `--offset 10 --limit 10` 渲染。Tool 已按服务端分页返回当前页，脚本不会二次切片，两处 Offset/Limit 必须一致。

**入口模式**：

```bash
python3 scripts/guide.py base view_contract --identity b --token-id '<TokenId>' --link-id '<LinkId>'
```

**B 端**：`guide.py base view_contract --identity b --token-id '<TokenId>' --link-id '<LinkId>'`
→ PC `/console/contract-mgr`、移动 `pages/home/home-list`，话术：

```
您可前往{link}查看和管理您的合同。
```

+ `PERM_FULL`。

**C 端（个人）**：PC 与移动端都调 `CreateMiniAppPrepareFlow` 并传 **`ToFlowList: true`**，取 `LongUrl`（该模式下**不用传** `ResourceId` / `ResourceType` / `FlowName`；**不带权限提示、不给控制台地址**）：

```bash
# 1) CreateMiniAppPrepareFlow {"ToFlowList": true} → 取 LongUrl
# 2) 渲染话术（LongUrl 必传，拿不到时 _missing_url=true、不给链接）
python3 scripts/guide.py base view_contract --identity c --url '<LongUrl>'
```

```
您可{link}，扫码进入腾讯电子签，查看您历史发起签署的全部合同～
```

> 列表口径见上方「清单模式」：固定 4 列（合同名称 / 签署状态 / 发起时间 / 合同详情）。签署状态**以 `ShowStatus` 为准**并按固定映射转中文（1→待我补充信息 … 28→待领取，完整映射见上）；未收录的值原样展示数字，**不要猜语义**。

> 与「发起合同」的区别：发起合同传 `ResourceId`/`ResourceType`/`FlowName`，拿到的 `LongUrl` 进发起页；查看合同只传 `ToFlowList:true`，拿到的 `LongUrl` **直接进合同列表页**。两者都不加导流参数（地址由服务端返回）。

---

## 四、查看模板

### 触发词

模板列表、我的模板、模板管理、模板在哪、看看模板、有哪些模板、列一下模板

### 两种模式（先判用户要「入口」还是「清单」）

| 用户意图 | 做法 |
|----------|------|
| 只问入口（"模板在哪"） | 只给静态链接话术，**不要**额外调列表接口 |
| 要看清单（"有哪些模板""列一下我的模板"） | 先调 `DescribeFlowTemplates` 取列表，再附入口链接 |

**清单模式（MCP 通道）**：

1. 调 `DescribeFlowTemplates`，入参 `{"Offset":0,"Limit":10,"ContentType":1,"WithPreviewUrl":true}`（**默认展示 10 条**；`WithPreviewUrl=true` 才会返回模板预览链接）；需要按合同类型过滤时传 `Filters: [{"key":"user-flow-type-id","values":["<类型Id>"]}]`。C 端同样调用该 Tool（服务端按身份返回个人模板）；若返回权限错误，只给 `tpl-list-c` 入口，**不要编造清单**。
2. 渲染（不要自己拼表格；表格固定 3 列：模板名称 / 创建时间 / 模板预览）：

```bash
# 只有 B 端追加导流参数；C 端不加任何参数（规则见 base_functions_guide.md「导流参数」）
python3 scripts/guide.py base view_template --json --identity b \
    --token-id '<TokenId>' --link-id '<LinkId>' | grep '"url"'
# C 端：--identity c 即可，链接保持干净
echo '<DescribeFlowTemplates 的返回>' \
  | python3 scripts/mcp_bridge.py render template-list --url <入口链接> --limit 10
```

3. 原样输出 `_list_md`（首行「已为您展示最近 10 条模板记录：」）与 `_links_output`。模板预览列取 `PreviewUrl`；缺失时 `_missing_preview_template_ids` 会提示补 `WithPreviewUrl=true`，**取不到就展示 `-`，不要编造链接**。返回的 `Templates[].TemplateId` 可直接用于模板发起：`CreatePrepareFlow` 传 `ResourceType:1` + 该 Id。
4. 翻页同合同清单：重新调 `DescribeFlowTemplates` 并递增 `Offset`（步长 10），渲染时 `--offset/--limit` 与之保持一致。

**入口模式**：

```bash
python3 scripts/guide.py base view_template --identity b --token-id '<TokenId>' --link-id '<LinkId>'
python3 scripts/guide.py base view_template --identity c
```

`--identity` 取自「用户身份判定」的 `DescribeUserIdentity`（`isCSide` 为 `true` → `c`，否则 `b`）；`--token-id` / `--link-id` 取自 Tool `CreateUserIdentityDataToken`（无入参，**每个链接单独调一次**），只有企业端需要（个人端不加参数）：

| 宿主端 · 身份 | B 端（`IsCSide=false`） | C 端（`IsCSide=true`） |
|---------------|-------------------------|------------------------|
| PC | `/console/template-mgr` | `https://res.ess.tencent.cn/cdn/h5-activity/jump-mp.html?path=/pages/mvp-template/tpl-list-c` |
| 移动端（`cloud-mobile`） | `https://res.ess.tencent.cn/cdn/h5-activity/jump-mp.html?path=/pages/mvp-template/tpl-list` | 同 PC · C 端 |

> **只有 B 端**地址会被 `guide.py` 追加导流参数（`tokenId=<TokenId>&linkId=<LinkId>`），移动端的参数在 `path` 内部，中文一并转义；**C 端不追加任何参数**。规则见 `base_functions_guide.md` 的「导流参数」。

**C 端（个人）**：PC 与移动端都跳小程序 **`tpl-list-c`**（个人版模板列表页），**不带任何导流参数**：

```bash
python3 scripts/guide.py base view_template --identity c
```

话术：

```
您可前往{link}查看和管理您的合同模板。
```

+ `PERM_FULL`。

> 身份判定统一交给 `guide.py identity --resp '<原始返回>'`：该 Tool **可能直接返回裸布尔 `true` / `false`**，**裸 `true` 就是 C 端**，不属于「字段缺失」。只有调用报错 / 返回为空 / `identity` 报错且重试无效时，才按 B 端地址继续（企业版覆盖更广），不要为身份追问用户。脚本通道没有该 Tool，按 B 端处理。

---

## 五、合同验签

验签入口为静态地址（PC 与移动端相同），走 `references/base_functions_guide.md` §12：

```bash
python3 scripts/guide.py base verify_sign
```

```
您可前往{link}，上传已签署完成的合同文件，验证签名状态。
```
