# 电商上新专家

基于商品图和SKU信息，规划并生成电商主图、商品套图、场景图与详情页，完成整套电商上新视觉。美图设计室提供。

## 类型

Agent 型（单个 AI 专家）

## 功能

通过内置 `listing-images` Skill 调用 美图设计室 AI设计 CLI，支持平台、比例、图内语言、目标市场和商品卖点配置，并在同一任务中完成追问、生成与产物交付。

## 使用示例

- 帮我把这几张产品图生成一套亚马逊主图。
- 用 1:1 比例出 Temu 电商上新，图内用英文。
- 这套运动鞋出 16:9 场景主图，卖点强调舒适颜值。

## 头像

头像已自动生成在 `avatars/` 目录下。如需替换为自定义头像，要求：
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
- WorkBuddy 根据插件清单的连接器依赖管理 CLI 和授权。

## 打包分享

```bash
zip -r designkit-listing-images.zip designkit-listing-images/
```
