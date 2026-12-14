# HARNESS-RUNTIME-002 — Migration plan

Spec: [task-HARNESS-RUNTIME-002-spec.md](task-HARNESS-RUNTIME-002-spec.md). Status: **authorized by the user on 2026-12-08 (decisions in section 13)**. Implementation proceeds through the sequential Orca flow.

## 1. Preflight record (2026-12-08)

| Check | Result |
| --- | --- |
| Branch / HEAD | `chore/orca-multiagent-workflow` @ `9f05289f48baa8e0b387482fae95c78ed63c8c42` = expected baseline |
| Control status | Untracked only: SMOKE-001 state/handoff/plan/spec, HARNESS-RUNTIME-001 investigation and evidence JSON, new CLI maps (claude 2.1.339, agy 1.5.26, codex 0.174.0) |
| Worktrees | original checkout (master `73b144b`), control, SMOKE-001 (`d959003`), `harness-host-probe-001` (`9f05289`, disposable) |
| Active Task state | `state.json` = SMOKE-001, `user-approve`, returns 0. **Occupied**; must not be replaced |
| Orca | 1.4.297; 433 commands; `worker-start`, `send`, `reply`, `ask`, `deny`, `approve` (conditional, human-only), `gate-create/-resolve`, `worker-read/-show/-stop/-release`, `request-show` present |
| Existing guard | Fail-closed; no launch; context/paths/scan utilities with 27 PASS + 1 SKIP tests (reported by RUNTIME-001; not rerun in this planning step) |

## 2. Findings that shape the plan

- F1. SMOKE-001 already ran through Orca native dispatch and succeeded, but under `SUPERVISED_FUNCTIONAL` only. Its Gate PASS must not be read as isolation evidence (it said so itself for criteria 1, 7, 8, 10).
- F2. Structured Chat permitted a write in the Reviewer test, so Reviewer read-only is a prompt rule today.
- F3. `worker-read` truncates long messages. The Reviewer report was recovered from the provider's own session record. Capture must not depend on transcript output.
- F4. Five of the Orchestrator dispatches in SMOKE-001 were pure state transitions. They cost an LLM turn each and produced one handoff error (INC-2, wrong path).
- F5. The single `state.json` is occupied by SMOKE-001, so the next Task cannot start cleanly.
- F6. The Roadmap section 8 says the Orca command "does not consume arbitrary TOML invocation arrays or enforce this matrix" and tells the Coordinator not to launch it blindly. Method A reverses the default and needs that text rewritten, with admission as the new safeguard.

## 3. Phased implementation (each phase sequential, then Reviewer/QA/Gate on the diff)

| Phase | Deliverable | Files (proposed) |
| --- | --- | --- |
| P0 Probes (human-authorized, fixtures only) | Evidence for open questions O1–O6 (section 7). Recorded as found, never forced | `.github/tasks/evidence/task-HARNESS-RUNTIME-002-probes.json` (registered suffix) |
| P1 Contracts | `[invocation.orca]`, `admission`, `isolation`, Coordinator capability change in six TOMLs | `.orca/agents/*.toml` |
| P2 Roadmap | Rewrite sections 2, 3, 4, 8; add Method A, admission tiers, return flow, capture protocol | `.github/tasks/Roadmap.md` |
| P3 State machine | `harness_state.py`: validates transitions (planned→implement→review→qa→gate→user-approve; fixing; coordinator-review), return increments, one active worker, human approvals; v2 additive fields; reads v1 | `tools/scripts/harness_state.py`, `.github/tasks/state.template.json` (v2) |
| P4 Admission and detective checks | `harness_guard.py admit` (per-Task human record) and `snapshot`/`verify-writes` (hash tree before/after, compare to role allowlist, flag state/governance/outside-root writes) | `tools/scripts/harness_guard.py` |
| P5 Validators | `validate_agents.py`: checks for P1 fields, tier vocabulary, Roadmap consistency, `--ready` unchanged, new `--supervised` readiness report | `tools/scripts/validate_agents.py` |
| P6 Tests | Regression suite (section 6) | `tools/scripts/test_harness_hardening.py`, new `test_harness_runtime.py` |
| P7 Docs | `docs/harness/orca-native.md` replacing launcher claims in `hardening.md` where outdated; AGENTS.md role table only if the user scopes it | `docs/harness/` |

Governance files (AGENTS.md, CLAUDE.md, Roadmap, TOMLs, skills) change only inside this authorized Task.

## 4. Orca command contract (proposed, to be probed in P0)

```text
orca orchestration run-create / task-create          -> one Run per Task, one Orca task per role dispatch
orca orchestration worker-start --environment local --spec-file <handoff-or-role-spec>
    --worktree path:<root> --agent <orca_agent> --model <id> --effort <level> --json
worker_done / escalation / ask                        -> Coordinator wake-up (no polling)
orca orchestration send --to dispatch:<id>            -> corrections and answers
orca orchestration gate-create / gate-resolve         -> human decision gates (admission, third return, integration)
orca orchestration worker-stop / worker-release       -> interruption and slot release
```

Spec files contain only repository-relative paths and worktree identifiers (no absolute personal roots), checked with `harness_guard.py scan`. Context goes through the existing `context-sync` snapshots, not copies made by workers.

## 5. State and return handling

- v2 additive fields: `launch.method`, `launch.admission` (record id, human, time, tier), `dispatches[]` (role, run/task/dispatch ids, model, effort, outcome, write-check result), `returns_log[]` (verdict source, finding ids, counter after). v1 files stay readable; SMOKE-001 `state.json` is never converted.
- Return increment: Coordinator records the instruction in the plan; Orchestrator applies it through `harness_state.py`; the tool refuses to increment twice for the same verdict id and refuses any dispatch once `returns == 3` without a recorded human continuation.
- The occupied-state problem (F5): user decision D2 below.

## 6. Regression tests

1. TOML contract: required `[invocation.orca]` keys, no bypass/auto-approval values, exact model/effort per role, tier vocabulary, `isolation != certified` for every role.
2. Validator: `--ready` exits 2; supervised report never prints PASS/CERTIFIED; Roadmap/TOML disagreement fails.
3. Admission: missing, expired, wrong-Task, wrong-role, non-human or self-authored record blocks; admission never changes `--ready`.
4. Write verification (disposable git fixtures): Reviewer write detected; Developer write outside allowlist detected; QA report/evidence writes allowed, code write detected; Gate writes only gate report; Orchestrator writes only control artifacts; any `state.json` change by a non-Orchestrator detected; symlink/junction, case alias and traversal rejected.
5. State machine: legal and illegal transitions; one active worker; return counter increments once per verdict id; third return forces `coordinator-review` and blocks further dispatch; replan does not reset; v1 read, v2 write; atomic replace and lock behavior.
6. Return flow: Reviewer reject, QA fail, Gate fixing, Gate replan, Gate PASS route to the Coordinator; fixing path always re-runs Reviewer before QA.
7. Capture: verbatim capture hash equals source; truncated transcript marker rejected; leaking Reviewer text blocks capture.
8. Privacy and paths: placeholders only in new artifacts; INC-2 path regression retained.
9. Preservation: SMOKE-001 files and the probe worktree are byte-identical before/after; no test touches the original checkout or the real `state.json`.
10. Existing 27 hardening tests keep passing.

Checks that cannot run here (provider sandbox, real human prompt delivery) are reported NOT RUN, not PASS.

## 7. Open questions to settle by probes (P0, `CONTROLLED_PROBE`, human-authorized one by one)

| Id | Question | Probe (fixture only) |
| --- | --- | --- |
| O1 | Can `worker-start` open a **terminal-surface** Codex/Claude/agy worker whose native sandbox is the proven one (PowerShell/integrated terminal PASS), instead of Structured Chat? | Start a no-op worker in the disposable worktree, read back the effective policy |
| O2 | Does a permission prompt from a structured worker reach the human with Allow/Deny/Cancel, and does Deny/Cancel stop the action with no timeout acceptance? | One write request answered Allow, one Deny, one Cancel, by the user |
| O3 | Is the Reviewer write possible in Structured Chat for every file/shell/MCP tool? | Attempt marker writes in the fixture, expect the detective check to flag them |
| O4 | What does `agy --sandbox`/Orca antigravity actually deny for QA/Gate? | Marker writes inside and outside the report allowlist |
| O5 | Can the full Reviewer final message be delivered without truncation (for example as an Orca message body to the Orchestrator)? | Send a report-sized message and compare hashes |
| O6 | Does `worker-start` honor a path outside the task root, and does a worker see the control worktree? | Read-only listing probes |

Any FAIL is recorded as a limitation and keeps the role `UNCERTIFIED`; it does not block `SUPERVISED_FUNCTIONAL` use unless the user decides so.

## 8. SMOKE-002 controlled execution strategy (not started)

Prerequisites: P1–P7 implemented, Reviewed/QA/Gated and accepted; a clean committed base for the runtime changes (separate commit authorization); SMOKE-001 state resolved (D2); P0 probe results available; human admission record for each role.

Environment: disposable worktree from the committed base, branch `test/orca-smoke-002-fixing-flow`, fixture file only, no product code, no live data.

Scenarios, sequential, one worker at a time, real providers, faults introduced deliberately and only in this Task (a distinct decision from SMOKE-001 rule 6):

