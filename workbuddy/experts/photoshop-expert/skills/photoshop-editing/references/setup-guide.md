# photoshop-mcp 连接指南

本技能依赖 `photoshop-mcp` 连接器驱动本机 Adobe Photoshop。连接成功后，即可用自然语言完成抠图、调色、滤镜、加文字、改尺寸等操作。

## 一、准备工作

1. 安装 Adobe Photoshop 并完成授权（正版或已激活版本）。
2. 确认本机已安装 Python 及 pywin32（连接器依赖）。

## 二、启用连接器

1. 打开 WorkBuddy，进入「连接器」管理页。
2. 点击右上角「自定义连接器」入口，找到 `photoshop-mcp`。
3. 点击「信任 / 启用」完成连接。

## 三、验证连接

1. 启动 Photoshop。
2. 在对话中说「打开一张图片」或「当前文档信息」，若返回文档尺寸等信息即连接成功。
3. 若提示无法连接，请检查 Photoshop 是否已启动、pywin32 是否已安装。

## 四、常见问题

- **连不上**：确认 Photoshop 已启动；若为精简或破解版，部分功能（文字、AI 抠图、色彩平衡）可能不可用。
- **权限**：连接器仅在本机操作 Photoshop，不涉及外部数据上传。
- **恢复**：重新启用连接器后，重新启动一次 Photoshop 再试。

## 参考

- Adobe Photoshop 官方主页：https://www.adobe.com/cn/products/photoshop.html
- Photoshop 用户指南：https://helpx.adobe.com/cn/photoshop/user-guide.html
