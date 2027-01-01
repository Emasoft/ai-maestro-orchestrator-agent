# Audit Report: Scripts Batch 2 (16 scripts)
**Date:** 2026-03-05

---

## 1. amoa_notify_agent.py
**Status: CLEAN**
- No issues found. Well-structured, proper error handling, correct exit codes.

---

## 2. amoa_orchestration_status.py
**Status: CLEAN**
- No issues found. Good defensive coding with type checks on all state values.

---

## 3. amoa_orchestrator_stop_check.py
**Status: MINOR ISSUES**

### Inconsistency: "verified" not in complete statuses
- Line 143: `check_orchestration_phase` checks `module_status not in ("complete", "done")` but `amoa_orchestration_status.py` (line 57) uses `COMPLETE_STATUSES = {"verified", "complete", "done"}`. A module with status "verified" would block stop here but count as complete in status display. **These should be consistent.**

### Design: `output_allow`/`output_block` call `sys.exit()` but callers also have return logic
- Lines 104-124: `check_plan_phase` has a `return False` after `output_block` which calls `sys.exit(2)`. The return is dead code. Same for `check_orchestration_phase` (line 178). Not a bug since `sys.exit` terminates, but the docstrings claim "returns True if blocked" which is misleading -- the function never returns when blocking.

### Missing: No `--project-root` argument
- Unlike `amoa_orchestration_status.py`, this script hardcodes `STATE_FILE_PATH` relative to CWD with no CLI option to specify project root.

---

## 4. amoa_poll_agent.py
**Status: ISSUES FOUND**

### Error: External dependency not declared in docstring
- Line 20: `import yaml` -- script uses PyYAML but docstring does not mention this. Contrast with scripts like `amoa_notify_agent.py` and `amoa_orchestrator_stop_check.py` which explicitly state "NO external dependencies -- Python 3.8+ stdlib only."

### Missing: `timedelta` imported but not documented
- Line 17: `from datetime import datetime, timezone, timedelta` -- `timedelta` is stdlib, fine, but worth noting the yaml dep.

### Inconsistency: State file location differs from JSON-based scripts
- Line 22: Uses `EXEC_STATE_FILE = Path(".claude/orchestrator-exec-phase.local.md")` (YAML frontmatter in markdown) while `amoa_orchestration_status.py` and `amoa_orchestrator_stop_check.py` use `.ai-maestro/orchestration-state.json`. These are two different state stores for the same orchestration data.

### Missing: `create_poll_message` first parameter unused
- Line 84: `def create_poll_message(_: str, poll_number: int)` -- first arg `_` (module_name) is explicitly unused. The function signature should either use it or remove it.

---

## 5. amoa_reassign_kanban_tasks.py
**Status: ISSUES FOUND**

### Stub function: `check_issue_has_open_pr` is a no-op
- Lines 103-124: The function body contains only `pass` inside the `if` block and always returns `False`. The comment says "Simple heuristic" but nothing is implemented. This is called in both dry-run and execution paths (lines 308, 347), meaning PR warnings are never generated.

### Dead code: `--project-id` and `--project-name` arguments are never used
- Lines 254-259: Both arguments are parsed but never referenced in the main logic. No filtering by project is implemented.

---

## 6. amoa_reassign_module.py
**Status: ISSUES FOUND**

### Error: External dependency not declared
- Line 20: `import yaml` without docstring noting the dependency (same pattern as poll_agent).

### Dead import: `uuid`
- Line 15: `import uuid` is imported and used (line 181), but this is fine -- it IS used.

### Inconsistency: `--type notification` vs `--type request`
- Line 97: `send_ai_maestro_message` uses `--type notification` but `amoa_verify_instructions.py` line 98 uses `--type request`. The `amoa_notify_agent.py` script only allows `request`, `info`, `status` -- "notification" is not a valid type per that script's choices (line 186).

---

## 7. amoa_register_agent.py
**Status: MINOR ISSUES**

### Error: External dependency not declared
- Line 17: `import yaml` without docstring noting the dependency.

### Missing: No duplicate session_name check
- `register_ai_agent` checks for duplicate `agent_id` but not duplicate `session_name`. Two agents could be registered pointing to the same session.

---

## 8. amoa_setup_orchestrator_loop.py
**Status: MINOR ISSUES**

