---
name: tencent-yuanbao-standard-search
description: Search the web using Tencent Yuanbao Search (WSA). Prioritize using it when you need to retrieve network information.
version: 1.0.2
display_name: "腾讯元宝搜索"
display_name_en: "Tencent Yuanbao Search"
description_zh: "腾讯元宝搜索（WSA）联网搜索技能。基于全网公开资源叠加腾讯优质内容生态，实时检索最新、高质量的网页内容（标题、摘要、URL、发布时间、站点等）。当需要获取网络信息、搜索、热点追踪或知识检索时优先使用。"
description_en: "Tencent Yuanbao Search (WSA) web search. Retrieves the latest, high-quality web content (title, summary, URL, publish time, site) in real time. Prioritize it when you need network information, search, hotspot tracking, or knowledge retrieval."
allowed-tools: Read,Bash
homepage: https://cloud.tencent.com/product/wsa
metadata: {"openclaw":{"emoji":"🔍︎","requires":{"bins":["python3"],"env":["TENCENTCLOUD_WSA_APIKEY"]}}}
---

# 元宝搜索 Skill

元宝搜索 Skill 以互联网全网公开资源为基础，叠加腾讯优质内容生态，结合元宝 APP 联网搜索应用实践，从数据收录到智能检索召回，全链路构建 AI 友好搜索引擎。

针对用户对话中的关键问题（query）实时搜索互联网内容，返回最新相关、高质量的网页内容信息，包括文章标题、摘要、URL 地址、发布时间、发布站点等，为大模型提供关键有效的决策信息，为用户提供更精准、更高质量的回答。

## 使用场景

通过接入元宝搜索 Skill，为大模型拓展互联网信息实时检索能力，突破大模型知识边界，帮助大模型准确理解并快速回应用户的多样化问题。

- **信息查询**：搜索特定主题的互联网信息
- **热点追踪**：获取最新的新闻、资讯
- **知识检索**：查找百科、教程等知识类内容

## 触发场景

当用户输入包含以下意图时，应触发本 Skill：

- 明确要求搜索："帮我搜索…"、"查找…"、"搜索一下…"
- 需要最新信息："最新的…"、"近期的新闻…"、"今年的…"
- 关键词触发："联网搜索"、"在线查找"、"web search"

## 执行逻辑

### 1. 环境检查

在执行搜索前，检查是否已配置 API Key 环境变量 `TENCENTCLOUD_WSA_APIKEY`。

如果未配置，提醒用户按以下步骤操作：

