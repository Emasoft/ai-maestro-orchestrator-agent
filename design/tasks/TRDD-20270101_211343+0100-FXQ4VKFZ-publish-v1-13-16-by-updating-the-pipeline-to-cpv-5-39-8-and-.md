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

main holds work that is newer than release v1.13.15. scripts/publish.py cannot release it, because its validation step fails.

## Why the release is blocked

- publish.py pins CPV v5.8.0. Under uvx that version aborts with a false integrity manifest mismatch (CPV issues 243, 258, 261, fixed in v5.33.1).
- CPV v5.39.8 passes its integrity check. On commit 7688c99 it reported 11 MAJOR, 37 MINOR and 5 NIT. The list is reports_dev/current/20270101-cpv-5.39.8-findings.txt.
- Lint, mypy and 212 tests passed on commit 7688c99.

## Unfinished work

Branch wip/cpv-pipeline-5.39.8 holds a half-done update of publish.py, the workflows and the pre-push hook. It was stopped midway. Nothing on it has been tested. Its pre-push hook also runs strict validation on every branch push. Take only commit 58c7c56 from it (cherry-pick). Do not merge the branch: its history carries outdated reports and stashes.

## Plan

1. Review the wip branch against the CPV 5.39.8 canon, or redo the update with the CPV fixer agent. Keep the rglob test lookup in Gate 4.
2. Check that publish.py no longer overwrites CHANGELOG.md, then rebuild the full history once with git-cliff.
3. Fix the findings at their source. Most MINOR findings are missing tables of contents; scripts_dev/embed_toc.py inserts them, but only the first 3 headings, and CPV wants all. It also skips files that have no contents section; its add_toc_section_to_file helper is never called. Do not suppress rules or set skip variables.
4. Replace the seven example passwords and keys that the secrets shield flags with environment-variable references. They are documentation placeholders, not real secrets.
5. Run a publish dry run, then publish.

## Acceptance

- [ ] Strict validation reports 0 CRITICAL, MAJOR, MINOR and NIT.
- [ ] v1.13.16 is released and its CI is green.
- [ ] The wip branch is used up and deleted.

## Approval log

- 2027-01-01T21:13:43+0100 — MANDATE issued by main-agent@ai-maestro-orchestrator-agent (min-approval-requirement: none). Pre-approved: issuer authority >= required approver. No approval request was sent.
