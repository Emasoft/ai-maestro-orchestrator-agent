# Audit: scripts/amoa_stop_check/ Package

**Date:** 2026-03-05
**Files audited:** __init__.py, main.py, lock.py, phase.py, tasks.py, utils.py + standalone amoa_orchestrator_stop_check.py

---

## 1. conservative_block_exit() Behavior (utils.py:265-306)

**Finding: EXIT CODE 0 WITH "block" DECISION IS CORRECT.**

Claude Code Stop hooks use the **JSON `decision` field** in stdout to determine behavior, not exit codes. The function:
- Prints `{"decision": "block", "reason": ..., "systemMessage": ...}` to stdout
- Exits with code 0

This is the correct pattern. Exit code 0 means "hook executed successfully." The `decision: "block"` in the JSON payload is what tells Claude Code to block the stop. A non-zero exit code would indicate the hook itself failed, not that the stop should be blocked.

**Note:** The standalone `amoa_orchestrator_stop_check.py` uses exit code 2 to signal blocking -- this is a DIFFERENT convention and is NOT used by hooks.json. See finding #6.

---

## 2. Dead Code

### 2.1 CRITICAL_ERROR_OCCURRED (main.py:55, 278)

**DEAD CODE.** The global `CRITICAL_ERROR_OCCURRED` is initialized to `False` on line 55 and checked on line 278 (`if CRITICAL_ERROR_OCCURRED:`), but it is **never set to `True` anywhere** in the entire package. The `critical()` function in utils.py explicitly does NOT set any global flags (see docstring line 165-166). This means the conservative block on line 279 is unreachable.

### 2.2 safe_json_field() (utils.py:180-203)

**DEAD CODE.** Exported in `__init__.py` and listed in `__all__`, but **never called** by any module within the package. It was likely used in an earlier version where JSON was parsed differently.

### 2.3 LOCK_FILE Duplication (lock.py:24 vs utils.py:39)

`LOCK_FILE` is defined in BOTH `utils.py` (line 39) and `lock.py` (line 24) with the same value `".claude/orchestrator-hook.lock"`. The `lock.py` module imports from `utils.py` but uses its own local constant. The `__init__.py` exports the one from `utils.py`. This is not broken but is a maintenance risk -- if one is changed, the other won't be.

### 2.4 PLAN_PHASE_STATE_FILE / EXEC_PHASE_STATE_FILE Duplication

Same pattern: defined in both `utils.py` (lines 35-36) and `phase.py` (lines 29-30). The `phase.py` module uses its own local copies. Not broken, but divergence-prone.

### 2.5 MAX_RETRIES Duplication (tasks.py:24 vs utils.py:52)

`MAX_RETRIES = 3` is defined in both `utils.py` and `tasks.py`. The `tasks.py` module has a comment "must match main script" but imports from `utils.py` already provide it. The `tasks.py` local constant is used only in the `check_github_projects` error message (line 171), while the `retry_command` function in utils.py uses its own `MAX_RETRIES`. Not a bug currently but could diverge.

### 2.6 hook_input (main.py:108)

The `hook_input` dict is parsed from stdin but only `transcript_path` is extracted from it (line 224). No other fields are used. The stdin reading/parsing is correct but the input is largely unused.

---

## 3. Logic Errors

### 3.1 Race Condition in lock.py: Non-Atomic Lock Acquisition (lock.py:67-109)

**MODERATE RISK.** Between checking if the lock file exists (line 69), removing it (line 97), and creating a new one (line 104), another process could create its own lock file. The window is small but real. Two concurrent hook invocations could both:
1. See lock held by dead process
2. Both remove the stale lock
3. Both create new locks (second write overwrites first silently)
4. Both proceed, defeating the lock's purpose

**Mitigation:** This is acceptable for a stop hook that runs briefly and infrequently. The consequence (two hook checks running simultaneously) is low-impact since they only read state files and produce stdout output.

### 3.2 check_todo_list() Uses Naive Regex (tasks.py:286)

The `check_todo_list()` function uses a simple regex `r'"todos":\s*\[[^\]]*\]'` which WILL FAIL if any todo item's text contains a `]` character. Meanwhile, `check_claude_tasks()` (same file, lines 56-101) uses a proper balanced-bracket parser for the same data. This means:
- `check_claude_tasks()` correctly handles `]` in task subjects
- `check_todo_list()` silently truncates or fails to parse the same data

Both functions parse the same transcript for `"todos":` arrays. They appear to be **redundant** -- they both look for pending/in-progress items in the same todos arrays. The only difference is `check_claude_tasks` returns samples while `check_todo_list` returns just a count. This means pending tasks could be **double-counted** in `main.py` (lines 238-266).

### 3.3 check_completion_signals() Regex Is Too Greedy (phase.py:673)

