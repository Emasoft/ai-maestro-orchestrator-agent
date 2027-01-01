# Audit Report: Skills & Agents
**Date**: 2026-03-06
**Auditor**: AMOA Orchestrator

---

## SKILLS AUDIT (16 skills)

### 1. amoa-messaging-templates
- **Frontmatter**: OK. Name matches dir. Description 169 chars (OK). Has "Use when" and "Trigger with" phrases.
- **Content**: References to `agent-messaging` skill (external, OK). All 10 reference files in `references/` verified to EXIST.
- **TODO/FIXME/TBD**: None found.
- **Script Output Rules**: MISSING. This skill does NOT have the "Script Output Rules" section.
- **Issues**: None critical.

### 2. amoa-task-distribution
- **Frontmatter**: OK. Name matches dir. Description 157 chars (OK). Has "Use when" and "Trigger with" phrases.
- **Content**: References `ai-maestro-agents-management` skill in Example 2 (line ~382) -- this skill does NOT EXIST anywhere in the project. Should be `agent-messaging` or removed.
- **TODO/FIXME/TBD**: None found.
- **Script Output Rules**: MISSING.
- **Issues**:
  - **ERROR**: Reference to non-existent `ai-maestro-agents-management` skill in Example 2.

### 3. amoa-orchestration-patterns
- **Frontmatter**: OK. Name matches dir. Description in quotes, 149 chars (OK). Has "Use when" and "Trigger with". Note: description says "NOT for AI agents" but many reference files discuss AI agent delegation -- potentially confusing.
- **Content**: Extensive references to 18+ reference files, all verified to exist. TOC comments present throughout.
- **TODO/FIXME/TBD**: None found.
- **Script Output Rules**: MISSING.
- **Issues**:
  - **WARNING**: Description says "NOT for AI agents or plan-execute workflows" but skill extensively discusses AI agent delegation. This is misleading -- the description should clarify it teaches orchestration patterns for coordinating humans, while `amoa-remote-agent-coordinator` handles AI agents.

### 4. amoa-remote-agent-coordinator
- **Frontmatter**: OK. Name matches dir. Description in quotes, 127 chars (OK). Has "Use when" and "Trigger with" phrases.
- **Content**: Comprehensive. References `amoa_design_search.py` at `../../scripts/amoa_design_search.py` -- this relative path is CORRECT from the skill dir. All reference files verified to exist.
- **TODO/FIXME/TBD**: None found.
- **Script Output Rules**: MISSING.
- **Issues**: None critical.

### 5. amoa-agent-replacement
- **Frontmatter**: OK. Name matches dir. Description in quotes, 78 chars (OK). Has "Trigger with" but "Use when" is embedded in the Instructions section rather than the description.
- **Content**: References 4 Python scripts. All 4 exist in `scripts/`. Reference files all exist.
- **TODO/FIXME/TBD**: None found.
- **Script Output Rules**: PRESENT. Correctly placed at end of file.
- **Related Skills section**: Lists `amoa-remote-agent-coordinator` twice (lines 242-243) with different descriptions. Also lists itself (`amoa-agent-replacement`) in Related Skills, which is self-referential.
- **Issues**:
  - **ERROR**: `amoa-remote-agent-coordinator` listed twice in Related Skills with different descriptions.
  - **WARNING**: Self-reference in Related Skills (`amoa-agent-replacement`).

### 6. amoa-checklist-compilation-patterns
- **Frontmatter**: OK. Name matches dir. Description in quotes, 155 chars (OK). Has "Use when" and "Trigger with".
- **Content**: References 5 reference files, all exist.
- **TODO/FIXME/TBD**: None found.
- **Script Output Rules**: PRESENT.
- **Issues**: None.

### 7. amoa-developer-communication
- **Frontmatter**: OK. Name matches dir. Description in quotes (OK). Has "Trigger with" and "Use when".
- **Content**: References 6 reference files via decision tree. Clean structure.
- **TODO/FIXME/TBD**: None found.
- **Script Output Rules**: PRESENT.
- **Issues**:
  - **MINOR**: Overview section ends with an incomplete sentence: "This skill teaches effective communication with **human developers**" (no period, no completion).

### 8. amoa-github-action-integration
- **Frontmatter**: OK. Name matches dir. Description in quotes (OK). Has "Trigger with" and "Use when".
- **Content**: References 3 workflow templates in `templates/workflows/`. All 3 EXIST. Model reference `claude-sonnet-4-20250514` and `claude-opus-4-5-20251101` are current.
- **TODO/FIXME/TBD**: None found.
- **Script Output Rules**: PRESENT.
- **Issues**: None.

