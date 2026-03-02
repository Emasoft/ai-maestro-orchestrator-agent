---
name: amoa-verification-patterns
description: "Use when verifying implementations. Trigger with verification, testing, or evidence requests."
license: Apache-2.0
compatibility: "Requires Python 3.8+, Bash shell, Git. Supports Windows, macOS, and Linux. Optional dependencies: Selenium for E2E browser testing, Docker for service orchestration, SQLite/PostgreSQL for database examples. Requires AI Maestro installed."
metadata:
  author: Emasoft
  version: "1.0.0"
agent: amoa-main
context: fork
user-invocable: false
workflow-instruction: "Step 19"
procedure: "proc-complete-task"
---

# Verification Patterns for AMOA (AI Maestro Orchestrator Agent)

## Overview

This skill teaches evidence-based verification techniques for proving that code, systems, and operations work correctly.

## Prerequisites

- Python 3.8+ with Bash shell
- Git for version control
- Optional: Selenium for E2E browser testing
- Optional: Docker for service orchestration
- Optional: SQLite/PostgreSQL for database examples

## Instructions

This skill teaches evidence-based verification techniques for proving that code, systems, and operations work correctly. Verification is not about hope or assumptions - it is about collecting measurable, reproducible evidence that a system behaves as intended.

The four core verification patterns are:
1. **Evidence-based verification**: Collecting measurable proof that code works
2. **Exit code proof**: Using process exit codes as signals of success or failure
3. **End-to-end (E2E) testing**: Testing complete workflows from input to output
4. **Integration verification**: Testing how components work together

---

## Table of Contents

