# Audit Report: Commands & Agents
**Date:** 2026-03-05T04:35:20Z
**Scope:** commands/*.md, agents/*.md, plugin.json, scripts/, skills/

---

## 1. FRONTMATTER VALIDITY

All 15 commands and 6 agents have valid YAML frontmatter with `name` and `description`.

### Commands Frontmatter Summary

| Command File | name | description | allowed-tools | Other Fields |
|---|---|---|---|---|
| amoa-add-module.md | amoa-add-module | OK | OK | argument-hint |
| amoa-assign-module.md | amoa-assign-module | OK | OK | argument-hint |
| amoa-cancel-orchestrator.md | amoa-cancel-orchestrator | OK | OK | hide-from-slash-command-tool |
| amoa-check-agents.md | amoa-check-agents | OK | OK | argument-hint |
| amoa-generate-replacement-handoff.md | amoa-generate-replacement-handoff | OK | OK | argument-hint |
| amoa-modify-module.md | amoa-modify-module | OK | OK | argument-hint |
| amoa-orchestration-status.md | amoa-orchestration-status | OK (YAML list format) | OK | - |
| amoa-orchestrator-loop.md | amoa-orchestrator-loop | OK | OK | argument-hint |
| amoa-orchestrator-status.md | amoa-orchestrator-status | OK | OK | - |
| amoa-prioritize-module.md | amoa-prioritize-module | OK | OK | argument-hint |
| amoa-reassign-kanban-tasks.md | amoa-reassign-kanban-tasks | OK | OK | argument-hint |
| amoa-reassign-module.md | amoa-reassign-module | OK | OK | argument-hint |
| amoa-register-agent.md | amoa-register-agent | OK | OK | argument-hint |
| amoa-remove-module.md | amoa-remove-module | OK | OK | argument-hint |
| amoa-start-orchestration.md | amoa-start-orchestration | OK | OK | argument-hint |

### Agents Frontmatter Summary

| Agent File | name | description | model | skills | Other |
|---|---|---|---|---|---|
| amoa-docker-container-expert.md | OK | OK | opus | amoa-verification-patterns, amoa-orchestration-patterns | type, memory_requirements |
| amoa-experimenter.md | OK | OK | opus | amoa-two-phase-mode, amoa-verification-patterns, amoa-orchestration-patterns | type, memory_requirements |
| amoa-orchestrator-main-agent.md | OK | OK | opus | 7 skills listed | - |
| amoa-task-summarizer.md | OK | OK | opus | amoa-progress-monitoring, amoa-orchestration-patterns | type, triggers, memory_requirements |
| amoa-checklist-compiler.md | OK | OK | opus | amoa-verification-patterns, amoa-checklist-compilation-patterns | type, memory_requirements |
| amoa-team-orchestrator.md | OK | OK | opus | amoa-remote-agent-coordinator, amoa-messaging-templates, amoa-orchestration-patterns | type, triggers, memory_requirements |

**ISSUE: None.** All frontmatter is valid.

---

## 2. SCRIPT REFERENCES

### Commands referencing scripts

| Command | Script Referenced | Script Exists? |
|---|---|---|
| amoa-add-module | scripts/amoa_modify_module.py | YES |
| amoa-assign-module | scripts/amoa_assign_module.py | YES |
| amoa-cancel-orchestrator | (no script, inline bash) | N/A |
| amoa-check-agents | scripts/amoa_check_remote_agents.py | YES |
| amoa-generate-replacement-handoff | scripts/amoa_generate_replacement_handoff.py | YES |
| amoa-modify-module | scripts/amoa_modify_module.py | YES |
| amoa-orchestration-status | scripts/amoa_orchestration_status.py | YES |
| amoa-orchestrator-loop | scripts/amoa_setup_orchestrator_loop.py | YES |
| amoa-orchestrator-status | scripts/amoa_check_orchestrator_status.py | YES |
| amoa-prioritize-module | scripts/amoa_modify_module.py | YES |
| amoa-reassign-kanban-tasks | scripts/amoa_reassign_kanban_tasks.py | YES |
| amoa-reassign-module | scripts/amoa_reassign_module.py | YES |
| amoa-register-agent | scripts/amoa_register_agent.py | YES |
| amoa-remove-module | scripts/amoa_modify_module.py | YES |
| amoa-start-orchestration | scripts/amoa_start_orchestration.py | YES |

**ISSUE: None.** All script references resolve to existing files.

---

## 3. AGENT REFERENCES IN plugin.json

| Path in plugin.json | File Exists? |
|---|---|
| ./agents/amoa-orchestrator-main-agent.md | YES |
| ./agents/amoa-team-orchestrator.md | YES |
| ./agents/amoa-task-summarizer.md | YES |
| ./agents/amoa-checklist-compiler.md | YES |
| ./agents/amoa-docker-container-expert.md | YES |
| ./agents/amoa-experimenter.md | YES |

**Skills path:** `./skills/` -- EXISTS (directory with 16 skill subdirectories)

**ISSUE: None.** All plugin.json references are valid.

---

## 4. CROSS-REFERENCES (Commands ↔ Agents ↔ Skills)

### Skills Referenced by Agents

| Agent | Skill Referenced | Exists in skills/? |
|---|---|---|
| amoa-docker-container-expert | amoa-verification-patterns | YES |
| amoa-docker-container-expert | amoa-orchestration-patterns | YES |
| amoa-experimenter | amoa-two-phase-mode | YES |
| amoa-experimenter | amoa-verification-patterns | YES |
| amoa-experimenter | amoa-orchestration-patterns | YES |
| amoa-orchestrator-main-agent | amoa-orchestration-patterns | YES |
| amoa-orchestrator-main-agent | amoa-task-distribution | YES |
| amoa-orchestrator-main-agent | amoa-progress-monitoring | YES |
| amoa-orchestrator-main-agent | amoa-implementer-interview-protocol | YES |
| amoa-orchestrator-main-agent | amoa-label-taxonomy | YES |
| amoa-orchestrator-main-agent | amoa-messaging-templates | YES |
| amoa-orchestrator-main-agent | amoa-remote-agent-coordinator | YES |
| amoa-task-summarizer | amoa-progress-monitoring | YES |
| amoa-task-summarizer | amoa-orchestration-patterns | YES |
| amoa-checklist-compiler | amoa-verification-patterns | YES |
| amoa-checklist-compiler | amoa-checklist-compilation-patterns | YES |
| amoa-team-orchestrator | amoa-remote-agent-coordinator | YES |
| amoa-team-orchestrator | amoa-messaging-templates | YES |
| amoa-team-orchestrator | amoa-orchestration-patterns | YES |

**ISSUE: None.** All skill references resolve.

### Commands Referencing Agents (in body text)

- `amoa-orchestrator-main-agent.md` references sub-agents: amoa-team-orchestrator, amoa-task-summarizer, amoa-checklist-compiler, amoa-docker-container-expert, amoa-experimenter -- ALL EXIST
- `amoa-generate-replacement-handoff.md` references skills: amoa-agent-replacement, amoa-remote-agent-coordinator, amoa-module-management -- ALL EXIST in skills/
- `amoa-reassign-kanban-tasks.md` references skills: amoa-agent-replacement, amoa-module-management, amoa-remote-agent-coordinator -- ALL EXIST in skills/

**ISSUE: None.**

---

## 5. DUPLICATE NAMES

### Name Collision Check

All 15 command names are unique (all prefixed `amoa-`).
All 6 agent names are unique (all prefixed `amoa-`).

**Potential confusion (not a collision but semantically close):**
- `amoa-orchestration-status` (command) vs `amoa-orchestrator-status` (command)
  - The former shows "orchestration phase" status (modules/agents/assignments)
  - The latter shows "orchestrator loop" status (iteration count, task sources)
  - Both commands document this distinction explicitly. **LOW RISK but could confuse users.**

**ISSUE: MINOR.** `amoa-orchestration-status` vs `amoa-orchestrator-status` names are very similar. Consider renaming one for clarity (e.g., `amoa-loop-status` for the latter).

---

## 6. MISSING COMMANDS (Scripts without corresponding commands)

### Scripts in scripts/ that have NO corresponding command

| Script | Has Command? | Should Have Command? |
|---|---|---|
| amoa_create_module_issues.py | NO | **YES** - Creates GitHub issues for modules; useful as user-facing command |
| amoa_check_orchestration_phase.py | NO | MAYBE - Could be internal-only, but similar to orchestration-status |
| amoa_check_plan_phase.py | NO | MAYBE - Plan phase check, could be user-facing |
| amoa_check_polling_due.py | NO | NO - Internal polling logic |
| amoa_check_verification_status.py | NO | MAYBE - Useful for users to see verification state |
| amoa_compile_handoff.py | NO | MAYBE - Related to generate-replacement-handoff |
| amoa_compile_replacement_context.py | NO | NO - Internal helper for handoff generation |
| amoa_confirm_replacement.py | NO | MAYBE - User might want to confirm replacements |
| amoa_design_search.py | NO | MAYBE - Design document search |
| amoa_download.py | NO | NO - Utility script |
| amoa_file_tracker.py | NO | NO - Internal tracking |
| amoa_init_design_folders.py | NO | MAYBE - Could be useful for project setup |
| amoa_kanban_manager.py | NO | **YES** - Referenced in amoa-orchestrator-main-agent.md as a user-facing tool |
| amoa_notify_agent.py | NO | MAYBE - Could be useful as direct notification command |
| amoa_orchestrator_stop_check.py | NO | NO - Hook/internal |
| amoa_poll_agent.py | NO | NO - Internal polling |
| amoa_sync_kanban.py | NO | MAYBE - Kanban sync could be user-facing |
| amoa_update_verification.py | NO | NO - Internal verification update |
| amoa_verify_instructions.py | NO | MAYBE - Instruction verification |
| amoa_sync_github_issues.py | NO | **YES** - GitHub issue sync seems user-facing |
| bump_version.py | NO | NO - Development utility |
| pre-push-hook.py | NO | NO - Git hook |
| check-github-projects.py | NO | MAYBE - Diagnostics |
| gh-project-add-columns.py | NO | NO - One-time setup |

**ISSUES FOUND:**
1. **amoa_create_module_issues.py** - No command. This creates GitHub issues for plan modules and is a natural user action.
2. **amoa_kanban_manager.py** - No command. Referenced in agent docs as a CLI tool (`uv run python scripts/amoa_kanban_manager.py <command>`), suggesting it should have a command or be documented.
3. **amoa_sync_github_issues.py** - No command. GitHub issue sync is a common user need.

---

## 7. INSTRUCTION QUALITY

### Overall Quality: GOOD

All commands have:
- Clear usage blocks with `!` code fence syntax
- Arguments tables with Required/Description columns
- "What This Command Does" sections
- Examples
- Related commands section

### Specific Issues

| Command | Issue | Severity |
|---|---|---|
| amoa-check-agents.md | Line 79: Contains garbled text "močno" (Slovenian word, likely a copy-paste artifact) | LOW |
| amoa-add-module.md | Usage example uses `/add-module` (without `amoa-` prefix) which may confuse users about the actual slash command name | LOW |
| amoa-modify-module.md | Related commands section references `/orchestration-status` (short form) while the actual command is `amoa-orchestration-status` | LOW |
| amoa-remove-module.md | Same short-form reference issue: `/modify-module` instead of `/amoa-modify-module` | LOW |
| amoa-reassign-module.md | Same short-form reference issue in related commands | LOW |
| amoa-prioritize-module.md | Same short-form reference issue | LOW |
| amoa-register-agent.md | Same short-form reference issue | LOW |
| amoa-start-orchestration.md | References `/approve-plan` which does not exist as a command in this plugin | **MEDIUM** |
| amoa-generate-replacement-handoff.md | Well-documented, no issues | - |
| amoa-reassign-kanban-tasks.md | Very thorough documentation, no issues | - |

### Cross-Command Short Name Issue

Multiple commands reference other commands using short names (e.g., `/assign-module` instead of `/amoa-assign-module`). This is **consistent** across all files, suggesting it may be intentional (the plugin may strip the prefix for slash commands). However, if the actual invocation requires the full name, all these references are misleading.

---

## 8. plugin.json VALIDATION

| Check | Result |
|---|---|
| All agent paths exist | PASS (6/6) |
| Skills path exists | PASS (directory with 16 subdirectories) |
| Has name, version, description | PASS |
| Has author, repository, license | PASS |
| Version format valid (semver) | PASS (1.3.2) |

**ISSUE: None.**

---

## SUMMARY OF ALL FINDINGS

### Critical Issues: 0

### Medium Issues: 1
1. **Missing command reference:** `amoa-start-orchestration.md` references `/approve-plan` command which does not exist in this plugin. Either the command needs to be created or the reference updated.

### Low Issues: 5
1. **Confusing similar names:** `amoa-orchestration-status` vs `amoa-orchestrator-status`
2. **Garbled text:** "močno" in amoa-check-agents.md line 79
3. **Short-form command references:** Multiple commands use `/assign-module` style instead of `/amoa-assign-module` -- may be intentional but worth verifying
4. **Missing commands for scripts:** `amoa_create_module_issues.py`, `amoa_kanban_manager.py`, `amoa_sync_github_issues.py` have no corresponding command files
5. **`amoa-start-orchestration.md` prerequisite:** States "Plan Phase must be complete (`/approve-plan` executed)" but no `/approve-plan` command exists

### No Issues Found In:
- Frontmatter validity (all 21 files valid)
- Script references (all 15 commands reference existing scripts)
- Agent references in plugin.json (all 6 resolve)
- Skill cross-references (all 19 references resolve)
- Duplicate names (none)
- plugin.json structure and paths
