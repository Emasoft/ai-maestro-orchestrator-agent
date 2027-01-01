# Audit: Remaining AMOA Scripts (10-Point Checklist)

**Date**: 2026-03-06
**Scope**: All non-validation scripts in `scripts/` NOT covered by the report_writer integration audit.
**Excluded**: 9 previously audited scripts, `amoa_stop_check/` package, all `validate_*.py` files.
**Scripts Audited**: 30

---

## Checklist Legend

| # | Check | Description |
|---|-------|-------------|
| 1 | Syntax | `ast.parse()` validity |
| 2 | Dead imports | Unused imports |
| 3 | Dead code | Unreachable/unused functions or variables |
| 4 | Hardcoded paths | Hardcoded URLs, usernames, paths that should be env vars |
| 5 | Wrong attributes | Accessing non-existent dict keys or object attributes |
| 6 | Module key inconsistency | `modules` vs `modules_status` vs `module_list` |
| 7 | Missing error handling | Bare subprocess calls, unhandled exceptions |
| 8 | Timezone-naive datetime | `datetime.now()` without `timezone.utc` |
| 9 | String booleans | `"true"`/`"false"` instead of `True`/`False` |
| 10 | Non-existent file refs | References to files that don't exist |

---

## Summary Table

| Script | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | Issues |
|--------|---|---|---|---|---|---|---|---|---|-----|--------|
| amoa_assign_module.py | OK | OK | OK | OK | OK | OK | OK | OK | OK | OK | 0 |
| amoa_check_orchestration_phase.py | OK | OK | OK | OK | OK | OK | OK | OK | OK | OK | 0 |
| amoa_check_plan_phase.py | OK | OK | OK | OK | OK | **F** | OK | OK | OK | OK | 1 |
| amoa_check_polling_due.py | OK | OK | OK | OK | OK | OK | OK | **F** | OK | OK | 1 |
| amoa_check_remote_agents.py | OK | OK | OK | OK | OK | OK | OK | OK | OK | OK | 0 |
| amoa_check_verification_status.py | OK | OK | OK | OK | OK | OK | OK | **F** | OK | OK | 1 |
| amoa_compile_handoff.py | OK | OK | OK | OK | OK | **F** | OK | OK | OK | OK | 1 |
| amoa_compile_replacement_context.py | OK | OK | OK | OK | OK | OK | OK | OK | OK | OK | 0 |
| amoa_confirm_replacement.py | OK | OK | OK | **F** | **F** | OK | OK | OK | OK | OK | 2 |
| amoa_design_search.py | OK | OK | OK | OK | OK | OK | OK | **F** | OK | OK | 1 |
| amoa_download.py | OK | OK | OK | OK | OK | OK | OK | OK | OK | OK | 0 |
| amoa_file_tracker.py | OK | OK | OK | OK | OK | OK | OK | OK | OK | OK | 0 |
| amoa_generate_replacement_handoff.py | OK | OK | OK | OK | OK | OK | OK | OK | OK | OK | 0 |
| amoa_kanban_manager.py | OK | OK | **F** | **F** | OK | OK | **F** | OK | OK | OK | 3 |
| amoa_modify_module.py | OK | OK | OK | OK | OK | OK | OK | OK | OK | OK | 0 |
| amoa_notify_agent.py | OK | OK | OK | OK | OK | OK | OK | OK | OK | OK | 0 |
| amoa_orchestration_status.py | OK | OK | OK | OK | OK | OK | OK | OK | OK | OK | 0 |
| amoa_orchestrator_stop_check.py | OK | OK | OK | OK | OK | OK | **F** | OK | OK | OK | 1 |
| amoa_reassign_kanban_tasks.py | OK | OK | OK | OK | OK | OK | OK | OK | OK | OK | 0 |
| amoa_reassign_module.py | OK | OK | OK | OK | OK | OK | OK | OK | OK | OK | 0 |
| amoa_register_agent.py | OK | OK | OK | OK | OK | OK | OK | OK | OK | OK | 0 |
| amoa_start_orchestration.py | OK | OK | OK | OK | OK | OK | OK | OK | OK | OK | 0 |
| amoa_sync_github_issues.py | OK | OK | OK | OK | OK | OK | OK | OK | OK | OK | 0 |
| amoa_sync_kanban.py | OK | OK | OK | OK | OK | OK | OK | OK | OK | OK | 0 |
| bump_version.py | OK | OK | OK | OK | OK | N/A | OK | OK | OK | OK | 0 |
| gh-project-add-columns.py | OK | OK | OK | **F** | OK | N/A | OK | OK | OK | OK | 1 |
| pre-push-hook.py | OK | OK | OK | OK | OK | N/A | OK | OK | OK | OK | 0 |
| sync_cpv_validators.py | OK | OK | OK | **F** | OK | N/A | OK | OK | OK | OK | 1 |
| shared/report_writer.py | OK | OK | OK | OK | OK | N/A | OK | OK | OK | OK | 0 |
| shared/thresholds.py | OK | OK | OK | OK | OK | N/A | OK | OK | OK | OK | 0 |

