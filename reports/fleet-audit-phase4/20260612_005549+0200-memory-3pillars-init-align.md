# Align `amoa_init_design_folders.py` to the memory + 3-pillars conventions

**Date:** 2026-06-12 00:55 +0200
**Target:** `scripts/amoa_init_design_folders.py`
**Repo:** `ai-maestro-orchestrator-agent`

## STEP 1 — Impact check (done first)

Command:
```
grep -rn "design/memory" --include=*.py --include=*.md scripts/ skills/ commands/ hooks/ docs/ agents/
```

### Result: NOT a blocker — proceeded.

Only one *code* reference to `design/memory/` exists outside the target script:

- **`scripts/amoa_compile_handoff.py`** — `find_context_docs()` (line 134-137)
  reads `root / "memory"`. **✓ VERIFIED by reading the function body** (not just
  the grep hit): it is **graceful** —
  ```python
  memory_dir = root / "memory"
  if not memory_dir.exists():
      return results          # returns [] when absent — no crash, no error
  ```
  It treats a missing `memory/` as "no context docs found" and returns an empty
  list. It does **not** depend on the init script creating the folder, and is
  **not broken** by the init script ceasing to scaffold it. (Its line-6 docstring
  still mentions `design/memory/`, but that is descriptive text, not a hard dep.)

All other `design/memory/` hits are in `skills/**/references/*.md` documentation
describing the OLD layout — out of scope for this task (target is the init script
only) and not code that reads the folder.

Additional checks:
- No external caller passes `--root` to redirect the init script away from
  `design/`; default root is `design`. The only references to the script name
  are doc mentions + `amoa_compile_handoff.py`'s "Run amoa_init_design_folders.py
  first" hint string.
- No pre-existing test referenced the init script (`grep tests/` → none).
- The 4 TRDD zones already exist on disk at `design/{tasks,proposals,refused,archived}`.

## STEPs 2-4 — What changed (Edit tool only, file re-read before each edit)

1. **Module docstring (line ~5-12):** rewritten to describe the 3-pillars layout
   and to state explicitly that memory is NOT a `design/` subfolder (LOCAL/PROJECT/
   USER scopes per the ratified fleet memory convention).
2. **Removed `TEMPLATE_FILES["memory"]`** block (the `CONTEXT_TEMPLATE.md` +
   `DECISION_TEMPLATE.md` templates).
3. **`create_index_file()`:** removed the `"memory"` key from `documents` and from
   `stats.by_type` (now tracks only the template-bearing folders `requirements` +
   `handoffs`).
4. **`create_folder_structure()`:** removed `root / "memory"`; **dropped the
   retired `root / "archive"`** (superseded by the new `archived/` zone); **added
   the 4 TRDD zones** `tasks/ proposals/ refused/ archived/`, each created with a
   `.gitkeep` (so empty zones survive git on a fresh project). Kept
   `requirements/`, `handoffs/`, `config/` (+ per-platform requirements & config
   subtrees, unchanged).
5. **`create_template_files()`:** removed the memory template-creation loop
   (`memory_dir = root / "memory"` + its writes). Requirements & handoffs template
   loops unchanged.
6. **`_run()` structure printout:** added the 4 TRDD zones at the top, removed the
   `memory/` and old `archive/` lines.

`handoffs/` and `config/` were kept because they ARE still consumed
(`amoa_compile_handoff.py` writes `design/handoffs/{agent-id}/`; many skills
reference `design/config/`). No references were broken.

## STEP 5 — Test

No existing test → added `tests/unit/test_amoa_init_design_folders.py` (5 real
subprocess tests against `tmp_path`, `--json`, no mocks — matches the project's
established test style, e.g. `test_amoa_install_rules.py`):

- `test_creates_four_trdd_zones_each_with_gitkeep` — 4 zones + `.gitkeep` each
- `test_creates_requirements_and_working_folders` — requirements/handoffs/config
- `test_does_not_create_memory_bank` — `design/memory/` is NOT created
- `test_does_not_create_retired_archive_folder` — old `archive/` absent, `archived/` present
- `test_index_yaml_written_without_memory_type` — index.yaml has no `memory` type-key

Real end-to-end run verified the produced tree: 4 zones + `.gitkeep`,
requirements/handoffs/config present, **no `memory/`, no `archive/`**.

## Verification

| Check | Result |
|---|---|
| `ruff check` (script + test) | **All checks passed** |
| `uv run --python 3.12 pytest tests/unit/ -q` | **108 passed** (103 baseline + 5 new), 100% green |
| New test file alone | 5 passed |
| AST parse | OK |

**mypy note:** `scripts/amoa_init_design_folders.py:31: Cannot find ... module
"report_writer"` is **pre-existing and unrelated** — it comes from the runtime
`sys.path.insert(...)` on line 24 (untouched), and is identical across every
sibling script that imports `report_writer`. Not introduced by this change.

## Constraints honored

- No mocks (real subprocess + tmp_path).
- References verified by reading code before removing anything (compile_handoff
  is graceful; handoffs/config still used).
- Edited file re-read before each edit; no sed/script edits — Edit tool only.
- No CPV exec-shaped patterns introduced.
