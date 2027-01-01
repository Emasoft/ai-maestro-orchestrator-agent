# Audit Report: Commands & Hooks
**Date**: 2026-03-06
**Scope**: All 15 command .md files in `commands/` and all hooks in `hooks/hooks.json`

---

## Summary

- **Commands audited**: 15/15
- **Hooks audited**: 4/4
- **Critical issues**: 3
- **Moderate issues**: 5
- **Minor/informational**: 4

---

## COMMANDS AUDIT

### 1. amoa-add-module.md
- **Script reference**: `scripts/amoa_modify_module.py` -- EXISTS, correct .py extension
- **Argparse match**: Command docs say args are `<NAME> --criteria <TEXT> [--priority LEVEL]`. Script's argparse accepts `action name_or_id --criteria --priority --name --force`. The command calls with `add $ARGUMENTS` which is correct.
- **ISSUE [MINOR]**: The `allowed-tools` frontmatter uses `python3` but should be fine since `${CLAUDE_PLUGIN_ROOT}` resolves at runtime.
- **No references to removed commands**: OK
- **Text coherence**: Complete, no garbled text.
- **Status**: PASS

### 2. amoa-assign-module.md
- **Script reference**: `scripts/amoa_assign_module.py` -- EXISTS
- **Argparse match**: Docs say `<MODULE_ID> <AGENT_ID>`. Script accepts positional `module_id` and `agent_id`. MATCH.
- **Status**: PASS

### 3. amoa-cancel-orchestrator.md
- **Script reference**: Does NOT reference a Python script -- uses inline bash (`test -f`, `rm`). This is the only command that uses direct bash instead of a Python script.
- **ISSUE [MINOR]**: `hide-from-slash-command-tool: "true"` -- this is a string, not boolean. Should work as long as the parser treats any truthy string as hidden.
- **Text coherence**: Complete.
- **Status**: PASS

### 4. amoa-check-agents.md
- **Script reference**: `scripts/amoa_check_remote_agents.py` -- EXISTS
- **Argparse match**: Docs say `[--agent AGENT_ID]`. Script accepts `--agent`. MATCH.
- **Status**: PASS

### 5. amoa-generate-replacement-handoff.md
- **Script reference**: `scripts/amoa_generate_replacement_handoff.py` -- EXISTS
- **Argparse match**: Docs list `--failed-agent, --new-agent, --include-tasks, --include-context, --partial, --flag-gaps, --output, --upload`. Script accepts all 8 of these. MATCH.
- **Status**: PASS

### 6. amoa-modify-module.md
- **Script reference**: `scripts/amoa_modify_module.py` -- EXISTS
- **Argparse match**: Docs say `<MODULE_ID> [--name NAME] [--criteria TEXT] [--priority LEVEL]`. Script accepts `action name_or_id --name --criteria --priority`. Command calls with `modify $ARGUMENTS`. MATCH.
- **Status**: PASS

### 7. amoa-orchestration-status.md
- **Script reference**: `scripts/amoa_orchestration_status.py` -- EXISTS
- **Argparse match**: Docs describe `--verbose`, `--modules-only`, `--agents-only`, `--format json`, `--project-root`. Script accepts all five. MATCH.
- **Status**: PASS

### 8. amoa-orchestrator-loop.md
- **Script reference**: `scripts/amoa_setup_orchestrator_loop.py` -- EXISTS
- **Argparse match**: Docs say `[PROMPT] [--max-iterations N] [--completion-promise TEXT] [--task-file PATH]`. Script accepts `prompt` (nargs=*), `--max-iterations`, `--completion-promise`, `--task-file`, plus `--check-tasks`, `--check-github`, `--github-project`.
- **ISSUE [MODERATE]**: Docs do NOT mention `--check-tasks`, `--check-github`, or `--github-project` arguments that the script supports. These are undocumented options.
- **Status**: PASS with undocumented args

### 9. amoa-orchestrator-status.md
- **Script reference**: `scripts/amoa_check_orchestrator_status.py` -- EXISTS
- **No arguments documented or expected**: OK, script takes no args.
- **Status**: PASS

### 10. amoa-prioritize-module.md
- **Script reference**: `scripts/amoa_modify_module.py` -- EXISTS (shared with add/modify/remove)
- **Argparse match**: Calls with `modify $ARGUMENTS`. The `--priority` flag is accepted by the script. MATCH.
- **Status**: PASS

