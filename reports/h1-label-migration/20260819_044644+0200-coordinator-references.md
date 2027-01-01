# H1 label migration — batch: coordinator-references

7 files migrated. All `status:*` legacy label strings replaced with SSOT canonical
spellings (`shared/amoa_kanban_vocab.py::STATUS_LABEL_COLORS`).

## Files changed

1. `references/github-assignment-workflow.md` — 3x `status:in-progress` → `status:dev`
   (remove/add-label line, label table row, multi-label add block).
2. `references/op-escalate-to-user.md` — 1x `status:in-progress` → `status:dev`
   (unblock-task step).
3. `references/op-review-completion-report.md` — Step 5 verification decision was
   jumping straight `status:in-progress → status:done`, skipping ai_review. Rewrote to
   `status:ai_review → status:complete` with the Part B2 clarifying comment
   ("mirror of the reviewer's ai_review -> complete verdict — the orchestrator never
   originates this move"), since this op IS the reviewer's own PR/CI/criteria check.
4. `references/op-send-task-delegation.md` — 2x `status:in-progress` → `status:dev`
   (dispatch->dev assignment label + success-criteria checklist).
5. `references/task-instruction-format-part1-core-template.md` — `status:in-progress` →
   `status:dev`; `status:ai-review` (in trailing comment) → `status:ai_review`. The
   dev->testing step was already correct (pre-fixed).
6. `references/task-instruction-format-part1-template.md` — same two fixes as #5.
7. `scripts/generate_agent_skill.py` — the emitted skill template jumped straight from
   ACK (`status:in-progress`) to `status:ai-review` after PR creation, skipping
   `status:testing` entirely. Rewrote to the two-step flow per spec: ACK ->
   `status:dev`, then after PR the assignee adds `status:testing` (own dev->testing
   move), with a comment noting the test runner moves testing->ai_review on pass /
   testing->dev on fail.

## Out of scope (left untouched)

- `github-assignment-workflow.md` §7.3 "Project Board Columns" table
  (Backlog/Ready/In Progress/In Review/Done) — a generic 5-row illustrative table, not
  the 8-column full-vocabulary enumeration the spec's Part B2 targets. Left as human
  display names.
- `status:ready`, `status:pending`, `status:review`, `status:blocked` label mentions in
  `github-assignment-workflow.md` — not in the spec's mandatory-replacement table
  (pre-2026-06-20 5-status vocab remnants outside H1's scope).

## Verification

`grep -nE "status:(backlog|done|merge-release|in-progress|in_progress|ai-review|human-review|live-auditing)"`
across all 7 assigned files → 0 hits (exit 1).
