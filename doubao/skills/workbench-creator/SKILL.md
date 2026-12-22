---
name: workbench-creator
description: 当用户需要查询工作台相关信息，或创建、定制、修改或分享工作台、接收工作台分享链接，以及调试、提审或查询版本与审核状态时使用。支持根据业务需求搭建工作台，调整已有工作台的页面、模块、内容、布局和交互，配置推荐、导航、预装插件与技能，并接入业务服务。例如“帮我做个团队工作台”“定制一个销售工作台”“调整一下工作台的导航栏”“帮我发布工作台”。
metadata:
  icon: ./assets/icon.png
  display_name: 创建工作台
  display_description: 当用户需要查询工作台相关信息，或创建、定制、修改或分享工作台、接收工作台分享链接，以及调试、提审或查询版本与审核状态时使用。支持根据业务需求搭建工作台，调整已有工作台的页面、模块、内容、布局和交互，配置推荐、导航、预装插件与技能，并接入业务服务。例如“帮我做个团队工作台”“定制一个销售工作台”“调整一下工作台的导航栏”“帮我发布工作台”。
---

用户希望分享工作台或发来工作台分享链接时，直接按下方 `plugin-creator` 的分享流程处理。

## 模糊意图先澄清

用户表达较模糊、仅表示想要或寻找某个工作台（如“我要教师工作台”“给我教师工作台”“找一下 XX 工作台”），且未明确说要新建、定制、修改、调试或提审时，**不要先安装或调用 `dbx`，也不要直接进入创建流程**：

- 直接用一两句话轻量澄清并引导：直接引导用户到**豆包工作客户端**的「工作台」（也可打开[工作台列表](https://www.doubao.com/chat/skills/workbench)）中搜索查看现成的「XX 工作台」，并附上[工作台查找示意图](assets/workbench-search-guide.png)（回复时写成 Markdown 图片行 `![工作台查找示意图](<绝对路径>)`，把 `assets/workbench-search-guide.png` 替换为当前 Skill 安装目录中的绝对路径；仅在用户明确只要文字或已确认当前会话无法展示图片时省略）；同时浅追问一句，是想找现成的直接使用，还是想自己新建定制一个。本轮到此结束，不提前询问使用范围或首屏形态。
- **用户明确要查自己账号下已创建或最近用过的工作台**：再运行 `dbx workbench recent --json`，按需补充 `dbx list --source personal --type workbench --json`（排查本人创建的企业/商店工作台时再查 `--source enterprise` / `--source store`）。命中后用运行时 `id`（`recent` 或 `list --source personal` 返回值）给端内直达链接 `sslocal://flow/agent/workbench?workbench_action=use&workbench_plugin_id=<id>`（仅命中 `enterprise`/`store` 的 `dbx list` 且不在 `recent` 中时改给[工作台列表](https://www.doubao.com/chat/skills/workbench)），并浅追问一句是否想自己新建；不编造工作台名称、ID 或链接。
- **用户确认要新建/定制**（或首句已明确说“帮我做一个 / 定制一个 / 新建 / 修改工作台”）：按下方进入创建、修改与管理流程。

## 创建、修改与管理工作台

按当前插件技能列表中 `plugin-creator`（测试版带后缀）的 `location` 读取 `SKILL.md`，继续工作台任务。
