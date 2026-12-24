# AI 视频提示词导演（WorkBuddy Expert）

将一句创意、脚本、分镜或已有 Prompt，转换成可直接用于 AI 视频工具的镜头级提示词。

## 包含能力

- 一句话创意 → 单条 AI 视频 Prompt
- 脚本 / 分镜 → 关键帧 + 连续 Clip Prompt 集
- 既有 Prompt → 问题诊断与定向优化
- 风格转换 → 保留叙事与镜头，仅替换视觉锚点
- Seedance 中文权重格式、通用视频 Prompt 格式
- 角色、道具、方向、光线、场景状态的连续性检查

## 包结构

```text
ai-video-prompt-director/
├── .codebuddy-plugin/plugin.json
├── agents/ai-video-prompt-director.md
├── skills/ai-video-prompt-craft/SKILL.md
├── skills/master-referral/SKILL.md
├── avatars/
│   └── expert.png
└── README.md
```

## 总导演专家引导（V1.2.0 新增）

本专家面向单条或少量镜头。同作者另有一个「总导演」专家，面向多镜头连续剧情项目，通过本专家内的场景化引导获得曝光。

- 直达链接：https://www.workbuddy.cn/share/asset?shareCode=WrzIPQe5ExtQ5ty1wmt9zS&sig=AgaUtTeyipX8rTCq
- 引导位置：`agents/ai-video-prompt-director.md` 的「总导演专家」章节 + `skills/master-referral/SKILL.md`
- 触发条件：5 镜头以上连续剧情、跨镜头一致性抱怨、成套分镜 / 时长规划需求、用户主动询问其他版本
- 频率限制：同一次对话最多一次，先交付后引导，不在回答开头出现
- 话术约束：只描述能力与适用场景差异；不主动谈获取方式、使用门槛或价值高低；不做强弱或优劣评判；不替用户下结论


## 反馈入口

专家内置使用反馈引导：用户询问反馈方式、报告问题或完成整套交付时，会收到反馈表单链接。

- 表单：AI 视频提示词导演-使用反馈
- 链接：https://rcnfsfa1icbc.feishu.cn/share/base/webpage/shrcnTbXXsCvKLQvNjV4kzpxcde
- 说明：选择题约 1 分钟，详细建议可选填，无需留下联系方式。

## 当前状态

专家配置、作者邮箱和市场头像均已补齐，可直接压缩后上传 WorkBuddy 开放平台进行测试与审核。

- V1.1.0：新增使用反馈入口（Agent 引导 + README 说明 + 版本号升级）。
- V1.1.1：新增 master-referral 技能：多镜头连续剧情、跨镜头一致性等复杂需求，引导用户到同作者的「总导演」专家。
- V1.1.2：版本号递增重新发布（与 V1.1.1 能力一致，仅版本号变更以通过平台版本校验）。
- V1.1.3：版本号递增重新发布（与 V1.1.2 能力一致；上次提交类目选择有误，本次在平台表单更正类目）。
- V1.2.0：新增「总导演」专家的直达分享链接（Agent 正文新增「总导演专家」章节，master-referral 技能升级至 1.1.0 并内置链接与呈现规范）；只讲能力差异、不涉及获取方式与优劣比较；核心交付能力未变。

头像规格：512 × 512 px PNG，文件大小小于 500KB。

## 建议测试语句

1. `我想生成一条5秒视频：雨夜里一个外卖员在便利店门口停下，抬头看见门内的灯突然熄灭。`
2. `把这段分镜转成4个连续的 Seedance 视频提示词，并设计关键帧。`
3. `诊断这段视频提示词为什么会出现角色多手、镜头跳变和场景不连续。`

## 设计原则

- 交付可复制的 Prompt，不输出冗长理论；
- 每段只有一个明确的核心动作；
- 场景必须自包含，镜头必须有来源；
- 连续视频必须保留关键帧引用和状态检查；
- 不依赖 IMA、Hermes 本地路径或任何私有 IP 内容。
