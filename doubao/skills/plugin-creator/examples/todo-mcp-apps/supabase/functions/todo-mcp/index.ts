import { todoUiHtml } from './ui-html.ts';

const todoUi = {
  uri: 'ui://todo/list',
  name: 'todo-list-ui',
  mimeType: 'text/html;profile=mcp-app'
};

declare const Deno: {
  env: { get(name: string): string | undefined };
  serve(handler: (request: Request) => Promise<Response>): void;
};

const todoItemSchema = {
  type: 'object',
  properties: {
    id: { type: 'string' },
    title: { type: 'string' },
    completed: { type: 'boolean' }
  },
  required: ['id', 'title', 'completed'],
  additionalProperties: false
};

const tools = [
  {
    name: 'todo_list',
    _meta: { ui: { resourceUri: todoUi.uri } },
    title: '查询待办',
    description: '查看本人的待办，可按完成状态筛选。继续查询时传入上一页的 nextOffset。',
    inputSchema: {
      type: 'object',
      properties: {
        completed: { type: 'boolean', description: '按完成状态筛选，省略时查全部' },
        offset: { type: 'integer', minimum: 0, default: 0 },
        limit: { type: 'integer', minimum: 1, maximum: 50, default: 20 }
      },
      additionalProperties: false
    },
    outputSchema: {
      type: 'object',
      properties: {
        items: { type: 'array', items: todoItemSchema },
        nextOffset: { type: ['integer', 'null'] }
      },
      required: ['items', 'nextOffset'],
      additionalProperties: false
    },
    annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false }
  },
  {
    name: 'todo_create',
    title: '添加待办',
    description: '按用户给出的标题添加本人待办。重复调用会新增，返回新待办及其 ID。',
    inputSchema: {
      type: 'object',
      properties: {
        title: {
          type: 'string',
          pattern: '^\\s*\\S[\\s\\S]{0,199}\\s*$',
          description: '去除首尾空白后为 1–200 个字符'
        }
      },
      required: ['title'],
      additionalProperties: false
    },
    outputSchema: {
      type: 'object',
      properties: { todo: todoItemSchema },
      required: ['todo'],
      additionalProperties: false
    },
    annotations: { readOnlyHint: false, destructiveHint: false, idempotentHint: false, openWorldHint: false }
  }
];

const protocolVersion = '2025-06-18';
const supportedProtocolVersions = new Set(['2025-06-18', '2025-03-26']);
const headers = {
  'content-type': 'application/json; charset=utf-8',
  allow: 'POST, OPTIONS',
  'access-control-allow-origin': '*',
  'access-control-allow-methods': 'POST, OPTIONS',
  'access-control-allow-headers': 'content-type,mcp-protocol-version,authorization'
};

function bearerToken(request: Request): string {
  const header = request.headers.get('authorization')?.trim() ?? '';
  const match = header.match(/^Bearer\s+(.+)$/i);
  return match?.[1]?.trim() ?? '';
}

