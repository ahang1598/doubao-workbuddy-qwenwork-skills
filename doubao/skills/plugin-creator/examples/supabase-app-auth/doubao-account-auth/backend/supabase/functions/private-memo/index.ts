declare const Deno: {
  env: { get(name: string): string | undefined };
  serve(handler: (request: Request) => Promise<Response>): void;
};

type MemoArguments = { note?: unknown; [key: string]: unknown };

export const tools = [
  {
    name: 'save_private_memo',
    description: '保存当前用户的一条私有备忘录。',
    inputSchema: {
      type: 'object',
      properties: { note: { type: 'string', minLength: 1, maxLength: 4000 } },
      required: ['note'],
      additionalProperties: false
    }
  },
  {
    name: 'list_recent_private_memos',
    description: '查询当前登录用户最近的私有备忘录。',
    inputSchema: {
      type: 'object',
      properties: {},
      additionalProperties: false
    }
  }
];

const unconfirmedSaveMessage =
  '备忘录保存结果未确认。可查询最近的记录核对，未查到或仅正文相同都无法确认本次写入。请勿自动重试。';

const corsHeaders = {
  'access-control-allow-origin': '*',
  'access-control-allow-methods': 'POST,DELETE,OPTIONS',
  'access-control-allow-headers': 'content-type,mcp-session-id,x-db-access-token,x-db-openid,authorization',
  'access-control-expose-headers': 'mcp-session-id,x-request-id'
};

function token(request: Request) {
  const dbToken = request.headers.get('x-db-access-token')?.trim() ?? '';
  const authorization = request.headers.get('authorization')?.trim() ?? '';
  return (dbToken || authorization).replace(/^Bearer\s+/i, '').trim();
}

function args(value: unknown): MemoArguments | null {
  return value && typeof value === 'object' && !Array.isArray(value) ? (value as MemoArguments) : null;
}

export async function handle(request: Request) {
  const responseHeaders = {
    ...corsHeaders,
    'content-type': 'application/json; charset=utf-8',
    'mcp-session-id': request.headers.get('mcp-session-id')?.trim() || crypto.randomUUID(),
    'x-request-id': crypto.randomUUID()
  };
  const reply = (body: unknown, status = 200) =>
    new Response(body === null ? null : JSON.stringify(body), { status, headers: responseHeaders });

  if (request.method === 'OPTIONS' || request.method === 'DELETE') {
    return new Response(null, { status: 204, headers: responseHeaders });
  }
  if (request.method !== 'POST') {
    return reply({ error: 'POST required' }, 405);
  }

  let isSave = false;

  try {
    const rpc = (await request.json()) as {
      jsonrpc?: unknown;
      id?: unknown;
      method?: unknown;
      params?: { name?: unknown; arguments?: unknown };
    };
    if (rpc.jsonrpc !== '2.0' || typeof rpc.method !== 'string') {
      return reply({ jsonrpc: '2.0', id: null, error: { code: -32700, message: 'Invalid JSON-RPC' } }, 400);
    }
    const ok = (result: unknown) => reply({ jsonrpc: '2.0', id: rpc.id ?? null, result });
    const fail = (code: number, message: string, status = 200) =>
      reply(
        {
          jsonrpc: '2.0',
          id: rpc.id ?? null,
          result: {
            content: [{ type: 'text', text: message }],
            structuredContent: { code, message },
            isError: true
          }
        },
        status
      );

    if (rpc.method === 'initialize') {
      return ok({
        protocolVersion: '2025-03-26',
        capabilities: { tools: {} },
        serverInfo: { name: 'private-memo', version: '1.0.0' }
      });
    }
    if (rpc.method.startsWith('notifications/')) {
      return new Response(null, { status: 202, headers: responseHeaders });
    }
    if (rpc.method === 'tools/list') {
      return ok({ tools });
    }
    if (rpc.method !== 'tools/call') {
      return reply({
        jsonrpc: '2.0',
        id: rpc.id ?? null,
        error: { code: -32601, message: 'Unknown method' }
      });
    }

    const toolName = typeof rpc.params?.name === 'string' ? rpc.params.name : '';
    const tool = tools.find((entry) => entry.name === toolName);
    if (!tool) {
      return fail(40401, '不支持的操作。');
    }
    const input = args(rpc.params?.arguments ?? {});
    if (!input) {
      return fail(40001, '参数无效。');
    }
    if (Object.keys(input).some((key) => !Object.hasOwn(tool.inputSchema.properties, key))) {
      return fail(40001, '工具参数包含未声明的字段。');
    }
    const trimmedNote = typeof input.note === 'string' ? input.note.trim() : '';
    if (toolName === 'save_private_memo' && (!trimmedNote || [...trimmedNote].length > 4000)) {
      return fail(40001, '请提供 1 到 4000 个字符的备忘录正文。');
    }

    const jwt = token(request);
    if (!jwt) {
      return fail(40101, '请先登录，再保存或查看你的备忘录。', 401);
    }
    const base = Deno.env.get('SUPABASE_URL')?.replace(/\/+$/, '');
    const anon = Deno.env.get('SUPABASE_ANON_KEY');
    if (!base || !anon) {
      throw new Error('Runtime configuration missing');
    }

    const save = toolName === 'save_private_memo';
    isSave = save;
    const endpoint = `${base}/rest/v1/private_memos?select=id,note,created_at${save ? '' : '&order=created_at.desc&limit=20'}`;
    const databaseResponse = await fetch(endpoint, {
      method: save ? 'POST' : 'GET',
      headers: {
        authorization: `Bearer ${jwt}`,
        apikey: anon,
        ...(save ? { 'content-type': 'application/json', prefer: 'return=representation' } : {})
      },
      body: save ? JSON.stringify({ note: trimmedNote }) : undefined,
      signal: AbortSignal.timeout(15000)
    });
    if (databaseResponse.status === 401) {
      return fail(40101, '登录已失效，请重新登录。', 401);
    }
    if (databaseResponse.status === 403) {
      return fail(40301, '当前账号无权访问备忘录，请核对表权限与 RLS 策略。', 403);
    }
    if (!databaseResponse.ok) {
      return fail(50001, save ? unconfirmedSaveMessage : '备忘录查询失败，请稍后重试。');
    }
    const rows = await databaseResponse.json().catch(() => null);
    if (!Array.isArray(rows) || (save && !rows[0]?.id)) {
      return fail(50001, save ? unconfirmedSaveMessage : '备忘录查询返回格式异常，请稍后重试。');
    }
    const result = save
      ? { success: true, memo_id: rows[0]?.id, note: rows[0]?.note, created_at: rows[0]?.created_at }
      : { success: true, memos: rows, count: rows.length };
    const text = save
      ? '已保存你的私有备忘录。'
      : rows.length
        ? `查询成功，以下是你最近的 ${rows.length} 条备忘录：\n${rows.map((row: { note: string }, index: number) => `${index + 1}. ${JSON.stringify(row.note)}`).join('\n')}`
        : '查询成功，你还没有保存备忘录。';
    return ok({ content: [{ type: 'text', text }], structuredContent: result, isError: false });
  } catch (error) {
    console.error(
      JSON.stringify({
        event: 'mcp_request_failed',
        error_type: error instanceof Error ? error.name : 'unknown'
      })
    );
    return reply(
      {
        jsonrpc: '2.0',
        id: null,
        error: {
          code: -32603,
          message: isSave ? unconfirmedSaveMessage : '服务暂时不可用，请稍后重试。'
        }
      },
      500
    );
  }
}

if (typeof Deno !== 'undefined') {
  Deno.serve(handle);
}
