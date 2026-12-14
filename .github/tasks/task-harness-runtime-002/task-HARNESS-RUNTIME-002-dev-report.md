# HARNESS-RUNTIME-002 — Developer report, step A (P1, P2, P7 + layout + D7)

- Task: HARNESS-RUNTIME-002 (Orca native supervised orchestration, Method A)
- Step: A (governance text). Steps B (P3, P4 tooling) and C (P5, P6 validators and tests) are not started.
- Worktree: Task worktree `harness-runtime-002`, branch `chore/harness-runtime-002`, base `9f05289`.
- Authority: handoff (sections "Scope and acceptance criteria", "Validation and report"), spec sections 3, 4, 7, 8, 11, plan sections 17, 18.1, 18.2.
- Tiers: all roles `SUPERVISED_FUNCTIONAL` / isolation `UNCERTIFIED`. No role is `CERTIFIED`. `--ready` still fail-closed.
- Outcome: governance text written in the allowlist. Validator and unit test failures remain, and all of them are the expected TOML-caused findings listed in section 4. No commit, push, merge, deploy or cleanup.

## 1. Actions

1. Read the immutable context (handoff, spec, plan) under `.github/tasks/context/task-HARNESS-RUNTIME-002/312f4cc8.../`. That directory is untracked and was not modified.
2. Ran the baseline validator and hardening tests before editing (section 3, commands 1 and 2).
3. Edited the six TOMLs in `.orca/agents/`: added `[invocation.orca]`, moved `writable_paths` and `questions_file` to the layout, and applied the Coordinator capability change.
4. Rewrote `.github/tasks/Roadmap.md` for Method A. Sections 1, 7 and 9 are unchanged. Sections 2, 3, 4 (permission rows and D7), 5 (layout and capture), 6 and 8 are rewritten.
5. Edited `AGENTS.md`: common rules for Method A, D7 and the layout, and the Coordinator row of the role table. The bypass/yolo/auto-approval prohibition is kept.
6. Added a superseded-legacy banner after the frontmatter of the five `.github/agents/*.md` files. No other line changed in them.
7. Created `docs/harness/orca-native.md` (operating guide: tiers, the 18.1 command table, D7 routing, dispatch checklist, probe findings, limits). Added a one-paragraph pointer to `docs/harness/hardening.md`.
8. Ran the validator and tests again and recorded the results (section 3).

## 2. Files changed

| File | Change |
| --- | --- |
| `.orca/agents/coordinator.toml` | `[invocation.orca]` added; `questions_file` and `writable_paths` moved to `task-{task_dir}/`; `can` += `dispatch_worker_via_orca_terminal`, `answer_worker_permission_prompts_in_scope`; `cannot`: `approve_permissions` replaced by `approve_gate_or_own_permissions`; `execute_worker_stage` removed |
| `.orca/agents/orchestrator.toml` | `[invocation.orca]` added; `questions_file` and `writable_paths` moved to the layout (`state.json` stays global) |
| `.orca/agents/developer.toml` | `[invocation.orca]` added; `questions_file` and `writable_paths` moved to the layout |
| `.orca/agents/reviewer.toml` | `[invocation.orca]` added (includes `report_capture`); `questions_file` moved to the layout; `writable_paths` stays `[]` |
| `.orca/agents/qa.toml` | `[invocation.orca]` added; `questions_file` and `writable_paths` (evidence included) moved to the layout |
| `.orca/agents/gate.toml` | `[invocation.orca]` added; `questions_file` and `writable_paths` moved to the layout |
| `.github/tasks/Roadmap.md` | Sections 2, 3, 4, 5, 6 and 8 rewritten for Method A; sections 1, 7, 9 preserved |
| `AGENTS.md` | Common rules (Method A, D7, layout) and Coordinator role row |
| `.github/agents/coordinator.agent.md`, `delegate-coordinator.agent.md`, `luna.agent.md`, `sol.agent.md`, `terra.agent.md` | One superseded-legacy banner line after the frontmatter (+2 lines each) |
| `docs/harness/orca-native.md` | New operating guide |
| `docs/harness/hardening.md` | One-paragraph pointer to the guide (+2 lines) |
| `.github/tasks/task-HARNESS-RUNTIME-002-dev-report.md` | This report (bootstrapping exception, flat path) |

`git diff --stat` for the tracked files: 14 files, 222 insertions, 47 deletions. The new guide and this report are untracked.

### 2.1 TOML content decisions

- `[invocation.orca]` values follow the plan's section 18.1 table exactly: `method = "orca_terminal_tui"`, `surface = "terminal"`, `structured_chat = "probe_only"`, `admission = "supervised_functional"`, `isolation = "uncertified"`. Models and efforts are literal in each `argv_template`: Coordinator sonnet-5-5 high; Orchestrator gpt-6.2-sol medium; Developer haiku-5-5 medium; Reviewer gpt-6.1-terra high; QA gemini-4-neon-low low; Gate gemini-4-hydrogen-low low.
- `candidate_command` / `candidate_launch` and `launch_enabled = false` are unchanged in every TOML.
- Keys added beyond the handoff's list, for consistency with the spec and plan: `launcher`, `argv_template`, `write_check = "detective"` (spec section 8.3), `admission_required = true` (spec section 4), and `report_capture` (Reviewer only, plan 18.1).
- `write_gate` values follow the enum `native_sandbox | native_prompts | none`. Orchestrator and Reviewer use `native_sandbox`, since the sandbox is the enforcing part; their prompts are covered by `permission_answerer = "coordinator"`. Developer and Coordinator use `native_prompts`. QA and Gate use `none`.
- `permission_answerer`: Coordinator's own prompts and Gate's are `human` (D7(b)). Orchestrator, Developer, Reviewer and QA are `coordinator` (D7(a)). QA is `coordinator` rather than the table's "n/a", because D7 covers QA and no prompt is expected from agy.

### 2.2 Decision on `questions_file` (beyond the handoff's listed writable_paths)

The handoff lists `writable_paths` as the only layout change. Each TOML also has `questions_file = ".github/tasks/task-{task}-questions.md"`. I moved it to `task-{task_dir}/` as well, so the questions path agrees with the writable path. As a result the validator reports `Question authority/path` for every role (section 4). If the Coordinator prefers to keep the flat `questions_file` until step C, that is a one-line revert in each TOML. The layout is the spec's rule, so I did not keep the flat value.

## 3. Commands run and results

Working directory: the Task worktree. Real outputs, abbreviated where noted.

### Command 1 — baseline, before edits

```text
py -3 tools/scripts/validate_agents.py --cli
[OK] claude 2.1.340 help
[OK] codex 0.174.0 help
[OK] agy 1.5.26 help
[OK] coordinator.toml ... [OK] gate.toml
[OK] TOML/YAML, sequence, declared scope, state template and local links (not sandbox certification)
EXIT=0
```

### Command 2 — baseline, before edits

```text
py -3 -m unittest discover -s tools/scripts -p test_harness_hardening.py -v
Ran 28 tests in 0.779s
OK (skipped=1)
Skip: test_symlink_alias_refused — "Host does not permit symlink fixtures; junction test is separate"
EXIT=0
```

Baseline: 27 PASS, 1 SKIP, matching the Task's reported baseline.

### Command 3 — after edits (the handoff's validator command)

```text
py -3 tools/scripts/validate_agents.py --cli
[OK] claude 2.1.340 help / [OK] codex 0.174.0 help / [OK] agy 1.5.26 help
[FAIL] coordinator.toml
[FAIL] orchestrator.toml
[FAIL] developer.toml
[FAIL] reviewer.toml
[FAIL] qa.toml
[FAIL] gate.toml
[FAIL] coordinator: Question authority/path
[FAIL] coordinator: Write permission matrix
[FAIL] coordinator: Common prohibitions
[FAIL] orchestrator: Question authority/path
[FAIL] orchestrator: Write permission matrix
[FAIL] developer: Question authority/path
[FAIL] developer: Write permission matrix
[FAIL] reviewer: Question authority/path
[FAIL] qa: Question authority/path
[FAIL] qa: Write permission matrix
[FAIL] gate: Question authority/path
[FAIL] gate: Write permission matrix
EXIT=1
```

Twelve role-level failures. Each one is explained in section 4. No failure comes from `[invocation.orca]`: the validator does not check the new block, and the `candidate_command` argv, `launch_enabled`, models, efforts and the `--cli` flag checks all still pass.

### Command 4 — after edits (the handoff's unit-test command)

```text
py -3 -m unittest discover -s tools/scripts -p test_harness_hardening.py -v
... 26 tests ok ...
FAIL: test_static_roles_and_docs_links (test_harness_hardening.Configuration.test_static_roles_and_docs_links)
  AssertionError: Lists differ: ['Question authority/path', 'Write permission matrix', 'Common prohibitions'] != []
Ran 28 tests in 0.828s
FAILED (failures=1, skipped=1)
EXIT=1
```

Result: 26 PASS, 1 FAIL, 1 SKIP. The only failing test is `test_static_roles_and_docs_links`, which runs `validate_role` on the six TOMLs and fails with the Coordinator's three findings. The Coordinator findings are shown above. This is the same TOML-caused set as command 3. `test_bypass_and_false_readiness_are_rejected` still passes, so the bypass and `launch_enabled` checks hold. The test stops at its first assertion, so it never reaches `validate_files()`. That check is run by the CLI in command 3, which reports no configuration, state-template or Roadmap/AGENTS link error.

### Command 5 — `--ready` (fail-closed check)

```text
py -3 tools/scripts/validate_agents.py --ready  -> EXIT=1
```

