# 团队项目工作台自定义首页

从已[创建的工作台工程](../references/cli/project.md#创建项目)开始，下文以目录 `team-project-takeover/` 为例。按[随包 HTML 首页配置](../references/protocols/doubao/workbench/configuration.md#takeover-随包-html-首页)将 `reconfig.home.mode` 设为 `takeover`，并把首页入口指向 `web/home.html`。接入真实周报服务时，再声明启动调用。示例中，`projects` 服务的 `get_weekly_overview` 工具返回一段项目周报文本。

把首页保存为 `com.doubao/workbench/web/home.html`：

```html
<!doctype html>
<html lang="zh-CN">
<meta charset="utf-8"><title>项目周报</title>
<h1>项目周报</h1>
<p role="status">正在连接工作台…</p>
<button id="refresh" hidden>刷新周报</button>
<script src="./home.js"></script>
</html>
```

在工作台目录旁创建 `team-project-home/home-entry.js`，使用 SDK 连接宿主并领取启动数据。纯静态首页可直接使用[最小 SDK 入口](../references/protocols/doubao/workbench/configuration.md#宿主初始化握手必填)，沿用下方打包命令。

```js
import { App } from '@modelcontextprotocol/ext-apps';
import { CallToolResultSchema } from '@modelcontextprotocol/sdk/types.js';

const app = new App({ name: 'team-project-home', version: '1.0.0' }, { availableDisplayModes: ['fullscreen'] });
const status = document.querySelector('[role="status"]');
const refresh = document.querySelector('#refresh');

async function load(method) {
  if (refresh.disabled) return;
  refresh.disabled = true;
  status.textContent = '正在获取本周周报…';
  const params = { server: 'projects', name: 'get_weekly_overview', arguments: {} };
  try {
    const result = await app.request({ method, params }, CallToolResultSchema);
    const summary = result.content.find(part => part.type === 'text')?.text;
    status.textContent = result.isError ? `周报加载失败。${summary || ''}` : (summary || '暂无周报。');
  } catch {
    status.textContent = '周报请求失败。';
  } finally {
    refresh.disabled = false;
  }
}

async function start() {
  await app.connect();
  console.info('工作台宿主握手完成');
  const caps = app.getHostCapabilities()?.experimental?.['doubao/workbench'];
  if (caps?.serverRouting === true) {
    refresh.onclick = () => load('doubao/callServerTool');
    refresh.hidden = false;
  }
  if (caps?.startupClaims === true) await load('doubao/claimStartup');
  else status.textContent = refresh.hidden ? '当前工作台不支持获取周报。' : '点击刷新获取本周周报。';
}

start().catch(() => { status.textContent = '工作台连接失败。'; });
```

在 `team-project-home/` 中打包成单一浏览器脚本。下方依赖版本与示例使用的 MCP SDK 1.x API 对应。宿主为 HTML 标记属性中的相对路径生成带签名的 CDN 地址，详见[随包静态资源约束](../references/protocols/doubao/workbench/configuration.md#随包静态资源约束)。

```sh
npm install --prefix . -D esbuild @modelcontextprotocol/ext-apps@1.7.5 @modelcontextprotocol/sdk@1.29.0
npm exec -- esbuild home-entry.js --bundle --platform=browser --format=iife --outfile=../team-project-takeover/com.doubao/workbench/web/home.js
```

回到工作台工程运行 `dbx dev`，无需关联 `resourceId` 即可在本地模拟器[按本地预览步骤验收首页和宿主握手](../references/guides/workbench-ui.md#本地预览)。需要在豆包验证周报工具时，按工程类型[保存个人版本](../references/cli/release.md#个人资源)或[上传测试版](../references/cli/development.md#选择调试目标)。

若宿主一直显示加载，检查随包的 `web/home.js` 是否已加载并执行到 `app.connect()`。需要从首页打开其他应用时，见[工作台导航](../references/protocols/doubao/workbench/runtime.md#导航请求)。
