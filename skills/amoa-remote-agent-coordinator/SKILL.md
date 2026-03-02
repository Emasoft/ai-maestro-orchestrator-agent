---
name: amoa-remote-agent-coordinator
description: "Use when coordinating remote AI agents. Trigger with task delegation or multi-agent coordination requests."
license: Apache-2.0
compatibility: Requires AI Maestro messaging system (AMP, handles routing automatically). Python 3.9+ for LSP management scripts. Requires AI Maestro installed.
metadata:
  author: Emasoft
  version: 1.2.0
context: fork
user-invocable: false
agent: amoa-main
workflow-instruction: "Step 17"
procedure: "proc-execute-task"
---

# Remote Agent Coordinator

## Overview

The Remote Agent Coordinator enables the AMOA (AI Maestro Orchestrator Agent) to delegate coding tasks to remote AI agents and human developers via the AI Maestro messaging system. This is the ONLY mechanism through which actual code is written.

**Critical Principle**: The orchestrator NEVER writes code. It creates precise instructions and sends them to remote agents who execute the coding work.

## Prerequisites

- AI Maestro messaging system (AMP) running
- Python 3.9+ for LSP management scripts
- Remote agents registered and available
- GitHub CLI (gh) for issue management

## Output

| Output Type | Format | Location |
|-------------|--------|----------|
| Agent roster | JSON file | `agent_roster.json` |
| Task delegation messages | AI Maestro message | Sent via API |
| Progress reports | AI Maestro message | Received via API |
| Verification loop state | JSON tracking | In-memory or file |
| Escalation messages | AI Maestro message | Sent to orchestrator-master |

## Instructions

Follow these steps when coordinating remote agents:

1. Verify AI Maestro is running and remote agents are registered
2. Review the task requirements and prepare delegation instructions
3. Include ACK protocol instructions in every task message (see MANDATORY section below)
4. Send task delegation message via AI Maestro using the `agent-messaging` skill with complete instruction format
5. Wait for agent acknowledgment (timeout: 5 minutes)
6. Monitor progress proactively every 10-15 minutes during active work
7. Enforce 4-verification-loop protocol before approving any PR requests
8. Review completion reports against acceptance criteria
9. Escalate to user when architecture/security decisions are needed

---

## Checklist

Copy this checklist and track your progress:

- [ ] AI Maestro messaging system is running and accessible
- [ ] Remote agents are registered and available in agent roster
- [ ] Task delegation includes ACK protocol instructions block
- [ ] Task delegation includes PR notification requirement
- [ ] Task delegation includes complete instruction format (context, scope, interface, files, tests, completion criteria)
- [ ] Agent acknowledgment received within 5 minutes
- [ ] Proactive progress monitoring active (polling every 10-15 minutes)
- [ ] 4-verification-loop protocol enforced before PR approval
- [ ] Completion report reviewed against acceptance criteria
- [ ] LSP servers verified for agent's working language
- [ ] All escalations resolved before considering task complete

---

## Quick Reference: Core Protocols

| Protocol | Reference | Use When |
|----------|-----------|----------|
| Acknowledgment | [echo-acknowledgment-protocol.md](./references/echo-acknowledgment-protocol.md) | Task requires confirmation of receipt |
| 4-Verification Loops | [verification-loops-protocol.md](./references/verification-loops-protocol.md) | Agent requests PR permission |
    - Table of Contents
    - 0 Overview
    - 0 The Verification Flow
    - 1 Understanding the 5 PR Requests Cycle
    - 0 Step-by-Step Implementation
    - 1 Including PR Notification Requirement in Task Assignment
    - 2 Responding to Agent PR Requests with Verification Messages
    - 3 Tracking Verification State Per Task
    - Verification State Tracker
    - 4 Waiting for Next PR Request After Each Verification Report
    - 5 Making the Final Decision on the 5th PR Request
    - 0 Summary: The 5 PR Requests
    - 0 Enforcement Rules
    - 1 What the Orchestrator MUST NOT Do
    - 2 What the Orchestrator MUST Do
    - 0 Troubleshooting
    - Problem: Agent Creates PR Without Waiting for Approval
    - Problem: Agent Claims "No Issues Found" But Issues Exist
    - Problem: Verification Loop Count Lost
    - Problem: Agent Skipping Verification Steps
    - Problem: Endless Loop - Issues Keep Appearing
    - --
| Progress Monitoring | [progress-monitoring-protocol.md](./references/progress-monitoring-protocol.md) | Tracking agent progress |
    - Table of Contents
    - 0 Overview
    - 0 Proactive Monitoring Principles
    - 0 Status Request Protocol
    - 1 Checking Agent Status (PROACTIVELY)
    - 2 Expected Update Events by Task Type
    - 3 Proactive Status Request Timeline
    - 0 Proactive Unblocking Protocol
    - 1 When an Agent Reports Being Blocked
    - 0 Task Completion Enforcement
    - 1 Verifying All Acceptance Criteria Are Met
    - 0 No Update Protocol (Proactive Escalation)
    - 1 Escalation Timeline When Agent Goes Silent
    - 0 Message Templates
    - 1 Status Request Message
    - 2 Unblocking Assistance Message
    - 3 Completion Verification Message
    - 0 Troubleshooting
    - Problem: Agent Goes Silent During Task
    - Problem: Agent Reports Progress But No Actual Work
    - Problem: Agent Keeps Reporting "Almost Done"
    - Problem: Agent Claims Complete But Acceptance Criteria Not Met
    - Problem: Proactive Checks Interrupt Agent's Flow
    - Problem: Multiple Blocked Agents Create Backlog
    - Problem: Agent Unblocking Attempts Not Working
    - --
