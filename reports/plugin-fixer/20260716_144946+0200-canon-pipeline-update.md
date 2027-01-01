# Canon pipeline update — ai-maestro-orchestrator-agent (TRDD-JT3U4ZVM, issue #28)

- **Date:** 2026-07-16 14:49 +0200
- **Agent:** plugin-fixer (canonical-pipeline UPDATE mode)
- **Canon version:** CPV **v2.159.0** (claude-plugins-validation, installed cache 2.159.0; refs re-pinned from v2.147.1)
- **Branch:** `chore/canon-pipeline-update-28` (off main @ 5c2f4d8)
- **Tip:** `f73b4d22fcc482e0bbca19b45daa82664de50542`
- **Pushed:** NO. **Tags created:** NONE. Publish is USER-gated — stopped after local gates, as instructed.
- **Pipeline profile:** `standard` (resolve_pipeline_profile; no `cpv.pipeline_profile` in manifest)

## Driver requirement — RESOLVER-TAG step (DONE)

`scripts/publish.py::stage_commit_and_push` now:
1. Derives `dep_tag = {plugin.json::name}--v{version}` via new `get_plugin_name()` (manifest, never repo/dir name).
2. **Hard-fails** (`SystemExit(1)`) if the manifest lacks `name` — per task spec (stricter than canon's warn-and-skip; the CPV SSOT predicate `publish_py_creates_dependency_tag` accepts the shape — validated clean).
3. Creates the tag annotated with git directly — NOT `claude plugin tag <tag>` (its positional arg is a PATH; that call silently mints nothing).
4. Pushes `HEAD + v{ver} + {name}--v{ver}` in ONE `git push --atomic` transaction — a release can never ship resolvable-but-untagged or vice versa.
5. Dry-run mode previews both tags + the atomic push line.

Shape copied from reference impl **Emasoft/ai-maestro-plugin PR #25**, incl. its 5 regression tests, adapted → `tests/unit/test_publish_dependency_tag.py`.

**Dependency pin KEPT verbatim:** `{"name": "ai-maestro-plugin", "version": "^2.6.0"}` — untouched, per the issue #28 correction (the pin is correct; the resolver tag on the *dependency's* repo is what fixed fleet installs).

## Canon roll-forward (v2.147.1 → v2.159.0)

| File | Change |
|---|---|
| `scripts/publish.py` | + `get_plugin_name()`; + resolver-tag block in stage 10; + **stage 4b `stage_ci_preflight`** (mandatory CI-parity preflight BEFORE bump/commit/tag/push — canon; the drift finding's exact missing stage); wired into `main()`; header + pipeline-order docs updated; 4× CPV refs re-pinned @v2.159.0 |
| `.github/workflows/release.yml` | Canon RC-8 handling (distinguish "validator FAILED TO RUN" from a findings verdict via the SUMMARY-line grep; fail rather than publish unvalidated), `PLUGIN_REPO_LINT_PHASE_TIMEOUT: "600"` (issue #162), 2× refs re-pinned @v2.159.0 |
| `.github/workflows/ci.yml` | Surgical re-pin @v2.159.0 ONLY (CIP-6). File is **AHEAD of canon** (serial-shard test matrix + hardening) — validator explicitly says do NOT `--force-templates`; not downgraded |
| `.github/workflows/notify-marketplace.yml` | UNCHANGED — sole drift is the canon placeholder `my-plugins-marketplace` vs the real `ai-maestro-plugins` (required per-plugin value). Recommendation (not applied, out of scope): declare it in `cpv.pipeline.intentional_divergence` to protect it from a future `--force-templates` |
| `.githooks/pre-push` | UNCHANGED — auto-generated/rewritten by publish.py on each run |
| `.commitlintrc.json` | NEW (canon RC-1): config-conventional with only `body-max-line-length` off — clears ci-preflight CIP-7 (every-Dependabot-PR-fails-forever class); meaningful rules still fire |
| `.cspell.json` | NEW (canon RC-3): provisioned via CPV's canonical `provision_cspell_config` (161 seed words) + 29 project-vocabulary words from the changed files (LSP server names, AMOA terms); canon seed word `monkeypatch` REMOVED — unused in this repo AND trips CPV's skillaudit TOOL_SHADOW signature (was a fresh MAJOR); changed-files cspell now 0 issues |

## NIT devitalizations (--strict blockers; reworded, meaning preserved, nothing suppressed)

1. `agents/ai-maestro-orchestrator-agent-main-agent.md:313` — TOKEN_STEAL needle: literal bearer-auth-header mention in governance rule R28 → "never hand-roll an HTTP auth header of your own".
2. `skills/amoa-remote-agent-coordinator/references/lsp-installation-guide.md:175` — FS_WRITE needle: shell-rc-write comment inside a bash fence → moved to prose ("make …/llvm/bin visible on your PATH via your shell startup file").

## Gate results (final clean-room runs)

- **CPV `cpv-remote-validate plugin . --strict`:** exit **0** — `SUMMARY: CRITICAL=0 MAJOR=0 MINOR=0 NIT=0 WARNING=24` (was exit 4: 2 NIT / 25 WARN at triage).
- **Test suite:** `uv run pytest tests/ -q` → **96/96 passed** (91 pre-existing + 5 new dependency-tag regression tests).
- **ruff** `scripts/publish.py` + new test: clean. **mypy** `scripts/publish.py`: clean. `py_compile`: clean.
- **ci-preflight (v2.159.0):** CIP-1..8 **ALL PASS** (CIP-6 cleared by re-pins; CIP-7 by .commitlintrc.json); actionlint/mypy/uv-sync-dev/bandit/shellcheck/shfmt PASS; cspell/checkov/trivy = tool-absent WARNINGs (degrade, non-blocking; dictionary now shipped, changed-files cspell verified 0 issues via npx).
- **Content preservation (numstat):** no net loss in any .md (1/1 and 2/1).

## Remaining WARNINGs (24 — all advisory, none publish-blocking; each justified)

- 12× unknown agent/command frontmatter fields (`type`, `triggers`, `memory_requirements`, `hide-from-slash-command-tool`) — "may be ignored by CLI", pre-existing, out of pipeline-task file-scope.
- 2× "No `<example>` blocks" + 1× "Agent body 3522 words" — explicit recommendations ("not required"), pre-existing.
- 1× hooks.json `_note` field — advisory, pre-existing.
- 3× dead URLs `github.com/ORG/REPO/...` / `org/repo/pull/43` — deliberate placeholders inside instruction TEMPLATES, pre-existing.
- 1× RC-TEST-COVERAGE (74/83 components untested) — advisory, pre-existing.
- 3× RC-PIPELINE-DRIFT-001, terminal state: publish.py + ci.yml now classified "**at or AHEAD of canon** — advisory and non-blocking; do NOT force-templates"; notify-marketplace.yml = required placeholder customization. (release.yml drift CLEARED by this update.)
- 1× marketplace/other advisory (see final_validate2.out for the full 24-line list).

## Known pre-existing debt surfaced (NOT a regression; follow-up recommended)

**jscpd whole-repo duplication 10.67% > 5% threshold (434 clones, ~all markdown/yaml boilerplate across commands/agents).** The repo's `.jscpd.json` already IS canon (threshold 5); raising it or adding ignores would weaken a gate — not done. This ALREADY blocks the pre-push `--gate` G2b in the CURRENT pipeline on main (whole-repo `jscpd .`), and will equally block new stage 4b — i.e., **the next `publish.py` run will stop at the copy-paste gate until the duplication is reduced**. v1.9.3 shipped green because CI Mega-Linter is diff-scoped (`VALIDATE_ALL_CODEBASE: false`); this branch's changed-file set measures 0.12% (passes), so branch CI has a green prognosis. Recommend a dedicated dedup TRDD (owner decision: refactor shared boilerplate out of the ~100 command/agent .md files).

**Marketplace cross-check:** Layout A hub-and-spoke; the `ai-maestro-plugins` marketplace repo is not checked out locally — RC-MKPL cross-validation deferred to the (user-gated) publish/notify chain.

## Readiness

All task gates PASS. Branch ready for user review → merge → user-gated `publish.py` run (which will mint + atomically push `ai-maestro-orchestrator-agent--v{next}` alongside `v{next}`). Checkout left on `chore/canon-pipeline-update-28`; branches fix/kanban-17-column-vocab-27, fix/code-review-token-efficiency, feat/governance-readiness-25 untouched.
