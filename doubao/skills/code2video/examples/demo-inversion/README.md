# demo-inversion：示范片 · 对比实验（高中地理，约 22 秒）

示例需求：逆温对比实验：一杯模拟正常大气（下热上冷，墨水翻滚），一杯模拟逆温（下冷上热，墨水悬浮不扩散）。

## 看什么
- 二维流体模拟（Boussinesq 近似）：温度浮力扣掉每一行的平均（只给对流不给整体漂移）
- 原题“杯底放冰块”冰会浮起来，改成杯底一层冰水；A 杯写清从杯底加热
- 先在 Node 里逐帧算好存成 PNG（simbake.mjs），页面只贴图；数值耗散让墨水变淡时按质量补色

## 跑

```bash
node $C/tools/new.mjs $F --example demo-inversion
node $C/tools/make.mjs $F build
node $C/tools/make.mjs $F film
```

出片：{cost}。

{note}
