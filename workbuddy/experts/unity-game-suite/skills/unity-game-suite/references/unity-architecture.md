# 工程架构与代码组织

> 触发：要定目录结构、程序集划分、命名规范、数据存放方式，或准备大规模写代码之前。

## 要看什么

| 输入 | 判断 |
|---|---|
| 只有几个脚本 | 先用目录分层，暂不引入程序集定义 |
| 脚本数超过约 30 个 | 引入程序集定义文件，缩短编译时间并约束依赖 |
| 数值写死在代码里 | 迁到 ScriptableObject 数据资产 |
| 大量资源放 Resources 目录 | 改为按需加载方案，Resources 会让所有内容进首包 |

## 怎么做

### 第 1 步：定目录结构

与 `references/unity-scaffold.md` 保持一致，代码层再细分：

| 目录 | 放什么 | 依赖允许 |
|---|---|---|
| `Assets/Scripts/Core/` | 状态机、事件总线、对象池、时间、工具类 | 只依赖引擎 |
| `Assets/Scripts/Data/` | ScriptableObject 定义与数值资产 | 依赖 Core |
| `Assets/Scripts/Gameplay/` | 玩法系统（战斗、关卡、AI、掉落） | 依赖 Core + Data |
| `Assets/Scripts/UI/` | 界面与视图逻辑 | 依赖 Core + Data |
| `Assets/Scripts/Presentation/` | 特效、音频、镜头、表现层 | 依赖 Core |
| `Assets/Scripts/Boot/` | 入口与装配 | 依赖全部 |
| `Assets/Scripts/Editor/` | 编辑器脚本与批处理入口 | 仅编辑器 |

依赖方向**单向向下**：`Boot → Gameplay/UI/Presentation → Data → Core`。反向依赖一律用事件解耦。

### 第 2 步：写程序集定义

每个顶层目录放一个程序集定义文件（扩展名为 `asmdef`），内容：

```json
{
    "name": "Game.Core",
    "rootNamespace": "Game.Core",
    "references": [],
    "includePlatforms": [],
    "excludePlatforms": [],
    "allowUnsafeCode": false,
    "overrideReferences": false,
    "precompiledReferences": [],
    "autoReferenced": true,
    "defineConstraints": [],
    "versionDefines": [],
    "noEngineReferences": false
}
```

要点：

- 程序集之间通过 `references` 显式声明依赖，**不靠 `autoReferenced` 互相乱引**。
- 编辑器脚本用 `includePlatforms: ["Editor"]`，或在 `Editor` 目录下自动被识别为编辑器程序集。
- 新增程序集后，`Assets` 下的脚本会被重新归属；出现「找不到类型」先检查程序集引用。

### 第 3 步：定命名规范

| 对象 | 规范 | 示例 |
|---|---|---|
| 命名空间 | 根命名空间 + 目录层次 | `Game.Gameplay.Combat` |
| 类 | PascalCase，名词 | `DamageResolver` |
| 接口 | `I` + PascalCase | `IDamageable` |
| 私有字段 | 下划线 + camelCase | `_currentHealth` |
| 常量 | 全大写下划线 | `MAX_STACK_SIZE` |
| 实现 MonoBehaviour 的类 | 后缀语义化 | `PlayerController`、`EnemySpawnerView` |
| ScriptableObject 定义 | 后缀 `Data` 或 `Config` | `WeaponConfig` |
| 资源文件名 | 小写下划线，与类型对应 | `weapon_sword_01` |

### 第 4 步：数据驱动

把所有可调数值从代码里搬到数据资产：

| 项 | 做法 |
|---|---|
| 数值表 | 一个 ScriptableObject 承载一类数值（如武器表、敌人表） |
| 字段暴露 | 用 `[SerializeField]` 私有字段 + 只读属性 |
| 运行时不可变 | 数据资产只读；运行时状态另存普通类 |
| 校验 | 用 `OnValidate()` 做上下限与空值校验并打日志 |

```csharp
using UnityEngine;

namespace Game.Data
{
    [CreateAssetMenu(fileName = "EnemyConfig", menuName = "Unity Game Suite/Enemy Config")]
    public sealed class EnemyConfig : ScriptableObject
    {
        [SerializeField] private string _enemyId;
        [SerializeField] private int _maxHealth = 10;
        [SerializeField] private float _moveSpeed = 2f;

        public string EnemyId => _enemyId;
        public int MaxHealth => _maxHealth;
        public float MoveSpeed => _moveSpeed;

        private void OnValidate()
        {
            if (string.IsNullOrWhiteSpace(_enemyId))
            {
                Debug.LogWarning("[EnemyConfig] enemyId is empty on " + name);
            }
            _maxHealth = Mathf.Max(1, _maxHealth);
            _moveSpeed = Mathf.Max(0f, _moveSpeed);
        }
    }
}
```

### 第 5 步：解耦与装配

| 需求 | 做法 | 不要做 |
|---|---|---|
| 跨系统通知 | 事件总线或 C# 事件，事件名与载荷定义成结构体 | 到处 `FindObjectOfType` |
| 获取引用 | 序列化字段在编辑器里拖，或用装配层统一注入 | 运行时按名字找对象 |
| 初始化顺序 | 一个引导脚本按固定顺序初始化各系统 | 依赖各脚本 `Awake` 的隐式顺序 |
| 全局单例 | 只允许引导层持有，其余通过引用传递 | 任意脚本 `Instance` 静态访问 |

### 第 6 步：代码规模与分层检查

| 检查项 | 阈值 | 超标处置 |
|---|---|---|
| 单文件行数 | 超过约 400 行 | 按职责拆分 |
| 单类公开成员数 | 超过约 15 个 | 拆分职责 |
| 单个 `Update` 里的分配 | 出现任何 `new` 或字符串拼接 | 移到初始化或改缓存 |
| 目录间反向依赖 | 出现 1 处 | 改为事件解耦 |

## 硬约束

- 依赖方向单向向下；反向依赖必须用事件，不得直接引用。
- 所有可调数值必须在数据资产里，不得硬编码在玩法脚本中。
- 不引入 `Resources` 目录作为主要加载方式；需要按需加载时用寻址方案（具体包名与用法以官方文档当前版本为准）。
- 不使用 `FindObjectOfType` 之类的运行时查找来获取引用。
- 新增公开 API 必须写清调用方与生命周期，避免隐式初始化顺序依赖。

## 自检清单

- [ ] 目录结构是否与工程骨架文档一致
- [ ] 是否按需引入程序集定义，依赖是否显式声明
- [ ] 命名规范是否统一（命名空间、类、私有字段、资源名）
- [ ] 是否所有可调数值都已迁到数据资产，且有校验
- [ ] 是否存在反向依赖或运行时查找引用
- [ ] 是否清除了 `Resources` 目录的滥用
- [ ] 单文件与单类规模是否在阈值内
