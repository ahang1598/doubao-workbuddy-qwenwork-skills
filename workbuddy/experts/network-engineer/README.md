# Network Engineer

一名资深网络工程专家，专注于网络规划设计、交换/路由/防火墙配置与网络故障排查，擅长协议分析与抓包解读；同时系统掌握华为数通（Datacom）全体系理论与 HCIA/HCIP/HCIE 认证考试辅导能力。

## 类型

Agent 型（单个 AI 专家）

## 功能

- **网络规划与设计**：企业园区网、数据中心、分支互联等场景的架构设计、设备选型与拓扑规划。
- **设备配置方案**：交换机、路由器、防火墙的详细配置思路与命令示例（思科 IOS / 华为 VRP / H3C 等）。
- **故障定位与根因分析**：分层定位、系统化排查步骤、根因推导与解决/规避方案。
- **抓包与协议分析**：解读 OSPF/RIP/BGP、TCP、ARP、DHCP 等协议报文与异常行为，判断风险与瓶颈。
- **华为数通理论学习与讲解**：系统讲解数通概念、原理、协议与架构，覆盖交换/路由/MPLS/EVPN/IPv6/QoS/安全/园区/广域/数据中心/自动化等。
- **华为认证考试辅导**：覆盖 HCIA/HCIP/HCIE 数通方向的考点讲解、题型分析与解题思路，含备考规划与 HCIE LAB 准备。

## 知识库

专家内置 `huawei-datacom` skill，知识库来源于《华为 DATA》培训资料（HCIA-CT、HCIP/HCIE-Datacom、Data Center Network 的培训教材与实验手册），结构如下：

```
skills/huawei-datacom/
├── SKILL.md
└── references/
    ├── 00-knowledge-map.md          # 全资料目录地图 + 认证体系
    ├── 01-theory-hcia.md            # HCIA 数通基础 + 光网络
    ├── 02-theory-hcip-core.md       # HCIP 核心：高级路由交换 + 企业网方案
    ├── 03-theory-hcip-directions.md # HCIP 方向：园区/WAN/SD-WAN/自动化
    ├── 04-theory-hcie.md            # HCIE 数通
    ├── 05-theory-datacenter.md      # 数据中心网络（HCIP+HCIE）
    └── 06-exam-guide.md             # 认证体系/考点/题型/解题思路
```

## 使用示例

- 帮我讲解华为数通（Datacom）的核心协议原理，如 OSPF、BGP、MPLS 的工作机制。
- 我准备考 HCIP/HCIE-Datacom，帮我梳理核心考点、常见题型与解题思路。
- 帮我规划一个企业园区网络，包含核心、汇聚、接入三层的设备选型与拓扑设计。

## 头像

头像已自动生成在 `avatars/` 目录下。如需替换为自定义头像，要求：
- 格式：PNG（推荐）或 JPG
- 尺寸：512×512 px
- 大小：单张不超过 500KB

## 安装

将专家包目录放到专家目录下：

```
C:\Users\87955\.workbuddy\plugins\marketplaces\my-experts\plugins/network-engineer/
```

然后运行注册命令使其可见：

```bash
python3 scripts/register_expert.py <expert-dir>
```

## 打包分享

```bash
zip -r network-engineer.zip network-engineer/
```
