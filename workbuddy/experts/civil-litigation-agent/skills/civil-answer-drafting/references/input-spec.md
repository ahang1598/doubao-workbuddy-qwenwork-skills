# 输入规格（input-spec.md）

> 本文件定义 civil-answer-drafting 技能的完整输入参数规格。

---

## 1. 必需输入

| 字段 | 类型 | 说明 | 必填 | 缺失处理 |
|------|------|------|------|----------|
| `case_type` | enum | 案件类型 | Yes | 无法执行，提示用户提供 |
| `opponent_claim` | text | 对方请求（一审为原告诉讼请求，二审为上诉请求，再审为再审申请理由） | Yes | 无法执行，提示用户提供 |
| `defendant_facts` | text | 被告主张的事实和理由 | Yes | 无法执行，提示用户提供 |
| `evidence_list` | list | 被告掌握的证据清单 | Yes | 无法执行，提示用户提供 |

> **v7.0.0 变更**：原 `plaintiff_claim` 字段泛化为 `opponent_claim`，以适应二审（上诉请求）和再审（再审申请理由）场景。向后兼容：当 `hearing_stage=first_instance`（默认）时，`opponent_claim` 等同于原告诉讼请求。输入中仍可使用 `plaintiff_claim` 作为别名。

### case_type 枚举值

| 值 | 适用场景 | 要素式支持 |
|----|----------|------------|
| `合同纠纷` | 买卖/租赁/借款/服务等合同类纠纷 | 支持 |
| `侵权纠纷` | 人身损害/财产损害/名誉侵权等 | 支持 |
| `劳动争议` | 劳动关系确认/工资/经济补偿/赔偿金 | 支持 |
| `婚姻家庭` | 离婚/抚养/继承/家事纠纷 | — |
| `民间借贷` | 借款合同纠纷 | 支持 |
| `物业合同` | 物业服务合同纠纷 | 支持 |
| `交通事故` | 机动车交通事故责任纠纷 | 支持 |
| `其他` | 不属于以上分类的民事案件 | — |

### hearing_stage 枚举值（v7.0.0 新增）

| 值 | 审级 | 答辩对象 | 答辩期限 | 默认 |
|----|------|----------|----------|------|
| `first_instance` | 一审 | 原告诉讼请求 | 15日（涉外30日） | **是** |
| `second_instance` | 二审 | 上诉人上诉状 + 一审判决 | 15日 | 否 |
| `retrial` | 再审 | 再审申请书 + 原审裁判 | 无明确法定期限 | 否 |

> **向后兼容**：`hearing_stage` 默认为 `first_instance`。不传参时行为与 v6.0.0 完全一致。

### evidence_list 详细结构

每项证据包含以下字段：

| 字段 | 类型 | 说明 | 必填 |
|------|------|------|------|
| `name` | string | 证据名称 | Yes |
| `source` | string | 证据来源 | Yes |
| `purpose` | string | 证明目的 | Yes |
| `pages` | string | 页码范围（坐标引用） | 推荐 |

**示例**：

```json
[
  {
    "name": "付款凭证",
    "source": "银行转账回单",
    "purpose": "证明被告已支付货款30万元",
    "pages": "p.12-15"
  },
  {
    "name": "微信聊天记录",
    "source": "被告手机截图",
    "purpose": "证明原告同意延期付款",
    "pages": "p.20-25"
  }
]
```

---

## 2. 可选输入

### 2.1 分析增强字段

| 字段 | 类型 | 说明 | 必填 | 缺失处理 |
|------|------|------|------|----------|
| `dispute_issues` | list | 双方争议焦点 | No | 自动从对方请求和被告主张中提取 |
| `procedure_objections` | list | 程序异议（如管辖异议） | No | 仅处理实体抗辩 |
| `timeline` | object | 关键时间节点 | No | 从材料中推断 |
| `plaintiff_evidence` | list | 原告/对方已提交的证据 | No | 跳过质证准备环节 |

### 2.1b 审级专属字段（v7.0.0 新增）

> 以下字段根据 `hearing_stage` 值按需提供。一审场景（默认）无需提供。

| 字段 | 类型 | 适用 hearing_stage | 说明 | 缺失处理 |
|------|------|-------------------|------|----------|
| `original_judgment` | text | `second_instance` / `retrial` | 一审判决书/原审裁判文书全文或核心内容 | 标注"原审裁判内容缺失，答辩论证可能不完整" |
| `court_that_made_judgment` | string | `second_instance` / `retrial` | 作出一审/原审裁判的法院全称 | 答辩状首部留空 |
| `case_number_original` | string | `second_instance` / `retrial` | 一审/原审案号 | 不显示原审案号 |
| `retrial_grounds` | list | `retrial` | 再审申请人主张的再审事由（法定13项中的具体项） | 标注"再审事由未明确列出，需律师补充" |

