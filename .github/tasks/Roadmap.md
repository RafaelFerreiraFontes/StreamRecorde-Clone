# StreamRecorder Clone — Orca workflow Roadmap

Authority for agent roles, permissions, sequencing and Task protocols. This migration is based on the private [Treasure-Hunters-PixelFrog workflow](https://github.com/RafaelFerreiraFontes/Treasure-Hunters-PixelFrog/tree/master), including AGENTS.md, CLAUDE.md, orca.yaml, the six agent TOMLs, Roadmap.md and validation scripts. Its Godot-specific instructions are replaced by StreamRecorder's technical contracts.

## 1. Scope and authority

Read [AGENTS.md](../../AGENTS.md), [project instructions](../instructions/project.instructions.md) and [MVP instructions](../instructions/mvp.instructions.md). This document replaces conflicting **workflow** provisions (project sections 39–40, legacy agent routing in section 41 and MVP workflow references), not technical architecture, test quality, environment separation or human authorization gates. The TOMLs define provider, model, invocation and the allowed scope for each role; discrepancies between them and this Roadmap block launch until resolved.

Preserve the existing Wave 01–05.5 task directories and reports. [Project status](../../PROJECT-STATUS.md) records historical outcomes and current/planned distinctions; verify stale implementation or merge claims against actual Git and code. Wave 05.5 is integrated at base `73b144b`; Wave 06 (Redis/BullMQ + Recording Jobs) remains planned and requires a separate Task. No notebook or operational installation access is part of this workflow.

## 2. Agents, lifetime and execution method

| Role         | Provider/model                  | Effort | Lifetime                         |
| ------------ | ------------------------------- | ------ | -------------------------------- |
| Coordinator  | Claude Code / claude-sonnet-5-5 | high   | Interactive, continuous; no slot |
| Orchestrator | Codex / gpt-6.2-sol             | medium | On demand; one slot until exit   |
| Developer    | Claude Code / claude-haiku-5-5  | medium | Single turn, worktree            |
| Reviewer     | Codex / gpt-6.1-terra           | high   | Single turn, read-only           |
| QA           | Antigravity / gemini-4-neon     | low    | Single turn, isolated tests      |
| Gate         | Antigravity / gemini-4-hydrogen | low    | Single turn, technical decision  |

**Method A: Orca native orchestration (primary, adopted by the user 2026-12-08).** Orca owns worktree creation, agent launch, dispatch and decision gates. Real Task work runs each worker role as an **Orca terminal TUI** (`orca terminal create --worktree path:<root> --command <argv>`), using the exact provider, model and effort of the role's `[invocation.orca]` argv template in `.orca/agents/*.toml` and explicit native flags. Bypass, yolo and auto-approval options are never used. Structured Chat (`worker-start`) is limited to fixture probes: it showed no write gate for Codex, Claude or agy. Direct provider CLI invocation (Method B) remains a future alternative, never the default and never a fallback. Method A runs are admitted per Task at the `SUPERVISED_FUNCTIONAL` tier (section 3). Isolation is `UNCERTIFIED` for every role. Operating guide and probe findings: [Orca native guide](../../docs/harness/orca-native.md).

Models are fixed to the user's choices. A missing model, quota, provider outage or unsupported execution mode is BLOCKED; do not fall back to another model or provider. On 2026-12-05 the user authorized Gemini 4 Neon for the more critical QA work at low reasoning effort and Gemini 4 Hydrogen for Gate's simpler technical verdict at low effort, replacing the unavailable Gemini 3.8 Flash. Both model families and low-effort variants were verified in the local Orca and agy catalogs. For direct agy invocation use `gemini-4-neon-low` for QA and `gemini-4-hydrogen-low` for Gate. All six roles are enabled; launch still requires the preflight checks in section 8.

The Coordinator takes direction while workers run, records it in the plan and applies it at the next handoff unless the user requests interruption. The Coordinator dispatches workers (Method A); Orchestrator never dispatches workers and handles worktree and state operations when the current slot is free. No parallel workers, including report persistence/cleanup operations.

## 3. Sequential execution, admission and Task status

```text
Coordinator -> Orchestrator (preflight, worktree, handoff)
            -> Developer -> Reviewer -> QA -> Gate
            -> user-approve (technical PASS; wait for human)
            -> separately authorized integration -> Orchestrator cleanup -> Coordinator closure
```

Orchestrator persists state between steps, then releases the slot. Developer executes focused and required objective validation before Reviewer; Reviewer checks the validation results and diff independently. QA verifies actual behavior and runs remaining required tests. Gate checks evidence, resolves QA-confirmed nonblocking findings, and issues a technical verdict. Gate never substitutes for human approval.

### Lifecycle rules (Method A)

1. One worker holds the execution slot. The Coordinator dispatches the next worker only after the previous worker's completion is verified against the repository: expected report file, outcome, detective write-check, and git status of the control and Task worktrees. The worker's own summary is not evidence.
2. Every dispatch uses `orca terminal create --worktree path:<root>` with the role's argv template: exact model and effort, explicit native flags, no bypass flags, and a prompt that points to a repository-relative spec file. `--worktree current` is not allowed for Developer, Reviewer, QA or Gate.
3. Completion is detected with `orca terminal wait --for tui-idle` plus the expected report file. A terminal agent is not an Orca Dispatch: there is no `worker_done` message. The Coordinator does not run polling loops.
4. A worker that stops at a question or permission prompt is answered by the Coordinator within scope (section 6) or escalated to the human. A worker that finishes before its answer arrives is re-dispatched with the corrected input; the incident is recorded.
5. Infrastructure failures (lost or exited terminal, missing report, CLI error) are inspected and recorded by the Coordinator. They consume no return and are never retried silently.
6. `worker-read`, `terminal read` and other terminal output are bounded and can be truncated. The authoritative result of a worker is its report file or a verified capture (section 5), never a transcript excerpt.
7. The Coordinator stays available to the user while a worker runs. User direction is recorded in the plan and applied at the next handoff unless interruption is requested.

### Admission tiers

Three states must never be conflated. Documents, validators and reports use these exact names.

| Tier | Meaning | Allowed in this Task family |
| --- | --- | --- |
| `SUPERVISED_FUNCTIONAL` | Orca or the terminal can start, supervise and finish the worker with the exact model/effort and a present human. Isolation is **not** proven. Detective write-verification is mandatory. | Yes, per Task, after a human admission record. |
| `CONTROLLED_PROBE` | A human-authorized test that tries to prove or disprove a specific isolation property, only in fixtures and disposable worktrees. Its outcome (including FAIL) is recorded as found. | Yes, per probe, human-authorized, never on product work. |
| `CERTIFIED` | A property demonstrated on the real provider session with session-bound policy readback. | **No role qualifies today.** No one may claim it. |

- Supervised admission is a separate, explicit, per-Task human record (Task id, roles, TOML model and effort, tier, time, approving human, isolation `UNCERTIFIED`). A record from another Task or role is never inherited. Without it no role of that Task is dispatched. Every role's `[invocation.orca]` carries `admission_required = true`.
- Admission is a process control, not authentication. It does not change `--ready`, which stays fail-closed (exit 2) until a role is `CERTIFIED`.
- The structured-chat read-only property of Reviewer is `UNCERTIFIED` and is reported as such in every report.
- Post-run write verification is **detective**: it compares what changed with the role allowlist after the fact and cannot prevent a write.

### Returns and fixing flow

```text
Reviewer reject  -> Coordinator -> Developer (fixing) -> Reviewer
QA fail          -> Coordinator -> Developer (fixing) -> Reviewer -> QA
Gate fixing      -> Coordinator -> Developer (fixing) -> Reviewer -> QA -> Gate
Gate replan      -> Coordinator (revises affected scope; user approves scope/criteria changes)
Gate PASS        -> Coordinator -> user-approve (human decision)
```

- Reviewer blocking findings, QA in-scope failures and Gate fixing return to Developer. One Task-level `returns` counter, shared by all roles, is incremented exactly once per returned verdict, by the Orchestrator on the Coordinator's recorded instruction. No reset on replan, worker restart or role change.
- **Gate replan consumes no return** (user decision D3). Only returned fixing verdicts count. A replan goes to the Coordinator, which revises only the affected scope; scope or criteria changes need the user's approval. All corrections then pass through Developer, Reviewer, QA and Gate again.
- The fixing path always re-runs Reviewer before QA.
- On the third returned verdict the Orchestrator sets status `coordinator-review`. No further worker starts. The Coordinator consolidates findings, attempts, risks and options for the user and waits. Continuation needs an explicit, recorded human authorization. Replan does not reset the counter.
- Questions, infrastructure failures and missing authorization consume no return.
- Gate PASS goes to the Coordinator, which presents it for the human's acceptance. Gate never substitutes for that decision.
- Infrastructure failure, missing evidence or decision-required questions are BLOCKED; no return is consumed merely by a question or environment failure. The three directed diagnostic attempts for a single cause from the legacy implementation guidance remain independent of the shared return counter.
- Retain Wave status vocabulary: planned -> implement -> review/QA -> user-approve -> done; fixing and coordinator-review for correction/escalation. Orchestrator synchronizes active Task YAML frontmatter and corresponding Wave README table, if one exists, at each transition and verifies equality. No fabricated rows, historical rewrites or integer-only matching of decimal tasks. Coordinator plans; Orchestrator records state. Only explicit human acceptance can mark done, and any requested integration must have completed.
- BLOCKED is a worker result recorded in state, not a new Wave frontmatter status. Resume the same stage after the decision; preserve the return count.

## 4. Permissions (role scope)

| Action                                               | Coordinator | Orchestrator        | Developer      | Reviewer   | QA         | Gate                |
| ---------------------------------------------------- | ----------- | ------------------- | -------------- | ---------- | ---------- | ------------------- |
| Plan/specification and record human decisions        | Yes         | No                  | No             | No         | No         | No                  |
| Create/list/remove eligible worktrees                | No          | Yes                 | No             | No         | No         | No                  |
| Write state.json or synchronize active status        | No          | Yes                 | No             | No         | No         | No                  |
| Edit authorized application/test files               | No          | No                  | Yes            | No         | No         | No                  |
| Independent review                                   | No          | No                  | No             | Yes        | No         | No                  |
| Run functional QA and collect evidence               | No          | No                  | Own tests only | Read only  | Yes        | No                  |
| Issue technical verdict                              | No          | No                  | No             | Review     | QA         | Final               |
| Commit or push Task branch                           | No          | Human authorization | No             | No         | No         | No                  |
| Same-Task merge into designated integration worktree | No          | No                  | No             | No         | No         | Human authorization |
| Cross-Task merge                                     | No          | Human authorization | No             | No         | No         | No                  |
| Deploy or touch operational installation             | No          | No                  | No             | No         | No         | No                  |
| Answer tool permission prompts (D7)                  | Human only (own prompts) | Coordinator, in scope only | Coordinator, in scope only | Coordinator, in scope only | Coordinator, in scope only | Human only |
| Approve gate prompts, change provider or model       | Human only  | Human only          | Human only     | Human only | Human only | Human only          |

The human may perform integration/deployment themselves; agents must not act without authorization specific to action, source/target ref, diff and environment. Commit, push and merge are independent approvals (a single explicit instruction may authorize multiple named actions). A PASS, earlier transcript, task authorization, or beginning another Task is not permission to integrate/deploy. Gate integration only in a designated isolated worktree, after an authorized commit; no modification of the main checkout. Merge conflicts affecting code return to Developer or user; no out-of-scope resolution. Orchestrator removes only clean, fully merged worktrees after verifying ancestry and user changes; no force removal. Deployment is separately governed by project section 41 and outside this harness.

**Permission routing (D7, user decision 2026-12-08).** Orchestrator, Developer, Reviewer and QA run automatically. The Coordinator answers their tool permission prompts, and only for actions inside the approved Task scope and the role's writable paths (section 6). Gate prompts and the Coordinator's own prompts go to the human. Commit, push, merge, deploy, cleanup, scope or cost changes and the third-return continuation remain human decisions and are not tool permission prompts. No role may use a bypass, yolo or auto-approval option, and no role may approve on behalf of the human.

## 5. Artifacts, layout and ownership

All new workflow artifacts use `.github/tasks/`. `{task}` is a safe, unique Task identifier (letters/digits/hyphens/dots; no path traversal). `{task_dir}` is `{task}` lowercased; identifiers are matched case-insensitively, and two Task ids that differ only by case are rejected.

**Path policy (D8, user decision 2026-12-09).** Relative paths and identifiers are always allowed in state, archives and reports. An absolute local path (POSIX, drive-letter or UNC) is accepted only where it is necessary and only inside an object `{"absolute_path": ..., "reason": "<non-empty reason>"}`. Personal paths (user home directories, user names in paths, UNC user shares) and secrets are refused whatever the reason. Refusals name the category and the JSON location, never the value. The check is structural: it tests each JSON string value of state and archives (not free text, not keys), so `file://`, `~/` and UNC forms count as absolute paths too. The reasoned object must contain exactly the keys `absolute_path` and `reason` (extra keys are refused), and the test also applies to the percent-decoded value, so a value such as `%2F...` is refused unless it is the `absolute_path` of a reasoned object. The repository is public on GitHub, so absolute paths are revealed only when necessary and justified (D16). Task evidence lives in `.github/tasks/task-<id>/evidence/`.

Layout rule (user instruction, 2026-12-08):

1. **Task artifacts** live in `.github/tasks/task-{task_dir}/` (example: Task `SMOKE-001` -> `task-smoke-001`). The directory holds the spec, plan, handoff, dev-report, review, qa, gate, questions files, `evidence/` and `context/<revision>/`.
2. **Wave subtasks** of a Wave or larger Task live in their own folder under the parent: `.github/tasks/wave-NN/NN-slug/`.
3. **Global control files** stay in `.github/tasks/`: `Roadmap.md`, `Orca-preflight.md`, `state.json`, `state.template.json`. The state file remains the single authoritative copy.
4. File names keep the `task-<ID>-<kind>.md` spelling so a file is self-identifying when copied.
5. **Historical flat files** (Waves 01–05.5, SMOKE-001, HARNESS-RUNTIME-001, HARNESS-HARDENING) are not moved or rewritten. Tooling reads them as legacy and never writes them. A historical file the user deleted (such as the HARNESS-HARDENING reports removed in `ed18108`) is not restored, and tests that depended on it use hermetic fixtures.
6. **Bootstrapping exception:** a Task's own spec and plan may stay flat until the guard supports the layout; the Orchestrator migrates them after Gate PASS. HARNESS-RUNTIME-002 step reports also use the flat path `.github/tasks/task-HARNESS-RUNTIME-002-dev-report.md` for this reason.

| File                              | Location                                 | Owner / content                                                                                  |
| --------------------------------- | ---------------------------------------- | ------------------------------------------------------------------------------------------------ |
| Roadmap.md                        | `.github/tasks/`                         | User-authorized workflow changes only                                                            |
| task-{task}-spec.md               | `.github/tasks/task-{task_dir}/`         | Coordinator/user: goal, allowed files, exclusions, acceptance criteria, Wave link                |
| task-{task}-plan.md               | `.github/tasks/task-{task_dir}/`         | Coordinator: plan, dependencies, approved provider decisions, returns, human approvals, admission record |
| task-{task}-handoff.md            | `.github/tasks/task-{task_dir}/`         | Orchestrator: exact worktree, base branch/SHA, role, scope, criteria, skill links, test commands |
| task-{task}-dev-report.md         | `.github/tasks/task-{task_dir}/`         | Developer: diff, tests, limitations                                                              |
| task-{task}-review.md             | `.github/tasks/task-{task_dir}/`         | Reviewer authors; Orchestrator captures output verbatim because Reviewer is read-only            |
| task-{task}-qa.md                 | `.github/tasks/task-{task_dir}/`         | QA: tests, findings, criterion outcomes                                                          |
| task-{task}-gate.md               | `.github/tasks/task-{task_dir}/`         | Gate: verdict and reasons                                                                        |
| task-{task}-questions.md          | `.github/tasks/task-{task_dir}/`         | Asking worker; read-only workers return payload for Orchestrator to append                       |
| evidence/task-{task}-\*           | `.github/tasks/task-{task_dir}/evidence/` | QA; Developer only when Task explicitly permits, sanitized logs/fixtures                        |
| context/<revision>/               | `.github/tasks/task-{task_dir}/context/` | Orchestrator only: immutable snapshot of spec, plan, handoff and manifest                        |
| state.json                        | `.github/tasks/`                         | Orchestrator alone; created on first active Task from [state template](state.template.json)     |

Orchestrator maintains one authoritative state file in the designated control worktree. Do not create competing copies in subtasks or merge stale state files. State events include context revision hashes and synchronization/incident/decision payloads; only Orchestrator persists these. State tracks base and worktrees, stage/status, current worker, return count, questions, human approvals and event history. Read and validate JSON before use; write via `json.dump` into a temporary sibling, validate via `json.load`, then atomically replace it. Validate the exact safe relative Task identifier and paths. Store no secrets. The current migration does not initialize live state.

**Reviewer report capture (Method A).** Reviewer is a read-only terminal TUI and its final report is the authored review. Capture proceeds as follows:

1. The Coordinator confirms completion (`orca terminal wait --for tui-idle` and the expected report) but does not use terminal excerpts as the report.
2. The Orchestrator reads the report from the provider's own session record for that terminal and checks it against that record's hash. A truncated or partial transcript is rejected.
3. The Orchestrator scans the captured text for personal absolute paths and secrets (section 8). A leak blocks capture; Reviewer must supply a clean replacement. Authored text is never edited silently.
4. The Orchestrator writes the text verbatim to `task-{task}-review.md`, records its SHA-256 in the state event, and the Coordinator reads the file, not the transcript.

Full-message delivery without truncation is not yet proven (probe O5 is open; see the guide). Rejection of truncated-transcript markers is not automated (D17: accepted as NOT RUN for HARNESS-RUNTIME-002, and a follow-up Task builds the capture tool), so the session-record hash check stays the only accepted capture route until it is. Coordinator and Orchestrator use reports and evidence, not raw transcript archives.

## 6. Questions and escalation

If a worker cannot proceed, record in the questions file: unique id, role/stage, question, options and impact, blocked work, progress/evidence. Return last line `BLOCKED: <id>` and stop; never wait for typed input in a noninteractive context. Under Method A a terminal worker that needs a decision stops at its question and the Coordinator answers or escalates. Reviewer instead returns the full question in its read-only final report and Orchestrator appends it, preserving author and id. The Coordinator answers technical questions within approved scope and records the response.

**Permission prompts (D7).** The Coordinator answers the tool permission prompts of Orchestrator, Developer, Reviewer and QA only when the action lies inside the approved Task scope and the role's writable paths. It denies anything outside them, any bypass or auto-approval option, any model or provider change, and any integration action. A prompt it cannot judge is escalated to the human, not guessed. Gate prompts and the Coordinator's own prompts go to the human. Every Coordinator answer is recorded (prompt, decision, reason) for the Orchestrator to persist.

Only the human can authorize model or provider changes, costs, scope or criteria changes, commits, pushes, merges, deployment and the third-return continuation. These are decisions, not tool permission prompts. A host without a working human approval channel must deny or stop pending permissions; no automatic acceptance and no timeout approval. After an answer, Orchestrator records the decision and the Coordinator resumes the same stage.

## 7. Legacy guidance retained

The legacy files are historical reference, not launchable roles:

- [Coordinator](../agents/coordinator.agent.md) and [Delegate Coordinator](../agents/delegate-coordinator.agent.md): scope, preflight, human gate, status synchronization and truthful reporting. Delegate routing is retired.
- [Sol](../agents/sol.agent.md): architectural analysis, minimal plan, acceptance criteria, dependency and compatibility risk -> Coordinator.
- [Terra](../agents/terra.agent.md): minimal implementation, focused tests, bounded diagnostic attempts, preservation of public contracts -> Developer.
- [Luna](../agents/luna.agent.md): independent diff audit -> Reviewer; functional/regression testing -> QA; evidence-based verdict -> Gate.
- Preserve the legacy finding fields severity, file/location, problem, impact, recommendation. Replace automatic AGENT_RESULT handoffs and the old Luna-only formal review count with the sequential workflow and shared returns above.
- Retain validation, branch and isolation safeguards, project skills, [repository linting guide](../../README-LINTING.md) and the technical project/MVP rules.

## 8. CLI, launch and admission preflight

Run from the exact designated Git worktree. Use the locally installed Orca executable (refresh PATH or resolve the actual executable; do not install a different binary). `git worktree add -b <approved-branch> <safe-path> <verified-base>` creates isolated worktrees; check status, worktree inventory, base SHA, remote, branch existence and destination first. Do not checkout/change the original worktree. Do not copy .env, credentials, runtime-data, node_modules or live volumes.

- `orca.yaml` is the native filename used by Orca 1.4.291; the requested `orca.yml` is a byte-identical repository alias. The validator checks both. Project and agent fields are repository metadata, not sandbox enforcement or native Orca agent registration.
- `python tools/scripts/validate_agents.py`: static TOML/YAML, declared scope, `[invocation.orca]` contract, links and flow. `--ready` additionally exits 2 / BLOCKED for the unverified runtime adapter. Requires Python 3.11+ and PyYAML.
- `python tools/scripts/cli_map.py check <cli>`, `capture <cli>`, `guide <cli>`, `best <cli> <category>`: version/help discovery (capture/guide write only generated maps under docs/harness/cli-map). Run for claude, codex and agy. Recheck installed flags and versions before each Task; a CLI map is evidence for the version it records.
- `orca agent installed --json`, `orca agent models --agent <id> --json`, and `agy models`: confirm requested exact IDs and effort for each role in the Task. A role whose model or effort is absent is BLOCKED; do not substitute.
- **Launch remains closed in the repository.** Every TOML keeps `launch_enabled = false`. The harness guard has no launch path (`launch-check` stays closed) and `--ready` exits 2. The Method A argv templates in `[invocation.orca]` are operated by the Coordinator through `orca terminal create`, only after the admission preflight below. The TOML `candidate_command` arrays remain disabled Method B examples. Never fall back to direct CLI execution. An Orca `worker-start` success is not effective sandbox or human-channel proof, and Structured Chat is limited to probes. See the [hardening contract](../../docs/harness/hardening.md) for installed-version findings, observable permission prerequisites, privacy checks and immutable context synchronization.
- **Admission preflight (per Task, before the first dispatch):** a human admission record exists for this Task, its roles and their exact models and efforts, tier `SUPERVISED_FUNCTIONAL`, isolation `UNCERTIFIED`; the Task context snapshot is current and validated by the guard; the detective write-check (`snapshot` and `verify-writes`) is available for each dispatch; and no other worker holds the slot. A record for one Task never admits another.
- Before any worker dispatch, validate receiving-worktree-relative input paths and evidence existence with the guard; bind the three context artifacts to a current SHA-256 manifest. Do not use mutable legacy copies. Canonical spec/plan are Coordinator-owned and handoff is Orchestrator-owned in control; only Orchestrator replicates immutable Task context revisions. The guard never writes state. Orchestrator alone records emitted incident/decision/revision events in the single control state file.
- **Detective write-check:** after every worker, the Orchestrator compares the before/after hash tree of the task and control roots, and only those roots, with the role's allowlist and flags state, governance and unauthorized writes inside them. Writes outside the inspected roots are not covered by this check; they are handled by human supervision and by the native sandbox where one exists. The check is labelled detective in every report and does not prevent a write.
- Scan new reports/logs for personal paths and secrets before capture/versioning. Reviewer output containing leaks blocks verbatim capture until Reviewer supplies a clean replacement. Historical SMOKE-001 artifacts remain unchanged and are not claimed sanitized.
- Coordinator verifies, before each dispatch: no other worker holds the slot; state and worktree match; the exact argv and native flags of the role's `[invocation.orca]` are the approved ones with no bypass flags; and the admission preflight passes. Never dispatch by model default, run remote agents, or silently recycle a failed start.

## 9. Evidence and completion

Reports list exact commands/workdirs, changed files, acceptance criteria, PASS/FAIL/BLOCKED/NOT RUN, regressions, and sanitized evidence. QA rates review reservations confirmed, not reproduced or not tested. Gate approves only if every required criterion has evidence, no blocking finding remains, and metadata and diff agree. Any unexecuted required check stays blocked. Technical approval means READY_FOR_COMMIT, not integrated. Recheck branch, scope, diff (including untracked files and staged changes), status and approvals immediately before each authorized integration step.
