# story-bear：故事片 · 幼儿园科学启蒙（溶解，约 1 分钟）

示例需求：把幼儿园科学活动“小熊过河，糖不见了”做成故事短片，讲清糖为什么不见了（溶解）。

## 看什么
- 三个声音分角色：旁白、小熊、熊奶奶；嘴跟配音响度张合
- 起承转合：过河滑倒 → 糖不见了 → 舔舔小包是甜的 → 放大镜看溶解 → 问孩子
- 代码画的角色和场景（character2d 积木从这部抽出来）

## 跑

```bash
node $C/tools/new.mjs $F --example story-bear
node $C/tools/make.mjs $F build
node $C/tools/make.mjs $F film
```

出片：{cost}。

{note}
