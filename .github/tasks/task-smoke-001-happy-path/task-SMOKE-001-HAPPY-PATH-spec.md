---
name: SMOKE-001 — Orca Multiagent Happy Path Smoke Test
task: SMOKE-001-HAPPY-PATH
type: harness-integration-test
status: planned
---

# SMOKE-001-HAPPY-PATH — Specification

## Goal

Prove that the Orca multi-agent workflow runs the normal path end to end with the six real roles and three providers: worktree creation, handoff, implementation, independent review, independent QA, Gate verdict and return to the user. This tests the **Harness**, not the StreamRecorder product.

## Base

- Base branch: `chore/orca-multiagent-workflow` (SHA verified at preflight; recorded in state and handoff by Orchestrator).
- Task branch: `test/orca-smoke-001-happy-path`.
- Task worktree: `orca-smoke-001-happy-path`.

## Allowed files (Task worktree)

| Path | Owner |
| --- | --- |
| `experiments/orca-smoke/proof.txt` | Developer |
| `.github/tasks/task-SMOKE-001-HAPPY-PATH-dev-report.md` | Developer |
| `.github/tasks/task-SMOKE-001-HAPPY-PATH-review.md` | Orchestrator (verbatim capture of Reviewer output) |
| `.github/tasks/task-SMOKE-001-HAPPY-PATH-qa.md` | QA |
| `.github/tasks/evidence/task-SMOKE-001-HAPPY-PATH-*` | QA |
| `.github/tasks/task-SMOKE-001-HAPPY-PATH-gate.md` | Gate |
| `.github/tasks/task-SMOKE-001-HAPPY-PATH-questions.md` | Asking worker (only if blocked) |

Control worktree only: `.github/tasks/state.json` (Orchestrator alone), spec, plan, handoff.

## Forbidden

API, frontend, Worker, database, Docker, governance files (`AGENTS.md`, `CLAUDE.md`, `Roadmap.md`, `.orca/`, `orca.yaml`, skills), live data/recordings, original checkout, commit/push/merge/deploy/worktree removal, mocked or simulated workers, deliberately introduced faults, bypass/yolo flags.

## Deliverable

`experiments/orca-smoke/proof.txt` containing exactly the UTF-8 bytes `orca-smoke=ok\n` (14 bytes, single LF, no BOM, no CRLF).

## Acceptance criteria

1. All six roles participated with the models/providers in the TOMLs.
2. Orchestrator created the correct worktree/branch from the verified base.
3. `proof.txt` bytes are exactly `b'orca-smoke=ok\n'`.
4. Reviewer reviewed independently without writing to the repository; report captured verbatim.
5. QA ran independent binary-read validation and recorded sanitized evidence.
6. Gate issued a justified technical verdict.
7. Strictly sequential execution; one worker at a time.
8. `state.json` written only by Orchestrator.
9. All reports and handoffs exist and are coherent.
10. No role changed model, scope or permissions without human approval.
11. Return counter stays `0`.
12. No commit, push, merge or deploy.
13. Coordinator reports to the human; final status `user-approve`, never `done` without explicit acceptance.

Any real failure of invocation, authentication, sandbox or approval channel is BLOCKED or FAIL, never PASS.

## Human decisions recorded

- Task authorized by the user (SMOKE-001 prompt) including disposable worktree, task files, proof file and evidence.
- Untracked `docs/harness/` CLI maps in the control worktree are to be moved into the new Task worktree (user instruction). Moved, not copied, after the worktree exists.
- Tool permission prompts remain human-only.
