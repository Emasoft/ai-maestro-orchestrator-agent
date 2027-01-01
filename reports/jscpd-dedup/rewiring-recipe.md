# Rewiring recipe — TRDD-03DYGXJW jscpd dedup

Goal: replace each file's LOCAL `parse_frontmatter`/`load_state` function
BODY with a thin delegation to `shared/amoa_state.py` (already created and
verified — read it first). **Do NOT change any function's name, signature,
return type, or any call site elsewhere in the file.** Only the body changes.
This is a pure internal refactor — behavior must be byte-for-byte identical.

## shared/amoa_state.py API (already exists, already lint/mypy clean)

```python
EXEC_STATE_FILE = Path(".claude/orchestrator-exec-phase.local.md")

def parse_frontmatter(
    file_path: Path,
    *,
    on_yaml_error: Callable[[yaml.YAMLError], None] | None = None,
) -> tuple[dict[str, Any], str]: ...

def load_json_state(
    state_path: Path,
    *,
    default: dict[str, Any] | None = None,
) -> dict[str, Any] | None: ...
```

## Step-by-step per file

1. **Read the actual target file fresh** (do not trust any cached/dumped
   copy — get exact current bytes, indentation, blank lines).
2. Find the import block. Determine whether the file ALREADY has a line
   `sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "shared"))`
   (used today to reach `shared/report_writer.py`). Your per-file parameter
   table below says whether it's already present.
   - If **already present**: reuse it. Just add your new
     `from amoa_state import ...` line(s) near the existing
     `from report_writer import (...)` block (right after it).
   - If **NOT present**: add a fresh line. For files under `scripts/`
     (flat, one level deep) use:
     `sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "shared"))`
     For files under `skills/amoa-module-management/scripts/` (4 levels
     from plugin root) use:
     `sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent.parent / "shared"))`
     Place this line where the file's `EXEC_STATE_FILE = Path(...)` constant
     currently sits (for parse_frontmatter files) — you're replacing that
     line with the sys.path.insert + import, not adding a whole new section.
     For load_state-family files (no EXEC_STATE_FILE), add it directly
     above the `def load_state(...)` definition.
3. Import what you need:
   - If the file defines `EXEC_STATE_FILE = Path(".claude/orchestrator-exec-phase.local.md")`,
     **delete that line** and add `from amoa_state import EXEC_STATE_FILE` instead.
   - If the file defines `parse_frontmatter`, also add
     `from amoa_state import parse_frontmatter as _shared_parse_frontmatter`.
   - If the file defines `load_state`, add
     `from amoa_state import load_json_state as _load_json_state`.
   - Do NOT add a `# noqa: E402` unless ruff actually flags E402 on your
     edited file (empirically, the existing `report_writer` imports in
     this codebase pass ruff clean with NO noqa — verify per-file with the
     command in step 5, only add noqa if actually needed).
   - Do NOT remove any OTHER existing import (`import yaml`, `import json`,
     `from typing import Any`, etc.) even if it looks unused by the new
     body — every one of these files uses `yaml.dump(...)` and/or
     `json.dumps(...)`/`Any` elsewhere for unrelated code. Verify with
     `grep -n "yaml\.\|json\.\|\bAny\b" <file>` before removing anything;
     when genuinely unused ONLY after your edit, remove it — but expect
     this to be rare (already checked: it wasn't needed for any file in
     this list).
