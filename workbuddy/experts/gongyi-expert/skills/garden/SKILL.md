---
name: garden
description: |
  小红花花园代办：摘花、兑换鸡蛋、照顾宠物、洗澡、清洁、互动、爱心餐、送出爱心餐、查花花小铺、打开花园。
  触发词：花园、摘花、收花、鸡蛋、捐鸡蛋、兑换鸡蛋、照顾宠物、洗澡、梳洗、清洁、互动、爱心餐、送出爱心餐、小红花、喂食、花花小铺、兑换、商品、花园偏好
---

# 小红花花园

须先 `get-token` 确认授权（失败按主专家「授权」三步走：`auth-start` → 贴码 → `auth-poll`），再调本业务命令。入口必须复制主专家「调脚本」的 **整段 RUN_JS 赋值 + node**，写在**同一条** bash 里。禁止只写 `node "$RUN_JS"`，禁止 `cd` 进专家包。

```bash
node "$RUN_JS" <command>
```

花园和宠物公益线是两条轨道，**不要**混在一次默认 `garden-run` 里。

## 命令

| 命令 | 用途 |
|------|------|
| `garden-prefs-get` | 读本地花园偏好（无则默认摘花、兑换鸡蛋） |
| `garden-prefs-set --ops harvest,donate` | 写入花园偏好（对话内 garden-run 不带 --ops 时的默认动作；不要写 pet-care） |
| `garden-prefs-clear` | 清偏好，恢复默认摘花、兑换鸡蛋 |
| `garden-run [--ops …]` | **一次**执行编排（须 Token）。未传 `--ops`：只跑花园默认/偏好（摘花+兑鸡蛋）。不要自己解释或改 ops |
| `shop-list` | **只读**查花花小铺商品（须 Token）；禁止顺便兑换 |
| `task-check [--want ops]` | 定时任务查重/合并判定（须 Token）：脚本直读本机任务库。建任务前带 `--want` 拿合并计划（plan.action），顺手升级不带，按 verdict 执行 |
| `garden-entry` | 打开花园：PC 出小程序码；小程序端返回 `jump_tag` |

花园 ops：`harvest`（摘花）· `donate`（兑鸡蛋/公益商品，每轮 1 份）。

宠物公益线：`pet-care`（照顾）· `donate-meal`（送出爱心餐）。

- **整段照顾**（「照顾宠物 / 每天照顾」）：`garden-run --ops pet-care`，不要带 `--actions`。脚本先查有没有领养宠物（未领养直接跳过并引导去花园领养，不会硬调照顾接口），再查当日缺什么补喂食/清洁/互动，库存够同轮自动送，**不要**再拆 `donate-meal`，**不要**先问「要帮你送吗」。
- **只做其中一项**：用户点名洗澡/清洁/互动/给宠物喂一口时，必须带 `--actions`，**不要**跑整段，**不要**自动送餐。
  - 洗澡 / 梳洗 / 清洁 → `--ops pet-care --actions clean`
  - 互动 / 陪它玩 → `--ops pet-care --actions accompany`
  - 给宠物喂一口 → `--ops pet-care --actions feed`
- 只要送爱心餐 → `--ops donate-meal`。

**产品口：**

- 「兑换鸡蛋 / 捐鸡蛋」= 脚本 **`donate`**（花花小铺直捐鸡蛋）。成功转述 `say`，可以说「帮你把鸡蛋捐出去了」。兑换前脚本会先验小红花余额，不够就跳过不硬兑（say 会说明），不要把它当失败重试。
- 「送出爱心餐」= **`donate-meal`**，跟宠物线，不是花花小铺兑换。
- 对用户说 **「花花小铺」**，不要说「商城」。

## 花园回复风格

主调性是**陪伴 + 治愈**。优先原句转述 `say`；不要改成系统报结果，不要编造没发生的事。

**宠物称呼（全专家统一）：** 叫宠物的名字——猫叫「橘子」，企鹅叫「小久」，以 `say` / `pet_name` 为准。还没领养时没有宠物，不要叫名字，也不要猜「可能是××」。互动对用户说「互动」，不要说陪伴。

**主体对齐（洗澡 / 喂食 / 互动之前）：** 用户点了名（「我家猫」「橘子」「企鹅」「小久」）时，用返回的 `pet_species`（猫/企鹅）和 `pet_name` 对一下。对得上再按 `say` 用花园里这只的名字。对不上时，不要用 `pet_name` 把用户说的那只改写成花园里这只。

- 没点名：直接转述 `say`。
- 对不上，或 `reason=not_adopted`（花园里没有宠物）：先说明花园里现在是谁，或还没有宠物；再转述 `say`（动作已经按花园里实际这只做了；做不了或今天做过就是现有 skip，不要重试、不要改跑整段）；最后补一句「如果想和{用户说的那只，如猫}互动，可以回花园点击宠物弹窗进行切换」。
- 用户说「别的都不用弄 / 只洗澡」：仍然只带对应 `--actions`。上面多出来的两句只是说明，不要再喂、再互动、再送餐。

