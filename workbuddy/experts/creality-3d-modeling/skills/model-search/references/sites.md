# 候选站点与接口说明

实测日期 2026-11-23。所有结论来自现场访问，站点改版后需重新验证；脚本遇到接口失效会报 HTTP 错误，不要假设仍可用。

**文件获取的通用处理**：用户选中某模型后，若官方接口不直接返回文件流（或该站本就只支持在平台获取），标准动作是给出该模型的官方详情页 URL，由用户到官方平台按平台自身流程获取——这是完整交付，不是失败。专家只提供公开链接与元数据，不代为操作，也不处理私有或受限内容。

## 站点能力矩阵

| 站点 | 结构化检索 | 许可可见 | 文件获取 | 本技能用法 |
|---|---|---|---|---|
| 嘉立创模型商城 `model.jlc-3dp.cn` | ✅ 公开 API，中文关键词 | ✅ 结果自带 `licenseAgreement` | 官方接口不直接返回文件 | 主检索源；提供官方详情页链接 |
| Printables | ❌ JS 渲染，无结构化接口 | 详情页逐条 | 平台获取 | 人工检索链接 |
| MakerWorld | ❌ JS 渲染 | 详情页逐条 | 平台获取 | 人工检索链接 |
| Cults3D | ❌ JS 渲染 | 搜索页标 Free/价格，条款逐条 | 平台获取/付费 | 人工检索链接 |
| NASA 3D Resources（GitHub 镜像） | 静态目录 | README 声明 free and without copyright | 公开 | 科普模型入口，非打印件库 |
| Thingiverse / GrabCAD / Smithsonian 3D / Creality Cloud | 本次抓取失败（JS/403/500/404） | — | — | 不纳入，避免误导 |

## 嘉立创接口细节（非官方，逆向自前端，可能失效）

基址：`https://model.jlc-3dp.cn/api/3dpModelMall`

| 用途 | 方法与路径 | 参数 | 状态 |
|---|---|---|---|
| 关键词搜索 | POST `/modelWeb/queryPageModelInfo` | `{"modelTitle":"手机支架","pageNum":1,"pageSize":10}` | 公开 200；命中数在 `data.totalRows`，列表在 `data.modelInfoExtVOList` |
| 公开详情 | GET `/modelWeb/queryModelInfoDetail` | `?modelAccessId=<id>` | 公开 200；`data.baseModelVOList` 含文件名/格式/尺寸(mm)/体积(cm³)/字节 |
| 文件探测 | POST `/modelWeb/downloadModel` | `{"modelAccessId":...,"baseModelAccessIds":[...]}` | 只读探测；不返回文件流时脚本给出官方详情页链接，专家不代为操作 |

详情页网页：`https://model.jlc-3dp.cn/modelDetail/<modelAccessId>.html`（官方公开入口，由用户在此获取文件）。

**接口不稳定风险**：以上路径从前端 JS 包 `3dp-model-static/js/app/002699c4.*.js` 与 `db300d2f.*.js` 逆向得到，非公开文档接口。站点改版或接口策略变化都可能使其失效。不要把它当成稳定服务；每次使用以脚本实际返回为准，失败就退回官方链接。

## 结果字段口径

- `licenseAgreement` 原样呈现。注意 `CCO` 是站点对 `CC0` 的误写；`CC BY-NC-ND` 意味着免费但不可商用、不可改件。
- `modelPrice=0` 视为免费；非 0 为付费，脚本拒下。
- `modelCoverImage.fileDownloadUrl` 是带 OSS 签名的公开图片直链，仅用于展示封面，会过期；不是模型文件。
- `modelAuthor` 站点已做脱敏（如 `1**66273A`），照原样呈现，不要臆造完整用户名。

## 许可红线（随结果提示用户）

- `CC0`（站点写作 `CCO`）：可商用、免署名。
- `CC BY`：可商用，需署名原作者。
- `CC BY-SA`：衍生作品需同许可。
- `CC BY-NC`：禁止商用（含售卖打印件）。
- `CC BY-ND`：禁止改件，切片前的缩放/拆分也算改动，慎用。
- 无明确许可、IP/角色类模型：不用于转售。免费下载 ≠ 可商用。
