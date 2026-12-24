# API 参数速查（自动生成，请勿手改）

> 由 `python3 scripts/tencent_esign.py examples --markdown` 生成，
> 唯一数据源是 `scripts/tencent_esign.py` 的 `API_SPECS`（同时用于运行时校验）。
> **调用任何接口前先查本表或执行 `python3 scripts/tencent_esign.py examples <Action>`，禁止凭记忆写参数。**

## 接口清单

| 接口 | 说明 | 必填参数 |
| ---- | ---- | -------- |
| CreateBatchContractReviewTask | 创建合同审查任务（支持多文件，返回 TaskIds 数组） | ResourceIds |
| CreateContractComparisonTask | 创建合同对比任务（原版 vs 新版） | OriginFileResourceId, DiffFileResourceId |
| CreateDraftContractByPromptsTask | 创建合同起草任务 | Requirement |
| CreateEmbedWebUrl | 生成可嵌入的电子签 Web 页面链接（创建模板/预览合同等，3 小时有效） | EmbedType |
| CreateFileConvertTask | 创建异步文件转换任务（任意非 PDF 格式 → PDF） | ResourceId, ResourceType |
| CreateMiniAppPrepareFlow | 创建小程序发起合同链接（移动端，链接有效期 90 天） | 无 |
| CreatePrepareFlow | 生成可嵌入的发起流程 Web 页面 URL（PC 端文件/模板发起合同） | FlowName |
| CreatePrepareFlowGroup | 创建多文件批量发起合同组链接（当前仅支持文件发起，2~50 个子合同）；发起流程已改为逐个 CreatePrepareFlow，本接口不再调用 | FlowGroupName, ResourceType, FlowGroupInfos |
| CreateUploadToken | 获取文件上传凭证（MCP 通道上传前置步骤，无入参；一次性，一个凭证只能上传一个文件） | 无 |
| DescribeAISkillBillInfo | 查询 AI 技能额度与消耗信息 | 无 |
| DescribeBillingWebUrl | 获取计费相关的嵌入式 web 页面链接（购买页、各 AI 技能套餐购买页），返回 FeeWebUrl | LinkType |
| DescribeContractComparisonTask | 查询对比任务状态与差异 | TaskId |
| DescribeContractDiffTaskListWebUrl | 获取对比列表页面链接 | 无 |
| DescribeContractDiffTaskWebUrl | 获取对比结果可视化页面链接 | TaskId |
| DescribeContractReviewChecklistsWebUrl | 获取审查要点清单列表页的嵌入式 web 页面 URL | 无 |
| DescribeContractReviewTask | 查询审查任务状态与风险详情 | TaskId |
| DescribeContractReviewTaskListWebUrl | 获取审查列表页面链接 | 无 |
| DescribeContractReviewWebUrl | 获取审查结果可视化页面链接 | TaskId |
| DescribeDraftContractByPromptsTask | 查询起草任务状态与结果 | TaskId |
| DescribeFileConvertTask | 查询文件转换任务状态与结果（成功后取转换后的 PDF ResourceId） | TaskId |
| DescribeFlowAIBills | 查询企业（B 端）AI 合同费用账单与套餐额度（覆盖审查/对比/提取；智能起草默认免费无需查询）。C 端请改用 DescribeAISkillBillInfo | 无 |
| DescribeFlowTemplates | 查询企业的合同模板列表，支持按合同类型过滤、分页与排序 | 无 |
| DescribeRiskIdentificationLawDocuments | 法律法规检索 | 无 |
| DescribeSearchOrganizationConsoleFlows | 查询企业控制台合同（签署流程）列表，支持过滤与分页 | 无 |
| DescribeUserIdentity | 识别当前用户是否 C 端（个人）用户，返回 IsCSide（true=个人，false=企业） | 无 |
| ExportContractComparisonTask | 导出对比报告（PDF / Excel） | TaskId |
| ExportContractReviewResult | 导出审查报告（批注文件 / 摘要 Excel） | TaskId, FileType |