#### original_judgment 结构

```json
{
  "court": "广东省深圳市南山区人民法院",
  "case_number": "（2025）粤0305民初1234号",
  "judgment_date": "2025-08-15",
  "judgment_summary": "一审判决：被告向原告支付货款20万元及利息...",
  "key_findings": [
    "认定合同有效成立",
    "认定被告违约",
    "认定原告已交付货物"
  ],
  "disposition": "判令被告支付货款20万元及逾期利息"
}
```

#### retrial_grounds 结构

```json
[
  {
    "ground": "民诉法第211条第（二）项",
    "description": "认定的基本事实缺乏证据证明",
    "applicant_argument": "一审判决认定合同成立缺乏证据..."
  }
]
```

### 2.2 文书格式字段

| 字段 | 类型 | 说明 | 必填 | 缺失处理 |
|------|------|------|------|----------|
| `court` | string | 受诉人民法院全称 | No | 答辩状首部/尾部留空，律师自行填写 |
| `case_number` | string | 案号（如"（2025）粤0305民初1234号"） | No | 不显示案号 |
| `parties` | object | 当事人信息（答辩人+被答辩人） | No | 答辩状首部留空，律师自行填写 |
| `received_date` | date | 收到起诉状副本的日期 | No | 不评估答辩期剩余天数 |
| `procedure_type` | enum | 程序类型 | No | 默认"普通程序" |
| `output_format` | enum | 输出格式 | No | 默认 `traditional` |

#### parties 详细结构

```json
{
  "respondent": {
    "type": "natural|legal",
    "name": "张三",
    "gender": "男",
    "birth_date": "1985-06-15",
    "ethnicity": "汉族",
    "address": "广东省深圳市南山区XXX",
    "id_number": "440305198506XXXXXX",
    "phone": "138XXXX1234",
    "legal_person": null,
    "social_credit_code": null
  },
  "plaintiff": {
    "type": "legal",
    "name": "深圳市XXX科技有限公司",
    "address": "广东省深圳市福田区XXX",
    "social_credit_code": "91440300XXXXXXXXXX",
    "legal_person": "李四",
    "legal_person_title": "总经理",
    "phone": "0755-XXXXXXXX"
  }
}
```

#### procedure_type 枚举值

| 值 | 说明 | 答辩期限 |
|----|------|----------|
| `ordinary` | 普通程序（默认） | 15日 |
| `summary` | 简易程序 | 可能缩短 |
| `foreign` | 涉外案件 | 30日 |

#### output_format 枚举值

| 值 | 说明 | 默认 |
|----|------|------|
| `traditional` | 传统答辩状草稿（叙事性标准文书）+ 工作底稿 | **是** |
| `element-based` | 要素式答辩状（结构化表格）+ 工作底稿 | 否 |
| `both` | 同时输出传统式 + 要素式 + 工作底稿 | 否 |

> `element-based` 选项仅支持已建立要素映射表的案由（合同纠纷/侵权纠纷/劳动争议/民间借贷/物业合同/交通事故），无映射时自动回退到 `traditional` 并提示。

#### render_format 枚举值（v8.3.0 新增）

| 值 | 说明 | 默认 |
|----|------|------|
| `markdown` | 答辩状草稿输出为 Markdown 格式 | **是** |
| `html` | 答辩状草稿输出为 HTML 格式（法院标准排版，可直接打印/PDF） | 否 |
| `both` | 同时输出 Markdown + HTML 两种格式 | 否 |

> **参数分离原则**：`output_format` 控制**内容结构**（traditional/element-based/both），`render_format` 控制**渲染格式**（markdown/html/both），两个维度正交组合。
>
> **渲染范围**：`render_format` 仅影响输出A（答辩状草稿）。输出B（修改指引）、输出C（分析底稿）、输出D（要素式答辩状）始终为 Markdown 格式。
>
> **HTML 排版规范**：详见 [references/html-format-spec.md](./html-format-spec.md)，基于法发〔2016〕13号法院标准 + 律所共识排版参数。HTML 模板见 [templates/html/answer-template.html](../templates/html/answer-template.html)。

### dispute_issues 结构

```json
[
  "合同是否成立并生效",
  "被告是否构成违约",
  "违约金金额是否合理"
]
```

### procedure_objections 结构

