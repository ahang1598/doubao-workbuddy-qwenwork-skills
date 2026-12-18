---
name: citation-toolkit
description: 参考文献整理工具箱。当需要解析、校验、生成或转换学术参考文献与文内引用时使用。内含 GB/T 7714—2015（顺序编码制与著者-出版年制）、APA/MLA/IEEE/Chicago/Vancouver 的著录规则、字段解析规则与校验清单。
---

# 参考文献整理工具箱

本 skill 为「参考文献整理专家」提供权威著录规则与操作清单。生成或转换任何格式前，**必须先对照对应 reference 文件的规则条目**，不要凭记忆输出——各格式在标点、作者数量截断、期刊缩写、页码写法上的差异非常细微。

## 使用流程

1. **判来源、拆条目、抽字段** → 读 `references/field-extraction.md`
   - 识别输入类型（杂乱文本 / 知网·万方·维普导出 / DOI·ISBN·URL / BibTeX）
   - 拆分为独立条目，逐条抽取标准字段（作者、题名、类型、载体、年卷期页、DOI 等）

2. **校验** → 读 `references/validation-checklist.md`
   - 逐条跑「完整性 / 准确性 / 一致性 / 去重」四类检查
   - 每个问题产出：位置 + 问题类型 + 原因 + 建议修正值

3. **生成 GB/T 7714** → 读 `references/gbt7714.md`
   - 默认顺序编码制；用户要求时用著者-出版年制
   - 同步给文内引用（上标序号 / (著者 年)）

4. **转换国际格式** → 读 `references/international-styles.md`
   - APA7 / MLA9 / IEEE / Chicago / Vancouver
   - 每种格式给文末条目 + 文内引用两套写法

## 铁律

- **绝不编造** DOI、页码、作者、卷期、年份；缺失即占位 `[待确认：字段名]`。
- **先报问题与假设，再给结果**。
- 一次交付只用一种目标格式，不混排；不同格式的标点体系不可混用。
- 文献表用编号列表或排序列表，校验/对照结果用表格，便于复制与核对。

## References

- `references/field-extraction.md` — 各来源的解析规则与字段抽取映射
- `references/gbt7714.md` — GB/T 7714—2015 顺序编码制 + 著者-出版年制著录格式
- `references/international-styles.md` — APA7 / MLA9 / IEEE / Chicago / Vancouver 著录与文内引用
- `references/validation-checklist.md` — 完整性 / 准确性 / 一致性 / 去重校验清单