Expected 2 when no other errors exist. The exit is 1 because the validation errors from command 3 take precedence over the blocked code (`main()` returns 1 on any error). The check that matters, `launch_enabled = false` in every TOML, passes. `--ready` is still fail-closed. Once step C clears the errors, `--ready` should return 2. That is not yet verified.

### Command 6 — privacy and whitespace

```text
privacy grep for local absolute-path markers over the changed files
.github/agents/terra.agent.md:35: ... `<LOCAL_ROOT>` ... `<OPERATIONAL_ROOT>` ...
git diff --check -> EXIT=0 (clean)
```

The only personal-path match is in `.github/agents/terra.agent.md` line 35. It is pre-existing, not part of my edit, and the handoff forbids other edits to that file. It is recorded here for the user to decide. My new and changed text has no personal paths.

## 4. Expected vs unexpected failures

### Expected: caused only by the new TOML layout and the Coordinator capability change

These belong to step C, which updates `validate_agents.py` (`EXPECTED_WRITES`, `questions_file` check and `COMMON_DENIES`) and the matching unit-test fixtures.

| Finding | Roles | Cause |
| --- | --- | --- |
| `Write permission matrix` | coordinator, orchestrator, developer, qa, gate | `writable_paths` moved to `task-{task_dir}/...` (and `context/<revision>/`, `evidence/` under the Task dir). The validator's `EXPECTED_WRITES` still lists the flat paths. |
| `Question authority/path` | all six | `questions_file` moved to `task-{task_dir}/`. The validator still expects the flat path. See section 2.2. |
| `Common prohibitions` | coordinator | `approve_permissions` replaced by `approve_gate_or_own_permissions` as the handoff requires. The validator's `COMMON_DENIES` still requires `approve_permissions`. |

The reviewer's `writable_paths` is `[]` and unchanged, so it has no write-matrix finding.

### Unexpected: none

No failure outside these three categories was seen. The `--cli` help checks, models, efforts, `launch_enabled`, the argv checks of the existing `candidate_command`/`candidate_launch`, the sequence, the orchestrator state checks, the Roadmap and AGENTS link check and the bypass regression all pass.

### Not run

- The `validate_agents.py --ready` result is not a PASS. It exits 1 for the expected reason above, not 2. The Coordinator should treat that as "not yet verified".
- No runtime check of `[invocation.orca]` argv was run. The validator does not check that block, and no worker was launched. Step C adds that coverage if the Coordinator asks.

## 5. Acceptance criteria evidence (step A scope)

| Criterion (handoff / spec) | Evidence | Status |
| --- | --- | --- |
| 1. Six TOMLs: `[invocation.orca]` with method, argv from 18.1, surface, structured_chat, write_gate, permission_answerer, admission, isolation | Section 2.1 and the six files | Done (checked by reading; validator does not check the block) |
| 1. Exact provider, model and effort | Argv literals in section 2.1, same as the Roadmap table | Done |
| 1. `candidate_command` and `launch_enabled = false` preserved | `git diff` shows no change to those lines | Done |
| 1. `writable_paths` moved to the layout | Six TOMLs | Done; validator failures expected (section 4) |
| 1. Coordinator `can` and `cannot` changes | `coordinator.toml` | Done; `COMMON_DENIES` failure expected (section 4) |
| 2. Roadmap sections 2, 3, 4 (permission rows), 5, 6, 8 for Method A, tiers, D7, returns flow, Reviewer capture, detective write-check; gate replan consumes zero returns; rest preserved | `Roadmap.md`; sections 1, 7 and 9 diff-verified unchanged | Done |
| 3. AGENTS.md aligned to D7, layout and Method A; bypass prohibition kept | `AGENTS.md` | Done |
| 4. Superseded banners in five `.github/agents/*.md`, nothing else | Five files, +2 lines each | Done |
| 5. `docs/harness/orca-native.md` (18.1 table, tiers, probe findings with refs to sections 14 and 16, limits); one-paragraph pointer in `hardening.md` | Guide and hardening diff (+2 lines) | Done |
| Exact tier names; isolation UNCERTIFIED; supervised admission per Task; detective write-check; fail-closed launch | Roadmap section 3 and 8, guide section 1 and 6 | Done (text) |
| Layout rule for new content; Wave folder rule; historical flat files untouched | Roadmap section 5; no historical file edited | Done |
| Forbidden files untouched | `git status` lists only the allowlisted files; `tools/scripts/*`, CLAUDE.md, skills, `orca.yaml`/`orca.yml`, state files, SMOKE-001 files and the context directory untouched | Done |
| Validator and unit test results recorded | Section 3 | Done (failures explained) |

## 6. Limitations

- Step A is text and TOML only. The validator and the regression tests still encode the flat paths and `approve_permissions`, so the tree is not green until step C. The handoff expects this.
- `[invocation.orca]` is not validated by any script yet. Its correctness rests on the reading and comparison with plan section 18.1 in section 2.1.
- The Reviewer's read-only property is described as `UNCERTIFIED` everywhere it appears, and the guide records the O3-terminal observation as a single-tool result.
- The guide's probe table is a summary. The full attempt tables are in the plan's sections 14 and 16, which are not in this repository, so the references point at them by section number.
- Probe O5 (full report delivery) is recorded as open. Capture depends on the session-record hash check, which is not yet implemented (step B or later).
- `write_gate` for Orchestrator and Reviewer is `native_sandbox`, which simplifies the table's "native sandbox + prompts". The `permission_answerer` key carries the prompt part.
- No commit, push, merge, deploy or cleanup. The Task worktree has the new untracked guide and this report, plus the modified tracked files in section 2.

---

# HARNESS-RUNTIME-002 — Developer report, step B (P3 state machine, P4 admission and detective checks)

- Task: HARNESS-RUNTIME-002. Step: B (P3, P4). Step A content above is preserved unchanged. Step C (P5 validators, P6 tests) is not started.
- Authority: handoff step B, spec sections 3, 7, 8, 11, plan sections 5, 6, 13, 15, 17, 18.3.
- Tiers: unchanged. All roles `SUPERVISED_FUNCTIONAL` / `UNCERTIFIED`. `launch-check` is closed (exit 2 on the fixture path). No commit, push, merge, deploy or cleanup.

## B.1 Changed files (allowlist only)

| File | Change |
| --- | --- |
| `tools/scripts/harness_state.py` | New. State machine (`init`, `show`, `begin`, `finish`, `apply`), v1 read, v2 additive writes, atomic replace, exclusive lock file, Orchestrator-only writer. |
| `tools/scripts/harness_guard.py` | Added `LAYOUTS`, `task_dir`, `task_artifact` via `artifact(..., layout="task")`, `wave_artifact`, `reject_case_collisions`, `is_legacy_flat`, `assert_task_write`, `admit`, `role_allowlist`, `snapshot_tree`, `verify_writes`, `write_json_atomic`; `layout` parameter on the context functions; CLI subcommands `task-path`, `wave-path`, `admit`, `snapshot`, `verify-writes`. `launch-check` body unchanged except the layout argument. |
| `.github/tasks/state.template.json` | `schema_version` 2; added `task_dir`, `artifact_layout`, `launch` (`method`, `admissions`), `dispatches`, `returns_log`, `continuations`. All v1 keys kept. |

No other file was edited by this step. The validator, tests, governance text, CLAUDE.md, skills, orca settings, live state and the context directory are untouched.

## B.2 Design decisions

1. **Layout versus legacy defaults.** The existing hardening suite calls `artifact(task, kind)` and writes flat fixtures directly, and it must keep its results. `artifact()` therefore defaults to `layout="legacy"`. Layout-aware callers pass `layout="task"`. The CLI context commands default to `task`. Library defaults are `legacy` until Step C migrates the suite. This is a deliberate gap, not an oversight.
2. **Legacy writes.** Historical flat names are readable but refused as write targets at the CLI boundary (`assert_task_write`, `LEGACY_READ_ONLY`). Library functions keep their legacy behaviour for the suite.
3. **Bootstrapping.** This Task's own spec and plan remain flat. Context commands for them need `--layout legacy` for reads, and the CLI refuses to publish them. The Orchestrator's final migration (after Gate PASS) is the only route to a task-layout copy.
4. **Admission record location.** `state.json` `launch.admissions` is a **list** (one record per role), not the single `launch.admission` object named in the plan. `admit` requires: matching `task` and `role`, `tier == supervised_functional`, `recorded_by == "human"` with `human: true`, `expires_at` present and in the future. Self-authored (role-id author) and non-human records are rejected. `admit` is read-only, and nothing in the tooling authors a record.
5. **Replan.** Gate replan maps to `planned` and consumes no return. This is decision D3 as recorded in plan section 13.
6. **Verdicts require a finished worker.** A stage event (reviewer-pass, qa-fail, gate-pass, ...) is refused unless the latest dispatch for the current stage is the stage's role with outcome `done`. Lost, failed or exited workers keep the stage and consume no return.
7. **Third return.** The third counted return forces `coordinator-review`. `begin` is refused there until `human-continue` is applied with a human reference.
8. **Snapshot scope.** `snapshot` hashes every file except `.git` and `__pycache__`. Both exclusions are recorded in the output. Performance on a tree with large dependency folders has not been measured.
9. **Detective labelling.** `snapshot` and `verify-writes` output carries `"check": "detective"` and `"enforcement": "none"`.

## B.3 Defects found and fixed during self-check

- `admit` read `admission_required` from `[invocation]`. The TOMLs declare it under `[invocation.orca]`. Fixed in `harness_guard.py` (it now returns PASS or the correct reason, not `ADMISSION_POLICY`).
- The state CLI received `--control` before the subcommand. argparse needs the subcommand first. This was a fixture-helper error, not a product defect; the helper was corrected.
- The `apply` state machine allowed a stage verdict without a finished stage worker. Fixed by the rule in B.2.6.

