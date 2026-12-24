# Richee 组件模板库（templates/components）

> **定位**：轨1/轨2 HTML 图表组件的本地唯一事实源。v2.5.0 之前这些组件引用的是外部设计系统路径，该路径在本专家包内不存在，现已全部改指本目录。
> **色板**：全部取自 `../../../civil-litigation/references/html-output-style-spec.md` §2.1 壳层色板 + §2.2 语义色；与 Mermaid 图表共用同一套令牌。
> **铁律**：纯内联样式；不使用 `<div class="mermaid">`、不使用 `.mermaid-wrap`；组件片段直接嵌入 CHART_BLOCKS 的区块 div。

---

## 一、组件清单与路由

| 图表类型 | 组件 | 文件 | 触发条件 |
|---|---|---|---|
| timeline | C09 时间轴 | `c09-timeline.md` | 轨1 强制 |
| flow | C13 流程图 | `c13-flow-chart.md` | 轨1 强制 |
| matrix | C12 风险矩阵 | `c12-risk-matrix.md` | 轨1 强制 |
| data_table | C01 基础表格 | `c01-basic-table.md` | 轨1 强制 |
| relation | C17 主体关系图 | `c17-subject-relation.md` | 节点 ≤ 5 时优先；> 5 走 Mermaid `flowchart LR` |
| evidence | C15 证据链图 | `c15-evidence-chain.md` | 线性证明链时优先；分支 > 3 走 Mermaid `flowchart TB` |
| evidence | C16 事实-证据映射 | `c16-fact-evidence-map.md` | 多事实结构化对比时优先 |
| 兜底 | Mermaid | `chart-templates.md` 的 A-G 模板 | dispute 全量、relation > 5、evidence 分支 > 3 |

---

## 二、使用步骤

1. 按 `rules/chart-selection-rules.md` §2 选定图表类型，按上表取组件文件；
2. 复制组件文件的 HTML 片段，按「填充字段表」逐项替换 `{占位}` 文本；
3. 按 `references/output-spec.md` §7.2.2 的区块结构包裹（标题 + 说明 + 组件片段），**不加** `.mermaid-wrap`；
4. 过组件文件 §五 自检 与 `../../../civil-litigation/references/html-output-style-spec.md` §八 的 S1-S8。

---

## 三、区块包裹结构

```html
<div style="margin-bottom:20px;">
  <p style="font-size:15px; font-weight:600; color:#141413; margin:0 0 4px 0;">{图表标题（≤18字）}</p>
  <p style="font-size:12px; color:#565653; margin:0 0 10px 0;">{图表说明（1句）}</p>
  {组件 HTML 片段}
</div>
```

---

## 四、校验标记（CHK-18 按此判组件是否真正使用）

| 组件 | 必须出现的特征字符串 |
|---|---|
| C09 | `linear-gradient(180deg,#0b7f59,#e7f2ed)` |
| C13 | `grid-template-columns:repeat` |
| C12 | `display:grid` 且表头含 `证明难度` |
| C01 | `border-radius:12px` 且表头含 `background:#141413` |
| C17 | `border-radius:50%` |
| C15 | `E-01` 与 `结论` 卡片编号 |
| C16 | 表头「待证事实」「对应证据」「强度」 |

---

## 五、共同禁止项

1. 自创色值——只允许 §2.1 壳层色与 §2.2 语义色；
2. 元素级 CSS class 排版（`.card`、`.matrix` 等），只允许 `.screen-only` / `.print-only` / `.page-number`；
3. `<div class="mermaid">` 与 `.mermaid-wrap`；
4. 外链字体、外链图片、emoji 图标；
5. 只靠颜色表达风险/强度/状态，必须有文字标签。
