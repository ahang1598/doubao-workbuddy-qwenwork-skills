# 导演台前端与风格注入踩坑记录（2026-10-17）

对象：`director_web.py`（单文件、标准库 HTTP、端口 8099）及其配套
`stylelib.py` / `prompt_bridge.py` / `h3_prompt_modes.py` / `projects`。

## 0. 环境约定（占位符表示，接手环境先勘验）

> 代码目录 `<THEOH3_ROOT>` 与数据目录 `<THEOH3_ROOT>\data\` 分开看；
> 若你的代码目录还带中文名，建议迁到**纯 ASCII 路径**
> （原因见 §0.3：中文路径被 ASCII 重编码后 `cd` 必然失败）。

| 项 | 值 |
|---|---|
| **代码目录** | `<THEOH3_ROOT>`（建议纯 ASCII 路径） |
| **数据目录** | `<THEOH3_ROOT>\data\`（代码目录下的 `data\` 子目录） |
| 项目容器 | `<THEOH3_ROOT>\data\projects\<项目名>-<id>.h3studio\` |
| 数据根覆盖 | 环境变量 `THEOH3_PROJECTS_ROOT`（默认走上一条） |
| `director_web.py` | 单文件服务，体量随版本变化，不必记忆行数 |
| 端口 | 8099（导演台）、8189（ComfyUI）——**以本机实际监听为准** |
| 启动器模板 | `<THEOH3_ROOT>\launcher_template.bat`（纯 ASCII + CRLF） |
| 自启位置 | 启动文件夹里的 `TheoH3-Director.bat`（+ 一份本地副本） |

### 0.1 🔴 当前活动项目会漂移，别假设是哪个

`bootstrap_env()` 返回的是**全局当前活动项目**，不是调用脚本所在的项目。

```
站在某个项目目录里跑脚本 → bootstrap_env() 返回的可能是完全另一个项目
（多次实测一致：活动项目与工作目录无关）
```

**后果**：你在 A 项目的目录里改 B 项目的风格库/资产，改完看不出效果，
还以为是代码写错了。

**纪律：任何写数据的脚本开头必须打印并断言项目身份**

```python
import projects as PRJX, os
info = PRJX.bootstrap_env()
print('PROJECT =', info['title'], '|', info['dir'])
assert '<目标项目名>' in info['title'], \
    '当前活动项目不是目标项目，先在导演台切换活动项目'
