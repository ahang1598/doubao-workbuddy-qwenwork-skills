# 二、文档读取与下载

## 1. list_my_files

#### 功能说明

列出「我的云文档」根目录的直接子项。

#### 工具选择

- **适用**：浏览我的云文档根目录时
- **勿用**（改用 `list_files`）：浏览指定文件夹（已有 drive_id 与 parent_id）
- **勿用**（改用 `search_files`）：按关键词/类型找文件
- **勿用**（改用 `search_folders`）：按路径或名称查找已有文件夹、不要新建

> 无法解析默认云盘时返回 code 400001，按响应 data.next_actions 选择下一步，勿重复调用本工具

#### 调用示例

零参浏览我的云文档根目录：

```json
{}
```

指定分页大小：

```json
{
  "page_size": 50,
  "order": "desc",
  "order_by": "mtime"
}
```

#### 参数说明

- `page_size` (integer, 可选): 每页条数；建议 50；范围 1–500；未传时默认 50
- `page_token` (string, 可选): 分页 token，首次请求不传
- `order` (string, 可选): 排序方式。可选值：`desc` / `asc`
- `order_by` (string, 可选): 排序字段。可选值：`ctime` / `mtime` / `dtime` / `fname` / `fsize`
- `filter_exts` (string, 可选): 过滤扩展名，以英文逗号分隔，全部小写
- `filter_type` (string, 可选): 按文件类型筛选。可选值：`file` / `folder` / `shortcut`
- `with_permission` (boolean, 可选): 是否返回文件操作权限
- `with_ext_attrs` (boolean, 可选): 是否返回文件扩展属性

#### 返回值说明

```json
{
  "code": 0,
  "msg": "ok",
  "data": {
    "drive_id": "8001234567",
    "parent_id": "0",
    "drive_source": "special",
    "items": [
      {
        "id": "CmFqW8kR2nP5xL9vH3jT6aB1dE4gI7sM0",
        "name": "测试目录",
        "type": "folder",
        "drive_id": "8001234567",
        "parent_id": "0",
        "mtime": 1710000000
      }
    ],
    "next_page_token": "string"
  }
}

```

| 字段 | 类型 | 说明 |
|------|------|------|
| `data.drive_id` | string | 解析到的个人云文档 drive_id，可供后续 list_files / create_file_with_content / create_empty_file 接续 |
| `data.parent_id` | string | 恒为 "0"（根目录） |
| `data.drive_source` | string | special（主路径）或 latest_items（兜底） |
| `data.items` | array[FileInfo] | 文件列表，结构同 list_files，见附录 A |
| `data.next_page_token` | string | 下一页 token，为空表示已是最后一页 |


---

## 2. search_folders

#### 功能说明

查找文件夹。path 与 keyword 二选一：已知路径用 path，按名称搜索用 keyword。

path 使用 `/` 分隔的相对路径。查询无结果返回 `code=0` 且 `items=[]`，不是工具故障。

#### 工具选择

- **适用**：已知完整文件夹路径，需要获取文件夹 id 时
- **适用**：只记得文件夹名称或筛选条件，需要查找文件夹时
- **勿用**（改用 `list_files`）：已知父目录 id，浏览其子项
- **勿用**（改用 `list_my_files`）：浏览我的云文档根目录
- **勿用**（改用 `search_files`）：搜索文件、文件正文或文件与文件夹混合结果
- **勿用**（改用 `create_folder`）：已确定目录不存在，需要创建目录

> 查询无结果返回 `code=0`、`items=[]`
> 使用 `items[].id` 作为后续 parent_id；使用 `items[].path` 展示和消歧
> 返回 `next_actions` 且任务要求目录存在时，按其中的参数调用 `create_folder`
> 分页未完成时携带 `next_page_token` 继续，不提前宣布无结果

#### 调用示例

按完整路径查找文件夹：

```json
{
  "path": "项目A/周报"
}
```

按文件夹名称或条件查找：

```json
{
  "keyword": "周报",
  "page_size": 10
}
```

