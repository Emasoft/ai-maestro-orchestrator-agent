# CC 2.1.247/248 hook stdout audit — Stop (amoa_stop_check) + PostToolUse (amoa_file_tracker.py)

Context: CC 2.1.248 turns a malformed `{...}`-looking stdout object into a HARD hook error
(previously silently degraded to plain text). 2.1.247 removed unbounded-memory-growth /
prompt-overflow risk from huge hook stdout. This audit traces every stdout write path in both
hooks and their imported modules.

## 1. amoa_file_tracker.py (PostToolUse hook)

**Verdict: OK — no stdout writes at all.**

- Reads stdin JSON (`main()` line 94-101); on empty stdin or `json.JSONDecodeError` returns 0
  silently — no stdout emitted either way. OK.
- Only tracked tools `Edit`/`Write` (line 111) are processed; `track_file()` → `save_tracking_data()`
  writes an atomic tmp-file+`.replace()` to `.claude/orchestrator/modified_files.json`, never to
  stdout.
- The single `print(...)` in the whole file is at `save_tracking_data` line 65, directed to
  `sys.stderr` on `OSError` — not stdout. OK.
- No `json.dump`/`json.dumps` targets stdout anywhere in this file.

Nothing in this hook can trip the 2.1.248 stdout-JSON-parse error or the 2.1.247
unbounded-output guard — it is a pure stderr/exit-code hook.

## 2. amoa_stop_check package (Stop hook)

Grepped `print(` across `phase.py`, `tasks.py`, `lock.py`, `__init__.py` — **zero matches** in
all four. Every log helper (`info`/`debug`/`warn`/`error`/`critical` in `utils.py`) writes to the
log FILE (`log()`, `utils.py:97-119`) and, for warn/error/critical, additionally to
`sys.stderr` (`utils.py:148,158,171`) — never stdout. So the only stdout-producing files are
`main.py` and `utils.py::conservative_block_exit`.

### main.py — stdout write sites (all via `print(json.dumps(output, indent=2))`)

| Line | Path | Source dict | Verdict |
|---|---|---|---|
| 134 | Plan-phase block | `build_phase_block_prompt("plan", plan_reason)` (phase.py:551-555 → `{"decision","reason","systemMessage"}`, all `str`) | OK — `json.dumps`, valid schema keys |
| 144 | Orchestration-phase block | `build_phase_block_prompt("orchestration", orch_reason)` — same shape | OK |
| 154 | Verification block | `build_verification_block_prompt(verification_reason)` (phase.py:594-598 → `{"decision","reason","continue":True,"systemMessage"}`) | OK — `continue` is valid bool, real Stop-hook common field |
| 164 | Config-feedback block | `build_config_feedback_block_prompt(config_reason)` (phase.py:638-642 → same 4-key shape) | OK |
| 339 | Verification-mode entry (loop 1/4) | inline dict `{"decision":"block","reason":verification_prompt,"systemMessage":system_msg}` (main.py:333-337) | OK — `json.dumps`, plain str values |
| 413 | Verification-mode continue (loop N/4) | inline dict, same 3-key shape (main.py:407-411) | OK |
| 480 | Normal continuation block | inline dict `{"decision":"block","reason":prompt,"systemMessage":system_msg}` (main.py:478) | OK |

All 7 stdout sites go through `json.dumps(...)` — no hand-built JSON strings, no manual
f-string concatenation of braces, no stray literal `{` in a plain-text message that isn't
already inside a `json.dumps` call. Keys used across all sites: `decision`, `reason`,
`continue`, `systemMessage` — all real Claude Code Stop-hook fields (no invented schema keys
found).

**Non-stdout print sites in main.py (confirmed correctly targeted, not a risk under this
audit but verified to rule out a stdout leak):** line 217 (iteration-threshold escalation
message, `file=sys.stderr`), line 356-359 (verification-complete message, `file=sys.stderr`),
line 421-424 (all-verification-loops-done message, `file=sys.stderr`). All three are
plain-text and explicitly `file=sys.stderr` — correctly excluded from stdout.

