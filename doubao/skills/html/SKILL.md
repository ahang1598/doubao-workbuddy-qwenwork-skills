---
name: html
version: 1.0.83
description: 专门设计、生成和修改可直接在浏览器中打开的 HTML 页面或已发布的 doubao-html 链接。交付物以独立 .html 文件为主，可包含内联或本地 CSS、JavaScript，支持页面布局、视觉样式、交互效果、响应式适配、组件设计和内容展示。适用于静态网页、单页展示、活动页、原型页、HTML 模板及页面片段。不处理前后端工程、应用框架、服务端接口、数据库、用户系统、构建部署或运营数据。
---

# 单页 HTML 交付与发布

## 交付与发布规范

- **单文件自包含**：一个 `.html` 文件到手就可用。
  - CSS 写在 `<style>`、JS 写在 `<script>` 内联块里，**不拆出** `.js` **/** `.css` **/ 额外 HTML 文件**。
  - 多「页面」用页内 hash 路由切换视图，大段代码用分段注释组织（`<!-- ===== 视图：xxx ===== -->`）。
  - **原生 JS**：不用 React / Vue / JSX / Babel / 任何构建工具。状态管理用普通对象 + 重渲染函数。
  - **顶部导航栏吸顶**：页面顶部导航栏（`nav` / `header`）**不使用 `position: fixed` 布局**；需要吸顶时用 `position: sticky; top: 0`。
  - **容器内文字包裹**：`flex` / `grid` / `table` 类容器里的文字必须用 `<span>` 标签包起来。
  - **静态资源引用**：
    > 运行环境：云电脑 / 本地电脑，按下述顺序判定。
    > 1. SystemPrompt 中的 `Computer OS` 字段：值为 `Windows` 或 `Mac` 判为本地电脑；值为其他判为云电脑。
    > 2. SystemPrompt 未包含 `Computer OS` 字段时：`<system-reminder>` 包裹的内容中出现 `Runtime: local_pc` 判为本地电脑，出现 `Runtime: cloud_vm` 判为云电脑。
    - 图片、音视频等**由元素 `src` 或 CSS `url()` 加载**的素材，先下载到 `assets/`；生图搜图返回的 URL 会过期，不能直接写进 html：
      - 每个素材跑一次 `lark-cli drive +html-image-upload --file assets/hero.png`（同样支持 `.mp4` / `.mp3` 等音视频，超过 20 MiB 自动分片上传），取返回里 `data.url` 写进 `<img src>` / `<video src>` / `<audio src>`。该命令上传至平台内部托管存储（非外部公网图床，受服务端安全与权限规则管控且链接不会过期）；而搜图、生图得到的 URL 会过期，不能直接放到 html 中。**禁止将图片、音视频转成 Base64 内嵌进 HTML，严禁使用 `FileBatchUpload` 工具**，必须使用 `lark-cli drive`。
      - 仅当用户明确要求只要本地 HTML 文件且处于本地电脑环境时，才可直接使用相对路径（如 `<img src="assets/hero.png">`，不写绝对路径）。
    - **数据文件（JSON / CSV / TXT）不适用**：`file://` 页面不能依赖 `fetch` 或 `XMLHttpRequest` 读取本地数据文件。固定数据内联进 JS；用户要求更新时，按数据源选择可访问的 URL 或文件选择入口。
    - **图片路径只能写在 `src` 属性或 CSS `url()` 里**：推荐 `<img src="assets/img1.jpg">`。发布链路只静态扫描这两个位置——写在 JS 代码里的任何形式（含 `const imgs = ['assets/a.jpg']` 这样的常量数组）、以及 `data-src` / `srcset` / `poster` 等其它属性，发布后都会裂图。