从指定起点查找：

```json
{
  "parent_ids": [
    "folder_id"
  ],
  "path": "项目A/周报"
}
```

#### 参数说明

- `path` (string, 二选一必填: `path` / `keyword`): 完整相对路径，用 / 分隔；仅 / 表示当前候选起点
- `keyword` (string, 二选一必填: `path` / `keyword`): 文件夹名称关键词
- `drive_ids` (array[string], 可选): 候选云盘起点；keyword 模式下作为云盘搜索范围
- `parent_ids` (array[string], 可选): 候选父目录起点；keyword 模式下作为目录搜索范围
- `creator_ids` (array[string], 可选): 创建者用户 ID
- `modifier_ids` (array[string], 可选): 最后修改者用户 ID
- `scope` (array[string], 可选): 搜索范围。可选值：`all` / `share_by_me` / `share_to_me` / `latest` / `personal_drive` / `group_drive` / `recycle` / `customize` / `latest_opened` / `latest_edited`
- `time_type` (string, 可选): 时间字段类型。可选值：`ctime` / `mtime` / `otime` / `stime`
- `start_time` (integer, 可选): 最小时间戳
- `end_time` (integer, 可选): 最大时间戳
- `page_size` (integer, 可选): 每页条数；传 0 表示按 50；范围 0–500，超过 500 按 500；默认值：`50`
- `page_token` (string, 可选): 下一页 token，必须来自上一次响应
- `order` (string, 可选): 排序方式。可选值：`desc` / `asc`
- `order_by` (string, 可选): 排序字段。可选值：`ctime` / `mtime`
- `with_permission` (boolean, 可选): 是否返回文件夹操作权限
- `with_link` (boolean, 可选): 是否返回文件夹分享信息
- `with_total` (boolean, 可选): 是否返回总条数
- `with_drive` (boolean, 可选): 是否返回所在云盘信息

#### 返回值说明

```json
{
  "data": {
    "items": [
      {
        "id": "folder_id",
        "drive_id": "drive_id",
        "parent_id": "parent_id",
        "name": "周报",
        "type": "folder",
        "path": "我的云文档/部门A/周报"
      }
    ],
    "next_page_token": "",
    "warnings": []
  },
  "code": 0,
  "msg": "ok"
}

```

| 字段 | 类型 | 说明 |
|------|------|------|
| `data.items` | array | 文件夹结果列表；无命中时为空数组 |
| `data.items[].id` | string | 文件夹 id |
| `data.items[].drive_id` | string | 所在云盘 id |
| `data.items[].parent_id` | string | 父文件夹 id |
| `data.items[].name` | string | 文件夹名称 |
| `data.items[].type` | string | 固定为 folder |
| `data.items[].path` | string | 文件夹路径；用于展示和消歧 |
| `data.items[].created_by` | object | 创建者信息；上游返回时包含 |
| `data.items[].ctime` | integer | 创建时间；上游返回时包含 |
| `data.items[].modified_by` | object | 最后修改者信息；上游返回时包含 |
| `data.items[].mtime` | integer | 最后修改时间；上游返回时包含 |
| `data.items[].shared` | boolean | 是否已分享；上游返回时包含 |
| `data.items[].size` | integer | 文件大小；文件夹通常为 0 |
| `data.items[].version` | integer | 文件版本号；上游返回时包含 |
| `data.items[].ext_attrs` | array | 扩展属性；上游返回时包含 |
| `data.items[].permission` | object | 操作权限；仅 `with_permission=true` 时返回 |
| `data.items[].link_id` | string | 分享链接 ID；仅 `with_link=true` 时返回 |
| `data.items[].link_url` | string | 分享链接 URL；仅 `with_link=true` 时返回 |
| `data.items[].drive` | object | 所在云盘信息；仅 `with_drive=true` 时返回 |
| `data.next_page_token` | string | 下一页 token；无下一页时为空 |
| `data.warnings` | array | 参数替换、条件降级、路径信息缺失或分页提示；无提示时为空数组 |
| `data.total` | integer | 总条数（仅 `with_total=true` 时返回） |
| `data.next_actions` | array | 明确缺失路径时可执行的后续动作 |


