# HCIE 数通理论（高级路由交换 + 园区 + 广域 + 自动化）

> 来源：《HCIE-Datacom V1.0 培训教材》（2815 页）。定位专家，侧重「原理深度 + 场景设计 + 排障割接」。

## 一、高级路由交换技术

### 1. IGP 高级特性（OSPF/IS-IS）
- **快速收敛**：PRC、智能定时器、OSPF IP FRR、BFD 联动。
- **等价路由**（ECMP）、发布缺省路由、多进程。
- **GR/NSR**：平滑重启 / 不间断路由原理。
- **转发地址（FA）**：Type5/Type7 LSA 中 FA 的用途与取值（FA 不一定为 0.0.0.0）。
- **IS-IS LSP 分片扩展**：虚拟系统（Mode-1/Mode-2）；Mode-2 下虚拟系统不参与 SPF 计算。

### 2. BGP 高级特性
- AS_Path/Community Filter + 正则；ORF、对等体组、RR、4 字节 AS、GTSM 安全。

### 3. 网络安全技术
- 端口隔离、端口安全、MAC 漂移检测、风暴控制、DHCP Snooping、IPSG、防火墙双机热备、虚拟系统（默认隔离）。

### 4. MPLS / LDP / VPN
- MPLS 头部（32bit）、标签栈、静态 LSP（标签 16-1023）。
- LDP 机制与三种模式（默认 DU+Ordered+Liberal）。
- MPLS VPN：模型、RD/RT、VPNv4 路由传递、双层标签转发、Intranet/Hub&Spoke 组网、OSPF 扩展（产生 Type3/5/7 LSA）。

### 5. MPLS L3VPN 跨域
- **Option A**（背靠背 VRF）：ASBR 保存用户路由（VRF 对接）。
- **Option B**（单跳 MP-EBGP）：ASBR 不保存用户路由，直接交换 VPNv4 路由。
- **Option C**（多跳 MP-EBGP）：PE 间直连交换，用三层标签（Option C 方式二）。
- 三种方案原理、配置、适用场景。

### 6. EVPN
- 发展历史、解决 VPLS 问题（控制平面与数据平面分离、抑制泛洪、多活）。
- 常见路由类型：
  - Type1（Ethernet Auto-Discovery，快速收敛）
  - Type2（MAC/IP 路由，携带转发标签，可传 ARP）
  - Type3（Inclusive Multicast，广播域成员发现）
  - Type4（Ethernet Segment）
  - Type5（IP Prefix）
- 跨域 EVPN、典型应用场景。

### 7. IPv6 路由与过渡
- IPv6 静态路由、OSPFv3（Link-LSA、Router-LSA 不含地址）、IS-IS IPv6 扩展（独立 SPF）、BGP4+。
- 过渡技术：双栈、GRE 隧道、6PE/6VPE（在 IPv4 广域承载 IPv6）、NAT64。

### 8. QoS
- 产生背景、类型、服务模型：Best-Effort、Integrated Service（IntServ）、Differentiated Service（DiffServ）。
- 差分服务模型：分类与标记（DSCP/802.1P/EXP/IP-Precedence）、拥塞管理（队列调度 PQ/WFQ/WRR）、拥塞避免（尾丢弃/RED/WRED）、流量整形（缓存）与监管（丢弃）、令牌桶（单桶单速/双桶单速/双桶双速）。
- 复杂流分类在 DS 域边界入方向部署。
- HQoS：区分用户与业务的三级队列（流队列/用户队列/接口队列）。

### 9. 网络运维 / 排障 / 割接
- 日常维护检查项、信息中心、维护工具（抓包可保存为文件）。
- 故障处理：分层定位、环路故障（二层环路现象：广播风暴、CPU 高、无法远程登录）、路由邻居无法建立原因。
- 割接：流程规范、本地实验局验证、备份配置与动态数据。

## 二、园区网络规划与部署

- **企业网络全景**：多分支、多园区、多云。
- **园区网络综述**：典型架构、发展趋势（无线化、物联化、云管理）。
- **VXLAN 与园区虚拟化**：VXLAN 大二层、EVPN 控制面。
- **网络准入控制**：802.1X/MAC/Portal、认证授权下发权限（VLAN/IP/ACL/UCL 组）。
- **业务随行**：基于身份的策略、安全组。
- **大中型虚拟化园区设计/部署**：CloudCampus 方案部署流程、Fabric、iMaster NCE-Campus 配置。
- **中小型云管理园区设计**。
- **园区智能运维**：CampusInsight。

## 三、广域互联网络规划与部署

- **广域互联方案与技术概述**：架构、组网技术、可靠性、优化、安全。
- **关键技术详解**：GRE、IPsec（含 NAT 穿越）、智能选路（SRP 技术基于链路质量选路）。
- **SD-WAN 方案与设计**：架构、组网/业务/可靠性/安全设计。

## 四、广域承载网络规划与部署

- **广域 IP 承载网络概述**：趋势、挑战、演进。
- **架构与典型技术**：MPLS、SR-MPLS、SRv6；SLA 模型；可靠性；管理与分析协议。
- **Segment Routing**：背景、优势、概念、转发原理、SR-MPLS 配置。
- **SRv6**：背景、优势、原理、高可靠（TI-LFA/SBFD）、BE 与 Policy 配置、NCE-IP 部署。
- **广域承载网络设计**：基础设计、隧道与 VPN 设计、SLA 与可靠性设计、优化与运维设计。
- **IPv6+ 关键技术**：网络编程、网络切片、确定性网络、随流检测（iFIT）、新型组播、应用感知；IPv6 演进（双栈/6VPE/SRv6/VXLAN Underlay IPv4 + Overlay 双栈）。

## 五、网络自动化

- **概述**：网络开放层次、iMaster NCE 开放能力、自动化工程师定位、网络 AI（iMaster NAIE）。
- **SSH**：原理、Paramiko（SSHClient/SFTPClient、host key 策略）。
- **NETCONF/YANG**：原理、RESTCONF、消息层（rpc/rpc-reply/notification）。
- **Telemetry**：静态/动态订阅、gRPC、采样。
- **OPS**：运维脚本、HTTP 方法访问管理对象。
- **RESTful**：REST/RESTful/RESTCONF、HTTP 报文、HTTP/HTTPS/HTTP2。
- **iMaster NCE-Campus 开放 API**、**NCE 业务开放可编程**（功能包、业务包：YANG 模型 + Jinja2 + Python 脚本）。

## 典型考点

- EVPN 路由类型（Type1 快速收敛、Type2 携带标签）；跨域 Option A/B/C 特征（OptionC 三层标签）。
- OSPFv3 LSA、SRv6 SID 组成、IPv6 演进方案。
- QoS 服务模型、令牌桶类型、队列调度、HQoS 三级队列。
- 环路故障现象、邻居无法建立原因、割接备份内容。
- 控制器配置设备协议（NETCONF/SNMP）、Telemetry 订阅方式、OPS HTTP 方法。
