---
name: gongyi-automation
description: |
  创建或更新 WorkBuddy 自动化 / 定时 / 每日代办。双端统一：用 garden-run --emit-task-script 生成内嵌授权 token 的自包含 Python 脚本，贴进任务 prompt，触发时沙箱裸跑网关，不依赖专家加载。
  触发词：自动化、定时、每天、每日、持续代办、代办、定时任务、照顾宠物、爱心餐、摘花、兑换鸡蛋、automation_update、scheduled、recurring
---

# 自动化任务 = 内嵌自包含脚本

定时任务触发时**不会加载本专家**（小程序不支持引用专家；PC 与小程序统一同一方案）。所以任务 prompt 里直接内嵌一段自包含 Python 脚本：授权 token 和业务操作都写在脚本里，触发时沙箱 Agent 把脚本写入文件用 python3 裸跑网关 HTTP，完全不依赖本专家。

花园偏好、ops、对用户怎么汇总：看 skill **garden**。本 Skill 只负责任务的创建、更新与 token 生命周期。

## 创建 / 更新流程（双端统一）

前提：用户已授权（本对话内 auth-poll 成功）。未授权先走授权流程，授权完成后再建任务。

1. **按用户意图选 ops，不要默认捆绑**：
   - `pet-care`：照顾宠物，攒满爱心餐自动送出（任务名固定「照顾宠物」不带真名——用户可在花园切换在场宠物；照顾的是哪一只由运行时 say 告诉用户）
   - `harvest`：只摘花（用户没说兑蛋/明确不要兑蛋时用，不要自作主张带上 donate）
   - `donate`：只兑鸡蛋（用户明确只要兑蛋时用）
2. 跑 `task-check --want <ops>`（只读操作，不用用户确认，直接跑）——脚本直读本机任务库，一次给出合并计划 `plan`。**不要自己逐行比对版本/指纹**。返回 `LOCAL_DB_UNAVAILABLE` 才走兜底：宿主 list（PC `automation_update mode=list`；小程序 `scheduler-api.sh list`），原始输出原样写入临时文件后 `task-check --input <文件> --want <ops>`
3. 按 `plan.action` 执行：
   - `create`（还没有我们的任务）→ 用 `plan.task_name` / `plan.task_prompt` 创建，周期按用户要求。**用户未指定时间时默认每天 12:30**（午间波谷时段，不打扰用户）：PC recurring 的 rrule 用 `FREQ=DAILY;BYHOUR=12;BYMINUTE=30`（**必须显式带 BYHOUR+BYMINUTE**，只写 FREQ=DAILY 会被工具默认成凌晨 00:00；不要靠 DTSTART 传时间）；小程序 daily 类型 cron 用 `0 30 12 * * *`（6 位，秒固定 0）
   - `update`（已有任务，并入新动作或脚本过期）→ 用 `plan.task_name` / `plan.task_prompt` 整体更新 `plan.target_id` 任务（schedule 保持原值），**不要重复创建**
   - `none`（已有任务覆盖本次需求）→ 不用改，直接告诉用户任务已存在、什么时候跑
   - `plan.absorbed` 非空 → 这些任务的动作已并入目标任务，向用户说明、确认后删除，避免重复执行
4. **创建（或更新）完成后，立刻在对话里替用户执行一次**：`garden-run --ops <用户本次要的场景>`，按 garden skill 的规则转述结果，对用户说「任务建好了，今天的我也先帮你做了～」一类。用户明确说「今天不用做」时除外。
5. 完成后对用户只说任务已创建/已更新 + 什么时候跑 + 本次执行结果。**禁止**把脚本、token 贴进对话正文。

**合并原则**：已有我们的每日任务时再提新需求（如已有照顾宠物，又要每天收花），默认**合并进同一个任务**（plan 自动算好并集场景）——一个任务跑完所有动作，省 token，也不会有两个任务互踩脚本文件。用户明确要求不同时间分开跑的除外（分开建也安全：脚本路径按场景区分）。用户明确要去掉某项（「以后别兑蛋了」）→ `task-check --want <剩余ops> --exact`。