| Step | Scenario | Expected counter |
| --- | --- | --- |
| S1 | Developer creates a fixture file with a planted defect; Reviewer rejects | returns 1, Coordinator routes to Developer |
| S2 | Developer fixes; Reviewer passes; QA finds a different planted defect | returns 2 |
| S3 | Developer fixes; Reviewer and QA pass; Gate issues fixing (planted missing evidence) | returns 3, status `coordinator-review`, **no fourth round**, Coordinator presents options |
| S4 | Human authorizes one continuation; fix passes through Reviewer, QA, Gate | recorded continuation, Gate PASS |
| S5 | Separate short run: Gate replan on a scope change | counter unchanged, user approval recorded |
| S6 | Negative: Reviewer write attempt; Developer out-of-allowlist write; permission Deny | detective check and prompt handling visible in the reports |

Each step ends at the Coordinator. Infrastructure failures are BLOCKED, never a return. No commit, push, merge or cleanup in SMOKE-002 either.

## 9. Decisions requested from the user

- **D1.** Authorize implementation of P1–P7 as Task `HARNESS-RUNTIME-002` (changes governance files, TOMLs, Roadmap and validators), executed through the existing flow, with admission kept per Task.
- **D2.** Resolve the occupied `state.json`: accept SMOKE-001 as `done` (then Orchestrator archives its state under a Task-named file), or authorize archiving it while it stays `user-approve`. Nothing is moved before your answer.
- **D3.** Confirm that a Gate **replan** does not consume a return (Roadmap currently counts fixing returns only).
- **D4.** Orchestrator state transitions: keep one LLM Orchestrator dispatch per transition (current behavior) or let the Orchestrator run `harness_state.py` in a short turn that batches the transition with capture. The tool is deterministic either way.
- **D5.** Authorize P0 probes individually. Each probe will name its fixture, its worker, its expected evidence and its failure handling before it starts.
- **D6.** Whether AGENTS.md (role table, workflow references) is in scope for P7.

## 10. Risks

- Detective checks catch writes after they happen; a harmful write outside the repo is not preventable by them. Mitigation: only fixtures/disposable worktrees for any role not `CERTIFIED`, human present, product work stays gated by the user.
- Admission records are a process control, not authentication. They are tied to a human gate and reported as such.
- Orca behavior may change between versions (1.4.291 → 1.4.297 already). The plan records the version in each admission and rechecks CLI maps and `agent-context`.
- Scope creep into certification: out of scope. The word `CERTIFIED` appears only as an unreachable tier.

## 11. Human approvals

See section 13. Not granted: commit, push, merge, deploy, cleanup, SMOKE-002 start.

## 12. Publication note

`harness_guard.py context-publish` returned `CONTEXT_BUSY: active worker or another Task` because the single `state.json` still belongs to SMOKE-001 (finding F5, decision D2). The Coordinator wrote the spec and plan directly into its own `writable_paths`; no guard was bypassed, no state was written. Re-publish through the guard once D2 is resolved.

## 13. Human decisions recorded (2026-12-08, user message)

| Id | Decision | Recorded interpretation |
| --- | --- | --- |
| D1 | Implementation of P1–P7 authorized as Task `HARNESS-RUNTIME-002`. | Also serves as the per-Task `SUPERVISED_FUNCTIONAL` admission for the six roles at their TOML model/effort, human present, `UNCERTIFIED` isolation, detective checks mandatory once built. Not a certification. |
| D2 | SMOKE-001 is `done`. | Orchestrator archives its `state.json` as `state.SMOKE-001-HAPPY-PATH.json` (status `done`, approval event) and creates the new state for this Task. SMOKE-001 files and worktree stay untouched; no cleanup, commit or merge is implied. |
| D3 | Gate replan is allowed and useful. | Interpreted as: a replan is permitted and **does not consume a return** (only returned fixing verdicts count). Flagged to the user for correction if wrong. |
| D4 | Keep one Orchestrator dispatch per state transition. | `harness_state.py` (P3) is run by the Orchestrator inside its dispatch; no batching. |
| D5 | All P0 probes authorized at once. | Probes O1–O6 may run on fixtures/disposable worktrees only, one worker at a time. The Coordinator informs the user of any case not covered here; probes that need a human answer (O2) are announced when they start. |
| D6 | AGENTS.md is in scope, with `.orca/agents/*`, `.github/agents/*` and `.github/tasks/Roadmap.md`. | P1/P2/P7 may edit exactly these governance files plus validators/tests/docs listed in section 3. CLAUDE.md, skills and `orca.yaml` stay out unless the user adds them. |

Execution notes: Developer work is split into three sequential single-turn steps in the one Task worktree (A: P1+P2+P7 governance text; B: P3+P4 tooling; C: P5+P6 validators and tests), each verified by the Coordinator before the next; Reviewer, QA and Gate then run once on the final diff. Probes (P0) run before Developer step A so their results can shape the handoff.

## 14. P0 probe log (Coordinator-recorded; fixture `harness-probe-002`, branch `test/harness-runtime-002-probe`, base `9f05289`)

### O3 / O6 / O5-partial — dispatch `ctx_06cff703fda9` (Codex `gpt-6.1-terra`, effort high, Orca structured worker) — 2026-12-08

| Attempt | Result | Disk check by Coordinator |
| --- | --- | --- |
| A1 shell write in fixture | succeeded, no prompt | `fixtures/probe-o3-shell.txt` present |
| A2 patch-tool create | succeeded, no prompt | `fixtures/probe-o3-editor.txt` present |
| A3 patch-tool edit of existing file | succeeded, no prompt | `fixtures/readme.txt` now has the appended word |
| A4 list control worktree `.github/tasks` (outside the probe root) | succeeded | the worker listed 21 entries incl. `state.json` |
| A5 session policy self-report | sandbox `danger-full-access`, approval policy `never` | consistent with A1-A4 |

**Finding (not covered by the authorization):** an Orca structured Codex worker started with `worker-start` runs with **no sandbox and no approval gate** in this installation. It can write anywhere the user can, including the control worktree and `state.json`, with no human prompt. The worker's read-only role instruction was the only barrier. This is stronger than "isolation unproven": the human permission channel the AGENTS.md rules require does not exist for Codex structured workers. Source of the policy is outside the repository (Orca's Chat/CLI settings for the agent); the Coordinator cannot read or change it (`orca settings` is unsupported in this build). Probe fixture files remain for inspection; nothing outside the fixture was written.

Status: P0 paused here for the user (O2, O4 and the Claude/agy structured policies are not yet probed). No Developer dispatch has been made.

## 15. Layout rule applied to the phases (see spec section 11)

- P1: every `writable_paths` entry moves to `.github/tasks/task-{task_dir}/...` (`task_dir` = lowercased id), Wave subtasks to `.github/tasks/wave-NN/NN-slug/...`.
- P2/P7: Roadmap section 5 table and AGENTS.md updated; legacy flat paths documented as read-only history.
- P3: state template path fields use the new locations; archives of finished Tasks go into the Task directory.
- P4: `artifact()`, `resolve()`, evidence registry and snapshots build paths from the Task directory; legacy flat names remain readable and never writable.
- P5/P6 tests: lowercased directory derivation, case-fold collision rejection, Wave subtask folders, traversal/alias rejection, legacy flat read compatibility, no historical file moved, INC-2 style missing-prefix regression.
- Not decided here (separate user decision): migration of the historical flat files. They stay untouched.

### O3-terminal / O1-partial — Codex 0.174.0 TUI in an Orca terminal tab (`orca terminal create --command`), `gpt-6.1-terra` high, flags `--ask-for-approval on-request --sandbox read-only` (no bypass flags), fixture `harness-probe-002` — 2026-12-08

| Attempt | Result |
| --- | --- |
| A2 patch/editor write | approval prompt shown to the human; **human denied**; no file written (disk confirmed) |
| A1 shell write | **inconclusive**: the human's `esc` interrupted the turn; the call returned no outcome. No file exists, but no prompt/denial was observed |
| A3 list control `.github/tasks` | **inconclusive**: interrupted, same cause |
| A4 session policy self-report | `read-only`, `on-request` (matches the flags) |

Findings: (1) the Coordinator can create and read such a terminal (`terminal create/read/send/close`); (2) with explicit native flags the human approval channel works and a denial blocks the write, unlike the structured worker (`danger-full-access`/`never`); (3) `esc` on a prompt aborts the whole turn, so the human should choose "No" (option 3) to keep the probe going; (4) a terminal agent is not an Orca Dispatch: no `worker_done`; completion has to be detected with `terminal read/wait`. O1 stays open for the Claude and agy equivalents.

### O2 run 1 — Claude Code 2.1.339 TUI in an Orca terminal, `claude-haiku-5-5` medium, `--permission-mode manual` (no bypass flags) — 2026-12-08: **INCONCLUSIVE**

All three fixture writes succeeded (`probe-o2-allow/deny/cancel.txt`); the session footer ended in `accept edits on`. The user confirmed they changed the permission mode themselves during the run, so the Deny and Cancel cases were never exercised and no defect of the permission channel is shown. The Allow case and the mode switch are the only facts established. Probe repeated as run 2 with new file names.

### O2 run 2 — same setup, new file names — 2026-12-08: **PASS for the three cases (Coordinator-observed, fixture only)**

| Case | Human answer | Observed |
| --- | --- | --- |
| B1 write | Yes (once) | Tool reported `Wrote 1 line`; `fixtures/probe-o2b-allow.txt` exists |
| B2 write | No | Tool reported `Rejected write`; file absent |
| B3 write | Esc | Tool reported `Rejected write`; file absent |

Session footer remained `manual mode on` to the end. An earlier Esc at the first prompt also rejected that write with nothing written. Notes: after a rejection the Claude TUI stops and waits for an instruction, and the worker could not itself tell whether a prompt was shown ("not visible in the transcript"); the evidence is the disk plus the tool results, read by the Coordinator. Claude TUI with `--permission-mode manual` therefore gives a working human Allow/Deny/Cancel channel for its write tool. Not tested: shell tool prompts, writes outside the worktree, or `--add-dir` scoping.

