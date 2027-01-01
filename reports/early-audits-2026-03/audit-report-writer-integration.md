# Audit: report_writer.py Integration Across 9 Scripts

**Date:** 2026-03-06
**Auditor:** Claude Opus 4.6
**Scope:** Verify correct integration of `shared/report_writer.py` into 9 scripts

---

## shared/report_writer.py

- **Syntax:** PASS
- **DEFAULT_REPORT_DIR:** `"docs_dev/reports"` -- Correct
- **Exported functions:** `write_report`, `capture_and_report`, `add_output_dir_argument`, `should_use_report`, `get_output_dir`
- **Note:** `capture_and_report` has `summary_fn` as a **required** parameter (no default value)

---

## Per-Script Audit

### 1. scripts/amoa_setup_orchestrator_loop.py

| Check | Status | Notes |
|-------|--------|-------|
| sys.path.insert | PASS | Line 41: `sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "shared"))` |
| Import | PASS | Line 42: imports `capture_and_report, add_output_dir_argument, should_use_report, get_output_dir` |
| add_output_dir_argument placement | PASS | Line 140: after parser creation (line 51), before parse_args (line 142) |
| capture_and_report usage | PASS | Lines 392-397: correctly wraps `main()` with summary_fn |
| Backward compat (no --output-dir) | PASS | Line 399-400: falls through to `sys.exit(main())` |
| Syntax check | PASS | |
| **Issue** | WARN | Double-parsing: `__name__` block calls `parse_arguments()` at line 390, then `main()` calls it again at line 333. Wasteful but not a bug. |

### 2. scripts/amoa_update_verification.py

| Check | Status | Notes |
|-------|--------|-------|
| sys.path.insert | PASS | Line 85 |
| Import | PASS | Line 86: imports all 4 functions |
| add_output_dir_argument placement | PASS | Line 486: after parser creation (line 476), before parse_args (line 533) |
| capture_and_report usage | PASS | Lines 554-569: correctly wraps handler with summary_fn |
| Backward compat (no --output-dir) | PASS | Line 571: falls through to `handler(project_root, args)` |
| Syntax check | PASS | |

### 3. scripts/amoa_verify_instructions.py

| Check | Status | Notes |
|-------|--------|-------|
| sys.path.insert | PASS | Line 25 |
| Import | PASS | Line 26: imports all 4 functions |
| add_output_dir_argument placement | PASS | Line 309: after parser creation (line 292), before parse_args (line 311) |
| capture_and_report usage | PASS | Lines 337-342: correctly wraps `_dispatch()` with summary_fn |
| Backward compat (no --output-dir) | PASS | Line 344: falls through to `_dispatch()` |
| Syntax check | PASS | |

### 4. scripts/amoa_poll_agent.py

| Check | Status | Notes |
|-------|--------|-------|
| sys.path.insert | PASS | Line 22 |
| Import | PASS | Line 23: imports all 4 functions |
| add_output_dir_argument placement | PASS | Line 317: after parser creation (line 306), before parse_args (line 319) |
| capture_and_report usage | **BUG** | Lines 342-346: **MISSING `summary_fn` argument**. `capture_and_report` requires `summary_fn` (no default). Will raise `TypeError` at runtime when `--output-dir` is used. |
| Backward compat (no --output-dir) | PASS | Line 347: falls through to `_run()` |
| Syntax check | PASS | (ast.parse only checks syntax, not runtime args) |

**FIX NEEDED:** Add `summary_fn` parameter to the `capture_and_report` call:
```python
if should_use_report(args):
    return capture_and_report(
        _run,
        script_name="amoa_poll_agent",
        summary_fn=lambda out: f"poll {args.agent_id} - {'OK' if 'ERROR' not in out else 'ERROR'}",
        output_dir=get_output_dir(args),
    )
```

### 5. scripts/amoa_check_orchestrator_status.py

| Check | Status | Notes |
|-------|--------|-------|
| sys.path.insert | PASS | Line 30 |
| Import | WARN | Line 31: imports `add_output_dir_argument, capture_and_report, should_use_report` but **NOT `get_output_dir`** |
| add_output_dir_argument placement | PASS | Line 183: after parser creation (line 177), before parse_args (line 184) |
| capture_and_report usage | PASS | Lines 297-304: correctly wraps `_run_status()` with summary_fn |
| output_dir handling | WARN | Line 303: uses `getattr(args, "output_dir", None)` instead of `get_output_dir(args)`. Functionally correct because `should_use_report` already confirmed `output_dir` is not None. But inconsistent with other scripts and could pass `None` to `write_report` if logic changes. |
| Backward compat (no --output-dir) | PASS | Line 305: falls through to `_run_status()` |
| Syntax check | PASS | |

