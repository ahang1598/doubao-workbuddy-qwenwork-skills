# Home Network Optimization Playbook

## Case pattern captured from the source session

The optimized topology was:

- ISP gateway / optical modem: main router, DHCP, NAT, internet access.
- K2P router: converted to AP-like mode, fixed management IP, DHCP off, LAN-side uplink.
- ZTE AX3000: converted to bridge/AP mode, wired gigabit backhaul, management IP learned from gateway DHCP.
- Client devices: kept on DHCP; no manual IP changes during remote work.

The key gains came from removing double NAT, separating AP radio channels, and matching bands to device locations.

## Safety rules for live home-network work

- Never turn off a VPN/proxy that the user says is required for the session.
- Never remotely switch the user's client to manual IP unless there is a local recovery path.
- Do not change SSID/password casually; it disconnects every client.
- Do not reboot, factory reset, or firmware-upgrade while still diagnosing.
- Do not enable wireless repeater when the device already has wired backhaul.
- Do not enable DMZ, UPnP, port forwarding, or remote management on APs for "optimization".
- Treat physical cable moves as a coordinated step: explain the exact old port, new port, and expected recovery.
- Avoid exposing router passwords, Wi-Fi keys, serial numbers, or account credentials in summaries.

## Skill quality patterns used by this playbook

This playbook follows patterns borrowed from mature operational skills:

- Progressive disclosure: keep `SKILL.md` short enough to trigger and steer; put detailed thresholds, templates, and compatibility notes in `references/`.
- Evidence before action: classify the request and collect the minimum topology/link data before recommending changes.
- Explicit safety boundaries: list actions that should not be taken remotely unless the user has a recovery path.
- One-change validation: apply one meaningful setting change, then verify IP/gateway, ping, channel, bandwidth, RSSI, and client attachment.
- Portable packaging: avoid tool-specific assumptions in the core workflow so Codex, Claude Code, Kimi Code, and generic Agent Skills clients can reuse it.

## Operation risk levels

Use this table to decide how much warning and confirmation is needed.

| Risk | Examples | Default behavior |
| --- | --- | --- |
| Low | Reading router status, client list, Wi-Fi channel, RSSI, current IP/gateway | Proceed and summarize what was learned. |
| Medium | Changing Wi-Fi channel/bandwidth, disabling guest network, turning off WPS, assigning AP management IP | Warn that Wi-Fi or the admin page may refresh, change one item, then validate. |
| High | AP/bridge conversion, disabling DHCP on a secondary router, moving WAN/LAN cables, changing LAN subnet | Explain recovery path and ask the user to coordinate the moment of change. |
| Avoid during remote sessions | Factory reset, firmware upgrade, rebooting the main gateway, disabling the user's VPN/proxy, manual client IP changes | Do not do this unless the user explicitly chooses it and has local access/recovery. |

## Topology diagnosis checklist

Collect these before changing settings:

- Current client IP, subnet mask, default gateway, DNS if relevant.
- Wi-Fi SSID, BSSID when available, PHY mode, channel, bandwidth, RSSI/noise, transmit rate.
- Router management IPs.
- Which box owns DHCP.
- Whether each downstream router has a WAN private IP.
- Whether APs are connected by wired backhaul, wireless mesh, or repeater.
- Whether router admin pages expose bridge/AP mode, DHCP toggle, LAN IP, WAN mode, WPS, UPnP, DMZ, guest network, firmware update, and client list.

Double NAT signs:

- Client IP is in a downstream subnet such as 192.168.5.x while ISP gateway is 192.168.1.1.
- Downstream router WAN address is 192.168.1.x, but downstream clients are 192.168.5.x.
- Two devices both provide DHCP/NAT.

Clean AP signs:

- Client attached to AP receives the main LAN subnet, for example 192.168.1.x.
- Client default gateway is the main gateway/router, not the AP.
- AP management IP is reachable from the same LAN.
- AP client list sees connected devices, but AP no longer routes/NATs.

## AP conversion patterns

Preferred order:

1. Use vendor bridge/AP mode if available.
2. If no bridge mode, disable DHCP on the secondary router, set LAN IP in the main subnet, and use LAN-to-LAN uplink.
3. Use WAN bridge only if vendor specifically supports it.

Reserve AP management IPs when possible:

- Main gateway: 192.168.1.1
- AP 1: 192.168.1.2
- AP 2: 192.168.1.3 or a DHCP reservation
- DHCP pool: start at 192.168.1.100 when configurable

If the ISP gateway account cannot configure DHCP reservations, record the AP MAC and current DHCP address, and explain that a superadmin/installer may be needed for a true reservation.

## Wi-Fi planning

5 GHz / Wi-Fi 6:

- Use for computers, phones, tablets, game consoles, and nearby high-throughput devices.
- Prefer 80 MHz. It is the best default for real homes.
- Avoid 160 MHz unless there is clean spectrum and short range; it often worsens stability through walls.
- Separate APs by channel group. Example:
  - Downstairs AP: 149/153/157/161 group at 80 MHz.
  - Upstairs AX AP: 36/40/44/48 group at 80 MHz.
- Keep 802.11ax enabled unless legacy compatibility issues appear.