| Error Handling | [error-handling-protocol.md](./references/error-handling-protocol.md) | Agent reports being blocked |
    - Table of Contents
    - 0 Overview
    - 1 FAIL-FAST Principle
    - 2 When Agents Must Stop and Report
    - 0 Error Reporting Format
    - 1 Error Report Message Schema
    - 2 Error Types
    - 0 Orchestrator Response to Errors
    - 1 Acknowledging Error Reports
    - 2 Providing Solutions
    - 3 Escalation When Needed
    - 0 Troubleshooting
    - Problem: Agent Not Reporting Errors
    - Problem: Agent Reports Same Error Repeatedly
    - Problem: Unclear Error Type
    - Problem: False Blocker Reports
    - --
| Escalation | [escalation-procedures.md](./references/escalation-procedures.md) | Issue requires user decision |
    - **[If you need to understand the escalation hierarchy](#escalation-hierarchy)** - Learn which authority level handles which types of decisions
    - **[If a remote agent can handle something autonomously](#what-remote-agents-handle-level-0)** - Identify what agents resolve without escalation
    - **[If the orchestrator needs to make a decision](#what-orchestrator-handles-level-1)** - See what requires orchestrator-level decisions
    - **[If you need to escalate to the user](#what-requires-user-escalation-level-2)** - Determine when user involvement is required and with what priority
    - **[If you need to format an escalation message](#escalation-message-formats)** - Use proper message structures for different escalation types
    - **[If you need to handle different escalation categories](#escalation-categories)** - Understand security, architecture, dependency, and resource escalations
    - **[If you're waiting for an escalation response](#escalation-response-handling)** - Know how to handle user responses and no-response scenarios
    - **[If you need to manage the escalation queue](#escalation-queue-management)** - Track and prioritize pending escalations
    - **[If you want best practices for escalation](#dos-and-donts)** - Learn what to do and avoid when escalating
    - **[If you need to track escalation metrics](#metrics)** - Monitor escalation patterns and identify improvements

---

## MANDATORY: Acknowledgment Protocol

**CRITICAL**: Remote agents DO NOT have this skill. The orchestrator MUST teach them the ACK protocol BY INCLUDING IT IN EVERY TASK DELEGATION MESSAGE.

**ACK template to copy-paste**: See [echo-acknowledgment-protocol.md](./references/echo-acknowledgment-protocol.md) section 2.3 for the exact template block.

**Full protocol details**: [echo-acknowledgment-protocol.md](./references/echo-acknowledgment-protocol.md)
- 1.0 Purpose and triggers
- 2.0 Message Types: Instructions vs Conversations
- 3.0 ACK Format and Examples (includes template block)
- 4.0 Timeout handling (5 min wait, reminder, reassign)
- 5.0 Proactive enforcement by orchestrator

---

## AI Maestro Messaging

**For messaging, use the official AI Maestro skill:** `~/.claude/skills/agent-messaging/SKILL.md`

### Message Types

| Type | Purpose | When to Use |
|------|---------|-------------|
| `task` | Assign new coding task | Starting work on feature/fix |
| `fix-request` | Request code fix | After PR review finds issues |
| `status-request` | Check on progress | No update received |
| `approval` | Approve completed work | After successful review |
| `escalation` | Escalate to user | Architecture/security decision |

**Full protocol details**: [messaging-protocol.md](./references/messaging-protocol.md)
    - IMPORTANT: Official Skill Reference
    - Overview
    - Document Structure
    - Part 1: API and Schema Reference
    - Part 2: Sending and Receiving Messages
    - Part 3: Message Types by Category
    - Part 4: Agents, Errors, and Best Practices
    - Part 5: Notifications and Response Expectations
    - Part 6: Timeouts and Protocol Integration
    - Part 7: Troubleshooting
    - Quick Reference
    - Essential Commands
    - Priority Quick Guide
    - Required Message Fields
    - Navigation
    - --
- 1.0 Sending Messages
- 2.0 Message priorities and timeouts
- 3.0 Task Management messages
- 4.0 Status and Progress messages
- 5.0 Approvals and Rejections
- 6.0 Error Handling

---

## Task Instruction Format

Every task instruction MUST include:
1. **ACK Instructions Block** (at top)
2. **PR Notification Requirement** (mandatory)
3. **Context** - What problem is being solved
4. **Scope** - Exact boundaries (DO/DO NOT lists)
5. **Interface Contract** - Input/output specifications
6. **Files to Modify** - Specific files in scope
7. **Test Requirements** - What tests must pass
8. **Completion Criteria** - How to know when done

**Full template and examples**: [task-instruction-format.md](./references/task-instruction-format.md)
    - This document is the **index** for task instruction format documentation. Each section below links to detailed reference files.
    - ### Quick Reference
    - **[Overview](#overview)** - Critical principle: teach agents in every message
    - **[Agent Response Templates](#agent-response-templates)** - Templates to link in task delegations
    - **[Mandatory ACK Block](#mandatory-ack-block)** - Include this in EVERY task delegation
    - ### Detailed References
    - | Reference File | Contents |
    - |----------------|----------|
    - | [task-instruction-format-part1-template.md](task-instruction-format-part1-template.md) | Complete task instruction template with all sections |
    - | [task-instruction-format-part2-config-monitoring.md](task-instruction-format-part2-config-monitoring.md) | Project configuration patterns and progress monitoring |
    - | [task-instruction-format-part3-errors-integration.md](task-instruction-format-part3-errors-integration.md) | Error handling, blockers, protocol integration, examples |
    - --
- 1.0 Complete instruction template
- 2.0 Example filled-in instruction
- 3.0 Config reference patterns
- 4.0 Error states and escalation

---

## Agent Response Templates

Include template references in EVERY task delegation:

| Template | Path | Purpose |
|----------|------|---------|
| ACK Response | `templates/ack-response.md` | How to acknowledge task receipt |
| Completion Report | `templates/completion-report.md` | How to report task completion |
| Status Update | `templates/status-update.md` | How to send progress updates |

**Full details**: [agent-response-templates.md](./references/agent-response-templates.md)
- 1.0 Available templates
- 2.0 Including templates in delegations
- 3.0 Generating ad-hoc skills for complex tasks

---

## Agent Onboarding

Before any agent can receive real tasks, they must complete onboarding.

**Quick flow**:
1. Agent reads required documentation
2. Agent sets up environment
3. Agent completes verification task
4. Agent sends registration message
5. Orchestrator approves registration

**Full onboarding guide**: [agent-onboarding.md](./references/agent-onboarding.md)
    - *When starting agent onboarding** → [Onboarding Checklist](#onboarding-checklist)
    - *When setting up your development environment** → [Environment Setup](#environment-setup)
    - *When verifying agent capability through a test task** → [Verification Task](#verification-task)
    - *When learning required project knowledge** → [Required Reading List](#required-reading-list)
    - *When joining the project agent roster** → [Roster Registration](#roster-registration)
    - *When encountering setup or environment problems** → [Common Setup Issues](#common-setup-issues)
    - *When onboarding is complete** → [Next Steps After Onboarding](#next-steps-after-onboarding)
    - --
- 1.0 Onboarding Checklist
- 2.0 Environment Setup
- 3.0 Verification Task
- 4.0 Required Reading List
- 5.0 Roster Registration

**Agent registration format**: [agent-registration.md](./references/agent-registration.md)
- 1.0 Registration fields
- 2.0 Agent Roster management
- 3.0 Availability states

---

## MANDATORY: 4-Verification-Loops Before PR

**CRITICAL**: For EACH TASK, require 4 verification loops BEFORE allowing PR creation. The agent will make 5 PR requests total - respond to the first 4 with "Check your changes for errors", then approve or reject on the 5th.

**Full protocol with table**: [verification-loops-protocol.md](./references/verification-loops-protocol.md)
- 1.0 Understanding the 5 PR requests cycle
- 2.0 Verification message templates
- 3.0 Tracking verification state per task
- 4.0 Summary table: The 5 PR Requests (orchestrator responses)
- 5.0 Enforcement rules (MUST/MUST NOT)

---

## Progress Monitoring (PROACTIVE)

**CRITICAL**: Do not wait passively for updates - actively reach out.

### Proactive Monitoring Principles

1. **PROACTIVELY poll** every 10-15 minutes during active work
2. **PROACTIVELY send** status request if no update received
3. **PROACTIVELY offer** solutions when agents report blockers
4. **PROACTIVELY verify** agents don't stop until ALL tasks complete

**Full protocol**: [progress-monitoring-protocol.md](./references/progress-monitoring-protocol.md)
    - Table of Contents
    - 0 Overview
    - 0 Proactive Monitoring Principles
    - 0 Status Request Protocol
    - 1 Checking Agent Status (PROACTIVELY)
    - 2 Expected Update Events by Task Type
    - 3 Proactive Status Request Timeline
    - 0 Proactive Unblocking Protocol
    - 1 When an Agent Reports Being Blocked
    - 0 Task Completion Enforcement
    - 1 Verifying All Acceptance Criteria Are Met
    - 0 No Update Protocol (Proactive Escalation)
    - 1 Escalation Timeline When Agent Goes Silent
    - 0 Message Templates
    - 1 Status Request Message
    - 2 Unblocking Assistance Message
    - 3 Completion Verification Message
    - 0 Troubleshooting
    - Problem: Agent Goes Silent During Task
    - Problem: Agent Reports Progress But No Actual Work
    - Problem: Agent Keeps Reporting "Almost Done"
    - Problem: Agent Claims Complete But Acceptance Criteria Not Met
    - Problem: Proactive Checks Interrupt Agent's Flow
    - Problem: Multiple Blocked Agents Create Backlog
    - Problem: Agent Unblocking Attempts Not Working
    - --
- 1.0 Polling intervals by task type
- 2.0 Status request messages
- 3.0 Unblocking protocol
- 4.0 No-update escalation timeline

---

## Error Handling

Remote agents must follow **FAIL-FAST**:
- NO workarounds
- NO fallbacks
- If blocked, REPORT and WAIT

**Full protocol**: [error-handling-protocol.md](./references/error-handling-protocol.md)
    - Table of Contents
    - 0 Overview
    - 1 FAIL-FAST Principle
    - 2 When Agents Must Stop and Report
    - 0 Error Reporting Format
    - 1 Error Report Message Schema
    - 2 Error Types
    - 0 Orchestrator Response to Errors
    - 1 Acknowledging Error Reports
    - 2 Providing Solutions
    - 3 Escalation When Needed
    - 0 Troubleshooting
    - Problem: Agent Not Reporting Errors
    - Problem: Agent Reports Same Error Repeatedly
    - Problem: Unclear Error Type
    - Problem: False Blocker Reports
    - --
- 1.0 FAIL-FAST principle
- 2.0 Error report message format
- 3.0 Orchestrator response procedures

---

## Overnight Autonomous Operation

**Prerequisites before leaving**:
1. Agent Roster verified
2. GitHub Project ready
3. Branch permissions set
4. AI Maestro running
5. Tasks queued

**Full guide**: [overnight-operation.md](./references/overnight-operation.md)
    - **When preparing infrastructure for overnight operation** → [Prerequisites Checklist](#prerequisites-checklist)
    - **When handing off tasks to the orchestrator before leaving** → [User Handoff Protocol](#user-handoff-protocol)
    - **When monitoring autonomous task execution** → [Operation Flow](#operation-flow)
    - **When agents encounter issues requiring escalation** → [Escalation During Autonomous Operation](#escalation-during-autonomous-operation)
    - **When agents or systems fail during autonomous operation** → [Recovery Procedures](#recovery-procedures)
    - **When tuning autonomous operation behavior** → [Configuration](#configuration)
    - **When planning and executing autonomous sessions** → [Best Practices](#best-practices)
- 1.0 Prerequisites Checklist
- 2.0 User Handoff Protocol
- 3.0 Operation Flow
- 4.0 Escalation rules during autonomous operation
- 5.0 Recovery procedures

---

## Escalation Protocol

**Escalate to user when**:
- Architecture decisions not covered by methodology
- Security vulnerabilities discovered
- Dependency conflicts requiring user choice
- Test failures suggesting spec issues

**Full procedures**: [escalation-procedures.md](./references/escalation-procedures.md)
    - **[If you need to understand the escalation hierarchy](#escalation-hierarchy)** - Learn which authority level handles which types of decisions
    - **[If a remote agent can handle something autonomously](#what-remote-agents-handle-level-0)** - Identify what agents resolve without escalation
    - **[If the orchestrator needs to make a decision](#what-orchestrator-handles-level-1)** - See what requires orchestrator-level decisions
    - **[If you need to escalate to the user](#what-requires-user-escalation-level-2)** - Determine when user involvement is required and with what priority
    - **[If you need to format an escalation message](#escalation-message-formats)** - Use proper message structures for different escalation types
    - **[If you need to handle different escalation categories](#escalation-categories)** - Understand security, architecture, dependency, and resource escalations
    - **[If you're waiting for an escalation response](#escalation-response-handling)** - Know how to handle user responses and no-response scenarios
    - **[If you need to manage the escalation queue](#escalation-queue-management)** - Track and prioritize pending escalations
    - **[If you want best practices for escalation](#dos-and-donts)** - Learn what to do and avoid when escalating
    - **[If you need to track escalation metrics](#metrics)** - Monitor escalation patterns and identify improvements
- 1.0 Escalation hierarchy (Level 0-2)
- 2.0 Escalation message formats
- 3.0 Escalation categories
- 4.0 Queue management

---

## LSP Server Requirements

Remote agents MUST have LSP servers installed for working languages. Verify LSP availability before assigning tasks.

**LSP References**:
- [lsp-servers-overview.md](./references/lsp-servers-overview.md) - Available plugins table, install commands, configuration
    - Table of Contents
    - What Are LSP Servers
    - Benefits for Remote Agents
    - Available LSP Plugins
    - Configuration Methods
    - Dedicated .lsp.json
    - Inline in plugin.json
    - Configuration Fields
    - Required
    - Optional
    - Enforcement Requirements
    - Official Documentation
    - --
- [lsp-installation-guide.md](./references/lsp-installation-guide.md) - Per-language installation
- [lsp-enforcement-checklist.md](./references/lsp-enforcement-checklist.md) - Pre-assignment verification
    - Parts Overview
    - Quick Navigation by Task
    - Setting Up LSP
    - Installing Missing LSP Servers
    - Validating Agent Work
    - Troubleshooting LSP Issues
    - Enforcement Workflow
    - Languages Covered
    - --
    - This checklist has been split into 3 parts for easier navigation and context efficiency.
- [orchestrator-lsp-management.md](./references/orchestrator-lsp-management.md) - Orchestrator LSP guide
    - When setting up the orchestrator for the first time
    - When assigning a task to a remote agent
    - When an agent reports LSP problems
    - When the agent completes work
    - When you need to understand the orchestrator's role
    - When you need reference material
    - When you need practical workflow examples
    - When you need to troubleshoot LSP issues
    - When implementing automated orchestration
    - --

---

## Toolchain Template System

Templates provide pre-configured setups for rapid project initialization.

| Category | Purpose |
|----------|---------|
| Toolchain | Language-specific dev configs |
| Handoff | Task delegation formats |
| Report | Status reporting formats |
| GitHub | Kanban and project tracking |

**Full guide**: [toolchain-template-system.md](./references/toolchain-template-system.md)
- 1.0 Template categories
- 2.0 Using compile_template.py
- 3.0 Including templates in delegations

**Template index**: `templates/TEMPLATE_INDEX.md`

---

## Document Storage Protocol

Documents are NEVER embedded in AI Maestro messages - only GitHub issue comment URLs.

**Rules**:
1. Upload to GitHub issue comment as attachment
2. Share URL only in messages
3. Require ACK with SHA256 hash
4. Lock files read-only after download

**Full protocol**: [document-storage-protocol.md](./references/document-storage-protocol.md)
- 1.0 Storage architecture
- 2.0 Document delivery rules
- 3.0 Orchestrator scripts
- 4.0 Remote agent storage skill

---

## Orchestrator Rules

**RULE 15 - No Implementation**: The orchestrator NEVER writes code, runs builds, edits source files, or sets up infrastructure. See [rule-15-no-implementation.md](./references/rule-15-no-implementation.md).
    - Table of Contents
    - 0 Overview
    - 0 What the Orchestrator NEVER Does
    - 1 Never Write Code
    - 2 Never Run Builds
    - 3 Never Edit Source Files
    - 4 Never Set Up Infrastructure
    - 0 Task Delegation Self-Check
    - 1 Pre-Delegation Verification
    - 2 Self-Check Questions
    - 0 Correct vs Incorrect Usage
    - 1 Common Scenarios and Proper Handling
    - 2 Examples of Violations
    - --

**RULE 14 - Immutable Requirements**: Every task delegation MUST include requirement references, forbidden actions, and escalation protocol. See [rule-14-immutable-requirements.md](./references/rule-14-immutable-requirements.md).
    - Table of Contents
    - 0 Overview
    - 0 Mandatory Task Delegation Elements
    - 1 Requirement Reference Section
    - User Requirements (IMMUTABLE)
    - 2 Forbidden Actions Block
    - FORBIDDEN (RULE 14 Violations)
    - 3 Escalation Protocol Section
    - If Requirements Have Issues
    - 0 Task Template Requirements
    - 1 Updating All Task Delegation Templates
    - 2 Verification Checklist
    - 0 Violation Handling
    - 1 When Remote Agent Reports a Violation
    - 2 Requirement Issue Report Format
    - Requirement Issue Report
    - Issue Description
    - Agent's Concern
    - Options
    - Recommendation
    - 3 User Decision Workflow
    - --

---

## Additional References

| Document | Use When |
|----------|----------|
| [central-configuration.md](./references/central-configuration.md) | Setting up `design/` directory structure |
    - Document Structure
    - Quick Navigation
    - If you need to understand why central configuration matters
    - If you need to set up the `design/` directory structure
    - If you need to create toolchain.md
    - If you need to create standards.md
    - If you need to create environment.md
    - If you need to create decisions.md (ADRs)
    - If you need to create requirements.md
    - If you need to create architecture.md
    - If you need to create interfaces.md
    - If you need to reference configs in task messages
    - If you need to update a configuration file
    - If config changes affect active agents
    - If you want to follow best practices for config management
    - If config management is not working as expected
    - Quick Reference
    - Related Documentation
    - --
    - This document has been split into multiple parts for easier reading. Each part focuses on a specific aspect of central configuration management.
| [change-notification-protocol.md](./references/change-notification-protocol.md) | Notifying agents of config changes |
    - Table of Contents
    - Purpose
    - Notification Types
    - Toolchain Update
    - Specification Update
    - Priority Change
    - Dependency Update
    - Agent Response
    - Urgency Levels
    - Broadcast vs Targeted
    - Broadcast (All Agents)
    - Targeted (Specific Agents)
    - Integration
    - Acknowledgment Flow
    - Flow Steps
    - Reminder Notification Format
    - Escalation Criteria
    - Error States
    - Error Response Format
    - Partial Application Response
    - Expanded Integration
    - Troubleshooting
    - Problem: Agent Ignores Change Notifications
    - Problem: Breaking Change Causes Agent Failure
    - Problem: Agent Environment Cannot Support Change
    - Problem: Broadcast Notification Overwhelms System
    - Problem: Notification Lost During Agent Downtime
    - Problem: Conflicting Changes Sent
    - Problem: Partial Application With No Resolution
    - --
| [artifact-sharing-protocol.md](./references/artifact-sharing-protocol.md) | Sharing build artifacts between agents |
    - When you need to understand artifact categories
    - When you need to choose a sharing method
    - When you need to document what was shared
    - When you need to request artifacts from agents
    - When you need to clean up old artifacts
    - When you need to secure artifact sharing
    - When sharing times out
    - When sharing fails
    - When you need to integrate with other protocols
| [bug-reporting-protocol.md](./references/bug-reporting-protocol.md) | Receiving and handling bug reports |
    - Purpose
    - When to Use
    - Document Structure
    - Part 1: Schema and Severity Levels
    - Part 2: Response Flow and Escalation
    - Part 3: Error States
    - Part 4: Verification, Best Practices, and Troubleshooting
    - Quick Reference
    - Message Types
    - Severity Quick Guide
    - Bug Report Minimal Example
    - Bug Fix Report Minimal Example
    - Integration
    - --
| [skill-format-comparison.md](./references/skill-format-comparison.md) | Comparing Open Spec vs Claude Code Skills |
    - When comparing Open Spec vs Claude Code Skills
    - When checking frontmatter field compatibility
    - When using the Open Agent Skills Specification
    - When using Claude Code Skills features
    - When checking compatibility between formats
    - When writing for maximum portability
    - When validating skills
    - When following best practices
    - When you need external references
| [skill-authoring-best-practices.md](./references/skill-authoring-best-practices.md) | Writing new skills |
    - When you need to understand core principles
    - When setting up skill structure and naming
    - When implementing progressive disclosure
    - When creating workflows and feedback loops
    - When writing skill content
    - When using common patterns
    - When creating executable scripts
    - When you need to avoid common mistakes
    - When evaluating and iterating on skills
    - When validating skill quality
| [skill-directory-structure.md](./references/skill-directory-structure.md) | Full skill directory structure |
    - 0 Top-Level Structure
    - 0 References Directory
    - 0 Scripts Directory
    - 0 Templates Directory
    - --
| [amcos-replacement-protocol.md](./references/amcos-replacement-protocol.md) | Agent failure or context loss replacement |
    - Overview
    - AMCOS Notification Format
    - Urgency Levels
    - Replacement Protocol Steps
    - Step 1: Acknowledge AMCOS Notification
    - Step 2: Compile Context for Failed Agent
    - Step 3: Generate Handoff Document
    - Task Assignment
    - Work Completed
    - Work Remaining
    - Context Transfer
    - Critical Information
    - Verification Requirements
    - Contact
    - Step 4: Reassign GitHub Project Tasks
    - Step 5: Send Handoff to Replacement Agent
    - Step 6: Wait for Acknowledgment
    - Step 7: Confirm to AMCOS
    - Quick Command Reference
    - Critical Rules
    - Rule 1: Preserve Task UUIDs
    - Rule 2: Reset Instruction Verification
    - Rule 3: Include ALL Context
    - Rule 4: Update Orchestrator State File
    - Rule 5: RULE 14 Applies Through Replacement
    - IRON RULE: USER REQUIREMENTS ARE IMMUTABLE
    - Emergency Procedures
    - If Replacement Agent Also Fails
    - If Handoff Information Incomplete
    - If Original Task Requirements Unclear
    - Audit Trail
    - Handoff Quality Checklist
    - Context Transfer Best Practices
    - DO Include
    - DO NOT Include
    - Success Criteria
    - See Also
| [agent-types.md](./references/agent-types.md) | Worker agent types and role boundaries |
    - 1 AI Agents
    - 1 What are AI agents
    - 2 Communication via AI Maestro
    - 3 Session requirements
    - 4 Capabilities and limitations
    - 5 Best practices for AI agents
    - 2 Human Developers
    - 1 Communication via GitHub
    - 2 Assignment via GitHub Projects
    - 3 Progress tracking via PRs/Issues
    - 4 Best practices for human developers
    - 3 Comparing Agent Types
    - 4 Choosing the Right Agent Type
    - --
| [assignment-workflow.md](./references/assignment-workflow.md) | Agent availability and task-agent matching |
    - 1 Pre-Assignment Validation
    - 1 Module exists and is pending
    - 2 Agent is registered
    - 3 Agent is not overloaded
    - 2 Assignment Record Creation
    - 1 Task UUID generation
    - 2 Initial status values
    - 3 Assignment Message Generation
    - 4 State File Updates
    - 5 Post-Assignment Workflow
    - 6 Assignment Errors and Recovery
    - --
| [agent-communication-templates.md](./references/agent-communication-templates.md) | Standard message templates for agent communication |
    - 1 AI Agent Assignment Message Template
    - 2 AI Agent Verification Request Template
    - 3 AI Agent Progress Poll Template
    - 4 AI Agent Issue Response Template
    - 5 AI Agent Completion Acknowledgment Template
    - 6 AI Agent Reassignment Notification Template
    - 7 AI Agent Urgent Message Template
    - 8 Message Priority Guidelines
    - --

---

## Extended Coordination Protocols

For decision trees, mid-task updates, reassignment, blockers, multi-project coordination, and verification feedback, see [extended-coordination-protocols.md](./references/extended-coordination-protocols.md):
- 1. Core Decision Trees - When deciding whether to escalate, reassign, retry, or handle directly
- 2. Mid-Task Updates - When relaying requirement changes or priority shifts to agents mid-task
- 3. Reassignment Communication - When reassigning tasks between agents due to failure or recovery
- 4. Blocker Reports - When agents report blockers and the orchestrator must triage
- 5. Multi-Project Coordination - When tasks span multiple projects with cross-dependencies
- 6. Verification Feedback (Loops 2-4) - When providing progressive feedback during the 4-verification-loop cycle

---

## Examples

**Complete examples with code**: [examples-remote-coordination.md](./references/examples-remote-coordination.md)
- 1.0 Example: Onboard and Assign Task to New Agent (with curl commands)
- 2.0 Example: 4-Verification Loop Sequence (complete conversation flow, tracking table)
- 3.0 Example: Progress Monitoring Flow (polling commands, timeline, no-response handling)

---

## Error Handling

### Issue: AI Maestro messages not being delivered

**Cause**: API endpoint unreachable or agent identifier incorrect.

**Solution**:
1. Verify API health using the `agent-messaging` skill health check
2. Check agent ID format (use full session name, not alias)
3. Verify agent is registered in AI Maestro
4. Check network connectivity

### Issue: Agent responds but doesn't understand instructions

**Cause**: Instruction Verification Protocol not executed.

**Solution**:
1. Always execute Instruction Verification Protocol before implementation
2. Request agent to repeat key requirements in their own words
3. Correct any misunderstandings before authorizing work
4. Provide clarification for all questions asked

### Issue: Agent progress stalls without reporting blockers

**Cause**: Proactive polling not configured or agent not responding.

**Solution**:
1. Ensure 10-15 minute polling cycle is active
2. Include ALL mandatory poll questions (issues, unclear items, difficulties)
3. If no response after 2 polls, send escalation message using the `agent-messaging` skill
4. Consider reassigning if agent unresponsive

### Issue: Module assignment conflicts between agents

**Cause**: Same module assigned to multiple agents.

**Solution**:
1. Check current assignments: `/orchestration-status`
2. Use `/reassign-module` to move module to single agent
3. Notify previous assignee to stop work
4. Never assign same module to multiple agents simultaneously

### Issue: Agent completes work but PR fails verification

**Cause**: Acceptance criteria not met or 4-verification-loop not followed.

**Solution**:
1. Review PR against original acceptance criteria
2. Ensure agent followed 4-verification-loop protocol
3. Request fixes for failing criteria
4. Do NOT merge until all criteria pass

---

## Design Document Scripts

This script helps locate design documents when coordinating with remote agents:

| Script | Purpose | Usage |
|--------|---------|-------|
| `amoa_design_search.py` | Search design documents for task delegation | `python scripts/amoa_design_search.py --type <TYPE> --status <STATUS>` |

Use `amoa_design_search.py` when:
- Looking up design specifications to include in task delegations
- Finding related designs for context when assigning work
- Verifying design status before creating implementation tasks

### Script Location

The script is located at `../../scripts/amoa_design_search.py` relative to this skill.

---

## Resources

- [echo-acknowledgment-protocol.md](./references/echo-acknowledgment-protocol.md) - ACK protocol
    - Message Types: Instructions vs Conversations
    - When task acknowledgment is required
    - If agent receives task normally
    - If agent has questions about the task
    - If agent fails to acknowledge in time
    - If agent encounters resource or capability issues
    - During long task execution with checkpoints
    - Proactive enforcement by orchestrator
    - Message flow reference
    - Integration with other protocols
- [verification-loops-protocol.md](./references/verification-loops-protocol.md) - 4-verification loops
    - Table of Contents
    - 0 Overview
    - 0 The Verification Flow
    - 1 Understanding the 5 PR Requests Cycle
    - 0 Step-by-Step Implementation
    - 1 Including PR Notification Requirement in Task Assignment
    - 2 Responding to Agent PR Requests with Verification Messages
    - 3 Tracking Verification State Per Task
    - Verification State Tracker
    - 4 Waiting for Next PR Request After Each Verification Report
    - 5 Making the Final Decision on the 5th PR Request
    - 0 Summary: The 5 PR Requests
    - 0 Enforcement Rules
    - 1 What the Orchestrator MUST NOT Do
    - 2 What the Orchestrator MUST Do
    - 0 Troubleshooting
    - Problem: Agent Creates PR Without Waiting for Approval
    - Problem: Agent Claims "No Issues Found" But Issues Exist
    - Problem: Verification Loop Count Lost
    - Problem: Agent Skipping Verification Steps
    - Problem: Endless Loop - Issues Keep Appearing
    - --
- [progress-monitoring-protocol.md](./references/progress-monitoring-protocol.md) - Proactive monitoring
    - Table of Contents
    - 0 Overview
    - 0 Proactive Monitoring Principles
    - 0 Status Request Protocol
    - 1 Checking Agent Status (PROACTIVELY)
    - 2 Expected Update Events by Task Type
    - 3 Proactive Status Request Timeline
    - 0 Proactive Unblocking Protocol
    - 1 When an Agent Reports Being Blocked
    - 0 Task Completion Enforcement
    - 1 Verifying All Acceptance Criteria Are Met
    - 0 No Update Protocol (Proactive Escalation)
    - 1 Escalation Timeline When Agent Goes Silent
    - 0 Message Templates
    - 1 Status Request Message
    - 2 Unblocking Assistance Message
    - 3 Completion Verification Message
    - 0 Troubleshooting
    - Problem: Agent Goes Silent During Task
    - Problem: Agent Reports Progress But No Actual Work
    - Problem: Agent Keeps Reporting "Almost Done"
    - Problem: Agent Claims Complete But Acceptance Criteria Not Met
    - Problem: Proactive Checks Interrupt Agent's Flow
    - Problem: Multiple Blocked Agents Create Backlog
    - Problem: Agent Unblocking Attempts Not Working
    - --
- [error-handling-protocol.md](./references/error-handling-protocol.md) - FAIL-FAST principle
    - Table of Contents
    - 0 Overview
    - 1 FAIL-FAST Principle
    - 2 When Agents Must Stop and Report
    - 0 Error Reporting Format
    - 1 Error Report Message Schema
    - 2 Error Types
    - 0 Orchestrator Response to Errors
    - 1 Acknowledging Error Reports
    - 2 Providing Solutions
    - 3 Escalation When Needed
    - 0 Troubleshooting
    - Problem: Agent Not Reporting Errors
    - Problem: Agent Reports Same Error Repeatedly
    - Problem: Unclear Error Type
    - Problem: False Blocker Reports
    - --
- [escalation-procedures.md](./references/escalation-procedures.md) - Escalation hierarchy
    - **[If you need to understand the escalation hierarchy](#escalation-hierarchy)** - Learn which authority level handles which types of decisions
    - **[If a remote agent can handle something autonomously](#what-remote-agents-handle-level-0)** - Identify what agents resolve without escalation
    - **[If the orchestrator needs to make a decision](#what-orchestrator-handles-level-1)** - See what requires orchestrator-level decisions
    - **[If you need to escalate to the user](#what-requires-user-escalation-level-2)** - Determine when user involvement is required and with what priority
    - **[If you need to format an escalation message](#escalation-message-formats)** - Use proper message structures for different escalation types
    - **[If you need to handle different escalation categories](#escalation-categories)** - Understand security, architecture, dependency, and resource escalations
    - **[If you're waiting for an escalation response](#escalation-response-handling)** - Know how to handle user responses and no-response scenarios
    - **[If you need to manage the escalation queue](#escalation-queue-management)** - Track and prioritize pending escalations
    - **[If you want best practices for escalation](#dos-and-donts)** - Learn what to do and avoid when escalating
    - **[If you need to track escalation metrics](#metrics)** - Monitor escalation patterns and identify improvements
- [agent-onboarding.md](./references/agent-onboarding.md) - Onboarding checklist
    - *When starting agent onboarding** → [Onboarding Checklist](#onboarding-checklist)
    - *When setting up your development environment** → [Environment Setup](#environment-setup)
    - *When verifying agent capability through a test task** → [Verification Task](#verification-task)
    - *When learning required project knowledge** → [Required Reading List](#required-reading-list)
    - *When joining the project agent roster** → [Roster Registration](#roster-registration)
    - *When encountering setup or environment problems** → [Common Setup Issues](#common-setup-issues)
    - *When onboarding is complete** → [Next Steps After Onboarding](#next-steps-after-onboarding)
    - --
- [task-instruction-format.md](./references/task-instruction-format.md) - Instruction template
    - This document is the **index** for task instruction format documentation. Each section below links to detailed reference files.
    - ### Quick Reference
    - **[Overview](#overview)** - Critical principle: teach agents in every message
    - **[Agent Response Templates](#agent-response-templates)** - Templates to link in task delegations
    - **[Mandatory ACK Block](#mandatory-ack-block)** - Include this in EVERY task delegation
    - ### Detailed References
    - | Reference File | Contents |
    - |----------------|----------|
    - | [task-instruction-format-part1-template.md](task-instruction-format-part1-template.md) | Complete task instruction template with all sections |
    - | [task-instruction-format-part2-config-monitoring.md](task-instruction-format-part2-config-monitoring.md) | Project configuration patterns and progress monitoring |
    - | [task-instruction-format-part3-errors-integration.md](task-instruction-format-part3-errors-integration.md) | Error handling, blockers, protocol integration, examples |
    - --
- [overnight-operation.md](./references/overnight-operation.md) - Autonomous operation
    - **When preparing infrastructure for overnight operation** → [Prerequisites Checklist](#prerequisites-checklist)
    - **When handing off tasks to the orchestrator before leaving** → [User Handoff Protocol](#user-handoff-protocol)
    - **When monitoring autonomous task execution** → [Operation Flow](#operation-flow)
    - **When agents encounter issues requiring escalation** → [Escalation During Autonomous Operation](#escalation-during-autonomous-operation)
    - **When agents or systems fail during autonomous operation** → [Recovery Procedures](#recovery-procedures)
    - **When tuning autonomous operation behavior** → [Configuration](#configuration)
    - **When planning and executing autonomous sessions** → [Best Practices](#best-practices)
- [lsp-servers-overview.md](./references/lsp-servers-overview.md) - LSP requirements
    - Table of Contents
    - What Are LSP Servers
    - Benefits for Remote Agents
    - Available LSP Plugins
    - Configuration Methods
    - Dedicated .lsp.json
    - Inline in plugin.json
    - Configuration Fields
    - Required
    - Optional
    - Enforcement Requirements
    - Official Documentation
    - --
- [amcos-replacement-protocol.md](./references/amcos-replacement-protocol.md) - Agent replacement
    - Overview
    - AMCOS Notification Format
    - Urgency Levels
    - Replacement Protocol Steps
    - Step 1: Acknowledge AMCOS Notification
    - Step 2: Compile Context for Failed Agent
    - Step 3: Generate Handoff Document
    - Task Assignment
    - Work Completed
    - Work Remaining
    - Context Transfer
    - Critical Information
    - Verification Requirements
    - Contact
    - Step 4: Reassign GitHub Project Tasks
    - Step 5: Send Handoff to Replacement Agent
    - Step 6: Wait for Acknowledgment
    - Step 7: Confirm to AMCOS
    - Quick Command Reference
    - Critical Rules
    - Rule 1: Preserve Task UUIDs
    - Rule 2: Reset Instruction Verification
    - Rule 3: Include ALL Context
    - Rule 4: Update Orchestrator State File
    - Rule 5: RULE 14 Applies Through Replacement
    - IRON RULE: USER REQUIREMENTS ARE IMMUTABLE
    - Emergency Procedures
    - If Replacement Agent Also Fails
    - If Handoff Information Incomplete
    - If Original Task Requirements Unclear
    - Audit Trail
    - Handoff Quality Checklist
    - Context Transfer Best Practices
    - DO Include
    - DO NOT Include
    - Success Criteria
    - See Also
- [agent-types.md](./references/agent-types.md) - Agent type definitions
    - 1 AI Agents
    - 1 What are AI agents
    - 2 Communication via AI Maestro
    - 3 Session requirements
    - 4 Capabilities and limitations
    - 5 Best practices for AI agents
    - 2 Human Developers
    - 1 Communication via GitHub
    - 2 Assignment via GitHub Projects
    - 3 Progress tracking via PRs/Issues
    - 4 Best practices for human developers
    - 3 Comparing Agent Types
    - 4 Choosing the Right Agent Type
    - --
- [assignment-workflow.md](./references/assignment-workflow.md) - Agent assignment
    - 1 Pre-Assignment Validation
    - 1 Module exists and is pending
    - 2 Agent is registered
    - 3 Agent is not overloaded
    - 2 Assignment Record Creation
    - 1 Task UUID generation
    - 2 Initial status values
    - 3 Assignment Message Generation
    - 4 State File Updates
    - 5 Post-Assignment Workflow
    - 6 Assignment Errors and Recovery
    - --
- [agent-communication-templates.md](./references/agent-communication-templates.md) - Communication templates
    - 1 AI Agent Assignment Message Template
    - 2 AI Agent Verification Request Template
    - 3 AI Agent Progress Poll Template
    - 4 AI Agent Issue Response Template
    - 5 AI Agent Completion Acknowledgment Template
    - 6 AI Agent Reassignment Notification Template
    - 7 AI Agent Urgent Message Template
    - 8 Message Priority Guidelines
    - --
