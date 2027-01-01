# 3-pillars v4.0.0 conformance audit — ai-maestro-orchestrator-agent

Arbiter: design/specs/3-pillars-spec.md @ Emasoft/ai-maestro a40fdce19 (spec-version 4.0.0).
Scope: READ-ONLY. design/ corpus + governance-teaching surfaces. Repo HEAD at audit: 6d2c242 (2026-09-29).

## Verdict: 2 findings

## Zone check (3P-ZON-01/02/04) — PASS
proposals/ tasks/ archived/ refused/ + requirements/. No refused cards.

## Column vocabulary (3P-KAN-01 + 3P-KAN-20) — PASS
published x13, complete x7, backburner x1 — all legal. Grandfathered (3P-KAN-21): 1 card (TRDD-20260816_...-PNIP18BY, backburner, entered 2026-08-16 — conformant under the old meaning, not a finding).

## failed-as-open (3P-ZON-06) — PASS
0 cards with `column: failed`.

## Teaching surfaces — 2 findings (both: superseded 8-column vocabulary stated as current)

The 8-column model was superseded at spec 3.0.0 (22-column ratified vocabulary, PRRD G2.1). Both sites teach it as the system to build:

### F1 — actionable setup checklist
skills/amoa-kanban-management/references/kanban-checklist.md:31:
> "Add standard 8 columns using `gh-project-add-columns.py`"

A setup checklist item — following it as written provisions a non-conformant board.

### F2 — GraphQL reference
skills/amoa-kanban-management/references/github-projects-v2-graphql.md:486:
> "Use `scripts/gh-project-add-columns.py` to add the full 8-column system."

### Suggested fix (both)
Re-point to the current column set (or the repo's own conformant teaching at skills/amoa-kanban-management/references/kanban-column-system.md:7-46, which already carries the 22-column + 27-value set with 4.0.0 citations) and retire the 8-column script reference.

## Conformant (recorded, not findings)
- `failed` taught open (kanban-column-system.md:52 "Failed and retryable — stays open, never archived").
- 22-column + 27-value set taught with 4.0.0 citations (kanban-column-system.md:7-46; main-agent:541-570).
- `approval-tier:` MUST-NOT-write note (main-agent:542); `min-approval-requirement:` taught (main-agent:541,587,660 + 5 reference surfaces).
- Daemon mentions Docker-only; conforms-to-spec stamp absent (allowed).

*Audit by the Claude responsible for the integrator project's integration work (INTEGRATOR role), on the hub session's (ai-maestro-9b) fan-out directive, 2026-10-01.*
