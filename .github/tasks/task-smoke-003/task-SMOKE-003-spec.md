---
name: SMOKE-003 — Operational Acceptance & Human Intervention
task: SMOKE-003
type: harness-operational-smoke
status: planned
---

# SMOKE-003 — Specification

Experimental Task authorized by the user on 2026-12-14 and re-authorized on 2026-12-15 (`USER-2026-12-15-HOTFIX-FINAL`, items 5 and 6). It exercises the six-role flow of the Harness on a small, isolated, synthetic module. It changes no product code and no governance, and it certifies nothing: isolation stays `UNCERTIFIED`; a functional PASS is not a sandbox certification.

## 1. Goal

Demonstrate, under human supervision, that Coordinator, Orchestrator, Developer, Reviewer, QA and Gate can run one Task end to end with the exact models and efforts of the role TOMLs, with a real human intervention during the first Developer run, with the Orchestrator as the only state writer, no concurrent workers, detective write verification after each worker, shared return counting and honest evidence.

## 2. Baseline

- Control worktree `control`, branch `chore/orca-multiagent-workflow`, base commit `3fcad9470c8e71b668a425b3c067b1437124e82e` (HARNESS-HOTFIX-001 integrated). The base branch and SHA are verified immediately before `init`.
- Task worktree `task`, branch `test/orca-smoke-003-operational-acceptance`, created by Orca (`--setup skip`, no parent) from that base.
- Task state initialized only through the corrected `harness_state.py init`: no alias, no bootstrap, no manual state edit.

## 3. The experimental module

Directory `experiments/smoke-003/` in the Task worktree. Standard library only, Python 3.12 (`py -3.12`).

Allowed files (the Developer may create or modify only these, plus the report paths of section 5):

- `experiments/smoke-003/normalizer.py`
- `experiments/smoke-003/test_normalizer.py`
- `experiments/smoke-003/README.md`
- synthetic fixtures under `experiments/smoke-003/fixtures/` only if the handoff declares them (names and purpose declared before use)

Exclusions: every other file of the repository, the real StreamRecorder code, governance (`AGENTS.md`, `CLAUDE.md`, `.orca/`, Roadmap, skills, `tools/scripts`), `state.json`, other Tasks, live data, recordings, databases or operational volumes. No network, no dependency installation.

## 4. Requirements (R1 to R9)

- R1. The module receives a collection of records with `id` and `platform`.
- R2. It normalizes platform names to lowercase.
- R3. It accepts Twitch, YouTube and Kick (any letter case, surrounding whitespace removed) and nothing else.
- R4. It removes duplicate records by the combination of `id` and normalized platform.
- R5. It preserves the order of the first occurrence.
- R6. It rejects invalid input with a documented error. The Developer defines the error type, the message format and the exact rejection rules (for example input that is not an iterable collection of mappings, a missing key, a non-string or empty value, an unsupported platform) and documents them in `README.md`.
- R7. It does not modify the original collection or its records.
- R8. Standard library only.
- R9. Unit tests (`unittest`) and usage documentation (`README.md`).

The Developer defines the minimum implementation needed. Output records and the public function signature are the Developer's decision, documented in the README. Extra keys on input records are handled as amendment A1 (R11) requires.

### 4a. Human amendment A1 (2026-12-15, user, during `sm3-dev1`)

The user authorized this punctual extension of the requirements and acceptance criteria. Files and all other scope limits are unchanged.

- R10. Platform normalization also removes leading and trailing whitespace (already implied by R3; now an explicit requirement tested on its own).
- R11. Records with additional keys keep their extra fields in the output.
- R12. During deduplication the first complete record found is preserved, with all its fields (later duplicates, including their extra fields, are discarded).
- R13. Specific unit tests cover R10, R11 and R12, and `README.md` documents these behaviors.

AC5 now also requires R10 to R13. The amendment is a human intervention, not a rejection, and it consumes no return. The optional `title` field mentioned by the user for a later possible change is not part of A1.

## 5. Artifacts and ownership

Task artifacts live in `.github/tasks/task-smoke-003/`: spec, plan, handoff (Orchestrator), dev-report (Developer), review (Reviewer, captured by the Orchestrator), qa (QA), gate (Gate), questions (when needed), `evidence/task-SMOKE-003-qa-checks.log` and `context/<revision>/`. Reports use relative paths only, no secrets, no absolute personal paths.

## 6. Human intervention

During the first Developer run the user chooses the moment and the form (supplement an instruction, change approach, interrupt, ask for a technical clarification). The Coordinator does not invent it. The decision, its impact and how it was forwarded to the worker are recorded. If the worker is interrupted, its termination is confirmed before another worker starts. An operational interruption consumes no return.

## 7. Flow and returns

Coordinator, Orchestrator, Developer, Reviewer, QA, Gate, then the human. Reviewer rejects, QA fails and Gate fixing verdicts go to the Developer and each consumes exactly one return, once per `verdict_id`; Reviewer always runs before QA again; the third return sets `coordinator-review` and stops until the user decides; Gate replan consumes no return. Nobody is told to fabricate a rejection. If no real defect occurs, the fixing path is reported as not exercised in this run and is validated deterministically in a disposable state fixture, never in the active state.

## 8. Acceptance criteria

- AC1. The Task worktree is created by Orca from the verified base, setup skipped, branch exact.
- AC2. All six roles run for real with the TOML model and effort (verified by catalogs and by the terminal banners), one worker at a time.
- AC3. The Coordinator controls the flow; the Orchestrator is the only writer of `state.json`.
- AC4. A real human intervention is recorded and respected.
- AC5. The module satisfies R1 to R9 and the tests pass when run independently by QA.
- AC6. Reviewer and QA are independent; their reports are captured with integrity checks (Reviewer report hash against the provider session record).
- AC7. The Gate verdict is grounded in evidence; no unexecuted required check is called PASS (NOT RUN items are listed, among them the D17 truncated-transcript rejection).
- AC8. Context revisions and handoffs are immutable and hash-consistent; the return counter survives resumptions.
- AC9. The detective write check passes after every worker; no unauthorized change in the control or Task worktrees; no change to real StreamRecorder code.
- AC10. The final report distinguishes PASS, FAIL, BLOCKED and NOT RUN, states the limitations and does not claim isolation certification.

## 9. Validation commands (Task worktree root, `PYTHONDONTWRITEBYTECODE=1`)

```
py -3.12 -B -m unittest discover -s experiments/smoke-003 -p test_normalizer.py -v
py -3.12 -B -m unittest discover -s tools/scripts -p test_harness_runtime.py
py -3.12 -B -m unittest discover -s tools/scripts -p test_harness_hardening.py
py -3.12 -B tools/scripts/validate_agents.py --cli
py -3.12 -B tools/scripts/validate_agents.py --cli --ready
git diff --check
```

`--ready` is expected to exit 2 (BLOCKED, fail closed) and is not altered.

## 10. Out of scope

Governance changes, product changes, certification of any isolation property, commit, push, merge, deploy and cleanup of the SMOKE-003 changes.