---

## 3. list_files

#### 功能说明

获取指定文件夹下的子文件列表，通过 `filter_type` 可筛选仅返回文件夹。

#### 工具选择

- **适用**：已有文件夹 id（parent_id），浏览指定文件夹子项时
- **适用**：团队文档库：先 list_doclibs 取 drive_id，再调本工具
- **勿用**（改用 `list_my_files`）：浏览我的云文档根目录
- **勿用**（改用 `search_files`）：按关键词/类型找文件
- **勿用**（改用 `search_folders`）：按路径或名称查找已有文件夹

> 缺参或误用时返回 code 400001，data.next_actions 列出可接续工具（list_my_files / search_files / get_file_info / list_doclibs 等）；按 next_actions 选择下一步；**禁止用同一个 `parent_id` 原样重试本工具**，改 `search_files` 或从 `list_my_files` 重走
> 团队文档库浏览须先 `list_doclibs` 取 `drive_id`，再调本工具

#### 调用示例

列出测试目录（parent_id 取自 list_my_files 返回的文件夹 id）：

```json
{
  "drive_id": "8001234567",
  "parent_id": "CmFqW8kR2nP5xL9vH3jT6aB1dE4gI7sM0",
  "page_size": 50
}
```

仅缺 drive_id 时用 parent_id 补全：

```json
{
  "parent_id": "CmFqW8kR2nP5xL9vH3jT6aB1dE4gI7sM0"
}
```

#### 参数说明

- `drive_id` (string, 可选): 目标文件夹所在云盘 ID。parent_id 非 "0" 时可省略
- `parent_id` (string, 必填): 文件夹 ID。两种情况：浏览某文件夹时传该文件夹 ID；浏览个人云文档根请改用 list_my_files（传 "0" 时须同时传该盘 drive_id）
- `page_size` (integer, 可选): 每页条数；建议 50；范围 1–500；未传时默认 50；默认值：`50`
- `page_token` (string, 可选): 分页 token，首次请求不传
- `order` (string, 可选): 排序方式。可选值：`desc` / `asc`
- `order_by` (string, 可选): 排序字段。可选值：`ctime` / `mtime` / `dtime` / `fname` / `fsize`
- `filter_exts` (string, 可选): 过滤扩展名，以英文逗号分隔，全部小写
- `filter_type` (string, 可选): 按文件类型筛选。可选值：`file` / `folder` / `shortcut`
- `with_permission` (boolean, 可选): 是否返回文件操作权限
- `with_ext_attrs` (boolean, 可选): 是否返回文件扩展属性

| 你手上有什么 | `drive_id` / `parent_id` 怎么来 |
| --- | --- |
| 刚 `create_file_with_content` / `create_empty_file` 成功 | 用响应里的 `drive_id`、`parent_id` |
| 有文件节点 id、尚未列目录 | 先 `get_file_info` → 取 `drive_id`、`parent_id` |
| 要列根目录子项 | 用 `list_my_files`，不要用本工具 + `parent_id="0"` |
| 要列「测试目录」等子文件夹 | 先 `list_my_files` → 取文件夹 `items[].id` 作 `parent_id`（示例 id 见 list_my_files 返回值示例） |
| 已在某文件夹列过表 | 子文件夹用 `items[].id` 作 `parent_id`（不必再传 `drive_id`） |
| 仅缺 `drive_id`，有非根 `parent_id` | 只传 `parent_id`，服务端以其反查 `drive_id` |

#### 返回值说明

