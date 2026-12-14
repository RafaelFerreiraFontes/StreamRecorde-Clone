# HARNESS-RUNTIME-002 - Gate handoff

Dispatch `rt2-gate1`. Use Task worktree ID `task` (`harness-runtime-002`), branch `chore/harness-runtime-002`, base `9f05289f48baa8e0b387482fae95c78ed63c8c42`. Control worktree ID `control` (`orca-multiagent-workflow`), branch `chore/orca-multiagent-workflow`, uses the same base. Use the verified immutable spec, plan and handoff.

## Role and permissions

Read the Task worktree's `.orca/agents/gate.toml` and its required review-gate skill. Perform one turn in the agy 1.5.30 TUI in the Task worktree with `agy --sandbox --model gemini-4-hydrogen-low --effort low`. Toolchain versions are Claude Code 2.1.346, Codex 0.177.4, agy 1.5.30 and Orca 1.4.310.

Admission is supervised functional and isolation is uncertified. agy has no write gate. The Coordinator runs the detective snapshot and verify-writes. Under D7 the Coordinator routes each permission prompt to the human for a decision. Never use auto mode. Gate may write only these Task worktree files.

- `.github/tasks/task-harness-runtime-002/task-HARNESS-RUNTIME-002-gate.md`
- `.github/tasks/task-harness-runtime-002/task-HARNESS-RUNTIME-002-questions.md` if a question arises

Never edit code, tests, documentation, state.json, QA files or any other file.

## Evidence and checks

- Inspect the final Task worktree change set using `git diff`, `git diff --cached` and `git status --porcelain --untracked-files=all`. Review the tracked changes and relevant untracked artifacts.
- Read the immutable spec and plan, especially spec sections 8, 10, 12 and 13 and Coordinator evidence in plan sections 21-22 and 36-39.
- Read Reviewer round 7 PASS in `.github/tasks/task-HARNESS-RUNTIME-002-review.md`, the Developer report in `.github/tasks/task-HARNESS-RUNTIME-002-dev-report.md`, the QA PASS report in `.github/tasks/task-harness-runtime-002/task-HARNESS-RUNTIME-002-qa.md`, and its evidence in `.github/tasks/task-harness-runtime-002/evidence/task-HARNESS-RUNTIME-002-qa-checks.txt`.
- Assess every acceptance criterion in spec sections 8, 12 and 13 against evidence. Verify that HR2-C-7T (D17) and both host-dependent symlink fixtures are labeled NOT RUN and excluded from PASS.
- Verify the changed files are free of personal absolute paths and secrets, and account for any files outside the authorized scope in spec section 10. Confirm the historical SMOKE-001 files are untouched, the six role TOMLs contain no bypass or auto-approval flags, and CLAUDE.md and skills are unmodified.
- Confirm returns remains 6 and that CONT-1 through CONT-4 document the human continuations after shared-counter escalation, including D16 and D17.
- Read-only checks are permitted. From `tools/scripts`, Gate may run `py -3 -B -m unittest test_harness_runtime` and `py -3 -B -m unittest test_harness_hardening` using disposable system temp fixtures only.

## Report

Write in English with repository-relative paths and privacy-clean evidence. Include a per-criterion table, regressions, remaining limits and coverage of each NOT RUN item. List tracked and untracked files that make up the change set. Recommend what the Coordinator and human should include or exclude from a commit, including the treatment of immutable context revisions, state files and scratch evidence.

End with a justified technical verdict. PASS means technically commit-ready under D10. The human authorizes commit, push, merge and deploy separately. RETURN sends specific fixing reasons to the Developer. REPLAN sends reasons to the Coordinator and consumes no return. If blocked, supply a question payload with a unique ID, role and stage, question, options and impact, blocked work, and progress or evidence. End with BLOCKED: <id> when blocked.
