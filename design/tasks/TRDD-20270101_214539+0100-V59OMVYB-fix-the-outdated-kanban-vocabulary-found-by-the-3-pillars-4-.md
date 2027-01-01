---
trdd-id: V59OMVYB
title: Fix the outdated kanban vocabulary found by the 3-pillars 4.0.0 audits
column: todo
status: tasked
created: 2027-01-01T21:45:39+0100
updated: 2027-01-01T21:45:39+0100
current-owner: main-agent@ai-maestro-orchestrator-agent
created-by: main-agent@ai-maestro-orchestrator-agent
task-type: docs
min-approval-requirement: none
scope: project
project-id: ai-maestro-orchestrator-agent
assignee: main-agent@ai-maestro-orchestrator-agent
mandate: true
mandated-by: none
approved: true
approval-judge: main-agent@ai-maestro-orchestrator-agent
approval-datetime: 2027-01-01T21:45:39+0100
---

# Fix the outdated kanban vocabulary found by the 3-pillars 4.0.0 audits

Two audits of 2026-10-01 list places where skills and docs still teach old column names or illegal transitions. Spot checks on 2027-01-01 found these still open: the 8-column board, merge-release and done, status:ready in 9 files, status:confirmed, and backburner to dev. The other findings were not rechecked.

Evidence, with file and line for each finding: the two 3pillars-v400 files in reports_dev/current/.

## Plan

1. Recheck each finding against the current files, because line numbers move.
2. Replace old names with the 22-column vocabulary in shared/amoa_kanban_vocab.py.
3. Add a unit test that fails when a shipped file teaches a status label outside that vocabulary.

## Acceptance

- [ ] Every finding in both audits is fixed or rejected with a reason.
- [ ] The new test fails before the fix and passes after it.

## Approval log

- 2027-01-01T21:45:39+0100 — MANDATE issued by main-agent@ai-maestro-orchestrator-agent (min-approval-requirement: none). Pre-approved: issuer authority >= required approver. No approval request was sent.
