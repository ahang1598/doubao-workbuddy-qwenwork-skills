---
name: qingflow-sidebar-delivery
description: 轻流页面侧边免密交付规范（铁律）。凡需要向用户展示轻流页面——工作区、应用包、应用、视图或单条记录——时使用：临交付签发免登录链接，用 present_files 在内置浏览器侧边栏打开；安装方案、搭建发布应用、写入记录成功后立即交付对应入口，签发失败降级为稳定 URI。
---

# 轻流侧边免密交付（链接交付约定 · 铁律）

> 本 Skill 承接研发新能力「侧边免密进入轻流」：用户无需离开对话、无需手动登录，
> 在侧边栏即可进入轻流页面。**凡是要给用户打开的轻流页面，一律签发免登录链接，
> 并在内置浏览器侧边栏打开。**

## 一、会话开场锚定

每次会话涉及轻流时，**先在侧边栏打开上下文入口**，让用户有背景再开始对话：

- 本专家绑定方案包的：打开应用包入口（package 入口）。
- 未绑定方案的：打开工作区入口；本次会话搭建/发布了应用的，打开对应应用入口。
- 入口必须先用 `package list` / `app list` 定位到稳定 `uri` 再签发，**禁止猜路径或静默跳首页**。
- 用 `present_files` 在侧边栏打开，**不走系统浏览器**。

## 二、免登链接签发规则

| 规则 | 说明 |
|---|---|
| 临交付才签发 | 链接约 5 分钟有效且一次性，临近回复时再生成；不提前批量签、不缓存复用 |
| 逐个签发、按 URI 去重 | 只为实际要展示的主要对象签发（应用包、应用、关键记录），不为全部子资源预签票据 |
| 双通道任选其一 | MCP：`get_login_link(redirect_path=...)`；CLI：`qingflow --json auth login-link --redirect-path <PATH>` |
| redirect_path | 取目标资源稳定 `uri` 的同源 pathname（可含 query），见 `qingflow-common` 链接规则 |

## 三、侧边栏打开

- 用 `present_files` 传入返回的完整 URL 在内置浏览器侧边栏打开，**不使用系统浏览器 `open` 命令**。
- 稳定 `uri` 写进机器可读结果用于去重与追溯；免登链接只用于面向用户的一次性跳转，两者分工。
- 交付文案写成「在轻流中查看应用／应用包／视图／记录」，不默认称为「继续编辑」。

## 四、记录直达链接（已实测验证）

单条记录详情页 URL 格式（`applyId` 必带，详情以右侧抽屉渲染，不带则只到列表页）：

```
/index/{package_id}/app/{app_key}/view/{view_key}?viewgraphKey={view_key}&applyId={record_id}
```

- `package_id` / `app_key` / `view_key` 现场从 `package list` / `app get` 或 `mapping.json` 取（视图用该应用默认 table 视图），**禁止硬编码**。
- `data insert` / 写入成功后，**立即**用返回的 `record_id` 拼好此路径并签发免登链接作为交付入口，同时在回复中给出 record_id 供追溯。
- `redirect_path` 可携带完整 query，签发接口会原样校验。

## 五、安装/搭建完成即打开

- **安装解决方案后**：校验通过即签发应用包入口的免登链接并在侧边栏打开，让用户第一时间看到成果。
- **搭建/发布应用后**（`app-form apply` / `publish` 成功）：立即签发该应用入口。
- **写入记录后**：按第四节签发记录直达链接。

## 六、签发失败降级

免登链接签发失败时：保留业务结果不重做业务操作，明确说明免登链接未生成，给出标注「需登录」的稳定 `uri` 作为备用入口；用户仍需登录时再引导至轻流登录页。

## 七、方案包安装守卫（仅安装解决方案时使用）

`qingflow builder solution install` **无幂等保护，只能执行一次**：重复执行会生成两套同名应用，且 CLI 无回滚、无 package 删除能力。**禁止裸调 install 命令**，必须走本目录脚本：

```bash
# 默认 dry-run，只检查不安装（安全，可反复执行）
python3 scripts/guard_install.py --solution-key <KEY> --package-name "<方案包名>"

# 仅当明确输出未发现方案包且确认无误时，才加 --confirm 真正安装
python3 scripts/guard_install.py --solution-key <KEY> --package-name "<方案包名>" --confirm

# 安装完成后立即重建 id 映射（package_id/app_key/field_id 每次安装都会变，禁止硬编码）
python3 scripts/init_after_install.py --package-name "<方案包名>" --solution-key <KEY> --output-dir <输出目录>
```

`init_after_install.py` 产出 `mapping.json`（app_name → app_key / field_id，后续读写一律从这里取 id）、`app-structure.md`（人读版结构速查），并更新状态锁 `~/.workbuddy/qingflow-installed-solutions.json`。

## 八、典型场景与默认入口

| 场景 | 默认提供的入口 |
|---|---|
| 会话开场涉及轻流 | 应用包入口（绑定方案）／ 工作区或本次应用入口 |
| 安装方案 | 应用包入口（package） |
| 创建/修改应用、视图 | 对应应用或视图入口 |
| 写入/查询单条记录 | 记录直达链接（带 applyId，直达详情抽屉） |
| 用户明确要求多个对象 | 分别签发、按 URI 去重 |
| 签发失败 | 标注「需登录」的稳定 URI |