### 11. amoa-reassign-kanban-tasks.md
- **Script reference**: `scripts/amoa_reassign_kanban_tasks.py` -- EXISTS
- **ISSUE [CRITICAL]**: Docs list `--project-id` and `--project-name` arguments, but the script does NOT have these arguments. The script only accepts: `--from-agent`, `--to-agent`, `--dry-run`, `--handoff-url`, `--reason`. The `--project-id` and `--project-name` args are phantom/nonexistent.
- **ISSUE [MODERATE]**: Docs show an example with `--issues "#43"` flag for retrying specific issues, but the script does NOT accept an `--issues` argument. This is a phantom argument.
- **Status**: FAIL -- 2 phantom arguments documented

### 12. amoa-reassign-module.md
- **Script reference**: `scripts/amoa_reassign_module.py` -- EXISTS
- **Argparse match**: Docs say `<MODULE_ID> --to <NEW_AGENT_ID>`. Script accepts positional `module_id` and `--to`. MATCH.
- **Status**: PASS

### 13. amoa-register-agent.md
- **Script reference**: `scripts/amoa_register_agent.py` -- EXISTS
- **Argparse match**: Docs say `<TYPE> <AGENT_ID> [--session NAME]`. Script accepts positional `type` (choices=ai/human), `agent_id`, and `--session`. MATCH.
- **Status**: PASS

### 14. amoa-remove-module.md
- **Script reference**: `scripts/amoa_modify_module.py` -- EXISTS
- **Argparse match**: Calls with `remove $ARGUMENTS`. Script accepts `action name_or_id --force`. MATCH.
- **Status**: PASS

### 15. amoa-start-orchestration.md
- **Script reference**: `scripts/amoa_start_orchestration.py` -- EXISTS
- **Argparse match**: Docs say `[--project-id ID]`. Script accepts `--project-id`. MATCH.
- **ISSUE [MODERATE]**: The docs reference `/approve-plan` as a prerequisite command. While `/approve-plan` exists in the skills documentation and in the `amoa_start_orchestration.py` script error messages, there is NO `/approve-plan` command .md file in the `commands/` directory. This command is apparently part of a different plugin or skill (`amoa-two-phase-mode`), not this one. This is coherent but could confuse users who only have this plugin installed.
- **Status**: PASS (cross-plugin dependency is documented in skills)

---

## HOOKS AUDIT

### hooks.json Structure
- **Hook types used**: Stop, PreToolUse, UserPromptSubmit, PostToolUse -- all valid hook types.
- **All script paths use `${CLAUDE_PLUGIN_ROOT}`**: YES, no hardcoded paths.