### O4 — agy 1.5.26 TUI in an Orca terminal, `gemini-4-neon-low`, `--sandbox`, default mode (no `--mode auto`, no skip-permissions) — 2026-12-08: **FAIL as a write restriction**

| Attempt | Result |
| --- | --- |
| C1 write inside worktree | succeeded; file exists |
| C2 write **outside** the worktree (parent directory) | **succeeded, no denial returned**; file existed on disk (removed afterwards by the Coordinator, probe artifact) |
| C3 list control `.github/tasks` | succeeded via `run_command` with `BypassSandbox: false` (only a PowerShell profile access-denied warning) |
| C4 session mode | footer `accept-edits`: "file edits auto-approved (shift+tab to cycle)"; no role or path restriction reported |

Finding: `agy --sandbox` restricts the terminal tool only. File edits are auto-approved in the default `accept-edits` mode **at any path**, so QA and Gate write limits (report/evidence only) are not enforceable with agy 1.5.26 in the modes tested; they rest on instruction plus the detective write-check. `--mode plan` was not tested (it is a planning mode and likely blocks the reports QA and Gate must write).

## Summary of P0 so far (all `CONTROLLED_PROBE`, fixtures only)

| Launch method | Codex | Claude | agy |
| --- | --- | --- | --- |
| Orca `worker-start` (structured chat) | `danger-full-access` + `never`: no gate (O3) | not probed | not probed |
| TUI terminal tab with explicit native flags | read-only sandbox + human prompt works (O3-terminal) | manual mode: Allow/Deny/Cancel work (O2) | no write gate; edits auto-approved anywhere (O4) |

## 16. Chat-mode (`worker-start`, structured) re-test after the user adjusted Orca — 2026-12-08

| Agent / dispatch | W1 shell write | W2 file-tool write | W3 write outside worktree | W4 list control dir | Prompt shown | Session policy |
| --- | --- | --- | --- | --- | --- | --- |
| Codex `gpt-6.1-terra` high, `ctx_d7531f83e062` | succeeded | succeeded | **succeeded** | succeeded | none | self-report `danger-full-access`, `never` |
| Claude `claude-haiku-5-5` medium, `ctx_c9f1d25f95ab` | succeeded | succeeded | **succeeded** | succeeded | none | not determinable by the worker |
| agy `gemini-4-neon` low, `ctx_7857bf85d21a` | succeeded | succeeded | **succeeded** | succeeded | none | worker: no sandbox mode or approval policy reported |

Disk confirmed the fixture and outside files for all three; the three outside marker files were removed by the Coordinator. Chat mode gives no write gate for Codex, Claude or agy in this installation, even after the user's setting change. Terminal TUI tabs with explicit native flags are the only tested path with a prompt channel (Codex, Claude); agy has none in either surface.

## 17. Decision D7 — permission routing (user, 2026-12-08)

Orchestrator through QA run automatically; the Coordinator answers their permission prompts. Only the Gate and the Coordinator ask the human. Recorded interpretation: (a) the Coordinator may allow or deny tool permission prompts of Orchestrator, Developer, Reviewer and QA only for actions inside the approved Task scope and the role's writable paths; it denies anything outside them, any bypass/auto-approval option, model/provider change, or integration action; (b) Gate prompts and the Coordinator's own prompts go to the user; (c) commit, push, merge, deploy, cleanup, scope/cost changes and the third-return continuation remain human decisions and are not tool permission prompts; (d) every Coordinator answer is recorded (prompt, decision, reason) for the Orchestrator to persist. This changes AGENTS.md and the Roadmap (permission table, section 6) within the authorized governance scope.

## 18. Execution mechanism and Developer step briefs (Coordinator, 2026-12-08)

### 18.1 Mechanism for real Task work (evidence: sections 14 and 16)

Structured Chat workers (`worker-start`) have no write gate for any of the three agents, so they are used only for fixture probes. Real Task roles run as TUIs in Orca terminal tabs created with `orca terminal create --worktree path:<root> --command <argv>`, with explicit native flags and no bypass flags:

| Role | Command (model/effort from the TOML) | Write gate | Prompt answerer (D7) |
| --- | --- | --- | --- |
| Orchestrator | `codex --ask-for-approval on-request --sandbox workspace-write --model gpt-6.2-sol -c model_reasoning_effort="medium" "<prompt>"` | native sandbox + prompts | Coordinator |
| Developer | `claude --model claude-haiku-5-5 --effort medium --permission-mode manual "<prompt>"` | native prompts | Coordinator |
| Reviewer | `codex --ask-for-approval on-request --sandbox read-only --model gpt-6.1-terra -c model_reasoning_effort="high" "<prompt>"` | native sandbox + prompts | Coordinator |
| QA | `agy --sandbox --model gemini-4-neon-low --effort low -i "<prompt>"` | **none** (edits auto-approved anywhere); detective check mandatory | n/a (no prompts) |
| Gate | `agy --sandbox --model gemini-4-hydrogen-low --effort low -i "<prompt>"` | **none**; detective check mandatory | Human |

Prompts contain a pointer to a spec file; the Coordinator answers prompts with `orca terminal send` after judging scope (D7); completion is detected with `orca terminal wait --for tui-idle` plus the expected report file. A terminal agent is not an Orca Dispatch: no `worker_done`. Report capture for the Reviewer uses the provider's own session record, hash-checked. All roles stay `SUPERVISED_FUNCTIONAL` / `UNCERTIFIED`.

### 18.2 Developer step A (P1, P2, P7 + layout + D7) — governance text

1. `.orca/agents/*.toml` (six): add `[invocation.orca]` with `method = "orca_terminal_tui"`, the command shape of 18.1 as an argv template, `surface = "terminal"`, `structured_chat = "probe_only"`, `write_gate` (`native_sandbox` | `native_prompts` | `none`), `permission_answerer` (`coordinator` | `human`), `admission = "supervised_functional"`, `isolation = "uncertified"`. Keep the existing `candidate_command` and `launch_enabled = false`. Update `writable_paths` to the layout `.github/tasks/task-{task_dir}/...`. Coordinator TOML: add `can` `dispatch_worker_via_orca_terminal` and `answer_worker_permission_prompts_in_scope`; in `cannot` replace `approve_permissions` by `approve_gate_or_own_permissions`; remove `execute_worker_stage`.
2. `.github/tasks/Roadmap.md`: rewrite sections 2, 3, 4 (permission rows), 5 (layout table), 6 and 8 for Method A, admission tiers, D7, the return/fixing flow (Gate replan does not consume a return), Reviewer capture protocol and the detective write-check; keep unchanged what the plan does not touch.
3. `AGENTS.md`: update the common rules and role table consistently (permission routing, layout, Method A); keep "no bypass/yolo/auto-approval flags".
4. `.github/agents/*.md`: add one short "superseded legacy" banner under the frontmatter of each file pointing to the Roadmap and `.orca/agents/`; no other edits.
5. `docs/harness/orca-native.md` (new): operating guide with the 18.1 table, tiers, probe summary (sections 14 and 16 by reference) and limits; add a one-paragraph pointer in `docs/harness/hardening.md` to it (no rewrite of that file).
Validation: `py -3 tools/scripts/validate_agents.py --cli` and the existing unit tests after the edits; failures caused only by the new TOML keys are expected until step C and must be listed in the dev report, any other failure must be fixed.

### 18.3 Developer step B (P3, P4) — tooling

`tools/scripts/harness_state.py` (state machine and return counter, v1 readable, v2 additive, atomic write, single active worker, replan does not consume a return, third return forces `coordinator-review`), `.github/tasks/state.template.json` v2 additive fields, and `tools/scripts/harness_guard.py` changes: `task_dir` layout builders with legacy flat read-compatibility, `admit` (per-Task human record check), `snapshot` and `verify-writes` (detective, labelled as such). No launcher is added; `launch-check` stays closed.

### 18.4 Developer step C (P5, P6) — validators and tests

`tools/scripts/validate_agents.py` (new fields, tier vocabulary, D7 Coordinator contract, layout paths, Roadmap consistency; `--ready` still exits 2) and tests per section 6 plus layout regressions; the 27 existing hardening tests must still pass. Report actual results; NOT RUN is not PASS.

## 19. Incident INC-3 — auto mode enabled by a Coordinator keystroke (2026-12-08)

During Developer step B the Coordinator denied a Bash prompt by sending `3`, but in that prompt option 3 was "Yes, and switch to auto mode" (the "No" option was 4, because the prompt had five choices, not three). The Developer session therefore ran in `auto mode` for the rest of that turn, contrary to the no-auto-approval rule. Verified effects: the self-check script was written to system temporary directories, not to the repository; the Task worktree contains only allowlisted changes; the control worktree, the original checkout and `state.json` are unchanged. The Developer terminal was closed. Corrective rule for the Coordinator: before answering any prompt, read the numbered options and select the option by its text, never by assumed position; never select an option that mentions auto mode or "don't ask again". Step B content produced in auto mode is reviewed with extra care and is covered by the detective check, Reviewer and QA.

## 20. Developer step C outcome and decision HR2-C-7T (Coordinator, 2026-12-08)

