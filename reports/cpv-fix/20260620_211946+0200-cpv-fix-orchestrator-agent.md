# CPV fix-validation run — ai-maestro-orchestrator-agent

- **Plugin:** `~/Code/EMASOFT-ORCHESTRATOR-AGENT/ai-maestro-orchestrator-agent`
- **Branch:** `fix/issue-32-ack-ledger-agent-dir` (unchanged; no push, no publish, no tag)
- **Validator:** `uvx cpv-remote-validate plugin . --strict` (remote CPV only; plugin ships no local validators)
- **Pipeline profile (auto-detected):** `remote-validation` (`cpv.pipeline_profile` absent; validators de-vendored; `.githooks/pre-push` is the process-ancestry gate)
- **Terminal state:** `clean` — iterations=1 fix batch.

## Result — completion gate PASS

| Run | exit | CRITICAL | MAJOR | MINOR | NIT | WARNING | INFO | PASSED |
|-----|------|----------|-------|-------|-----|---------|------|--------|
| Triage (pre-fix) | 0 | 0 | 0 | 0 | 0 | 34 | 127 | 1947 |
| Post-batch re-validate | 0 | 0 | 0 | 0 | 0 | 25 | 127 | 1951 |
| **Final clean-room verify** | **0** | **0** | **0** | **0** | **0** | **25** | 127 | 1951 |

`Final validate_plugin --strict: CRITICAL=0 MAJOR=0 MINOR=0 NIT=0 WARNING=25`

Blocking severities were already 0 at triage (Phase 0.5 Situation 1). No
publish-BLOCKING warning existed (CI workflows, publish.py, notify-marketplace.yml,
pre-push all present; no version mismatch / unsatisfiable dependency / platform
mismatch). The run only improved safe, publish-relevant advisory warnings —
**no rule suppressed, no severity lowered, no ignore added**.

## Fixes applied (9 warnings cleared, 34 → 25) — committed `5dd8601`

| # | Warning | Fix | File(s) |
|---|---------|-----|---------|
| 19-23 | "<script> has shebang but is not executable" | `chmod +x` + `git update-index --chmod=+x` (these 5 were the only 100644 outliers; all 35 sibling scripts are 100755) | scripts/amoa_generate_replacement_handoff.py, amoa_reassign_kanban_tasks.py, amoa_orchestrator_stop_check.py, amoa_aimaestro_sync.py, cpv_token_cost.py |
| 1 | ".python-version not found" | Added `.python-version` = `3.12` (matches CI/release-pinned interpreter) | .python-version (new) |
| 25 | "README missing description after title" | Added a description paragraph between title and `## Overview` | README.md |
| 24 | "README missing usage section" | Added `## Usage` section referencing real `amoa-` slash commands + scripts (all verified to exist) | README.md |
| 26 | "Code block at line 89 missing language tag" | Tagged the Project-Structure fence as `` ```text `` | README.md |
| — | (not a CPV warning) stale README version badge | Corrected `**Version**: 1.6.0` → `1.9.0` to match plugin.json/pyproject (both 1.9.0) — done while already editing README | README.md |

Content-preservation (Guardrail 4): README `git diff --numstat` = `+26 / -2` (net gain, zero content loss). Script edits are mode-only.

## Remaining 25 warnings — all deliberately LEFT (advisory / by-design / false-positive)

**Unknown-frontmatter + `_note` (16) — load-bearing metadata, removal would be forbidden suppression-via-deletion.**
- `type: local-helper`, `memory_requirements: low`, `triggers:` on 5 `amoa-*` agents — AI Maestro orchestrator-framework descriptors (agent classification + memory budgeting). CPV says "may be ignored by CLI" (Claude Code ignores them; the AI Maestro framework does not). No plugin script reads them, but they are framework-level, not junk.
- `hide-from-slash-command-tool: "true"` on `commands/amoa-cancel-orchestrator.md` — a real Claude Code field that deliberately hides the command from the SlashCommand tool. Load-bearing UX choice.
- `_note` in `hooks/hooks.json` — intentional documentation comment.
- Deleting any of these to silence the warning is forbidden by the NO-suppression constraint and Guardrails 2/3/4.

**RC-PIPELINE-DRIFT-001 (5) — explicitly advisory & by-design for the `remote-validation` profile.**
- `scripts/publish.py`, `.github/workflows/notify-marketplace.yml` — the warning text itself states the divergence is "BY DESIGN for the plugin's remote-validation pipeline profile … Do NOT run `--force-templates` — it would downgrade your by-design architecture (re-vendor the CPV validators you deliberately removed)."
- `.github/workflows/release.yml`, `cliff.toml`, `.markdownlint.json` — drift toward the standard template; advisory & non-blocking; `--force-templates` would overwrite hand-tuned customisations. Profile guidance = leave / upstream, do not downgrade.

**Quality recommendations (3) — "recommended, not required"; fixing risks deleting load-bearing content.**
- `agents/ai-maestro-orchestrator-agent-main-agent.md`: body 3472 words (rec < 2000) + no `<example>` blocks; `agents/amoa-task-summarizer.md`: no `<example>` blocks. Trimming the main orchestrator body or restructuring would risk dropping load-bearing orchestration instructions (Guardrail 4). Out of scope for a "safe warning" pass.

**Dead URLs (3) — CPV false-positive → report upstream (do NOT work around).**
- `skills/amoa-orchestration-patterns/references/template-issue-config.md:104` → `github.com/ORG/REPO/discussions/categories/q-a`
- `skills/amoa-remote-agent-coordinator/references/task-instruction-format-part1-core-template.md:358` → `github.com/org/repo/pull/43`
- `skills/amoa-remote-agent-coordinator/references/task-instruction-format-part1-template.md:314` → `github.com/org/repo/pull/43`
- These are deliberate generic PLACEHOLDER urls (`ORG/REPO`, `org/repo`) inside `*-template.md` instruction templates. CPV's link-checker HTTP-probes them and gets 404. Editing template content purely to dodge the link-checker would be the forbidden workaround pattern. **Recommended upstream issue on Emasoft/claude-plugins-validation:** the dead-URL/xref checker should skip HTTP-probing obvious placeholder hosts (`ORG/REPO`, `org/repo`, `example.com`) especially inside files matching `*-template.md`.

## Next steps
- Plugin is publish-clean: 0 CRITICAL/MAJOR/MINOR/NIT and 0 publish-blocking warnings. Ready for the orchestrator's separate gated publish step.
- Optional follow-ups (NOT done here, by constraint): (1) file the CPV upstream issue for the placeholder-URL false positive; (2) the cache optimizer can address the 27 non-blocking CA-* warnings separately (intentionally left).