2.4 GHz:

- Use for far rooms, IoT, speakers, cameras, printers, and stubborn devices.
- Prefer 20 MHz, not 40 MHz.
- Prefer channels 1, 6, or 11. Choose based on local scan and RSSI.
- Channel 13 can be useful in China, but some older/imported devices may not like it.
- Avoid "auto" when it chooses overlapping channels or changes too often.

Band steering:

- Separate SSIDs for 2.4 GHz and 5 GHz can be better than one merged SSID in multi-AP homes, because users can intentionally choose speed vs penetration.
- If a phone connects to 5 GHz with RSSI below about -75 dBm, tell the user to move it to 2.4 GHz or improve AP placement.

RSSI interpretation:

- -30 to -60 dBm: strong.
- -60 to -70 dBm: acceptable but speed may vary.
- -70 to -75 dBm: edge for 5 GHz.
- Below -75 dBm on 5 GHz: likely poor for latency-sensitive use.
- Below -85 dBm: expect drops or fallback.

## Feature decisions

Usually keep off:

- WPS.
- Guest network, unless guests/IoT need isolation.
- Wi-Fi 5 compatibility network, unless a specific old client cannot see Wi-Fi 6 SSIDs.
- Wi-Fi scheduled shutdown, unless the household explicitly wants it.
- Wireless repeater, when wired backhaul exists.
- UPnP, DMZ, port forwarding, and remote management on secondary APs.
- Auto firmware upgrade during active tuning.

May enable selectively:

- Guest network for visitors or untrusted IoT, ideally isolated from LAN.
- Device blacklist only for known unwanted devices.
- White-list or authorization access only for high-security homes; it creates ongoing management friction.
- LED off or scheduled LED if the router is in a bedroom and light matters.
- Manual firmware check after the network is stable, not during first optimization.

## Validation commands and observations

Use system-native tools when available. On macOS:

- `networksetup -getinfo Wi-Fi`
- `ipconfig getifaddr en0`
- `ipconfig getoption en0 router`
- `system_profiler SPAirPortDataType`
- `arp -n -a`
- `ping -c 10 -W 1000 <gateway-or-ap-ip>`

Validate:

- Client receives main LAN IP and main gateway.
- AP management page is reachable.
- Ping has 0% loss. A few initial spikes after Wi-Fi changes are acceptable.
- Wi-Fi PHY is expected: 802.11ax for Wi-Fi 6, 802.11ac for Wi-Fi 5.
- Channel/bandwidth match the plan.
- Router client list shows devices on the intended AP and band.

## Before/after worksheet

Use this compact worksheet during a session. It keeps the diagnosis reproducible and prevents "random toggle" optimization.

```text
Goal:
- Speed / coverage / stability / security / topology / upgrade advice:

Before:
- Client SSID/BSSID:
- Client IP/gateway:
- ISP gateway:
- Main DHCP/NAT owner:
- AP/router roles:
- Backhaul:
- Wi-Fi PHY/channel/bandwidth/RSSI/rate:
- Ping to gateway/AP:

Change:
- Setting:
- Device:
- Expected interruption:
- Recovery path:

After:
- Client IP/gateway:
- Wi-Fi PHY/channel/bandwidth/RSSI/rate:
- Ping result:
- Router client list:
- Keep / rollback / next step:
```

## Browser/admin-page safety

- Treat router admin pages as live infrastructure, not a normal website form.
- Before clicking save/apply on WAN, LAN, DHCP, AP/bridge, firmware, reset, or SSID/password pages, tell the user what may disconnect and what page/IP should work afterward.
- If a page includes passwords, Wi-Fi keys, account names, serial numbers, or MAC addresses, do not repeat them in public summaries unless the user asks and the context is private.
- If the UI labels are ambiguous, ask the user to describe the visible options or provide a screenshot instead of guessing.
- If a save action appears to hang, wait for the router's expected reboot/apply window before recommending another click.

## Common conclusions

- Once double NAT is removed and Wi-Fi channels are separated, remaining gains often come from physical placement, not more toggles.
- Wired backhaul beats wireless repeater or mesh backhaul.
- A router with limited CPU can still be valuable as an AP.
- ISP gateway ordinary accounts often cannot create DHCP reservations or bridge WAN; do not overpromise.
- Soft router or mini PC helps most when the user needs routing features, QoS, VPN gateway, IDS, Docker services, or multi-WAN, not merely better Wi-Fi.

## End-of-task summary template

Use a compact summary:

```text
Final topology:
- ISP gateway: <ip>, DHCP/NAT owner
- AP/router 1: <ip>, AP/bridge, role
- AP/router 2: <ip>, AP/bridge, role

Wireless:
- 5 GHz: <mode>, <channel>, <bandwidth>, device policy
- 2.4 GHz: <channel>, <bandwidth>, device policy

Security/features:
- Off: <features>, reason
- Optional: <features>, when to enable

Validation:
- Client IP/gateway: <result>
- Ping: <loss/latency>
- PHY/channel/rate: <result>

Remaining improvements:
- placement
- DHCP reservations
- ISP or gateway limitations
- client roaming habits
```
