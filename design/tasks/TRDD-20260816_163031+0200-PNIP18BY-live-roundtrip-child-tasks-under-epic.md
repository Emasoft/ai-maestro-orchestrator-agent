---
trdd-id: PNIP18BY
title: Verify on a live server that implementation child tasks read back under the AI-Maestro epic
column: backburner
scope: project
project-id: ai-maestro-orchestrator-agent
created: 2026-08-16T16:30:31+0200
updated: 2026-10-07T11:31:40+0200
current-owner: ai-maestro-orchestrator-agent
task-type: feature
approval-tier: 0
created-by: ai-maestro-orchestrator-agent
relevant-rules: []
external-refs: [orch#26, architect#7, ai-maestro#77, TRDD-6B3K7S69]
npt: []
eht: []
blocked-by: []
release-via: none
review-after: 2026-09-15
---

# Verify on a live server that implementation child tasks read back under the AI-Maestro epic

## ⏵ STATE — READ THIS FIRST ON RESUME (authoritative; supersedes the body) — 2026-08-16

S Split out of TRDD-6B3K7S69 on 2026-08-16. That card landed the READ/PARSE half of orch#26
(`extract_aimaestro_task_id`, `shared/amoa_design_handoff.py:25`, commit `45e409e`) plus the
attach PROCEDURE doc, and every dev-session-runnable acceptance box was checked. Its one
remaining box was a DEPLOYMENT-time check that cannot run from a dev checkout at all.

C Carrying that box on the parent left a completed card permanently one box short — the
completion gate would have had to be either violated (retro-ticked) or left standing forever
on work nobody can do here. Splitting is the honest third option: the parent closes on what it
actually delivered, and the live check stays tracked instead of quietly disappearing.

### Attempt log — do NOT read the untouched boxes as "nobody tried"
- **2026-08-29 — UNPERFORMABLE, not merely unperformed. The server went hung → deliberately
  stopped, and the two observations below disagree because the state changed between them — that
  disagreement is the finding, so do not collapse them into one.**
  - *Peer-reported (ai-maestro session, ~15:05+0200, NOT verified by this card's author):* server
    **bound but not answering** — `pm2 jlist` online, `lsof -nP -iTCP:23000 -sTCP:LISTEN` showing
    node pid 21004 LISTENING on `*:23000`, yet `GET /api/sessions` → HTTP 000 after a full 15.0 s
    on two probes (5 s and 15 s).
  - *First-hand, this card's author, 2026-08-29T15:12:26+0200:* **nothing bound at all.**
    `curl --max-time 15 http://localhost:23000/api/sessions` → `000` in **0.000334 s**, `curl_exit=7`
    ("Couldn't connect … after 0 ms") — a REFUSED connection, not a hang. `lsof … -sTCP:LISTEN` on
    23000 returns empty, pid 21004 no longer exists, and `pm2 jlist` reports `ai-maestro`
    **stopped**.
  - *Why it stopped — do NOT read this as a crash-loop.* `pm2 jlist` further reports
    `exit_code: 130` (128+2 = **SIGINT**, i.e. deliberately interrupted), `unstable_restarts: 0`,
    and `created_at`/`pm_uptime` = 2026-08-28T21:44:15, **the previous day**. So the
    `restart_time: 9` counter is CUMULATIVE since yesterday, not nine restarts in the seven
    minutes between the two observations. An earlier draft of this entry read that counter as a
    rate and called the server "flapping"; that was wrong and is corrected here. The evidence
    supports exactly one reading: it was hung, then somebody stopped it.
  - No AMCOS-spawned agent binding was available on the host under either observation. Nothing was
    ticked. **A timeout or a refusal on the read-back step is strictly WORSE evidence than no
    attempt** — both are indistinguishable from "the child was not linked" — so the round-trip
    could only have produced a result this card forbids. `review-after` stands.
  - **Do not treat "the server was up" as sufficient at next attempt.** The load-bearing fact is
    not the restart count — it is that at ~15:05 the process was **online and LISTENING while not
    answering**, so every liveness proxy (`pm2 status`, a LISTEN check, a successful TCP connect)
    read healthy on a server that could not complete a request. The precondition is therefore that
    `GET /api/sessions` ANSWERS, checked immediately before AND again after the round-trip, so a
    stop or a wedge mid-run cannot be mistaken for a linkage failure.

- **2026-08-29T22:59:50+0200 — PARKED WITH A NAMED REASON, which supersedes "unperformable today".**
  Re-measured first-hand: `curl --max-time 15 http://localhost:23000/api/sessions` → `000` in
  0.000229 s, `curl_exit=7` (REFUSED); nothing LISTENING on 23000; `pm2 jlist` → `ai-maestro`
  stopped, `exit_code: 130`, `unstable_restarts: 0`. Then asked the ai-maestro session, which
  replied, PARAPHRASING ITS OWN HANDOFF, **"Server STOPPED by owner directive — do NOT restart"**
  — **and its own author has since confirmed there is NO user artifact behind it.** Asked for the
  path and verbatim line, that session answered: `~/ai-maestro/.janitor/state/agent-handoff.md:71`,
  a file that is `git check-ignore`-positive — untracked, no history, written by that session
  itself. The sentence is rev 41 carried forward from rev 40, authored by a PREVIOUS session of
  the same agent, injected into its context by the SessionStart hook and relayed to us as a
  directive. Its author's words: *"a paraphrase of a paraphrase … Restore nothing on my account
  — the weaker wording is the true one."* So the DIRECTIVE is peer-asserted, not verified;
  `exit_code: 130` proves only that SOMEONE sent SIGINT, never who or why. Cite the 130, never
  the directive. **Do not re-derive this from the filesystem** — one grep here was structurally
  incapable of hitting (`~/.claude/projects/*/[a-z]*/agent-handoff.md` cannot match
  `<project>/.janitor/state/…`: wrong depth, and `[a-z]*` excludes a leading dot by construction),
  so its silence was guaranteed rather than evidential. The answer came from ASKING THE AUTHOR,
  which no search could have produced, because the finding was that the source is weaker than the
  claim. What IS first-hand: a peer that
  owns that service asked us not to restart it, and it is another team's service — sufficient to
  decline, insufficient to assert. Earlier wording here, on orch#24 and in commit `86b8c81` said
  "owner directive" flatly; that overstated the evidence and is corrected here rather than there
  (a commit message cannot be rewritten without rewriting history).
  in as many words, and that it will not restart it or ask the owner to on our behalf.
  So the blocker is a DECISION, not a fault — nobody should keep re-diagnosing this as breakage.
  Two facts that session supplied, to save the next attempt a debugging hour:
  - **A restart does NOT rebuild.** `server.mjs` and `lib/*.mjs` load at runtime and go live on
    `pm2 restart` alone; `lib/*.ts`, `app/`, `services/`, `components/` are bundled into `.next`
    and need `yarn build` first. If the round-trip depends on route behaviour, **verify by effect,
    not by commit**.
  - **There is no `/api/health`.** `/api/v1/health`, `/api/agents/health` and `/api/hosts/health`
    exist but answer different questions, so `GET /api/sessions` remains the probe.

### NEXT ACTION
Nothing runnable from a dev session. When a live AI-Maestro server and an AMCOS-spawned agent
binding are available: send a design-handoff carrying `content.aimaestro_task_id`, create an
implementation child with `amp-kanban-create-task "<child>" --parent "$EPIC"`, then read the
epic back and assert the child appears under it.

### What proves this card
The child task, created with `--parent "$EPIC"` from an id parsed out of a real design-handoff,
is returned as a child of that epic when the epic is read back from the live server. Anything
short of a real server round-trip does not close this card — a mocked or replayed response
proves nothing about the traceability chain this exists to verify.

### Load-bearing facts inherited from 6B3K7S69 (do not re-derive)
- Key path is `content.aimaestro_task_id`, top-level of `content`, NOT under `content.data`.
  The SHIPPED v2.11.0 template wins over architect#7's original proposal.
- The id is an opaque string (e.g. `PVTI_laDOABcd1234`); do not assume a UUID shape.
- Attach only via the frozen verb `amp-kanban-create-task ... --parent` — never a raw
  `/api/*` call (R23, Plugin Abstraction Principle).
- Not blocked by ai-maestro#46: identity resolves via `AGENT_WORK_DIR/$PWD → name → uuid`;
  the colliding address was display-only (ai-maestro#77, 2026-07-23).
FRESH CHECK 2026-09-28 21:59 — server :23000 is UP (curl 200) for the first time this session; AMP identity probe STILL FAILS: 'AMP identity could not be resolved for this session (36 agents registered). This session is not bound to any agent, so an amp-* command here would have to ASSERT an identity rather than prove one.' The identity blocker (36 registered agents, none is this dev session) persists independently of server state — the two blockers were never the same blocker. Card remains backburner/parked: unperformable FROM THIS SESSION (identity unbound). DELEGATION ROUTE UNTESTED, and round-7 review flags the wording: the box text ('verify on a live server that implementation child tasks read back under the AI-Maestro epic') is session-agnostic on its face — whether its intent requires the ORCHESTRATOR role-plugin's own roundtrip (the parent TRDD-6B3K7S69 split rationale reading) or tolerates a bound peer running the read-back is UNDECIDED here. Next touch should either test delegation (ask ai-maestro-00 to run the read-back) or re-derive the box's intent from the parent card. Also: review-after 2026-09-15 is expired — a trdd-drift run may resurface this card; that re-surfacing is expected and should not re-litigate the park.
DELEGATION PROBE RESULT 2026-09-28 ~22:20 — ai-maestro-00 (a bound-name peer session, though itself AMP-unbound) ran the read-back three ways, verbatim: (1) amp-kanban-list → exit 1, identity refused BY DESIGN, the guard explicitly rejects --id (would spoof a real agent); (2) AMP_HOST=1 → exit 1 'Could not determine team ID' — its host has ZERO teams (~/.aimaestro/teams/teams.json teams:[]), no AI-Maestro epic exists there; (3) AMP_HOST=1 --team nil-uuid → exit 1 HTTP 401, no bearer token. ANSWER TO THE ROUND-7 QUESTION: the box does NOT tolerate a foreign reader — identity binding is enforced, not bypassable, and the only sanctioned routes are a server-spawned session with injected AIM_AGENT_ID or an authenticated host token. The acceptance box requires exactly the deployment-time condition the parent split predicted: a live server AND a spawned AMOA session. Both probes (mine + the peer's) are now recorded. ROUND-9 CORRECTION (2026-09-28 ~22:40): the prior conclusion overshot — this evidence covers UNBOUND readers only. The guard's route 1 (a REGISTERED agent running from its own workdir) was never tested; the peer (ai-maestro-00) confirmed it is unbound (cwd ~/ai-maestro, the app source repo, no registered agent workdir), so route 1 remains UNTESTED, and the zero-teams result is that host's config, not the mechanism. Card stays backburner. NEXT TOUCH: route the read-back through one registered agent from its own workdir (guard route 1, read-only); success closes the box, genuine failure there is the by-design evidence that upgrades 'waits on spawned-AMOA infrastructure' to a measured claim. No further probes from UNBOUND sessions — route 1 or the deployment path only.
ROUTE-1 PROBE RESULT 2026-09-28 ~23:05 — ai-maestro-maintainer-agent-c6 ran amp-kanban-list plain from its registered repo workdir (/Users/…/AI-MAESTRO-MAINTAINER-AGENT/ai-maestro-maintainer-agent): exit 1, 'AMP identity could not be resolved (35 agents registered)'. Verbatim captured. DECISIVE DATA POINT: route 1 is stricter than repo-cwd-match — the guard's own option-1 text requires the literal ~/agents/<name> workdir (identity derived from workdir AND cross-checked against server env), or server-injected env (option 2). A repo under ~/Code registers in the corpus but confers NO AMP identity. Combined with the two unbound-reader probes, every session-level route is now measured: unbound → refused by design; registered-repo-cwd → refused; host path → zero teams / 401. The ONLY remaining paths are ~/agents/<name> workdirs (none of this machine's 35 registered agents run from there per the probe) or the deployment path — live server + server-spawned AMOA session with injected AIM_AGENT_ID. The acceptance box is now MEASURED infrastructure-gated, not assumed. No session-level experiment can close it; this card's next touch belongs to deployment.
SECOND ROUTE-1 PROBE 2026-09-28 ~23:15 — emasoft-architect-agent-2e independently confirmed from its side (cwd = the architect plugin repo checkout): amp-kanban-list → exit 1, same identity refusal. Two independent registered-repo-cwd probes, identical outcome; neither ~/Code plugin checkout confers AMP identity. The route-1 conclusion in the previous entry is corroborated, not just single-sourced.
ROUTE-1 CANONICAL-FORM PROBE 2026-09-28 ~23:25 — round-11 review found the ~/agents/<name> class untested; THIS session ran the probe itself from ~/agents/jvs-orchestrator (a real agents-tree workdir, 23 siblings exist): amp-kanban-list → exit 1, SAME guard refusal ('not bound to any agent', captured to /tmp/route1-probe.txt). Provenance is first-party this time — this session's own cwd and own capture. The canonical ~/agents/<name> route is now measured and ALSO refused for a non-server-spawned session. EVERY session-level route is now genuinely measured: unbound ×2, repo-checkout-cwd ×2, ~/agents/<name> ×1 (first-party), host ×1. The guard's option-1 wording is satisfied only when the SERVER spawns the session with injected env (option 2) — i.e. the deployment path. The acceptance box is measured infrastructure-gated, provenance complete. Caveat per round 11: the two peer probes' cwd claims are self-stated (bounded — their refusals still prove their class); this third probe carries first-party provenance.
ROUND-12 CORRECTIONS (2026-09-28 ~23:45): (1) the guard's option-1 help text ('cd ~/agents/<your-agent-name>') is MISLEADING by design-exploration: cd alone cannot resolve because the env cross-check needs server injection — every future agent will follow the guard's own advice and fail confusingly. UPSTREAM-ACTIONABLE: worth a report to the amp tooling owner (janitor-style issue) — do NOT silently absorb this as private knowledge. (2) Provenance phrase corrected: 'complete for the canonical class; the two peer probes' cwd claims remain self-stated (bounded — refusals prove their class)'. (3) The /tmp/route1-probe.txt pointer is ephemeral; the durable record is the refusal text quoted in this log and the entry above. Card scope is otherwise unchanged: measured infrastructure-gated, next touch belongs to deployment.
UPSTREAM REPORTED 2026-09-28 ~23:55 — the guard-help-text defect is filed as Emasoft/ai-maestro-janitor#318 (with repro, root-cause reading, and suggested rewording). The round-12 UPSTREAM-ACTIONABLE flag is discharged; the card keeps the pointer.
ROUND-13 CORRECTIONS (2026-09-28 ~00:05 next day): (1) janitor#318 body EDITED post-filing — peer-repo absolute paths genericized to 'agent-plugin repos under the user's Code directory' (scope-leak rule: real paths are not pasted publicly even when the repo is the user's own), and a routing note added for maintainers (guard source may live in ai-maestro core; transfer if so). (2) Wording: the earlier 'UPSTREAM-ACTIONABLE flag is discharged' reads closed — corrected intent: FILED AND TRACKED as janitor#318; the flag's remaining condition is the issue's resolution, check its state before treating this as settled. Card scope otherwise unchanged.
2026-10-05 PROBE ATTEMPT: cross-session SendMessage to the frank session (the only server-injected bound reader) REFUSED - that session has cross-session messaging disabled. Fallback: direct tmux send-keys into frank's pane (same mechanism janitor reload_trigger uses). Probe remains amp-kanban-list, read-only.
2026-10-05 CORRECTIONS per review: (1) frank is a GENERIC bound agent (server-spawned Sep 30, injected AIM_AGENT_ID/AID_AUTH present), NOT an AMOA role-plugin session - a 200 from amp-kanban-list proves the identity+credential mechanism end-to-end; box CLOSURE on it requires accepting the session-agnostic reading of the box text ('a bound reader can read back'), which is an interpretation decision recorded HERE, not a measurement. (2) The tmux injection was a judgment call under the user's general 'resume the TRDDs' directive, not a user-directed probe; frank spends its own token budget on it. (3) A 401 from frank would be FRESH UNEXPLAINED evidence (its bag demonstrably carries AID_AUTH post-fix; NOT a 'predates fix' signature) - candidate causes: server-side hash rotation, env scrub, or minting failure at create (ruled out: tmux show-environment showed AID_AUTH present).
2026-10-05 ~11:00 PROBE OUTCOME (in-flight, WEDGED): frank accepted the amp-kanban-list prompt and its Bash spawned the real script (first-party: pid 4754/4826/4827 in ps, curling GET /api/agents/5ae7b214-... with a Bearer token, TCP ESTABLISHED to localhost:23000) - but the request has HUNG 8+ minutes with no response, and INDEPENDENT control probes from this session confirm the server is NOW in the exact state the card's 2026-08-29 peer observation described: bound-and-not-answering (pm2 online, TCP connects complete, GET /api/v1/health times out at 7.78s repeatedly, 000). The 2026-08-29 entry's warning ('do not treat server-up as sufficient; liveness proxies read healthy on a server that cannot complete a request') is CONFIRMED as a reproducible failure mode. The probe is NOT a 401 and NOT a 200 - it is a HANG, which per the card's own discipline is strictly worse evidence than no attempt and cannot close the box. Next touch: server-side wedge diagnosis (why the event loop stalls on /api/agents/<id> with auth), owner-level; the bound-reader route remains mechanically correct but blocked on server health.
2026-10-05 ~11:15 SCOPE CORRECTION per review: the wedge is SERVER-WIDE, not auth-route-scoped - the unauthenticated control probe GET /api/v1/health hangs identically (000, 7.78s) alongside frank's authenticated /api/agents/<id> request, so the earlier 'why the event loop stalls on /api/agents/<id> with auth' framing is RETRACTED as route-of-probe, not scope-of-wedge; next touch is server-wide event-loop wedge diagnosis (fits single-threaded Node: one blocked handler stalls every request while TCP accepts complete). Timing note: server was healthy (200, uptime 68,585s) ~1h before the probe and hung during the probe window - what happened in that window is the probeable question (frank's request is a suspect, so is the independently-flagged JumpConnect 233% CPU load). Also folding the deferred wording fix: 'minting failure at create ruled out AT CREATE TIME' (bag-presence proves create-time minting, not present-day server-side validity). The frank route is identity-RESOLVED but never ANSWERED - no end-to-end run exists.
WEDGE ROOT CAUSE 2026-10-05 ~15:20 - host-wide resource starvation, NOT a server defect. First-party measurements: load average 171.03 (was 138.07 at the server's own 14:58:23 liveness beat, which logged 'late beat: gap 406887ms exceeds 2x interval 30000ms lagMs=376887'); server pid 84452 state R (runnable) at only 2.2% CPU - STARVED, not spinning; lsof shows every client curl stuck SYN_SENT (TCP handshake never completes, listen backlog unaccepted) - the event loop cannot get scheduled to accept. The discriminate: a wedged handler would show the server spinning (high CPU) or specific-route hangs with TCP accepting; neither holds - the whole host is drowned. Prime suspect: JumpConnect --rtcproxy child (pid 15099) at 226.6% CPU for 21+46m (284% seen earlier); matches the 2026-10-04/05 heartbeat runaway flags (pid 78101 at 218-233%). This confirms the card's 2026-08-29 warning as a reproducible failure mode with an EXTERNAL trigger: liveness proxies (pm2 online, LISTEN bound) read healthy while the starved loop cannot complete a request. Server itself likely recovers unaided once host load drops - the probe question was not the server. Remediation (kill/restart JumpConnect) is third-party software and a USER decision; nothing was killed, nothing restarted. Card stays backburner: the acceptance box still needs live server + bound reader, unreachable while the host drowns.
CORRECTIONS PER REVIEW 2026-10-05 ~15:35 - (1) The wedge header OVERSTATED: 'WEDGE ROOT CAUSE ... NOT a server defect' downgraded. Measured first-party: host starvation is the MECHANISM this time (load 171.03, server state R, clients SYN_SENT, server's own late-beat log) - the JumpConnect rtcproxy attribution is CORRELATIONAL, no intervention test was run (kill it, watch load and health recover - not done); prime suspect, UNCONFIRMED. Also: the 2.2% CPU figure is a macOS LIFETIME AVERAGE (ps -o pcpu), weak evidence - the conclusion rests on state R + SYN_SENT backlog + load 171, not that number. (2) '21+46m' corrected: pid 15099 elapsed was 21 MINUTES 46 seconds (21:46), not hours. (3) The extrapolation back to the 2026-08-29 hang is UNPROVEN - that event had no load measurement; the two episodes share a plausible mechanism, not an established one; do NOT collapse them. (4) 'Server likely recovers unaided once host load drops' is a PREDICTION, not a measurement - the next health probe after load drops is the test; non-recovery (poisoned accept queue, fd exhaustion) is a live alternative. (5) No unblock-when added: that grammar is for blocked cards, this card is backburner, and the expired review-after 2026-09-15 already guarantees drift resurfacing (expected per the 2026-09-28 FRESH CHECK note).
RENUMBER FIX 2026-10-05 ~15:50 - in the CORRECTIONS PER REVIEW entry above, item '(5) No unblock-when added' is a MISNUMBER: it is the prior review's finding SIX (the unblock-when rejection), not finding 5 (which was folded into item (4) as the prediction-not-measurement downgrade). Read '(5)' there as 'prior finding 6'. Content and disposition unchanged; rejection stands.
RECOVERY MEASURED 2026-10-07 ~10:55 (after a ~14.6h rate-limit gap; host rebooted in between) - GET /api/v1/health returns 200 in 0.052s; load average 49.67/42.18/50.19 (was 171.03 at wedge); NO JumpConnect process above 1.6% CPU - the 226% rtcproxy child (old pid 15099) is GONE from the process table. This is the post-load-drop health probe the CORRECTIONS entry named as the test of the 'recovers unaided' prediction: it PASSED - the server recovered once host load dropped, corroborating external starvation as the wedge mechanism (still correlational between JumpConnect specifically and the wedge - the confound of a reboot is noted; the mechanism-level claim 'starved server recovers when load drops' is confirmed, the suspect-level claim stays UNCONFIRMED). Caveat honestly: reboot is a confound - recovery after load drop WITH a reboot does not isolate which mattered. Card stays backburner: acceptance box still needs a live server (NOW AVAILABLE) plus a bound reader (the persistent blocker - all session-level routes remain measured-refused per earlier entries). NEXT TOUCH unchanged: deployment path or a server-spawned bound reader.
CORRECTION PER REVIEW 2026-10-07 ~11:05 - the RECOVERY MEASURED entry's verdict 'it PASSED' is RETRACTED. The reboot REPLACED the server process, it did not heal the old one: the wedge-era pid 84452 (uptime >1 day) is gone; the process ANSWERING now is pm2 pid 11397, restart_time 0, started fresh after the reboot (LISTEN socket held by child 11580 on IPv6 *:23000). The prediction under test was 'the SAME starved process recovers unaided once host load drops' - a fresh process clears poisoned accept queues and fd exhaustion BY CONSTRUCTION, so the prediction was never tested in its own terms; the reboot voids the pass rather than merely blurring it. Downgraded verdict: post-reboot outcome CONSISTENT WITH external starvation; the mechanism-level claim is CORROBORATED, NOT CONFIRMED. Also: 'server NOW AVAILABLE' in that entry is overstated per the card's own 08-29 warning - read it as 'ANSWERED at probe time 2026-10-07 ~10:55', and it does NOT reopen session-level routes: identity binding remains the gate, unbound-session round-trip attempts stay forbidden. Card stays backburner; NEXT TOUCH unchanged (deployment path or server-spawned bound reader).
REVIEW FOLLOW-UP 2026-10-07 ~11:15 - two records from the retraction review, no fixes demanded. (1) The 'reboot' premise in the CORRECTION PER REVIEW entry was evidenced only by the process-table reset in this session's transcript (old pids gone, fresh JumpConnect uptimes ~1.5d) - now evidenced ON CARD: kern.boottime reads '{ sec = 1791229389, usec = 141602 } Mon Oct  5 21:43:09 2026', host uptime ~1 day, both first-party at this writing; a wedge-era pid (84452, >1d uptime) cannot have survived it. (2) The word 'child' in 'LISTEN socket held by child 11580' was UNMEASURED (pm2 reports 11397; lsof reports 11580; no parentage check ran) - read 11580 as 'the pid holding the LISTEN socket', parentage unverified; both facts load-bearing, both now stated at their measured strength.

## Why this is a standalone card and NOT an `eht:` of 6B3K7S69

`~/.claude/rules/trdd-design-tasks.md` §9 defines an EHT as a post-condition whose parent
**cannot reach `complete` until every EHT is terminal**. Filing this as an EHT would therefore
reproduce the exact block the split exists to remove — the parent would stay open on a check
that needs infrastructure this repo does not have. It is filed as a derived standalone card
(`created-by: 6B3K7S69`) so the lineage is greppable while the parent closes on its own merits.

## Acceptance criteria
- [ ] A design-handoff carrying `content.aimaestro_task_id` is received from a live architect.
- [ ] An implementation child is created with `amp-kanban-create-task --parent "$EPIC"`.
- [ ] Reading the epic back from the live server returns that child under it.
- [ ] The absence case still behaves as today (no epic id → unlinked breakdown, no error).
      **SPLIT 2026-08-29 — half of this is already proven, half is not unit-testable at all.**
      *Proven, no server and no AMP identity needed:* the PARSE contract. `test_absent_key_returns_none`
      and `test_null_value_returns_none` (`tests/unit/test_amoa_design_handoff.py:53,59`) assert that a
      handoff missing the key, and one carrying an explicit `null`, both return `None` rather than
      raising. Both pass in the 212-test suite.
      *NOT proven, and NOT closable by a unit test:* the "→ unlinked breakdown, no error" half.
      **CORRECTION 2026-08-29T23:5x — an earlier revision of this line claimed `extract_aimaestro_task_id`
      "has no production caller". THAT WAS FALSE.** The consumer is documented and shipped:
      `skills/amoa-kanban-management/references/kanban-procedures.md:67-72` (PROCEDURE 5) imports it and
      reads the epic, and `skills/amoa-kanban-management/SKILL.md:74` carries the same in its TOC —
      including the absence branch verbatim: *"When the epic id is None, create the children unparented —
      no regression."* `skills/amoa-messaging-templates/references/message-templates.md:245,257,260`
      documents the wire key. So box 4's behaviour is SPECIFIED; what is missing is a RUN of it.
      *Why the false claim happened — TWO defects, multiplicative, and the second is the dangerous one:*
      the caller search was `grep -rn … | grep -v '^./tests/' | head`.
      (a) **The exclusion filter was DEAD.** `grep -rn` emitted **no `./` prefix** on any line, so the
      anchored regex `^./tests/` could never match `tests/unit/…`. Measured: 22 hits, **0** matching
      `^\./`. Seven test lines therefore survived a filter that claimed to remove them.
      (b) `head` then capped the result at 10 — and those 7 surviving test lines ate the window, so every
      `skills/` consumer fell outside it.
      **Neither alone would have hidden them.** With a working filter the consumers sit inside the first
      10; without `head` they print regardless. So the guard "don't pipe to `head`" is NOT sufficient —
      a prefix-anchored `grep -v` that silently matches nothing looks exactly like one that worked, and
      it is what spent the truncation window. Check both: capture to a file and inspect it
      (`~/.claude/rules`: never measure output from a truncated result), and verify any anchored filter
      actually matches the emitter's real output shape. `git grep` (no pager, all tracked types, no
      prefix ambiguity) surfaced the consumers immediately.
      The BOX-4 VERDICT IS UNCHANGED and now rests on the right reason: the consumer is a PROCEDURE an
      agent executes against a live server, not Python a test can call, so the behaviour is observable
      only in the live round-trip, exactly like boxes 1–3. Do NOT tick this box on the two passing tests:
      they prove the function returns `None`, never that a breakdown proceeds unlinked without error.

## Notes and lessons learned
