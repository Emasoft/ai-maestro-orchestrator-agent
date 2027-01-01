# H1 label-taxonomy migration — batch coordinator-templates

13 files migrated to the canonical `status:<column>` spellings (SSOT:
`shared/amoa_kanban_vocab.py::STATUS_LABEL_COLORS`).

## Files touched

- skills/amoa-remote-agent-coordinator/templates/github-projects-guide.md — replaced 8-column
  table with ratified 17-column form; fixed all label strings.
- skills/amoa-remote-agent-coordinator/templates/github/AGENT_SYNC_CHECKLIST-part1-github-issues.md
- skills/amoa-remote-agent-coordinator/templates/github/AGENT_SYNC_CHECKLIST-part3-environment-registration.md
- skills/amoa-remote-agent-coordinator/templates/github/AGENT_SYNC_CHECKLIST-part4-automation-troubleshooting.md
- skills/amoa-remote-agent-coordinator/templates/github/AGENT_SYNC_CHECKLIST.md
- skills/amoa-remote-agent-coordinator/templates/github/ISSUE_TEMPLATE.md
- skills/amoa-remote-agent-coordinator/templates/github/KANBAN_SYNC_PROTOCOL-part1-synchronization-rules.md
  — also rewrote Rule 4/5/6/7 to the two-step dev->testing->ai_review flow (assignee never adds
  status:ai_review directly).
- skills/amoa-remote-agent-coordinator/templates/github/KANBAN_SYNC_PROTOCOL-part2-transitions-and-commands.md
  — kept the already-fixed Testing flow; fixed remaining ai-review/human-review/merge-release/
  done/backlog/in-progress spellings; mermaid diagram nodes renamed to canonical column names.
- skills/amoa-remote-agent-coordinator/templates/github/KANBAN_SYNC_PROTOCOL-part3-automation-and-troubleshooting.md
  — fixed the `case "$NEW_STATUS"` label map (added Testing branch, canonical labels).
- skills/amoa-remote-agent-coordinator/templates/github/KANBAN_SYNC_PROTOCOL.md — replaced
  8-column table + quick-reference + ASCII transition diagram with the ratified 17-column form.
- skills/amoa-remote-agent-coordinator/templates/github/PR_TEMPLATE-part3-cli-automation.md — PR
  creation now labels status:testing (assignee's own move), with an explanatory comment; never
  status:ai_review directly.
- skills/amoa-remote-agent-coordinator/templates/github/PROJECT_SETUP.md — full 17-label `gh label
  create` block (SSOT colors/descriptions); column-structure enumeration and both single-select
  field option lists expanded to the 17 columns.
- skills/amoa-remote-agent-coordinator/templates/toolchain/BASE_TOOLCHAIN.md — full 17-label
  table (SSOT colors/descriptions).

## Verification

```
grep -nE "status:(backlog|done|merge-release|in-progress|in_progress|ai-review|human-review|live-auditing)" <all 13 files>
```
0 hits (exit 1). No sed/scripts used — all edits via the Edit tool.