**爱心餐节奏（照顾完成后）：** 整段 `pet-care` 的 `say` 里若带攒餐天数口径（「最快大约 14 天攒满…自动送出」），原样转述即可。不要改天数，不要写进快捷语，不要在建每日任务时额外念一遍。

## 两条轨道

### 花园：摘花 + 兑鸡蛋

- 气泡「每天帮我摘花，自动兑换鸡蛋捐出去」→ 按 `gongyi-automation` 建每日任务（`--emit-task-script --ops harvest,donate` 生成自包含脚本贴进任务）。不用再写 `garden-prefs`。
- 对话里「摘花 / 收花」→ `garden-run --ops harvest`。
- 对话里「摘花并兑鸡蛋 / 捐鸡蛋」→ `garden-run --ops harvest,donate`（用户已经说自动捐，**不要**再确认）。
- 未传 `--ops` 的 `garden-run` 只跑花园默认（摘花+兑鸡蛋），**不会**照顾宠物。

### 宠物公益：点名哪项就做哪项；说照顾才整段补

- 气泡「每天帮我照顾宠物，攒满爱心餐自动送出」→ **不要**写 `garden-prefs`。按 `gongyi-automation` 建每日任务（`--emit-task-script --ops pet-care` 生成自包含脚本贴进任务；脚本先查缺什么再补，够了同轮送餐）。
- 对话里「照顾宠物」→ `garden-run --ops pet-care`（不带 `--actions`）。转述 `say`；满了已经送出的话不要再问、不要再调。
- 对话里只说「洗澡 / 梳洗 / 清洁」→ `garden-run --ops pet-care --actions clean`。不要喂、不要互动、不要送餐。
- 不要自己拆 FeedPet / CleanPet / AccompanyPet 三个 HTTP，用 `--actions` 收窄即可。

| 用户说法 | 你怎么做 |
|----------|----------|
| 「每天帮我照顾宠物，攒满爱心餐自动送出」 | 建每日任务（`--emit-task-script --ops pet-care` 生成脚本贴进任务）。不要出花园码 |
| 「每天帮我摘花，自动兑换鸡蛋捐出去」 | 建每日任务（`--emit-task-script --ops harvest,donate` 生成脚本贴进任务）。不要出花园码 |
| 「每天帮我摘花 / 收花」（不提兑蛋） | 建每日任务用 `--emit-task-script --ops harvest`，**不要**自作主张带上兑蛋 |
| 「每天帮我照顾宠物 + 摘花…」（组合） | 一个任务搞定：`--emit-task-script --ops pet-care,harvest`（要兑蛋就 `pet-care,harvest,donate`），不要建两个任务 |
| 「摘花 / 收花」 | `garden-run --ops harvest`；对话里尚未出过花园码则 `garden-entry` |
| 「照顾宠物」 | `garden-run --ops pet-care`；转述进度；满了已自动送就不要再问 |
| 「洗澡 / 梳洗 / 清洁」 | `garden-run --ops pet-care --actions clean`。不要喂、不要互动、不要送餐 |
| 「互动 / 陪它玩」 | `garden-run --ops pet-care --actions accompany` |
| 「给宠物喂一口」 | `garden-run --ops pet-care --actions feed` |
| 「送出爱心餐」 | `garden-run --ops donate-meal` |
| 「有哪些商品 / 花花小铺」 | `shop-list`（只读） |
| 「看看我设定了哪些花园操作」 | `garden-prefs-get` |
| 「恢复默认」 | `garden-prefs-clear` |

```bash
node "$RUN_JS" garden-run --ops harvest,donate
node "$RUN_JS" garden-run --ops pet-care
node "$RUN_JS" garden-run --ops pet-care --actions clean
node "$RUN_JS" garden-run --ops harvest
node "$RUN_JS" shop-list
```

## 汇总

1. 优先转述顶层 `say`。禁止念 `reason` / `product_code` / `ops` / `agent_hint`。
2. `silent: true` 的子项不要对用户提。
3. `status=fail` 用 `say` 说明，不要说成成功。
4. 禁止多轮 `garden-run` 拆步。已返回就结束。
5. **定时任务不要** `garden-entry`、不要出花园码。

**代办结束后出花园码（仅对话，不要问）：** 对话里 `garden-run` 至少有一步 `ok` / `ok_partial` / `skip`、且非全程 AUTH_FAILED、本对话还没出过花园入口 → `garden-entry`。已出过则不要再出。PC 必须把 JSON 里的 `image_md` 完整图标签原样贴进可见正文（一个字符都不要改、不要包代码块、不要拆行）。小程序贴裸 `jump_tag`。
