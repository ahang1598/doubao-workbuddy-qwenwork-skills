# 表单展示、提交与运行配置

## 职责与阅读依赖
维护表单展示、提交限制、通知、结果页、跳转和抽奖配置。配置目标、授权与完成条件按 [Form Scene](../scenes/form.md#展示与运行目标)，复用已确定的目标。

### 提交、通知、提交后动作与抽奖的共同前置
从对应 Get 取得现值、版本号和只读信息；已有且仍有效的结果可复用。按对应章节传更新参数并保留未改内容。

用户要求个人次数或提交总量限制时，先用 `+form-submission-settings-get` 取得现值和版本，按下方协议更新。响应缺失、结果未知或用户明确要求时再读取。命令不可用、调用拒绝或结果未知时，沿用 [通用调用与恢复](shared-cli-invocation.md#通用恢复)。

## 填写页展示（+form-display-settings-get / +form-display-settings-update）
用 `+form-display-settings-get` 读取分页方式；用 `+form-display-settings-update` 在所有题目同页连续排列与一页一题间切换。

### 展示范围与前置条件
本组命令支持分页、官方主题、插图与单题开始按钮；标题、描述和提交按钮用 `+form-update`，题目用 `+form-questions-*`。

- `--official-theme` 接受 `blue|wathet|gray|purple|flower|entertainment|fog|hourglass|award|goal|work`，整套应用官方配置；不支持任意颜色、背景或 raw theme_settings 写入。`theme_settings` 是有效主题只读快照，颜色、背景与插图以真实返回为准。中文名、色调与选择边界见[官方主题对照](#官方主题对照)。
- `--illustration-layout`：传统模式 `right|background|top`，单题模式 `right|background`，单题 background 为全屏；单题+top 拒绝，仅切单题且原布局 top 时改 right。
  - **题目中文表述 → 取值对照（按题意选，不要猜）**：题目/封面在**左右两侧、题在图旁、左右排版** → `right`；**内容居中、居中嵌套卡片、图作背景把题目放页面正中间、封面铺满** → `background`（传统模式呈现为居中卡片，单题模式为全屏）；**图在上题在下、上下排版、题图上下排列** → `top`（仅传统模式）。判断不准时先用 `+form-display-settings-get` 读现状，再按题意显式设置并独立回读。
- `--illustration-file ./image.png` 上传本地插图，与 `--reset-illustration` 互斥；恢复保留主题、布局和分页。接受非空常规文件 ≤20MiB，jpg/jpeg/png/gif/heif/heic 后缀与内容一致；不接受 token-only 或自报宽高。**插图只支持用户本人上传的图片文件（上传为 bitable_image 素材）；不支持模型生成图片／AI 生图，也不接受图片 URL 或模型产出但未落成本地文件的内容——需要插图时先让用户提供图片文件，再用本命令上传。**
- `--start-button-text` 设置最终单题模式的开始按钮，1..12 UTF-16 单元；与 `--reset-start-button` 互斥。恢复发 customized:false，不带历史 text；传统模式 GET 保留历史按钮配置。填写页提交按钮仍用 `+form-update --submit-button-text`。
- `--display-mode` 不再必传；至少一个实际变更，省略的配置保留。`--revision` 可选非负整数，显式 0 保留。
- 文件写入先 GET 权限、revision 与布局，再检查文件并上传 bitable_image，PATCH 携带初次 GET revision，最后独立 GET；纯配置 PATCH 后也独立 GET。文件路径额外需 docs:document.media:upload。上传后 PATCH/回读失败保留 file_token 与 failed_step，先只读对账，不重传或重放结果未知的写入。HEIF/HEIC 原样上传，不转换 JPEG。

### 官方主题对照
中文名以产品外观面板为准，下表按面板顺序排列，给出中文名 ↔ enum ↔ 色调的对应关系。enum 是 `--official-theme` 的唯一合法取值，也是回读的 `official_theme` 与 `theme_settings.officialThemeTag`；没有别名，不要用中文、SDK 内部主题名（如 `Hourglass`、`Classic`）或其他取值代替。`themeColor` 是主题色的参考值，实际颜色、背景与插图以 `theme_settings` 真实返回为准。

| 中文名 | enum | 主色 / 辅助色 | 视觉气质 | 贴近的说法与选择边界 |
|---|---|---|---|---|
| 春日 | `flower` | `themeColor` `#486478`（雾蓝）。主：很浅的天蓝/雾蓝；辅：暖橘粉点缀 | 清透轻盈（郁金香 + 透明花器） | 清新、春天、轻盈。整体偏冷，不是米色/棕色暖调 |
| 午后 | `entertainment` | `themeColor` `#5D6545`（鼠尾草绿）。主：奶油米色 + 鼠尾草绿；辅：橙红/橘色 | 慵懒温暖（橙红冰饮插画） | 温暖、有亲和力、米色、慵懒、休闲 |
| 晨雾 | `fog` | `themeColor` `#4B635D`（灰绿）。主：浅灰、雾灰，几乎无彩色 | 极简安静（雾中远山轮廓） | 极简、安静、灰色、低调。无彩色，不属于暖调 |
| 效率 | `hourglass` | `themeColor` `#535D89`（蓝紫）。主：冷静蓝色系；辅：淡紫/浅米色过渡 | 理性聚焦（蓝色沙漏插图） | 效率、专注、理性、蓝色。主色偏冷，不是暖褐/米色主题 |
| 荣誉 | `award` | `themeColor` `#465399`（蓝紫）。主：金色/暖橙（奖章）；辅：蓝色丝带 | 克制庆祝（奖章徽章） | 荣誉、表彰、庆祝、金色。插图偏暖，标题、题号与选项强调色偏蓝紫 |
| 目标 | `goal` | `themeColor` `#916957`（棕）。主：红橙靶心 + 米白底；辅：蓝色箭头 | 明确冲刺（箭中靶心） | 目标、冲刺、打卡，以及偏棕的暖色需求 |
| 任务 | `work` | `themeColor` `#49608D`（蓝）。主：冰蓝/深蓝 | 条理执行（大对勾 + 竖向纹理） | 任务、待办、执行、蓝色。整体清冷，不属于暖调 |
| 经典 | `blue` | `themeColor` `#1456F0`（蓝）。主：蓝紫渐变，带高光；选项与题号用蓝色设计 token（`B50`/`B300`/`B700`） | 普通质感（3D 光泽丝带/环形曲面） | 经典、默认、蓝色、通用 |
| 青春 | `wathet` | `themeColor` `#076A94`（青蓝）。主：清爽浅青/浅蓝，非常轻亮；选项与题号用青色设计 token（`W50`/`W200`/`W600`） | 轻快有呼吸感（柔和波浪丝带） | 青春、轻快、清爽、浅色 |
| 静谧 | `gray` | `themeColor` `#1F2329`（近黑）。主：白 + 银灰 + 柔和阴影，接近单色系；选项底色用灰色设计 token（`N50`） | 严肃冷静（白色波纹曲面） | 严肃、正式、黑白灰、低调 |
| 活力 | `purple` | `themeColor` `#4811A6`（深紫）。主：电光蓝/靛蓝；辅：淡紫与粉紫高光；选项与题号用紫色设计 token（`P50`/`P200`/`P800`） | 抽象动感（蓝紫立体丝带 + 玻璃环光晕） | 活力、动感、紫色、科技感 |

- **`hourglass` 的中文名是「效率」，不是“沙漏”**：外观面板没有名为“沙漏”的主题，`hourglass` 只是 API 枚举值。用户说“沙漏”时按插图意象理解（「效率」的插图是蓝色沙漏），再结合色调与场景选预设；回复写「效率」主题（可补充“插图为沙漏”），不要写“已设置为沙漏主题”。
- **“温暖、有亲和力、米色/棕色”**：更贴近午后 `entertainment` 与目标 `goal`；荣誉 `award` 插图偏暖但强调色偏蓝紫。效率 `hourglass`、任务 `work`、经典 `blue`、青春 `wathet`、活力 `purple`、春日 `flower`、晨雾 `fog`、静谧 `gray` 主色偏冷或无彩色，不要因为其中一个暖色值就判定整体温暖。
- `theme_settings` 的颜色 token 形如 `rgb(83, 93, 137);rgb(186, 180, 165)`：分号两段是同一个 token 的两种取值（SDK 的颜色 token 为适配 dark mode 而设），不是“主色;辅助色”。判断冷暖看 `themeColor` 与上表配色，不要把分号后的暖色值当成主题的辅助色。
- 只能从 11 个预设中按色调与场景选择。用户要任意颜色、指定色值或背景时，说明不支持并给出最接近的预设；写入后独立 GET，核对 `official_theme` 与 `theme_settings.officialThemeTag` 等于目标 enum。

### 展示配置参数、取值与示例
| 参数 | 适用 | 必填 | 规则 |
|---|---|---|---|
| `--base-token` | 两条命令 | 是 | 表单所属 Base |
| `--table-id` | 两条命令 | 是 | 表单所属 Table |
| `--form-id` | 两条命令 | 是 | 表单 ID |
| `--display-mode` | update | 是 | `traditional`：所有题目同页；`one_question_per_page`：一页一题 |
| `--revision` | update | 否 | 当前版本整数；传入值必须与服务端一致，省略则跳过版本校验 |

```bash
lark-cli base +form-display-settings-get \
  --base-token "<base_token>" --table-id "<table_id>" --form-id "<form_id>"
lark-cli base +form-display-settings-update \
  --base-token "<base_token>" --table-id "<table_id>" --form-id "<form_id>" \
  --display-mode traditional --revision 12
```

不做版本校验时省略 `--revision`，只传 `--display-mode one_question_per_page`（或 `traditional`）。

### 展示配置请求与返回
GET 与 PATCH 的 `data` 同形；带版本的请求也使用此结构：

```json
{"display_mode":"one_question_per_page","revision":13}
```

省略 `--revision` 时请求体完全不发该字段：

```json
{"display_mode":"traditional"}
```

`display_mode` 是字符串；不得在回复、日志或文档透出 SDK 内部数字枚举。使用更新响应中的已保存模式和新 `revision`；响应缺失或用户明确要求时再 Get。

### 展示配置错误与重试
| 情况 | 表现 | 处理 |
|---|---|---|
| `--revision` 与服务端不一致 | conflict | 重新 Get 最新 `revision`，确认无他人并发改动后用新值重试 |
| `--display-mode` 不在枚举内 | 本地拒绝 | 仅用 `traditional` / `one_question_per_page` |
| `--revision` 为负数 | 本地拒绝 | 省略参数以跳过版本校验 |

成功写入会推进 `revision`；旧值重试必然继续 conflict，重试前必须重新读取。

## 填写页提交按钮

`+form-update --submit-button-text "确认提交"` 必须真实执行，写入原生 `submitButtonText`，1..12 UTF-16 单元。先 `+form-get`，修改后独立回读 `submit_button.customized=true`、`submit_button.text` 与目标一致；只查帮助／dry-run、改开始按钮、结果页或跳转均不算完成。按钮单项更新不重置名称／描述／主题，收尾仍未写入则继续执行。

## 提交设置（+form-submission-settings-get / +form-submission-settings-update）
更新前执行共同前置。update 每次只能修改一个顶层组：

| 组 | 规则 |
|---|---|
| `submission_period` | 开启时同时提供开始时间、结束时间和 IANA 时区；更新其他字段时可原样带回已过去的已有开始时间，由服务端最终判断 |
| `user_submit_limit` | 次数 1～999；周期为 `total`、`day`、`week` 或 `month` |
| `total_submit_limit` | 总次数 1～100000 |
| `allow_modify_submission` | 允许或禁止修改已提交记录 |
| `ai_voice_input` | 允许或禁止语音输入 |

题目的日期输入范围约束答案值，`submission_period`（原生 `submitPeriod`）约束表单填写窗口，两者不能互代。原话规定“从今天起／某日起为期 15 天”等填写周期时，按当前任务日期和 Base 时区算起止，执行 `--submission-period-enabled=true --start-at <RFC3339> --end-at <RFC3339> --timezone <IANA>`；只在学习计划描述中写周期不生效。独立 Get 核窗口已启用、起止及 timezone。

关闭限制时只传该组启停参数，不得携带已停用组的时间、次数或周期。

### 填写有效期与 Base 时区
`submission_period.timezone` 必须等于已取得的 Base 时区，不得替换。空值表示 Base 未设时区：按 [Base 时区流程](../scenes/base.md#更新-base-时区)定目标，执行 `+base-update --time-zone <IANA 时区>`；使用更新响应中的时区，缺失时再读取。
时间格式与参数见 [Base 时区协议](base-commands.md#更新-base-时区)。

## 通知配置（+form-notifications-get / +form-notifications-update）

用户要求“提交后通知某人／有人填写就提醒／定时提醒填写”时，能力支持就优先并尽力用表单原生通知：`on-submission` 对应 `submitNotifications`，`scheduled` 对应 `scheduledNotification`。使用 `+form-notifications-update --enabled=true` 真实配置并启用，不存在另一个 create／enable 命令；不能只 dry-run、写文案、发即时消息或建 Workflow 替代表单通知。更新前执行共同前置，更新后独立回读启用状态、接收人与时间；仅明确超出原生能力且用户接受时另交 Workflow，并说明它不是表单通知。

表单通知原生支持群接收人：人员仍用 `--receiver-open-id`；群用 `--receiver-type group --receiver-group-id <群id>`，群 ID 支持原生正十进制整数或 `oc_` 开放 `chat_id`。`oc_` 由服务端换算为原生 ID 后鉴权，落库为 `{id,userType:1}`。可重复接收人参数，人员与群合计 1～100 个；服务端校验当前操作人是群成员，无权仍返回 `800004006`，应处理权限，不换身份或改用工作流绕过。

一次只更新 `on-submission` 或 `scheduled`；定时通知还须提供未来的 RFC3339 时间、与 Base 相同的 IANA 时区，以及 `no_repeat`、`day`、`week`、`month`、`year`、`workday` 之一。一次性发送表单／提醒填写也用 `scheduled` + `no_repeat`；“明天”等相对日期以本次任务当前日期及目标时区计算，不能沿用旧运行日期。关闭只传 `--type`、`--enabled=false` 和可选 `--locale`，不带接收人或时间参数。

`revision` 控制并发；Get 返回时，Update 应带回当前非负值。

```bash
lark-cli base +form-notifications-update --base-token "<base_token>" --table-id "<table_id>" --form-id "<form_id>" \
  --type on-submission --enabled=true --receiver-type group --receiver-group-id "<真实 oc_chat_id>" --as user
lark-cli base +form-notifications-update --base-token "<base_token>" --table-id "<table_id>" --form-id "<form_id>" \
  --type scheduled --enabled=true --receiver-type group --receiver-group-id "<真实 oc_chat_id>" \
  --notify-time "<未来 RFC3339，如 2026-12-02T08:00:00+08:00>" --timezone "<Base 的 IANA 时区>" --repeat-type no_repeat --as user
lark-cli base +form-notifications-get --base-token "<base_token>" --table-id "<table_id>" --form-id "<form_id>" --as user
```

配置后独立执行 `+form-notifications-get`，核对群的规范化十进制 `id`、`userType=1` 和启用状态，人员的 `open_id` 以及未改的另一组通知；`oc_` 写入、十进制读回是预期行为。工作流仅用于非表单通知的定时群消息场景，不替代表单原生通知。

## 提交结果页与跳转（+form-submit-actions-get / +form-submit-actions-update）

更新前执行共同前置。一次只更新 `result-page` 或 `redirect`。启用结果页时标题必填且最多 12 个字符；启用跳转时只接受 HTTP 或 HTTPS URL。

`--description` 接受文本和 Markdown 链接，对应描述的 `text` / `url`；主动写入不得构造人员 `mention`。省略则保留当前描述（含已有 `mention`），传空字符串则清空；只改标题时不得重写描述。

`revision` 控制并发；Get 返回时，Update 应带回当前非负值。

## 抽奖配置（+form-lottery-get / +form-lottery-action）

更新前执行共同前置。`--agree-lottery-terms` 表示条款已获同意；按 [Scene 的抽奖授权](../scenes/form.md#填写有效期与抽奖)核对同意条件后传入。

- `enable`、`update` 必须提交完整 `--config-json`；`update` 还必须带 Get 返回的非负 `version`。
- `probability` 是 0～10000 的整数；`awards` 必须含 1～7 个奖品。
- 每个奖品必须有唯一 `position`，仅限 `0`、`1`、`2`、`3`、`5`、`6`、`7`；数组顺序不决定九宫格位置。
- `enable` 禁止携带 `award_id`。`update` 保留已有奖品时带回 Get 的 `award_id`，新增奖品时省略。
- `disable` 不接受 `--config-json`。
- `relink-winning-table` 可省略 `--config-json`；提供时不得含 `awards`。
- `icon_token`、`winning_table` 是只读信息，不得写回。
