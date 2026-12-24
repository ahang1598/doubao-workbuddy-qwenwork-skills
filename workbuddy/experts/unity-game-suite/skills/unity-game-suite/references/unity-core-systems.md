# 核心系统实现：输入、状态机、对象池、存档、UI、音频

> 触发：要开始写玩法代码、实现某个系统、或问「这个功能在 Unity 里怎么写」。

## 要看什么

| 输入 | 判断 |
|---|---|
| 策划案里的机制描述 | 先确认状态表与输入映射是否已存在 |
| 用户直接要一段代码 | 先问清 Unity 版本与是否装了新版输入包 |
| 现有代码用旧输入接口 | 不混用两套输入方案；二选一并写清 |

## 怎么做

### 第 1 步：确定输入方案（先决策，别混用）

| 方案 | 适用 | 注意 |
|---|---|---|
| 旧输入接口 | 快速原型、键鼠/手柄简单映射 | 触屏与多设备映射能力弱 |
| 新版输入包 | 多设备、可重绑定、触屏 | 需要额外包依赖，工程配置更复杂 |

**不要同一工程混用两套输入读取方式**；混用会出现「某些设备有反应、某些没有」的疑难问题。方案确定后写进架构文档。

### 第 2 步：写状态机

用「状态枚举 + 转移表」而不是散落的 `if/else`：

```csharp
using System;
using UnityEngine;

namespace Game.Gameplay
{
    public enum ActorState { Idle, Attacking, Hurt, Dead }

    public sealed class ActorStateMachine : MonoBehaviour
    {
        public event Action<ActorState, ActorState> StateChanged;

        [SerializeField] private ActorState _initial = ActorState.Idle;
        private ActorState _current;

        public ActorState Current => _current;

        private void Awake()
        {
            _current = _initial;
        }

        // 返回是否真的发生了转移，调用方据此决定是否播放表现
        public bool TryChange(ActorState next)
        {
            if (_current == next) return false;
            if (_current == ActorState.Dead) return false;

            ActorState prev = _current;
            _current = next;
            StateChanged?.Invoke(prev, next);
            return true;
        }
    }
}
```

要点：

- 状态机只负责状态，**不负责表现**；表现通过事件订阅。
- 死亡等终态不可被覆盖，防止「死了还在攻击」。
- 转移必须与机制文档的状态表一一对应。

### 第 3 步：写对象池

高频创建销毁的单位一律走池：

```csharp
using UnityEngine;
using UnityEngine.Pool;

namespace Game.Core
{
    public sealed class ProjectilePool : MonoBehaviour
    {
        [SerializeField] private Projectile _prefab;
        [SerializeField] private int _defaultCapacity = 32;
        [SerializeField] private int _maxSize = 256;

        private ObjectPool<Projectile> _pool;

        private void Awake()
        {
            _pool = new ObjectPool<Projectile>(
                createFunc: () =>
                {
                    Projectile p = Instantiate(_prefab, transform);
                    p.gameObject.SetActive(false);
                    return p;
                },
                actionOnGet: p => p.gameObject.SetActive(true),
                actionOnRelease: p => p.gameObject.SetActive(false),
                actionOnDestroy: p => Destroy(p.gameObject),
                collectionCheck: true,
                defaultCapacity: _defaultCapacity,
                maxSize: _maxSize);
        }

        public Projectile Get() => _pool.Get();
        public void Release(Projectile p) => _pool.Release(p);
    }
}
```

要点：

- 取出时要**重置状态**（速度、计时、碰撞），否则会带出上一次的残留。
- 归还时统一走 `Release`，不要直接销毁；池内对象不销毁才能体现收益。
- 池对象不参与日常 `Destroy`，生命周期由池管理。
- 若使用引擎自带的对象池类型，注意其可用性随版本变化，**以官方文档当前版本为准**。

### 第 4 步：写存档

