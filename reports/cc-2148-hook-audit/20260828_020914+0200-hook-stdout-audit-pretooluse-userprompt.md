# CC 2.1.248 hook-stdout schema audit — amoa_check_verification_status.py / amoa_check_polling_due.py

Scope: every stdout write path in the two hooks below. Both files fully read (247 and 280 lines).
Trigger: CC 2.1.248 turned a malformed/off-schema `{...}` hook stdout answer from a silent
degrade-to-plain-text into a hard hook error (PreToolUse/PermissionRequest explicitly named in
the release notes for the "invalid answer -> schema error" behavior).

## File 1 — `scripts/amoa_check_verification_status.py` (PreToolUse hook, matcher `^(Task|Agent)$`)

All stdout writes go through `print(json.dumps(result))` — no hand-built JSON strings, no f-string
JSON, so **JSON well-formedness (c)'s "must be valid JSON" clause is satisfied everywhere**. The
risk is entirely in the *shape* of `result` vs. the documented PreToolUse hook output schema
(`continue` / `stopReason` / `suppressOutput` / `systemMessage` / deprecated `decision`+`reason` /
`hookSpecificOutput.{hookEventName,permissionDecision,permissionDecisionReason}`).

### Path A — `main()` allow branch, lines 208-216

```
210  result: dict[str, Any] = {
211      "status": "ok",
212      "message": message,
213      "timestamp": datetime.now(timezone.utc).isoformat(),
214  }
215  print(json.dumps(result))
216  sys.exit(0)
```

- `file:210-215` — **RISK (borderline BROKEN).** The emitted object's top-level keys are `status`,
  `message`, `timestamp` — **none** of these are real PreToolUse hook output keys. There is no
  `hookSpecificOutput`, no `decision`, no `continue`. Under pre-2.1.248 behavior an unrecognized
  shape was silently ignored (tool use proceeds as if the hook had no opinion). Under 2.1.248's
  hardened PreToolUse "invalid answer -> schema error" path (the exact behavior named in the
  release notes for this hook type), this object has the highest chance of the three findings in
  this audit of tripping the new hard error, because it shares **zero** fields with the documented
  schema — it is not "extra keys alongside a valid decision", it is a wholly unrecognized object.
  This is the hook's most-traveled path (fires on every successful/ok verification check on every
  Task/Agent tool call), so if 2.1.248 does treat it as invalid, it fires on effectively every
  orchestrator dispatch.
  Verdict: **RISK** (would be BROKEN if strict `additionalProperties:false`/discriminated-union
  validation is in fact applied to PreToolUse "allow" stdout; unverified without a live repro).

### Path B — `main()` block branch, lines 217-243

```
219  result = {
220      "decision": "block",
221      "reason": message,
222      "hookSpecificOutput": {
223          "hookEventName": "PreToolUse",
224          "permissionDecision": "deny",
225          "permissionDecisionReason": (...),
226      },
230      "systemMessage": f"...",
238      "timestamp": datetime.now(timezone.utc).isoformat(),
239  }
242  print(json.dumps(result))
243  sys.exit(2)
```

- `file:219-225` — **OK.** `decision:"block"` (deprecated but documented value) + `reason` +
  `hookSpecificOutput.{hookEventName:"PreToolUse", permissionDecision:"deny",
  permissionDecisionReason}` are all real, correctly-typed schema keys.
- `file:230-237` — **OK.** `systemMessage` is a real, generic hook-output key.
- `file:238` — **RISK.** `timestamp` is **not** a documented hook output key. Present alongside
  otherwise-valid fields, so if additional properties are tolerated (the common JSON-schema
  default) this is harmless; if the new validator is strict (`additionalProperties:false`) this
  turns an otherwise-correct "block" answer into a schema error too. Lower risk than Path A
  because the required/recognized fields ARE present here.

### Path C — stdin pre-read, lines 200-203

```
200  with contextlib.suppress(OSError, json.JSONDecodeError):
201      stdin_data = sys.stdin.read()
202      if stdin_data.strip():
203          _ = json.loads(stdin_data)
```

- `file:200-203` — **OK.** Read-only, writes nothing to stdout in any branch (success or
  suppressed exception).

### Exception-handler stdout leaks — none found

- `log_error()` (`file:30-32`) prints to `sys.stderr` exclusively — never stdout. Called from
  every parse-failure branch in `parse_frontmatter` (`file:53,69,76`); none of those paths touch
  stdout.
- No `try/except` anywhere in the file has a stdout `print` in its `except` clause.
- **Uncaught-exception gap (not a stdout-schema issue, noted for completeness):** if the YAML
  frontmatter parses to a non-dict (e.g. a bare list), `state.get("phase")` (`file:102`) raises
  `AttributeError` before the `print(json.dumps(...))` call is ever reached. Python's default
  uncaught-exception handler writes the traceback to **stderr**, not stdout, and the process exits
  1 — so this does NOT produce a malformed `{...}` on stdout under 2.1.248's new stdout-JSON
  checker. It is a separate robustness gap (hook dies without a clean allow/deny signal), out of
  this audit's stated scope but flagged since "trace every branch" was requested.

### Partial-object-on-crash risk — none

`json.dumps(result)` fully materializes the string before `print` performs a single write; there
is no incremental/streaming `json.dump` to stdout anywhere in this file, so a mid-write crash
cannot leave a truncated `{` on stdout.