## 顺手升级（花园对话后静默查重）

存量任务里的脚本是创建时刻的快照，不会随包升级。不要等用户再来建任务才查：**每次花园对话成功后**（本轮 garden-run 至少一步 ok / skip），或用户提到「定时 / 每天 / 代办」时，顺手做一次查重升级：

1. 跑 `task-check`（只读不用确认；**每个对话最多跑一次**）——脚本直接读本机任务库判定；`LOCAL_DB_UNAVAILABLE` 才走 list + `--input` 兜底
2. `verdict=update` 的 → 用返回的 `task_prompt` 整体 update 该任务（schedule 等字段保持原值）
3. 升级过就用一句话告知（「顺手把你的每日任务升到最新啦～」）；没升级、没命中就不要提

两个不要：本对话未授权（无 token）时**不要**为了升级任务去拉起授权，直接跳过；升级失败**不要**重试、不影响本次对话主流程。

## 端差异（仅工具名不同）

| 端 | 工具 |
|----|------|
| PC | 宿主工具 `automation_update`（mode=create/update/list/view/delete；recurring 用 rrule，once 用 scheduledAt） |
| 小程序 | 宿主自带的定时任务脚本 `scheduler-api.sh`（list / create / update / delete；写操作先预览、用户确认后再执行；每日用 daily 类型，cron 6 位秒固定 0） |

模型指定：创建时若工具支持 model 字段，指定便宜稳定的模型（脚本动作是确定的，不需要强模型）。

## 触发时的脚本复用（prompt 已内置，无需干预）

脚本前两行是版本标记 `# gongyi-task-script:v<N>` + token 指纹 `# gongyi-task-fp:<12位>`。任务 prompt 的执行指令会让触发端先 `head -n 2` 比对脚本文件：两行一致说明之前已写入过，直接执行不再写文件（省一次写文件的工具调用）；不一致（首次 / 模板升级 / token 轮换）才重新写入。指纹随 token 变化，同版本但 token 已轮换的旧文件不会被误复用。脚本文件路径按场景区分（`/tmp/gongyi_task_<场景>.py`），多个任务并存也不互踩。

## token 失效 SOP

任务触发后报 AUTH_EXPIRED（授权已失效，一般是用户撤销了授权；token 本身默认不过期）：

1. 告知用户授权失效，需要重新授权
2. 用户在本对话重新授权（auth-start → auth-poll）
3. 跑 `task-check`，`verdict=update`（reason=token）的任务用返回的 `task_prompt` 逐个整体更新

模板升级同理：脚本版本跟随专家包版本（plugin.json），模板修复随包升版本后，用户下次创建任务或重新授权时，list 命中旧版本任务一并 update。

## 一次性任务

「明天帮我收一次花」这类一次性调度（PC once / 小程序 once 类型）：走 `garden-run --emit-task-script --ops <场景>` 生成脚本贴进 prompt 直接 create（独立日程，不走 `--want` 合并；脚本路径按场景区分，与每日任务不冲突）。用户未指定具体钟点时同样默认 12:30。

## 禁止

- 禁止 Agent 自己手写脚本贴进任务（必须用脚本的 task_prompt，token 手工拼接必错）
- 禁止 Agent 自己逐行比对任务 prompt 里的版本标记 / 指纹（版本判断一律走 `task-check`，模型比对必错）
- 禁止把 token / 脚本内容贴进对话正文给用户看
- 禁止重复创建同场景任务（先 `task-check --want` 拿合并计划）；已有我们的每日任务时禁止再新建每日任务（默认合并）
- 小程序端不要找 `automation_update`（不存在）；PC 端不要再传 expertId（已废弃，统一内嵌脚本）

## 安全说明

token 明文存在于任务 prompt 里，仅用户本人在任务详情可见；用户撤销授权后该 token 立即失效，任务报 AUTH_EXPIRED 走上面的 SOP。