```json
{
  "data": {
    "items": [
      {
        "created_by": {
          "avatar": "string",
          "company_id": "string",
          "id": "string",
          "name": "string",
          "type": "user"
        },
        "ctime": 0,
        "drive_id": "string",
        "ext_attrs": [
          { "name": "string", "value": "string" }
        ],
        "id": "string",
        "link_id": "string",
        "link_url": "string",
        "modified_by": {
          "avatar": "string",
          "company_id": "string",
          "id": "string",
          "name": "string",
          "type": "user"
        },
        "mtime": 0,
        "name": "string",
        "parent_id": "string",
        "shared": true,
        "size": 0,
        "type": "folder",
        "version": 0
      }
    ],
    "next_page_token": "string"
  },
  "code": 0,
  "msg": "string"
}

```

| 字段 | 类型 | 说明 |
|------|------|------|
| `data.items` | array[FileInfo] | 文件列表，结构见附录 A |
| `data.next_page_token` | string | 下一页 token，为空表示已是最后一页 |


---

## 4. download_file

#### 功能说明

获取文件下载信息。

**`drive_id`**（非必填）：源文件所在云盘 ID。已传 url/link_id/file_id 时可省略。

#### 工具选择

- **适用**：获取独立文件的下载链接或下载地址
- **适用**：需要对已上传的二进制文件生成临时下载 URL
- **适用**：将 .ksheet 智能表格导出 / 下载为可落盘的 .xlsx
- **勿用**：目标文件类型是 .otl / .dbt，或只需读 .ksheet 云端内容（不落盘） — 在线文档请用 `read_file`（或对应领域工具）读取内容
- **勿用**：目标文件类型是 .resh — 该格式不支持下载，服务端会返回"不支持的文件类型"；直接告知用户，不要换参数或换工具重试

> 支持二进制文件（.docx / .xlsx / .pdf / .pptx / .jpg / .png 等）。`.ksheet` 由服务端内部导出为可下载的 `.xlsx` 临时 `url`（`format=xlsx`），无需另调工具。不支持 `.otl` / `.dbt` 直链下载，读取内容请使用 `read_file`

#### 调用示例

获取下载链接：

```json
{
  "drive_id": "string",
  "file_id": "string",
  "with_hash": true
}
```

file_id：

```json
{
  "file_id": "string",
  "with_hash": true
}
```

#### 参数说明

- `drive_id` (string, 可选): 源文件所在云盘 ID。已传 url/link_id/file_id 时可省略
- `url` (string, 三选一必填: `url` / `link_id` / `file_id`): 文档 URL
- `link_id` (string, 三选一必填: `url` / `link_id` / `file_id`): 分享链接 ID
- `file_id` (string, 三选一必填: `url` / `link_id` / `file_id`): 文件 ID
- `with_hash` (boolean, 可选): 是否返回校验值，对应响应里的 hashes
- `internal` (boolean, 可选): 是否返回内网下载地址；默认值：`false`
- `storage_base_domain` (string, 可选): 签发的存储网关地址，根据 base_domain 优先匹配。可选值：`wps.cn` / `kdocs.cn` / `wps365.com`

#### 返回值说明

```json
{
  "data": {
    "hashes": [
      {
        "sum": "string",
        "type": "sha256"
      }
    ],
    "url": "string"
  },
  "code": 0,
  "msg": "string"
}

```

| 字段 | 类型 | 说明 |
|------|------|------|
| `data.url` | string | 下载地址。公网环境下一级域名为 wps.cn 或 kdocs.cn 时需携带登录凭据；.ksheet 时为导出 xlsx 的临时地址 |
| `data.format` | string | 仅 .ksheet：固定为 xlsx，表示 url 指向导出文件 |
| `data.hashes` | array | 文件散列值（仅 `with_hash=true` 时返回），公网可能返回 md5/sha1/sha256 中的一个或多个 |
| `data.hashes[].sum` | string | 哈希结果 |
| `data.hashes[].type` | string | 哈希类型：`sha256` / `md5` / `sha1` / `s2s` |


---

## 5. download_attachment

#### 功能说明

查询文档附件的下载信息。根据文件 ID 与附件 ID 获取附件下载链接、名称与大小；链接为有效期内可直接下载的 URL。

**下载已有附件**：从 `read_file` / `otl.block_query` 等接口的实际返回中取目标附件的资源 ID，填入 `attachment_id`，`file_id` 使用附件所属文档 ID。

