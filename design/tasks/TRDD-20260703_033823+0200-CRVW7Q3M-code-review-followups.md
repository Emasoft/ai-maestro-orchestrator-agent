---
trdd-id: CRVW7Q3M
title: Code-review deferred follow-ups — todos double-count dedup + track_file rewrite
column: backburner
created: 2026-07-03T03:38:23+0200
updated: 2026-07-03T19:34:21+0200
current-owner: amoa
assignee: null
priority: 5
severity: LOW
effort: S
labels: [code-review, cleanup, hooks]
task-type: refactor
parent-trdd: null
npt: []
eht: []
blocked-by: []
supersedes: []
superseded-by: []
relevant-rules: []
release-via: none
delivery: pull-request
target-branch: main
test-requirements: [unit, lint]
review-requirements: [code-review]
impacts: []
implementation-commits: []
external-refs: []
---

# TRDD-CRVW7Q3M — Code-review deferred follow-ups

## ⏵ STATE — READ THIS FIRST ON RESUME (authoritative) — 2026-07-03

- **Origin:** the `/code-review --fix` pass on the AMOA plugin (token-waste /
  efficiency / correctness review). It APPLIED three fixes in commit `5e124a6`
  (branch `fix/code-review-token-efficiency`) and SKIPPED two improvements —
  captured here so they are not lost.
- **Current state (2026-07-03):** Item A DESIGN-BLOCKED (needs a USER decision);
  Item B reassessed WON'T-FIX (over-engineering). Neither is a regression.
- **This is a proto-TRDD — split 1→2 at design.** Item A (main.py) and Item B
  (amoa_file_tracker.py) are two atomic tasks in two different files; ARCHITECT
  should split into two full TRDDs (or a MEMBER may just do both under this id
  given how small they are).
- **NEXT ACTION:** thread is decision-resolved; awaiting a USER call on Item A.
  Item A is DESIGN-BLOCKED (see Item A) — needs a decision on which transcript
  key SOURCE 1 should read (native-Task format is external to this repo); no safe
  autonomous code change until then. Item B is reassessed WON'T-FIX (see Item B —
  the "O(n²)" is bounded by distinct files, so refactoring would over-engineer).
- **Load-bearing fact / trap:** the Stop-hook exit gate is `if total_pending ==
  0`. Double-counting only INFLATES `total_pending`; it can NEVER falsely zero
  it → the double-count is a REPORTING inaccuracy, not a false-exit bug. So the
  dedup must not UNDER-count (that WOULD cause a premature exit). Prove
  `check_claude_tasks` count ≥ `check_todo_list` count in every case before
  dropping SOURCE 4.

## Item A — dedup SOURCE 1 / SOURCE 4 todos double-count (safety Stop-hook)

- **File:** `scripts/amoa_stop_check/main.py` (SOURCE 1 ~line 235, SOURCE 4 ~line 259).
- **Functions:** `check_claude_tasks` (`tasks.py:26`) and `check_todo_list`
  (`tasks.py:263`).
- **Defect:** both scan the SAME `"todos":` arrays in the SAME transcript and
  each add to `total_pending`, so the count is inflated (roughly doubled) and
  `pending_sources` lists both `ClaudeTasks:` and `TodoList:` for the same items.
  `check_claude_tasks`'s docstring says "native TaskCreate/TaskUpdate/TaskList"
  but its body parses `"todos":` — the same source as `check_todo_list`.
- **Why skipped in the review:** behavior-adjacent on a safety exit hook, and
  confirming exact overlap needs reading both counters' full bodies (only the
  parsing preambles were verified). Impact is cosmetic (see STATE trap).
- **Proposed fix (verify first):** confirm the two counters return the same
  number for the same transcript; then keep ONE source (prefer SOURCE 1, which
  also returns sample tasks) and drop SOURCE 4, OR compute the todos count once
  and reuse it. Add a unit test asserting a transcript with N pending todos
  yields `total_pending == N` (not `2N`).
- **Verified 2026-07-03 (both counter bodies read in full):** both operate on the
  LAST `"todos":` array and count status pending/in-progress, so they DO
  double-count in the common valid-JSON case. But the fix is DESIGN-GATED, not
  mechanical: `check_claude_tasks`'s docstring says it reads "native
  TaskCreate/TaskList" yet its body scans `"todos":` (the TodoWrite key). The
  correct dedup depends on **which key SOURCE 1 should read**: (a) if it is meant
  to read `"todos":`, SOURCE 4 is a pure duplicate → drop SOURCE 4 (SOURCE 1 also
  returns samples); (b) if it should read native-Task data under a different key,
  fix that key and the two sources become genuinely distinct (no dedup). Deciding
  needs the native-Task transcript format (external to this repo). Until then DO
  NOT change the code — the bug is cosmetic (the `==0` gate is never mis-decided;
  double-counting only inflates the displayed count), so a wrong guess risks a
  premature-exit regression on a safety hook for no real benefit.

## Item B — bound track_file's full-file JSON rewrite

- **File:** `scripts/amoa_file_tracker.py` (`track_file`, ~line 68; `load_tracking_data`/`save_tracking_data`).
- **Defect:** every tracked Edit/Write/MultiEdit does a full `load → mutate →
  atomic-replace` of `modified_files.json`. On a large session this rewrites the
  whole file on every file-modification hook fire — O(n) per edit, O(n²) over a
  session.
- **Why skipped in the review:** a refactor (append-log or in-memory batching),
  out of scope for the `--fix` correctness pass.
- **Proposed fix:** evaluate an append-only line log (JSONL) compacted lazily, or
  a debounced/batched write, preserving the atomic-write guarantee. Keep the
  public shape (`modified_files.json`) or migrate readers if the format changes.
- **Reassessed 2026-07-03 (verified against the code) → WON'T-FIX / over-
  engineering.** `track_file` keys `data["files"]` by `file_path` — ONE entry per
  DISTINCT file, not per edit — so `modified_files.json` is bounded by the number
  of distinct files touched (dozens), not the edit count. Per-fire cost is a
  small-JSON read + atomic-write; session total is O(edits × distinct_files) with
  a small `distinct_files` — effectively linear with a tiny constant, NOT a
  size-relevant O(n²). An append-log/JSONL refactor would ADD compaction +
  format-migration + reader-update complexity for negligible gain (a
  "don't-over-engineer" violation). CLOSE as won't-fix unless a real session ever
  produces a pathologically large `modified_files.json` — which the distinct-file
  bound prevents.

## Verification (both items)

`python3 -m py_compile` + `ruff check` the touched files; add/extend unit tests
in `scripts/amoa_stop_check/` and the file-tracker tests. No publish (gated).