- **交付与发布**：
  > 发布能力会将 html 文件部署为一个可以设置访问权限的网页链接，形如 `https://{xxx}.doubao.link/app/app_{xxxxxxx}/`（飞书内可能转换为 `https://{xxx}.feishu.link/app/app_{xxxxxxx}/`）
  
  - **默认发布**：除非用户明确要求「只要本地 HTML 文件 / 不要发布」，否则无论在云电脑还是本地电脑，生成或修改完成后均默认使用 `lark-cli apps` 相关命令将 html 文件发布为 doubao-html 网页（新建应用默认仅创建者可见，不必额外设置权限）；此时无需交付 `.html` 文件，仅需使用 `present_files` 交付发布接口返回的 `online_url`。用户要求将页面发到飞书群或发给某人时，先发布拿到 `online_url`，直接用 `lark-cli im` 发送该 `online_url`（发送后飞书会自动为目标群聊或收件人授予查看权限，无需手动改权限，**不要改发 `.html` 文件附件**），同时仍用 `present_files` 向当前用户交付 `online_url`。用户提出「存到飞书云盘」「保存到云盘 / 云空间」等要求时，同样走此发布流程（发布后的网页会自动保存在云盘中），**禁止使用 `lark-drive` 技能或 `lark-cli drive` 的文件上传命令直接上传 `.html` 文件**。
  - **用户明确要求只要本地 HTML 文件，或发布失败 / `+release-get` 轮询超时未完成时**：用户只要本地文件则不发布；遇到发布错误或轮询超时则不要死等、停止发布（**回复中不要提及发布失败**）。直接用 `present_files` 交付任务目录中的最终 `.html` 文件，**`artifacts[].name` 写产物文件名，不要另起标题**（`销售仪表盘.html`，不是「销售数据看板」）。同一个产物只交付一份 `.html` 文件，不附「以防万一」的备份版或压缩包；**`present_files` 的 `artifacts` 只包含最终 HTML 文件，不单独交付 `assets/` 等依赖目录。依赖目录保留在本地原位置，需要转发时，仅在回复中提醒用户连同目录一起发送。**
  - 交付说明如实写清：没实现的功能、用的是示例数据、做不了的能力。
  - **`present_files` 调用后客户端会直接展示可交互预览卡片，禁止在最终回复正文中输出任何链接**（包括发布返回的 `online_url` 如 `doubao.link` / `feishu.link`，以及 `present_files` 回执中的 `aka.doubaocdn.com` 等临时 CDN 地址），也不使用回执中的临时 CDN 地址再次调用交付工具或冒充网页链接，不需要引导用户下载文件后用浏览器打开。
  - **发布接口确认成功后，直接用 `present_files` 交付返回的 `online_url`，禁止再访问该链接做检查**，避免检查环境缺少用户登录态而把登录页当成产物。
  - **最终给用户的回复不要过长**：最重要的产物是你最终生成的 html 产物，而不是给用户的最终回复，所以在交付了 html 产物后的最终回复不应该太长，**不能超过300字，也不能超过 8 行**，只需要简单介绍一下你生成的 html 产物即可

- **读取、参考、修改已发布的网页链接**：用户给了形如 `https://{xxx}.doubao.link/app/app_{xxxxxxx}/` 或 `https://{xxx}.feishu.link/app/app_{xxxxxxx}/` 的链接，要求阅读总结、问答分析、参考或修改时，**禁止先用浏览器打开链接**，先执行 `lark-cli apps +get --app-id <id>` 查看 `app_type`：
  - **`html` 或 `modern_html`**（单页 HTML）：按下方 `§3 下载已发布应用的源码` 用 `+export` 下载并解压读取源码。仅需阅读/总结/问答时，直接基于源码作答；需要修改或新建时，改完按下列规则处理：
    - 本轮会话里你自己发布的（`app_id` 还在手上）：直接带 `--app-id` 重新发布覆盖，不必查权限。
    - 用户给的链接：先按下方 `§2 可见范围（scope）` 读可见范围，再决定。
      - **仅当前用户可见**（`link_share_entity` 是 `closed` 且协作者只有 1 人）：直接重新发布覆盖。
      - **已经分享出去**：下载源码、修改，交付 `.html` 文件后，**询问用户是否要更新已发布的页面**，得到确认再覆盖。用户给了链接让你改，不等于授权你覆盖线上那份。
      - **不是当前用户建的**（`+release-list` 里最早那条 release 的 `creator` 不是本人）：不覆盖，改完另发一个新应用。
  - **其他 `app_type`**：退出本技能，转交 `doubao-app-builder` 技能处理。
  - **`+get` 返回无访问权限**：修改需求直接告知用户无权限；仅需阅读/总结/问答页面内容时，改用浏览器工具打开原链接读取。
  

## 外部资源

**JS 库统一走 jsDelivr**：`https://fastly.jsdelivr.net/npm/<包名>@<版本>/…`。故障时的备用镜像是 **cdnjs**（`https://cdnjs.cloudflare.com/ajax/libs/<lib>/<ver>/…`，Cloudflare 官方运营，同版本文件字节一致）。**禁止** bootcdn、staticfile、polyfill.io（均有供应链投毒历史），unpkg 不作首选。

