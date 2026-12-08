# Workflow execution checks

Apply only the checks relevant to the workflow being created or executed.

- Validate a DAG with unique IDs, existing dependencies and no cycles; every
  required output reaches a terminal success or explicit failure/review path.
- Parallel steps write separate targets unless the merge is demonstrably atomic.
  The merge retains missing inputs, duplicate/conflicting keys, unit mismatches
  and permission errors. Inspect key conflicts before dropping missing numbers.
  Exact duplicate removal preserves counts and provenance.
- An exception handler must be runnable when its source step failed. Use the
  engine's supported failure route; do not make it depend on successful completion
  of the failed calculation.
- For release/deployment workflows, deploy only if tests passed, approval is
  explicitly approved for the same build fingerprint, and production execution
  is authorized. Creation, testing, approval and deployment receipt are distinct.
- Record run ID, input/build version, step attempts and observed outcome using
  the engine's supported state facilities. A timeout after a request may mean the
  request succeeded. Use `unknown`/reconciliation until external status is known;
  retry only after confirmed non-execution or with verified idempotency support.
- New inputs invalidate stale approval. Preserve old outcomes; new evidence may
  produce a new decision rather than permanently locking a failed run.
- Compare exported template and instantiated workflow as parsed objects, allowing
  intended substitutions. Whitespace and quotation differences are not drift.
- Check relevant cases: normal execution, conflicting key with a missing value,
  parallel exceptions, rejected/stale approval, absent authorization, receipt
  loss and a rerun after corrected evidence. State expected versus observed
  outcomes separately; a written scenario is not a passed runtime test.
