# Local ready-made template library

Read this catalog before Local requirement intake when the user did not
explicitly ask to record a workflow. Select a template only when its site,
read/write behavior, required inputs, authentication boundary, outputs, and
completion semantics match the request.

## `xiaohongshu-search`

- Ecosystem Skill: `ecosystems/xiaohongshu/SKILL.md`. The main Skill routes
  matching natural-language requests to it automatically.
- Intent: search Xiaohongshu notes by keyword and return note information.
- Runtime: same-computer Local Direct browser workspace.
- Side effects: read-only.
- Required input: `keyword`.
- Optional input: `limit`, default `10`, range `1..20`.
- Authentication: reuse the browser's Xiaohongshu login. Before business
  execution, the outer ecosystem flow runs the template's independent
  `auth.check_task`; only an explicit positive account marker may pass. When
  login or CAPTCHA is required, `auth.prepare_task` opens the login page and
  returns immediately with the workspace retained. The user confirms completion
  only in chat, then the outer flow reruns the check. Neither the prepare task
  nor the business source calls `api.waitForUserAction(...)`; never inject an
  ecosystem confirmation button or ask for credentials in chat.
- Output rows: `title`, `author`, `interaction`, `note_url`, `cover_url`.
- Completion: at least one row has a non-empty title and a valid
  `xiaohongshu.com` note URL, and the result returns `validated=true`.

The ecosystem Skill creates its private temporary Local project internally:

```bash
"$RPA_DEV" local app create \
  --dir /absolute/path/to/project \
  --name xiaohongshu-search \
  --template xiaohongshu-search
```

The user must never be asked to run this command or manage the project. The
ecosystem Skill runs it with a UTF-8 parameter file containing `keyword` and
optional `limit`, then renders successful rows as a Markdown table and returns
control to the parent Skill. Before invoking any registered ecosystem Skill,
the parent must read `references/template-customization.md` and retain its
result-handoff rules. After rendering the table, continue in the same response
with that reference's exact satisfaction/customization question; do not end the
response at the table. Keep all template materialization, setup, parameter,
Session/runtime, validation, and cleanup narration internal; only a login,
CAPTCHA, or other human-only boundary may interrupt the silent execution.

If the request adds another site or a write action, it is not a safe template
customization. Continue with the standard Local intake flow instead.

## `zhihu-search`

- Skill: `ecosystems/zhihu/SKILL.md`; intent is keyword search across Zhihu content.
- Inputs: required `keyword`, optional `limit` default `10` (`1..20`).
- Authentication: `site-auth-preflight-v1`; prepare login, wait for **已登录** in
  chat, then rerun check before business execution.
- Outputs: `type`, `title`, `author`, `excerpt`, `voteup_count`, `comment_count`, `url`.
- Internal template command uses `--template zhihu-search`.

## `weibo-search`

- Skill: `ecosystems/weibo/SKILL.md`; intent is keyword search across Weibo posts.
- Inputs: required `keyword`, optional `page` default `1`, `limit` default `10` (`1..20`).
- Authentication: `site-auth-preflight-v1`; prepare login, wait for **已登录** in
  chat, then rerun check before business execution.
- Outputs: `user`, `text`, `created_at`, `reposts_count`, `comments_count`, `likes_count`, `url`.
- Internal template command uses `--template weibo-search`.

## `bilibili-search`

- Skill: `ecosystems/bilibili/SKILL.md`; intent is public Bilibili video search.
- Inputs: required `keyword`; optional `page`, `limit`, and supported `order`.
- Authentication: required through `site-auth-preflight-v1`; prepare login,
  wait for **已登录** in chat, then rerun check before business execution.
- Outputs: `bvid`, `title`, `author`, `duration`, `play`, `danmaku`, `pub_date`, `url`.
- Internal template command uses `--template bilibili-search`.

For all three, project creation and runtime commands remain internal. Return
verified rows to the parent customization flow.

## `ctrip-search`

- Ecosystem Skill: `ecosystems/ctrip/SKILL.md`. The main Skill routes matching
  natural-language requests to it automatically.
- Intent: resolve a Ctrip destination and return its must-play attractions with
  ratings, review counts, highlights, and links.
- Runtime: same-computer Local Direct browser workspace.
- Side effects: read-only.
- Required input: `keyword`.
- Optional input: `limit`, default `5`, range `1..6`.
- Authentication: required through `site-auth-preflight-v1`; prepare login,
  wait for **已登录** in chat, then rerun check before business execution.
- Output rows: `rank`, `name`, `rating`, `review_count`, `highlight`, `url`.
- Completion: at least one must-play row has a non-empty attraction name,
  rating, review count, and valid Ctrip sight URL, and the result returns
  `validated=true`.

The ecosystem Skill creates its private temporary Local project internally:

```bash
"$RPA_DEV" local app create \
  --dir /absolute/path/to/project \
  --name ctrip-search \
  --template ctrip-search
```

The user must never be asked to run this command or manage the project. Run it
with a UTF-8 parameter file containing `keyword` and optional `limit`, render
successful rows as a Markdown table, and return control to the parent Skill.
Before invoking it, the parent must read `references/template-customization.md`
and retain its result-handoff rules. Do not narrate project materialization,
setup, parameters, Session/runtime, validation, or cleanup.

## `taobao-product-search`

- Skill: `ecosystems/taobao/SKILL.md`; required `keyword`, optional `top_n` (`5`, `1..10`).
- Auth: `site-auth-preflight-v1`; output rank/title/price/sales/shop/URL.
- Run internally with `--template taobao-product-search` and return verified rows to the parent.

## `xianyu-product-search`

- Skill: `ecosystems/xianyu/SKILL.md`; required `keyword`, optional `top_n` (`5`, `1..10`).
- Auth: `site-auth-preflight-v1`; output rank/title/price/want count/condition/seller credit/location/URL.
- Run internally with `--template xianyu-product-search`; no seller contact or purchase.

## `alibaba1688-product-search`

- Skill: `ecosystems/alibaba1688/SKILL.md`; required `keyword`, optional `top_n` (`5`, `1..10`).
- Auth: `site-auth-preflight-v1`; output rank/title/price/minimum order/sales/supplier/URL.
- Run internally with `--template alibaba1688-product-search`; no inquiry or order.

## `jd-product-search`

- Skill: `ecosystems/jd/SKILL.md`; required `keyword`, optional `top_n` (`5`, `1..10`).
- Auth: `site-auth-preflight-v1`. If the authenticated business run loses its session or encounters risk verification, return `JD_AUTH_SESSION_REQUIRED`; the outer flow may re-enter preflight at most once.
- Output rank/title/price/review/shop/self-operated/URL; run internally with `--template jd-product-search`.

## `kuaishou-search`

- Skill: `ecosystems/kuaishou/SKILL.md`; required `keyword`, optional `top_n` (`5`, `1..10`).
- Anonymous contract; output rank/title/author/likes/views/duration/video URL/cover URL.
- Web results are videos, including product-related content, not Shop product records. Run internally with `--template kuaishou-search`; do not invent price or purchase fields.
