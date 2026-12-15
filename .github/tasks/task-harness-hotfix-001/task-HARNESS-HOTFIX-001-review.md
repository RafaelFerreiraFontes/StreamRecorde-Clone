# Review report: HARNESS-HOTFIX-001

**Verdict: REJECT.** The implementation meets R1’s requirement to run Git for branch validation, but that makes `init_state` call Git indirectly, contrary to R3’s explicit requirement that it remain free of Git calls. R1, R2 and R3 cannot all be satisfied as written. A scope decision is needed before this review can pass.

The Reviewer read-only property is **UNCERTIFIED**. No files were written during this review. This verdict does not authorize integration.

## Finding

**Blocking — `tools/scripts/harness_state.py`, `init_state` and `valid_branch_name`**

- **Problem:** `init_state` calls `valid_branch_name`, which runs `git check-ref-format`. R1 requires that Git check and R2 requires `init_state` to use the validator, while R3 says `init_state` stays free of Git calls.
- **Impact:** The implementation follows one literal requirement while violating another. Direct callers of `init_state` now depend on Git being available, including callers using synthetic SHAs.
- **Recommendation:** Obtain a decision on the intended contract, amend the specification accordingly, and have the Developer implement and test the approved interpretation. Do not treat the Developer’s interpretation as an already-approved amendment.

## Acceptance criteria

| Criterion | Review assessment | Evidence |
| --- | --- | --- |
| AC1 | PASS | Developer report identifies the root cause, changed lines and design. |
| AC2 | **FAIL** | Named accepted branches and R1–R5 have tests, but the R3 Git-free requirement conflicts with the implemented R1/R2 path. |
| AC3 | PASS by inspection | Tests enumerate the rejection list, non-string inputs and the prior-checkout case; option and expansion forms are rejected before Git. |
| AC4 | PASS | `git diff --quiet HEAD -- tools/scripts/harness_guard.py` exited 0; an explicit `SAFE_PART` regression test is present. |
| AC5 | PASS on Coordinator-verified evidence | Handoff records the Coordinator’s detective write check as PASS, with the two allowed modules and Developer report changed. Context snapshots are Orchestrator-produced artifacts. |
| AC6 | Reported PASS; not independently run | Developer reports runtime **166 tests, 2 skipped**, versus baseline 150/2; hardening **28 tests, 1 skipped**, unchanged. The Coordinator’s plan records those results. This read-only review did not run fixture-writing suites. Skips are not passes. |
| AC7 | Reported PASS; not independently run | Developer reports `--cli` exit 0 and `--cli --ready` exit 2, the expected BLOCKED result. |
| AC8 | PASS | Reviewer ran `git diff --check` and scanned both changed modules and the Developer report; both checks passed. |
| AC9 | PASS | Developer report records commands and outcomes, distinguishes skips, and reports the detective check it did not itself run. |
| AC10 | PASS | Developer report records deferred observations, including the unchanged `worktree_branch` validation. |

The correspondence tests cover matching and mismatching commits, a same-named tag, and a missing branch. CLI tests inspect preservation after invalid, missing and mismatched inputs and successful archiving. These are **inspected test coverage**, not independently executed results.

## Deviation judgments

- **Two patched existing CLI tests:** Acceptable in scope. Their assertions remain intact, and separate disposable-repository tests exercise the actual branch lookup and CLI path.
- **`INIT_INPUT_INVALID` text suffix:** Acceptable. The required refusal code is retained; the specification does not require the message to be exactly that code.
- **Git call through `init_state`:** Meets R1 and R2 literally but violates R3 literally. The report’s interpretation that R3 excludes only the correspondence lookup is plausible, but the wording does not establish that exception.

## Commands and evidence

All commands were run from the Task worktree root.

| Command or read | Outcome |
| --- | --- |
| Reads of `AGENTS.md`, reviewer TOML, Roadmap, immutable handoff/spec/plan, project/MVP instructions and required review skills | Completed |
| `git status --short --untracked-files=all` | Completed; inventory matches the scoped changes plus published context snapshots |
| `git diff HEAD -- tools/scripts/harness_state.py tools/scripts/test_harness_runtime.py` | Completed; implementation and tests reviewed |
| `git diff HEAD --stat` and `git diff --cached --stat` | Completed; two tracked files changed, no staged changes |
| `git rev-parse HEAD` | Matches specified base `6eb368c6355e73d19f9e2ff01550d29b1e406f99` |
| `git diff --quiet HEAD -- tools/scripts/harness_guard.py` | PASS, exit 0 |
| `git diff --check` and `git diff --cached --check` | PASS |
| `py -3.12 -B tools/scripts/harness_guard.py scan --root . --path tools/scripts/harness_state.py --path tools/scripts/test_harness_runtime.py --path .github/tasks/task-harness-hotfix-001/task-HARNESS-HOTFIX-001-dev-report.md` | PASS, no findings |
| Runtime and hardening unittest suites | **NOT RUN** by Reviewer: they create disposable fixture files, whereas this dispatch forbids writing any file. Developer and Coordinator-reported outcomes are identified above. |
| `validate_agents.py --cli` and `--cli --ready` | **NOT RUN** by Reviewer; Developer-reported outcomes are identified above. |

## Question payload for Orchestrator

- **ID:** HARNESS-HOTFIX-001-R3-GIT-CALL
- **Role and stage:** Reviewer, `hf1-reviewer1`
- **Question:** Which contract should govern `init_state`, given R1 requires a Git-backed validator, R2 requires `init_state` to call it, and R3 requires `init_state` to remain free of Git calls?
- **Options and impact:**
  1. Permit `check-ref-format` through `init_state`, while keeping branch-to-SHA resolution in the CLI. Amend R3 explicitly; direct callers will require Git.
  2. Require `init_state` to make no Git calls, including indirect calls. Amend R1/R2 to define where semantic Git validation runs, then update implementation and tests.
  3. Provide another explicit contract and corresponding acceptance criteria.
