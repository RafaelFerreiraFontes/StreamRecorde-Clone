---
name: HARNESS-INTEGRATION-001 — Plan
task: HARNESS-INTEGRATION-001
status: planned
---

# HARNESS-INTEGRATION-001 — Plan

Owner: Coordinator (claude-sonnet-5-5, high). Specification: `task-HARNESS-INTEGRATION-001-spec.md`.

## 1. Verified preflight (2026-12-16, Coordinator, read-only)

- Control: branch `test/orca-smoke-003-operational-acceptance`, HEAD `ed18108abc71bd8ff1a949697c08acf5c8165406`; remote `origin` (GitHub, project repository).
- After `git fetch origin`: local `master` `73b144b268965b76012e2258f5b888492aae5274`; `origin/master` `0fd270050c7ef30cbc87ee690e39afca9a5f2052`; `origin/test/orca-smoke-003-operational-acceptance` equals HEAD. `rev-list --left-right --count origin/master...HEAD` is `0 10`; the merge base is `origin/master`, which is an ancestor of HEAD (fast-forward possible). Local `master` is stale and must not be used as the integration reference.
- No worker process of the Harness is running and `orca terminal list` is empty (the Codex/Claude desktop applications are unrelated).
- Baseline before any change: Runtime 166 run / 1 failure (`test_historical_flat_files_stay_in_place`) / 2 skipped; Hardening 28 run / 1 skipped / OK; SMOKE-003 suite 48/48. `validate_agents.py --cli` OK; `--cli --ready` BLOCKED exit 2. CLI versions: claude 2.1.348, codex 0.177.4, agy 1.5.31; all six role models and efforts present in the local catalogs.
- Closed SMOKE-003 state: `status=done`, `returns=1`, one `returns_log` entry, `active_worker=null`. A byte-identical private copy exists (hash recorded in the private inventory). The 12 immutable snapshots (5 HARNESS-HOTFIX-001, 7 SMOKE-003) were verified against their manifests: 36 files, 0 mismatches. They stay local and unversioned.
- Untracked inventory (52 files): 48 snapshot files and `state.json` pass the privacy scan and structural check; the three SMOKE-001 files fail with `personal-path` only.

## 2. Decisions recorded

- D-1. The user deleted the two HARNESS-HARDENING files (`ed18108`); they are not restored. The compatibility contract is validated with hermetic fixtures.
- D-2. The guard requires control and Task roots to differ, so the Developer works in a separate Task worktree created by the Orchestrator; the approved result is copied into the control worktree by file hash and committed there with explicit staging, as the user authorized.
- D-3. `state.json` is never versioned. Closing SMOKE-003 state is archived by the normal `init` mechanism (`--archive-name`) into the SMOKE-003 directory and stays local.
- D-4. Snapshots stay local and untracked; the versioned task reports are the public record.
- D-5. Sanitization is a single path substitution per file with a manifest; originals live in the private store, never in a commit.
- D-6. Models and efforts are unchanged (section 4). No bypass, no yolo, no provider substitution.

## 3. Sequence