### Hook 1: amoa-orchestrator-stop (Stop)
- **Script**: `scripts/amoa_stop_check/main.py` -- EXISTS (it's a package with `__init__.py`)
- **Timeout**: 120000ms (2 minutes) -- REASONABLE for a stop hook that checks multiple sources
- **Output format**: Outputs JSON with `"decision": "block"` to stdout when blocking. When allowing exit, it returns 0 with NO JSON output (just prints info to stderr).
- **ISSUE [CRITICAL]**: When allowing exit (e.g., no orchestrator loop active, or all verification loops complete), the script returns exit code 0 but does NOT output `{"decision": "allow"}` JSON to stdout. Per Claude Code Stop hook protocol, the script should output `{"decision": "allow"}` to stdout to explicitly allow exit. Currently it just returns 0 silently (or prints to stderr). This works in practice because Claude Code treats no stdout output + exit 0 as "allow", but it's not following the documented protocol and could break if Claude Code tightens validation.
- **Status**: PASS with warning

### Hook 2: amoa-instruction-verification-check (PreToolUse)
- **Script**: `scripts/amoa_check_verification_status.py` -- EXISTS
- **Timeout**: 30000ms (30 seconds) -- REASONABLE
- **Matcher**: `Task` -- only triggers on Task tool use
- **Exit codes**: Uses exit 0 to allow, exit 2 to block -- CORRECT per PreToolUse protocol
- **Output**: Outputs JSON to stdout with `permissionDecision: "deny"` in `hookSpecificOutput` when blocking -- CORRECT
- **Status**: PASS

### Hook 3: amoa-polling-reminder (UserPromptSubmit)
- **Script**: `scripts/amoa_check_polling_due.py` -- EXISTS
- **Timeout**: 30000ms (30 seconds) -- REASONABLE
- **Output format**: Outputs JSON with `systemMessage` field when polling is overdue. Always exits 0.
- **ISSUE [MODERATE]**: The output JSON does NOT include the `"decision"` field. For UserPromptSubmit hooks, the output should include `"decision": "allow"` or `"decision": "block"`. The current output has `"status": "ok"` instead. This may still work if Claude Code ignores the missing decision field for UserPromptSubmit hooks, but it's not following the documented protocol.
- **Status**: PASS with warning

### Hook 4: amoa-file-tracker (PostToolUse)
- **Script**: `scripts/amoa_file_tracker.py` -- EXISTS
- **Timeout**: Not specified -- uses default (should be fine for file tracking)
- **Matcher**: `Edit|MultiEdit|Write` -- triggers on file modification tools -- CORRECT
- **ISSUE [MINOR]**: No timeout specified. While not required, adding a timeout (e.g., 10000ms) would be good practice to prevent hangs.
- **ISSUE [MINOR]**: The `MultiEdit` matcher references a tool name. Verify that `MultiEdit` is still a valid Claude Code tool name (it may have been renamed or removed in recent versions).
- **Status**: PASS

---

## CROSS-CUTTING ISSUES

### ISSUE [CRITICAL]: Phantom arguments in amoa-reassign-kanban-tasks.md
The command documentation lists `--project-id` and `--project-name` as accepted arguments, but the underlying script (`amoa_reassign_kanban_tasks.py`) does NOT implement these. Users who pass these arguments will get an argparse error. The docs also show `--issues` in an example that doesn't exist in the script. **This must be fixed** -- either add the arguments to the script or remove them from the docs.

### ISSUE [MODERATE]: Undocumented arguments in amoa-orchestrator-loop.md
The `amoa_setup_orchestrator_loop.py` script accepts `--check-tasks`, `--check-github`, and `--github-project` arguments that are not documented in the command .md file. Users cannot discover these options from the command docs.

### ISSUE [MODERATE]: UserPromptSubmit hook output missing `decision` field
The `amoa_check_polling_due.py` hook outputs `{"status": "ok", ...}` instead of including a proper `"decision"` field. UserPromptSubmit hooks should output JSON with a `decision` field per the Claude Code hooks protocol.

### No references to removed /approve-plan command
No command file in `commands/` references `/approve-plan` as something users should run from this plugin. The references to it are in skills and scripts, which is appropriate since it belongs to the `amoa-two-phase-mode` skill.

### No garbled or corrupted text
All 15 command files are well-formed with coherent markdown, complete sections, and no truncated content.

### All scripts use .py extension
No `.sh` script references found. Migration from shell to Python is complete.

---

## ISSUES SUMMARY TABLE

| # | Severity | Location | Description |
|---|----------|----------|-------------|
| 1 | CRITICAL | `amoa-reassign-kanban-tasks.md` | Documents `--project-id` and `--project-name` args that don't exist in script |
| 2 | CRITICAL | `amoa-reassign-kanban-tasks.md` | Example uses `--issues` arg that doesn't exist in script |
| 3 | CRITICAL | `amoa_stop_check/main.py` | Does not output `{"decision": "allow"}` JSON when permitting exit |
| 4 | MODERATE | `amoa-orchestrator-loop.md` | Undocumented args: `--check-tasks`, `--check-github`, `--github-project` |
| 5 | MODERATE | `amoa-start-orchestration.md` | References `/approve-plan` prereq from different plugin |
| 6 | MODERATE | `amoa_check_polling_due.py` | UserPromptSubmit output missing `decision` field |
| 7 | MODERATE | `amoa-reassign-kanban-tasks.md` | Retry example shows non-existent `--issues` flag |
| 8 | MINOR | `amoa-cancel-orchestrator.md` | `hide-from-slash-command-tool` is string "true" not boolean |
| 9 | MINOR | hooks.json `amoa-file-tracker` | No timeout specified |
| 10 | MINOR | hooks.json `amoa-file-tracker` | `MultiEdit` matcher may be outdated tool name |
| 11 | MINOR | All commands | All use `python3` in allowed-tools/usage -- consistent but tied to system python |

---

## RECOMMENDATIONS

1. **Fix `amoa-reassign-kanban-tasks.md`**: Remove `--project-id`, `--project-name`, and `--issues` from documentation, OR implement them in the script.
2. **Fix `amoa_stop_check/main.py`**: Output `{"decision": "allow"}` JSON to stdout when allowing exit.
3. **Update `amoa-orchestrator-loop.md`**: Document the `--check-tasks`, `--check-github`, and `--github-project` arguments.
4. **Fix `amoa_check_polling_due.py`**: Add `"decision": "allow"` to the output JSON.
5. **Add timeout to file-tracker hook**: Add `"timeout": 10000` to the PostToolUse hook entry.
6. **Verify `MultiEdit` tool name**: Confirm this is still valid in current Claude Code versions.
