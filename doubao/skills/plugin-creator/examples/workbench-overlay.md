# 团队项目工作台对话首页（Overlay）

本例展示默认对话首页（`overlay`）工作台的完整配置，组合欢迎区、首页推荐、预装资源、侧栏业务页面和头像菜单链接。需要随包 HTML 接管首页时，见 [工作台自定义首页示例](workbench-custom-home.md)。

从已[创建的工作台工程](../references/cli/project.md#创建项目)开始配置。

## 目录结构

```text
team-project-workbench/
├── project.json                          # dbx init 生成，resourceType 为 workbench
├── plugin.json                           # 必需：根清单
├── mcp.json                              # 可选：工作台直接调用的远端 MCP 服务
└── com.doubao/
    └── workbench/
        ├── manifest.json                 # 必需：欢迎区、推荐、侧栏和头像菜单
        ├── preinstall-resources.json     # 可选：预装已有 Skill 或插件
        └── assets/                       # 可选：Manifest 引用的图标
```

## 1. 完整配置

### plugin.json

工作台可省略 `mcpServers` 展示条目；需要自定义服务名称或简介时，按 [根清单展示字段](../references/protocols/doubao/package/plugin-json.md#展示字段) 补充。

```json
{
  "name": "team-project-workbench",
  "description": "团队项目跟踪与周报工作台",
  "extensions": {
    "com.doubao": {
      "displayName": { "zh": "团队项目工作台" }
    }
  }
}
```

### mcp.json

将占位地址替换为已部署的真实 HTTPS MCP 端点；侧栏引用的 `open_project_board` 工具须接受 `{}`、声明 `global` 入口并关联支持 `fullscreen` 的 UI Resource，见 [静态入口与 UI 来源](../references/protocols/doubao/mcp/apps/integration.md#静态入口与-ui-来源)。无需调用远程 MCP 时省略此文件，并同步移除下方 `manifest.json` 中引用该服务的 `nav.rail` 侧栏项（避免服务端报 `mcp_server_unknown`）。

```json
{
  "mcpServers": {
    "projects": {
      "type": "streamable-http",
      "url": "https://example.com/mcp"
    }
  }
}
```

### com.doubao/workbench/preinstall-resources.json

需要预装时，用 `dbx workbench resource search` 查找已有插件或 Skill，将返回的 `type`、`id` 和 `source` 写入预装清单。这里的 `id` 用于预装，`dbx pull` 使用工程 ID。可用来源见[资源来源枚举](../references/protocols/doubao/workbench/configuration.md#资源来源枚举)。无预装项时可省略此文件，或将文件内容设为 `{"preinstallResources":[]}`，并同步移除下方 `manifest.json` 中的 `home.suggestions` 推荐项（避免服务端报 `suggestion.unreferenced`）。

```json
{
  "preinstallResources": [
    { "type": "plugin", "id": "example-resource-id", "source": "store" }
  ]
}
```

### com.doubao/workbench/manifest.json

```json
{
  "schemaVersion": "1.0",
  "additionalContext": "你是团队项目助手，优先依据项目看板和周报数据回答，不编造进度。",
  "reconfig": {
    "home": {
      "mode": "overlay",
      "welcome": {
        "title": "团队项目工作台",
        "icon": "assets/welcome.png"
      },
      "suggestions": [
        {
          "target": { "type": "plugin", "id": "example-resource-id" },
          "items": [
            {
              "text": "本周项目有什么进展？",
              "prompt": "汇总本周各项目里程碑进展和阻塞项"
            }
          ]
        }
      ]
    },
    "nav.rail": {
      "mode": "overlay",
      "items": [
        {
          "text": "项目看板",
          "entrypoint": {
            "type": "global",
            "target": {
              "type": "mcp-tool",
              "tool": { "server": "projects", "name": "open_project_board" }
            }
          }
        }
      ]
    },
    "settings.more-menu": {
      "mode": "overlay",
      "items": [
        {
          "id": "help",
          "text": "使用手册",
          "action": {
            "type": "open-link",
            "target": { "type": "link", "url": "https://example.com/help" }
          }
        }
      ]
    }
  }
}
```

填写要点：

- `nav.rail`、`composer.actionbar`、`composer.model-menu`、`settings.more-menu` 均为 `reconfig` 第一层的完整 JSON 键，不可拆成嵌套对象。
- `suggestions[].target` 的 `type + id` 必须已在 `preinstall-resources.json` 声明，同一 `type + id` 只声明一组。
- 图标路径（如 `assets/welcome.png`）相对 `com.doubao/workbench/`；未准备图标时省略 `icon` 字段，回退到工作台图标。
- 需要限制可选模型或指定默认模型时，通过 `dbx workbench models list --json` 和 `dbx workbench models config --input ../models.json` 写入 `reconfig["composer.model-menu"]`，见 [选择工作台模型](../references/protocols/doubao/workbench/configuration.md#选择工作台模型)。

## 2. 调试与 PC 验收

1. 用 `dbx dev --client` 在桌面客户端预览 `home`、`nav.rail` 与 `settings.more-menu`。新建的个人工程首次预览时，按终端提示确认保存个人工作台壳，取得 `resourceId`。非交互环境需先关联工作台，再用 `dbx dev --client <client>` 指定客户端，见[桌面客户端本地预览](../references/cli/development.md#桌面客户端本地预览)。涉及新增预装资源、MCP 或交付验收时，个人工作台运行 `dbx upload` [保存个人版本](../references/cli/release.md#个人资源)，商店或企业工作台运行 `dbx preview` [上传安装测试版](../references/cli/development.md#选择调试目标)。
2. 经用户同意后，按 [工作台 PC 验收](../references/guides/workbench-ui.md#pc-验收) 核对欢迎语、首页推荐预填与预装可用性、侧栏业务页面和头像菜单链接。
