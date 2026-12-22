# 取回整份 DOCX 再修改

按 [Canvas 编辑路线](canvas-doc.md#编辑路线选择)选择本流程。提交的是整份 DOCX，会替换当前 Canvas 的内容。先备齐要用的材料，取回文件后直接开始改，尽量缩短两次操作之间的时间。

## 第 1 步 · 确定文档模式

修改前先确定文档模式。已有当前模式就复用，不明时用 `+local-fetch --scope revisions` 读 `data.command_result.document_mode`。

`reading` 模式只读，仍无法确定模式时暂停修改。

## 第 2 步 · 取回并编辑文件

用 [`+ooxml-fetch`](../protocol/cli/ooxml.md) 取回文件。

- **隔离副本原地改 XML（硬禁令）**：保留取回原件作为只读基线副本，基于隔离工作副本原地修改目标 XML 节点，完成后再写回提交路径；**严禁使用 `Document()` 新建空白文档重拼内容**。局部或结构保留型修改严禁清空 `w:body` 后重插全文；仅当用户明确要求**整篇全新改写/更换体裁并替换全部原正文**时，保留原包的 `styles/theme/settings/sectPr` 等部件，一次性干净移除被替换的旧正文节点后再写入新正文，严禁新旧段落交错残留。
- 必须完整保留未涉及的封面、目录（TOC）、页眉页脚、分节符、样式表、编号、主题、域结构（`<w:fldChar>`/`<w:instrText>`）及其他部件与关系，只改目标节点和必要关联项；修改含域段落时仅改普通 `<w:t>` 文本节点，不重建含域 run。
- **一次写对的关键格式约定**：① 用户要求统一全文或指定章节字体、字号或行距且未限定仅改正文时，在同一次遍历中同步更新目标范围内的正文与表格单元格段落（仅全文统一时改 `styles.xml` 默认/Normal 样式）；② 新增标题优先复制同级已有标题的 `w:pPr`（含样式、`outlineLvl` 与 `keepNext`），无同级参考时使用标题样式或显式写 `<w:keepNext/>`；③ 新增或改写 run 时复制相邻普通正文 run 的 `w:rPr`（不从带灰色/彩色/高亮或加粗标签的 `run[0]` 盲目继承，避免整段正文误加粗或串色）；④ 除用户明确要求外不插显式分页符，确需新起一页时优先在章节标题设 `<w:pageBreakBefore/>`，不插空白分页段。
- 需要改选区时，用选区内容和相邻结构在 DOCX 中定位。Canvas 块 ID 不能当作 OOXML ID。
- `revising` 模式下把改动写成修订，无法合法写成修订时停止；涉及大篇幅修订（含 `revising` 模式或用户要求修订标注）时，优先按句/段粒度写入 `<w:ins>`/`<w:del>`，避免单次提交数千条逐词碎片修订导致客户端保存超时。
- 新批注和修订的作者信息来自本次取回的 `current_user`。

## 第 3 步 · 提交文件

用 `+ooxml-update --doc "<token>" --file-path "<返回的 DOCX 路径>"` 提交。

收到受理回执后可以回复「已提交」。

后续操作需要用到新内容，就等客户端应用这份 DOCX 后再做。例如要更新目录，先等正文改动生效，再用 [Canvas 目录命令](../protocol/canvas-doc-toc.md)。

**保存与提交**：

编辑脚本保存成功后执行第 3 步提交，可以在同一次工具调用中依次执行；保存失败就先处理错误，不提交旧文件。只保存这份工作文件还没有修改当前 Canvas。

**工作文件与交付**：

用于编辑和提交的 DOCX 是工作文件，客户端可能在提交后清理。提交后按 [Canvas 的交付规则](canvas-doc.md#交付)回复。用户另要副本时，等客户端应用后再取当前版本。

## 编辑约束

**同一份底稿与并发改动**：

- 取回文件后，正文改动都写进这份 DOCX。提交前别穿插 Canvas 写入，只有编辑完成才提交这一路径。
- 如果 Canvas 已有新改动，从最新版本重新取回并定位目标，原快照不能继续提交。整份提交接口无法保证拦住并发改动。
- 提交结果不明时，先[跟进原请求](canvas-doc-recovery.md)。

**对象结构与 ID**：

- 新增对象可沿用最近同类结构。
- 关系使用目标部件的关系 ID，新增书签与批注使用各自范围内的唯一 ID。
- 绘图 `wp:docPr/@id` 使用全局唯一的无符号 32 位值。

只需读取修订后的正文时可直接提取可见文本；需要修订节点和边界时用 `lxml` 读取 `w:ins`、`w:del` 等节点。

## 新增批注与修订

### 作者与时间

使用本次 `+ooxml-fetch` 返回的 `current_user`，原生 `w:author` 写 `name`。

- 新增批注的 `w:date` 写本次操作的本地时间，格式为 `YYYY-MM-DDTHH:mm:ssZ`，不得换算为 UTC。
- 修订的 `w:date` 写本次操作的真实 UTC 时间。

不得照抄样例或硬编码。导入时仅通过 `userId` 识别用户。按取回协议处理缺少 `user_id` 的情况。

### 批注作者与锚点

批注作者身份写入标准 `word/commentsPeople.xml`，不使用 `customXml`：

```xml
<w15:people xmlns:w15="http://schemas.microsoft.com/office/word/2012/wordml">
  <w15:person w15:author="<current_user.name>"><w15:presenceInfo w15:providerId="<current_user.provider>" w15:userId="<current_user.user_id>"/></w15:person>
</w15:people>
```

- 已有同名 `person` 时更新并复用，否则新增。

缺少该 part 时，创建部件并补齐关系与类型声明：

| 位置 | 操作 |
| --- | --- |
| `word/commentsPeople.xml` | 创建上面的作者身份部件 |
| `document.xml.rels` | 添加类型为 `http://schemas.microsoft.com/office/2011/relationships/people` 的关系 |
| `[Content_Types].xml` | 添加 `/word/commentsPeople.xml`，类型为 `application/vnd.openxmlformats-officedocument.wordprocessingml.people+xml` |

- 不得把 relationship 或 Content Type 写成 `commentsPeople`。
- 普通批注在 `word/comments.xml` 创建 `w:comment`，正文 `w:commentRangeStart`、`w:commentRangeEnd`、`w:commentReference` 的 `w:id` 必须与其一一对应。

### 修订节点

- 修订替换仅切分普通文字 run，不跨书签、域或已有修订；复制原 run 的完整 `w:rPr`。
- 插入使用 `w:ins/w:r/w:t`，删除使用 `w:del/w:r/w:delText`。
- `w:id` 全文档唯一且作为 `nativeId`。
- `w:ins` 的 `nativeKind` 为 `textInsert`，`w:del` 为 `textDelete`。

### 修订作者与部件关系

修订作者身份使用以下 `customXml`，`userId/userName/userProvider` 分别写 `user_id/name/provider`。

`partUri` 写原生修订所在 part。

替换修订的 `w:ins` 和 `w:del` 必须分别写一项，即使作者相同也不得省略或合并：

```xml
<tto:revisionAuthors xmlns:tto="http://schemas.bytedance.com/office/word/2026/revisionAuthor">
  <tto:revisionAuthor partUri="word/document.xml" nativeKind="textInsert" nativeId="<w:ins 的 w:id>" userId="<current_user.user_id>" userName="<current_user.name>" userProvider="<current_user.provider>"/>
  <tto:revisionAuthor partUri="word/document.xml" nativeKind="textDelete" nativeId="<w:del 的 w:id>" userId="<current_user.user_id>" userName="<current_user.name>" userProvider="<current_user.provider>"/>
</tto:revisionAuthors>
```

- 按 `itemPropsN.xml` 的 `schemaRef` URI 定位并复用 `revisionAuthors` 部件。
- 缺失时使用无冲突编号创建对应 `customXml` 部件并补齐 package 声明。
- 必须在 `word/_rels/document.xml.rels` 中以类型 `http://schemas.openxmlformats.org/officeDocument/2006/relationships/customXml`、目标 `../customXml/itemN.xml` 建立关系，不得写入包根 `_rels/.rels`。
- `itemN.xml` 再通过 `customXml/_rels/itemN.xml.rels` 中类型为 `http://schemas.openxmlformats.org/officeDocument/2006/relationships/customXmlProps` 的关系关联 `itemPropsN.xml`。