```python
assistant_messages = re.findall(r'"role":\s*"assistant".*', content)
```

This matches from `"role": "assistant"` to end of line. It does NOT capture the actual message content -- just the line containing the role field. Then line 682 searches for `"text":` within that single line, which will only work if role and text happen to be on the same line. In real transcript JSON (pretty-printed or minified differently), this could miss completion signals entirely.

### 3.4 Iteration Escalation Prints Raw Text to Stdout (main.py:205-220)

When iteration threshold is reached, the code does `print(f"""ORCHESTRATOR ESCALATION...""")` which writes to **stdout**. Since Claude Code reads stdout as JSON, this raw text will corrupt the JSON output that follows later (line 486). The escalation message should go to stderr or be included in the JSON output structure.

**SEVERITY: HIGH.** When `iteration >= max_iterations` AND there are pending tasks, the stdout will contain raw text followed by JSON, which Claude Code cannot parse.

---

## 4. Consistency: JSON Output Schema

All output paths produce JSON with `{"decision": "block", "reason": ..., "systemMessage": ...}` except:

| Output Path | Schema | Issue |
|---|---|---|
| `build_phase_block_prompt()` | `{decision, reason, systemMessage}` | OK |
| `build_verification_block_prompt()` | `{decision, reason, continue, systemMessage}` | Extra `continue: True` field |
| `build_config_feedback_block_prompt()` | `{decision, reason, continue, systemMessage}` | Extra `continue: True` field |
| `conservative_block_exit()` | `{decision, reason, systemMessage}` | OK |
| Verification mode blocks (main.py) | `{decision, reason, systemMessage}` | OK |
| Task pending blocks (main.py) | `{decision, reason, systemMessage}` | OK |
| **Escalation threshold** (main.py:205) | **RAW TEXT to stdout** | **BUG** (see 3.4) |

The `continue: True` field in verification/config prompts is non-standard. Claude Code hooks expect `decision`, `reason`, and optionally `systemMessage`. The extra `continue` field is harmless (ignored by Claude Code) but inconsistent with other outputs.

---

## 5. Unused Imports

None found. All imports in each module are used.

---

## 6. Standalone amoa_orchestrator_stop_check.py

**STATUS: LEGACY / DIFFERENT SYSTEM**

This is NOT dead code but serves a **different purpose** from the `amoa_stop_check/` package:

| Aspect | amoa_stop_check/ (package) | amoa_orchestrator_stop_check.py (standalone) |
|---|---|---|
| **Used by** | hooks.json (Claude Code Stop hook) | Referenced in skill docs; has unit tests |
| **State file** | `.claude/orchestrator-loop.local.md` (YAML frontmatter) | `.ai-maestro/orchestration-state.json` (pure JSON) |
| **Exit codes** | Always 0 (uses JSON decision field) | 0=allow, 2=block |
| **Blocking mechanism** | JSON `{"decision": "block"}` to stdout | JSON to stdout + exit code 2 |
| **Complexity** | Full task checking, verification loops, multi-source | Simple phase/module check only |

The standalone script reads from `.ai-maestro/orchestration-state.json` (a different state file format entirely), uses exit code 2 for blocking (which is the Claude Code convention for some hook types), and has its own unit tests at `tests/unit/test_amoa_orchestrator_stop_check.py`.

**Verdict:** The standalone script appears to be the **original/simpler version** for a different state management system (`.ai-maestro/` JSON-based) while the package is the **newer/comprehensive version** for the `.claude/` YAML-frontmatter-based system. Both may be needed if both state systems coexist, but the skill documentation has NOT been updated to reference the package -- all docs still point to the standalone script.

---

## Summary of Issues by Severity

| # | Severity | Issue | Location |
|---|---|---|---|
| 3.4 | **HIGH** | Escalation prints raw text to stdout, corrupting JSON | main.py:205-220 |
| 3.2 | **MEDIUM** | check_todo_list() has naive regex + double-counts with check_claude_tasks() | tasks.py:286 |
| 2.1 | **MEDIUM** | CRITICAL_ERROR_OCCURRED never set, dead code path | main.py:55,278 |
| 3.3 | **MEDIUM** | check_completion_signals() regex unlikely to match real transcripts | phase.py:673 |
| 2.3/2.4/2.5 | **LOW** | Constant duplication across modules (LOCK_FILE, state files, MAX_RETRIES) | lock.py, phase.py, tasks.py |
| 2.2 | **LOW** | safe_json_field() never called | utils.py:180 |
| 3.1 | **LOW** | Non-atomic lock acquisition (acceptable for use case) | lock.py:67-109 |
| 4 | **LOW** | Inconsistent JSON schemas (extra `continue` field) | phase.py |
| 6 | **INFO** | Skill docs reference standalone script, not package | docs throughout |
