# Audit Report: AMOA Scripts Batch 1 (15 scripts)
Generated: 2026-03-05

---

## 1. amoa_assign_module.py

**Obsolete:** None found.

**Errors:**
- L235: State file is written (assignments updated, module status changed) even if `send_ai_maestro_message` fails. If the write succeeds but the message fails, state shows "assigned" but agent never received the assignment. The state mutation (L226-232) happens before the message send attempt (L246), and the write (L255) happens unconditionally.

**Missing:**
- No `--json` output mode (inconsistent with other scripts that have it).
- No validation that `agent_type` is "ai" or "human" -- any string passes.

**Inconsistencies:**
- Uses `modules_status` key for modules, but `amoa_compile_handoff.py` uses `modules` key from the same state file. Module lookup will silently fail if state uses the other key.
- State file path is `.claude/orchestrator-exec-phase.local.md` (YAML frontmatter), while `amoa_check_orchestration_phase.py` and `amoa_compile_replacement_context.py` use `.ai-maestro/orchestration-state.json` (JSON). Two different state file formats and locations across the codebase.

---

## 2. amoa_check_orchestration_phase.py

**Obsolete:** None found.

**Errors:** None found. Well-structured script.

**Missing:** None.

**Inconsistencies:**
- State file is `.ai-maestro/orchestration-state.json` -- different from the `EXEC_STATE_FILE = .claude/orchestrator-exec-phase.local.md` used by scripts 1, 5, 6, 9, 15. These two groups of scripts may be looking at completely different state files.

---

## 3. amoa_check_orchestrator_status.py

**Obsolete:** None found.

**Errors:**
- L78-86 `check_claude_tasks()`: Returns hardcoded `(0, ["(Use TaskList to check Claude Tasks)"])`. This is a stub -- it always reports 0 pending Claude Tasks regardless of reality.
- L72: `value.isdigit()` does not handle negative numbers or floats in YAML frontmatter parsing. A value like `-1` or `3.14` will be treated as a string.

**Missing:**
- The custom YAML parser (L30-75) is fragile: does not handle nested dicts, lists, multi-line strings, or quoted strings containing colons. Values like `started_at: "2026-03-05T10:00:00Z"` would have the quotes stripped correctly, but `description: "key: value"` would be parsed incorrectly.
- No `--project-root` flag (inconsistent with check_orchestration_phase and check_plan_phase which have it).
- State file path is `.claude/orchestrator-loop.local.md` -- yet another distinct state file from scripts 1-2.

**Inconsistencies:**
- Uses a custom hand-rolled YAML parser while other scripts use PyYAML (`import yaml`). If PyYAML is available (it is, since other scripts import it), the hand-rolled parser is unnecessary and divergent.

---

## 4. amoa_check_plan_phase.py

**Obsolete:** None found.

**Errors:** None found. Clean implementation.

**Missing:** None.

**Inconsistencies:**
- Uses `.ai-maestro/orchestration-state.json` (same as script 2), which is correct. But script 2 checks `modules_status` first then falls back to `modules`, while this script checks `modules` first then `modules_status` then `module_list`. The fallback order is different.

---

## 5. amoa_check_remote_agents.py

**Obsolete:**
- L76: `del _agent_id, _poll_count` -- parameters are accepted just to be deleted. The function signature should drop them, or the function should use them (e.g., personalizing the poll message with agent name/poll count).

**Errors:**
- L214-219: Filter includes `pending_verification` as a "working" status, meaning agents that haven't been verified yet will be polled for progress -- but they shouldn't have started implementation.

**Missing:**
- No `--json` output mode.

**Inconsistencies:**
- Uses `.claude/orchestrator-exec-phase.local.md` with PyYAML (same group as script 1).

---

## 6. amoa_compile_handoff.py

**Obsolete:** None found.

**Errors:**
- L156-161 `get_module_from_state()`: Looks up modules under `data.get("modules", [])` key, but `amoa_assign_module.py` and others store them under `modules_status`. This function will likely return `None` most of the time.

**Missing:**
- No validation that the agent_id is registered.

**Inconsistencies:**
- Uses two different state file paths: `EXEC_STATE_FILE` (.claude/orchestrator-exec-phase.local.md) in `get_module_from_state()`, but the main handoff logic reads from the `design/` folder. Mixed data sources.

---

## 7. amoa_compile_replacement_context.py

**Obsolete:** None found.

**Errors:** None found. Solid implementation.

**Missing:** None significant.