## CreateBatchContractReviewTask — 创建合同审查任务（支持多文件，返回 TaskIds 数组）

| 参数 | 类型 | 必填 | 说明 |
| ---- | ---- | ---- | ---- |
| ChecklistIds | Array of String | 否 | 审查清单 ID 列表（32 位字符串） |
| Comment | String | 否 | 备注（≤100 字） |
| EnableGeneralChecklist | Integer | 否 | 附加通用风险审查清单：1 启用（默认）/2 不启用，可选：1/2 |
| PolicyType | Integer | 否 | 审查尺度：0 严格（默认）/1 中立/2 宽松，可选：0/1/2 |
| ResourceIds | Array of String | 是 | 文件资源 ID 列表（最多 5 个，PDF/Word，≤10M） |
| Roles | Array of Object | 否 | 审查角色列表，每项 {Name, Description}，用于提升审查准确性 |
| UserData | String | 否 | 调用方自定义字段（base64 编码，≤1024） |

```bash
python3 scripts/tencent_esign.py call CreateBatchContractReviewTask '{"ResourceIds": ["yDRS4UUgygqdcj56UuO4zjExBQcOiB68"], "PolicyType": 0}'
```

## CreateContractComparisonTask — 创建合同对比任务（原版 vs 新版）

| 参数 | 类型 | 必填 | 说明 |
| ---- | ---- | ---- | ---- |
| Comment | String | 否 | 备注（≤50 字） |
| DiffFileResourceId | String | 是 | 新版文件资源 ID |
| OriginFileResourceId | String | 是 | 原版文件资源 ID |
| RevisionOperation | Integer | 否 | 文档修订处理：0 不做处理/1 接受所有修订（仅 doc/docx），可选：0/1 |
| Tags | Array of Object | 否 | 标签列表，每项 {TagKey, TagValue}，用于资源分类管理 |
| UserData | String | 否 | 调用方自定义字段（base64 编码，≤1024） |

```bash
python3 scripts/tencent_esign.py call CreateContractComparisonTask '{"OriginFileResourceId": "yD3XRUUckpm69xp8UyxR7Ot1rS3O6FRg", "DiffFileResourceId": "yD3XRUUckpm67vdpUu0Aw5WCqVsZj5aq"}'
```

## CreateDraftContractByPromptsTask — 创建合同起草任务

| 参数 | 类型 | 必填 | 说明 |
| ---- | ---- | ---- | ---- |
| ContractLanguage | String | 否 | 合同语言，默认 zh，可选：zh/en |
| ReferenceTemplateId | String | 否 | 参考模板资源 ID（PDF/Word，≤1M） |
| Requirement | String | 是 | 起草要求，5-1000 字 |
| RequirementFileIds | Array of String | 否 | 规定文件资源 ID 列表（最多 3 个，每个 ≤1M） |

```bash
python3 scripts/tencent_esign.py call CreateDraftContractByPromptsTask '{"Requirement": "起草一份软件开发服务合同，签署方为委托方（甲方）和开发方（乙方），项目总金额80万元，分三期支付，开发周期6个月。", "ContractLanguage": "zh"}'
```

## CreateEmbedWebUrl — 生成可嵌入的电子签 Web 页面链接（创建模板/预览合同等，3 小时有效）

| 参数 | 类型 | 必填 | 说明 |
| ---- | ---- | ---- | ---- |
| BusinessId | String | 否 | 业务资源 ID：CREATE_TEMPLATE=文件资源Id（可选，仅 PDF）；MODIFY/PREVIEW_TEMPLATE=模板Id；PREVIEW_FLOW* =合同Id；PREVIEW_SEAL_DETAIL=印章Id |
| EmbedType | String | 是 | 嵌入页面类型；创建模板用 CREATE_TEMPLATE，可选：CREATE_SEAL/CREATE_TEMPLATE/MODIFY_TEMPLATE/PREVIEW_TEMPLATE/PREVIEW_FLOW/PREVIEW_FLOW_DETAIL/PREVIEW_SEAL_LIST/PREVIEW_SEAL_DETAIL/EXTEND_SERVICE/PREVIEW_CC_FLOW/CREATE_CONTRACT_DRAFT_COOPEDIT |
| HiddenComponents | Boolean | 否 | 是否使用隐藏控件 |
| Option | Object | 否 | 页面个性化参数；嵌套字段用 camelCase |
| Reviewer | Object | 否 | 抄送人信息；嵌套字段用 camelCase |
| UserData | String | 否 | 自定义信息，仅 CREATE_TEMPLATE 支持，JSON 的 base64 编码 |