OTL 节点 → `attachment_id` 取值（节点属性细节见 `references/otl/node.md`）：

| 节点 / 位置 | 条件 | attachment_id |
| --- | --- | --- |
| `doc` 封面 | `cover.sourceKey` 非空 | `cover.sourceKey` |
| `picture` | — | `attrs.sourceKey` |
| `processon` | — | `attrs.sourceKey`（预览图） |
| `linkView` | — | `attrs.sourceKey`（链接图标） |
| `WPSDocument` | `attrs.viewType=4` | `attrs.wpsDocumentId` |

以上均取**资源 ID**（sourceKey / wpsDocumentId / `upload_attachment` 的 object_id），**禁止**使用节点的块 ID。其他接口以实际返回的附件资源 ID 为准。

> 返回的 download_url 有时效限制，应在获取后尽快使用
> 已上传附件也可使用 `upload_attachment` 返回的 `object_id`，文档标识须与上传时一致
> 在线 Markdown 导出：`read_file` 正文中的 `kdocsmd://{id}` → 本工具 `attachment_id={id}` → 用 **download_url** 替换协议串（勿与 `download_file.data.url` 混淆）

#### 调用示例

获取附件下载信息：

```json
{
  "file_id": "<附件所属文档ID>",
  "attachment_id": "<目标附件的资源ID>"
}
```

#### 参数说明

- `url` (string, 三选一必填: `url` / `link_id` / `file_id`): 文档 URL
- `link_id` (string, 三选一必填: `url` / `link_id` / `file_id`): 分享链接 ID
- `file_id` (string, 三选一必填: `url` / `link_id` / `file_id`): 附件所属文档的文件 ID
- `attachment_id` (string, 必填): 目标附件的资源 ID（如 sourceKey / wpsDocumentId）；上传附件使用 upload_attachment 返回的 object_id

#### 返回值说明

```json
{
  "code": 0,
  "msg": "ok",
  "data": {
    "download_url": "https://cdn.example.com/attachments/abc123?token=xxx",
    "name": "设计稿.png",
    "size": 1048576
  }
}

```

| 字段 | 类型 | 说明 |
|------|------|------|
| `data.download_url` | string | 附件下载地址，有效期内可直接下载 |
| `data.name` | string | 附件文件名 |
| `data.size` | number | 附件大小（字节） |


---

## 6. get_file_info

#### 功能说明

获取文件（夹）信息。通过 `file_id` 获取单个文件或文件夹的详细信息，包含 `drive_id` 等关键字段，可用于获取其他接口所需的 `drive_id`。

#### 调用示例

获取文件信息：

```json
{
  "file_id": "string",
  "with_permission": true,
  "with_drive": true
}
```

#### 参数说明

- `url` (string, 三选一必填: `url` / `link_id` / `file_id`): 文档 URL
- `link_id` (string, 三选一必填: `url` / `link_id` / `file_id`): 分享链接 ID
- `file_id` (string, 三选一必填: `url` / `link_id` / `file_id`): 文件（夹）ID
- `with_permission` (boolean, 可选): 是否返回文件操作权限。默认 false（响应不含 permission 字段）；需要判断可否重命名/分享等操作权限时显式传 true
- `with_ext_attrs` (boolean, 可选): 是否返回文件扩展属性
- `with_drive` (boolean, 可选): 是否返回文件所在 drive 信息

#### 返回值说明

