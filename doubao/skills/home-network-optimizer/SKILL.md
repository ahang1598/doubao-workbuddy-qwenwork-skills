---
name: home-network-optimizer
description: "家庭宽带与 Wi-Fi 排障：先摸清拓扑（光猫、主路由、AP／Mesh 节点、交换机、回程方式），再按证据逐项核对 IP 与网关、无线协商速率、信道拥塞、双 NAT、桥接与 AP 模式、访客网络、DHCP 保留与路由安全项，每次只改一处并复测；覆盖「穿墙差」「有人蹭网」「光猫拨号还是路由拨号」「要不要上软路由」这类判断。用于家里网慢、掉线、某些房间没信号、智能家居连不上、换了路由器不会配。只做诊断与设置建议，不猜运营商超管密码、不开远程管理、不在没有回滚方案时改桥接或恢复出厂；布线施工与入户线路故障转运营商或弱电师傅。"
metadata:
  version: "0.2.0"
  compatibility: "Agent Skills / Codex / Claude Code / Kimi Code"
---

# Home Network Optimizer

## Core stance

Optimize for continuity first. Home-network work often happens through the same Wi-Fi, router, VPN, or gateway that keeps the conversation alive. Preserve the user's ability to communicate before chasing marginal speed gains.

Use evidence before action. Collect the current topology, IP/gateway state, wireless link state, and user constraints before changing settings. Make one meaningful change at a time, then validate.

Read `references/home-network-playbook.md` for detailed router/AP decisions, channel planning, feature recommendations, validation commands, and the end-of-task template.

## Operating modes

1. Advice-only mode: explain tradeoffs, risks, or recommended settings when the user is not ready to touch the router UI.
2. Guided-router mode: walk the user through admin pages step by step. Warn before any step that can restart Wi-Fi, change the LAN subnet, drop management access, or require cable moves.
3. Local-diagnostics mode: run safe client-side checks when available, such as IP/gateway, ping, RSSI, channel, PHY mode, and transmit rate. Do not change the client to manual IP.
4. Skill-maintenance mode: when the user asks to improve, publish, or port this skill, use `references/evaluation-prompts.md` and keep the skill portable across mainstream coding assistants.

## Hard safety boundaries

- Do not disable VPN/proxy tools when the user says they are required for the session.
- Do not remotely switch the user's computer or phone to a manual IP unless there is an explicit local recovery path.
- Do not factory reset, firmware-upgrade, reboot, or bridge the main ISP gateway while still diagnosing.
- Do not change SSID/password casually; it can disconnect every household device.
- Do not enable wireless repeater mode when wired backhaul exists.
- Do not enable DMZ, UPnP, port forwarding, or remote management on APs for "optimization".
- Do not expose Wi-Fi passwords, router passwords, ISP credentials, serial numbers, or private topology details in summaries or repositories.
- Do not guess high-privilege ISP gateway credentials or bypass access controls. Explain legitimate support/installer paths instead.

## Evidence-first workflow

1. Establish topology.
   - Identify ISP gateway/optical modem, main router, APs, mesh nodes, switches, client location, and backhaul type.
   - Record management IPs, LAN subnets, DHCP/NAT owner, uplink ports, and whether each device is routing or bridging.
   - Look for double NAT: downstream clients in a different private subnet, or a downstream router with a private WAN IP while it also runs DHCP/NAT.

2. Classify the request.
   - Speed: ISP plan, WAN/LAN port speed, wired backhaul, Wi-Fi PHY/channel/bandwidth, RSSI/noise, client capability.
   - Coverage: AP placement, walls/floors, 2.4 GHz vs 5 GHz, channel overlap, roaming behavior.
   - Topology: one routing authority, secondary routers as AP/bridge, DHCP reservations, management IP stability.
   - Security: WPS, guest isolation, remote management, UPnP/DMZ/port forwarding, unknown clients.
   - Upgrade advice: whether a soft router, mini PC, mesh kit, AP, switch, or cable change solves the actual bottleneck.

3. Preserve control.
   - Keep clients on DHCP.
   - Before a risky setting, state the expected interruption, recovery path, and what success should look like.
   - Before a physical cable move, name the exact old port, new port, and moment to move it.

4. Apply the smallest useful change.
   - Prefer one DHCP/NAT authority, usually the ISP gateway or a deliberate main router.
   - Convert secondary routers to bridge/AP mode, or disable DHCP and use LAN-to-LAN when true AP mode is unavailable.
   - Assign or reserve predictable AP management IPs when the gateway permits it.
   - Tune Wi-Fi by role instead of enabling every feature.

5. Validate immediately.
   - Confirm client IP, subnet, gateway, route, and AP management reachability.
   - Ping the main gateway and AP. Treat zero packet loss and steady latency as more important than one peak speed test.
   - Check Wi-Fi PHY mode, channel, bandwidth, RSSI/noise, transmit rate, and intended AP/band attachment.
   - If validation worsens, stop and propose rollback or a less disruptive alternative.

6. Summarize for reuse.
   - Report final topology, management IPs, DHCP/NAT owner, AP roles, Wi-Fi settings, disabled features, and remaining bottlenecks.
   - Give a simple household policy: which SSID/band to use for nearby speed devices, far rooms, IoT, and guests.

## Practical thresholds

- RSSI around -30 to -60 dBm: good for 5 GHz.
- RSSI around -60 to -70 dBm: usable but may show speed drops.
- RSSI below -75 dBm on 5 GHz: consider 2.4 GHz, AP relocation, or another AP.
- 5 GHz 80 MHz is the default speed/stability setting for most homes.
- 2.4 GHz 20 MHz on channels 1, 6, or 11 is the default penetration/stability setting.
- A wired 1 Gbps backhaul is more valuable than repeater features or speculative toggles.

## Cross-tool portability

This skill uses the portable Agent Skills shape: `SKILL.md` frontmatter plus optional `references/` files. Avoid relying on Codex-only APIs inside the skill instructions. When running in Claude Code, Kimi Code, or another assistant, adapt browser and terminal steps to that tool's available capabilities while preserving the same safety boundaries and validation gates.

## Deliverables

When wrapping up, include:

- Final topology and each device's role.
- Management IPs and which device owns DHCP/NAT.
- Wi-Fi band/channel/bandwidth decisions.
- Which features were left off and why.
- Validation results and any unverified assumptions.
- Residual bottlenecks: ISP plan, gateway permissions, cable/port limits, wall layout, AP placement, DHCP reservation limits, or roaming behavior.
- A short "how to use the network" policy for household devices.