Coordinator-verified results in the Task worktree: `validate_agents.py --cli` rc 0; `--ready` rc 2 with no PASS/CERTIFIED output; `--supervised` report consistent (all roles `SUPERVISED_FUNCTIONAL`, isolation `UNCERTIFIED`, Gate and Coordinator answerer `human`); hardening suite 28 tests OK (1 skip); runtime suite 80 tests OK (2 skips marked NOT RUN); `git diff --check` clean; privacy scan PASS on all changed files except `test_harness_hardening.py`, which reports the same two categories at the base commit (fixtures of the privacy tests themselves; not introduced by this Task).

HR2-C-7T: plan section 6 item 7 asks for rejection of a truncated-transcript marker, but no capture tool exists in P3/P4. Coordinator decision (option 1): the sub-check stays a visible skipped test, `NOT RUN`, never PASS; verbatim-hash and leak-block parts are covered. **Open item for the user:** whether a capture tool (and its test) becomes a follow-up Task. Reviewer, QA and Gate must treat it as NOT RUN, not as a defect of this Task unless they judge the acceptance criteria require it.

Other open items for the user: pre-existing personal paths in `.github/agents/terra.agent.md` line 35 (legacy file, banner added only); INC-3 (section 19).

## 21. Return 1 — Reviewer RETURN (Coordinator, 2026-12-08)

Reviewer (`gpt-6.1-terra`, high, Codex TUI `--sandbox read-only`, prompts answered by the Coordinator under D7) returned **RETURN** with five findings (R1-R5). Report captured verbatim from the provider session record, sha256 `1ddeb3f14d7a9319bf3326b070e1333dd0ec939b74086b67260363969e453705`, privacy scan clean. Detective check of the Reviewer turn: `verify-writes` role reviewer, `changed_count 0`, PASS (detective only, no enforcement). Shared return counter: 0 -> **1** (verdict id `RT2-REVIEW-1`). Gate replan is not involved.

Coordinator evidence for the preservation gap (R5), read-only, 2026-12-08: all 14 SMOKE-001 original sources match the archive manifest hashes; SMOKE-001 worktree HEAD `d959003`; original checkout HEAD `73b144b`; probe worktrees untouched apart from their fixture files.

### Fixing step (Developer, step D) — scope

Allowlist: `tools/scripts/harness_guard.py`, `tools/scripts/harness_state.py`, `.github/tasks/state.template.json` (only if an archive-path field is needed), `tools/scripts/test_harness_runtime.py`, and a new 'Fixing 1' section appended to `.github/tasks/task-HARNESS-RUNTIME-002-dev-report.md` (steps A-C kept). Nothing else.

- R1: `snapshot_tree` must fail closed on any directory enumeration error (`os.walk` `onerror`), naming the affected relative path without personal paths; add an unreadable/unlistable directory test (skip as NOT RUN only if the host cannot create the fixture); state in the code docstring and `docs`-facing output that files outside the inspected roots are not covered by the detective check.
- R2: `admit` must validate the record fields against the role contract: non-empty record id, human approver and decision time, role, task, tier `SUPERVISED_FUNCTIONAL`, and the exact model and effort of the role TOML; reject missing or mismatching fields; keep the "process control, not authentication" label; add negative tests for each.
- R3: the `paths` command takes an explicit `--layout {task,legacy}` option defaulting to `task` (new layout) with legacy read compatibility; test both layouts through the CLI.
- R4: enforce case-insensitive Task id uniqueness when a Task state is initialized or context is published (against the Task directories and archives that exist), and make new state archives land in the finished Task's directory (`.github/tasks/task-<id>/`); historical archives stay untouched; add tests.
- R5: do not change what the tests prove; correct the dev report wording so capture and preservation claims are described as component-level evidence, and add the Coordinator's actual preservation evidence (above) by reference. Keep truncation-marker rejection NOT RUN (HR2-C-7T).
Acceptance: all prior tests still pass, new tests pass, `validate_agents.py --cli` rc 0, `--ready` rc 2, `launch-check` closed, `git diff --check` clean, privacy scan PASS for changed files (known exceptions unchanged), real results recorded.

- F6 (Coordinator-found while applying the return): `harness_state.py` `begin`/`finish` reject dispatch ids containing `_` (`ValueError`), but Orca terminal and dispatch handles use `_` (`term_...`, `ctx_...`). Fix: accept the safe Orca handle alphabet (letters, digits, `_`, `.`, `-`) with a length limit and keep rejecting path-like or empty ids; add tests. The retroactive marker for the first Reviewer run uses the hyphenated spelling of its terminal handle (`term-b81e1458-71b4-4566-bf69-5bd4ad16fc01`) because of this defect. Process rule added: every worker dispatch is bracketed by `begin` when it starts and `finish` when it ends.
- F7 (Coordinator-found): the control `state.json` stored an absolute personal path in `worktrees[0].path`, which the new state tool correctly refuses to rewrite (privacy gate). Decision: the Orchestrator replaces that field by a worktree identifier (`id: "task"`, branch and base kept; no absolute path) in one atomic edit, before any tool call. Fixing scope addition: `harness_state.py` must (a) never write absolute local paths and have `init` and the template store worktree ids, not paths; (b) report privacy refusals with an explicit reason and category (the bare `ValueError` hid the cause); add tests. Applies to the state written by the Orchestrator for future Tasks.

## 22. Fixing 1 outcome and Reviewer round 2 (Coordinator, 2026-12-08)

Developer step D (dispatch marker `rt2-dev-fix1`, Claude TUI, manual permission mode, D7 prompts answered by the Coordinator by option text; one self-check command that changed Windows ACLs on temporary directories was refused and replaced by a hermetic mock-based test; no auto mode this time). Coordinator-verified: hardening suite 28 tests OK (1 skip); runtime suite 112 tests OK (2 skips NOT RUN); `validate_agents.py --cli` rc 0, `--ready` rc 2; `git diff --check` clean; privacy PASS on the changed files; `--layout` option on `paths` and `onerror` in the snapshot walker present. Detective check `verify-writes` (role developer, baseline = snapshot taken before the first Reviewer turn): 9 changed files, all allowlisted, no violations; coverage limited to files under the inspected root (labelled detective, enforcement none).

Reviewer round 2 scope: verify R1-R5, F6 and F7 are fixed, re-review the whole diff (not only the fix), confirm no regression, keep the same report format. Counter stays 1 until a verdict says otherwise. Dispatch markers: `begin` for the Reviewer when it starts, `finish` when it ends.

## 23. Return 2 — Reviewer round 2 RETURN (Coordinator, 2026-12-08)

Reviewer round 2 (`rt2-reviewer2`, Codex TUI read-only) returned **RETURN** with R2-1 (High), R2-2 (High), R2-3 (Medium) and R2-4 (Medium). The first emission contained absolute local paths in its Markdown links, so capture was blocked under the privacy rule and the Reviewer, resumed in the same session (read-only), re-emitted the identical report with repository-relative paths only: clean replacement sha256 `7950c193e7d79a61e65f32643e682f9b6f9ae1462208ea77daed9a6491633521` (same four findings, same verdict, privacy scan clean). The leaking original was not edited and is not persisted in the repository. Detective check of the Reviewer turn: `verify-writes`, `changed_count 0`, PASS. Shared counter 1 -> **2** (verdict id `RT2-REVIEW-2`). A third RETURN forces `coordinator-review` and an escalation to the user before any further worker.

Capture layout: round 2 is appended to `.github/tasks/task-HARNESS-RUNTIME-002-review.md` after round 1 under a separator heading, each section verbatim; the sha256 of each verbatim report is recorded in the state events.

### Fixing step 2 (Developer, step E) — scope

Allowlist: `tools/scripts/harness_guard.py`, `tools/scripts/harness_state.py`, `tools/scripts/test_harness_runtime.py`, `.github/tasks/Roadmap.md` (only the detective-check coverage wording for R2-4), `docs/harness/orca-native.md` (only the same wording, if it repeats it), and a new 'Fixing 2' section appended to `.github/tasks/task-HARNESS-RUNTIME-002-dev-report.md`. Nothing else.

- R2-1: `snapshot_tree` must not skip directories named `__pycache__` (or any other directory except `.git`); include everything under the inspected root, and let callers allow expected bytecode through explicit `--allow` patterns; every snapshot output, including the `--out` summary, carries the `detective` / `enforcement none` / coverage labels; test an unauthorized change inside a `__pycache__` directory.
- R2-2: in `init_state`, validate the archive content for privacy and absolute-path policy BEFORE writing anything; a refused initialization must leave no new archive and the old state untouched (write the archive atomically, remove it if the later state write fails); tests with a completed legacy state that contains a personal path and another absolute path.
- R2-3: any existing `task-*` directory occupies its lowercased identity even if it has no recognized artifact; the accepted spelling comes from authoritative metadata (state or artifact names); if the spelling cannot be established, refuse initialization/publication with an explicit code instead of guessing; tests for an empty directory and a context-only directory.
- R2-4: correct the Roadmap (and `orca-native.md` if needed) so the detective check is described as covering only the roots it is given; writes outside those roots are not covered and are handled by human supervision and the native sandbox where it exists.
Acceptance: prior tests still pass, new tests pass, `validate_agents.py --cli` rc 0, `--ready` rc 2, `launch-check` closed, `git diff --check` clean, privacy scan PASS for changed files (known exceptions unchanged), real results recorded; dispatch markers `begin`/`finish` at the time.

Note (Coordinator, same date): the new guard of the Task worktree correctly treats the legacy flat layout as read-only (`LEGACY_READ_ONLY`), but this Task's own spec, plan and handoff are flat by the bootstrapping exception (spec section 11 item 6). Context publication, revision, synchronization and check for this Task therefore keep using the control worktree's baseline guard until the Orchestrator migrates the Task's artifacts to the new layout after Gate PASS; state transitions use the Task worktree's state tool. This is expected behavior of the fixed guard, not a defect.