## B.4 Commands and results

Command A — existing hardening suite (from the Task worktree):

```text
py -3 -m unittest discover -s tools/scripts -p test_harness_hardening.py
Ran 28 tests. FAILED (failures=1, skipped=1)
FAIL: test_static_roles_and_docs_links  (the same Step C item recorded in step A)
```

So 26 pass, 1 skip, and the one failure that Step A already recorded and Step C owns. No new failure.

Command B — self-check, run from a fresh system temporary directory against a disposable git fixture (`git init` plus a `git worktree` pair). Fixtures are created and removed by the check itself, and the real `state.json` is never touched. The script is kept outside the repository:

```text
cd "$(mktemp -d)" && py -3 -X utf8 ./selfcheck.py
Ran 18 tests. OK (skipped=1)
```

Coverage: init is Orchestrator-only and writes v2; no verdict without a finished stage worker; one active worker and role match; full return path with duplicate verdict counted once; third return forces `coordinator-review`, blocks dispatch, and accepts a human continuation; gate replan consumes zero returns; illegal transitions refused; lost worker consumes no return; v1 read and additive upgrade; other-Task state untouched; lock blocks and is released; atomic failure keeps the original file and leaves no temp; unfinished state cannot be replaced; task-layout and legacy read-only builders; Wave paths; case collision and traversal rejection; admission matrix (missing, expired, self-authored, non-human, wrong task, wrong role, wrong tier, and a read-only check that leaves bytes unchanged); pycache excluded and no absolute path in snapshot output; verify-writes matrix (allowlisted PASS, outside allowlist FAIL, reviewer FAIL, `state.json` by non-Orchestrator FAIL, Orchestrator allowed with explicit extras); `launch-check` exits 2 with `SANDBOX_UNVERIFIED` on a fixture with a synced context.

SKIPPED: `symlink` refusal (`LINK_REFUSED`). Creating a symlink is not permitted in this session. Not verified.

Command C — direct `launch-check` on the real worktrees was **not** a valid closed-path check: passing the same directory as control and task root is refused by `verify_pair` (exit 1). The exit-2 evidence is the fixture run in Command B.

## B.5 Acceptance evidence (step B scope)

| Criterion | Evidence |
| --- | --- |
| State machine with fixing and coordinator-review | Command B, return-path and third-return tests |
| One active worker | Command B, `ACTIVE_WORKER` refusal |
| Verdict counted once by id, retry included | Command B, duplicate `V1` → `counted_now` false |
| Gate replan consumes zero returns | Command B, replan test |
| Third return blocks dispatch until human continuation | Command B, `begin` refused and `human-continue` gated |
| Atomic persist, `json.load` validation, temp sibling | Command B, atomic failure test |
| v1 readable, v2 additive | Command B, v1 upgrade test |
| Task-dir layout with lowercased `task_dir`, Wave folders | Command B, layout and Wave tests |
| Legacy flat read kept, writes refused | Command B; CLI refuses legacy publish |
| Case collision and traversal rejected | Command B |
| `admit` checks, never authors | Command B, admission matrix including byte-identical state |
| `snapshot`/`verify-writes` detective, labelled | Command B, verify-writes matrix |
| `launch-check` closed | Command B, exit 2 `SANDBOX_UNVERIFIED` on fixture |
| Hardening suite | Command A, no new failure |

## B.6 Not run / limitations

- Step C validators and tests (P5, P6) were not started. `validate_agents.py` was not run in this step.
- The symlink refusal path is untested on this host (SKIP, see Command B).
- Admission records are a process control. Nothing here authenticates a human.
- The detective snapshot does not prevent writes. Its exclusions are documented above.
- The legacy library defaults remain until Step C. Context publication for task-layout Tasks goes through the CLI default.

---

# HARNESS-RUNTIME-002 — Developer report, step C (P5 validators, P6 tests)

- Task: HARNESS-RUNTIME-002. Step: C (P5, P6). Steps A and B above are preserved unchanged.
- Tiers: unchanged. All roles `SUPERVISED_FUNCTIONAL` / isolation `UNCERTIFIED`. No role is claimed as certified. `--ready` stays fail-closed (exit 2).
- Outcome: P5 and P6 are implemented and verified, except plan section 6 item 7 (truncated-transcript rejection). That sub-check is NOT RUN and is raised as BLOCKED question `HR2-C-7T` in `task-HARNESS-RUNTIME-002-questions.md`.
- No commit, push, merge, deploy or cleanup. No TOML, governance text, guard or state tool, CLAUDE.md, skill, orca settings, live state, historical artifact or context directory was edited.

## C.1 Changed files (allowlist only)

| File | Change |
| --- | --- |
| `tools/scripts/validate_agents.py` | Validates the `[invocation.orca]` contract per role (fixed keys, exact argv from the role table, write gate, permission answerer); Task-directory write targets and question paths; Coordinator `can`/`cannot` (D7); no `execute_worker_stage`; Roadmap section 2, 3 and 5 consistency with the TOMLs; CERTIFIED negation check in the Roadmap and the orca-native guide. `--cli` also checks the Orca argv flags against installed help. New `--supervised` report. `--ready` unchanged (exit 2). |
| `tools/scripts/test_harness_hardening.py` | Only the body of `test_static_roles_and_docs_links` changed: it now also asserts the Orca contract and the absence of `execute_worker_stage`. No other line changed. |
| `tools/scripts/test_harness_runtime.py` | New. 80 tests: plan section 6 items 1–10 and the section 15 layout rules. |
| `.github/tasks/task-HARNESS-RUNTIME-002-questions.md` | New. One BLOCKED question (`HR2-C-7T`, plan section 6 item 7). |
| `.github/tasks/task-HARNESS-RUNTIME-002-dev-report.md` | This Step C section appended. Steps A and B unchanged. |

## C.2 Design decisions

1. **Exact Orca argv.** `expected_orca_argv(role)` builds the plan 18.1 template from the model and effort tables. The TOML `argv_template` must equal it, so a changed model, effort or native flag fails. Bypass-looking tokens are rejected by `RISK` and `DANGEROUS_VALUE`.
2. **Write gate per role** follows the Step A mapping: Coordinator and Developer `native_prompts`; Orchestrator and Reviewer `native_sandbox`; QA and Gate `none`.
3. **Permission answerer** follows D7: Coordinator and Gate `human`; Orchestrator, Developer, Reviewer and QA `coordinator`.
4. **Coordinator denial.** The required denial for the Coordinator is `approve_gate_or_own_permissions`. Every other role keeps `approve_permissions`.
5. **CERTIFIED.** A `CERTIFIED` token in the Roadmap or the guide fails unless its line also carries a negation (for example "No role qualifies"). `UNCERTIFIED` does not match, because `\b` does not apply inside the word. Findings give line numbers and never echo the line, so `--supervised` output cannot carry the token.
6. **Roadmap/TOML consistency.** Section 2 rows are parsed. Model, effort and admission tier must match each role's TOML. The three tier names must appear in the Roadmap and the guide. Section 5 must keep the `task-{task_dir}` layout.
7. **`--ready`.** Still exits 2 for six unverified roles. The `[OK]` summary is replaced by a BLOCKED line, and the output has no PASS or CERTIFIED token.
8. **`--supervised`.** Prints one `[SUPERVISED]` line per consistent role and a `[REPORT]` line. It reads no admission record, grants nothing, and exits 0 only when the contract is consistent.
9. **Layout.** The validator's `EXPECTED_WRITES` and `QUESTIONS_FILE` use `.github/tasks/task-{task_dir}/`. No flat legacy target is listed.

## C.3 Defects found and fixed during self-check

Found by re-reading the new code before the first run (fixed before running):

- Two test calls passed two-argument lambdas to a one-argument helper.
- Two assertions expected a `role:` prefix that the validator's messages do not carry.
- A reviewer write test wrote the same bytes as the fixture, so no change was detected. A developer test reused the same content, so the second change was not detected. Both now write different bytes.
- A local variable named `secret` triggered the privacy guard's assignment rule on a fixture value. Renamed.
- `--cli` appended to the parsed TOML list in place. It now builds a new list.

Found by the first run of the new suite: one failure. `upgrade()` sets `schema_version` to 2 by design, and the test expected 1. The assertion now skips that key. The suite was then rerun in full (C.4).

## C.4 Commands and results

All commands ran from the Task worktree with `python -B`, so no bytecode was written by these runs.

```text
py -3 -B tools/scripts/validate_agents.py --cli
[OK] claude 2.1.340 help / [OK] codex 0.174.0 help / [OK] agy 1.5.26 help
[OK] coordinator.toml ... [OK] gate.toml
[OK] TOML/YAML, sequence, declared scope, Orca invocation, Roadmap consistency and local links (not sandbox certification)
EXIT=0
```

```text
py -3 -B tools/scripts/validate_agents.py --ready
[OK]/[BLOCKED] lines for all six roles (SANDBOX_UNVERIFIED)
[BLOCKED] --ready: fail-closed until a verified runtime adapter exists (exit 2)
EXIT=2        (step A recorded EXIT=1 because of the Step A validator findings)
```

```text
py -3 -B tools/scripts/validate_agents.py --supervised
[SUPERVISED] coordinator ... gate: tier=SUPERVISED_FUNCTIONAL, isolation=uncertified (six lines)
[REPORT] SUPERVISED_FUNCTIONAL contract consistent. No admission is granted or read here. Isolation is UNCERTIFIED for every role.
EXIT=0
```