```json
{
  "data": {
    "created_by": {
      "avatar": "string",
      "company_id": "string",
      "id": "string",
      "name": "string",
      "type": "user"
    },
    "ctime": 0,
    "drive": {
      "allotee_id": "string",
      "allotee_type": "user",
      "company_id": "string",
      "created_by": {
        "avatar": "string",
        "company_id": "string",
        "id": "string",
        "name": "string",
        "type": "user"
      },
      "ctime": 0,
      "description": "string",
      "ext_attrs": [
        { "name": "string", "value": "string" }
      ],
      "id": "string",
      "mtime": 0,
      "name": "string",
      "quota": {
        "deleted": 0,
        "remaining": 0,
        "total": 0,
        "used": 0
      },
      "source": "string",
      "status": "inuse"
    },
    "drive_id": "string",
    "ext_attrs": [
      { "name": "string", "value": "string" }
    ],
    "id": "string",
    "link_id": "string",
    "link_url": "string",
    "modified_by": {
      "avatar": "string",
      "company_id": "string",
      "id": "string",
      "name": "string",
      "type": "user"
    },
    "mtime": 0,
    "name": "string",
    "parent_id": "string",
    "permission": {
      "comment": true,
      "copy": true,
      "copy_content": true,
      "delete": true,
      "download": true,
      "history": true,
      "list": true,
      "move": true,
      "new_empty": true,
      "perm_ctl": true,
      "preview": true,
      "print": true,
      "rename": true,
      "saveas": true,
      "secret": true,
      "share": true,
      "update": true,
      "upload": true
    },
    "shared": true,
    "size": 0,
    "type": "folder",
    "version": 0
  },
  "code": 0,
  "msg": "string"
}

```

返回通用文件信息结构，详见附录 A。当 `with_drive=true` 时额外返回 `drive` 对象（含盘的 id、name、quota 等信息）。


---

## 7. read_file

#### 功能说明

读取云文档正文，按文件类型自动返回 Markdown、纯文本或结构化数据。
覆盖文字、PDF、演示、智能文档、表格与多维表、纯文本、Markdown、CSV、HTML 与 XML。

#### 工具选择

- **适用**：读文件内容、读取文件正文（云文档 Markdown/纯文本）时
- **适用**：读取云文档正文内容（Markdown/纯文本/结构化摘要）时
- **适用**：在线 Markdown 读源码不传 `format`；otl/docx/pdf 等内容转 Markdown 文本时传 `format=markdown`
- **勿用**：整表精细读取或海量表格/多维表/智能文档块级数据 — 表格用 sheet 工具组，多维表用 dbsheet 工具组，智能文档块级读取用 otl 工具组，不要用本工具代替
- **勿用**（改用 `pdf.split`）：PDF 拆页、合并、转格式等页级操作 — 页级操作用 pdf 工具组（如 split/merge/convert），不要用本工具代替
- **勿用**：WPS 文字文档导出为其他格式（如导出 PDF/图片） — 导出用 wps 工具组，本工具仅读取正文内容
- **勿用**（改用 `wpp.slide.items.insert`）：增删/移动/复制幻灯片 — 幻灯片页级操作用 wpp.slide.items.* 等 v7 工具，不要用本工具代替
- **勿用**（改用 `wpp.set_font_presentation`）：改演示文稿主题字体或配色 — 主题用 wpp.set_font_* / wpp.set_color_*（页级或整稿），不要用本工具代替
- **勿用**（改用 `wpp.export.export.pdf`）：演示文稿导出 PDF 或图片 — 导出用 wpp.export.export.*，不要用本工具代替
- **勿用**：目标文件类型是 .resh — 该格式不支持读取内容，服务端会返回"Unsupported file type"；直接告知用户，不要换参数或换工具重试

#### 调用约束

- **前置检查**：用户提供 URL/分享链时可直接传入 url 参数；否则通过 search_files 获取 file_id
- **禁止**：图片文件（.jpg/.jpeg/.png/.gif/.bmp/.svg/.webp 等）不支持读取正文
- **禁止**：禁止将本工具对 .docx/.doc 返回的 content 未经清洗直接作为 create_file_with_content 的 otl 正文（见 references/workflows/docx-to-otl.md）

**幂等性**：是