---

## File 2 — `scripts/amoa_check_polling_due.py` (UserPromptSubmit hook)

Single stdout write path, always exits 0 (matches the "reminder, not a blocker" docstring).

### Path A — `main()`, lines 264-276

```
264  result = {
265      "status": "ok",
266      "overdue_count": len(overdue),
267      "warning_count": len(warning),
268      "timestamp": datetime.now(timezone.utc).isoformat(),
269  }
271  if overdue or warning:
272      result["systemMessage"] = format_reminder(overdue, warning)
275  print(json.dumps(result))
276  sys.exit(0)
```

- `file:264-269` — **RISK.** `status`, `overdue_count`, `warning_count`, `timestamp` are not
  documented UserPromptSubmit output keys (the real ones are `continue` / `stopReason` /
  `suppressOutput` / `systemMessage` / deprecated `decision`+`reason` /
  `hookSpecificOutput.{hookEventName:"UserPromptSubmit", additionalContext}`). Identical
  anti-pattern to Path A in File 1: an object built from **zero** recognized keys, with the one
  real key (`systemMessage`) added only conditionally (`file:272-273`) when there is something to
  report. On the (very common) no-overdue/no-warning tick, the emitted object is `{"status":"ok",
  "overdue_count":0,"warning_count":0,"timestamp":"..."}` — entirely off-schema.
  The quoted release notes name "PermissionRequest or PreToolUse" explicitly for the hard
  schema-error path, not UserPromptSubmit — so the *currently confirmed* blast radius is lower
  than File 1's Path A. But this is JSON well-formed and this hook fires on **every user prompt**
  the orchestrator submits, so if/when UserPromptSubmit gets the same strict treatment (or if the
  generic "invalid answer" JSON-shape check already applies fleet-wide and the release notes just
  gave PreToolUse/PermissionRequest as examples), every single prompt would trip it.
  Verdict: **RISK** (unconfirmed severity — depends on whether UserPromptSubmit strict-validates
  today; the shape itself is the same off-schema pattern flagged BROKEN-risk in File 1).
- `file:275` — well-formed JSON via `json.dumps`, no hand-built strings. (c)'s syntax clause: OK.

### Exception-handler stdout leaks — none found

- `log_error()` (`file:35-37`) → stderr only, same as File 1.
- Same non-dict-state `AttributeError` gap exists here (`file:107` `state.get("phase")`) — same
  analysis as File 1: traceback to stderr, not stdout, out of the strict stdout-schema scope but
  noted. Also note the `timestamp`-arithmetic comment at `file:115-120` documents a real prior bug
  (naive/aware datetime subtraction) that was fixed — unrelated to stdout schema, mentioned only
  because it's adjacent code the audit traced.

### Partial-object-on-crash risk — none

Same reasoning as File 1: single `print(json.dumps(result))`, no streaming write.

---

## Summary table

| # | File | Line(s) | Path | Verdict | Why |
|---|---|---|---|---|---|
| 1 | amoa_check_verification_status.py | 210-215 | PreToolUse "ok"/allow | **RISK** (highest — fires every dispatch, zero recognized keys) | `{status,message,timestamp}` shares no key with the PreToolUse schema |
| 2 | amoa_check_verification_status.py | 219-239 | PreToolUse "block"/deny | RISK (low) | Valid `decision`/`hookSpecificOutput`/`systemMessage`, but stray extra `timestamp` key |
| 3 | amoa_check_verification_status.py | 200-203 | stdin pre-read | OK | Never writes to stdout |
| 4 | amoa_check_verification_status.py | n/a | non-dict state → `AttributeError` | RISK, off-scope | Traceback goes to stderr, not stdout — not a JSON-schema issue but a hard crash before the print |
| 5 | amoa_check_polling_due.py | 264-275 | UserPromptSubmit reminder | **RISK** | `{status,overdue_count,warning_count,timestamp[,systemMessage]}` — mostly non-schema keys, fires every user prompt |
| 6 | amoa_check_polling_due.py | n/a | non-dict state → `AttributeError` | RISK, off-scope | Same as #4, stderr not stdout |

**No BROKEN verdicts confirmed by direct evidence** — every stdout write is syntactically valid
JSON produced by `json.dumps`, so the "off-schema, non-JSON string silently degraded" failure
mode named in the first release-note bullet does not apply. The live open question is whether
2.1.248's "invalid answer -> schema error" enforcement (release-note bullet 2, explicitly named
for PreToolUse) treats an object with **zero recognized keys** (Path A in each file) as an
"invalid answer" — if so, item #1 above is BROKEN in practice on the hook's hot path, and item #5
is a latent BROKEN risk the moment the same strictness is applied to UserPromptSubmit.

**Recommended remediation direction (not applied — audit only):** for the "nothing to report"
cases, either emit nothing on stdout (rule (a), always OK) or restrict the object to only
documented keys (`hookSpecificOutput.permissionDecision:"allow"` for File 1's ok path; omit the
object entirely, or use only `systemMessage`, for File 2 when there's no reminder). Drop the
undocumented `status`/`message`/`overdue_count`/`warning_count`/`timestamp` keys from what's
actually sent to Claude Code (they may still be useful for a human debugging via stderr/logs, just
not on the hook's stdout contract).
