# Changelog

## 1.12.21

- 新增 `references/lessons-2026-12-07-post-pipeline-and-acceptance.md`（2026-12-05~12-07 三天 EP1/EP2/EP3 全片生产实测沉淀）：
  静帧→i2v 微动根治 PPT 感（**修正旧做法：zoompan 同样被读作幻灯片**）、
  SeedVR2 超分（batch>1 必 OOM 硬线）、RIFE 补帧（整片 5–6h，先超分再补帧）、
  acceptance_gate 10 项闸门（新增「真实帧数」逐帧解码，不信容器声明值）、
  30 维 rubric v3 放行门槛（总分≥8.0 + 关键四维≥8.5 + 无维<6）、
  装配终编码只做一次（分段→concat→调色→concat = 3 代损失）、
  本地 Qwen3-TTS 分层混音实测参数、资产按硬伤簇重抽策略、10 条新坑。
- SKILL.md §10 配套文件索引补入该 reference，references 索引覆盖率保持 41/41。
- 「下一步牵引」补一条：成片被判 PPT 感 / 要做超分补帧 / 要建验收闸门时的入口。
- 与 v8 技能 `v8-h3-local-production` 附录 F/H 同源；附录 H 的 H0 已记录对附录 F 的
  三处修正（zoompan 判据、ComfySwitch 接线、141f 耗时分档）。


## 1.12.20

- references 卸载标注补全：`references/h3mise-integration.md`（652 行）此前全文
  无任何卸载声明 —— SKILL.md §9.11 索引行有标注，但读者直接打开该 reference
  时会误以为 H3Mise 仍可用。已在文件头部加卸载声明并区分「已作废的历史调用」与
  「仍有效的工程结论（API Format 构建/校验、能力绑定机制、AddGuide 接线等）」。
  652 行操作事实按既定边界全部保留，未做任何改写。

## 1.12.19

- 动作指引时态修复：SKILL.md「动 H3Mise Provider 之前先读 §9.11.1」指向已于
  2026-10-30 卸载的对象。§9.11.1 的方法论（能力是绑定出来的，不是申报出来的）
  仍有效，已改为「改 Provider 的 `capabilities` 之前先读」，并加注旧 H3Mise Provider
  已随 4789 卸载、不要再去寻找。

## 1.12.18

- references 层时态一致性修复：`references/h3-workflow-matrix.md` 把已于 2026-10-30 卸载的
  H3Mise(:4789) 写成「本机实测可用」的当前服务栈，并给出指向 4789 的可执行探活命令
  （称「返回 200 即导演台在线」）。已把服务栈描述、可选工作流行、探活命令、工作流清单条目
  统一改为导演台(:8099)，并加卸载标注。保留 `h3mise-integration.md` 等处的 4789 操作事实。
- references 索引补全：`h3-community-standard-build.md`（697 行，「社区怎么搭」的单一事实源）与
  `lessons-2026-11-16-bluescreen-weapon-assets.md`（126 行，P0 蓝屏防护 + 冷门武器形制锚定）
  此前未被 SKILL.md 索引表收录，用户无法发现；现已补入，references 索引覆盖率 40/40。
- SKILL.md 索引措辞：可选后端「本地 H3 / H3Mise / 云端 ComfyCloud」改为「本地 H3 / 导演台 8099 / 云端 ComfyCloud」。

## 1.12.17

- references 层时态一致性修复：`references/h3-workflow-matrix.md` 把已于 2026-10-30 卸载的
  H3Mise(:4789) 写成「本机实测可用」的当前服务栈，并给出指向 4789 的可执行探活命令
  （称「返回 200 即导演台在线」）。已把服务栈描述、可选工作流行、探活命令、工作流清单条目
  统一改为导演台(:8099)，并加卸载标注。保留 `h3mise-integration.md` 等处的 4789 操作事实。
- references 索引补全：`h3-community-standard-build.md`（697 行，「社区怎么搭」的单一事实源）与
  `lessons-2026-11-16-bluescreen-weapon-assets.md`（126 行，P0 蓝屏防护 + 冷门武器形制锚定）
  此前未被 SKILL.md 索引表收录，用户无法发现；现已补入，references 索引覆盖率 40/40。
- SKILL.md 索引措辞：可选后端「本地 H3 / H3Mise / 云端 ComfyCloud」改为「本地 H3 / 导演台 8099 / 云端 ComfyCloud」。

## 1.12.16

- 文档渲染修复：`references/director-web-lessons.md` 一处表格单元格内的管道符未转义，
  导致该行被解析为 4 列而表头只有 3 列，渲染时列错位；已按 GFM 规范转义。

## 1.12.15

- 脚本可执行性修复：11 个 `scripts/*.py` 的 shebang 由 `python` 改为 `python3`；其中 7 个原本为 CRLF 行尾，在 Linux / macOS 上会报 `env: 'python\r': No such file or directory`，已改为 LF。
- 补齐 5 个文件的末尾换行。
- 门面字段脱敏：`SKILL.md` 的 `description` 中一处内部服务代号改为泛化表述（触发词语义不变）。
- 内嵌副本同步：3 个专家包内的同名技能副本与源保持字节一致。

## 1.12.14 及更早

此前版本未保留变更记录。本包自 1.12.15 起开始维护 Changelog。
