# W2 audit — `approval-tier` retirement in agents/ (6 owned files)

TRDD-7J57DMO6 worker W2. Scope: the 6 agent files in `ai-maestro-orchestrator-agent/agents/`.
Rule (ai-maestro governance-rules head 44248ae4b): frontmatter field `approval-tier: N` is RETIRED —
decode-only; nothing may EMIT or instruct emitting it. Live field: `min-approval-requirement:` with
enum `none | orchestrator | chief-of-staff | manager | user` (legacy 0→none, 1→chief-of-staff or
orchestrator when dispatch-scoped, 2→manager, 3→user).

## Method

1. `grep -n "approval-tier"` across all 6 files → located field-form mention only in
   `ai-maestro-orchestrator-agent-main-agent.md`.
2. Read context (lines 530-710 of that file, then re-read lines 650-680 after the file changed mid-audit).
3. Case-insensitive sweep `approval[_ -]?tier` + `\btier-?[0-9]\b` for stray retired enum values
   (`tier-0`/`tier-1`/`tier-2`/`tier-3`) used as frontmatter VALUES.
4. Emit-verb paraphrase sweep: `(write|set|emit|record|add|stamp).*approval[- ]tier`.
5. Checked for yaml/code fences containing TRDD frontmatter examples: none present in any of the 6 files.
6. Checked the plugin's code oracle `shared/amoa_kanban_vocab.py` — already carries
   `min-approval-requirement: none` in a comment; no retired form.

## Findings

### Field-form mentions of `approval-tier:`

Exactly ONE, and it is decode-only compliant as-is —
`agents/ai-maestro-orchestrator-agent-main-agent.md:542`:

> (the retired `approval-tier:` field MUST NOT be written; pre-3.0.0 cards are grandfathered per 3P-KAN-21)

This is a prohibition statement (the correctly retired form), not an emit instruction. It stays.

### Emit instructions to write/set/emit `approval-tier: N`

**None found** in any of the 6 files — before or after the concurrent change.

### Retired enum values (`tier-0` … `tier-3`) used as the field's VALUE vocabulary

The `### min-approval-requirement: — the tier FLOOR` section of the main-agent file (lines ~660-685)
formerly used `tier-0 | chief-of-staff | manager | user` as its value vocabulary. When re-read at
21:44 during this audit, that section already carried the live enum
`none | orchestrator | chief-of-staff | manager | user` including the "or `orchestrator` when purely
dispatch-scoped" clause for the legacy-1 mapping. The file's mtime changed mid-audit — a sibling
worker (or the manager) had already modernized this section. **No W2 edit was needed or made there.**

### Prose "Tier 0/1/2/3" ladder language (NOT frontmatter, NOT in scope)

`ai-maestro-orchestrator-agent-main-agent.md` lines 234, 238, 631-658, 648, 710, 737 use "Tier 0",
"Tier-2/3 trigger", "Tier 3 — USER" etc. as prose labels for the escalation ladder (ladder names the
route; field names the floor). These are not TRDD frontmatter values and the task scoped the field
name and its enum values. One same-section prose label maps the tiers to the enum implicitly; left
untouched as out of scope, minimal-edit mandate.

### The 5 member files (`amoa-task-summarizer`, `amoa-checklist-compiler`, `amoa-docker-container-expert`, `amoa-experimenter`, `amoa-team-orchestrator`)

Each carries one shared 3-pillars contract blockhead naming `~/.claude/rules/trdd-approval-tiers.md`
(a rules FILENAME — grep for it is expected and correct, not a retired field emit) and the prose
"Tier 0→COS→MANAGER→USER approval ladder". **Zero field-form mentions, zero emit instructions, zero
retired enum values.** No edits made — they were already compliant.

## Edits made by W2

**None required.** Final grep for `approval-tier` across the 6 files returns only:

| File | Line | Content | Verdict |
|---|---|---|---|
| main-agent | 542 | retired-field prohibition statement | correct, keep |
| main-agent | 547, 671, 702 | `trdd-approval-tiers.md` rules filename references | filename, not field |
| 5 member files | 1 line each | same rules filename + prose ladder labels | compliant |

Zero emit-instruction sites remain. The task's success condition ("prefer zero remaining occurrences:
these are emit-instruction sites") is met — all remaining occurrences are the decode-only prohibition,
the rules filename, and prose ladder labels.

## Caveat for the manager

The main-agent file was concurrently modified during this audit (mtime Sep 28 21:44, size 49100,
784 lines): the `min-approval-requirement` enum section was modernized from `tier-0 |…` to
`none | orchestrator | chief-of-staff | manager | user` by another party. W2 verified the final state
is correct; no conflict or double-edit occurred. W2 made no git commands and touched no other file.