```bash
python3 scripts/tencent_esign.py call CreateEmbedWebUrl '{"EmbedType": "CREATE_TEMPLATE", "BusinessId": "yDRS4UUgygqdcj56UuO4zjExBQcOiB68"}'
```

## CreateFileConvertTask — 创建异步文件转换任务（任意非 PDF 格式 → PDF）

| 参数 | 类型 | 必填 | 说明 |
| ---- | ---- | ---- | ---- |
| ResourceId | String | 是 | 待转换的文件资源 ID（经上传获得） |
| ResourceName | String | 否 | 源文件名称 |
| ResourceType | String | 是 | 源文件格式（小写字符串，不带点），如 docx / doc / html / xlsx / png / jpg；PDF 无需转换，不要传 pdf |
| SceneTypeOversea | Integer | 否 | 场景：0=普通（默认），1=海外；查询时需与创建时一致，可选：0/1 |

```bash
python3 scripts/tencent_esign.py call CreateFileConvertTask '{"ResourceId": "yDRS4UUgygqdcj56UuO4zjExBQcOiB68", "ResourceType": "docx", "ResourceName": "劳动合同.docx"}'
```

## CreateMiniAppPrepareFlow — 创建小程序发起合同链接（移动端，链接有效期 90 天）

| 参数 | 类型 | 必填 | 说明 |
| ---- | ---- | ---- | ---- |
| Approvers | Array of Object | 否 | 合同参与方列表，最多 50 个；嵌套字段用 camelCase：approverType/approverName/approverMobile/organizationName |
| CcInfos | Array of Object | 否 | 抄送人列表，最多 50 个；嵌套字段用 camelCase：name/mobile |
| DeadlineAfterStartDays | Integer | 否 | 合同发起后多少天截止（1-30），默认 7 天 |
| FlowName | String | 否 | 合同流程名称，最长 200 字符；ToFlowList=true 时无需 |
| FlowOption | Object | 否 | 发起个性化参数；嵌套字段用 camelCase：needCreateReview/flowDisplayType/forbidEditFlow |
| Hides | Array of Int | 否 | 签署页面隐藏按钮：0=更多操作/1=拒绝签署/2=转他人处理/3=签署成功页查看详情/4=查看合同基本信息/5=撤销 |
| PageOption | Object | 否 | 小程序页面个性化参数；嵌套字段用 camelCase：hideSignCodeAfterStart |
| ResourceId | String | 否 | 资源 ID，与 ResourceType 对应：文件Id（上传获得）或模板Id；ToFlowList=true 时无需 |
| ResourceType | Integer | 否 | 资源类型：1=模板，2=文件；ToFlowList=true 时无需，可选：1/2 |
| ToFlowList | Boolean | 否 | true=只生成合同列表页入口（个人端查看合同用），LongUrl 打开即进小程序合同列表，此时 ResourceId/ResourceType/FlowName 都不用传；false/不传=正常发起合同 |
| Unordered | Boolean | 否 | 签署顺序：true 无序 / false（默认）有序，仅文件发起模式有效 |
| UserData | String | 否 | 调用方自定义字段，base64 编码，最大 1000 |
| UserFlowTypeId | String | 否 | 用户自定义合同类型 Id |

```bash
python3 scripts/tencent_esign.py call CreateMiniAppPrepareFlow '{"ResourceId": "yDRS4UUgygqdcj56UuO4zjExBQcOiB68", "ResourceType": 2, "FlowName": "软件开发服务合同"}'
```

