# TODO 妙搭实现

用妙搭 NestJS 模板创建个人待办，并从数据库查回同一条记录。两个工具沿用 [待办插件的业务契约](todo-plugin.md#业务契约)。

## 创建工程与目录

以下命令适用于允许 CLI 创建全栈应用且提供 `+init`、`+release-create` 的宿主。豆包会话使用宿主的妙搭委托入口创建全栈应用，后续沿用返回的 `app_id`。

```sh
lark-cli apps +create --name "我的待办 MCP" --app-type full_stack --as user
# app_id 使用上一步返回值；已有应用跳过创建
lark-cli apps +init --app-id <app_id> --dir ./todo-mcp --as user
cd ./todo-mcp
```

初始化后读取工程 `.agents/skills/mcp-guide/SKILL.md`。在 `server/mcp/tools/todo.tools.ts` 实现下面两个工具，将 `TodoTools` 加入 `server/app.module.ts` 的 `providers`。在已有 `PlatformModule.forRoot()` 中合并 `mcp.serverName: 'todo-list'` 和 `mcp.instructions`（例如“为当前用户添加和查询个人待办”）。

## 数据与工具

使用 `lark-cli apps +db-execute` 在开发库建 `todos` 表。业务列为 `id`（UUID 主键，默认 `gen_random_uuid()`）、`title`（非空，最长 200 字符）、`completed`（非空，默认 false）、`owner_id`（非空 `user_profile`）。按工程数据库指引在同次建表时添加审计列和行级安全策略，再运行模板的 `npm run gen:db-schema`。以下代码使用 `server/database/schema.ts` 生成的列名，创建时间 `_created_at` 对应 `createdAt`。

```ts
import { Inject } from '@nestjs/common';
import { and, desc, eq, sql } from 'drizzle-orm';
import { z } from 'zod';
import {
  DRIZZLE_DATABASE, McpTools, McpTool,
  type PostgresJsDatabase, type Infer, type McpContext, type McpToolResult
} from '@lark-apaas/fullstack-nestjs-core';
import { todos } from '../../database/schema';

const Todo = z.object({
  id: z.string().describe('待办 ID'),
  title: z.string().describe('待办标题'),
  completed: z.boolean().describe('是否已完成')
});
const fields = { id: todos.id, title: todos.title, completed: todos.completed };
const CreateInput = {
  title: z
    .string()
    .trim()
    .min(1)
    .refine((value) => [...value].length <= 200, '待办标题不超过 200 个字符')
    .describe('待办标题（去除首尾空白后 1–200 个字符）')
};
const CreateOutput = { todo: Todo.describe('新建的待办') };
const ListInput = {
  completed: z.boolean().optional().describe('按完成状态筛选，省略时查全部'),
  offset: z.number().int().min(0).default(0).describe('起始位置'),
  limit: z.number().int().min(1).max(50).default(20).describe('每页条数')
};
const ListOutput = {
  items: z.array(Todo).describe('本页待办'),
  nextOffset: z.number().int().nullable().describe('下一页起始位置，末页为 null')
};

@McpTools()
export class TodoTools {
  constructor(@Inject(DRIZZLE_DATABASE) private readonly db: PostgresJsDatabase) {}

  @McpTool({
    name: 'todo_create',
    title: '添加待办',
    description: '按用户给出的标题添加本人待办。重复调用会新增，返回新待办及其 ID。',
    inputSchema: CreateInput,
    outputSchema: CreateOutput,
    annotations: {
      readOnlyHint: false, destructiveHint: false,
      idempotentHint: false, openWorldHint: false
    }
  })
  async create(
    input: Infer<typeof CreateInput>, ctx: McpContext
  ): Promise<McpToolResult<typeof CreateOutput>> {
    const ownerId: string = ctx.user.userId!;
    const [todo] = await this.db.insert(todos)
      .values({ title: input.title, ownerId })
      .returning(fields);
    return { structuredContent: { todo } };
  }

  @McpTool({
    name: 'todo_list',
    title: '查询待办',
    description: '查看本人的待办，可按完成状态筛选。继续查询时传入上一页的 nextOffset。',
    inputSchema: ListInput,
    outputSchema: ListOutput,
    annotations: {
      readOnlyHint: true, destructiveHint: false,
      idempotentHint: true, openWorldHint: false
    }
  })
  async list(
    { completed, offset, limit }: Infer<typeof ListInput>, ctx: McpContext
  ): Promise<McpToolResult<typeof ListOutput>> {
    const ownerId: string = ctx.user.userId!;
    const rows = await this.db.select(fields).from(todos)
      .where(and(
        sql`(${todos.ownerId}).user_id = ${ownerId}`,
        completed === undefined ? undefined : eq(todos.completed, completed)
      ))
      .orderBy(desc(todos.createdAt), desc(todos.id))
      .limit(limit + 1)
      .offset(offset);
    return {
      structuredContent: {
        items: rows.slice(0, limit),
        nextOffset: rows.length > limit ? offset + limit : null
      }
    };
  }
}
```

沿用模板默认的 `requireUser: true`。SDK 在执行工具前要求用户身份，并将 `structuredContent` 补为可读文本。在 `server/mcp/skills/todo-list/SKILL.md` 写明新增返回 `todo.id`，查询返回 `items` 和 `nextOffset`，创建超时先查询以免重复新增。豆包插件包内的业务 Skill 由插件工程维护。

## 妙搭预览卡片

妙搭展示首页预览卡片时，点开应能看到待办内容或使用提示，例如「在豆包启用待办插件后，试试说『查看我的待办』」。首页位置见[注册工具与配置页面](../references/platforms/miaoda/development.md#注册工具与配置页面)。

## 发布

运行 `npm run type:check:server` 检查工具类型。用户要求发布时，用已确认的发布理由在工程目录执行。以下示例适用于提供 `+init` 与 `+release-create` 的 CLI，其他命令集见[发布流程](../references/platforms/miaoda/development.md#发布授权与代码来源)。

```sh
git add <本次源码与配置>
git commit -m "feat: add todo MCP service"
git push origin sprint/default
lark-cli apps +release-create --app-id <app_id> --branch sprint/default --apply-reason "上线个人待办的创建与查询功能" --as user
lark-cli apps +release-get --app-id <app_id> --release-id <release_id> --as user
```

发布返回的 `online_url` 是网页地址。按[连接地址与鉴权](../references/platforms/miaoda/development.md#连接地址与鉴权)取得同一环境的正式 HTTPS MCP 端点。

## 验证

用已授权的测试账号连接正式端点，检查两个工具的 schema，再用同一身份执行以下操作。

1. 调用 `todo_create({ title: "整理本周计划" })`，记录 `structuredContent.todo.id` 并确认 `completed=false`。纯空白标题应被拒绝。
2. 调用 `todo_list({ completed: false })`，在 `structuredContent.items` 中查回相同 ID 和标题。还有下一页时用返回的 `nextOffset` 作为 `offset` 继续，末页应为 `null`。
3. 使用另一已授权测试身份查询，确认列表各页均无上一步的 ID。核对未授权的调用被网关或服务拒绝。

验证通过后，按[待办插件示例](todo-plugin.md#调试与验证)接入并试用。
