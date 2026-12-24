# 2026-10-29修订提交（2026-10-29-r1）

本包为在原规范化衍生包上的新修订，不是上游原版。以下本次记录优先说明
现版本；后附旧SOURCE.md作为来源与此前修改历史，不代表旧结论自动沿用。

- 基线ZIP：D:\588\outputs\leisure-search-round4-20261027\validated-zips\check-hiking-gear.zip
- 基线ZIP SHA-256：0ce669e59f702d7f601c9072c757951fbc9be017e7c2517ff99615773cb9a16d
- 上游SKILL Git blob：9cc433d987700330042b5ceb312faa9370723e48
- 本次修改：短途也保留环境所需衣物、个人必需品和条件装备；减重需逐项条件依据；参考重量不作为安全门槛；同步共享可达性和验收。
- 具体逐段差异保存在本次交付evidence/check-hiking-gear.diff；未删除必需脚本、
  锁文件或运行库；原叶目录本就只有SKILL.md。完整MIT LICENSE逐字节保留。
- 本次通过的范围：四项原阻断内容修正和静态复审；独立入口、YAML、
  本地引用、CRC、路径、原许可及指定反例检查。不是实挂载测试。
- 实际Skill专属依赖：用户提供的文本、照片/记录和正常文档读取；没有
  新增CLI、SDK、MCP、脚本、浏览器或收费接口。引用链接仅为出处，
  不要求自动联网，也不打包第三方规则书、照片或网页。
- 副作用：只出具计划/解释/证据记录；文件产出限授权工作区新文件。
  不安装、上传、发送、购买、预约、发布、重启或覆盖。未来如要求执行，
  须明确具体动作并重审实际依赖、费用及权限。
- 完整宿主许可闭包与ActionHub实运行兼容性仍未核验；无本Skill特权
  执行能力，脚本/浏览器隔离专项不适用。完整门禁证据不足时，
  维持“未获完整挂载通过，不建议直接挂载（待验证）”。
- 全量历史组合去重仍保留原审查的正文缺口；本次不是新增四个Skill计数。

## 本次修订引用

- https://home.nps.gov/articles/10essentials.htm

## 既有来源与修改历史

# 来源与规范化衍生说明

名称：check-hiking-gear / 徒步装备核查与负重分配助手。本包是规范化衍生包，非上游原始发行包。
检索与核验日期：2026-10-27。

完整源码：https://github.com/pjt222/agent-almanac/blob/cabe7834815765f915822ba1f361aa4623398871/skills/check-hiking-gear/SKILL.md
仓库：https://github.com/pjt222/agent-almanac
来源文件Git blob：9cc433d987700330042b5ceb312faa9370723e48
原始内容SHA-256：f5ba74b9ebdab0f869c8f8a6e5b4a61ec88d69f2c82c6e9ba33bf324d6b8e11f
原始叶目录：skills/check-hiking-gear/；官方完整树确认仅有SKILL.md，无缺失脚本、锁文件或配套。
Karaoke原文若通过白空格恢复取得，其内容已严格匹配官方Git blob；不将未匹配文本当作原始字节。

## 许可与实际运行范围

项目许可：完整原始MIT LICENSE来自同一仓库，保留原版权行和全部条款。
包许可：源文档和派生修改沿用MIT；未打包商业规则书、地图、照片、音乐、网页或第三方代码。
依赖闭包：此文档工作流没有Skill专属可执行组件、安装图、浏览器、CLI、SDK、MCP、外部模型API或凭据；
普通宿主对话/附件读取不由本包重新许可或认证。实体工具及人为记录是输入和计划对象。
认证、数据外传、新增接口费用：本包均不要求。宿主自身处理和计费遵循其条款。
访问模式：用户输入读取与文档生成；请求保存文件时仅生成用户授权工作区新文件。
高风险操作：安装、挂载、覆盖、发送、上传、发布、订购、付款及重启均不执行；
未来要执行须另行明确授权并重新审计。缺数据时输出未知/待验证，不安装工具补齐。
运行/隔离：自然语言入口、YAML和本地引用静态检查；无特权执行，专项隔离门禁不适用。
没有安装或真实挂载，未声称ActionHub宿主的实运行认证。

## 每项实质改动

- description 改为单行普通标量且不超过200字符；name保留；适用MIT原文单独附入。
- 将Agent范围限定为用户输入的计划、稿件、表格及证据审阅；不声称实体作业或真人审批已经发生。
- 移除宽泛工具许可声明，以普通Read能力表达文档读取；叶目录原本没有可执行脚本或安装依赖。
- 加入本Skill针对性的事实、证据、未确认状态与执行边界说明，原有主体工作流和模板保留。
- {"old": "Either reduce gear (accept more risk) or choose an easier/shorter route.", "new": "Remove only nonessential load after review, redistribute appropriately, or choose an easier/shorter route; never reduce required safety protection."}
- {"old": "Rain gear if >20% precipitation chance", "new": "Rain protection appropriate to exposure"}
- {"old": "One first aid kit per 3-4 people,      │", "new": "Shared first aid only if accessible;   │"}
- {"old": "one repair kit per group                │", "new": "retain personal essentials             │"}
- {"old": "Water bottles/bladder (min 1.5L for    │", "new": "Water containers sized for duration,   │"}
- {"old": "day hike), purification if needed       │", "new": "refill gaps and reserve; treatment      │"}
- {"old": "Blister kit, bandages, pain relief,    │", "new": "Blister kit, bandages, personal needs, │"}

## 范围、质量和去重

能力：依据已知路线条件、季节、时长和成员体能，生成十项必需装备清单、重量汇总、共享装备分配及出发核查。适合日徒步和普通多日徒步准备；技术地形需另由有资质者确认装备及能力。
相似度：中；最近已有/相邻Skill：plan-hiking-tour / trail-route-planner。
区别：以实物装备盘点、称重、缺件和携带责任为产物，区别于路线与时间计划。
指令语言：英文；可生成中文。未包含地域法律、税务或监管要求。
植物/动物知识依实际物种和现场证据；专业鉴定、技术徒步或出版不由本包认证。
旧组合中只有名称的宽泛条目无法据此证明全量零覆盖；按可见原文和明确任务签名核对，
这一证据限制不被改写为已验证。

## 事实修订依据

以下是审查用参考链接，不是Skill执行依赖，也不随包复制第三方正文或图片。

- https://home.nps.gov/articles/10essentials.htm
- https://www.mountaineers.org/locations-lodges/tacoma-branch/committees/tacoma-hiking-backpacking-committee/hike-leader-resources/the-10-essentials/@@download/file/Ten%20Essentials.pdf

## 本次全文一致性复审补充

- {"before": "│ Downsize             │ Smaller first aid kit for day hikes    │", "after": "│ Downsize             │ Only remove supplies unnecessary for  │\n│                      │ assessed needs; retain personal needs │"}
- {"before": "First aid kit (group)  → strongest hiker or designated person", "after": "First aid kit (group)  → capable designated person; access and\n                          separation plan checked, not strength alone"}
