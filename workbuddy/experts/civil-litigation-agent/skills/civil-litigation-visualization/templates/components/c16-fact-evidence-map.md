# C16 事实-证据映射组件（evidence，结构化对比）

> **用途**：evidence 图表类型的 HTML 输出（轨2 优先）——多个待证事实与证据的对应关系（结构化对比）用本组件；单一线性证明链用 C15；分支 > 3 条走 Mermaid。
> **色板**：壳层 `ink/white/n-100/n-200/n-700` + 语义强度。SSOT：`../../../civil-litigation/references/html-output-style-spec.md` §2.1/§2.2。
> **铁律**：三列固定——「待证事实 / 对应证据 / 强度」；强度必须文字化，不用整格铺色。

---

## 一、使用方式

1. 复制 §二 片段，按待证事实数量复制行（建议 3-8 行）；
2. 一行一个待证事实；一个事实对应多个证据时用顿号并列，不拆行；
3. 无证据的事实保留行，证据列写「暂无」，强度写「弱」并在说明列标注缺口。

---

## 二、HTML 片段（4 列：事实 / 证据 / 强度 / 说明）

```html
<div style="border:1px solid rgb(41 41 41 / 0.1); border-radius:8px; overflow:hidden; background:#ffffff;">
  <div style="overflow-x:auto;">
    <table style="width:100%; border-collapse:collapse; font-size:13px; line-height:1.55;">
      <thead>
        <tr style="background:#efefe8;">
          <th style="text-align:left; padding:9px 12px; font-weight:700; color:#141413; white-space:nowrap;">待证事实</th>
          <th style="text-align:left; padding:9px 12px; font-weight:700; color:#141413; white-space:nowrap;">对应证据</th>
          <th style="text-align:left; padding:9px 12px; font-weight:700; color:#141413; white-space:nowrap;">强度</th>
          <th style="text-align:left; padding:9px 12px; font-weight:700; color:#141413; white-space:nowrap;">说明</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td style="padding:9px 12px; border-bottom:1px solid #e3e3dc; color:#141413;">合同关系成立</td>
          <td style="padding:9px 12px; border-bottom:1px solid #e3e3dc; color:#4e4d49;">E-01 买卖合同</td>
          <td style="padding:9px 12px; border-bottom:1px solid #e3e3dc;"><span style="display:inline-block; padding:2px 8px; border-radius:4px; background:#ecfdf3; color:#027a48; font-size:11px; font-weight:700; letter-spacing:0.08em;">强</span></td>
          <td style="padding:9px 12px; border-bottom:1px solid #e3e3dc; color:#4e4d49;">双方签章齐全</td>
        </tr>
        <tr>
          <td style="padding:9px 12px; border-bottom:1px solid #e3e3dc; color:#141413;">设备已交付并验收</td>
          <td style="padding:9px 12px; border-bottom:1px solid #e3e3dc; color:#4e4d49;">E-02 验收单、E-06 运单</td>
          <td style="padding:9px 12px; border-bottom:1px solid #e3e3dc;"><span style="display:inline-block; padding:2px 8px; border-radius:4px; background:#ecfdf3; color:#027a48; font-size:11px; font-weight:700; letter-spacing:0.08em;">强</span></td>
          <td style="padding:9px 12px; border-bottom:1px solid #e3e3dc; color:#4e4d49;">验收单有买方签字</td>
        </tr>
        <tr>
          <td style="padding:9px 12px; border-bottom:1px solid #e3e3dc; color:#141413;">欠款金额为 120 万元</td>
          <td style="padding:9px 12px; border-bottom:1px solid #e3e3dc; color:#4e4d49;">E-03 对账单</td>
          <td style="padding:9px 12px; border-bottom:1px solid #e3e3dc;"><span style="display:inline-block; padding:2px 8px; border-radius:4px; background:#fffaeb; color:#b54708; font-size:11px; font-weight:700; letter-spacing:0.08em;">中</span></td>
          <td style="padding:9px 12px; border-bottom:1px solid #e3e3dc; color:#4e4d49;">单方制作，缺对方签章</td>
        </tr>
        <tr>
          <td style="padding:9px 12px; color:#141413;">催告已送达</td>
          <td style="padding:9px 12px; color:#4e4d49;">暂无</td>
          <td style="padding:9px 12px;"><span style="display:inline-block; padding:2px 8px; border-radius:4px; background:#fef3f2; color:#b42318; font-size:11px; font-weight:700; letter-spacing:0.08em;">弱</span></td>
          <td style="padding:9px 12px; color:#4e4d49;">仅有底稿，无送达凭证</td>
        </tr>
      </tbody>
    </table>
  </div>
</div>
```

---

## 三、填充字段表

| 列 | 规则 |
|---|---|
| 待证事实 | 要件式表述（如「合同关系成立」「已交付」），≤ 16 字，一行一事 |
| 对应证据 | 证据编号 + 名称，多个用顿号；无证据写「暂无」 |
| 强度 | 强（`#ecfdf3`/`#027a48`）/ 中（`#fffaeb`/`#b54708`）/ 弱（`#fef3f2`/`#b42318`），判据见 `rules/evidence-strength-framework.md` |
| 说明 | 一句话写形式瑕疵或缺口，不写补正建议 |
| 行数 | 3-8 行；超过 8 行按证明目的分表 |

---

## 四、注意事项

- 表头用 `n-100` 底而非墨色，避免与 C01 数据表混淆（C01 是金额数据，C16 是证明对应）；
- 同一证据支撑多个事实时，各行重复列示，不做合并单元格；
- 强度三档必须齐全可用，但不必每档都出现。

---

## 五、交付自检

| # | 检查项 |
|---|---|
| 1 | 表头三列名为「待证事实」「对应证据」「强度」 |
| 2 | 表头 `n-100` 底、13px/700 墨字；正文 13px |
| 3 | 强度列用文字标签，单元格不铺底 |
| 4 | 无证据的行保留并写「暂无」，强度为「弱」 |
| 5 | 容器 8px 圆角 + 1px `stroke-neutral`；列多时横向滚动 |
| 6 | 无 `<div class="mermaid">`、无外链资源 |
