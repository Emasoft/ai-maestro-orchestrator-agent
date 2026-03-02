---
name: amoa-orchestration-patterns
description: "Use when coordinating work among multiple developers. Trigger with orchestration requests."
license: Apache-2.0
compatibility: Requires multiple developers or task agents, task tracking system (GitHub issues or similar), clear task definitions with success criteria, and communication channel for status updates. Requires AI Maestro installed.
metadata:
  author: Emasoft
  version: 2.4.0
context: fork
user-invocable: false
agent: amoa-main
workflow-instruction: "Steps 10, 12, 23, 24"
procedure: "proc-decompose-design, proc-create-task-plan, proc-handle-successful-pr, proc-iterate"
---

# Orchestration Patterns Skill

## Overview

This skill teaches how to coordinate work among multiple developers using orchestration patterns.

## Output

| Output Type | Description | Example |
|-------------|-------------|---------|
| TaskCreate calls | Task definitions with success criteria | `TaskCreate(subject="Implement module X", ...)` |
| Task assignments | Agent assignments via AI Maestro or Task tool | Message to remote-dev-001 with task details |
| Progress reports | Regular status updates from monitoring | "Task 1: 60% complete, Task 2: blocked on DB" |
| Completion signals | Verification of all tasks done | "All 5 tasks completed, ready for integration" |
| Escalation requests | Blocked task escalations to user/AMAMA | "Task 3 blocked: missing API credentials" |

## API Commands Reference

For AI Maestro messaging and Claude Code Tasks API, see [orchestration-api-commands.md](references/orchestration-api-commands.md):
- 1. AI Maestro Messaging for Remote Agents
  - 1.1 When to use AI Maestro vs Task tool
  - 1.2 Sending task assignments to remote agents
  - 1.3 Message types for AMOA
- 2. Claude Code Tasks API
  - 2.1 When to use TaskCreate, TaskUpdate, TaskList
  - 2.2 Creating tasks with success criteria
  - 2.3 Task lifecycle commands

## Core Concepts

**Orchestration** is the act of coordinating multiple concurrent tasks performed by different agents to achieve a common goal. An orchestrator:
- Breaks down work into independent tasks
- Assigns tasks to the right workers
- Tracks progress and unblocks stuck work
- Manages communication and feedback

## Prerequisites

1. Multiple developers or task agents available for parallel work
2. A way to track task status (GitHub issues, task lists, or similar)
3. Clear task definitions with success criteria
4. A communication channel for status updates and escalations

## Instructions

### Procedure Overview

1. **Phase 1: Task Decomposition** - Break down the goal into independent, parallelizable tasks
2. **Phase 2: Task Assignment** - Assign tasks to developers with clear instructions
3. **Phase 3: Progress Monitoring** - Track task completion and identify blocks
4. **Phase 4: Escalation & Unblocking** - Handle blocked tasks and escalate when needed
5. **Phase 5: Integration & Verification** - Combine results and verify completion

---

## Reference Files

### Task Complexity Classifier ([references/task-complexity-classifier.md](references/task-complexity-classifier.md))

Evaluate task complexity to determine appropriate planning investment.

**Contents:**
- Classification Process - When deciding if a task needs planning
- Simple/Medium/Complex Task classification criteria
- Practical Tips and Anti-Patterns

**Read first** - Understanding task complexity guides all subsequent decisions.

---

### Agent Selection Guide ([references/agent-selection-guide.md](references/agent-selection-guide.md))
    - Overview
    - Use-Case Quick Reference
    - Table of Contents
    - Part 1: Language-Specific Agents
    - Part 2: Specialized Agents
    - Part 3: Decision Tree & Selection
    - Part 4: Anti-Patterns & Best Practices
    - Part 5: Advanced Topics & Troubleshooting
    - Quick Navigation by Problem
    - Summary: Golden Rules
    - Remember
    - --

Select the right specialized agent for each task based on language, domain, and capabilities.