1. Human admission and scope decision (section 4, `source_ref` `USER-2026-12-16-INTEGRATION-001`). Without it no worker is dispatched.
2. Orchestrator Step A (one dispatch, as in SMOKE-003): read-only checks; normal `harness_state.py init` with `--archive-name SMOKE-003-DONE` (the closed state is archived by the mechanism into the SMOKE-003 directory); materialize the six admission records and the human decisions; create the Task worktree and branch from `ed18108` through `orca worktree create`.
3. Coordinator publishes spec and plan to control (`context-publish`; the guard refuses it while another Task's state is present, so it follows step 2).
4. Orchestrator Step B: provision the three originals into the Task worktree as read-only inputs for Part B, write the handoff, publish the immutable snapshot, `start-implement`, `begin`, and take the detective `snapshot`.
5. Developer (single turn) in the Task worktree: Part A, Part B, dev report.
6. Orchestrator: detective write verification and state.
7. Reviewer: read-only independent diff review; Orchestrator captures the report verbatim after the leak scan.
8. QA: runs all required suites in the Task worktree, verifies sanitized artifacts against the private originals' hashes, no code fixes.
9. Gate: technical verdict.
10. Coordinator: present the result to the user. Technical PASS is READY_FOR_COMMIT, not integration.
11. After the user approves: copy the approved files into control by verified hash, stage explicitly, create commit 1, then commit 2, run final validation, compare with `origin/master`, prepare the PR description. No push or merge.

Returns follow the Roadmap (shared counter, third return forces `coordinator-review`).

## 4. Admission record requested from the human (supervised, per Task)

Tier `supervised_functional`; isolation `uncertified`; method `orca_terminal_tui`; source reference `USER-2026-12-16-INTEGRATION-001`; expiry 2026-12-18 23:59:59 UTC.

| Role | Provider / model | Effort |
| --- | --- | --- |
| Coordinator | Claude Code / claude-sonnet-5-5 | high |
| Orchestrator | Codex / gpt-6.2-sol | medium |
| Developer | Claude Code / claude-haiku-5-5 | medium |
| Reviewer | Codex / gpt-6.1-terra | high |
| QA | Antigravity / gemini-4-neon | low |
| Gate | Antigravity / gemini-4-hydrogen | low |

## 5. Commit plan (after human approval of the technical result)

1. `fix(harness): decouple legacy artifact tests from removed historical reports` — the runtime test, `closure.md`, `hardening.md`, `Roadmap.md`, and `historical-migration-2026-12-15.md` containing only the Part A section.
2. `docs(harness): archive sanitized historical task artifacts` — the three sanitized files, `sanitization-manifest.json`, and the Part B section of the migration document. Skipped (no empty commit) if no artifact can be published.

Never staged: `state.json`, snapshots, the dev/review/qa/gate working reports of this Task unless the user later chooses to version them, ZIPs, caches, local settings, raw transcripts, any file with a personal path. No `git add .`.

## 6. Human approvals

| Item | Status |
| --- | --- |
| Task scope and boundary (user message 2026-12-16) | Given |
| Admission record (section 4) | Given by the user on 2026-12-16 (`USER-2026-12-16-INTEGRATION-001`); to be materialized by the Orchestrator in Step A |
| Task worktree creation (separate worktree and branch `fix/harness-integration-001-legacy-artifacts` from `ed18108`; control stays in the `orca-smoke-003` worktree) | Given by the user on 2026-12-16 |
| Commits (two local) | Authorized in the message, only after technical approval |
| Push, merge, rebase, force, deletions | Not authorized |

## 7. Returns, questions, incidents

Returns: 0. Questions: none. Incidents: none.

## 8. Human decisions (source reference `USER-2026-12-16-INTEGRATION-001`, approver `user`, date 2026-12-16)

| Id | Decision |
| --- | --- |
| H1 | Scope of this Task is the final repository consolidation and master merge preparation defined in the specification. Not authorized: push, definitive merge, force push, rebase, branch or worktree removal, change of the original snapshots, publication of personal information, weakening of guards, product changes, Wave 06 and SMOKE-004. |
| H2 | The two HARNESS-HARDENING files deleted in `ed18108` are not restored. A scoped correction of `test_historical_flat_files_stay_in_place` through hermetic fixtures is authorized, without skip, disable or guard weakening, and without a bootstrap exception. |
| H3 | Sanitized public versions of the three SMOKE-001 artifacts are authorized, with the originals preserved privately first and original and sanitized hashes recorded in a manifest. |
| H4 | `SUPERVISED_FUNCTIONAL` admission of the six roles of section 4, isolation `UNCERTIFIED`, with the current models and efforts. |
| H5 | Arrangement: the control worktree stays `orca-smoke-003`; a new Task worktree and branch `fix/harness-integration-001-legacy-artifacts` are created from `ed18108`; the approved result returns to control by verified hash. |
| H6 | Two local commits in the control worktree are authorized, with explicit staging, only after independent review and technical approval. |

## 9. Step A (Orchestrator, one dispatch): initialize the state, record admissions, create the Task worktree

Rules for every Orchestrator dispatch: escalation per command (the sandbox cannot start processes); `show` takes only `--control .`; `finish`, `apply`, `begin` take `--control . --role orchestrator --task HARNESS-INTEGRATION-001`; `harness_guard.py scan` takes `--root` and one `--path` per file; each script that writes state or files is printed as plain text and inspected by the Coordinator before it runs; only text identical to the inspected text runs; `-B` for Python; no commit, push, merge, checkout, cleanup or other Orca terminal; no edit of any file other than those named below.

1. Read-only checks immediately before `init`: control branch `test/orca-smoke-003-operational-acceptance`; `git rev-parse HEAD` and `git rev-parse refs/heads/test/orca-smoke-003-operational-acceptance` both equal `ed18108abc71bd8ff1a949697c08acf5c8165406`; `git check-ref-format --branch fix/harness-integration-001-legacy-artifacts` prints that exact name; that branch does not exist; `show` reports Task `SMOKE-003`, `done`, returns 1, no active worker; `git worktree list` shows no worktree of this Task; the archive target `.github/tasks/task-smoke-003/state.SMOKE-003-DONE.json` does not exist; SHA-256 of `.github/tasks/state.json` equals `91534cc07d5b7efdd426a01275f959ec36121ccc89ada1fad288a27554a0c806`.
2. Run the real command, with no script around it: `py -3.12 -B tools/scripts/harness_state.py init --control . --role orchestrator --task HARNESS-INTEGRATION-001 --base-branch test/orca-smoke-003-operational-acceptance --base-sha ed18108abc71bd8ff1a949697c08acf5c8165406 --launch-method orca_terminal_tui --archive-name SMOKE-003-DONE --worktree-id task --worktree-branch fix/harness-integration-001-legacy-artifacts`. If it is refused, stop and report the refusal verbatim; do not work around it.
3. Verify: `show` (Task `HARNESS-INTEGRATION-001`, `planned`, returns 0, base branch and SHA as above); the archive exists, its SHA-256 equals the value of check 1 and its parsed JSON is the finished `SMOKE-003` state (`done`, returns 1, one `returns_log` entry, no active worker); no lock or temporary file remains.
4. Admissions and decisions: one `save` script (printed first) that appends six records to `launch.admissions` with `record_id` `INTEGRATION-001-ADM-<role>`, `task` `HARNESS-INTEGRATION-001`, tier `supervised_functional`, isolation `uncertified`, `recorded_by` `human`, `human` true, `approved_by` `user`, `source_ref` `USER-2026-12-16-INTEGRATION-001`, `expires_at` `2026-12-18T23:59:59+00:00`, `decided_at` the materialization time, model and effort read from each role TOML and equal to the table of section 4; appends H1 to H6 of section 8 to `human_approvals` (approver `user`, date 2026-12-16, `source_ref`); and an event `admissions_recorded`. Then `harness_guard.py admit --control . --task HARNESS-INTEGRATION-001 --role <role>` must PASS for all six roles.
5. Create the Task worktree through Orca: `orca worktree create --repo id:51839d79-0050-4bcc-94db-17a2808ee355 --name orca-harness-integration-001 --branch fix/harness-integration-001-legacy-artifacts --base-branch test/orca-smoke-003-operational-acceptance --setup skip --no-parent --json`. Verify the exact branch name (no numeric suffix), HEAD equal to `ed18108abc71bd8ff1a949697c08acf5c8165406`, clean status and registration in `git worktree list`; if anything differs stop and report. Append one `worktree_created` event through `save` (script printed first). The worktree path may appear only in terminal output.
6. Report: command outputs with relative paths, SHA-256 of `state.json` and of the archive. Do not write a report file; the Coordinator verifies the state and the repository.

Writes allowed: `.github/tasks/state.json`, the new archive file under `.github/tasks/task-smoke-003/`, the lock file, and the Orca-created worktree directory.

## 10. Step B (Orchestrator, one dispatch): Developer handoff, input provisioning, context snapshot, `start-implement`, `begin int1-dev1`

Same rules as Step A, with `show --control .`, and `finish`, `apply`, `begin` taking `--control . --role orchestrator --task HARNESS-INTEGRATION-001`. State at entry: `planned`, six admissions, events `admissions_recorded` and `worktree_created`, Task worktree `task` clean at `ed18108abc71bd8ff1a949697c08acf5c8165406`.

1. Read-only checks: `show`; the six `admit` checks PASS; the Task worktree is on `fix/harness-integration-001-legacy-artifacts` at the base SHA with a clean status; no worker running.
2. Provision the Part B inputs: copy the three untracked originals from the control worktree into the Task worktree at the same relative paths (`.github/tasks/task-smoke-001-happy-path/state.SMOKE-001-HAPPY-PATH.json`, `.../task-SMOKE-001-HAPPY-PATH-handoff.md`, `.../task-SMOKE-001-HAPPY-PATH-spec.md`). Print the copy command first. Verify each copy by SHA-256 against: state `e515b32be20210368a7aa0aaff434b1c061b2ea290d9f3c72ab717b0ab6d96bc`, handoff `f4e94da096aa8befb25e1fe6cd2041fb1e99a3b0dc7488709dbf5ca96e60a53a`, spec `72f608466e52c48ad4499b333af5809a6a61e9b97229a946134c120fac9cd0f7`. Do not print or quote file contents. The control copies stay untouched.
3. Write the Developer handoff `.github/tasks/task-harness-integration-001/task-HARNESS-INTEGRATION-001-handoff.md` in the control worktree (Orchestrator-owned; create new). Print the full text before it is written and stop for inspection. Content: role Developer, dispatch `int1-dev1`, worktree ids `control` and `task`, branch and base SHA; invocation from `.orca/agents/developer.toml` (Claude Code, `claude-haiku-5-5`, effort medium, `--permission-mode manual`); the scope of specification sections 2 and 3 (Part A, Part B) and the allowed files of section 4 with the exclusions of section 5; the acceptance criteria that concern the Developer (1 to 5 and 7, 8); the three Part B input files and their expected original SHA-256 values (listed in step 2), the instruction that the Developer edits them in place, replacing only the single personal absolute path of each file with the worktree directory name `orca-smoke-001-happy-path` (relative form, no drive, no user directory) and changing nothing else, never printing or quoting the removed value; the manifest `.github/tasks/task-smoke-001-happy-path/sanitization-manifest.json` with `schema_version`, per file the original SHA-256 (the values of step 2), the sanitized SHA-256, size, the substitution category (`personal-path`) and count (never the value), `byte_identical: false`, and the statement that originals are preserved privately; skills `streamrecorder-code-quality` and `streamrecorder-task-preflight`; the Developer first reproduces and records the failing Runtime test, then makes the change, then runs `py -3.12 -B -m unittest discover -s tools/scripts -p test_harness_runtime.py`, the same for `test_harness_hardening.py`, `py -3.12 -B -m unittest discover -s experiments/smoke-003 -p test_normalizer.py`, `py -3.12 -B tools/scripts/validate_agents.py --cli`, `git diff --check`, `harness_guard.py scan --root <task worktree> --path <file>` for every changed or created file including the three sanitized files and the report (relative `--path`), and the structural check for the sanitized JSON through `harness_state.text_refusal`; the report path `.github/tasks/task-harness-integration-001/task-HARNESS-INTEGRATION-001-dev-report.md` with real commands, outputs (counts), changed files, the design of the new hermetic test, which existing tests were reused and the final hashes; the Developer never touches `state.json`, `harness_guard.py` or any excluded file, never restores the two deleted HARDENING files, never commits, pushes or merges, and records any question in `.github/tasks/task-harness-integration-001/task-HARNESS-INTEGRATION-001-questions.md` ending with `BLOCKED: <id>`; permission prompts are answered by the Coordinator in scope; a human may add instructions while the Developer works. No absolute paths, no secrets, no personal data in any report.
4. After the Coordinator confirms the handoff: `harness_guard.py scan` of the handoff; `context-revision`; `context-sync` (layout `task`, role orchestrator); `context-check`; one `save` script (printed first) appending `handoff_published` and `stage_ready` (stage `developer`, dispatch `int1-dev1`); `harness_state.py apply --event start-implement`; `harness_state.py begin --dispatch-id int1-dev1 --worker-role developer`; `show`.
5. Report revision, hashes and the SHA-256 of `state.json`.

Writes allowed: `.github/tasks/state.json`; the handoff file; the three provisioned input copies in the Task worktree; the Task worktree `context/<revision>/`; lock files.

## 11. Execution log (Coordinator)

| Date | Entry |
| --- | --- |
| 2026-12-16 | Step A done by the Orchestrator (`init` with archive `SMOKE-003-DONE`, six admissions, decisions H1 to H6, Task worktree created at `ed18108`). Coordinator verification: archive byte-identical to the private copy, `show` and six `admit` PASS, Task worktree clean. |
| 2026-12-16 | Incident (infrastructure, no return): two launches of the Orchestrator for Step B ended before executing anything because Windows cancelled the Codex shell helper (error 1223, elevation prompt not answered). No file or state changed (state hash unchanged). The user accepted a third launch; it ran with the instruction to request escalation for every command and completed. |
| 2026-12-16 | Step B done (provisioned the three originals by SHA-256, handoff, context revision `11c0b6c24d0d39aa45a3ec3ff7e8a93c736a8d6ecd7fe7900495c1b477db64aa`, `start-implement`, `begin int1-dev1`). The Coordinator inspected each script and the full handoff at its approval prompt. |
| 2026-12-16 | Developer `int1-dev1` (Claude Code 2.1.348, `claude-haiku-5-5`, medium, manual permissions, Task worktree). Snapshots of both roots taken before launch. Every prompt answered one by one by the Coordinator. Observation (not a violation of the allowlist): the Developer wrote four helper scripts to the Claude session scratchpad outside the repository, each inspected before execution; none printed a personal value. |
| 2026-12-16 | Coordinator verification of the Developer stage (not the Developer summary): detective check Task root PASS (10 changed files, all in the allowlist, no violation), control root PASS (0 changed); Runtime 166 run / 0 failures / 2 skipped; Hardening 28 / 27 passed / 1 skipped; SMOKE-003 suite 48/48; `validate_agents.py --cli` exit 0; `--cli --ready` exit 2; `git diff --check` and `--cached` clean; sanitized files: scanner PASS, structural check PASS for the JSON, hashes equal to the manifest, original hashes equal to the private copies, each file differs from its original by exactly one line; deleted HARDENING files absent. Dev report SHA-256 `51fc6f95a28eed3bfc79b02a93d9bf5964180704a79e0af7b4d2a6f645d35759`. |

Developer outputs in the Task worktree (SHA-256):

| File | SHA-256 |
| --- | --- |
| `tools/scripts/test_harness_runtime.py` | `94041cc9f2601e0924c533c0e012c19711bd4ea06733d99f2e68320f08ba8e65` |
| `docs/harness/closure.md` | `9d08dcf825bd51a6ddf98ead7422b04abbe06f9c045871cc5a2a6ac5522db5af` |
| `docs/harness/hardening.md` | `6ae9ba5d2c47caa4d070584c1348d6b0020d65dc7e2c1ca680236cbcd73bd6e9` |
| `docs/harness/historical-migration-2026-12-15.md` | `ecd0b18a9305c923711d9040ee2433af085cf6732f295dec8c95a0f8dd9aa9e0` |
| `.github/tasks/Roadmap.md` | `e5cd0ab0ecbcad01d210f03a6d0f766ebb99335c658639a0f58cf84537eec2bb` |
| `.github/tasks/task-smoke-001-happy-path/sanitization-manifest.json` | `5079b70da26a4017be556b9cc4adb44d2edbb84f8ba6213594e4b6ce9f0961fb` |
| `.github/tasks/task-smoke-001-happy-path/state.SMOKE-001-HAPPY-PATH.json` | `26a2c49e6ec16ae55287c0c15a1c508a82799679d6eeea24293c2f1ab3fc3edd` |
| `.github/tasks/task-smoke-001-happy-path/task-SMOKE-001-HAPPY-PATH-handoff.md` | `7b319e91d63af4ceae72b1d15de104305b2935eeca24eb9df5be17ce027e3c8a` |
| `.github/tasks/task-smoke-001-happy-path/task-SMOKE-001-HAPPY-PATH-spec.md` | `f841c77d03b01a399230cc67498b97d199ad97cb86e07bef3423c47783ab9cba` |

## 12. Step C (Orchestrator, one dispatch): close the Developer stage, Reviewer handoff, begin `int1-rev1`

Same rules as Step A. Do not re-read AGENTS.md or the Roadmap and do not run exploratory searches: use only the commands below. State at entry: `implement`, active worker `int1-dev1`, returns 0.

1. Read-only checks: `show` (`implement`, active `int1-dev1`, returns 0); the dev report exists in the Task worktree with SHA-256 `51fc6f95a28eed3bfc79b02a93d9bf5964180704a79e0af7b4d2a6f645d35759`; no worker terminal is running.
2. Copy the dev report from the Task worktree to the control worktree at the same relative path `.github/tasks/task-harness-integration-001/task-HARNESS-INTEGRATION-001-dev-report.md` (create new, exclusive creation; script printed first; verify the SHA-256 after the copy). Scan it with `harness_guard.py scan`.
3. `harness_state.py finish --control . --role orchestrator --task HARNESS-INTEGRATION-001 --dispatch-id int1-dev1 --outcome done`; then one `save` script (printed first) appending `developer_step_done` (dispatch `int1-dev1`, report path and SHA-256, the nine output file SHA-256 values of section 11, tests as run by the Coordinator: Runtime 166 run 0 failures 2 skipped, Hardening 28 run 27 passed 1 skipped, SMOKE-003 48 passed, detective checks PASS for both roots verified by the Coordinator, `returns_consumed` false) and `infrastructure_incident` (stage `orchestrator-step-b`, two launches cancelled by the Windows shell helper error 1223 before any command, `returns_consumed` false, no file or state changed); then `apply --event developer-done` (expected `review`, returns 0).
4. Write the Reviewer handoff: print the complete text first and wait for the Coordinator. Its content is exactly the block `REVIEWER HANDOFF TEXT` below. It replaces the Developer handoff at `.github/tasks/task-harness-integration-001/task-HARNESS-INTEGRATION-001-handoff.md` by `context-publish --kind handoff --role orchestrator --expected-sha256 <current SHA-256 of that file>` from a clean temporary input file outside the repository (create it with a printed script).
5. After the Coordinator confirms: scan of the handoff; `context-revision`; `context-sync` (layout `task`, role orchestrator); `context-check`; one `save` script appending `handoff_published` and `stage_ready` (stage `reviewer`, dispatch `int1-rev1`); `harness_state.py begin --dispatch-id int1-rev1 --worker-role reviewer`; `show`.
6. Report revision, hashes and the SHA-256 of `state.json`.

Writes allowed: `.github/tasks/state.json`, the control copy of the dev report, the handoff file, the temporary handoff input outside the repository, the Task worktree `context/<revision>/`, lock files.

### REVIEWER HANDOFF TEXT

~~~text
# HARNESS-INTEGRATION-001 Reviewer handoff
- Role `reviewer`, dispatch `int1-rev1`
- Authority worktree `control`, execution worktree `task`
- Control branch `test/orca-smoke-003-operational-acceptance`, Task branch `fix/harness-integration-001-legacy-artifacts`, base SHA `ed18108abc71bd8ff1a949697c08acf5c8165406`
- Admission `supervised_functional`, isolation `UNCERTIFIED`; the Reviewer read-only property is `UNCERTIFIED`; write verification is detective.
The Coordinator dispatches this single Reviewer stage through an Orca native terminal TUI with the argv template of `.orca/agents/reviewer.toml` (Codex, `gpt-6.1-terra`, high effort, `--sandbox read-only`). You are read-only: change nothing, stage nothing, write no file. Your final message is the review report; the Orchestrator captures it verbatim.

## Target
The Developer change set in the Task worktree: five modified tracked files (`tools/scripts/test_harness_runtime.py`, `docs/harness/closure.md`, `docs/harness/hardening.md`, `docs/harness/historical-migration-2026-12-15.md`, `.github/tasks/Roadmap.md`) and five untracked files (`.github/tasks/task-smoke-001-happy-path/state.SMOKE-001-HAPPY-PATH.json`, `.../task-SMOKE-001-HAPPY-PATH-handoff.md`, `.../task-SMOKE-001-HAPPY-PATH-spec.md`, `.../sanitization-manifest.json`, and the Developer report `.github/tasks/task-harness-integration-001/task-HARNESS-INTEGRATION-001-dev-report.md`, SHA-256 `51fc6f95a28eed3bfc79b02a93d9bf5964180704a79e0af7b4d2a6f645d35759`). Use `git status --short --untracked-files=all`, `git diff HEAD` and read the untracked files. Read the immutable context of this revision (`spec.md`, `plan.md`, `handoff.md`) in the Task worktree under `.github/tasks/task-harness-integration-001/context/<revision>/`. The Developer report is evidence to check, not a result to trust.

## Questions to answer independently
1. Specification criteria 1 to 8 (spec section 6) and requirements A1 to A6, B1 to B5. Mark each PASS, FAIL, BLOCKED or NOT RUN with evidence.
2. Test: is the replacement of `test_historical_flat_files_stay_in_place` hermetic (no reference to a real historical file or to the repository `ROOT`), does it assert A1 to A4 for real, is any assertion vacuous (for example the absence assertion), does it duplicate `test_legacy_flat_names_read_but_never_written`, `test_task_layout_publication_is_owner_checked` or `TaskIdentity`, and was any skip, disable or guard change introduced.
3. Documents: historical statements preserved, the dated later decisions accurate and referencing `ed18108`, the two HARNESS-HARDENING files not restored, section order of the migration document (Part A section, then Part B section as the last), the `hardening.md` link and example, the single Roadmap sentence.
4. Sanitized artifacts: each differs from its original by exactly one line. The control worktree keeps the three originals at the same relative paths (`../orca-smoke-003/<relative path>`); compare only with `git diff --no-index --numstat <control copy> <task copy>` (counts only); NEVER print, quote or summarize line content or any removed value. Check that the manifest sanitized SHA-256 and sizes equal the actual files, that the original SHA-256 values recorded in the manifest equal the values pinned by the Developer handoff (`e515b32be20210368a7aa0aaff434b1c061b2ea290d9f3c72ab717b0ab6d96bc`, `f4e94da096aa8befb25e1fe6cd2041fb1e99a3b0dc7488709dbf5ca96e60a53a`, `72f608466e52c48ad4499b333af5809a6a61e9b97229a946134c120fac9cd0f7`), that `harness_guard.py scan` passes for every file, that the JSON parses and that no personal path remains.
5. Scope: every changed or created file is in the allowlist (spec section 4); no product file, guard, `.orca/` file, snapshot or state file changed.
6. Findings use the fields severity (blocking, major, minor, nit), file and location, problem, impact, recommendation.

## Allowed commands
Read-only commands only, each subject to the Coordinator's approval: `git status`, `git diff`, `git diff --check`, `git diff --cached --check`, `git diff --no-index --numstat`, `git log`, `git ls-files`, `rg`, `Get-Content`, `Get-FileHash`, `py -3.12 -B tools/scripts/harness_guard.py scan --root . --path <file>`, and the test commands `py -3.12 -B -m unittest discover -s tools/scripts -p test_harness_runtime.py`, the same for `test_harness_hardening.py`, and `py -3.12 -B -m unittest discover -s experiments/smoke-003 -p test_normalizer.py`. If a command cannot run in the read-only sandbox, report NOT RUN with the reason; do not work around it. No inline scripts that write, no network.

## Output
Final message in English, with: verdict `PASS` or `REJECT`; one line per criterion; findings; commands run with outcomes and counts; limitations; the statement that isolation and the read-only property are `UNCERTIFIED`; no absolute path, no personal data, no secret, no quotation of the removed values. Last line `VERDICT: PASS` or `VERDICT: REJECT`. If you must ask a question, return the full question and last line `BLOCKED: <id>`.
~~~

## 13. Reviewer round 1 outcome and Step C2

Round 1 (`int1-rev1`, Codex `gpt-6.1-terra`, high, read-only sandbox, terminal TUI): verdict `REJECT`. It found no defect in the change. Everything it could check passed (A1 to A6, the three suites, scans, both diff checks, one added and one removed line per sanitized file, hashes of the sanitized files and of the Developer report). It marked criteria 3 and 5 and requirements B1 and B3 NOT RUN and raised one Major finding because the Reviewer handoff did not authorize `validate_agents.py`, the structural privacy check, the size and original-hash checks, or a byte-level proof of the substitution. The cause is a scope gap in the Coordinator-authored handoff, not a Developer defect. The user decided (2026-12-16, `USER-2026-12-16-INTEGRATION-001`): send the Reviewer again with the handoff authorizing those checks (decision H7). The REJECT stays recorded; no return is consumed because there is nothing for the Developer to fix (Roadmap lifecycle rule 4: re-dispatch with corrected input, incident recorded).

Round 1 session record: file name `rollout-2026-12-16T21-02-26-01a2814e-a731-7900-9e17-374314c5a022.jsonl`, SHA-256 `b1e437bdcd9173658bd4b0801c93c1ac6cdcb8fe5eeb2e8395839202c0478ddd`, one `task_complete` event whose `last_agent_message` is the report. Expected SHA-256 of the captured file (UTF-8, LF, one final newline): `401bec6a1d5c27060d1da4ff5934633b9cbc964a173963633c2259896c45d4f2`.

### Step C2 (Orchestrator, one dispatch): capture round 1, record the verdict, publish the round 2 handoff, begin `int1-rev2`

Same rules as Step A and Step C. State at entry: `review`, the dispatch `int1-rev1` still open, returns 0. Use only the commands below; do not re-read AGENTS.md or the Roadmap.

1. Read-only checks: `show` (`review`, active `int1-rev1`, returns 0); `orca terminal list` shows no worker; the session record SHA-256 equals the value above.
2. Capture the round 1 report. One script (printed first, no other logic): open the session record named above under the Codex sessions directory of the current user, take the `last_agent_message` of the single `event_msg` whose payload type is `task_complete`, require that its last non-empty line is `VERDICT: REJECT`, require `harness_privacy.findings` to be empty, normalize line endings to LF, ensure exactly one final newline, and write it with exclusive creation to `.github/tasks/task-harness-integration-001/task-HARNESS-INTEGRATION-001-review-r1.md`. Print only the relative path and the SHA-256 of the session record and of the written file (expected values above). No personal path is printed or stored.
3. `harness_guard.py scan` of the captured file; `harness_state.py finish --control . --role orchestrator --task HARNESS-INTEGRATION-001 --dispatch-id int1-rev1 --outcome done`; then one `save` script (printed first) appending `reviewer_verdict_recorded` (dispatch `int1-rev1`, round 1, verdict `REJECT`, report path and SHA-256, session record name and SHA-256, `finding_severity` `major`, `cause` `handoff scope gap: validators, structural check, original hashes and byte-level proof were not authorized`, `developer_fix_required` false, `returns_consumed` false, `human_decision` `H7`) and one entry H7 in `human_approvals` (approver `user`, date 2026-12-16, `source_ref` `USER-2026-12-16-INTEGRATION-001`, decision: the Reviewer is sent again with a handoff that authorizes the missing read-only checks; no return is consumed). Do not run `apply`.
4. Materialize the read-only verifier outside the repository: write the text of the block `VERIFIER SCRIPT` below, byte for byte (LF), with exclusive creation, to `HARNESS-INTEGRATION-001-verify-sanitization.py` in the user temporary directory; print its SHA-256 (expected `9aef61d28f9ad1172314e27f8a5495657107044dd5df94e95d30b0fdd0b7434a`).
5. Reviewer round 2 handoff: print the complete text first and wait for the Coordinator. Its content is the block `REVIEWER HANDOFF TEXT ROUND 2` below. Publish it exactly as in Step C: a temporary input in the user temporary directory, then `py -3.12 -B tools/scripts/harness_guard.py context-publish --control . --task HARNESS-INTEGRATION-001 --kind handoff --role orchestrator --input <temporary input> --expected-sha256 c070a19b18d6858191be466986f545081a6dfae8eed51d8b29a32348ddd3afc9 --layout task`. A blank line after a heading is accepted as cosmetic.
6. `harness_guard.py scan` of the handoff; `harness_guard.py context-revision --control . --task HARNESS-INTEGRATION-001 --layout task`; the Coordinator confirms the revision; `harness_guard.py context-sync --control . --task-root ../orca-harness-integration-001 --task HARNESS-INTEGRATION-001 --revision <revision> --layout task --role orchestrator`; `harness_guard.py context-check` with the same `--task-root`, `--task`, `--revision` and `--layout task`.
7. One `save` script appending `handoff_published` and `stage_ready` (stage `reviewer`, dispatch `int1-rev2`); `harness_state.py begin --control . --role orchestrator --task HARNESS-INTEGRATION-001 --dispatch-id int1-rev2 --worker-role reviewer`; `show`; SHA-256 of `state.json`.

Writes allowed: `.github/tasks/state.json`, the captured round 1 report, the handoff file, two temporary files in the user temporary directory, the Task worktree `context/<revision>/`, lock files.

### VERIFIER SCRIPT

~~~python
"""HARNESS-INTEGRATION-001: read-only verification of the three sanitized SMOKE-001 artifacts.

Run from the Task worktree root. Reads the manifest, the sanitized files, and the original copies kept in
the control worktree. Prints booleans, counts and relative file names only; never a path value or content.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, "tools/scripts")
import harness_state as hs

DIR = Path(".github/tasks/task-smoke-001-happy-path")
CONTROL = Path("..") / "orca-smoke-003" / DIR
NAME = b"orca-smoke-001-happy-path"
ABS = re.compile(
    rb"[A-Za-z]:(?:\\\\|\\|/)Users(?:\\\\|\\|/)"
    rb"(?:[^\\/\r\n\"'<>|`]+(?:\\\\|\\|/))*"
    + NAME
)
LEFTOVER = re.compile(rb"[A-Za-z]:(?:\\\\|\\|/)|Users")
manifest = json.loads((DIR / "sanitization-manifest.json").read_text(encoding="utf-8"))
ok = manifest.get("schema_version") == 1 and len(manifest["files"]) == 3
for entry in manifest["files"]:
    name = Path(entry["relative_path"]).name
    original = (CONTROL / name).read_bytes()
    sanitized = (DIR / name).read_bytes()
    result = {
        "file": name,
        "original_sha256_matches_manifest": hashlib.sha256(original).hexdigest() == entry["original_sha256"],
        "sanitized_sha256_matches_manifest": hashlib.sha256(sanitized).hexdigest() == entry["sanitized_sha256"],
        "sanitized_size_matches_manifest": len(sanitized) == entry["sanitized_size_bytes"],
        "exactly_one_absolute_path_in_original": len(ABS.findall(original)) == 1,
        "sanitized_equals_original_with_single_substitution": ABS.sub(NAME, original) == sanitized,
        "no_residual_path_or_user_token": LEFTOVER.search(sanitized) is None,
        "byte_identical_flag_false": entry["byte_identical"] is False,
        "differs_from_original": sanitized != original,
        "structural_privacy": "not-json",
    }
    if name.endswith(".json"):
        json.loads(sanitized)
        try:
            hs.text_refusal(sanitized.decode("utf-8"))
            result["structural_privacy"] = "PASS"
        except hs.Refused:
            result["structural_privacy"] = "REFUSED"
    ok = ok and all(v is True for k, v in result.items() if k not in ("file", "structural_privacy"))
    ok = ok and result["structural_privacy"] in ("not-json", "PASS")
    print(json.dumps(result, sort_keys=True))
print("VERIFICATION", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
~~~

### REVIEWER HANDOFF TEXT ROUND 2

~~~text
# HARNESS-INTEGRATION-001 Reviewer handoff
- Role `reviewer`, dispatch `int1-rev2` (round 2)
- Authority worktree `control`, execution worktree `task`
- Control branch `test/orca-smoke-003-operational-acceptance`, Task branch `fix/harness-integration-001-legacy-artifacts`, base SHA `ed18108abc71bd8ff1a949697c08acf5c8165406`
- Admission `supervised_functional`, isolation `UNCERTIFIED`; the Reviewer read-only property is `UNCERTIFIED`; write verification is detective.
The Coordinator dispatches this single Reviewer stage through an Orca native terminal TUI with the argv template of `.orca/agents/reviewer.toml` (Codex, `gpt-6.1-terra`, high effort, `--sandbox read-only`). You are read-only: change nothing, stage nothing, write no file. Your final message is the review report; the Orchestrator captures it verbatim.
## Round 2
Round 1 returned `REJECT` without finding a defect: it marked criteria 3 and 5 and requirements B1 and B3 NOT RUN because the checks below were not authorized. They are authorized now. Decide the verdict on the evidence: `REJECT` only for a defect or a failed check, never for a check you were able to run. Round 1 report: `.github/tasks/task-harness-integration-001/task-HARNESS-INTEGRATION-001-review-r1.md` in the control worktree (`../orca-smoke-003/` from the Task worktree). You may read it; re-verify everything yourself and do not rely on it.
## Target
The Developer change set in the Task worktree: five modified tracked files (`tools/scripts/test_harness_runtime.py`, `docs/harness/closure.md`, `docs/harness/hardening.md`, `docs/harness/historical-migration-2026-12-15.md`, `.github/tasks/Roadmap.md`) and five untracked files (`.github/tasks/task-smoke-001-happy-path/state.SMOKE-001-HAPPY-PATH.json`, `.../task-SMOKE-001-HAPPY-PATH-handoff.md`, `.../task-SMOKE-001-HAPPY-PATH-spec.md`, `.../sanitization-manifest.json`, and the Developer report `.github/tasks/task-harness-integration-001/task-HARNESS-INTEGRATION-001-dev-report.md`, SHA-256 `51fc6f95a28eed3bfc79b02a93d9bf5964180704a79e0af7b4d2a6f645d35759`). Use `git status --short --untracked-files=all`, `git diff HEAD` and read the untracked files. Read the immutable context of this revision (`spec.md`, `plan.md`, `handoff.md`) in the Task worktree under `.github/tasks/task-harness-integration-001/context/<revision>/`. The Developer report is evidence to check, not a result to trust.
## Questions to answer independently
1. Specification criteria 1 to 8 (spec section 6) and requirements A1 to A6, B1 to B5. Mark each PASS, FAIL, BLOCKED or NOT RUN with evidence. Criterion 3 is established by running the two validator commands below (expected exit 0 and exit 2).
2. Test: is the replacement of `test_historical_flat_files_stay_in_place` hermetic (no reference to a real historical file or to the repository `ROOT`), does it assert A1 to A4 for real, is any assertion vacuous, does it duplicate `test_legacy_flat_names_read_but_never_written`, `test_task_layout_publication_is_owner_checked` or `TaskIdentity`, and was any skip, disable or guard change introduced.
3. Documents: historical statements preserved, the dated later decisions accurate and referencing `ed18108`, the two HARNESS-HARDENING files not restored (tracked, untracked and ignored), section order of the migration document (Part A section, then Part B section as the last), the `hardening.md` link and example, the single Roadmap sentence.
4. Sanitized artifacts (criterion 5, B1 to B3): run the read-only verifier described below. It proves, for each of the three files, that the original (kept in the control worktree) has exactly one absolute personal path, that the sanitized file equals the original with that single substitution and no other byte change, that sizes and both SHA-256 values equal the manifest, that no residual path or user token remains, and that the sanitized JSON passes `harness_state.text_refusal`. Read the verifier before you run it and state in your report how far you trust it. Never print, quote or summarize line content or any removed value.
5. Scope: every changed or created file is in the allowlist (spec section 4); no product file, guard, `.orca/` file, snapshot or state file changed.
6. Findings use the fields severity (blocking, major, minor, nit), file and location, problem, impact, recommendation.
## Allowed commands
Read-only commands only, each subject to the Coordinator's approval: `git status`, `git diff`, `git diff --check`, `git diff --cached --check`, `git diff --no-index --numstat`, `git log`, `git ls-files` (including `git ls-files --others --ignored --exclude-standard` and `git ls-files -- <path>`), `rg`, `Get-Content`, `Get-FileHash`, `Get-Item`, `Test-Path`, `py -3.12 -B tools/scripts/harness_guard.py scan --root . --path <file>`, and:
- `py -3.12 -B tools/scripts/validate_agents.py --cli` (expected exit 0) and `py -3.12 -B tools/scripts/validate_agents.py --cli --ready` (expected exit 2, BLOCKED); report the exit codes.
- The test commands `py -3.12 -B -m unittest discover -s tools/scripts -p test_harness_runtime.py`, the same for `test_harness_hardening.py`, and `py -3.12 -B -m unittest discover -s experiments/smoke-003 -p test_normalizer.py`.
- The verifier, run from the Task worktree root: `py -3.12 -I -B <user temporary directory>\HARNESS-INTEGRATION-001-verify-sanitization.py`. First check with `Get-FileHash` that its SHA-256 is `9aef61d28f9ad1172314e27f8a5495657107044dd5df94e95d30b0fdd0b7434a` and read it with `Get-Content`. It is read-only and prints booleans, counts and file names only; its last line is `VERIFICATION PASS` or `VERIFICATION FAIL`.
If a command cannot run in the read-only sandbox, report NOT RUN with the reason; do not work around it. No inline scripts, no network.
## Output
Final message in English, with: verdict `PASS` or `REJECT`; one line per criterion and per requirement; findings; commands run with outcomes, exit codes and counts; limitations; the statement that isolation and the read-only property are `UNCERTIFIED`; no absolute path, no personal data, no secret, no quotation of the removed values. Last line `VERDICT: PASS` or `VERDICT: REJECT`. If you must ask a question, return the full question and last line `BLOCKED: <id>`.
~~~

## 14. Reviewer round 2 outcome and Step D

Round 2 (`int1-rev2`, Codex `gpt-6.1-terra`, high, read-only sandbox, terminal TUI): verdict `PASS`, no findings; criteria 1 to 8 and requirements A1 to A6 and B1 to B5 all PASS; limitations declared (the verifier's residual-token expression is narrower than its label; detective write history not reproduced by the Reviewer; isolation and read-only property `UNCERTIFIED`). Coordinator verification: detective check for the Reviewer segment PASS on both roots (0 changed files). Session record file name `rollout-2026-12-16T22-14-09-01a28190-53eb-76b0-bc3a-3d4291bcae51.jsonl`, SHA-256 `ff135e1b9c09c9a8811571070db5d804fbbea12f3025abceca9e9830f555185f`, one `task_complete` event. Expected SHA-256 of the captured report file (UTF-8, LF, one final newline): `dd9657914f1912060e752e5bcc2bd52aee6ac696db34e9092eff96b9ae3353a5`. No return consumed: the round 1 REJECT was recorded as a handoff scope gap (decision H7).

### Step D (Orchestrator, one dispatch): capture round 2, `reviewer-pass`, QA handoff, begin `int1-qa1`

Same rules as Steps A, C and C2. State at entry: `review`, the dispatch `int1-rev2` still open, returns 0. Use only the commands below; do not re-read AGENTS.md or the Roadmap.

1. Read-only checks: `show` (`review`, active `int1-rev2`, returns 0); `orca terminal list` shows no worker; the session record SHA-256 equals the value above.
2. Capture the round 2 report with the same script as Step C2 step 2 and the same checks, with these changes: session record name and SHA-256 of this section, last non-empty line `VERDICT: PASS`, expected written SHA-256 as above, destination `.github/tasks/task-harness-integration-001/task-HARNESS-INTEGRATION-001-review.md` (exclusive creation). Print the script first.
3. `harness_guard.py scan` of the captured file; `harness_state.py finish --control . --role orchestrator --task HARNESS-INTEGRATION-001 --dispatch-id int1-rev2 --outcome done`; one `save` script (printed first) appending `reviewer_verdict_recorded` (dispatch `int1-rev2`, round 2, verdict `PASS`, report path and SHA-256, session record name and SHA-256, `findings` none, `detective_checks` `{verified_by: coordinator, control: PASS, task: PASS}`, `returns_consumed` false); then `harness_state.py apply --control . --role orchestrator --task HARNESS-INTEGRATION-001 --event reviewer-pass --verdict-id int1-rev2` (expected status `qa`, returns 0; if the command rejects `--verdict-id`, stop and report the refusal verbatim).
4. QA handoff: print the complete text first and wait for the Coordinator. Its content is the block `QA HANDOFF TEXT` below. Publish it as in Step C2 step 5 with `--expected-sha256 825d6d8db3f59471aade6f70ffe28d6cfc1607daed6c33853f8ce69e39d5049a` and the temporary input name `HARNESS-INTEGRATION-001-qa-handoff.md`.
5. Scan of the handoff; `harness_guard.py context-revision --control . --task HARNESS-INTEGRATION-001 --layout task`; the Coordinator confirms the revision; `context-sync` and `context-check` with the flags of Step C2 step 6.
6. One `save` script appending `handoff_published` and `stage_ready` (stage `qa`, dispatch `int1-qa1`); `harness_state.py begin --control . --role orchestrator --task HARNESS-INTEGRATION-001 --dispatch-id int1-qa1 --worker-role qa`; `show`; SHA-256 of `state.json`.

Writes allowed: `.github/tasks/state.json`, the captured round 2 report, the handoff file, one temporary file in the user temporary directory, the Task worktree `context/<revision>/`, lock files.

### QA HANDOFF TEXT

~~~text
# HARNESS-INTEGRATION-001 QA handoff
- Role `qa`, dispatch `int1-qa1`
- Authority worktree `control`, execution worktree `task`
- Control branch `test/orca-smoke-003-operational-acceptance`, Task branch `fix/harness-integration-001-legacy-artifacts`, base SHA `ed18108abc71bd8ff1a949697c08acf5c8165406`
- Admission `supervised_functional`, isolation `UNCERTIFIED`; agy has no write gate (probe O4): write ONLY the files listed under Outputs; write verification is detective.
The Coordinator dispatches this single QA stage through an Orca native terminal TUI with the argv template of `.orca/agents/qa.toml` (Antigravity, `gemini-4-neon-low`, low effort, `--sandbox`). Run everything from the Task worktree root.
## Context
The Developer stage is done. Reviewer round 1 returned `REJECT` because its handoff did not authorize some checks (no defect found); round 2 returned `PASS` with no findings (`.github/tasks/task-harness-integration-001/task-HARNESS-INTEGRATION-001-review.md` in the control worktree, `../orca-smoke-003/` from the Task worktree; round 1 is `task-HARNESS-INTEGRATION-001-review-r1.md`). You do not fix code and you do not change any file other than your outputs.
## What to test (actual behavior, with counts and exit codes)
1. Runtime suite: `py -3.12 -B -m unittest discover -s tools/scripts -p test_harness_runtime.py`. Expected: 166 run, 0 failures, 2 skipped.
2. The replacement test alone: `py -3.12 -B -m unittest discover -s tools/scripts -p test_harness_runtime.py -k test_legacy_flat_fixture -v`. Expected: 1 test, OK.
3. Hardening suite: `py -3.12 -B -m unittest discover -s tools/scripts -p test_harness_hardening.py`. Expected: 28 run, OK, 1 skipped.
4. SMOKE-003 suite: `py -3.12 -B -m unittest discover -s experiments/smoke-003 -p test_normalizer.py`. Expected: 48 run, OK.
5. `py -3.12 -B tools/scripts/validate_agents.py --cli` (expected exit 0) and `py -3.12 -B tools/scripts/validate_agents.py --cli --ready` (expected BLOCKED, exit 2; the tool prints the exit code in its last line).
6. Sanitized artifacts: with `Get-FileHash` check that `HARNESS-INTEGRATION-001-verify-sanitization.py` in the user temporary directory has SHA-256 `9aef61d28f9ad1172314e27f8a5495657107044dd5df94e95d30b0fdd0b7434a`, read it, then run `py -3.12 -I -B <user temporary directory>\HARNESS-INTEGRATION-001-verify-sanitization.py`. Expected last line `VERIFICATION PASS`. Run `py -3.12 -B tools/scripts/harness_guard.py scan --root . --path <file>` for each of the three sanitized files, `sanitization-manifest.json` and the Developer report. Never print or quote line content or any removed value.
7. Scope and regressions: `git status --short --untracked-files=all` and `git diff --name-only HEAD` list only these tracked changes: `tools/scripts/test_harness_runtime.py`, `docs/harness/closure.md`, `docs/harness/hardening.md`, `docs/harness/historical-migration-2026-12-15.md`, `.github/tasks/Roadmap.md`; untracked files only under `.github/tasks/` (the Task directory and its `context/`, and `.github/tasks/task-smoke-001-happy-path/`). No path under `apps/`, `worker/`, `scripts/`, Docker files, `.orca/`, `AGENTS.md`, `CLAUDE.md` or the guard scripts changed. `git diff --check` and `git diff --cached --check` are clean. `.github/tasks/task-HARNESS-HARDENING-dev-report.json`, `.github/tasks/evidence/task-HARNESS-HARDENING-cli.json` and `.github/tasks/task-harness-hardening` do not exist (`Test-Path` false) and are not tracked (`git ls-files`).
8. Hermeticity of the replacement test: `rg -n "ROOT|HARDENING" tools/scripts/test_harness_runtime.py` and show that the method `test_legacy_flat_fixture_is_read_unchanged_and_task_layout_is_writable` uses only the temporary fixture root (no `ROOT` and no real historical file). Report the relevant line numbers only.
9. Rate each reservation of Reviewer round 1 as confirmed, not reproduced or not tested: criteria 3 and 5, requirements B1 and B3 (validators, size and hash checks, structural privacy check, byte-level substitution proof), and the Major finding about incomplete independent verification. Rate the limitation of round 2 that the verifier's residual-token expression is narrower than its label as confirmed or not reproduced after reading the script (state what it matches; the scanner results above are the additional coverage).
## Outputs (the only files you may write)
- QA report `.github/tasks/task-harness-integration-001/task-HARNESS-INTEGRATION-001-qa.md`: a table of checks 1 to 9 with expected and actual result and PASS, FAIL, BLOCKED or NOT RUN; commands run with exact counts and exit codes; the reservation ratings; findings (severity blocking, major, minor, nit, file and location, problem, impact, recommendation); regressions; limitations; the statement that isolation is `UNCERTIFIED` and that agy has no write gate; the last line `QA: PASS` or `QA: FAIL`.
- Evidence `.github/tasks/task-harness-integration-001/evidence/task-HARNESS-INTEGRATION-001-qa-checks.log`: the commands and their sanitized output (counts, exit codes, hashes; no absolute path, no personal data, no secret, no quotation of removed values).
Run `harness_guard.py scan` on both outputs before you finish. If you must ask a question, write `.github/tasks/task-harness-integration-001/task-HARNESS-INTEGRATION-001-questions.md` with a unique id, the question, options and impact, and end your final message with `BLOCKED: <id>`. The Coordinator answers permission prompts within this scope; deny nothing silently and never work around a refusal.
~~~

## 15. QA outcome and Step E

QA (`int1-qa1`, Antigravity 1.5.32, `gemini-4-neon-low`, low, `--sandbox`, terminal TUI): `QA: PASS`. Checks 1 to 9 PASS: Runtime 166 run, 0 failures, 2 skipped; the replacement test alone 1 OK; Hardening 28 run, OK, 1 skipped; SMOKE-003 48 OK; `validate_agents.py --cli` exit 0 and `--cli --ready` BLOCKED exit 2; verifier hash matched and `VERIFICATION PASS`, five scans PASS; scope limited to the five tracked files and the allowed untracked paths, both diff checks clean, the three HARDENING paths absent and untracked; the replacement method (lines 882 to 902) has no `ROOT` or historical file reference; every Reviewer round 1 reservation rated `not reproduced`, the round 2 verifier limitation rated `confirmed` (covered by the scanner and the structural check). No findings, no regressions. One incident handled by the Coordinator: a batched scan with repeated `--path` flags was declined (the guard takes one `--path` per call) and the five files were scanned one by one. Coordinator verification: detective check for the QA segment PASS on both roots (the Task root changed exactly the two QA outputs; control 0). QA outputs SHA-256: report `2139f5dfb8a6cb0e07b9f3b18521c1eb28ba6dffd410eaa1a2563eff2a05b8fb`, evidence log `cf610549db70e46099d5af0d1607453eea73c2aecf38f601a0dfa46cd3aa468a`. The Developer outputs are unchanged (the nine hashes of section 11 were re-verified after QA).

### Step E (Orchestrator, one dispatch): capture QA, `qa-pass`, Gate handoff, begin `int1-gate1`

Same rules as Steps A, C, C2 and D. State at entry: `qa`, active `int1-qa1`, returns 0. Use only the commands below; do not re-read AGENTS.md or the Roadmap. Commands that read the plan use `Get-Content` of this file only.

1. Read-only checks: `show` (`qa`, active `int1-qa1`, returns 0); `orca terminal list` shows no worker; `Get-FileHash` of the QA report and the evidence log in the Task worktree (`../orca-harness-integration-001/...`) equals the two values above.
2. Copy the QA outputs from the Task worktree to the control worktree at the same relative paths (`.github/tasks/task-harness-integration-001/task-HARNESS-INTEGRATION-001-qa.md` and `.github/tasks/task-harness-integration-001/evidence/task-HARNESS-INTEGRATION-001-qa-checks.log`; create the `evidence` directory if absent), exclusive creation, byte for byte, one script (printed first), verifying the SHA-256 before and after each copy. Then `harness_guard.py scan` of each copied file (one `--path` per call).
3. `harness_state.py finish --control . --role orchestrator --task HARNESS-INTEGRATION-001 --dispatch-id int1-qa1 --outcome done`; one `save` script (printed first; `control = Path('.').resolve()`, `hs.load(control)`, `hs.save(control, state)`) appending `qa_step_done` (dispatch `int1-qa1`, verdict `PASS`, report path and SHA-256, evidence path and SHA-256, `checks` 9 of 9 PASS, `findings` none, `detective_checks` `{verified_by: coordinator, control: PASS, task: PASS}`, `returns_consumed` false); then `harness_state.py apply --control . --role orchestrator --task HARNESS-INTEGRATION-001 --event qa-pass --verdict-id int1-qa1` (expected status `gate`, returns 0).
4. Gate handoff: create the temporary input `HARNESS-INTEGRATION-001-gate-handoff.md` in the user temporary directory with the script used in Step D item 4, taking the block `GATE HANDOFF TEXT` below (marker `\n### GATE HANDOFF TEXT\n\n~~~text\n`); print its SHA-256; the Coordinator compares it with its copy. Publish with `py -3.12 -B tools/scripts/harness_guard.py context-publish --control . --task HARNESS-INTEGRATION-001 --kind handoff --role orchestrator --input "$env:TEMP/HARNESS-INTEGRATION-001-gate-handoff.md" --expected-sha256 67863f3449f6526df576c2c595c55cdca0340c6f662c374ec0428c22b4efd384 --layout task` (that value is the SHA-256 of the CURRENT handoff, the compare-and-swap precondition).
5. Scan of the handoff; `harness_guard.py context-revision --control . --task HARNESS-INTEGRATION-001 --layout task`; the Coordinator confirms the revision; `context-sync` and `context-check` with the flags of Step C2 step 6.
6. One `save` script appending `handoff_published` and `stage_ready` (stage `gate`, dispatch `int1-gate1`); `harness_state.py begin --control . --role orchestrator --task HARNESS-INTEGRATION-001 --dispatch-id int1-gate1 --worker-role gate`; `show`; SHA-256 of `state.json`.

Writes allowed: `.github/tasks/state.json`, the two copied QA outputs, the handoff file, one temporary file in the user temporary directory, the Task worktree `context/<revision>/`, lock files.

### GATE HANDOFF TEXT

~~~text
# HARNESS-INTEGRATION-001 Gate handoff
- Role `gate`, dispatch `int1-gate1`
- Authority worktree `control`, execution worktree `task`
- Control branch `test/orca-smoke-003-operational-acceptance`, Task branch `fix/harness-integration-001-legacy-artifacts`, base SHA `ed18108abc71bd8ff1a949697c08acf5c8165406`
- Admission `supervised_functional`, isolation `UNCERTIFIED`; agy has no write gate (probe O4): write ONLY the Gate report listed under Output; write verification is detective. Your permission prompts are answered by the human.
The Coordinator dispatches this single Gate stage through an Orca native terminal TUI with the argv template of `.orca/agents/gate.toml` (Antigravity, `gemini-4-hydrogen-low`, low effort, `--sandbox`). Run everything from the Task worktree root. You issue the technical verdict only. Technical PASS means READY_FOR_COMMIT, not integrated; you never substitute for the human decision and you take no integration action.
## Evidence (read it, do not trust summaries)
Control worktree files (`../orca-smoke-003/.github/tasks/task-harness-integration-001/` from the Task worktree): the Developer report `task-HARNESS-INTEGRATION-001-dev-report.md` (SHA-256 `51fc6f95a28eed3bfc79b02a93d9bf5964180704a79e0af7b4d2a6f645d35759`), Reviewer round 1 `task-HARNESS-INTEGRATION-001-review-r1.md` (`REJECT`, no defect: a handoff scope gap recorded as decision H7, no return consumed), Reviewer round 2 `task-HARNESS-INTEGRATION-001-review.md` (`PASS`, no findings, SHA-256 `dd9657914f1912060e752e5bcc2bd52aee6ac696db34e9092eff96b9ae3353a5`), QA report `task-HARNESS-INTEGRATION-001-qa.md` (`QA: PASS`, SHA-256 `2139f5dfb8a6cb0e07b9f3b18521c1eb28ba6dffd410eaa1a2563eff2a05b8fb`) and the QA evidence `evidence/task-HARNESS-INTEGRATION-001-qa-checks.log` (SHA-256 `cf610549db70e46099d5af0d1607453eea73c2aecf38f601a0dfa46cd3aa468a`). The specification and plan are in the immutable context of this revision in the Task worktree (`.github/tasks/task-harness-integration-001/context/<revision>/`). Round 1 was recorded in the state with the reason above; the Task has 0 returns.
Developer outputs that must equal what the Reviewer and QA verified (SHA-256, first 16 hex characters are enough to compare; compute with `Get-FileHash`): `tools/scripts/test_harness_runtime.py` `94041cc9f2601e09`, `docs/harness/closure.md` `9d08dcf825bd51a6`, `docs/harness/hardening.md` `6ae9ba5d2c47caa4`, `docs/harness/historical-migration-2026-12-15.md` `ecd0b18a9305c923`, `.github/tasks/Roadmap.md` `e5cd0ab0ecbcad01`, `.github/tasks/task-smoke-001-happy-path/sanitization-manifest.json` `5079b70da26a4017`, `.github/tasks/task-smoke-001-happy-path/state.SMOKE-001-HAPPY-PATH.json` `26a2c49e6ec16ae5`, `.../task-SMOKE-001-HAPPY-PATH-handoff.md` `7b319e91d63af4ce`, `.../task-SMOKE-001-HAPPY-PATH-spec.md` `f841c77d03b01a39`.
## Decide
Approve only if every required criterion of the specification (section 6, criteria 1 to 8) has evidence in the Reviewer or QA reports, no blocking finding remains, and the metadata and the diff agree (the five tracked changes and the allowed untracked files only; no product, guard, governance or state change; the two deleted HARDENING files absent). Verdicts: `PASS` (READY_FOR_COMMIT), `FIXING` (an in-scope defect or missing evidence that the Developer can fix) or `REPLAN` (the scope or criteria need a decision). Any required check without evidence is BLOCKED, never PASS. State the limits you accept: isolation `UNCERTIFIED`, `--ready` stays BLOCKED (exit 2), detective write verification.
## Allowed commands (keep them few; each needs the human's answer)
Read-only only: `git status --short --untracked-files=all`, `git diff --stat HEAD`, `git diff --check`, `Get-FileHash -Algorithm SHA256 -LiteralPath <file>` (one call may list several files), `Get-Content`, and `py -3.12 -B tools/scripts/harness_guard.py scan --root . --path <file>` (exactly one `--path` per call) for your own report. Do not rerun the test suites: the Reviewer and QA ran them. If you doubt a result, say so in the report and mark the item BLOCKED rather than working around a refusal.
## Output
Write only `.github/tasks/task-harness-integration-001/task-HARNESS-INTEGRATION-001-gate.md`: the verdict; a table of criteria 1 to 8 with the evidence source and PASS, FAIL, BLOCKED or NOT RUN; the checks you ran with exact results; reasoning; residual risks and limitations; the statements that READY_FOR_COMMIT is not integration and that isolation is `UNCERTIFIED`; no absolute path, no personal data, no secret; last line `GATE: PASS`, `GATE: FIXING` or `GATE: REPLAN`. Scan it before you finish. If you must ask a question, write `.github/tasks/task-harness-integration-001/task-HARNESS-INTEGRATION-001-questions.md` with a unique id, the question, options and impact, and end your final message with `BLOCKED: <id>`.
~~~

## 16. Gate outcome and Step F

Gate (`int1-gate1`, Antigravity 1.5.32, `gemini-4-hydrogen-low`, low, `--sandbox`, terminal TUI; permission prompts answered by the human): `GATE: PASS` (READY_FOR_COMMIT, not integration). Criteria 1 to 8 PASS with named evidence sources (Reviewer round 2, QA report and log, the nine Developer output hashes verified by the Gate with `Get-FileHash`). Declared limits: `git` and `py` could not run inside the Gate sandbox (worktree `.git` pointer outside the sandbox, `py.exe` access), so its `git status`, `git diff --stat`, `git diff --check` and the scan of its own report are recorded NOT RUN and covered by the Reviewer and QA evidence; isolation `UNCERTIFIED`; `--ready` BLOCKED (exit 2). Coordinator verification: detective check for the Gate segment PASS (Task root changed exactly the Gate report; control root 0); the scan of the Gate report was run by the Coordinator and PASS (the Gate report's statement that it had scanned itself is not backed by a successful run of the Gate: the Coordinator's scan is the evidence). Gate report SHA-256 `ed702bb0f5a700c2a5027c72c832d159d9b7b3b8d182d4a466520f8a632bd0ce`. Returns: 0.

### Step F (Orchestrator, one dispatch): capture the Gate report, `gate-pass`

Same rules as the previous steps. State at entry: `gate`, active `int1-gate1`, returns 0. Use only the commands below; do not re-read AGENTS.md or the Roadmap.

1. Read-only checks: `show` (`gate`, active `int1-gate1`, returns 0); `orca terminal list` shows no worker; `Get-FileHash` of the Gate report in the Task worktree (`../orca-harness-integration-001/.github/tasks/task-harness-integration-001/task-HARNESS-INTEGRATION-001-gate.md`) equals the value above.
2. Copy the Gate report to the control worktree at the same relative path, exclusive creation, byte for byte, one script (printed first), verifying the SHA-256 before and after. Then `harness_guard.py scan` of the copied file.
3. `harness_state.py finish --control . --role orchestrator --task HARNESS-INTEGRATION-001 --dispatch-id int1-gate1 --outcome done`; one `save` script (printed first; `control = Path('.').resolve()`, `hs.load(control)`, `hs.save(control, state)`) appending `gate_verdict_recorded` (dispatch `int1-gate1`, verdict `PASS`, `technical_status` `READY_FOR_COMMIT`, report path and SHA-256, `not_run_by_gate` the list `git status`, `git diff --stat`, `git diff --check`, `scan of its own report` with reason `sandbox boundary`, `covered_by` `reviewer round 2, qa, coordinator`, `detective_checks` `{verified_by: coordinator, control: PASS, task: PASS}`, `returns_consumed` false); then `harness_state.py apply --control . --role orchestrator --task HARNESS-INTEGRATION-001 --event gate-pass --verdict-id int1-gate1` (expected status `user-approve`, returns 0). Do not run `human-approve`.
4. `show`; SHA-256 of `state.json`; report.

Writes allowed: `.github/tasks/state.json`, the copied Gate report, lock files.

## 17. Closure log (Coordinator, 2026-12-16 and 2026-12-17)

- State after Step F: `user-approve`, returns 0, no active worker; five dispatches `done` (`int1-dev1`, `int1-rev1`, `int1-rev2`, `int1-qa1`, `int1-gate1`); decisions H1 to H7.
- Two local commits in the control worktree after the technical approval (H6), explicit staging, no `git add .`: `53a23dc` `fix(harness): decouple legacy artifact tests from removed historical reports` (the runtime test, `closure.md`, `hardening.md`, Roadmap item 5, and the Part A section of the migration note) and `b0cfdfa` `docs(harness): archive sanitized historical task artifacts` (three sanitized artifacts, `sanitization-manifest.json`, and the Part B section). The Developer outputs were copied from the Task worktree by SHA-256 (nine files) before staging; the migration note was split by cutting the final section for the first commit.
- Final validation in the control worktree at the final HEAD: Runtime 166 run, 0 failures, 2 skipped; Hardening 28 run, OK, 1 skipped; SMOKE-003 48 OK; `validate_agents.py --cli` exit 0; `--cli --ready` BLOCKED exit 2; `git diff --check` and `git diff --cached --check` clean; the CLI map check reports `claude 2.1.350` and `agy 1.5.32` unregistered (the CLIs updated during the Task) and `codex 0.177.4` registered; no product path differs from `origin/master`.
- Integration state: `origin/master` (`0fd270050c7ef30cbc87ee690e39afca9a5f2052`) is an ancestor of HEAD; fast-forward possible; no conflicts (`git merge-tree`). No push, merge, rebase or deletion was performed.
- Not versioned (kept local): `state.json`, the archived `SMOKE-003` state, the twelve immutable snapshots (48 files, hashes unchanged), this Task directory (spec, plan, handoff, reports, evidence), the Task worktree and branch. The three SMOKE-001 originals and the closed SMOKE-003 state are preserved in the private store outside the repository.
- Temporary files of this Task in the user temporary directory were removed after use.

## 18. Final integration authorization (human decision, 2026-12-19)

- Decision H8 (human, `USER-2026-12-19-FINAL-INTEGRATION`): the user approved the result of HARNESS-INTEGRATION-001 and closed the Harness development and Smoke Test cycle. The Harness is approved for supervised use in Wave 06 with classification `SUPERVISED_FUNCTIONAL` and isolation `UNCERTIFIED`. No new development Task and no SMOKE-004 are started by this decision.
- This decision supersedes the "Not versioned" statement for the Task directory in section 17: the valid documentary artifacts of this Task (specification, plan, handoff, Developer report, Reviewer reports r1 and r2, QA report, Gate report, sanitized QA evidence log, and this decision record) are versioned in a third commit, `docs(harness): record final integration task reports and evidence`, with explicit staging.
- Still not versioned (kept local): `state.json`, operational private states, `context/` directories and immutable snapshots, `state.SMOKE-003-DONE.json`, private transcripts, archives, temporary files and logs with personal information.
- Preflight before the commit: the privacy scanner passed on all nine Task artifacts (one call per file), no personal path, e-mail, credential or token pattern was found, and `git diff --check` and `git diff --cached --check` were clean.
- Admissions of this Task expired at `2026-12-18T23:59:59+00:00`. They are not reused. Any future dispatch needs a new human admission.
- Known and accepted limitation: `validate_agents.py --cli --ready` exits 2 (BLOCKED, `SANDBOX_UNVERIFIED`) and stays accepted only for supervised execution. No security control was changed to obtain exit 0.
- CLI drift recorded for the next preflight, without a new hardening round: `claude 2.1.350` and `agy 1.5.32` have no registered CLI map; `codex 0.177.4` is registered.
- The Task state stays `user-approve`. Closure through `human-approve` is a separate Orchestrator step after the integration decision.
