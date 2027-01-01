# 3-Pillars v4.0.0 Conformance Audit — ai-maestro-orchestrator-agent

Date: 2026-10-01. Read-only conformance audit of the kanban column vocabulary against the ratified 22-column vocabulary plus 5 bracket values (legal set 27, 3P-KAN-20) and owner rulings 2026-09-24. Repo: Emasoft/ai-maestro-orchestrator-agent.

## 1. TRDD `column:` values in design/ (grep ^column:, all subdirs)

| value | files | verdict |
|---|---|---|
| published | 13 (all under design/archived/) | canonical |
| complete | 7 (all under design/archived/) | canonical |
| backburner | 1 (design/tasks/TRDD-20260816_163031+0200-PNIP18BY-live-roundtrip-child-tasks-under-epic.md) | canonical |

- 21 cards carry a `column:` field. No value outside the 27-value legal set. No hyphenated spellings in any frontmatter. design/proposals/ is empty; design/refused/ holds only .gitkeep.

## 2. refused as folder

INFORMATIONAL — reclassified per hub correction, NOT a repo defect: design/refused/ exists (only .gitkeep); scripts/amoa_init_design_folders.py:8,215,377 creates and prints it; shared/amoa_trdd_link.py:47 maps column refused to folder refused. The spec text at a40fdce19 still defines refused/ as a folder (3P-ZON-01/-04); the refused-is-a-column ruling lives in the DEP overlay, not the spec. Spec-vs-overlay divergence, already routed to the ai-maestro side. Note the shipped vocab module shared/amoa_kanban_vocab.py:64-71 already carries refused as a legal BRACKET `column:` value, consistent with the overlay reading.

## 3. Failed-as-closed assumptions

Conformant positives (ruling b — failed stays open; archival only by separate reserved act):
- skills/amoa-kanban-management/references/kanban-column-system.md:41 — "Failed and retryable — stays open, never archived"
- skills/amoa-label-taxonomy/references/label-categories-detailed.md:90 — same wording
- skills/amoa-messaging-templates/references/cross-plugin-protocol.md:75 — same
- docs/FULL_PROJECT_WORKFLOW.md:119 — same, "MANAGER/USER gate"
- skills/amoa-module-management/references/op-sync-module-github-issue.md:309 — failed "stays OPEN and retryable in design/tasks/; archived only by an express MANAGER/CHIEF-OF-STAFF decision, a separate DEFINITIVE act (never retried after) — owner rulings 2026-09-24 R1–R4" — exact ruling (b)
- agents/ai-maestro-orchestrator-agent-main-agent.md:598-600 — `failed (tasks/)→archived/` MANAGER/CHIEF-OF-STAFF (explicit decision — DEFINITIVE, never retried; owner rulings 2026-09-24 R1–R4) — conformant
- scripts/amoa_kanban_manager.py:1217-1221 (update-status) — close_issue_safely fires ONLY on column == complete; a failed update never closes the issue
- scripts/amoa_kanban_manager.py:747-775 write-through — archival only on a zone crossing; failed maps to DEFAULT_ZONE tasks (shared/amoa_trdd_link.py:45-54, failed absent from _ZONE_BY_COLUMN), so a failed card is never git-mv-ed to archived nor marked archived
- shared/amoa_kanban_vocab.py:32-57 — failed is in KANBAN_COLUMNS (board exception column) and in no terminal/archival set

F-1 (MINOR) — skills/amoa-remote-agent-coordinator/references/task-instruction-format-part3-errors-integration.md:31 — error-state machine prose "ACTIVE → failed → CLOSED (task closed)". This is the delegated-task state machine, not TRDD columns, but it is the only failed→closed teaching in the repo and contradicts the six failed-stays-open surfaces above; a reader can conflate the two. Recommend rewording to failed → re-dispatchable, closed only by an explicit manager decision.

Grep sweep over scripts/, skills/, agents/, commands/, docs/ for failed × archive/terminal/closed found no other auto-close or archive-on-failed logic.

## 4. Governance-teaching surfaces vs the ratified 22-column list

Verbatim-conformant tables (all 22, snake_case codes correct, no invented entries):
- skills/amoa-kanban-management/references/kanban-column-system.md:6-47 — 19 lifecycle + 3 exception + the 5 bracket note, legal set 27 — fully conformant
- docs/FULL_PROJECT_WORKFLOW.md:97-119 (canonical table)
- docs/AGENT_OPERATIONS.md:418-445 (table + 27-value legal-set note)
- docs/TEAM_REGISTRY_SPECIFICATION.md:410-433
- skills/amoa-remote-agent-coordinator/templates/github/KANBAN_SYNC_PROTOCOL.md:55-79 (table) and ASCII transition diagram
- skills/amoa-remote-agent-coordinator/templates/github-projects-guide.md:32-59
- skills/amoa-remote-agent-coordinator/templates/github/PROJECT_SETUP.md:30-52 + line 65 (all 22 display names in the single-select options string)
- skills/amoa-remote-agent-coordinator/templates/toolchain/BASE_TOOLCHAIN.md:74-99 (22 labels)
- skills/amoa-module-management/references/op-sync-module-github-issue.md:287-310 (22 labels)
- skills/amoa-label-taxonomy/references/label-categories-detailed.md:63-107 (22 labels + workflow diagram)
- shared/amoa_kanban_vocab.py:32-75 — KANBAN_COLUMNS (22, lifecycle order), BRACKET_COLUMNS (5), LEGAL_COLUMNS (27): exact match; this is the enforced SSOT

