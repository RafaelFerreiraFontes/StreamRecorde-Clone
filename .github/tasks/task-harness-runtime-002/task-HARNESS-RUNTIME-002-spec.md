---
name: HARNESS-RUNTIME-002 — Orca Native Supervised Orchestration
task: HARNESS-RUNTIME-002
type: harness-governance-and-tooling
status: implement
---

# HARNESS-RUNTIME-002 — Specification

The user authorized implementation on 2026-12-08 (plan, section 13). Nothing here is certified; isolation stays `UNCERTIFIED`.

## 1. Decision and goal

The user adopted **Method A: Orca Native Orchestration** as the primary execution mechanism of the six-role flow. Orca owns worktrees, agent launch, structured sessions, dispatch/lifecycle, agent messaging, handoff notifications and decision gates. Direct provider CLI invocation stays a future alternative (Method B), never the default.

Goal: specify the governance, contracts, validators, tests and a controlled SMOKE-002 strategy for Method A, **without** claiming sandbox isolation that has not been demonstrated.

## 2. Baseline (verified at preflight)

- Control worktree: branch `chore/orca-multiagent-workflow`, HEAD `9f05289f48baa8e0b387482fae95c78ed63c8c42` (matches expected baseline). Orca repo id `51839d79-0050-4bcc-94db-17a2808ee355`.
- Tool versions: Orca 1.4.297, Claude Code 2.1.339, Codex 0.174.0, agy 1.5.26 (newer than the 2.1.337 / 1.5.25 recorded in the hardening report; the CLI maps for 2.1.339 and 1.5.26 are untracked and must be treated as new evidence, not regenerated).
- `harness_guard.py` has no launch path: `launch-check` is closed even for valid input. All six TOMLs carry `launch_enabled = false`. 27 hardening tests PASS, 1 SKIP.
- Preserved, not to be touched: SMOKE-001 control artifacts (`state.json`, handoff, plan, spec, all untracked and unsanitized), the SMOKE-001 worktree (branch `test/orca-smoke-001-happy-path`, local commit `d959003`), the disposable probe worktree `test/orca-host-probe-001`, and the original checkout.
- Known facts from tests by the user and from SMOKE-001: Orca worktree creation, dispatch, worker messaging and completion work; native Codex sandbox passes in an interactive PowerShell and in the Orca integrated terminal; the **Structured Chat allowed a write in the Reviewer test**; Orca `worker-start` follows the user's Chat/CLI settings and has no per-role write allowlist or sandbox selector.

## 3. Admission tiers (the core rule)

Three states must never be conflated. Documents, validators and reports use these exact names.

| Tier | Meaning | Allowed in this Task family |
| --- | --- | --- |
| `SUPERVISED_FUNCTIONAL` | Orca can start, supervise and finish the worker with exact model/effort and a present human. Isolation is **not** proven. Detective write-verification is mandatory. | Yes, per Task, after a human admission record. |
| `CONTROLLED_PROBE` | A human-authorized test that tries to prove or disprove a specific isolation property, only in fixtures and disposable worktrees. Its outcome (including FAIL) is recorded as found. | Yes, per probe, human-authorized, never on product work. |
| `CERTIFIED` | A property demonstrated on the real provider session with session-bound policy readback. | **No role qualifies today.** No one may claim it. |

`--ready` as it exists stays fail-closed (exit 2). Supervised admission is a separate, explicit, per-Task human record. The structured-chat read-only property of Reviewer is `UNCERTIFIED` and is reported as such in every report.

## 4. Changes to the six role contracts

Common to all TOMLs: add `[invocation.orca]` (method `orca_native`, `environment = "local"`, `spec_delivery = "spec_file"`, `worktree = "path:<task-or-control-root>"`, orca agent id, model, effort, `result_channel = "worker_done+worker-read"`, `surface = "structured"`), `admission = "supervised_functional"`, `isolation = "uncertified"`. Keep `candidate_command` as a disabled Method B example. `launch_enabled` is not flipped; a new field `admission_required = true` states that a human admission record is the only gate.

