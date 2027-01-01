# W1 — hooks/hooks.json: quote ${CLAUDE_PLUGIN_ROOT}

TRDD-7J57DMO6 fleet worker W1. File: hooks/hooks.json (only file touched).

Claude Code 2.1.281 `claude plugin validate` warns when a shell-form hook command
leaves ${CLAUDE_PLUGIN_ROOT} unquoted (breaks on plugin paths with spaces).

## Changes — all 4 command strings, double quotes around the path

| Event | Before | After |
|---|---|---|
| Stop | `cd ${CLAUDE_PLUGIN_ROOT}/scripts && python3 -m amoa_stop_check.main` | `cd "${CLAUDE_PLUGIN_ROOT}/scripts" && python3 -m amoa_stop_check.main` |
| PreToolUse | `uv run --script ${CLAUDE_PLUGIN_ROOT}/scripts/amoa_check_verification_status.py` | `uv run --script "${CLAUDE_PLUGIN_ROOT}/scripts/amoa_check_verification_status.py"` |
| UserPromptSubmit | `uv run --script ${CLAUDE_PLUGIN_ROOT}/scripts/amoa_check_polling_due.py` | `uv run --script "${CLAUDE_PLUGIN_ROOT}/scripts/amoa_check_polling_due.py"` |
| PostToolUse | `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/amoa_file_tracker.py` | `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/amoa_file_tracker.py"` |

Nothing else changed: no reordering, no reformatting, no flag changes, no timeout edits.

## Verification (python3, this session)

- File loads via `json.load` — valid JSON.
- All 4 command strings pass `shlex.split` (parse OK).
- 0 unquoted `${CLAUDE_PLUGIN_ROOT}` occurrences remain; 4 total, 4 quoted.