### 9. amoa-implementer-interview-protocol
- **Frontmatter**: OK. Name matches dir. Description 137 chars (OK). Has "Use when" and "Trigger with".
- **Content**: References 4 reference files, all exist. Cross-references to other skills are correct.
- **TODO/FIXME/TBD**: None found.
- **Script Output Rules**: PRESENT.
- **Issues**: None.

### 10. amoa-kanban-management
- **Frontmatter**: OK. Name matches dir. Description 120 chars (OK). Has "Use when" and "Trigger with".
- **Content**: References `scripts/gh-project-add-columns.py` (EXISTS), `amoa_kanban_manager.py` (EXISTS), `amoa_sync_kanban.py` (EXISTS), `check-github-projects.py` (EXISTS). Reference files all exist.
- **TODO/FIXME/TBD**: None found.
- **Script Output Rules**: PRESENT.
- **Issues**: None.

### 11. amoa-module-management
- **Frontmatter**: OK. Name matches dir. Description in quotes (OK). Has "Trigger with" and "Use when".
- **Content**: References `scripts/module_operations.py` -- DOES NOT EXIST. References `scripts/github_sync.py` -- DOES NOT EXIST. Reference files in `references/` all exist.
- **TODO/FIXME/TBD**: None found.
- **Script Output Rules**: PRESENT.
- **Issues**:
  - **ERROR**: `scripts/module_operations.py` referenced but DOES NOT EXIST.
  - **ERROR**: `scripts/github_sync.py` referenced but DOES NOT EXIST.

### 12. amoa-orchestration-commands
- **Frontmatter**: OK. Name matches dir. Description in quotes (OK). Has "Use when" and "Trigger with".
- **Content**: References 5 scripts, all EXIST. Reference files all exist.
- **TODO/FIXME/TBD**: None found.
- **Script Output Rules**: PRESENT.
- **Issues**: None.

### 13. amoa-progress-monitoring
- **Frontmatter**: OK. Name matches dir. Description 147 chars (OK). Has "Use when" and "Trigger with".
- **Content**: Comprehensive blocker handling. References to `agent-messaging` skill correct.
- **TODO/FIXME/TBD**: None found.
- **Script Output Rules**: PRESENT.
- **Issues**: None.

### 14. amoa-two-phase-mode
- **Frontmatter**: OK. Name matches dir. Description in quotes (OK). Has "Use when" and "Trigger with".
- **Content**: 13 reference files listed. `design-folder-structure.md` exists (both main file and parts). `native-task-persistence.md` exists. All reference files verified.
- **TODO/FIXME/TBD**: None found.
- **Script Output Rules**: PRESENT.
- **Issues**: None.

### 15. amoa-verification-patterns
- **Frontmatter**: OK. Name matches dir. Description in quotes (OK). Has "Use when" and "Trigger with".
- **Content**: References 10 verification scripts in `scripts/` directory. **8 of 10 DO NOT EXIST:**
  - MISSING: `scripts/evidence_format.py`
  - MISSING: `scripts/evidence_store.py`
  - MISSING: `scripts/consistency_verifier.py`
  - MISSING: `scripts/with_server.py`
  - MISSING: `scripts/quality_pattern_detector.py`
  - MISSING: `scripts/scoring_framework.py`
  - MISSING: `scripts/comparison_analyzer.py`
  - MISSING: `scripts/ab_test_calculator.py`
  - MISSING: `scripts/checklist_validator.py`
  - MISSING: `scripts/traceability_validator.py`
- **TODO/FIXME/TBD**: None found.
- **Script Output Rules**: PRESENT.
- **Issues**:
  - **CRITICAL**: 10 out of 10 scripts referenced in "Quick Reference: Scripts Location" section DO NOT EXIST in the `scripts/` directory. These are all verification automation scripts that the skill describes in detail.

### 16. amoa-label-taxonomy
- **Frontmatter**: OK. Name matches dir. Description 112 chars (OK). Has "Use when" and "Trigger with".
- **Content**: References 3 reference files, all exist.
- **TODO/FIXME/TBD**: None found.
- **Script Output Rules**: PRESENT.
- **Issues**: None.

---

## Script Output Rules Status Summary