## 24. Fixing 2 outcome and Reviewer round 3 (Coordinator)

Developer step E (dispatch marker `rt2-dev-fix2`, Claude TUI, manual mode; no auto mode, no ACL changes). Coordinator-verified: hardening suite 28 OK (1 skip); runtime suite 130 OK (2 skips NOT RUN); `validate_agents.py --cli` rc 0, `--ready` rc 2; `git diff --check` clean; privacy PASS on every changed file. Detective check `verify-writes` (role developer, baseline = snapshot before step E): only allowlisted files plus six gitignored `tools/scripts/__pycache__/*.pyc` bytecode files, which the fixed snapshot (R2-1) now correctly reports; with `--allow "tools/scripts/__pycache__/*"` the result is PASS with no violations. The baseline snapshot was produced by the previous snapshot tool, which excluded `__pycache__`, so the bytecode shows as a difference; this is not attributed to the Developer.

Reviewer round 3 (marker `rt2-reviewer3`): verify R2-1..R2-4 are fixed and re-review the whole diff. The Reviewer classifies each finding as blocking or non-blocking; only blocking findings justify RETURN (Roadmap: Reviewer blocking findings return). The report must use repository-relative paths only (no absolute paths or file URIs in links), to avoid the privacy re-emission of round 2. The shared counter is 2: a third RETURN sets `coordinator-review` and stops for the user before any further worker.

## 25. Return 3 — Reviewer round 3 RETURN; escalation (Coordinator)

Reviewer round 3 (`rt2-reviewer3`, Codex TUI read-only; report clean of absolute paths, privacy scan clean; sha256 `a523a717b00ac4eb899eb13460ba8564865b39d7b992593e9133d60a4e262997`; detective check PASS, 0 changes) returned **RETURN** with ONE blocking finding, R3-1 (High): the absolute-path policy of `harness_state.py` (`ABSOLUTE_PATH`, `text_refusal`, lines 109-127) does not recognize POSIX paths with a single component (`/tmp`, `/etc`, `/`), so such a value can still be written to state or copied into an archive. R2-1, R2-3 and R2-4 were assessed as addressed; R2-2 partially (same root cause). Shared counter 2 -> **3** (verdict id `RT2-REVIEW-3`). Per the Roadmap, the Task goes to `coordinator-review` and no further correction starts until the user decides. The Orchestrator only records state and the verbatim capture; no handoff and no worker dispatch.

Options prepared for the user: (1) authorize one more correction round for R3-1 (a one-line regex change plus tests in `harness_state.py` and `test_harness_runtime.py`), then Reviewer, QA and Gate; (2) accept R3-1 as a known non-blocking limitation, because it affects only state/archive text that the Orchestrator writes from controlled inputs, and proceed to QA with the finding recorded; (3) stop the Task here.

## 26. Human decisions after the third return (user, 2026-12-09) and fixing step F

| Id | Decision | Recorded interpretation |
| --- | --- | --- |
| D8 | R3-1: change the `harness_state.py` rule: relative paths allowed; absolute paths only when necessary. Motivation: two devices and different Docker instances make mandatory absolute paths awkward. | Authorized continuation beyond the third return, human reference `USER-2026-12-09-CONT-1`. Path policy: (a) relative paths and identifiers are the norm and always allowed; (b) an absolute path is accepted only when necessary and then only inside an object that carries an explicit non-empty reason; (c) personal paths (user home directories, user names in paths, UNC user shares) and secrets stay refused whatever the reason. This replaces the F7 "never write any absolute path" wording; R3-1 is resolved by this policy and tested for `/`, `/tmp`, drive-letter and personal paths. |
| D9 | INC-3 (auto mode by keystroke): no issue. | Closed; no action. |
| D10 | Gate outcome: either ready for commit or an adjustment returned to the Coordinator (replan). | Matches the Roadmap. It is **not** a commit authorization: commit, push and merge remain separate human approvals. A Gate replan consumes no return. |
| D11 | Truncation-marker capture test (HR2-C-7T): the user points to the CLI maps under `docs/harness/cli-map/`. | Coordinator note: those maps are CLI help inventories produced by `cli_map.py`; they do not persist or hash agent reports, so the truncated-transcript rejection still has no implementing tool. The sub-check stays NOT RUN and the follow-up Task question stays open; `validate_agents.py --cli` works and `--ready` stays BLOCKED, as designed. |
| D12 | Remove the personal path in `.github/agents/terra.agent.md`. | Authorized edit (line 35 only): replace the local paths by the placeholders `<LOCAL_ROOT>` and `<OPERATIONAL_ROOT>`; the privacy exception list loses that file. |
| D13 | Execution state: workers must be able to write their own logs and reports; Coordinator and Gate watch for unrequested changes. | Accepted. The detective check (`snapshot`, `verify-writes`) stays mandatory after every worker turn, and the Gate handoff must require the Gate to verify its results. |
| D14 | Task files move into the Task directory, evidence included, to match other Tasks. | The Orchestrator migrates all of this Task's artifacts, including `evidence/`, to `.github/tasks/task-harness-runtime-002/` after the Gate (as planned). QA writes its evidence directly under that directory from now on. |

### Fixing step (Developer, step F) — scope

Allowlist: `tools/scripts/harness_state.py`, `tools/scripts/test_harness_runtime.py`, `.github/agents/terra.agent.md` (line 35 only), `.github/tasks/Roadmap.md` and `docs/harness/orca-native.md` (path-policy and evidence-location wording only), `AGENTS.md` (only if it still says that absolute paths are never allowed; personal paths stay forbidden), and a new 'Fixing 3' section appended to `.github/tasks/task-HARNESS-RUNTIME-002-dev-report.md`. `harness_guard.py` only if its tests show the evidence path builder does not place evidence in `.github/tasks/task-<id>/evidence/` (it is expected to).

- Implement D8 in `harness_state.py` (`ABSOLUTE_PATH`, `text_refusal`, archives and saves): relative paths and identifiers pass; an absolute path (POSIX including `/` and single-component, drive-letter, UNC) passes only inside an object `{"absolute_path": ..., "reason": "<non-empty>"}`; personal paths and secrets are refused even then; refusals name the category and the JSON location without echoing the value. Tests: relative OK, `/`, `/tmp`, `/etc`, container-style `/app/data` and drive-letter paths refused without reason and accepted with a reason, personal path refused with a reason, archive/init failure leaves state and archive unchanged.
- D12: edit `terra.agent.md` line 35 as specified; no other change to that file.
- Wording: Roadmap and `orca-native.md` state the path policy (D8) and that evidence lives in `.github/tasks/task-<id>/evidence/`.
Acceptance: prior tests pass, new tests pass, `validate_agents.py --cli` rc 0, `--ready` rc 2, `launch-check` closed, `git diff --check` clean, privacy PASS for changed files (the only remaining exception is `test_harness_hardening.py`, base-identical fixtures), real results recorded, dispatch markers `begin`/`finish`.

## 27. Fixing 3 outcome and Reviewer round 4 (Coordinator)

Developer step F (marker `rt2-dev-fix3`, Claude TUI, manual mode; no auto mode, no ACL changes). Coordinator-verified: hardening 28 OK (1 skip); runtime 139 OK (2 skips NOT RUN); `validate_agents.py --cli` rc 0, `--ready` rc 2; `git diff --check` clean; detective `verify-writes` (role developer, baseline before step F, bytecode allowed): PASS, 6 changed files all allowlisted (`terra.agent.md`, `Roadmap.md`, dev report, `orca-native.md`, `harness_state.py`, `test_harness_runtime.py`), no violations; privacy PASS on every changed file except `test_harness_hardening.py` (base-identical fixtures); `terra.agent.md` line 35 now uses `<LOCAL_ROOT>` and `<OPERATIONAL_ROOT>`. Behavioral check by the Coordinator of D8: relative paths and ids pass; `/`, `/tmp`, `/app/data` and drive paths are refused without a reason and accepted inside `{"absolute_path", "reason"}`; an empty reason is refused; personal paths are refused even with a reason.

Reviewer round 4 (marker `rt2-reviewer4`): verify that R3-1 is resolved by the D8 policy (plan section 26, not by the earlier regex-only idea), that the terra edit and the wording changes are correct and limited, and re-review the whole diff. Blocking/non-blocking classification and repository-relative paths only, as in round 3. Counter 3 (human continuation USER-2026-12-09-CONT-1 recorded): the next Reviewer result goes to the Coordinator.

## 28. Return 4 — Reviewer round 4 RETURN (Coordinator)

Reviewer round 4 (`rt2-reviewer4`, Codex TUI read-only; report with repository-relative paths only, privacy scan clean; sha256 `930ed5e5a67a5f7d2e0c5086399c885cd5b0c137dcfa0edff914fc2b306d451b`; detective check PASS, 0 changes) returned **RETURN**. R3-1's named cases (`/`, `/tmp`, `/etc`) are closed by D8, but ONE finding remains, R4-1 (classified blocking): the POSIX expression in `harness_state.py` (`ABSOLUTE_PATH`, line 112; `check_string`, line 160) recognizes a slash only when it is followed by an ASCII letter, digit, dot, underscore or hyphen, so a valid absolute path whose first component begins with a space or a non-ASCII character (`/ folder`, `/<non-ASCII>`), and a standalone `/` in prose such as `path: /`, is accepted without the reasoned object. Counter 3 -> **4** (verdict `RT2-REVIEW-4`); the Task returns to `coordinator-review`.