## CreatePrepareFlow — 生成可嵌入的发起流程 Web 页面 URL（PC 端文件/模板发起合同）

| 参数 | 类型 | 必填 | 说明 |
| ---- | ---- | ---- | ---- |
| Approvers | Array of Object | 否 | 签署参与方列表，最多 50 个；嵌套字段用 camelCase：approverType/approverName/approverMobile/organizationName/recipientId/required |
| CcInfos | Array of Object | 否 | 抄送人列表，最多 50 个；嵌套字段用 camelCase：name/mobile |
| Deadline | Integer | 否 | 签署截止时间，Unix 时间戳（秒），默认 365 天后 |
| FlowDisplayType | Integer | 否 | 流程文案类型：0=合同（默认）/1=文件/2=协议/3=文书 |
| FlowId | String | 否 | 通过待发起审核的合同 Id 快速生成发起页链接 |
| FlowName | String | 是 | 合同流程名称，最长 200 字符，签署完成后作为默认下载文件名 |
| FlowOption | Object | 否 | 发起个性化参数；嵌套字段用 camelCase：canEditFlow/canEditFormField/skipUploadFile/forbidEditFillComponent/customCreateFlowDescription |
| FlowType | String | 否 | 合同类别分类（如销售合同/入职合同），最长 200 字符 |
| InitiatorComponents | Array of Object | 否 | 发起方填写控件列表；嵌套字段用 camelCase：componentType/componentValue/componentPage/fileIndex |
| IntelligentStatus | String | 否 | 智能添加填写区开关：OPEN=开启（默认）/CLOSE=关闭，可选：OPEN/CLOSE |
| NeedCreateReview | Boolean | 否 | 发起前是否需企业内部审批，默认 false |
| NeedSignReview | Boolean | 否 | 签署方企业签署前是否需内部审批，默认 false |
| ResourceId | String | 否 | 资源 ID，与 ResourceType 对应：文件Id（上传获得）/模板Id/草稿Id |
| ResourceType | Integer | 否 | 资源类型：1=模板，2=文件（默认），3=草稿，可选：1/2/3 |
| Unordered | Boolean | 否 | 签署顺序：true 无序 / false（默认）有序 |
| UserData | String | 否 | 调用方自定义字段，base64 编码，最大 20480 |
| UserFlowTypeId | String | 否 | 用户自定义合同类型 Id |

```bash
python3 scripts/tencent_esign.py call CreatePrepareFlow '{"FlowName": "软件开发服务合同", "ResourceId": "yDRS4UUgygqdcj56UuO4zjExBQcOiB68", "ResourceType": 2}'
```

## CreatePrepareFlowGroup — 创建多文件批量发起合同组链接（当前仅支持文件发起，2~50 个子合同）；发起流程已改为逐个 CreatePrepareFlow，本接口不再调用

| 参数 | 类型 | 必填 | 说明 |
| ---- | ---- | ---- | ---- |
| FlowGroupInfos | Array of Object | 是 | 子合同列表，2~50 个；嵌套字段用小写 camelCase：flowName（子合同名）/fileIds（文件资源Id数组）/deadline/unordered/approvers/flowType/flowDescription/signComponents |
| FlowGroupName | String | 是 | 合同组名称，最长 200 字符，仅限中文/字母/数字/下划线 |
| FlowGroupOptions | Object | 否 | 合同组控制参数；嵌套字段用小写 camelCase：flowGroupNeedWorkflow/approverVerifyType/selfOrganizationApproverNotifyType/otherApproverNotifyType/selfOrganizationApproverSignEach/otherApproverSignEach |
| ResourceType | Integer | 是 | 资源类型：1=模板，2=文件；当前仅支持文件发起，传 2，可选：1/2 |

```bash
python3 scripts/tencent_esign.py call CreatePrepareFlowGroup '{"FlowGroupName": "合同组_员工入职_20261123", "ResourceType": 2, "FlowGroupInfos": [{"flowName": "张三-劳动合同", "fileIds": ["yDRS4UUgygqdcj56UuO4zjExBQcOiB68"]}, {"flowName": "李四-劳动合同", "fileIds": ["yD3XRUUckpm69xp8UyxR7Ot1rS3O6FRg"]}]}'
```

