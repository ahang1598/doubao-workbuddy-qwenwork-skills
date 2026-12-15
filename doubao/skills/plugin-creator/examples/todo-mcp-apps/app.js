import { App } from '@modelcontextprotocol/ext-apps';

const form = document.querySelector('#create');
const title = document.querySelector('#title');
const add = document.querySelector('#add');
const status = document.querySelector('#status');
const items = document.querySelector('#items');
const refresh = document.querySelector('#refresh');
const next = document.querySelector('#next');
const app = new App({ name: 'todo-list-ui', version: '1.0.0' });

let args = {};
let nextOffset = null;
let busy = true;

function setBusy(value) {
  busy = value;
  add.disabled = refresh.disabled = next.disabled = busy;
  next.hidden = nextOffset === null;
}

function toolError(result) {
  return result.content.find((part) => part.type === 'text')?.text ?? '工具调用失败。';
}

function showPage({ items: todos, nextOffset: offset }) {
  items.replaceChildren(
    ...todos.map(({ id, title, completed }) => {
      const li = document.createElement('li');
      li.textContent = `${title}${completed ? '（已完成）' : ''}（ID: ${id}）`;
      return li;
    })
  );
  nextOffset = offset;
  setBusy(busy);
}

async function loadPage(params) {
  const result = await app.callServerTool({ name: 'todo_list', arguments: params });
  if (result.isError) {
    throw new Error(toolError(result));
  }
  args = params;
  showPage(result.structuredContent);
}

async function refreshList(offset) {
  if (busy) {
    return;
  }
  setBusy(true);
  try {
    await loadPage({ ...args, offset });
    status.textContent = items.childElementCount ? '' : '当前没有符合条件的待办。';
  } catch (error) {
    status.textContent = error?.message || '加载失败，请刷新重试。';
  } finally {
    setBusy(false);
  }
}

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  if (busy) {
    return;
  }
  const text = title.value.trim();
  if (!text || [...text].length > 200) {
    status.textContent = '请输入 1–200 个字符。';
    return;
  }
  setBusy(true);
  const firstPage = { ...args, ...(args.completed === true ? { completed: false } : {}), offset: 0 };
  try {
    let result;
    try {
      result = await app.callServerTool({ name: 'todo_create', arguments: { title: text } });
    } catch {
      args = firstPage;
      status.textContent = '写入结果未确认，请先刷新查看，核对前不要再次新增。';
      return;
    }
    if (result.isError) {
      status.textContent = toolError(result);
      return;
    }
    title.value = '';
    const { todo } = result.structuredContent;
    const message = `已添加：${todo.title}（ID: ${todo.id}）`;
    status.textContent = message;
    args = firstPage;
    try {
      await loadPage(args);
    } catch {
      status.textContent = `${message}。列表刷新失败，请手动刷新。`;
    }
  } finally {
    setBusy(false);
  }
});

refresh.addEventListener('click', () => void refreshList(0));
next.addEventListener('click', () => {
  if (nextOffset !== null) {
    void refreshList(nextOffset);
  }
});
app.ontoolinput = ({ arguments: input }) => {
  args = input ?? {};
};
app.ontoolresult = (result) => {
  if (result.isError) {
    status.textContent = toolError(result);
    return;
  }
  showPage(result.structuredContent);
  status.textContent = items.childElementCount ? '' : '当前没有符合条件的待办。';
};
app.connect().then(
  () => {
    if (status.textContent === '正在连接宿主…') {
      status.textContent = '';
    }
    setBusy(false);
  },
  () => {
    status.textContent = '无法连接 MCP Apps 宿主。';
  }
);
