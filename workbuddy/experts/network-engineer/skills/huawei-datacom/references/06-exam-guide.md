# 华为数通认证考试指南（考点 / 题型 / 解题思路）

> 综合《华为 DATA》各培训教材的「学习目标」与「思考题」，整理认证考试备考框架。

## 一、认证体系与考试形式

| 等级 | 认证 | 考试形式（参考） | 定位 |
|------|------|------|------|
| HCIA | HCIA-Datacom | 笔试（单选/多选/判断），约 60 题 | 入门 |
| HCIP | HCIP-Datacom（各方向） | 笔试（单选/多选/判断/简答） | 高级工程师 |
| HCIE | HCIE-Datacom | 笔试 + 实验（LAB）+ 面试 | 专家 |
| HCIE/HCIP | Data Center Network | 笔试 + 实验 | 数据中心方向 |

> 考试形式与题量以华为人才在线官网（e.huawei.com）最新公告为准。备考辅导时提示用户核对最新考纲。

## 二、题型与解题思路

华为数通考试常见题型（源自教材思考题）：

| 题型 | 特点 | 解题思路 |
|------|------|---------|
| **单选题** | 唯一正确项 | 抓关键词定位考点；排除明显错误项；警惕「绝对化」表述 |
| **多选题** | 2 个及以上正确项 | 逐项判断对错，勿漏选/多选；常考「以下哪些属于…」 |
| **判断题** | 正确/错误 | 抓关键概念是否偷换（如「一定」「默认」「只能」）；易错点常藏在限定词 |
| **简答题** | 概念/流程/原理简述 | 按「定义 → 组成/步骤 → 作用」结构作答；术语中英对照 |

**通用解题策略**：
1. 先定位考点所属知识域（交换/路由/安全/MPLS/QoS/园区/广域/自动化/数据中心）。
2. 判断题/单选题常考「默认值」「优先级」「范围」「组成」等精确事实，需记牢关键数字。
3. 多选题常考「分类」「机制包含项」「技术集合」。
4. 简答题常考「原理流程」「差异对比」（如堆叠加入 vs 合并、Stub vs Totally Stub）。

## 三、高频考点速查（按知识域）

### 交换 / STP / VLAN
- 根桥选举：桥 ID（优先级 + MAC）最小者。
- RSTP 根保护配置在**指定端口**（非根端口）。
- VLAN 聚合：Sub-VLAN 出接口打 Sub-VLAN 标记；MUX VLAN；QinQ 按外层 Tag 转发。
- 端口隔离/端口安全/MAC 防漂移/风暴控制。

### 路由（OSPF/IS-IS/BGP）
- OSPF 快速收敛：PRC、智能定时器、IP FRR、BFD 联动。
- Type5 LSA 的 FA 字段不一定为 0.0.0.0。
- IS-IS LSP 分片扩展（Mode-1/Mode-2）；IPv4/IPv6 独立 SPF。
- 静态路由缺省优先级 60；OSPF Hello 报文维护邻居。
- BGP：AS_Path 正则（`^100$`、`^(100|200)$`）、GTSM、RR、4 字节 AS、备份 RR。

### MPLS / VPN / EVPN
- MPLS 头部 32bit、标签栈、静态 LSP 标签 16-1023。
- LDP 三模式：华为默认 **DU + Ordered + Liberal**。
- MPLS VPN：RD/RT、MP-BGP 携带 **Export RT**、双层标签；跨域 Option A/B/C（OptionC 三层标签）。
- EVPN：Type1（快速收敛）、Type2（携带标签/传 ARP）、Type5（IP Prefix）。

### IPv6
- 地址压缩、OSPFv3（Link-LSA）、6PE/6VPE、NAT64、过渡技术。
- SRv6 SID 128bit = Locator + Function + Arguments；End（Node）/End.X（Adjacency）。

### QoS
- 服务模型：Best-Effort / IntServ / DiffServ。
- 流量整形（缓存）vs 监管（丢弃）；令牌桶（单桶单速/双桶单速/双桶双速）。
- 队列调度：PQ/WFQ/WRR；拥塞避免：WRED/RED。
- HQoS 三级队列：流/用户/接口。

### 安全
- 对称加密（DES/AES）vs 非对称（RSA）；IPsec 用对称加密用户数据。
- DHCP Snooping 防攻击；防火墙双机热备、虚拟系统默认隔离。
- BFD 用 UDP 报文探测。

### 园区 / 广域 / SD-WAN
- 准入控制：802.1X（严格）/MAC（哑终端）/Portal（访客）。
- 业务随行：策略执行点在用户网关。
- VXLAN 实现园区网络虚拟化。
- SD-WAN Overlay 拓扑：Hub-Spoke/Full-mesh/Partial-mesh/分层。
- 广域承载技术：SR-MPLS/SRv6/MPLS LDP/MPLS TE。
- FlexE 网络切片绝对保障关键业务带宽。

### 数据中心
- VXLAN VNI 24bit；EVPN Type2 传 ARP。
- M-LAG：控制面独立（vs 堆叠统一）、双主检测、同步 MAC/ARP 表。
- 智能无损：PFC/ECN/INC。
- CloudFabric 组件：NCE-Fabric（部署网络）、FabricInsight（运维分析）、SecoManager（安全）。

### 自动化
- Paramiko host key 策略：AutoAddPolicy/WarningPolicy/RejectPolicy。
- NETCONF 消息：rpc / rpc-reply / notification。
- Telemetry：静态/动态订阅、推送（TCP/UDP/gRPC/HTTP）。
- OPS：HTTP 方法 GET/PUT/POST/DELETE。
- NCE 业务开放可编程业务包：业务/设备 YANG 模型 + Jinja2 + Python 脚本。

## 四、备考辅导输出规范

辅导用户备考时：
1. **先给结论**：直接说明该考点正确答案与依据。
2. **再讲原理**：展开背后的协议/机制原理。
3. **点出易错**：标注易混淆点（如堆叠 vs M-LAG、DU+Ordered+Liberal 默认组合、FA 字段取值）。
4. **给同类题**：给出 1-2 道变式题帮助巩固。
5. **衔接工程**：把考点与实操配置/验证命令（`display ospf peer`、`display mpls lsp`、`display bgp peer` 等）结合，服务 HCIE LAB 备考。

## 五、重要提醒

- 认证考试内容、题量、版本（V1.0/V1.5/V2.x）会更新，本知识库基于《华为 DATA》资料（HCIA-CT、HCIP/HCIE-Datacom V1.0、Data Center Network V1.0）整理，辅导时应提示用户以华为官方最新考试大纲为准。