```text
py -3 -B -m unittest discover -s tools/scripts -p test_harness_hardening.py
Ran 28 tests. OK (skipped=1)
27 PASS, 1 SKIP (test_symlink_alias_refused: host does not permit symlink fixtures; same as baseline)
EXIT=0
```

```text
py -3 -B -m unittest discover -s tools/scripts -p test_harness_runtime.py
Ran 80 tests. OK (skipped=2)
78 PASS, 2 SKIP:
  test_real_symlink_refused_when_host_permits: NOT RUN (host denies symlink fixtures; the synthetic LINK_REFUSED test covers the rule)
  test_truncated_transcript_marker_rejected: NOT RUN (no capture tool; BLOCKED HR2-C-7T)
tearDownModule: repository digest of .github/tasks, .orca/agents, docs/harness, tools/scripts, AGENTS.md, CLAUDE.md unchanged by the suite
EXIT=0
```

```text
git diff --check                                  EXIT=0 (clean)
harness_guard.py scan on validate_agents.py, test_harness_runtime.py,
  Roadmap.md, AGENTS.md, the questions file        PASS (no findings)
harness_guard.py scan on test_harness_hardening.py   FAIL: personal-path and secret categories
```

The scan FAIL on `test_harness_hardening.py` is pre-existing. The same lines (45, 170–172, 180–182, 208, 303) carry the same categories in the HEAD version (checked with `git show HEAD:`). They are deliberate fixture literals in existing tests. Step C was allowed to change only `test_static_roles_and_docs_links`, so they were not touched. The Coordinator should decide whether they need a fixture rewrite. Step A's pre-existing `terra.agent.md` match is still outside this step.

Results were checked after the final edits, with the same commands.

## C.5 Acceptance evidence (step C scope)

| Criterion (handoff / plan) | Evidence | Status |
| --- | --- | --- |
| `[invocation.orca]` keys and fixed values | `validate_role` checks; `TomlContract.test_real_contract_and_orca_block` | PASS |
| Exact model, effort and native flags; no bypass | `expected_orca_argv`; `test_orca_contract_mutations_rejected` (15 mutations × 6 roles); `--cli` checks argv flags against installed help | PASS |
| `write_gate` and `permission_answerer` per role | `WRITE_GATE`, `PERMISSION_ANSWERER`; mutation tests | PASS |
| `EXPECTED_WRITES` and question path use the Task directory; no flat targets | `Layout.test_validator_templates_have_no_flat_write_targets`; `test_layout_and_flat_paths` | PASS |
| Coordinator `can` and `cannot`; `execute_worker_stage` absent | `test_coordinator_capabilities_and_denials`; `test_no_legacy_execute_stage_capability_anywhere` | PASS |
| Tier names in Roadmap and guide; no role claims CERTIFIED | `validate_tier_text`; `RoadmapConsistency.test_certified_claim_detected_without_echoing_line`; `test_negated_certified_sentence_accepted` | PASS |
| Roadmap/TOML inconsistencies rejected | `RoadmapConsistency` effort, model and tier tests | PASS |
| `--ready` exit 2, never PASS or CERTIFIED | `ValidatorReports.test_ready_exits_two_blocked_and_prints_no_pass_or_certified` | PASS |
| `--supervised` report never PASS or CERTIFIED | `ValidatorReports.test_supervised_report_grants_nothing_and_prints_no_pass_or_certified` | PASS |
| Plan 6.1 TOML contract | `TomlContract` (real and mutated) | PASS |
| Plan 6.2 validator and `--ready` | `ValidatorReports`, `RoadmapConsistency` | PASS |
| Plan 6.3 admission (missing, expired, wrong task, wrong role, non-human, self-authored) | `Admission` (13 tests), read-only check | PASS |
| Plan 6.4 detective write verification, links, traversal, aliases | `WriteVerification` (Reviewer, Developer, QA, Gate, Orchestrator, state.json, link, snapshot exclusions, traversal, case alias, junction) | PASS, except real symlink: NOT RUN on this host (synthetic test PASS) |
| Plan 6.5 state machine, return counter, v1/v2, atomic replace, lock | `StateMachine` (legal and illegal transitions, one worker, verdict once per id, third return, replan, v1 read, atomic failure, lock, occupied state) | PASS |
| Plan 6.6 return routes and fixing path | `StateMachine.test_return_routes_and_owners`, `test_fixing_path_reruns_reviewer_before_qa`, `test_gate_replan_consumes_no_return_and_does_not_reset` | PASS |
| Plan 6.7 capture | Verbatim hash equality and leak block PASS. Truncation marker NOT RUN, BLOCKED `HR2-C-7T` | PARTIAL, BLOCKED |
| Plan 6.8 privacy and paths | Changed governance and tooling files have no findings; INC-2 layout regression; placeholders | PASS |
| Plan 6.9 preservation | `tearDownModule` digest check; all writes in temporary fixtures; historical flat files asserted in place | PASS |
| Plan 6.10 existing 27 tests keep passing | Hardening suite: 27 PASS, 1 SKIP | PASS |
| Section 15 layout regressions | `Layout` class | PASS |

## C.6 Not run and limitations

- **Plan 6.7 truncation marker: NOT RUN.** The test is a SKIP with a NOT RUN message. Question `HR2-C-7T` asks for a decision. The step ends with `BLOCKED: HR2-C-7T`.
- **Real symlink refusal: NOT RUN on this host** (the test skips). The synthetic link test covers the rule. The junction test patches `Path.is_junction`; it does not create a real junction.
- **Pre-existing privacy scan FAIL on `test_harness_hardening.py`** (C.4). Needs a Coordinator decision.
- **Static checks only.** The validator does not run a provider, Orca, the sandbox or a human prompt. Those remain NOT RUN (probes O1–O6 are in the plan). `--cli` only reads installed help.
- **`--ready` remains exit 2.** Exit 2 is the correct fail-closed result here, not a pass.
- **Admission is a process control.** `admit` checks the record and cannot prove a human decision.
- **Bytecode.** The suites ran with `-B`. `tools/scripts/__pycache__/` (gitignored) already held `.pyc` files from steps A and B, dated before this step. It was not deleted.
- **Legacy library defaults** from step B remain. The new suite covers both layouts. The existing hardening suite was not migrated, because that is outside step C's allowance.

## Fixing 1 (step D) — after Reviewer RETURN, verdict RT2-REVIEW-1

Scope: plan section 21 (R1–R5, F6, F7). Steps A–C above are kept unchanged. Shared return counter is 1; this step does not consume a return. Nothing was committed, pushed or merged.

### D.1 Changed files (allowlist only)

- `tools/scripts/harness_guard.py` — R1, R2, R3, R4 (publication check).
- `tools/scripts/harness_state.py` — R4 (initialization check and archive location), F6, F7.
- `tools/scripts/test_harness_runtime.py` — new and updated tests for R1–R4, F6, F7.
- `.github/tasks/task-HARNESS-RUNTIME-002-dev-report.md` — this section only.
- `.github/tasks/state.template.json` — **not changed**. It already stores `worktrees: []`, so no archive-path or worktree-path field was needed.

### D.2 Changes by finding

**R1 — fail-closed detective snapshot.** `snapshot_tree` passes an `onerror` handler to `os.walk`. An unlistable directory raises `Blocked` with `SNAPSHOT_INCOMPLETE` and names only the worktree-relative path. No detective PASS is possible from an incomplete walk. Every detective output (`snapshot`, `verify-writes`) carries a `coverage` field: files under the inspected root only; files outside it are NOT covered. The function docstring states the same limit. The Roadmap's broader outside-root wording was not edited, because it is outside the allowlist (see D.5).

**R2 — admission bound to the role contract.** `admit` requires, for the record that matches the role: a non-empty identifier (`record_id`, safe-token alphabet); a human approver (`approved_by`, non-empty, not a role name, plus the existing `recorded_by: human` and `human: true` checks); a decision time (`decided_at`, timezone-aware, not in the future); `model` equal to the role TOML `provider.model`; `effort` equal to the role TOML `provider.reasoning_effort`; the Task; and the tier. Each failure has its own reason code (`ADMISSION_RECORD_ID`, `ADMISSION_APPROVER`, `ADMISSION_DECISION_TIME`, `ADMISSION_MODEL`, `ADMISSION_EFFORT`, plus the existing codes). A PASS result carries `label: "process control, not authentication"`. Decision: the record's `tier` keeps the lowercase TOML token `supervised_functional`, which is what the role TOML declares. The Roadmap name `SUPERVISED_FUNCTIONAL` is not stored in records.

**R3 — `paths` layout option.** `paths` takes `--layout {task,legacy}`, defaulting to `task`. `legacy` is read-only compatibility. Tests run through the CLI entry point (`guard.main`) with both layouts, and also check that the wrong layout is refused. The worktree identity is patched in those tests, so they make no Git call.

**R4 — case-insensitive Task identity and archive placement.** `known_task_ids` collects spellings from flat legacy artifacts, Task-directory artifacts and evidence, `state.json`, and state archives inside `.github/tasks/` or a Task directory. An unparseable archive fails closed (`TASK_INVENTORY_UNREADABLE`). `assert_unique_task` refuses a new id that differs from a known one only by case (`TASK_ID_CASE_COLLISION`). It runs in `init_state` and in `publish_context`, inside the context lock. Finished-Task archives now go to `.github/tasks/task-<finished id lowercased>/state.<archive name>.json`. Historical `.github/tasks/state.*.json` files are never read for writes and are not moved. One existing assertion changed on purpose: the archive path in the state-replacement test now points to the Task directory.

