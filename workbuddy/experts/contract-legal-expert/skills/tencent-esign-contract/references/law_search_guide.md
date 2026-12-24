# 法条法规检索 — 详细操作指南

本文档为法条法规检索的详细操作指南，由 SKILL.md 引用。执行检索流程时阅读本文档。

## 阶段 1：收集检索信息

引导用户描述需要检索的法律法规内容：「请告诉我你想查询的法律法规内容，比如：劳动合同解除的相关规定、知识产权侵权的法律依据等。」

如果用户提供的描述比较笼统，可以追问具体方向（如具体法律名称、具体条款场景等）。

## 阶段 2：构建检索条件并调用

将用户的自然语言输入转换为结构化检索条件，**不超过 3 条**，每条格式为「《xxx法/规》、xxx内容」。

转换规则：
- 如果用户提到了具体法律名称（如「劳动法」「民法典」），用 `lawName` 字段精确检索
- 如果用户描述的是场景或问题（如「加班工资怎么算」），用 `_text_` 字段全文检索
- 可组合多条 TextSearch 实现更精准的检索

**⚠️ 格式强制要求（违反会直接报错，不会到达检索逻辑）**：

1. `ValueList` 必须是**字符串数组**，即使只有一个关键词也要写成 `["关键词"]`，禁止传裸字符串
2. `FieldNameList` 与 `ValueList` 的元素**必须逐下标配对且长度相等**：`FieldNameList[i]` 与 `ValueList[i]` 是一组检索条件
3. **多个关键词 = 重复字段名**，每个关键词都要有对应的字段名元素，禁止把多个关键词用空格/顿号拼接成单个字符串

```json
// ❌ 错误：ValueList 传了裸字符串（会报 parameter error）
{"FieldNameList": ["_text_"], "ValueList": "关键词1 关键词2"}

// ❌ 错误：1 个字段名配 2 个关键词，长度不配对（会报长度不一致错误）
{"FieldNameList": ["_text_"], "ValueList": ["关键词1", "关键词2"]}

// ✅ 正确：逐下标配对，多关键词时重复字段名
{"FieldNameList": ["_text_", "_text_"], "ValueList": ["关键词1", "关键词2"]}

// ✅ 正确：单关键词
{"FieldNameList": ["lawName"], "ValueList": ["劳动合同法"]}
```

> **必填格式**：`FieldNameList` 和 `ValueList` **都必须是字符串数组**。
> 常见错误写法 `{"FieldNameList": ["_text_"], "ValueList": "违约金 予以减少"}`（ValueList 写成字符串）会导致接口报参数错误；
> 正确写法是 `{"FieldNameList": ["_text_"], "ValueList": ["违约金 予以减少"]}`。脚本会自动把标量包成数组，但请按数组书写。


**先判通道**：MCP 通道直接把下方 JSON 入参交给 Tool `DescribeRiskIdentificationLawDocuments`，再 `echo '<返回>' | python3 scripts/mcp_bridge.py render law` 渲染；脚本通道（`kind=unknown`）用 `search-laws`（内部调同一接口并预渲染）。两条通道产物一致：`_results_md`（成品结果）+ `_next_steps`（后续选项）。

单条/组合检索示例（脚本通道）：

```bash
python3 scripts/tencent_esign.py search-laws '{
  "TextSearchList": [
    {"FieldNameList": ["_text_"], "ValueList": ["关键词1"]},
    {"FieldNameList": ["lawName"], "ValueList": ["法律名称"]}
  ],
  "Limit": 10,
  "Offset": 0
}'
```

多关键词全文检索示例（如用户问「劳动合同法里劳动者可以解除合同的情形」，拆成多个检索点）：

```bash
python3 scripts/tencent_esign.py search-laws '{
  "TextSearchList": [
    {"FieldNameList": ["lawName"], "ValueList": ["中华人民共和国劳动合同法"]},
    {"FieldNameList": ["_text_", "_text_", "_text_"], "ValueList": ["解除劳动合同", "未及时足额支付劳动报酬", "未依法缴纳社会保险费"]}
  ],
  "Limit": 10,
  "Offset": 0
}'
```

## 阶段 3：检索结果

### 3.1 输出（必做）

**原样输出 `_results_md`**（`search-laws` / `render law` 均返回），再按 3.3 补概览与提示。`_results_md` 已按下方 3.3 的格式预渲染（标题带原文链接、文号、前 3 个相关条款），**禁止自行从原始返回摘法条**（防条号与原文幻觉）。以下 3.2 的原始结构仅供排障与理解字段含义。

### 3.2 原始返回结构（参考）

接口返回的 JSON 结构：

```json
{
  "Response": {
    "Total": 25,
    "DocumentList": [
      {
        "Title": "中华人民共和国劳动合同法",
        "LawName": "劳动合同法",
        "LawNo": "主席令第七十三号",
        "Href": "https://...",
        "HighlightSegmentList": [
          {"SegmentType": "第四十七条", "Text": "经济补偿按劳动者..."}
        ]
      }
    ],
    "RequestId": "xxx"
  }
}
```

**字段路径**（排障时按此取值）：

1. `resp = json.loads(output)` — 解析整个 JSON 字符串
2. `response = resp["Response"]` — 取 Response 对象（dict）
3. `total = response["Total"]` — 取总数（int）
4. `docs = response["DocumentList"]` — 取文档数组（list），每个元素是 dict
5. 遍历 `docs`，每个 `doc` 是 dict：`doc["Title"]`、`doc["LawNo"]`、`doc["HighlightSegmentList"]`（list of dict）

### 3.3 展示规则

1. **概览**：「共检索到 **{Response.Total}** 条相关法律法规，为你展示最相关的 {实际展示条数} 条：」

2. **结果列表**（逐条展示，每条对应 `DocumentList` 数组中的一个 dict）：

> **📜 {doc["Title"]}**
> - 文号：{doc["LawNo"]}
> - 相关条款：
>   - **{segment["SegmentType"]}**：{segment["Text"]}
>   - **{segment["SegmentType"]}**：{segment["Text"]}

每行对应数组元素，字段映射：`doc["Title"]` → 标题、`doc["LawName"]` → 法律名称、`doc["LawNo"]` → 文号、`doc["Href"]` → 原文链接、`doc["HighlightSegmentList"]` → 相关条款数组（每项是 dict，含 `SegmentType` 和 `Text`）

展示规则：
- 默认展示前 5 条法律文档
- 每条法律最多展示 3 个最相关的条款片段（`HighlightSegmentList` 前 3 项）
- 结果超过 5 条时提示：「还有更多结果，是否继续查看？或者缩小检索范围。」
- 如果 `Href` 不为空，附上「[查看原文全文]({Href})」链接

## 翻页

用户要求查看更多结果时，使用 `Offset` 参数翻页（首次 Offset=0，第二页 Offset=10，依此类推）。

## 后续选项

每次展示结果后，原样输出 `search-laws` 返回的 `_next_steps` 字段值。
