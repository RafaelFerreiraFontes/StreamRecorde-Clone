# StreamRecorder Clone — Orca workflow Roadmap

Authority for agent roles, permissions, sequencing and Task protocols. This migration is based on the private [Treasure-Hunters-PixelFrog workflow](https://github.com/RafaelFerreiraFontes/Treasure-Hunters-PixelFrog/tree/master), including AGENTS.md, CLAUDE.md, orca.yaml, the six agent TOMLs, Roadmap.md and validation scripts. Its Godot-specific instructions are replaced by StreamRecorder's technical contracts.

## 1. Scope and authority

Read [AGENTS.md](../../AGENTS.md), [project instructions](../instructions/project.instructions.md) and [MVP instructions](../instructions/mvp.instructions.md). This document replaces conflicting **workflow** provisions (project sections 39–40, legacy agent routing in section 41 and MVP workflow references), not technical architecture, test quality, environment separation or human authorization gates. The TOMLs define provider, model, invocation and the allowed scope for each role; discrepancies between them and this Roadmap block launch until resolved.

Preserve the existing Wave 01–05.5 task directories and reports. [Project status](../../PROJECT-STATUS.md) records historical outcomes and current/planned distinctions; verify stale implementation or merge claims against actual Git and code. Wave 05.5 is integrated at base `73b144b`; Wave 06 (Redis/BullMQ + Recording Jobs) remains planned and requires a separate Task. No notebook or operational installation access is part of this workflow.

## 2. Agents and lifetime

| Role         | Provider/model                  | Effort | Lifetime                         |
| ------------ | ------------------------------- | ------ | -------------------------------- |
| Coordinator  | Claude Code / claude-sonnet-5-5 | high   | Interactive, continuous; no slot |
| Orchestrator | Codex / gpt-6.2-sol             | medium | On demand; one slot until exit   |
| Developer    | Claude Code / claude-haiku-5-5  | medium | Single turn, worktree            |
| Reviewer     | Codex / gpt-6.1-terra           | high   | Single turn, read-only           |
| QA           | Antigravity / gemini-4-neon     | low    | Single turn, isolated tests      |
| Gate         | Antigravity / gemini-4-hydrogen | low    | Single turn, technical decision  |

Models are fixed to the user's choices. A missing model, quota, provider outage or unsupported execution mode is BLOCKED; do not fall back to another model or provider. On 2026-12-05 the user authorized Gemini 4 Neon for the more critical QA work at low reasoning effort and Gemini 4 Hydrogen for Gate's simpler technical verdict at low effort, replacing the unavailable Gemini 3.8 Flash. Both model families and low-effort variants were verified in the local Orca and agy catalogs. For direct agy invocation use `gemini-4-neon-low` for QA and `gemini-4-hydrogen-low` for Gate. All six roles are enabled; launch still requires the preflight checks below.

The Coordinator takes direction while workers run, records it in the plan and applies it at the next handoff unless the user requests interruption. Workers do not dispatch other workers; Orchestrator handles worktree and state operations when the current slot is free. No parallel workers, including report persistence/cleanup operations.

## 3. Sequential execution and Task status

```text
Coordinator -> Orchestrator (preflight, worktree, handoff)
            -> Developer -> Reviewer -> QA -> Gate
            -> user-approve (technical PASS; wait for human)
            -> separately authorized integration -> Orchestrator cleanup -> Coordinator closure
```

Orchestrator persists state between steps, then releases the slot. Developer executes focused and required objective validation before Reviewer; Reviewer checks the validation results and diff independently. QA verifies actual behavior and runs remaining required tests. Gate checks evidence, resolves QA-confirmed nonblocking findings, and issues a technical verdict. Gate never substitutes for human approval.

- Reviewer blocking findings, QA in-scope failures and Gate fixing return to Developer. Increment the same Task-level return counter exactly once per returned verdict; on the third return set `coordinator-review` and escalate to the user **before** launching another correction. No reset on replan, worker restart or role change. A human-authorized continuation must be recorded explicitly.
- Gate replan goes to Coordinator; revise only affected scope. Scope/criterion changes require the user's approval. All corrections pass through Developer, Reviewer, QA and Gate again.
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
| Approve tool permissions / change provider           | Human only  | Human only          | Human only     | Human only | Human only | Human only          |

The human may perform integration/deployment themselves; agents must not act without authorization specific to action, source/target ref, diff and environment. Commit, push and merge are independent approvals (a single explicit instruction may authorize multiple named actions). A PASS, earlier transcript, task authorization, or beginning another Task is not permission to integrate/deploy. Gate integration only in a designated isolated worktree, after an authorized commit; no modification of the main checkout. Merge conflicts affecting code return to Developer or user; no out-of-scope resolution. Orchestrator removes only clean, fully merged worktrees after verifying ancestry and user changes; no force removal. Deployment is separately governed by project section 41 and outside this harness.

## 5. Artifacts and ownership

All new workflow artifacts use `.github/tasks/`; retain existing Wave documentation conventions and link the active Task to its Wave when appropriate. `{task}` is a safe, unique Task identifier (letters/digits/hyphens/dots; no path traversal).

| File                      | Owner / content                                                                                  |
| ------------------------- | ------------------------------------------------------------------------------------------------ |
| Roadmap.md                | User-authorized workflow changes only                                                            |
| task-{task}-spec.md       | Coordinator/user: goal, allowed files, exclusions, acceptance criteria, Wave link                |
| task-{task}-plan.md       | Coordinator: plan, dependencies, approved provider decisions, returns, human approvals           |
| task-{task}-handoff.md    | Orchestrator: exact worktree, base branch/SHA, role, scope, criteria, skill links, test commands |
| task-{task}-dev-report.md | Developer: diff, tests, limitations                                                              |
| task-{task}-review.md     | Reviewer authors; Orchestrator captures output verbatim because Reviewer is read-only            |
| task-{task}-qa.md         | QA: tests, findings, criterion outcomes                                                          |
| task-{task}-gate.md       | Gate: verdict and reasons                                                                        |
| task-{task}-questions.md  | Asking worker; read-only workers return payload for Orchestrator to append                       |
| evidence/task-{task}-\*   | QA; Developer only when Task explicitly permits, sanitized logs/fixtures                         |
| state.json                | Orchestrator alone; created on first active Task from [state template](state.template.json)      |

Orchestrator maintains one authoritative state file in the designated control worktree. Do not create competing copies in subtasks or merge stale state files. State events include context revision hashes and synchronization/incident/decision payloads; only Orchestrator persists these. State tracks base and worktrees, stage/status, current worker, return count, questions, human approvals and event history. Read and validate JSON before use; write via `json.dump` into a temporary sibling, validate via `json.load`, then atomically replace it. Validate the exact safe relative Task identifier and paths. Store no secrets. The current migration does not initialize live state.

The handoff specifies where reports are collected. For Reviewer, the launcher captures stdout/final message into a task-scoped report outside the agent's write authority; Orchestrator transfers it verbatim (no substantive changes). A denied question write uses the same capture protocol; other denied report writes block the stage. Coordinator / Orchestrator use reports and evidence, not raw transcript archives.

## 6. Questions and escalation

If a worker cannot proceed, record in the questions file: unique id, role/stage, question, options and impact, blocked work, progress/evidence. Return last line `BLOCKED: <id>` and exit; never wait for typed input. Reviewer instead returns the full question in its read-only final output and Orchestrator appends it, preserving author and id. Coordinator answers technical questions within approved scope and records response. Only the human can authorize permission prompts, model/provider, costs, scope/criteria, commits, pushes, merges or deployment. A host without a human approval channel must deny/stop pending permissions; no automatic acceptance. After answer, Orchestrator records decision and Coordinator resumes the same stage. No automatic timeout approval.

## 7. Legacy guidance retained

The legacy files are historical reference, not launchable roles:

- [Coordinator](../agents/coordinator.agent.md) and [Delegate Coordinator](../agents/delegate-coordinator.agent.md): scope, preflight, human gate, status synchronization and truthful reporting. Delegate routing is retired.
- [Sol](../agents/sol.agent.md): architectural analysis, minimal plan, acceptance criteria, dependency and compatibility risk -> Coordinator.
- [Terra](../agents/terra.agent.md): minimal implementation, focused tests, bounded diagnostic attempts, preservation of public contracts -> Developer.
- [Luna](../agents/luna.agent.md): independent diff audit -> Reviewer; functional/regression testing -> QA; evidence-based verdict -> Gate.
- Preserve the legacy finding fields severity, file/location, problem, impact, recommendation. Replace automatic AGENT_RESULT handoffs and the old Luna-only formal review count with the sequential workflow and shared returns above.
- Retain validation, branch and isolation safeguards, project skills, [repository linting guide](../../README-LINTING.md) and the technical project/MVP rules.

## 8. CLI and launch preflight

Run from the exact designated Git worktree. Use the locally installed Orca executable (refresh PATH or resolve the actual executable; do not install a different binary). `git worktree add -b <approved-branch> <safe-path> <verified-base>` creates isolated worktrees; check status, worktree inventory, base SHA, remote, branch existence and destination first. Do not checkout/change the original worktree. Do not copy .env, credentials, runtime-data, node_modules or live volumes.

- `orca.yaml` is the native filename used by Orca 1.4.291; the requested `orca.yml` is a byte-identical repository alias. The validator checks both. Project and agent fields are repository metadata, not sandbox enforcement or native Orca agent registration.
- `python tools/scripts/validate_agents.py`: static TOML/YAML, declared scope, links and flow. `--ready` additionally exits 2 / BLOCKED for the unverified runtime adapter. Requires Python 3.11+ and PyYAML.
- `python tools/scripts/cli_map.py check <cli>`, `capture <cli>`, `guide <cli>`, `best <cli> <category>`: version/help discovery (capture/guide write only generated maps under docs/harness/cli-map). Run for claude, codex and agy. Recheck installed flags and versions before launch.
- `orca agent installed --json`, `orca agent models --agent <id> --json`, and `agy models`: confirm requested exact IDs and effort. No worker starts until all required roles are catalog-enabled and runtime-verified; use `BLOCKED` on absence. Check host permission behavior and a minimal user-authorized smoke turn before first actual Task. Catalog verification is not an end-to-end smoke test.
- **Post-SMOKE-001 override:** only the [harness guard](../../tools/scripts/harness_guard.py) is the repository launch entry point. All TOML candidate templates are disabled, including the unsupported direct Codex Orchestrator/Reviewer exec templates. No verified runtime adapter exists: real execution is BLOCKED. Orca worker-start success is not effective sandbox or human-channel proof. Never fall back to direct CLI execution. See the [hardening contract](../../docs/harness/hardening.md) for installed-version findings, observable permission prerequisites, privacy checks and immutable context synchronization.
- Before any future worker dispatch, validate receiving-worktree-relative input paths and evidence existence with the guard; bind the three context artifacts to a current SHA-256 manifest. Do not use mutable legacy copies. Canonical spec/plan are Coordinator-owned and handoff is Orchestrator-owned in control; only Orchestrator replicates immutable Task context revisions. The guard never writes state. Orchestrator alone records emitted incident/decision/revision events in the single control state file.
- Scan new reports/logs for personal paths and secrets before capture/versioning. Reviewer output containing leaks blocks verbatim capture until Reviewer supplies a clean replacement. Historical SMOKE-001 artifacts remain unchanged and are not claimed sanitized.
- Coordinator verifies no other worker holds the slot, state and worktree match, exact command/permissions are safe and every required role is ready. Never dispatch by model default, run remote agents, or silently recycle a failed start.

## 9. Evidence and completion

Reports list exact commands/workdirs, changed files, acceptance criteria, PASS/FAIL/BLOCKED/NOT RUN, regressions, and sanitized evidence. QA rates review reservations confirmed, not reproduced or not tested. Gate approves only if every required criterion has evidence, no blocking finding remains, and metadata and diff agree. Any unexecuted required check stays blocked. Technical approval means READY_FOR_COMMIT, not integrated. Recheck branch, scope, diff (including untracked files and staged changes), status and approvals immediately before each authorized integration step.
