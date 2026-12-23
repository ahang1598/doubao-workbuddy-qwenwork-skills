# Lark Sheet Formula Verify（+formula-verify）

用户明确要求诊断公式时使用。公式写法见 `references/lark-sheets-formula-translation.md`。

## 返回核心字段

- `status` ∈ `success` / `errors_found` / `partial`——**唯一可机读的健康度判据**。
- `total_errors` / `total_formulas` / `scanned_cells`——本次扫描规模指标。
- `has_more`——为 true 表示扫描被内部上限截断（详见后文「截断与续读」），未覆盖完整范围。
- `error_summary[<错误类型>]`——每类错误的 `count` / `locations[]` / `samples[].{address,formula,depends_on}`。
- `compile_errors[]`——合并最近一次写入留下的编译失败清单，与运行时错误并存时同时出现。
- `warning_message`——仅在 `has_more=true` 时出现，告知调用方需要缩小 `--range` / 拆 `--sheet-id` 续读。

## 截断与续读

本节仅用于用户要求的普通公式诊断。

后端有一个内部硬上限对总扫描单元格数做截断（不暴露给调用方），超过后立即返回 `has_more=true` + `warning_message`，`error_summary` / `compile_errors` 仅覆盖已扫描部分。处理路径：

- 关键输出区优先按 `--sheet-id` / `--sheet-name` 拆成多次调用。
- 同 sheet 内按 `--range` 切片（如先 `A1:Z200` 再 `AA1:AZ200`），逐块诊断。
- 按范围继续核验，全部分段通过后才可宣称完整验证；本轮无法完成时保留公式并明确未覆盖范围，不用转纯值、清空或掩盖错误来消除“未验证”状态。

## 常见陷阱

| 坑 | 应对 |
|---|---|
| 错误字符串本地化 | 后端按内部 `error_kind` / `compute_status` 字段识别错误类别，不走字符串匹配；调用方拿到的 8 类英文错误代码由后端统一规范输出，与 locale 无关。 |
| `formatted_value` 可能隐藏错误 | 某些条件格式 / 自定义数字格式会把 `#DIV/0!` 显示成空白。后端直接读 cell `error_kind`，不依赖 `formatted_value`，绕开此类被遮蔽。 |
| 把 `partial` 当全量健康 | `partial` 仅表示**已扫描部分**无错误，剩余区域未知；缩小 ranges 或按 sheet 拆分，直到本次普通公式范围全部 success。 |
| 编译失败 vs 运行时错误 | 同一份报告里 `compile_errors[]` 与 `error_summary` 并存。语义层先解决 `compile_errors[]`、再定位运行时错误。 |

## Shortcuts

| Shortcut | Risk | 分组 |
| --- | --- | --- |
| `+formula-verify` | read | 工作簿 |

## Flags

### `+formula-verify`

_公共四件套_

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--range` | string_slice | optional | A1 范围 |
| `--max-locations` | int | optional | 每类错误最多返回 location 数 |
| `--exit-on-error` | bool | optional | 发现错误时返回非 0 退出码 |

## Examples

```bash
# 诊断指定子表的普通公式（省略 --sheet-id/--sheet-name 时扫描全部可见子表）
lark-cli sheets +formula-verify --url "https://example.feishu.cn/sheets/shtXXX" \
  --sheet-name "汇总" --range "A1:Z200"
```

===== 全文完（共 59 行）=====