| Role | Change |
| --- | --- |
| Coordinator | Remains interactive. May run orchestration commands (run-create, task-create, worker-start, send, reply, worker-stop/-release, gate-create/-resolve, worker-read/-show). Still cannot write state, approve permissions, commit, edit application code. `execute_worker_stage` is replaced by a precise `dispatch_worker_via_orca` capability, one worker at a time. |
| Orchestrator | Unchanged ownership: worktree preparation/validation, handoff, authoritative state, faithful report capture, integrity of transitions. Dispatched by the Coordinator; never dispatches workers. |
| Developer | Same scope. Receives returns only through the Coordinator. Detective check compares its writes with the handoff allowlist. |
| Reviewer | Read-only **by instruction and detective check only** (`UNCERTIFIED`). Final message is the report; capture protocol in section 8 of the plan. |
| QA | Report/evidence-only writes by instruction and detective check. Failure returns to the Coordinator, not the Developer. |
| Gate | Verdict-only. PASS, fixing and replan all return to the Coordinator, who presents options to the user. |

Models and efforts are unchanged: sonnet-5-5 high, gpt-6.2-sol medium, haiku-5-5 medium, gpt-6.1-terra high, gemini-4-neon low, gemini-4-hydrogen low. The user's GPT-6.2 Astra choice in another session does not change them.

## 5. Responsibility matrix

| Action | Coord. | Orch. | Dev. | Rev. | QA | Gate | Human |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Spec, plan, user decisions | W | | | | | | decides |
| Create Orca Run/Task, `worker-start`, `send`, stop/release | W | | | | | | |
| Answer technical worker questions in scope | W | | | | | | |
| Approve/deny a permission prompt | | | | | | | **only** |
| Create/validate worktrees | | W | | | | | |
| Handoff, context snapshots | | W | | | | | |
| Write `state.json`, increment returns | | W (on Coordinator instruction) | | | | | |
| Application/test files | | | W | | | | |
| Review report text | | | | author | | | |
| Verbatim report persistence | | W | | | | | |
| QA report + evidence | | | | | W | | |
| Technical verdict | | | | review | QA | final | |
| Commit, push, merge, deploy, cleanup | | | | | | | **only** (or explicit named authorization) |

## 6. Lifecycle rules

1. One worker holds the slot. The Coordinator starts the next worker only after the previous `worker_done` is verified against the repository, not against the worker's summary.
2. Every start uses `--environment local`, an exact `--agent/--model/--effort`, a `--spec-file` (no inline long specs) and an explicit `--worktree path:<root>`. `--worktree current` is not allowed for Developer, Reviewer, QA, Gate.
3. After each `worker_done` the Coordinator verifies: outcome, expected files, detective write-check, git status of control and task worktrees. A `failed` outcome or a `lost`/`exited` escalation is an infrastructure event: inspect with `worker-show`, never `retry-of` or resend without recording a Coordinator decision; no return is consumed.
4. A worker that asks a question ends its turn (`ask`); the Coordinator answers within scope or escalates to the user. A worker that finishes before the answer arrives is re-dispatched with the corrected input (SMOKE-001 INC-2 pattern); the incident is recorded.
5. No polling loops; Orca wakes the Coordinator. `worker-read` output is bounded and can be truncated; the authoritative result of a worker is its report file or verified capture, never a transcript excerpt.
6. Permission prompts reach the human. Coordinator and workers never use `orca orchestration approve`.
7. The Coordinator stays available to the user while a worker runs; user direction is recorded in the plan and applied at the next handoff unless interruption is requested (`worker-stop`).

## 7. Returns and fixing flow

```text
Reviewer reject  -> Coordinator -> Developer (fixing) -> Reviewer
QA fail          -> Coordinator -> Developer (fixing) -> Reviewer -> QA
Gate fixing      -> Coordinator -> Developer (fixing) -> Reviewer -> QA -> Gate
Gate replan      -> Coordinator (revises affected scope; user approves scope/criteria changes)
Gate PASS        -> Coordinator -> user-approve (human decision)
```

- One Task-level `returns` counter shared by all roles, incremented once per returned verdict, by the Orchestrator on the Coordinator's recorded instruction. No reset on replan, restart or role change.
- When the counter reaches 3: status `coordinator-review`, no further worker starts, the Coordinator consolidates findings, attempts, risks and options for the user and waits. Continuation needs an explicit recorded human authorization.
- Questions, infrastructure failures and missing authorization consume no return.

## 8. Acceptance criteria for the future implementation

