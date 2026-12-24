# C09 时间轴组件（timeline）

> **用途**：timeline 图表类型的 HTML 输出（轨1，强制）。
> **色板**：壳层 `n-100/n-300/n-700/ink` + 语义 `status-available`（进度绿）/`semantic-danger`（争议红）/`n-700`（断点灰）。SSOT：`../../../civil-litigation/references/html-output-style-spec.md` §2.1/§2.2。
> **铁律**：纯内联样式；不使用 `.mermaid-wrap`、不使用 `<div class="mermaid">`；组件片段直接嵌入 CHART_BLOCKS 的区块 div。

---

## 一、使用方式

1. 复制 §二 的 HTML 片段；
2. 按 §三 字段表逐项填充，节点数量 = 时间点数量（建议 3-10 个，超过 10 个按阶段合并）；
3. 争议节点换用 §四 的红色变体，证据缺失节点换灰色断点变体；
4. 交付前过 §五 自检。

---

## 二、HTML 片段（4 节点样例）

```html
<div style="position:relative; padding-left:24px;">
  <span style="position:absolute; left:5px; top:10px; bottom:14px; width:2px; background:linear-gradient(180deg,#0b7f59,#e7f2ed); display:block;"></span>

  <div style="position:relative; margin-bottom:16px;">
    <span style="position:absolute; left:-23px; top:6px; width:10px; height:10px; border-radius:50%; background:#0b7f59; box-shadow:0 0 0 3px #e7f2ed; display:block;"></span>
    <p style="font-size:11px; font-weight:700; color:#565653; letter-spacing:0.08em; margin:0 0 2px 0;">2025-03-02</p>
    <p style="font-size:15px; font-weight:600; color:#141413; margin:0 0 4px 0; line-height:1.4;">签订设备买卖合同</p>
    <p style="font-size:13px; color:#4e4d49; margin:0; line-height:1.55;">甲公司向乙公司采购生产线设备一套，约定验收后 30 日内付款。</p>
    <p style="font-size:11px; color:#898985; margin:4px 0 0 0;">证据：E-01 买卖合同</p>
  </div>

  <div style="position:relative; margin-bottom:16px;">
    <span style="position:absolute; left:-23px; top:6px; width:10px; height:10px; border-radius:50%; background:#0b7f59; box-shadow:0 0 0 3px #e7f2ed; display:block;"></span>
    <p style="font-size:11px; font-weight:700; color:#565653; letter-spacing:0.08em; margin:0 0 2px 0;">2025-04-18</p>
    <p style="font-size:15px; font-weight:600; color:#141413; margin:0 0 4px 0; line-height:1.4;">交付并验收</p>
    <p style="font-size:13px; color:#4e4d49; margin:0; line-height:1.55;">设备交付并完成验收，验收单载明「验收合格」。</p>
    <p style="font-size:11px; color:#898985; margin:4px 0 0 0;">证据：E-02 验收单</p>
  </div>

  <div style="position:relative; margin-bottom:16px;">
    <span style="position:absolute; left:-23px; top:6px; width:10px; height:10px; border-radius:50%; background:#0b7f59; box-shadow:0 0 0 3px #e7f2ed; display:block;"></span>
    <p style="font-size:11px; font-weight:700; color:#565653; letter-spacing:0.08em; margin:0 0 2px 0;">2025-06-30</p>
    <p style="font-size:15px; font-weight:600; color:#141413; margin:0 0 4px 0; line-height:1.4;">付款期限届满</p>
    <p style="font-size:13px; color:#4e4d49; margin:0; line-height:1.55;">约定付款期届满，乙公司未支付货款。</p>
    <p style="font-size:11px; color:#898985; margin:4px 0 0 0;">证据：E-03 对账单</p>
  </div>

  <div style="position:relative;">
    <span style="position:absolute; left:-23px; top:6px; width:10px; height:10px; border-radius:50%; background:#0b7f59; box-shadow:0 0 0 3px #e7f2ed; display:block;"></span>
    <p style="font-size:11px; font-weight:700; color:#565653; letter-spacing:0.08em; margin:0 0 2px 0;">2025-08-11</p>
    <p style="font-size:15px; font-weight:600; color:#141413; margin:0 0 4px 0; line-height:1.4;">发出催款函</p>
    <p style="font-size:13px; color:#4e4d49; margin:0; line-height:1.55;">发出书面催款函，快递单显示签收。</p>
    <p style="font-size:11px; color:#898985; margin:4px 0 0 0;">证据：E-04 催款函及快递单</p>
  </div>
</div>
```

---

## 三、填充字段表

| 位置 | 字段 | 规则 |
|---|---|---|
| 每条 `left` 侧日期 | `{时间}` | `YYYY-MM-DD`；仅月/年时写 `YYYY-MM` / `YYYY`，不得虚构日 |
| 节点标题 | `{阶段标题}` | ≤ 18 字，动宾结构（如「签订买卖合同」） |
| 描述 | `{描述}` | 1-2 句，只写材料可证的事实，不写推断 |
| 证据行 | `{证据编号 + 名称}` | 无证据时整行删除，不留空标签 |
| 节点数量 | 3-10 | 超过 10 个按阶段合并，合并后在描述中列明细 |

---

## 四、变体

### 4.1 争议节点（红色）

```html
<span style="position:absolute; left:-23px; top:6px; width:10px; height:10px; border-radius:50%; background:#d92d20; box-shadow:0 0 0 3px #fef3f2; display:block;"></span>
```
标题保持墨色；描述可加 `<strong style="font-weight:600;">争议</strong>` 前缀，**不得只靠颜色表达**。

### 4.2 断点节点（证据缺失，灰色）

```html
<span style="position:absolute; left:-23px; top:6px; width:10px; height:10px; border-radius:50%; background:#ffffff; border:1px dashed #898985; display:block;"></span>
```
证据行改为「证据：暂无（待补）」。

### 4.3 时间区间

区间节点在日期行写 `2025-06-30 至 2025-08-11`，其余结构不变。

---

## 五、交付自检

| # | 检查项 |
|---|---|
| 1 | 竖线含 `linear-gradient(180deg,#0b7f59,#e7f2ed)` |
| 2 | 节点圆点为 `border-radius:50%`，尺寸 10px，外环 `box-shadow` 3px |
| 3 | 日期 11px/700、标题 15px/600、描述 13px、证据行 11px |
| 4 | 争议节点用红灯 + 文字标签；断点节点用虚线空心圈 + 「待补」文字 |
| 5 | 无 `<div class="mermaid">`、无 `.mermaid-wrap`、无外链资源 |
| 6 | 打印时颜色转灰仍可读（红/绿均带文字说明） |