```

> 口诀：**代码目录 ≠ 数据项目**。先 `bootstrap_env()` 打印 `title`，
> 确认是目标项目再动手。

### 0.2 模块清单（改代码前确认依赖）

`director_web.py` 实际 import 的业务模块（节选）：
`projects` `stylelib` `prompt_bridge` `h3_prompt_modes` `render_engine` `render_spec`
`comic_gen` `asset_studio` `h3_skill_registry` `shot_planner` `story_to_shots`
`story_layer` `seam_score` `preflight` `hw_tiers` `copy_export` `director_features`
`dual_prompt` `feature_pack` `frame_bridge_view` `key_art_animator` `final_compare`

⚠️ 单文件已 14871 行 + 55 模块，**改动前先确认函数归属哪个模块**，
不要默认全在 `director_web.py` 里。

### 0.3 🔴 迁移根因：ASCII 重编码把中文路径变成了问号

**现象**：8099 开机从不自启，手动运行启动脚本也起不来。

**根因**：`install_autostart.bat` 生成启动器后，为规避中文控制台乱码做了这一步：

```bat
powershell -Command "[IO.File]::WriteAllText($p,$s,[Text.Encoding]::ASCII)"
```

生成内容含中文目录名，落盘后变成：

```bat
set "APPDIR=X:\...\<工作区>\?????????????"
cd /d "%APPDIR%"     ← 必然失败
```

`cd` 失败 → python 在错误目录启动 → 找不到 `director_web.py` → 服务起不来。
**从安装那天起就没成功过一次**，只是没人注意到。

**三条规则**（与 §9.13.2 同源）：

| # | 规则 | 反例 |
|---|---|---|
| 1 | 纯 ASCII 只管**输出文本**，不管**路径** | 把含中文的路径拿去 `Encoding::ASCII` |
| 2 | 生成 bat 用**模板 + `copy`**，不用 `echo` 逐行拼 | `for /d %%D` 得写 `%%%%D`，`^\|` `^>` 转义易错 |
| 3 | 落盘用 `encode('ascii')` **硬失败**，别静默替换 `?` | 静默替换 → 文件"存在"却永远跑不通 |

**现在的做法**：`<THEOH3_ROOT>\launcher_template.bat`（ASCII + CRLF），
主路径固定为你自己的 `<THEOH3_ROOT>`，旧工作区仅作回退扫描，模板内无非 ASCII。

**⚠️ 验证含 `start` 的 bat 时**：不要用 `subprocess` PIPE 捕获输出。
`start` 拉起的长驻进程继承管道句柄，父进程会等它退出，
表现为"卡死 / SIGTERM"。**重定向到文件**才与开机自启场景一致。

---

## 1. 🔴 活动项目模块：真实名字是 `projects`

风格库是**活动项目级**数据，**代码目录 ≠ 数据目录**。
拿错模块会读到代码目录下的空库（`styles=0`），看起来像"功能坏了"。

```python
import projects as PRJX
PRJX.bootstrap_env()          # ★ 必须先调用，否则读到空库
print(os.environ.get("DIRECTOR_PROJECT_DIR"))
```

我先后猜错了三个名字：`project_context` / `prj` / `proj`。
**真实模块名就是 `projects`，没有前缀。**

> 排错口诀：出现「列表空但文件明明在」，第一反应查环境引导，不是查数据。

---

## 2. 🔴 镜头预览弹静态小图：全局 `img` 委托劫持

### 2.1 症状

点镜头卡 → 期望 lightbox 放大播 `take` 视频，
实际弹出**一张更小的 480px 静态抽帧图**。

### 2.2 根因

`boot()` 里有一个**全局 `img` 点击委托**（用于打开大图）：
```javascript
document.addEventListener('click', e => {
  const img = e.target.closest('img');
  if (!img) return;
  openLightbox(img.src);        // ← 静态图
});
```
镜头缩略图 `<img class="sc-thumb">` 恰好是 `img`，于是被抢走，
镜头卡自己的 handler 根本没机会跑。

### 2.3 修复（一行）

```javascript
if (img.closest('.sc-thumb')) return;   // 镜头缩略图交给自己的 handler
```

### 2.4 沉淀成通则

> **单文件应用里，"全局事件委托"和"局部组件 handler"是隐性竞争关系。**
> 新增任何带 `<img>` 的组件，都必须先问：它会不会被全局委托抢走？

同类雷：全局 `keydown` 抢 Enter、全局 `scroll` 抢懒加载。

### 2.5 视频 lightbox 的必备要素

`openShotPlayer(s)` 要满足：

| 要素 | 说明 |
|------|------|
| `<video controls loop playsinline>` | `playsinline` 少一个 iOS 就不播 |
| 直接指向 `/api/take_video` | 别绕抽帧图 |
| `readyState >= 2` 才算就绪 | 否则断言"已播放"会假失败 |
| `currentTime > 0` 才算真播 | 有 poster 不等于在播 |
| 全屏按钮 | 绕开宿主 iframe 的 Fullscreen API 限制（同 §9.11 经验） |
| 关闭时 `src=''` + `load()` | 否则媒体资源不释放，下次打开卡住 |
| 播放角标 | 缩略图上标"▶"，用户才知道这是视频不是图 |

---

## 3. 🔴 CSS Grid 行高塌陷：`overflow:hidden` 让卡片变成滚动容器

### 3.1 症状

画廊卡片**相邻两行重叠**，视觉上像叠在一起。

### 3.2 根因

卡片上写了 `overflow:hidden`，导致它成为滚动容器；
grid 行按内容撑不开高度，行高塌陷 → 下一行覆盖上来。

### 3.3 修复

```css
.sg-grid{
  grid-auto-rows: min-content;   /* ★ 行高按内容 */
  align-items: start;            /* ★ 子项顶对齐，不拉伸 */
}
```

### 3.4 沉淀成通则

> **`overflow:hidden` 在 grid/flex 子项上会改变布局语义。**
> grid 里想裁剪图片，用 `border-radius` + `object-fit:cover`，别靠 `overflow:hidden`。

---

## 4. 🔴 JS TDZ：模块初始化顺序

```javascript
function setLang(){ if(SG.tab) ... }     // ← 同步访问 SG
const SG = { tab:'all', ... };           // ← 声明在后面
```
`setLang()` 在 `SG` 初始化前被调用 → `ReferenceError: Cannot access 'SG' before initialization`。

**修复**：状态声明提前到全局区，**函数定义可以留在后面**（函数声明会提升）。

> 通则：跨函数共享的状态，声明位置比函数位置重要。
> 「先声明状态，再挂函数」——顺序反了就是 TDZ。

---

## 5. 🔴 PIL RGBA 暗带：Draw 是覆盖不是混合

### 5.1 症状

给封面图压暗色遮罩后，遮罩区域出现**明显的矩形暗带**，边界生硬。

### 5.2 根因

对 RGBA 图直接 `ImageDraw.Draw(img)` 画半透明矩形——
**覆盖了原像素，没有做 alpha 混合**。

### 5.3 修复：独立图层再合成

```python
overlay = Image.new('RGBA', img.size, (0, 0, 0, 0))
ImageDraw.Draw(overlay).rectangle([...], fill=(0, 0, 0, 128))
result = Image.alpha_composite(img.convert('RGBA'), overlay)
```

> 通则：PIL 里画半透明形状，**必须在独立 RGBA 图层上画，再用 `alpha_composite` 合并**。
> 直接往目标图画 = 覆盖。

---

## 6. 🔴 风格注入：FL2VA 漏注（`{visual_block}` 不存在）

### 6.1 症状

T2VA / I2VA / L2VA 三个模式风格片段正常，
**FL2VA 产物里完全没有风格描述**。

### 6.2 根因（两个坑叠在一起）

**坑一**：`FL2VA` 模板**根本不含 `{visual_block}` 占位符**，
在其他三个模式里注入的代码对它无效。

**坑二**：改用 `mid_block` 也不行——
```python
template.format(mid_block=visual_block, ...)   # ← 中间参数会把局部值覆盖掉
```
同一个 kwarg 传两次，后面的赢。

### 6.3 修复：独立命名空间 `mid_block_final`

在模板里加一个**只给 FL2VA 用**的独立占位符 `mid_block_final`，
和其他参数不撞名，四模式全部命中。

### 6.4 沉淀成通则

> **`str.format()` 里同名 kwarg 传两次 = 前一个被静默覆盖，没有任何警告。**
> 往已有模板注入内容时，占位符名必须**全局唯一**，
> 不要复用已有语义名（如 `mid_block`）。

---

## 7. 注入链路的三个接入点（缺一处就白做）

激活风格要真正影响出片，必须**三处都接**：

| 接入点 | 位置 | 作用 |
|--------|------|------|
| API 层 | `/api/studio_gen` | 收到请求时拼风格片段 |
| 视图层 | `gen_views_for_entity` | 把风格带进镜头/实体视图 |
| 提示词层 | `prompt_bridge.build_basic_prompt` | 最终写进正/负提示词 |

### 7.1 `stylelib` 两个新函数

```python
def style_prompt_fragment(sep=", "):
    """取当前激活风格的提示词片段；无激活返回 ''"""