### utils.py — stdout write site

| Line | Path | Verdict |
|---|---|---|
| 304 | `conservative_block_exit()` → `print(json.dumps(output, indent=2))`; `output = {"decision":"block","reason":prompt,"systemMessage":system_msg}` (utils.py:302) | OK — `json.dumps`, valid schema, `reason` is a bounded fixed-template string interpolating only the caller's `reason` arg (itself bounded — see below) |

`ensure_claude_dir()` prints `"CRITICAL: Cannot create .claude directory"` to `sys.stderr`
(utils.py:70) — not stdout, out of scope but verified clean.

### Exception path (main.py:486-491, `if __name__ == "__main__":`)

```python
try:
    sys.exit(main())
except Exception as e:
    critical(f"Unhandled exception: {e}")
    fail_safe_exit(f"Unhandled exception: {e}")
```

`critical()` and `fail_safe_exit()` both write only to the log file and `sys.stderr`
(`utils.py:161-171`, `247-261`) — **no traceback and no stdout write** on an unhandled
exception. No bare Python traceback can leak to stdout here (the outer `try/except Exception`
catches everything `main()` raises before the interpreter's own default traceback printer would
fire). OK.

## 3. Unbounded-output risk (2.1.247 concern) — checked every `reason`/`systemMessage` source

All seven JSON-emitting stdout sites carry `reason`/`systemMessage` values built from **fixed
docstring-length templates** interpolating small, explicitly bounded fragments:

- `check_claude_tasks` caps samples to `pending_tasks[:2]` (tasks.py:121).
- `check_github_projects` caps to `data.get("tasks", [])[:2]` (tasks.py:179).
- `check_task_file` caps to `(pending_lines + in_progress_lines)[:2]` (tasks.py:248).
- `main.py:443` re-caps the merged `sample_tasks[:5]` before building `tasks_preview`.
- `check_all_verifications` / `check_config_feedback_requests` (phase.py:308-397, 417-480)
  build `incomplete`/`unresolved` lists from a small, self-managed YAML state file
  (`orchestrator-exec-phase.local.md`) — bounded by the number of live agent assignments, not
  by any external/attacker-controlled or arbitrarily-large input (no whole-log or whole-file
  dump anywhere in either module).
- No path in either hook does `f.read()` of an arbitrarily large file and echoes it into a
  stdout JSON field, and no path dumps a whole transcript, whole log, or whole list without a
  `[:2]`/`[:5]` cap first.

**No unbounded-output path found in either hook.**

## 4. Partial-write risk

Every stdout write is a single `print(json.dumps(...))` call producing one bounded string
(no streaming/chunked writes, no `sys.stdout.write` loop). No partial-write risk identified.

## Summary

| File | Stdout sites | Verdict |
|---|---|---|
| `amoa_file_tracker.py` | 0 | OK |
| `amoa_stop_check/main.py` | 7 (all `json.dumps`) | OK |
| `amoa_stop_check/utils.py` | 1 (`json.dumps`) | OK |
| `amoa_stop_check/phase.py` | 0 | OK |
| `amoa_stop_check/tasks.py` | 0 | OK |
| `amoa_stop_check/lock.py` | 0 | OK |
| `amoa_stop_check/__init__.py` | 0 | OK |

**No RISK or BROKEN findings.** Every stdout `{...}` object is produced via `json.dumps`
against a real Claude Code Stop-hook schema (`decision`/`reason`/`continue`/`systemMessage`),
every content field is bounded by explicit `[:2]`/`[:5]` caps or small self-managed state, and
no exception handler leaks a traceback or stray text to stdout. Both hooks are safe under the
CC 2.1.247/248 stricter stdout-JSON parsing and unbounded-output guards, as they exist today.