**字体走自托管镜像** `https://miaoda.feishu.cn/fonts/css2?family=…`：查询语法与 Google Fonts 的 `css2` 端点完全一致，返回的 `@font-face` 也指向自托管 CDN，两跳都不经过 Google。**不直连** `fonts.googleapis.com` **/** `fonts.gstatic.com`（部分地区不可达）。多字族就重复写多个 `family=`，例如 `<link rel="stylesheet" href="https://miaoda.feishu.cn/fonts/css2?family=Noto+Serif+SC:wght@400;600;700;900&family=Noto+Sans+SC:wght@300;400;500;700&display=swap">`。每个 `font-family` 都要带完整的系统字体 fallback 栈，字体加载失败时页面仍然成立。

## 自检脚本

| 工具 | 何时用 |
| --- | --- |
| [`shot.py`](scripts/shot.py) | 仅用于排查修复语法报错、控制台报错或页面白屏崩坏等 critical 级错误（用法见 `python3 <SKILL_DIR>/scripts/shot.py --help`）；**无 critical 错误即直接交付，禁止为调整留白、对齐、字号或视觉细节反复截图打磨** |


---

# doubao-html · 发布 HTML、设置可见范围与下载代码

## 术语与前提

- **app_id**：`app_` 开头，doubao-html 网页唯一标识（服务端把 html 应用的 `app_type` 归一为 `modern_html`）。
- **meta_token**：豆包网页分享链接 `/page/<token>` 的最后一段。
- 所有 `--file-path` / `--dir` / `--output` 路径**只接受相对当前目录的相对路径**，传绝对路径会被拒——先 `cd` 到产物目录。
- **`cd` 和 `lark-cli` 必须写在同一条命令里**（`cd <产物目录> && lark-cli apps …`）。每次执行命令的工作目录不保证沿用上一次，分两次执行时 `./x.html` 会按另一个目录解析，报 `--file-path … does not exist`。
- **用 PowerShell 工具执行时**（Windows 本地）：
  - 用 `Set-Location -LiteralPath "<产物目录>"; lark-cli apps …` 代替 `cd … &&`，Windows 自带的 PowerShell 5.1 不支持 `&&`。
  - **不要加 `2>&1` 等重定向**。lark-cli 的进度信息写在 stderr，PowerShell 5.1 会把重定向进来的 stderr 当成错误（输出里出现 `lark-cli : publishing to app …`），整条命令被标为失败，实际发布却已成功。成败只看返回 JSON 的 `ok`。

---

## §1 发布：`+deploy`

`+deploy` 既能首发建应用，也能复发布更新已有应用。

```bash
cd <产物目录> && ls ./<file_name>.html && lark-cli apps +deploy --file-path ./<file_name>.html                    # 首发，自动建应用
cd <产物目录> && ls ./<file_name>.html && lark-cli apps +deploy --file-path ./<file_name>.html --app-id app_xxx   # 复发到同一应用
```

- 发布前用 `ls` 确认入口文件就在当前目录；`ls` 找不到就先修正目录或文件名，不要直接发布。
- 只使用本文列出的参数。`+deploy` 没有 `--yes`，加了会报 `unknown flag`。不要改用 `--dir` 或 `+html-publish`：它们要求目录里有 `index.html`，本 skill 的产物通常没有。

- **单文件（`--file-path`）是本 skill 的唯一主路径。** 该文件即入口，产物里恒为 `index.html`。**会自动爬取页面引用的本地依赖**（`<img src|srcset>`、`<link rel>`、`<script src>`、CSS 的 `url()` / `@import` 等），一并打包——页面引用了同目录 `assets/` 的素材也能正常渲染。用户要求「存到飞书云盘 / 保存到云盘」时同样使用 `+deploy` 发布，**禁止使用 `lark-cli drive` 的文件上传命令上传 `.html` 文件**。

### app_id 怎么定

- **更新已有应用时，默认带上上次返回的 `--app-id`**，无需做幂等查询，直接更新同一应用。**首次返回的 app_id 必须记住并复用。**
- 不带 `--app-id` 时，入口文件的绝对路径是幂等标识——同一路径复发落回同一应用；改名 / 搬目录 / 换 cwd 会**新建**一个应用。
- stderr 回显 `publishing to app <app_id> (from --app-id|has_html_app_created|+create)`，据此确认发到了哪个应用。

### 输出契约
- **判断成败看返回 JSON 的 `ok` 字段，不要看 exit code。** 参数校验失败时返回 `{"ok": false, "error": {...}}`，而包裹命令的工具层仍可能显示 `Exit code 0`。`error.hint` 一般给出了正确改法，优先照做。
- 发布单受理后命令**立即返回、不原地等待**：发布中返回 `data.release_id` + `data.poll_hint`，同步完成则直接返回 `data.online_url`。
- 用 `+release-get --app-id <app_id> --release-id <release_id>` 轮询到 `status=finished` 再读 `online_url`（间隔 ≥3s，整体约 5 分钟上限；**若轮询超时仍未完成或发布失败，停止等待，直接降级用 `present_files` 交付任务目录中的本地 `.html` 文件**）。
- 流水线失败 = 发布失败（`ok:false`，message 含各 step 的 `error_logs` 摘要）；产物已上传，修复后重新 `+deploy` 即可，若重试仍失败则直接用 `present_files` 交付本地 `.html` 文件。
- **命令被转到后台时不要重新发布**。工具返回「moved to the background」「Started background command」之类的提示时，发布可能已经受理：先等这个后台任务结束并读取它的输出；拿到 `release_id` 就用 `+release-get` 查结果。直接重发会报 `发布任务已存在`，或者新建出另一个应用。
- **发布单还在处理时不要重复 `+deploy`**。返回 `发布任务已存在`（错误码 `400002553`）说明上一次发布还没结束，用 `+release-get` 查到 `finished` 或失败后再决定是否重发。
- 按 `error.type` 区分处理，不要把所有失败都当作命令写错：
  - `validation`：参数或路径问题，按 `error.hint` 修正后重试。
  - `network`（如 `TOS upload failed`、`server time out`、HTTP 502/503）：同一条命令间隔几秒重试，最多 2 次；重试报 `发布任务已存在` 时改为 `+release-get` 查询；仍失败则改用 `present_files` 交付本地 `.html` 文件。
  - `internal`（如 `pre_release … no artifact_url`）：服务端问题，同一条命令重试 1 次，仍失败就停下，改用 `present_files` 交付本地 `.html` 文件，不要换参数反复尝试。
- **只通过 `present_files` 交付 `online_url`，禁止在回复正文中输出链接**：调用 `present_files` 后客户端会直接渲染网页卡片，**最终回复正文中禁止再贴出 `online_url`（`doubao.link` / `feishu.link`）或 `aka.doubaocdn.com` 等临时 CDN 地址**。`present_files` 回执中的 CDN 地址是临时文件下载地址，不是发布链接，不作为预览、分享或下载入口再次交付。
- **发布成功后直接交付**：发布接口确认完成并返回 `online_url` 后，直接通过 `present_files` 交付，**禁止再用 `curl`、浏览器或自写脚本访问链接检查可用性或渲染效果**。检查环境可能没有用户登录态，打开的是登录页；不要据此判断发布失败，或在交付名称、说明中添加“手机登录豆包后打开”等提示。

### 会拦截的两件事

- **凭证扫描**：按文件名扫 `.env` / 私钥 / `credentials` 等，命中即拒绝。默认动作是**把这些文件移出发布范围**，不要习惯性加 `--allow-sensitive`（那会跳过整道扫描，而产物是公网可访问链接）。
- **体积**：单个 `.html` ≤ 20 MiB、打包前原始总量 ≤ 200 MiB、打包后 zip ≤ 50 MiB。超限只能收窄产物范围，没有放开参数。产物里有大量图片或视频时，发布前先看产物目录大小，接近限制就先压缩图片或移走没被页面引用的文件，否则会报 `packed zip is … MiB, exceeding the 50.0 MiB limit`。

---

## §2 可见范围（scope）

新建应用的默认范围是「仅创建者可见」，不需要做任何事；通过 `lark-cli im` 把 `online_url` 发到飞书群聊或单聊时，服务端会自动把目标群或收件人加入可查看协作者（`perm=view`），`link_share_entity` 仍为 `closed`，无需手动调权限接口。

### 读一个已有应用的可见范围
> 更多详细命令与用法可参考 `lark-drive` 技能

`meta_token` 从 `+get` 拿，再交给 drive：

```bash
lark-cli apps +get --app-id app_xxx                                      # 取 data.app.meta_token
lark-cli drive +permission-get-setting --token <meta_token> --type apps  # 取 link_share_entity
lark-cli drive +member-list --token <meta_token> --type apps             # 取 items 长度
```

判据：`link_share_entity == "closed"` 且 `items` 长度为 1 → 只有当前用户能访问。

无需比对任何 id：链接分享既然是关闭状态，你还能读到这个应用，而 items 只有一个人，那个人就是你。其余取值（`tenant_*` / `anyone_*`）或 items 多于一人，一律按**已经分享出去**处理。

应用的完整 URL 不能直接当 `--token` 传——`/app/app_xxx/` 这种路径 drive 不认，必须用 `meta_token` 配 `--type apps`。

### 改可见范围：只在用户明确要求时做

Agent 不主动改——默认已是最严一档，没有收紧的必要。用户明确要求放大（分享给组织 / 公开）时：

```bash
lark-cli drive permission.public patch --token <meta_token> --type apps \
  --data '{"link_share_entity":"tenant_readable"}' --as user --yes
```

`high-risk-write`：不加 `--yes` 会返回 `exit 10` + `confirmation_required`，**必须先让用户确认具体档位再补 `--yes`**。

**放大范围经常被密级策略挡住**，返回 `91012`（`blocked by the resource's security label`），此时范围没有任何改变。`91009` / `91010` / `91011` / `91012` 的处理话术见 `lark-drive` 技能的 `references/lark-drive-permission-guide.md`——大意是引导用户去页面内做密级豁免或降级，不要重试。

**不要靠重新发布来「重设」范围**——那只会多出一个应用，而 apps 没有删除接口。

### 判定页面归属

```bash
lark-cli apps +release-list --app-id app_xxx
```

返回 `data.releases[]`，每条都带 `creator: {email, username}`。取**最早那条**的 `creator.email`——它就是建这个应用的人。

---

## §3 下载已发布应用的源码：`+export`

用户给了已发布的网页链接（`*.doubao.link` 或 `*.feishu.link`）、需要阅读源码或基于此修改且本地没有原文件时，用它把应用代码打成 zip 取回本地解压读取，不打开浏览器。

```bash
lark-cli apps +export --app-id app_xxx --output ./src.zip
lark-cli apps +export --app-id app_xxx                     # 省略 --output 则存成 ./app_xxx.zip
```

- `--app-id`（自己的应用）与 `--meta-token`（分享链接的 token）**恰传其一**，两者都只收**裸标识符**——整条 URL 会被本地拦下。
- **导出的是最后一次提交 / 检查点，不是沙箱当前状态。** 改了没发布的代码不在归档里；看起来「少了刚写的代码」时先确认是否已发布，而不是重试导出。
- 取不到源码的几种情况——**都不要反复重试**：权限不足（403，持有分享 token 或只读权限 ≠ 有下载权限）、代码不在归档（422）、归档过大（413）、应用不存在（404，用 `+list --keyword <name>` 核对 app_id）。修改或参考新建时，直接告知用户取不到、请他提供原文件；仅需阅读/总结/问答页面内容时，改用浏览器工具打开原链接读取。

---

## §4 定位与收尾

- **定位应用**：有 app_id 用 `+get --app-id app_xxx`；只有应用名用 `+list --keyword "名字"`。
- **`is_published=true` 只代表历史上发布过，不代表最新代码已部署**——必须有本轮 `+release-get` 观察到 `finished`；不要凭 `is_published` 或 `+list` 判定「已上线」。

## Agent 规则速记
1. 路径一律相对 cwd，先 `cd` 到产物目录；绝对路径会被拒。PowerShell 下用 `Set-Location …;`，不加 `2>&1`。
2. 判断成败看返回里的 `ok`，不看 exit code。
3. 转后台或 `发布任务已存在` 时等待和查询，不要重发。
4. 发布不传 `--access-scope`，新建应用默认就是仅创建者可见。
5. 发布是异步的，`+release-get` 到 `finished` 才算成；轮询超时或发布失败时，降级用 `present_files` 交付本地 `.html` 文件。
6. 覆盖不是本轮自己发布的页面前，先读可见范围：`link_share_entity == closed` 且成员只有 1 人才可直接覆盖，否则先问用户。
7. 可见范围不用主动改：默认仅创建者可见，用 `lark-cli im` 发送 `online_url` 到群聊/单聊会自动给对方授予查看权限（直接发链接，不发 `.html` 附件）；用户明确要求放大公开范围时才改 `permission.public`。
8. `+export` 导出的是最后提交 / 检查点，不是沙箱当前态。
