# H3短剧漫剧AI制片专家（theoh3-film-engineer）

在本机 ComfyUI 上用 MiniMax H3（W6A8 量化）批量产出 AI 短剧与漫剧成片，
并逐片验收交付。

## 类型

Agent 型（单个 AI 专家）· 行业分类 `06-ContentCreative` 内容创作

## 功能

- **提示词结构与模式路由** — T2VA / I2VA / L2VA / FL2VA 四模式边界、
  五段式骨架、官方 49 条合辑范式
- **显存安全线与自动分段** — snap17 帧数对齐、画幅 32 倍数约束、preflight 预检
- **资产一致性闭环** — 角色 LoRA 锁身份 + img2img `denoise=0.85` 锁构图 +
  原生正负提示词 + **Qwen-Image-Edit 通路**（当前最高优先级缺口）
- **成片审计与交付** — 六维程序化审计 + 语义抽帧复检 + 重复性核查三层证据
- **单件重跑与 P1 修复** — 留档 → 精确替换 → 回读校验 → `--force` → 抽帧复检

## 使用示例

- 帮我把这一章小说做成 H3 批量出片方案，先出显存安全线和分镜表。
- 审计这批成片，告诉我哪些不能交付。
- 让这个角色在各镜头之间保持一致，并明确告诉我需要接线什么。

## 挂载技能

`minimaxh3-drama-tool`（已随包附带在 `skills/`）——批量出片工程化、规格约束、
显存安全线、审计交付、Qwen2.1 一致性链路、导演台前端踩坑。

`h3-env-setup`（已随包附带在 `skills/`）——**装机与接通，先读机器再配环境**。
不提供固定配置门槛：探测本机（显卡/显存/内存/磁盘/Python/ComfyUI/驱动）→
按档位（S/M/L/XL/XXL）给方案 → 去 H3 社区查**当前**可用的模型/自定义节点/依赖/库 →
装配 → 实跑验证（HTTP 200 / 节点可见 / 权重可见 / 最小工作流 / 峰值显存）→ 出环境卡。

内置两个只读脚本：

```bash
python skills/h3-env-setup/scripts/probe_env.py                     # 本机探测
python skills/h3-env-setup/scripts/check_deps.py --comfy "<ComfyUI 根目录>"   # 依赖体检
```

**什么时候它会先走这一步**：新机器首次跑 H3、换机重装、OOM / 采样器崩 /
节点 `IMPORT FAILED` / 模型下拉选不到权重、要给别人的机器出方案时。

## 头像

头像在 `avatars/expert.png`（512×512，324KB）。如需替换：
- 格式：PNG（推荐）或 JPG
- 尺寸：512×512 px
- 大小：单张不超过 500KB

## 安装位置

本专家已生成并注册到：

```
.workbuddy/plugins/marketplaces/my-experts/plugins/theoh3-film-engineer/
```

在 WorkBuddy「专家中心 → 我的专家」中可见。

## 打包分享

使用 WorkBuddy 专家打包工具（pack-guard）校验后打 zip 上传即可。
