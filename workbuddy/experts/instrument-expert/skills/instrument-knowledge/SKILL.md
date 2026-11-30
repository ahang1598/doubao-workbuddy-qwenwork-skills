---
name: instrument-knowledge
description: Brand and product-line knowledge base for scientific & industrial instruments. Loaded by the instrument-expert agent when doing model selection, brand comparison, and domestic-vs-import substitution evaluation.
---

# 仪器品牌与比对知识库

当用户要做**仪器选型、品牌/型号对比、国产替代评估**时，先查 `references/` 下的资料，再结合用户的具体需求给建议。本知识库服务于"仪器比对"这一核心能力。

## 使用原则（铁律）
- 资料是**品牌定位与品类框架**层面的，不是实时型号/价格库；具体型号、规格、当年新品、报价、货期，必须标注"需核实"并给出核实方向（官网 / 手册 / 代理商）。
- 进口 vs 国产对比严格按 `domestic-alternatives.md` 的维度走，结论必须带前提条件，不绝对化。
- 比对流程按 `comparison-method.md` 的决策清单执行，推荐必须说明依据。
- 不编造型号参数；记不清就直说"这个我需要核实一下"。

## 资料索引
- `brand-landscape.md`：9 个主流进口/外资品牌的定位、强项品类与主推产品线方向。
- `domestic-alternatives.md`：各品类的国产替代品牌与差异维度（性能/稳定性/服务/成本/国产化要求）。
- `comparison-method.md`：仪器比对的通用方法论与决策清单。