**Inconsistencies:**
- Uses `.ai-maestro/orchestration-state.json` (JSON state group), while the replacement handoff generator (script 12) uses `.claude/orchestrator-exec-phase.local.md` (YAML state group). Two scripts for the same replacement workflow reading different state files.

---

## 8. amoa_confirm_replacement.py

**Obsolete:**
- L62: `EXEC_STATE_FILE` constant is defined but never used. Dead reference to the YAML-frontmatter state file.

**Errors:**
- **CRITICAL L619**: `args.skip_ecos_notify` -- attribute does not exist. The argparse flag is named `--skip-amcos-notify` (L566) which creates `args.skip_amcos_notify`. This will raise `AttributeError` at runtime every time.
- **CRITICAL L630**: `args.ecos_session` -- attribute does not exist. The argparse flag is named `--amcos-session` (L553) which creates `args.amcos_session`. Will raise `AttributeError`.
- L279-281: `registered_agents` is expected to be a list, but in the YAML state files used by other scripts, it's a dict with `ai_agents` and `human_developers` keys. Schema mismatch.

**Missing:**
- The function name `send_ecos_notification` references "ECOS" but the docstring and args reference "AMCOS". Naming inconsistency throughout.

**Inconsistencies:**
- Uses `.ai-maestro/orchestration-state.json` (JSON group) for primary state, and defines but never uses the YAML state file constant.

---

## 9. amoa_create_module_issues.py

**Obsolete:** None found.

**Errors:**
- L139-161 `ensure_labels_exist()`: The check `gh label list --search <label>` always returns 0 even if the label doesn't exist (it returns an empty list). So the function always thinks labels exist and never creates them. The logic should parse the JSON output and check if the label name appears.

**Missing:**
- No `text=True` parameter on `subprocess.run` in `gh_command` -- wait, it's there. OK.

**Inconsistencies:**
- Uses `.claude/orchestrator-exec-phase.local.md` and looks up modules under `exec_data.get("modules", [])`, while `amoa_assign_module.py` uses `modules_status`. Key mismatch.

---

## 10. amoa_design_search.py

**Obsolete:** None found.

**Errors:**
- L84: `datetime.fromtimestamp(stat.st_mtime)` creates a naive (timezone-unaware) datetime. Should use `datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc)` for consistency with other scripts.

**Missing:**
- No error handling if `file_path.stat()` fails (e.g., broken symlink).
- `search_index()` returns raw dicts from the YAML index, which have different keys than `extract_document_info()` output. Callers mixing index results with filesystem results get inconsistent schemas.

**Inconsistencies:**
- `DOC_TYPES` patterns use `requirements/*/specs` etc., but `search_by_keyword` uses `root.glob(f"{pattern}/**/*.md")`. The `*` in `requirements/*/specs` already matches one directory level, so `**/*.md` would match nested files but not files directly in `specs/`. For `requirements/shared/specs/auth-core.md`, the glob `requirements/*/specs/**/*.md` would NOT match because `**/*.md` requires at least one subdirectory. Should be `requirements/*/specs/*.md` or the glob should include the directory itself.

---

## 11. amoa_file_tracker.py

**Obsolete:** None found.

**Errors:** None found.

**Missing:**
- No output to stdout -- as a PostToolUse hook this is correct, but there's no way for the orchestrator to query tracked files (no CLI subcommand to list/query).

**Inconsistencies:** None significant. Clean hook script.

---

## 12. amoa_generate_replacement_handoff.py

**Obsolete:** None found.

**Errors:**
- L567: `--include-tasks` with `default=True` and `action="store_true"` means the flag does nothing -- it's always True. Same for `--include-context` at L571. These args are accepted but the `action="store_true"` with `default=True` means passing them changes nothing, and there's no `--no-include-tasks` to turn them off.

**Missing:**
- No `--project-root` flag (the state file path is hardcoded relative to cwd).

**Inconsistencies:**
- Uses `.claude/orchestrator-exec-phase.local.md` (YAML group), while `amoa_compile_replacement_context.py` (script 7) doing the same job uses `.ai-maestro/orchestration-state.json` (JSON group).
- Has two YAML parsers: `parse_yaml_frontmatter()` (manual, 100+ lines) and `try_parse_yaml_with_pyyaml()` which tries PyYAML first. The manual parser is duplicated effort since PyYAML is available throughout the codebase.

---

## 13. amoa_init_design_folders.py

**Obsolete:** None found.

**Errors:** None found.

**Missing:**
- `write_json_file()` (L226) is defined but never called. Dead code.

