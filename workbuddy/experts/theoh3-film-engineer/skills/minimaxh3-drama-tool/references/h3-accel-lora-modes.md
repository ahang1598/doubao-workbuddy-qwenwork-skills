# 加速 LoRA 的模式配对（2026-10-23 补，教训来源：本机机甲批次）

## 为什么单开一篇

H3 的加速 LoRA **按输入模式分开训练**，文件名里的前缀就是模式标记：

| 前缀 | 对应模式 | 说明 |
|---|---|---|
| `fl2v` / `fl2va` | FL2VA（首末帧） | 绝大多数社区 turbo 都是这个 |
| `ref2v` / `ref2va` | **Ref2VA（多参考图）** | 少，但有专用的 |
| `t2v` / `t2va` | T2VA（纯文生） | FastH3 系列基本只做这个 |

**错配不会报错。** 加载成功、能出片、只是"参考图服从度 / 机位服从度"这类软指标被削弱，
属于最难发现的一类错误——和"参考图里带刃导致画出长刀"是同一类：装配项错了，代码不吭声。

本机踩坑实例（2026-10-22 机甲 16 镜批次）：
`h3_render.py` 的 `'8step'` 指向 `minimax_h3_fl2v_turbo_8step_v1.0_comfyui_bf16.safetensors`，
跑的是 Ref2VA 模式 —— 16 镜全批量用了 FL2VA 的蒸馏适配器，跑完才发现。

## 配对表（Ref2VA 用户的可用项）

| 家族 | 适配模式 | 文件 | 步数 | 备注 |
|---|---|---|---|---|
| Turbo（lightx2v / ModelTC） | FL2VA | `minimax_h3_fl2v_turbo_8step_v1.0_comfyui_bf16` | 8 | **不要直接用于 Ref2VA** |
| **PDD（alibaba-pai）** | **Ref2VA** | **`MiniMax-H3-Ref2VA-Acc-8Step.safetensors`** | 8 | 首选；backbone + 32 输出头，旧加载器会静默丢权重 |
| PDD（alibaba-pai） | FL2VA | `MiniMax-H3-FL2VA-Acc-8Step.safetensors` | 8 | |
| FastH3 | T2VA 仅 | `FastH3-4-step-Preview-v1-VSA-DataFree` | 4/8 | 官方索引明确说**别指望它能跑 Ref2VA** |

来源：`alibaba-pai/MiniMax-H3-Acc-LoRAs`（NVIDIA PDD，arXiv 2607.26004）、
`lightx2v/Minimax-h3-Turbo`、`FastVideo/FastVideo-FastH3-*`。

## 四条硬规则

1. **四个加速家族是互斥的，不是叠加的**（Turbo / PDD / FastH3 / VDN），一次只上一个。
2. **4 步会让音轨和快速运动一起退化**，6–8 步两头都稳。要音轨就老老实实 8 步。
3. **PDD 的 LoRA 不是一个平面适配器**：backbone + 32 个输出头，用只吃单组权重的加载器
   会静默丢掉大半个模型 → 必须用支持 LoRA-bank 的 ComfyUI，或用社区重打包版
   （`aptech0081/MiniMax-H3-Acc-LoRAs-ComfyUI` / `t8star/Minimax-H3-Super-Acceleration-Comfy`）。
4. **换 LoRA 必须同 seed A/B**，比的是"机位服从度、参考图外观一致性、细节锐度"，
   不是"能不能出片"——错配也能出片。

## 自检方法

```bash
# 1. 打印实际加载的 LoRA
grep -n "'8step'\|lora_name" h3_render.py
# 2. 看文件名里的模式前缀是否与 --mode 一致
#    --mode r2v  -> 必须 ref2v/ref2va
#    --mode i2v (~ FL2VA 首帧) -> fl2v
# 3. 同 seed 各渲 1 镜，对比机位是否按 prompt 走
```

## 与本机现有链路的差异（待 A/B）

| 项 | 现状 | 建议 |
|---|---|---|
| `'8step'` | `fl2v_turbo_8step_v1.0` | 换 `MiniMax-H3-Ref2VA-Acc-8Step`，s02 同 seed 对比 |
| `'ref_patch'` | `minimax_h3_ref_lora_rank_256_bf16` | 社区 Ref Patch，弥补 Ref2VA 相对 FL2VA 的质量折扣，可保留 |