**Contents:**
- Selection Decision Tree - When you need to delegate a task
- Language-Specific Agents - Python/JS/Go/Rust agent selection
- Anti-Patterns and Best Practices

**Read second** - Essential for effective task delegation. **Prerequisite:** Task Complexity Classifier

---

### Project Setup Menu ([references/project-setup-menu.md](references/project-setup-menu.md))

Conduct interactive setup to establish project parameters, team configuration, and quality standards.

**Contents:**
- Menu Implementation - When starting a new project
- Team Configuration and Repository Configuration
- Release Strategy and Troubleshooting

**Read third** - Run before any project work begins. **Prerequisite:** Agent Selection Guide

---

### Language Verification Checklists ([references/language-verification-checklists.md](references/language-verification-checklists.md))
    - Quick Navigation
    - Cross-Language Resources
    - Documents
    - Part 1: Core Languages
    - Part 2: Extended Platforms
    - Part 3: Swift and Universal Resources
    - When to Use Each Checklist
    - --
    - This document has been split into multiple parts for easier navigation. Use the index below to find the checklist you need.

Ensure code quality, build success, and release readiness with language-specific verification standards.

**Contents:**
- Python/Go/JavaScript/TypeScript/Rust Verification Checklists
- Usage in Orchestration and Automation Scripts

**Read last** - Apply when reviewing deliverables. **Prerequisite:** Project Setup Menu

---

### Progress Monitoring ([references/progress-monitoring.md](references/progress-monitoring.md))

PROACTIVE monitoring of implementer agents to ensure progress and completion.

**Contents:**
- 1. Proactive Monitoring Principles
- 2. PROACTIVE Status Request Protocol
- 3. PROACTIVE Unblocking Protocol
- 4. PROACTIVE Task Completion Enforcement

**When to use:** When agent silent 15+ min, reports blocker, wants to stop, or task needs verification.

---

### Verification Loops ([references/verification-loops.md](references/verification-loops.md))

MANDATORY 4-verification-loops before any Pull Request is approved.

**Contents:**
- 1. Overview - Why 4 Verification Loops Are Required
- 2-5. Steps 1-4: Assignment, Verification Message, Tracking, Final Decision
- 6. Enforcement Rules

**When to use:** At task assignment, when agent asks "Can I make a PR?", when tracking verification.

---

### Orchestrator No Implementation Rule ([references/orchestrator-no-implementation.md](references/orchestrator-no-implementation.md))

RULE 15: The orchestrator NEVER writes production code.

**Contents:**
- Forbidden/Allowed Actions for Orchestrators
- Small Experiments (with limits)
- Self-Check Procedure

**When to use:** Before any action (self-check), when tempted to write code directly.

---

### User Requirements Immutable Rule ([references/user-requirements-immutable.md](references/user-requirements-immutable.md))

RULE 14: User requirements cannot be changed without explicit user approval.

**Contents:**
- Orchestration Requirement Enforcement by phase
- Requirement Issue Workflow

**When to use:** At project start, when requirement cannot be implemented as stated.

---

### Orchestrator-Exclusive Communications ([references/orchestrator-exclusive-communications.md](references/orchestrator-exclusive-communications.md))

RULE 16: Only the orchestrator can send/receive messages or commit changes.

**Contents:**
- Orchestrator-Exclusive Actions
- Sub-Agent Restrictions
- Communication Flow and Enforcement

**When to use:** Before spawning sub-agents, when sub-agent needs external communication.

---

### Non-Blocking Patterns ([references/non-blocking-patterns.md](references/non-blocking-patterns.md))

RULE 17: The orchestrator must ALWAYS remain responsive.

**Contents:**
- Async Task Delegation Patterns
- Polling Instead of Blocking
- Parallel Agent Spawning
- Emergency Response Availability

**When to use:** Before any long-running command, when spawning agents, when checking messages.

---

### Orchestrator Guardrails ([references/orchestrator-guardrails.md](references/orchestrator-guardrails.md))

Detailed role boundaries for orchestrator behavior.

---