### Inconsistency: Boolean args as strings
- Lines 116-127: `--check-tasks` and `--check-github` are string type with values "true"/"false" instead of using `action="store_true"`. This is unconventional and error-prone (any string including "false" will be truthy in Python boolean context if someone checks `if args.check_tasks`).

### Inconsistency: `--completion-promise` and `--task-file` default to `"null"` string
- Lines 99-110: Defaults are the string `"null"` rather than Python `None`. Logic checks against string `"null"` (lines 259, 261, 273, 281, 290) which works but is fragile and non-idiomatic.

### Missing: Uses `from typing import Optional` (line 39) but this is Python 3.10+ compatible anyway with `X | None`. Minor style inconsistency.

---

## 9. amoa_start_orchestration.py
**Status: MINOR ISSUES**

### Error: External dependency not declared
- Line 18: `import yaml` without docstring noting the dependency.

### Missing: No validation that modules exist in state
- Line 108: Reads `modules_total` from state but doesn't verify that `modules_status` list actually exists. If `approve-plan` didn't populate it, the script succeeds but the box display shows "0 modules".

---

## 10. amoa_sync_github_issues.py
**Status: CLEAN**
- Well-structured, proper error handling, correct JSON output format.
- Minor: `datetime` and `timezone` imported (line 49) -- `datetime` is used only for timestamp (line 547), which is fine.

---

## 11. amoa_sync_kanban.py
**Status: ISSUES FOUND**

### Error: External dependency not declared
- Line 23: `import yaml` without docstring noting the dependency.

### Inconsistency: Module list key differs
- Line 486: Uses `exec_data.get("modules", [])` but other scripts like `amoa_orchestration_status.py` use `modules_status` as the key. If the state file uses `modules_status`, this script will find no modules.

### Dead import: `cast` from typing
- Line 21: `from typing import Any, cast` -- `cast` is used (lines 165, 271) for type hints. This is fine but the `cast` at line 271 is `cast(str | None, item_id)` which is unnecessary since `item_id` is already `str | None`.

### Missing: `write_state_file` function defined but `body` variable from parse is discarded during fields/items fetch failure
- If `get_project_fields` fails, the function returns 1 without saving. But if it succeeds and sync happens, `write_state_file` is called (line 535) which rewrites the file -- potential for data loss if another process modified it between parse and write.

---

## 12. amoa_update_verification.py
**Status: CLEAN**
- Well-structured state machine with proper transition validation. Good docstrings. No external dependencies. Correct exit codes.

---

## 13. amoa_verify_instructions.py
**Status: MINOR ISSUES**

### Error: External dependency not declared
- Line 22: `import yaml` without docstring noting the dependency.

### Missing: Unreachable return at end of main
- Line 326: `return 1` after the if/elif chain. Since all 4 `args.action` values are covered by choices in argparse (line 293), this line is unreachable dead code.

---

## 14. amoa_download.py
**Status: MINOR ISSUES**

### Missing: `subparsers.required` not set
- Line 481: `subparsers = parser.add_subparsers(dest="command")` -- no `.required = True` set. If no subcommand is given, `args.command` is `None`, caught at line 528 (`if not args.command: parser.print_help(); return 1`). This works but in Python 3.7+ the default for `required` changed; explicitly setting it would be cleaner.

### Inconsistency: Storage root folder name `.eoa`
- Line 93: Uses `.eoa/received` as storage root. The "eoa" prefix doesn't match "amoa" naming convention used everywhere else. Likely a legacy naming issue.

### Redundant return
- Line 589: `return 0` at end of main is reached only if `args.command` is set but doesn't match any branch -- impossible since `args.command` must be one of the subparser names.

---

## 15. amoa_check_polling_due.py
**Status: ISSUES FOUND**

### Error: `yaml` imported inside function (lazy import)
- Line 60: `import yaml` inside `parse_frontmatter` -- handled gracefully with ImportError catch (line 64), which is good. But inconsistent with other scripts that import at top level and crash immediately.

### Bug: Timezone-naive comparison
- Line 102: `now = datetime.now()` creates a timezone-naive datetime. Lines 136-143 strip timezone info from parsed timestamps (`next_poll_due = next_poll_due.replace(tzinfo=None)`). This works only if the machine's local time matches UTC (since stored timestamps are UTC ISO format). On a non-UTC machine, poll intervals will be incorrectly calculated. Should use `datetime.now(timezone.utc)` or `datetime.utcnow()`.

