# Documentation Audit Report
**Date**: 2026-03-05
**Scope**: docs/AGENT_OPERATIONS.md, docs/FULL_PROJECT_WORKFLOW.md, docs/ROLE_BOUNDARIES.md, docs/TEAM_REGISTRY_SPECIFICATION.md

---

## 1. docs/AGENT_OPERATIONS.md

### Staleness
- **Line 490**: Version 1.0.0, Last Updated 2026-02-04 -- stale. Content references changes from 2026-02-07 (line 461) but header version was never bumped.
- **Line 461**: "Recent Changes (2026-02-07)" section exists but is now ~1 month old. No updates for March 2026 changes (e.g., commands updated Mar 5, hooks updated Mar 5).

### Missing Content
- **Commands not documented**: The doc lists NO commands at all. The actual command list (15 commands: amoa-add-module, amoa-assign-module, amoa-cancel-orchestrator, amoa-check-agents, amoa-generate-replacement-handoff, amoa-modify-module, amoa-orchestration-status, amoa-orchestrator-loop, amoa-orchestrator-status, amoa-prioritize-module, amoa-reassign-kanban-tasks, amoa-reassign-module, amoa-register-agent, amoa-remove-module, amoa-start-orchestration) is entirely absent.
- **Agents not documented**: The doc references only `amoa-orchestrator-main-agent` (line 103) but the actual agents/ directory contains 6 agents:
  - amoa-orchestrator-main-agent
  - amoa-team-orchestrator
  - amoa-task-summarizer
  - amoa-checklist-compiler
  - amoa-docker-container-expert
  - amoa-experimenter
- **amoa-kanban-management skill missing from skill table**: The skills/ directory contains `amoa-kanban-management` but it is NOT listed in the "Available AMOA Skills" table (lines 173-189).

### Inconsistencies with Actual Structure
- **Line 79**: Lists `scripts/` as a top-level plugin directory. The actual structure has `scripts/` but also `shared/`, `tests/`, `git-hooks/`, `.github/` which are not shown.
- **Scripts Reference (lines 447-458)**: Lists 8 scripts. The actual scripts/ directory contains 58 Python files. Many important scripts are missing from the reference (e.g., amoa_sync_kanban.py, amoa_sync_github_issues.py, amoa_poll_agent.py, amoa_notify_agent.py, all validate_*.py scripts).
- **Line 457**: `amoa_stop_check/` is listed correctly -- actual directory contains: __init__.py, lock.py, main.py, phase.py, tasks.py, utils.py. But the doc only mentions phase.py, tasks.py, utils.py (missing __init__.py, lock.py, main.py).

### No TODO/FIXME/TBD markers found.

---

## 2. docs/FULL_PROJECT_WORKFLOW.md

### Staleness
- **Line 3**: Version 1.1.0, Last Updated 2026-02-07. No updates since then (~1 month stale).
- **Lines 449-468**: Wave 1-7 skill additions section is informational but static. No updates for any skills added after 2026-02-07.

### Missing Content
- **No mention of slash commands**: The workflow describes what AMOA does but never references the actual commands (amoa-start-orchestration, amoa-orchestrator-loop, etc.) that implement the workflow steps.
- **No mention of the experimenter agent or docker-container-expert**: The workflow only discusses generic "implementer agents" but AMOA has specialized agents (amoa-experimenter, amoa-docker-container-expert) that are not covered.
- **No mention of GitHub Actions integration skill**: amoa-github-action-integration skill exists in skills/ but is not referenced in the workflow (CI/CD steps are attributed only to AMIA).
- **No mention of kanban management skill**: amoa-kanban-management exists but is not referenced in the kanban sections.

### Inconsistencies
- **Line 87**: "Human Review is requested via AMAMA" -- this is described but no mechanism (command, script, message template) is specified for how this actually happens.
- The workflow describes AMIA skills (lines 453-459: amia-ci-cd-pipeline, amia-pr-review-workflow, etc.) but this is an AMOA plugin doc. These AMIA skills cannot be verified from within this plugin.

### No TODO/FIXME/TBD markers found.

---

## 3. docs/ROLE_BOUNDARIES.md

### Staleness
- **Line 194**: Version 1.0.0, Last Updated 2026-02-02. This is the oldest doc (over 1 month old).
- **Line 196**: Author listed as "AMCOS Plugin Development" -- this is an AMOA plugin doc, not AMCOS.

### Missing Content
- **Title says "AMCOS Role Boundaries" (line 1)** but this is inside the AMOA plugin. Should be "AMOA Role Boundaries" or "AI Maestro Role Boundaries" (since it covers all roles).
- **No mention of kanban column system**: Other docs (AGENT_OPERATIONS.md, FULL_PROJECT_WORKFLOW.md, TEAM_REGISTRY_SPECIFICATION.md) all include the 8-column kanban reference. This doc does not.
- **AMAA (Architect) section is completely missing**: The doc covers AMCOS, AMOA, AMAMA in detail but only mentions AMAA and AMIA in the summary table (line 180). No dedicated sections for their CAN/CANNOT lists.
- **AMIA (Integrator) section is completely missing**: Same issue -- only appears in the summary table.

