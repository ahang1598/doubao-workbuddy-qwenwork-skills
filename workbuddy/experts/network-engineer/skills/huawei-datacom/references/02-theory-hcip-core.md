# HCIP 核心理论：高级路由交换 + 企业网解决方案

> 来源：《HCIP-Datacom-Advanced Routing & Switching Technology V1.0》与《HCIP-Datacom Solution Architect V1.0》。定位高级工程师，侧重「原理 + 配置 + 设计」。

## 1. IGP 高级特性（OSPF / IS-IS）

- **OSPF 快速收敛**：
  - **PRC**（Partial Route Calculation，部分路由计算）：路由变化时只重算变化的叶子，不重算整棵 SPF 树（华为默认开启）。
  - **智能定时器**（intelligent-timer）：LSA 生成/接收间隔与 SPF 计算间隔动态递增，平衡收敛速度与 CPU 占用。
  - **OSPF IP FRR**：预计算备份下一跳，主链路故障时快速切换。
  - **BFD 联动**：毫秒级感知链路/邻居故障。
- **OSPF 路由控制**：等价路由（ECMP）、发布缺省路由、多进程、路由过滤（filter-policy/route-policy）。
- **OSPF 其他特性**：GR（平滑重启）/NSR（不间断路由）、转发地址（FA，Type5 LSA 中 FA 不一定为 0.0.0.0）、LSA 类型。
- **IS-IS 高级特性**：LSP 分片扩展（虚拟系统 Mode-1/Mode-2）、路由泄漏、缺省路由控制、IS-IS 多进程/多实例。
- **IS-IS 与 OSPF 对比**：IS-IS 基于 ISO 地址（NET/System-ID），分 Level-1/Level-2，支持 IPv4/IPv6 独立 SPF 计算。

## 2. BGP 高级特性

- **BGP 属性与选路**：AS_Path、Local_Pref、MED、Origin、Next_Hop、Community。
- **路由控制**：
  - **AS_Path Filter**：正则表达式匹配（如 `^100$` 精确匹配 AS100；`^(100|200)$` 匹配 AS100 或 AS200；`^100` 匹配 AS100 开头）。
  - **Community Filter**：基于团体属性过滤。
  - **Route-Policy**：策略路由/过滤，配合 if-match/apply。
- **BGP 高级功能**：
  - **ORF**（Outbound Route Filtering）：出方向路由过滤。
  - **对等体组（Peer Group）**：简化配置。
  - **路由反射器（RR）**：解决 IBGP 全互联问题；备份 RR（收到对方反射的路由丢弃）。
  - **4 字节 AS 号**：AS 号范围扩展（0-4294967295）。
- **BGP 安全**：GTSM（通用 TTL 安全机制，防非法邻居）、MD5/Keychain 认证。

## 3. IPv6 路由

- **IPv6 静态路由**：配置方式与 IPv4 类似。
- **OSPFv3**：基于链路（Link-LSA），Router-LSA 不再含地址；通过实例 ID 支持多实例。
- **IS-IS IPv6 扩展**：新增 TLV 携带 IPv6 路由，支持 IPv4/IPv6 独立 SPF。
- **BGP4+**：MP-BGP 扩展携带 IPv6 NLRI。
- **过渡技术**：双栈、隧道（6to4、GRE）、翻译（NAT64）。

## 4. VLAN 高级技术

- **VLAN 聚合（Super-VLAN）**：多个 Sub-VLAN 共用一个 Super-VLAN 的 IP 子网与网关，节约 IP 地址（Sub-VLAN 出接口打 Sub-VLAN 标记）。
- **MUX VLAN**：主 VLAN + 从 VLAN（互通型/隔离型），实现共享资源与终端隔离。
- **QinQ**：双层 802.1Q Tag；公网按外层 Tag 转发；实现简单二层 VPN 隧道，纯静态无需信令。

## 5. 网络安全技术

- **端口隔离**：同一 VLAN 内端口间二层隔离。
- **端口安全**：限制 MAC 学习数量、绑定 MAC。
- **MAC 地址漂移检测/防漂移**：检测环路或伪造 MAC。
- **流量抑制与风暴控制**：限制广播/组播/未知单播速率。
- **DHCP Snooping**：防 DHCP 仿冒、饿死攻击（CHADDR）、中间人攻击、IP/MAC Spoofing；信任口/非信任口。
- **IP Source Guard（IPSG）**：基于绑定表过滤 IP 报文，防 IP 欺骗。
- **防火墙双机热备**：主备/负载分担，VRRP 或 HRP 心跳。

## 6. MPLS 原理与配置

- **MPLS 概念**：标签交换，转发等价类（FEC）、标签、LSP、LSR、LER。
- **MPLS 头部**：32 比特（Label 20bit + EXP 3bit + S 1bit + TTL 8bit）；支持多层嵌套（标签栈）；标签取值 0-1048575。
- **工作原理**：Ingress 压标签 → Transit 交换标签 → Egress 弹标签。
- **静态 LSP**：手工配置；标签范围 16-1023。