**F6 — dispatch identifiers.** `begin` and `finish` use `safe_dispatch_id`: letters, digits, `_`, `.`, `-`; first character alphanumeric; maximum 80 characters; `..` refused. Path-like, empty, leading-punctuation and spaced ids raise `ValueError`. The retroactive handle `term-b81e1458-71b4-4566-bf69-5bd4ad16fc01` and `term_…` / `ctx_…` forms are accepted.

**F7 — worktree identifiers and explicit privacy refusals.** `init_state` stores `worktrees: [{id, branch, base_branch, base_sha}]` with an identifier (default `task`) and an optional validated branch. No path key is written. `init` takes `--worktree-id` and `--worktree-branch`. `save` refuses any state containing a personal path and reports `REFUSED` with `PRIVACY_REFUSED: category <category>; nothing written`. `main` maps guard-side `PRIVACY:` errors to the same explicit form. Neither message echoes the matched text.

**R5 — wording.** The capture and preservation claims in steps C.4–C.5 are component-level evidence only. Concretely:

- `Capture` tests (verbatim hash equality and leak blocking) exercise the digest and privacy functions. They do not exercise a session-record capture procedure, because none exists in the repository. Their tests are unchanged.
- The `Layout` and historical-file checks inspect fixtures and selected repository paths. They are not a byte-identical comparison of SMOKE-001 artifacts or the probe worktrees.
- The Coordinator's actual preservation evidence is recorded in plan section 21 by reference, not reproduced here: all 14 SMOKE-001 original sources match the archive manifest hashes; SMOKE-001 worktree HEAD `d959003`; original checkout HEAD `73b144b`; probe worktrees untouched apart from their fixture files. This Developer step did not re-run that comparison.
- Truncated-transcript rejection stays **NOT RUN** (`HR2-C-7T`). The test remains a skip with that message.

### D.3 Commands and results (actual)

Commands ran from the Task worktree with `py -3 -B`. The runtime suite was run from `tools/scripts`, as in steps A–C.

| Command | Result |
| --- | --- |
| `py -3 -B -m unittest test_harness_runtime` (before the fix, baseline) | 80 tests, OK, 2 skipped |
| `py -3 -B -m unittest test_harness_runtime` (after the fix) | **112 tests, OK, 2 skipped** (symlink NOT RUN on this host; truncation marker NOT RUN, `HR2-C-7T`) |
| `py -3 -B -m unittest test_harness_hardening` (baseline) | 28 tests, OK, 1 skipped |
| `py -3 -B -m unittest test_harness_hardening` (after the fix) | **28 tests, OK, 1 skipped** (unchanged file) |
| `py -3 -B tools/scripts/validate_agents.py --cli` | **rc 0** |
| `py -3 -B tools/scripts/validate_agents.py --ready` | **rc 2** (fail closed) |
| `launch-check`, real worktrees | Not re-run successfully: the second worktree on this host lacks the Task artifacts the check reads, so it returned `FileNotFoundError` (exit 1). This is an environment limit, not a verdict. |
| `launch-check`, hermetic (context and handoff checks patched inside one in-process call) | Ends in `SANDBOX_UNVERIFIED` (Blocked). Launch remains closed in code. |
| `git diff --check` | **rc 0**, clean |
| Privacy scan (`harness_privacy.findings`) on `harness_guard.py`, `harness_state.py`, `test_harness_runtime.py` and this report | **[] for each: PASS**. `test_harness_hardening.py` is not changed; its pre-existing base exception is unchanged. |

New or updated tests (all pass): `SnapshotFailClosed` (injected unlistable subdirectory and root; coverage label; readable tree still PASS), `Admission` additions (one negative test per R2 field, label, and contract-from-TOML), `TaskIdentity` (case collisions against directories, flat legacy names, state and archives, unparseable archive, publish refused with nothing written, archive placement with historical archive bytes unchanged), `PathsCli` (both layouts through the CLI and wrong-layout refusals), `DispatchIdentifiers` (F6 accept and refuse lists, `finish` validation), `WorktreeIdentifiers` (F7 id-only storage, template stores no paths, save refusal with category, CLI refusal message with lock released).

### D.4 Corrections to earlier steps

- Step C.4 reported "Hardening suite PASS 28, runtime PASS 80". Those counts are correct for the baseline, but they came from fixtures and do not establish the capture or preservation claims (see R5 above).
- Step B and C did not check the real-directory enumeration failure. The Fixing 1 test uses an injected `os.scandir` failure only; see D.5.

### D.5 Not run and limitations

- **Real unlistable-directory fixture: not created.** An earlier attempt inside this step used an ACL deny on a temporary fixture. It was removed on the Coordinator's instruction, and no further ACL changes were made. The restore step of that attempt failed (`icacls` rc 5), so a temporary directory under the system temporary folder may still hold a denied subdirectory. It contains no repository content. The Coordinator should decide whether to clean it up; this step did not change ACLs again.
- **R1 coverage gap remains by design.** Files outside the inspected roots are not detected. The Roadmap wording is broader than this and needs a Coordinator or user edit, because the Roadmap is outside the allowlist.
- **`launch-check` real run not reproduced** (see D.3). The closed behaviour is confirmed only hermetically.
- **Symlink and junction real fixtures: NOT RUN** on this host, unchanged from step C.
- **Truncated-transcript rejection: NOT RUN** (`HR2-C-7T`), unchanged.
- **Tier token** stored as the lowercase TOML value (see D.2, R2). A decision for the Coordinator if the record should carry the uppercase Roadmap name.
- **No new BLOCKED question.** Every requirement in the allowlist was met, so `task-HARNESS-RUNTIME-002-questions.md` was not changed.

## Fixing 2 (step E) — after Reviewer RETURN, verdict RT2-REVIEW-2

Scope: plan section 23 (R2-1 to R2-4). Steps A–D and Fixing 1 above are kept unchanged. The shared return counter stays at 2; this step consumes no return. Nothing was committed, pushed or merged. Permission mode unchanged; no ACL or permission change; no network.

### E.1 Changed files (allowlist only)

- `tools/scripts/harness_guard.py` — R2-1, R2-3.
- `tools/scripts/harness_state.py` — R2-2.
- `tools/scripts/test_harness_runtime.py` — updated and new tests for R2-1 to R2-3.
- `.github/tasks/Roadmap.md` — R2-4 wording only, in the "Detective write-check" bullet.
- `.github/tasks/task-HARNESS-RUNTIME-002-dev-report.md` — this section only.
- `docs/harness/orca-native.md` — **not changed**. It does not repeat the root-coverage claim. Its sentence "A harmful write outside the repository is not covered by repository checks" is consistent with the corrected Roadmap.

### E.2 Changes by finding

**R2-1 — detective inventory.** `SNAPSHOT_EXCLUDED` is now `(".git",)`. `__pycache__` directories are inventoried like any other directory. Expected bytecode is authorized only by explicit `--allow` patterns. Every detective output carries `check: detective`, `enforcement: none` and the coverage text (`DETECTIVE_LABELS`): the snapshot result, the `--out` summary, the written snapshot file, `verify-writes` output, and the BLOCKED or FAIL output of the detective actions.

**R2-2 — archive content validated before any write.** `init_state` runs the privacy check and a new absolute-path policy on the archived legacy state and on the new state before anything is written. The absolute-path policy (`ABSOLUTE_PATH_REFUSED`, category `absolute-path`) covers drive-letter, UNC and POSIX forms. No matched text is echoed. The archive goes to a validated temporary sibling and is then replaced atomically; it is never overwritten. The state write is passed as a callback (`write_state`) from the CLI init path. If that write fails, the archive created by the call is removed, and the Task directory is removed too when the call created it. The old state is replaced only by the atomic `save`. `save` applies the same policy, so a state holding another absolute path is refused there too.

**R2-3 — Task identity occupancy.** Every existing `.github/tasks/task-*` directory occupies its lowercased identity, including an empty or context-only one. The accepted spelling must come from authoritative metadata: state files and artifact names, top-level or inside the Task directory, and flat legacy names. An occupied identity with no authoritative spelling is refused with `TASK_IDENTITY_UNESTABLISHED`, and nothing is written. Case-only variants keep failing with `TASK_ID_CASE_COLLISION`.

**R2-4 — Roadmap wording.** The "Detective write-check" bullet now says that the check covers only the task and control roots it is given. Writes outside those roots are not covered. They are handled by human supervision and by the native sandbox where one exists.

### E.3 Design decisions (Developer choices, for Coordinator review)

- The absolute-path policy also applies in `save`. F7 says all absolute local paths are refused, not only personal-home paths, so the shared check is the consistent reading. The Coordinator may narrow it.
- Context manifests are **not** a spelling source. A context-only directory therefore refuses instead of guessing. The plan names state and artifact names only.
- The archive is written under the state lock that the init path already holds. No separate lock was added.
- A concurrent-creation test was not added. The acceptance wording says "as applicable", and the existing state and context locks already serialize these writers.

### E.4 Commands and results (actual)

The default `python` on this host is 3.10 and cannot import `tomllib`. Every run used the Python 3.13 installation on this host with `-B`.

