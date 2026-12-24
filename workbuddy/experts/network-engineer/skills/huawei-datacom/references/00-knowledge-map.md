# 华为数通知库全景地图（Knowledge Map）

> 本文件是知识库的总索引。全部内容源自《华为 DATA》文件夹 20 份 PDF（培训教材 + 实验手册）。

## 一、认证体系总览

华为 Datacom（数通）认证分三级：

| 等级 | 认证 | 定位 | 主要知识域 |
|------|------|------|-----------|
| HCIA | HCIA-Datacom（本库为 HCIA-CT 综合） | 入门/工程师 | 数通基础、交换、路由、WLAN、网络安全、网络管理、光网络 |
| HCIP | HCIP-Datacom 各方向 | 高级工程师 | 高级路由交换、园区、广域、SD-WAN、自动化、数据中心、解决方案设计 |
| HCIE | HCIE-Datacom | 专家 | 高级路由交换、MPLS/EVPN、园区/广域/自动化（含网络割接与排障） |

配套方向认证：**HCIE/HCIP-Data Center Network**（数据中心网络，独立方向）。

## 二、源资料目录地图

### A. HCIA 级

**《HCIA-CT V1.0 培训教材》**（1023 页，数通 + 传输 + 无线综合）

| 模块 | 章节 |
|------|------|
| 01 解决方案概述 | 通信网络技术解决方案概述 |
| 02 数通基础 | 数通网络概述、以太网交换基础、IP地址及ICMP、路由基础、WLAN技术基础、网络管理及可靠性、网络安全技术、数通网络解决方案概述 |
| 03 光网络 | 光纤通信基础、光网络概述、光传送技术基础、光接入技术基础、光网络产品及典型方案 |
| 04 企业无线 | 企业无线产品与解决方案 |

### B. HCIP 级（Datacom）

| 源教材 | 页数 | 方向 |
|--------|------|------|
| HCIP-Datacom-Advanced Routing & Switching Technology V1.0 | 712 | 核心：IGP/BGP高级、IPv6、VLAN高级、安全、MPLS/LDP/VPN、运维排障割接 |
| HCIP-Datacom Solution Architect V1.0 | 1446 | 解决方案架构师：交换/路由/WLAN/数据中心/广域承载/VPN/流量优化/可靠性/安全 + 各网络设计 |
| HCIP-Datacom-Campus Network Planning and Deployment V1.5 | 859 | 园区：准入控制、业务随行、VXLAN园区、云园区、大中小园区设计部署、CampusInsight |
| HCIP-Datacom-Enterprise Network Solution Design V1.0 | 866 | 企业网方案设计：园区/广域互联/数据中心/广域承载设计 |
| HCIP-Datacom-WAN Planning and Deployment V1.0 | 697 | 广域承载：SR/SRv6、MPLS TE、云广域（CloudWAN） |
| HCIP-Datacom-SD-WAN Planning and Deployment V1.0 | 756 | SD-WAN：GRE/IPsec/EVPN/QoS/HA、SD-WAN方案 |
| HCIP-Datacom-Network Automation Developer V1.0 | 616 | 自动化：Python/Git/SSH/SNMP/NETCONF YANG/Telemetry/OPS/RESTful/NCE开放API |

### C. HCIE 级

**《HCIE-Datacom V1.0 培训教材》**（2815 页）五大模块：

| 模块 | 章节（编号） |
|------|------|
| 高级路由交换技术 | 01 IGP高级特性、02 BGP高级特性、03 网络安全、04 MPLS原理、05 MPLS LDP、06 MPLS VPN、07 MPLS VPN部署、08 MPLS L3VPN跨域、09 EVPN、10 IPv6路由、11 IPv6过渡、12 QoS、13 网络运维、14 网络故障排除、15 网络割接 |
| 园区网络规划与部署 | 16 企业网络全景、17 园区网络综述、18 VXLAN与园区虚拟化、19 网络准入控制、20 业务随行、21 大中型虚拟化园区设计、22 虚拟化园区部署、23 中小型云管理园区设计、24 园区智能运维 |
| 广域互联网络规划与部署 | 25 广域互联概述、26 广域互联关键技术、27 SD-WAN方案与设计 |
| 广域承载网络规划与部署 | 28 广域IP承载概述、29 广域承载架构与典型技术、30 Segment Routing、31 SRv6、32 广域承载网络设计、33 IPv6+关键技术与演进 |
| 网络自动化 | 34 网络编程自动化概述、35 SSH、36 NETCONF YANG、37 Telemetry、38 OPS、39 RESTful、40 iMaster NCE-Campus开放API、41 NCE业务开放可编程 |

### D. 数据中心网络（独立方向）

| 源教材 | 页数 | 等级 |
|--------|------|------|
| HCIP-Data Center Network V1.0 培训材料 | 590 | 数据中心技术、虚拟化、VXLAN、M-LAG、CloudFabric、规划设计、部署、智能运维 |
| HCIE-Data Center Network V1.0 培训教材 | 1485 | 22 章：数据中心技术、CloudFabric、VXLAN、微分段/业务链、虚拟化、OpenStack、容器K8s、高性能计算、存储、智能无损、云网一体化、多云多DC、超算、安全、规划设计、IPv6演进、智能运维、自动化运维 |

### E. 实验手册（配套动手实验）

- HCIE-Datacom 实验指导手册（VRP / YunShan OS 双版本）：IPv4路由、MPLS VPN、EVPN 等实验 + 思考题
- HCIE/HCIP-Data Center Network 实验手册
- HCIP 各方向实验手册（高级路由交换、园区、WAN、SD-WAN、自动化）

## 三、知识域 → 文件索引

| 知识域 | 主要理论文件 |
|--------|-------------|
| 数通基础、交换、路由、WLAN、安全、光网络 | `01-theory-hcia.md` |
| 高级路由交换、MPLS/VPN、企业网方案设计 | `02-theory-hcip-core.md` |
| 园区、广域、SD-WAN、自动化 | `03-theory-hcip-directions.md` |
| HCIE 高级（IGP/BGP/MPLS/EVPN/IPv6/QoS/园区/广域/自动化/割接排障） | `04-theory-hcie.md` |
| 数据中心网络（VXLAN/CloudFabric/M-LAG/智能无损等） | `05-theory-datacenter.md` |
| 认证体系、考试形式、考点、题型、解题思路 | `06-exam-guide.md` |
