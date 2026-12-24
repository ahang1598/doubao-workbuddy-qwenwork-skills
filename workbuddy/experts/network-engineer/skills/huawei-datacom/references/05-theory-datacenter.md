# 数据中心网络理论（HCIP + HCIE-Data Center Network）

> 来源：《HCIP-Data Center Network V1.0 培训材料》与《HCIE-Data Center Network V1.0 培训教材》。

## 1. 数据中心与数据中心网络技术

- **概念**：数据中心（DC）承载计算、存储、网络资源；关键网络技术（大二层、高带宽、低时延、无损）。
- **常见架构**：传统三层（接入/汇聚/核心）→ 现代 Spine-Leaf（脊叶）架构，东西向流量为主。
- **关键技术**：VXLAN（大二层/多租户）、M-LAG、智能无损、SDN（CloudFabric）。

## 2. 虚拟化技术原理与应用

- **服务器虚拟化**：Hypervisor（KVM/VMware）；虚拟交换机。
- **网络虚拟化设备**：二层——Linux Bridge、OVS；三层——Tun/Tap。
- **虚拟化管理平台**：统一管理计算/网络/存储资源。
- **网络虚拟化全景**：Overlay 网络（VXLAN）实现与物理网络解耦。

## 3. VXLAN 技术原理与应用

- **需求背景**：大二层、租户隔离、虚拟机迁移。
- **基本概念**：VTEP、VNI（VXLAN 网络标识，24bit）、NVE、隧道。
- **工作原理**：原始二层帧封装 VXLAN 头（8B）+ UDP 头，外层 IP 转发。
- **EVPN 控制平面**：
  - MP-BGP 携带路由（MP_REACH_NLRI）、扩展团体属性携带 RT、L2VNI/L3VNI。
  - Type2 主机 IP 路由可传递 ARP 信息。
  - 集中式/分布式网关。
- **网关形态**：集中式网关（VBDIF 集中）、分布式网关（每 Leaf 有网关）。

## 4. M-LAG（跨设备链路聚合）

- **定义与特点**：两台设备虚拟成一台，控制平面独立、转发平面双活（区别于堆叠的统一控制平面）。
- **与堆叠差异**：堆叠统一控制/转发平面；M-LAG 控制面独立、可独立升级。
- **技术原理**：DFS Group、peer-link、双活检测链路（防双主，部署需独立链路）。
- **表项同步**：MAC 表、ARP 表同步（路由表、ACL 表项不同步）。
- **部署方式**：双活网关、服务器双归接入。

## 5. CloudFabric 数据中心网络解决方案

- **架构与核心组件**：
  - **iMaster NCE-Fabric**：承担网络部署/管理。
  - **iMaster NCE-FabricInsight**：网络智能分析/运维。
  - **SecoManager**：安全控制器。
  - **MDA**（多域分析）。
- **Underlay/Overlay 设计**：Underlay（BGP/OSPF/IS-IS）、Overlay（VXLAN+EVPN）。
- **Multi-PoD / Multi-Site**：多 Pod、多站点互联。
- **应用场景**：云网一体化、机架出租、容器网络、超算、存储网络、安全。

## 6. 微分段与业务链

- **微分段（Micro-Segmentation）**：基于安全组/EPG 的细粒度安全隔离。
- **业务链（Service Chain）**：流量按序经过服务节点（防火墙/LB）。

## 7. OpenStack 云平台

- 组件：Nova（计算）、Neutron（网络）、Cinder（存储）、Keystone（认证）、Glance（镜像）。
- 与网络联动：Neutron 对接网络插件/控制器。

## 8. 容器与 Kubernetes

- 容器技术（Docker）、K8s 编排；容器网络（CNI、Overlay）；与 CloudFabric 联动。

## 9. 高性能与智能计算 / 存储 / 智能无损

- **高性能计算（HPC）**：低时延网络需求。
- **存储技术**：块存储、文件存储、对象存储；存储网络（NoF/NoE）。
- **智能无损网络**：
  - 技术框架：PFC（优先级流控，防 buffer 占满）、ECN（显式拥塞通知）、INC（智能拥塞控制）。
  - 无损以太网保障 RDMA（RoCE）等业务。

## 10. CloudFabric 多场景解决方案

- **计算联动与机架出租**、**云网一体化与容器网络**、**多云多 DC**、**超算网络**、**存储网络**、**网络安全**、**IPv6 演进**、**智能运维（故障 1-3-5：业务/设备/网络/接口/协议维度）**、**自动化运维（网络业务开放编程）**。

## 11. 数据中心网络规划设计

- 架构设计、Underlay/Overlay、设备选型、可靠性（Border Leaf 双活/交叉连接/逃生策略）、安全、运维设计。

## 典型考点

- 智能无损技术框架（PFC/ECN/INC）；M-LAG 与堆叠差异、双主检测链路；M-LAG 同步表项（MAC/ARP）。
- BGP EVPN Type2 传 ARP；MP_REACH_NLRI 携带路由；EVPN 通过 Next_Hop 携带下一跳（说法辨析）。
- CloudFabric 组件职责（NCE-Fabric 部署网络）；ZTP 带外组网元素；故障 1-3-5 维度。
- VXLAN VNI 24bit；集中式/分布式网关。