| Command | Result |
| --- | --- |
| `test_harness_runtime.py`, baseline before this step | 112 tests, OK, 2 skipped |
| `test_harness_runtime.py`, after the first edit to the guard and state, before the test update | 1 failure: the old assertion that `__pycache__` is excluded. It encoded the R2-1 defect and was replaced, not weakened. |
| `test_harness_runtime.py`, after the fix | **130 tests, OK, 2 skipped.** The skips are the symlink fixture (NOT RUN on this host) and the truncation marker (NOT RUN, `HR2-C-7T`). |
| `test_harness_hardening.py`, baseline | 28 tests, OK, 1 skipped |
| `test_harness_hardening.py`, after the fix | **28 tests, OK, 1 skipped** (file not changed) |
| `validate_agents.py --cli` | **rc 0** |
| `validate_agents.py --ready` | **rc 2** (fail closed, `SANDBOX_UNVERIFIED` for gate) |
| `harness_guard.py launch-check`, real pairing: this Task worktree and the control worktree, role `developer`, all-zero revision | **BLOCKED, rc 2** (`CONTEXT_BUSY`). Launch stays closed. |
| `git diff --check` (tracked files) | **rc 0**, clean |
| Whitespace and tab scan of the untracked changed files (`harness_state.py`, the test file) | 0 lines |
| `harness_guard.py scan` (privacy) on `harness_guard.py`, `harness_state.py`, `test_harness_runtime.py` and `Roadmap.md` | **PASS** for each, no findings |
| Dispatch markers `begin` / `finish` (`rt2-dev-fix2`) | **Not run by this Developer turn.** Both are state writes, and `harness_state.py` accepts them only from the Orchestrator role. The Orchestrator records them. |
| Mutation checks (reverting each fix to confirm its test fails) | **Not run.** |

New or updated tests:

- `PycacheInventory`: an unauthorized write inside `__pycache__` is detected for the developer and reviewer roles; bytecode passes only with an explicit allow pattern.
- `DetectiveLabels`: labels on the snapshot result, on the `--out` summary and on the written file, and on the BLOCKED output of a snapshot. The CLI tests patch the worktree identity, so they make no Git call.
- `ArchiveAtomicity`: a legacy state with a personal path, one with another POSIX absolute path, and one with a drive-letter path are each refused before any write. The CLI init refusal reports only the category. A failing state write removes the new archive and the directory it created, and the old state bytes are unchanged. A successful init writes the archive and then the state. `save` refuses another absolute path with a category.
- `TaskDirectoryOccupancy`: an empty directory and a context-only directory each refuse with `TASK_IDENTITY_UNESTABLISHED` for both spellings, for init and for publication, and publication writes nothing. A directory with an authoritative spelling is accepted for the same spelling and refused for a case variant. An unrelated empty directory does not block a new identity.

### E.5 Not run and limitations

- **Real unreadable-directory fixture:** not created. No ACL change was made in this step.
- **Mutation checks:** not run. The new tests pass against the new code. The one pre-existing test that failed before its update is the only observed pre-fix failure.
- **Symlink and junction real fixtures:** NOT RUN on this host, unchanged.
- **Truncated-transcript rejection:** NOT RUN (`HR2-C-7T`), unchanged.
- **Dispatch markers** `begin` and `finish`: owned by the Orchestrator (see E.4).
- **Context manifests as a spelling source:** excluded by design (see E.3). The Coordinator decides whether that should change.
- **No new BLOCKED question.** Every requirement fit the allowlist, so `task-HARNESS-RUNTIME-002-questions.md` was not changed.

---

## Fixing 3 (step F) — after Reviewer round 3 RETURN, verdict RT2-REVIEW-3, decision D8 (USER-2026-12-09-CONT-1)

Scope: plan section 26 (D8, D12, D13, D14 wording). Finding addressed: R3-1 (single-component POSIX absolute paths bypassed the policy). Nothing was committed, pushed or merged. The permission mode was not changed. No ACL or permission was changed. Helper scripts lived only in a system temporary directory and were removed.

### F.1 Changed files (allowlist only)

| File | Change |
| --- | --- |
| `tools/scripts/harness_state.py` | `ABSOLUTE_PATH` rewritten for D8 (drive letter, UNC backslash and slash forms, POSIX single and multi-component, bare `/`). `text_refusal` walks the parsed JSON: each string and key is checked, and a refusal reports the category and the JSON location (for example `worktrees[0].note`), never the value. New helpers `check_node`, `check_string`, `json_location`. `save` docstring updated. |
| `tools/scripts/test_harness_runtime.py` | New class `AbsolutePathPolicy` (9 tests), appended before the `__main__` guard. No existing test changed. |
| `.github/agents/terra.agent.md` | Line 35 only (D12): the development-root path replaced by `<LOCAL_ROOT>`, `D:\StreamRecorde-Clone` replaced by `<OPERATIONAL_ROOT>`. |
| `.github/tasks/Roadmap.md` | Path-policy paragraph (D8) added to section 5, after the `{task}`/`{task_dir}` rule. It states that evidence lives in `.github/tasks/task-<id>/evidence/`. |
| `docs/harness/orca-native.md` | Path-policy paragraph (D8) added after the terminal-creation paragraph. |
| `AGENTS.md` | Not changed. It forbids absolute personal paths (line 29), which stays correct; it does not say that all absolute paths are forbidden. |
| `tools/scripts/harness_guard.py` | Not changed. The `evidence` builder already places evidence at `.github/tasks/task-<id>/evidence/` (existing tests at test_harness_runtime lines 833–834 pass). |

### F.2 Design decisions

- **Relative paths and identifiers always pass.** Examples tested: `docs/harness/orca-native.md`, `and/or`, `wave-05.5/06`, `https://example.com/a`, `a / b`.
- **Absolute paths need a reasoned object.** The exemption applies only when the object has exactly the keys `absolute_path` and `reason` and `reason` is a non-empty string after `strip()`. Any other shape falls through to the normal check and is refused.
- **Personal paths and secrets are refused with or without a reason.** `privacy_refusal` runs on the whole text first, so a personal path in `absolute_path` or in `reason` is refused as `PRIVACY_REFUSED` with category `personal-path`.
- **Refusals do not echo values.** Keys that are not plain identifiers are reported as `[<key>]`.
- **Percent-encoded paths are caught.** `%2Fetc%2Fhosts` is checked after `decoded()`.
- **Non-JSON text is still checked** as a single value at `(root)`.

### F.3 Commands and results (real, this worktree, `py -3 -B` = Python 3.13.9)

| Command | Result |
| --- | --- |
| `py -3 -B tools/scripts/test_harness_runtime.py` (before the change) | Baseline: 130 tests, OK, skipped=2 (the two NOT RUN checks) |
| `py -3 -B tools/scripts/test_harness_runtime.py AbsolutePathPolicy -v` (first run) | 9 tests: 6 ok, 1 FAIL, 2 ERROR. Test-side mistakes only (a helper I had removed was still referenced; one expected location string was wrong). Fixed in the test file; no production code changed. |
| `py -3 -B tools/scripts/test_harness_runtime.py` (after fixes) | **139 tests, OK, skipped=2** (the same two NOT RUN checks) |
| `py -3 -B tools/scripts/test_harness_hardening.py` | **28 tests, OK, skipped=1** (the symlink fixture; host does not permit it) |
| `py -3 -B tools/scripts/validate_agents.py --cli` | **rc 0** |
| `py -3 -B tools/scripts/validate_agents.py --ready` | **rc 2** (closed, as designed) |
| `py -3 -B tools/scripts/harness_guard.py launch-check --control <orca-multiagent-workflow worktree> --task-root <this worktree> --task HARNESS-RUNTIME-002 --role developer --revision 81b5…62 --path .github/tasks/task-HARNESS-RUNTIME-002-dev-report.md` | `{"status": "BLOCKED", "reason": "CONTEXT_BUSY: active worker or another Task"}`, rc 2. The guard did not reach its launch step (the last line of `launch_check` raises `SANDBOX_UNVERIFIED`). An earlier attempt with the same path for control and Task returned `ValueError` ("Control and Task worktrees must differ"); that was my argument error, not a result. |
| `git diff --check` | **clean, rc 0** |
| Privacy scan (`harness_privacy.findings`) on `harness_state.py`, `test_harness_runtime.py`, `terra.agent.md`, `Roadmap.md`, `orca-native.md` | **PASS** for all five (no categories). |
| `python -B` (default 3.10) | Not used for the suites. It lacks `tomllib`, as the Reviewer reported. |

The truncation-marker sub-check (HR2-C-7T) stays **NOT RUN**, as decided by D11.

### F.4 Acceptance evidence (step F scope)

- **R3-1 closed by tests:** `test_bare_absolute_paths_refused_without_reason_with_location_only` covers `/`, `/tmp`, `/etc`, `/app/data`, drive-letter (`D:\…`, `C:/…`), UNC (`\\server\share`, `//server/share`) and `%2Fetc%2Fhosts`. Each is refused by `save` with no state written, and the message carries the location and no value.
- **Reasoned acceptance:** `test_absolute_path_accepted_only_inside_reasoned_object` saves each of the same values inside a reasoned object and reloads it unchanged.
- **Reason rules:** `test_reason_must_be_non_empty_and_object_must_have_exactly_the_two_fields` covers empty, whitespace-only, missing, null and extra-key objects.
- **Personal paths:** `test_personal_path_refused_even_with_a_reason` and `test_personal_path_in_reason_is_refused` (`PRIVACY_REFUSED`, no value echoed).
- **Relative paths and identifiers:** `test_relative_paths_and_identifiers_pass`.
- **Archive and init failure leaves state and archive unchanged:** `test_refused_init_leaves_legacy_state_and_archive_unchanged` (bytes of the old state compared; no archive file). The existing `ArchiveAtomicity` tests still pass, including the failed-write removal.
- **Reasoned init succeeds:** `test_reasoned_init_writes_archive_and_new_state`.
- **CLI:** `test_cli_init_refusal_reports_category_and_location_not_value`.
- **Test count:** 130 → 139 runtime tests, all OK.

### F.5 Not run, limitations, and steps left to the Coordinator

