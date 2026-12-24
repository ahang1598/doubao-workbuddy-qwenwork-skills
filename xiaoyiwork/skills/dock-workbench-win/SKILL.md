---
name: dock-workbench-win
description: 小艺Work 工作台插件访问工具：读取/操作右侧工作台当前任务里的页签内容——文件预览/编辑器页签中用户评论选中的元素（inspect：单元格/段落/形状引用）、编辑器元素改写（editor set-text：段落/单元格/形状文本即时写回）、页签清单（state：文件/表格/幻灯/网页标签概览）。当用户消息尾部出现「工作台元素」上下文块（用户在文件/表格/文档/演示中评论了元素并附上修改意见）、或需要查询/修改任务里打开的文件内容时使用。触发关键词：工作台、文件页签、评论元素、拾取元素、单元格、选中内容、修改选中、页签列表。浏览器页签的打开/点击/表单操作请用 xiaoyiwork-browser-control-win 技能（本技能不含浏览器操作）。
---

# 小艺Work 工作台插件访问 Skill

读取/操作右侧工作台**当前任务**的页签与拾取元素。所有动作只作用于当前任务的页签——
其它任务的页签不可见也不可操作（任务隔离；跨任务访问返回 `TAB_WRONG_CONVERSATION`，
此时应提示用户先切换到目标任务）。

## 环境初始化（始终最先执行此步骤）

```bash
NODE_CMD=""
# 小艺 Work 会注入已验证的托管 Node；独立运行时再回退系统 Node。
if [ -n "${CLAW_NODE_EXE:-}" ] && "$CLAW_NODE_EXE" -v 2>/dev/null; then
  NODE_CMD="$CLAW_NODE_EXE"
fi
if [ -z "$NODE_CMD" ] && command -v node &>/dev/null; then NODE_CMD="node"; fi
if [ -z "$NODE_CMD" ]; then
  echo '{"ok":false,"error":{"code":"DOCK_CLI_NO_RUNTIME","message":"未找到 Node 运行时"}}'
  exit 1
fi
```

> 检查完成后，后续所有命令用 `"$NODE_CMD" scripts/dock-cli.mjs …` 调用
> （工作目录 = 本技能根目录；脚本位于 `scripts/` 相对路径）。

## 操作入口

| 操作 | 命令 |
|------|------|
| 命令目录（发现全部命令） | `"$NODE_CMD" scripts/dock-cli.mjs help` |
| 当前任务页签概览 | `"$NODE_CMD" scripts/dock-cli.mjs state` |
| 读拾取元素内容 | `"$NODE_CMD" scripts/dock-cli.mjs files inspect --tab-id {tab_id} --ref {ref}` |
| 编辑器状态（脏/冲突） | `"$NODE_CMD" scripts/dock-cli.mjs editor state --tab-id {tab_id}` |
| 改写选中元素文本 | `"$NODE_CMD" scripts/dock-cli.mjs editor set-text --tab-id {tab_id} --ref {ref} --expect "{原文}" --text "{新文本}"` |
| 定位并高亮元素 | `"$NODE_CMD" scripts/dock-cli.mjs editor locate --tab-id {tab_id} --ref {ref}` |

## 通用约定

1. **输出 JSON**；可加 `--query tabs`（点路径）只取需要的字段。
2. **错误形状统一**：`{"ok":false,"error":{"code","message","hint"}}`；错误码重试语义：
   - `DOCK_UI_NOT_READY`：可稍后重试；
   - `NO_SUCH_TAB` / `STALE_REF`：`state` 重枚举 / 重新拾取后重试；
   - `DOCK_PROXY_UNAVAILABLE` / `DOCK_CLI_NO_RUNTIME` / `TAB_WRONG_CONVERSATION`：勿重试。
3. **tab_id / ref 来源**：用户消息尾部「工作台元素」块的「标签页」「引用」字段；
   没有该块时先 `state` 查看当前任务的页签。
4. **任务隔离**：`state` 只返回当前任务的页签；引用其它任务的 `tab_id` 会被拒绝
   （`TAB_WRONG_CONVERSATION`）——引导用户切换任务，不要反复重试。
5. 每条命令的可复制示例见 `help` 目录中的 `example` 字段。

