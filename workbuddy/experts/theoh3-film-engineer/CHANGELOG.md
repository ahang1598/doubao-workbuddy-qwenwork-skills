# Changelog

## 1.5.16

- 内嵌技能 `minimaxh3-drama-tool` 同步至 1.12.21：新增
  `references/lessons-2026-12-07-post-pipeline-and-acceptance.md`
  （2026-12-05~12-07 三天全片生产实测：静帧→i2v 微动根治 PPT 感、SeedVR2 超分、
  RIFE 补帧、acceptance_gate 10 项闸门、30 维 rubric v3、装配终编码、本地 TTS 分层混音、
  资产按硬伤簇重抽、10 条新坑）。


## 1.5.15

- 补建 Changelog：此前版本未保留变更记录，本包自 1.5.15 起开始维护。

## 1.5.14

- 专家正文知识一致性修复：消除「已卸载服务被写成当前可用组件」的时态冲突（15 处），
  涉及总控、语音管线、总制片三个角色的职责描述与派工说明。
- 脚本文档层修复：内嵌技能 11 个脚本的解释器声明由 `python` 改为 `python3`，
  其中 7 个原为 CRLF 行尾，在 Linux / macOS 上无法直接执行，已改为 LF。
- 门面字段脱敏：内嵌技能 `SKILL.md` 的 `description` 中一处内部服务代号改为泛化表述。
- 内嵌副本同步：3 个技能副本与源保持字节一致。
