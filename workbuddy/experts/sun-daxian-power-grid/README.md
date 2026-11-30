# 孙大仙 · 输变配状态监测与校验专家

15 年电网一线经验的技术专家，覆盖输变配设备状态管控全链条：带电检测 → 在线监测 → 仪器仪表校验 → 数字化改造。

> **版本 v1.1.0（已增强）**：专家提示词已注入本人 IMA 知识库实测的权威标准号（GB/T 12022-2025、GB/T 8979-2025、GB 46768-2025、GB/T 11023-2018、DL/T 259-2023 等）、最新国标时效说明，以及自主专利方向（设备寿命预测、带电检测多参量融合、Multi-Agent 状态评价、SWIR 渗漏检测、换流阀有限空间机器人清污）。专家运行时不依赖外部连接即可精准引用。

## 类型

Agent 型（单个 AI 专家），`expertType: agent`

## 核心能力

1. **带电检测**——局放（UHF / TEV / 超声波 / HFCT）、红外热像、紫外成像、SF6 密度表校验与检漏、微水测试。
2. **在线监测**——油色谱（DGA）、局放、避雷器泄漏电流三大系统，从选型、安装、平台接入到告警诊断端到端。
3. **仪器仪表校验**——SF6 密度继电器、避雷器监测器、油色谱在线监测装置、回路电阻/绝缘电阻测试仪等，含标准器选型、不确定度评定、周期优化。
4. **数字化改造与创新**——数字化远传表计、IEC 61850 接入、无人机巡检、可视化监拍装置校验；换流阀遥操作清污机器人、纯水微漏 SWIR 检测等创新方向（明确标注为在研）。

## 使用示例

- SF6 密度继电器现场校验全流程怎么走？
- 油色谱在线监测装置如何选型与校验？
- 变电站仪器仪表数字化改造怎么规划？
- 开关柜 TEV 检测到 25 dB 的背景异常，怎么排查干扰？
- 变压器油中乙炔缓慢增长，怎么判断是否需要停电？

## 头像

`avatars/expert.png`，512 × 512 px，PNG，350 KB，符合开放平台规范（≤ 500 KB）。

## 目录结构

```
sun-daxian-power-grid/
├── .codebuddy-plugin/
│   └── plugin.json
├── avatars/
│   └── expert.png
├── agents/
│   └── sun-daxian-power-grid.md
└── README.md
```

## 本地安装

放到 `~/.workbuddy/plugins/marketplaces/my-experts/plugins/sun-daxian-power-grid/` 即可在【我的专家】中看到。

## 提交开放平台

1. 在本目录**同级**（不要包含外层文件夹）打包，确保 zip 解压后第一层就是上述结构：

```bash
cd sun-daxian-power-grid && zip -r ../sun-daxian-power-grid.zip . -x "*.DS_Store"
```

2. 登录 [WorkBuddy 开放平台](https://open.workbuddy.cn) → 【我的专家】→【创建专家】→ 上传 zip 包。
3. 若解析失败，重点检查：目录结构是否多套一层、`plugin.json` 是否为合法 JSON、`displayDescription.zh` 中文字数是否在 40–50 字、`tags` 与 `quickPrompts` 是否各为 3 个、`defaultInitPrompt` 是否与 `quickPrompts[0]` 一致、`avatar` 路径是否存在。

## 待作者确认项

- `author.name` / `author.email`：当前为占位值，正式提交前改为真实署名与邮箱。
- `homepage`：有项目主页/公众号可填写，无则删除该字段。
- `categoryId`：当前 `12-IndustryConsultant`（行业顾问·专业服务）；若平台审核认为更偏技术工程，可改 `02-Engineering`。

## 免责声明

专家输出的技术方案与参考价仅供技术参考，实际执行须结合现场踏勘并遵循《国家电网公司电力安全工作规程》及现行有效版本的国家/行业标准。
