# AMOA Plugin Verification Checklist

You are reviewing files from the AI Maestro Orchestrator Agent (AMOA) Claude Code plugin (v1.5.3). Verify each file against the requirements below. Report any violations, inconsistencies, or missed changes.

## Governance Model Requirements (Issue #3)
- "AMAMA" must NOT appear anywhere — replaced with "EAMA" (Enterprise AI Maestro Agent)
- "project-independent" or "one per org" must NOT appear — replaced with "team-scoped (one per team)"
- Governance titles must be present where roles are discussed: manager, chief-of-staff, member
- EAMA is "team-scoped" not "organization-wide"

## Plugin Abstraction Principle (Issue #4)
- No Python script may contain hardcoded `http://localhost:23000` or any direct API URL
- No Python script may use `curl` subprocess to call AI Maestro API directly
- Scripts must use AMP wrapper scripts (`amp-send.sh`, `amp-inbox.sh`) for messaging
- No hardcoded session names like `DEFAULT_AMCOS_SESSION = "amcos-controller"`

## Agent Naming Convention (Issue #2)
- The main agent file must be named `ai-maestro-orchestrator-agent-main-agent.md`
- The old name `amoa-orchestrator-main-agent` must NOT appear anywhere
- `ai-maestro-orchestrator-agent.agent.toml` must exist at plugin root
- The `.agent.toml` must have `[agent].name = "ai-maestro-orchestrator-agent"`

## Governance Disclaimers (Issue #5)
- `docs/ROLE_BOUNDARIES.md` must contain a disclaimer noting it is a "local reference copy" and the authoritative source is the `team-governance` skill
- `docs/TEAM_REGISTRY_SPECIFICATION.md` must contain a similar disclaimer referencing the AI Maestro teams API
- `docs/AGENT_OPERATIONS.md` must contain a similar disclaimer referencing the agent registry API

## Status Mapping (Issue #6)
- `docs/STATUS_MAPPING.md` must exist with bidirectional mapping between AMOA 8-column kanban and AI Maestro 5-status system

## Marketplace Notification (Issue #1)
- `.github/workflows/notify-marketplace.yml` must exist
- Must trigger on push to main when `.claude-plugin/plugin.json` changes
- Must use `peter-evans/repository-dispatch@v3`
- Must dispatch to `23blocks-OS/ai-maestro-plugins`

## SKILL.md Requirements
- All SKILL.md files must be under 4000 characters
- All must contain required Nixtla sections: Overview, Prerequisites, Instructions, Output, Examples, Error Handling, Resources
- Examples sections must contain `Input:` or `Output:` keywords (or code blocks)
- All `<!-- TOC: ... -->` comments must use full heading text from referenced files

## Plugin Manifest
- `plugin.json` version must be `1.5.3`
- No unknown fields (like `categories`)

## General
- Version references in docs should be `1.5.3`
- No references to the old agent name `amoa-orchestrator-main-agent`
- No `python3` in scripts that should use `uv run` (exception: hooks.json uses `python3` for portability)

For each file, report:
- PASS: file meets all applicable requirements
- FAIL: list specific violations with line numbers if possible
- N/A: requirements don't apply to this file type
