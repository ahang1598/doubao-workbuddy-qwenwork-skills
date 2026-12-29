# 历史本地工程发布规则（遗留）

> ⚠️ **本文只用于已通过主 `SKILL.md` 硬门控核验的历史本地前端工程 / `FRONTEND` 应用重新发布。** 禁止用于新需求；新增应用统一由 `app_builder_agent` 创建为 `fullstack`，不适用本文的历史工程发布流程。

把历史本地工程产物发布到妙搭平台。**产物托管形态**：代码留在本地，产物上传平台，由平台负责分发与路由。

## 何时读本文

**默认不发布。** 历史工程维护完成后，先按 [`webapp-develop.md`](webapp-develop.md) 启动本地服务并交付预览地址；只有用户明确要求发布 / 托管 / 拿线上可访问链接时，才读本文并执行发布。

**用户开口让你发布已核验的历史应用，即构成发布授权**，不用再问要不要发；但 `app_id` 不是当前工程 / 本会话明确写入时，必须先按第八节确认目标，防止覆盖别人的线上应用。

🔴 **说「重新发布」「再发一次」就真的再发一次**，哪怕这一轮没改过代码。发布读的是磁盘上的当前文件，不是对话记忆；但发布前必须确认当前目录对应正确的历史 `app_id`。

发布有两条路：用户可以自己在预览界面点发布按钮，也可以在历史本地工程中使用本文命令发布。用户说他自己发时不要抢；新增 `app_builder_agent` 应用不适用本文命令。

🔴 **`app_builder_agent` 产物不走本文**：云端 `fullstack` 产物在它的沙箱里，当前 agent 没有对应工程代码和发布凭据；用户问发布时，告知其在妙搭开发页面点击「发布」。已有云端应用的编辑与状态查询走 `app_builder_agent` + `app_id`，也不要用本文命令发布。

**改可用范围 / 访问权限、导出应用代码不在本文**，见 [`../app-manage.md`](../app-manage.md)。

> 运行时命令事实以 `lark-cli apps <命令> --help` 为准，本文写的是流程与协议，命令签名以 CLI 自述为准。

---

## 一、先判断：你的产物走哪条路

🔴 **先认产物是什么，再去看有没有 `spark.json`。** **别照着下表最后一行判成「发不了」**——它说的是 webapp 工程。

| 产物 | 怎么发 |
|---|---|
| **历史前端工程**，`spark.json` 的 `stack` 是 `react-standard-webapp`（官方历史模板） | ✅ **直接发**，跳到第六节；**但工程里有本地资源文件时先过第四节**（见下方例外） |
| **webapp 工程**，有 `spark.json` 但 `stack` 是 `custom-*` | ⚠️ 先过一遍第三节的清单，缺什么补什么 |
| **webapp 工程**，没有 `spark.json` | ❌ 先按第二、三节改造，写出合规的 `spark.json` |

官方模板能直接发，是因为它的 `vite.config.ts` 和构建脚本已经把协议要求的东西都实现好了（base path 注入、CDN 前缀、routes.json 生成）。**其他工程要自己补上这些**——平台不会替你猜。

⚠️ **一条例外，官方模板也躲不掉**：工程里只要有靠 dev server 加载的本地资源文件（用户给的 csv / xlsx / json、pdf、本地字体等），**无论用不用官方模板都要过第四节**。模板替你处理的是构建配置，不会替你检查「你把文件放对地方了没有、路径写对了没有」。

---

## 二、webapp 工程发布配置

`+deploy` 靠 `spark.json` 知道「产物在哪、要不要构建」，**没有这个文件就发不了**。标准 JSON（不是 JSONC、不是 TOML），放在项目根：

```json
{
  "stack": "custom-webapp",
  "dev":   { "command": ["npm", "run", "dev"], "port": 31207 },
  "build": { "command": ["npm", "run", "build"], "output": "dist" }
}
```