### When you need to understand verification fundamentals
See [Verification Principles](#verification-principles) below.

### When you need to collect measurable proof that code works
See [Evidence-Based Verification](./references/evidence-based-verification.md):
- 1.1 What is Evidence
  - 1.1.1 Types of measurable evidence
  - 1.1.2 Return values, output files, console output
  - 1.1.3 State changes and side effects
  - 1.1.4 Performance metrics and error signals
- 1.2 Evidence-Based Verification Steps
  - 1.2.1 Step 1: Define the Expected Outcome
  - 1.2.2 Step 2: Run the Code
  - 1.2.3 Step 3: Collect Evidence
  - 1.2.4 Step 4: Compare Evidence to Expectation
  - 1.2.5 Step 5: Document Results
- 1.3 Evidence-Based Verification Example
- 1.4 When to Use Evidence-Based Verification

### When you need to use process exit codes to signal success/failure
See [Exit Code Proof](./references/exit-code-proof.md):
- 2.1 What is an Exit Code
  - 2.1.1 Definition and conventions
  - 2.1.2 Exit code 0 means success, 1-255 means failure
- 2.2 Why Exit Codes Matter
- 2.3 Exit Code Proof Steps
  - 2.3.1 Step 1: Run the Process
  - 2.3.2 Step 2: Check the Exit Code
  - 2.3.3 Step 3: Interpret the Result
  - 2.3.4 Step 4: Act on the Result
- 2.4 Exit Code Proof Examples (Bash, Python)
- 2.5 Setting Exit Codes in Your Code
- 2.6 When to Use Exit Code Proof

### When you need to test complete workflows from start to finish
See [End-to-End Testing](./references/end-to-end-testing.md):
- 3.1 What is E2E Testing
  - 3.1.1 Complete user workflow verification
  - 3.1.2 Testing from input to output through all components
- 3.2 Why E2E Testing Matters
- 3.3 E2E Testing Steps
  - 3.3.1 Step 1: Define a Complete User Workflow
  - 3.3.2 Step 2: Prepare Test Environment
  - 3.3.3 Step 3: Execute the Workflow
  - 3.3.4 Step 4: Verify Final Outcome
  - 3.3.5 Step 5: Clean Up
- 3.4 E2E Testing Examples (Web app with Selenium, Data pipeline)
- 3.5 When to Use E2E Testing

### When you need to test how components work together
See [Integration Verification](./references/integration-verification.md):
- 4.1 What is Integration Verification
  - 4.1.1 Testing multiple components together
  - 4.1.2 Difference from unit testing and E2E testing
- 4.2 Why Integration Verification Matters
- 4.3 Integration Verification Steps
  - 4.3.1 Step 1: Identify Components to Test
  - 4.3.2 Step 2: Prepare Test Environment
  - 4.3.3 Step 3: Define Integration Points
  - 4.3.4 Step 4: Execute Component Interactions
  - 4.3.5 Step 5: Verify Results
  - 4.3.6 Step 6: Clean Up
- 4.4 Integration Verification Examples (API + Database, Microservices)
- 4.5 When to Use Integration Verification

### When you need to build comprehensive verification strategies
See [Combining Verification Patterns](./references/combining-patterns.md):
- 5.1 Pattern Combinations
- 5.2 Verification Pyramid (layer structure and dependencies)
- 5.3 Complete Verification Strategy Example

### When you need to make verification work on Windows, macOS, and Linux
See [Cross-Platform Support](./references/cross-platform-support.md):
- 6.1 Platform-Specific Behavior
- 6.2 UTF-8 Encoding
- 6.3 Platform Detection
- 6.4 Path Handling with pathlib
- 6.5 Command Execution with run_command()

### When you need to format evidence for orchestrator handoff
See [Evidence Format Enforcement](./references/evidence-format.md):
- 7.1 Evidence Format Script (location, dataclasses)
- 7.2 Evidence Types (EXIT_CODE, FILE_CONTENT, TEST_RESULT, etc.)
- 7.3 Verification Statuses (PASSED, FAILED, SKIPPED, ERROR)
- 7.4 Required Evidence Fields
- 7.5 Required Verification Record Fields
- 7.6 Validation Requirements (minimum evidence items)
- 7.7 Validating Evidence Before Submission
- 7.8 Creating Properly-Formatted Evidence (helper functions)
- 7.9 Integration with Handoff Protocols
- 7.10 Command-Line Usage

### When you need to execute tests with proper protocols
See [Testing Protocol](./references/testing-protocol.md):
- 8.1 Script Validation
- 8.2 Pytest Integration (result collection, JSON output)
- 8.3 Worktree Isolation Testing
- 8.4 AI Maestro Notification
- 8.5 Combined Workflow Example
- 8.6 Testing Protocol Scripts (command reference, exit codes)
- 8.7 Integration with Verification Scripts

### When you need to update GitHub issues with verification results
See [Integration with GitHub Projects](./references/github-integration.md):
- 9.1 Verification Results and Issue Status (automatic transitions)
- 9.2 Verification Evidence in Issue Comments (structured format)
- 9.3 Automation Script Integration (gh CLI commands)
- 9.4 Cross-Reference to Related Skills

### When you need to solve common verification problems
See [Troubleshooting](./references/troubleshooting.md):
- 10.1 Tests Pass Locally but Fail in CI/CD
- 10.2 Exit Code is 0 but Process Failed
- 10.3 Integration Test Fails with Timeout
- 10.4 E2E Test is Flaky (passes sometimes, fails sometimes)
- 10.5 Verification Requires Access to Internal State

### When you need to troubleshoot Docker-based verification environments
See [Docker Troubleshooting](./references/docker-troubleshooting.md):
    - ### 1. Assessing Docker Container Needs for a Project
    - 1 Identifying target platforms (Linux, Windows, macOS)
    - 2 Determining container purpose (dev, testing, CI/CD, production)
    - 3 Checking existing Docker configurations
    - 4 Listing required dependencies and tools
    - ### 2. Selecting Appropriate Base Images
    - 1 Python base images (`python:3.12-slim`, `python:3.12-bookworm`)
    - 2 Node.js base images (`node:22-slim`, `node:22-bookworm`)
    - 3 Go base images (`golang:1.23-bookworm`)
    - 4 Rust base images (`rust:1.83-bookworm`)
    - 5 Multi-platform base images (`ubuntu:24.04`)
    - ### 3. Applying Docker Best Practices
    - 1 Using multi-stage builds to reduce image size
    - 2 Pinning dependency versions for reproducibility
    - 3 Using non-root users for security
    - 4 Adding health checks to containers
    - 5 Minimizing Docker layers
    - ### 4. Configuring Multi-Service Environments
    - 1 Specifying service architecture in docker-compose.yml
    - 2 Documenting required environment variables
    - 3 Setting up volume requirements for code mounting
    - 4 Configuring resource limits
    - 5 Implementing health check requirements
    - ### 5. Troubleshooting Build Failures from Disk Space Issues
    - 1 Checking Docker disk usage with `docker system df`
    - 2 Removing unused data with `docker system prune`
    - 3 Cleaning up unused volumes
    - 4 Adjusting Docker Desktop disk limits
    - ### 6. Fixing Network Access Problems in Containers
    - 1 Verifying network configuration with `docker network ls`
    - 2 Configuring DNS settings
    - 3 Testing connectivity from containers
    - 4 Restarting Docker daemon
    - ### 7. Resolving Permission Denied Errors on Mounted Volumes
    - 1 Identifying host user ID mismatches
    - 2 Creating container users with matching UIDs
    - 3 Building images with user ID arguments
    - 4 Running containers as current user
    - ### 8. Optimizing Slow Image Builds
    - 1 Using `.dockerignore` to exclude unnecessary files
    - 2 Ordering Dockerfile commands for cache efficiency
    - 3 Separating dependency installation from source code copying
    - 4 Enabling BuildKit for faster builds
    - ### 9. Debugging Containers That Exit Immediately
    - 1 Checking container logs
    - 2 Running containers with interactive shell
    - 3 Verifying CMD/ENTRYPOINT configuration
    - 4 Keeping containers alive for debugging
    - ### 10. Managing Environment Variables in Containers
    - 1 Defining environment variables in Dockerfile
    - 2 Passing variables at runtime
    - 3 Using environment files
    - 4 Verifying environment variables inside containers
    - --
- Docker service not starting
- Container networking issues
- Volume mount problems
- Image build failures
- Resource constraints and performance issues

### When you need to automate verification tasks
See [Automation Scripts](./references/automation-scripts.md):
- 11.1 Traceability and Requirements Scripts (traceability_validator.py)
- 11.2 Evidence Collection Scripts (evidence_store.py)
- 11.3 Consistency and Verification Scripts (consistency_verifier.py, with_server.py)
- 11.4 Code Quality Scripts (quality_pattern_detector.py)
- 11.5 Scoring and Analysis Scripts (scoring_framework.py, comparison_analyzer.py)
- 11.6 Testing and Validation Scripts (ab_test_calculator.py, checklist_validator.py)

### When you need standard test report formats
See [Test Report Format](./references/test-report-format.md):
- Standard Report Structure
- Minimal Report (For Orchestrator)
- Language-Specific Converters (Python/pytest, JavaScript/Jest, Go, Rust)
- Report Locations
- Failure Detail Levels
- Orchestrator Response to Test Reports
- Error States
- Completion Tracking (attempt tracking, escalation flows, hang prevention)
- Integration

## Examples

### Example 1: Evidence-Based Verification

```python
def test_user_creation():
    # Step 1: Define expected outcome
    expected_email = "test@example.com"

    # Step 2: Run the code
    user = create_user(email=expected_email)

    # Step 3: Collect evidence
    actual_email = user.email
    db_record = db.query(User).filter_by(id=user.id).first()

    # Step 4: Compare evidence to expectation
    assert actual_email == expected_email
    assert db_record is not None
    assert db_record.email == expected_email

    # Step 5: Document results (test framework handles this)
```

### Example 2: Exit Code Proof

```bash
# Run tests and capture exit code
pytest tests/ --cov=src
exit_code=$?

# Interpret result
if [ $exit_code -eq 0 ]; then
    echo "SUCCESS: All tests passed"
else
    echo "FAILURE: Tests failed with exit code $exit_code"
    exit 1
fi
```

---

## Output

When verification tasks complete, provide results in this format:

| Field | Description | Example |
|-------|-------------|---------|
| **Status** | PASSED, FAILED, or ERROR | `PASSED` |
| **Evidence Type** | Type of verification performed | `EXIT_CODE`, `FILE_CONTENT`, `TEST_RESULT` |
| **Evidence** | Measurable proof collected | `Exit code: 0`, `All 42 tests passed` |
| **Timestamp** | When verification was performed | `2024-01-15T10:30:00Z` |
| **Details** | Additional context or failure reasons | `See test_results.json for details` |

---

## Error Handling

See [Troubleshooting](./references/troubleshooting.md) for complete solutions.
    - Table of Contents
    - 1 Tests Pass Locally but Fail in CI/CD
    - 2 Exit Code is 0 but Process Failed
    - 3 Integration Test Fails with Timeout
    - 4 E2E Test is Flaky
    - 5 Verification Requires Access to Internal State
    - --

| Issue | Cause | Resolution |
|-------|-------|------------|
| Tests pass locally, fail in CI | Environment differences | Check env vars, dependencies |
| Exit code 0 but process failed | Missing exit code in script | Add explicit `sys.exit(1)` on failure |
| Integration test timeout | Slow service startup | Increase timeout, add health checks |
| Flaky E2E test | Race conditions | Add explicit waits, retry logic |

---

## Verification Principles

Before learning specific verification patterns, understand these principles:

### Principle 1: Never Trust Assumptions
Do not assume code works. Do not say "this should work" or "probably works." Verify every claim with evidence.

### Principle 2: Measure What Matters
Collect evidence that answers the question: "Does the system do what it is supposed to do?" Track:
- Return values
- Output data
- Side effects (files created, state changes)
- Performance metrics
- Error conditions

### Principle 3: Reproducibility
Evidence is only valid if it can be reproduced. If you verify something once, you should be able to verify it again with the same result.

### Principle 4: Fail Fast
If something fails during verification, stop immediately and report the failure. Do not continue as if it succeeded.

### Principle 5: Document Evidence
Record what you verified, when you verified it, and what the results were. This documentation becomes your proof.

---

## Quick Reference: Verification Pattern Selection

| Situation | Pattern | Reference |
|-----------|---------|-----------|
| Prove a function returns correct value | Evidence-based verification | [evidence-based-verification.md](./references/evidence-based-verification.md) |
    - Table of Contents
    - 1 What is Evidence
    - 2 Evidence-Based Verification Steps
    - 2.1 Step 1: Define the Expected Outcome
    - 2.2 Step 2: Run the Code
    - 2.3 Step 3: Collect Evidence
    - 2.4 Step 4: Compare Evidence to Expectation
    - 2.5 Step 5: Document Results
    - 3 Evidence-Based Verification Example
    - 4 When to Use Evidence-Based Verification
    - --
| Check if a script succeeded | Exit code proof | [exit-code-proof.md](./references/exit-code-proof.md) |
    - Table of Contents
    - 1 What is an Exit Code
    - 2 Why Exit Codes Matter
    - 3 Exit Code Proof Steps
    - 3.1 Step 1: Run the Process
    - 3.2 Step 2: Check the Exit Code
    - 3.3 Step 3: Interpret the Result
    - 3.4 Step 4: Act on the Result
    - 4 Exit Code Proof Examples
    - 4.1 Bash Script Example
    - 4.2 Python Script Example
    - 5 Setting Exit Codes in Your Code
    - 5.1 Bash
    - 5.2 Python
    - 6 When to Use Exit Code Proof
    - --
| Verify user workflow works | E2E testing | [end-to-end-testing.md](./references/end-to-end-testing.md) |
    - Table of Contents
    - 1 What is E2E Testing
    - 2 Why E2E Testing Matters
    - 3 E2E Testing Steps
    - 3.1 Step 1: Define a Complete User Workflow
    - 3.2 Step 2: Prepare Test Environment
    - 3.3 Step 3: Execute the Workflow
    - 3.4 Step 4: Verify Final Outcome
    - 3.5 Step 5: Clean Up
    - 4 E2E Testing Examples
    - 4.1 Web Application with Selenium
    - 4.2 Data Processing Pipeline
    - 5 When to Use E2E Testing
    - --
| Test API calls database correctly | Integration verification | [integration-verification.md](./references/integration-verification.md) |
    - Table of Contents
    - 1 What is Integration Verification
    - 2 Why Integration Verification Matters
    - 3 Integration Verification Steps
    - 3.1 Step 1: Identify Components to Test
    - 3.2 Step 2: Prepare Test Environment
    - 3.3 Step 3: Define Integration Points
    - 3.4 Step 4: Execute Component Interactions
    - 3.5 Step 5: Verify Results
    - 3.6 Step 6: Clean Up
    - 4 Integration Verification Examples
    - 4.1 API and Database Integration
    - 4.2 Microservices Communication
    - 5 When to Use Integration Verification
    - --
| Build CI/CD pipeline | Exit code proof + E2E | [combining-patterns.md](./references/combining-patterns.md) |
    - Table of Contents
    - 1 Pattern Combinations
    - 2 Verification Pyramid
    - 3 Complete Verification Strategy Example
    - --
| Cross-platform script | Platform-aware commands | [cross-platform-support.md](./references/cross-platform-support.md) |
| Report to orchestrator | Evidence format | [evidence-format.md](./references/evidence-format.md) |
| Run tests in isolation | Worktree testing | [testing-protocol.md](./references/testing-protocol.md) |
| Update GitHub issues | gh CLI integration | [github-integration.md](./references/github-integration.md) |
| Debug flaky tests | Troubleshooting guide | [troubleshooting.md](./references/troubleshooting.md) |
| Automate quality checks | Automation scripts | [automation-scripts.md](./references/automation-scripts.md) |

---

## Quick Reference: Scripts Location

All verification scripts are in `scripts/`:

| Script | Purpose |
|--------|---------|
| `evidence_format.py` | Evidence format validation and creation |
| `evidence_store.py` | Evidence collection with deduplication |
| `consistency_verifier.py` | File, git, URL, JSON verification |
| `with_server.py` | Server orchestration for integration tests |
| `quality_pattern_detector.py` | Anti-pattern detection |
| `scoring_framework.py` | Weighted multi-dimension scoring |
| `comparison_analyzer.py` | Gap analysis with baselines |
| `ab_test_calculator.py` | Statistical hypothesis testing |
| `checklist_validator.py` | Dependency-aware checklist validation |
| `traceability_validator.py` | Requirements coverage validation |

---

## Quick Reference: Exit Codes

| Code | Meaning | Action |
|------|---------|--------|
| `0` | Success | Continue workflow |
| `1` | General failure | Stop and report |
| `2` | Script validation failed | Fix script issues |

---

## Summary

Verification is not optional. Every claim that code works must be backed by evidence. Use:

- **Evidence-based verification** to collect measurable proof
- **Exit code proof** to signal success or failure
- **E2E testing** to verify complete workflows
- **Integration verification** to verify components work together

Combine these patterns to build confidence that your systems work correctly before deploying to production.

For detailed implementation of each pattern, see the reference files linked in the Table of Contents above.

---

## Resources

- [evidence-based-verification.md](./references/evidence-based-verification.md) - Collecting measurable proof
    - Table of Contents
    - 1 What is Evidence
    - 2 Evidence-Based Verification Steps
    - 2.1 Step 1: Define the Expected Outcome
    - 2.2 Step 2: Run the Code
    - 2.3 Step 3: Collect Evidence
    - 2.4 Step 4: Compare Evidence to Expectation
    - 2.5 Step 5: Document Results
    - 3 Evidence-Based Verification Example
    - 4 When to Use Evidence-Based Verification
    - --
- [exit-code-proof.md](./references/exit-code-proof.md) - Using process exit codes
    - Table of Contents
    - 1 What is an Exit Code
    - 2 Why Exit Codes Matter
    - 3 Exit Code Proof Steps
    - 3.1 Step 1: Run the Process
    - 3.2 Step 2: Check the Exit Code
    - 3.3 Step 3: Interpret the Result
    - 3.4 Step 4: Act on the Result
    - 4 Exit Code Proof Examples
    - 4.1 Bash Script Example
    - 4.2 Python Script Example
    - 5 Setting Exit Codes in Your Code
    - 5.1 Bash
    - 5.2 Python
    - 6 When to Use Exit Code Proof
    - --
- [end-to-end-testing.md](./references/end-to-end-testing.md) - Complete workflow testing
    - Table of Contents
    - 1 What is E2E Testing
    - 2 Why E2E Testing Matters
    - 3 E2E Testing Steps
    - 3.1 Step 1: Define a Complete User Workflow
    - 3.2 Step 2: Prepare Test Environment
    - 3.3 Step 3: Execute the Workflow
    - 3.4 Step 4: Verify Final Outcome
    - 3.5 Step 5: Clean Up
    - 4 E2E Testing Examples
    - 4.1 Web Application with Selenium
    - 4.2 Data Processing Pipeline
    - 5 When to Use E2E Testing
    - --
- [integration-verification.md](./references/integration-verification.md) - Component interaction testing
    - Table of Contents
    - 1 What is Integration Verification
    - 2 Why Integration Verification Matters
    - 3 Integration Verification Steps
    - 3.1 Step 1: Identify Components to Test
    - 3.2 Step 2: Prepare Test Environment
    - 3.3 Step 3: Define Integration Points
    - 3.4 Step 4: Execute Component Interactions
    - 3.5 Step 5: Verify Results
    - 3.6 Step 6: Clean Up
    - 4 Integration Verification Examples
    - 4.1 API and Database Integration
    - 4.2 Microservices Communication
    - 5 When to Use Integration Verification
    - --
- [combining-patterns.md](./references/combining-patterns.md) - Comprehensive strategies
    - Table of Contents
    - 1 Pattern Combinations
    - 2 Verification Pyramid
    - 3 Complete Verification Strategy Example
    - --
- [cross-platform-support.md](./references/cross-platform-support.md) - Platform compatibility
    - Table of Contents
    - 1 Platform-Specific Behavior
    - 2 UTF-8 Encoding
    - 3 Platform Detection
    - 4 Path Handling
    - 5 Command Execution
    - --
- [evidence-format.md](./references/evidence-format.md) - Evidence formatting for handoff
    - Table of Contents
    - 1 Evidence Format Script
    - 2 Evidence Types
    - 3 Verification Statuses
    - 4 Required Evidence Fields
    - 5 Required Verification Record Fields
    - 6 Validation Requirements
    - 7 Validating Evidence Before Submission
    - 8 Creating Properly-Formatted Evidence
    - 9 Integration with Handoff Protocols
    - 10 Command-Line Usage
    - --
- [testing-protocol.md](./references/testing-protocol.md) - Test execution protocols
- [github-integration.md](./references/github-integration.md) - GitHub issue updates
    - Table of Contents
    - 1 Verification Results and Issue Status
    - 2 Verification Evidence in Issue Comments
    - Verification Report
    - 3 Automation Script Integration
    - 4 Cross-Reference to Related Skills
    - --
- [troubleshooting.md](./references/troubleshooting.md) - Common issues
    - Table of Contents
    - 1 Tests Pass Locally but Fail in CI/CD
    - 2 Exit Code is 0 but Process Failed
    - 3 Integration Test Fails with Timeout
    - 4 E2E Test is Flaky
    - 5 Verification Requires Access to Internal State
    - --
- [docker-troubleshooting.md](./references/docker-troubleshooting.md) - Docker troubleshooting
    - ### 1. Assessing Docker Container Needs for a Project
    - 1 Identifying target platforms (Linux, Windows, macOS)
    - 2 Determining container purpose (dev, testing, CI/CD, production)
    - 3 Checking existing Docker configurations
    - 4 Listing required dependencies and tools
    - ### 2. Selecting Appropriate Base Images
    - 1 Python base images (`python:3.12-slim`, `python:3.12-bookworm`)
    - 2 Node.js base images (`node:22-slim`, `node:22-bookworm`)
    - 3 Go base images (`golang:1.23-bookworm`)
    - 4 Rust base images (`rust:1.83-bookworm`)
    - 5 Multi-platform base images (`ubuntu:24.04`)
    - ### 3. Applying Docker Best Practices
    - 1 Using multi-stage builds to reduce image size
    - 2 Pinning dependency versions for reproducibility
    - 3 Using non-root users for security
    - 4 Adding health checks to containers
    - 5 Minimizing Docker layers
    - ### 4. Configuring Multi-Service Environments
    - 1 Specifying service architecture in docker-compose.yml
    - 2 Documenting required environment variables
    - 3 Setting up volume requirements for code mounting
    - 4 Configuring resource limits
    - 5 Implementing health check requirements
    - ### 5. Troubleshooting Build Failures from Disk Space Issues
    - 1 Checking Docker disk usage with `docker system df`
    - 2 Removing unused data with `docker system prune`
    - 3 Cleaning up unused volumes
    - 4 Adjusting Docker Desktop disk limits
    - ### 6. Fixing Network Access Problems in Containers
    - 1 Verifying network configuration with `docker network ls`
    - 2 Configuring DNS settings
    - 3 Testing connectivity from containers
    - 4 Restarting Docker daemon
    - ### 7. Resolving Permission Denied Errors on Mounted Volumes
    - 1 Identifying host user ID mismatches
    - 2 Creating container users with matching UIDs
    - 3 Building images with user ID arguments
    - 4 Running containers as current user
    - ### 8. Optimizing Slow Image Builds
    - 1 Using `.dockerignore` to exclude unnecessary files
    - 2 Ordering Dockerfile commands for cache efficiency
    - 3 Separating dependency installation from source code copying
    - 4 Enabling BuildKit for faster builds
    - ### 9. Debugging Containers That Exit Immediately
    - 1 Checking container logs
    - 2 Running containers with interactive shell
    - 3 Verifying CMD/ENTRYPOINT configuration
    - 4 Keeping containers alive for debugging
    - ### 10. Managing Environment Variables in Containers
    - 1 Defining environment variables in Dockerfile
    - 2 Passing variables at runtime
    - 3 Using environment files
    - 4 Verifying environment variables inside containers
    - --
- [automation-scripts.md](./references/automation-scripts.md) - Script reference
    - Table of Contents
    - 1 Traceability and Requirements Scripts
    - traceability_validator.py
    - 2 Evidence Collection Scripts
    - evidence_store.py
    - 3 Consistency and Verification Scripts
    - consistency_verifier.py
    - with_server.py
    - 4 Code Quality Scripts
    - quality_pattern_detector.py
    - 5 Scoring and Analysis Scripts
    - scoring_framework.py
    - comparison_analyzer.py
    - 6 Testing and Validation Scripts
    - ab_test_calculator.py
    - checklist_validator.py
    - --
- [test-report-format.md](./references/test-report-format.md) - Report standards

---

## Checklist

Copy this checklist and track your progress:

- [ ] Understand verification principles (never trust assumptions, measure what matters)
- [ ] Define expected outcome for the verification task
- [ ] Select appropriate verification pattern (evidence-based, exit code, E2E, or integration)
- [ ] Prepare test environment (dependencies, services, test data)
- [ ] Execute verification steps according to selected pattern
- [ ] Collect measurable evidence (return values, output files, exit codes, state changes)
- [ ] Compare evidence to expected outcome
- [ ] Document verification results in standard format
- [ ] Handle failures with fail-fast approach (stop and report immediately)
- [ ] Ensure reproducibility of verification (can be repeated with same results)
- [ ] Report results to orchestrator with proper evidence format
- [ ] Update GitHub issues if applicable (status transitions, evidence comments)
- [ ] Clean up test environment and temporary resources