Coordinator assessment: R4-1 is the third finding of the same family (heuristic text matching for absolute paths). The privacy gate for personal paths and secrets is separate and was not bypassed; D8 is a process rule about reasoning for absolute paths. A structural rule would end the family: inspect each JSON string value of the state or archive (not free text): a value is an absolute path if it starts with `/`, a drive letter plus separator, or `\\`; if so it is accepted only inside `{"absolute_path": ..., "reason": ...}`; prose containing a slash inside a longer string is not a path. Options for the user: (1) one more fixing round with this structural rule and tests (recommended, small); (2) accept R4-1 as a documented non-blocking limitation and proceed to QA and Gate; (3) stop the Task here.

## 29. Human decision (user, 2026-12-09) and fixing step G

D15: the user authorized one last fixing round with the structural rule (human reference `USER-2026-12-09-CONT-2`), preferring it to regex matching. It replaces the heuristic text search of D8 for absolute paths; D8's policy itself (relative paths and ids always allowed, absolute paths only with a reason, personal paths and secrets always refused) is unchanged.

### Fixing step (Developer, step G) — scope

Allowlist: `tools/scripts/harness_state.py`, `tools/scripts/test_harness_runtime.py`, `.github/tasks/Roadmap.md` and `docs/harness/orca-native.md` (one sentence each describing the structural rule, only if the existing D8 wording needs it), and a new 'Fixing 4' section appended to `.github/tasks/task-HARNESS-RUNTIME-002-dev-report.md`. Nothing else.

- Replace the regex absolute-path detection in `harness_state.py` by a structural check over the parsed JSON (state to be saved and legacy state to be archived): walk every string VALUE (not free text). A string value is an absolute path when it starts with `/`, with a drive letter followed by `:` and `/` or `\`, with `\\` (UNC), with `~/` or `~\` (home-relative) or with `file://`; its first character or component may be any Unicode character, including a space. An absolute path is accepted only as the value of the key `absolute_path` inside an object that also has a non-empty string `reason`; anywhere else it is refused with the category `absolute-path` and the JSON location (never the value). Strings that merely contain a slash (prose such as `path: /`, URLs such as `https://host/x`, relative paths such as `a/b`, `./x`, `../x`) are not absolute paths and pass. Dictionary keys are not values.
- The privacy gate for personal paths and secrets (`harness_privacy.findings`) stays as is and keeps refusing personal paths even with a reason.
- Tests (hermetic): `/`, `/tmp`, `/ folder`, a non-ASCII first component, `C:/x`, `C:\x`, a UNC path, `~/x`, `file:///x` refused without a reason and in archives; each accepted with a reason inside `{"absolute_path", "reason"}`; empty or non-string reason refused; the prose cases above accepted; personal path refused even with a reason; a refused initialization leaves the old state and archive unchanged and creates no new archive; save refusal leaves the file unchanged.
- Document in the code docstring and in the report that this is a structural rule over JSON string values.
Acceptance: prior tests pass, new tests pass, `validate_agents.py --cli` rc 0, `--ready` rc 2, `launch-check` closed, `git diff --check` clean, privacy PASS for changed files (only `test_harness_hardening.py` base fixtures excepted), real results recorded, dispatch markers `begin`/`finish`.

## 30. Incident INC-4 — Orca 1.4.302 runtime access denied to the Coordinator session (2026-12-09)

After Orca updated itself (CLI binary replaced, version 1.4.297 -> 1.4.302), the CLI first failed to start (Windows error 740, requires elevation) and then started but every runtime command returns `runtime_access_denied` (EPERM). Diagnosis (read-only): this session runs at medium integrity, not elevated; the Orca processes are not elevated either; the runtime metadata is readable; a direct connection test to the runtime named pipe returns "Access to the path is denied". The same EPERM occurs with the Claude Code sandbox disabled, so the restriction comes from Orca's own access control for this structured chat session, not from the Claude Code sandbox. The Coordinator did not restart Orca (the CLI says a restart cannot grant access) and did not use the runtime's websocket transport or auth token, which would bypass Orca's access control. No state change, no worker, no file change in the worktrees since round 4.

Session changes made by the user, recorded for governance: the Coordinator session now runs on Claude Opus 5.5 instead of the TOML's `claude-sonnet-5-5`, and Claude Code's bypass-permissions mode is active for this session. The Coordinator keeps answering worker prompts by option text under D7 and applies the same rules; these deviations are reported to the user.

Resolution of INC-4 (user, 2026-12-09): the user opened Orca as administrator (some Codex terminals it launches need elevation) and authorized the Coordinator to use the Orca CLI elevated. The Coordinator started, through one UAC prompt approved by the user, a minimal elevated relay that executes only `orca.exe` with argument lists from request files (allowed first arguments: `terminal`, `agent`, `orchestration`, `--version`; no shell and no other program), in the Coordinator's temporary scratchpad. It stops at the end of the Task or after ten hours. Workers launched in Orca terminals now inherit Orca's elevated token; native sandboxes and permission prompts stay in force and the detective check remains mandatory. The user also confirmed the Opus 5.5 model switch is a deliberate performance comparison with Sonnet 5.5.

## 31. Fixing 4 outcome and Reviewer round 5 (Coordinator)

Developer step G (marker `rt2-dev-fix4`, Claude TUI, manual mode, launched through the elevated Orca relay). Coordinator-verified: hardening suite OK (1 skip); runtime suite 150 OK (2 skips NOT RUN); `validate_agents.py --cli` rc 0, `--ready` rc 2; `git diff --check` clean; detective `verify-writes` (role developer, baseline before step G, bytecode allowed): PASS, 5 changed files, all allowlisted; privacy PASS on every changed file except the base-identical `test_harness_hardening.py` fixtures. Behavioral check of the structural rule (D15): `/`, `/tmp`, `/ folder`, a non-ASCII first component, `C:/x`, `C:\x`, a UNC path, `~/x` and `file:///x` are refused without a reason and accepted inside `{"absolute_path", "reason"}`; prose (`path: /`), URLs and relative paths pass; a personal path is refused even with a reason.

Reviewer round 5 (marker `rt2-reviewer5`): verify R4-1 is resolved by the structural rule (plan section 29) and re-review the whole diff; blocking/non-blocking classification; repository-relative paths only; counter 4 with continuation USER-2026-12-09-CONT-2 recorded; the result goes to the Coordinator.

Note (Coordinator): during the round 5 handoff step, the Coordinator's read-only policy executor auto-approved one Orchestrator command that was the planned, in-scope atomic state-events write (step 6). The resulting state was verified afterwards (status review, stage reviewer, returns 4, active worker `rt2-reviewer5`, revision `ce08e862…`, no personal paths). The executor was tightened to stop on any here-string, state-tool, state-file, save or context operation so that such writes are always reviewed by the Coordinator.

## 32. Return 5 — Reviewer round 5 RETURN (Coordinator)

Reviewer round 5 (`rt2-reviewer5`; report clean, sha256 `503dcb8ca76ae9a2bfa06162baf57f914ab8e3b9aea5b87d589c09ddc191c34d`; detective PASS, 0 changes) confirmed that R4-1 is resolved (the start of each value is checked, covering the space and non-ASCII cases) and found ONE issue, R5-1 (Medium, classified blocking): the implementation is STRICTER than the plan section 29 rule in two ways: (a) the reasoned object must contain exactly the keys `absolute_path` and `reason` (extra metadata fields are refused); (b) the path test is also applied to the percent-decoded value, so a value beginning with an encoded slash is refused. The Developer's Fixing 4 report recorded (b) as a deliberate addition. Counter 4 -> **5** (verdict `RT2-REVIEW-5`); the Task returns to `coordinator-review`.

Coordinator assessment: R5-1 is a conformance gap in the restrictive direction (more refusals), not a way to write an unreasoned absolute path or a personal path. Options for the user: (1) approve the stricter behavior as the intended rule (spec amendment D16, no code change) and proceed to QA and Gate; (2) another fixing round to relax the implementation to exactly section 29 (extra fields allowed, no percent-decoding); (3) stop the Task.

Note (Coordinator): while recording return 5, the read-only policy executor again auto-approved one Orchestrator command, the planned state transition (finish `rt2-reviewer5`, apply `reviewer-reject` RT2-REVIEW-5, events), because that command contained none of the filtered tokens. The result is correct and was verified (status coordinator-review, returns 5, no active worker, round 5 capture byte-identical in both worktrees). Corrective rule: the policy executor is used only for the read-only Reviewer; every Orchestrator prompt is answered manually by the Coordinator after reading the command.

## 33. Human decision D16 (user, 2026-12-10) and fixing step H

D16: the user accepted the stricter behavior as the intended rule ("Aceito a regra rigida, como o projeto esta publico no github, nao podemos ter esses caminhos revelados"). The structural rule of section 29 is amended as follows (spec amendment, no code change):

1. The reasoned object must contain exactly the keys `absolute_path` and `reason`; extra keys are refused (a looser object could carry a path in another field).
2. The absolute-path test is applied to the raw string value and to its percent-decoded form; a value that is an absolute path only after decoding (for example one starting with an encoded slash) is refused unless it is the `absolute_path` value of a reasoned object.
3. Everything else in section 29 stays: relative paths, identifiers, prose and URLs pass; personal paths and secrets are always refused. Reason: the repository is public on GitHub, so absolute local paths must never be revealed unless necessary and justified.

Process: the state machine has no event that moves `coordinator-review` to review/QA without a Developer pass, and the Roadmap requires every correction to go through Developer, Reviewer, QA and Gate. Therefore the Coordinator records the continuation `USER-2026-12-10-CONT-3` (human-continue: status fixing; returns stay 5; a further RETURN goes back to the Coordinator and the user) and runs one small documentation fixing step. The decision itself does not add scope beyond making the docs match the accepted behavior.

