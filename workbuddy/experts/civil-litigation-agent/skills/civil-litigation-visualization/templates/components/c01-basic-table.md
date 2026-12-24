# C01 基础表格组件（data_table）

> **用途**：data_table 图表类型的 HTML 输出（轨1，强制）。
> **色板**：壳层 `ink/white/n-100/n-200/n-700` + 语义状态标签。SSOT：`../../../civil-litigation/references/html-output-style-spec.md` §2.1/§2.2。
> **铁律**：深色表头（`background:#141413` + 白字）、外框 12px 圆角、13px 正文、无斑马纹。

---

## 一、使用方式

1. 复制 §二 片段，按列数与行数增删 `<th>` / `<td>`；
2. 金额、比例、日期列右对齐，文字列左对齐；
3. 金额单位在表头注明（如「金额（元）」），单元格内不再重复单位；
4. 合计行用 §四.1 变体，状态列用 §四.2 标签。

---

## 二、HTML 片段（4 列样例）

```html
<div style="border:1px solid rgb(41 41 41 / 0.1); border-radius:12px; overflow:hidden; background:#ffffff;">
  <div style="overflow-x:auto;">
    <table style="width:100%; border-collapse:collapse; font-size:13px; line-height:1.55; border-radius:12px; overflow:hidden;">
      <thead>
        <tr style="background:#141413; color:#ffffff;">
          <th style="text-align:left; padding:9px 12px; font-weight:700; white-space:nowrap;">项目</th>
          <th style="text-align:right; padding:9px 12px; font-weight:700; white-space:nowrap;">金额（元）</th>
          <th style="text-align:right; padding:9px 12px; font-weight:700; white-space:nowrap;">占比</th>
          <th style="text-align:left; padding:9px 12px; font-weight:700; white-space:nowrap;">依据</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td style="padding:9px 12px; border-bottom:1px solid #e3e3dc; color:#141413;">设备价款</td>
          <td style="padding:9px 12px; border-bottom:1px solid #e3e3dc; color:#141413; text-align:right;">1,200,000</td>
          <td style="padding:9px 12px; border-bottom:1px solid #e3e3dc; color:#4e4d49; text-align:right;">85.7%</td>
          <td style="padding:9px 12px; border-bottom:1px solid #e3e3dc; color:#4e4d49;">E-01 合同第 3 条</td>
        </tr>
        <tr>
          <td style="padding:9px 12px; border-bottom:1px solid #e3e3dc; color:#141413;">逾期利息</td>
          <td style="padding:9px 12px; border-bottom:1px solid #e3e3dc; color:#141413; text-align:right;">200,000</td>
          <td style="padding:9px 12px; border-bottom:1px solid #e3e3dc; color:#4e4d49; text-align:right;">14.3%</td>
          <td style="padding:9px 12px; border-bottom:1px solid #e3e3dc; color:#4e4d49;">待核验起算日</td>
        </tr>
        <tr>
          <td style="padding:9px 12px; color:#141413;">合计</td>
          <td style="padding:9px 12px; color:#141413; text-align:right; font-weight:600;">1,400,000</td>
          <td style="padding:9px 12px; color:#4e4d49; text-align:right;">100%</td>
          <td style="padding:9px 12px; color:#898985;">—</td>
        </tr>
      </tbody>
    </table>
  </div>
</div>
```

---

## 三、填充字段表

| 位置 | 规则 |
|---|---|
| 表头 | 13px/700，`#141413` 底 + 白字，`white-space:nowrap` 防换行 |
| 正文单元格 | 13px，文字列 `#141413`，辅助列 `#4e4d49`，行分隔 1px `#e3e3dc` |
| 数值列 | 右对齐；千分位；金额 ≥1 万元在表头注明单位 |
| 状态列 | 用 §四.2 标签，不写纯色块 |
| 行数 | 建议 ≤ 12 行；超过时按维度拆表，不压缩字号 |
| 宽度 | 列多时容器 `overflow-x:auto` 横向滚动，字号保持 13px |

---

## 四、变体

### 4.1 合计行

```html
<tr style="background:#f7f7f2;">
  <td style="padding:9px 12px; color:#141413; font-weight:600; border-top:2px solid #141413;">合计</td>
  <td style="padding:9px 12px; color:#141413; font-weight:600; text-align:right; border-top:2px solid #141413;">1,400,000</td>
</tr>
```

### 4.2 状态标签

```html
<!-- 已核验 -->
<span style="display:inline-block; padding:2px 8px; border-radius:4px; background:#e7f2ed; color:#0b7f59; font-size:11px; font-weight:700; letter-spacing:0.08em;">已核验</span>
<!-- 待核验 -->
<span style="display:inline-block; padding:2px 8px; border-radius:4px; background:#fffaeb; color:#b54708; font-size:11px; font-weight:700; letter-spacing:0.08em;">待核验</span>
<!-- 缺失 -->
<span style="display:inline-block; padding:2px 8px; border-radius:4px; background:#fef3f2; color:#b42318; font-size:11px; font-weight:700; letter-spacing:0.08em;">缺失</span>
```

### 4.3 无数据行

单元格写「暂无」并置 `#898985`，不留空白格。

---

## 五、交付自检

| # | 检查项 |
|---|---|
| 1 | `<table>` 内联样式含 `border-radius:12px`；表头行含 `background:#141413` |
| 2 | 表头 13px/700 白字；正文 13px；无斑马纹 |
| 3 | 数值列右对齐，金额带千分位，单位在表头 |
| 4 | 状态列用文字标签，不只用颜色 |
| 5 | 外框 1px `stroke-neutral` + 8px/12px 双层圆角不露直角 |
| 6 | 无 `.mermaid-wrap`、无外链资源 |