1. Roadmap, six TOMLs, `.github/agents/*`, AGENTS.md and validators agree on Method A and on the three admission tiers.
2. No default path launches a worker; admission is per Task and human-recorded; `--ready` still exits 2 until a role is `CERTIFIED`.
3. Detective write-verification exists, is tested, and is labelled detective in every report.
4. Return counter and fixing flow are enforced by a deterministic state-transition check.
5. Historical SMOKE-001 artifacts are byte-identical afterwards.
6. Regression tests (plan, section 6) pass; skipped/blocked checks are reported as such.
7. No commit, push, merge, deploy or cleanup without separate authorization.

## 9. Out of scope

Starting SMOKE-002, changing the guard policy to bypass it, changing models or providers, product code, touching the original checkout, rewriting SMOKE-001 evidence, certifying any isolation.

## 10. Authorized file scope

`AGENTS.md`, `.orca/agents/*.toml`, `.github/agents/*`, `.github/tasks/Roadmap.md`, `.github/tasks/state.template.json`, `tools/scripts/*` (validators, guard, new state tool, tests), `docs/harness/*`. Not authorized: CLAUDE.md, skills, `orca.yaml`/`orca.yml`, product code, SMOKE-001 artifacts, original checkout.

## 11. Artifact layout rule (user instruction, 2026-12-08)

1. Every Task keeps its files in its own subdirectory of `.github/tasks/`: `.github/tasks/task-<id>/`, where `<id>` is the Task identifier lowercased (example: Task `SMOKE-001` -> `.github/tasks/task-smoke-001/`). The directory holds spec, plan, handoff, dev-report, review, qa, gate, questions, `evidence/` and `context/<revision>/`.
2. A subtask of a Wave or larger Task keeps its files in its own subfolder under the parent: `.github/tasks/wave-06/01-user-authentication/...` (one folder per subtask, holding that subtask's task file and reports).
3. Global control files stay at `.github/tasks/`: `Roadmap.md`, `Orca-preflight.md`, `state.json`, `state.template.json`. The state file remains the single authoritative copy.
4. File names inside a Task directory keep the `task-<ID>-<kind>.md` spelling so a file is self-identifying when copied. Identifier matching is case-insensitive; two Task ids that differ only by case are rejected.
5. Historical flat files (Waves 01-05.5, SMOKE-001, HARNESS-RUNTIME-001, HARNESS-HARDENING) are **not moved or rewritten** by this Task; tooling reads them as legacy. Migrating them is a separate decision.
6. Bootstrapping exception: this Task's own spec and plan stay flat until the guard supports the layout; the Orchestrator migrates them as the final step after Gate PASS.

Effects: Roadmap section 5 and AGENTS.md (P2/P7), TOML `writable_paths` (P1), guard path builders and snapshot locations (P4), state template path fields (P3), validator checks (P5), layout regression tests (P6).

## 12. Amendment D16 (user, 2026-12-10): path policy strictness

The state/archive path policy is intentionally strict because the repository is public: the object that justifies an absolute path has exactly the keys `absolute_path` and `reason` (no extra keys), and the absolute-path test also applies to percent-decoded values. Relative paths, identifiers, prose and URLs pass; personal paths and secrets are always refused. Details and process: plan section 33.

## 13. Amendment D17 (user, 2026-12-14): HR2-C-7T accepted as NOT RUN; toolchain refresh

1. **Acceptance criterion amended.** Plan section 6 item 7 (Capture) is satisfied for this Task by: verbatim capture hash equal to the Codex session record, and a leak block through the privacy module. The sub-check "truncated-transcript marker rejected" (HR2-C-7T) is **accepted as NOT RUN** for HARNESS-RUNTIME-002. It stays a visible skipped test, never reported as PASS. Until a capture tool exists, the session-record hash check remains the only accepted capture route (Roadmap section 5). A follow-up Task will build the capture tool with the truncation-marker rejection and its own test.
2. **Toolchain refresh recorded by the user.** New CLI maps exist under `docs/harness/cli-map/`: Claude Code 2.1.346, Codex 0.177.4, agy 1.5.30. Orca is 1.4.310 and, after its restart, answers the CLI directly from a normal (non-elevated) session. The section 2 baseline stays as a historical record of the versions seen at preflight. New flags versus the previous maps: Claude `--allow-account-switch`, Codex `--cloud` and `--env`. None is used or approved by this Task; they are not added to any TOML. `validate_agents.py --cli` passes with the new versions and `--ready` still exits 2.
3. No other criterion, scope, model, provider or permission changes. Details and process: plan section 36.