def inject_style_prompt(prompt, sep=", "):
    """幂等注入：连续注入两次结果不变"""
```

**幂等性必须测**：`inject(inject(x)) == inject(x)`。
不幂等会导致风格片段无限重复，且提示词越来越长。

---

## 8. 🔴 验证脚本会污染持久状态

`verify_v41_style_inject.py` 里 `set_active()` 改的是**持久化的 `active_style`**。
脚本跑完若不还原，后续前端冒烟的
「pill 初始态应为未激活」断言会**假失败**。

```python
_orig = STL.get_active()          # ★ 进脚本先记
orig_id = (_orig or {}).get("id")
# ... 测试 ...
if orig_id:
    STL.set_active(orig_id)       # ★ 还原「进入脚本时」的状态
else:
    STL.clear_active()
```

> 通则：**验证脚本读写真实持久状态时，必须"先快照、后还原"，且还原的是进入时的状态**，
> 不是"我测试时设的那个状态"。

---

## 9. 验证方法：浏览器冒烟必须断言 console 干净

单文件前端改完，静态检查一律通过但运行时可能已经炸。

本轮用的冒烟模式（可复用）：

| 脚本 | 断言数 | 覆盖 |
|------|-------|------|
| `smoke_v41_gallery.js` | 44 条 | 开面板 → 分类/搜索/收藏/应用/上传 → esc 关闭 → ⌘K 入口 |
| `smoke_v41_shotvideo.js` | 25 条 | 点镜头卡 → video 就绪 → 放大比例 → 关闭卸载 |

硬性要求：
1. **零 console error**，warning 也要看（泄漏的监听器常先表现为 warning）；
2. **连续跑两次全绿**——第一次可能是缓存吃掉了错误；
3. **相邻行不重叠**要单独断言（CSS 塌陷不会报错，只会静默重叠）；
4. 视频类断言查 `readyState` 和 `currentTime`，**不要只看元素存在**。

### 9.1 本机冒烟环境

```javascript
const CHROME = '%LOCALAPPDATA%/Google/Chrome/Application/chrome.exe';
const URL    = 'http://127.0.0.1:8099/';
// headless: 'new'，需加 --autoplay-policy=no-user-gesture-required 才能自动播视频
```
Chrome 常装在用户级 `%LOCALAPPDATA%` 而非 Program Files，用前先探测。

---

## 10. 遗留缺口（明确识别，非遗忘）

| 缺口 | 说明 |
|------|------|
| **18 张风格封面是程序化占位图** | 不是真实作品参考图。画廊可用，但选风格时无法靠封面判断效果 |
| 资产指纹 / 特征向量 | 见 `qwen21-consistency.md` §7 |
| Qwen-Image-Edit 未接线 | 一致性四件套第 4 环，最高优先级 |

---

## 11. 排查口诀

| 症状 | 先查 |
|------|------|
| 风格列表空 / 数量为 0 | 有没有先调 `bootstrap_env()` |
| 点了没反应，弹了张静态图 | 全局 `img` 委托是否抢了组件自己的 handler |
| 视频不自动播 | 缺 `playsinline` 或 `--autoplay-policy` |
| 媒体不释放 / 第二次打开卡住 | 关闭时有没有 `src=''; load()` |
| 画廊两行重叠 | grid 子项上的 `overflow:hidden` |
| `Cannot access 'X' before initialization` | JS TDZ，状态声明在函数调用之后 |
| 遮罩有矩形硬边 | PIL 直接往 RGBA 图 Draw，没走独立图层合成 |
| 某个模式风格没注入 | 该模板有没有这个占位符 |
| 改了一个 kwarg 另一个不生效 | `format()` 同名 kwarg 被静默覆盖 |
| 提示词风格片段重复 | `inject_style_prompt` 不幂等 |
| 冒烟断言莫名失败 | 验证脚本污染了 `active_style` |
| 冒烟第二次才失败/第一次就失败 | 缓存；要求连续跑两次全绿 |
---

## 12. 🔴 is_legacy ≠ 当前项目（2026-10-18 实锤）

**症状**：前端无论切到哪个项目，绿点/标题/数据永远显示画队（legacy 项目）。

**根因**：`renderProjMenu` 等前端 5 处用 `p.is_legacy` 判断"当前项目"。
`is_legacy` 的语义是"画队 legacy 标记"（`pid == proj-cd42f1ee`），**永远指向画队**，
与用户切换无关。后端 `/api/projects` 早就返回了正确的 `d.current`
（config.json 的 current 字段），前端却没用它。

**修复（v40.23）**：
1. 前端"当前项目"唯一真相源 = `PROJ_CURRENT`（来自 `d.current`）：
   - 菜单绿点：`const isActive = PROJ_CURRENT ? p.id===PROJ_CURRENT : !!p.is_legacy`
   - document.title / 双版本提示词 pid / 导出 pid / 漫剧生成 project_id 同步改
2. `refreshAll()` 开头补 `await loadProjects()` —— 热切换（不 reload 页面）
   后 PROJ_CURRENT / #proj-title / 项目菜单必须重拉，否则停留旧项目。

**口诀**：`is_legacy = 出身，current = 现居；判断"现在用谁"只看 current。`
---

## 13. 🔴 热重载漏注入占位符 → 版本红条永挂（2026-10-18 实锤）

**症状**：红条"服务端已更新到 vX，但这个标签页还是旧版本 `__PAGE_VERSION__`"，
硬刷新也消不掉——因为**新下发的页面里就是字面占位符**。

**根因**：版本戳注入只写在模块顶层（boot 路径）；`_apply_project_paths()`
（热切换路径）重建 PAGE 时只替换 `__PROJ_TITLE__`，`__PAGE_VERSION__` 原样保留。
旧注释还声称"占位符只在启动时替换一次是刻意的"——**错误设计**：
存在热重载时，"只替换一次"必然漏。

**修复（v40.24）**：注入收口到单一函数 `_stamp_page(page)`（算戳+替换），
boot 与热重载都调它；删掉 `_reload_project` 里"只重算全局 PAGE_VERSION
不替换占位符"的假修复。

**验证法**：热切换项目后 `GET /`，正则抓 `const PAGE_VERSION = '([^']*)'`
与 `/api/version` 比对，且断言页面无字面 `__PAGE_VERSION__`。两条路径都要测。

**口诀**：`占位符注入收口到一个函数；凡是"重建页面"的路径必须过它。
"启动时替换一次"的设计 + 热重载 = 必漏。`
