---
trdd-id: FXQ4VKFZ
title: Publish v1.13.16 by updating the pipeline to CPV 5.39.8 and clearing strict findings
column: todo
status: tasked
created: 2027-01-01T21:13:43+0100
updated: 2027-01-01T21:13:43+0100
current-owner: main-agent@ai-maestro-orchestrator-agent
created-by: main-agent@ai-maestro-orchestrator-agent
task-type: infra
min-approval-requirement: none
scope: project
project-id: ai-maestro-orchestrator-agent
assignee: main-agent@ai-maestro-orchestrator-agent
mandate: true
mandated-by: none
approved: true
approval-judge: main-agent@ai-maestro-orchestrator-agent
approval-datetime: 2027-01-01T21:13:43+0100
---

# Publish v1.13.16 by updating the pipeline to CPV 5.39.8 and clearing strict findings

Everything from the retired development machine is on branch sync/cloud-move-20270101. It is not on main and not released, because scripts/publish.py is the only allowed way to push main and its validation step fails.

## Why the release is blocked

- publish.py pins CPV v5.8.0. Under uvx that version aborts with a false integrity manifest mismatch (CPV issues 243, 258, 261, fixed in v5.33.1).
- CPV v5.39.8 passes its integrity check. On commit 7688c99, before the branch merges, it reported 11 MAJOR, 37 MINOR and 5 NIT. On commit 630ffb8 it reported 11 MAJOR, 40 MINOR and 36 NIT. The added findings probably come from tracking reports/, but that was not checked. Pull request 37 is blocked: its Commitlint, Lint and Validate checks fail (read on 2027-01-01).
- Lint, mypy and 212 tests passed on commit 7688c99.

## Unfinished work

Branch wip/cpv-pipeline-5.39.8 holds a half-done update of publish.py, the workflows and the pre-push hook. It was stopped midway. Nothing on it has been tested. Its pre-push hook also runs strict validation on every branch push.

## Plan

1. Review the wip branch against the CPV 5.39.8 canon, or redo the update with the CPV fixer agent. Keep the rglob test lookup in Gate 4.
2. Check that publish.py no longer overwrites CHANGELOG.md, then rebuild the full history once with git-cliff. Keep .cliffignore: it hides superseded commits that were joined history-only.
3. Fix the findings at their source. Do not suppress rules or set skip variables.
4. Replace the seven example passwords and keys that the secrets shield flags with environment-variable references. They are documentation placeholders, not real secrets.
5. Run a publish dry run, then publish.

## Acceptance

- [ ] Strict validation reports 0 CRITICAL, MAJOR, MINOR and NIT.
- [ ] v1.13.16 is released and its CI is green.
- [ ] The sync and wip branches are merged or deleted.

## Approval log

- 2027-01-01T21:13:43+0100 — MANDATE issued by main-agent@ai-maestro-orchestrator-agent (min-approval-requirement: none). Pre-approved: issuer authority >= required approver. No approval request was sent.
