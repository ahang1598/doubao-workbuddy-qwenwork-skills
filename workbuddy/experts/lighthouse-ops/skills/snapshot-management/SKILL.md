---
name: snapshot-management
description: |
  Lighthouse 快照与镜像管理。用于查询、创建、重命名系统盘快照，查询镜像；
  删除/回滚快照、创建/删除自定义镜像当前需引导到控制台。
  触发场景：用户提到"快照"、"snapshot"、"镜像"、"image"、"回滚"、"备份系统盘"。
user-invocable: true
---

## 首次进入检查

本会话尚未尝试更新检查时，先读取[共用更新指引](../../updates/guide.md)，按指引完成一次检查后继续本任务。如果本会话已有“更新检查已尝试”标记则不重复检查；历史缺失无法确认、指引缺失或读取失败时保守跳过。用户主动检查更新、报告升级完成时也按该指引处理；主任务始终不被更新检查阻塞。

# 快照与镜像

管理 Lighthouse 实例的系统盘快照，查询镜像。

## 支持的操作

按当前 Lighthouse MCP 实际提供的工具列出。**能力以本会话 `tools/list` 为准**：表中"当前不可用"的操作若后续出现对应工具，再按工具 schema 使用。

| 操作 | 风险 | 工具 | 说明 |
|------|:----:|------|------|
| 查询快照 | 🟢 | `describe_snapshots` | 支持按 `SnapshotIds` 精确查询，列表默认 20 条需分页 |
| 查询快照可执行的操作 | 🟢 | `describe_snapshots_denied_actions` | 返回被禁止的操作及原因（如关联实例已隔离时不能回滚），用户问"为什么不能回滚 / 删除"时先查它 |
| 查询资源配额 | 🟢 | `describe_general_resource_quotas` | `ResourceNames=["SNAPSHOT"]`，创建前确认快照配额是否已满 |
| 创建快照 | 🟡 | `create_instance_snapshot` | 为实例**系统盘**创建快照 |
| 重命名快照 | 🟡 | `modify_snapshot_attribute` | 仅修改属性，**不能用于删除** |
| 查询镜像 | 🟢 | `describe_blueprints` | 系统镜像、自定义镜像、共享镜像 |
| 删除快照 | — | **当前不可用** | 引导到控制台 |
| 回滚快照 | — | **当前不可用** | 引导到控制台 |
| 创建 / 删除自定义镜像 | — | **当前不可用** | 引导到控制台 |

当前不可用的操作：直接说明当前连接没有对应工具，引导用户到 [轻量应用服务器控制台](https://console.cloud.tencent.com/lighthouse/snapshot) 操作；
回滚、删除属于不可逆操作，提醒用户在控制台执行前确认影响（回滚会覆盖系统盘当前数据，需实例处于已停止状态）。不要声称已完成。

## ID 格式

| 类型 | 格式 | 示例 |
|------|------|------|
| 快照 ID | `lhsnap-` + 8 位 | `lhsnap-4ccwavrf` |
| 磁盘 ID | `lhdisk-` + 8 位 | `lhdisk-j6g8x0m9` |
| 镜像 ID | `lhbp-` + 8 位 | `lhbp-nspvqrsg` |

ID 一律从查询结果获取，不臆造。

## 快照列表字段

`describe_snapshots` 返回表格，主要列：

| 列 | 说明 |
|----|------|
| Snapshot State | 快照状态，见下表 |
| Percent | 创建进度（0–100） |
| Latest Operation | 最近一次操作，如 `CreateInstanceSnapshot`、`ApplyInstanceSnapshot`（回滚） |
| LatestOperationState | 最近一次操作结果：`SUCCESS` / `FAILED` / `OPERATING` |
| CreatedTime | UTC 时间（`Z` 结尾），展示前 +8 小时 |
| Disk Usage / Disk Id / Disk Size | 磁盘类型（`SYSTEM_DISK`）、磁盘 ID、容量 GB |

## 快照状态

| 字段 | 值 | 说明 |
|------|----|------|
| Snapshot State | `NORMAL` | **可用**（就绪状态，实测已有快照均为此值） |
| Snapshot State | `CREATING` / `ROLLBACKING` | 创建中 / 回滚中（中间状态） |
| LatestOperationState | `SUCCESS` / `OPERATING` / `FAILED` | 最近一次操作成功 / 执行中 / 失败 |

> 遇到表中没有的状态值，按原值告诉用户，不要猜测含义。

## 创建前须知

- 每个地域免费快照上限 = 实例数 × 2，**最多 20 个**；**存储型套餐实例不支持创建快照**
- 销毁实例时会同步删除该实例的全部快照
- 快照通常 5 分钟内创建完成，过程中无需关机；内存中未落盘的数据不会进入快照，重要业务建议先停写或在低峰期做

## 创建快照

1. `describe_instances` 获取实例 ID 与地域，确认是用户要的实例
2. 先用 `describe_general_resource_quotas`（`ResourceNames=["SNAPSHOT"]`）确认该地域快照配额：
   返回 `Resource Quota Available` 为 0 时**创建一定会被拒绝**，告诉用户需先在控制台删除旧快照，不要反复重试
3. 用户确认后调用 `create_instance_snapshot`（`SnapshotName` 可选，最长 60 字符）
4. 记下返回的快照 ID，用 `describe_snapshots` + `SnapshotIds=[该 ID]` 轮询：
   - `Snapshot State=NORMAL` 且 `LatestOperationState=SUCCESS`（`Percent=100`）→ **完成**
   - `LatestOperationState=FAILED` → **失败**，如实报告，不自动重试
   - `CREATING` / `OPERATING` → 继续等待，间隔 15–30 秒，参考 `Percent` 告诉用户进度
   - 超过 **20 分钟**仍未完成 → 停止轮询，告诉用户快照仍在创建、可稍后再查，不要无限等待
   - 查询报错 ≠ 快照不存在，先重试查询，不要据此重新创建（会产生重复快照）

创建快照期间不影响实例运行。

## 安全规则

- 🟡 创建、重命名前先确认目标实例 / 快照
- 🔴 删除、回滚当前只能在控制台完成；用户问到时说明不可逆性，再给控制台入口
- 快照只覆盖**系统盘**；用户有数据盘时提醒数据盘需单独备份（`describe_disk_backups` / `create_disk_backup`）
