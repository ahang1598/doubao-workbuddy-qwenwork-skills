# 子 Skill 复用路由

本节服从[单一正式交付](single-formal-output.md)：仅一种正式格式、默认一份成品；内部核验资料不默认另交。

本包复用37个独立子Skill。每项按可读名称保存在 `references/atomic-skills/<slug>/`，版本与文件指纹见 `bundled-dependencies.json`，用途与必要性见[清单](skill-necessity.md)。原始入口、规则和脚本保持独立，父Skill负责组合。

1. 完整解压父包；不把解压输出管道到会提前结束的程序。按主入口的恢复脚本校验并补齐共享大数据，再运行 `scripts/resolve_subskills.py --root <恢复目录> --require-all`，应为37项可用、0项缺失。没有嵌套子Skill ZIP。
2. 按具体缺口读取相关子Skill入口，不遍历加载所有参考。`--task` 可选 capacity、competition、procurement、priority、operating、update、delivery、visualization、positioning、roadmap。任务匹配只生成候选清单，不代表每项都必须调用。
3. 查询型提供 task-scope/query-contract/result-contract 时遵守其参数和专业边界；在该子目录执行脚本。文件、可加载、工具挂载、联网成功及任务完成分别确认。
4. 先按[监管与试验来源](regulatory-trial-routing.md)匹配事实与法域；已知编号/原文可直接读取。中国药品受理、审评公示及未来竞争进度，先读[CDE子Skill](atomic-skills/cde-public-info-search/SKILL.md)，直接查官方记录；受理目录使用其中已验证的 `computer_use_tool` 路径。其他本轮外部发现型检索顺序为 seed_medical_search、实际挂载的智慧芽医药情报 ls_*、不足再 general search；已有权威材料直接复用。各子Skill不得改写用户限定范围或把历史环境说明当作当前能力证明。
5. 飞书和可视化按[呈现路由](presentation-routing.md)选择；Word、PPT、Excel、聊天与飞书协议各自适配。缺文件或校验失败时停止受影响任务并报告；用户明确接受降级后才继续有限结果。

同一个Agent可读取多个子Skill完成任务；这不是自动调用其他Agent或安装其他服务的指令。写入、上传、发布、遥测、浏览器及消息发送的授权分别遵守当前任务范围。
