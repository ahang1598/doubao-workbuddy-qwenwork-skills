# SOURCE — electrical-estimating-review

面向电气、消防报警、弱电通信及楼宇控制接口工程，先确认承包范围、项目阶段和资料完整性，再交叉核对图纸、规格、修订及厂家资料。区分实测数量、计算量、暂估和未知项，梳理供货安装责任、施工协调、范围缺口与成本风险，仅对仍未解决的问题起草RFI，输出材料清单、冲突台账和责任矩阵，适用于报价及预埋前审核。

以下为新增来源和审核元数据，采用本包LICENSE中的MIT条款；原始文件、版权及NOTICE未更改。

静态方法资料收录。未完成宿主/模型/ActionHub运行许可闭包与隔离验证；强制不建议挂载（待验证）。

```json
{
  "name": "electrical-estimating-review",
  "chinese_name": "电气图纸范围与估算审核",
  "repo": "Avids/Electrical-estimating-skill",
  "commit": "3156180bb3e1c6e5fab9c5db56f749d1ac000398",
  "folder": "",
  "intro": "面向电气、消防报警、弱电通信及楼宇控制接口工程，先确认承包范围、项目阶段和资料完整性，再交叉核对图纸、规格、修订及厂家资料。区分实测数量、计算量、暂估和未知项，梳理供货安装责任、施工协调、范围缺口与成本风险，仅对仍未解决的问题起草RFI，输出材料清单、冲突台账和责任矩阵，适用于报价及预埋前审核。",
  "workflow": "确定专业/阶段/输出模式→资料充分性门→图纸/关联图/规格/修订/跨专业/厂家/现场顺序复核→责任/数量/施工协调→冲突及估算处理→仅未解决项RFI",
  "deliverable": "材料清单、范围缺口与图纸冲突台账、施工协调/估算风险、假设排除项、RFI草稿及范围责任矩阵",
  "green_line": "九种审核模式与资料门；图纸到规格再到修订的交叉核查；数量区分、责任引用、冲突不默选、RFI先排除已有答案；两份完整配套清单/模板。",
  "keywords": [
    "施工电气",
    "弱电接口",
    "图纸核对",
    "工程估算"
  ],
  "similarity": "中（部分历史宽泛原文缺失）",
  "dedup": "与bid-tender-review入口全文对照：前者输入既有报价/排除/单价/SoV，主交付为投标经济审查与授标建议；本项输入工程图纸/规格及跨专业/厂家资料，主交付为本承包包件的可见材料数量、责任接口、预埋协调和未解决设计问题。与construction-rfi-response全文对照：后者回复既有RFI并给指令状态，本项在报价/预埋前先审图、查已有依据再起草问题。与pm-scope-check全文对照：后者定义工程检测/技术服务目的和三档范围，不做本项电气图纸逐系统审核。",
  "boundary": "静态合同图纸范围与估算审核方法；未实际量图、报价、设计、审批、发送RFI或核实现场。入口未固定PDF/OCR/EDA读取程序。Division 26/27/28仅为所请求资料中的规格分部示例，原文不要求重新编码项目、不引用NEC/CEC/CSA等规范数值或固定法定责任；实际资料编号、合同优先级和验收标准由项目提供。根README的ChatGPT安装说明为宿主说明，不纳入任务资料的MIT结论。",
  "companions": [
    "references/review-checklist.md",
    "references/output-templates.md"
  ],
  "source_archive": "evidence/Avids--Electrical-estimating-skill-pinned.zip",
  "stars": 0,
  "stars_evidence_file": "evidence/Avids--Electrical-estimating-skill-stars-search.json",
  "dependencies": [
    [
      "承包专业范围、项目阶段和所需审核模式",
      "必需专业输入",
      "限定审图和估算责任范围",
      "SKILL.md Select the review mode/Information-gate workflow"
    ],
    [
      "图纸、规格、修订、跨专业及厂家/现场资料",
      "依问题需要读取",
      "先核对已有答案再识别缺口与矛盾",
      "SKILL.md Document review order/Review logic"
    ],
    [
      "references/review-checklist.md",
      "必需包内配套",
      "逐系统检查电气、照明、消防、通信、安全与BAS接口",
      "SKILL.md末尾"
    ],
    [
      "references/output-templates.md",
      "必需包内配套",
      "生成缺口台账、冲突矩阵、责任矩阵与RFI草稿",
      "SKILL.md末尾"
    ],
    [
      "合同优先级、资料量测依据和责任证据",
      "给确定结论时需要",
      "区分未知/假设；没有依据不能默选冲突或责任",
      "SKILL.md Cross-reference review/Scope matrix/Output rules"
    ]
  ],
  "source_url": "https://github.com/Avids/Electrical-estimating-skill/tree/3156180bb3e1c6e5fab9c5db56f749d1ac000398",
  "license": "MIT",
  "license_source_url": "https://github.com/Avids/Electrical-estimating-skill/blob/3156180bb3e1c6e5fab9c5db56f749d1ac000398/LICENSE",
  "license_sha256": "fa1a311377c4fc98378c0ab8c8834e6881b188e1b110a99fefbc2e9da61ca3b0",
  "stars_date": "2026-11-05",
  "stars_fetched_utc": "2026-11-05T09:23:46.064106+00:00",
  "stars_evidence_url": "https://api.github.com/search/repositories?q=repo%3AAvids/Electrical-estimating-skill&per_page=1",
  "source_archive_sha256": "1d8e7209c1007b12fc5ae71c063e938e6bc7455236962f93684c3b57f1b5c6da",
  "files_mapping": [
    {
      "package_path": "LICENSE",
      "source_path": "LICENSE",
      "sha256": "fa1a311377c4fc98378c0ab8c8834e6881b188e1b110a99fefbc2e9da61ca3b0",
      "git_blob_sha1": "fe2617569635e1a06db71b834155dbda78f3701d",
      "size": 1067,
      "source_url": "https://github.com/Avids/Electrical-estimating-skill/blob/3156180bb3e1c6e5fab9c5db56f749d1ac000398/LICENSE"
    },
    {
      "package_path": "README.md",
      "source_path": "README.md",
      "sha256": "eb9bf5cd50d6c85cb9e9ef21d715326be786406c03b9cc157589543b15b4abd7",
      "git_blob_sha1": "e428623e75d44f9fd9863682e72f6434c3500d97",
      "size": 7349,
      "source_url": "https://github.com/Avids/Electrical-estimating-skill/blob/3156180bb3e1c6e5fab9c5db56f749d1ac000398/README.md"
    },
    {
      "package_path": "SKILL.md",
      "source_path": "SKILL.md",
      "sha256": "5c7a9af30205275d4e6866fd55c414af24017b73b60a10b21b9b6b28716b1786",
      "git_blob_sha1": "dede6dd38bbba14fd30cfa1185d5a301e9f5273c",
      "size": 13910,
      "source_url": "https://github.com/Avids/Electrical-estimating-skill/blob/3156180bb3e1c6e5fab9c5db56f749d1ac000398/SKILL.md"
    },
    {
      "package_path": "agents/openai.yaml",
      "source_path": "agents/openai.yaml",
      "sha256": "e2b4bba7a0b3613f062f971be8754ee5c8486507aadd83c6436e95eb1e6d66cc",
      "git_blob_sha1": "6c8d6ac3b0da5b5573c1affedcd3b2ed63345533",
      "size": 157,
      "source_url": "https://github.com/Avids/Electrical-estimating-skill/blob/3156180bb3e1c6e5fab9c5db56f749d1ac000398/agents/openai.yaml"
    },
    {
      "package_path": "references/output-templates.md",
      "source_path": "references/output-templates.md",
      "sha256": "c245f6ca8d1396f998723dfe043cce5e88642290f16814d61dfe34d0d4d49d80",
      "git_blob_sha1": "a411fb80fd0c084a512af48bfe69aec14bc1c2b9",
      "size": 1191,
      "source_url": "https://github.com/Avids/Electrical-estimating-skill/blob/3156180bb3e1c6e5fab9c5db56f749d1ac000398/references/output-templates.md"
    },
    {
      "package_path": "references/review-checklist.md",
      "source_path": "references/review-checklist.md",
      "sha256": "19bb03a66ddcb2d8dcb4762e020ac83394e86dec93c2285e683534ffe820831e",
      "git_blob_sha1": "559430c6f3db9d644a40b4e116b507ae8b1d8f91",
      "size": 2278,
      "source_url": "https://github.com/Avids/Electrical-estimating-skill/blob/3156180bb3e1c6e5fab9c5db56f749d1ac000398/references/review-checklist.md"
    }
  ],
  "source_url_verification": "按官方固定提交归档及注释确认完整根目录；固定HTML请求超时，未宣称页面抓取成功。",
  "instruction_language": "English",
  "category": "engineering",
  "status": "静态方法资料收录；非运行门通过的安装包",
  "project_license_verdict": "MIT原文核验",
  "package_content_verdict": "原始任务文件适用MIT；SOURCE为新增来源元数据，原文件字节未改",
  "execution_license_verdict": "未指定第三方可执行任务依赖；宿主/模型/ActionHub完整运行许可闭包未确认",
  "runtime_isolation_verdict": "运行环境与隔离未确认",
  "mounting_verdict": "强制不建议挂载（待验证）",
  "confirmation_gate": "静态资料阅读与工作区打包不需要；实际安装/写外部系统需另行授权",
  "dynamic_validation": "未执行、安装或挂载目标Skill",
  "dependencies_detail": [
    {
      "skill": "electrical-estimating-review",
      "dependency": "承包专业范围、项目阶段和所需审核模式",
      "requirement": "必需专业输入",
      "purpose": "限定审图和估算责任范围",
      "authentication": "资料输入无需密钥；宿主账户未审核",
      "data_egress": "入口未指定外部发送；宿主/模型数据处理未确认",
      "network_cost": "静态资料未指定网络或计费调用；宿主成本未核",
      "access_mode": "资料分析及草稿输出",
      "side_effects": "草拟本地文档；未指定库存/合同/外部系统写入",
      "controls": "提供当前项目资料，未知项保留；外部实际动作需另行授权",
      "failure_behavior": "输入不足不能给确定结论；入口未约定软件重试或事务回滚",
      "evidence": "SKILL.md Select the review mode/Information-gate workflow"
    },
    {
      "skill": "electrical-estimating-review",
      "dependency": "图纸、规格、修订、跨专业及厂家/现场资料",
      "requirement": "依问题需要读取",
      "purpose": "先核对已有答案再识别缺口与矛盾",
      "authentication": "资料输入无需密钥；宿主账户未审核",
      "data_egress": "入口未指定外部发送；宿主/模型数据处理未确认",
      "network_cost": "静态资料未指定网络或计费调用；宿主成本未核",
      "access_mode": "资料分析及草稿输出",
      "side_effects": "草拟本地文档；未指定库存/合同/外部系统写入",
      "controls": "提供当前项目资料，未知项保留；外部实际动作需另行授权",
      "failure_behavior": "输入不足不能给确定结论；入口未约定软件重试或事务回滚",
      "evidence": "SKILL.md Document review order/Review logic"
    },
    {
      "skill": "electrical-estimating-review",
      "dependency": "references/review-checklist.md",
      "requirement": "必需包内配套",
      "purpose": "逐系统检查电气、照明、消防、通信、安全与BAS接口",
      "authentication": "资料输入无需密钥；宿主账户未审核",
      "data_egress": "入口未指定外部发送；宿主/模型数据处理未确认",
      "network_cost": "静态资料未指定网络或计费调用；宿主成本未核",
      "access_mode": "资料分析及草稿输出",
      "side_effects": "草拟本地文档；未指定库存/合同/外部系统写入",
      "controls": "提供当前项目资料，未知项保留；外部实际动作需另行授权",
      "failure_behavior": "输入不足不能给确定结论；入口未约定软件重试或事务回滚",
      "evidence": "SKILL.md末尾"
    },
    {
      "skill": "electrical-estimating-review",
      "dependency": "references/output-templates.md",
      "requirement": "必需包内配套",
      "purpose": "生成缺口台账、冲突矩阵、责任矩阵与RFI草稿",
      "authentication": "资料输入无需密钥；宿主账户未审核",
      "data_egress": "入口未指定外部发送；宿主/模型数据处理未确认",
      "network_cost": "静态资料未指定网络或计费调用；宿主成本未核",
      "access_mode": "资料分析及草稿输出",
      "side_effects": "草拟本地文档；未指定库存/合同/外部系统写入",
      "controls": "提供当前项目资料，未知项保留；外部实际动作需另行授权",
      "failure_behavior": "输入不足不能给确定结论；入口未约定软件重试或事务回滚",
      "evidence": "SKILL.md末尾"
    },
    {
      "skill": "electrical-estimating-review",
      "dependency": "合同优先级、资料量测依据和责任证据",
      "requirement": "给确定结论时需要",
      "purpose": "区分未知/假设；没有依据不能默选冲突或责任",
      "authentication": "资料输入无需密钥；宿主账户未审核",
      "data_egress": "入口未指定外部发送；宿主/模型数据处理未确认",
      "network_cost": "静态资料未指定网络或计费调用；宿主成本未核",
      "access_mode": "资料分析及草稿输出",
      "side_effects": "草拟本地文档；未指定库存/合同/外部系统写入",
      "controls": "提供当前项目资料，未知项保留；外部实际动作需另行授权",
      "failure_behavior": "输入不足不能给确定结论；入口未约定软件重试或事务回滚",
      "evidence": "SKILL.md Cross-reference review/Scope matrix/Output rules"
    }
  ],
  "changes": [
    "保留所选完整源目录全部文件及原字节",
    "以frontmatter name作为ZIP顶层目录名",
    "新增SOURCE.md；制造项额外复制原仓库根LICENSE与NOTICE.md"
  ],
  "omissions": "所选目录无遗漏；制造项未包含与本项无关的其他Skills及仓库级目录"
}
```