4. Replace the function body:

   **parse_frontmatter — plain callers** (all except module_operations.py):
   ```python
   def parse_frontmatter(file_path: Path) -> tuple[dict[str, Any], str]:  # or tuple[dict, str] — KEEP the file's original return-type annotation verbatim
       """Parse YAML frontmatter and return (data, body)."""
       return _shared_parse_frontmatter(file_path)
   ```

   **parse_frontmatter — module_operations.py ONLY** (it used to `print(f"ERROR: YAML parse error: {e}")` on a YAML parse error; preserve that via the callback):
   ```python
   def parse_frontmatter(file_path: Path) -> tuple[dict[str, Any], str]:
       """Parse YAML frontmatter and return (data, body)."""
       return _shared_parse_frontmatter(
           file_path,
           on_yaml_error=lambda e: print(f"ERROR: YAML parse error: {e}"),
       )
   ```

   **load_state — variant 1** (`amoa_check_orchestration_phase.py`,
   `amoa_check_plan_phase.py`, `amoa_orchestration_status.py` — signature
   `(project_root: Path) -> dict | None`, uses `STATE_FILE_REL`):
   ```python
   def load_state(project_root: Path) -> dict | None:
       """<KEEP THE FILE'S ORIGINAL DOCSTRING VERBATIM>"""
       return _load_json_state(project_root / STATE_FILE_REL)
   ```

   **load_state — variant 2** (`amoa_compile_replacement_context.py`,
   `amoa_confirm_replacement.py`, `amoa_sync_github_issues.py` — signature
   `(project_root)` untyped, uses `STATE_FILE_PATH`):
   ```python
   def load_state(project_root):
       """<KEEP THE FILE'S ORIGINAL DOCSTRING VERBATIM>"""
       return _load_json_state(Path(project_root) / STATE_FILE_PATH)
   ```

   **load_state — variant 3** (`amoa_orchestrator_stop_check.py` ONLY —
   signature `() -> dict | None`, no param, uses `STATE_FILE_PATH` directly):
   ```python
   def load_state() -> dict | None:
       """<KEEP THE FILE'S ORIGINAL DOCSTRING VERBATIM>"""
       return _load_json_state(Path(STATE_FILE_PATH))
   ```

   **load_state — variant 4** (`amoa_update_verification.py` ONLY —
   signature `(project_root: Path) -> dict`, defaults to `{"updates": {}}`
   instead of `None`, and normalizes a loaded dict that's missing the
   `"updates"` key):
   ```python
   def load_state(project_root: Path) -> dict:
       """<KEEP THE FILE'S ORIGINAL DOCSTRING VERBATIM>"""
       data = _load_json_state(project_root / STATE_FILE_REL, default={"updates": {}})
       if "updates" not in data:
           data["updates"] = {}
       return data
   ```

   **`amoa_generate_replacement_handoff.py` — SPECIAL, EXEC_STATE_FILE only,
   no parse_frontmatter/load_state here.** Just delete its
   `EXEC_STATE_FILE = Path(".claude/orchestrator-exec-phase.local.md")` line
   and add `from amoa_state import EXEC_STATE_FILE` (with a fresh
   sys.path.insert, since this file has none today). Do not touch anything
   else in this file — it reads `EXEC_STATE_FILE` directly elsewhere; those
   call sites are untouched since the imported name is identical.

5. **Verify immediately, per file, before moving to the next:**
   ```bash
   cd ~/Code/EMASOFT-ORCHESTRATOR-AGENT/ai-maestro-orchestrator-agent
   python3 -m py_compile <file>
   .venv/bin/ruff check --select=E,F,W,I --ignore=E501 <file>
   .venv/bin/mypy --ignore-missing-imports <file>
   python3 /private/tmp/claude-501/-Users-USER-Code-EMASOFT-ORCHESTRATOR-AGENT/[REDACTED UUID]/scratchpad/smoke_import.py <file>
   ```
   All four must be clean (py_compile silent, ruff "All checks passed!",
   mypy "Success: no issues found", smoke_import "OK <file>"). If ANY
   fails, fix it before moving to the next file — do not accumulate
   failures.

## Hard constraints

- Do NOT run any `git` command (no add, no commit, no status even — the
  orchestrator handles all git operations after collecting your results).
- Do NOT touch any file not explicitly assigned to you.
- Do NOT run the full pytest suite (other agents are editing concurrently;
  the orchestrator runs the full suite once at the end).
- Do NOT change the threshold, add jscpd ignore globs, or otherwise game
  the dedup gate — this is a pure code-dedup refactor.
- Do NOT remove or rename any function, only replace bodies as specified.
- If a file's actual current content doesn't match what's described here
  (e.g., docstring differs from what you expected), STOP and report the
  discrepancy rather than guessing — read the ACTUAL file and adapt the
  transformation to preserve ITS exact original behavior, keeping the
  same delegation pattern.