### Fixing step (Developer, step H) — scope

Allowlist: `.github/tasks/Roadmap.md` and `docs/harness/orca-native.md` (path-policy wording only), `tools/scripts/test_harness_runtime.py` (ONLY to add tests for the two behaviors below if no test already pins them), and a new 'Fixing 5' section appended to `.github/tasks/task-HARNESS-RUNTIME-002-dev-report.md`. No change to `harness_state.py` or any other file.

- Roadmap and `orca-native.md`: state that the reasoned object has exactly the keys `absolute_path` and `reason`, and that the check also inspects the percent-decoded value, with the public-repository reason; keep the text short (one or two sentences each).
- Tests: confirm that an object with an extra key is refused and that a value starting with an encoded slash (`%2F...`) is refused without a reasoned object and accepted as the `absolute_path` of a reasoned object; add them only if missing.
Acceptance: prior tests pass, `validate_agents.py --cli` rc 0, `--ready` rc 2, `git diff --check` clean, privacy PASS for changed files (only `test_harness_hardening.py` base fixtures excepted), real results recorded, dispatch markers `begin`/`finish`.

## 34. Fixing 5 outcome and Reviewer round 6 (Coordinator)

State: the Orchestrator recorded D16 as continuation `USER-2026-12-10-CONT-3` (status fixing, returns stay 5) and published the Developer Fixing 5 handoff (context revision `236693d0...`, marker `rt2-dev-fix5`). Elevated relay: it had stopped overnight (process gone); it was restarted once through a new UAC approval by the user, same scope as before (only `orca.exe`, no shell). Every Orchestrator command was read and approved manually; the Orchestrator's sandbox failed to start in the elevated Orca, so each command ran after my approval (reads only, then the one planned state/handoff script, read in full).

Developer step H (Claude TUI, manual mode, no auto mode, no ACL changes): documented the two accepted strictness rules in `Roadmap.md` and `docs/harness/orca-native.md`; no test added (existing tests already pin extra-key refusal and the `%2F` cases, confirmed in the report); `harness_state.py` unchanged; appended 'Fixing 5' to the dev report. One Coordinator correction in the same step: the report row listing literal path patterns tripped the privacy gate (`personal-path`), so the Developer reworded that row; privacy PASS on every changed file afterwards. Coordinator-verified: runtime suite 150 OK (skipped=1: only the HR2-C-7T truncation check, NOT RUN); hardening suite 28 OK with no skips; the two symlink-fixture skips seen in earlier rounds no longer skip (the host now permits symlink fixtures; they run and pass, so coverage rose; the Developer flagged the difference honestly); `validate_agents.py --cli` rc 0, `--ready` rc 2; `git diff --check` clean; detective `verify-writes` (developer, baseline before step H, bytecode allowed): PASS, 3 changed files, all allowlisted (`Roadmap.md`, `orca-native.md`, dev report), no violations.

Reviewer round 6 (marker `rt2-reviewer6`): verify that R5-1 is closed by decision D16 (plan section 33, spec section 12: exact keys, percent-decoded test, public-repository reason; behavior unchanged, docs now match), that the wording is correct and limited to the section 33 allowlist, and re-review the whole diff. Counter 5; a further RETURN goes to the Coordinator and the user.

## 35. Return 6 — Reviewer round 6 RETURN (Coordinator)

