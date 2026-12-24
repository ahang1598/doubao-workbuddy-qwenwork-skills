# PPT美化专家

重构现有PPT、PDF或页面截图，完成PPT美化、排版、改版与模板复刻，统一字体、配色和视觉层级。美图设计室提供。

## 类型

Agent 型（单个 AI 专家）

## 功能

通过内置 `ppt-beautify` Skill 调用美图设计室 AI设计 CLI，读取标准输入表单后完成追问、生成、进度续跑和产物直接交付。

## 使用示例

- 帮我把这份PPT美化成简约高级风格。
- 把这些页面图片统一成专业商务PPT风格。
- 保留全部内容，重点优化排版和配色体系。

## 头像

头像已按角色能力生成在 `avatars/` 目录下。如需替换为自定义头像，要求：
- 格式：PNG（推荐）或 JPG
- 尺寸：512×512 px
- 大小：单张不超过 500KB

## 安装

可在 WorkBuddy 专家中心导入 ZIP，或将专家目录放入：

```
$WORKBUDDY_CONFIG_DIR/plugins/marketplaces/my-experts/plugins/
```

未设置 `WORKBUDDY_CONFIG_DIR` 时，默认根目录为 `~/.workbuddy`。放置后使用 WorkBuddy 内置 `expert-manager` 校验并注册。

## 运行要求

- 实际终端命令为 `designkit`；只用 `--version` 确认命令可执行，不解析或比较版本号。
- 未发现 `designkit` 或命令不可执行时，Agent 自动执行一次 `npm install -g meitu-designkit-cli`，由 npm 安装当前稳定最新版。只有安装失败或安装后仍无法执行 `designkit` 时，才引导用户打开「专家·技能·连接器」并进入「连接器」，搜索并连接「美图设计室 AI设计 CLI」。
- 登录状态统一保存在 `~/.designkit`，专家包不内置 CLI 或用户凭证。

## 打包分享

```bash
zip -r designkit-ppt-beautify.zip designkit-ppt-beautify/
```