| Skill | Has Script Output Rules |
|-------|------------------------|
| amoa-messaging-templates | **MISSING** |
| amoa-task-distribution | **MISSING** |
| amoa-orchestration-patterns | **MISSING** |
| amoa-remote-agent-coordinator | **MISSING** |
| amoa-agent-replacement | PRESENT |
| amoa-checklist-compilation-patterns | PRESENT |
| amoa-developer-communication | PRESENT |
| amoa-github-action-integration | PRESENT |
| amoa-implementer-interview-protocol | PRESENT |
| amoa-kanban-management | PRESENT |
| amoa-module-management | PRESENT |
| amoa-orchestration-commands | PRESENT |
| amoa-progress-monitoring | PRESENT |
| amoa-two-phase-mode | PRESENT |
| amoa-verification-patterns | PRESENT |
| amoa-label-taxonomy | PRESENT |

**4 skills are missing the Script Output Rules section.**

---

## Trigger/Description Overlap Analysis

| Skill A | Skill B | Overlap Area |
|---------|---------|--------------|
| amoa-orchestration-patterns | amoa-remote-agent-coordinator | Both handle agent delegation/coordination. Descriptions distinguish: patterns for human devs, coordinator for AI agents. But orchestration-patterns references also cover AI agent patterns. |
| amoa-task-distribution | amoa-module-management | Both manage task/module assignment. Distribution focuses on label-based assignment; module-management focuses on module lifecycle (add/modify/remove). Sufficiently distinct. |
| amoa-progress-monitoring | amoa-orchestration-commands | Progress monitoring covers agent state tracking; orchestration-commands covers loop control. Minimal overlap. |

**No severe conflicts detected.** The orchestration-patterns vs remote-agent-coordinator distinction is the closest to overlapping but serves different scopes.

---

## AGENTS AUDIT (6 agents)

### 1. amoa-orchestrator-main-agent.md
- **Name match**: OK (`amoa-orchestrator-main-agent` in frontmatter, filename matches).
- **References**: References 3 docs files (all exist). References 7 skills (all exist). References `scripts/amoa_kanban_manager.py` (exists).
- **Script Output Enforcement**: MISSING. Not present in this agent file.
- **Output Format**: PRESENT. Specifies 3-line max output.
- **Issues**:
  - **ERROR**: Uses `assigned:project-impl-01` label prefix (lines 96, 176) but the label taxonomy skill defines `assign:` as the correct prefix. This is INCONSISTENT with `amoa-label-taxonomy` which uses `assign:*` throughout.
  - **WARNING**: Missing Script Output Enforcement section.

### 2. amoa-experimenter.md
- **Name match**: OK (`amoa-experimenter`).
- **References**: References `amoa-orchestration-patterns` skill. References `amoa-orchestration-patterns/references/sub-agent-role-boundaries-template.md` (exists).
- **Script Output Enforcement**: MISSING.
- **Output Format**: PRESENT. Specifies 3-line max output.
- **Issues**:
  - **WARNING**: Missing Script Output Enforcement section.
  - **MINOR**: Uses `Task()` invocation pattern with `subagent_type="eoa:experimenter"` -- this is a conceptual pattern, not an actual API. Could confuse agents into thinking there's a real `eoa:experimenter` type.

### 3. amoa-task-summarizer.md
- **Name match**: OK (`amoa-task-summarizer`).
- **References**: References specific section numbers in `amoa-orchestration-patterns` SKILL.md (Section 3.2, 4.3, 5.1, 6.2). **These section numbers DO NOT EXIST** in the orchestration-patterns SKILL.md. The SKILL.md uses a different structure (reference files, not numbered sections).
- **Script Output Enforcement**: MISSING.
- **Output Format**: PRESENT. Specifies 3-line max output.
- **Issues**:
  - **ERROR**: References to non-existent sections in `amoa-orchestration-patterns`:
    - "Section 3.2: Sub-agent role boundaries and orchestrator handoff protocol" -- DOES NOT EXIST
    - "Section 4.3: Task Output Summarization Protocol" -- DOES NOT EXIST
    - "Section 5.1: Context memory conservation via file-based reporting" -- DOES NOT EXIST
    - "Section 6.2: Requirement Tracking in Task Summaries" -- DOES NOT EXIST
  - **WARNING**: Missing Script Output Enforcement section.

### 4. amoa-team-orchestrator.md
- **Name match**: OK (`amoa-team-orchestrator`).
- **References**: References `amoa-remote-agent-coordinator` skill and multiple reference files (all exist).
- **Script Output Enforcement**: PRESENT.
- **Output Format**: PRESENT. Specifies 3-line max output.
- **Issues**:
  - **MINOR**: Example 1 output exceeds the stated 3-line maximum (contains full paragraph after the 3-line report). While this is wrapped in `<example>` tags showing expected output, the verbose detail after the 3 lines contradicts the "NEVER exceed 3 lines" rule stated in the same file.

