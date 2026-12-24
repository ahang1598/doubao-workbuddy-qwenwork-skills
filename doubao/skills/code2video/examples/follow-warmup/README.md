# follow-warmup：跟练片 · 体育热身（8 节 × 4×8 拍，3:07）

示例需求：体育与健康课的准备活动，热身徒手操 8 节、每节 4×8 拍，做成跟着做的动画。

## 看什么
- 骨骼人体（human3d）：每帧算手、脚、髋的目标，四肢 IK；镜面示范
- 每节准备 12 拍：报节名、讲要点、慢动作示范两遍 + 轨迹箭头；跟做 4×8 拍：报数、拍点、第几个八拍
- 按动作的面选机位：头肩推近、肩绕环斜侧面、后踢腿正侧面；转脚踝加特写小窗
- 换节时手先往外绕再到位

## 跑

```bash
node $C/tools/new.mjs $F --example follow-warmup --avatar 人物.glb
node $C/tools/make.mjs $F build
node $C/tools/make.mjs $F film
```

出片：{cost}。

{note}
