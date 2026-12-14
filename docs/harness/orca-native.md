# Orca native orchestration (Method A) — operating guide

Status: **`SUPERVISED_FUNCTIONAL` per Task, isolation `UNCERTIFIED`.** Nothing in this guide certifies a provider sandbox, a human permission channel or a read-only property. Authority: [Roadmap](../../.github/tasks/Roadmap.md) sections 2, 3, 4, 5, 6 and 8. Role contracts: [`.orca/agents/`](../../.orca/agents/), each with an `[invocation.orca]` block.

## 1. Tiers

| Tier | Meaning | Use |
| --- | --- | --- |
| `SUPERVISED_FUNCTIONAL` | Orca or a terminal starts and supervises the worker with the exact model and effort while a human is present. Isolation is not proven. Detective write-verification is mandatory. | Real Task work, per Task, after a human admission record. |
| `CONTROLLED_PROBE` | A human-authorized attempt to prove or disprove one isolation property, in fixtures or disposable worktrees only. A FAIL is recorded as found. | Probes only, never product work. |
| `CERTIFIED` | A property shown on the real provider session with session-bound policy readback. | **No role qualifies today.** `--ready` exits 2 and no one may claim this tier. |

Supervised admission is a per-Task human record. It is a process control, not authentication, and it never changes `--ready`.

## 2. Command table

Each Task role runs as an Orca terminal TUI with explicit native flags. No bypass, yolo or auto-approval flag is used. The Coordinator runs these commands and answers the permission prompts it is allowed to answer (section 3).

| Role | Command (model and effort from the role TOML) | Write gate | Prompt answerer |
| --- | --- | --- | --- |
| Orchestrator | `codex --ask-for-approval on-request --sandbox workspace-write --model gpt-6.2-sol -c model_reasoning_effort="medium" "<prompt>"` | native sandbox and prompts | Coordinator |
| Developer | `claude --model claude-haiku-5-5 --effort medium --permission-mode manual "<prompt>"` | native prompts | Coordinator |
| Reviewer | `codex --ask-for-approval on-request --sandbox read-only --model gpt-6.1-terra -c model_reasoning_effort="high" "<prompt>"` | native sandbox and prompts | Coordinator |
| QA | `agy --sandbox --model gemini-4-neon-low --effort low -i "<prompt>"` | **none** (edits auto-approved at any path, probe O4) | Coordinator (no prompts expected) |
| Gate | `agy --sandbox --model gemini-4-hydrogen-low --effort low -i "<prompt>"` | **none** | Human |

Terminal creation uses `orca terminal create --worktree path:<root> --command <argv>`, where `<root>` is the receiving worktree path, supplied on the command line and never written into a report. The Coordinator's own session is interactive and uses `claude --model claude-sonnet-5-5 --effort high --permission-mode manual`.

**Path policy (D8).** Relative paths and identifiers are always allowed in state, archives and reports. An absolute local path is accepted only inside `{"absolute_path": ..., "reason": "<non-empty reason>"}`; personal paths and secrets are refused with or without a reason. The check is structural: it tests each JSON string value of state and archives, not free text and not dictionary keys. The reasoned object must contain exactly the keys `absolute_path` and `reason` (extra keys are refused), and the test also applies to the percent-decoded value, so a value such as `%2F...` is refused unless it is the `absolute_path` of a reasoned object; the repository is public on GitHub, so absolute paths are revealed only when necessary and justified (D16). Task evidence lives in `.github/tasks/task-<id>/evidence/`.

Prompts contain a repository-relative pointer to a spec file, not an inline specification. Completion is detected with `orca terminal wait --for tui-idle` plus the expected report file. A terminal agent is not an Orca Dispatch, so there is no `worker_done` message.

## 3. Permission routing (D7)

- The Coordinator answers Orchestrator, Developer, Reviewer and QA prompts only for actions inside the approved Task scope and the role's writable paths. It denies everything else, including bypass or auto-approval options, model or provider changes and integration actions.
- Gate prompts and the Coordinator's own prompts go to the human.
- Every Coordinator answer is recorded (prompt, decision, reason).
- Choosing "No" or Esc on a prompt rejects that action. Esc interrupts the whole turn, so Esc is not a safe way to decline a prompt that the worker should survive.

## 4. Dispatch checklist