### 5. amoa-docker-container-expert.md
- **Name match**: OK (`amoa-docker-container-expert`).
- **References**: References `amoa-verification-patterns` skill and `docker-troubleshooting.md` reference (exists).
- **Script Output Enforcement**: PRESENT.
- **Output Format**: PRESENT. 3-line format specified.
- **Issues**: None.

### 6. amoa-checklist-compiler.md
- **Name match**: OK (`amoa-checklist-compiler`).
- **References**: References `amoa-checklist-compilation-patterns` skill (exists). References `amoa-orchestration-patterns/references/rule-14-enforcement.md` (exists). References `amoa-orchestration-patterns/references/sub-agent-role-boundaries-template.md` (exists).
- **Script Output Enforcement**: PRESENT.
- **Output Format**: PRESENT. 3-line format specified.
- **Issues**: None.

---

## Script Output Enforcement Status (Agents)

| Agent | Has Script Output Enforcement |
|-------|------------------------------|
| amoa-orchestrator-main-agent | **MISSING** |
| amoa-experimenter | **MISSING** |
| amoa-task-summarizer | **MISSING** |
| amoa-team-orchestrator | PRESENT |
| amoa-docker-container-expert | PRESENT |
| amoa-checklist-compiler | PRESENT |

**3 agents are missing the Script Output Enforcement section** (as expected from the task description).

---

## CRITICAL FINDINGS SUMMARY

### Errors (Must Fix)

| # | Location | Issue |
|---|----------|-------|
| E1 | `amoa-verification-patterns/SKILL.md` | 10 scripts referenced in "Quick Reference: Scripts Location" DO NOT EXIST in `scripts/` |
| E2 | `amoa-module-management/SKILL.md` | `scripts/module_operations.py` referenced but DOES NOT EXIST |
| E3 | `amoa-module-management/SKILL.md` | `scripts/github_sync.py` referenced but DOES NOT EXIST |
| E4 | `amoa-task-distribution/SKILL.md` | References non-existent `ai-maestro-agents-management` skill in Example 2 |
| E5 | `agents/amoa-orchestrator-main-agent.md` | Uses `assigned:` label prefix instead of correct `assign:` (inconsistent with label taxonomy) |
| E6 | `agents/amoa-task-summarizer.md` | References 4 non-existent section numbers (3.2, 4.3, 5.1, 6.2) in `amoa-orchestration-patterns` |
| E7 | `amoa-agent-replacement/SKILL.md` | `amoa-remote-agent-coordinator` listed twice in Related Skills with different descriptions |

### Warnings (Should Fix)

| # | Location | Issue |
|---|----------|-------|
| W1 | 4 skills | Missing Script Output Rules section: messaging-templates, task-distribution, orchestration-patterns, remote-agent-coordinator |
| W2 | 3 agents | Missing Script Output Enforcement section: orchestrator-main-agent, experimenter, task-summarizer |
| W3 | `amoa-orchestration-patterns/SKILL.md` | Description says "NOT for AI agents" but content extensively covers AI agent patterns |
| W4 | `amoa-agent-replacement/SKILL.md` | Self-reference in Related Skills section |
| W5 | `amoa-developer-communication/SKILL.md` | Overview has incomplete sentence ending |
| W6 | `agents/amoa-team-orchestrator.md` | Examples contain verbose paragraphs after the 3-line report, contradicting "NEVER exceed 3 lines" rule |

### Clean (No Issues)

- amoa-checklist-compilation-patterns
- amoa-github-action-integration
- amoa-implementer-interview-protocol
- amoa-kanban-management
- amoa-orchestration-commands
- amoa-progress-monitoring
- amoa-two-phase-mode
- amoa-label-taxonomy
- amoa-docker-container-expert
- amoa-checklist-compiler

---

## RECOMMENDATIONS

1. **Create or remove the 10 missing verification scripts** (E1). Either create stub implementations or remove the "Quick Reference: Scripts Location" section from `amoa-verification-patterns`.
2. **Create or remove `module_operations.py` and `github_sync.py`** (E2, E3). These are referenced in module-management but don't exist.
3. **Fix label prefix** in main agent from `assigned:` to `assign:` (E5).
4. **Fix section references** in task-summarizer to point to actual reference files instead of non-existent section numbers (E6).
5. **Fix `ai-maestro-agents-management` reference** in task-distribution to `agent-messaging` or the correct skill name (E4).
6. **Add Script Output Rules** section to the 4 skills that are missing it (W1).
7. **Add Script Output Enforcement** section to the 3 agents that are missing it (W2).
8. **Remove duplicate** `amoa-remote-agent-coordinator` entry and self-reference in agent-replacement Related Skills (E7, W4).