## 7. MPLS LDP

- **LDP 概念与机制**：标签分发协议；动态建立 LSP。
- **标签分发模式**：
  - 分发控制：Independent（独立）/Ordered（有序）
  - 通告模式：DU（下游自主）/DoD（下游按需）
  - 保留模式：Liberal（自由）/Conservative（保守）
  - 华为默认：**DU + Ordered + Liberal**
- **查看命令**：`display mpls lsp`（查看 FEC 标签）、`display mpls ldp session` 等。

## 8. MPLS VPN（L3VPN）

- **模型**：P（骨干）、PE（边缘，建 VPN 实例）、CE（客户）。
- **基本概念**：RD（路由区分）、RT（Route Target，分 Import RT/Export RT）、VPN 实例。
- **路由传递与标签分发**：CE-PE 路由进入 VPN 实例 → MP-BGP（VPNv4 地址族）在 PE 间传递（携带 Export RT）→ 对端按 Import RT 导入。
- **数据转发**：双层标签（外层隧道标签 + 内层 VPN 标签）。
- **配置要点**：VPN 实例需配 RD、Import RT、Export RT，并绑定接口。
- **OSPF 扩展**：引入 VPN 路由时可能产生 Type 3/5/7 LSA。

## 9. 网络运维 / 排障 / 割接

- **日常维护**：检查项（硬件、链路、CPU/内存、日志）、信息中心（Info-center）、维护工具。
- **故障处理**：分层定位、环路故障分析、路由协议邻居无法建立的原因（Router-ID 冲突、区域 ID 不匹配、接口掩码不匹配等；进程号不一致不影响邻居建立）。
- **割接**：操作流程规范、风险点验证（本地搭实验局模拟）、备份（配置 + 动态数据：端口状态、流量、协议状态、路由数量、STP/ARP/MAC 表项）。

## 10. 企业网络解决方案设计（Solution Architect 核心）

### 交换技术与应用
- STP → RSTP → MSTP 演进；RSTP 改进（P/A 机制、端口角色简化）；根保护配置在指定端口（非根端口）。
- VLAN 聚合、MUX VLAN、QinQ；以太网安全（端口隔离/安全、MAC 防漂移、DHCP Snooping、IPSG）。

### 路由技术与应用
- OSPF/IS-IS/BGP 工作原理；控制转发路径（路由策略、策略路由）；快速收敛。
- OSPFv3、IS-IS IPv6、BGP4+。

### WLAN 技术与应用
- 802.11 演进、Wi-Fi 7、组网与可靠性；准入控制（802.1X/Portal/MAC）；漫游与优化；射频管理（射频调优、频谱导航、负载均衡）。

### 数据中心技术与应用
- 网络虚拟化、VXLAN/M-LAG、智能无损（PFC/ECN）、微分段/业务链、组播。

### 广域承载技术与应用
- VPNv4 地址构成、PE 区分 VPN 路由、SR-MPLS、SRv6。

### VPN 技术与应用
- 分类：GRE（隧道）、IPsec（安全，AH/ESP、隧道/传输模式）、SSL VPN；MPLS VPN。

### 网络流量优化（QoS）
- QoS 类型与服务模型（Best-Effort/IntServ/DiffServ）；差分服务模型；网络切片。

### 网络可靠性
- 检测工具（BFD/NQA/IP FPM/IFIT）；VRRP（主备切换）；堆叠（加入 vs 合并）。

### 网络安全
- 防火墙 NAT、高可靠（双机热备/集群/Bypass/链路高可用）、流量管理、虚拟系统、智能选路、负载均衡、攻击防御。
- BFD 用 UDP 报文探测（非 TCP）。

### 各网络设计
- 园区设计（CloudCampus、Underlay/Overlay/Fabric、准入、业务随行、WLAN、出口、安全）
- 广域互联设计（SD-WAN）
- WLAN 规划（需求收集、工勘、设备选型、覆盖/容量、信道/供电/安装）
- 数据中心设计（CloudFabric、Underlay/Overlay、Multi-PoD/Multi-Site）
- 广域承载设计（云广域、隧道/VPN/SLA/可靠性/优化/运维）

## 典型考点

- OSPF 快速收敛机制（PRC/智能定时器/FRR/BFD）；Type5 LSA 的 FA 字段；IS-IS LSP 分片扩展。
- AS_Path 正则、GTSM、备份 RR；MPLS 头部 32bit、标签范围、LDP 三模式（DU+Ordered+Liberal）。
- MPLS VPN 的 RD/RT、MP-BGP 携带 Export RT、跨域（OptionA/B/C）。
- VLAN 聚合/MUX VLAN/QinQ；DHCP Snooping 防攻击类型；防火墙双机热备。
- 交换机总量超 200 台时 Underlay 推荐 OSPF（错误——推荐 BGP/EIGRP 类，实际官方建议 EBGP）；Border Leaf 高可靠部署方式。
