# Batch: distribution-interview-misc — agent-messaging → amp-send/amp-inbox rewrite

20 files edited. All `agent-messaging` skill references replaced with `amp-send` /
`amp-inbox` / `amp-read` CLI naming, per D7-1 spec. JSON message-content templates
kept as-is (documented as filled-by-amp-send).

Files touched:
- skills/amoa-task-distribution/SKILL.md
- skills/amoa-task-distribution/references/blocked-task-handling.md
- skills/amoa-task-distribution/references/examples.md
- skills/amoa-task-distribution/references/op-restore-task-from-blocked.md
- skills/amoa-task-distribution/references/op-assign-task.md
- skills/amoa-task-distribution/references/op-reassign-task.md
- skills/amoa-task-distribution/references/distribution-workflow-checklist.md
- skills/amoa-task-distribution/references/op-move-task-to-blocked.md
- skills/amoa-implementer-interview-protocol/SKILL.md
- skills/amoa-implementer-interview-protocol/references/examples.md
- skills/amoa-implementer-interview-protocol/references/op-send-pretask-interview.md
- skills/amoa-implementer-interview-protocol/references/escalation-messages.md
- skills/amoa-implementer-interview-protocol/references/interview-workflow-steps.md
- skills/amoa-implementer-interview-protocol/references/op-send-proceed-approval.md
- skills/amoa-implementer-interview-protocol/references/op-escalate-design-concern.md
- skills/amoa-module-management/references/op-reassign-module-agent.md
- skills/amoa-module-management/references/op-modify-module-specs.md
- skills/amoa-module-sync/references/troubleshooting.md
- skills/amoa-label-taxonomy/references/op-lifecycle-completion-labels.md
- skills/amoa-label-taxonomy/references/op-lifecycle-assignment-labels.md
- skills/amoa-developer-communication/references/inter-agent-protocols.md

Verification: `grep -rn "agent-messaging"` over the 20 files above → 0 hits (exit=1).