### Delegation Checklist ([references/delegation-checklist.md](references/delegation-checklist.md))

Infrastructure task delegation procedures.

---

### Orchestration Examples ([references/orchestration-examples.md](references/orchestration-examples.md))

Detailed examples of orchestration patterns in practice.

**Contents:**
- 1. Authentication Module Implementation - Plan handoff handling
- 2. CI Failure Coordination - Investigation-first pattern
- 3. Parallel Code Review - Section-based decomposition
- 4. Blocked Dependency Handling - Parallel escalation pattern

**When to use:** When you need concrete examples of orchestration workflows.

---

### Orchestration API Commands ([references/orchestration-api-commands.md](references/orchestration-api-commands.md))

AI Maestro messaging and Claude Code Tasks API reference.

**Contents:**
- 1. AI Maestro Messaging for Remote Agents
- 2. Claude Code Tasks API

**When to use:** When sending messages or creating/updating tasks.

---

### RULE 14 Enforcement ([references/rule-14-enforcement.md](references/rule-14-enforcement.md))
    - 1 When handling user requirements in any workflow
    - 2 When detecting potential requirement deviations
    - 3 When a technical constraint conflicts with a requirement
    - 4 When documenting requirement compliance

Canonical text for RULE 14: User Requirements Are Immutable.

**When to use:** When enforcing requirement immutability at all orchestration phases.

---

