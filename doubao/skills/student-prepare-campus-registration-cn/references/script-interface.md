# 脚本接口

两个脚本使用Python标准库，无联网、无平台专属依赖。需Python 3.9及以上，时区数据由运行环境提供；缺失环境不应伪装成成功。简短提醒和卡片可直接生成，无需调用完整模板。

```bash
python3 scripts/build_registration_checklist.py INPUT.json --output OUTPUT.md --summary SUMMARY.json
python3 scripts/validate_registration_checklist.py --input INPUT.json --checklist OUTPUT.md --strict
```

Windows可使用环境实际提供的Python解释器。`--summary`可省略；生成器`--force`允许替换明确的输出文件，输入/输出/摘要不得同路径或同一硬链接。

输入模板：`assets/registration-intake-template.json`。保留原字段与来源范围、获取方式、授权和隐私校验。可选事项字段`depends_on: []`、`progress: pending/completed`、`time_text: ""`、`planned_time: ""`；未填时保持旧输入兼容。明确前置从原文填ID，不能只写中文后期待脚本理解。未知、自身、循环、不适用前置及前置阶段晚于后续返回2。

先按依赖排序，无依赖项按阶段、截止绝对时刻及原输入顺序。时间字段含义见事项引用；程序不解析自然语言、不判断办理耗时与计划可行性。未标依赖的旧JSON不会被自动修正。旧`user_provided`如实际是未经核实的学校要求而非明确个人事实，应改为`to_verify`；已办则按证据标`completed`。

输出Markdown面向办理取用，已办/不适用分开，材料名称保留形态数量、用途用中文，并标明当前需用或已办记录。完成凭据与异常渠道未载明可用空字符串，不为满足字段编造要求。摘要含`input_sha256`、事项数、状态统计与告警。生成前完整校验；输入错误不会覆盖已有输出。

`--strict`重算当前输入的确定性结果并逐字比较，检查事项、来源、敏感信息和基础条件；它不比较原通知，不能把`ok: true`解释为事实全部正确或办理成功。手工修改脚本生成文件后，应同步输入并重建；手工简版不受逐字一致契约限制，也不声称脚本通过。

退出码：0成功；1质量校验不通过；2参数、路径或输入结构错误；3文件读写失败。非零时修复对应问题或说明未完成，不伪造摘要。