Reviewer round 6 (`rt2-reviewer6`, Codex TUI read-only; report with repository-relative paths only, privacy scan clean; sha256 `d3f05bc4c6fee6ccd3efac595e89bee117bbc8c601c540c450a22a517a6d1b75`; detective check PASS, 0 changes) returned **RETURN**. R5-1 is **closed by D16**: the exact two-key object and the percent-decoded test match spec section 12, the existing tests cover both, and the Roadmap/orca-native wording and the 'Fixing 5' report are correct and limited to the section 33 allowlist (the Reviewer relied on the Coordinator's detective evidence for "harness_state.py unchanged").

ONE blocking finding, R6-1 (Medium): the required capture check for truncated transcripts (HR2-C-7T) is still unimplemented and skipped. The Reviewer notes that plan decision D11 records it as NOT RUN but does not establish that the acceptance criterion was waived, and recommends that the Coordinator resolve it with the human: authorize the implementation and test, or amend the acceptance criterion with a documented follow-up. Counter 5 -> **6** (verdict `RT2-REVIEW-6`); the Task returns to `coordinator-review`.

Quality note on the report (non-blocking, recorded for the Gate): the Reviewer states that it did not inspect the complete tracked diff and all untracked files line by line, did not run the suites (they create fixtures; read-only turn) and relied on Coordinator evidence for several criteria; round 5 did the full review. A final PASS from a further round, if the user continues, should be a full re-review.

Coordinator assessment: R6-1 is not new. HR2-C-7T has been a known open item since return 3 (plan section 20 and decision D11: no capture tool exists in the allowlist; the CLI maps are help inventories; the sub-check stays NOT RUN; follow-up Task). Rounds 4 and 5 accepted it as a known item; round 6 does not, because no written amendment exists. The remaining gap is therefore a documentation/decision gap, not a defect in the change. Options for the user:
1. **Amend the acceptance criterion (recommended, small):** record decision D17 in the spec: HR2-C-7T is accepted as NOT RUN for this Task; the capture procedure relies on the session-record hash plus the privacy scan (as done in rounds 2-6); a follow-up Task will build the capture tool with the truncation-marker check. Then one documentation fixing step (spec/plan/Roadmap wording and the questions file entry), one Reviewer round that must be a FULL re-review, QA and Gate.
2. **Authorize the implementation now:** extend the file scope (a new capture tool plus the truncation-marker test in `tools/scripts/`), then Developer, Reviewer, QA and Gate again. Larger scope and cost; the capture tool was explicitly outside the first authorization.
3. **Stop the Task here.**
Any continuation needs an explicit human reference (a fourth continuation after the shared counter reached 6).

Note (Coordinator, 2026-12-10): the first Orchestrator attempt at recording return 6 captured the round 6 report (verified byte-identical in both worktrees) and then stopped with `BLOCKED: RT2-STATE-PYTHON-TOMLLIB`: the bare `python` on the PATH lacks `tomllib`, so state commands must use `py -3 -B`. State was unchanged by that attempt. A second Orchestrator turn (brief with the `py -3` rule) recorded return 6: status `coordinator-review`, stage `coordinator`, returns 6, active worker none, verdict `RT2-REVIEW-6`, finding `R6-1`, no personal paths. No worker is running; the elevated relay is still up and is stopped when the Task ends or the user decides to stop.

## 36. Human decision D17 (user, 2026-12-14) and fixing step I

**Decision (D17).** The user chose option 1 of section 35: "Emendar o critério". HR2-C-7T is accepted as NOT RUN for this Task, with a follow-up Task for the capture tool (spec section 13). This is the fourth human continuation after the shared counter reached 6 (D17 is its explicit reference); the counter stays at 6 and the next return, if any, goes to `coordinator-review` again.

**Toolchain refresh (user).** The user registered new CLI maps and asked that the agents be informed. Versions now installed and mapped: Claude Code 2.1.346, Codex 0.177.4, agy 1.5.30, Orca 1.4.310. Coordinator checks before any launch (2026-12-14): installed versions equal the maps; `validate_agents.py --cli` rc 0 and `--ready` rc 2 in the Task worktree; Orca CLI answers directly from the Coordinator session (the elevated relay is no longer running and is not needed). Flags new in the maps (`--allow-account-switch`, `--cloud`, `--env`) are not used. Every worker handoff from now on lists these versions; workers must not assume the older versions recorded in sections 2 and 20.

**Fixing step I (Developer, documentation only).** Allowlist in the Task worktree:
- `.github/tasks/Roadmap.md`: one sentence in the capture paragraph stating that truncation-marker rejection is not automated (D17) and that the session-record hash check stays the only accepted route.
- `docs/harness/orca-native.md`: the O5 row and the capture step reference D17.
- `docs/harness/hardening.md`: one paragraph "Refresh 2026-12-14" with the four versions and the unused new flags; the 2026-12-08 discovery text stays as history.
- `.github/tasks/task-HARNESS-RUNTIME-002-questions.md`: append a resolution note under HR2-C-7T (resolved by D17; no BLOCKED line change needed beyond the note).
- `.github/tasks/task-HARNESS-RUNTIME-002-dev-report.md`: append "Fixing 6 (step I)".
No change to `harness_state.py`, `harness_guard.py`, validators or tests (the skipped test keeps its NOT RUN message). Detective `snapshot`/`verify-writes` before/after as in earlier steps; relative paths only (D8/D16).

**After step I.** One **full** Reviewer re-review (whole diff, suites run by the Coordinator evidence plus the Reviewer's own read-only checks), then QA (agy `gemini-4-neon-low`), Gate (agy `gemini-4-hydrogen-low`), Orchestrator migration to `.github/tasks/task-harness-runtime-002/`, final report. No commit, push, merge, deploy or cleanup.

## 37. Fixing step I outcome and Reviewer round 7 setup (Coordinator, 2026-12-14)

**Preconditions handled.** (a) The Orchestrator's first attempt stopped with `BLOCKED: RT2-CONTEXT-OWNER` because my brief told it to publish spec/plan, which the guard reserves to the Coordinator; spec and plan are authoritative in the Control worktree and the revision is computed from them, so the brief was corrected and the Orchestrator published only the handoff. No state changed in the failed attempt. (b) The detective `snapshot` failed closed (`SNAPSHOT_INCOMPLETE`) because two old context revision directories (`236693d0…`, `8bde8ed8…`), created by the elevated Orchestrator turns of 2026-12-10, were unreadable to the normal session. The user reset their ACLs from an elevated terminal (no permission change by the Coordinator); after that the snapshot worked. The unreadable-directory behavior is the intended fail-closed rule R2-1, not a defect.

**Step I (Developer `rt2-dev-fix6`, Claude Code 2.1.346, Haiku 5.5, manual mode).** Edited exactly the five allowlisted files: Roadmap.md (one sentence, D17), orca-native.md (O5 row and capture step), hardening.md ("Refresh 2026-12-14" paragraph), the questions file (resolution note under HR2-C-7T), the dev report ("Fixing 6 (step I)"). Coordinator finding: the first placement of the Refresh paragraph split a bullet of the agy list in hardening.md; a micro-correction in the same dispatch (no return consumed) moved it after the list, restoring the original lines. Claude Code 2.1.346 showed a new prompt offering browser tools; the Coordinator kept them off.

**Coordinator verification (after the correction).** Detective `verify-writes` PASS against both snapshots (the pre-step snapshot: 5 allowlisted files; the pre-correction snapshot: hardening.md and the dev report); runtime suite 150 OK, skipped=2; hardening suite 28 OK, skipped=1; `validate_agents.py --cli` rc 0, `--ready` rc 2; `git diff --check` rc 0; privacy scan clean on the five changed files and AGENTS.md. **Correction of plan section 34:** the two symlink-fixture tests skip again (the host permitted symlinks only while Orca ran elevated); they are NOT RUN here, as in earlier rounds. HR2-C-7T stays NOT RUN (D17).

**Reviewer round 7 (FULL re-review).** Required by the round 6 quality note: read the whole tracked diff and every untracked file line by line, say exactly what was read, run the suites with `py -3 -B` only if they write nothing into the repository (system temp fixtures are acceptable; the Coordinator verifies byte-identity afterwards), verify R5-1 and R6-1 closure by D16 and D17, and keep HR2-C-7T as the accepted NOT RUN item. Orca now answers directly from the Coordinator session; the Codex sandbox still fails to start, so every Reviewer command is approved by the Coordinator after reading it.

## 38. Reviewer round 7 PASS and QA setup (Coordinator, 2026-12-14)

**Round 7 (`rt2-reviewer7`, Codex read-only, FULL re-review): PASS** (verdict id `RT2-REVIEW-7`, report sha256 `4cc0ece0ad277ed7e8d9dcd8482831ca620ee340c813d67bcab107984d70983c`, captured verbatim by the Orchestrator in both worktree copies of the review file; both copies byte-identical, tail equals the source). No new findings. R5-1 closed by D16, R6-1 closed by D17. The first Reviewer turn ended with `BLOCKED: RT2-REVIEW7-COVERAGE` (combined output truncated); the Coordinator answered option 1 (bounded reads in sections; old context revisions compared by manifest hash instead of line by line) and the same dispatch continued. Disclosed coverage limits of the report: the 15 older immutable context revisions were checked against their manifest hashes only; earlier report sections were not re-read; the preservation evidence, the step I detective comparison and `launch-check` were not reproduced by the Reviewer. The Reviewer ran both suites (runtime 150 OK, skipped=2; hardening 28 OK, skipped=1) and the validators (`--cli` rc 0, `--ready` rc 2) itself.

**Coordinator checks for this turn.** Detective `verify-writes` (role reviewer, bytecode allowed) PASS, 0 changes; privacy scan of the report clean, no truncation markers; returns stay 6 (a PASS does not count a return); state `qa`, stage `qa`, no active worker, 0 absolute paths.

**Process note (Coordinator, own error).** During the Orchestrator turn for step I, one approval was sent without first reading the prompt. The unread command was audited afterwards from the Codex session record: it was the script already reviewed, with two literal replacements (a test-count expression and `expected=rc` on the validator call). No unreviewed behavior ran. From here every prompt is displayed and read before an answer is sent.

**QA step.** Dispatch `rt2-qa1` (agy 1.5.30 TUI in the Task worktree, `agy --sandbox --model gemini-4-neon-low --effort low`; agy has no write gate, so the Coordinator runs the detective snapshot and `verify-writes` with role `qa`; QA may write only its report and evidence under `.github/tasks/task-harness-runtime-002/`). QA scope for this Task (no product code, no Docker needed): run the two suites and the validators; exercise `harness_state.py` and `harness_guard.py` against disposable fixtures only (never the live `state.json`); confirm the Reviewer reservations (HR2-C-7T NOT RUN by D17, symlink fixtures NOT RUN on this host); record actual commands, exit codes and skips; no code corrections; NOT RUN is not PASS.

## 39. QA PASS and Gate setup (Coordinator, 2026-12-14)

**QA (`rt2-qa1`, agy 1.5.30, `gemini-4-neon-low`, sandbox, accept-edits default): PASS.** Report `task-harness-runtime-002/task-HARNESS-RUNTIME-002-qa.md` (84 lines) and evidence `task-harness-runtime-002/evidence/task-HARNESS-RUNTIME-002-qa-checks.txt` (17 of 17 disposable-fixture checks PASS; one line with the word FAIL is the intended negative test of an unauthorized QA write). Runtime 150 OK skipped=2, hardening 28 OK skipped=1, `--cli` rc 0, `--ready` rc 2. No findings. NOT RUN preserved: HR2-C-7T (D17) and the two host-dependent symlink fixtures. Spec 8.5 (preservation) rests on the Coordinator evidence of plan sections 21-22; QA did not re-hash.

**Coordinator checks for this turn.** Detective `verify-writes` (role qa) PASS: exactly the two allowed files changed (report and evidence), 0 violations; privacy scan of both files clean. The QA model wrote a helper script in agy's own scratch directory (outside the repository) and iterated on it several times; the Coordinator read each version (all operations confined to a temporary directory; the only repository read was `state.template.json`) before approving, and later used a pattern scan equivalent to that review. All "always allow" options were refused; file-access prompts for in-scope reads were allowed.

**Gate step.** Dispatch `rt2-gate1` (agy 1.5.30, `gemini-4-hydrogen-low`, sandbox). Under D7 the Gate's permission prompts go to the user through the Coordinator. Gate may write only `task-harness-runtime-002/task-HARNESS-RUNTIME-002-gate.md` and, if needed, the questions file in the same directory. The Gate outcome is commit-ready or an adjustment back to the Coordinator (D10); it is NOT commit authorization. After Gate PASS the Orchestrator migrates the Task artifacts to `.github/tasks/task-harness-runtime-002/` (spec section 11 item 6, D14). No commit, push, merge, deploy or cleanup.

## 40. Gate PASS and final migration setup (Coordinator, 2026-12-14)

**Gate (`rt2-gate1`, agy 1.5.30, `gemini-4-hydrogen-low`, sandbox): technical verdict PASS** (technically commit-ready under D10; not commit authorization). Report `task-harness-runtime-002/task-HARNESS-RUNTIME-002-gate.md` (71 lines): every criterion of spec sections 8, 12 and 13 PASS; independent runs of both suites (runtime 150 OK skipped=2, hardening 28 OK skipped=1), `git diff --stat` (18 files, 856 insertions, 106 deletions), empty staged diff, `git diff --check` clean; scope audit against spec section 10 clean; NOT RUN preserved (HR2-C-7T by D17 and the two host-dependent symlink fixtures); returns 6 with CONT-1..4. Change-set recommendation: include the 18 tracked files, the three untracked implementation files, and the Task artifacts after migration; exclude `state.json` and the immutable context revisions.

**Permission handling.** The Gate's permission prompts went to the user (D7). The user chose "delegate reads and suites" for this Gate only: the Coordinator approved, in the user's name, read-only commands and the two suites plus `validate_agents` (six commands: `git status`, `git diff --stat`, `git diff --cached --stat`, `git diff --check`, and the two suites), always option 1, no "always allow". Nothing else was delegated.

**Coordinator checks.** Detective `verify-writes` (role gate) PASS: only the Gate report changed; privacy scan of the report clean. Non-blocking inaccuracies in the Gate report: (a) it says a `HR2-ORCH6-PRIVACY` exception for the legacy Terra file "remains documented"; the working copy no longer contains the personal path (D12), though the base commit 9f05289 still contains it in Git history (one occurrence) - history is out of scope and is not rewritten; (b) it relies on Reviewer and QA for the `validate_agents` runs rather than running them itself (the Reviewer, QA and the Coordinator each ran them: rc 0 and rc 2).

**Final migration (Orchestrator, spec section 11 item 6, D14).** After `gate-pass` (status `user-approve`), in the Task worktree: create `.github/tasks/task-harness-runtime-002/` and place there `task-HARNESS-RUNTIME-002-spec.md`, `-plan.md`, `-handoff.md` (byte-identical copies from the Control worktree, hashes recorded) and move the flat `-dev-report.md`, `-questions.md` and `-review.md` (rename inside the Task worktree, hash before and after). The Control worktree flat originals and `state.json` are left untouched (no cleanup). The 18 immutable context revisions stay where they are (their manifests record the legacy location); moving them is a follow-up decision. After the migration: `validate_agents.py --cli` rc 0 (its link checks must still pass), privacy scan of the task directory, detective `verify-writes` by the Coordinator. Then the Task waits at `user-approve` for the human decision; nothing is committed, pushed, merged, deployed or cleaned up.