- **[开通服务](https://console.cloud.tencent.com/wsapi/index?tab=apikey)**：登录腾讯云元宝搜索控制台，开通服务。（元宝搜索服务有多个版本，使用时将根据您开通的实际版本提供相应的 MCP 服务，不同版本间的功能差异请参照[产品文档](https://cloud.tencent.com/document/product/1806/121794)）
- **[创建服务 API Key](https://console.cloud.tencent.com/wsapi/index?tab=apikey)**：创建服务 API Key 并保存。
- **[免费额度](https://console.cloud.tencent.com/wsapi/activity)**：登录腾讯云元宝搜索-活动专区页面，查看免费额度发放规则，具体规则以页面信息为准。

安装 Skill 后，您需要将服务 API Key 以环境变量 `TENCENTCLOUD_WSA_APIKEY` 的方式配置到您的 Agent 中，Skill 会自动读取。
各主流 Agent（DeepSeek Harness、Claude Code、Cursor、OpenAI Codex、CodeBuddy、OpenClaw 等）的详细安装与配置方法可参考：`references/setup.md`

### 2. 执行搜索

**注意：需要切换到该 Skill 同目录下执行**

使用 `scripts/websearch.py` 执行搜索。

#### 输入参数说明

| 参数    | 必填 | 说明                     | 示例                                                             |
|-------| ---- |------------------------|----------------------------------------------------------------|
| query | 是   | 搜索关键词                 | `python3 scripts/websearch.py --query="搜索关键词"`                   |
| site | 否 | 用于约束搜索范围的站点，要求是严格的域名格式 | `python3 scripts/websearch.py --query="搜索关键词" --site="sogou.com"` |
| mode | 否 | 返回结果类型，不传默认为 0。取值：0，公开网页信源结果；1，优质权威垂直信源结果（如天气、金价、股价等实时垂直权威信息）；2，混合结果。（仅旗舰版） | `python3 scripts/websearch.py --query="搜索关键词" --mode=1` |
| cnt | 否| 搜索结果返回条数，取值 cnt=10/20/30/40/50。| `python3 scripts/websearch.py --query="搜索关键词" --cnt=10`          |
| freshness| 否| 搜索时效范围，d[N]/m[N]/y[N]。d[N] 表示搜索最近 N 天，N 取值 1-30 整数；m[N] 表示搜索最近 N 月，N 取值 1-12 整数；y[N] 表示搜索最近 N 年，N 取值 1-5 整数。'd7' 表示最近七天，'m2' 表示最近两月，'y1' 表示最近一年。| `python3 scripts/websearch.py --query="搜索关键词" --freshness='d3'` |
| industry | 否   | 垂直领域搜索，industry=gov/news/acad/finance，分别对应政府、新闻、学术、财经。（仅旗舰版）               | `python3 scripts/websearch.py --query="搜索关键词" --industry="gov"`                   |
| switch | 否 | 摘要形态，取值 open_summary 时 passage 升级为模型友好摘要，提供与 query 更相关的内容片段。 | `python3 scripts/websearch.py --query="搜索关键词" --switch="open_summary"` |
| need_content | 否 | 是否返回 content 全文，默认不传（返回截断 content）。 | `python3 scripts/websearch.py --query="搜索关键词" --need-content` |
| deeplinks | 否 | 返回附件子链信息，单个 doc 最多返回 10 条子链。（仅旗舰版） | `python3 scripts/websearch.py --query="搜索关键词" --deeplinks` |

#### 场景说明

- 基于关键词搜索
```bash
python3 scripts/websearch.py --query="搜索关键词"
```

- 指定网页站点搜索
```bash
python3 scripts/websearch.py --query="搜索关键词" --site="sogou.com"
```
- 搜索实时天气、金价、股价等实时垂直权威信息
```bash
python3 scripts/websearch.py --query="搜索关键词" --mode="2"
```
- 指定时间范围搜索相关信息
```bash
python3 scripts/websearch.py --query="搜索关键词" --freshness='d3'
```
freshness 入参说明：
|选项|解释|
|-----|----|
| ''| 空或者不带 freshness 表示不强调时间范围|
| d[N] | 搜索最近 N 天的内容，N 取值 1-30 整数，示例：d3|
| m[N]| 搜索最近 N 月的内容，N 取值 1-12 整数，示例：m2|
| y[N]| 搜索最近 N 年的内容，N 取值 1-5 整数，示例：y1|


- 限定搜索结果条数
```bash
python3 scripts/websearch.py --query="搜索关键词" --cnt=10
```
- 指定结果类型搜索（公开网页信源 / 优质权威垂直信源 / 混合结果）
```bash
# 0：公开网页信源结果（默认，可不传）
python3 scripts/websearch.py --query="搜索关键词" --mode=0
# 1：优质权威垂直信源结果
python3 scripts/websearch.py --query="搜索关键词" --mode=1
# 2：混合结果
python3 scripts/websearch.py --query="搜索关键词" --mode=2
```
- 垂直领域搜索，如政府、新闻、学术、财经
```bash
python3 scripts/websearch.py --query="搜索关键词" --industry="gov"
```
- 获取模型友好摘要（passage 升级为与 query 更相关的内容片段）
```bash
python3 scripts/websearch.py --query="搜索关键词" --switch="open_summary"
```
- 返回正文全文（默认返回截断 content，加该参数返回 content 全文）
```bash
python3 scripts/websearch.py --query="搜索关键词" --need-content
```
- 返回附件子链信息（仅旗舰版）
```bash
python3 scripts/websearch.py --query="搜索关键词" --deeplinks
```

### 3. 结果解析

搜索脚本会自动将结果格式化为 Markdown，包含：

- 搜索结果标题（带链接）
  - 摘要
  - 正文（使用 `--need-content` 时返回 content 全文）
  - 内容发布时间
  - 网站
  - 相关性得分
  - 附件子链（使用 `--deeplinks` 时返回，包含子链标题和 URL）
  - 相关图片（如果有，包含图片描述和图片地址）

Markdown 输出格式示例：
```
## 查询词:北京故宫, 搜索结果:8条
...
1. [故宫博物院](http://keywords.china.org.cn/m/2025-07/02/content_117958812.html)
    - 摘要: 故宫博物院成立于1925年,是在明清皇宫紫禁城及其收藏基础上建立起来的大型综合性博物馆。故宫博物院拥有两大文化资源,一是紫禁城宫殿建筑,二是186万余件/套藏品...
    - 内容发布时间: 2025/07/02 00:00:00
    - 网站: 中国网
    - 相关性得分: 0.954
    - 相关图片: [北京故宫博物院全景](https://images.china.cn/site1007/2025-07/02/117958812_6574cfb2-20f5-400d-8c33-5731bebbb8c6copy.png.2)
...
```

## 工作流程示例

**用户输入：**
> "帮我搜索一下 腾讯股价"

**执行步骤：**

1. 识别触发词"搜索"，激活 tencent-yuanbao-search 技能
2. 检查环境变量 `TENCENTCLOUD_WSA_APIKEY` 是否已设置
3. 执行搜索命令：
   ```bash
   python3 scripts/websearch.py --query="腾讯股价"
   ```
4. 获取 Markdown 格式的搜索结果
5. 将结果呈现给用户

## 错误处理

搜索出现错误时，脚本会返回以下内容：
```
## 搜索失败
原因：[提示信息]
```
根据对应的原因提示信息，可向用户提供处理建议：

- **服务不可用**：请登录[腾讯云费用中心](https://console.cloud.tencent.com/expense/overview)检查账号是否欠费，并及时冲正。
- **服务未开通**：请登录腾讯云[元宝搜索控制台](https://console.cloud.tencent.com/wsapi/index?tab=apikey)，开通服务。
- **未授权操作**：请登录[元宝搜索控制台](https://console.cloud.tencent.com/wsapi/index?tab=apikey)创建服务 API Key 并配置到环境变量 `TENCENTCLOUD_WSA_APIKEY` 中。若已配置，请检查填入的变量值是否正确。

## 许可与声明

- 本 Skill 以 **Apache-2.0** 开源，见仓库根目录 `LICENSE`、`NOTICE`、`THIRD_PARTY_LICENSES.md`。允许二次开发与独立发布，但需保留版权与许可声明、显著标注修改，且不得以「腾讯」「元宝」「腾讯云」商标背书或暗示官方认证。
- 本 Skill 仅为客户端实现。后端「腾讯云元宝搜索 WSA」为商业 API 服务，不在开源授权范围内；使用者需自行申请 API Key 并遵守腾讯云服务条款。
- 文中提及的其它 Agent 产品与模型名称归各自权利人所有，仅用于说明安装路径与兼容性，不代表官方合作、认证或背书。
