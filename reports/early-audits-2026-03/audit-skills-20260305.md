# Skills Audit Report - 2026-03-05

## Summary

- **16 skills audited**, all have SKILL.md files
- **All 16 have `name` and `description` in frontmatter**
- **All referenced files in references/ directories exist** (no missing files)
- **No broken markdown links found**
- **No true stale content** (TODO/FIXME/TBD/PLACEHOLDER) - all occurrences are legitimate domain references (e.g., `status:todo` labels, "no TODO comments remaining" checklists)
- **1 frontmatter name mismatch** found
- **Massive TOC completeness gaps** across all 16 skills - especially `op-*.md` files
- **2 potential skill conflicts** identified

---

## 1. Frontmatter Completeness

All 16 skills have both `name` and `description` fields. **PASS**

### Name Mismatch

| Directory Name | Frontmatter Name | Issue |
|---|---|---|
| `amoa-module-management` | `amoa-module-management-commands` | Name has extra `-commands` suffix |

**Action needed:** Rename frontmatter `name` to `amoa-module-management` to match directory.

---

## 2. Description Quality Assessment

All descriptions follow the pattern "Use when X. Trigger with Y." which is good for skill triggering. However, some are too vague:

| Skill | Description | Issue |
|---|---|---|
| `amoa-orchestration-patterns` | "Use when coordinating work among multiple developers" | Too broad - overlaps with remote-agent-coordinator and task-distribution |
| `amoa-remote-agent-coordinator` | "Use when coordinating remote AI agents" | Overlaps with orchestration-patterns |
| `amoa-verification-patterns` | "Use when verifying implementations" | Too vague - doesn't distinguish from implementer-interview-protocol verification |
| `amoa-two-phase-mode` | "Use when orchestrating complex projects" | Too broad - doesn't specify what makes it distinct from orchestration-patterns |

---

## 3. Reference File Existence

**All reference files exist on disk. PASS**

No missing files detected across any skill's `references/` directory.

---

## 4. TOC Completeness (CRITICAL ISSUE)

**Every single skill with a references/ directory has missing TOC entries.** Primarily `op-*.md` operation files and split-part files are not referenced in the SKILL.md.

### Missing TOC entries per skill:

| Skill | Missing Count | Missing Files (abbreviated) |
|---|---|---|
| `amoa-agent-replacement` | 6 | All `op-*.md` files |
| `amoa-checklist-compilation-patterns` | 7 | `op-add-rule14-section.md`, all `op-compile-*.md` |
| `amoa-developer-communication` | 17 | `agent-communication-formats.md`, `inter-agent-protocols.md`, all `op-*.md`, all `*-part*.md` split files |
| `amoa-github-action-integration` | 6 | All `op-*.md` files |
| `amoa-implementer-interview-protocol` | 4 | All `op-*.md` files |
| `amoa-kanban-management` | 0 | (clean) |
| `amoa-label-taxonomy` | 8 | All `op-*.md` files |
| `amoa-messaging-templates` | 4 | All `op-*.md` files |
| `amoa-module-management` | 6 | All `op-*.md` files |
| `amoa-orchestration-commands` | 6 | All `op-*.md` files |
| `amoa-orchestration-patterns` | 23 | `op-*.md`, all `*-part*.md` split files, templates |
| `amoa-progress-monitoring` | 8 | All `op-*.md` files |
| `amoa-remote-agent-coordinator` | 52 | `op-*.md`, all `*-part*.md` split files, many reference docs |
| `amoa-task-distribution` | 8 | All `op-*.md` files |
| `amoa-two-phase-mode` | 15 | `op-*.md`, all `*-part*.md` split files |
| `amoa-verification-patterns` | 8 | All `op-*.md` files |

**Total: ~178 reference files not mentioned in their SKILL.md TOC**

**Pattern:** The `op-*.md` (operation) files and `*-partN-*.md` (split document) files are systematically excluded from TOC entries. Only `amoa-kanban-management` is fully clean.

---

## 5. Stale Content

No true stale content found. All occurrences of "TODO" in SKILL.md files are legitimate domain references:
- `status:todo` label references (kanban, label-taxonomy, messaging-templates)
- "No TODO comments remaining" in checklist items (checklist-compilation-patterns)
- "Check code quality (no TODOs)" in verification steps (implementer-interview-protocol)
- "Claude TODO list" as a task source reference (orchestration-commands)

**PASS** - No placeholder or incomplete content detected.

---

## 6. Skill Conflicts

### Potential Overlap Pair 1: Orchestration vs Remote Coordination
- `amoa-orchestration-patterns`: "coordinating work among multiple developers"
- `amoa-remote-agent-coordinator`: "coordinating remote AI agents"

These overlap on "coordination" triggers. The distinction (humans vs AI agents) should be made clearer in descriptions.

### Potential Overlap Pair 2: Orchestration Patterns vs Two-Phase Mode
- `amoa-orchestration-patterns`: "coordinating work among multiple developers"
- `amoa-two-phase-mode`: "orchestrating complex projects"

Both triggered by "orchestration" keyword. Two-phase should specify it's for plan-then-execute workflows.

### Potential Overlap Pair 3: Progress Monitoring vs Verification Patterns
- `amoa-progress-monitoring`: "tracking task completion, detecting stalls"
- `amoa-verification-patterns`: "verifying implementations, testing, evidence"

Could overlap on "completion verification" triggers. Progress-monitoring is about agent state; verification-patterns is about code quality evidence. Should be clarified.

### Potential Overlap Pair 4: Task Distribution vs Module Management
- `amoa-task-distribution`: "assigning work to agents, balancing load"
- `amoa-module-management`: "managing modules (add, modify, remove, prioritize, reassign)"

Both handle task assignment. Module-management is about issue-level CRUD; task-distribution is about agent-level workload. Could be confused by "reassign" trigger.

---

## 7. Broken Markdown Links

**No broken markdown links found. PASS**

Note: Most SKILL.md files use inline content rather than relative markdown links, which is why no broken links were detected. The TOC issue (Section 4) is about files existing but not being referenced, not about broken links.

---

## Recommendations (Priority Order)

1. **CRITICAL**: Add TOC/reference entries for all 178 missing `op-*.md` and `*-part*.md` files across all 15 affected skills
2. **HIGH**: Fix `amoa-module-management` frontmatter name mismatch (`amoa-module-management-commands` -> `amoa-module-management`)
3. **MEDIUM**: Improve descriptions for `amoa-orchestration-patterns`, `amoa-remote-agent-coordinator`, `amoa-two-phase-mode`, and `amoa-verification-patterns` to reduce ambiguity and prevent trigger overlap
4. **LOW**: Consider adding explicit "NOT for X" disambiguation notes to conflicting skill pairs
