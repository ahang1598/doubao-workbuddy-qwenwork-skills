# 命令行与批处理：无界面建工程、跑脚本、出包

> 触发：需要命令行构建、无界面执行编辑器脚本、批量生成场景或资源、或做 CI 出包。

## 要看什么

| 输入 | 判断 |
|---|---|
| 只是打开编辑器看效果 | 不需要命令行，用编辑器 GUI |
| 要反复跑同一段编辑器逻辑 | 用 `-executeMethod` 包一个静态方法，一次写好反复用 |
| 要出可分发的构建产物 | 用 `BuildPipeline` 脚本 + 命令行调用 |
| 机器无显卡（服务器/CI） | 加 `-nographics`，多数渲染相关验证在无界面下不可靠 |

## 怎么做

### 第 1 步：确定编辑器可执行文件路径

| 平台 | 典型位置 |
|---|---|
| Windows | `<Unity安装目录>/Editor/Unity.exe` |
| macOS | `/Applications/Unity/Hub/Editor/<版本>/Unity.app/Contents/MacOS/Unity` |
| Linux | `<Unity安装目录>/Editor/Unity` |

用 Hub 管理的多版本环境，路径里带版本号。**把该路径作为参数传入脚本，不要硬编码到仓库里。**

### 第 2 步：掌握参数骨架

常用参数（**各版本支持范围不同，以官方文档当前版本为准**）：

| 参数 | 作用 |
|---|---|
| `-batchmode` | 无界面模式，不显示窗口 |
| `-nographics` | 不初始化图形设备；渲染相关功能不可靠 |
| `-quit` | 执行完指定方法后退出 |
| `-projectPath <路径>` | 指定工程目录 |
| `-executeMethod <命名空间.类.方法>` | 执行指定静态方法 |
| `-logFile <路径>` | 日志落盘；部分版本支持用 `-` 表示输出到标准输出 |
| `-buildTarget <目标>` | 指定活动构建目标 |
| `-createProject <路径>` | 创建空工程，可用性随版本变化，以官方文档为准 |

标准调用形态：

```bash
"<UnityPath>" -batchmode -quit -nographics \
  -projectPath "<ProjectDir>" \
  -executeMethod Game.EditorTools.SceneBootstrapBuilder.Build \
  -logFile "<ProjectDir>/Logs/build-scene.log"
```

### 第 3 步：写批处理入口脚本

入口必须是 `public static` 方法，且**返回后进程能正常退出**：

```csharp
using System;
using UnityEditor;
using UnityEngine;

namespace Game.EditorTools
{
    public static class BatchEntry
    {
        // 命令行走这里；失败时用非零退出码让 CI 能感知
        public static void ValidateProject()
        {
            try
            {
                // 具体校验逻辑
                Debug.Log("[BatchEntry] validation done");
                EditorApplication.Exit(0);
            }
            catch (Exception e)
            {
                Debug.LogError("[BatchEntry] validation failed: " + e);
                EditorApplication.Exit(1);
            }
        }
    }
}
```

要点：

- **不要用裸 `-quit` 加异常吞掉的方式**：要在脚本里显式 `EditorApplication.Exit(0/1)`，否则 CI 拿不到失败信号。
- 所有日志都要带标签（如 `[BatchEntry]`），便于从日志文件里定位。
- 方法必须无参数；需要参数时用环境变量或命令行自定义参数读取。

### 第 4 步：写构建脚本

用 `BuildPipeline.BuildPlayer` 出包：

```csharp
using System.Linq;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace Game.EditorTools
{
    public static class BuildRunner
    {
        public static void BuildWindows64()
        {
            string[] scenes = EditorBuildSettings.scenes
                .Where(s => s.enabled)
                .Select(s => s.path)
                .ToArray();

            if (scenes.Length == 0)
            {
                Debug.LogError("[BuildRunner] no enabled scene in build settings");
                EditorApplication.Exit(2);
                return;
            }

            var options = new BuildPlayerOptions
            {
                scenes = scenes,
                locationPathName = "Build/Windows/Game.exe",
                target = BuildTarget.StandaloneWindows64,
                options = BuildOptions.None
            };

            BuildReport report = BuildPipeline.BuildPlayer(options);
            if (report.summary.result != BuildResult.Succeeded)
            {
                Debug.LogError("[BuildRunner] build failed: " + report.summary.result);
                EditorApplication.Exit(1);
                return;
            }

            Debug.Log("[BuildRunner] build ok, size=" + report.summary.totalSize + " bytes");
            EditorApplication.Exit(0);
        }
    }
}
```

要点：

- **构建前先校验场景列表非空**，否则会打出空包。
- 用 `BuildReport.summary` 拿结果与体积，作为可复核证据。
- 目标平台需与该版本已安装的构建支持模块匹配；未安装模块会构建失败并提示。

### 第 5 步：许可与账号处理

- 批量模式需要有效的编辑器许可；首次激活通常需要人工在 Hub 里登录一次。
- 命令行传入账号凭据的参数确实存在，但**不要把凭据写进脚本或仓库**；用环境变量或预先激活的许可文件。
- 无有效许可时进程会启动失败或直接退出，日志里会有明确提示；遇到时不要反复重试参数，先解决许可。

### 第 6 步：日志解析与失败判定

| 现象 | 含义 | 处置 |
|---|---|---|
| 进程退出码非 0 | 脚本内主动报错，或编辑器异常 | 读日志末尾的异常栈 |
| 日志含 `error CS` | 编译错误 | 按错误行号定位，先修编译再跑 |
| 日志含 `No such file` | 路径参数写错或工程不存在 | 核对 `-projectPath` |
| 日志很快结束且无目标日志 | `-executeMethod` 类名或方法名写错 | 核对全限定名与命名空间 |
| 日志含许可相关提示 | 许可未激活 | 先在 Hub 激活，别改参数 |

## 硬约束

- 编辑器路径与凭据都不得硬编码进仓库；用参数或环境变量传入。
- 批处理方法必须显式设置退出码，不得依赖默认退出行为。
- 构建前必须校验场景列表非空。
- 所有日志带统一标签，便于从日志文件检索。
- 不臆造参数名；不确定的参数先查该版本官方文档，找不到就不用。
- 无界面模式下不把渲染相关的结论当有效证据。

## 自检清单

- [ ] 是否确认了编辑器可执行文件路径且未硬编码
- [ ] 批处理方法是否为无参 `public static` 且显式 `Exit(0/1)`
- [ ] 构建脚本是否先校验场景列表非空
- [ ] 是否用 `BuildReport.summary` 取到了可复核的结果与体积
- [ ] 日志是否带标签、是否落盘到明确路径
- [ ] 凭据是否完全没有写进脚本或仓库
- [ ] 失败判定是否覆盖退出码、编译错误、路径错误、方法名错误、许可五类
