# Unity 工程搭建：从策划案到可打开可运行的骨架

> 触发：要让策划案变成能被 Unity 打开的工程、从零建工程、或问「没有编辑器界面怎么建工程」。

## 要看什么

| 输入 | 判断 |
|---|---|
| 用户已装 Unity 且有 Unity Hub | 走**首选路径**：用户点一次新建空工程，AI 在其上施工 |
| 有 Unity 安装但无 Hub / 无界面 | 走**无界面路径**：手写工程文件骨架，由编辑器首次打开时补全 |
| 用户没说 Unity 版本 | 必须问，或读用户已有工程的 ProjectVersion，**不要猜** |
| 策划案未确认 | 不建工程，回到阶段一确认点 |

## 怎么做

### 第 1 步：确认版本与模板（不可跳过）

1. 取用户已安装的 Unity 版本号（形如 `6000.0.23f1` 或 `2022.3.62f1`）。
2. **首选路径（强烈推荐）**：请用户在 Unity Hub 里用该版本新建一个空的 2D 或 3D 工程，把目录路径给出来。这一步会由编辑器生成**完全正确**的 `ProjectSettings/`、`Packages/manifest.json` 与渲染管线资产，后面的工作都在这份工程上做。
3. 无界面路径仅在前一条不可行时使用（见第 3 步）。

**为什么不直接手写工程**：`ProjectSettings/` 下的大量资产、包清单里的版本号、渲染管线配置都与具体版本强绑定。凭记忆填的版本号会让包解析失败。包版本号一律取自用户环境，不确定就写「以该版本自带模板为准」。

### 第 2 步：识别工程结构

一个 Unity 工程目录的标准形态：

| 路径 | 是否必需 | 说明 |
|---|---|---|
| `Assets/` | 必需 | 全部资源与脚本；每个资源与子目录都要有同名 `.meta` 元数据文件 |
| `Packages/manifest.json` | 必需 | 依赖清单，字段为 `dependencies` 映射 |
| `Packages/packages-lock.json` | 编辑器生成 | 解析结果，不要手写 |
| `ProjectSettings/ProjectVersion.txt` | 必需 | 记录编辑器版本，形如 `m_EditorVersion: 6000.0.23f1` |
| `ProjectSettings/` 其他资产 | 必需 | 由编辑器生成，缺失的项编辑器会用默认值补 |
| `Library/` | 编辑器生成 | 导入缓存，不纳入版本管理 |
| `Logs/` `Temp/` `Obj/` `UserSettings/` | 编辑器生成 | 不纳入版本管理 |
| `.gitignore` | 建议 | 忽略上述生成目录与 `.csproj` / `.sln` |

### 第 3 步：生成 Assets 骨架

在 `Assets/` 下建立固定目录（与 `references/unity-architecture.md` 保持一致）：

| 目录 | 用途 |
|---|---|
| `Assets/Scripts/` | 全部 C# 脚本，按功能分子目录 |
| `Assets/Scripts/Editor/` | 编辑器专用脚本（构建、场景生成、批处理入口） |
| `Assets/Art/` | 图片、图集、材质 |
| `Assets/Audio/` | 音效与音乐 |
| `Assets/Prefabs/` | 预制体 |
| `Assets/Scenes/` | 场景 |
| `Assets/Settings/` | ScriptableObject 数据资产（数值表、配置） |

每个目录都必须有对应的 `.meta`。**只拷资源不拷元数据会丢引用**——这是最常见的返工来源。

### 第 4 步：处理场景与预制体（关键决策）

不要手写场景与预制体的 YAML 文本。序列化格式含大量 GUID 与组件引用，手写极易产生编辑器能打开但引用全丢的文件。

正确做法按优先级：

| 优先级 | 做法 | 说明 |
|---|---|---|
| 首选 | 写一个编辑器脚本，用代码创建场景并保存、同时写入构建列表 | 一次运行即可得到结构正确的场景 |
| 次选 | 运行时程序化构建（一个挂载在空场景的引导脚本生成全部对象） | 场景本身保持极简，内容由代码产出 |
| 备选 | 请用户在编辑器里手动搭一次场景 | 成本最低但需要用户操作 |

首选做法的编辑器脚本形态（放在 `Assets/Scripts/Editor/` 下）：

```csharp
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

public static class SceneBootstrapBuilder
{
    [MenuItem("Tools/Unity Game Suite/Build Bootstrap Scene")]
    public static void Build()
    {
        var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

        var root = new GameObject("GameRoot");
        root.AddComponent<GameBootstrap>();

        const string scenePath = "Assets/Scenes/Main.unity";
        EditorSceneManager.SaveScene(scene, scenePath);

        EditorBuildSettings.scenes = new[]
        {
            new EditorBuildSettingsScene(scenePath, true)
        };

        AssetDatabase.Refresh();
        Debug.Log("[SceneBootstrapBuilder] scene built and added to build settings: " + scenePath);
    }
}
```

要点：

- **场景必须进入构建列表**（`EditorBuildSettings.scenes`），否则打包运行时场景为空、画面全黑，且编译期不报错。
- 新增场景后要调用 `AssetDatabase.Refresh()`，让编辑器重建资源数据库。
- 场景内的脚本组件（如 `GameBootstrap`）必须在运行时代码里已存在，否则编辑器会报缺失脚本。

### 第 5 步：写最小可运行内容

一个能验证「工程活着」的最小内容集合：

| 项 | 内容 |
|---|---|
| 引导脚本 | 一个 MonoBehaviour，在 `Start()` 里打一条带标签的日志（如 `[GameBootstrap]`） |
| 相机 | 位置与投影模式明确写死在代码或场景里，不依赖默认值 |
| 占位视觉 | 至少一个可见对象（纯色方块或程序化贴图精灵），便于判断"画出来了" |
| 输入 | 至少一个可响应输入的动作，输出日志或改变位置 |

### 第 6 步：首次打开与验证

1. 让用户用同版本编辑器打开工程；首次打开会导入资源并生成 `Library/`，耗时正常。
2. 查看 Console 是否为首帧就报错。
3. 进入播放模式，确认带标签日志出现、占位对象可见。
4. 运行工程自检脚本核对结构（见 `references/unity-verify-and-debug.md`）。

## 硬约束

- **不猜 Unity 版本与包版本**：一律取用户环境；不确定的写「以该版本自带模板为准」。
- **不手写场景与预制体 YAML**：用编辑器脚本或运行时程序化构建。
- **每个资源与目录都要有 `.meta`**：新增时同时产生，或交给编辑器生成后确认配对完整。
- **场景必须写进构建列表**：这是无声失败的头号原因。
- 生成目录（Library、Temp、Logs、Obj、UserSettings）不纳入版本管理。
- 工程目录内不写入机器绝对路径到任何资源或脚本中。

## 自检清单

- [ ] Unity 版本是否来自用户环境而非猜测
- [ ] `Packages/manifest.json` 与 `ProjectSettings/ProjectVersion.txt` 是否存在且格式合法
- [ ] `Assets/` 下资源与目录是否都有配对的 `.meta`
- [ ] 是否避免了手写场景/预制体 YAML
- [ ] 场景是否已写入构建列表（`EditorBuildSettings.scenes`）
- [ ] 是否有一个可见对象与一条带标签日志可用于验证
- [ ] 工程自检脚本是否通过（结构、元数据、GUID、场景入列表）
- [ ] 是否给了用户「如何打开并确认跑起来」的具体步骤