## CreateUploadToken — 获取文件上传凭证（MCP 通道上传前置步骤，无入参；一次性，一个凭证只能上传一个文件）

无需参数，传 `{}` 即可。

```bash
python3 scripts/tencent_esign.py call CreateUploadToken '{}'
```

## DescribeAISkillBillInfo — 查询 AI 技能额度与消耗信息

无需参数，传 `{}` 即可。

```bash
python3 scripts/tencent_esign.py call DescribeAISkillBillInfo '{}'
```

## DescribeBillingWebUrl — 获取计费相关的嵌入式 web 页面链接（购买页、各 AI 技能套餐购买页），返回 FeeWebUrl

| 参数 | 类型 | 必填 | 说明 |
| ---- | ---- | ---- | ---- |
| LinkType | String | 是 | 链接类型：VERSION_BUY=购买页；TagForAIExtraction=智能提取套餐；TagForAIReview=审查套餐；TagForAIComparison=对比套餐，可选：VERSION_BUY/TagForAIExtraction/TagForAIReview/TagForAIComparison |

```bash
python3 scripts/tencent_esign.py call DescribeBillingWebUrl '{"LinkType": "VERSION_BUY"}'
```

## DescribeContractComparisonTask — 查询对比任务状态与差异

| 参数 | 类型 | 必填 | 说明 |
| ---- | ---- | ---- | ---- |
| Filters | Array of Object | 否 | 搜索条件列表，每项 {Name: "format-type", Values: [...]}，可按合同文本格式类型过滤（0 段落/1 标点/2 页眉页脚/3 目录/4 印章/5 序号/7 下划线） |
| ShowDetail | Boolean | 否 | 是否返回差异明细 ComparisonDetail |
| TaskId | String | 是 | 对比任务 ID |

```bash
python3 scripts/tencent_esign.py call DescribeContractComparisonTask '{"TaskId": "yDtrrUUckp94goxhxxx", "ShowDetail": true}'
```

## DescribeContractDiffTaskListWebUrl — 获取对比列表页面链接

无需参数，传 `{}` 即可。

```bash
python3 scripts/tencent_esign.py call DescribeContractDiffTaskListWebUrl '{}'
```

## DescribeContractDiffTaskWebUrl — 获取对比结果可视化页面链接

| 参数 | 类型 | 必填 | 说明 |
| ---- | ---- | ---- | ---- |
| TaskId | String | 是 | 对比任务 ID |

```bash
python3 scripts/tencent_esign.py call DescribeContractDiffTaskWebUrl '{"TaskId": "yDtrrUUckp94goxhxxx"}'
```

## DescribeContractReviewChecklistsWebUrl — 获取审查要点清单列表页的嵌入式 web 页面 URL

| 参数 | 类型 | 必填 | 说明 |
| ---- | ---- | ---- | ---- |
| Option | Object | 否 | 页面选项；嵌套字段用小写 camelCase：disableCreateChecklist（隐藏页面上的新建清单入口） |

```bash
python3 scripts/tencent_esign.py call DescribeContractReviewChecklistsWebUrl '{}'
```

## DescribeContractReviewTask — 查询审查任务状态与风险详情

| 参数 | 类型 | 必填 | 说明 |
| ---- | ---- | ---- | ---- |
| TaskId | String | 是 | 审查任务 ID（单个，禁止数组） |

```bash
python3 scripts/tencent_esign.py call DescribeContractReviewTask '{"TaskId": "yDtIFUU2tnsxxxd8"}'
```

## DescribeContractReviewTaskListWebUrl — 获取审查列表页面链接

无需参数，传 `{}` 即可。

```bash
python3 scripts/tencent_esign.py call DescribeContractReviewTaskListWebUrl '{}'
```

## DescribeContractReviewWebUrl — 获取审查结果可视化页面链接

| 参数 | 类型 | 必填 | 说明 |
| ---- | ---- | ---- | ---- |
| TaskId | String | 是 | 审查任务 ID（单个，禁止数组） |