### Inconsistencies
- **Line 27**: Diagram shows AMOA at same level as AMCOS and AMIA, all under AMAMA. But AMAA (Architect) is not shown in the hierarchy diagram at all.
- **Line 77**: "Request AMCOS to create/replace agents" -- the mechanism for this (AI Maestro messaging) is not specified.

### No TODO/FIXME/TBD markers found.

---

## 4. docs/TEAM_REGISTRY_SPECIFICATION.md

### Staleness
- **Line 2**: Version 1.1.0, Last Updated 2026-02-07. ~1 month stale.

### Missing Content
- **No mention of AMOA commands**: The registry spec doesn't reference any of the 15 AMOA commands that would operate on or consult the registry (e.g., amoa-register-agent, amoa-check-agents, amoa-reassign-module).
- **No mention of the actual AMOA agents**: The spec uses generic examples (svgbbox-impl-01) but doesn't document the actual AMOA-internal agents (amoa-team-orchestrator, amoa-task-summarizer, etc.).
- **Line 207**: Lists `ai-maestro-devops-agent` as a role type, but no other doc references this plugin. Unclear if it exists.
- **Line 206**: Lists `ai-maestro-tester-agent` as a role type -- same concern about existence.

### Inconsistencies
- **Agent naming mismatch**: Line 84 shows agent name `svgbbox-orchestrator` but AGENT_OPERATIONS.md (line 12) uses format `amoa-<project>-<descriptive>`. The AMOA doc says sessions MUST start with `amoa-` prefix, but the team registry example doesn't use `amoa-` prefix for orchestrators.
- **Line 152**: `amcos-chief-of-staff` vs AGENT_OPERATIONS.md line 208 `amcos-chief-of-staff-one`. Different naming for the same role.
- **Schema URL (line 69)**: `https://emasoft.github.io/schemas/team-registry.v1.json` -- unlikely to exist. No validation mechanism documented.

### No TODO/FIXME/TBD markers found.

---

## Cross-Cutting Issues

### 1. No .sh-to-.py conversion references found
All scripts are already .py files. No stale .sh references detected in the 4 docs.

### 2. Commands completely undocumented in all 4 docs
None of the 4 docs contain a reference table mapping the 15 actual slash commands. AGENT_OPERATIONS.md has a "Scripts Reference" but no "Commands Reference".

### 3. Agents mostly undocumented
Only amoa-orchestrator-main-agent is mentioned. The other 5 agents (amoa-team-orchestrator, amoa-task-summarizer, amoa-checklist-compiler, amoa-docker-container-expert, amoa-experimenter) appear in zero docs.

### 4. Skills coverage gap
- `amoa-kanban-management` skill exists in skills/ but is not listed in AGENT_OPERATIONS.md skill table.
- All other 16 skills in skills/ are listed in the AGENT_OPERATIONS.md table.

### 5. Version drift
| Doc | Version | Last Updated |
|-----|---------|--------------|
| AGENT_OPERATIONS.md | 1.0.0 | 2026-02-04 |
| FULL_PROJECT_WORKFLOW.md | 1.1.0 | 2026-02-07 |
| ROLE_BOUNDARIES.md | 1.0.0 | 2026-02-02 |
| TEAM_REGISTRY_SPECIFICATION.md | 1.1.0 | 2026-02-07 |

All are 1+ month stale. ROLE_BOUNDARIES.md is the oldest and most incomplete.

### 6. GitHub Actions integration
The skill `amoa-github-action-integration` exists with SKILL.md, README.md, references/, and templates/ -- none of the 4 docs describe how AMOA uses GitHub Actions or what templates are available.

---

## Summary of Issues by Severity

### HIGH (content incorrect or misleading)
1. ROLE_BOUNDARIES.md title says "AMCOS" but it's in the AMOA plugin
2. ROLE_BOUNDARIES.md author listed as "AMCOS Plugin Development"
3. Agent naming convention conflict between AGENT_OPERATIONS.md (`amoa-` prefix) and TEAM_REGISTRY_SPECIFICATION.md (no prefix)
4. AMCOS address inconsistency: `amcos-chief-of-staff` vs `amcos-chief-of-staff-one`

### MEDIUM (content missing)
5. All 15 commands undocumented across all 4 docs
6. 5 of 6 agents undocumented across all 4 docs
7. amoa-kanban-management skill missing from skill table
8. amoa_stop_check/ directory listing incomplete (missing __init__.py, lock.py, main.py)
9. Scripts reference lists 8 of 58 actual scripts
10. ROLE_BOUNDARIES.md missing AMAA and AMIA dedicated sections
11. GitHub Actions integration skill undocumented in workflow

### LOW (staleness)
12. All 4 docs have stale version/date headers (1+ month old)
13. No recent changes sections for March 2026 updates
14. Schema URL in TEAM_REGISTRY likely non-existent
