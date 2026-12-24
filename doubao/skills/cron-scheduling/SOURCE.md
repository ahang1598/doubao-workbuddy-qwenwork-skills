# Source and prepared-package audit

```json
{
  "repo": "gitgoodordietrying/clawhub-lab",
  "commit": "7aa51fda64177a6ffa70160d61c79ee97a106c35",
  "folder": "skills/cron-scheduling",
  "source_url": "https://github.com/gitgoodordietrying/clawhub-lab/tree/7aa51fda64177a6ffa70160d61c79ee97a106c35/skills/cron-scheduling",
  "retrieved": "2026-10-13",
  "artifact_type": "normalized derivative",
  "stars": 1,
  "stars_evidence": "https://api.github.com/repos/gitgoodordietrying/clawhub-lab",
  "license_url": "https://github.com/gitgoodordietrying/clawhub-lab/blob/7aa51fda64177a6ffa70160d61c79ee97a106c35/LICENSE",
  "license_sha256": "91a6ad1a057e05380615a1adec183a73c582b7caee172a5b538da1de7f4deba9",
  "changes": [
    "SKILL.md: description normalized to a single line under 200 characters; MIT field added; explicit action-specific controls inserted; uv auto environment execution replaced with preinstalled python.",
    "SKILL.md: remove scheduled reboot and destructive cleanup defaults; distinguish scheduling CRON_TZ from process TZ; add draft/next-occurrence validation, activation gates and payload-effect separation. Omit stale .trust/.scanignore."
  ],
  "omitted": [
    ".scanignore",
    ".trust"
  ],
  "dependencies": "Required: cron/crontab on Linux/macOS; systemd/systemctl on compatible Linux; at/atd conditional. On Windows use WSL/Linux host; no native Windows Task Scheduler support. No API key for local scheduling. Scheduling changes host state and can execute future commands unattended. Activation, restarts, deletions, remote rsync and mail notifications require exact separate approval. Default deliverable is draft config in workspace; verify calendar occurrences, timezone implementation, backup and rollback before activation. No automatic alert sending.",
  "audit_status": "通过（静态审计；外部依赖未实机运行）",
  "confirmation_gate": "已具备",
  "language": "English with isolated multilingual examples",
  "jurisdiction": "No jurisdiction-specific law/tax/filing requirement",
  "category": "utilities",
  "similarity": "中：与workflow-automation邻接；只处理操作系统时间触发、定时器配置和运行状态，不编排跨应用多步骤业务工作流。"
}
```