```bash
python3 scripts/tencent_esign.py call DescribeContractReviewWebUrl '{"TaskId": "yDtIFUU2tnsxxxd8"}'
```

## DescribeDraftContractByPromptsTask — 查询起草任务状态与结果

| 参数 | 类型 | 必填 | 说明 |
| ---- | ---- | ---- | ---- |
| TaskId | String | 是 | 起草任务 ID（单个，禁止数组） |

```bash
python3 scripts/tencent_esign.py call DescribeDraftContractByPromptsTask '{"TaskId": "yD3a5UUcxxxSEruSi"}'
```

## DescribeFileConvertTask — 查询文件转换任务状态与结果（成功后取转换后的 PDF ResourceId）

| 参数 | 类型 | 必填 | 说明 |
| ---- | ---- | ---- | ---- |
| SceneTypeOversea | Integer | 否 | 场景：0=普通（默认），1=海外，需与创建时一致，可选：0/1 |
| TaskId | String | 是 | 转换任务 ID，由 CreateFileConvertTask 返回 |

```bash
python3 scripts/tencent_esign.py call DescribeFileConvertTask '{"TaskId": "yDtrrUUckp94goxhxxx"}'
```

## DescribeFlowAIBills — 查询企业（B 端）AI 合同费用账单与套餐额度（覆盖审查/对比/提取；智能起草默认免费无需查询）。C 端请改用 DescribeAISkillBillInfo

| 参数 | 类型 | 必填 | 说明 |
| ---- | ---- | ---- | ---- |
| ServiceTag | String | 否 | 套餐类型：TagForAIReview 审查 / TagForAIComparison 对比 / TagForAIExtraction 提取；不传查询全部，可选：TagForAIReview/TagForAIComparison/TagForAIExtraction |

```bash
python3 scripts/tencent_esign.py call DescribeFlowAIBills '{"ServiceTag": "TagForAIReview"}'
```

## DescribeFlowTemplates — 查询企业的合同模板列表，支持按合同类型过滤、分页与排序

| 参数 | 类型 | 必填 | 说明 |
| ---- | ---- | ---- | ---- |
| ApplicationId | String | 否 | 第三方应用号 Id（渠道版场景） |
| ContentType | Integer | 否 | 查询内容：0=模板列表及详情（默认），1=仅模板列表（更轻量），可选：0/1 |
| Filters | Array of Object | 否 | 过滤条件列表，如按合同类型 {key: user-flow-type-id, values: [类型Id]}；未分类时 values 传空字符串 |
| GenerateSource | Integer | 否 | 模板来源：0=历史/1=SaaS/2=Channel/3=OpenAPI/4=C端小程序/5=人工，可选：0/1/2/3/4/5 |
| IsChannel | Boolean | 否 | 是否渠道版 |
| Limit | Integer | 否 | 查询数量 |
| Offset | Integer | 否 | 查询起始偏移，默认 0 |
| SortCondition | Object | 否 | 排序条件；嵌套字段用小写：field（0 默认/1 创建时间/2 更新时间）、order（0 升序/1 降序） |
| UseScene | Integer | 否 | 使用场景：0=模板管理（默认），3=根据模板发起合同，可选：0/3 |
| WithPdfUrl | Boolean | 否 | 是否返回模板 PDF 链接 |
| WithPreviewUrl | Boolean | 否 | 是否返回模板预览链接 |
| WithRenderFileUrl | Boolean | 否 | 是否返回模板封面 |

```bash
python3 scripts/tencent_esign.py call DescribeFlowTemplates '{"Offset": 0, "Limit": 20, "ContentType": 0}'
```

## DescribeRiskIdentificationLawDocuments — 法律法规检索

| 参数 | 类型 | 必填 | 说明 |
| ---- | ---- | ---- | ---- |
| Limit | Integer | 否 | 返回数量，默认 10 |
| Offset | Integer | 否 | 偏移量，默认 0，用于分页 |
| TextSearchList | Array of Object | 否 | 检索条件列表，每项 {"FieldNameList": ["_text_", "lawName"], "ValueList": ["关键词"]}，两个字段都必须是数组 |

