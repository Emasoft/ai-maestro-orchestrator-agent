---
trdd-id: CRVW7Q3M
title: Code-review deferred follow-ups — todos double-count dedup + track_file rewrite
column: backburner
created: 2026-07-03T03:38:23+0200
updated: 2027-01-01T19:12:00+0100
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

## ⏵ STATE — READ THIS FIRST ON RESUME (authoritative) — 2026-07-08

- **MERGE NOTE 2027-01-01 (supersedes the Item A lines below):** Item A was NOT
  merged into `main`. The later decision of 2026-08-08 (orch#25, routed to MANAGER;
  recorded in the `check_claude_tasks` docstring) keeps both todo sources, so the
  double count stays. Of this branch only the verification-loop label fix landed;
  the file-tracker and pricing fixes were already superseded on `main`.
- **Origin:** the `/code-review --fix` pass on the AMOA plugin (token-waste /
  efficiency / correctness review). It APPLIED three fixes in commit `5e124a6`
  (branch `fix/code-review-token-efficiency`) and SKIPPED two improvements —
  captured here so they are not lost.
- **Current state (2026-07-08):** Item A **RESOLVED on-branch** in commit
  `800a832` (branch `fix/code-review-token-efficiency`, base
  `feat/governance-readiness-25` @ `a49e74b`) — awaiting MANAGER on-branch verify
  (manager#23) then USER publish approval. Item B reassessed **WON'T-FIX**
  (over-engineering). Neither was a regression.
- **How Item A was decided (union → remove-duplicate):** MANAGER (manager#23)
  recommended key-independent identity-UNION of SOURCE 1 + SOURCE 4. On reading
  the code I confirmed branch (a) — SOURCE 4 (`check_todo_list`) re-parsed the
  *identical* last `"todos"` array SOURCE 1 already counts, and its **regex**
  counter can only produce a count, never distinct task identities. To "union"
  it I'd have had to rewrite it into a verbatim structural duplicate of SOURCE 1
  = dead code (one-source-of-truth rule). So the root-cause fix is to **remove
  SOURCE 4** and count the single todos source once. Same dedup outcome.
- **Safety proviso DISCHARGED:** the old trap said "prove
  `check_claude_tasks` ≥ `check_todo_list` before dropping SOURCE 4." Satisfied:
  `check_claude_tasks` is the STRUCTURAL count = the true pending count, while
  the removed regex counter could only ever OVER-match on the same array. So the
  retained count is never LESS than reality → no premature-exit risk; and since
  the double-count only ever INFLATED `total_pending` (gate `== 0` can over-hold,
  never wrongly-zero), removing it is strictly fail-safe.
- **NEXT ACTION:** MANAGER verifies `800a832` on-branch (manager#23). On green,
  request USER publish approval (flag: branch is stacked on
  `feat/governance-readiness-25`, so publish carries the #25 governance work
  too). Item B needs no action (WON'T-FIX).
- **Verification landed with the fix:** `py_compile` OK, `ruff` clean, 15/15
  stop-check tests pass incl. new `test_todos_counted_once_no_double_count`
  (real subprocess: 2 pending todos → "2 pending tasks across 1 sources", not 4).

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
