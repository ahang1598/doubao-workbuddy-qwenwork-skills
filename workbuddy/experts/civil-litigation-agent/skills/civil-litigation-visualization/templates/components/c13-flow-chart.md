# C13 流程图组件（flow）

> **用途**：flow 图表类型的 HTML 输出（轨1，强制）。
> **色板**：壳层 `white/n-100/n-300/n-700/ink` + 语义 `semantic-warning`（判断节点）/`semantic-danger`（异常节点）。SSOT：`../../../civil-litigation/references/html-output-style-spec.md` §2.1/§2.2。
> **铁律**：纯内联样式；节点用 grid 卡片，连线用箭头字符说明，不画 SVG 曲线；不使用 `.mermaid-wrap`。

---

## 一、使用方式

1. 复制 §二 片段，按步骤数改 `grid-template-columns:repeat(N,1fr)`（N=步骤数，建议 3-5 列，超过 5 列拆两行）；
2. 判断节点用 §四.1 琥珀变体，异常/阻断节点用 §四.2 红色变体；
3. 分支在图下方用「流向」说明行交代，不在卡片内画箭头。

---

## 二、HTML 片段（4 步骤样例）

```html
<div>
  <div style="display:grid; grid-template-columns:repeat(4,1fr); gap:12px; align-items:stretch;">
    <div style="border:1px solid rgb(41 41 41 / 0.1); border-radius:8px; background:#ffffff; padding:12px 14px;">
      <p style="font-size:11px; font-weight:700; color:#898985; letter-spacing:0.08em; margin:0 0 4px 0;">步骤 1</p>
      <p style="font-size:13px; font-weight:600; color:#141413; margin:0 0 4px 0; line-height:1.45;">立案申请</p>
      <p style="font-size:12px; color:#4e4d49; margin:0; line-height:1.5;">向有管辖权法院提交起诉状与证据副本。</p>
    </div>
    <div style="border:1px solid rgb(41 41 41 / 0.1); border-radius:8px; background:#ffffff; padding:12px 14px;">
      <p style="font-size:11px; font-weight:700; color:#898985; letter-spacing:0.08em; margin:0 0 4px 0;">步骤 2</p>
      <p style="font-size:13px; font-weight:600; color:#141413; margin:0 0 4px 0; line-height:1.45;">审查受理</p>
      <p style="font-size:12px; color:#4e4d49; margin:0; line-height:1.5;">法院审查材料，7 日内决定是否立案。</p>
    </div>
    <div style="border:1px solid rgb(41 41 41 / 0.1); border-radius:8px; background:#ffffff; padding:12px 14px;">
      <p style="font-size:11px; font-weight:700; color:#898985; letter-spacing:0.08em; margin:0 0 4px 0;">步骤 3</p>
      <p style="font-size:13px; font-weight:600; color:#141413; margin:0 0 4px 0; line-height:1.45;">送达与答辩</p>
      <p style="font-size:12px; color:#4e4d49; margin:0; line-height:1.5;">向被告送达起诉状副本，被告 15 日内答辩。</p>
    </div>
    <div style="border:1px solid rgb(41 41 41 / 0.1); border-radius:8px; background:#ffffff; padding:12px 14px;">
      <p style="font-size:11px; font-weight:700; color:#898985; letter-spacing:0.08em; margin:0 0 4px 0;">步骤 4</p>
      <p style="font-size:13px; font-weight:600; color:#141413; margin:0 0 4px 0; line-height:1.45;">开庭审理</p>
      <p style="font-size:12px; color:#4e4d49; margin:0; line-height:1.5;">按传票时间开庭，庭前完成证据交换。</p>
    </div>
  </div>
  <p style="font-size:11px; color:#565653; margin:8px 0 0 0;">流向：步骤 1 → 步骤 2 → 步骤 3 → 步骤 4</p>
</div>
```

---

## 三、填充字段表

| 位置 | 字段 | 规则 |
|---|---|---|
| 角标 | `步骤 N` | 顺序号，不跳号 |
| 节点标题 | `{动作短语}` | ≤ 12 字，动宾结构 |
| 节点描述 | `{说明}` | ≤ 40 字，只写程序事实与法定/约定期限，不确定的期限标「待核验」 |
| 列数 N | 3-5 | 超过 5 个步骤拆两行，每行独立 grid |
| 流向行 | `步骤 1 → 步骤 2 → …` | 有分支时写「分支：步骤 2 不通过 → 补正」 |

---

## 四、变体

### 4.1 判断节点（琥珀）

```html
<div style="border:1px solid #f79009; border-radius:8px; background:#fffaeb; padding:12px 14px;">
  <p style="font-size:11px; font-weight:700; color:#b54708; letter-spacing:0.08em; margin:0 0 4px 0;">判断</p>
  <p style="font-size:13px; font-weight:600; color:#141413; margin:0 0 4px 0; line-height:1.45;">是否符合立案条件</p>
  <p style="font-size:12px; color:#4e4d49; margin:0; line-height:1.5;">材料齐备且属受诉法院管辖。</p>
</div>
```

### 4.2 异常/阻断节点（红色）

```html
<div style="border:1px solid #d92d20; border-radius:8px; background:#fef3f2; padding:12px 14px;">
  <p style="font-size:11px; font-weight:700; color:#b42318; letter-spacing:0.08em; margin:0 0 4px 0;">补正</p>
  <p style="font-size:13px; font-weight:600; color:#141413; margin:0 0 4px 0; line-height:1.45;">材料不齐退回补正</p>
  <p style="font-size:12px; color:#4e4d49; margin:0; line-height:1.5;">按法院补正通知补齐后重新提交。</p>
</div>
```

---

## 五、交付自检

| # | 检查项 |
|---|---|
| 1 | 卡片容器含 `display:grid` 与 `grid-template-columns:repeat` |
| 2 | 每张卡片 `border-radius:8px`、白底、1px `stroke-neutral` 描边 |
| 3 | 角标 11px/700、标题 13px/600、描述 12px |
| 4 | 判断/异常节点带颜色底 + 文字角标（判断/补正），不只靠颜色 |
| 5 | 流速说明行存在，分支写清去向 |
| 6 | 无 `.mermaid-wrap`、无 SVG 连线、无外链资源 |
