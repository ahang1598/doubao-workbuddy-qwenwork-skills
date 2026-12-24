# C15 证据链图组件（evidence，线性）

> **用途**：evidence 图表类型的 HTML 输出（轨2 优先）——证据呈线性证明链（E-01 → E-02 → E-03 → 结论）时用本组件；结构化多事实对比用 C16；分支 > 3 条走 Mermaid `flowchart TB`。
> **色板**：壳层 `ink/white/n-100/n-200/n-700` + 语义强度（强/中/弱）。SSOT：`../../../civil-litigation/references/html-output-style-spec.md` §2.1/§2.2。
> **铁律**：4 列卡片 + 编号标签（`E-01` / `E-02` / `E-03` / `结论`），卡片顶边 2px 表示强度，强度必须同时有文字。

---

## 一、使用方式

1. 复制 §二 片段，按证据数量改列数（`grid-template-columns:repeat(N,1fr)`，N=3-5）；
2. 每张卡片必须带编号：`E-01`、`E-02`、`E-03`…最后一张固定为 `结论`；
3. 顶边颜色 = 证据强度（强 `#12b76a` / 中 `#f79009` / 弱 `#d92d20`），并在卡片内写「强/中/弱」；
4. 卡片下方「链条说明」交代缺环与补强方向（只描述缺什么，不写行动指令）。

---

## 二、HTML 片段（3 证据 + 结论）

```html
<div>
  <div style="display:grid; grid-template-columns:repeat(4,1fr); gap:12px; align-items:stretch;">

    <div style="border:1px solid #e3e3dc; border-top:2px solid #12b76a; border-radius:8px; background:#ffffff; padding:12px 14px;">
      <p style="font-size:11px; font-weight:700; color:#565653; letter-spacing:0.08em; margin:0 0 4px 0;">E-01</p>
      <p style="font-size:13px; font-weight:600; color:#141413; margin:0 0 4px 0; line-height:1.45;">买卖合同</p>
      <p style="font-size:12px; color:#4e4d49; margin:0 0 6px 0; line-height:1.5;">证明合同关系成立及付款期限约定。</p>
      <span style="display:inline-block; padding:2px 8px; border-radius:4px; background:#ecfdf3; color:#027a48; font-size:11px; font-weight:700; letter-spacing:0.08em;">强</span>
    </div>

    <div style="border:1px solid #e3e3dc; border-top:2px solid #12b76a; border-radius:8px; background:#ffffff; padding:12px 14px;">
      <p style="font-size:11px; font-weight:700; color:#565653; letter-spacing:0.08em; margin:0 0 4px 0;">E-02</p>
      <p style="font-size:13px; font-weight:600; color:#141413; margin:0 0 4px 0; line-height:1.45;">验收单</p>
      <p style="font-size:12px; color:#4e4d49; margin:0 0 6px 0; line-height:1.5;">证明设备已交付并验收合格。</p>
      <span style="display:inline-block; padding:2px 8px; border-radius:4px; background:#ecfdf3; color:#027a48; font-size:11px; font-weight:700; letter-spacing:0.08em;">强</span>
    </div>

    <div style="border:1px solid #e3e3dc; border-top:2px solid #f79009; border-radius:8px; background:#ffffff; padding:12px 14px;">
      <p style="font-size:11px; font-weight:700; color:#565653; letter-spacing:0.08em; margin:0 0 4px 0;">E-03</p>
      <p style="font-size:13px; font-weight:600; color:#141413; margin:0 0 4px 0; line-height:1.45;">对账单</p>
      <p style="font-size:12px; color:#4e4d49; margin:0 0 6px 0; line-height:1.5;">证明欠款金额；无对方签章，需补强。</p>
      <span style="display:inline-block; padding:2px 8px; border-radius:4px; background:#fffaeb; color:#b54708; font-size:11px; font-weight:700; letter-spacing:0.08em;">中</span>
    </div>

    <div style="border:1px solid #141413; border-top:2px solid #141413; border-radius:8px; background:#f7f7f2; padding:12px 14px;">
      <p style="font-size:11px; font-weight:700; color:#565653; letter-spacing:0.08em; margin:0 0 4px 0;">结论</p>
      <p style="font-size:13px; font-weight:600; color:#141413; margin:0 0 4px 0; line-height:1.45;">债权成立且已到期</p>
      <p style="font-size:12px; color:#4e4d49; margin:0; line-height:1.5;">合同 + 交付 + 欠款三段闭合，金额待对账签章确认。</p>
    </div>

  </div>
  <p style="font-size:11px; color:#565653; margin:8px 0 0 0;">链条：E-01 → E-02 → E-03 → 结论；缺口：E-03 缺对方签章。</p>
</div>
```

---

## 三、填充字段表

| 位置 | 字段 | 规则 |
|---|---|---|
| 编号 | `E-01`…`结论` | 编号与证据清单一致，不重排、不跳号 |
| 卡片标题 | 证据名称 | ≤ 10 字 |
| 卡片描述 | 证明对象 | 一句话说明证明什么，≤ 30 字 |
| 强度标签 | 强 / 中 / 弱 | 三档，配顶边色；判据见 `rules/evidence-strength-framework.md` |
| 链条说明 | 链条 + 缺口 | 写清缺哪一环、缺什么形式要件 |
| 列数 | 3-5 | 证据 > 5 个时按证明目的分组，或改 C16 |

---

## 四、变体

### 4.1 断链（缺口节点）

```html
<div style="border:1px dashed #d92d20; border-radius:8px; background:#fef3f2; padding:12px 14px;">
  <p style="font-size:11px; font-weight:700; color:#b42318; letter-spacing:0.08em; margin:0 0 4px 0;">E-04 缺口</p>
  <p style="font-size:13px; font-weight:600; color:#141413; margin:0 0 4px 0; line-height:1.45;">付款催告无送达凭证</p>
  <p style="font-size:12px; color:#4e4d49; margin:0; line-height:1.5;">仅有催款函底稿，缺快递签收记录。</p>
</div>
```

### 4.2 弱证据

顶边改 `#d92d20`，标签用 `#fef3f2` 底 `#b42318` 字，文字写「弱」。

---

## 五、交付自检

| # | 检查项 |
|---|---|
| 1 | 编号含 `E-01`、`E-02`，末位卡片为 `结论` |
| 2 | 容器 `display:grid` + `grid-template-columns:repeat`，卡片 8px 圆角 |
| 3 | 强度顶边 2px 与文字标签同时存在（强/中/弱） |
| 4 | 结论卡为墨色边框 + `n-50` 底，与其他证据卡可区分 |
| 5 | 链条说明行写明缺口；不写「应补交」等行动指令 |
| 6 | 无 `<div class="mermaid">`、无外链资源 |
