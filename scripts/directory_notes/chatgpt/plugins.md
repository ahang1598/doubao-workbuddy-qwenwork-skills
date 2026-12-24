# chatgpt/plugins 目录说明

整理日期：2026-12-24

## 定位

ChatGPT Codex 的插件缓存，同步自 .codex/plugins/cache。目录按「来源 / 插件名 / 版本」三层组织：openai-bundled 是随客户端捆绑的插件，openai-primary-runtime 是主运行时的办公插件，openai-curated-remote 是官方精选的远程插件。同一插件可能同时缓存多个版本，因此同名条目会出现多次，目录末尾的版本号是它们的区分依据。

## 分类

| 分类 | 说明 | 条目 |
| --- | --- | --- |
| 办公文档 | Word、PDF、演示文稿、表格的创建与编辑，以及官方模板和个人模板管理 | `openai-templates`, `documents`, `pdf`, `presentations`, `spreadsheets`, `template-creator` |
| 浏览器与桌面操作 | 内置浏览器、Windows 桌面应用控制，以及应用托管的浏览器自动化运行时 | `browser`, `computer-use`, `unified-computer-use` |
| 网站与可视化 | 建站部署、ChatGPT Space 页面编辑，以及对话内的交互式可视化 | `sites`, `pages`, `visualize` |
| 开发工具 | GitHub 仓库与 PR 操作、Codex 桌面端工具、插件目录搜索与管理 | `github`, `codex-app-tools`, `plugin-management` |
| 音视频 | 音效、配乐与语音生成，以及理解上传视频的画面和语音内容 | `audiogen`, `video-tool` |
| 其他功能 | 任务规划（/plan）与 ChatGPT Work 模式里的桌面陪伴宠物 | `plan`, `work-pets` |

## 使用建议

- 做文档看「办公文档」：Word、PDF、演示文稿、表格各有一个专用插件，另有官方模板与个人模板插件。
- 需要操作网页或桌面应用时用「浏览器与桌面操作」中的插件；建站、做页面和数据可视化看「网站与可视化」。
- 同名多版本并存时，优先选目录里版本号更新的那个。
