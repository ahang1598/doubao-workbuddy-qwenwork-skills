# demo-balloon：示范片 · 实验（高中化学，约 22 秒）

示例需求：碳酸钠和碳酸氢钠分别与稀盐酸反应，比较气球膨胀的快慢。

## 看什么
- three.js 透光玻璃锥形瓶、液面、气球，气球大小按化学计量算出的气体体积反推
- 碳酸钠先生成碳酸氢钠（不放气），起步慢——反应机理决定动画快慢
- 两瓶并排、同时开始、计时器，标“模拟动画”

## 跑

```bash
node $C/tools/new.mjs $F --example demo-balloon
node $C/tools/make.mjs $F build
node $C/tools/make.mjs $F film
```

出片：{cost}。

{note}
