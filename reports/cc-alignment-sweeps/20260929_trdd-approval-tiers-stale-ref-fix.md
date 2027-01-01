# Stale rule reference fix — trdd-approval-tiers.md → governance-trdd-kanban.md

Date: 2026-09-29
Scope: `~/Code/EMASOFT-ORCHESTRATOR-AGENT/ai-maestro-orchestrator-agent/agents/`

## What was done

Replaced the retired rule filename `~/.claude/rules/trdd-approval-tiers.md`
with the live rule `~/.claude/rules/governance-trdd-kanban.md` in 8
occurrences across 6 shipped agent files. Only the exact filename string was
replaced; surrounding wording, `.bak-` variants, and all other text untouched.
No commit made (per instruction).

## Files and hits

| File | Hits | Lines touched |
|---|---|---|
| `ai-maestro-orchestrator-agent-main-agent.md` | 3 | 547, 671, 702 |
| `amoa-task-summarizer.md` | 1 | 21 |
| `amoa-team-orchestrator.md` | 1 | 23 |
| `amoa-experimenter.md` | 1 | 15 |
| `amoa-checklist-compiler.md` | 1 | 15 |
| `amoa-docker-container-expert.md` | 1 | 15 |

Total: 8 replacements in 6 files.

## Verification (grep results from this session)

1. `grep -rn "trdd-approval-tiers\.md" .../agents/` → **exit 1, zero hits**
   (PASS — the `.bak` copy lives in `~/.claude/rules/`, outside the agents dir, untouched)
2. `grep -rn "governance-trdd-kanban\.md" .../agents/ | wc -l` → **8** (PASS, matches expected total)

## Notes

- Context check: line 547 of the main agent reads "...(base) and the
  `aimaestro-trdd-approval.md` overlay where installed." — with the new name
  this still reads correctly (governance-trdd-kanban.md is the base rule; the
  overlay reference was left as-is per task instruction).
- Line 702 lists seeded rule filenames in a group with `trdd-design-tasks.md`,
  `prrd-design-rules.md`, `universal-kanban.md` — the swapped name is
  consistent with that group (governance-trdd-kanban.md exists in
  `~/.claude/rules/` alongside them).
