# C17 主体关系图组件（relation，节点 ≤ 5）

> **用途**：relation 图表类型的 HTML 输出（轨2 优先，节点 ≤ 5 时强制用本组件；节点 > 5 走 Mermaid `flowchart LR`）。
> **色板**：壳层 `ink/muted/n-100/n-300/n-700` + 语义 `semantic-danger`（争议主体）。SSOT：`../../../civil-litigation/references/html-output-style-spec.md` §2.1/§2.2。
> **铁律**：主体用圆形节点（`border-radius:50%`），右侧固定「审查面板」列关系与证据；不用 SVG 连线，关系靠文字标签表达。

---

## 一、使用方式

1. 复制 §二 片段，主体按「委托人 → 对方 → 第三方」顺序横向排列；
2. 圆形节点三档：委托人 `ink` 实心、对方 `muted` 实心、第三方 `n-100` 浅底墨字；
3. 关系标签写合同/交易关系的性质（≤ 6 字），不写推断；
4. 审查面板逐主体列「角色 / 关键证据」，不超过 5 条。

---

## 二、HTML 片段（3 主体样例）

```html
<div style="display:flex; gap:12px; align-items:stretch; flex-wrap:wrap;">
  <div style="flex:1 1 480px; min-width:300px; border:1px solid rgb(41 41 41 / 0.1); border-radius:8px; background:#ffffff; padding:18px 16px;">
    <div style="display:flex; align-items:flex-start; justify-content:center; gap:10px; flex-wrap:wrap;">

      <div style="text-align:center; flex:0 0 auto;">
        <div style="width:76px; height:76px; border-radius:50%; background:#141413; color:#ffffff; display:flex; align-items:center; justify-content:center; font-size:13px; font-weight:600; margin:0 auto 6px auto;">甲公司</div>
        <p style="font-size:11px; color:#565653; margin:0;">委托人</p>
      </div>

      <div style="flex:1 1 60px; text-align:center; padding-top:26px;">
        <p style="font-size:11px; color:#565653; margin:0 0 2px 0; white-space:nowrap;">买卖合同</p>
        <span style="display:block; height:1px; background:#d0d0c9;"></span>
      </div>

      <div style="text-align:center; flex:0 0 auto;">
        <div style="width:76px; height:76px; border-radius:50%; background:#4e4d49; color:#ffffff; display:flex; align-items:center; justify-content:center; font-size:13px; font-weight:600; margin:0 auto 6px auto;">乙公司</div>
        <p style="font-size:11px; color:#565653; margin:0;">对方当事人</p>
      </div>

      <div style="flex:1 1 60px; text-align:center; padding-top:26px;">
        <p style="font-size:11px; color:#565653; margin:0 0 2px 0; white-space:nowrap;">货物运输</p>
        <span style="display:block; height:1px; background:#d0d0c9;"></span>
      </div>

      <div style="text-align:center; flex:0 0 auto;">
        <div style="width:76px; height:76px; border-radius:50%; background:#efefe8; color:#141413; border:1px solid #d0d0c9; display:flex; align-items:center; justify-content:center; font-size:13px; font-weight:600; margin:0 auto 6px auto;">丙物流</div>
        <p style="font-size:11px; color:#565653; margin:0;">第三方</p>
      </div>

    </div>
  </div>

  <div style="flex:0 0 220px; min-width:200px; border:1px solid #e3e3dc; border-radius:8px; background:#f7f7f2; padding:14px 16px;">
    <p style="font-size:11px; font-weight:700; color:#565653; letter-spacing:0.08em; margin:0 0 8px 0;">审查面板</p>
    <p style="font-size:12px; color:#141413; margin:0 0 6px 0; line-height:1.5;"><strong style="font-weight:600;">甲公司</strong>：委托人，设备买受人；证据 E-01 合同。</p>
    <p style="font-size:12px; color:#141413; margin:0 0 6px 0; line-height:1.5;"><strong style="font-weight:600;">乙公司</strong>：出卖人，货款争议相对方；证据 E-03 对账单。</p>
    <p style="font-size:12px; color:#141413; margin:0; line-height:1.5;"><strong style="font-weight:600;">丙物流</strong>：承运人，非合同相对方；证据 E-06 运单。</p>
  </div>
</div>
```

---

## 三、填充字段表

| 位置 | 字段 | 规则 |
|---|---|---|
| 圆形节点 | `{主体简称}` | ≤ 4 字，超出用「甲实业」等简称，全称进审查面板 |
| 节点下方 | 角色 | 委托人 / 对方当事人 / 第三方 / 关联方 |
| 关系标签 | `{关系性质}` | ≤ 6 字，如「买卖合同」「股权控制」「资金往来」 |
| 审查面板 | 每主体一句 | 角色 + 关键证据编号；无证据写「暂无」 |
| 主体数量 | 2-5 | 超过 5 个改走 Mermaid `flowchart LR` |

---

## 四、变体

### 4.1 争议主体（红色圈）

```html
<div style="width:76px; height:76px; border-radius:50%; background:#fef3f2; color:#b42318; border:2px solid #d92d20; display:flex; align-items:center; justify-content:center; font-size:13px; font-weight:600; margin:0 auto 6px auto;">乙公司</div>
```

### 4.2 争议关系（虚线 + 文字标注）

```html
<div style="flex:1 1 60px; text-align:center; padding-top:26px;">
  <p style="font-size:11px; color:#b42318; margin:0 0 2px 0; white-space:nowrap;">质量争议</p>
  <span style="display:block; height:0; border-top:1px dashed #d92d20;"></span>
</div>
```

### 4.3 单主体旁注

主体只有一个且需列合同详情时，圆形节点放左、审查面板改为「合同详情」清单，逐条列日期/金额/条款。

---

## 五、交付自检

| # | 检查项 |
|---|---|
| 1 | 节点为 `border-radius:50%`，尺寸 76px，白字 13px/600 |
| 2 | 三档节点色：`ink` / `muted` / `n-100` + `n-300` 描边 |
| 3 | 关系标签 11px `n-700`，线条 1px `n-300`；争议关系虚线 `#d92d20` + 文字 |
| 4 | 审查面板底色 `n-50`、1px `n-200` 描边、8px 圆角 |
| 5 | 主体 ≤ 5 个；超过走 Mermaid，不强行压缩圆形 |
| 6 | 无 `<div class="mermaid">`、无外链资源 |