- **Dispatch markers `begin` and `finish`:** not run by me. Only the Orchestrator writes `state.json`, so these belong to the Orchestrator.
- **Detective check (`snapshot`, `verify-writes`):** not run by me. D13 makes it mandatory after every worker turn, and the Coordinator performs it. The control worktree already had many untracked files from earlier rounds, so I could not confirm from `git status` that `launch-check` wrote nothing. Its code path returns before any write.
- **`launch-check` did not reach its final `SANDBOX_UNVERIFIED` line** because the control state is busy with this dispatch. The Coordinator should rerun it after this turn if the closed result must show that exact code.
- **Symlink and junction real fixtures:** NOT RUN on this host, unchanged.
- **Truncated-transcript rejection:** NOT RUN (`HR2-C-7T`), unchanged.
- **Reviewer and QA:** not run by me, by design. No self-review.
- **Questions file:** not changed. No requirement fell outside the allowlist, so no `BLOCKED:` line is needed.

## Fixing 4 (step G, R4-1, D15: structural absolute-path rule)

Dispatch marker `rt2-dev-fix4`. Scope: handoff section 29 / plan section 29 (human continuation `USER-2026-12-09-CONT-2`, shared return counter 4). Manual permission mode; no auto mode, no bypass options, no ACL or permission changes, no commit, push or merge.

### G.1 Changed files (allowlist only)

| File | Change |
| --- | --- |
| `tools/scripts/harness_state.py` | The regex `ABSOLUTE_PATH` is removed. New `is_absolute_path` tests one string value structurally: it starts with `/`, `\\`, `~/`, `~\` or `file://` (case-insensitive scheme), or has an ASCII drive letter followed by `:` and `/` or `\`. `check_node` walks the parsed JSON and tests string values only; dictionary keys are no longer tested. `check_string` tests the raw value and its percent-decoded form (the decoded form keeps the existing `%2Fetc%2Fhosts` case refused). The docstring of `text_refusal` and the policy comment state the structural rule. `import string` added for `ASCII_LETTERS`. |
| `tools/scripts/test_harness_runtime.py` | New class `StructuralRule` (11 tests) appended before the `__main__` guard. No existing test changed. |
| `docs/harness/orca-native.md` | One sentence added to the D8 path-policy paragraph: the check is structural, over JSON string values of state and archives, not free text and not keys. |
| `.github/tasks/Roadmap.md` | One sentence added to the D8 path-policy paragraph in section 5 with the same rule (`file://`, `~/` and UNC forms count). |
| `.github/tasks/task-HARNESS-RUNTIME-002-dev-report.md` | This section appended; sections A to F kept. |

Not changed: `harness_guard.py`, the TOMLs, `terra.agent.md`, `AGENTS.md`, `state.template.json`, the questions file.

### G.2 Design decisions

- **Structural rule over JSON string values.** Both the state written by `save` and the legacy state archived by `init_state` are parsed and walked. Free text and dictionary keys are not matched, so prose such as `path: /` passes without any pattern.
- **Forms refused without a reason:** `/`, `/tmp`, `/ folder`, a non-ASCII first component, `C:/x`, `C:\x`, UNC `\\server\share`, `~/x`, `~\x` and `file:///x`. The first character or component may be any Unicode character; the test is on the start of the value.
- **Reasoned exemption unchanged:** an absolute path is accepted only as the value of `absolute_path` in an object with exactly `absolute_path` and `reason`, where `reason` is a non-empty string after `strip()`. An empty, whitespace-only, missing, null, non-string or extra-field reason falls through and is refused.
- **Privacy gate unchanged:** `privacy_refusal` still runs on the whole text first, so a personal path is refused with or without a reason.
- **Percent-decoded form kept:** the earlier suite requires `%2Fetc%2Fhosts` to be refused without a reason. A structural test on the raw string alone would have let it through, so the decoded value is tested too. This is a deliberate addition beyond the list in section 29.
- **Non-JSON text** is still tested as one string value, as before.
- **Refusal text** keeps the category `absolute-path` and the JSON location (for example `worktrees[0].note`, or `probe`); the value is never echoed.

### G.3 Tests added (hermetic, temporary fixtures, no network)

| Test | Covers |
| --- | --- |
| `test_structural_values_refused_without_reason_on_save` | `/`, `/tmp`, `/ folder`, non-ASCII first components, `C:/x`, `C:\x`, UNC, `~/x`, `~\x`, `file:///x`, `FILE:///x`, `%2Fetc%2Fhosts`: refused by `save`, location reported, value not echoed, no state file |
| `test_structural_values_refused_in_legacy_archive_and_init_writes_nothing` | Same values inside a legacy completed state: `init_state` refuses; old state bytes unchanged; no archive file; no archive directory created |
| `test_structural_values_refused_in_new_state_init_keeps_old_state_and_archive` | Same values in the new state: refused before any write; old state unchanged; no archive |
| `test_structural_values_accepted_only_inside_reasoned_object` | Each value accepted inside `{"absolute_path", "reason"}` and reloaded unchanged |
| `test_empty_or_non_string_reason_refused` | `""`, whitespace, `None`, `5`, a list, a dict as reason: refused |
| `test_absolute_path_key_is_the_only_exemption` | The same reasoned shape under another key (`location`) is refused |
| `test_prose_and_relative_values_pass` | `path: /`, `see /`, `x /y`, `https://host/x`, `a/b`, `./x`, `../x`, `a\b`, `wave-05.5/06`, `file`: accepted |
| `test_dictionary_keys_are_not_values` | `/tmp` and `/etc` as dictionary keys pass |
| `test_non_json_text_is_one_value` | `/tmp` refused and `path: /` accepted as non-JSON text |
| `test_personal_path_refused_with_reason_in_every_form` | `/home/<name>/...` and the drive-letter personal form are refused with a reason (`PRIVACY_REFUSED`, no value echoed) |
| `test_refused_save_leaves_existing_file_unchanged` | A refused save over an existing `state.json` leaves its bytes unchanged and no temporary file remains |

The personal-form literal is built at run time so the test source contains no personal path.

### G.4 Commands and results (real, this worktree, `py -3 -B`, Python 3.13.9)

| Command | Result |
| --- | --- |
| `py -3 -B tools/scripts/test_harness_runtime.py` | **150 tests, OK, skipped=2** (before this step: 139 OK, skipped=2; 11 new tests). The two skips are the NOT RUN checks (HR2-C-7T, and the symlink/junction check where the host does not permit it). |
| `py -3 -B tools/scripts/test_harness_hardening.py` | **28 tests, OK, skipped=1** (symlink fixture; host does not permit it). |
| `py -3 -B tools/scripts/validate_agents.py --cli` | **rc 0** |
| `py -3 -B tools/scripts/validate_agents.py --ready` | **rc 2** (closed) |
| `py -3 -B tools/scripts/harness_guard.py launch-check --control <orca-multiagent-workflow worktree> --task-root <this worktree> --task HARNESS-RUNTIME-002 --role developer --revision 9f05289f48baa8e0b387482fae95c78ed63c8c42 --path .github/tasks/task-HARNESS-RUNTIME-002-dev-report.md` | `{"status": "BLOCKED", "reason": "CONTEXT_BUSY: active worker or another Task"}`, rc 2. The control state is busy with this dispatch, so the guard stops before its final `SANDBOX_UNVERIFIED` line. This is the same closed result as in Fixing 3. |
| `git diff --check` | **clean, rc 0** |
| Privacy scan (`harness_privacy.findings`) on `harness_state.py`, `test_harness_runtime.py`, `Roadmap.md`, `orca-native.md`, this report | **PASS** for all five (no categories). |

Acceptance criterion "dispatch markers `begin`/`finish`": **not run by me.** `begin` and `finish` write `state.json`, and only the Orchestrator may write it (`require_orchestrator`). The Developer role has no write right there, so the markers belong to the Orchestrator or Coordinator and are recorded by them for `rt2-dev-fix4`.

The detective check (`snapshot`, `verify-writes`) was not run by me. D13 makes it mandatory after every worker turn, so the Coordinator runs it. Allowlisted changes for this turn are the four files in G.1.

### G.5 Limitations and open items

- **Roadmap section 5 wording.** The existing D8 sentence still says `(POSIX, drive-letter or UNC)`. I added the structural sentence next to it and did not rewrite the list, to stay inside the one-sentence allowance.
- **Scope of the structural rule.** It checks the string values that reach `save` or `init_state` (state and archive text). It does not check other artifacts (reports, evidence), which the privacy gate covers separately. This is how section 29 defines the rule.
- **HR2-C-7T** (truncated-transcript rejection) stays **NOT RUN**, unchanged (D11).
- **Symlink and junction real fixtures:** NOT RUN on this host, unchanged.
- **Reviewer and QA:** not run by me, by design. No self-review.
- **Questions file:** not changed. No requirement fell outside the allowlist, so no `BLOCKED:` line is needed.

## Fixing 5 (step H, R5-1: documented strictness, decision D16)

Dispatch marker `rt2-dev-fix5`. Scope: handoff section 33 / plan section 33 (human continuation `USER-2026-12-10-CONT-3`, decision D16, shared return counter stays 5). Manual permission mode; no auto mode, no bypass options, no ACL or permission changes, no commit, push or merge. `harness_state.py` not changed.

### H.1 Changed files (allowlist only)

| File | Change |
| --- | --- |
| `.github/tasks/Roadmap.md` | Two sentences added to the D8 path-policy paragraph (section 5): the reasoned object has exactly the keys `absolute_path` and `reason` (extra keys refused); the test also applies to the percent-decoded value (`%2F...` refused unless it is the `absolute_path` of a reasoned object); public-repository reason (D16). |
| `docs/harness/orca-native.md` | The same two points added to the path-policy paragraph. The file is untracked in git, so `git diff` does not show it. |
| `tools/scripts/test_harness_runtime.py` | **Not changed.** Both behaviors are already pinned (H.2). |
| `.github/tasks/task-HARNESS-RUNTIME-002-dev-report.md` | This section appended; sections A to G kept. |

