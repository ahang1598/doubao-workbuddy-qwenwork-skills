# 来源与规范化衍生说明

名称：group-trip-negotiator / 朋友同行预算与分摊协商助手。本包是规范化衍生包，非上游原始发行包。
检索与核验日期：2026-10-27。

完整源码：https://github.com/mohitagw15856/pm-claude-skills/blob/v83.0.0/skills/group-trip-negotiator/SKILL.md
仓库：https://github.com/mohitagw15856/pm-claude-skills
来源文件Git blob：b51c3da0ea72a65802ca4c6b2a85a2033bbbba4e
原始内容SHA-256：90ccd6dec624a0c6862f9fe45a7ed150919cbec37c21049af8b8ce20acfccbb0
原始叶目录：skills/group-trip-negotiator/；官方完整树确认仅有SKILL.md，无缺失脚本、锁文件或配套。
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
- {"old": "then the booker books.", "new": "then, after explicit participant approval, the human booker may book."}
- {"old": "One tracking app, one settle-up date", "new": "One shared-pot record with defined fields, one settle-up date"}
- {"old": "the tracking app choice", "new": "the shared-record fields"}
- {"old": "app + settle-up date", "new": "record fields + settle-up date"}
- {"wiki_reference_normalization_count": 3}

## 范围、质量和去重

能力：按成员预算上限、住宿差异和退出期限，起草私密预算收集话术、决策负责人表、房费分摊及取消协议。适合朋友或家庭结伴出行；重点是出发前达成共同规则，产物不含实际订票或付款。
相似度：中；最近已有/相邻Skill：travel-planner / universal-planner。
区别：产物是同行预算、决策授权与分摊协议，区别于目的地选线和日程排布。
指令语言：英文；可生成中文。未包含地域法律、税务或监管要求。
植物/动物知识依实际物种和现场证据；专业鉴定、技术徒步或出版不由本包认证。
旧组合中只有名称的宽泛条目无法据此证明全量零覆盖；按可见原文和明确任务签名核对，
这一证据限制不被改写为已验证。

## 最终正文复查修订

- {"old": "48-hour veto windows, then it's booked — motion beats consensus", "new": "48-hour review windows, followed by explicit agreement before a human books"}