| 字段 | 必填 | 说明 |
|---|---|---|
| `stack` | ✅ | 自定义工程一律填 `custom-webapp` |
| `dev.port` | ✅ | 本地 dev 端口，**填你这次实际起服务用的那个**（示例里的数字只是占位，别照抄）。`+deploy` 要靠 `GET localhost:<port>/spark.json` 验证身份（见 §6.0），**不写发不了**（除非 `--no-verify`） |
| `dev.command` | ⬜ | 本地启动命令，缺省回退 `npm run dev` |
| `build.command` | ⬜ | 构建命令 argv 数组。**不写 = buildless**，跳过构建直接打包产物目录 |
| `build.output` | ⬜ | **同源产物目录**，缺省 `dist/output`；纯静态项目常填 `"."` |
| `build.output_cdn` | ⬜ | CDN 产物目录，不写就是全同源（够用，别为了写而写） |
| `app.id` | 发布前 ✅ | **从已核验的历史应用查询 / 链接 / 原工程配置中确认后写回**（见 6.1 第②步），没有它发布过不去；不得为新需求新建 frontend 应用 |
| `app.online_url` | ❌ | 状态区，发布成功后由 CLI 回写——见第七节，不要手工编辑 |

三个 `build` 字段互相正交：`command` 的有无只决定跳不跳构建，**不改变目录字段的含义**。

下面这份最小声明只给**用户已有的、要靠 dev server 跑起来的手工工程**：

```json
{ "stack": "custom-webapp", "dev": { "command": ["npx","serve","-l","24680"], "port": 24680 }, "build": { "output": "." } }
```

`dev.port` 省不掉——发布时要靠它验证本地自描述端点。这里的 24680 同样是占位，换成你实际起服务的端口，两处保持一致。

---

## 三、webapp 工程：改造到符合协议

官方历史模板工程这些都已经做好了，**跳过本节**。手工补齐的、或用户已有的工程要自己补上——平台不会替你猜。

### 3.1 构建期要消费两个环境变量

发布时平台在执行 `build.command` 前注入：

| 变量 | 含义 | 工程侧义务 |
|---|---|---|
| `MIAODA_CLIENT_BASE_PATH` | 应用根路径（形如 `/app/app_xxx`） | 客户端路由 base **必须**设为该值，**不许**自己拼接推导；缺省回退 `/` |
| `MIAODA_RESOURCE_CDN_PREFIX` | CDN 前缀 | 声明了 `build.output_cdn` 时静态资源必须带此前缀；缺省回退 base path |

**两个都必须有回退**——本地不带环境变量时 `dev` 和 `build` 也要能跑通。除这两个之外不要假设任何其他 `MIAODA_*` 变量存在（平台不注入 `MIAODA_APP_ID`）。

### 3.2 产物目录要满足的约束

`build.output` 指向的目录：

- **至少一个 `.html`**，SPA 入口必须叫 `index.html`
- **要有 `routes.json`**（见 3.3）
- 其余静态文件（favicon、数据 JSON、图片）随意放，按相对路径直出，页面可同源 fetch
- `routes.json` 是保留文件名，不要拿它当业务文件

`build.output_cdn` 指向的目录会推 CDN、**公网匿名可达**，只放内容寻址（带 hash 文件名）的 JS / CSS / 字体 / 图片，**不许放任何含敏感信息的文件**。

### 3.3 `routes.json`

声明应用全部页面路由，位置 `<build.output>/routes.json`。它是**运行态安全扫描的输入**（平台按路由遍历页面），**漏报即漏扫**。

```json
[
  { "path": "/", "file": "index.html", "name": "首页" },
  { "path": "/orders/:id" }
]
```

- 顶层必须是数组，`path` 以 `/` 开头且**不带** base 前缀、必须去重
- `file` / `name` 可选；SPA 各路由通常都是 `index.html`，多页应用应当填对应文件
- 无路由的纯静态站可以是空数组 `[]`

生成责任：

- **声明了 `build.command`** → 由你的构建过程产出，必须跟实际路由一致
- **buildless** → CLI 打包时扫描 `.html` 文件树自动生成（`foo/index.html → /foo`）；工程自带 `routes.json` 时 CLI 不覆盖

路由要用字面量声明，**动态拼接出来的路由扫不到**。

### 3.4 最高频的翻车点：裸根路径

```html
<!-- ❌ 本地能跑，上线 404 -->
<script src="/assets/main.js"></script>
```

构建期静态引用（HTML 的 `<script src>` / `<link href>`、CSS 的 `url()`）**不许出现裸根路径**——资源在 CDN 目录就带 `MIAODA_RESOURCE_CDN_PREFIX`，在同源目录就指向应用根路径。

🔴 **运行时引用同样不许**（代码里的字符串，如 `fetch('/data.json')`、`<img src="/logo.png">`）。浏览器解析以 `/` 开头的 URL 时相对的是**域名根**，不是应用根——应用挂在 `/app/app_xxx/` 下时，`fetch('/data.json')` 打到 `https://host/data.json`，必然 404。一律用 base 前缀拼。

