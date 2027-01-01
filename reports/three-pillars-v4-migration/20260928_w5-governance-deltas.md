# W5 governance deltas — TRDD-7J57DMO6 fleet upgrade

Date: 2026-09-28. Sources read: `~/ai-maestro/rules/aimaestro/aimaestro-trdd-approval.md`, `aimaestro-kanban-multiagent.md`, `aimaestro-manager-approval-defaults.md` (governance-rules head 44248ae4b).

## Coordinator scope change (mid-task)

The coordinator instructed W5 NOT to edit `agents/ai-maestro-orchestrator-agent-main-agent.md` (single-writer risk with W2). That message arrived AFTER W5 had already applied 9 edits to that file. W5 did not revert or touch the file further. All agent-file changes are listed in full below for W2/verification.

## File 1: agents/ai-maestro-orchestrator-agent-main-agent.md — EDITED BEFORE SCOPE CHANGE (9 edits)

1. Line ~537: approval ladder `none → CHIEF-OF-STAFF → MANAGER → USER` → `none → orchestrator (dispatch-scoped) → CHIEF-OF-STAFF → MANAGER → USER` (5-level ladder per the mandate rule).
2. Lines ~572-577: `failed is retryable and stays on the board; it is not archived` → `failed stays OPEN and retryable in design/tasks/; moves to design/archived/ only on an express MANAGER/CHIEF-OF-STAFF decision, a separate DEFINITIVE act, never retried (owner rulings 2026-09-24 R1–R4; aimaestro-trdd-approval.md Part B2)`.
3. Lines ~599-600: transition-authority table gained the row `failed (tasks/)→archived/` MANAGER/CHIEF-OF-STAFF (explicit decision — DEFINITIVE, never retried; owner rulings 2026-09-24 R1–R4).
4. Line ~656-658: `min-approval-requirement:` enum `tier-0 | chief-of-staff | manager | user` → `none | orchestrator | chief-of-staff | manager | user` (canonical titles; §D3 floor).
5. Line ~675: objective-floor table `affects other team members ⇒ chief-of-staff; else tier-0` → `⇒ chief-of-staff (or orchestrator when purely dispatch-scoped); else none`.
6. Lines ~672-681: mandate-vs-proposal rewritten from "floor tier-0 in your slice" to the authority test: mandate whenever your authority >= the floor (floor `none` in-slice, plus the dispatch subset of tier 1); proposal only when the floor exceeds your authority.
7. Line ~618: two-folders table header `` `status:` `` → `` `column:` `` (v2 field name; `status:` carries a different aspect).
8. Line ~623: `sets status: planned` → `sets column: planned`.
9. Lines ~697-714: baseline rulesets rewritten: old "ratified PAIR, no-bypass deletion/non_fast_forward/required_linear_history, 1-approval PR" → the ratified TRIO with `baseline-history-protect` rules `deletion` ONLY (`non_fast_forward` + `required_linear_history` REMOVED by USER Tier-3 rulings 2026-08-27 / 2026-08-08, never re-added), `baseline-pr-and-checks` with `required_approving_review_count: 0`, plus `baseline-tag-protect`; canonical shapes pointed at `rules/aimaestro/aimaestro-manager-approval-defaults.md` §F.

## File 2: skills/amoa-module-management/references/op-sync-module-github-issue.md — 1 edit

- Line 307: `status:failed` label meaning "Failed and retryable — stays open, never archived" → "Failed — stays OPEN and retryable in `design/tasks/`; archived only by an express MANAGER/CHIEF-OF-STAFF decision, a separate DEFINITIVE act (never retried after) — owner rulings 2026-09-24 R1–R4". (Old text "never archived" directly contradicted R1/R3: archiving IS possible, as a separate definitive act.)

## Files 3-5: skills/amoa-progress-monitoring/SKILL.md, skills/amoa-implementer-interview-protocol/SKILL.md, skills/amoa-task-distribution/SKILL.md — NO CHANGES NEEDED

Keyword sweep (failed|archiv|tier|baseline|non_fast|linear|frozen|review_count|approval) found only innocuous hits (frontmatter trigger text, TOC comments). These three skills carry no embedded governance facts; their lifecycle-authority pointers (`amoa-prrd-trdd-kanban`, Part B2) route to the rule, not duplicate it.

## Not done (duplication policy)

No long overlay-rule prose was re-embedded anywhere; deltas were minimal corrections + rule-file citations. The agent file's baseline section keeps a short factual summary with a pointer to §F rather than duplicating the §F tables.
