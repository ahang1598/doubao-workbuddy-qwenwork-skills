# 公益专家（gongyi-expert）

| 项 | 值 |
|---|---|
| 网关 | `gygw-app` |
| 小程序码 `env` | `release` |
| 凭证目录 | `~/.workbuddy/credentials/gongyi-expert/` |
| Token 文件 | `token_{WorkBuddy用户ID}.json`（只认这一份，按用户隔离） |
| 搜项目 / 出码 / 捐赠会话 | `…/ed/goodbuddy_agent/*`（Toc Token；不要打 `goodbuddy/`，那是小程序 Cookie） |
| 花园/花花小铺 base | `https://ssl.gongyi.qq.com/gygw-app/ed/` → `xhh_garden_agent/*` · `xhh_shop_agent/*` · 宠物公益线 `garden_pet_service_agent`（`pet_philanthropy_enabled=true`） |
| 直捐 product_code（对用户称兑换鸡蛋） | 空则 `GetShopList` 里 `product_type=unit_donate` 自动取，优先名称含「鸡蛋」；可选 `garden_donate_product_code` 钉死。默认 `garden-run` 跑摘花+兑鸡蛋 |

```bash
node scripts/run.js env-info
node scripts/run.js smart-search --keywords '乡村教育,教育'
node scripts/run.js garden-run
node scripts/run.js shop-list
```

业务按 Skill 拆：`skills/garden`（花园）、`skills/project`（搜项目）、`skills/gongyi-automation`（定时任务内嵌自包含脚本）。公共底座在 `scripts/`（shared / auth / run.js）。入口仍是 `node scripts/run.js <command>`。

小程序端跳转由脚本吐 `jump_tag`（单行 `<TENCENT_GONGYI_JUMP path="..." ... />`），专家原样贴进可见正文，不要包 xml 代码块；PC 仍出码。拆行标签宿主认不到。