### Missing: Hook output format inconsistency
- Output JSON has `"status": "ok"` key (line 243) but the blocking hook (`amoa_check_verification_status.py`) uses `"decision": "block"`. Since this is a reminder (always exit 0), the format difference is intentional but worth noting.

---

## 16. amoa_check_verification_status.py
**Status: ISSUES FOUND**

### Bug: Same timezone-naive comparison as check_polling_due
- Line from `datetime.now().isoformat()` at lines 197, 222 -- creates local timezone timestamps while stored data uses UTC. Minor since these are just for reporting, not comparison.

### Missing: `yaml` imported inside function (lazy import)
- Line 57: Same pattern as `check_polling_due.py` -- handles ImportError gracefully.

### Inconsistency: `main()` return type is `None` (line 173) but uses `sys.exit()`
- Other scripts return `int` from `main()` and call `sys.exit(main())`. This script calls `sys.exit()` directly inside `main()`. Works fine but inconsistent.

---

## Cross-Cutting Issues

### 1. Two state file formats in parallel
- **YAML frontmatter** (`.claude/orchestrator-exec-phase.local.md`): Used by poll_agent, reassign_module, register_agent, start_orchestration, sync_kanban, verify_instructions, check_polling_due, check_verification_status
- **JSON** (`.ai-maestro/orchestration-state.json`): Used by orchestration_status, orchestrator_stop_check, sync_github_issues
- **JSON** (`.ai-maestro/update-verification-state.json`): Used by update_verification

These parallel state stores can easily get out of sync. There's no migration or sync mechanism between them.

### 2. Duplicated `parse_frontmatter` / `write_state_file` functions
- Identical implementations copy-pasted across 7 scripts: poll_agent, reassign_module, register_agent, start_orchestration, sync_kanban, verify_instructions, check_polling_due, check_verification_status. Should be extracted to a shared module.

### 3. `yaml` dependency undeclared in 7 scripts
- Scripts using PyYAML: poll_agent, reassign_module, register_agent, start_orchestration, sync_kanban, verify_instructions (top-level import); check_polling_due, check_verification_status (lazy import). Only the lazy-import scripts handle ImportError gracefully.

### 4. Inconsistent `--type` values for AI Maestro messages
- `amoa_notify_agent.py` allows: `request`, `info`, `status`
- `amoa_reassign_module.py` sends: `notification` (invalid per notify_agent)
- `amoa_verify_instructions.py` sends: `request`
- `amoa_poll_agent.py` sends: `request`

### 5. Inconsistent module list key
- `amoa_sync_kanban.py` uses `data.get("modules", [])`
- All other scripts use `data.get("modules_status", [])`
- `amoa_orchestration_status.py` tries both with fallback

### 6. `check_issue_has_open_pr` in reassign_kanban_tasks.py is a stub
- Always returns False. Used in both dry-run and live execution paths.

---

## Summary Table

| Script | Severity | Issues |
|--------|----------|--------|
| amoa_notify_agent.py | CLEAN | None |
| amoa_orchestration_status.py | CLEAN | None |
| amoa_orchestrator_stop_check.py | LOW | "verified" not in complete statuses; dead return code; no --project-root |
| amoa_poll_agent.py | MEDIUM | Undeclared yaml dep; unused param; dual state store |
| amoa_reassign_kanban_tasks.py | HIGH | Stub function (check_issue_has_open_pr); dead args |
| amoa_reassign_module.py | MEDIUM | Undeclared yaml dep; invalid message type "notification" |
| amoa_register_agent.py | LOW | Undeclared yaml dep; no dup session check |
| amoa_setup_orchestrator_loop.py | LOW | String booleans; "null" string defaults |
| amoa_start_orchestration.py | LOW | Undeclared yaml dep; no module existence validation |
| amoa_sync_github_issues.py | CLEAN | None |
| amoa_sync_kanban.py | MEDIUM | Wrong modules key ("modules" vs "modules_status"); undeclared yaml dep |
| amoa_update_verification.py | CLEAN | None |
| amoa_verify_instructions.py | LOW | Undeclared yaml dep; unreachable return |
| amoa_download.py | LOW | ".eoa" naming inconsistency; subparsers.required not set |
| amoa_check_polling_due.py | MEDIUM | Timezone-naive comparison bug (wrong poll times on non-UTC machines) |
| amoa_check_verification_status.py | LOW | Inconsistent main() return pattern |