**Total issues found: 12 across 9 scripts. 21 scripts are clean.**

---

## Non-Existent Scripts (from user's list)

These 4 scripts were listed but do not exist in `scripts/`:
- `amoa_add_module.py` (functionality is in `amoa_modify_module.py --action add`)
- `amoa_cancel_orchestrator.py`
- `amoa_prioritize_module.py`
- `amoa_remove_module.py` (functionality is in `amoa_modify_module.py --action remove`)

## Extra Scripts Found (not in user's list)

These 6 scripts exist but were not in the user's original list:
- `amoa_check_polling_due.py`
- `amoa_check_remote_agents.py`
- `amoa_design_search.py`
- `amoa_file_tracker.py`
- `amoa_generate_replacement_handoff.py`
- `amoa_start_orchestration.py`

---

## Detailed Findings

### CHECK 1: Syntax Validity
**All 30 scripts pass `ast.parse()`.** No syntax errors found.

---

### CHECK 2: Dead Imports
**No dead imports found across any script.** All imports are used.

---

### CHECK 3: Dead Code

**amoa_kanban_manager.py (line ~50)**
- `CACHE_DIR` is defined (`Path(".cache/kanban")`) but never referenced anywhere in the script.
- Severity: LOW - unused constant, no runtime impact.

---

### CHECK 4: Hardcoded Paths/Values

**amoa_confirm_replacement.py (line ~38)**
- `AIMAESTRO_API = "http://localhost:23000"` - hardcoded API URL.
- Should use `os.environ.get("AIMAESTRO_API", "http://localhost:23000")` like `amoa_notify_agent.py` does.

**amoa_confirm_replacement.py (line ~39)**
- `DEFAULT_AMCOS_SESSION = "amcos-controller"` - hardcoded session name.
- Minor: acceptable as a default, but differs from how other scripts handle this.

**amoa_kanban_manager.py (line ~30)**
- `GITHUB_OWNER = "Emasoft"` - hardcoded GitHub owner.
- Should use `os.environ.get("GITHUB_OWNER", "Emasoft")` for portability.

**gh-project-add-columns.py (line 87)**
- `os.environ.get("GITHUB_OWNER", "Emasoft")` - uses env var with "Emasoft" fallback.
- This is the CORRECT pattern. Noted for comparison only.

**sync_cpv_validators.py (line 17)**
- `REPO = "Emasoft/claude-plugins-validation"` - hardcoded repo name.
- Should use env var for portability if this script is intended to be reusable.

---

### CHECK 5: Wrong Attribute Names

**amoa_confirm_replacement.py**
- Function `send_ecos_notification` (name says "ecos") but docstring says "AMCOS notification".
- This is a naming mismatch, not a runtime bug, but confusing for maintenance.

---

### CHECK 6: Module Key Inconsistency

**amoa_check_plan_phase.py**
- Checks THREE different keys: `modules`, `modules_status`, AND `module_list`.
- Using `module_list` (line ~160) is unique to this script. No other script uses this key.
- Risk: If the state file only has `modules_status`, the `module_list` check is dead code.

**amoa_compile_handoff.py (line ~156)**
- Uses `data.get("modules", [])` without fallback to `modules_status`.
- Inconsistent with most other scripts that check `modules_status` first.
- Risk: If the state file uses `modules_status` (which is the execution-phase key), this script will find an empty list.

