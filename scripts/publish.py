#!/usr/bin/env python3
"""Unified publish pipeline: bypass-guard -> lint -> validate (remote CPV) -> test -> bump -> badge -> changelog -> commit -> push -> release.

Modes:
  --gate                  Quality gate, no bump/push. Runs, in order: ruff (G2),
                          jscpd (G2b), actionlint (G2c), mypy (G2d), the compiled
                          build gates (G2e), shellcheck (G2f), the remote CPV
                          validate (G3), the remote CPV CI-parity preflight (G3p),
                          the trufflehog secret scan (G3s), the
                          test suite (G4) and the Linux fork-parity probe (G4b).
                          Runs STANDALONE for a local pre-release check. When
                          invoked by the pre-push hook it ALSO enforces that the
                          push was started by this script (G0) and that the
                          version was bumped (G1) — those two protect a push, so
                          they only apply while one is in flight (issue cpv#192).
  --print-gates           Print the numbered pipeline stage list and exit 0.
                          Pure information: no side effects, no repo lookup.
  --install-hook          Install git-hooks/pre-push into .git/hooks/ and set core.hooksPath.
  --allow-hooks-path-override
                          With --install-hook: replace an existing core.hooksPath (the hooks in
                          its directory stop running) instead of refusing.
  --install-branch-rules  Apply the cpv-branch-rules GitHub ruleset to the GitHub repo of
                          the publish remote (server-side CI enforcement — run once
                          after first push).
  --remote NAME           Git remote to publish to (default: $CPV_PUBLISH_REMOTE, else
                          origin). Must already be configured in this repository.
  (no flag)               Full release pipeline (15 stages, fail-fast). The bump type
                          is AUTO-DETECTED via `git-cliff --bumped-version` from the
                          conventional commits on HEAD.
  --patch/--minor/--major Force a specific bump type (overrides auto-detection).

Pipeline stages (all fail-fast — any non-zero exit aborts). The list below,
`_PIPELINE_STAGES`, the `[N/M]` progress labels and `--print-gates` are ONE
source of truth — the count is derived, never retyped (audit row 31):
   1. Bypass guard — reject CPV_SKIP_*, SKIP_*, NO_VERIFY env vars
   2. Check working tree is clean
   3. Lint + type-check (ruff + mypy)
   4. Run tests (pytest)
   5. Validate plugin (uvx cpv-remote-validate plugin . --strict — fetches
      the canonical CPV validator from GitHub so this plugin never vendors
      a local copy and never drifts from upstream rules)
   6. Secret scan (trufflehog). A pipeline stage as well as a gate stage: a
      plugin whose hooks were never installed would otherwise publish having
      scanned nothing.
   7. Linux fork-parity probe. Same reason — with hooks uninstalled the gate
      copy never runs.
   8. CI-parity preflight (uvx cpv-remote-validate ci-preflight . — the
      jscpd / actionlint / mypy / uv-sync-dev / Mega-Linter / static-CIP gates
      that CI's Lint job runs but `validate_plugin --strict` does NOT). Runs
      BEFORE the bump/commit/tag/push, so a pipeline defect can never leave a
      half-published state. A MISSING local tool degrades to a WARNING and never
      blocks the publish.
   9. Marketplace-registration check (Layout A: notify workflow + PAT secret +
      remote marketplace.json registration + remote receiver workflow;
      Layout B: must run from marketplace root + nested plugin must be listed)
  10. Check version consistency across all sources
  11. Bump version in plugin.json, pyproject.toml, and __version__ vars
  12. Update README version badge
  13. Generate changelog (git-cliff)
  14. Commit, tag, push
  15. Create GitHub release (gh CLI)

Post-release stages (deliberately UNNUMBERED — they run after the release is
public and can never abort it): verify CI is green, prove the release installs.

Gate stages (--gate mode, called by pre-push hook):
   G0. Orchestrator check — direct `git push` is blocked; only publish.py
       may initiate a push (verified via process ancestry, NOT env vars).
   G1. Version bump check (local vs remote, auto-detects <publish remote>/HEAD)
   G2. Lint (ruff)
   G2b. Copy-paste check (jscpd, parity with ci.yml Mega-Linter COPYPASTE_JSCPD;
        WARNs+skips if jscpd/npx unavailable so a push is never false-blocked)
   G2c. Workflow lint (actionlint, parity with ci.yml Lint job; WARNs+skips if
        actionlint unavailable so a push is never false-blocked)
   G2d. Type-check (mypy scripts/ --ignore-missing-imports, parity with ci.yml
        Lint job; WARNs+skips if mypy unavailable so a push is never false-blocked)
   G2e. Compiled-component build gates (cargo clippy+test / go vet+build+test /
        dotnet build / swift build / zig build), each self-detecting; WARNs+skips
        if the toolchain is unavailable so a push is never false-blocked. C/C++ is
        detected + noted (built in CI; no false-block-safe local command) (issue #175)
   G2f. Shell lint (shellcheck, parity with ci.yml Mega-Linter BASH_SHELLCHECK;
        WARNs+skips if shellcheck unavailable so a push is never false-blocked)
   G3. Validate (uvx cpv-remote-validate plugin . --strict)
   G3s. Secret scan (trufflehog; installed on demand — a FAILED install blocks,
        because "we never looked" is not "we looked and found nothing")
   G4. Tests (pytest)
   G4b. Linux fork-parity probe — re-runs the suite with multiprocessing forced
        to fork, the way Linux does it, so a fork-from-multithreaded-process
        deadlock cannot hide behind macOS's spawn default. Self-detecting (only
        when the plugin creates process pools); skips on Linux; WARNs where fork
        is unavailable

Usage:
    uv run python scripts/publish.py                      # auto-bump from git-cliff
    uv run python scripts/publish.py --gate
    uv run python scripts/publish.py --install-hook
    uv run python scripts/publish.py --install-branch-rules
    uv run python scripts/publish.py --patch              # force patch
    uv run python scripts/publish.py --minor              # force minor
    uv run python scripts/publish.py --major              # force major
    uv run python scripts/publish.py --dry-run            # preview (auto-bump)

Cornerstone rule: a plugin CANNOT be pushed unless validation passes with
0 issues (WARNING allowed). There are no exceptions and no bypass flags.
Every push is blocked unless scripts/publish.py orchestrates it end-to-end
AND stage_validate / stage_tests / stage_lint all succeed.
"""

import argparse
import json
import os
import re
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Callable

# Every subprocess.run in this file carries an explicit timeout so a hung
# git/gh/tool call fails fast instead of blocking the release pipeline
# (UBS py.security.subprocess-timeout). _GIT_TIMEOUT_S bounds local git
# queries; _NET_TIMEOUT_S bounds network operations (a push can be slow) and
# matches cpv_network_resilience.DEFAULT_TIMEOUT_SEC.
_GIT_TIMEOUT_S = 60
_NET_TIMEOUT_S = 600

# Load gh / git retry wrappers from the sibling module so every push +
# `gh release create` survives transient github.com hiccups (the retry
# pattern from ~/.claude/rules/github-timeouts.md). Shipped verbatim
# from the canonical CPV install via gen_cpv_network_resilience_py().
sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    # `pyright: ignore[reportAssignmentType]` (on each imported name):
    # the typed real import and the ImportError fallback shims below are
    # conditional variants of the same names; Pyright flags the typed import as
    # not assignable to the fallback's loose declared type (its mypy counterpart
    # is the [no-redef, misc] on the shims). Suppress exactly that — the
    # standard import-fallback idiom. issue #151.
    # WHY one name per line (issue #318): CPV lints a plugin with ruff --isolated,
    # whose default line length is 88, so the old one-line import, longer than 88 characters,
    # raised I001 in CPV's own strict scan of an unmodified canon. The trailing
    # comma keeps this shape stable at 88 and at the canon's own 120.
    from cpv_network_resilience import (
        gh_with_retry,  # pyright: ignore[reportAssignmentType]
        git_with_retry,  # pyright: ignore[reportAssignmentType]
    )
except ImportError:
    # Fallback: scripts/cpv_network_resilience.py was not shipped with this
    # plugin (older scaffold). Define no-op shims so publish.py still works,
    # but warn so the user knows to refresh via `cpv standardize --force-templates`.
    print(
        "[publish.py] WARNING: scripts/cpv_network_resilience.py missing — "
        "network calls will not auto-retry on transient errors. "
        "Run `cpv standardize --force-templates` to refresh.",
        file=sys.stderr,
    )
    # `misc` is needed alongside `no-redef`: under `mypy --strict` the typed
    # real import (cpv_network_resilience) and these minimal fallback shims are
    # conditional variants of the same name with NON-IDENTICAL signatures, which
    # `--strict` reports as [misc] ("All conditional function variants must have
    # identical signatures"); the combined code suppresses exactly that, the
    # standard import-fallback idiom (cf. the tomli fallback at
    # cpv_lint_engine.py with [no-redef,import-not-found]).
    def gh_with_retry(cmd, **kwargs):  # type: ignore[no-redef, misc]
        kwargs.pop("max_attempts", None)
        kwargs.pop("backoff", None)
        kwargs.setdefault("check", True)
        kwargs.setdefault("capture_output", False)
        # Same per-attempt bound as cpv_network_resilience.DEFAULT_TIMEOUT_SEC;
        # a hung gh call must raise TimeoutExpired, never block the pipeline.
        return subprocess.run(cmd, timeout=kwargs.pop("timeout", _NET_TIMEOUT_S), **kwargs)
    def git_with_retry(cmd, **kwargs):  # type: ignore[no-redef, misc]
        kwargs.pop("max_attempts", None)
        kwargs.pop("backoff", None)
        kwargs.setdefault("check", True)
        kwargs.setdefault("capture_output", False)
        return subprocess.run(cmd, timeout=kwargs.pop("timeout", _NET_TIMEOUT_S), **kwargs)

# -- ANSI colors ---------------------------------------------------------------


def _colors_ok() -> bool:
    if os.environ.get("NO_COLOR"):
        return False
    return hasattr(sys.stdout, "isatty") and sys.stdout.isatty()


_C = _colors_ok()
RED    = "\033[0;31m" if _C else ""
GREEN  = "\033[0;32m" if _C else ""
YELLOW = "\033[1;33m" if _C else ""
BLUE   = "\033[0;34m" if _C else ""
BOLD   = "\033[1m" if _C else ""
DIM    = "\033[2m" if _C else ""
NC     = "\033[0m" if _C else ""


# -- Helpers -------------------------------------------------------------------


def cprint(msg: str) -> None:
    print(msg, flush=True)

# Wall-clock bound for the TEST SUITE specifically (issue #179). `run()`'s 300s
# default is sized for a lint/scan invocation; a real suite is minutes, so
# inheriting that default made gate G4 UNSATISFIABLE for any plugin whose tests
# run longer — a 13,618-test suite reached 47% at the cap and the gate killed its
# own run. A cap the suite cannot finish inside does not make the gate stricter,
# it makes it unprovable, and a timeout is indistinguishable from a hang. The
# bound is overridable so the NEXT larger suite does not have to patch the
# template — a fixed bound is exactly the defect being fixed here, and replacing
# 300 with a bigger constant would only move the cliff.
_TEST_SUITE_TIMEOUT_ENV = "PLUGIN_TEST_SUITE_TIMEOUT"
_DEFAULT_TEST_SUITE_TIMEOUT = 1800.0

# Wall-clock bound for the RELEASE PUSH (issue #224). The push is not a bare
# network transfer: the branch-aware pre-push hook runs the whole gate — remote
# CPV validate plus the full test suite — INSIDE the push's own clock. Inheriting
# cpv_network_resilience's 600s network default killed every attempt mid-gate and
# retried it 60 times (a 4-second bare push's budget), orphaning a gate subtree
# each round. Size it to the gate's own work plus 30 min of slack, and drop the
# attempt budget to 3: enough to absorb a real transfer hiccup AFTER a green gate.
#
# _CPV_TIMEOUT_SEC is ALSO the single budget for every `uvx cpv-remote-validate`
# invocation — gate G3, stage_validate and stage_ci_preflight all pass it
# (audit row 4). Three different budgets for one command is a defect on its own:
# the tightest one silently sits on the publish path. A cold `uvx` build + a full
# remote validate was measured at ~76s, so 600s is ample headroom, not a stall.
_CPV_TIMEOUT_SEC = 600.0
# The suite is budgeted TWICE: the branch-aware pre-push hook runs the full test
# suite at G4 and again at G4b (the fork-parity probe re-runs it under a forced
# `fork` start method), both inside the push's own clock. Budgeting one suite run
# killed the push mid-G4b on a slow tree. Remote CPV is budgeted twice too: the
# gate runs G3 (validate) and G3p (ci-preflight, issue #300) inside the same clock.
_PUSH_TIMEOUT_SEC = 2 * _CPV_TIMEOUT_SEC + 2 * _DEFAULT_TEST_SUITE_TIMEOUT + 1800.0
_PUSH_MAX_ATTEMPTS = 3

# The numbered pipeline stages, in the order main() runs them. SINGLE SOURCE OF
# TRUTH for the `[N/M]` progress labels, the module docstring and --print-gates:
# a hand-typed total is what let the docstring claim 11 while main() ran more
# (audit row 31). Post-release stages are listed separately because they run
# after the release is public and can never abort it, so numbering them would
# misrepresent them as gates the publish is conditional on.
_PIPELINE_STAGES = [
    "Bypass guard",
    "Check working tree is clean",
    "Lint + type-check (ruff + mypy)",
    "Run tests (pytest)",
    "Validate plugin (remote CPV)",
    "Secret scan (trufflehog)",
    "Linux fork-parity probe",
    "CI-parity preflight (remote CPV)",
    "Marketplace-registration check",
    "Check version consistency",
    "Bump version",
    "Update README version badge",
    "Generate changelog (git-cliff)",
    "Commit, tag, push",
    "Create GitHub release",
]
_POST_RELEASE_STAGES = [
    "Verify CI is green on the released commit",
    "Prove the release installs",
]
_TOTAL_PIPELINE_STAGES = len(_PIPELINE_STAGES)


def print_gates() -> int:
    """Print the numbered stage list and return 0. No side effects whatsoever.

    Deliberately runs BEFORE the repo lookup and every gate: it answers "what
    does this pipeline do?", a question that must be answerable from a dirty
    tree, outside a git repo, and offline.
    """
    print(f"Publish pipeline stages ({_TOTAL_PIPELINE_STAGES}):")
    for _i, _name in enumerate(_PIPELINE_STAGES, start=1):
        print(f"  {_i:>2}/{_TOTAL_PIPELINE_STAGES}. {_name}")
    print()
    print("Post-release stages (unnumbered — never abort the publish):")
    for _name in _POST_RELEASE_STAGES:
        print(f"      - {_name}")
    return 0


def _test_suite_timeout() -> float:
    """Seconds allowed for the pytest gate; the env override wins when positive.

    An empty, zero, negative, or unparseable value falls back to the default.
    That asymmetry is deliberate: a typo must never SHORTEN the bound, because a
    near-zero ceiling would re-create the unsatisfiable gate this constant exists
    to remove.
    """
    raw = os.environ.get(_TEST_SUITE_TIMEOUT_ENV, "").strip()
    if not raw:
        return _DEFAULT_TEST_SUITE_TIMEOUT
    try:
        override = float(raw)
    except ValueError:
        return _DEFAULT_TEST_SUITE_TIMEOUT
    return override if override > 0 else _DEFAULT_TEST_SUITE_TIMEOUT


def _fork_parity_timeout() -> float:
    """Budget for the fork-parity probe — the SAME one the test gate uses.

    The probe re-runs the SAME suite, so it gets the SAME bound. A named alias
    rather than a second env lookup: two parsers of one variable drift, and the
    drifted one is the bound nobody notices. It also keeps every resolution of
    this budget in one region of the file, beside the constants it derives from.
    """
    return _test_suite_timeout()


# Why: on Windows shutil.which puts the current directory FIRST, and also when path= is
# given (CPython 3.10 to 3.13 inspected); that hit comes back as a relative path, so a
# git.exe or trufflehog.exe in the directory publish.py runs from would run. An
# absolute hit such as .venv/bin or .venv/Scripts is accepted.
_REQUIRED_TOOLS = frozenset({"git", "trufflehog"})


def _refuse_cwd_hit(name: str, found: str | None, *, strict: bool = False) -> str | None:
    """Return a shutil.which result, except that on Windows a hit in the current directory is refused.

    A refused git or trufflehog (or any tool when `strict`) exits 1 with a RED error
    naming the file, never a silent fallback; any other refused tool reads as absent.
    Elsewhere the result is returned as it came.
    """
    if found is None or sys.platform != "win32":
        return found
    if os.path.isabs(found) and Path(found).resolve().parent != Path.cwd().resolve():
        return found
    cprint(f"  {RED}BLOCKED: `{name}` resolved to {os.path.abspath(found)}, in the current "
           f"directory. Run publish.py from a directory that holds no tool executables.{NC}")
    if strict or name in _REQUIRED_TOOLS:
        sys.exit(1)
    return None


def _exe(name: str) -> str:
    """Return the executable path found on PATH, so the canonical publish.py is bandit B607 clean.

    Bandit B607 flags a subprocess call whose first list element is a bare executable
    name. Calling through this helper keeps the literal out of the call, which clears the
    rule. It does NOT pin or harden the PATH lookup, except that `_refuse_cwd_hit` refuses a
    Windows hit in the current directory. When the tool is absent the bare name is
    returned and the caller fails exactly as before.
    """
    return _refuse_cwd_hit(name, shutil.which(name), strict=True) or name


def _resolve_argv0(cmd: list[str]) -> list[str]:
    """Give a bare program name its guarded absolute path on Windows.

    CreateProcess searches the launching folder and the current directory before PATH
    for a bare name, so argv[0] goes through `_exe` there. Elsewhere, and for a name
    that already has a directory part, the argv is returned unchanged.
    """
    if sys.platform != "win32" or not cmd or os.path.dirname(cmd[0]):
        return list(cmd)
    return [_exe(cmd[0]), *cmd[1:]]


def run(
    cmd: list[str], cwd: Path | None = None, *, check: bool = True, capture: bool = False,
    timeout: float = 300,
) -> subprocess.CompletedProcess[str]:
    """Run a command, stream output, fail-fast on error.

    `timeout` stays at 300s by default — the right bound for the lint/scan steps
    that make up almost every call site, and the reason a hung one fails fast.
    Callers whose work is legitimately longer pass their own; see
    `_test_suite_timeout` for the test gate.
    """
    cprint(f"  {BLUE}$ {' '.join(cmd)}{NC}")
    cmd = _resolve_argv0(cmd)
    # A subprocess exceeding `timeout` raises TimeoutExpired; without this it
    # would die with a raw traceback instead of the styled fail-fast message
    # every other failure path uses. Catch it and exit 1.
    try:
        # A caller whose argv carries a value read from outside the repository (a
        # version, a tag, a tag message) calls run_program() instead: see there.
        result = subprocess.run(cmd, cwd=str(cwd) if cwd else None, text=True,
                                capture_output=capture, timeout=timeout)
    except subprocess.TimeoutExpired:
        # Report the ACTUAL bound: a hardcoded "300s" starts lying the moment any
        # caller overrides it, and a wrong number here sends triage the wrong way.
        cprint(f"  {RED}Command timed out after {timeout:g}s: {' '.join(cmd)}{NC}")
        sys.exit(1)
    if check and result.returncode != 0:
        cprint(f"  {RED}Command failed (exit {result.returncode}){NC}")
        sys.exit(result.returncode)
    return result


def run_program(
    program: str, args: list[str], cwd: Path | None = None, *, check: bool = True,
    capture: bool = False, timeout: float = 300,
) -> subprocess.CompletedProcess[str]:
    """Same as `run`, with the program passed apart from its arguments.

    For a caller whose arguments carry a value read from outside the repository
    (a version, a tag, a tag message). The program is a fixed name at the call
    site and the argv is built at the subprocess call itself, so a taint scanner
    can see that such a value only fills a later argument and never becomes the
    program; no shell runs. Timeout and failure handling are the same as in `run`.
    """
    cprint(f"  {BLUE}$ {' '.join([program, *args])}{NC}")
    program = _resolve_argv0([program])[0]
    try:
        result = subprocess.run([program, *args], cwd=str(cwd) if cwd else None, text=True,
                                capture_output=capture, timeout=timeout)
    except subprocess.TimeoutExpired:
        cprint(f"  {RED}Command timed out after {timeout:g}s: {' '.join([program, *args])}{NC}")
        sys.exit(1)
    if check and result.returncode != 0:
        cprint(f"  {RED}Command failed (exit {result.returncode}){NC}")
        sys.exit(result.returncode)
    return result

def get_repo_root() -> Path:
    r = subprocess.run([_exe("git"), "rev-parse", "--show-toplevel"],
                       capture_output=True, text=True, check=True,
                       timeout=_GIT_TIMEOUT_S)
    return Path(r.stdout.strip())


# -- gh-auth precheck (TRDD-bbff5bc5) ---------------------------------------


def _parse_owner_repo_from_remote(remote_url: str) -> tuple[str, str] | None:
    """Extract (owner, repo) from `git@host:owner/repo.git` or
    `https://host/owner/repo[.git]`. Returns None on unparseable input.
    """
    if not remote_url:
        return None
    url = remote_url.strip().rstrip("/")
    if url.endswith(".git"):
        url = url[:-4]
    match = re.search(r"[:/]([^:/\s]+)/([^/\s]+)$", url)
    if not match:
        return None
    return match.group(1), match.group(2)


# Issue #284: the release target used to be a hardcoded `origin`, so a plugin
# whose publishable repo sits behind another remote (a fork, a mirror, a renamed
# remote) could not be released. The remote is chosen by --remote, then
# $CPV_PUBLISH_REMOTE, then the default `origin`.
# remote.pushDefault is deliberately NOT honoured: it is a repo- or user-wide
# setting that would silently retarget an IRREVERSIBLE release push without the
# operator naming the remote on this run (owner decision pending).
_PUBLISH_REMOTE_ENV = "CPV_PUBLISH_REMOTE"
# Set by `--release-reviewed` for its tag-only push: the tags being released, comma-joined.
_REVIEWED_TAGS_ENV = "CPV_REVIEWED_RELEASE_TAGS"
_REMOTE_NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/-]*")
_publish_remote_override: str | None = None
_publish_remote_cache: str | None = None


def _remote_url(root: Path, name: str) -> str:
    """The configured URL of remote `name`, or "" when it is not configured."""
    result = subprocess.run(
        [_exe("git"), "config", "--get", f"remote.{name}.url"],
        cwd=str(root), capture_output=True, text=True, timeout=10, check=False,
    )
    return result.stdout.strip() if result.returncode == 0 else ""


def _publish_remote_source() -> str:
    """Where the publish remote name came from, for the pre-release banner."""
    if _publish_remote_override is not None:
        return "--remote"
    if os.environ.get(_PUBLISH_REMOTE_ENV):
        return f"${_PUBLISH_REMOTE_ENV}"
    return "default"


def _publish_remote(root: Path) -> str:
    """Name of the git remote this run publishes to (--remote, $CPV_PUBLISH_REMOTE, else origin).

    An EXPLICIT name must be well-formed (it ends up in a `git push` argv, so a
    leading `-` must never get through) and configured; otherwise exit 1 with the
    fix. The default is returned unchecked, which keeps the behaviour of a repo
    with no origin exactly as it was.
    """
    global _publish_remote_cache
    if _publish_remote_cache is not None:
        return _publish_remote_cache
    explicit = _publish_remote_override
    if explicit is None:
        # An empty variable counts as unset; an empty --remote does not (it is invalid).
        explicit = os.environ.get(_PUBLISH_REMOTE_ENV) or None
    if explicit is None:
        return "origin"
    source = _publish_remote_source()
    if not _REMOTE_NAME_RE.fullmatch(explicit):
        cprint(f"  {RED}Invalid publish remote name {explicit!r} (from {source}).{NC}")
        cprint(f"  {YELLOW}List the configured remotes with: git remote{NC}")
        sys.exit(1)
    if not _remote_url(root, explicit):
        cprint(f"  {RED}Publish remote {explicit!r} (from {source}) is not configured in this repository.{NC}")
        cprint(f"  {YELLOW}Fix: git remote add {explicit} <url>   (configured remotes: git remote){NC}")
        sys.exit(1)
    _publish_remote_cache = explicit
    return explicit


def _describe_publish_remote(root: Path) -> None:
    """Print the release target (remote, source, URL, owner/repo) before any stage runs."""
    name = _publish_remote(root)
    url = _remote_url(root, name)
    parsed = _parse_owner_repo_from_remote(url)
    cprint(f"{BOLD}Publish target:{NC} remote {name} (selected by {_publish_remote_source()})")
    cprint(f"  URL:        {url or '(not configured)'}")
    cprint(f"  owner/repo: {f'{parsed[0]}/{parsed[1]}' if parsed else 'unknown'}")


def _resolve_owner_repo(plugin_root: Path) -> tuple[str, str]:
    """Read the publish remote's URL, parse (owner, repo). Exit 1 on failure."""
    name = _publish_remote(plugin_root)
    url = _remote_url(plugin_root, name)
    if not url:
        cprint(f"  {RED}Could not read remote.{name}.url. Run: git remote add {name} <url>{NC}")
        sys.exit(1)
    parsed = _parse_owner_repo_from_remote(url)
    if parsed is None:
        cprint(f"  {RED}Could not parse owner/repo from remote URL: {url!r}{NC}")
        sys.exit(1)
    return parsed


def _ensure_gh_auth(owner: str, repo: str) -> None:
    """Verify gh CLI installed + authenticated + push perm on owner/repo.

    Called BEFORE every push gate. Exits 1 on any of: gh missing, not
    authed, no push permission. Per TRDD-bbff5bc5 §4.1: never invokes
    `gh auth token`; uses only `gh auth status` and `gh api` so PAT-shaped
    strings cannot leak to stdout/stderr.
    """
    if os.environ.get("CPV_SKIP_GH_AUTH_CHECK") == "1":
        return
    gh_bin = shutil.which("gh")
    gh_bin = _refuse_cwd_hit("gh", gh_bin, strict=True)
    if gh_bin is None:
        cprint(f"  {RED}gh CLI not installed. Install: brew install gh{NC}")
        sys.exit(1)
    # 60s timeout (was 15s) — slow-link tolerance; downstream push gates
    # still enforce real auth on failure.
    try:
        status = subprocess.run(
            [gh_bin, "auth", "status"],
            capture_output=True, text=True, timeout=60, check=False,
        )
    except subprocess.TimeoutExpired:
        cprint(f"  {RED}gh auth status timed out after 60 s — flaky network. Retry, or set CPV_SKIP_GH_AUTH_CHECK=1.{NC}")
        sys.exit(1)
    if status.returncode != 0:
        cprint(f"  {RED}gh CLI not authenticated.{NC}")
        cprint(f"  {YELLOW}Run: gh auth login --hostname github.com --git-protocol https{NC}")
        sys.exit(1)
    try:
        perms = subprocess.run(
            [gh_bin, "api", f"repos/{owner}/{repo}", "--jq", ".permissions.push"],
            capture_output=True, text=True, timeout=60, check=False,
        )
    except subprocess.TimeoutExpired:
        cprint(f"  {RED}gh permission check timed out after 60 s — set CPV_SKIP_GH_AUTH_CHECK=1 to bypass this gate.{NC}")
        sys.exit(1)
    if perms.returncode != 0 or perms.stdout.strip() != "true":
        active_login = ""
        for line in (status.stdout + status.stderr).splitlines():
            line = line.strip()
            if "account " in line and ("Logged in" in line or "Active" in line):
                m = re.search(r"account\s+(\S+)", line)
                if m:
                    active_login = m.group(1)
                    break
        login_str = f" '{active_login}'" if active_login else ""
        cprint(f"  {RED}gh user{login_str} has no push permission on {owner}/{repo}.{NC}")
        cprint(f"  {YELLOW}Diagnose:{NC}")
        cprint(f"  {YELLOW}  1. Ask the repo owner to add you as a collaborator with write access.{NC}")
        cprint(f"  {YELLOW}  2. If you have multiple gh accounts: gh auth status; gh auth switch{NC}")
        cprint(f"  {YELLOW}  3. If using a fine-grained token: ensure 'Contents: write' on this repo.{NC}")
        sys.exit(1)


# -- Semver --------------------------------------------------------------------

def parse_semver(version: str) -> tuple[int, int, int] | None:
    """Parse 'X.Y.Z' into (major, minor, patch)."""
    m = re.match(r"^(\d+)\.(\d+)\.(\d+)$", version.strip())
    if not m:
        return None
    return int(m.group(1)), int(m.group(2)), int(m.group(3))

def bump_semver(current: str, bump_type: str) -> str | None:
    """Bump version by major/minor/patch. Returns new version string or None."""
    parsed = parse_semver(current)
    if not parsed:
        return None
    major, minor, patch = parsed
    if bump_type == "major":
        return f"{major + 1}.0.0"
    elif bump_type == "minor":
        return f"{major}.{minor + 1}.0"
    elif bump_type == "patch":
        return f"{major}.{minor}.{patch + 1}"
    return None


# -- Version readers/writers ---------------------------------------------------

def get_current_version(plugin_root: Path) -> str | None:
    """Read version from .claude-plugin/plugin.json."""
    pj = plugin_root / ".claude-plugin" / "plugin.json"
    if not pj.is_file():
        return None
    try:
        data = json.loads(pj.read_text(encoding="utf-8"))
        ver = data.get("version")
        return str(ver) if ver is not None else None
    except (json.JSONDecodeError, OSError):
        return None

def update_plugin_json(root: Path, new_ver: str) -> tuple[bool, str]:
    """Write version to .claude-plugin/plugin.json."""
    pj = root / ".claude-plugin" / "plugin.json"
    if not pj.is_file():
        return False, "plugin.json not found"
    try:
        data = json.loads(pj.read_text(encoding="utf-8"))
        data["version"] = new_ver
        pj.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        return True, f"plugin.json -> {new_ver}"
    except (json.JSONDecodeError, OSError) as e:
        return False, f"plugin.json update failed: {e}"