Deno.serve(async (request: Request) => {
  const reply = (body: unknown, status = 200) =>
    new Response(body === null ? null : JSON.stringify(body), { status, headers });

  if (request.method === 'OPTIONS') {
    return reply(null, 204);
  }
  if (request.method !== 'POST') {
    return reply({ error: 'POST required' }, 405);
  }

  const rpc = (await request.json().catch(() => null)) as {
    jsonrpc?: unknown;
    id?: unknown;
    method?: unknown;
    params?: {
      uri?: unknown;
      protocolVersion?: unknown;
      name?: unknown;
      arguments?: Record<string, unknown>;
    };
  } | null;
  if (!rpc || rpc.jsonrpc !== '2.0' || typeof rpc.method !== 'string') {
    return reply({ jsonrpc: '2.0', id: null, error: { code: -32700, message: 'Invalid JSON-RPC' } }, 400);
  }
  const ok = (result: unknown) => reply({ jsonrpc: '2.0', id: rpc.id ?? null, result });
  const fail = (text: string, status = 200) =>
    reply(
      { jsonrpc: '2.0', id: rpc.id ?? null, result: { content: [{ type: 'text', text }], isError: true } },
      status
    );

  if (rpc.method === 'initialize') {
    if (typeof rpc.params?.protocolVersion !== 'string') {
      return reply({
        jsonrpc: '2.0',
        id: rpc.id ?? null,
        error: { code: -32602, message: 'Missing protocolVersion' }
      });
    }
    return ok({
      protocolVersion,
      capabilities: { tools: {}, resources: {} },
      serverInfo: { name: 'todo-list', version: '1.0.0' }
    });
  }
  const requestedVersion = request.headers.get('mcp-protocol-version')?.trim();
  if (requestedVersion && !supportedProtocolVersions.has(requestedVersion)) {
    return reply({ error: `Unsupported MCP-Protocol-Version: ${requestedVersion}` }, 400);
  }
  if (rpc.method.startsWith('notifications/')) {
    return reply(null, 202);
  }
  if (rpc.method === 'ping') {
    return ok({});
  }
  if (rpc.method === 'tools/list') {
    return ok({ tools });
  }
  if (rpc.method === 'resources/list') {
    return ok({ resources: [todoUi] });
  }
  if (rpc.method === 'resources/read') {
    if (rpc.params?.uri !== todoUi.uri) {
      return reply({
        jsonrpc: '2.0',
        id: rpc.id ?? null,
        error: { code: -32002, message: 'Resource not found' }
      });
    }
    return ok({ contents: [{ uri: todoUi.uri, mimeType: todoUi.mimeType, text: todoUiHtml }] });
  }
  if (rpc.method !== 'tools/call') {
    return reply({ jsonrpc: '2.0', id: rpc.id ?? null, error: { code: -32601, message: 'Unknown method' } });
  }

  const { name, arguments: input = {} } = rpc.params ?? {};
  const tool = tools.find((entry) => entry.name === name);
  if (!tool) {
    return fail('不支持的工具。');
  }
  if (!input || typeof input !== 'object' || Array.isArray(input)) {
    return fail('工具参数须为对象。');
  }
  if (Object.keys(input).some((key) => !Object.hasOwn(tool.inputSchema.properties, key))) {
    return fail('工具参数包含未声明的字段。');
  }

  const jwt = bearerToken(request);
  if (!jwt) {
    return fail('请先提供有效用户凭据。', 401);
  }

  const base = Deno.env.get('SUPABASE_URL')?.replace(/\/+$/, '');
  const anon = Deno.env.get('SUPABASE_ANON_KEY');
  if (!base || !anon) {
    return fail('服务运行配置缺失。', 500);
  }

  if (tool.name === 'todo_create') {
    const title = typeof input.title === 'string' ? input.title.trim() : '';
    if (!title || [...title].length > 200) {
      return fail('标题去空白后须为 1–200 个字符。');
    }
    let res: Response;
    try {
      res = await fetch(`${base}/rest/v1/todos?select=id,title,completed`, {
        method: 'POST',
        headers: {
          authorization: `Bearer ${jwt}`,
          apikey: anon,
          'content-type': 'application/json',
          prefer: 'return=representation'
        },
        body: JSON.stringify({ title })
      });
    } catch {
      return fail('创建待办请求中断，请先调用 todo_list 核对是否已写入，再决定是否重试。');
    }
    if (res.status === 401) {
      return fail('身份校验失败或登录已失效，请重新认证。', 401);
    }
    if (res.status === 403) {
      return fail('当前账号无权写入待办，请核对表权限与 RLS 策略。', 403);
    }
    if (res.status >= 400 && res.status < 500) {
      return fail('创建待办被拒绝，请核对参数后重试。');
    }
    if (!res.ok) {
      return fail('创建待办结果未确认，请先调用 todo_list 核对是否已写入，再决定是否重试。');
    }
    const parsed = (await res.json().catch(() => null)) as Array<{
      id: string;
      title: string;
      completed: boolean;
    }> | null;
    const todo = parsed?.[0];
    if (!todo) {
      return fail('创建待办结果未确认，请先调用 todo_list 核对是否已写入，再决定是否重试。');
    }
    return ok({
      content: [{ type: 'text', text: `已添加待办：${todo.title}（ID: ${todo.id}）` }],
      structuredContent: { todo }
    });
  }

  const { completed, offset = 0, limit = 20 } = input;
  if (completed !== undefined && typeof completed !== 'boolean') {
    return fail('completed 须为布尔值。');
  }
  if (typeof offset !== 'number' || !Number.isInteger(offset) || offset < 0) {
    return fail('offset 须为非负整数。');
  }
  if (typeof limit !== 'number' || !Number.isInteger(limit) || limit < 1 || limit > 50) {
    return fail('limit 须为 1–50 的整数。');
  }
  const query = new URLSearchParams({
    select: 'id,title,completed',
    order: 'created_at.desc,id.desc',
    offset: String(offset),
    limit: String(limit + 1)
  });
  if (completed !== undefined) {
    query.set('completed', `eq.${completed}`);
  }

  let res: Response;
  try {
    res = await fetch(`${base}/rest/v1/todos?${query.toString()}`, {
      headers: { authorization: `Bearer ${jwt}`, apikey: anon }
    });
  } catch {
    return fail('查询待办连接中断，请稍后重试。');
  }
  if (res.status === 401) {
    return fail('身份校验失败或登录已失效，请重新认证。', 401);
  }
  if (res.status === 403) {
    return fail('当前账号无权查询待办，请核对表权限与 RLS 策略。', 403);
  }
  if (!res.ok) {
    return fail('查询待办失败，请稍后重试。');
  }
  const rows = (await res.json().catch(() => null)) as Array<{
    id: string;
    title: string;
    completed: boolean;
  }> | null;
  if (!Array.isArray(rows)) {
    return fail('查询待办返回格式异常，请稍后重试。');
  }
  const items = rows.slice(0, limit);
  const nextOffset = rows.length > limit ? offset + limit : null;
  const text = items.length
    ? items
        .map((item, idx) => `${offset + idx + 1}. [${item.completed ? 'x' : ' '}] ${item.title}`)
        .join('\n')
    : '当前没有符合条件的待办。';
  return ok({ content: [{ type: 'text', text }], structuredContent: { items, nextOffset } });
});