### H.2 Test coverage check (no test added)

- **Extra key refused:** `test_reason_must_be_non_empty_and_object_must_have_exactly_the_two_fields` refuses `{"absolute_path": "/tmp", "reason": "fixture", "extra": "x"}`.
- **`%2F...` refused without a reasoned object:** `test_structural_values_refused_without_reason_on_save` (the `STRUCTURAL_ABSOLUTE` list includes `%2Fetc%2Fhosts`), and the legacy-archive and new-state init variants of the same list.
- **`%2F...` accepted as `absolute_path` of a reasoned object:** `test_structural_values_accepted_only_inside_reasoned_object` (same list), and `test_absolute_path_accepted_only_inside_reasoned_object` (`ABSOLUTE_BARE` includes `%2Fetc%2Fhosts`).

Both behaviors are pinned, so the plan's "add them only if missing" condition is not met and no test was added.

### H.3 Commands and results (actual, Task worktree, `py -3 -B`)

| Command | Result |
| --- | --- |
| `py -3 -B tools/scripts/test_harness_runtime.py` (first attempt, file path given to `unittest`) | Invocation error on my side (`errors=1`, 1 test); not a test result. Re-run below. |
| `py -3 -B -m unittest test_harness_runtime` (run from `tools/scripts`) | **150 tests, OK, skipped=1.** Step G recorded skipped=2 for the same count; the difference is not investigated in this step (see H.5). |
| `py -3 -B -m unittest test_harness_hardening` (from `tools/scripts`) | **28 tests, OK, no skips.** Step G recorded skipped=1; same open item. |
| `py -3 -B tools/scripts/validate_agents.py --cli` | **rc 0** |
| `py -3 -B tools/scripts/validate_agents.py --ready` | **rc 2** (closed, as required) |
| `git diff --check` | **clean, rc 0** |
| Privacy pattern scan on the added lines of `Roadmap.md` and the whole of `orca-native.md`: a case-insensitive scan for user-profile path forms, home-directory prefixes, the user name and cloud-sync or app-data folder names | **No matches** in the new text. This is a pattern scan, not the `harness_privacy` module. That the module reports the dev report clean after this edit is **NOT yet confirmed** by me; the Coordinator runs it. |

### H.4 Not run and left to others

- **Dispatch markers `begin`/`finish`:** not run by me. They write `state.json`, which only the Orchestrator may write (`require_orchestrator`). The Orchestrator records them for `rt2-dev-fix5`.
- **Detective `snapshot` / `verify-writes`:** not run by me. The Coordinator runs it after this turn (D13). Allowlisted changes for this turn are the three files in H.1; `orca-native.md` is untracked, so the snapshot comparison must include it.
- **`launch-check`:** not run; it is not in the step H acceptance list.
- **HR2-C-7T** (truncated-transcript rejection) stays **NOT RUN** (D11).

### H.5 Limitations and open items

- **Skip count.** The runtime suite now reports skipped=1 and the hardening suite reports no skips, while step G recorded skipped=2 and skipped=1. I did not change any test or environment setting to explain it and did not identify which skip changed. The Coordinator or QA should confirm which checks are NOT RUN before relying on these counts.
- **Roadmap section 5 list.** The existing D8 sentence still says `(POSIX, drive-letter or UNC)`. I added the new sentences next to it and did not rewrite the list.
- **Questions file:** not changed. No requirement fell outside the allowlist, so no `BLOCKED:` line is needed.

## Fixing 6 (step I) — documentation only, decision D17

Dispatch marker `rt2-dev-fix6`. Scope: handoff and plan section 36 (human continuation `USER-2026-12-14-CONT-4`, decision D17; shared return counter stays 6). Manual permission mode; no auto mode, no bypass options, no ACL or permission changes, no commit, push or merge. `harness_state.py`, `harness_guard.py`, validators and tests were not edited. Toolchain for this round: Claude Code 2.1.346, Codex 0.177.4, agy 1.5.30, Orca 1.4.310. The new flags `--allow-account-switch`, `--cloud` and `--env` are not used.

### I.1 Changed files (allowlist only)

| File | Change |
| --- | --- |
| `.github/tasks/Roadmap.md` | One sentence added to the capture paragraph (section 5): truncated-transcript rejection is not automated (D17: accepted as NOT RUN for HARNESS-RUNTIME-002; a follow-up Task builds the capture tool), so the session-record hash check stays the only accepted route. |
| `docs/harness/orca-native.md` | The O5 row references D17. Dispatch checklist item 5 (the capture step) references D17 and the session-record hash route. This file is untracked, so `git diff` does not show it. |
| `docs/harness/hardening.md` | One paragraph, "Refresh 2026-12-14", added after the 2026-12-08 discovery bullets: the four versions (Orca 1.4.310, Claude Code 2.1.346, Codex 0.177.4, agy 1.5.30) and the three unused new flags. The 2026-12-08 text is kept unchanged as history. |
| `.github/tasks/task-HARNESS-RUNTIME-002-questions.md` | A resolution note appended under HR2-C-7T (resolved by D17). The existing text and the final `BLOCKED: HR2-C-7T` line are unchanged. |
| `.github/tasks/task-HARNESS-RUNTIME-002-dev-report.md` | This section appended; sections A to H kept. |

### I.2 Commands and results (actual, Task worktree)

| Command | Result |
| --- | --- |
| `py -3 -B -m unittest test_harness_hardening` (from `tools/scripts`) | **28 tests, OK, skipped=1.** The skip is `test_symlink_alias_refused` ("Host does not permit symlink fixtures; junction test is separate"). Step H recorded no skips for this suite; see I.5. |
| `py -3 -B -m unittest test_harness_runtime` (from `tools/scripts`) | **150 tests, OK, skipped=2.** The skips are `test_truncated_transcript_marker_rejected` (HR2-C-7T, "NOT RUN: no capture tool implements a truncation-marker check ...") and `test_real_symlink_refused_when_host_permits` ("host does not permit symlink fixtures"). HR2-C-7T is a visible skip and is **not** PASS. |
| `py -3 -B validate_agents.py --cli` | **rc 0** |
| `py -3 -B validate_agents.py --ready` | **rc 2** (closed, as required) |
| `git diff --check` | **clean, rc 0** |
| Privacy scan: `harness_privacy.findings` on the five changed files (`Roadmap.md`, `orca-native.md`, `hardening.md`, the questions file, this report) | **clean** for all five (no findings). |

### I.3 Not run and left to others

- **Dispatch markers `begin`/`finish`:** not run by me. They write `state.json`, which only the Orchestrator may write. The Orchestrator records them for `rt2-dev-fix6`.
- **Detective `snapshot` / `verify-writes`:** not run by me. The Coordinator runs them before and after this turn (D13). Allowlisted changes for this turn are the five files in I.1; `orca-native.md` is untracked, so the comparison must include it.
- **Full Reviewer re-review, QA and Gate:** not run by me, by design (no self-review).
- **HR2-C-7T:** NOT RUN, accepted by D17. Its test stays a visible skip.

### I.4 Limitations and open items

- **Skip counts differ from earlier records.** Step H recorded runtime skipped=1 and hardening with no skips (H.5). This round the runtime suite reports skipped=2 (HR2-C-7T plus the real-symlink test) and the hardening suite reports skipped=1 (the symlink alias test). Plan section 34 reports the symlink fixtures as running and passing; on this host they skip ("host does not permit symlink fixtures"). I changed no test or environment setting and did not determine what changed. Treat the symlink checks as NOT RUN on this host unless another run shows otherwise.
- **Roadmap section 5 list.** The existing D8 sentence still lists `(POSIX, drive-letter or UNC)`. I added the new sentence and did not rewrite the list.
- **Unchanged-file evidence.** `harness_state.py` and `harness_guard.py` were not edited in this turn. I took no pre-edit snapshot, so that conclusion rests on the Coordinator's detective comparison.
- **Questions file:** the final `BLOCKED: HR2-C-7T` line is unchanged, as the handoff requires; the resolution note sits above it.

### I.6 Fixing 6 correction (placement only, docs/harness/hardening.md)

- **What was wrong:** the "Refresh 2026-12-14" paragraph was inserted between the first line of the agy bullet and its continuation lines ("Neither flag proves ..."), which split that bullet and put the paragraph inside the list.
- **What changed:** the bullet list is restored exactly (agy bullet, its continuation lines, and the following "A local attempt ..." bullet). The unchanged Refresh paragraph now sits after the end of the list as its own paragraph, separated by blank lines, and before "Before a future adapter can be enabled". No original line was modified or split, and the paragraph text is unchanged.
- **Git diff confirmation:** `git diff -- docs/harness/hardening.md` shows the Refresh paragraph with its blank separator lines as added, and no removed or modified original lines in that region. The same diff also shows the earlier "Method A (Orca native orchestration) ..." paragraph added near the top of the file. That paragraph was added before this round, I did not touch it, and it is not part of this correction; the diff therefore contains two added blocks, not only the Refresh paragraph.
- **Files edited in this correction:** `docs/harness/hardening.md` and this report only. No tests, code, `state.json`, snapshot or verify-writes; no commit, push or merge.
- **Checks (actual results, final file):** `git diff --check` rc 0 (tracked changes; the report is untracked, so a trailing-whitespace scan of the report itself was also run: 0 lines). Privacy scan (`harness_privacy.findings`): 0 findings for `docs/harness/hardening.md` and for this report.
