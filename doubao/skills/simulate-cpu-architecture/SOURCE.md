# SOURCE — simulate-cpu-architecture

类型：规范化审阅衍生包；不是上游原 ZIP，不是全门禁已通过或已挂载包。
上游：https://github.com/pjt222/agent-almanac/blob/cabe7834815765f915822ba1f361aa4623398871/skills/simulate-cpu-architecture/SKILL.md
仓库：https://github.com/pjt222/agent-almanac
固定提交：cabe7834815765f915822ba1f361aa4623398871
检索日期：2026-10-29
原始 SKILL.md SHA-256：c7c78ceb2d5128b3cfccd1305ab1f48c9792431fa6bb90e2a7d14631931dbc66
原始 Git blob：99152e385d1039c94a49f2fd1baa4e511d4d6adb，与已保存官方 Git 树的 blob 标识一致。
LICENSE：完整保留固定提交原字节；SHA-256：7dd87c12a1f01f17cdb288f58bee125f9e214e6a36d327c7e241ff481d93587a。
许可证 URL：https://github.com/pjt222/agent-almanac/blob/cabe7834815765f915822ba1f361aa4623398871/LICENSE

## 修改
- description 改为不超过 200 字符的单行标量，权限声明为 Read。
- 把组合逻辑、时序逻辑及布尔方法附为参考文档，不作为新增独立 Skill 计数。
- 把必需兄弟方法调用改为读取包内方法；保留参考中的条件工具提及并声明未验证。
- 明确本派生范围为纸面/对话轨迹，不报告实际模拟器、综合或实物测试成功。

## 本轮正文修订（2026-10-29，1.1-content-review）
- 修改实际 SKILL.md 五步工作流、ISA/数据通路/控制表、示例和验收清单，保留原能力方向。
- 采用统一参考机：8 位数据、16 位指令、8 位 PC/字节地址、R0-R3 全可写、Harvard 256+256 字节、多周期无流水/等待。
- 指令字段、LDI/MOV/SUBI 等操作码、保留字段、直接寻址、大端字节序、PC+2/回绕及绝对偶数分支目标完整定义。
- 标明 ADD/SUB/AND/OR 及 SUBI 标志规则，SUB 的 C 表示无借位；LD/ST/LDI/MOV/分支/HALT 保留标志。
- 重写每阶段控制使能：默认关闭；STORE 从 MEM_ST 直接返回 FETCH，不走 WB，不写寄存器/标志。
- 规定 HALT、非法编码、奇地址和异常 FSM 状态进入终止/陷阱的行为及复位规则。
- 新增 references/reference-isa.md（本地编写，MIT），包含 11 条实际机器码、六轮循环快照、初始四周期及边界样例；期望 41 指令/156 周期。
- 同步修改三个原参考文件：改为读取包内方法，纠正 2FF 同步器适用范围、非法状态恢复、最小化证明及纸面时序验证边界。
- 原审阅 ZIP 保留不变；本包为另存的修正衍生包，上游 GitHub 未修改。逐文件差异与验证结果见包外验收资料。

## 配套
- references/design-logic-circuit.md ← https://github.com/pjt222/agent-almanac/blob/cabe7834815765f915822ba1f361aa4623398871/skills/design-logic-circuit/SKILL.md
- references/build-sequential-circuit.md ← https://github.com/pjt222/agent-almanac/blob/cabe7834815765f915822ba1f361aa4623398871/skills/build-sequential-circuit/SKILL.md
- references/evaluate-boolean-expression.md ← https://github.com/pjt222/agent-almanac/blob/cabe7834815765f915822ba1f361aa4623398871/skills/evaluate-boolean-expression/SKILL.md
- references/reference-isa.md 为本轮本地新增规格与示例，非上游原始附件。
配套方法不会作为新增 Skill 计数。源文件未经执行。

## 功能及去重
定义小型 CPU 的 ISA、ALU/寄存器数据通路及控制信号，逐周期跟踪指令对寄存器和存储器的影响。适合计算机体系结构教学与原型初步核对；不代表 HDL 仿真、综合或实物时序签核。
最近既有能力：build-sequential-circuit / embedded-review。
相似度：中（有组合关系，产物及验证层级不同）。
区别：新增 ISA、CPU 数据通路、控制信号及指令执行状态轨迹；不重复交付单个时序电路设计或固件代码审查。
核对了用户 67 项名称、上一轮四项正文及可取得近邻正文；
未取得全部 67 项原始正文，不声称全量语义去重。
主要分类：工程。关键词：CPU architecture, ISA, datapath。
指令语言：英文。规范边界：不预设地区法规；不是工程认证、临床结论或实物验收。

## 依赖与副作用
指定范围使用资料阅读及对话中的手工分析，不携带可执行脚本、锁文件或安装钩子。
参考内容有条件求解器和原始软件/HDL选择；未删去依赖提及或声称其许可闭包通过。
没有 Skill 特定账户、令牌或凭据要求。源示例没有执行。
宿主与模型的确切版本、许可、出站数据、费用、部署和工具权限未知。
Read 仅是声明，不能证明 ActionHub 沙箱或实际只读。
不运行代码、写文件、实验、发布、发送、支付或更改项目状态。
资料不足时列出未验证项，不伪造结论或试验。
执行确认状态：本轮只准备审阅 ZIP；后续执行需另行授权和验收。

## 分项结论
入口及配套：静态通过。
项目及实际包内指令许可：MIT，保留原版权与出处；本地规范化修改已披露。
完整运行许可：许可证未通过（证据不足）。
ActionHub 环境与权限边界：未确认；未安装、未挂载、未执行兼容性测试。
最终：许可证未通过（证据不足）；运行环境与隔离未确认；强制不建议挂载（待验证）。

## 热度
来源仓库 GitHub Stars：42，2026-10-27 官方 API 历史快照。
2026-10-29 实时 API 未成功取得；不把历史值标为本轮实时数据。
