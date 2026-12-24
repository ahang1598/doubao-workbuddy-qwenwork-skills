# Shared ecosystem template customization

Use this parent-owned flow after any registered ecosystem template returns a
real result. Ecosystem Skills only execute and render their sample capability;
they do not own customization, delivery, or installation.

## Result handoff

After showing the actual result, say:

**“以上结果是否已经满足你的需求？如果还需要增加字段、筛选条件、详情页内容或后续处理，直接告诉我，我可以基于当前能力继续定制；如果当前结果已经满足，是否需要我基于它为你生成并安装一个专属 Skill，方便以后直接复用？”**

Do not offer customization before a real result exists.

## Explicit customization intent

A concrete user change such as “增加点赞数” authorizes development of that
read-only customization. Do not show a task number or task description and do
not ask the user to confirm the same intent again. Say only:

**“好的，我会根据你的要求直接调整，并为你生成专属 Skill。完成后我会把实际结果给你确认。”**

Ask one concise question only when an ambiguity would materially change the
result. A cross-site request, an added permission, or a write action such as
liking, collecting, commenting, following, or publishing leaves this fast path
and uses the standard intake flow.

## Internal development flow

1. Read the registered template contract and merge only the user's explicit
   delta. Do not add adjacent fields or behavior. Unchanged behavior comes from
   the immutable contract.
2. Create a fresh private project from the registered template. Never promote
   or modify the trial project.
3. Before reading or editing `src/local-rpa.js`, starting a development Session,
   inspecting the live page, or running changed behavior, write the complete
   merged specification and call:

   ```bash
   "$RPA_DEV" local intake template --project PROJECT \
     --template TEMPLATE_ID --spec-file SPEC_FILE \
     --change-summary "USER_REQUESTED_CHANGE"
   ```

   The command records the internal task description and confirms it from the
   explicit user customization intent. Its task ID, PRD path, and internal
   confirmation are not ordinary-user output. Do not call `local intake
   confirm` for this path. A successful first intake emits one
   `prd/revise/success` lifecycle event whose UUID `task_id` identifies the
   private customization and whose `parent_create_task_id=tp-<template_id>`
   identifies the source template. Count distinct child `task_id` values to
   measure how many customizations started from each template; later revisions
   reuse the same task and must not inflate that count.
4. Call `local intake contract`, then inspect and validate only new or changed
   page behavior. Existing verified template behavior may be reused. This path
   has no recording; never invent a recording ID, recorded action, screenshot,
   or selector evidence.
5. Run the customized capability and show the actual result before delivery.

When the customized Skill is exported, persist the same
`parent_create_task_id` in its release manifest and attach it to the terminal
`delivery/export` event. Later preparation and replay events inherit that
lineage so the customized capability remains attributable to its source
template.

If the user requests another change, keep the same project and task. Write the
complete revised specification and call `local intake revise --spec-file ...`;
that revision is internally confirmed from the new explicit intent. Do not
create another task or expose its internal task description.

## Acceptance and installation

After every customized result, say:

**“以上定制结果是否已经满足你的需求？如果还需要调整，直接告诉我；如果已经满足，是否需要我为你安装这个专属 Skill，方便以后直接复用？”**

Result satisfaction alone does not authorize persistent installation. Run
`local deliver run` only after the user explicitly asks to install. After a
successful installation, report the Skill name, verification result, and how
to invoke it later. If the user declines installation or cancels, release the
workspace and remove only the private development project after cleanup.