```bash
python3 scripts/tencent_esign.py call DescribeRiskIdentificationLawDocuments '{"TextSearchList": [{"FieldNameList": ["lawName"], "ValueList": ["民法典"]}, {"FieldNameList": ["_text_"], "ValueList": ["违约责任"]}], "Limit": 10, "Offset": 0}'
```

## DescribeSearchOrganizationConsoleFlows — 查询企业控制台合同（签署流程）列表，支持过滤与分页

| 参数 | 类型 | 必填 | 说明 |
| ---- | ---- | ---- | ---- |
| Cursor | String | 否 | 游标分页，与 Offset 二选一 |
| Filters | Array of Object | 否 | 过滤条件列表，每项形如 {key: 条件名, values: [值]}（嵌套字段用小写 key/values） |
| Limit | Integer | 否 | 分页大小 |
| Offset | Integer | 否 | 分页偏移量，默认 0 |

```bash
python3 scripts/tencent_esign.py call DescribeSearchOrganizationConsoleFlows '{"Offset": 0, "Limit": 20}'
```

## DescribeUserIdentity — 识别当前用户是否 C 端（个人）用户，返回 IsCSide（true=个人，false=企业）

无需参数，传 `{}` 即可。

```bash
python3 scripts/tencent_esign.py call DescribeUserIdentity '{}'
```

## ExportContractComparisonTask — 导出对比报告（PDF / Excel）

| 参数 | 类型 | 必填 | 说明 |
| ---- | ---- | ---- | ---- |
| ExportType | Integer | 否 | 0 PDF 可视化报告（默认）/ 1 Excel 差异明细，可选：0/1 |
| Ignore | Boolean | 否 | 仅 PDF 有效，true 表示去掉忽略项 |
| TaskId | String | 是 | 对比任务 ID |

```bash
python3 scripts/tencent_esign.py call ExportContractComparisonTask '{"TaskId": "yDtrrUUckp94goxhxxx", "ExportType": 0}'
```

## ExportContractReviewResult — 导出审查报告（批注文件 / 摘要 Excel）

| 参数 | 类型 | 必填 | 说明 |
| ---- | ---- | ---- | ---- |
| FileType | Integer | 是 | 1 带批注文件 / 2 摘要 Excel / 3 原始文件 / 4 无批注文件，可选：1/2/3/4 |
| TaskId | String | 是 | 审查任务 ID |

```bash
python3 scripts/tencent_esign.py call ExportContractReviewResult '{"TaskId": "yDtIFUU2tnsxxxd8", "FileType": 1}'
```

## 常见错误写法

| 接口 | ❌ 错误写法 | ✅ 正确写法 | 原因 |
| ---- | ---------- | ---------- | ---- |
| DescribeContractReviewWebUrl | `{"TaskId": ["yD1xxx","yD2xxx"]}` | `{"TaskId": "yD1xxx"}` | TaskId 必须是单个字符串，多文件请用 review-batch 或逐个调用 |
| DescribeRiskIdentificationLawDocuments | `{"TextSearchList": [{"FieldNameList": ["_text_"], "ValueList": "违约金"}]}` | `{"TextSearchList": [{"FieldNameList": ["_text_"], "ValueList": ["违约金"]}]}` | FieldNameList / ValueList 都必须是数组 |
| CreateBatchContractReviewTask | `{"ResourceIds": "yD1xxx"}` | `{"ResourceIds": ["yD1xxx"]}` | ResourceIds 必须是数组 |
| ExportContractReviewResult | `{"TaskId": "yD1xxx", "FileType": "1"}` | `{"TaskId": "yD1xxx", "FileType": 1}` | FileType 是整数，不要加引号 |
| DescribeContractComparisonTask | `{"TaskId": "yD1xxx", "ShowDetail": "true"}` | `{"TaskId": "yD1xxx", "ShowDetail": true}` | 布尔值不要加引号 |