**Inconsistencies:** None significant.

---

## 14. amoa_kanban_manager.py

**Obsolete:**
- L28: `GITHUB_TOKEN` is read from env but never used anywhere in the script. All GitHub operations go through `gh` CLI which handles auth internally.
- L48: `CACHE_DIR` is defined but never used.

**Errors:**
- L56-65 `run_gh_command()`: Returns `tuple[int, str, str]` (returncode, stdout, stderr), but callers inconsistently destructure it. Some callers (L130, L408, L429) correctly use 3-tuple, but `check_gh_project_scopes()` (L67) uses it correctly too. OK on inspection.
- L92-105 `load_team_registry()`: Reads from `repo_path / ".ai-maestro" / "team-registry.json"` but falls back to `Path.cwd()`. If `repo_path` is None and cwd has no team registry, raises `FileNotFoundError` with no user-friendly message before the exception.

**Missing:**
- No `sync-from-github` subcommand implementation -- it's listed in the docstring usage but never defined in the subparsers. Running `python amoa_kanban_manager.py sync-from-github` will fail with an argparse error.
- `cast` imported (L26) but never used.

**Inconsistencies:**
- Uses `GITHUB_OWNER` and `GITHUB_REPO` env vars for `--repo` flags, but if `GITHUB_REPO` is empty string (default), all `gh` commands with `--repo` will fail with `Emasoft/` as the repo identifier.

---

## 15. amoa_modify_module.py

**Obsolete:** None found.

**Errors:**
- L304-310: When `args.action == "modify"`, the priority arg defaults to `"medium"`. Line 310: `args.priority if args.priority != "medium" else None` means if the user explicitly wants to SET priority to medium, it's ignored (treated as None/no change). This is a logic bug.
- L90: `labels = f"module,priority-{priority},status-todo"` passes all labels as a single comma-separated string to `--label`. The `gh issue create --label` flag expects separate `--label` flags for each label, or a comma-separated list (which `gh` does support). This works by accident because `gh` accepts comma-separated labels, but it's fragile.

**Missing:**
- No `--json` output mode (inconsistent with other scripts).
- `re` is imported but the `normalize_id` function could use a simpler approach. Not a bug, just noted.

**Inconsistencies:**
- Uses `modules_status` key, while `amoa_compile_handoff.py` and `amoa_create_module_issues.py` use `modules` key.

---

## Cross-Cutting Issues

### 1. State File Fragmentation (CRITICAL)
Two completely separate state file systems exist:
- **Group A** (YAML frontmatter): `.claude/orchestrator-exec-phase.local.md` -- used by scripts 1, 5, 6, 9, 12, 15
- **Group B** (JSON): `.ai-maestro/orchestration-state.json` -- used by scripts 2, 4, 7, 8
- **Group C** (YAML frontmatter): `.claude/orchestrator-loop.local.md` -- used by script 3

These groups use different formats, different paths, and different key names for the same data (e.g., `modules` vs `modules_status`). There is no synchronization between them.

### 2. Module Key Inconsistency (CRITICAL)
- Scripts using `modules_status`: 1 (assign), 5 (check_remote), 7 (compile_replacement_context), 12 (generate_replacement_handoff), 15 (modify)
- Scripts using `modules`: 6 (compile_handoff), 9 (create_module_issues)
- Scripts checking both with different fallback order: 2 (check_orchestration), 4 (check_plan)

### 3. Duplicated `parse_frontmatter()` Function
Scripts 1, 5, 6, 9, 10, 15 all contain identical copies of `parse_frontmatter()`. Should be in a shared utility module.

### 4. Duplicated `write_state_file()` Function
Scripts 1, 5, 9, 15 contain identical copies.

### 5. No Shared Utility Module
Common operations (YAML frontmatter parsing, state file I/O, gh CLI wrappers, AI Maestro messaging) are copy-pasted across scripts instead of imported from a shared module.

### 6. Missing `--json` Output Mode
Scripts 1, 3, 5, 12, 15 lack `--json` output while scripts 2, 4, 6, 8, 9, 10, 13, 14 have it. No consistent contract for machine-readable output.

### 7. Runtime Crash Bugs
- **amoa_confirm_replacement.py L619**: `args.skip_ecos_notify` does not exist (should be `args.skip_amcos_notify`)
- **amoa_confirm_replacement.py L630**: `args.ecos_session` does not exist (should be `args.amcos_session`)
These will crash at runtime every time the script is called without `--skip-amcos-notify`.