def update_self_marketplace_json(root: Path, new_ver: str) -> tuple[bool, str]:
    """Write version to .claude-plugin/marketplace.json (Layout C — both metadata and self-entry)."""
    mp = root / ".claude-plugin" / "marketplace.json"
    if not mp.is_file():
        return False, "no marketplace.json (not Layout C)"
    try:
        data = json.loads(mp.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as e:
        return False, f"marketplace.json read failed: {e}"
    # Bump metadata.version if present
    metadata = data.get("metadata")
    if isinstance(metadata, dict):
        metadata["version"] = new_ver
    # Bump the self-entry's version (the entry whose name matches plugin.json's name AND source is "./")
    plugin_json_path = root / ".claude-plugin" / "plugin.json"
    plugin_name: str | None = None
    if plugin_json_path.is_file():
        try:
            pdata = json.loads(plugin_json_path.read_text(encoding="utf-8"))
            plugin_name = pdata.get("name")
        except (json.JSONDecodeError, OSError):
            plugin_name = None
    plugins = data.get("plugins")
    bumped_entry = False
    if isinstance(plugins, list):
        for entry in plugins:
            if not isinstance(entry, dict):
                continue
            entry_name = entry.get("name")
            entry_source = entry.get("source")
            is_self = (
                (entry_name == plugin_name or plugin_name is None)
                and entry_source in ("./", {"source": "directory", "path": "./"})
            )
            if is_self:
                entry["version"] = new_ver
                bumped_entry = True
                break
    try:
        mp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    except OSError as e:
        return False, f"marketplace.json write failed: {e}"
    if bumped_entry:
        return True, f"marketplace.json (metadata + self-entry) -> {new_ver}"
    return True, f"marketplace.json (metadata only — no self-entry matched) -> {new_ver}"

def _project_block(content: str) -> tuple[int, int] | None:
    """Char span of the [project] table body, or None if absent.

    The project version lives in the [project] table. A whole-file first-match
    for `version = "..."` writes the WRONG version when a [tool.X] table with
    its own top-level `version` (e.g. [tool.commitizen]) precedes [project].
    When there is no [project] table (poetry keeps it under [tool.poetry]),
    return None so the caller falls back to the legacy whole-file first-match.
    """
    m = re.search(r'^\[project\]\s*$', content, re.MULTILINE)
    if not m:
        return None
    start = m.end()
    nxt = re.search(r'^\[', content[start:], re.MULTILINE)
    return start, (start + nxt.start() if nxt else len(content))

def update_pyproject_toml(root: Path, new_ver: str) -> tuple[bool, str]:
    """Write version to pyproject.toml."""
    pp = root / "pyproject.toml"
    if not pp.is_file():
        return False, "pyproject.toml not found"
    try:
        content = pp.read_text(encoding="utf-8")
        block = _project_block(content)
        if block is not None:
            lo, hi = block
            replaced = re.sub(
                r'^(version\s*=\s*")[^"]*(")',
                rf'\g<1>{new_ver}\2',
                content[lo:hi],
                count=1,
                flags=re.MULTILINE,
            )
            updated = content[:lo] + replaced + content[hi:]
        else:
            updated = re.sub(
                r'^(version\s*=\s*")[^"]*(")',
                rf'\g<1>{new_ver}\2',
                content,
                count=1,
                flags=re.MULTILINE,
            )
        if updated == content:
            return False, "pyproject.toml: version field not found"
        pp.write_text(updated, encoding="utf-8")
        return True, f"pyproject.toml -> {new_ver}"
    except OSError as e:
        return False, f"pyproject.toml update failed: {e}"

def update_python_versions(root: Path, new_ver: str) -> list[tuple[bool, str]]:
    """Update __version__ = '...' in all .py files under scripts/."""
    results: list[tuple[bool, str]] = []
    scripts_dir = root / "scripts"
    if not scripts_dir.is_dir():
        return results
    pattern = re.compile(r'^(__version__\s*=\s*["\'])([^"\']*)(["\']\s*)$', re.MULTILINE)
    for py_file in scripts_dir.rglob("*.py"):
        try:
            content = py_file.read_text(encoding="utf-8")
        except OSError:
            continue
        if not pattern.search(content):
            continue
        updated = pattern.sub(rf"\g<1>{new_ver}\3", content)
        if updated != content:
            py_file.write_text(updated, encoding="utf-8")
            results.append((True, f"{py_file.relative_to(root)} -> {new_ver}"))
    return results

def check_version_consistency(root: Path) -> tuple[bool, str]:
    """Verify all version sources match. Includes marketplace.json metadata
    and self-entry (Layout C) when present."""
    versions: dict[str, str | None] = {}

    # plugin.json
    pj = root / ".claude-plugin" / "plugin.json"
    if pj.is_file():
        try:
            versions["plugin.json"] = json.loads(pj.read_text(encoding="utf-8")).get("version")
        except (json.JSONDecodeError, OSError):
            versions["plugin.json"] = None

    # marketplace.json (Layout C) — both metadata.version and the self-entry's version
    mp = root / ".claude-plugin" / "marketplace.json"
    if mp.is_file():
        try:
            mp_data = json.loads(mp.read_text(encoding="utf-8"))
            md = mp_data.get("metadata")
            if isinstance(md, dict):
                versions["marketplace.json:metadata"] = md.get("version")
            plugins_arr = mp_data.get("plugins")
            if isinstance(plugins_arr, list):
                for entry in plugins_arr:
                    if not isinstance(entry, dict):
                        continue
                    src = entry.get("source")
                    if src == "./" or (
                        isinstance(src, dict) and src.get("source") == "directory" and src.get("path") == "./"
                    ):
                        versions["marketplace.json:self-entry"] = entry.get("version")
                        break
        except (json.JSONDecodeError, OSError):
            versions["marketplace.json"] = None

    # pyproject.toml — read from the [project] table body when present, else
    # fall back to the whole-file first-match (poetry-style layouts).
    pp = root / "pyproject.toml"
    if pp.is_file():
        pp_text = pp.read_text(encoding="utf-8")
        blk = _project_block(pp_text)
        hay = pp_text[blk[0]:blk[1]] if blk is not None else pp_text
        m = re.search(r'^version\s*=\s*"([^"]*)"', hay, re.MULTILINE)
        versions["pyproject.toml"] = m.group(1) if m else None

    found = {k: v for k, v in versions.items() if v is not None}
    if not found:
        return False, "No version sources found"
    unique = set(found.values())
    if len(unique) == 1:
        return True, f"All versions match: {unique.pop()}"
    details = ", ".join(f"{k}={v}" for k, v in found.items())
    return False, f"Version mismatch: {details}"

def _sync_uv_lock(root: Path) -> None:
    """Re-resolve ``uv.lock`` against the freshly-bumped ``pyproject.toml``.

    Without this, every release leaves ``uv.lock`` stale by one version
    (``pyproject.toml`` says e.g. ``2.66.2`` but ``uv.lock`` still pins the
    root package at ``2.66.1``). The NEXT publish then runs an outer
    ``uv run``/``uv lock``/``uv sync`` which re-syncs that single root-version
    line in place, DIRTYING the working tree — and Gate 1 (clean-tree check)
    aborts that publish before it does anything (issue #149). Co-locating the
    sync in do_bump (the only place pyproject.toml is written) guarantees the
    lock can never be stale after a successful bump. Idempotent; silently
    skipped when neither ``uv`` nor ``uv.lock`` is present (plugins authored
    without uv, or a host where uv isn't installed). ``check=False`` so a uv
    hiccup degrades to a no-op instead of aborting the bump.
    """
    if not (root / "uv.lock").is_file():
        return
    if shutil.which("uv") is None:
        return
    run(["uv", "lock"], root, check=False)

def do_bump(root: Path, new_ver: str, dry_run: bool = False) -> bool:
    """Orchestrate all version updates. Detects Layout C (marketplace.json at repo root)
    and bumps both manifests atomically when present."""
    cprint(f"\n{BOLD}Bumping to {new_ver}{' (dry-run)' if dry_run else ''}{NC}")

    is_layout_c = (root / ".claude-plugin" / "marketplace.json").is_file()

    if dry_run:
        cprint(f"  Would update plugin.json -> {new_ver}")
        if is_layout_c:
            cprint(f"  Would update marketplace.json (metadata + self-entry, Layout C) -> {new_ver}")
        cprint(f"  Would update pyproject.toml -> {new_ver}")
        cprint(f"  Would update __version__ vars -> {new_ver}")
        return True

    ok1, msg1 = update_plugin_json(root, new_ver)
    cprint(f"  {'OK' if ok1 else 'FAIL'}: {msg1}")

    ok_mp = True
    if is_layout_c:
        ok_mp, msg_mp = update_self_marketplace_json(root, new_ver)
        cprint(f"  {'OK' if ok_mp else 'FAIL'}: {msg_mp}")

    ok2, msg2 = update_pyproject_toml(root, new_ver)
    cprint(f"  {'OK' if ok2 else 'FAIL'}: {msg2}")

    py_results = update_python_versions(root, new_ver)
    for ok, msg in py_results:
        cprint(f"  {'OK' if ok else 'FAIL'}: {msg}")

    ok = ok1 and ok2 and ok_mp
    if ok:
        # Bump succeeded — bring uv.lock's root version along so the
        # post-publish tree is clean and the NEXT publish's outer `uv run`
        # doesn't re-sync uv.lock and trip Gate 1 (issue #149).
        _sync_uv_lock(root)
    return ok


# -- Hook installer ------------------------------------------------------------

def install_hook(root: Path, allow_override: bool = False) -> int:
    """Copy git-hooks/pre-push to .git/hooks/pre-push and set core.hooksPath.

    An existing core.hooksPath that points elsewhere is refused unless allow_override.
    """
    cprint(f"\n{BOLD}Installing git hooks...{NC}")
    source = root / "git-hooks" / "pre-push"
    if not source.is_file():
        cprint(f"  {RED}git-hooks/pre-push not found{NC}")
        return 1
    git_dir = root / ".git"
    if not git_dir.is_dir():
        cprint(f"  {RED}.git/ not found — is this a git repository?{NC}")
        return 1
    hooks_dir = git_dir / "hooks"
    hooks_dir.mkdir(parents=True, exist_ok=True)
    dest = hooks_dir / "pre-push"
    shutil.copy2(source, dest)
    dest.chmod(dest.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    # Refuse to re-point an existing core.hooksPath (issue #352): git would stop running
    # every hook in the directory it names, silently, on every later push. The effective
    # value is read first; `git config --get` exits 1 when no value is set.
    try:
        prev = subprocess.run(
            [_exe("git"), "config", "--get", "core.hooksPath"],
            cwd=str(root), capture_output=True, text=True, check=False, timeout=_GIT_TIMEOUT_S,
        )
        prev_value = prev.stdout.strip() if prev.returncode == 0 else ""
    except subprocess.TimeoutExpired:
        prev_value = ""
    if prev_value and prev_value != "git-hooks":
        prev_path = Path(prev_value).expanduser()
        prev_dir = prev_path if prev_path.is_absolute() else root / prev_path
        try:
            names = sorted(p.name for p in prev_dir.iterdir() if p.is_file()) if prev_dir.is_dir() else []
        except OSError:
            names = ["(unreadable)"]
        listing = ", ".join(names) if names else "(no hook files)"
        if not allow_override:
            cprint(f"  {RED}core.hooksPath is already set to {prev_value} ({prev_dir}).{NC}")
            cprint(f"  {RED}Setting git-hooks would stop these hooks from running: {listing}{NC}")
            cprint(f"  {RED}core.hooksPath not changed (the hook file was copied, but git still "
                   f"uses {prev_value}). To replace it, run again with --allow-hooks-path-override.{NC}")
            return 1
        cprint(f"  {YELLOW}WARNING: overriding core.hooksPath {prev_value} ({prev_dir}); "
               f"these hooks stop running: {listing}{NC}")
    cprint(f"  {GREEN}Installed: git-hooks/pre-push -> .git/hooks/pre-push{NC}")
    # Also set core.hooksPath so git finds hooks in git-hooks/ directly.
    # The return code IS checked (audit row 15): the old code printed success
    # unconditionally, so a failed config write reported "installed" and every
    # later push was silently ungated — the worst possible thing to be wrong
    # about, because the whole point of this command is that pushes ARE gated.
    # A hung `git config` must fail the same way a non-zero exit does (return 1
    # with the manual-fix hint), never hang the install or be swallowed.
    try:
        cfg_rc: int | None = subprocess.run(
            [_exe("git"), "config", "core.hooksPath", "git-hooks"],
            cwd=str(root), check=False, timeout=_GIT_TIMEOUT_S,
        ).returncode
    except subprocess.TimeoutExpired:
        cfg_rc = None
    if cfg_rc != 0:
        cfg_why = "timed out" if cfg_rc is None else f"exit {cfg_rc}"
        cprint(f"  {RED}FAILED to set git config core.hooksPath = git-hooks "
               f"({cfg_why}).{NC}")
        cprint(f"  {RED}The hook file was copied, but git may not run it. Set it by hand:{NC}")
        cprint(f"  {RED}  git config core.hooksPath git-hooks{NC}")
        return 1
    cprint(f"  {GREEN}Set git config core.hooksPath = git-hooks{NC}")
    return 0


def _get_remote_slug(root: Path) -> str | None:
    """Return OWNER/REPO parsed from the publish remote's URL, or None."""
    try:
        r = subprocess.run(
            # timeout= for consistency with every sibling git helper in this
            # file (audit row 18): a bare `git config` read is instant, and a
            # hang here would stall the branch-rules install with no bound.
            [_exe("git"), "config", "--get", f"remote.{_publish_remote(root)}.url"],
            capture_output=True, text=True, cwd=str(root), check=False, timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0 or not r.stdout.strip():
        return None
    url = r.stdout.strip()
    # Handle git@github.com:OWNER/REPO.git and https://github.com/OWNER/REPO.git
    if url.startswith("git@"):
        _, _, path = url.partition(":")
    elif "//" in url:
        _, _, path = url.partition("//")
        # path is now "github.com/OWNER/REPO.git"
        path = path.split("/", 1)[1] if "/" in path else ""
    else:
        return None
    if path.endswith(".git"):
        path = path[:-4]
    parts = path.strip("/").split("/")
    if len(parts) != 2 or not parts[0] or not parts[1]:
        return None
    return f"{parts[0]}/{parts[1]}"


def install_branch_rules(root: Path) -> int:
    """Apply the cpv-branch-rules ruleset to the repo's GitHub repo (the publish remote).

    Auto-detects the OWNER/REPO slug from `git config remote.<name>.url` and
    shells out to `uvx cpv-setup-branch-rules` so downstream plugins do not
    need to vendor setup_branch_rules.py locally. This is the server-side
    gate that enforces CI as a required status check — the local pre-push
    hook alone is bypassable with `git push --no-verify`, but a ruleset is
    enforced by GitHub itself.
    """
    cprint(f"\n{BOLD}Installing branch-protection ruleset...{NC}")
    slug = _get_remote_slug(root)
    if slug is None:
        cprint(f"  {RED}Could not read the URL of remote {_publish_remote(root)!r} — skipping.{NC}")
        cprint(f"  {YELLOW}Set `git remote add {_publish_remote(root)} <url>` first, then retry.{NC}")
        return 1
    cprint(f"  Target repo: {slug}")
    try:
        r = subprocess.run(
            [
                _exe("uvx"),
                "--from",
                "git+https://github.com/Emasoft/claude-plugins-validation@v5.39.8",
                "--with",
                "pyyaml",
                "cpv-setup-branch-rules",
                slug,
            ],
            cwd=str(root),
            check=False,
            # Audit row 12: a cold uvx build or a network stall would otherwise
            # hang this command forever. Same budget as every other uvx CPV call.
            timeout=_CPV_TIMEOUT_SEC,
        )
    except subprocess.TimeoutExpired:
        cprint(f"  {RED}cpv-setup-branch-rules timed out after {_CPV_TIMEOUT_SEC:g}s "
               f"— branch rules NOT applied.{NC}")
        return 1
    except (OSError, subprocess.SubprocessError) as exc:
        cprint(f"  {RED}uvx call failed: {exc}{NC}")
        return 1
    if r.returncode != 0:
        cprint(f"  {RED}cpv-setup-branch-rules exited with code {r.returncode}{NC}")
        return r.returncode
    cprint(f"  {GREEN}Branch rules applied to {slug}.{NC}")
    return 0


# -- Gate mode (pre-push quality checks) --------------------------------------

def _get_process_ancestry(max_depth: int = 30) -> list[tuple[int, str]]:
    """Walk parent processes via ps(1). Returns [(pid, cmdline), ...] closest-first.

    Used by the orchestrator check to verify that scripts/publish.py is an
    ancestor of the current pre-push gate invocation. Process ancestry is
    non-spoofable (unlike env vars, which a user could set with
    `CPV_PIPELINE=1 git push`).
    """
    ancestry: list[tuple[int, str]] = []
    pid = os.getpid()
    seen: set[int] = set()
    for _ in range(max_depth):
        if pid in seen or pid <= 0:
            break
        seen.add(pid)
        try:
            r = subprocess.run(
                [_exe("ps"), "-p", str(pid), "-o", "ppid=,args="],
                capture_output=True, text=True, timeout=5,
            )
        except (OSError, subprocess.SubprocessError):
            return []
        if r.returncode != 0:
            break
        line = r.stdout.strip()
        if not line:
            break
        parts = line.split(None, 1)
        if not parts:
            break
        try:
            ppid = int(parts[0])
        except ValueError:
            break
        cmdline = parts[1] if len(parts) > 1 else ""
        ancestry.append((pid, cmdline))
        if ppid <= 1:
            break
        pid = ppid
    return ancestry


def _called_by_publish_orchestrator(root: Path, ancestry: list | None = None) -> bool:
    """Verify that scripts/publish.py (in publish mode, NOT --gate) is an ancestor.

    Expected chain for an orchestrated push:
        publish.py --patch|--minor|--major   (orchestrator)
          └─ git push
              └─ git (runs pre-push hook)
                  └─ sh (hook script)
                      └─ publish.py --gate   (this process)

    Walk the parent chain. At least one ancestor must be scripts/publish.py
    WITHOUT the --gate flag (that is, a publish orchestrator — not our own
    gate-mode re-entry).

    `ancestry` is passed in by callers that already walked it, so the gate does
    ONE walk instead of two (audit row 30 — the walk costs up to 30 `ps`
    subprocesses at 5s apiece and both predicates used to do it separately).
    """
    expected_abs = str((root / "scripts" / "publish.py").resolve())
    expected_rel = "scripts/publish.py"
    for _pid, cmdline in (_get_process_ancestry() if ancestry is None else ancestry):
        if "publish.py" not in cmdline:
            continue
        if "--gate" in cmdline:
            continue
        if expected_abs in cmdline or expected_rel in cmdline:
            return True
    return False


def _release_reviewed_in_flight(root: Path, ancestry: list | None = None) -> bool:
    """True only inside the tag-only push that `stage_release_reviewed` makes.

    All three must hold, so a stray push cannot switch the version-bump check off:
    * this repo's publish.py is an ancestor running `--release-reviewed` (whole argv
      words, not substrings: `/other/scripts/publish.py` contains `scripts/publish.py`);
    * the one-shot env marker `CPV_REVIEWED_RELEASE_TAGS` names the tags being released;
    * a `git push` ancestor pushes ONLY those tags (no branch ref).
    """
    reviewed_tags = {t for t in os.environ.get(_REVIEWED_TAGS_ENV, "").split(",") if t}
    if not reviewed_tags:
        return False
    expected_abs = str((root / "scripts" / "publish.py").resolve())
    publisher = False
    tag_only_push = False
    for _pid, cmdline in (_get_process_ancestry() if ancestry is None else ancestry):
        words = cmdline.split()
        if "--gate" not in words and "--release-reviewed" in words and (
            expected_abs in words or "scripts/publish.py" in words or "./scripts/publish.py" in words
        ):
            publisher = True
        if "push" in words and any(w == "git" or w.endswith("/git") for w in words):
            positional = [w for w in words[words.index("push") + 1:] if not w.startswith("-")]
            # positional[0] is the remote; everything after it must be a reviewed tag.
            if len(positional) >= 2 and set(positional[1:]) <= reviewed_tags:
                tag_only_push = True
    return publisher and tag_only_push


# Global git options that take their value as the NEXT word when written without
# an equals sign (the option "-C" followed by a directory). Any other word starting with a dash is a flag.
_GIT_VALUE_OPTIONS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path"}
_HOOK_SHELLS = {"sh", "bash", "dash", "zsh"}


def _cmd_word_name(word: str) -> str:
    """Basename of one command word, without a Windows `.exe` suffix (git.exe is git)."""
    name = os.path.basename(word)
    return name[:-4] if name.lower().endswith(".exe") else name


def _cmdline_is_push(cmdline: str) -> bool:
    """Is this one ancestor command line a `git push`, or the pre-push hook? (issue #352)

    The line is split into shell words, so text that merely mentions git and
    push (a wrapper shell's argument, `git log --grep=push`) is not a push:

    * a word whose basename is ``git``, then, after its global options, the
      subcommand ``push``;
    * the hook process itself: the first word, or the word after ``sh``,
      ``bash``, ``dash`` or ``zsh``, has basename ``pre-push``.

    Three kinds of line are matched as text instead, which fails closed: a line
    shlex cannot parse, a line with a backslash (a Windows path, whose separators
    POSIX shlex would eat), and the standard hook location .git/hooks/pre-push,
    whose path may hold spaces that ps prints unquoted and shlex then splits.
    """
    # The standard hook location, matched as text: ps prints argv unquoted, so a path with spaces
    # splits into words that the word rules below cannot rejoin. Failing closed is the safe side.
    if re.search(r"/\.git/hooks/pre-push(?:\s|$)", cmdline):
        return True
    if "\\" in cmdline:
        return bool(re.search(r"\bgit\b.*\bpush\b", cmdline))
    try:
        words = shlex.split(cmdline)
    except ValueError:
        return bool(re.search(r"\bgit\b.*\bpush\b", cmdline))
    if words:
        first = _cmd_word_name(words[0])
        if first == "pre-push":
            return True
        if first in _HOOK_SHELLS and len(words) > 1 and _cmd_word_name(words[1]) == "pre-push":
            return True
    for i, word in enumerate(words):
        if _cmd_word_name(word) != "git":
            continue
        j = i + 1
        while j < len(words) and words[j].startswith("-"):
            j += 2 if words[j] in _GIT_VALUE_OPTIONS else 1
        if j < len(words) and words[j] == "push":
            return True
    return False


def _push_in_flight(ancestry: list | None = None) -> bool | None:
    """Is a `git push` actually being attempted right now? (issue cpv#192)

    Three-valued on purpose:

    * ``True``  — a ``git … push`` (or the pre-push hook itself) is an
      ancestor: we are running INSIDE a push. G0/G1 must be enforced.
    * ``False`` — ancestry is visible and carries no push: a developer ran
      ``publish.py --gate`` standalone. No push exists for G0/G1 to protect,
      so the quality gates run and nothing is blocked.
    * ``None``  — ancestry could not be determined (``ps`` failed). Callers
      MUST fail closed and treat this like ``True``: an undetectable ancestry
      must never become the bypass G0 exists to prevent.

    Each ancestor line is read as a shell command (see _cmdline_is_push): a
    ``git`` word followed, after its global options, by ``push``, or the
    pre-push hook itself (``.git/hooks/pre-push``, or the same path as the
    word after ``sh``/``bash``/``dash``/``zsh``), is push context. A line
    that cannot be parsed falls back to the substring test for that line
    only, so it fails closed.

    `ancestry` is passed in by a caller that already walked it (audit row 30);
    None means "walk it here".
    """
    if ancestry is None:
        ancestry = _get_process_ancestry()
    if not ancestry:
        return None
    return any(_cmdline_is_push(cmdline) for _pid, cmdline in ancestry)


# Directories no tree walk in this file should ever descend into: build output,
# vendored deps and VCS internals. One constant, used by the compiled-build gate,
# the shell lint and the fork-parity probe.
_SCAN_SKIP_DIRS = {"target", ".git", "node_modules", ".venv", "vendor",
                   "dist", "build", "obj", "zig-out", "zig-cache", ".zig-cache"}


# A workflow line that INVOKES Mega-Linter (CPV issue #228). `.mega-linter.yml`
# alone is not proof: a repo can keep the config after dropping the workflow step,
# and then "CI's Mega-Linter WILL enforce it" names a backstop that does not
# exist. Rendered from the same constant CPV's ci-preflight uses.
_MEGALINTER_WORKFLOW_RE = re.compile('(?im)^[^#\\n]*(?:\\buses:[ \\t]*[\'\\"]?[^\\s\'\\"#]*mega-?linter|mega-linter-runner|(?:oxsecurity|megalinter|nvuillam)/mega-?linter)')
_MEGALINTER_NOT_WIRED = ("This check was NOT run, and no .github/workflows/ file runs"
                         " Mega-Linter — it enforces it only in repos that run one.")


def _megalinter_workflow_wired(root: Path) -> bool:
    """True when any .github/workflows/*.yml|*.yaml invokes Mega-Linter.

    An unreadable workflow is skipped, never counted as a match — this
    function decides whether a CI backstop claim is TRUE, and a file that
    could not be read is not evidence a backstop exists (fail toward "not
    wired" rather than toward over-claiming a CI enforcement that may not
    be there).
    """
    wf_dir = root / ".github" / "workflows"
    if not wf_dir.is_dir():
        return False
    for wf in sorted(wf_dir.iterdir()):
        if not (wf.is_file() and wf.suffix in (".yml", ".yaml")):
            continue
        try:
            if _MEGALINTER_WORKFLOW_RE.search(wf.read_text(encoding="utf-8")):
                return True
        except (OSError, UnicodeDecodeError):
            continue
    return False


# w9-followups #3 (#228 follow-up): the same unconditional-backstop shape
# remained in the G2c/G2d skip lines below — rendered from the SAME constants
# cpv_ci_preflight uses, so the local gate and the preflight can never drift.
_ACTIONLINT_WORKFLOW_RE = re.compile('(?im)^[^#\\n]*(?:rhysd/actionlint|\\bactionlint\\b)')
_ACTIONLINT_NOT_WIRED = ("This check was NOT run, and no .github/workflows/ file runs"
                         " actionlint — it cannot be a CI backstop for a repo whose CI"
                         " never invokes it.")


def _actionlint_workflow_wired(root: Path) -> bool:
    """True when a workflow itself runs actionlint (a dedicated step, or the
    rhysd/actionlint action) — Mega-Linter's own YAML sub-linter is a
    DIFFERENT tool and does not count."""
    wf_dir = root / ".github" / "workflows"
    if not wf_dir.is_dir():
        return False
    for wf in sorted(wf_dir.iterdir()):
        if not (wf.is_file() and wf.suffix in (".yml", ".yaml")):
            continue
        try:
            if _ACTIONLINT_WORKFLOW_RE.search(wf.read_text(encoding="utf-8")):
                return True
        except (OSError, UnicodeDecodeError):
            continue
    return False


_MYPY_WORKFLOW_RUN_RE = re.compile('(?im)^[^#\\n]*\\bmypy\\b')
_MYPY_NOT_WIRED = ("This check was NOT run, and CI does not run mypy — no workflow runs"
                   " it directly and Mega-Linter is either not wired or does not enable"
                   " PYTHON_MYPY.")


def _mypy_workflow_wired(root: Path) -> bool:
    """True when CI actually runs mypy: Mega-Linter is wired and would run
    PYTHON_MYPY (explicitly enabled, OR no explicit ENABLE/ENABLE_LINTERS list
    at all -- Mega-Linter's own default is to run every linter it supports --
    and not explicitly disabled), OR a workflow directly invokes the mypy CLI.

    Mirrors cpv_ci_preflight._mypy_workflow_wired's enable/disable precedence
    (issue #228 follow-up); kept self-contained (no new top-level name) so the
    parity test's fixed 6-node extraction still holds.
    """
    if _megalinter_workflow_wired(root):
        cfg = root / ".mega-linter.yml"
        cfg_text: str | None = None
        if cfg.is_file():
            try:
                cfg_text = cfg.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                cfg_text = None
        if cfg_text is not None:
            enable_key_re = re.compile(r"^(ENABLE_LINTERS|ENABLE)\s*:(.*)$")
            disable_key_re = re.compile(r"^(DISABLE_LINTERS|DISABLE)\s*:(.*)$")
            item_re = re.compile(r"^\s*-\s*([A-Za-z0-9_]+)\s*$")
            lines = cfg_text.splitlines()

            def _ids(key_re: "re.Pattern[str]") -> set[str]:
                ids: set[str] = set()
                i, n = 0, len(lines)
                while i < n:
                    m = key_re.match(lines[i])
                    if not m:
                        i += 1
                        continue
                    inline = m.group(2).strip()
                    if inline.startswith("[") and inline.endswith("]"):
                        for tok in inline[1:-1].split(","):
                            tok = tok.strip().strip("'\"")
                            if tok:
                                ids.add(tok)
                        i += 1
                        continue
                    if inline and not inline.startswith("#"):
                        ids.add(inline.strip("'\""))
                        i += 1
                        continue
                    i += 1
                    while i < n:
                        line = lines[i]
                        stripped = line.strip()
                        if not stripped or stripped.startswith("#"):
                            i += 1
                            continue
                        item = item_re.match(line)
                        if item:
                            ids.add(item.group(1))
                            i += 1
                            continue
                        break
                return ids

            enabled = _ids(enable_key_re)
            explicit_enable = any(enable_key_re.match(x) for x in lines)
            would_run = "PYTHON_MYPY" in enabled or not explicit_enable
            if would_run:
                disabled = _ids(disable_key_re)
                if "PYTHON_MYPY" not in disabled and "PYTHON" not in disabled:
                    return True
    wf_dir = root / ".github" / "workflows"
    if wf_dir.is_dir():
        for wf in sorted(wf_dir.iterdir()):
            if not (wf.is_file() and wf.suffix in (".yml", ".yaml")):
                continue
            try:
                if _MYPY_WORKFLOW_RUN_RE.search(wf.read_text(encoding="utf-8")):
                    return True
            except (OSError, UnicodeDecodeError):
                continue
    return False


def _secret_scan(root: Path) -> int:
    """Secret-scan the working tree with trufflehog. 0 = clean, 1 = BLOCK.

    Shared by gate G3s and the `stage_secret_scan` pipeline stage (audit row 6).
    It must exist in BOTH places: the pre-push hook secret-scans FEATURE branches
    only — a default-branch / tag push is gated on publish.py ancestry instead —
    so a plugin that never ran `--install-hook`, or whose `core.hooksPath` was
    reset, would publish having scanned nothing. That is the shape of CPV issue
    #217 (a committed auth key reached main and sat there for 85 days while every
    local gate passed).

    trufflehog is a DEPENDENCY of this pipeline, not a precondition the publisher
    is told to satisfy: if it is missing we INSTALL it. Only a FAILED install
    blocks — and it must block, because "we never looked" and "we looked and
    found nothing" are not the same answer.
    """
    _trufflehog = _refuse_cwd_hit("trufflehog", shutil.which("trufflehog"))
    if not _trufflehog:
        cprint(f"  {YELLOW}trufflehog missing — installing it as a pipeline dependency...{NC}")
        # A stalled installer must land on the styled BLOCKED path below, not
        # die with a raw TimeoutExpired traceback (audit row 16).
        try:
            if shutil.which("brew"):
                subprocess.run([_exe("brew"), "install", "trufflehog"], timeout=900)
            if not shutil.which("trufflehog") and shutil.which("go"):
                subprocess.run(
                    [_exe("go"), "install", "github.com/trufflesecurity/trufflehog/v3@latest"],
                    timeout=900)
                # `go install` drops the binary in GOBIN/GOPATH/bin, which is
                # often not yet on PATH in this process. Resolve it THERE and
                # call it by absolute path. Do NOT prepend GOBIN to PATH instead:
                # a PATH mutation is ENV_INJECTION to CPV's own scanner, so the
                # generated file failed the very --strict gate it runs (CPV
                # #231), and it would leak into every later subprocess too.
                # GOPATH may be an os.pathsep-separated LIST (`first:second`);
                # `go install` writes to the FIRST entry's bin, so a naive
                # str(Path(GOPATH)/"bin") on the whole list resolved a bin dir
                # that never held the binary (w9-followups #5).
                _gopath_raw = os.environ.get("GOPATH") or str(Path.home() / "go")
                _gopath_first = next(
                    (p for p in _gopath_raw.split(os.pathsep) if p), str(Path.home() / "go")
                )
                _gobin = os.environ.get("GOBIN") or str(Path(_gopath_first) / "bin")
                _trufflehog = _refuse_cwd_hit("trufflehog", shutil.which("trufflehog", path=_gobin))
        except subprocess.TimeoutExpired:
            cprint(f"  {YELLOW}The trufflehog installer timed out (>900s).{NC}")
        except (OSError, subprocess.SubprocessError) as _exc:
            cprint(f"  {YELLOW}The trufflehog installer failed to run: {_exc}{NC}")
        # brew, or an installer that finished despite the timeout, lands it on PATH.
        _trufflehog = _trufflehog or _refuse_cwd_hit("trufflehog", shutil.which("trufflehog"))
    _trufflehog = _refuse_cwd_hit("trufflehog", _trufflehog)
    if not _trufflehog:
        cprint(f"  {RED}BLOCKED: trufflehog is not installed and could not be installed.{NC}")
        cprint(f"  {RED}The release was NOT secret-scanned — UNKNOWN is not clean.{NC}")
        cprint(f"  {RED}Install it and re-run:  brew install trufflehog{NC}")
        return 1
    # Exclude gitignored-AND-UNTRACKED paths from the WALK (not from the
    # results): scanning a large ignored corpus and discarding the hits is the
    # same verdict for far more work. `--others --ignored` lists exactly the
    # untracked-ignored set, so a TRACKED file stays scanned even when it also
    # matches .gitignore — such a file still ships, and skipping it would be a
    # scan-evasion vector.
    _sec_root = str(root.resolve()).rstrip("/")
    _ign = subprocess.run(
        [_exe("git"), "ls-files", "--others", "--ignored", "--exclude-standard", "--directory"],
        cwd=str(root), capture_output=True, text=True, timeout=120)
    _ign_paths = [ln.strip() for ln in (_ign.stdout or "").splitlines() if ln.strip()]
    _excl_fh = tempfile.NamedTemporaryFile(
        "w", suffix=".txt", delete=False, encoding="utf-8")
    try:
        # trufflehog matches these regexes against ABSOLUTE paths.
        _excl_fh.write("^" + re.escape(_sec_root + "/.git") + "\n")
        for _rel in sorted(_ign_paths):
            _excl_fh.write("^" + re.escape(_sec_root + "/" + _rel.rstrip("/")) + "\n")
        _excl_fh.close()
        # _trufflehog is a shutil.which result: from PATH, or from the GOBIN or
        # GOPATH bin of the go install above, which is the operator's own
        # setup, never plugin input. argv is a list and no shell runs.
        # ubs:ignore[py.security.command-injection,python.taint.command] - trufflehog path from the operator setup
        _th = subprocess.run(
            [_trufflehog, "filesystem", _sec_root, "--json", "--no-update", "--fail",
             # Without the widened set trufflehog OMITS `filtered_unverified`,
             # the bucket an expired / revoked / unreachable credential lands
             # in — a committed secret is a leak whether or not a runner can
             # reach its API (CPV issue #219).
             "--results=verified,unknown,unverified,filtered_unverified",
             "-x", _excl_fh.name],
            capture_output=True, text=True, timeout=900)
    except subprocess.TimeoutExpired:
        cprint(f"  {RED}BLOCKED: trufflehog timed out — scan INCOMPLETE, secrets UNKNOWN.{NC}")
        return 1
    finally:
        try:
            os.unlink(_excl_fh.name)
        except OSError:
            pass
    if _th.returncode == 183:
        _dets = []
        for _ln in (_th.stdout or "").splitlines():
            if not _ln.startswith("{"):
                continue
            try:
                _f = json.loads(_ln)
            except json.JSONDecodeError:
                continue
            _fs = _f.get("SourceMetadata", {}).get("Data", {}).get("Filesystem", {})
            _dets.append(f"{_f.get('DetectorName', '?')} in {_fs.get('file', '?')}")
        cprint(f"  {RED}BLOCKED: {len(_dets)} credential(s) detected.{NC}")
        for _d in _dets[:20]:
            cprint(f"    {RED}{_d}{NC}")
        cprint(f"  {RED}Redaction is NOT done by this gate. A verified live credential"
               f" must be ROTATED and purged from git history.{NC}")
        return 1
    if _th.returncode != 0:
        cprint(f"  {RED}BLOCKED: trufflehog exited {_th.returncode} — scan did not"
               f" complete, so secrets are UNKNOWN (that is not clean).{NC}")
        return 1
    cprint(f"  {GREEN}No credentials detected.{NC}")
    return 0


def _fork_parity_probe(root: Path, suite_timeout: float) -> int:
    """Re-run the suite with multiprocessing forced to fork. 0 = ok, 1 = BLOCK.

    Shared by gate G4b and the `stage_fork_parity` pipeline stage (audit row 14).

    `multiprocessing` defaults to FORK on Linux and SPAWN on macOS. Forking a
    multithreaded process copies mutex state, so a child can inherit a lock
    (sys.stderr's, logging's) held by a thread that does not exist in the child,
    and hang forever on its first write. The defect is INVISIBLE on a macOS dev
    box and fatal in CI: CPV shipped exactly that, turning an 8.7s run into a
    >300s timeout that failed both CI and Release AFTER a fully green local suite
    of 11,484 tests.

    Self-detecting: runs ONLY when this plugin's own Python creates process
    pools. Linux (already forks) -> skip, so CI is never doubled. No fork
    available -> WARN+skip. Blocks only when the probe RAN and the suite failed
    -- and a TIMEOUT counts, because a hang IS the signature.
    """
    _pool_src = []
    for p in root.rglob("*.py"):
        # `is_file()` + suppressed OSError (audit row 23): a DIRECTORY named
        # `*.py`, or an unreadable file, used to raise IsADirectoryError /
        # PermissionError out of read_text() and abort the whole gate with a
        # traceback.
        if not p.is_file():
            continue
        if any(part in _SCAN_SKIP_DIRS for part in p.relative_to(root).parts):
            continue
        try:
            _text = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if any(tok in _text for tok in ("ProcessPoolExecutor", "multiprocessing")):
            _pool_src.append(p)
    if not _pool_src:
        cprint(f"  {GREEN}No process pools in this plugin -- skipped.{NC}")
        return 0
    import multiprocessing as _mp
    if "fork" not in _mp.get_all_start_methods():
        cprint(f"  {YELLOW}WARNING: fork unavailable here -- parity probe SKIPPED.{NC}")
        cprint(f"  {YELLOW}Linux CI is the FIRST place the fork path will run.{NC}")
        return 0
    if _mp.get_start_method(allow_none=False) == "fork":
        cprint(f"  {GREEN}Platform already defaults to fork -- the normal test run covers it.{NC}")
        return 0
    _site = root / ".cpv-forkparity"
    _site.mkdir(exist_ok=True)
    (_site / "sitecustomize.py").write_text(
        "import multiprocessing as _m\n"
        "try:\n    _m.set_start_method('fork', force=True)\n"
        "except Exception:\n    pass\n",
        encoding="utf-8")
    try:
        _env = dict(os.environ)
        _env["PYTHONPATH"] = str(_site) + (
            os.pathsep + _env["PYTHONPATH"] if _env.get("PYTHONPATH") else "")
        try:
            _fp = subprocess.run(
                [_exe("uv"), "run", "pytest", "tests/", "-q", "--tb=short"],
                cwd=str(root), env=_env, timeout=suite_timeout).returncode
        except subprocess.TimeoutExpired:
            cprint(f"  {RED}BLOCKED: suite HUNG under the Linux fork default.{NC}")
            cprint(f"  {RED}Something forks a multithreaded process. Pass an explicit{NC}")
            cprint(f"  {RED}mp_context (spawn) to every pool instead of the platform default.{NC}")
            return 1
        if _fp != 0:
            cprint(f"  {RED}BLOCKED: tests fail under the Linux fork default.{NC}")
            cprint(f"  {RED}They pass under spawn -- this is what Linux CI will do to this commit.{NC}")
            return 1
        cprint(f"  {GREEN}Suite passes under the Linux fork default.{NC}")
        return 0
    finally:
        shutil.rmtree(_site, ignore_errors=True)


def _git_tracked_set(root: Path, *, recurse_submodules: bool = False) -> set[str] | None:
    """Return the posix paths (relative to `root`) git TRACKS, or None when git cannot answer.

    Issue #292: G2f ran shellcheck on everything `rglob` found, including gitignored
    untracked scratch that neither CI nor any other gate ever sees, and that blocked
    a real pre-push. `git ls-files` lists exactly the shipped population; a tracked
    file under an ignored directory is still listed, so it is never skipped. None
    means git failed (not a repo, timeout): the caller BLOCKS rather than guessing.
    `recurse_submodules` (TRDD-EC72XAC1) also lists the files of checked-out
    submodules, as `<submodule path>/<file>`, so a build-source submodule is kept.
    """
    cmd = [_exe("git"), "ls-files", "-z"]
    if recurse_submodules:
        cmd.append("--recurse-submodules")
    try:
        r = subprocess.run(cmd, cwd=str(root), capture_output=True, timeout=_GIT_TIMEOUT_S)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if r.returncode != 0:
        return None
    return {os.fsdecode(p) for p in r.stdout.split(b"\0") if p}


def _git_tracked_only(root: Path, candidates: list[Path]) -> list[Path] | None:
    """Return the candidates that git TRACKS, or None when git cannot answer (see `_git_tracked_set`)."""
    tracked = _git_tracked_set(root)
    if tracked is None:
        return None
    return [s for s in candidates if s.relative_to(root).as_posix() in tracked]


# Own bound for `claude plugin test`: independent of the pytest budget so that
# the pytest-timeout migrator keeps recognizing old publish.py files by shape.
_MOD_TEST_TIMEOUT_S = 1800.0
_MOD_TEST_TIMEOUT_ENV = "CPV_MOD_TEST_TIMEOUT"


def _mod_test_timeout() -> float:
    """Seconds allowed for `claude plugin test`; a positive env value widens or narrows it."""
    try:
        value = float(os.environ.get(_MOD_TEST_TIMEOUT_ENV, ""))
    except ValueError:
        return _MOD_TEST_TIMEOUT_S
    return value if value > 0 else _MOD_TEST_TIMEOUT_S

_MOD_TEST_SKIP_DIRS = frozenset({".git", ".venv", "node_modules", ".claude", "reports", "reports_dev", "dist", "build"})


def _is_mod(root: Path) -> bool | None:
    """True for a mod (hooks/hooks.json lists "modules"), False for a plain plugin.

    None means hooks/hooks.json exists but cannot be read or parsed: the caller
    BLOCKS, because a broken manifest must not silently skip the mod gate.
    """
    hooks_json = root / "hooks" / "hooks.json"
    if not hooks_json.is_file():
        return False
    try:
        data = json.loads(hooks_json.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    modules = data.get("modules") if isinstance(data, dict) else None
    return isinstance(modules, list) and len(modules) > 0


def _has_mod_test_file(root: Path) -> bool:
    """True when the mod itself ships a *.test.ts / *.test.tsx (vendor dirs pruned)."""
    for _dir, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in _MOD_TEST_SKIP_DIRS]
        if any(f.endswith((".test.ts", ".test.tsx")) for f in files):
            return True
    return False


def _mod_test_gate(root: Path) -> int:
    """Run `claude plugin test` for a mod; 0 = pass or not a mod, else BLOCK.

    A mod is tested by Claude Code itself (`*.test.ts` / `*.test.tsx` run in the
    hook environment); pytest cannot see them. Issue #318 item 4: without this
    a mod could release with failing or missing mod tests. A missing claude CLI,
    an unreadable hooks.json or a mod with no test file BLOCKS - there is no skip.
    This gate runs where publish.py runs (the maintainer machine, via the
    pre-push hook and the publish flow); CI runs its own pytest shards.
    """
    mod = _is_mod(root)
    if mod is None:
        cprint(f"  {RED}BLOCKED: hooks/hooks.json is unreadable or not valid JSON.{NC}")
        return 1
    if not mod:
        return 0
    cprint(f"  {BOLD}Mod detected: running `claude plugin test`...{NC}")
    if not _has_mod_test_file(root):
        cprint(f"  {RED}BLOCKED: mod ships no *.test.ts or *.test.tsx file.{NC}")
        return 1
    if _exe("claude") == "claude":  # _exe returns the bare name only when claude is not on PATH
        cprint(f"  {RED}BLOCKED: the claude CLI is not on PATH; it is needed to test a mod.{NC}")
        return 1
    try:
        r = run_program("claude", ["plugin", "test", str(root)], cwd=root, check=False,
                        timeout=_mod_test_timeout())
    except (subprocess.TimeoutExpired, OSError) as exc:
        cprint(f"  {RED}BLOCKED: claude plugin test did not finish: {exc}{NC}")
        return 1
    if r.returncode != 0:
        cprint(f"  {RED}BLOCKED: claude plugin test failed (exit {r.returncode}).{NC}")
        return 1
    cprint(f"  {GREEN}Mod tests passed.{NC}")
    return 0


def run_gate(root: Path) -> int:
    """Quality gate. Blocks on any quality issue; returns 0 if clean.

    G0 (orchestrator) and G1's version-bump block protect a PUSH, so they are
    enforced only while one is in flight; a standalone ``--gate`` run gets the
    quality checks the flag advertises (issue cpv#192).
    """
    cprint(f"\n{BOLD}Pre-push gate checks{NC}\n")

    # Gate 0: Orchestrator check — only publish.py may trigger a push.
    # Prevents a user from running `git push` directly and bypassing the
    # version-bump / changelog / tag / release pipeline. Uses process
    # ancestry (non-spoofable), NOT env vars.
    #
    # Enforced ONLY when a push is actually in flight: G0's invariant is "no
    # PUSH bypasses the pipeline", not "no checks may run". A standalone
    # `--gate` pushes nothing, so blocking it defended nothing and told the
    # user they attempted an action they never took (issue cpv#192). A direct
    # `git push` still carries git-push ancestry and is still blocked.
    cprint(f"{BLUE}[G0] Checking push orchestrator...{NC}")
    # POSIX-only, LOUDLY (audit row 2). Every ancestry probe below shells out to
    # `ps -p`, which does not exist on Windows: there OSError makes the walk
    # return [], `_push_in_flight` returns None (fail-closed) and
    # `_called_by_publish_orchestrator` returns False — so G0 would block EVERY
    # push including publish.py's own, and the plugin could never be released,
    # with no explanation. Refuse explicitly instead of failing mysteriously.
    if os.name != "posix":
        cprint(f"  {RED}publish.py canon is POSIX-only (macOS/Linux); Windows is unsupported{NC}")
        return 1
    # ONE ancestry walk feeds BOTH predicates (audit row 30): the walk costs up
    # to 30 `ps` subprocesses at 5s apiece, and it was being done twice per gate.
    _ancestry = _get_process_ancestry()
    push_ctx = _push_in_flight(_ancestry)
    if push_ctx is False:
        cprint(f"  {YELLOW}No push in flight — standalone gate run; orchestrator check not applicable.{NC}")
    elif not _called_by_publish_orchestrator(root, _ancestry):
        # push_ctx is True (inside a pre-push hook) or None (ancestry
        # unknown — fail CLOSED: treat as a push we cannot vouch for).
        cprint("")
        cprint(f"  {RED}========================================{NC}")
        cprint(f"  {RED}  BLOCKED: Direct push not allowed{NC}")
        cprint(f"  {RED}  This push was not started by{NC}")
        cprint(f"  {RED}  scripts/publish.py, which must drive{NC}")
        cprint(f"  {RED}  every push (bump/changelog/tag/release).{NC}")
        if push_ctx is None:
            cprint(f"  {RED}  (process ancestry unavailable — failing closed){NC}")
        cprint(f"  {RED}  To release, run one of:{NC}")
        cprint(f"  {RED}    uv run python scripts/publish.py --patch{NC}")
        cprint(f"  {RED}    uv run python scripts/publish.py --minor{NC}")
        cprint(f"  {RED}    uv run python scripts/publish.py --major{NC}")
        cprint(f"  {RED}========================================{NC}")
        return 1
    else:
        cprint(f"  {GREEN}Orchestrated by publish.py.{NC}")

    # Gate 1: Version bump check — local vs remote
    # Resolves <publish remote>/HEAD dynamically so the gate works on both `main` and
    # `master` default branches (and any other name). Skips only when the remote state
    # provably does not exist (no remote configured / no branch yet); an unreadable remote blocks.
    cprint(f"\n{BLUE}[G1] Checking version bump...{NC}")
    local_ver = get_current_version(root)
    if local_ver:
        gate_remote = _publish_remote(root)
        # Remote state: fetch first (local tracking refs may be stale) and tell "no remote
        # state exists" (skip) apart from "remote state exists but is unreadable" (unknown).
        _g1_unknown = ""
        _g1_checkable = _remote_configured(root, gate_remote)
        if _g1_checkable and not _refresh_remote_tracking_refs(root, gate_remote):
            _g1_checkable = False
            _g1_unknown = f"cannot fetch publish remote '{gate_remote}' after retrying"
        # Try <publish remote>/HEAD first (most reliable), then explicit main/master
        candidates: list[str] = []
        try:
            sym = subprocess.run(
                [_exe("git"), "symbolic-ref", f"refs/remotes/{gate_remote}/HEAD"],
                capture_output=True, text=True, cwd=str(root), timeout=10,
            )
            if sym.returncode == 0 and sym.stdout.strip():
                # Output looks like "refs/remotes/<remote>/main"
                branch = sym.stdout.strip().split("/")[-1]
                candidates.append(f"{gate_remote}/{branch}")
        except (OSError, subprocess.SubprocessError):
            pass
        for fallback in (f"{gate_remote}/main", f"{gate_remote}/master"):
            if fallback not in candidates:
                candidates.append(fallback)
        remote_ver: str | None = None
        matched_ref: str | None = None
        for ref in (candidates if _g1_checkable else []):
            try:
                r = subprocess.run(
                    [_exe("git"), "show", f"{ref}:.claude-plugin/plugin.json"],
                    capture_output=True, text=True, cwd=str(root), timeout=10,
                )
            except (OSError, subprocess.SubprocessError):
                continue
            if r.returncode == 0 and r.stdout:
                try:
                    data = json.loads(r.stdout)
                    rv = data.get("version")
                    if isinstance(rv, str):
                        remote_ver = rv
                        matched_ref = ref
                        break
                except json.JSONDecodeError:
                    continue
        if remote_ver is None and _g1_checkable and _remote_branch_ref_exists(root, gate_remote):
            _g1_unknown = (f"the branch on publish remote '{gate_remote}' exists but its "
                           f".claude-plugin/plugin.json could not be read")
        if _g1_unknown:
            # WHY (remote state unknown): with the remote state UNKNOWN, "skip the check" would render
            # "we could not look" as "nothing to compare". In a push context (or unknown
            # ancestry) that lets a version that was never bumped through, so BLOCK; a standalone run
            # pushes nothing, so it warns and continues.
            if push_ctx is False:
                cprint(f"  {YELLOW}WARNING: {_g1_unknown}: the remote version is UNKNOWN, version-bump check SKIPPED (standalone run, no push to protect).{NC}")
            else:
                cprint(f"  {RED}BLOCKED: {_g1_unknown}: the remote version is UNKNOWN, so the version bump cannot be verified.{NC}")
                return 1
        elif remote_ver is None:
            cprint(f"  {YELLOW}No publish remote configured or it has no branch yet (first push) — skipping version-bump check.{NC}")
        elif local_ver == remote_ver and _release_reviewed_in_flight(root, _ancestry):
            # Issue #313 review: --release-reviewed releases a commit that is ALREADY the remote
            # tip, so local == remote is the expected state, not a skipped bump. The hook fires
            # for its tag-only push; without this G1 would block every reviewed release.
            cprint(f"  {GREEN}Reviewed release of {local_ver}: the version is already on {matched_ref} by design.{NC}")
        elif local_ver == remote_ver:
            # Same principle as G0 (issue cpv#192): "version must be bumped"
            # is an invariant about a PUSH. During a real publish the bump has
            # already happened when the hook fires, so hitting this in push
            # context means a bypass — block. Standalone, pre-bump is the
            # NORMAL state (the pipeline bumps later); blocking would just
            # recreate the G0 complaint one gate down.
            if push_ctx is False:
                cprint(f"  {YELLOW}Version not bumped yet ({local_ver} == {matched_ref}) — fine for a standalone check; the publish pipeline bumps before pushing.{NC}")
            else:
                cprint(f"  {RED}BLOCKED: Version not bumped — local {local_ver} == {matched_ref} {remote_ver}{NC}")
                return 1
        else:
            cprint(f"  {GREEN}Version bump OK: {remote_ver} → {local_ver} (via {matched_ref}){NC}")

    # Gate 2: Lint with ruff. MANDATORY — missing scripts/ dir is a BLOCK.
    cprint(f"\n{BLUE}[G2] Linting...{NC}")
    scripts_dir = root / "scripts"
    if not scripts_dir.is_dir():
        cprint(f"  {RED}BLOCKED: scripts/ directory missing — cannot lint.{NC}")
        return 1
    # 300s, not 120 (audit row 17): `uv run` CREATES/SYNCS the venv on a cold
    # machine before ruff even starts, which routinely exceeds two minutes — so
    # the tighter bound blocked a perfectly healthy tree with "Command failed".
    # Same order as every other gate here.
    # #254: `--config .ruff.toml` is explicit so a nested ruff.toml or a pyproject
    # [tool.ruff] table cannot make this gate laxer than CI Mega-Linter, which reads
    # the same canonical file.
    lint_result = subprocess.run(
        [_exe("uv"), "run", "ruff", "check", "--config", ".ruff.toml", "."],
        cwd=str(root), timeout=300)
    if lint_result.returncode != 0:
        cprint(f"  {RED}BLOCKED: Lint issues found{NC}")
        return 1
    cprint(f"  {GREEN}Lint passed.{NC}")

    # Gate 2b: Copy-paste detection (jscpd) — PARITY with ci.yml Mega-Linter COPYPASTE_JSCPD.
    # CI's Lint job fails on jscpd duplication over the .jscpd.json threshold; surface it locally
    # BEFORE the bump/tag/push. jscpd needs Node/npx; if it cannot be obtained, DEGRADE to a
    # non-blocking WARNING (CI still enforces it) — a green gate then does NOT guarantee green CI
    # for the copy-paste dimension (issue #143). NEVER false-block a push on a tool-install failure.
    cprint(f"\n{BLUE}[G2b] Copy-paste check (jscpd, parity with CI)...{NC}")
    # CPV #228: the skip lines of the Mega-Linter-backed gates (jscpd, mypy,
    # shellcheck) name a CI backstop only when a workflow actually runs Mega-Linter.
    _ml_wired = _megalinter_workflow_wired(root)
    jscpd_bin = shutil.which("jscpd")
    jscpd_bin = _refuse_cwd_hit("jscpd", jscpd_bin)
    # Resolve npx ONCE into a variable so mypy narrows it (a second
    # shutil.which("npx") call INSIDE the list keeps the element typed
    # `str | None`, making base_cmd `list[str | None]` → subprocess.run
    # [arg-type] under --strict). issue #151.
    npx_bin = shutil.which("npx")
    npx_bin = _refuse_cwd_hit("npx", npx_bin)
    base_cmd = [jscpd_bin] if jscpd_bin else ([npx_bin, "--yes", "jscpd"] if npx_bin else None)
    if base_cmd is None:
        cprint(f"  {YELLOW}WARNING: jscpd/npx not found — copy-paste check SKIPPED locally.{NC}")
        if _ml_wired:
            cprint(f"  {YELLOW}CI's Mega-Linter WILL enforce it (.jscpd.json threshold). A green gate does")
            cprint(f"  {YELLOW}NOT guarantee green CI for the copy-paste dimension (issue #143). Install")
            cprint(f"  {YELLOW}Node/npx for full local parity.{NC}")
        else:
            cprint(f"  {YELLOW}{_MEGALINTER_NOT_WIRED}{NC}")
    else:
        # Probe distinguishes 'jscpd unavailable/uninstallable' (WARN) from 'jscpd ran, found dupes' (BLOCK).
        # A list literal, not base_cmd + [...]: UBS reads a concatenated argv as a
        # program chosen at run time, while here argv[0] is still the shutil.which
        # result above.
        probe = subprocess.run([*base_cmd, "--version"], cwd=str(root),
                               capture_output=True, text=True, timeout=180)
        if probe.returncode != 0:
            cprint(f"  {YELLOW}WARNING: jscpd could not run (npx fetch/install failed) — SKIPPED locally.{NC}")
            if _ml_wired:
                cprint(f"  {YELLOW}CI's Mega-Linter WILL enforce it; green gate != green CI for copy-paste (issue #143).{NC}")
            else:
                cprint(f"  {YELLOW}{_MEGALINTER_NOT_WIRED}{NC}")
        else:
            cp = subprocess.run([*base_cmd, "."], cwd=str(root), timeout=300).returncode
            if cp != 0:
                cprint(f"  {RED}BLOCKED: jscpd found copy-paste duplication over the .jscpd.json threshold{NC}")
                cprint(f"  {RED}(parity with CI Mega-Linter). Reduce duplication or raise the threshold in .jscpd.json.{NC}")
                return 1
            cprint(f"  {GREEN}Copy-paste check passed.{NC}")

    # Gate 2c: Workflow-syntax lint (actionlint) — PARITY with ci.yml Lint job.
    # CI runs actionlint on .github/workflows/*; surface a workflow-syntax error
    # locally BEFORE the bump/tag/push. actionlint is a single static binary; if it
    # is not on PATH, DEGRADE to a non-blocking WARNING (CI still enforces it) — a
    # green gate then does NOT guarantee green CI for the workflow-syntax dimension.
    # NEVER false-block a push on a missing-tool case (the issue #143 pattern).
    cprint(f"\n{BLUE}[G2c] Workflow lint (actionlint, parity with CI)...{NC}")
    wf_dir = root / ".github" / "workflows"
    has_workflows = wf_dir.is_dir() and (any(wf_dir.glob("*.yml")) or any(wf_dir.glob("*.yaml")))
    actionlint_bin = shutil.which("actionlint")
    actionlint_bin = _refuse_cwd_hit("actionlint", actionlint_bin)
    # w9-followups #3b (#228 follow-up): claim the CI backstop only when a
    # workflow actually runs actionlint.
    _al_wired = _actionlint_workflow_wired(root)
    if not has_workflows:
        cprint(f"  {GREEN}No workflows to lint — skipped.{NC}")
    elif actionlint_bin is None:
        cprint(f"  {YELLOW}WARNING: actionlint not found — workflow lint SKIPPED locally.{NC}")
        if _al_wired:
            cprint(f"  {YELLOW}CI's Lint job WILL enforce it. A green gate does NOT guarantee green CI")
            cprint(f"  {YELLOW}for the workflow-syntax dimension. Install actionlint for full parity.{NC}")
        else:
            cprint(f"  {YELLOW}{_ACTIONLINT_NOT_WIRED}{NC}")
    else:
        al = subprocess.run([actionlint_bin], cwd=str(root), timeout=120).returncode
        if al != 0:
            cprint(f"  {RED}BLOCKED: actionlint found workflow-syntax errors (parity with CI Lint job).{NC}")
            return 1
        cprint(f"  {GREEN}Workflow lint passed.{NC}")

    # Gate 2d: Static type-check (mypy) — PARITY with ci.yml Lint job
    # (`uv run mypy scripts/ --ignore-missing-imports`). Surface a type error
    # locally BEFORE the bump/tag/push. A `--version` probe distinguishes
    # 'mypy unavailable' (WARN + skip, never false-block) from 'mypy ran, found
    # errors' (BLOCK) — the issue #143 degrade-gracefully pattern.
    cprint(f"\n{BLUE}[G2d] Type-check (mypy, parity with CI)...{NC}")
    mypy_bin = shutil.which("mypy")
    mypy_bin = _refuse_cwd_hit("mypy", mypy_bin)
    mypy_cmd = [mypy_bin] if mypy_bin else (["uv", "run", "mypy"] if shutil.which("uv") else None)
    mypy_cmd = _resolve_argv0(mypy_cmd) if mypy_cmd else None
    # w9-followups #3b (#228 follow-up): claim the CI backstop only when CI
    # actually runs mypy — Mega-Linter being wired for SOME linter is not proof
    # it enables PYTHON_MYPY specifically.
    _mypy_wired = _mypy_workflow_wired(root)
    if mypy_cmd is None:
        cprint(f"  {YELLOW}WARNING: mypy/uv not found — type-check SKIPPED locally.{NC}")
        if _mypy_wired:
            cprint(f"  {YELLOW}CI's Lint job WILL enforce it; a green gate does NOT guarantee green CI for types.{NC}")
        else:
            cprint(f"  {YELLOW}{_MYPY_NOT_WIRED}{NC}")
    else:
        probe = subprocess.run([*mypy_cmd, "--version"], cwd=str(root),
                               capture_output=True, text=True, timeout=120)
        if probe.returncode != 0:
            cprint(f"  {YELLOW}WARNING: mypy could not run — type-check SKIPPED locally.{NC}")
            if _mypy_wired:
                cprint(f"  {YELLOW}CI's Lint job WILL enforce it; green gate != green CI for types.{NC}")
            else:
                cprint(f"  {YELLOW}{_MYPY_NOT_WIRED}{NC}")
        else:
            mt = subprocess.run([*mypy_cmd, "scripts/", "--ignore-missing-imports"],
                                cwd=str(root), timeout=300).returncode
            if mt != 0:
                cprint(f"  {RED}BLOCKED: mypy found type errors in scripts/ (parity with CI Lint job).{NC}")
                return 1
            cprint(f"  {GREEN}Type-check passed.{NC}")

    # Gate 2e: compiled-component build gates (Rust/Go/.NET/Swift/Zig) -- issue #175.
    # Self-detecting + table-driven: for each language, glob its manifest in the tree
    # (a checked-out build-source submodule, or an in-tree component). No manifest ->
    # clean skip. Manifest present but toolchain absent -> WARN+skip (CI / the build
    # pipeline backstops it); toolchain ran + a command failed -> BLOCK. Mirrors the
    # G2b/G2c/G2d degrade-if-absent idiom so a missing toolchain never false-blocks a
    # push. Only Rust + Go get a test command (cargo test / go test are no-ops on zero
    # tests); the others are build-only (their test runners error on "no tests", which
    # would be a false block) -- CI runs the full per-language test matrix.
    cprint(f"\n{BLUE}[G2e] Compiled-component build gates (issue #175)...{NC}")
    _compiled_skip = {"target", ".git", "node_modules", ".venv", "vendor",
                      "dist", "build", "obj", "zig-out", "zig-cache", ".zig-cache"}

    # TRDD-EC72XAC1: build only what git TRACKS (submodule contents included). rglob also
    # finds gitignored scratch (e.g. a Cargo.toml under scripts_dev/) that CI never builds,
    # and clippy on it blocked a real push. Unanswerable git query -> BLOCK (fail closed).
    _g2e_tracked = _git_tracked_set(root, recurse_submodules=True)
    if _g2e_tracked is None:
        cprint(f"  {RED}BLOCKED: `git ls-files` failed, cannot tell which compiled components are tracked.{NC}")
        return 1

    def _find_manifests(pattern):
        # Tracked filter runs BEFORE the top-level pruning below, so an untracked
        # manifest higher up cannot hide a tracked nested one.
        found = [
            m for m in root.rglob(pattern)
            if m.relative_to(root).as_posix() in _g2e_tracked
            and not any(part in _compiled_skip for part in m.relative_to(root).parts)
        ]
        # Keep only top-level manifests: a workspace/module root covers its members, so
        # a nested manifest inside another matched manifest dir is not run standalone.
        return [m for m in found if not any(o is not m and o.parent in m.parents for o in found)]

    # (label, manifest glob, toolchain, builder(manifest) -> [(cmd, cwd), ...])
    _compiled_gates = [
        ("Rust", "Cargo.toml", "cargo", lambda m: [
            (["cargo", "clippy", "--manifest-path", str(m), "--all-targets", "--", "-D", "warnings"], str(root)),
            (["cargo", "test", "--manifest-path", str(m)], str(root)),
        ]),
        ("Go", "go.mod", "go", lambda m: [
            (["go", "vet", "./..."], str(m.parent)),
            (["go", "build", "./..."], str(m.parent)),
            (["go", "test", "./..."], str(m.parent)),
        ]),
        ("C#/.NET", "*.csproj", "dotnet", lambda m: [
            (["dotnet", "build", str(m)], str(root)),
        ]),
        ("Swift", "Package.swift", "swift", lambda m: [
            (["swift", "build"], str(m.parent)),
        ]),
        ("Zig", "build.zig", "zig", lambda m: [
            (["zig", "build"], str(m.parent)),
        ]),
    ]
    _saw_compiled = False
    for _label, _pattern, _tool, _builder in _compiled_gates:
        _manifests = _find_manifests(_pattern)
        if not _manifests:
            continue
        _saw_compiled = True
        if shutil.which(_tool) is None:
            cprint(f"  {YELLOW}WARNING: {_label} component(s) present but `{_tool}` not found -- {_label} build SKIPPED locally.{NC}")
            cprint(f"  {YELLOW}CI / the build pipeline WILL build it; a green gate does NOT guarantee green CI for {_label}.{NC}")
            continue
        for _manifest in _manifests:
            _rel = _manifest.relative_to(root)
            for _cmd, _cwd in _builder(_manifest):
                _shown = " ".join(_cmd)
                try:
                    _rc = subprocess.run(_resolve_argv0(_cmd), cwd=_cwd, timeout=1200).returncode
                except subprocess.TimeoutExpired:
                    cprint(f"  {YELLOW}WARNING: `{_shown}` timed out (>1200s) for {_rel} -- SKIPPED locally; CI backstops.{NC}")
                    break
                if _rc != 0:
                    cprint(f"  {RED}BLOCKED: `{_shown}` failed for {_rel}.{NC}")
                    return 1
        cprint(f"  {GREEN}{_label} build passed ({len(_manifests)} component(s)).{NC}")

    # C/C++: build systems are non-uniform (CMake/Make/Meson/Autotools/Bazel...) with no
    # single false-block-safe local command, and a build depends on system libraries the
    # author machine may lack. So the local gate DETECTS + NOTES (never blocks) -- the
    # plugin build workflow (controlled toolchain) is the authoritative C/C++ builder.
    # Owner src/ ruling 2026-11-28 (TRDD-NFKQ65E1 is the card): the C/C++ source
    # stays git tracked under src/, and the binaries built from it for all platforms go into bin/.
    def _tree_has(pattern):
        # Tracked files only (same population as the manifest gates above).
        return any(
            p.relative_to(root).as_posix() in _g2e_tracked
            and not any(part in _compiled_skip for part in p.relative_to(root).parts)
            for p in root.rglob(pattern)
        )

    _cxx_src = any(_tree_has(x) for x in ("*.c", "*.cc", "*.cpp", "*.cxx"))
    _cxx_build = any(_tree_has(x) for x in ("CMakeLists.txt", "Makefile", "meson.build", "configure.ac"))
    if _cxx_src and _cxx_build:
        _saw_compiled = True
        cprint(f"  {YELLOW}NOTE: C/C++ component detected -- its build is authoritative in CI (controlled")
        cprint(f"  {YELLOW}toolchain); the local gate skips non-uniform C/C++ build systems to avoid a")
        cprint(f"  {YELLOW}false block on a missing system dependency. The C/C++ source stays git tracked under src/;{NC}")
        cprint(f"  {YELLOW}the binaries for all platforms built into bin/ are what the plugin ships.{NC}")

    if not _saw_compiled:
        cprint(f"  {GREEN}No compiled component (Rust/Go/C/C++/.NET/Swift/Zig) -- skipped.{NC}")

    # Gate 2f: Shell lint (shellcheck) -- issue #175.
    # Self-detecting: runs ONLY when the plugin ships shell scripts (*.sh / *.bash).
    # No shell -> skip. Shell present but `shellcheck` absent -> WARN+skip (CI's
    # Mega-Linter BASH_SHELLCHECK backstops); shellcheck ran + found issues -> BLOCK.
    cprint(f"\n{BLUE}[G2f] Shell lint (shellcheck, issue #175)...{NC}")
    _sh_candidates = [
        s for s in list(root.rglob("*.sh")) + list(root.rglob("*.bash"))
        if not any(part in _compiled_skip for part in s.relative_to(root).parts)
    ]
    # Issue #292: lint ONLY git-tracked scripts -- the population CI and the other
    # gates see. rglob also finds gitignored/untracked scratch (e.g. scripts_dev/),
    # which blocked a real pre-push. An unanswerable git query BLOCKS (fail closed).
    _shell_scripts = _git_tracked_only(root, _sh_candidates)
    if _shell_scripts is None:
        cprint(f"  {RED}BLOCKED: `git ls-files` failed, cannot tell which shell scripts are tracked.{NC}")
        return 1
    if not _shell_scripts:
        cprint(f"  {GREEN}No shell scripts -- skipped.{NC}")
    elif shutil.which("shellcheck") is None:
        cprint(f"  {YELLOW}WARNING: shell scripts present but `shellcheck` not found -- shell lint SKIPPED locally.{NC}")
        if _ml_wired:
            cprint(f"  {YELLOW}CI's Mega-Linter (BASH_SHELLCHECK) WILL enforce it; green gate != green CI for shell.{NC}")
        else:
            cprint(f"  {YELLOW}{_MEGALINTER_NOT_WIRED}{NC}")
    else:
        sc = subprocess.run(
            [_exe("shellcheck"), *[str(s) for s in sorted(_shell_scripts)]],
            cwd=str(root), timeout=180).returncode
        if sc != 0:
            cprint(f"  {RED}BLOCKED: shellcheck found issues (parity with CI Mega-Linter BASH_SHELLCHECK).{NC}")
            return 1
        cprint(f"  {GREEN}Shell lint passed ({len(_shell_scripts)} script(s)).{NC}")

    # Gate 3: Validate via REMOTE CPV validator. MANDATORY — no skip, no exceptions.
    # CORNERSTONE: a plugin cannot be pushed unless validation passes with 0
    # blocking issues (WARNING allowed). The validator is ALWAYS fetched from
    # GitHub so a tampered local copy cannot weaken the rules.
    cprint(f"\n{BLUE}[G3] Validating plugin (remote CPV)...{NC}")
    if not shutil.which("uvx"):
        cprint(f"  {RED}BLOCKED: uvx not found on PATH.{NC}")
        return 1
    try:
        ve = subprocess.run(
            [_exe("uvx"), "--from",
             "git+https://github.com/Emasoft/claude-plugins-validation@v5.39.8",
             "--with", "pyyaml",
             "cpv-remote-validate", "plugin", ".", "--strict"],
            cwd=str(root), timeout=_CPV_TIMEOUT_SEC).returncode
    except subprocess.TimeoutExpired:
        cprint(f"  {RED}BLOCKED: the validator timed out after {_CPV_TIMEOUT_SEC:g}s "
               f"— it did not finish, so the verdict is UNKNOWN (not clean).{NC}")
        return 1
    # FAIL-CLOSED (audit row 1). CPV's verdict vocabulary is 0..4 (0=pass,
    # 1=CRITICAL, 2=MAJOR, 3=MINOR, 4=NIT); WARNING never gets its own exit
    # code. So anything >= 5 is not a verdict at all — it is the validator
    # FAILING TO RUN (127 = entrypoint missing, 137 = OOM-kill, ...). The old
    # `ve != 0 and ve < 5` test let every one of those fall through and print
    # "Validation passed", which is the exact RC-8 fail-open the CI workflows
    # were fixed for and this gate was not.
    if ve == 0:
        cprint(f"  {GREEN}Validation passed (0 blocking issues).{NC}")
    elif ve < 5:
        labels = {1: "CRITICAL", 2: "MAJOR", 3: "MINOR", 4: "NIT"}
        cprint(f"  {RED}BLOCKED: {labels[ve]} issues found{NC}")
        return 1
    else:
        cprint(f"  {RED}BLOCKED: the validator FAILED TO RUN (exit {ve}).{NC}")
        cprint(f"  {RED}That is outside CPV's 0-4 verdict range, so nothing was"
               f" validated — UNKNOWN is not clean.{NC}")
        return 1

    # Gate 3p: CI-parity preflight (issue #300). The SAME `ci-preflight` call as
    # pipeline stage 8, via the shared `_ci_preflight`. Without it the gate ran
    # jscpd, actionlint and mypy itself but none of the Mega-Linter sub-linters
    # (cspell, checkov, trivy, bandit), so a commit this gate passed could still
    # fail CI. A missing tool degrades to a WARNING inside ci-preflight, exactly
    # as on the publish path; a failure, a timeout or a missing uvx BLOCKS.
    cprint(f"\n{BLUE}[G3p] CI-parity preflight (remote CPV)...{NC}")
    if _ci_preflight(root) != 0:
        return 1

    # Gate 3s: Secret scan. A leak BLOCKS the release. Body lives in
    # `_secret_scan` because it is ALSO a pipeline stage (audit row 6): a plugin
    # that never ran --install-hook (or whose core.hooksPath was reset) would
    # otherwise publish with zero secret scanning.
    cprint(f"\n{BLUE}[G3s] Secret scan (trufflehog)...{NC}")
    if _secret_scan(root) != 0:
        return 1

    # Gate 4: Tests. MANDATORY — missing tests/ dir or zero tests is a BLOCK.
    cprint(f"\n{BLUE}[G4] Running tests...{NC}")
    test_dir = root / "tests"
    # Issue #215 — rglob, not glob. `tests/unit/test_*.py` is a layout pytest
    # collects happily, and a top-level-only probe read it as "no tests" and
    # blocked the push mid-way on a repo whose 205-test suite was green. The
    # zero-tests block is unweakened: pytest's exit 5 still catches an empty
    # collection below.
    if not (test_dir.is_dir() and any(test_dir.rglob("test_*.py"))):
        cprint(f"  {RED}BLOCKED: tests/ directory missing or empty.{NC}")
        cprint(f"  {RED}Every CPV plugin MUST ship tests.{NC}")
        return 1
    suite_timeout = _test_suite_timeout()
    try:
        te = subprocess.run(
            [_exe("uv"), "run", "pytest", "tests/", "-x", "-q", "--tb=short"],
            cwd=str(root), timeout=suite_timeout).returncode
    except subprocess.TimeoutExpired:
        cprint(f"  {RED}BLOCKED: Tests timed out after {suite_timeout:g}s.{NC}")
        cprint(f"  {RED}If the suite is legitimately longer, raise "
               f"{_TEST_SUITE_TIMEOUT_ENV} — do not trim or skip tests to fit.{NC}")
        return 1
    if te == 5:
        cprint(f"  {RED}BLOCKED: pytest collected 0 tests.{NC}")
        return 1
    if te != 0:
        cprint(f"  {RED}BLOCKED: Tests failed{NC}")
        return 1
    if _mod_test_gate(root) != 0:
        return 1
    cprint(f"  {GREEN}Tests passed.{NC}")

    # Gate 4b: Linux fork-parity probe. Body lives in `_fork_parity_probe`
    # because it is ALSO a pipeline stage (audit row 14) — with hooks
    # uninstalled the gate copy never runs, and CPV's own publish.py has had it
    # as a stage all along.
    cprint(f"\n{BLUE}[G4b] Linux fork-parity probe...{NC}")
    if _fork_parity_probe(root, suite_timeout) != 0:
        return 1

    cprint(f"\n{GREEN}{BOLD}All gates passed.{NC}")
    return 0


# -- Pipeline stages -----------------------------------------------------------

def stage_bypass_guard() -> None:
    """Step 1: Reject any env var that could bypass a check. No exceptions.

    Issue #22 hardening (v2.86.0): broadened from a fixed allowlist to
    prefix-pattern matching. Any env var matching ``PLUGIN_SKIP_*``,
    ``CPV_SKIP_*``, ``SKIP_*``, or named ``NO_VERIFY`` aborts the publish.
    Closes the loophole where a fresh skip name (e.g. ``CPV_SKIP_GATE7``)
    that was not in the original explicit list would silently slip past.

    Explicit infrastructure exemptions remain — all are read-only
    overrides used by CPV's own integrity / auth subsystems and never
    skip a gate:
        * ``PLUGIN_SKIP_GITHUB_INTEGRITY=1`` — bypasses the GitHub-anchored
          integrity check (see the hash-verify module). That check is a
          defence against tampering, NOT a publish gate.
        * ``CPV_SKIP_GITHUB_INTEGRITY=1`` — the LEGACY spelling of the same
          override, still honoured (deprecated, TRDD-bbff5bc5).
        * ``CPV_SKIP_GH_AUTH_CHECK=1`` — used by `_ensure_gh_auth` to bypass
          the `gh auth status` round-trip on flaky networks. Auth still
          has to work for the actual `git push` / `gh release create`;
          this only skips the precheck.
        * ``PLUGIN_SKIP_INSTALL_SMOKE=1`` — read and documented by
          `stage_install_smoke`, which runs POST-RELEASE and can never fail the
          publish. Without this entry the documented flag aborted the run here
          instead (audit row 5), so the flag was dead code.

    The ``PLUGIN_`` spelling MUST be exempt: the hash-verify module renamed
    the var and instructs users to export it, yet ``PLUGIN_SKIP_`` is a
    forbidden PREFIX here — so without this entry, following that module's
    own deprecation notice aborts the publish as a "bypass attempt". It
    grants NO new capability (the same override is already exempt under its
    legacy name). There is deliberately no ``PLUGIN_SKIP_GH_AUTH_CHECK``
    entry — no such var exists, and exempting a name nothing reads would
    widen the bypass surface for nothing.

    All are documented exemptions, listed below and excluded from the
    pattern match.
    """
    cprint(f"\n{BOLD}[1/15] Checking for bypass attempts...{NC}")
    # Explicit infrastructure exemptions — see docstring above.
    exemptions = {
        "PLUGIN_SKIP_GITHUB_INTEGRITY",
        "CPV_SKIP_GITHUB_INTEGRITY",
        "CPV_SKIP_GH_AUTH_CHECK",
        # `stage_install_smoke` reads this and documents it (audit row 5).
        # Without the exemption, setting the documented flag ABORTED the publish
        # at stage 1 instead of skipping the post-release smoke test — a dead
        # code path. It skips nothing that gates the release: the smoke test
        # runs AFTER the release is already public and can never fail it.
        "PLUGIN_SKIP_INSTALL_SMOKE",
    }
    forbidden_prefixes = ("PLUGIN_SKIP_", "CPV_SKIP_", "SKIP_")
    forbidden_exact = {"NO_VERIFY"}
    attempted = [
        v
        for v in sorted(os.environ)
        if (v.startswith(forbidden_prefixes) or v in forbidden_exact) and v not in exemptions
        if os.environ.get(v)
    ]
    if attempted:
        cprint(f"  {RED}BLOCKED: forbidden env vars set: {', '.join(attempted)}{NC}")
        cprint(f"  {RED}The publish pipeline enforces every check. "
               f"Fix failures, do not skip them.{NC}")
        cprint(f"  {DIM}(infrastructure exemptions: {', '.join(sorted(exemptions))}){NC}")
        sys.exit(1)
    cprint(f"  {GREEN}No bypass vars set.{NC}")

def stage_check_clean(root: Path, dry_run: bool = False) -> None:
    """Step 2: Working tree must be clean, apart from a lone re-resolved uv.lock.

    THE uv.lock CARVE-OUT (audit row 26, CPV issue #149). The outer `uv run` that
    launched this pipeline can re-resolve `uv.lock` before publish.py's first
    line executes, so the tree is dirty through no fault of the author, on a file
    the pipeline itself rewrites two stages later. Aborting on it makes the
    publish unrunnable exactly when everything is correct. The carve-out is as
    narrow as it can be: `uv.lock` ALONE and nothing else, auto-committed and
    reported. Any other dirty path — including uv.lock beside a second file —
    still aborts.

    It keys on the porcelain STATUS CODE, not the path alone. `ln[3:]` by itself
    cannot tell ` M uv.lock` (modified — the case above) from `?? uv.lock`
    (UNTRACKED) or `UU uv.lock` (merge conflict), and auto-committing either of
    those is wrong: adding an untracked file here contradicts the #186
    never-sweep-untracked rule this same file enforces at the commit stage, and
    committing a conflicted lockfile is worse. Renames (`R  old -> new`) and
    quoted paths already fail closed — neither string equals `uv.lock`.
    """
    cprint(f"\n{BOLD}[2/15] Checking working tree...{NC}")
    r = run(["git", "status", "--porcelain"], cwd=root, capture=True)
    dirty = [ln for ln in r.stdout.splitlines() if ln.strip()]
    if (len(dirty) == 1 and dirty[0][:2] in (" M", "M ", "MM")
            and dirty[0][3:].strip() == "uv.lock"):
        if dry_run:
            # Issue #313: a preview must not write. The commit used to run here
            # before any preview-aware stage, so `--dry-run` committed the lockfile.
            cprint(f"  {YELLOW}Only uv.lock is dirty (the launching `uv run` re-resolved "
                   f"it). Would auto-commit uv.lock (issue #149); dry-run commits nothing.{NC}")
        else:
            cprint(f"  {YELLOW}Only uv.lock is dirty (the launching `uv run` re-resolved "
                   f"it) — auto-committing it (issue #149).{NC}")
            run(["git", "add", "--", "uv.lock"], cwd=root)
            run(["git", "commit", "-m", "chore: re-resolve uv.lock"], cwd=root)
        dirty = []
    if dirty:
        cprint(f"  {RED}Working tree is dirty. Commit or stash changes first.{NC}")
        cprint(r.stdout)
        sys.exit(1)
    cprint(f"  {GREEN}Clean.{NC}")

def stage_lint(root: Path) -> None:
    """Step 3: Lint + typecheck (ruff + mypy). MANDATORY — no skip.

    Runs ruff for style/syntax and mypy for static types in the same stage.
    Both must succeed — the cornerstone rule forbids any push with lint or
    type errors. Type-checking runs BEFORE the test suite so the cheap fails
    come before the expensive ones.
    """
    cprint(f"\n{BOLD}[3/15] Linting + type-checking...{NC}")
    scripts_dir = root / "scripts"
    if not scripts_dir.is_dir():
        cprint(f"  {RED}BLOCKED: scripts/ directory missing — cannot lint.{NC}")
        sys.exit(1)
    cprint(f"  {BLUE}ruff check --config .ruff.toml .{NC}")
    run(["uv", "run", "ruff", "check", "--config", ".ruff.toml", "."], cwd=root)
    cprint(f"  {BLUE}mypy scripts/ --ignore-missing-imports{NC}")
    run(["uv", "run", "mypy", "scripts/", "--ignore-missing-imports"], cwd=root)
    cprint(f"  {GREEN}Lint + typecheck passed.{NC}")

# Issue #31 (v2.98.0): browser-orphan cleanup signatures.
#
# A pytest run that spawns Playwright / dev-browser pages can leave
# behind dozens of `Chrome for Testing` / `chromium` / `headless_shell`
# processes if the test code (or fixtures) forget to close pages. Over
# a long debug session those orphans pile up, exhausting file
# descriptors or RAM and eventually crashing the browser or making
# the machine unresponsive. The baseline-diff cleanup below catches
# every leak regardless of test-code quality. NEVER skips tests — the
# iron rule (no plugin with issues pushed) is preserved.
_BROWSER_ORPHAN_SIGNATURES = (
    "Chrome for Testing",
    "chrome-for-testing",
    "headless_shell",
    "Chromium.app/Contents",
    "chromium-browser",
    "/playwright/",
    "playwright-core",
)


def _ps_table() -> dict:
    """Snapshot the process table as {pid: (pgid, command)}. {} when unreadable.

    Snapshot-then-grep — never live-grep: a `ps | grep <pattern>` pipeline finds
    its own shell as a false positive, because that shell has the pattern in its
    own argv.
    """
    try:
        snap = subprocess.run(
            [_exe("ps"), "-eo", "pid,pgid,command"],
            capture_output=True, text=True, check=False, timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return {}
    if snap.returncode != 0 or not snap.stdout:
        return {}
    table = {}
    for raw_line in snap.stdout.strip().split("\n")[1:]:
        parts = raw_line.strip().split(None, 2)
        if len(parts) < 3:
            continue
        try:
            table[int(parts[0])] = (int(parts[1]), parts[2])
        except ValueError:
            continue
    return table


def _snapshot_browser_pids() -> set:
    """Browser-signature PIDs currently alive."""
    return {
        pid for pid, (_pgid, cmd) in _ps_table().items()
        if any(sig in cmd for sig in _BROWSER_ORPHAN_SIGNATURES)
    }


def _cleanup_browser_orphans(baseline_pids: set, owner_pgid: int | None = None) -> int:
    """Kill browser-signature PIDs this pytest run actually spawned.

    TWO conditions, both required (audit row 20). Baseline-diff alone was not
    enough: a PID that merely APPEARED during the window can just as easily be a
    browser the maintainer opened by hand mid-run, and killing that is a real
    (and very confusing) loss — appearing-since-baseline does not imply
    ownership.

    * NOT in `baseline_pids` — pre-existing processes are never candidates; and
    * in the PROCESS GROUP that ran pytest. pytest is a child of this process
      and every browser it spawns inherits the group, while a browser opened
      from a GUI or another terminal is in a different session entirely. The
      PPID chain is NOT usable here: once pytest exits its orphans are
      reparented to init and the chain to pytest is gone — the pgid survives
      exactly that.

    `owner_pgid=None` disables the cleanup rather than falling back to the
    unsafe global diff: when ownership cannot be established, killing nothing is
    the correct answer.
    """
    import signal
    import time

    if owner_pgid is None:
        return 0
    new_pids = {
        pid for pid, (pgid, cmd) in _ps_table().items()
        if pid not in baseline_pids
        and pgid == owner_pgid
        and any(sig in cmd for sig in _BROWSER_ORPHAN_SIGNATURES)
    }
    if not new_pids:
        return 0
    killed = 0
    for pid in new_pids:
        try:
            os.kill(pid, signal.SIGTERM)
            killed += 1
        except (ProcessLookupError, PermissionError, OSError):
            pass
    if killed:
        time.sleep(1.5)
        for pid in new_pids:
            try:
                os.kill(pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError, OSError):
                pass
    return killed


def stage_tests(root: Path) -> None:
    """Step 4: Run pytest. MANDATORY — no skip, no exceptions.

    Cornerstone rule: failing tests block the push. Missing tests/ directory
    is a scaffolding bug and must be fixed, not bypassed.

    Order: tests run BEFORE the CPV validator so behavioral regressions fail
    fast on unit tests before the structural validator inspects the manifest.

    Issue #31 (v2.98.0): wrap the pytest invocation in a baseline-diff
    browser-orphan cleanup so dev-browser / Playwright leaks do not
    pile up Chrome-for-Testing processes. Tests still run
    unconditionally — the cleanup is a safety net, not a skip
    mechanism.
    """
    cprint(f"\n{BOLD}[4/15] Running tests...{NC}")
    test_dir = root / "tests"
    if not test_dir.is_dir():
        cprint(f"  {RED}BLOCKED: tests/ directory missing.{NC}")
        cprint(f"  {RED}Every CPV plugin MUST ship a tests/ directory.{NC}")
        sys.exit(1)
    baseline_browser_pids = _snapshot_browser_pids()
    # pytest is a child of this process, so it and everything it spawns inherit
    # THIS process group — which is what lets the cleanup below prove ownership
    # (audit row 20) instead of killing anything that merely appeared during the
    # window. A browser the maintainer opened by hand lives in a different
    # session and a different group, so it is now structurally out of range.
    owner_pgid = os.getpgrp()
    try:
        r = run(["uv", "run", "pytest", "tests/", "-x", "-q", "--tb=short"], cwd=root,
                check=False, timeout=_test_suite_timeout())
    finally:
        killed = _cleanup_browser_orphans(baseline_browser_pids, owner_pgid)
        if killed:
            cprint(f"  {YELLOW}Cleaned up {killed} orphaned browser process(es) spawned by pytest.{NC}")
    if r.returncode == 5:
        # pytest exit 5 = no tests collected. This is ALSO a block — no exceptions.
        cprint(f"  {RED}BLOCKED: pytest collected 0 tests.{NC}")
        cprint(f"  {RED}Every CPV plugin MUST ship at least one test.{NC}")
        sys.exit(1)
    if r.returncode != 0:
        cprint(f"  {RED}BLOCKED: tests failed (exit {r.returncode}).{NC}")
        sys.exit(r.returncode)
    mod_rc = _mod_test_gate(root)
    if mod_rc != 0:
        sys.exit(mod_rc)
    cprint(f"  {GREEN}Tests passed.{NC}")


def stage_validate(root: Path) -> None:
    """Step 5: Validate plugin via REMOTE CPV validator. MANDATORY — no skip.

    Cornerstone rule: a plugin cannot be pushed unless validation passes
    with 0 issues (WARNING allowed). The validator is ALWAYS fetched from
    GitHub (git+https://github.com/Emasoft/claude-plugins-validation@v5.39.8) via
    uvx so a local tampered copy cannot weaken the rules. No exceptions.

    Order: runs AFTER lint + tests so behavioral regressions fail fast
    before the structural validator even looks at the manifest.
    """
    cprint(f"\n{BOLD}[5/15] Validating plugin (remote CPV)...{NC}")
    if not shutil.which("uvx"):
        cprint(f"  {RED}BLOCKED: uvx not found on PATH.{NC}")
        cprint(f"  {RED}Install via: brew install uv  or  pip install uv{NC}")
        sys.exit(1)
    # Fetch CPV from GitHub and run validate_plugin remotely. --strict blocks
    # on CRITICAL(1), MAJOR(2), MINOR(3), NIT(4); WARNING(5+) passes.
    #
    # The budget is the SHARED `_CPV_TIMEOUT_SEC` (audit row 4). This call site
    # used to inherit `run()`'s 300s default while gate G3 gave the IDENTICAL
    # command 600s — three budgets for one command, with the tightest one on the
    # publish path.
    run([
        "uvx", "--from",
        "git+https://github.com/Emasoft/claude-plugins-validation@v5.39.8",
        "--with", "pyyaml",
        "cpv-remote-validate", "plugin", ".", "--strict",
    ], cwd=root, timeout=_CPV_TIMEOUT_SEC)
    cprint(f"  {GREEN}Validation passed (0 blocking issues).{NC}")


def stage_secret_scan(root: Path) -> None:
    """Step 6: Secret scan (trufflehog). MANDATORY — no skip.

    A PIPELINE stage, not only a gate stage (audit row 6). The gate copy runs
    from the pre-push hook; a plugin that never ran `--install-hook`, or whose
    `core.hooksPath` was reset, would otherwise publish with zero secret
    scanning. Runs BEFORE the bump/commit/tag/push, so a detected credential
    aborts with the tree untouched — a gate that fired after the push could not
    un-publish anything.
    """
    cprint(f"\n{BOLD}[6/15] Secret scan (trufflehog)...{NC}")
    if _secret_scan(root) != 0:
        sys.exit(1)


def stage_fork_parity(root: Path) -> None:
    """Step 7: Linux fork-parity probe. Self-detecting; blocks on a real failure.

    A PIPELINE stage for the same reason as `stage_secret_scan` (audit row 14):
    with hooks uninstalled the G4b gate copy never runs at all.

    On a plugin with process pools the suite therefore runs up to FOUR times per
    publish (stage_tests, stage_fork_parity, and the pre-push hook's G4 + G4b);
    plugins without pools self-detect and skip.
    """
    cprint(f"\n{BOLD}[7/15] Linux fork-parity probe...{NC}")
    if _fork_parity_probe(root, _fork_parity_timeout()) != 0:
        sys.exit(1)


def stage_ci_preflight(root: Path) -> None:
    """Step 8: CI-parity preflight via REMOTE CPV. MANDATORY — no skip.

    WHY THIS STAGE EXISTS. `validate_plugin --strict` (stage 4) does NOT run the
    gates this plugin's own GitHub-CI Lint job runs: jscpd copy-paste, actionlint,
    mypy, the `uv sync --extra dev` resolve, the enabled Mega-Linter sub-linters,
    and CPV's static CI-parity defect detectors. Without this stage a publish
    passes every LOCAL gate, bumps the version, commits, TAGS, PUSHES, and cuts a
    GitHub release — and only THEN goes red on GitHub, with the broken pipeline
    already shipped to everyone who installs the plugin.

    PLACEMENT IS LOAD-BEARING: this runs BEFORE stage_bump / stage_commit_and_push
    / stage_gh_release, so a parity failure aborts with the working tree untouched
    instead of leaving a half-published release behind.

    A MISSING TOOL NEVER BLOCKS THE PUBLISH. `ci-preflight` exits non-zero ONLY
    when a gate actually FAILED; every tool-absent case (no npx, no actionlint,
    no checkov, ...) degrades to a non-blocking WARNING and still exits 0. So a
    lean machine publishes exactly as before — it just gets less LOCAL coverage,
    which CI still enforces. Do not "harden" this into a hard tool requirement.
    """
    cprint(f"\n{BOLD}[8/15] CI-parity preflight (remote CPV)...{NC}")
    if _ci_preflight(root) != 0:
        sys.exit(1)


def _ci_preflight(root: Path) -> int:
    """Run `cpv-remote-validate ci-preflight .` via REMOTE CPV: 0 = passed, 1 = BLOCK.

    Shared by `stage_ci_preflight` (publish path) and gate G3p of `run_gate`
    (issue #300). With the publish path as its only caller, `--gate`, which the
    pre-push hook runs, never ran the Mega-Linter sub-linters this covers (cspell,
    checkov, trivy, bandit), so a gate-green commit pushed by hand still failed CI.
    Same contract in both callers: a missing tool degrades to a WARNING inside
    ci-preflight (exit 0); a failed gate, a timeout or a missing uvx BLOCKS.
    """
    if not shutil.which("uvx"):
        cprint(f"  {RED}BLOCKED: uvx not found on PATH.{NC}")
        cprint(f"  {RED}Install via: brew install uv  or  pip install uv{NC}")
        return 1
    # Explicit timeout (audit row 3): without one a stalled uvx or a network
    # hiccup hung the publish forever with the tree already lint/test/
    # validate-clean. A timeout BLOCKS, as `run()` does — an unfinished preflight
    # is not a passed preflight.
    try:
        rc = subprocess.run([
            _exe("uvx"), "--from",
            "git+https://github.com/Emasoft/claude-plugins-validation@v5.39.8",
            "--with", "pyyaml",
            "cpv-remote-validate", "ci-preflight", ".",
        ], cwd=str(root), timeout=_CPV_TIMEOUT_SEC).returncode
    except subprocess.TimeoutExpired:
        cprint(f"  {RED}BLOCKED: CI-parity preflight timed out after "
               f"{_CPV_TIMEOUT_SEC:g}s — it did not finish, so nothing was checked.{NC}")
        return 1
    if rc != 0:
        cprint(f"  {RED}BLOCKED: CI-parity preflight FAILED.{NC}")
        cprint(f"  {RED}The gates listed above would fail GitHub CI — and without this{NC}")
        cprint(f"  {RED}check they would only have failed AFTER the push (and, on the{NC}")
        cprint(f"  {RED}publish path, after the tag and release). Fix the causes, then re-run.{NC}")
        return 1
    cprint(f"  {GREEN}CI-parity preflight passed.{NC}")
    return 0


# ── Marketplace-registration helpers (mirror of CPV's own publish.py Gate 6) ─

def _find_parent_marketplace(plugin_root: Path) -> Path | None:
    """Walk up looking for a parent marketplace.json (Layout B signature)."""
    current = plugin_root.resolve().parent
    while current != current.parent:
        mp = current / ".claude-plugin" / "marketplace.json"
        if mp.is_file():
            try:
                rel = plugin_root.resolve().relative_to(current)
                parts = rel.parts
                if len(parts) >= 2 and parts[0] == "plugins":
                    return current
            except ValueError:
                pass
            return None
        current = current.parent
    return None


def _detect_layout(plugin_root: Path) -> tuple[str, dict]:
    """Detect Layout A (standalone+notify), Layout B (nested), or 'none'."""
    parent = _find_parent_marketplace(plugin_root)
    if parent is not None:
        return "B", {"marketplace_root": parent, "plugin_name": plugin_root.name}
    notify_wf = plugin_root / ".github" / "workflows" / "notify-marketplace.yml"
    if notify_wf.is_file():
        try:
            content = notify_wf.read_text(encoding="utf-8")
        except OSError:
            content = ""
        m_owner = re.search(r"^\s*MARKETPLACE_OWNER:\s*[\"']?([^\"'\s]+)[\"']?\s*$", content, re.MULTILINE)
        m_repo = re.search(r"^\s*MARKETPLACE_REPO:\s*[\"']?([^\"'\s]+)[\"']?\s*$", content, re.MULTILINE)
        return "A", {
            "notify_workflow": notify_wf,
            "mkt_owner": m_owner.group(1) if m_owner else None,
            "mkt_repo": m_repo.group(1) if m_repo else None,
        }
    return "none", {}


def _gh_secret_exists(plugin_root: Path, secret_name: str) -> bool | None:
    """Whether a GitHub secret exists on this repo: True, False, or None (cannot check)."""
    gh = shutil.which("gh")
    gh = _refuse_cwd_hit("gh", gh)
    if gh is None:
        return None
    # Why: issue #239 — without --repo, gh infers the repo from cwd/remotes and can
    # query a different repo than the one being released. Pin it to the publish remote
    # slug; no slug or a gh failure = cannot check (None), never a false "absent".
    slug = _current_repo_slug(plugin_root)
    if not slug:
        return None
    r = subprocess.run([gh, "secret", "list", "--repo", slug], cwd=str(plugin_root),
                       capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        return None
    for line in r.stdout.splitlines():
        if line.split("\t", 1)[0].strip() == secret_name:
            return True
    return False


def _current_repo_slug(plugin_root: Path) -> str | None:
    """Return owner/repo slug for the publish remote, or None."""
    r = subprocess.run([_exe("git"), "remote", "get-url", _publish_remote(plugin_root)], cwd=str(plugin_root),
                       capture_output=True, text=True, timeout=30)
    if r.returncode != 0:
        return None
    m = re.search(r"[:/]([^/:]+)/([^/]+?)(?:\.git)?$", r.stdout.strip())
    return f"{m.group(1)}/{m.group(2)}" if m else None


def _read_plugin_name(plugin_root: Path) -> str:
    pj = plugin_root / ".claude-plugin" / "plugin.json"
    if pj.is_file():
        try:
            data = json.loads(pj.read_text(encoding="utf-8"))
            name = data.get("name")
            if isinstance(name, str) and name:
                return name
        except (OSError, json.JSONDecodeError):
            pass
    return plugin_root.name


def _fetch_remote_marketplace_json(owner: str, repo: str) -> dict | None:
    gh = shutil.which("gh")
    gh = _refuse_cwd_hit("gh", gh)
    if gh is None:
        return None
    r = subprocess.run(
        [gh, "api", f"repos/{owner}/{repo}/contents/.claude-plugin/marketplace.json",
         "-H", "Accept: application/vnd.github.raw+json"],
        capture_output=True, text=True, timeout=60,
    )
    if r.returncode != 0:
        return None
    try:
        data = json.loads(r.stdout)
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


# Issue 352: filled by stage 9 when this is a first publish (the repository has no commits yet).
_DEFERRED_LISTING: dict[str, str] = {}


def _plugin_repo_has_no_commits(slug: str) -> bool:
    """True only when GitHub answers that the repository exists but is empty (HTTP 409).

    Any other failure (no network, auth, rate limit) is not proof, so it returns False and the
    caller keeps the listing check blocking: a cannot-check never relaxes a gate."""
    gh = shutil.which("gh")
    gh = _refuse_cwd_hit("gh", gh)
    if gh is None:
        return False
    r = subprocess.run([gh, "api", f"repos/{slug}/commits?per_page=1"], capture_output=True, text=True, timeout=60)
    if r.returncode == 0:
        return False
    err = (r.stderr + r.stdout).lower()
    return "git repository is empty" in err


def _verify_deferred_listing(root: Path, dry_run: bool) -> None:
    """After the release of a first publish: the marketplace listing must exist now (issue 352).

    A no-op unless stage 9 deferred the check. The release is already public here, so a
    missing listing ends the run with an error that names the exact entry to add; it is never
    silently accepted."""
    if not _DEFERRED_LISTING or dry_run:
        return
    info = _DEFERRED_LISTING
    cprint(f"\n{BOLD}Marketplace listing (deferred from stage 9)...{NC}")
    mkt_json = _fetch_remote_marketplace_json(info["owner"], info["repo"])
    if mkt_json is not None and _plugin_in_remote_marketplace(mkt_json, info["name"], info["slug"]):
        cprint(f"  {GREEN}Plugin is listed in {info['owner']}/{info['repo']} marketplace.json{NC}")
        return
    cprint(f"  {RED}ERROR: released, but '{info['name']}' is not listed in {info['owner']}/{info['repo']} marketplace.json.{NC}")
    cprint(f"  {RED}  Add this entry, then the marketplace receives the next release:{NC}")
    cprint(f"  {RED}  {info['entry']}{NC}")
    sys.exit(1)


# Aggregate bound for the per-workflow-file receiver probe below (audit row 19).
# Each `gh api` call was individually bounded at 60s with NO overall ceiling, so
# a marketplace with many workflow files could spend minutes inside what the
# pipeline presents as one quick "check".
_RECEIVER_PROBE_MAX_FILES = 25
_RECEIVER_PROBE_DEADLINE_S = 90.0


def _remote_has_receiver_workflow(owner: str, repo: str) -> bool:
    gh = shutil.which("gh")
    gh = _refuse_cwd_hit("gh", gh)
    if gh is None:
        return False
    r = subprocess.run(
        [gh, "api", f"repos/{owner}/{repo}/contents/.github/workflows"],
        capture_output=True, text=True, timeout=60,
    )
    if r.returncode != 0:
        return False
    try:
        entries = json.loads(r.stdout)
    except json.JSONDecodeError:
        return False
    if not isinstance(entries, list):
        return False
    deadline = time.monotonic() + _RECEIVER_PROBE_DEADLINE_S
    checked = 0
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        name = entry.get("name", "")
        if not isinstance(name, str) or not name.endswith((".yml", ".yaml")):
            continue
        if checked >= _RECEIVER_PROBE_MAX_FILES or time.monotonic() >= deadline:
            # Out of budget. Returning False is the conservative direction here:
            # the caller reports "no receiver workflow found", a WARNING that
            # asks the maintainer to look, rather than claiming one exists.
            break
        checked += 1
        f = subprocess.run(
            [gh, "api", f"repos/{owner}/{repo}/contents/.github/workflows/{name}",
             "-H", "Accept: application/vnd.github.raw+json"],
            capture_output=True, text=True, timeout=60,
        )
        if f.returncode == 0 and "repository_dispatch" in f.stdout:
            return True
    return False


def _plugin_in_remote_marketplace(mkt_json: dict, plugin_name: str, expected_repo: str | None) -> bool:
    """Accept github/url/git source forms; match URL slug for url|git (issue #25 Defect A)."""
    plugins = mkt_json.get("plugins")
    if not isinstance(plugins, list):
        return False
    for entry in plugins:
        if not isinstance(entry, dict):
            continue
        if entry.get("name") != plugin_name:
            continue
        source = entry.get("source")
        if not isinstance(source, dict):
            continue
        stype = source.get("source") or source.get("type")
        if stype == "github":
            if expected_repo is None or source.get("repo") == expected_repo:
                return True
        elif stype in ("url", "git"):
            url = source.get("url")
            if expected_repo is None:
                return True
            if isinstance(url, str):
                norm = url.removesuffix(".git").rstrip("/")
                if norm.endswith("/" + expected_repo) or norm.endswith(":" + expected_repo):
                    return True
    return False


def stage_marketplace_registration(root: Path) -> None:
    """Step 9: Verify the plugin is wired to its marketplace for auto-updates.

    Mirror of CPV's own publish.py Gate 6. Three modes:
      - Layout A (standalone + notify-marketplace.yml): verifies workflow,
        MARKETPLACE_PAT secret, remote marketplace.json registration,
        remote receiver workflow with repository_dispatch trigger
      - Layout B (nested under <marketplace>/plugins/<name>/): refuses to
        publish from the nested folder, requires running at marketplace root
      - 'none' (no marketplace wiring): emits a WARNING and proceeds — valid
        for first releases or experimental standalone plugins
    """
    cprint(f"\n{BOLD}[9/15] Marketplace-registration check...{NC}")
    layout, details = _detect_layout(root)

    if layout == "none":
        cprint(f"  {YELLOW}WARNING: no marketplace registration found for this plugin.{NC}")
        cprint(f"  {YELLOW}If you intend to publish to a marketplace, run the{NC}")
        cprint(f"  {YELLOW}cpv-setup-marketplace-auto-notification skill to wire up auto-updates.{NC}")
        cprint(f"  {YELLOW}Allowing release to proceed (standalone/experimental mode).{NC}")
        return

    if layout == "A":
        cprint("  Layout A detected (standalone plugin repo)")
        notify_wf = details.get("notify_workflow")
        mkt_owner = details.get("mkt_owner")
        mkt_repo = details.get("mkt_repo")
        if not notify_wf or not Path(notify_wf).is_file():
            cprint(f"  {RED}BLOCKED: .github/workflows/notify-marketplace.yml missing.{NC}")
            sys.exit(1)
        if not mkt_owner or not mkt_repo:
            cprint(f"  {RED}BLOCKED: notify-marketplace.yml has no MARKETPLACE_OWNER/MARKETPLACE_REPO.{NC}")
            sys.exit(1)
        cprint(f"  target marketplace: {mkt_owner}/{mkt_repo}")
        if shutil.which("gh") is None:
            cprint(f"  {RED}BLOCKED: gh CLI not installed — cannot verify secret/marketplace.{NC}")
            sys.exit(1)
        pat_state = _gh_secret_exists(root, "MARKETPLACE_PAT")
        if pat_state is None:
            # Why: issue #239 — a cannot-check is not a pass and not a "missing":
            # block, but do not assert a negative gh never confirmed.
            cprint(f"  {RED}BLOCKED: UNVERIFIED — could not read this repo's secrets via gh.{NC}")
            cprint(f"  {RED}  Diagnose: gh secret list --repo {_current_repo_slug(root) or 'OWNER/REPO'}{NC}")
            sys.exit(1)
        if not pat_state:
            cprint(f"  {RED}BLOCKED: MARKETPLACE_PAT secret not configured on this plugin repo.{NC}")
            # Why: issue #350 — the helper script ships with CPV itself, not with every scaffolded
            # plugin, so naming it unconditionally printed a command that exits 2 (No such file).
            # Name it only when this repo has it; otherwise print a command that works anywhere gh does.
            _slug = _current_repo_slug(root) or "OWNER/REPO"
            if (root / "scripts" / "set_marketplace_pat.py").is_file():
                cprint(f"  {RED}  Fix: uv run python scripts/set_marketplace_pat.py {_slug}{NC}")
            else:
                cprint(f"  {RED}  Fix: printf %s \"$MARKETPLACE_PAT\" | gh secret set MARKETPLACE_PAT --repo {_slug}{NC}")
            sys.exit(1)
        cprint(f"  {GREEN}MARKETPLACE_PAT secret configured{NC}")
        mkt_json = _fetch_remote_marketplace_json(mkt_owner, mkt_repo)
        if mkt_json is None:
            cprint(f"  {RED}BLOCKED: cannot fetch marketplace.json from {mkt_owner}/{mkt_repo}.{NC}")
            sys.exit(1)
        plugin_name = _read_plugin_name(root)
        slug = _current_repo_slug(root)
        if not _plugin_in_remote_marketplace(mkt_json, plugin_name, slug):
            # Why: issue 352 -- a first publish cannot satisfy this check before the push: a listing
            # that points at a repository with no commits is itself broken, and the push is what
            # creates the commits. Only a repository that has none yet defers the check; the entry
            # is verified again after the release (_verify_deferred_listing), which ends the
            # run with an error if it is still missing. Any other cause stays BLOCKED.
            entry = f"{{\"name\": \"{plugin_name}\", \"source\": {{\"source\": \"github\", \"repo\": \"{slug}\"}}}}"
            if slug and _plugin_repo_has_no_commits(slug):
                _DEFERRED_LISTING.update(owner=mkt_owner, repo=mkt_repo, name=plugin_name, slug=slug, entry=entry)
                cprint(f"  {YELLOW}First publish: {slug} has no commits yet, so the listing cannot precede the push.{NC}")
                cprint(f"  {YELLOW}  After the release, add this entry to {mkt_owner}/{mkt_repo} marketplace.json:{NC}")
                cprint(f"  {YELLOW}  {entry}{NC}")
                cprint(f"  {YELLOW}  The run checks the listing again after the release and fails if it is missing.{NC}")
            else:
                cprint(f"  {RED}BLOCKED: plugin '{plugin_name}' not registered in {mkt_owner}/{mkt_repo} marketplace.json.{NC}")
                cprint(f"  {RED}  Add an entry: {entry}{NC}")
                sys.exit(1)
        else:
            cprint(f"  {GREEN}Plugin registered in remote marketplace.json{NC}")
        if not _remote_has_receiver_workflow(mkt_owner, mkt_repo):
            cprint(f"  {RED}BLOCKED: remote marketplace {mkt_owner}/{mkt_repo} has no workflow with repository_dispatch trigger.{NC}")
            cprint(f"  {RED}  See cpv-setup-marketplace-auto-notification skill.{NC}")
            sys.exit(1)
        cprint(f"  {GREEN}Remote marketplace has receiver workflow{NC}")
        cprint(f"  {GREEN}Layout A marketplace registration verified.{NC}")
        return

    if layout == "B":
        cprint("  Layout B detected (nested plugin under marketplace repo)")
        marketplace_root_raw = details.get("marketplace_root")
        marketplace_root: Path | None = marketplace_root_raw if isinstance(marketplace_root_raw, Path) else None
        plugin_name_raw = details.get("plugin_name")
        # Note: no type annotation here — mypy's no-redef rule complains even
        # though the Layout A branch above returns before reaching this
        # point. Plain assignment avoids the false positive in the generated
        # template output (which downstream CI runs with mypy --strict).
        plugin_name = plugin_name_raw if isinstance(plugin_name_raw, str) else root.name
        if marketplace_root is None:
            cprint(f"  {RED}BLOCKED: Layout B detected but marketplace_root unresolved.{NC}")
            sys.exit(1)
        if root.resolve() != marketplace_root.resolve():
            cprint(f"  {RED}BLOCKED: This is a Layout B nested plugin.{NC}")
            cprint(f"  {RED}  publish.py must run at the MARKETPLACE root, not the nested folder.{NC}")
            cprint(f"  {RED}  Bumping a nested plugin alone breaks the atomic marketplace tag.{NC}")
            cprint(f"  {RED}  Fix: cd {marketplace_root} && uv run python scripts/publish.py --patch{NC}")
            sys.exit(1)
        mp_path = marketplace_root / ".claude-plugin" / "marketplace.json"
        try:
            mp_data = json.loads(mp_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as e:
            cprint(f"  {RED}BLOCKED: cannot read {mp_path}: {e}{NC}")
            sys.exit(1)
        entries = mp_data.get("plugins") if isinstance(mp_data, dict) else None
        if not isinstance(entries, list):
            cprint(f"  {RED}BLOCKED: marketplace.json has no 'plugins' array.{NC}")
            sys.exit(1)
        if not any(isinstance(e, dict) and e.get("name") == plugin_name for e in entries):
            cprint(f"  {RED}BLOCKED: plugin '{plugin_name}' not registered in {mp_path}.{NC}")
            cprint(f"  {RED}  Add: {{\"name\": \"{plugin_name}\", \"source\": \"./plugins/{plugin_name}\"}}{NC}")
            sys.exit(1)
        cprint(f"  {GREEN}Plugin '{plugin_name}' registered in parent marketplace.json{NC}")
        cprint(f"  {GREEN}Layout B marketplace registration verified.{NC}")


def stage_consistency(root: Path) -> None:
    """Step 10: Check version consistency."""
    cprint(f"\n{BOLD}[10/15] Checking version consistency...{NC}")
    ok, msg = check_version_consistency(root)
    cprint(f"  {msg}")
    if not ok:
        cprint(f"  {RED}Fix version mismatch before publishing.{NC}")
        sys.exit(1)
    cprint(f"  {GREEN}Consistent.{NC}")

# Waits between the (len + 1) fetch attempts in `_refresh_remote_tracking_refs`.
# A module constant so tests can zero it without waiting 7 s per failing case.
_FETCH_RETRY_BACKOFF_SEC: tuple[float, ...] = (2.0, 5.0)
_FETCH_PROBE_TIMEOUT_SEC = 60
# (repo root, remote) pairs fetched successfully in this process. Only SUCCESS is
# memoised: a failed fetch exits the pipeline right away, so there is no stale
# failure to remember (remote fetch failure, fail-closed).
_remote_fetched: set[tuple[str, str]] = set()


def _remote_configured(root: Path, remote: str) -> bool:
    """True unless git PROVES the publish remote `remote` is not configured (a first release has none).

    `remote` is the name `_publish_remote` resolved, not an assumed `origin`.
    "Not configured" is the one case that licenses bumping from the local
    plugin.json, so it must be proven, not assumed: only `git remote get-url`
    exit 2 (`No such remote`) or a directory that is not a git repository
    counts. Any other failure (git cannot run, a corrupt config, exit 128 under
    load) is an UNKNOWN state and fails toward "configured": treating it as
    "no remote" would re-open the 2026-11-28 double-bump.
    """
    try:
        r = subprocess.run(
            [_exe("git"), "remote", "get-url", remote],
            # LC_ALL=C: the "not a git repository" match below is the English text.
            env={**os.environ, "LC_ALL": "C"},
            capture_output=True, text=True, cwd=str(root),
            check=False, timeout=15,
        )
    except (OSError, subprocess.SubprocessError):
        return True
    if r.returncode == 2:
        return False
    if r.returncode == 128 and "not a git repository" in (r.stderr or ""):
        return False
    return True


def _refresh_remote_tracking_refs(root: Path, remote: str) -> bool:
    """Fetch the publish remote (once per process) so its tracking refs are not stale.

    Nothing in this pipeline used to fetch, so `<remote>/master` was whatever
    the last manual `git pull` left behind, and the bump baseline, the
    double-bump guard and the interrupted-publish recovery all reason from it.
    Tries `len(_FETCH_RETRY_BACKOFF_SEC) + 1` times, sleeping the listed seconds
    between attempts, because one transient fetch failure must not decide a
    release. (The 2026-11-28 failure in CPV was not host load: `--tags` exited 1
    on stale local tags, hence `--no-tags` below.) Returns False when every attempt
    failed; the caller must then REFUSE, because "we could not look" must never
    render as "we looked and it is in sync".
    """
    key = (str(root), remote)
    if key in _remote_fetched:
        return True
    for attempt in range(len(_FETCH_RETRY_BACKOFF_SEC) + 1):
        if attempt > 0:
            time.sleep(_FETCH_RETRY_BACKOFF_SEC[attempt - 1])
        try:
            r = subprocess.run(
                # --no-tags: `--tags` exits 1 ("would clobber existing tag") when any local tag
                # differs from the remote one, which would read as "remote unreachable".
                [_exe("git"), "fetch", "--no-tags", remote],
                capture_output=True, text=True, cwd=str(root),
                check=False, timeout=_FETCH_PROBE_TIMEOUT_SEC,
            )
        except (OSError, subprocess.SubprocessError):
            continue
        if r.returncode == 0:
            _remote_fetched.add(key)
            return True
    return False


def _remote_branch_ref_exists(root: Path, remote: str) -> bool:
    """True unless git PROVES none of <remote>/master, /main, /HEAD exists.

    `git rev-parse --verify --quiet` exits 1 for a missing ref; any other
    outcome (exit 0, a timeout, git failing otherwise) counts as "exists", so an
    unreadable state fails closed. Called only after a successful fetch.
    """
    for ref in (f"{remote}/master", f"{remote}/main", f"{remote}/HEAD"):
        try:
            r = subprocess.run(
                [_exe("git"), "rev-parse", "--verify", "--quiet", ref],
                capture_output=True, text=True, cwd=str(root),
                check=False, timeout=15,
            )
        except (OSError, subprocess.SubprocessError):
            return True
        if r.returncode != 1:
            return True
    return False


def _read_remote_version(plugin_root: Path) -> str | None:
    """Read .claude-plugin/plugin.json's `version` from <publish remote>/master (or main).

    Idempotency baseline: the publish pipeline reads the REMOTE version, not
    the local one, so an interrupted publish that already bumped + committed
    locally cannot double-bump on re-run.

    Fetches the publish remote FIRST. Returns None ONLY when the caller may
    bump from the local version: no publish remote is configured (first
    release) or the remote has no branch yet (empty remote, first push). When
    the remote is configured but cannot be fetched, or its branch exists but its
    plugin.json cannot be read, this EXITS 1 and nothing is written.

    WHY fail closed: on 2026-11-28 a failed fetch (`--tags` on stale local tags) fell back
    to the local plugin.json (already 5.31.0, origin at 5.30.0), so CPV's own
    publish double-bumped to 5.32.0 and pushed with the remote state unknown
    (bump-baseline fallback). A fallback to the local baseline is only correct when
    there is provably no remote state to be in sync with. Both readers of the
    baseline (main and stage_bump) go through this, and detect_bump_type takes
    main's result as a parameter, so every pipeline profile gets the same
    behavior (remote fetch failure, fail-closed).
    """
    remote = _publish_remote(plugin_root)
    if not _remote_configured(plugin_root, remote):
        return None
    if not _refresh_remote_tracking_refs(plugin_root, remote):
        cprint(f"  {RED}Cannot fetch publish remote '{remote}' after retrying: the remote version "
               f"is UNKNOWN, so no bump was made and nothing was written. "
               f"Re-run publish.py when the network to '{remote}' is back.{NC}")
        sys.exit(1)
    for ref in (f"{remote}/master", f"{remote}/main", f"{remote}/HEAD"):
        try:
            r = subprocess.run(
                [_exe("git"), "show", f"{ref}:.claude-plugin/plugin.json"],
                capture_output=True, text=True, cwd=str(plugin_root),
                check=False, timeout=15,
            )
        except (OSError, subprocess.SubprocessError):
            continue
        if r.returncode != 0:
            continue
        try:
            v = json.loads(r.stdout).get("version")
        except json.JSONDecodeError:
            continue
        if isinstance(v, str):
            return v
    # WHY a second fail-closed check: the fetch can succeed while `git show` fails
    # or times out (15 s) on every ref under host load. Returning None here would
    # make the caller bump from the local version, exactly like a remote that
    # cannot be fetched. Fall back only when NO remote branch ref exists at all.
    if _remote_branch_ref_exists(plugin_root, remote):
        cprint(f"  {RED}The branch on publish remote '{remote}' exists but its "
               f".claude-plugin/plugin.json could not be read: the remote version is UNKNOWN, "
               f"so no bump was made and nothing was written. Re-run publish.py once the "
               f"remote is readable; if that branch has no plugin.json at all, fix the branch "
               f"by hand (re-running will not help).{NC}")
        sys.exit(1)
    return None


def _interrupted_first_publish(root: Path, local: str) -> str | None:
    """Pre-bump version when HEAD is the unpushed bump commit of an interrupted first publish, else None.

    WHY (first-publish resume, fail-closed): with no remote branch (empty remote, or no remote
    configured) there is no remote baseline, so a first publish whose bump commit
    landed locally but whose push failed would, on re-run, bump again from the
    already-bumped local version and lose one version. The bump commit at HEAD
    (subject exactly "chore: bump version to <local>") marks that state, and its
    parent holds the version the release started from. If that version cannot be
    read, guessing would repeat the double bump, so this exits 1 instead.
    """
    if _head_commit_message(root) != f"chore: bump version to {local}":
        return None
    parent_version: object = None
    try:
        r = subprocess.run(
            [_exe("git"), "show", "HEAD~1:.claude-plugin/plugin.json"],
            capture_output=True, text=True, cwd=str(root),
            check=False, timeout=15,
        )
        if r.returncode == 0:
            data = json.loads(r.stdout)
            parent_version = data.get("version") if isinstance(data, dict) else None
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError):
        parent_version = None
    if not isinstance(parent_version, str):
        cprint(f"  {RED}HEAD is the bump commit 'chore: bump version to {local}' of an interrupted "
               f"first publish, but the pre-bump version cannot be read from "
               f"HEAD~1:.claude-plugin/plugin.json. Nothing was written. Fix the "
               f"history by hand, then re-run publish.py.{NC}")
        sys.exit(1)
    return parent_version


def _resolve_release_version(
    root: Path, local: str, remote: str | None, forced_bump: str | None
) -> tuple[str, str]:
    """Return (current, new_ver) for the release: the bump baseline and the version it targets.

    `remote` is the publish remote's version (None: no remote or an empty one).
    WHY a separate function (first-publish resume, fail-closed): main() and the tests share the one
    baseline decision, including the resume of an interrupted first publish,
    which must target the already-bumped local version without bumping again.
    """
    if remote is None:
        resume_from = _interrupted_first_publish(root, local)
        if resume_from is not None:
            # A forced bump type would contradict the bump already committed.
            if forced_bump is not None:
                cprint(f"{RED}A forced bump (--{forced_bump}) on an interrupted first publish is "
                       f"ambiguous: the bump commit to {local} already exists. Re-run "
                       f"without a bump flag.{NC}")
                sys.exit(1)
            # The tag on a remote with no branch means an earlier push half-landed:
            # resuming would try to create it again, so refuse and let a human look.
            remote_name = _publish_remote(root)
            if _remote_configured(root, remote_name):
                # WHY (first-publish resume, fail-closed): "remote did not answer" must not read as "tag absent".
                # _remote_tag_exists maps None to False, so an unreachable remote would let
                # the resume proceed with the remote state unknown; refuse on None instead.
                tag_state = _remote_tag_state(root, f"v{local}")
                if tag_state is True:
                    cprint(f"{RED}Tag v{local} is already on '{remote_name}' but the remote has no "
                           f"branch: inconsistent state, nothing was written. Fix the remote by "
                           f"hand, then re-run publish.py.{NC}")
                    sys.exit(1)
                if tag_state is None:
                    cprint(f"{RED}Could not ask '{remote_name}' whether tag v{local} exists, so "
                           f"the resume is refused and nothing was written. Re-run publish.py "
                           f"when the remote answers.{NC}")
                    sys.exit(1)
            cprint(f"{YELLOW}resuming interrupted first publish at {local} "
                   f"(bump commit at HEAD, remote has no branch){NC}")
            return resume_from, local
    baseline = remote or local

    if forced_bump is None:
        bump_type = detect_bump_type(root, baseline)
        cprint(f"{BLUE}Bump type: {bump_type} (auto-detected from git-cliff){NC}")
    else:
        bump_type = forced_bump
        cprint(f"{BLUE}Bump type: {bump_type} (forced via --{bump_type}){NC}")

    new_ver = bump_semver(baseline, bump_type)
    if not new_ver:
        cprint(f"{RED}Cannot parse baseline version: {baseline}{NC}")
        sys.exit(1)

    if remote and local != remote:
        cprint(f"{YELLOW}Local plugin.json is at {local} but {_publish_remote(root)} is at {remote} — "
               f"using remote as bump baseline (interrupted-publish recovery).{NC}")
    return baseline, new_ver


def _infer_bump_type(old: str, new: str) -> str | None:
    """Classify a semver delta as 'major', 'minor', 'patch', or None."""
    o = parse_semver(old)
    n = parse_semver(new)
    if o is None or n is None or n <= o:
        return None
    if n[0] != o[0]:
        return "major"
    if n[1] != o[1]:
        return "minor"
    return "patch"


def _git_porcelain_clean(root: Path) -> bool:
    """True iff `git status --porcelain` is empty (working tree clean)."""
    try:
        r = subprocess.run(
            [_exe("git"), "status", "--porcelain"],
            capture_output=True, text=True, cwd=str(root),
            check=False, timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return r.returncode == 0 and not r.stdout.strip()


def _head_commit_message(root: Path) -> str:
    """Return the subject line of HEAD, or '' on failure."""
    try:
        r = subprocess.run(
            [_exe("git"), "log", "-1", "--pretty=%s"],
            capture_output=True, text=True, cwd=str(root),
            check=False, timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return r.stdout.strip() if r.returncode == 0 else ""


def _unpushed_subjects(root: Path) -> list[str]:
    """Subjects of commits reachable from HEAD but from no remote-tracking ref.

    Used only to NAME earlier unpushed bump commits (issue #301 defect 3).
    Returns [] on any git failure: the note is informational and must never
    block a release.
    """
    try:
        r = subprocess.run(
            [_exe("git"), "log", "--pretty=%s", "HEAD", "--not", "--remotes"],
            capture_output=True, text=True, cwd=str(root),
            check=False, timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return []
    return r.stdout.splitlines() if r.returncode == 0 else []


def _release_snapshot_problem(root: Path, sha: str, tags: list[str]) -> str:
    """Return why the tree about to be pushed is not the release commit, or ''.

    Issue #283: validation, the release commit and the push were three separate
    looks at a live checkout. This binds the last two to one commit id: HEAD must
    still be `sha`, every release tag must resolve to `sha`, and no tracked file
    may differ from it. The text names the first failing boundary and the paths
    or refs only, never file contents. An unreadable ref or status counts as a
    failure: an unanswered git must never read as "unchanged".
    """
    def _git_out(args: list[str]) -> tuple[int, str]:
        try:
            r = subprocess.run([_exe("git"), *args], capture_output=True, text=True,
                               cwd=str(root), check=False, timeout=30)
        except (OSError, subprocess.SubprocessError):
            return 1, ""
        # rstrip("\n") only: a full strip() would eat the leading space of a porcelain " M path" line.
        return r.returncode, r.stdout.rstrip("\n")

    rc, head = _git_out(["rev-parse", "--verify", "HEAD^{commit}"])
    if rc != 0 or head != sha:
        return f"HEAD moved: release commit {sha[:8]}, HEAD is {head[:8] or 'unreadable'}"
    for _t in tags:
        rc, tag_commit = _git_out(["rev-parse", "--verify", f"refs/tags/{_t}^{{commit}}"])
        if rc != 0 or tag_commit != sha:
            return f"tag {_t} does not resolve to the release commit {sha[:8]}"
    rc, dirty = _git_out(["status", "--porcelain", "--untracked-files=no"])
    if rc != 0:
        return "git status unreadable"
    if dirty:
        names = [ln[3:] for ln in dirty.splitlines()][:20]
        return "tracked files differ from the release commit: " + ", ".join(names)
    return ""


def _pinned_push_refs(root: Path, sha: str, tags: list[str]) -> list[str] | None:
    """Push arguments that publish the release by object id (issue #283), or None when one cannot be built.

    `HEAD` and a tag name can move between the last check and the push; an object id cannot.
    The branch argument is `<sha>:refs/heads/<current branch>`; each tag is `<tag object>:refs/tags/<tag>`.
    A detached HEAD or an unreadable ref returns None: the caller refuses instead of guessing.
    """
    branch = _current_branch(root)
    if not branch:
        return None
    refs = [f"{sha}:refs/heads/{branch}"]
    for _t in tags:
        obj = _git_value(root, ["rev-parse", "--verify", f"refs/tags/{_t}"])
        if not obj:
            return None
        refs.append(f"{obj}:refs/tags/{_t}")
    return refs


# Issue 363 - a release reaches the default branch only after GitHub's required checks passed on the
# exact commit. Owner orders 2026-12-17: nothing invalid or unsafe reaches GitHub by any route, and no
# bypass. When the default branch's active rulesets require status checks, the release commit (pushed
# only after every local gate and the committed-candidate validation) goes FIRST to a staging branch
# that the rulesets do not cover; the default branch and the tags move only when every required
# context is green on that SHA.
_STAGE_BRANCH_PREFIX = "cpv-release-stage/"
_STAGE_POLL_SEC = 20.0
_STAGE_TIMEOUT_SEC = 3600.0
_FAILED_CONCLUSIONS = ("failure", "cancelled", "timed_out", "action_required", "startup_failure", "stale")
_UNSET: object = object()


def _stage_branch_name(version: str) -> str:
    """The staging branch for one release version."""
    return f"{_STAGE_BRANCH_PREFIX}{version}"


def _gh_json(args: list[str]) -> "object | None":
    """JSON printed by `gh <args>`, or None on any failure (gh missing, non-zero exit, bad JSON, timeout)."""
    try:
        res = subprocess.run([_exe("gh"), *args], capture_output=True, text=True, check=False, timeout=120)
    except (OSError, subprocess.SubprocessError):
        return None
    if res.returncode != 0:
        return None
    try:
        # Why: json.loads returns Any, and the generated pyproject sets warn_return_any, so returning
        # it directly fails the plugin mypy gate (no-any-return) at publish time.
        parsed: object = json.loads(res.stdout)
        return parsed
    except ValueError:
        return None


def _contexts_from_rulesets(rulesets: list, default_names: tuple[str, ...]) -> list[str]:
    """Required status-check contexts of the ACTIVE branch rulesets that cover the default branch.

    A ruleset counts only when it is active (not `evaluate` or `disabled`), targets branches, includes
    `~DEFAULT_BRANCH`, `~ALL` or the default branch by name, and does not exclude it. Name patterns with
    wildcards are not expanded: a protection missed here is still enforced by GitHub itself.
    """
    names = {f"refs/heads/{n}" for n in default_names}

    def hits(patterns: list[str]) -> bool:
        return any(p in ("~DEFAULT_BRANCH", "~ALL") or p in names for p in patterns)

    found: set[str] = set()
    for rs in rulesets:
        if not isinstance(rs, dict) or rs.get("enforcement") != "active" or rs.get("target") != "branch":
            continue
        ref = (rs.get("conditions") or {}).get("ref_name") or {}
        if not hits([str(x) for x in ref.get("include") or []]) or hits([str(x) for x in ref.get("exclude") or []]):
            continue
        for rule in rs.get("rules") or []:
            if isinstance(rule, dict) and rule.get("type") == "required_status_checks":
                for chk in (rule.get("parameters") or {}).get("required_status_checks") or []:
                    if isinstance(chk, dict) and chk.get("context"):
                        found.add(str(chk["context"]))
    return sorted(found)


def _read_required_contexts(root: Path, remote: str, owner: str, repo: str) -> "list[str] | None":
    """Required contexts for the default branch, [] when none, None when the rulesets cannot be read."""
    listing = _gh_json(["api", f"repos/{owner}/{repo}/rulesets"])
    if not isinstance(listing, list):
        return None
    details: list = []
    for item in listing:
        rid = item.get("id") if isinstance(item, dict) else None
        if rid is None:
            return None
        detail = _gh_json(["api", f"repos/{owner}/{repo}/rulesets/{rid}"])
        if not isinstance(detail, dict):
            return None
        details.append(detail)
    return _contexts_from_rulesets(details, _default_branch_names(root, remote))


def _checks_verdict(contexts: list[str], check_runs: list, statuses: list) -> tuple[str, str]:
    """`(verdict, detail)` for the required `contexts` on one commit: pass, fail or pending.

    Stricter than GitHub on purpose: a required context that was SKIPPED is a fail with a message, not a
    pass, because a skipped job proves nothing about this commit. The newest run of a context decides.
    """
    newest: dict[str, dict] = {}
    for entry in check_runs:
        name = entry.get("name") if isinstance(entry, dict) else None
        if name in contexts and (name not in newest or int(entry.get("id") or 0) > int(newest[name].get("id") or 0)):
            newest[name] = entry
    legacy: dict[str, dict] = {}
    for st in statuses:
        ctx = st.get("context") if isinstance(st, dict) else None
        if ctx in contexts and ctx not in legacy:
            legacy[ctx] = st
    waiting: list[str] = []
    for ctx in contexts:
        latest = newest.get(ctx)
        if latest is not None:
            if latest.get("status") != "completed":
                waiting.append(f"{ctx} (running)")
                continue
            outcome = latest.get("conclusion")
            if outcome == "success":
                continue
            if outcome == "skipped":
                return "fail", (f"required check {ctx} was skipped on the staging commit; the workflow must "
                                f"run it on the staging branch push")
            return "fail", f"required check {ctx} ended {outcome or 'without a conclusion'}"
        st = legacy.get(ctx)
        if st is not None:
            if st.get("state") == "success":
                continue
            if st.get("state") in ("failure", "error"):
                return "fail", f"required status {ctx} is {st.get('state')}"
        waiting.append(f"{ctx} (not reported yet)")
    if waiting:
        return "pending", ", ".join(waiting)
    return "pass", "all required checks are green"


def _fetch_check_state(owner: str, repo: str, sha: str) -> tuple[list, list]:
    """`(check_runs, statuses)` GitHub holds for `sha`; empty lists when it cannot be read (= pending)."""
    runs = _gh_json(["api", f"repos/{owner}/{repo}/commits/{sha}/check-runs?per_page=100"])
    stat = _gh_json(["api", f"repos/{owner}/{repo}/commits/{sha}/status?per_page=100"])
    run_list = runs.get("check_runs", []) if isinstance(runs, dict) else []
    stat_list = stat.get("statuses", []) if isinstance(stat, dict) else []
    return run_list, stat_list


def _push_reports_bypass(text: str) -> bool:
    """True iff git's push output says GitHub accepted the push by bypassing a rule.

    This only DETECTS a bypass after GitHub accepted it; the real guard is the staging step above.
    """
    return "Bypassed rule violations" in text


def _remote_heads_empty(root: Path, remote: str) -> bool:
    """True iff `remote` has no branch at all (a first publish into an empty repository)."""
    try:
        res = subprocess.run([_exe("git"), "ls-remote", "--heads", remote], cwd=str(root),
                             capture_output=True, text=True, check=False, timeout=_GIT_TIMEOUT_S)
    except (OSError, subprocess.SubprocessError):
        return False
    return res.returncode == 0 and not res.stdout.strip()


def _stage_release_and_wait_for_checks(
    root: Path, remote: str, owner: str, repo: str, sha: str, version: str, *,
    contexts: "list[str] | None | object" = _UNSET,
    push: "Callable[[str], None] | None" = None,
    fetch: "Callable[[], tuple[list, list]] | None" = None,
    sleep: "Callable[[float], None]" = time.sleep,
    now: "Callable[[], float]" = time.monotonic,
    timeout_sec: float = _STAGE_TIMEOUT_SEC,
) -> bool:
    """Push `sha` to the staging branch and wait until every required context is green on it.

    Returns False without pushing when no check is required (or the rulesets cannot be read: GitHub
    then decides at the real push). Returns True when the staged commit is green. A failed, skipped,
    missing or timed-out check exits 1: the default branch and the tags are never touched.
    """
    if contexts is _UNSET:
        contexts = _read_required_contexts(root, remote, owner, repo)
    if contexts is None:
        cprint(f"  {YELLOW}Cannot read the branch rulesets: pushing as before, GitHub decides.{NC}")
        return False
    if not isinstance(contexts, list) or not contexts:
        return False
    push_ref = f"+{sha}:refs/heads/{_stage_branch_name(version)}"
    cprint(f"\n{BLUE}Required checks on the default branch: {', '.join(contexts)}.{NC}")
    cprint(f"  {BLUE}Staging the release commit first (after every local gate): {push_ref}{NC}")

    def _default_push(spec: str) -> None:
        res = git_with_retry(
            _resolve_argv0(["git", "push", remote, spec]), cwd=str(root),
            timeout=_PUSH_TIMEOUT_SEC, max_attempts=_PUSH_MAX_ATTEMPTS,
            env={**os.environ, _PUBLISH_REMOTE_ENV: remote},
        )
        if getattr(res, "stdout", None):
            print(res.stdout, end="", flush=True)
        if getattr(res, "stderr", None):
            print(res.stderr, file=sys.stderr, end="")

    do_push = push if push is not None else _default_push
    do_fetch = fetch if fetch is not None else (lambda: _fetch_check_state(owner, repo, sha))
    do_push(push_ref)
    started = now()
    while True:
        runs, stats = do_fetch()
        verdict, detail = _checks_verdict(contexts, runs, stats)
        if verdict == "pass":
            cprint(f"  {GREEN}Required checks are green on {sha[:8]}.{NC}")
            return True
        if verdict == "fail":
            cprint(f"  {RED}Refusing to move the default branch or the tags: {detail}.{NC}")
            sys.exit(1)
        if now() - started >= timeout_sec:
            cprint(f"  {RED}Refusing to move the default branch or the tags: timed out waiting for {detail}.{NC}")
            sys.exit(1)
        cprint(f"  {YELLOW}Waiting for: {detail}{NC}")
        sleep(_STAGE_POLL_SEC)


def _finish_staged_release(root: Path, remote: str, owner: str, repo: str, branch: str,
                           version: str, was_empty: bool) -> None:
    """After the default branch and tags moved: reset the default branch of a first publish, drop the staging branch.

    An empty repository makes the FIRST pushed branch its default, so the staging branch becomes the
    default; it is set back to the release branch here, and a failure of that step exits 1.
    """
    if was_empty:
        cprint(f"  {BLUE}First publish: setting the default branch back to {branch}.{NC}")
        res = subprocess.run([_exe("gh"), "api", "-X", "PATCH", f"repos/{owner}/{repo}",
                              "-f", f"default_branch={branch}"],
                             capture_output=True, text=True, check=False, timeout=120)
        if res.returncode != 0:
            cprint(f"  {RED}Could not set the default branch to {branch}: {res.stderr.strip()}{NC}")
            cprint(f"  {RED}Fix by hand: gh api -X PATCH repos/{owner}/{repo} -f default_branch={branch}{NC}")
            sys.exit(1)
    gone = subprocess.run([_exe("git"), "push", remote, "--delete", _stage_branch_name(version)],
                          cwd=str(root), capture_output=True, text=True, check=False, timeout=_GIT_TIMEOUT_S)
    if gone.returncode != 0:
        cprint(f"  {YELLOW}Could not delete the staging branch {_stage_branch_name(version)} (harmless).{NC}")


def _run_candidate_validator(cwd: Path) -> "int | None":
    """Run the same strict remote validator as gate G3 in `cwd`; its exit code, or None on a timeout."""
    try:
        return subprocess.run(
            [_exe("uvx"), "--from",
             "git+https://github.com/Emasoft/claude-plugins-validation@v5.39.8",
             "--with", "pyyaml",
             "cpv-remote-validate", "plugin", ".", "--strict"],
            cwd=str(cwd), timeout=_CPV_TIMEOUT_SEC).returncode
    except subprocess.TimeoutExpired:
        return None


def _validate_committed_candidate(root: Path, sha: str) -> int:
    """Validate the exact COMMITTED release candidate before the push (issue #283). 0 = clean, 1 = BLOCK.

    Stage 5 validates the tree BEFORE the bump and the release commit, and gate G3 runs only inside the
    pre-push hook, which is absent when the hook was never installed or `core.hooksPath` was reset. So the
    commit that is about to be pushed is checked here, in a detached checkout of `sha` with the repository
    folder's own name, so edited or untracked working-tree files cannot change the verdict. A non-clean
    verdict, a validator that fails to run (exit 5 or more is not a verdict), a timeout, a missing uvx or a
    checkout that cannot be made all BLOCK: an unanswered question is never "clean".
    """
    cprint(f"\n{BLUE}Validating the committed release candidate {sha[:8]} (issue #283)...{NC}")
    if not shutil.which("uvx"):
        cprint(f"  {RED}BLOCKED: uvx not found on PATH, so the release commit cannot be validated.{NC}")
        return 1
    scratch = Path(tempfile.mkdtemp(prefix="publish-candidate-"))
    checkout = scratch / (root.name or "candidate")
    try:
        added = subprocess.run(
            [_exe("git"), "worktree", "add", "--detach", str(checkout), sha],
            cwd=str(root), capture_output=True, text=True, check=False, timeout=_GIT_TIMEOUT_S)
        if added.returncode != 0:
            cprint(f"  {RED}BLOCKED: cannot check out the release commit {sha[:8]} to validate it.{NC}")
            return 1
        try:
            verdict = _run_candidate_validator(checkout)
        finally:
            subprocess.run([_exe("git"), "worktree", "remove", "--force", str(checkout)],
                           cwd=str(root), capture_output=True, text=True, check=False,
                           timeout=_GIT_TIMEOUT_S)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
        # A failed `worktree remove` would leave a dangling linked-checkout entry in the git metadata; prune it.
        subprocess.run([_exe("git"), "worktree", "prune"], cwd=str(root), capture_output=True,
                       text=True, check=False, timeout=_GIT_TIMEOUT_S)
    if verdict is None:
        cprint(f"  {RED}BLOCKED: the validator timed out after {_CPV_TIMEOUT_SEC:g}s on the release "
               f"commit; the verdict is UNKNOWN (not clean).{NC}")
        return 1
    if verdict == 0:
        cprint(f"  {GREEN}Release commit validated (0 blocking issues).{NC}")
        return 0
    if verdict < 5:
        labels = {1: "CRITICAL", 2: "MAJOR", 3: "MINOR", 4: "NIT"}
        cprint(f"  {RED}BLOCKED: {labels[verdict]} issues found in the release commit.{NC}")
        return 1
    cprint(f"  {RED}BLOCKED: the validator FAILED TO RUN on the release commit (exit {verdict}); "
           f"that is outside CPV's 0-4 verdict range, so nothing was validated.{NC}")
    return 1


def _local_tag_exists(root: Path, tag: str) -> bool:
    """True iff `tag` already exists in the local git repo."""
    try:
        r = subprocess.run(
            [_exe("git"), "rev-parse", "--verify", f"refs/tags/{tag}"],
            capture_output=True, text=True, cwd=str(root),
            check=False, timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return r.returncode == 0


def _remote_tag_state(root: Path, tag: str) -> bool | None:
    """Three-valued remote-tag probe (amvcp TRDD-YY5ISKCJ shape).

    True = ls-remote succeeded and the tag exists; False = succeeded and it
    does not (a real answer — first-publish relies on it); None = the remote
    could NOT be read. None is deliberately DISTINCT from False: any consumer
    about to act destructively (undo a commit, move a tag) must REFUSE on
    None rather than treat an unanswered question as "no tag".
    """
    try:
        r = subprocess.run(
            [_exe("git"), "ls-remote", "--tags", _publish_remote(root), f"refs/tags/{tag}"],
            capture_output=True, text=True, cwd=str(root),
            check=False, timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0:
        return None
    return bool(r.stdout.strip())


def _remote_tag_exists(root: Path, tag: str) -> bool:
    """True only on a POSITIVE remote answer, per `git ls-remote`.

    Asks the REMOTE rather than trusting that the push stage ran: a push that
    executed and silently failed its ref-update is otherwise indistinguishable
    from one that worked, and the plugin then reports a green publish while
    being undependable (ai-maestro#62 R3).

    Any failure to answer (network down, timeout, git error) maps to False
    here, so the post-push verify reports UNVERIFIED — never a false green.
    A caller that would act DESTRUCTIVELY on "absent" must use
    `_remote_tag_state` and refuse on None instead.
    """
    return _remote_tag_state(root, tag) is True


def _plugin_name(root: Path) -> str | None:
    """Read the plugin name from .claude-plugin/plugin.json."""
    pj = root / ".claude-plugin" / "plugin.json"
    if not pj.is_file():
        return None
    try:
        data = json.loads(pj.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None
    name = data.get("name")
    return str(name) if name else None


def _dependency_tag_name(root: Path, new_ver: str) -> str | None:
    """The `{plugin-name}--v{version}` tag Claude Code resolves dependencies against.

    Derived from the manifest, never hardcoded, so renaming the plugin cannot silently
    desync the tag from the plugin it names. Returns None when the name is unreadable,
    in which case the caller warns and skips rather than inventing a name.

    This is the exact name `claude plugin tag` produces.
    """
    name = _plugin_name(root)
    if not name:
        return None
    # A leading "-" would be parsed by git as an option, and the tag reaches `git tag`,
    # `git rev-parse` and `git push` as a positional argument. Skipping the tag instead
    # would ship a release dependents cannot resolve, so a bad name stops the publish.
    # Same rule as CPV's own plugin-name check (cpv_validation_common.NAME_PATTERN), written as
    # a hyphen split plus a flat per-part match: lowercase letters and digits in non-empty parts
    # joined by single hyphens. The one-regex form with a repeated group trips the strict
    # self-scan's ReDoS rule on the freshly generated plugin (nested quantifiers).
    if not all(re.fullmatch(r"[a-z0-9]+", part) for part in name.split("-")):
        cprint(f"  {RED}Plugin name {name!r} in plugin.json is not lowercase kebab-case "
               f"(lowercase letters and digits, parts joined by single hyphens); "
               f"refusing to build the dependency tag.{NC}")
        sys.exit(1)
    return f"{name}--v{new_ver}"


def _ensure_tag_at_head(root: Path, tag_name: str, message: str) -> bool:
    """Guarantee `tag_name` exists AND points at HEAD, or refuse (audit row 7).

    The old behaviour was "if it exists locally, skip". After a publish that died
    between tagging and the push (a blocking gate, a lost connection), the retry
    then pushed the PREVIOUS attempt's tag — so every commit made between the
    attempts, typically the very fix that made the retry pass, landed on the
    branch but OUTSIDE the released tag, and the release archive differed from
    the tree the gates had just validated.

    FAIL-CLOSED. The tag is moved ONLY on the remote's POSITIVE answer that it is
    unpushed. A tag already on the publish remote is immutable here, and an unreachable
    remote is not consent — an unanswered `ls-remote` must never be read as "the
    tag is not published".

    Returns True when the tag is correct (created, moved, or already at HEAD),
    False when the caller must abort.
    """
    if not _local_tag_exists(root, tag_name):
        run_program("git", ["tag", "-a", tag_name, "-m", message], cwd=root)
        cprint(f"  {GREEN}Tag {tag_name} created.{NC}")
        return True
    # An unreadable ref cannot prove the tag matches the validated HEAD: refuse
    # instead of reading a failed lookup as "already at HEAD" (TRDD-4DC84M2T).
    tag_result = run_program("git", ["rev-parse", "--verify", f"refs/tags/{tag_name}^{{commit}}"],
                             cwd=root, check=False, capture=True)
    tag_sha = tag_result.stdout.strip()
    if tag_result.returncode != 0 or not tag_sha:
        cprint(f"  {RED}Could not resolve local tag {tag_name} to a commit. Refusing to continue.{NC}")
        return False
    head_result = run(["git", "rev-parse", "--verify", "HEAD^{commit}"], cwd=root,
                      check=False, capture=True)
    head_sha = head_result.stdout.strip()
    if head_result.returncode != 0 or not head_sha:
        cprint(f"  {RED}Could not resolve HEAD to a commit for tag {tag_name}. Refusing to continue.{NC}")
        return False
    if tag_sha == head_sha:
        cprint(f"  {GREEN}Tag {tag_name} already present at HEAD.{NC}")
        return True
    remote_state = _remote_tag_state(root, tag_name)
    if remote_state is None:
        cprint(f"  {RED}Local tag {tag_name} points at {tag_sha[:8]} (HEAD {head_sha[:8]}) "
               f"and the publish remote's tags cannot be read (ls-remote failed). REFUSING to move "
               f"the tag — that is only safe when the remote confirms it is unpushed. "
               f"Re-run once the remote is reachable.{NC}")
        return False
    if remote_state is True:
        cprint(f"  {RED}Local tag {tag_name} points at {tag_sha[:8]} but HEAD is "
               f"{head_sha[:8]}, and the tag is ALREADY ON ORIGIN. REFUSING to move a "
               f"published tag. Bump to a new version instead.{NC}")
        return False
    cprint(f"  {YELLOW}Local tag {tag_name} points at {tag_sha[:8]}, HEAD is at "
           f"{head_sha[:8]}. The tag is unpushed; deleting and recreating it at HEAD.{NC}")
    run_program("git", ["tag", "-d", tag_name], cwd=root)
    run_program("git", ["tag", "-a", tag_name, "-m", message], cwd=root)
    cprint(f"  {GREEN}Tag {tag_name} re-created at HEAD.{NC}")
    return True


def _drop_unpushed_release_tag(root: Path, tag_name: str) -> bool:
    """Drop a release tag a refused earlier publish left behind, before git-cliff (issue #301).

    After a publish whose push was refused, `v<X>` and the dependency tag stay on the
    old bump commit. Every commit made since then (typically the fix that lets the retry
    pass) falls outside the tag, so `git-cliff --bump --tag v<X>` renders those commits
    as a SECOND `## [X]` section above the tagged one, and the strict validation of
    stage 5 then refuses that CHANGELOG (MD024) on every later run. The release notes
    have the same flaw: `--unreleased` stops at the stale tag.

    Deleting the tag restores the first-run state, so both renderings cover the whole
    release window once; stage 14 (`_ensure_tag_at_head`) re-creates it at the release
    commit. Same FAIL-CLOSED rule as `_ensure_tag_at_head`: the tag is deleted ONLY on
    the remote POSITIVE answer that it is unpushed. A tag already on the remote is never
    touched, and an unreadable remote is not consent: both REFUSE when the tag is not at
    HEAD (stage 14 would refuse it anyway, and refusing here leaves the tree untouched);
    at HEAD the tag is left as it is, as before this fix.

    Returns True to continue, False when the caller must abort.
    """
    if not _local_tag_exists(root, tag_name):
        return True
    tag_result = run_program("git", ["rev-parse", "--verify", f"refs/tags/{tag_name}^{{commit}}"],
                             cwd=root, check=False, capture=True)
    tag_sha = tag_result.stdout.strip()
    head_result = run(["git", "rev-parse", "--verify", "HEAD^{commit}"], cwd=root,
                      check=False, capture=True)
    head_sha = head_result.stdout.strip()
    if tag_result.returncode != 0 or not tag_sha or head_result.returncode != 0 or not head_sha:
        cprint(f"  {RED}Could not resolve local tag {tag_name} or HEAD to a commit. "
               f"Refusing to continue.{NC}")
        return False
    remote_state = _remote_tag_state(root, tag_name)
    if remote_state is False:
        cprint(f"  {YELLOW}Local tag {tag_name} (at {tag_sha[:8]}) is unpushed, left by an "
               f"earlier attempt. Deleting it before git-cliff so this release gets ONE "
               f"CHANGELOG section; stage 14 re-creates it at the release commit.{NC}")
        run_program("git", ["tag", "-d", tag_name], cwd=root)
        return True
    if tag_sha == head_sha:
        return True
    if remote_state is None:
        cprint(f"  {RED}Local tag {tag_name} points at {tag_sha[:8]} (HEAD {head_sha[:8]}) "
               f"and the publish remote tags cannot be read (ls-remote failed). REFUSING to "
               f"drop the tag: that is only safe when the remote confirms it is unpushed. "
               f"Re-run once the remote is reachable.{NC}")
        return False
    cprint(f"  {RED}Local tag {tag_name} points at {tag_sha[:8]} but HEAD is {head_sha[:8]}, "
           f"and the tag is ALREADY ON THE PUBLISH REMOTE. REFUSING to touch a published "
           f"tag. Bump to a new version instead.{NC}")
    return False


def stage_bump(root: Path, new_ver: str, dry_run: bool) -> None:
    """Step 11: Bump version. Idempotent — skips when local already matches target.

    Recovery semantics: when a previous publish was interrupted between the
    local commit+tag and the push (transient network failure during git push,
    pre-push hook reject, etc.), the local repo is at the bumped version while
    the publish remote is one minor behind. Re-running publish.py would DOUBLE-BUMP
    (read-local-then-add-1 → next minor on top of the already-bumped local).
    The fix: read REMOTE plugin.json as baseline, infer bump type from
    local-vs-remote delta, and skip the bump entirely when local already
    matches the target.
    """
    cprint(f"\n{BOLD}[11/15] Bumping version...{NC}")
    current = get_current_version(root)
    # Exits 1 itself when a configured remote cannot be read (remote fetch failure, fail-closed).
    remote = _read_remote_version(root)
    # No `remote and` guard (first-publish resume, fail-closed): current == new_ver can only mean the bump
    # already happened. With a remote baseline the target differs from the remote;
    # with a local baseline (no remote branch) and no resume the target differs from
    # local, and a resumed first publish targets the local bump itself.
    if current and current == new_ver:
        cprint(f"  {YELLOW}Local plugin.json is already at {new_ver} (remote at {remote or 'none'}) — "
               f"skipping bump (interrupted-publish recovery).{NC}")
        return
    if remote and current and current != remote and current != new_ver:
        cprint(f"  {RED}REFUSED: local plugin.json is at {current} but remote is at "
               f"{remote} and target is {new_ver}. Refuse to guess what state this is.{NC}")
        cprint(f"  {RED}Manual intervention required: align local with remote, then re-run.{NC}")
        sys.exit(1)
    if not do_bump(root, new_ver, dry_run=dry_run):
        cprint(f"  {RED}Version bump failed.{NC}")
        sys.exit(1)
    cprint(f"  {GREEN}Version bumped to {new_ver}.{NC}")

def _update_badge_in(readme: Path, old_ver: str, new_ver: str, dry_run: bool) -> None:
    """Replace the version badge in ONE README file (exact match, then any-version regex)."""
    content = readme.read_text(encoding="utf-8")
    old_badge = f"version-{old_ver}-blue"
    new_badge = f"version-{new_ver}-blue"

    if old_badge in content:
        if dry_run:
            cprint(f"  Would update badge in {readme.name} (exact match): {old_badge} -> {new_badge}")
            return
        readme.write_text(content.replace(old_badge, new_badge, 1), encoding="utf-8")
        cprint(f"  {GREEN}Updated {readme.name} badge: {old_ver} -> {new_ver}{NC}")
        return

    # Fallback: regex match on any version-X.Y.Z-blue pattern
    badge_re = re.compile(r"version-\d+\.\d+\.\d+-blue")
    match = badge_re.search(content)
    if match is None:
        cprint(f"  {YELLOW}WARNING: no version-X.Y.Z-blue badge found in {readme.name}.{NC}")
        cprint(f"  {YELLOW}Add a shields.io badge so future releases can update it automatically.{NC}")
        return
    found = match.group(0)
    if dry_run:
        cprint(f"  Would update badge in {readme.name} (regex match): {found} -> {new_badge}")
        return
    readme.write_text(badge_re.sub(new_badge, content, count=1), encoding="utf-8")
    cprint(f"  {GREEN}Updated {readme.name} badge (was {found}, now {new_badge}){NC}")


def stage_update_badges(root: Path, old_ver: str, new_ver: str, dry_run: bool) -> None:
    """Step 12: Replace version badge in README.md and every translated README.<lang>.md.

    Strategy, per file (_update_badge_in):
      1. Try exact-string substitution `version-<old>-blue` → `version-<new>-blue`
      2. If the exact old version is not present, fall back to a regex that
         matches ANY `version-X.Y.Z-blue` pattern (handles drift from a hand-edit
         or a missed release). Prevents the "stale forever" trap that bit CPV
         itself when its README badge fell 20 releases behind.
      3. Emit a WARNING (not silent skip) when no badge is found at all so the
         author notices the README has no shields.io version badge to update.

    WHY the translations (issue #304): only README.md was rewritten, so a plugin
    shipping README.ja.md / README.zh-CN.md / ... left every translation one
    release behind after each publish. The glob README.*.md never matches
    README.md itself, and the release commit stages the tracked translations
    through `git add -u`.
    """
    cprint(f"\n{BOLD}[12/15] Updating README badge...{NC}")
    readme = root / "README.md"
    if not readme.exists():
        cprint(f"  {YELLOW}WARNING: no README.md — skipping badge update.{NC}")
    else:
        _update_badge_in(readme, old_ver, new_ver, dry_run)
    for translated in sorted(root.glob("README.*.md")):
        if translated.is_file():
            _update_badge_in(translated, old_ver, new_ver, dry_run)

def detect_bump_type(root: Path, baseline: str) -> str:
    """Auto-detect the next bump type from conventional commits via git-cliff.

    Runs `git-cliff --bumped-version` and compares the predicted version to
    `baseline` to determine major/minor/patch. `baseline` is the version main()
    already read through `_read_remote_version` (remote when there is one, else
    local); this function never reads the remote itself, so it cannot fall back
    to the local version on its own when the remote is unknown (remote fetch failure, fail-closed).
    Falls back to 'patch' on any git-cliff failure (missing, repo empty, parse
    error) so the cornerstone rule — every push is a bump — is never violated.

    Idempotency: when the local repo already has a release commit (interrupted
    publish), comparing against the local plugin.json would over-shoot the bump
    (current is already the bumped version, git-cliff would compute current+1).
    The remote baseline is the true one.

    Conventional commit mapping (git-cliff defaults):
      feat:                 -> minor
      fix:/perf:/refactor:  -> patch
      BREAKING CHANGE / !   -> major
    """
    cliff_bin = shutil.which("git-cliff")
    cliff_bin = _refuse_cwd_hit("git-cliff", cliff_bin)
    if cliff_bin is None:
        cprint(f"{YELLOW}git-cliff not installed — auto-bump falls back to 'patch'.{NC}")
        return "patch"
    current = baseline
    if not current:
        cprint(f"{YELLOW}Cannot read current version for auto-bump — falling back to 'patch'.{NC}")
        return "patch"
    try:
        r = subprocess.run(
            [cliff_bin, "--bumped-version"],
            capture_output=True,
            text=True,
            cwd=str(root),
            check=False,
            timeout=60,
        )
    except (OSError, subprocess.SubprocessError):
        return "patch"
    if r.returncode != 0:
        # WHY (issue #352): a silent 'patch' hid why the auto-bump fell back; a repo with
        # no tags looked like an ordinary patch release. The returned value is unchanged.
        stderr_lines = [ln.strip() for ln in (r.stderr or "").splitlines() if ln.strip()]
        reason = stderr_lines[0] if stderr_lines else "no error output"
        try:
            tags = subprocess.run(
                [_exe("git"), "tag", "-l"],
                capture_output=True,
                text=True,
                cwd=str(root),
                check=False,
                timeout=30,
            )
            if tags.returncode == 0 and not tags.stdout.strip():
                reason += "; no tags exist yet"
        except (OSError, subprocess.SubprocessError):
            pass
        cprint(f"{YELLOW}git-cliff --bumped-version exited {r.returncode} ({reason}) "
               f"— auto-bump falls back to 'patch'.{NC}")
        return "patch"
    out = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ""
    bumped = out.lstrip("v").strip()
    if not bumped or bumped == current:
        return "patch"
    try:
        cur = [int(p) for p in current.split(".")[:3]]
        nxt = [int(p) for p in bumped.split(".")[:3]]
        while len(cur) < 3:
            cur.append(0)
        while len(nxt) < 3:
            nxt.append(0)
    except ValueError:
        return "patch"
    if nxt[0] > cur[0]:
        return "major"
    if nxt[1] > cur[1]:
        return "minor"
    return "patch"


def _write_release_notes(root: Path, new_ver: str, tag: str, written: str) -> None:
    """Render THIS release's notes — the section for `tag` alone — under reports_dev/.

    A SEPARATE artifact from CHANGELOG.md, and the separation is the whole point.
    CHANGELOG.md is FULL HISTORY and has to be (`-o` overwrites, so `--unreleased`
    there destroys every prior entry — ai-maestro#62), which means handing it to
    `gh release create --notes-file` publishes the project's ENTIRE history as
    every single release's body. That is not merely noisy: GitHub caps a release
    body at 125,000 characters, so a long-lived plugin eventually fails the
    release call AFTER its tag is already public.

    `--unreleased` belongs HERE and nowhere else — it renders only the commits
    since the previous tag — and `--strip all` drops the changelog header/footer,
    which are boilerplate inside a release body.

    The output goes to the gitignored `reports_dev/` tree, NEVER into a tracked folder:
    `reports/` is tracked, and a file sitting there at release time is one `git add`
    away from being swept into the release commit.

    BEST-EFFORT on purpose. Any failure leaves no usable notes file and
    `stage_gh_release` falls back to `--generate-notes`, because publishing a
    best-effort slice is worse than generated notes — a mis-sliced body ships the
    PREVIOUS release's notes under the new tag.
    """
    notes = root / "reports_dev" / "publish" / f"release-notes-{new_ver}.md"
    try:
        notes.parent.mkdir(parents=True, exist_ok=True)
        result = subprocess.run(
            [_exe("git-cliff"), "--unreleased", "--tag", tag, "--strip", "all", "-o", str(notes)],
            cwd=str(root), capture_output=True, text=True, timeout=300, check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        cprint(f"  {YELLOW}Release notes could not be rendered ({exc}) — the GitHub "
               f"release will fall back to --generate-notes.{NC}")
        return
    if result.returncode != 0:
        tail = (result.stderr or "").strip().splitlines()[-3:]
        cprint(f"  {YELLOW}Release notes could not be rendered (git-cliff exit "
               f"{result.returncode}) — the GitHub release will fall back to "
               f"--generate-notes.{NC}")
        for line in tail:
            cprint(f"  {YELLOW}  {line}{NC}")
        return
    if written:
        notes.write_text(f"{written}\n\n{notes.read_text(encoding='utf-8')}", encoding="utf-8")
    cprint(f"  {GREEN}Release notes for {tag} rendered to reports_dev/publish/"
           f"release-notes-{new_ver}.md.{NC}")


def merge_changelog(old: str, generated: str, version: str) -> tuple[str, str]:
    """Return (the changelog to write, the hand-written notes of ``version``).

    ``generated`` is the full history rendered from the commits, with a section for ``version``. WHY a merge: writing
    it over the file erased every hand-written line (issue 388), restricting it to the unreleased commits erased the
    history (ai-maestro issue 62), and prepending it doubled a section when a publish was retried.

    - The text under "Unreleased" becomes the first part of the new section, above a marker line.
    - A retry finds these notes above the marker of the section it wrote before, so it gives the same file again.
    - The text of an older section is replaced by its generated twin only when every line of it is in that twin.
    - A heading that differs from the generated one in more than its date is kept.
    - An older section without a twin, and the text before the first section, stay as they are.
    """
    marker = "<!-- Below this line: generated by git-cliff from the commits. -->"
    footer = re.compile(r"\n+---\n+\*Generated by \[git-cliff\]\([^)\n]*\)\*\s*\Z")

    def split(text: str, fences: bool = True) -> tuple[str, list[tuple[str, str, str]]]:
        """The text before the first level-2 heading, and (key, heading, body) of each section."""
        before: list[str] = []
        sections: list[tuple[str, str, list[str]]] = []
        fence = ""
        for line in text.split("\n"):
            mark = re.match(r" {0,3}(`{3,}|~{3,})", line) if fences else None
            if mark and not fence:
                fence = mark.group(1)
            elif mark and mark.group(1).startswith(fence) and not line.strip().strip(fence[0]):
                fence = ""
            elif not fence and re.match(r"## +\S", line):
                number = re.match(r"## +\[?v?(\d+\.\d+[^\]\s]*)", line)
                unreleased = re.match(r"## +\[?unreleased\b", line, re.IGNORECASE)
                sections.append((number.group(1) if number else "unreleased" if unreleased else line, line, []))
                continue
            (sections[-1][2] if sections else before).append(line)
        if fence:
            return split(text, fences=False)  # a fence that is never closed must not hide the sections after it
        return "\n".join(before).strip("\n"), [(k, h, "\n".join(b).strip("\n")) for k, h, b in sections]

    def lines(body: str) -> set[str]:
        return {line.strip() for line in body.split("\n") if line.strip()}

    def dateless(shown: str) -> str:
        return re.sub(r"[^\w\]]*\d{4}-\d\d-\d\d\)?", "", shown).strip()

    if not old.strip():
        return generated, ""
    found = footer.search(generated)
    tail = found.group(0) if found else "\n"
    _, fresh = split(footer.sub("", generated))
    before, kept = split(footer.sub("", old))
    twins = {key: (heading, body) for key, heading, body in fresh}
    # git-cliff writes no section when no commit since the last tag fits its rules.
    heading, body = twins.get(version, (f"## [{version}]", ""))

    notes: list[str] = []
    result: list[tuple[str, str, str]] = []
    for key, own_heading, own_body in kept:
        if key == version and dateless(own_heading) != dateless(heading):
            heading = own_heading
        if key == "unreleased":
            notes.append(own_body)
        elif key == version and marker in own_body:
            notes.append(own_body.split(marker, 1)[0].strip("\n"))
        elif key == version:
            # Written by an earlier attempt without notes, and edited since: only what the commits do not say is kept.
            known = lines(body)
            left = [line for line in own_body.split("\n") if not line.strip() or line.strip() not in known]
            notes.append(re.sub(r"\n{3,}", "\n\n", "\n".join(left)).strip("\n"))
        elif key in twins and lines(own_body) <= lines(twins[key][1]):
            # The heading is the author's too: a code name or a yanked mark in it is kept. A section that an earlier
            # release wrote twice, with one date or two, is kept once.
            if all((key, dateless(own_heading)) != (done, dateless(shown)) for done, shown, _ in result):
                result.append((key, own_heading, twins[key][1]))
        else:
            result.append((key, own_heading, own_body))

    def first_release() -> int:
        return next((i for i, (key, _, _) in enumerate(result) if key[0].isdigit()), len(result))

    # A section the file has lost comes back, right after the newer one it follows in the history.
    previous = ""
    for key, fresh_heading, fresh_body in fresh:
        if key in (version, "unreleased"):
            continue
        places = [i for i, (done, _, _) in enumerate(result) if done == key]
        if not places:
            after = [i for i, (done, _, _) in enumerate(result) if done == previous]
            result.insert(after[-1] + 1 if after else first_release(), (key, fresh_heading, fresh_body))
        previous = key

    text = "\n\n".join(note for note in notes if note.strip())
    if text:
        body = f"{text}\n\n{marker}\n\n{body}".strip("\n")
    place = first_release()
    if text or version in twins:
        result.insert(place, (version, heading, body))
    unreleased_heading = next((h for key, h, _ in kept if key == "unreleased"), None)
    if unreleased_heading:
        result.insert(place, ("unreleased", unreleased_heading, ""))
    parts = [before] if before else []
    parts += [f"{h}\n\n{b}" if b else h for _, h, b in result]
    return "\n\n".join(parts) + tail, text


def stage_changelog(root: Path, new_ver: str, dry_run: bool) -> None:
    """Step 13: Generate CHANGELOG.md with git-cliff using the bumped tag.

        git cliff --bump --tag v<NEXT> -o CHANGELOG.md

    --bump          promote the unreleased section into a dated tag entry
    --tag v<NEXT>   label the new entry with the computed version (prefixed v)
    -o CHANGELOG.md write the regenerated changelog back to disk

    `--unreleased` MUST NOT appear here. `-o` OVERWRITES the file, so
    restricting the content to the unreleased window and then writing leaves a
    CHANGELOG containing only the release just generated — every prior entry is
    destroyed and the history is unrecoverable from the artifact. Rendering the
    full history from the commit log is also IDEMPOTENT: running this step
    twice for the same version produces the same file. `--prepend` is the WRONG
    fix — it accumulates, so a publish retried after a failed downstream gate
    silently duplicates a section.

    The rendering is then merged into the text that stood there (merge_changelog, CPV
    issue 388): notes written by hand under "Unreleased" open the new section and the
    GitHub release notes, and hand-edited older sections stay as they are.

    This stage ALSO renders the GitHub release notes (this release's section
    only) via `_write_release_notes` — see there for why the two artifacts must
    never be the same file. It runs here, BEFORE the tag exists, because
    `--unreleased` means "commits after the last tag": once step 10 has tagged
    HEAD there is nothing unreleased left to render.
    """
    cprint(f"\n{BOLD}[13/15] Generating changelog (git-cliff)...{NC}")
    if not shutil.which("git-cliff"):
        cprint(f"  {YELLOW}git-cliff not installed — skipping changelog.{NC}")
        return
    cliff_toml = root / "cliff.toml"
    if not cliff_toml.is_file():
        cprint(f"  {YELLOW}No cliff.toml — skipping changelog.{NC}")
        return
    tag = f"v{new_ver}"
    # Issue #301 (defect 1): the release tags a refused earlier attempt may have left behind.
    dep_tag = _dependency_tag_name(root, new_ver)
    release_tags = [tag] + ([dep_tag] if dep_tag else [])
    if dry_run:
        for _stale in release_tags:
            if _local_tag_exists(root, _stale):
                cprint(f"  Would drop local tag {_stale} before git-cliff if the remote "
                       f"confirms it is unpushed (issue #301)")
        cprint(f"  Would run: git-cliff --bump --tag {tag} -o CHANGELOG.md")
        cprint(f"  Would render release notes: git-cliff --unreleased --tag {tag} --strip all")
        return
    for _stale in release_tags:
        if not _drop_unpushed_release_tag(root, _stale):
            sys.exit(1)
    changelog = root / "CHANGELOG.md"
    before = changelog.read_text(encoding="utf-8") if changelog.is_file() else ""
    run_program(
        "git-cliff", ["--bump", "--tag", tag, "-o", "CHANGELOG.md"],
        cwd=root,
    )
    merged, notes = merge_changelog(before, changelog.read_text(encoding="utf-8"), new_ver)
    changelog.write_text(merged, encoding="utf-8")
    cprint(f"  {GREEN}CHANGELOG.md updated with {tag} (full history, hand-written text kept).{NC}")
    _write_release_notes(root, new_ver, tag, notes)

def stage_commit_and_push(root: Path, new_ver: str, dry_run: bool) -> None:
    """Step 14: Commit, tag, push. Idempotent on commit + tag.

    Idempotency: if HEAD's subject is already `chore: bump version to <new_ver>`
    AND the working tree is clean, skip the commit step (interrupted-publish
    recovery). If the tag already exists locally, skip the tag step. The push
    always runs — that is what brings the remote into sync.

    TRDD-bbff5bc5 §5: gh-auth precheck runs BEFORE the first push so the
    user gets an actionable error if their gh CLI is unauthed/lacks push
    perm — instead of an opaque git push failure mid-pipeline.
    """
    cprint(f"\n{BOLD}[14/15] Committing and pushing...{NC}")
    tag = f"v{new_ver}"
    publish_remote = _publish_remote(root)  # issue #284: never a hardcoded origin
    # The DEPENDENCY-RESOLUTION tag. Since Claude Code 2.1.110 a version-constrained
    # dependency ({"name": "<plugin>", "version": ">=1.2"}) is resolved by listing this
    # repo's tags, keeping only those starting with "<plugin>--v", and fetching the
    # highest one satisfying the range. The plain vX.Y.Z tag is IGNORED by that
    # resolver, so a plugin shipping only vX.Y.Z cannot be depended upon: every
    # dependent fails to install with `no-matching-tag` and is DISABLED.
    #
    # It stays invisible until someone installs clean (an already-installed dependent
    # keeps working), which is exactly how it went unnoticed in the wild. So both tags
    # are created and pushed in the SAME atomic push -- a release can never ship with
    # one and not the other. NOTE the separator is a DOUBLE hyphen (`--v`); a single
    # `-v` does not match the resolver's prefix filter.
    dep_tag = _dependency_tag_name(root, new_ver)
    expected_subject = f"chore: bump version to {new_ver}"
    head_subject = _head_commit_message(root)
    tree_clean = _git_porcelain_clean(root)
    tag_exists = _local_tag_exists(root, tag)
    dep_tag_exists = dep_tag is not None and _local_tag_exists(root, dep_tag)
    push_refs = ["HEAD", tag] + ([dep_tag] if dep_tag else [])

    if dry_run:
        if head_subject == expected_subject and tree_clean:
            cprint(f"  Would skip commit (HEAD already '{expected_subject}', tree clean)")
        else:
            cprint(f"  Would commit: {expected_subject}")
        if tag_exists:
            cprint(f"  Would skip tag (already exists locally): {tag}")
        else:
            cprint(f"  Would tag: {tag}")
        if dep_tag is None:
            cprint(f"  {YELLOW}Would SKIP the dependency tag - plugin name unreadable.{NC}")
        elif dep_tag_exists:
            cprint(f"  Would skip dependency tag (already exists locally): {dep_tag}")
        else:
            cprint(f"  Would tag (dependency resolution): {dep_tag}")
        cprint(f"  Would push (atomic): {publish_remote} {' '.join(push_refs)}")
        return

    if head_subject == expected_subject and tree_clean:
        cprint(f"  {YELLOW}HEAD is already '{expected_subject}' and tree is clean — "
               f"skipping commit (interrupted-publish recovery).{NC}")
    else:
        # Issue #186 — stage TRACKED modifications only; never `git add -A`.
        # Untracked files at this point are not part of the release: gate 1
        # already required a clean tree, so anything still untracked is
        # reports_dev/ (which "routinely contain private data — absolute paths,
        # usernames, internal hostnames, tokens caught in logs"), local
        # scratch, or leftovers from a failed run. A release commit is pushed
        # to a public repo AND is the artifact users install, so an accidental
        # inclusion there is unrecoverable in practice.
        # Issue #301 defect 3: an interrupted earlier run leaves its own
        # `chore: bump version to <ver>` commit unpushed; this run then adds a
        # second one. History is never rewritten automatically (owner rule on
        # destructive acts), so only NAME the extras and the command to squash
        # them. Informational: nothing here changes the release.
        _earlier = _unpushed_subjects(root).count(expected_subject)
        if _earlier:
            cprint(f"  {YELLOW}NOTE: {_earlier} earlier unpushed '{expected_subject}' "
                   f"commit(s) are already in this branch, so this run adds another. "
                   f"To squash them before pushing, run `git rebase -i` on the commits "
                   f"after the last pushed one (this tool does not rewrite history).{NC}")
        run(["git", "add", "-u"], cwd=root)
        # `.plugin-self-hashes.json` is deliberately NOT in this list (audit row
        # 25): nothing in this pipeline generates it, so naming it here promised
        # a hash-refresh stage that does not exist. Add it back together with
        # that stage, never before it.
        for _gen in (".claude-plugin/plugin.json",
                     "CHANGELOG.md", "README.md", "pyproject.toml", "uv.lock"):
            if (root / _gen).exists():
                run(["git", "add", "--", _gen], cwd=root)
        _st = subprocess.run([_exe("git"), "status", "--porcelain"], cwd=root,
                             capture_output=True, text=True, check=False,
                             timeout=_GIT_TIMEOUT_S)
        _stray = [ln[3:].strip() for ln in _st.stdout.splitlines() if ln.startswith("??")]
        if _stray:
            cprint(f"  {YELLOW}NOT staged — untracked files are never swept into a release (#186):{NC}")
            for _p in _stray[:20]:
                cprint(f"  {YELLOW}    ?? {_p}{NC}")
            cprint(f"  {YELLOW}  If one belongs in the release, `git add` it BY NAME and re-run.{NC}")
        # PRRD G1.1: every commit this tool creates carries an `Agent:` trailer
        # self-identifying which plugin's pipeline authored it. The slug is
        # DERIVED from the manifest (never hardcoded — this file is a shared
        # template), and the trailer carries NO `@`: a bare handle in a commit
        # message pages a real GitHub account. A second `-m` paragraph is a
        # proper git trailer (last paragraph, `Token: value`).
        # Any `@` in the name is stripped: GitHub linkifies `@word` in commit
        # messages, so a handle-shaped name would PAGE a real account.
        _agent_slug = (_plugin_name(root) or "").replace("@", "")
        _commit_args = ["commit", "-m", expected_subject]
        if _agent_slug:
            _commit_args += ["-m", f"Agent: {_agent_slug}"]
        else:
            cprint(f"  {YELLOW}plugin.json name unreadable — commit carries no Agent: trailer (G1.1).{NC}")
        # Issue #283: the tree staged for this commit, recorded before any commit hook runs.
        # A hook that stages more or less during `git commit` changes what is released, so
        # the commit's tree must equal it; otherwise nothing is tagged or pushed.
        _staged_tree = _git_value(root, ["write-tree"])
        run_program("git", _commit_args, cwd=root)
        _committed_tree = _git_value(root, ["rev-parse", "--verify", "HEAD^{tree}"])
        if not _staged_tree or _staged_tree != _committed_tree:
            cprint(f"  {RED}Refusing to tag or push (boundary: commit): the commit tree "
                   f"({_committed_tree[:8] or 'unreadable'}) is not the tree staged for it "
                   f"({_staged_tree[:8] or 'unreadable'}); a commit hook changed the index.{NC}")
            if _staged_tree and _committed_tree:
                for _p in _git_value(root, ["diff", "--name-only", _staged_tree, "HEAD"]).splitlines()[:20]:
                    cprint(f"  {RED}    differs: {_p}{NC}")
            sys.exit(1)

    # Both tags route through _ensure_tag_at_head (audit row 7). "Exists locally
    # -> skip" pushed a PREVIOUS attempt's tag after an interrupted publish, so
    # the released tag no longer pointed at the validated tree.
    if not _ensure_tag_at_head(root, tag, f"Release {tag}"):
        sys.exit(1)

    if dep_tag is None:
        # Warn loudly rather than silently omitting it: a silent skip is precisely how
        # this defect survived unnoticed across many releases.
        cprint(f"  {YELLOW}WARNING: cannot read the plugin name from "
               f".claude-plugin/plugin.json - SKIPPING the dependency tag. Dependent "
               f"plugins will fail to resolve this release with `no-matching-tag`.{NC}")
    elif not _ensure_tag_at_head(root, dep_tag, f"{_plugin_name(root)} {new_ver}"):
        sys.exit(1)

    # Issue #283: record the release commit now that both tags sit on it; the
    # check against it runs directly before the push (see below).
    _rel_res = run_program("git", ["rev-parse", "--verify", "HEAD^{commit}"], cwd=root,
                           check=False, capture=True)
    _release_sha = _rel_res.stdout.strip() if _rel_res.returncode == 0 else ""
    if not _release_sha:
        cprint(f"  {RED}Refusing to push: HEAD unreadable after tagging.{NC}")
        sys.exit(1)
    # Issue #283: validate the exact COMMITTED candidate before anything is pushed. Stage 5 ran
    # before the bump and the release commit, and the pre-push hook (gate G3) is not guaranteed to
    # be installed, so this is the one validation of the tree that will actually be released.
    if _validate_committed_candidate(root, _release_sha) != 0:
        sys.exit(1)
    # gh-auth precheck — fail fast with actionable error if gh missing/unauthed.
    owner, repo = _resolve_owner_repo(root)
    _ensure_gh_auth(owner, repo)
    # Atomic push: commit + tag land together or not at all. Eliminates the
    # half-published-state failure mode where `git push origin HEAD --tags`
    # could push the commit, fail on the tag (rejected/network), and leave
    # the remote with an unreleased commit + no tag. `--atomic` is a single
    # transaction in the wire protocol; the server rolls back if any ref
    # update fails. git_with_retry still wraps the call so transient
    # network hiccups (4xx-class permanent errors fall through immediately).
    # Issue #283: last look before the push. HEAD, both tags and every tracked file
    # must still be the release commit recorded right after tagging; otherwise a
    # hook or a concurrent process changed what is about to be published.
    _problem = _release_snapshot_problem(root, _release_sha, [tag, *([dep_tag] if dep_tag else [])])
    if _problem:
        cprint(f"  {RED}Refusing to push (boundary: before push): {_problem}{NC}")
        sys.exit(1)
    # Issue #283: push by object id, not by the movable names HEAD and the tag names, so a
    # ref that moves after the check above cannot select a different candidate. The branch
    # argument is <release commit>:refs/heads/<branch>; each tag is its own object id.
    _pinned_refs = _pinned_push_refs(root, _release_sha, [tag, *([dep_tag] if dep_tag else [])])
    if _pinned_refs is None:
        cprint(f"  {RED}Refusing to push: cannot resolve the branch or a release tag to an object id.{NC}")
        sys.exit(1)
    # Issue 363: when the default branch's rulesets require status checks, stage the release commit on a
    # branch outside them first and wait until every required context is green on this exact SHA. This
    # point is reached only after every local gate and the committed-candidate validation above, so nothing
    # unvalidated is ever staged. The default branch and the tags move only after that wait.
    _was_empty = _remote_heads_empty(root, publish_remote)
    _staged = _stage_release_and_wait_for_checks(root, publish_remote, owner, repo, _release_sha, new_ver)
    if _staged:
        # CI can take long: confirm again that nothing moved while this process waited.
        _problem = _release_snapshot_problem(root, _release_sha, [tag, *([dep_tag] if dep_tag else [])])
        if _problem:
            cprint(f"  {RED}Refusing to push (boundary: after the staging wait): {_problem}{NC}")
            sys.exit(1)
    cprint(f"  {BLUE}$ git push --atomic {publish_remote} {' '.join(_pinned_refs)}{NC}")
    # capture_output MUST stay True (the default): the transient classifier
    # reads result.stderr, and with capture_output=False stderr is None, so
    # every failure classified as permanent and the release push could never
    # retry a network blip. Capturing takes BOTH streams off the terminal, so
    # both are echoed below, stdout first. The pre-push hook runs
    # `publish.py --gate`, which prints its verdict ("BLOCKED: ...") on
    # stdout, and git passes a hook's stdout through on its own stdout (measured
    # on git 2.56.1; a git that routes it to stderr is covered by the echo too):
    # echoing stderr alone left only "failed to push some refs" and lost the
    # reason (first-publish resume, fail-closed). On the fallback git_with_retry nothing is
    # captured, both attributes are None, and the hook's output has already
    # reached the terminal.
    try:
        _push_res = git_with_retry(
            _resolve_argv0(["git", "push", "--atomic", publish_remote, *_pinned_refs]),
            cwd=str(root),
            # issue #224: the pre-push gate runs inside this call's wall clock.
            timeout=_PUSH_TIMEOUT_SEC,
            max_attempts=_PUSH_MAX_ATTEMPTS,
            # The pre-push hook runs `publish.py --gate` as a child of this push: hand it the
            # resolved remote through the child env only (os.environ stays untouched, #231).
            env={**os.environ, _PUBLISH_REMOTE_ENV: publish_remote},
        )
    except subprocess.CalledProcessError as _push_exc:
        if _push_exc.output:
            print(_push_exc.output, end="", flush=True)
        if _push_exc.stderr:
            print(_push_exc.stderr, file=sys.stderr, end="")
        raise
    if _push_res.stdout:
        print(_push_res.stdout, end="", flush=True)
    if _push_res.stderr:
        print(_push_res.stderr, file=sys.stderr, end="")
    # Issue 363: GitHub prints this AFTER it accepted a push that broke a rule through an admin bypass.
    # The release rules forbid any bypass, so a bypass is reported and stops the run (detection only:
    # the real guard is that the checks were green on the exact commit before this push).
    if _push_reports_bypass((_push_res.stdout or "") + (_push_res.stderr or "")):
        cprint(f"  {RED}GitHub reports that this push BYPASSED a repository rule. No bypass is allowed: "
               f"stopping. Inspect the repository rulesets and the pushed refs before anything else.{NC}")
        sys.exit(1)
    _pushed = tag if dep_tag is None else f"{tag} + {dep_tag}"
    cprint(f"  {GREEN}Pushed {_pushed} atomically.{NC}")
    # PROVE THE TAG, not the stage (ai-maestro#62 R3). A push stage that ran and
    # silently failed its ref-update looks exactly like one that worked, and the
    # plugin then reports a green publish while being undependable. ls-remote
    # asks the remote itself.
    #
    # Never a false green AND never a false block: the refs are already pushed by
    # this point, so failing the run could not un-push them — an unverifiable tag
    # is reported UNVERIFIED with the command to check it by hand.
    for _verify_tag in (tag, *([dep_tag] if dep_tag else [])):
        if _remote_tag_exists(root, _verify_tag):
            cprint(f"  {GREEN}Verified on remote: {_verify_tag}{NC}")
        else:
            cprint(f"  {YELLOW}Could NOT verify {_verify_tag} on remote (ls-remote found "
                   f"nothing, or the network was unreachable).{NC}")
            cprint(f"  {YELLOW}  Check with: git ls-remote --tags {publish_remote} '*{_verify_tag}'{NC}")
    if _staged:
        # Issue 363: the default branch and tags moved only after the required checks were green on
        # this exact commit. Now set the default branch back (first publish only) and drop the staging branch.
        _finish_staged_release(root, publish_remote, owner, repo,
                               _pinned_refs[0].split(":refs/heads/", 1)[1], new_ver, _was_empty)


_DEFAULT_BRANCH_NAMES = ("main", "master")  # fallback only, when the remote default is unknown


def _current_branch(root: Path) -> str:
    """Short name of the checked-out branch, or '' when HEAD is detached or unreadable."""
    try:
        r = subprocess.run(
            [_exe("git"), "symbolic-ref", "--short", "-q", "HEAD"],
            capture_output=True, text=True, cwd=str(root), check=False, timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return r.stdout.strip() if r.returncode == 0 else ""


def _git_value(root: Path, args: list[str]) -> str:
    """Stdout of a read-only git command with trailing newlines removed, '' on any failure."""
    try:
        r = subprocess.run(
            [_exe("git"), *args], capture_output=True, text=True, cwd=str(root),
            check=False, timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return r.stdout.rstrip("\n") if r.returncode == 0 else ""


def _default_branch_names(root: Path, remote: str) -> tuple[str, ...]:
    """The remote's real default branch, else main/master.

    Issue #313 review: a repo whose default branch is neither main nor master (trunk,
    develop) must still be refused by --prepare and accepted by --release-reviewed.
    Order: the remote itself (`ls-remote --symref`, never stale), then the local
    refs/remotes/<remote>/HEAD, then the main/master fallback.
    """
    for line in _git_value(root, ["ls-remote", "--symref", remote, "HEAD"]).splitlines():
        if line.startswith("ref: refs/heads/") and line.endswith("\tHEAD"):
            name = line[len("ref: refs/heads/"):-len("\tHEAD")]
            if name:
                return (name,)
    ref = _git_value(root, ["symbolic-ref", "--short", "-q", f"refs/remotes/{remote}/HEAD"])
    prefix = f"{remote}/"
    if ref.startswith(prefix) and len(ref) > len(prefix):
        return (ref[len(prefix):],)
    return _DEFAULT_BRANCH_NAMES

def stage_prepare_commit(root: Path, new_ver: str, dry_run: bool) -> None:
    """--prepare (issue #313): commit the version bump, badges and changelog on a
    FEATURE branch and stop. No tag, no push: the commit is meant for a pull request.
    Refuses on the default branch and on a detached HEAD."""
    branch = _current_branch(root)
    if not branch or branch in _default_branch_names(root, _publish_remote(root)):
        cprint(f"{RED}--prepare commits release metadata for review, so it needs a feature "
               f"branch; HEAD is on '{branch or 'a detached commit'}'. Create a branch first.{NC}")
        sys.exit(1)
    expected_subject = f"chore: bump version to {new_ver}"
    if dry_run:
        cprint(f"  Would commit on branch {branch}: {expected_subject} (no tag, no push)")
        return
    run(["git", "add", "-u"], cwd=root)
    for _gen in (".claude-plugin/plugin.json", "CHANGELOG.md", "README.md", "pyproject.toml", "uv.lock"):
        if (root / _gen).exists():
            run(["git", "add", "--", _gen], cwd=root)
    # A second --prepare on a branch that already carries the bump has nothing to
    # commit; `git commit` would exit 1 and abort. Stop cleanly instead (issue #313 review).
    if subprocess.run(
        [_exe("git"), "diff", "--cached", "--quiet"], cwd=str(root), check=False, timeout=30
    ).returncode == 0:
        cprint(f"  {GREEN}{new_ver} is already prepared on branch {branch}: nothing to commit.{NC}")
        return
    _agent_slug = (_plugin_name(root) or "").replace("@", "")
    _commit_args = ["commit", "-m", expected_subject]
    if _agent_slug:
        _commit_args += ["-m", f"Agent: {_agent_slug}"]
    run_program("git", _commit_args, cwd=root)
    cprint(f"  {GREEN}Prepared {new_ver} on branch {branch}. Open a pull request, get it reviewed "
           f"and merged, then run publish.py --release-reviewed on the default branch.{NC}")


def stage_release_reviewed(root: Path, dry_run: bool) -> str:
    """--release-reviewed (issue #313): release the reviewed, merged commit WITHOUT a new
    commit. HEAD must be the tip of the publish remote's default branch; neither release
    tag may exist on the remote (an unreadable remote refuses). Tags HEAD, re-checks the
    snapshot, pushes ONLY the two tags. Returns the version being released."""
    publish_remote = _publish_remote(root)
    branch = _current_branch(root)
    default_names = _default_branch_names(root, publish_remote)
    if branch not in default_names:
        cprint(f"{RED}--release-reviewed runs on the default branch ({'/'.join(default_names)}); "
               f"HEAD is on '{branch or 'a detached commit'}'.{NC}")
        sys.exit(1)
    fetched = run_program("git", ["fetch", "--quiet", publish_remote, branch], cwd=root,
                          check=False, capture=True)
    if fetched.returncode != 0:
        cprint(f"{RED}Could not fetch {publish_remote}/{branch}; refusing to release a commit "
               f"that cannot be compared with the remote.{NC}")
        sys.exit(1)
    head = _git_value(root, ["rev-parse", "--verify", "HEAD^{commit}"])
    tip = _git_value(root, ["rev-parse", "--verify", "FETCH_HEAD^{commit}"])
    if not head or head != tip:
        cprint(f"{RED}HEAD ({head[:8] or 'unreadable'}) is not the tip of {publish_remote}/{branch} "
               f"({tip[:8] or 'unreadable'}): the reviewed commit must be the merged one. "
               f"Pull the merge first.{NC}")
        sys.exit(1)
    new_ver = get_current_version(root)
    if not new_ver:
        cprint(f"{RED}Cannot read the version from .claude-plugin/plugin.json{NC}")
        sys.exit(1)
    # Issue #313: "the reviewed commit" must really be a prepared release: the merged tip has
    # to carry a CHANGELOG section for this version (what --prepare wrote), otherwise any
    # unreleased tip of the default branch would be tagged.
    try:
        _changelog = (root / "CHANGELOG.md").read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        _changelog = ""
    if not re.search(rf"^##\s*\[?v?{re.escape(new_ver)}\]?(?:\s|$)", _changelog, re.MULTILINE):
        cprint(f"{RED}CHANGELOG.md has no section for {new_ver}: this tip was not prepared "
               f"with --prepare. Refusing to release it.{NC}")
        sys.exit(1)
    tag = f"v{new_ver}"
    dep_tag = _dependency_tag_name(root, new_ver)
    tags = [tag, *([dep_tag] if dep_tag else [])]
    for _t in tags:
        state = _remote_tag_state(root, _t)
        if state is None:
            cprint(f"{RED}The publish remote's tags cannot be read; refusing to release {_t}.{NC}")
            sys.exit(1)
        if state is True:
            cprint(f"{RED}Tag {_t} is already on {publish_remote}: version {new_ver} is already "
                   f"released. Prepare a new version.{NC}")
            sys.exit(1)
    if dry_run:
        cprint(f"  Would tag {head[:8]} as {' and '.join(tags)} and push only those tags to {publish_remote}")
        return new_ver
    # Issue #283: this mode makes no commit, so what gets tagged is the merged tip. stage_validate read
    # the working tree; check a clean checkout of exactly that commit before any tag exists.
    if _validate_committed_candidate(root, head) != 0:
        sys.exit(1)
    for _t, _msg in [(tag, f"Release {tag}"), *([(dep_tag, f"{_plugin_name(root)} {new_ver}")] if dep_tag else [])]:
        if not _ensure_tag_at_head(root, _t, _msg):
            sys.exit(1)
    problem = _release_snapshot_problem(root, head, tags)
    if problem:
        cprint(f"  {RED}Refusing to push (boundary: before push): {problem}{NC}")
        sys.exit(1)
    owner, repo = _resolve_owner_repo(root)
    _ensure_gh_auth(owner, repo)
    cprint(f"  {BLUE}$ git push --atomic {publish_remote} {' '.join(tags)}{NC}")
    try:
        _res = git_with_retry(
            _resolve_argv0(["git", "push", "--atomic", publish_remote, *tags]),
            cwd=str(root), timeout=_PUSH_TIMEOUT_SEC, max_attempts=_PUSH_MAX_ATTEMPTS,
            env={**os.environ, _PUBLISH_REMOTE_ENV: publish_remote, _REVIEWED_TAGS_ENV: ",".join(tags)},
        )
    except subprocess.CalledProcessError as _exc:
        if _exc.output:
            print(_exc.output, end="", flush=True)
        if _exc.stderr:
            print(_exc.stderr, file=sys.stderr, end="")
        raise
    if _res.stdout:
        print(_res.stdout, end="", flush=True)
    if _res.stderr:
        print(_res.stderr, file=sys.stderr, end="")
    for _t in tags:
        if _remote_tag_exists(root, _t):
            cprint(f"  {GREEN}Verified on remote: {_t}{NC}")
        else:
            cprint(f"  {YELLOW}Could NOT verify {_t} on remote. Check with: "
                   f"git ls-remote --tags {publish_remote} '*{_t}'{NC}")
    return new_ver


def stage_gh_release(root: Path, new_ver: str, dry_run: bool) -> None:
    """Step 15: Create GitHub release via gh CLI.

    TRDD-bbff5bc5 §5: re-runs the gh-auth precheck before `gh release
    create` so an auth state change between gates 10 and 11 (token
    revoked, account switched) surfaces as an actionable error.
    """
    cprint(f"\n{BOLD}[15/15] Creating GitHub release...{NC}")
    tag = f"v{new_ver}"
    if not shutil.which("gh"):
        cprint(f"  {YELLOW}gh CLI not installed — skipping release.{NC}")
        return
    if dry_run:
        cprint(f"  Would create release: {tag}")
        return
    owner, repo = _resolve_owner_repo(root)
    _ensure_gh_auth(owner, repo)
    # THIS RELEASE'S notes, never CHANGELOG.md. Step 9 renders the section for
    # this tag alone (`git-cliff --unreleased --strip all`) into the gitignored
    # reports_dev/ tree; CHANGELOG.md is full history, so passing it here would
    # publish the whole project history as this one release's body and would
    # eventually breach GitHub's 125,000-character release-body limit AFTER the
    # tag is already public.
    #
    # The path is spelled out here as well as in `_write_release_notes` so each
    # stage stands alone (they are exercised independently); the two spellings
    # are pinned identical by the canon's tests.
    notes_file = root / "reports_dev" / "publish" / f"release-notes-{new_ver}.md"
    notes_usable = False
    if notes_file.is_file():
        try:
            notes_usable = bool(notes_file.read_text(encoding="utf-8", errors="replace").strip())
        except OSError:
            notes_usable = False
    # Passing --notes-file and --generate-notes together is undefined across gh
    # versions (some concatenate, some override) — never both.
    # Issue #284: --repo pins the release to the publish remote repo; without it gh
    # infers the repo from cwd and can create the release on a different one.
    args = ["gh", "release", "create", tag, "--title", tag, "--repo", f"{owner}/{repo}"]
    if notes_usable:
        args.extend(["--notes-file", str(notes_file)])
    else:
        # No notes file (git-cliff absent, no cliff.toml, render failed): let
        # GitHub generate them from the commit range. NEVER fall back to a
        # best-effort slice of CHANGELOG.md — a mis-sliced body ships the
        # PREVIOUS release's notes under this tag, which reads as correct.
        args.append("--generate-notes")
    cprint(f"  {BLUE}$ {' '.join(args)}{NC}")
    result = gh_with_retry(_resolve_argv0(args), cwd=str(root), check=False, capture_output=True)
    if result.stdout and result.stdout.strip():
        cprint(result.stdout.strip())
    if result.stderr and result.stderr.strip():
        print(result.stderr.strip(), file=sys.stderr)
    if result.returncode == 0:
        cprint(f"  {GREEN}Release created.{NC}")
        return
    # `gh release create` returns an "already_exists" / "already exists"
    # validation error when a release for this tag is already present. On a
    # re-run or interrupted-publish recovery that is the idempotent-success
    # outcome (the release IS there), so it must NOT abort — match either
    # spelling gh emits, case-insensitively.
    combined_err = f"{result.stdout or ''}\n{result.stderr or ''}"
    if re.search(r"already[ _]exists", combined_err, re.IGNORECASE):
        cprint(f"  {YELLOW}Release {tag} already exists — treating as success (idempotent re-run).{NC}")
        return
    # Any other non-zero exit is a genuine failure (auth revoked mid-pipeline,
    # malformed notes file, network exhausted all retries). The tag is already
    # pushed, but the documented final stage did NOT complete — abort so the
    # pipeline does not falsely report success (fail-fast invariant).
    cprint(f"  {RED}Failed to create release (exit code {result.returncode}).{NC}")
    cprint(f"  {RED}  The tag {tag} is pushed; create the release manually or re-run after fixing the cause.{NC}")
    sys.exit(1)


_SEMVER_RE = re.compile(r"\bv?(\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.\-]+)?)\b")

# The CLI's own wording when a plugin cannot be resolved inside a marketplace.
_NOT_IN_MARKETPLACE_RE = re.compile(
    r"not found in marketplace|marketplace .*not found|marketplace update",
    re.IGNORECASE,
)


def _semvers_in(text: str) -> list[str]:
    """Every semver-shaped token in `text`, in order, without the leading v."""
    return _SEMVER_RE.findall(text)


def _resolve_marketplace_name(root: Path) -> str | None:
    """The marketplace NAME Claude Code installs by (`<plugin>@<name>`).

    Layout B reads the parent marketplace.json directly; Layout A resolves the
    remote marketplace repo from notify-marketplace.yml and reads its manifest.
    Anything unresolvable returns None, which makes the smoke test SKIP with a
    reason — NEVER guess a marketplace name, because installing from the wrong
    one would prove nothing at all.
    """
    layout, details = _detect_layout(root)
    if layout == "B":
        mp_root = details.get("marketplace_root")
        if isinstance(mp_root, Path):
            try:
                data = json.loads((mp_root / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
            except (OSError, ValueError):
                return None
            name = data.get("name") if isinstance(data, dict) else None
            return name if isinstance(name, str) and name else None
        return None
    if layout == "A":
        owner, repo = details.get("mkt_owner"), details.get("mkt_repo")
        if not (isinstance(owner, str) and isinstance(repo, str)):
            return None
        data = _fetch_remote_marketplace_json(owner, repo)
        name = data.get("name") if isinstance(data, dict) else None
        return name if isinstance(name, str) and name else None
    return None


def _marketplace_is_registered(claude_bin: str, marketplace: str) -> bool:
    """True when `marketplace` appears in `claude plugin marketplace list`.

    READ-ONLY on purpose: running `marketplace add`/`update` to make the smoke
    test pass would mutate the user's global registry as a side effect of
    publishing.

    FAIL-SAFE towards the HARD FAILURE — any inability to answer returns True
    ("assume registered"), so a genuinely uninstallable release is never
    downgraded to SKIPPED by a probe that simply could not run.
    """
    try:
        listing = subprocess.run(
            [claude_bin, "plugin", "marketplace", "list"],
            capture_output=True, text=True, timeout=60, check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return True
    if listing.returncode != 0:
        return True
    return marketplace in ((listing.stdout or "") + (listing.stderr or ""))


def _claude_config_dir() -> Path:
    """Claude Code's config dir — `$CLAUDE_CONFIG_DIR`, else `~/.claude`.

    Audit row 21: hardcoding `~/.claude` meant that on any host setting
    CLAUDE_CONFIG_DIR the registry probe reported "could not read" forever, i.e.
    permanently UNVERIFIED, while looking like a check.
    """
    raw = os.environ.get("CLAUDE_CONFIG_DIR", "").strip()
    return Path(os.path.expanduser(raw)) if raw else Path.home() / ".claude"


_INSTALLED_PLUGINS_REGISTRY = _claude_config_dir() / "plugins" / "installed_plugins.json"


def _smoke_records_still_registered(
    target: str, smoke_dir: str, registry_path: Path | None = None
) -> list[str] | None:
    """Local-scope records still pointing at `smoke_dir`, or None when unreadable.

    Issue #209: `claude plugin uninstall --scope local` does not always drop the
    local-scope record from installed_plugins.json. When it does not, the temp
    dir is deleted moments later and the record is left pointing at a path that
    no longer exists — invisible, and it accumulates across releases.

    READ-ONLY, deliberately. The registry is Claude Code's shared state, not this
    pipeline's: a publish that edits another tool's state file to tidy up after
    itself is a worse failure mode than the orphan it removes. Reporting is the
    whole remedy.

    Returns None for "could not check" rather than an empty list, so a missing or
    malformed registry can never read as "verified clean" — the same
    cannot-check-is-not-a-pass rule the install smoke applies to itself.

    Paths are compared RESOLVED: on macOS a temp dir is handed out as
    $TMPDIR/... while the registry records its resolved /private/... realpath, and a
    raw string compare would find nothing on exactly the platform that reported
    this.
    """
    path = registry_path if registry_path is not None else _INSTALLED_PLUGINS_REGISTRY
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    plugins = data.get("plugins")
    if not isinstance(plugins, dict):
        return None
    try:
        wanted = os.path.realpath(str(smoke_dir))
    except (OSError, ValueError):
        return None
    stale: list[str] = []
    for key, records in plugins.items():
        # Scoped to THIS plugin's records: a record another publish left behind
        # is not this run's to report, and claiming it would inflate the signal.
        if key != target or not isinstance(records, list):
            continue
        for rec in records:
            if not isinstance(rec, dict):
                continue
            project_path = rec.get("projectPath")
            if not isinstance(project_path, str) or not project_path:
                continue
            try:
                resolved = os.path.realpath(os.path.expanduser(project_path))
            except (OSError, ValueError):
                continue
            if resolved == wanted:
                stale.append(project_path)
    return stale


def _report_smoke_registry_orphan(target: str, smoke_dir: str) -> None:
    """Print the smoke-install registry-cleanup verdict. Never fatal, never a verdict.

    The release is already public by the time this runs, so a cleanup problem
    must never fail it — and `--keep-data` is NOT the thing to change here: it
    protects the data dir of the author's real USER-scope installation. The
    registry record is a separate surface nothing was asserting anything about.
    """
    stale = _smoke_records_still_registered(target, smoke_dir)
    if stale is None:
        cprint(f"  {YELLOW}Note: could not read {_INSTALLED_PLUGINS_REGISTRY} - smoke-install{NC}")
        cprint(f"  {YELLOW}  registry cleanup UNVERIFIED (not a failure, and not a pass either).{NC}")
        return
    if not stale:
        return
    cprint(f"  {YELLOW}Note: the local-scope record for {target} survived the uninstall and{NC}")
    cprint(f"  {YELLOW}  now points at a temp dir about to be deleted (issue #209):{NC}")
    for project_path in stale[:5]:
        cprint(f"  {YELLOW}    projectPath: {project_path}{NC}")
    cprint(f"  {YELLOW}  Harmless to this release; it accumulates in the registry.{NC}")


def stage_install_smoke(root: Path, new_ver: str, dry_run: bool) -> None:
    """Prove the just-published release actually INSTALLS (ai-maestro#62 R2).

    No static check catches an uninstallable release: the manifest validates,
    the tags exist, the marketplace entry is correct — and eleven plugins still
    shipped releases nobody could install. The only proof is installing it.

    Runs POST-RELEASE by necessity, so by DEFAULT it reports loudly rather than
    failing the run: a non-zero exit here could not un-ship anything. Set
    `PLUGIN_REQUIRE_INSTALL_SMOKE=1` for fail-the-release semantics.

    CANNOT-CHECK IS NEVER A PASS, and never a false FAILURE either: a missing
    `claude` CLI (normal on CI), an unresolvable marketplace, or a marketplace
    this host never registered are each reported SKIPPED with the reason.
    """
    cprint(f"\n{BOLD}[post-release] Proving the release installs...{NC}")
    if dry_run:
        cprint(f"  {YELLOW}(dry-run) skipped.{NC}")
        return
    if os.environ.get("PLUGIN_SKIP_INSTALL_SMOKE") == "1":
        cprint(f"  {YELLOW}SKIPPED - PLUGIN_SKIP_INSTALL_SMOKE=1{NC}")
        return
    strict = os.environ.get("PLUGIN_REQUIRE_INSTALL_SMOKE") == "1"
    claude_bin = shutil.which("claude")
    claude_bin = _refuse_cwd_hit("claude", claude_bin)
    if claude_bin is None:
        cprint(f"  {YELLOW}SKIPPED - the `claude` CLI is not on PATH (normal on a CI runner).{NC}")
        cprint(f"  {YELLOW}  This is NOT a pass: the release was not proven installable here.{NC}")
        return
    plugin_name = _read_plugin_name(root)
    marketplace = _resolve_marketplace_name(root)
    if not (plugin_name and marketplace):
        cprint(f"  {YELLOW}SKIPPED - could not resolve <plugin>@<marketplace> "
               f"(name={plugin_name!r}, marketplace={marketplace!r}).{NC}")
        cprint(f"  {YELLOW}  Not a pass - nothing was installed.{NC}")
        return
    target = f"{plugin_name}@{marketplace}"
    # `tempfile` is imported at module top; the local re-import here carried the
    # comment "imported only on this path", which was false (audit row 28).
    with tempfile.TemporaryDirectory(prefix="plugin-install-smoke-") as tmp:
        cprint(f"  {BLUE}$ (cd {tmp} && claude plugin install {target} --scope local){NC}")
        try:
            result = subprocess.run(
                [claude_bin, "plugin", "install", target, "--scope", "local"],
                cwd=tmp, capture_output=True, text=True, timeout=300, check=False,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            cprint(f"  {YELLOW}SKIPPED - the install could not be run ({exc}). Not a pass.{NC}")
            return
        # Put back what we took. `--scope local` scopes only the SETTINGS file
        # (in this temp dir, about to vanish) - the payload and its marketplace
        # registration land in shared ~/.claude state, so without this every
        # publish leaves another cached copy behind forever.
        #
        # `--scope local` + `--keep-data` are BOTH safety, not tidiness: the
        # author almost certainly has this plugin installed at USER scope, and a
        # wider uninstall - or one that dropped the persistent data dir - would
        # destroy their real installation to clean up after a smoke test.
        if result.returncode == 0:
            try:
                subprocess.run(
                    [claude_bin, "plugin", "uninstall", target,
                     "--scope", "local", "--keep-data", "-y"],
                    cwd=tmp, capture_output=True, text=True, timeout=120, check=False,
                )
            except (OSError, subprocess.SubprocessError) as exc:
                cprint(f"  {YELLOW}Note: smoke-install cleanup did not run ({exc}).{NC}")
            # Nothing above ASSERTS the local-scope record actually went away,
            # and it does not always. Checked here, inside the `with`, so the
            # temp dir still exists and resolves the same way the record
            # recorded it (issue #209).
            _report_smoke_registry_orphan(target, tmp)
    if result.returncode == 0:
        cprint(f"  {GREEN}{target} installs cleanly (dependencies resolved).{NC}")
        # EVIDENCE REQUIRED for the async-lag note: install stdout is a progress
        # line naming the plugin, not the semver, so a bare
        # `new_ver not in stdout` test fires on EVERY successful run - a note
        # that always fires carries no information and trains you to ignore it.
        resolved = _semvers_in(result.stdout or "")
        if resolved and new_ver not in resolved:
            cprint(f"  {YELLOW}Note: the marketplace resolved v{resolved[0]}, not v{new_ver} "
                   f"(async notify lag) - installability is proven, the listing lags.{NC}")
        return
    combined = (result.stderr or "") + "\n" + (result.stdout or "")
    # Distinguish "this host never registered the marketplace" (an environment
    # gap) from "the marketplace IS registered and does not carry this plugin"
    # (a REAL uninstallable release). Both produce the same message, and
    # reporting the first as a hard failure inverts cannot-check-is-not-a-pass
    # into cannot-check-is-a-fail. FAIL-SAFE: only a marketplace PROVEN
    # unregistered downgrades to SKIPPED.
    if _NOT_IN_MARKETPLACE_RE.search(combined) and not _marketplace_is_registered(claude_bin, marketplace):
        cprint(f"  {YELLOW}SKIPPED - the marketplace {marketplace!r} is not registered on this{NC}")
        cprint(f"  {YELLOW}  host, so the install could not resolve {target}. Not a pass.{NC}")
        cprint(f"  {YELLOW}  Register it (`claude plugin marketplace add <source>`) and re-run.{NC}")
        return
    tail = combined.strip().splitlines()[-8:]
    cprint(f"  {RED}RELEASE IS NOT INSTALLABLE: {target}{NC}")
    cprint(f"  {RED}The release is already public - fix forward with a new release.{NC}")
    for ln in tail:
        cprint(f"  {RED}  {ln}{NC}")
    cprint(f"  {RED}Reproduce: cd $(mktemp -d) && claude plugin install {target} --scope local{NC}")
    if strict:
        cprint(f"  {RED}PLUGIN_REQUIRE_INSTALL_SMOKE=1 - failing the publish run.{NC}")
        sys.exit(1)


# How long to wait for the released commit's CI runs to conclude. Generous on
# purpose: a cold runner installing a toolchain can take many minutes, and a gate
# that gives up early reports UNVERIFIED on a healthy run — noise that teaches the
# reader to ignore it. Expiry is never a failure verdict.
#
# PLACEMENT IS LOAD-BEARING. This line opens the CI-verify unit that
# `migrate_publish_py_ci_verify` lifts VERBATIM out of rendered canon, and its
# test fixture strips exactly the span from here to the main-section banner.
# Anything added inside that span is stripped by the fixture and NOT restored by
# the migrator, which breaks the byte-identity test that is the only thing
# stopping migrator and generator from silently diverging. So: add unrelated
# helpers ABOVE this line, never below it.
#
# Keep this prose free of the literal anchor strings themselves — the fixture
# searches the rendered text for them, so quoting one in a comment relocates the
# span or trips the fixture's own sanity assertion.
CI_VERIFY_TIMEOUT_S = 900


def stage_verify_ci_green(root: Path, dry_run: bool) -> None:
    """Confirm CI went GREEN on the commit that was just released.

    WHY THIS EXISTS. `--install-branch-rules` makes CI a required status check,
    but the release push goes straight to the default branch and the maintainer
    role can bypass the ruleset — GitHub then reports `Bypassed rule violations
    … required status checks are expected` and lets the push through. The bypass
    is what makes a scripted release possible at all, but it means **the required
    checks never actually gate the release**: tag, GitHub release and marketplace
    notification are all public before CI has said a word. Without this stage,
    "CI must be green" lives only in agent prose, and prose is skippable.

    NEVER ABORTS, and that asymmetry is deliberate rather than a weak gate: by
    the time this runs the release is already published, so exiting non-zero
    could not un-ship it — it would only discard the report that is the whole
    point. A RED result is surfaced as a loud notice naming the failing runs and
    the exact follow-up command, which is what lets the caller enter the
    fix→re-publish loop.

    "Cannot check" is never reported as green: no gh, no network, no runs found,
    or a timeout are each reported UNVERIFIED with the reason, never as a pass.
    """
    # Deliberately NOT numbered into the [N/M] sequence: those steps run BEFORE
    # anything is public and any of them can abort the publish. This one runs
    # after the release exists and never aborts, so numbering it as a 12th step
    # would misrepresent it as another gate the publish is conditional on.
    cprint(f"\n{BOLD}[post-release] Verifying CI on the released commit...{NC}")
    if dry_run:
        cprint(f"  {YELLOW}(dry-run) skipped.{NC}")
        return

    if shutil.which("gh") is None:
        cprint(f"  {YELLOW}UNVERIFIED - gh CLI not installed, cannot check CI.{NC}")
        cprint(f"  {YELLOW}  The release IS published; verify manually.{NC}")
        return

    # Every subprocess in this stage carries a timeout (audit row 11). The
    # deadline below is only consulted BETWEEN calls, so a single hung `gh`
    # blocked past CI_VERIFY_TIMEOUT_S indefinitely. A timed-out call is treated
    # as UNVERIFIED — never as green.
    try:
        head = subprocess.run([_exe("git"), "rev-parse", "HEAD"], cwd=str(root),
                              capture_output=True, text=True, timeout=30)
    except subprocess.TimeoutExpired:
        cprint(f"  {YELLOW}UNVERIFIED - `git rev-parse HEAD` timed out.{NC}")
        return
    if head.returncode != 0:
        cprint(f"  {YELLOW}UNVERIFIED - could not resolve HEAD.{NC}")
        return
    sha = head.stdout.strip()

    # Issue #284: pin gh to the publish remote repo. Without --repo gh infers the
    # repo from cwd and can report CI of a DIFFERENT repo than the one released.
    # No slug = nothing to pin to = UNVERIFIED, never a false green.
    slug = _current_repo_slug(root)
    if slug is None:
        cprint(f"  {YELLOW}UNVERIFIED - cannot read the publish remote URL, cannot check CI.{NC}")
        cprint(f"  {YELLOW}  The release IS published; verify manually.{NC}")
        return

    deadline = time.monotonic() + CI_VERIFY_TIMEOUT_S
    while True:
        try:
            listed = subprocess.run(
                [_exe("gh"), "run", "list", "--repo", slug, "--commit", sha, "--limit", "20",
                 "--json", "name,status,conclusion,headBranch"],
                cwd=str(root), capture_output=True, text=True, timeout=120,
            )
        except subprocess.TimeoutExpired:
            cprint(f"  {YELLOW}UNVERIFIED - `gh run list` timed out (>120s).{NC}")
            cprint(f"  {YELLOW}  Verify manually: gh run list --repo {slug} --commit {sha}{NC}")
            return
        if listed.returncode != 0:
            cprint(f"  {YELLOW}UNVERIFIED - `gh run list` exited {listed.returncode}.{NC}")
            return
        try:
            runs = json.loads(listed.stdout or "[]")
        except json.JSONDecodeError:
            cprint(f"  {YELLOW}UNVERIFIED - unparseable `gh run list` output.{NC}")
            return

        if not runs:
            # A workflow takes a few seconds to register after the push.
            if time.monotonic() >= deadline:
                cprint(f"  {YELLOW}UNVERIFIED - no CI runs found for {sha[:8]}.{NC}")
                return
            time.sleep(15)
            continue

        if not [r for r in runs if r.get("status") != "completed"]:
            break
        if time.monotonic() >= deadline:
            cprint(f"  {YELLOW}UNVERIFIED - still running after {CI_VERIFY_TIMEOUT_S}s.{NC}")
            # Full sha on purpose: `gh run list --commit` with a short sha
            # silently matches nothing and exits 0.
            cprint(f"  {YELLOW}  Check with: gh run list --repo {slug} --commit {sha}{NC}")
            return
        time.sleep(15)

    # `skipped`/`neutral` are not failures — a workflow whose jobs are all
    # gated off by an `if:` reports skipped.
    # `cancelled` is not automatically a failure either: the concurrency group
    # cancels a run that a newer push to the same branch superseded, which
    # looks identical to a genuine user-cancel unless we go find that newer
    # run ourselves.
    cancelled_runs = [r for r in runs if r.get("conclusion") == "cancelled"]
    successors = _resolve_ci_run_successors(root, sha, cancelled_runs) if cancelled_runs else {}
    failed, unknown = classify_ci_runs(runs, successors)
    if failed:
        detail = ", ".join(f"{r.get('name', '?')}={r.get('conclusion')}" for r in failed)
        cprint(f"  {RED}[advisory] CI RED on the released commit {sha[:8]}: {detail}{NC}")
        cprint(f"  {RED}  (advisory - this gate never changes the exit code; the release{NC}")
        cprint(f"  {RED}  is already shipped){NC}")
        cprint(f"  {RED}  The tag and GitHub release are ALREADY PUBLISHED - the ruleset{NC}")
        cprint(f"  {RED}  bypass meant no required check gated them. Fix the cause and{NC}")
        cprint(f"  {RED}  publish a follow-up patch; do NOT mute the check.{NC}")
        # Two steps, pasteable as written: `gh run view` has no --commit flag,
        # and `gh run list --commit` needs the FULL sha (short sha = silent []).
        cprint(f"  {RED}  Logs: gh run list --repo {slug} --commit {sha}{NC}")
        cprint(f"  {RED}        then: gh run view --repo {slug} --log-failed <run-id>{NC}")
        return

    if unknown:
        names = ", ".join(sorted({str(r.get("name", "?")) for r in unknown}))
        cprint(f"  {YELLOW}? CI verdict UNKNOWN on {sha[:8]}: run cancelled and no successor found - not checked ({names}).{NC}")
        cprint(f"  {YELLOW}  Verify manually: gh run list --repo {slug} --commit {sha}{NC}")
        return

    names = ", ".join(sorted({str(r.get("name", "?")) for r in runs}))
    cprint(f"  {GREEN}CI green on {sha[:8]} ({names}){NC}")


def classify_ci_runs(runs: list[dict], successors: dict[str, bool]) -> tuple[list[dict], list[dict]]:
    """Split completed CI runs for one commit into (failed, unknown).

    A `success`/`skipped`/`neutral` conclusion is fine and appears in neither
    list. Any OTHER conclusion is a genuine failure — EXCEPT `cancelled`,
    which used to be treated identically to a real failure even though
    GitHub's own concurrency-group cancellation reports it that way for a run
    that was merely SUPERSEDED by a newer push to the same branch. `successors`
    disambiguates: it maps a cancelled run's workflow NAME to whether a newer
    run of that same workflow was found on a commit descended from the one
    being verified. Found -> the cancellation was benign supersession,
    excluded from both lists. Not found -> we cannot tell a genuine
    user-cancel from a lost successor, so it goes to `unknown` and the caller
    must report UNKNOWN, never green.
    """
    failed: list[dict] = []
    unknown: list[dict] = []
    for r in runs:
        conclusion = r.get("conclusion")
        if conclusion in ("success", "skipped", "neutral"):
            continue
        if conclusion == "cancelled":
            if successors.get(str(r.get("name", "?"))):
                continue
            unknown.append(r)
            continue
        failed.append(r)
    return failed, unknown


def _resolve_ci_run_successors(root: Path, sha: str, cancelled_runs: list[dict]) -> dict[str, bool]:
    """For each cancelled run, look for a newer descendant-commit successor.

    A `cancelled` run counts as superseded-not-failed only when a LATER run
    of the SAME workflow exists on a commit that is a git descendant of
    `sha` — i.e. a newer push to the same branch genuinely superseded this
    one. Any failure to determine that (no branch info, an unresolved
    merge-base) leaves that workflow's entry absent from the returned map,
    which `classify_ci_runs` treats as "no successor found".
    """
    result: dict[str, bool] = {}
    # Issue #284: pin gh to the publish remote repo (no --repo = gh infers it from
    # cwd and may query a different repo). No slug = no successor can be proven,
    # so every cancelled run stays UNKNOWN - never a false green.
    slug = _current_repo_slug(root)
    if slug is None:
        return result
    for r in cancelled_runs:
        name = str(r.get("name", "?"))
        if name in result:
            continue
        branch = r.get("headBranch")
        if not branch:
            continue
        # Per-call timeouts here too (audit row 11): a hung `gh` or `git` in this
        # loop had no bound at all. A timeout leaves the workflow ABSENT from the
        # returned map, which `classify_ci_runs` reads as "no successor found" —
        # i.e. UNKNOWN, the conservative direction.
        try:
            listed = subprocess.run(
                [_exe("gh"), "run", "list", "--repo", slug, "--workflow", name, "--branch", str(branch),
                 "--limit", "20", "--json", "headSha,conclusion,status,createdAt"],
                cwd=str(root), capture_output=True, text=True, timeout=120,
            )
        except subprocess.TimeoutExpired:
            continue
        if listed.returncode != 0:
            continue
        try:
            candidates = json.loads(listed.stdout or "[]")
        except json.JSONDecodeError:
            continue
        for c in candidates:
            candidate_sha = c.get("headSha")
            if not candidate_sha or candidate_sha == sha:
                continue
            try:
                ancestry = subprocess.run(
                    [_exe("git"), "merge-base", "--is-ancestor", sha, candidate_sha],
                    cwd=str(root), capture_output=True, timeout=30,
                )
            except subprocess.TimeoutExpired:
                continue
            if ancestry.returncode == 0:
                result[name] = True
                break
    return result


# -- Main ----------------------------------------------------------------------

# ── Canon version reporting (--canon-version) ────────────────────────────────
#
# This pipeline is a COPY of the CPV publish canon, so "which canon am I on?"
# cannot be answered from the copy alone. CANON_VERSION records the canon this
# file was generated (or migrated) from; the latest is read from the canon
# repo's manifest. The generator rewrites the placeholder below at scaffold
# time — an un-rewritten value means this file was hand-copied rather than
# generated, and is reported as-is rather than guessed.
CANON_VERSION = "5.39.8"
CANON_LATEST_URL = "https://raw.githubusercontent.com/Emasoft/claude-plugins-validation/master/.claude-plugin/plugin.json"
CANON_FETCH_TIMEOUT_S = 6


def _open_https_only(http_request, timeout):
    """Open ``http_request`` through an opener that can only speak https.

    WHY (issue #287): urllib.request.urlopen accepts ANY scheme (file:, ftp:,
    data:), which is what semgrep dynamic-urllib-use-detected flags. This
    opener registers only the proxy, https, redirect and HTTP-error handlers;
    no file, ftp or data handler exists, so a non-https URL cannot be opened
    at all. build_opener is not used because it re-adds those scheme handlers
    and would only hide the finding.
    """
    import urllib.error
    import urllib.request

    opener = urllib.request.OpenerDirector()
    for handler in (
        urllib.request.ProxyHandler(),
        urllib.request.HTTPSHandler(),
        urllib.request.HTTPDefaultErrorHandler(),
        urllib.request.HTTPRedirectHandler(),
        urllib.request.HTTPErrorProcessor(),
    ):
        opener.add_handler(handler)
    resp = opener.open(http_request, timeout=timeout)  # nosec B310
    if resp is None:
        # OpenerDirector.open returns None, not an error, when no handler
        # claims the URL scheme; surface it as the URLError urlopen would raise.
        raise urllib.error.URLError("only https URLs can be opened")
    return resp


def fetch_latest_canon_version():
    """Newest canon version per the canon repo's manifest, or None.

    EVERY failure (offline, DNS, timeout, HTTP error, malformed JSON) returns
    None rather than raising: --canon-version is an INFORMATION command, and an
    info command that fails without network is a bug. None renders as an
    explicit "unknown", never as "up to date".
    """
    import urllib.request

    # nosec B310 - CANON_LATEST_URL is a fixed https literal; nothing
    # caller-supplied ever reaches this call. The rationale sits ABOVE the
    # constructor line on purpose: a trailing comment there completes an SSRF
    # network pattern, so the canon would emit code its own validator blocks
    # (upstream issue #199).
    req = urllib.request.Request(CANON_LATEST_URL)  # nosec B310
    # add_header, not a headers= argument: any headers keyword makes the UBS
    # header detector trace this whole file, which is too large for it, so the
    # scan ends partial and a UBS commit hook refuses the file.
    req.add_header("User-Agent", "cpv-publish-canon-version")
    try:
        # nosec B310: CANON_LATEST_URL is a module-level https literal. B310 exists
        # to catch a scheme an attacker can choose (file:/, custom); no
        # caller-supplied value reaches this URL at all, so the finding cannot
        # apply here.
        with _open_https_only(req, CANON_FETCH_TIMEOUT_S) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None
    version = data.get("version") if isinstance(data, dict) else None
    return version if isinstance(version, str) and version else None


def print_canon_version() -> int:
    """Print the canon version report. Always returns 0 — info never fails."""
    latest = fetch_latest_canon_version()
    print("Emasoft CPV Plugin Publishing Pipeline Canon")
    print()
    print(f"* Installed Canon Version:  {CANON_VERSION}")
    print(f"* Latest Version Available: {latest or 'unknown (could not reach GitHub)'}")
    print()
    if latest and CANON_VERSION == latest:
        print("The canon is up to date.")
    else:
        print('Run "/cpv-agent update the canon" to update')
        print("the plugin to the latest canon.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Unified publish pipeline for Claude Code plugins.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    # Mutually exclusive modes: side-modes (--gate / --install-hook /
    # --install-branch-rules) are distinct entry points; --patch/--minor/--major
    # are OPTIONAL overrides for the auto-bump default. Calling publish.py with
    # no flags runs the full publish pipeline with an auto-detected bump type.
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument("--gate", action="store_true",
                            help="Pre-push gate mode: lint + copy-paste (jscpd) + validate + CI-parity preflight + tests only (no bump/push)")
    mode_group.add_argument("--install-hook", action="store_true",
                            help="Install pre-push hook into .git/hooks/ and set core.hooksPath")
    mode_group.add_argument("--install-branch-rules", action="store_true",
                            dest="install_branch_rules",
                            help="Apply the cpv-branch-rules ruleset to the GitHub repo of the publish remote "
                                 "(enforces CI as a required status check — the server-side gate)")
    mode_group.add_argument("--patch", action="store_const", dest="bump", const="patch",
                            help="Force a patch bump (override auto-detection)")
    mode_group.add_argument("--minor", action="store_const", dest="bump", const="minor",
                            help="Force a minor bump (override auto-detection)")
    mode_group.add_argument("--major", action="store_const", dest="bump", const="major",
                            help="Force a major bump (override auto-detection)")
    mode_group.add_argument("--validate-commit", metavar="SHA", dest="validate_commit", default=None,
                            help="Strict-validate the committed tree of SHA (full 40/64-char hex) in a "
                                 "detached scratch checkout and exit with the verdict; no bump, tag or "
                                 "push (used by the pre-push hook for feature-branch pushes)")
    parser.add_argument("--prepare", action="store_true",
                        help="Commit the version bump, badges and changelog on a feature branch for a pull request; "
                             "no tag, no push (issue #313)")
    parser.add_argument("--release-reviewed", action="store_true", dest="release_reviewed",
                        help="Release the already merged, reviewed commit: tag HEAD and push only the tags, "
                             "no new commit (issue #313)")
    parser.add_argument("--dry-run", action="store_true", help="Preview only, no changes")
    parser.add_argument("--allow-hooks-path-override", action="store_true",
                        dest="allow_hooks_path_override",
                        help="With --install-hook: replace an existing core.hooksPath (the hooks in its "
                             "directory stop running) instead of refusing")
    parser.add_argument("--remote", metavar="NAME", default=None,
                        help="Git remote to publish to (default: $CPV_PUBLISH_REMOTE, else origin). "
                             "Must already be configured in this repository.")
    parser.add_argument("--canon-version", action="store_true",
                        help="Report the installed vs latest CPV publish-canon version and exit")
    parser.add_argument("--print-gates", action="store_true", dest="print_gates",
                        help="Print the numbered pipeline stage list and exit (no side effects)")
    # NOTE: --skip-tests was intentionally removed. The cornerstone rule is that
    # every CPV plugin MUST pass validation with 0 issues (WARNING allowed) before
    # any push. Skipping tests would bypass that guarantee — there are no exceptions.
    args = parser.parse_args()

    # Answered BEFORE the repo lookup and every gate: it reads a manifest and
    # reports. Someone debugging a stale canon usually has a dirty tree, and
    # refusing to answer because of it would make the command useless exactly
    # when it is needed.
    if args.canon_version:
        return print_canon_version()

    # Pure information, answered BEFORE the repo lookup and every gate, with
    # zero side effects — the same contract as the version report above.
    if args.print_gates:
        return print_gates()

    # TRDD-XK00V1IY: refuse anything but a full hex object id BEFORE any lookup, so a ref name
    # or an option-like value never reaches git.
    if args.validate_commit is not None and not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", args.validate_commit):
        cprint(f"{RED}--validate-commit needs a full lowercase hex commit id (40 or 64 characters), "
               f"got {args.validate_commit!r}.{NC}")
        return 2

    root = get_repo_root()

    # TRDD-XK00V1IY: the pre-push hook validates every commit a FEATURE-branch push sends
    # (owner rule: nothing invalid or unsafe may reach GitHub by any route): the exact committed
    # tree, checked out detached, gets the same strict validation as the release candidate. Only a
    # full lowercase hex object id is accepted (checked above); the bypass guard still runs first.
    # No bump, tag or push.
    if args.validate_commit is not None:
        stage_bypass_guard()
        return _validate_committed_candidate(root, args.validate_commit)

    # Issue #284: resolve the publish remote ONCE, right after the repo root is
    # known and before any mode runs, so --install-branch-rules, the full
    # pipeline and the --gate child all agree on it. An explicit --remote that is
    # unconfigured exits 1 here, before any stage has touched the tree.
    global _publish_remote_override
    _publish_remote_override = args.remote
    _publish_remote(root)
    # The pre-push hook runs `publish.py --gate` as a CHILD process of the push;
    # the resolved name reaches that child through the push subprocess env (see
    # stage_commit_and_push), so it uses the same remote instead of
    # falling back to origin.
    # (os.environ is NOT mutated here: that is an ENV_INJECTION finding in the generated file,
    # which fails the plugin own --strict skillaudit gate, issue #231.)

    # --install-hook mode: just set up the hook and exit
    if args.install_hook:
        return install_hook(root, allow_override=args.allow_hooks_path_override)

    # --install-branch-rules mode: apply the server-side GitHub ruleset
    if args.install_branch_rules:
        return install_branch_rules(root)

    # --gate mode: run quality checks only (called by pre-push hook)
    if args.gate:
        return run_gate(root)

    # Say where the release is going BEFORE any stage runs (dry-run included): the
    # push is irreversible, so the target must be visible while it is still free
    # to abort.
    _describe_publish_remote(root)

    if args.prepare and args.release_reviewed:
        cprint(f"{RED}--prepare and --release-reviewed are different steps; run one.{NC}")
        return 1
    if args.release_reviewed and args.bump:
        cprint(f"{RED}--release-reviewed releases the version already in plugin.json; "
               f"it takes no --patch/--minor/--major.{NC}")
        return 1

    # Full publish pipeline — auto-detect bump type unless user forced one.
    # Idempotency: read REMOTE plugin.json (<publish remote>/master) as the bump
    # baseline. When local is ahead (interrupted publish: bumped + committed
    # but not pushed), bumping from local would double-bump. From remote,
    # bumping recomputes the SAME target as the original interrupted run,
    # and stage_bump's "already-at-target" guard then skips the bump. With no
    # remote branch at all (first publish) there is no remote baseline: the resume
    # case is read from the bump commit at HEAD instead (first-publish resume, fail-closed).
    local = get_current_version(root)
    if not local:
        cprint(f"{RED}Cannot read version from .claude-plugin/plugin.json{NC}")
        return 1
    # _read_remote_version exits 1 when a configured publish remote is unreadable
    # (remote fetch failure, fail-closed), so None here means no remote is configured or the remote is
    # empty. Local is then the baseline UNLESS HEAD is the bump commit of an
    # interrupted first publish: _resolve_release_version resumes from the pre-bump
    # version instead of bumping again (first-publish resume, fail-closed).
    if args.release_reviewed:
        # Issue #313: the version is whatever plugin.json already says (it was bumped in the
        # reviewed commit); there is no remote baseline to compare.
        current = new_ver = local
        cprint(f"\n{BOLD}Release of the reviewed commit: {new_ver}{NC}")
    else:
        remote = _read_remote_version(root)
        current, new_ver = _resolve_release_version(root, local, remote, args.bump)
        cprint(f"\n{BOLD}Publish pipeline: {current} -> {new_ver}{NC}")
    if args.dry_run:
        cprint(f"{YELLOW}(dry-run mode — no changes will be made){NC}")

    # Gate 0: reject bypass attempts BEFORE running any other stage.
    # Pipeline order (per the cornerstone rule "every push is a bump"):
    #   lint+typecheck → tests → validate → ci-preflight → marketplace-reg →
    #   consistency → bump → badge → changelog → commit → push → github release
    # Lint runs before tests (cheap fails first). Tests run before validate
    # so behavioral regressions fail the test suite before the structural
    # validator inspects the manifest.
    #
    # EVERY check above runs BEFORE stage_bump. That ordering is the whole point
    # of stage_ci_preflight: a CI-parity defect aborts the publish with the tree
    # untouched, instead of being discovered on GitHub after the tag was pushed
    # and the release was cut.
    stage_bypass_guard()
    stage_check_clean(root, args.dry_run)
    stage_lint(root)
    stage_tests(root)  # MANDATORY — no skip flag, no exceptions
    stage_validate(root)
    # Both of these exist as gate stages too. They are ALSO pipeline stages
    # because a plugin whose hooks were never installed would otherwise publish
    # having run neither (audit rows 6 and 14).
    stage_secret_scan(root)
    stage_fork_parity(root)
    stage_ci_preflight(root)  # MANDATORY — the gates validate_plugin omits
    stage_marketplace_registration(root)  # Gate 6 parity with CPV's own publish.py
    stage_consistency(root)
    if args.release_reviewed:
        # Issue #313: the reviewed commit is already merged. No bump and no new commit:
        # tag HEAD and push only the tags, then the same post-release steps below.
        stage_release_reviewed(root, args.dry_run)  # new_ver already equals plugin.json
    else:
        stage_bump(root, new_ver, args.dry_run)
        stage_update_badges(root, current, new_ver, args.dry_run)
        stage_changelog(root, new_ver, args.dry_run)
        if args.prepare:
            # Issue #313: version, badges and changelog committed on a feature branch for
            # review: no tag, no push.
            stage_prepare_commit(root, new_ver, args.dry_run)
            return 0
        stage_commit_and_push(root, new_ver, args.dry_run)
    stage_gh_release(root, new_ver, args.dry_run)
    # Runs AFTER the release on purpose — it verifies the commit that actually
    # shipped. Never aborts (the release is already public; see its docstring).
    stage_verify_ci_green(root, args.dry_run)
    # Same post-release contract: no static check catches an uninstallable
    # release, so the only proof is installing it (ai-maestro#62 R2).
    stage_install_smoke(root, new_ver, args.dry_run)

    # Issue 352: a first publish defers the marketplace listing to here, where the repository has commits.
    _verify_deferred_listing(root, args.dry_run)
    cprint(f"\n{GREEN}{BOLD}Published {new_ver} successfully!{NC}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