> 首次请求返回 status=pending 时，携带该响应中的 task_id 和原读取参数再次请求，将返回文档全量内容
> 表格/多维表：未指定 sheet 时使用默认工作表；未传 sheet_range 时读默认首屏区域；单次返回数据有限
> 读取表格网格选区时，按任务需要传 sheet_response_mode：display 用于读值，structured 用于判断类型和日期/数字语义，full 用于校验完整样式。若本次未走表格网格选区，该参数不会改变返回
> PDF 复杂排版可能有精度损失，提取结果为近似文本
> 必须检查返回的 warnings 字段：内容可能未读全（如仅返回首屏、默认工作表等），warnings 会提示实际读取范围和建议
> 智能文档（.otl）默认返回图片临时可下载 URL；需下载原图/封面/附件时，用 otl.block_query 取资源 ID 后调 download_attachment
> `.md`：默认 markdown（正文即源码）；`.txt`：默认 plain；与 otl/docx/pdf 的 format=markdown（格式转换）不同
> 在线 Markdown：`enable_upload_medias=true` **不会**将正文内 `kdocsmd://` 转为 https；若要导出到本地文件，须用 download_attachment 取 download_url 后替换协议串（步骤见 references/workflows/download-cloud-md.md）

#### 调用示例

首次调用（通过链接读取）：

```json
{
  "url": "https://www.kdocs.cn/l/example"
}
```

异步轮询（首次请求返回 `status=pending`；携带其 `task_id` 再次请求，返回文档全量内容）：

```json
{
  "url": "https://www.kdocs.cn/l/example",
  "task_id": "90cacdde6ac0cfafa2c2d1f12fa70220"
}
```

读取表格指定区域：

```json
{
  "file_id": "EQfLmhXnmxMB7UQE4v3urx2YuK982rEbE",
  "sheet_name": "Sheet1",
  "sheet_range": {
    "row_from": 0,
    "row_to": 99,
    "col_from": 0,
    "col_to": 25
  }
}
```

读取演示文稿（pptx）：

```json
{
  "url": "https://www.kdocs.cn/l/example"
}
```

pptx 异步轮询（首次请求返回 `status=pending`；携带其 `task_id` 再次请求，返回文档全量内容）：

```json
{
  "url": "https://www.kdocs.cn/l/example",
  "task_id": "90cacdde6ac0cfafa2c2d1f12fa70220"
}
```

读取智能文档并导出内嵌图片 URL：

```json
{
  "link_id": "string",
  "enable_upload_medias": true
}
```

#### 参数说明

- `url` (string, 三选一必填: `url` / `link_id` / `file_id`): 金山文档 URL
- `link_id` (string, 三选一必填: `url` / `link_id` / `file_id`): 分享链接 ID
- `file_id` (string, 三选一必填: `url` / `link_id` / `file_id`): 文件 ID
- `task_id` (string, 可选): 任务 ID；返回 `status=pending` 时提供，下次请求须携带该 `task_id` 和原读取参数。
- `format` (string, 可选): 文档内容目标格式。可选值：`markdown` / `plain`（纯文本）/ `kdc`（结构化表示）。txt 默认 plain、可选 markdown/plain；md 默认 markdown、可选 markdown/plain/kdc；csv 默认 markdown、可选 markdown/kdc，不支持 plain；docx/doc/pdf/wps/html/xml/otl（markdown|plain|kdc）；ppt/pptx（markdown|kdc）；xlsx/xls/et 传选区走 sheet_range，dbt 传选表走 dbsheet_records
- `enable_upload_medias` (boolean, 可选): 【文档类 docx/pdf/wps/doc/ppt/pptx/otl】是否将正文内图片等附件转为可下载 URL，默认为true；为true时抽取结果中附件会返回有效期内可下载的 URL。markdown / kdc 抽取路径生效
- `sheet_name` (string, 可选): 【表格类 xlsx/ksheet 等、多维表 dbt】工作表或数据表名称
- `sheet_id` (number, 可选): 【表格类、多维表】工作表或数据表 ID；与 sheet_name 同传时优先使用
- `sheet_range` (object, 可选): 【表格类】读取区域，0-based，起止均含；传入则走选区（默认首屏区域）；不传且 sheet_name/sheet_id 不传则 xlsx/xls/et 走 markdown
  - `row_from` (number): 起始行
  - `row_to` (number): 结束行
  - `col_from` (number): 起始列
  - `col_to` (number): 结束列
