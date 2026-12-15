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

## Coordinator answer

**Status:** ANSWERED

Option 1. R1 step 5 and R2 require the Git-backed validator inside init_state; R3 only excluded the branch-to-commit lookup, which stays in verify_base_ref and the CLI. Clarification C1 was added to the spec (section 8) and the R3 sentence was reworded. No requirement, criterion, file or exclusion changed. Round 2 reviews the unchanged implementation against the clarified spec. Answered by the Coordinator on 2026-12-15, within the approved scope (user decisions H3 and H4).
