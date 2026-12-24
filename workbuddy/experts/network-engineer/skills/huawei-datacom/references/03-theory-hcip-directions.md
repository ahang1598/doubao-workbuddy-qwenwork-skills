# HCIP 方向理论：园区网 / 广域网 / SD-WAN / 网络自动化

> 来源：HCIP-Datacom 各方向培训教材（Campus、WAN、SD-WAN、Automation Developer、Enterprise Solution Design）。

## 1. 园区网络规划与部署（Campus Network V1.5）

- **园区网络架构**：核心/汇聚/接入三层；接入-汇聚-核心；有线无线融合。
- **网络准入控制（NAC）**：
  - 认证技术：802.1X（企业新建、用户集中、安全要求严格场景首选）、MAC 认证（哑终端如打印机，可用 MAC 旁路认证）、Portal 认证（访客）。
  - 混合认证：同一接口同时支持多种认证。
  - RADIUS 服务器、AAA（认证/授权/计费）；认证后下发权限（VLAN、ACL、UCL 组）。
- **业务随行**：基于用户身份的策略随行；策略执行点（用户网关）；安全组（Security Group）。
- **VXLAN 与园区虚拟化**：VXLAN 实现网络虚拟化（大二层）；集中式/分布式网关；EVPN 作为控制平面。
- **园区多分支互联**：分支互联技术。
- **云园区解决方案（CloudCampus）**：iMaster NCE-Campus 管理；站点创建方式；Fabric 全局资源池参数（VXLAN L2 互通 VLAN、环回口 IP、桥接广播域、VXLAN 网络标识）。
- **大中型 VXLAN 虚拟化园区设计/部署**：Underlay（OSPF/IS-IS）+ Overlay（VXLAN）；Fabric 角色（Edge/Border/Transparent）。
- **中小型园区设计/部署**：出口双 AR 网关、防火墙双机热备、交换机堆叠、链路聚合；门店推荐 Portal 认证（非 802.1X）。
- **智能运维**：iMaster NCE-Campus 运维、CampusInsight（智能运维，体验可视）。

## 2. 广域网规划与部署（WAN Planning and Deployment V1.0）

- **广域 IP 承载网络**：企业广域承载网络架构（核心/汇聚/接入/出口）。
- **广域承载架构与典型技术**：MPLS、SR-MPLS、SRv6 基本概念；流量优化；SLA 模型；可靠性设计；网络管理（SNMP/Telemetry）。
- **广域网 VPN 技术**：L3VPN/L2VPN。
- **MPLS TE**：流量工程；显式路径、带宽约束、隧道保护。
- **Segment Routing（SR）**：
  - 产生背景、技术优势（简化 MPLS 信令，无需 LDP/RSVP-TE）。
  - 基本概念：Segment、SID（Prefix-SID/Node SID、Adjacency-SID）、SRGB。
  - 转发原理：基于标签栈转发。
  - SR-MPLS 配置。
- **SRv6**：
  - 产生背景、技术优势。
  - SID 128 bit 组成：**Locator + Function + Arguments**。
  - Endpoint 行为：End（类似 Node Segment）、End.X（类似 Adjacency Segment）、End.DT4/DT6 等。
  - SRv6 BE 与静态 SRv6 Policy；高可靠（TI-LFA、SBFD，缺省端口 4784）。
  - iMaster NCE-IP 部署 SRv6。
- **华为云广域网络（CloudWAN）**：架构、关键业务保障技术（FlexE 网络切片能绝对保障关键业务带宽）、运维与故障处理、设计实践（金融场景）。

## 3. SD-WAN 规划与部署（SD-WAN Planning and Deployment V1.0）

- **广域互联技术**：
  - **GRE**：隧道封装；GRE Key 安全；Keepalive 检测。
  - **IPsec VPN**：IKE（安全提议/Peer）、ACL 定义数据流、IPsec 安全提议/策略；AH/ESP、隧道/传输模式。
  - **BGP EVPN**：EVPN 基础。
  - **QoS**：基本原理。
  - **HA**：高可用（主备/负载分担）。
  - **多业务网关**、管理与运维。
- **SD-WAN 解决方案**：
  - 架构：iMaster NCE（控制器）+ CPE/uCPE + 传输网络（Internet/MPLS/5G）。
  - Overlay 拓扑：Hub-Spoke、Full-mesh、Partial-mesh、分层组网。
  - 设备开局（ZTP/邮件/扫码）、组网原理与规划。
  - 应用体验（智能选路：基于链路质量动态调整转发链路）。
  - 安全（企业安全接入）、智能运维。
  - 设计实践（金融场景）。

## 4. 网络自动化开发（Network Automation Developer V1.0）

- **网络编程与自动化概述**：网络开放层次、iMaster NCE 开放能力、自动化工程师定位。
- **Python 编程基础**：语法、面向对象、网络库。
- **Git 原理与实践**：版本控制、分支、协作。
- **SSH 原理与实践**：远程登录；Paramiko（组件：SSHClient/SFTPClient；`set_missing_host_key_policy` 策略：AutoAddPolicy/WarningPolicy/RejectPolicy，无 AutoDelPolicy）。
- **SNMP 原理与实践**：MIB、Get/Set/Trap。
- **NETCONF/YANG**：
  - 传统配置管理问题与挑战。
  - NETCONF（消息层：`<rpc>`、`<rpc-reply>`、`<notification>`）、YANG（数据建模）、RESTCONF。
  - 三者区别与关系。
- **Telemetry**：背景、概念框架、静态订阅 vs 动态订阅、gRPC、数据采样；推送方式（TCP/UDP/gRPC/HTTP）。
- **OPS**：运维自动化；通过标准 HTTP 方法（GET/PUT/POST/DELETE）访问管理对象。
- **SDN 概述**：发展历史。
- **RESTful**：REST/RESTful/RESTCONF 关系；HTTP 报文（GET 无需请求体，POST 需请求体）；HTTP/HTTPS/HTTP2。
- **iMaster NCE 开放 API**：Campus 开放 API（智简园区开放层级：应用层/平台层/网络层）、Fabric 开放 API。
- **网络人工智能**：iMaster NAIE。
- **NCE 业务开放可编程**：核心功能包；业务包组成（业务 YANG 模型、设备 YANG 模型、Jinja2 模板、Python 映射脚本）；新设备对接与新业务构建。

## 5. 企业网络方案设计（Enterprise Network Solution Design V1.0）

> 与 Solution Architect 重叠较大，侧重「设计」维度，见 `02-theory-hcip-core.md` 第 10 节。核心：园区架构与设计、广域互联设计、数据中心设计、广域承载设计。

## 典型考点

- 802.1X/MAC/Portal 认证场景选择；业务随行策略执行点；VXLAN 实现园区网络虚拟化。
- SRv6 SID 组成（Locator+Function+Arguments）；End/End.X；SR Policy 三元组（Headend, Color, Endpoint）。
- SD-WAN Overlay 拓扑类型；智能选路基于链路质量。
- FlexE 网络切片绝对保障关键业务带宽；SR-MPLS/SRv6/MPLS LDP/MPLS TE 属于广域承载技术。
- Paramiko host key 策略；NETCONF 消息类型；Telemetry 推送/订阅方式；OPS 的 HTTP 方法。