- `sheet_response_mode` (string, 可选): 【表格网格选区】响应字段投影，仅当返回 content_format=sheet_range 时生效。display：只返回展示值与合并范围；structured：增加类型、原始值和数字格式；full：返回全部字段和样式。其他读取路径会忽略该参数。可选值：`display` / `structured` / `full`

#### 返回值说明

```json
// status=ok（文档类 docx/pdf/otl）
{
  "code": 0,
  "data": {
    "status": "ok",
    "file_id": "nUaJ8MnXS1MKhbGG1VGdrxGJ7AygCANhG",
    "drive_id": "2101657290",
    "name": "报告.docx",
    "suffix": ".docx",
    "content_format": "markdown",
    "size": 982782,
    "content": "# 标题\n\n正文内容…"
  },
  "msg": "ok"
}

// status=pending（需携带 task_id 获取结果）
{
  "code": 0,
  "data": {
    "status": "pending",
    "task_id": "90cacdde6ac0cfafa2c2d1f12fa70220"
  },
  "msg": "ok"
}

// status=ok（表格类）
{
  "code": 0,
  "data": {
    "status": "ok",
    "file_id": "EQfLmhXnmxMB7UQE4v3urx2YuK982rEbE",
    "drive_id": "2101657290",
    "name": "数据.xlsx",
    "suffix": ".xlsx",
    "content_format": "sheet_range",
    "size": 982782,
    "content": {
      "sheets_info": { "detail": { "sheetsInfo": [{"sheetId": 1, "sheetIdx": 0, "sheetName": "Sheet1", "rowFrom": 0, "rowTo": 4, "colFrom": 0, "colTo": 2}] }, "result": "ok" },
      "range_data": { "detail": { "rangeData": [{"cellText": "姓名", "originRow": 0, "originCol": 0, "understandableType": {"type": "string", "value": "姓名"}}, {"cellText": "100", "originRow": 1, "originCol": 1, "understandableType": {"type": "double", "value": 100}}] }, "result": "ok" }
    },
    "warnings": ["未指定工作表名称，已默认读取第一张可解析的工作表；若需指定表请传入 sheet_name。"]
  },
  "msg": "ok"
}

// status=ok（演示文稿 ppt/pptx）
{
  "code": 0,
  "data": {
    "status": "ok",
    "file_id": "EQfLmhXnmxMB7UQE4v3urx2YuK982rEbE",
    "drive_id": "...",
    "name": "汇报.pptx",
    "suffix": ".pptx",
    "content_format": "kdc",
    "size": 982782,
    "content": {
      "slide_containers": [
        {
          "category": "slides",
          "slides": [
            {
              "name": "封面",
              "shape_tree": [
                {
                  "type": "textbox",
                  "textbox": {
                    "blocks": [
                      { "para": { "runs": [{ "text": "标题文字" }] } }
                    ]
                  }
                }
              ]
            }
          ]
        }
      ]
    }
  },
  "msg": "ok"
}

```

| 字段 | 类型 | 说明 |
|------|------|------|
| `data.status` | string | `ok` 内容就绪 / `pending` 需带本次返回的 task_id 获取结果 |
| `data.task_id` | string | 仅 status=pending 时返回；取得完整内容后不得再次使用 |
| `data.file_id` | string | 文件 ID |
| `data.drive_id` | string | 盘 ID |
| `data.name` | string | 文件名 |
| `data.suffix` | string | 文件后缀（如 .txt .md .csv .html .xml .docx .xlsx .otl .pdf .ppt .pptx） |
| `data.content_format` | string | 内容格式标识，由服务端根据文件类型决定 |
| `data.content` | string|object | 正文内容，类型和结构由 content_format 决定 |
| `data.warnings` | array | 提示信息（仅在有提示时出现，如未指定工作表名称、建议用 otl.block_query 等） |