```json
[
  {
    "type": "管辖异议",
    "basis": "合同约定管辖法院为被告所在地",
    "urgency": "答辩期内（15天）"
  }
]
```

### timeline 结构

```json
{
  "contract_date": "2024-03-15",
  "delivery_date": "2024-04-01",
  "payment_due": "2024-05-01",
  "lawsuit_filed": "2025-12-01"
}
```

### plaintiff_evidence 结构

```json
[
  {
    "name": "合同原件",
    "source": "原告提交",
    "purpose": "证明合同关系成立"
  }
]
```

---

## 3. 输入宽容度

### 自然语言输入

技能支持自然语言直接输入，不强制要求结构化 JSON：

```
帮我写一份答辩状。案件是买卖合同纠纷，原告要求支付货款50万元。
我们已经付了30万，只欠20万。证据有银行转账凭证。
原告的合同约定的管辖法院是他们那边，我们有管辖异议。
```

### 输入不完整时的处理

当用户输入不满足完整结构化要求时：

1. **输出已理解的部分**：先基于已有信息开始分析
2. **输出待澄清信息清单**：列出缺失或模糊的信息项
3. **合理默认值**：缺失项以合理默认值处理并在输出中标注

| 缺失项 | 默认值 | 标注 |
|--------|--------|------|
| `case_type` | "其他" | 输出标注"类型待确认" |
| `hearing_stage` | `first_instance` | 无标注（默认行为） |
| `dispute_issues` | 自动提取 | 标注"争议焦点为自动提取，请确认" |
| `plaintiff_evidence` | 跳过质证 | 标注"原告证据待补充" |
| `timeline` | 推断 | 标注"时间节点为推断，请核实" |
| `procedure_objections` | 无 | 提示"是否有程序异议需要提出" |
| `court` | 留空 | 答辩状首部/尾部"受诉法院"处留空 |
| `parties` | 留空 | 答辩状首部当事人信息处留空 |
| `received_date` | 无 | 不评估答辩期剩余天数 |
| `output_format` | `traditional` | 输出传统式答辩状+工作底稿 |
| `render_format` | `markdown` | 输出 Markdown 格式（v8.3.0 新增） |
| `original_judgment` | 无 | 标注"原审裁判内容缺失"（二审/再审时） |
| `retrial_grounds` | 无 | 标注"再审事由未明确列出"（再审时） |

---

## 4. 输入校验规则

| 校验项 | 规则 | 失败行为 |
|--------|------|----------|
| 对方请求 | 非空，包含具体金额或明确请求 | 提示用户提供具体请求内容 |
| 被告主张 | 非空 | 提示用户提供被告立场 |
| 证据清单 | 至少1项 | 提示"暂无证据支撑，建议补充后再生成" |
| 案件类型 | 在枚举范围内 | 使用默认值"其他" |
| 审级阶段 | 在枚举范围内 | 使用默认值"first_instance" |
| 渲染格式 | 在枚举范围内（markdown/html/both） | 使用默认值"markdown" |
| 当事人信息 | 如提供需完整 | 提示"当事人信息不完整，答辩状首部将留空" |
| 自认审查 | 被告主张中是否包含不利自认 | 标注风险，引用民诉法解释第92条 |
| 二审专属 | `hearing_stage=second_instance` 时建议提供一审判决 | 标注"原审裁判内容缺失，答辩论证可能不完整" |
| 再审专属 | `hearing_stage=retrial` 时建议提供再审申请理由 | 标注"再审事由未明确列出，需律师补充" |

---

## 5. 触发条件

### 主要触发关键词

| 类别 | 关键词 |
|------|--------|
| 答辩类 | "答辩状"、"如何答辩"、"应诉答辩" |
| 生成类 | "生成答辩状"、"写答辩状"、"帮我答辩" |
| 场景类 | "被告怎么答辩"、"收到起诉状怎么应诉" |
| 格式类 | "要素式答辩状"、"要素式"、"表格答辩" |
| 渲染类 | "HTML格式"、"网页格式"、"打印格式"、"法院排版" |
| 二审类 | "二审答辩状"、"被上诉人答辩"、"上诉答辩"、"二审应诉" |
| 再审类 | "再审答辩意见"、"再审被申请人意见"、"再审应诉" |

### 边界区分

| 技能 | 输出类型 | 使用场景 |
|------|----------|----------|
| **本技能 (civil-answer-drafting)** | 答辩状文书草稿 + 工作底稿 | 需要生成可直接使用的答辩状文件 |
| defense-strategy-draft | 策略分析报告 | 需要答辩策略分析，尚未准备生成文书 |