Findings:

F-2 (MAJOR) — skills/amoa-remote-agent-coordinator/templates/github/KANBAN_SYNC_PROTOCOL-part2-transitions-and-commands.md:15-38 — stale pre-3.0.0 flow: mermaid graph Backburner→Dev and Publish→Complete (publish placed BEFORE complete — inverted vs ratified complete→publish); transition commands teach a direct Backburner → Dev gh edit that no ratified authority row allows; approval/design/todo/verify_assumptions/plan/dispatch are absent. The conformant parent KANBAN_SYNC_PROTOCOL.md:122-128 links this part file as the source of concrete label pairs, so the part contradicts its own parent.

F-3 (MAJOR) — skills/amoa-remote-agent-coordinator/templates/github/KANBAN_SYNC_PROTOCOL-part1-synchronization-rules.md:14-21 — Rule 1 "Update Status When Starting Work" teaches backburner → dev plus a straight board move to Dev. Ratified path is dispatch → dev by the assignee; backburner → dev is not a legal row.

F-4 (MAJOR) — skills/amoa-remote-agent-coordinator/templates/github/AGENT_SYNC_CHECKLIST-part1-github-issues.md:65-73 — checklist teaches status:backburner before starting and status:dev when work starts — the same illegal transition, taught to every spawned agent.

F-5 (MAJOR) — skills/amoa-label-taxonomy/SKILL.md:42 — "Kanban: backlog→todo→in-progress→ai-review→human-review→merge-release→done (+blocked)" — the wholesale pre-3.0.0 pipeline, contradicting the same skill own label-categories-detailed.md (ratified 22). merge-release and done are legacy values (LEGACY_STATUS_MIGRATION maps merge-release→publish, done→complete — shared/amoa_kanban_vocab.py:106-120).

F-6 (MAJOR) — docs/FULL_PROJECT_WORKFLOW.md:530-533 and 563-572 (Steps 21-23) — AMIA flip taught as ai-review → merge-release → done and human-review → merge-release → done; merge-release/done are not ratified board columns (they migrated to publish/complete). Internally inconsistent with the ratified canonical table at lines 97-119 of the same document — stale residue.

F-7 (MAJOR) — invented status label `status:ready` (in neither the 22, the 5 bracket values, nor LEGACY_STATUS_MIGRATION; resolve_column raises ValueError on it):
- skills/amoa-task-distribution/SKILL.md:33
- skills/amoa-task-distribution/references/op-query-ready-tasks.md:18,24,34,41,52
- skills/amoa-task-distribution/references/distribution-workflow-checklist.md:11,20,30,40
- skills/amoa-task-distribution/references/examples.md:13,43
- skills/amoa-task-distribution/references/op-sort-tasks-by-priority.md:52
- skills/amoa-task-distribution/references/dependency-management.md:20-21
- skills/amoa-progress-monitoring/references/op-handle-blocker-report.md:189
- skills/amoa-remote-agent-coordinator/references/github-assignment-workflow.md:119
Ratified equivalents: status:todo (ready to be verified/assigned) or status:dispatch.

F-8 (MINOR) — invented status label `status:confirmed` — skills/amoa-developer-communication/references/op-respond-bug-report.md:152 ("Update to status:confirmed or status:blocked"). No such label in the vocabulary.

F-9 (MINOR) — invented example transition — skills/amoa-label-taxonomy/references/examples.md:39 — status:dev → status:complete directly, skipping testing/ai_review; contradicts the ratified routing taught in the same skill.

F-10 (MINOR) — legacy prose heading "Move to backlog" — skills/amoa-label-taxonomy/references/op-lifecycle-triage-labels.md:98-101 — the label applied is the canonical status:backburner; only the heading uses the legacy word (backlog maps to backburner in LEGACY_STATUS_MIGRATION). Cosmetic.

Hyphenated spellings appear only inside the stale flows F-5/F-6 (as alleged board column names — not sanctioned prose-only usage). No snake_case field value is written hyphenated anywhere (frontmatter and shipped tables clean).

## 5. Severity summary

| severity | findings |
|---|---|
| CRITICAL | none |
| MAJOR | F-2 F-3 F-4 F-5 F-6 F-7 — six stale or invented teaching surfaces in skills/templates/docs |
| MINOR | F-1 F-8 F-9 F-10 |
| INFORMATIONAL | refused-as-folder — spec-vs-overlay divergence, routed upstream |

Positives: every canonical column table (11 surfaces) matches the ratified 22 verbatim; the legal-27 note (22 board + 5 bracket) is correctly taught in kanban-column-system.md, FULL_PROJECT_WORKFLOW.md and AGENT_OPERATIONS.md; ruling (b) failed-stays-open is correctly reflected in six surfaces and in all script logic; the enforced code path (shared/amoa_kanban_vocab.py, scripts/amoa_kanban_manager.py, shared/amoa_trdd_link.py) is fully conformant; no TRDD frontmatter carries an out-of-set or hyphenated column value.
