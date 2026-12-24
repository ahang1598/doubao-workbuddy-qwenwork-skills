# 题庄题库接口参考

## 服务与认证

- 默认接口地址：`https://tizhuang.qcscience.cc/api`
- 官网：`https://tizhuang.qcscience.cc/`
- `QUESTION_SERVICE_URL`：可选，自定义接口地址。
- `QUESTION_SERVICE_LICENSE`：可选，注册用户在本地保存的题库授权。
- `QUESTION_SERVICE_ACCOUNT_TOKEN`：仅用于已登录账号的持久试卷操作，应只保存在本地。

未配置授权时，脚本通过 `POST /v1/trials` 创建匿名试用，并把匿名标识和试用令牌缓存到本机。匿名试用有效期为 24 小时，最多返回 100 道题。元数据查询不消耗题目额度。

任何授权、令牌和密码都不得写入 URL、对话内容、输出或日志。

## Coze 网络传输

Coze 专用包优先使用 `coze_workload_identity.requests` 发送请求，以应用平台提供的受信出站网络与证书链。脚本不依靠 Coze 环境变量做运行时判断；只有无法导入该模块时，才使用标准库 `urllib.request`。

两条路径都必须保持 TLS 证书和主机名校验开启。不得使用不安全 SSL 上下文、关闭验证的请求选项或任何跳过验证的 fallback。Coze 传输返回 `502` 只能证明该次代理链路没有获得可用上游响应，不能单独证明题庄公共服务异常。

## 常用命令

```text
onboarding        查询当前免费方案、注册地址和组卷地址
subjects          查询学科
grades            查询年级
editions          查询教材版本
question-types    查询题型
chapters          查询教材章节
knowledge-points  查询知识点与知识树节点
resolve           用名称校验筛选条件（免费元数据，不消耗额度）
questions         按条件抽取题目
question          按题库 ID 获取单题
practice-page     创建临时练习测验页
builder           生成智能组卷交接链接
papers            列出账号的试卷
paper-shares      列出某试卷的分享链接
share-paper       创建公开分享快照
rotate-share      轮换分享令牌
revoke-share      撤销分享链接
quota             查询当前额度
```

运行 `python scripts/question_bank.py <命令> --help` 查看该命令的全部参数。

## 抽题筛选参数

主要参数包括：

- `--subject-id`：学科 ID。
- `--grade-id`：年级 ID。
- `--edition-id`：教材版本 ID。
- `--chapter-id`：章节 ID。
- `--question-type`：题型。
- `--difficulty-min`、`--difficulty-max`：难度范围。
- `--year`：年份。
- `--keyword`：关键词。
- `--knowledge-id`：精确知识点 ID。
- `--knowledge-tree-id`：知识树分支 ID，可重复传入多个分支。
- `--with-images`：只在用户明确需要图片题时使用。
- `--limit`：返回数量。
- `--random`：随机抽题。

`--knowledge-id` 与 `--knowledge-tree-id` 不能混用。教材版本、章节和知识点是不同筛选维度，可以组合使用。不得把教材版本 ID、章节 ID、知识点 ID 相互替代。

### 名称解析（resolve）

`resolve`、`questions`、`practice-page`、`builder` 都接受按名称筛选的参数：
`--subject`、`--grade`、`--edition`、`--knowledge`、`--knowledge-scope`（`branch` 默认 / `exact`）。

- 名称基于实时公开元数据解析，`resolve` 本身不抽取题目、不创建试用、不消耗题目额度。
- 名称须精确匹配；部分匹配会返回候选列表供选择，不猜测唯一项。
- `--knowledge-scope branch` 含全部后代知识点；`exact` 只选精确关联的知识点 ID，且 builder 不支持 exact。
- 名称与 ID 同时冲突时，在发起任何计费调用前停止并提示。
- 校验教材版本要求同时提供学科与年级。
- 解析后的标签以 JSON 打到 stderr，stdout 上的正常响应不变。
- 未知但只想按 ID 精确筛选且没有教材版本时，仍可兼容直接使用 ID；需要核对标签时先用 `resolve` 预检。

运行 `resolve --subject 数学 --knowledge 分数` 可先确认名称能否映射到唯一 ID 再抽题。

## 练习测验页

`practice-page` 支持学科、年级、题型、难度、年份、教材版本、章节、知识点、关键词、图片和数量筛选。

成功结果包括：

- `page_url`：在线答题地址。
- `paper_url`：试卷视图和打印地址。
- `question_count`：题目数量。
- `expires_at`：失效时间。

临时页面保持题目原文和图片，提交前隐藏答案，可用于在线答题、测验和打印。临时练习页通常 7 天内有效（`page_url` 在线答题、`paper_url` 打印视图，二者可自由切换，无需重复创建页面）。给学习者发链接，不要在对话里复述题目或答案。

## 智能组卷交接

`builder` 可携带标题、组卷要求、学科、学段、年级、教材版本、章节、知识树范围、题型、难度、关键词、地区、学期、图片要求和题目数量。

组卷链接只携带无凭据的有限上下文。不得放入授权、账号会话、邮箱、密码、学生姓名或其他敏感个人信息。用户在题庄页面明确确认后，才会创建并保存试卷。

## 试卷与分享管理

持久化试卷与分享需要账号凭据（`QUESTION_SERVICE_ACCOUNT_TOKEN` 指定的本地会话令牌），不是 Agent 授权 License。令牌只保存在本地，绝不写入对话或输出。

- `papers`：列出账号的试卷。
- `paper-shares --paper-id`：列出某试卷的分享链接（最多 100 条，未失效的活动链接排在前）。
- `share-paper --paper-id`：创建不可变的公开快照，可传 `--expires-in-days`（1–365）、`--include-answers`（默认 false）、`--no-watermark`（去掉公开水印）。
- `rotate-share --paper-id --share-id`：作废旧令牌、为同一快照签发新令牌。
- `revoke-share --paper-id --share-id`：撤销分享链接。

规则要点：

- 仅 `include_answers` 会公开标准答案，解析、说明仍保持私有；水印默认显示。
- 快照 JSON 上限 8 MiB；每试卷最多 20 个未过期活动链接，每账号最多 200 个。
- 先 `paper-shares` 列表明细，确认 `paper_id + share_id` 唯一后再做撤销/轮换等破坏性操作。
- 有分享链接的任何人都可查看该链接选定的内容，安全默认是只含题目且带可见水印。
- `404` 表示分享不存在/已撤销/作者停用，`410` 表示已过期；这类错误不得自动重试，也不得编造链接。
- 组卷交接链接只携带无凭据的有限上下文，不放入授权、账号、邮箱、密码、学生姓名等敏感信息。

## 返回内容规则

- `questions` 和 `subquestions` 是真实题源及复合题结构，不得拆散或重写。
- 原始选项字母、标准答案、解析、题目图片和题库 ID 均须原样保留。
- 多题练习默认先隐藏答案；只有用户完成作答或明确要求答案时才显示。
- `image_urls` 是题目图片的绝对地址，不得猜测、替换或生成缺失图片。

## 常见状态

- `401`：授权无效或已经失效。
- `404`：资源不存在或链接不可用。
- `410`：临时页面或公开链接已经过期。
- `422`：筛选参数或 ID 不符合接口要求。
- `429`：当前免费体验或每日额度已用完。
- `502`：上游服务暂时不可用，应报告真实错误，不得编造题目或成功链接。

授权和额度错误不得自动重试。网络错误可在不改变筛选条件、不重复消耗额度的前提下谨慎重试一次。