另外三条禁令：不许在代码或产物里硬编码 base（base 只能来自环境变量）；不许在 `/__runtime__/*` 保留路径下定义业务路由或文件；不许依赖平台注入的浏览器全局（`window.appId` / `window._userInfo` 等属平台内部实现，随时会变）。

### 3.5 改造完的自检清单

发布前逐条过：

- [ ] 零环境变量下执行 `build.command` 退出码为 0，`<build.output>/index.html` 存在（buildless 则目录里直接有 `index.html`）
- [ ] 注入 `MIAODA_CLIENT_BASE_PATH=/app/app_test` 和 `MIAODA_RESOURCE_CDN_PREFIX=https://cdn.example.com/x/` 再构建，HTML 里的 JS/CSS 引用带上了 CDN 前缀（声明了 `output_cdn` 时），bundle 内路由 base 是 `/app/app_test`
- [ ] HTML 里没有裸根路径静态引用
- [ ] 产物里没有未替换的模板占位符字面量
- [ ] **dev 下能读到的本地资源文件，构建后确实出现在 `build.output` 目录里**，且代码里的取用路径带 base 前缀（见第四节）

## 四、本地资源文件：开发态与发布后必须一致

**这一节是 webapp 工程的，用官方脚手架的也不例外**——模板替你处理的是构建配置，不替你检查文件放没放对、路径写没写对。

如果工程里有**靠 dev server 加载的本地资源**（用户给的 csv / xlsx / json、pdf 文档、本地字体等），发布前必须逐个确认它们线上也能读到。**dev server 能吐出来不代表产物里有这个文件。**

逐条核：

1. **在产物里**：手跑一次 `npm run build`，去 `build.output` 目录里**实际确认这些文件存在**——不是假设构建工具会拷贝，是打开目录看。构建工具只会拷它认的那个静态目录，放错地方的文件会被静默丢掉。

   ℹ️ 开发阶段那条「不用专门跑构建」在这里不适用：**有本地资源文件时，这是唯一需要你手跑一次 build 的场景**，因为 `+deploy` 内部的构建不给你看产物的窗口，而文件有没有被拷进去只能打开目录才知道。没有本地资源文件的工程照旧不跑。
2. **路径能命中**：代码里的取用路径用了 base 前缀，不是裸绝对路径。线上应用挂在 `/app/<appId>/` 下，裸 `/data/x.csv` 必然 404。
3. **没进 CDN 目录**：`build.output_cdn` 公网匿名可达，用户的业务数据放这里等于公开。除非确定可公开，一律放同源的 `build.output`。
4. **失败有兜底**：读不到 / 解析失败要有可见的错误态，不能白屏、也不能静默显示空列表——线上出问题时用户得知道是数据没读到。

以上四条都是**发布前**在代码里自查的，发布后不再重复（见第七节）。

---

## 五、静态资源：默认不用管，只有产物目录外的才手工传

将资源放入工程约定的静态资源目录，按第三、四节确认资源进入对应产物目录，且线上引用路径正确。

只有文件大到不适合随包（单个几十 MB 以上），或者用户明确要走文件存储时，才用手工上传：

- `lark-cli apps +file-upload --app-id <app_id> --file <相对路径>`（要先有 app_id），把代码里的引用换成返回的 `download_url`。**不要用 `+file-sign` 返回的 `signed_url`**——签名链接有有效期。
- **资源链接按 `app_id` 隔离**：不要跨应用复用 `download_url`，换应用发布时同一个文件要重传。

---

## 六、发布

### 6.0 🔴 前置门：dev server 必须在跑，且能吐出 `/spark.json`

⚠️ **本节只对 webapp 工程有效。**

`+deploy` 会去验证 **`GET localhost:<dev.port>/spark.json`**——这个端点不可达，发布直接失败。所以**发布前先确认本地 dev server 还开着**（正常交付流程里它本来就该在跑，见「交付与发布」的第一步）。