| 项 | 做法 |
|---|---|
| 保存路径 | `Application.persistentDataPath`（各平台可写目录） |
| 序列化 | 简单结构用内置 JSON 工具；含字典或多态时改用第三方 JSON 库 |
| 原子写入 | 先写临时文件，成功后替换目标文件，避免写一半断电损坏 |
| 版本字段 | 存档结构里带 `version`，便于升级与迁移 |
| 异常处理 | 读失败时回退到默认存档并打日志，不直接崩 |

```csharp
using System;
using System.IO;
using UnityEngine;

namespace Game.Core
{
    [Serializable]
    public sealed class SaveData
    {
        public int version = 1;
        public int level;
        public int coins;
    }

    public static class SaveSystem
    {
        private static string Path => System.IO.Path.Combine(Application.persistentDataPath, "save.json");

        public static SaveData Load()
        {
            try
            {
                if (!File.Exists(Path)) return new SaveData();
                string json = File.ReadAllText(Path);
                SaveData data = JsonUtility.FromJson<SaveData>(json);
                return data ?? new SaveData();
            }
            catch (Exception e)
            {
                Debug.LogError("[SaveSystem] load failed, fallback to default: " + e.Message);
                return new SaveData();
            }
        }

        public static void Save(SaveData data)
        {
            try
            {
                string tmp = Path + ".tmp";
                File.WriteAllText(tmp, JsonUtility.ToJson(data));
                if (File.Exists(Path)) File.Delete(Path);
                File.Move(tmp, Path);
                Debug.Log("[SaveSystem] saved to " + Path);
            }
            catch (Exception e)
            {
                Debug.LogError("[SaveSystem] save failed: " + e.Message);
            }
        }
    }
}
```

注意：内置 JSON 工具不支持字典与接口多态，字段必须是可序列化的公开字段或带序列化标记。需求超出时改用第三方库，并写进依赖清单。

### 第 5 步：写 UI

| 项 | 做法 |
|---|---|
| 分辨率适配 | 画布缩放组件用「按参考分辨率等比」策略，参考分辨率取平台规格卡的值 |
| 安全区 | 关键元素放在安全区内，刘海与手势条区域不放可点元素 |
| 点击热区 | 触屏最小可点尺寸不小于约 44 点 |
| 数据绑定 | 视图订阅数据变化事件，不每帧轮询 |
| 高开销操作 | 频繁变动的文本避免每帧重新布局；列表用复用而非全量重建 |

### 第 6 步：写音频

| 项 | 做法 |
|---|---|
| 通道 | 音效、音乐、语音分通道，经混音器统一控制 |
| 播放 | 短音效用一次性播放接口，不为其创建常驻对象 |
| 并发 | 同一音效短时间重复触发要做限流，防止叠加爆音 |
| 切换 | 音乐切换用淡入淡出，避免硬切 |
| 打断 | 暂停时统一暂停通道，避免暂停后音乐继续 |

## 硬约束

- 不在 `Update` 里做分配（`new`、字符串拼接、装箱）；只在初始化或事件里做。
- 状态机不得由表现层直接改写；表现层只能通过事件接收变化。
- 对象池取出时必须重置状态；归还必须走统一入口。
- 存档必须原子写入并带版本字段；读失败必须可回退。
- 不混用两套输入方案；不确定的 API 以官方文档当前版本为准。
- 每个系统都要能指出它的验证方式（日志标签、构造用例或自检脚本）。

## 自检清单

- [ ] 输入方案是否已确定且未混用
- [ ] 状态机是否与机制文档的状态表一致，终态是否受保护
- [ ] 高频创建销毁对象是否走池，取出是否重置状态
- [ ] 存档是否原子写入、带版本、可回退
- [ ] UI 是否配置了参考分辨率与安全区，热区是否达标
- [ ] 音频是否分通道、是否限流与统一暂停
- [ ] `Update` 路径上是否存在分配
- [ ] 每个系统是否都有明确的验证方式