### Sub-Agent Role Boundaries Template ([references/sub-agent-role-boundaries-template.md](references/sub-agent-role-boundaries-template.md))
    - YAML Frontmatter Structure
    - Purpose Section
    - Purpose
    - Purpose
    - Role Boundaries with Orchestrator Section
    - Role Boundaries with Orchestrator
    - Role Boundaries with Orchestrator
    - What Agent Can/Cannot Do Section
    - What This Agent Can Do
    - What This Agent CANNOT Do
    - What This Agent Can Do
    - What This Agent CANNOT Do
    - When Invoked Section
    - When Invoked
    - Invocation Scenarios
    - When Invoked
    - Invocation Scenarios
    - Step-by-Step Procedure Section
    - Step-by-Step Procedure
    - [Step 1: [Action Name]](#step-1-action-name)
    - [Step 2: [Action Name]](#step-2-action-name)
    - [Step 3: [Action Name]](#step-3-action-name)
    - Step-by-Step Procedure
    - Step 1: Receive Input
    - Step 2: Analyze Content
    - Output Format Section
    - Output Format
    - Output Format
    - IRON RULES Section (Optional - for agents with strict requirements)
    - IRON RULES
    - IRON RULES
    - Examples Section
    - Examples
    - Examples
    - Additional Sections (Optional)
    - AI Maestro Integration (if applicable)
    - AI Maestro Integration
    - Docker Requirements (if applicable)
    - Docker Containerization
    - Template Usage Checklist
    - Design Philosophy
    - *Use this template for all AMOA sub-agents to maintain consistent role definitions, output formats, and communication patterns.**
    - --

Template for defining worker agent role boundaries in task delegations.

**When to use:** When delegating tasks to worker agents.

---

### Workflow Checklists ([references/workflow-checklists.md](references/workflow-checklists.md))
    - Checklist: Receiving New Task
    - Checklist: Delegating Task
    - Checklist: Monitoring Delegated Task
    - Checklist: Verifying Task Completion
    - Checklist: Reporting Results
    - Quick Reference: Checklist Selection
    - Notes

Orchestration workflow checklists for task decomposition, assignment, monitoring, and integration.

**When to use:** When executing orchestration workflows.

---

### Log Formats ([references/log-formats.md](references/log-formats.md))

Log format specifications for orchestration activities.

**When to use:** When creating delegation logs and status reports.

---

### Archive Structure ([references/archive-structure.md](references/archive-structure.md))
    - Overview
    - Archive Location
    - Directory Structure
    - File Descriptions
    - status.md
    - delegation-history.md
    - messages/
    - artifacts/
    - metadata.json
    - Archive Trigger
    - Archive Process
    - Archive Retention
    - Searching Archives
    - Benefits of Structured Archives

Archive directory structure for completed work.

**When to use:** When archiving completed tasks and projects.

---

## Quick Reference Checklist

Copy this checklist and track your progress:

- [ ] Break down the goal into independent tasks (Phase 1)
- [ ] Define success criteria for each task clearly
- [ ] Assign one task per agent/developer
- [ ] Provide complete task instructions with context and dependencies
- [ ] Define clear scope boundaries for each task
- [ ] Request minimal status reports (1-2 lines)
- [ ] Create tracking mechanism (GitHub issues or task list)
- [ ] **PROACTIVELY** monitor progress (check regularly, no fixed schedule)
- [ ] **PROACTIVELY** send status request messages using the `agent-messaging` skill if no update received
- [ ] **PROACTIVELY** offer solutions when agents report blockers
- [ ] Identify blocked tasks at first status checkpoint
- [ ] Escalate blocked tasks immediately
- [ ] **PROACTIVELY** remind agents of pending tasks
- [ ] Collect all task results
- [ ] **Require 4 verification loops before any PR** (see [verification-loops.md](references/verification-loops.md))
    - Table of Contents
    - Overview
    - 1 Why 4 Verification Loops Are Required
    - 2 The Precise Flow Diagram
    - Step 1: At Task Assignment
    - 1 PR Notification Requirement Template
    - 2 Including in Every Delegation
    - Step 2: Full Verification Message
    - 1 When to Send This Message
    - 2 Verification Message Template (Send 4 Times)
    - 3 What the Agent Must Check
    - Step 3: Track PR Requests Per Task
    - 1 Tracking Table Format
    - 2 Sample Tracking Table
    - Step 4: On 5th Request - Final Decision
    - 1 Approval Conditions
    - 2 Summary Table
    - Enforcement Rules
    - 1 What is NEVER Allowed
    - 2 What is ALWAYS Required
    - Troubleshooting
    - Agent Creates PR Without Approval
    - Agent Says "No Issues Found" Every Loop
    - Issues Persist After 4 Loops
    - See Also
    - --
- [ ] Verify completion against success criteria
- [ ] Document lessons learned

---

## Examples

### Decompose and Delegate a Feature

This example shows how to decompose a feature request into tasks and delegate them.

**Input:** A feature request from the user (via AMAMA):

```
Feature: Add user authentication module
Requirements:
- OAuth2 login with Google provider
- Session management with JWT tokens
- Rate limiting on login endpoint (5 attempts per minute)
```

**Output:** The orchestrator produces a task plan with assignments:

```
Task Plan: Authentication Module (3 parallel tasks)

Task 1: OAuth2 Integration
  Assign to: ampa-backend-001
  Scope: src/auth/oauth.py, src/auth/providers/google.py
  Success criteria: Google OAuth2 flow completes end-to-end, tokens stored
  Dependencies: None

Task 2: Session Management
  Assign to: ampa-backend-002
  Scope: src/auth/session.py, src/auth/jwt.py
  Success criteria: JWT issued on login, validated on protected routes, expires correctly
  Dependencies: None (uses mock OAuth response until Task 1 merges)

Task 3: Rate Limiting
  Assign to: ampa-backend-003
  Scope: src/middleware/rate_limit.py, tests/test_rate_limit.py
  Success criteria: Login endpoint rejects 6th attempt within 60s window, returns 429
  Dependencies: None (uses mock login endpoint)

Result: 3 tasks delegated in parallel, each with clear scope and success criteria.
```

For more detailed orchestration examples with transcripts, see [orchestration-examples.md](references/orchestration-examples.md):
- Authentication module implementation from plan handoff
- CI failure coordination with investigation-first pattern
- Parallel code review across 5 developers
- Blocked dependency handling with parallel escalation

---

## Important Notes

1. **Never block the orchestrator** - Delegate all long-running tasks to agents
2. **RULE 17: Stay responsive** - Check AI Maestro messages regularly
3. **One task per agent** - Clear boundaries prevent conflicts
4. **Minimal status reports** - Request 1-2 lines only: "[DONE] task-name - result"
5. **Early escalation** - Identify blocks at first checkpoint; escalate immediately
6. **PROACTIVE monitoring** - Poll agents regularly; never wait passively
7. **4-verification-loops** - Only approve PR on 5th request if no issues remain
8. **Orchestrator-exclusive communications** - Sub-agents prepare content but NEVER send externally
9. **Parallel spawning** - Spawn up to 20 agents simultaneously for independent tasks

---

## Error Handling

| Issue | Cause | Resolution |
|-------|-------|------------|
| Agent unresponsive | Agent crashed or blocked | Poll until response; reassign if unrecoverable |
| Task conflict | Same file modified by multiple agents | Assign non-overlapping scope |
| Verification loop stuck | Agent doesn't check changes | Send explicit verification message |
| Escalation pending | User unavailable | Queue issue, continue other work |

See individual reference files for detailed troubleshooting.

---

## Resources

- [Task Complexity Classifier](./references/task-complexity-classifier.md)
    - Task Complexity Assessment
    - Use-Case Quick Reference
    - Simple Task
    - Criteria
    - Action
    - Example Pattern
    - Medium Task
    - Criteria
    - Action
    - Example Pattern
    - Complex Task
    - Criteria
    - Action
    - Example Pattern
    - Decision Matrix
    - Examples
    - Simple Task Examples
    - Medium Task Examples
    - Complex Task Examples
    - Classification Process
    - Step 1: Initial Assessment
    - Step 2: Count Complexity Signals
    - Step 3: Apply Classification
    - Step 4: Choose Action Pattern
    - Anti-Patterns to Avoid
    - Over-Planning Simple Tasks
    - Under-Planning Complex Tasks
    - Treating All Medium Tasks as Complex
    - Practical Tips
    - When in Doubt
    - Escalation Signals
    - De-escalation Signals
    - Summary
    - --
- [Agent Selection Guide](./references/agent-selection-guide.md)
    - Overview
    - Use-Case Quick Reference
    - Table of Contents
    - Part 1: Language-Specific Agents
    - Part 2: Specialized Agents
    - Part 3: Decision Tree & Selection
    - Part 4: Anti-Patterns & Best Practices
    - Part 5: Advanced Topics & Troubleshooting
    - Quick Navigation by Problem
    - Summary: Golden Rules
    - Remember
    - --
- [Project Setup Menu](./references/project-setup-menu.md)
    - Overview
    - Document Structure
    - [Part 1: Team, Repository & Release Configuration
    - [Part 2: Documentation & Quality Requirements
    - [Part 3: Implementation & Troubleshooting
    - Quick Navigation by Use Case
    - Storage Keys Reference
    - --
- [Language Verification Checklists](./references/language-verification-checklists.md)
    - Quick Navigation
    - Cross-Language Resources
    - Documents
    - Part 1: Core Languages
    - Part 2: Extended Platforms
    - Part 3: Swift and Universal Resources
    - When to Use Each Checklist
    - --
    - This document has been split into multiple parts for easier navigation. Use the index below to find the checklist you need.
- [RULE 14 - User Requirements Immutable](./references/user-requirements-immutable.md)
    - Table of Contents
    - Core Principle
    - 1 What Immutable Requirements Means
    - 2 Why This Rule Exists
    - Orchestration Requirement Enforcement
    - 1 At Project Start
    - Requirements
    - Notes
    - 2 During Planning
    - 3 During Execution
    - 4 At Review
    - Orchestrator Forbidden Actions
    - 1 Actions That Violate RULE 14
    - 2 Consequences of Violations
    - Requirement Issue Workflow
    - 1 When to Use This Workflow
    - 2 The Workflow Diagram
    - 3 Step-by-Step Process
    - Requirement Immutability Enforcement Points
    - 1 By Phase
    - 2 Evidence Required at Each Phase
    - Troubleshooting
    - User Changes Requirements Mid-Project
    - Requirements Conflict With Each Other
    - Agent Delivers Something Different Than Required
    - See Also
    - --
- [RULE 14 Enforcement](./references/rule-14-enforcement.md)
    - 1 When handling user requirements in any workflow
    - 2 When detecting potential requirement deviations
    - 3 When a technical constraint conflicts with a requirement
    - 4 When documenting requirement compliance
- [RULE 15 - Orchestrator No Implementation](./references/orchestrator-no-implementation.md)
    - Table of Contents
    - Core Principle
    - 1 What the Orchestrator Does
    - 2 Why This Rule Exists
    - Forbidden Actions for Orchestrators
    - 1 Actions That Violate RULE 15
    - 2 Correct Approach for Each Forbidden Action
    - Allowed Actions for Orchestrators
    - 1 Actions That Are Always Allowed
    - 2 When Each Action is Appropriate
    - Small Experiments (ALLOWED with Limits)
    - 1 What Qualifies as a Small Experiment
    - 2 Size Limits for Experiments
    - 3 Experiment Workflow
    - 4 Example Experiments
    - Self-Check Before ANY Action
    - 1 The Self-Check Procedure
    - 2 What to Do When Self-Check Fails
    - Exception: Emergency Research Commands
    - 1 Allowed Research Commands
    - 2 Forbidden Implementation Commands
    - Practical Examples
    - 1 WRONG Approach (Orchestrator Does Implementation)
    - 2 CORRECT Approach (Orchestrator Researches and Delegates)
    - Enforcement Mechanism
    - See Also
    - --
- [RULE 16 - Orchestrator Exclusive Communications](./references/orchestrator-exclusive-communications.md)
    - Table of Contents
    - Core Principle
    - 1 What This Rule Means
    - 2 Why This Rule Exists
    - Orchestrator-Exclusive Actions
    - 1 Actions ONLY the Orchestrator Can Perform
    - 2 Why Each Action is Exclusive
    - Sub-Agent Restrictions
    - 1 What Sub-Agents CANNOT Do
    - 2 What Sub-Agents CAN Do
    - Communication Flow
    - 1 Correct Communication Pattern
    - 2 Forbidden Communication Pattern
    - Practical Examples
    - 1 WRONG Approach (Sub-Agent Sends Messages)
    - 2 CORRECT Approach (Sub-Agent Reports to Orchestrator)
    - 3 CORRECT Approach (Sub-Agent Prepares Template)
    - Enforcement Mechanism
    - 1 What to Include in Sub-Agent Prompts
    - 2 What to Check Before Spawning Sub-Agents
    - Standardized Rules for Sub-Agent GitHub Interactions
    - 1 When Sub-Agents Can Use GitHub
    - 2 Standardized Comment Format
    - 3 Rules for Opening Bug Reports
    - 4 Rules for Issue Triage
    - 5 What Sub-Agents CANNOT Do on GitHub
    - See Also
    - --
- [RULE 17 - Non-Blocking Patterns](./references/non-blocking-patterns.md)
    - Overview
    - RULE 17: Orchestrator Must Remain Responsive (IRON RULE)
    - Async Task Delegation Patterns
    - 1 Background Bash Pattern
    - 2 Task Agent with Timeout
    - 3 Fire-and-Forget Pattern for Non-Critical Tasks
    - Polling Instead of Blocking
    - 1 Progress Polling Protocol
    - 2 Status Check Without Blocking
    - Automatic Escalation Triggers
    - 1 When Orchestrator Has Been Unresponsive
    - 2 Self-Check for Responsiveness
    - Parallel Agent Spawning
    - 1 Batch Spawning Pattern
    - 2 Maximum Concurrent Agents
    - Message Queue Processing
    - 1 AI Maestro Priority Queue
    - 2 Non-Blocking Message Check
    - Graceful Handoff Pattern
    - 1 Complete Handoff
    - 2 Instruction Document Template
    - Objective
    - Requirements
    - Success Criteria
    - Report Format
    - Timeout
    - Emergency Response Availability
    - 1 Always Available For
    - 2 Interrupt Protocol
    - Task Tracking for Async Operations
    - 1 Tracking Document Format
    - In Progress
    - Pending Check
    - 2 Task Completion Verification
    - Quick Reference Checklist
    - Anti-Patterns to Avoid
    - Summary
    - --
- [Orchestration Examples](./references/orchestration-examples.md)
    - Authentication Module Implementation
    - 1 When you receive a plan handoff from AMAMA for authentication
    - 2 Task creation pattern for multi-component modules
    - CI Failure Coordination
    - 1 When CI tests fail and need coordinated fixes
    - 2 Investigation-first pattern for unknown root causes
    - Parallel Code Review
    - 1 When coordinating reviews across multiple developers
    - 2 Section-based decomposition for large codebases
    - Blocked Dependency Handling
    - 1 When one task blocks on external dependency
    - 2 Parallel escalation pattern for infrastructure blockers
    - --
- [Orchestration API Commands](./references/orchestration-api-commands.md)
    - AI Maestro Messaging for Remote Agents
    - 1 When to use AI Maestro vs Task tool
    - 2 Sending task assignments to remote agents
    - 3 Message types for AMOA
    - Claude Code Tasks API
    - 1 When to use TaskCreate, TaskUpdate, TaskList
    - 2 Creating tasks with success criteria
    - 3 Task lifecycle commands
    - 4 Task success criteria requirements
    - --
- [Sub-Agent Role Boundaries Template](./references/sub-agent-role-boundaries-template.md)
    - YAML Frontmatter Structure
    - Purpose Section
    - Purpose
    - Purpose
    - Role Boundaries with Orchestrator Section
    - Role Boundaries with Orchestrator
    - Role Boundaries with Orchestrator
    - What Agent Can/Cannot Do Section
    - What This Agent Can Do
    - What This Agent CANNOT Do
    - What This Agent Can Do
    - What This Agent CANNOT Do
    - When Invoked Section
    - When Invoked
    - Invocation Scenarios
    - When Invoked
    - Invocation Scenarios
    - Step-by-Step Procedure Section
    - Step-by-Step Procedure
    - [Step 1: [Action Name]](#step-1-action-name)
    - [Step 2: [Action Name]](#step-2-action-name)
    - [Step 3: [Action Name]](#step-3-action-name)
    - Step-by-Step Procedure
    - Step 1: Receive Input
    - Step 2: Analyze Content
    - Output Format Section
    - Output Format
    - Output Format
    - IRON RULES Section (Optional - for agents with strict requirements)
    - IRON RULES
    - IRON RULES
    - Examples Section
    - Examples
    - Examples
    - Additional Sections (Optional)
    - AI Maestro Integration (if applicable)
    - AI Maestro Integration
    - Docker Requirements (if applicable)
    - Docker Containerization
    - Template Usage Checklist
    - Design Philosophy
    - *Use this template for all AMOA sub-agents to maintain consistent role definitions, output formats, and communication patterns.**
    - --
- [Workflow Checklists](./references/workflow-checklists.md)
    - Checklist: Receiving New Task
    - Checklist: Delegating Task
    - Checklist: Monitoring Delegated Task
    - Checklist: Verifying Task Completion
    - Checklist: Reporting Results
    - Quick Reference: Checklist Selection
    - Notes
- [Log Formats](./references/log-formats.md)
    - Task Log Format
    - Delegation Log Format
    - Status File Format
    - Progress Update Format
    - Archive Structure
    - Output Report Format
    - AI Maestro Message Formats
    - --
- [Archive Structure](./references/archive-structure.md)
    - Overview
    - Archive Location
    - Directory Structure
    - File Descriptions
    - status.md
    - delegation-history.md
    - messages/
    - artifacts/
    - metadata.json
    - Archive Trigger
    - Archive Process
    - Archive Retention
    - Searching Archives
    - Benefits of Structured Archives