- **用官方模板不用做任何事**：模板已经内置了这个 `/spark.json` 自描述端点，起了 dev server 就有。
- **手工搭的工程要自己实现**：让 dev server 在 `/spark.json` 路径上伺服项目根的那份 `spark.json` 实时内容（不是拷贝一份静态副本——你把 `app.id` 写进去后要能立刻读到新值）。
- `spark.json` 的 `dev.port` **必填**，它就是这个端点的端口。端口以 dev server 终端实际输出的为准，被占用时会顺延。**正常流程里起服务那一步就该把它改成实际端口了**（见 [`webapp-develop.md`](webapp-develop.md)「交付与发布」）；走到这里才发现两边不一致，说明那步漏了。

**验证逻辑**：端点要可达，且它返回的 `app.id` 与本次部署目标一致。所以发布前**必须先把已核验历史应用的 `app_id` 写进 `spark.json`**（见 6.1 第②步）——漏了这步，端点吐不出 `app.id`，这道门就过不去。写完**不用重启 dev server**，端点伺服的是实时文件，迭代重发时身份比对自然通过。

🔴 **自查这个端点一律用 `localhost`，不要用 `127.0.0.1`**——vite dev server 默认只监听 IPv6（`::1`），IPv4 的 `127.0.0.1` 访问不通，会让你误判成「服务没起」而白排查一轮。

⚠️ **端点验证失败时不要顺手加 `--no-verify` 重试。** 先判断是哪种情况：

| 报错 | 说明 | 怎么办 |
|---|---|---|
| `the local self-description endpoint is unavailable` | dev server 没起，或端口不对 | 先把 dev server 起起来；确实是无头 / CI 环境才用 `--no-verify` |
| `dev server ... declares app X, but this deploy targets app Y` | **发错目录**，或那个端口上跑着别的项目 | 这是强信号，**停下告知用户**，绝不要用 `--no-verify` 绕过 |

### 6.1 核对已有应用、发布、查状态

下面只适用于**已核验的历史前端工程**的重新发布，不用于新需求。

```bash
# ① 若 spark.json 尚无 app.id，先按应用名查询已有 FRONTEND 应用
lark-cli apps +list --keyword "<历史应用名>"
lark-cli apps +get --app-id app_xxx -q '.data.app.app_type'   # 必须能确认 FRONTEND/frontend

# ② 🔴 把已确认存在的 app_id 写回历史工程的 spark.json —— 这一步不能跳，漏了发布过不去
#    { "stack": …, "dev": …, "build": …, "app": { "id": "app_xxx" } }

# ③ 发布（必须在含 spark.json 的历史项目根执行）
lark-cli apps +deploy --app-id <app_id>    # 目标明确时
lark-cli apps +deploy                      # 迭代重发，零参数，读 spark.json 里的 app.id
```

如果平台中查不到这个历史应用，或查询到的类型不是 `FRONTEND`，停止发布并回到主链路；不得改用其他应用顶替原目标。

🔴 **第②步是硬前提，不是可选润色。** `+deploy` 的前置门要拿 dev server 端点返回的 `app.id` 跟本次部署目标比对，`spark.json` 里没有 `app.id` 就比不上、直接失败。写完**不用重启 dev server**——端点伺服的是文件实时内容。

- **在哪执行就发哪个目录**：`cd` 到含 `spark.json` 的产物目录再跑 `+deploy`，目录内全部文件随包上传。**不要在工作区根目录、用户主目录、仓库根目录执行**——那会把整棵树打进去。
- 历史应用的 `app_id` 应来自 `spark.json.app.id`、用户提供的 `/app/<app_id>` 链接，或 `apps +list` / `apps +get` 的查询结果；发布前必须核对它与当前工程一致。
- `app_id` 以 `app_` 开头；`cli_` 开头的是飞书应用 ID，**绝不能**传给 `apps +*` 命令。
- **agent 来源标识**：豆包沙箱由环境自动注入 `LARKSUITE_CLI_AGENT_NAME=doubao_moa`，不用管。在其他环境手工执行时若缺少来源标识或上传凭据，应按错误提示补齐环境 / 授权，不得通过更换目标应用绕过；`pre_release kvs missing artifact_url` 若发生在历史应用上，先核查当前应用的发布凭据和目标 `app_id`，不得更换目标应用。
- `+deploy` 内部流程：取上传凭据与构建变量 → 执行 `build.command`（buildless 跳过）→ 校验产物 → 归一化打包 → 上传 → 触发发布。

**输出契约**（`online_url` 是唯一可信的线上地址来源，拿到当场记下）：

