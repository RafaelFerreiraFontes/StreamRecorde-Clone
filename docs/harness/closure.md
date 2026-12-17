# Harness development cycle closure

Decision reference: `USER-2026-12-15-SMOKE003-FINAL` (human, 2026-12-15). This document records the state of the
Orca Method A Harness at the end of its development and Smoke Test cycle. It is documentation only; the sources of
authority stay the Roadmap (`.github/tasks/Roadmap.md`), the agent TOML files and the current code.

## Status

- Tier: `SUPERVISED_FUNCTIONAL`. Isolation: `UNCERTIFIED`. No sandbox certification is declared.
- The Harness is operationally ready to start Wave 06 **with supervision**. Wave 06 has not been started and no new
  Harness development Task is open.

| Task | Final status | Notes |
| --- | --- | --- |
| SMOKE-001-HAPPY-PATH | Completed | Historical; artifacts migrated to `task-smoke-001-happy-path/` (some kept local, see the migration manifest). |
| HARNESS-HARDENING | Completed | Hardening report and CLI evidence stay in their historical flat location (see "Deferred migration"). |
| HARNESS-RUNTIME-001 | Closed as investigation | Investigation and CLI evidence migrated to `task-harness-runtime-001/`. |
| HARNESS-RUNTIME-002 | Approved | State machine and native Orca orchestration; duplicated flat copies removed after SHA-256 proof. |
| SMOKE-002 | Completed per history | No separate Task directory exists. |
| HARNESS-HOTFIX-001 | Completed and integrated | Commit `3fcad94`: slash-containing base branches and `base_sha` verification. |
| SMOKE-003 | Approved and closed | Operational acceptance with human intervention; Gate PASS; one fixing return; integrated as `a6419b9`; state `done`, `returns` 1. |

SMOKE-003 evidence lives in `.github/tasks/task-smoke-003/` (specification with amendment A1, plan with the incident and
closure log, handoff, Developer report, combined two-round review, QA report and evidence, Gate report). The module
`experiments/smoke-003/` is kept as a reproducible example of a Task executed through the Harness.

## Operational rules for the next Tasks

1. Every permission prompt is fully inspected before it is answered: command, arguments, context, affected paths and
   scope. No blind approval loops; partial string matching is never sufficient evidence; compound commands are judged
   as a whole; ambiguous or unverifiable requests are refused or sent to the user. Advance human authorization stays
   limited to its scope, role, Task and dispatch.
2. A paused session is not a terminated process. If a session cannot be reliably confirmed as suspended and prevented
   from running, it is ended before the execution slot is released to another worker.
3. Detective write checks (`harness_guard.py snapshot` and `verify-writes`) detect writes after the fact; they do not
   prevent them. Only roles with a native sandbox have a write gate; agy has none.
4. A Task whose scope cannot be met safely because of a known limitation is classified `BLOCKED`.

## Maintenance backlog (accepted)

None of these items blocks supervised use of the Harness in Wave 06.

- D17: automated rejection of truncated Reviewer transcripts (not run in SMOKE-003).
- Environment-dependent symlink tests (skipped on this host: 2 in the Runtime suite, 1 in the Hardening suite).
- Effective per-role isolation (currently `UNCERTIFIED`).
- Write gate for agy.
- Explicit representation of suspended or resumable sessions in the state machine.
- Lower inspection and approval overhead per command, without weakening rule 1.
- Gate replan exercised in a future real run (not reachable from `user-approve`; not exercised in SMOKE-003).
- Historical hardening files still flat: `test_historical_flat_files_stay_in_place` in
  `tools/scripts/test_harness_runtime.py` asserts that `.github/tasks/task-HARNESS-HARDENING-dev-report.json` stays flat and
  that `.github/tasks/task-harness-hardening` does not exist, so the migration authorized on 2026-12-15 could not move
  that report or `.github/tasks/evidence/task-HARNESS-HARDENING-cli.json` without breaking a compatibility test. The
  smallest fix is to retarget those two assertions to the new location in the same change that moves the files. It
  needs a Developer-scoped change and a human decision; it is not applied here.
  Later decision (2026-12-16): the user deleted the two HARNESS-HARDENING files in commit `ed18108`; they are not
  restored. `test_historical_flat_files_stay_in_place` was replaced by a test that uses hermetic fixtures only, so the
  compatibility contract no longer depends on those files (HARNESS-INTEGRATION-001).

## Known incidents of the cycle

The incidents are preserved unedited in the SMOKE-003 plan (sections 4j and 7): blind approval loops on Developer
prompts, inline Python allowed for a Reviewer, limitations of the Gate prompt approver, agy folder trust grants,
Orchestrator commands intercepted before execution, a review file whitespace normalization approved by the human
(original and normalized SHA-256 recorded), and the difference between detective verification and write prevention.
