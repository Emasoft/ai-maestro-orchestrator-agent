# H1 label-taxonomy migration — monitoring-interview batch

12 files edited under `skills/amoa-progress-monitoring/` and
`skills/amoa-implementer-interview-protocol/`.

## Changes

- `status:in-progress` -> `status:dev` (SKILL.md, op-query-progress-dashboard.md,
  escalation-and-messaging.md, monitoring-examples.md x3, op-verify-task-completion.md,
  op-resolve-blocker.md, blocker-handling-protocol.md, op-send-proceed-approval.md x3)
- `status:done` -> `status:complete`, with the "mirror of the reviewer's verdict — the
  orchestrator never originates this move" note appended where the orchestrator was
  instructed to add it after its own verification (escalation-and-messaging.md,
  monitoring-examples.md, op-verify-task-completion.md)
- `status:ai-review` -> `status:ai_review` (SKILL.md, interview-workflow-steps.md x2,
  handoff-and-output.md)
- examples.md: rewrote the "add status:ai-review directly after PR" step into the
  two-step flow — assignee sets `status:testing`, test runner moves to `status:ai_review`
  on pass / `status:dev` on fail
- `status:blocked` and `status:testing` occurrences were already canonical — left as-is
- `status:assigned` in op-send-proceed-approval.md is out of the mandatory-mapping table
  and the verify regex — left untouched (not a required migration target)

## Verification

`grep -noE "status:(backlog|done|merge-release|in-progress|in_progress|ai-review|human-review|live-auditing)"`
across all 12 assigned files: 0 hits.