## 编辑器写回（word-editor / sheet-editor / ppt-editor）

用户消息尾部「工作台元素」块出现 `- 可编辑：是`、`- 评论：` 与 `- 修改：` 时，该元素支持对话回写。
按以下顺序执行：

0. 拾取方式因编辑器而异，三个编辑器统一为「评论式拾取」——用户选中元素后先弹气泡
   输入评论，评论随元素一起进输入框 chip，正文可以为空：
   - 文档编辑器：**划选文字后右键「评论」**（选区级，`--expect` 用选中的那段原文）；
     正文段落与浮动文本框（封面标题、标注框等）都支持，文本框的 `区域` 字段为「文本框」；
   - 表格/演示编辑器：底部状态栏「评论」按钮（单元格/形状级）。

   尾块里的 `- 评论：…` 就是用户本轮修改要求，**直接按评论执行**；元素消息已含
   「来源 / 标签页 / 引用 / 文本」，不要要求用户再把文件附加到输入框，也不要让用户
   重复描述位置。

1. `files inspect --tab-id {tab_id} --ref {ref}` 读完整载荷（`text` / `fields` / `state`）。
   文档选区额外带 `页 / 节 / 区域 / 段落序号 / 总段落数 / 段落样式 / 上文 / 下文`，
   表格内选区还带 `表格行 / 表格列 / 表格尺寸`——用它们核对是否选到了预期位置
   （写回仍以 ref 的 paraId + 偏移为准，这些字段不参与定位计算）。
2. `editor state --tab-id {tab_id}` 确认 `dirty` / `conflict`（改文件前必查；
   任一为 true 时先让用户保存/处理冲突横幅，不要直接改文件）。
3. 按「评论」生成新文本后调用
   `editor set-text --tab-id {tab_id} --ref {ref} --expect "{原文}" --text "{新文本}"`
   - `--expect` 用 fenced「文本」块的原文（**不是「摘要」行**——摘要带页/类型前缀；
     表格也可用「当前值」字段）；空白差异会自动归一；不符返回 `VALUE_MISMATCH`
     （说明内容已变，需让用户重新拾取），不要盲写。
   - 文档编辑器的选区可能含行内图片/域等不可见字符（`\uFFFC`），模型回传容易丢；
     此时可省略 `--expect`，桌面会以拾取时登记的原文做比对与 search。
   - 长文本用 `--text-file <utf8 路径>` / `--expect-file <utf8 路径>` 代替内联参数
     （Windows 命令行长度/引号限制）。
   - `--ref` 内含文档版本；重载后旧 ref 返回 `STALE_REF`，让用户重新拾取。
   - 多个元素各自带评论时，逐个 `set-text`（一次一个 ref），最后汇总告知用户。
4. 成功后提醒用户「已修改，按 Ctrl+S 保存」——该命令只改编辑器内存，不自动落盘。
5. 表格单元格也可继续用既有 `files set-cell`（`--sheet` + `--cell`），语义同为改内存。

**结构性改动**（插入/删除行列、增删页、改样式、改版式）`set-text` 覆盖不到：

- 先 `editor state`；`dirty=true` 时先让用户保存，不要直接改文件（否则触发冲突横幅）。
- 原地修改尾块「来源」指向的文件，保存后编辑器会自动刷新（file-watch）。
- 原地改用户文件时不要套用 xiaoyi-docx / xiaoyi-xlsx / xiaoyi-ppt 技能的 AIGC 标记流程
  （会改变用户文档内容）；用最小脚本原地写回（docx 按 `w14:paraId` 定位 `w:p`、
  xlsx 用 openpyxl 且禁止 `data_only=True`、pptx 解包 slideN.xml 按 `<a:t>` 文本定位）。

## 与浏览器技能的分工

- 浏览器页签（网页打开/点击/填表/快照）→ 使用 **xiaoyiwork-browser-control-win** 技能（技能市场安装）；
- 文件/表格/文档/演示页签、其中的拾取元素与编辑器改写 → 使用**本技能**；
- 两套描述不重叠：一个「浏览器标签」请求永远不要用本技能，一个「文件内容/修改选中内容」请求
  永远不要用 xiaoyiwork-browser-control-win。