- **Blocked work:** Acceptance of AC2 and a PASS review.
- **Progress and evidence:** The reviewed call chain is `init_state` → `valid_branch_name` → `run_git`; branch-to-SHA lookup is separately called by the CLI before the lock. All other review observations are recorded above.

BLOCKED: HARNESS-HOTFIX-001-R3-GIT-CALL

---

<!-- Round 2 capture: dispatch hf1-reviewer2, report SHA-256 612f77eea0e3a18b713bf166a38ed0c21c89c46215f0badf20535fa5c7dade3f, provider session file SHA-256 a5a29abc7fd3fd4ce15a21004f63947542a1923fd22163104a21daa2dea5f435 -->

# Review report: HARNESS-HOTFIX-001, round 2

**Verdict: PASS.** The implementation meets the clarified specification by inspection, and the recorded Developer validation supports the required checks. No blocking or non-blocking findings were identified.

The Reviewer’s read-only property is **UNCERTIFIED**. This review wrote no files. The verdict does not authorize integration, commit, push, merge, or deployment.

## Clarification and deviation judgments

C1 resolves the round 1 conflict. It expressly permits `init_state` to reach `git check-ref-format` through the R1 validator while reserving branch-to-commit resolution for `verify_base_ref` and the CLI. This changes the literal earlier “free of Git calls” wording; I found no relaxation of another requirement or acceptance criterion.

- **Two existing CLI tests patched:** Acceptable. Their assertions remain intact, and separate disposable-repository tests exercise the real lookup and CLI preservation paths.
- **`INIT_INPUT_INVALID` suffix:** Acceptable. The required refusal code remains present; the specification does not require an exact message.
- **Git call through `init_state`:** Meets R1 and R2 and, under C1, meets R3. Direct callers now require Git for name validation, as C1 acknowledges.

## Acceptance criteria

| Criterion | Assessment | Evidence |
| --- | --- | --- |
| AC1 | PASS | Developer report documents the root cause, changed lines, and design. |
| AC2 | PASS by inspection | R1–R5 are implemented. Tests cover the four named accepted branches; the Developer reports their suite passed. C1 resolves the R3 conflict. |
| AC3 | PASS by inspection | Tests enumerate every specified rejection, non-string inputs, option and expansion forms, and the previous-checkout case. Validation precedes the Git call. |
| AC4 | PASS | `git diff --quiet HEAD -- tools/scripts/harness_guard.py` exited 0; the tests explicitly preserve `SAFE_PART` segment behavior. |
| AC5 | PASS on Coordinator-verified evidence | The handoff records the Coordinator’s detective write check as PASS. The worktree inventory contains the two changed modules, Developer report, and separately published context and review artifacts. |
| AC6 | Reported PASS; not independently run | Developer reports runtime 166 tests, 2 skipped, versus baseline 150/2; hardening 28 tests, 1 skipped, unchanged. Skips are not passes. |
| AC7 | Reported PASS; not independently run | Developer reports `--cli` exit 0 and `--cli --ready` exit 2, the expected BLOCKED result. |
| AC8 | PASS | Both diff checks and the scan of changed modules and Developer report passed in this review. |
| AC9 | PASS | Developer report records commands, outcomes, and skips; it distinguishes its unexecuted detective check from Git evidence. |
| AC10 | PASS | Developer report identifies deliberately deferred observations, including unchanged `worktree_branch` validation. |

The inspected correspondence tests cover matching and mismatching SHAs, a same-named tag, a missing branch, and failed Git lookup. The CLI tests cover byte-preservation of existing state, absence of archives and locks on refusals, and successful archival with the slash-containing branch. These are inspected tests; this Reviewer did not independently execute them.

## Scope and findings

The tracked diff changes only `tools/scripts/harness_state.py` and `tools/scripts/test_harness_runtime.py`. The untracked Developer report is authorized; context snapshots and the round 1 review are workflow artifacts. The guard is unchanged against the specified base. No unexpected dependency or out-of-scope implementation change was identified.

**Findings:** None.

## Commands and evidence

All commands were run from the Task worktree root.

| Command or read | Outcome |
| --- | --- |
| Read `AGENTS.md`, reviewer TOML, immutable handoff/spec/plan, round 1 review, Developer report, required skills, Roadmap, project/MVP instructions, and linting guide | Completed |
| `git status --short --untracked-files=all` | Completed; inventory reviewed |
| `git diff HEAD` and inspection of new tests | Completed |
| `git branch --show-current` | PASS; expected Task branch |
| `git rev-parse HEAD` | PASS; matches specified base `6eb368c6355e73d19f9e2ff01550d29b1e406f99` |
| `git diff --quiet HEAD -- tools/scripts/harness_guard.py` | PASS, exit 0 |
| `git diff --check` and `git diff --cached --check` | PASS, exit 0 |
| `git diff --cached --stat` | Completed; no staged changes |
| `py -3.12 -B tools/scripts/harness_guard.py scan --root . --path tools/scripts/harness_state.py --path tools/scripts/test_harness_runtime.py --path .github/tasks/task-harness-hotfix-001/task-HARNESS-HOTFIX-001-dev-report.md` | PASS, exit 0, no findings |
| Runtime and hardening unittest suites | NOT RUN by Reviewer: they create disposable fixture files, and this dispatch forbids writing any file. Developer-reported results are identified above. |
| `validate_agents.py --cli` and `--cli --ready` | NOT RUN by Reviewer; Developer-reported results are identified above. |