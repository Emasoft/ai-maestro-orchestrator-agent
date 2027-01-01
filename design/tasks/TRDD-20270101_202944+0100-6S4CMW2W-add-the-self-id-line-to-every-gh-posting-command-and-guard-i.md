---
trdd-id: 6S4CMW2W
title: Add the self-ID line to every gh posting command and guard it
column: todo
status: tasked
created: 2027-01-01T20:29:44+0100
updated: 2027-01-01T20:29:44+0100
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
approval-datetime: 2027-01-01T20:29:44+0100
---

# Add the self-ID line to every gh posting command and guard it

GitHub issue #34, Pattern A. PRRD G1.2 requires every text posted to GitHub to begin with the self-identification line. On 2027-01-01, 134 of 140 gh posting commands in shipped files lacked it (61 files). The full site list is the report named issue34-self-id-gap in reports/orchestrator/.

## Plan

1. Decide the author of each site: the orchestrator uses the filled-in form, a remote implementer keeps the <plugin-or-role> placeholder.
2. Insert the line at the start of each posted body. Bodies read from a file or a variable get it where that file or variable is built.
3. Add a unit test that parses every gh posting command and fails when the body does not start with the line.
4. Report on issue #34 and ask the MANAGER to verify, because R41.5 forbids self-approval.

## Acceptance

- [ ] The new test fails on commit 4d99c9b and passes after the fix.
- [ ] No @-handle is introduced (tests/unit/test_no_github_mentions.py passes).
- [ ] The result is posted on issue #34.

## Approval log

- 2027-01-01T20:29:44+0100 — MANDATE issued by main-agent@ai-maestro-orchestrator-agent (min-approval-requirement: none). Pre-approved: issuer authority >= required approver. No approval request was sent.