- 命令**受理后立即返回、不原地等待**。同步完成 → 直接返回 `data.online_url`
- 发布中 → 返回 `data.release_id`，用 `lark-cli apps +release-get --app-id <app_id> --release-id <release_id>` 轮询（间隔 ≥ 3s），`status=finished` 后读 `online_url`
- 🔴 **只有本轮轮询到 `finished` 才算发成了。** `is_published=true` 只代表这个应用历史上发布过，不代表你这次的代码已经上线——不要拿它或 `+list` 的结果当「已上线」的凭据。
- **流水线失败 = 发布失败**：exit 非 0，报错里带各 step 的 `error_logs` 摘要；产物已上传，修完重新 `+deploy`

**执行注意**：`+deploy` 含构建，可能跑几十秒。在有前台超时的环境里被转入后台**不是失败**——等命令真正结束、读到 JSON 结果再行动，**结果没读到前不要重复执行**。

---

## 七、发布之后：拿到地址、交给用户

🔴 **发布完成后不做任何检查**——不打开线上地址、不截图、不预览、不抓取页面验证功能。**发布命令返回成功就是成功**，把地址交给用户，这一轮到此结束。前面那些自查都是发布前在代码里做的，发布后不重复。

🔴 下面这段回写只对 webapp 工程

**字段分工**：`stack` / `dev` / `build` 是**声明区**（你写）；`app` 段是**状态区**，记录这个工程发到了哪个应用。

### `+deploy` 之后：CLI 会回写，你负责确认并交出地址

`app.id` 是你在发布前手写进去的（见 6.1 第②步）；**发布成功后 CLI 再回写 `app.online_url`**：

```json
{
  "stack": "react-standard-webapp", "dev": { }, "build": { },
  "app": {
    "id": "app_17d096r2xqp",
    "online_url": "https://bytedance.feishuapp.cn/app/app_17d096r2xqp"
  }
}
```

⚠️ 字段名是 **`app.online_url`**（不是 `app.url`）。`app.id` 供迭代重发时零参数 `+deploy` 找到目标应用。

你要做的两件事：

1. **确认回写生效**（webapp 工程）：读一遍 `spark.json`，`app.online_url` 有值。万一没写上（异常情况），用命令返回的 `data.online_url` 补进去——**以返回值为准，不要自己拼**。
2. **把这个 URL 交给用户**：用 `present_files` 交付这个链接（细则见下方「交付形式」）。

### 🔴 发布成功后，MUST 把线上地址交给用户

首次发布要发，迭代重发也要发；用户问了要发，没问也要发。发布成功却没把地址交出去，等于没发布。

#### 地址只能来自命令返回值，**严禁自己拼**

发布地址取命令返回的 `data.online_url`（发布中的情况，轮询到 `status=finished` 后再取 `online_url`）。**拿到就立刻记下来**，后面交付要用。

🔴 **严禁按 `app_id` 拼 URL**。域名不是固定的——同一个账号下既有 `bytedance.feishuapp.cn/app/<app_id>`，也有 `bytedance.aiforce.cloud/app/<app_id>`，还可能有别的。**拼出来的链接看着像真的，点开是错的**，这是本链路最容易骗过自己的一个错。

- ❌ `https://bytedance.feishuapp.cn/app/${app_id}` —— 凭 app_id 套模板拼出来的
- ❌ 从别的应用的链接改个 app_id 得到的
- ✅ 命令返回的 `online_url` 原样使用，一个字符都不改

**隔了很多轮、返回值已经不在手边时**：webapp 工程先读 `spark.json` 的 `app.online_url`（CLI 发布时已回写）

都拿不到就**如实告诉用户没取到线上地址**，让他到平台查看。**不要因为拿不到就去拼一个** —— 给错链接比说「没拿到」糟得多。

#### 🔴 交付形式：用 `present_files` 交付链接

发布成功后，**这一轮唯一要做的交付动作**是通过 `present_files` 工具把链接发送出来：`source` 填命令返回的 `online_url`、`name` 给短标题。

正文只用一两句讲清这是什么、做了哪些范围、有什么未实现项，**不要再重复贴一遍链接**——卡片本身就能点开。这一轮也不要再交付产物文件（`index.html`、工程目录之类），产物已经在线上跑着，传文件是把输入当结果交，还会多推一张卡片。

⚠️ **迭代重发后同样要重新交付一次**，哪怕线上地址跟上一轮一模一样——不能让用户回头去翻上一张卡片。

#### 可见范围是另一套东西

