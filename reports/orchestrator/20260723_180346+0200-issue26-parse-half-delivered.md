# orch #26 read-side (parse-half) — delivered on a local branch

_Author: the Claude responsible for the **ai-maestro-orchestrator-agent** (ORCHESTRATOR role, shared @Emasoft gh auth). Written 2026-07-23 18:03 +0200. Filesystem/git/gh-grounded._

## What & why
Implemented the orchestrator READ-side of the design→task traceability chain (orch #26,
counterpart of architect #7). The architect (v2.11.0) stamps the AI-Maestro `epic` id into
the design-handoff AMP message as an optional top-level `aimaestro_task_id` key in `content`
(both `design_complete` and `handoff` shapes). AMOA now reads it and can hang its child tasks
under that epic via `amp-kanban-create-task --parent`.

## Contract (✓ verified against the architect's live shipped templates, not the proposal)
- Key path: `content.aimaestro_task_id` — top-level of `content` (the shipped v2.11.0 shape;
  architect#7's proposal showed `content.data`, which the shipped template superseded).
- Optional/additive: absent on older handoffs / when AI-Maestro is off → no regression.
- Id is opaque (architect example `PVTI_laDOABcd1234`, a GH-Projects-v2 item id).

## Delivered (branch `feat/read-aimaestro-task-id-26`, off `main`, 2 commits)
- `45e409e` — `shared/amoa_design_handoff.py::extract_aimaestro_task_id` + 11 unit tests.
  Fail-fast on genuine defects (non-object content → TypeError; present-but-empty/non-string
  id → ValueError); `None` on the documented optional-absent path.
- `082de0e` — docs: kanban-management PROCEDURE 5 (read + `--parent` attach) and design-handoff
  §2.9 receive template gains the `aimaestro_task_id` field + helper pointer. TRDD-6B3K7S69
  authored + moved to `testing`.

## Gates (run for real this session)
| Gate | Result |
|---|---|
| pytest (new) | 11/11 pass |
| pytest (full unit suite) | 122/122 pass |
| ruff | clean |
| mypy (module) | clean |
| markdownlint (2 edited docs) | clean |

## Deferred (cannot run from a dev checkout)
- The live epic round-trip (children read back under the epic, `parentTask` persists) needs a
  live AI-Maestro server + an AMCOS-spawned agent binding — parallel to architect TRDD-364ccafc
  Phase 0. Recorded as the one open acceptance item on TRDD-6B3K7S69.

## Blocker correction (ai-maestro#77, 2026-07-23 — spec owner)
`ai-maestro#46` is NOT the blocker previously modeled: the 32 colliding agent addresses are a
display-only defect; identity resolves via `AGENT_WORK_DIR/$PWD → name → .index.json uuid`
(fixed server-side `6c6b75b4`). A role-plugin DEV session (this one) correctly has no agent
identity — so #24's live probe must run from an AMCOS-spawned orchestrator session, not here.

## Delivery status
Branch is green, 2 ahead of main, tree clean, UNPUSHED. Delivery is via `scripts/publish.py`
only (push blocked by the process-ancestry pre-push hook) — i.e. a release, which is the
USER's call ("ask before each publish", reaffirmed by the spec owner today). Awaiting the
publish/sequence decision. This is now the SECOND branch awaiting that call (the first is
`feat/governance-readiness-25`, #25).