**Scripts with CORRECT handling** (check both keys):
- `amoa_check_orchestration_phase.py` - checks both `modules_status` and `modules`
- `amoa_orchestration_status.py` - checks both
- `amoa_sync_kanban.py` - checks both with fallback

**Scripts using only `modules_status`** (correct for execution phase):
- `amoa_assign_module.py`
- `amoa_compile_replacement_context.py`
- `amoa_modify_module.py`
- `amoa_orchestrator_stop_check.py`
- `amoa_reassign_module.py`

---

### CHECK 7: Missing Error Handling

**amoa_kanban_manager.py**
- `run_gh_command` function calls `subprocess.run()` without a `timeout` parameter.
- All other scripts that use subprocess set `timeout=30`.
- Risk: If `gh` hangs, the script hangs indefinitely.

**amoa_orchestrator_stop_check.py**
- Uses `sys.exit()` inside helper functions (not `main()`).
- Non-standard control flow. Not a bug, but makes the code harder to test and reason about.
- Helper functions should return values and let `main()` call `sys.exit()`.

---

### CHECK 8: Timezone-Naive Datetime (BUGS)

**amoa_check_polling_due.py (line 246)**
```python
"timestamp": datetime.now().isoformat(),
```
- BUG: Uses `datetime.now()` (naive) instead of `datetime.now(timezone.utc)`.
- The script imports `timezone` and uses it elsewhere, so this is an oversight.
- Additionally, lines 138 and 143 strip `tzinfo` from parsed timestamps (`replace(tzinfo=None)`), creating naive datetimes that are then compared with `now` (also naive via UTC). This works but is fragile and loses timezone information.

**amoa_check_verification_status.py (lines 196, 222)**
```python
"timestamp": datetime.now().isoformat(),
```
- BUG: Same issue. Imports `timezone` from `datetime` but uses `datetime.now()` without it in `main()`.
- Two occurrences: line 196 (overdue result) and line 222 (normal result).

**amoa_design_search.py (line 84)**
```python
datetime.fromtimestamp(stat.st_mtime)
```
- BUG: Uses `datetime.fromtimestamp()` which returns a naive local-time datetime.
- Should use `datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc)`.
- The script does not import `timezone` at all.

---

### CHECK 9: String Booleans
**No string boolean issues found.** All scripts use proper Python `True`/`False`.

---

### CHECK 10: References to Non-Existent Files
**No issues found.** All file references use Path objects with existence checks or are dynamically constructed from state data.

---

## Recommendations (Priority Order)

### HIGH Priority (Bugs)
1. **Fix timezone-naive `datetime.now()` in 3 scripts**:
   - `amoa_check_polling_due.py:246` - change to `datetime.now(timezone.utc).isoformat()`
   - `amoa_check_verification_status.py:196,222` - change to `datetime.now(timezone.utc).isoformat()`
   - `amoa_design_search.py:84` - add `from datetime import timezone` and use `datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc)`

### MEDIUM Priority (Consistency)
2. **Fix module key inconsistency in `amoa_compile_handoff.py`**:
   - Change `data.get("modules", [])` to check `modules_status` first with `modules` fallback.
3. **Remove `module_list` key check in `amoa_check_plan_phase.py`** or document why it exists.
4. **Add `timeout=30` to `subprocess.run()` in `amoa_kanban_manager.py`**.
5. **Use env var for `AIMAESTRO_API` in `amoa_confirm_replacement.py`** (match `amoa_notify_agent.py` pattern).
6. **Use env var for `GITHUB_OWNER` in `amoa_kanban_manager.py`** (match `gh-project-add-columns.py` pattern).

### LOW Priority (Cleanup)
7. **Remove unused `CACHE_DIR` in `amoa_kanban_manager.py`**.
8. **Rename `send_ecos_notification` to `send_amcos_notification` in `amoa_confirm_replacement.py`**.
9. **Refactor `sys.exit()` calls out of helper functions in `amoa_orchestrator_stop_check.py`**.
10. **Use env var for `REPO` in `sync_cpv_validators.py`** if reuse is intended.