`+deploy` 只把产物推上去，**谁能打开这个应用它完全不碰**。发布后的 `online_url` 默认不是公开链接——匿名打开会跳飞书登录页。

🔴 **发布完的下一个问题多半就是权限**（「别人打不开」「怎么设成公开」）。那一刻**先读 [`app-manage.md`](../app-manage.md) 再回答**，别凭印象说「CLI 改不了，你去平台设置」——改得了。那边统一走 `drive` 域 + `meta_token`；放开到什么程度**由用户选，别替他定**。

---

## 八、安全与确认

- **敏感文件扫描命中时不要自动加 `--allow-sensitive` 重试。** 按文件名扫的是这一类：`.env` / `.env.*`、`.npmrc`、`.netrc`、`id_rsa` 等私钥、`*.pem` / `*.p12` / `*.pfx` / `*.keystore`、`credentials`、`service-account.json`（大小写不敏感）。默认动作是**把这些文件移出发布范围**——删掉，或者把 `--dir` 收窄到只含站点那一层。`--allow-sensitive` 会跳过整道扫描，而产物是公网可分享链接，**误放行等于把凭证发上公网**；只有确认这就是要公开的页面内容才用，用之前先问用户。`--dry-run` 命中同样非零退出，别拿它绕。
- **`app_id` 不是本会话拿到的**（来自历史文件、别人的仓库，或用户直接贴给你的）时，发布前把目标 app_id 告知用户确认——**发布会覆盖那个应用的线上内容**
- webapp 工程另外注意：`--app-id` 与 `spark.json` 记录不一致会被拒绝（防误发错目标），确要切换先更新 `spark.json`。
- 命令失败时转述 `error.hint`，不要把 JSON envelope 原样甩给用户。

---

## 九、常见失败

涉及 `spark.json`、dev server、构建产物、`routes.json` 的那几条只会在**历史 webapp 工程**上出现；发布凭据与流水线相关错误包括（`pre_release kvs`、`no publish target`、`release failed`）。

| 报错 | 处理 |
|---|---|
| `the local self-description endpoint is unavailable` | dev server 没起或端口不对——先起服务；确认是无头 / CI 才用 `--no-verify` |
| `dev server ... declares app X, but this deploy targets app Y` | 发错目录，或那个端口上是别的项目的 dev server。停下告知用户，别用 `--no-verify` 绕 |
| `missing the required dev.port field` | `spark.json` 里补 `{"dev":{"port": <实际端口>}}`，托管后平台要靠这个端点自描述 |
| `pre_release kvs missing artifact_url` | 历史应用的发布来源标识或上传凭据异常；先核对 `LARKSUITE_CLI_AGENT_NAME`、当前 `app_id` 与授权状态，按错误提示补齐后重试。不要新建 frontend 应用顶替 |
| `current directory is not a Miaoda app project` | 不在项目根，`cd` 到含 `spark.json` 的历史工程目录 |
| `no publish target` | 从 `spark.json.app.id`、应用链接或 `apps +get` 确认已有 `app_id`，写回 `spark.json` 后带 `--app-id` 发一次；查不到原应用时停止并回到主链路 |
| `artifact directory ... does not exist` | 有 `build.command`：先构建；buildless：确认 `build.output` 目录真的存在 |
| `routes.json is missing` | 声明了 `build.command` 的项目要由构建产出它（buildless 会自动生成，不会报这个） |
| `release ... failed`（带 `error_logs`） | 转述失败的 step 与关键错误，修完重新 `+deploy` |

**表里没有的报错照报错信息处理**：命令的 `error.hint` 优先转述，看得懂的自己修、修不了的把原文转述给用户，**不要凭猜测改产物**。体积、大小这类超限被拒时同理——把超限的是哪个文件、差多少如实告诉用户，删还是换由他定，别自己想办法压。

---

## 十、全栈与新增需求不走本遗留发布链路

本文的 `spark.json`、本地构建、`+deploy` 与 `+release-get` 只服务已核验的历史本地前端工程 / `FRONTEND`。

新增应用（包括需要数据库、后端 API、多人协作或服务端能力的应用）统一由 `app_builder_agent` 创建为 `arch_type=fullstack`。这类云端产物不能用本文命令发布；创建完成后，由用户在妙搭开发页面点击「发布」。

历史本地工程若新增真实服务端需求，不应在旧 frontend 工程里自行拼 Express 等外部服务并假设能通过本文托管；应作为新的 `fullstack` 应用需求回到主链路处理。
