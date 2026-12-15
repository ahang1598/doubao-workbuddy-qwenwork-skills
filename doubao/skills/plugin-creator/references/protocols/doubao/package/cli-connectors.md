# 业务 CLI 连接器配置

声明业务命令行工具的安装、授权和状态检查。业务 CLI 自行管理登录态，其授权与 `dbx auth` 开发者登录独立。只有插件运行时需要调用业务命令才声明连接器；开发使用的 `dbx` 或托管平台 CLI 不属于交付组件。

这是豆包插件包的 CLI 声明扩展，不继承 MCP 的连接、工具调用或 OAuth 消息格式。下文定义宿主如何选择并执行配置的命令；业务命令的参数、输出和退出码由所接入的 CLI 自身定义。

## 文件位置与最小示例

固定为 `com.doubao/cli.json`，无需在 `plugin.json` 重复登记。将以下包名、命令及状态正则替换为实际工具配置：

```json
{
  "connectors": {
    "route-helper": {
      "install": { "default": ["npm install -g @example/route-helper"] },
      "versionCheck": { "default": ["route-helper version"] },
      "auth": { "default": ["route-helper login"] },
      "unAuth": { "default": ["route-helper logout"] },
      "status": { "default": ["route-helper status"] },
      "statusMatchRegex": "^logged in as .+$"
    }
  }
}
```

## 字段定义

以下连接器子字段位于 `connectors.<名称>`。命令映射使用 `darwin`、`linux`、`win32`、`default` 为键，值为非空字符串数组。

| 字段 | 类型 | 必填 | 约束与取值来源 |
| --- | --- | --- | --- |
| `connectors` | object | 是 | 非空，每包最多 1 个连接器；名称非空、无首尾空白，且不与 MCP 服务同名 |
| `install` | 命令映射 | 是 | 使用目标宿主支持且可访问的包源安装业务工具 |
| `versionCheck` | 命令映射 | 否 | 工具提供的版本查询命令 |
| `auth` | 命令映射 | 按鉴权需要 | 工具的登录或授权入口 |
| `unAuth` | 命令映射 | 否 | 退出登录或撤销授权；具体清理由业务 CLI 实现 |
| `status` | 命令映射 | 按鉴权需要 | 查询授权状态的命令 |
| `statusMatchRegex` | string | 配置授权时提供 | 合法正则，匹配 `status` 标准输出表示已授权；按实际输出编写 |

## 命令选择与执行语义

- 每个已提供的命令映射须含 `linux` 或 `default`，每条命令非空。优先当前系统项，缺少时回退 `default`。
- Linux 选中的安装项只支持 npm 安装，推荐 `npm install -g <包名>`；多条命令分项顺序执行，任一失败即安装失败。不支持随包二进制文件或 Package 型连接器。
- 需要授权时同时配置 `auth`、`status` 和 `statusMatchRegex`。退出码、标准错误用于诊断，不能用正则结果代替执行错误。
- 配套 [业务 Skill](business-skills.md) 说明适用请求、业务命令参数、输出和退出码，以及未安装、未授权、无网络和执行失败时的处理。真实凭据不写入 `cli.json`。
- 单项安装、授权或状态检查失败只停用对应 CLI；JSON 或根结构无效、无法定位错误项时停用 CLI 模块，其他能力不受影响。

以上述配置在 Linux 执行为例：没有 `linux` 项时选择 `default` 安装命令；授权后执行 `route-helper status`，只有命令执行成功且标准输出匹配 `statusMatchRegex` 才判定已授权。安装成功、版本可读和已授权是三个不同状态；业务调用仍可因资源权限或网络错误失败。

## 修改与验证

在目标宿主分别验证安装、授权和业务调用。修改 `cli.json` 后，个人工程用 `dbx upload` 保存版本，商店或企业工程见 [开发调试](../../../cli/development.md#配置变更的同步边界)。

### 支持与兼容边界

`versionCheck`、`unAuth` 的声明不保证目标客户端已实现相应操作，使用前核对其支持范围。命令的平台键仅决定执行环境中的命令选择，不替代根清单中的商店平台可见性声明。
