# 待办工作台自定义首页

在对话中用[待办插件](todo-plugin.md)记一条待办，再从工作台查看它。工作台也能新增待办，两个入口共用数据。只做静态首页时，使用[最小 SDK 入口](../references/protocols/doubao/workbench/configuration.md#宿主初始化握手必填)和下方[打包命令](#打包与验证)，省略待办服务和 `startupCalls`。

## 接入待办服务

1. 从[工作台工程](../references/cli/project.md#创建项目)开始，以下使用 `todo-workbench/`。在工程根目录合入[待办插件的 mcp.json](todo-plugin.md#mcpjson)，服务键为 `todo`，填入同一 HTTPS MCP 地址。核对服务提供 [`todo_list` 和 `todo_create`](todo-plugin.md#业务契约)。
2. 使用支持[宿主 OAuth 授权](../references/protocols/doubao/mcp/auth.md)的服务，例如[妙搭待办服务](miaoda-todo-service.md)。两个入口选择同一业务账号。个人工作台和 `dbx preview --workbench` 安装的测试版均不支持随包静态凭据。
3. 按[随包 HTML 首页配置](../references/protocols/doubao/workbench/configuration.md#takeover-随包-html-首页)填写 Manifest，入口为 `web/home.html`。启动只预取第一页，领取时服务键、工具名和参数都要与 `startupCalls` 一致。

## 首页

将以下内容保存为 `todo-workbench/com.doubao/workbench/web/home.html`。

```html
<!doctype html>
<html lang="zh-CN">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>我的待办</title>
<style>
  :root { color-scheme: light dark; }
  body {
    max-width: 800px; margin: auto; padding: 24px clamp(16px, 5vw, 40px);
    padding-bottom: calc(12rem + env(safe-area-inset-bottom));
    font: 15px/1.5 system-ui, sans-serif; overflow-wrap: anywhere;
  }
  h1 { font-size: 24px; margin: 0 0 28px; }
  fieldset { border: 0; margin: 0; padding: 0; min-width: 0; }
  .row:not([hidden]) { display: flex; flex-wrap: wrap; gap: 8px; margin: 12px 0; }
  input, button, select { font: inherit; padding: 8px 12px; border: 1px solid #8886; border-radius: 10px; }
  input { flex: 1 1 10rem; min-width: 0; }
  button:enabled, summary { cursor: pointer; }
  #add:enabled { background: #06f; color: white; }
  details { border-bottom: 1px solid #8884; padding: 12px 0; }
</style>
<h1>我的待办</h1>
<fieldset id="panel" disabled>
  <div class="row">
    <input id="title" aria-label="待办标题" placeholder="输入待办标题">
    <button id="add">新增</button>
  </div>
  <div class="row">
    <select id="filter" aria-label="完成状态">
      <option value="">全部</option>
      <option value="false">未完成</option>
      <option value="true">已完成</option>
    </select>
    <button id="refresh">刷新</button>
  </div>
  <p role="status">正在连接工作台…</p>
  <strong id="overview"></strong>
  <div id="items"></div>
  <div class="row">
    <button id="prev" disabled>上一页</button>
    <button id="next" disabled>下一页</button>
  </div>
</fieldset>
<script src="./home.js"></script>
</html>
```

在工作台工程旁创建 `todo-home/home-entry.js`。启动时只领取预取结果。刷新、筛选、翻页和保存后的回查都向服务重新取数，授权由宿主处理。

```js
import { App } from '@modelcontextprotocol/ext-apps';
import { CallToolResultSchema } from '@modelcontextprotocol/sdk/types.js';

const app = new App({ name: 'todo-home', version: '1.0.0' }, { availableDisplayModes: ['fullscreen'] });
const panel = document.querySelector('#panel');
const title = document.querySelector('#title');
const filter = document.querySelector('#filter');
const status = document.querySelector('[role="status"]');
const overview = document.querySelector('#overview');
const items = document.querySelector('#items');
const prev = document.querySelector('#prev');
const next = document.querySelector('#next');
const limit = 10;
let page = { offset: 0, limit };
let canCall = false;

function request(name, args, startup = false) {
  const method = startup ? 'doubao/claimStartup' : 'doubao/callServerTool';
  return app.request({ method, params: { server: 'todo', name, arguments: args } }, CallToolResultSchema);
}

function clearPage() {
  page = { offset: 0, limit };
  items.replaceChildren();
  overview.textContent = '';
  prev.disabled = next.disabled = true;
}

function showPage({ items: rows, nextOffset }, args) {
  const pending = rows.filter(row => !row.completed).length;
  overview.textContent = rows.length ? `本页 ${rows.length} 项 · 未完成 ${pending} 项` : '';
  items.replaceChildren(...rows.map(row => {
    const detail = document.createElement('details');
    const summary = document.createElement('summary');
    summary.textContent = `${row.completed ? '已完成' : '未完成'} · ${row.title}`;
    detail.append(summary, `编号 ${row.id}`);
    return detail;
  }));
  page = args;
  prev.disabled = page.offset === 0;
  next.disabled = nextOffset === null;
  next.onclick = () => load({ ...page, offset: nextOffset });
}

async function load(args, { startup = false, newTitle } = {}) {
  if (panel.disabled) return;
  panel.disabled = true;
  status.textContent = newTitle ? '正在保存…' : '正在获取待办…';
  let saved = '';
  let savedId;
  try {
    if (newTitle) {
      const result = await request('todo_create', { title: newTitle });
      if (result.isError) {
        status.textContent = result.content.find(p => p.type === 'text')?.text || '新增失败。';
        return;
      }
      const todo = result.structuredContent?.todo;
      if (!todo?.id) throw new Error('缺少待办编号');
      savedId = todo.id;
      saved = `已添加「${todo.title}」（编号 ${todo.id}）。`;
      title.value = '';
      clearPage();
      status.textContent = saved + '正在更新列表…';
    }
    const result = await request('todo_list', args, startup);
    if (startup && result._meta?.['doubao/startup']?.status === 'miss') {
      status.textContent = canCall ? '未取得启动数据，请点击刷新。' : '未取得启动数据，当前工作台不支持刷新。';
      return;
    }
    if (result.isError) {
      status.textContent = saved + (result.content.find(p => p.type === 'text')?.text || '查询失败。');
      return;
    }
    const list = result.structuredContent;
    showPage(list, args);
    if (savedId) {
      const found = list.items.some(row => row.id === savedId);
      status.textContent = found ? saved : saved + '本页暂未查到这条记录，请刷新核对。';
    } else {
      status.textContent = list.items.length ? '' : '没有符合条件的待办。';
    }
  } catch (error) {
    const code = error.data?.code;
    if (code === 'unauthorized' || code === 'blocked') {
      clearPage();
      status.textContent = saved + (code === 'unauthorized' ? '请完成待办服务授权。' : '请检查待办服务是否已启用。');
    } else if (newTitle && !saved) {
      clearPage();
      status.textContent = '保存结果未确认，请先刷新核对，避免重复新增。';
    } else {
      status.textContent = saved + '列表加载失败。';
    }
  } finally {
    filter.value = String(page.completed ?? '');
    panel.disabled = false;
  }
}

document.querySelector('#add').onclick = () => {
  const text = title.value.trim();
  if (!text || [...text].length > 200) {
    status.textContent = '请输入 1–200 个字符。';
    return;
  }
  load({ offset: 0, limit }, { newTitle: text });
};
filter.onchange = () => {
  const args = { offset: 0, limit };
  if (filter.value) args.completed = filter.value === 'true';
  load(args);
};
document.querySelector('#refresh').onclick = () => load(page);
prev.onclick = () => load({ ...page, offset: Math.max(0, page.offset - limit) });

async function start() {
  await app.connect();
  console.info('工作台宿主握手完成');
  const caps = app.getHostCapabilities()?.experimental?.['doubao/workbench'];
  canCall = caps?.serverRouting === true;
  for (const row of panel.querySelectorAll('.row')) row.hidden = !canCall;
  panel.disabled = false;
  if (caps?.startupClaims === true) await load(page, { startup: true });
  else status.textContent = canCall ? '点击刷新获取待办。' : '当前工作台不支持查询待办。';
}

start().catch(() => { status.textContent = '工作台连接失败。'; });
```

## 打包与验证

在 `todo-home/` 中把入口打成单个浏览器脚本。宿主会重写 HTML 中的相对路径，详见[随包静态资源约束](../references/protocols/doubao/workbench/configuration.md#随包静态资源约束)。

```sh
npm install --prefix . -D esbuild @modelcontextprotocol/ext-apps@1.7.5 @modelcontextprotocol/sdk@1.29.0
npm exec -- esbuild home-entry.js --bundle --platform=browser --format=iife --outfile=../todo-workbench/com.doubao/workbench/web/home.js
```

回到工作台工程运行 `dbx dev`，[本地预览](../references/guides/workbench-ui.md#本地预览)无需关联 `resourceId`。确认握手成功，缩窄窗口检查布局，滚动到底部确认按钮未被输入框遮挡。模拟器能直接调用测试服务时，可一并验证录入、展开和翻页。

按工程类型[保存个人版本](../references/cli/release.md#个人资源)或[安装测试版](../references/cli/development.md#选择调试目标)。在豆包客户端完成 OAuth 授权，核对插件和工作台的数据是否一致。

1. 用待办插件新增一条长标题待办，记下编号。打开工作台，按需点击刷新并完成授权。若取消授权，确认可以再次刷新并授权。缩窄窗口，展开待办，核对完整标题和编号。
2. 在工作台录入相同的长标题，再从对话查询，确认能查到两条编号不同的待办。选择有多页结果的筛选条件，翻到下一页再刷新，确认筛选条件和页码都保留。