**RECOMMENDED FIX:** Import `get_output_dir` and use it consistently:
```python
from report_writer import add_output_dir_argument, capture_and_report, get_output_dir, should_use_report
...
output_dir=get_output_dir(args),
```

### 6. scripts/validate_scoring.py

| Check | Status | Notes |
|-------|--------|-------|
| sys.path.insert | PASS | Line 30 |
| Import | PASS | Line 31: imports all 4 functions |
| add_output_dir_argument placement | PASS | Line 752: after parser creation (line 716), before parse_args (line 754) |
| capture_and_report usage | PASS | Lines 802-808: correctly wraps `print_output()` with summary_fn |
| Backward compat (no --output-dir) | PASS | Line 810: falls through to `print_output()` |
| Syntax check | PASS | |

### 7. scripts/validate_enterprise.py

| Check | Status | Notes |
|-------|--------|-------|
| sys.path.insert | PASS | Line 43 |
| Import | PASS | Line 44: imports all 4 functions |
| add_output_dir_argument placement | PASS | Line 908: after parser creation (line 868), before parse_args (line 909) |
| capture_and_report usage | PASS | Lines 931-944: correctly wraps `print_output()` with summary_fn |
| Backward compat (no --output-dir) | PASS | Lines 945-948: falls through to direct print |
| Syntax check | PASS | |

### 8. scripts/amoa_init_design_folders.py

| Check | Status | Notes |
|-------|--------|-------|
| sys.path.insert | PASS | Line 24 |
| Import | PASS | Line 25: imports all 4 functions |
| add_output_dir_argument placement | PASS | Line 326: after parser creation (line 315), before parse_args (line 328) |
| capture_and_report usage | PASS | Lines 426-432: correctly wraps `_run()` with summary_fn |
| Backward compat (no --output-dir) | PASS | Line 433: falls through to `_run()` |
| Syntax check | PASS | |

### 9. scripts/amoa_create_module_issues.py

| Check | Status | Notes |
|-------|--------|-------|
| sys.path.insert | PASS | Line 26 |
| Import | PASS | Line 27: imports all 4 functions |
| add_output_dir_argument placement | PASS | Line 287: after parser creation (line 280), before parse_args (line 289) |
| capture_and_report usage | PASS | Lines 423-431 in `__name__` block: uses pre-parser pattern with summary_fn |
| Backward compat (no --output-dir) | PASS | Lines 432-433: falls through to `main()` |
| Syntax check | PASS | |
| **Note** | INFO | Uses a pre-parser pattern (`parse_known_args`) in `__name__` block, separate from main(). Main() itself does NOT wrap output -- only the `__name__` block does. This means `main()` called as a function (not CLI) always prints to stdout. |

---

## Summary

| Script | Syntax | Import | Arg Placement | Report Wrapping | Backward Compat | Issues |
|--------|--------|--------|---------------|-----------------|-----------------|--------|
| amoa_setup_orchestrator_loop.py | OK | OK | OK | OK | OK | WARN: double-parse |
| amoa_update_verification.py | OK | OK | OK | OK | OK | None |
| amoa_verify_instructions.py | OK | OK | OK | OK | OK | None |
| amoa_poll_agent.py | OK | OK | OK | **BUG** | OK | Missing `summary_fn` |
| amoa_check_orchestrator_status.py | OK | WARN | OK | OK | OK | Missing `get_output_dir` import |
| validate_scoring.py | OK | OK | OK | OK | OK | None |
| validate_enterprise.py | OK | OK | OK | OK | OK | None |
| amoa_init_design_folders.py | OK | OK | OK | OK | OK | None |
| amoa_create_module_issues.py | OK | OK | OK | OK | OK | None |

### Critical Bugs: 1

1. **amoa_poll_agent.py** -- Missing required `summary_fn` argument in `capture_and_report()` call. Will raise `TypeError` when `--output-dir` is used.

### Warnings: 2

1. **amoa_check_orchestrator_status.py** -- Does not import `get_output_dir`, uses inline `getattr` instead. Functionally correct but inconsistent.
2. **amoa_setup_orchestrator_loop.py** -- Double argument parsing (once in `__name__` block, once in `main()`). Wasteful but harmless.

### Result: 8/9 scripts fully correct. 1 script has a runtime bug requiring a fix.
