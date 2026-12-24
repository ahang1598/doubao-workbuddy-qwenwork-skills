# C12 风险矩阵组件（matrix）

> **用途**：matrix 图表类型的 HTML 输出（轨1，强制）。
> **色板**：壳层 `n-100/n-200/ink/muted/white` + 语义标签（高风险 ink 实心、中风险描边、低风险通过绿）。SSOT：`../../../civil-litigation/references/html-output-style-spec.md` §2.1/§2.2。
> **铁律**：二维 grid 布局，行列标头固定 `n-100` 底；风险只用标签色，不整格铺色。

---

## 一、使用方式

1. 复制 §二 片段，按主张数量复制行（建议 3-6 行，超过 6 行改用 C01 表格）；
2. 列数固定 6 列：主张 / 对方抗辩 / 我方回应 / 关键证据 / 证明难度 / 风险；
3. 风险列用 §三 的三种标签之一，**必须带文字**。

---

## 二、HTML 片段（2 行样例）

```html
<div style="display:grid; grid-template-columns:1.5fr 1.2fr 1.2fr 1fr 0.9fr 0.8fr; border:1px solid #e3e3dc; border-radius:8px; overflow:hidden; background:#ffffff; font-size:13px; line-height:1.5;">
  <div style="background:#efefe8; padding:9px 10px; font-weight:700; color:#141413; border-bottom:1px solid #e3e3dc;">主张</div>
  <div style="background:#efefe8; padding:9px 10px; font-weight:700; color:#141413; border-bottom:1px solid #e3e3dc;">对方抗辩</div>
  <div style="background:#efefe8; padding:9px 10px; font-weight:700; color:#141413; border-bottom:1px solid #e3e3dc;">我方回应</div>
  <div style="background:#efefe8; padding:9px 10px; font-weight:700; color:#141413; border-bottom:1px solid #e3e3dc;">关键证据</div>
  <div style="background:#efefe8; padding:9px 10px; font-weight:700; color:#141413; border-bottom:1px solid #e3e3dc;">证明难度</div>
  <div style="background:#efefe8; padding:9px 10px; font-weight:700; color:#141413; border-bottom:1px solid #e3e3dc;">风险</div>

  <div style="padding:10px; border-bottom:1px solid #e3e3dc; color:#141413;">请求支付货款 120 万元</div>
  <div style="padding:10px; border-bottom:1px solid #e3e3dc; color:#4e4d49;">设备存在质量瑕疵，应扣减价款</div>
  <div style="padding:10px; border-bottom:1px solid #e3e3dc; color:#4e4d49;">验收单载明合格，且异议期已过</div>
  <div style="padding:10px; border-bottom:1px solid #e3e3dc; color:#4e4d49;">E-02 验收单、E-05 异议函</div>
  <div style="padding:10px; border-bottom:1px solid #e3e3dc; color:#565653;">较低</div>
  <div style="padding:10px; border-bottom:1px solid #e3e3dc;"><span style="display:inline-block; padding:2px 8px; border-radius:4px; background:#141413; color:#ffffff; font-size:11px; font-weight:700; letter-spacing:0.08em;">低</span></div>

  <div style="padding:10px; color:#141413;">请求支付逾期利息</div>
  <div style="padding:10px; color:#4e4d49;">合同未约定利率</div>
  <div style="padding:10px; color:#4e4d49;">按一年期 LPR 主张，需核验起算日</div>
  <div style="padding:10px; color:#4e4d49;">E-01 合同付款条款</div>
  <div style="padding:10px; color:#565653;">中等</div>
  <div style="padding:10px;"><span style="display:inline-block; padding:2px 8px; border-radius:4px; background:#ffffff; border:1px solid rgb(41 41 41 / 0.17); color:#141413; font-size:11px; font-weight:700; letter-spacing:0.08em;">中</span></div>
</div>
```

---

## 三、填充字段表

| 列 | 内容规则 |
|---|---|
| 主张 | 一句话请求或论点，≤ 20 字 |
| 对方抗辩 | 只写对方已提出或材料显示的抗辩，不推测 |
| 我方回应 | 对应证据或法律依据；缺回应写「暂无」 |
| 关键证据 | 证据编号 + 名称，多个用顿号 |
| 证明难度 | 较高 / 中等 / 较低 |
| 风险 | 高（ink 实心底白字）/ 中（白底描边墨字）/ 低（`#e7f2ed` 底 `#0b7f59` 字） |

### 风险标签三档

```html
<!-- 高 -->
<span style="display:inline-block; padding:2px 8px; border-radius:4px; background:#141413; color:#ffffff; font-size:11px; font-weight:700; letter-spacing:0.08em;">高</span>
<!-- 中 -->
<span style="display:inline-block; padding:2px 8px; border-radius:4px; background:#ffffff; border:1px solid rgb(41 41 41 / 0.17); color:#141413; font-size:11px; font-weight:700; letter-spacing:0.08em;">中</span>
<!-- 低 -->
<span style="display:inline-block; padding:2px 8px; border-radius:4px; background:#e7f2ed; color:#0b7f59; font-size:11px; font-weight:700; letter-spacing:0.08em;">低</span>
```

---

## 四、注意事项

- 列宽比例可整体缩放，但 `证明难度` 列不得小于 0.8fr，避免表头换行成两行；
- 单元格文字不得使用彩色，层级靠 `ink / muted / n-700` 三档；
- 超过 6 行或列宽溢出时，改用 C01 基础表格，不做横向滚动。

---

## 五、交付自检

| # | 检查项 |
|---|---|
| 1 | 容器含 `display:grid`，表头含「证明难度」 |
| 2 | 表头 `n-100` 底、13px/700、墨字，单元格 13px |
| 3 | 风险列只用三档标签且带文字，格内不铺底色 |
| 4 | 容器 `border-radius:8px` + `overflow:hidden`，边框 1px `n-200` |
| 5 | 无 `<div class="mermaid">`、无外链资源 |