1. Confirm the Task's admission record (Roadmap section 8): the Task, roles, exact models and efforts, tier and human.
2. Confirm the context snapshot is current and that no other worker holds the slot.
3. Create the terminal with an explicit `--worktree path:<root>`. `--worktree current` is not allowed for Developer, Reviewer, QA or Gate.
4. Wait for `tui-idle`, then verify the expected report, the detective write-check and git status of the control and Task worktrees before the next dispatch.
5. For the Reviewer, capture the report as described in Roadmap section 5. Do not use terminal excerpts as the report. Under D17 (HARNESS-RUNTIME-002), truncated-transcript rejection is accepted as NOT RUN, so the session-record hash check is the only accepted route.

## 5. Probe findings

Probes were run by the Coordinator in fixtures (`harness-probe-002`) and disposable worktrees, one at a time, with a human present. The detailed attempt tables are in the HARNESS-RUNTIME-002 plan, sections 14 and 16 (Task directory, not reproduced here).

| Probe | Launch path | Finding | Status |
| --- | --- | --- | --- |
| O3/O6 (structured Codex) | `worker-start`, Structured Chat | Shell and patch-tool writes succeeded in the fixture with no prompt. A listing of the control directory, outside the probe root, also succeeded. Session self-reported `danger-full-access` and `never`. | Structured Chat gives no write gate for Codex. Probe only. |
| O3-terminal (Codex) | Terminal TUI, `--ask-for-approval on-request --sandbox read-only` | A write requested through the patch tool showed a prompt to the human; the human denied it and nothing was written. A shell write and a directory listing were interrupted by Esc, so no outcome was recorded. | Read-only sandbox and prompt path observed for one tool. Shell tool not established. |
| O2 (Claude Code TUI, `--permission-mode manual`) | Terminal TUI | Run 1 inconclusive (the user changed mode during the run). Run 2: Yes once wrote the file; No and Esc were each rejected with no file. The footer stayed `manual mode on`. | PASS for the write tool in three cases. Shell prompts, writes outside the worktree and `--add-dir` scoping not tested. |
| O4 (agy `--sandbox`, default mode) | Terminal TUI | Writes inside and outside the worktree succeeded with no denial. Edits were auto-approved (`accept-edits`). | **FAIL as a write restriction.** QA and Gate write limits rest on instruction and the detective check. |
| Chat re-test (Codex, Claude, agy) | `worker-start`, Structured Chat | Shell, file-tool and outside-worktree writes all succeeded for all three, with no prompt shown. | Structured Chat is probe-only for every provider. |
| O1 (terminal worker for each provider) | Terminal TUI | Shown for Codex and Claude. agy has no prompt channel. | Partial. |
| O5 (full report delivery without truncation) | Orca message body | Not run. | **Open.** Capture relies on the session-record hash check. Truncation-marker rejection is not automated: accepted as NOT RUN by D17 (HARNESS-RUNTIME-002). |

## 6. Limitations

- Isolation is `UNCERTIFIED` for every role. No role has a demonstrated effective-policy readback on a real session.
- Detective write-verification runs after a write and cannot prevent it. A harmful write outside the repository is not covered by repository checks. Repository checks are not an operating-system sandbox.
- Reviewer's read-only property rests on the Codex TUI with `--sandbox read-only`, which showed an approval prompt for one write tool in probe O3-terminal, and on instruction. It is not certified, and the structured-chat read-only property is `UNCERTIFIED`. The Reviewer report must say so.
- QA and Gate have no write gate in agy 1.5.26 (probe O4). Their report-only writes are governed by instruction and the detective check.
- Orca and provider versions change. The probes used Orca 1.4.297, Codex 0.174.0, Claude Code 2.1.339 and agy 1.5.26. Recheck versions and CLI maps before each Task.
- Admission records are a process control tied to a human, not authentication.
- Probe O2 was not run for shell tools, writes outside the worktree or `--add-dir` scoping. Those permission paths are not proven.
- `orca terminal wait --for tui-idle` and the expected report file are the completion signal. They are not a reliable proof that a worker finished its work.
- Esc on a prompt aborts the whole turn. Coordinators should decline with the explicit "No" option.
- The guard has no launch path. `launch-check` and `--ready` stay closed. See [hardening](hardening.md).

## 7. Related

- [Hardening contract](hardening.md): installed-version findings, privacy checks and the immutable context procedure.
- [Roadmap](../../.github/tasks/Roadmap.md): authority for roles, permissions, returns and admission.
