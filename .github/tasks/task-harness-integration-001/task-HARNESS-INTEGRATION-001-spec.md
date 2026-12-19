---
name: HARNESS-INTEGRATION-001 — Final Repository Consolidation and Master Merge Preparation
task: HARNESS-INTEGRATION-001
type: harness-consolidation
status: planned
---

# HARNESS-INTEGRATION-001 — Specification

Task authorized by the user on 2026-12-16 (`USER-2026-12-16-INTEGRATION-001`). It closes the Harness development cycle on the repository side: it decouples a compatibility test from two historical reports the user deliberately deleted (commit `ed18108`), publishes sanitized copies of three historical SMOKE-001 artifacts, and prepares the integration of `test/orca-smoke-003-operational-acceptance` into `master`. It changes no product code, no governance, no guard and certifies nothing: isolation stays `UNCERTIFIED`, `--ready` stays BLOCKED (exit 2).

## 1. Baseline

- Control worktree `control`: branch `test/orca-smoke-003-operational-acceptance`, base commit `ed18108abc71bd8ff1a949697c08acf5c8165406`. `origin/master` is `0fd270050c7ef30cbc87ee690e39afca9a5f2052`, an ancestor of the base (0 behind, 10 ahead). No merge or push happens in this Task.
- Task worktree `task`: a separate worktree and branch created by the Orchestrator from the base commit (the guard refuses equal control and Task roots).
- State initialized only through the normal corrected `harness_state.py init`; no alias, no bootstrap exception, no manual edit. The closed SMOKE-003 state is archived by that mechanism.

## 2. Part A — decouple the legacy-artifact test

`test_historical_flat_files_stay_in_place` (`tools/scripts/test_harness_runtime.py`, class `Layout`) fails at the base because it requires the live file `.github/tasks/task-HARNESS-HARDENING-dev-report.json`, deleted by the user in `ed18108`. Those two files must not be restored.

Required behavior of the replacement (hermetic fixtures only, no dependence on any real historical file):

- A1. A legacy flat artifact in a fixture root is read through the legacy layout (`handoff_inputs(..., layout="legacy")`) and its bytes and SHA-256 are preserved.
- A2. Writing to a legacy flat destination is refused (`LEGACY_READ_ONLY`).
- A3. New artifacts of the same Task resolve to the current Task-directory layout and are accepted for writing.
- A4. Tooling creates no `task-<id>` directory for a legacy-only Task (the intent of the old `assertFalse(... task-harness-hardening ...)`).
- A5. The test must not skip, disable or weaken any assertion class; it must not edit `harness_guard.py`. Reuse the existing `Fixture` helpers and avoid duplicating `test_legacy_flat_names_read_but_never_written`, `test_task_layout_publication_is_owner_checked` and `TaskIdentity`; extend or replace instead of copying.
- A6. Reproduce the failure first (record the failing run before the change), then show the Runtime suite passing.

Documentation updates (preserve historical accounts; record the later decision and reference `ed18108`):

- `docs/harness/closure.md` — the "Historical hardening files still flat" bullet.
- `docs/harness/historical-migration-2026-12-15.md` — keep the "Deferred HARNESS-HARDENING files" section as written; append a section "Later decision (2026-12-16)" that records the user's deletion in `ed18108` and the decoupled test. This section must be the final section of the file in Part A.
- `docs/harness/hardening.md` — the dangling link to the removed report and the example scan path; use neutral wording or a placeholder path.
- `.github/tasks/Roadmap.md` — item 5 of the layout rule, one clarifying sentence only.

## 3. Part B — sanitized historical SMOKE-001 artifacts

Three untracked files in `.github/tasks/task-smoke-001-happy-path/`: `state.SMOKE-001-HAPPY-PATH.json`, `task-SMOKE-001-HAPPY-PATH-handoff.md`, `task-SMOKE-001-HAPPY-PATH-spec.md`. Each holds exactly one absolute personal path (a worktree path). The originals are preserved outside the repository (private store) with SHA-256 recorded before any edit.

- B1. Provide sanitized versions at the same repository paths, replacing the personal path with a logical identifier or relative form; change nothing else.
- B2. Never present them as byte-identical to the originals. Record original and sanitized SHA-256, what was substituted (category and count, never the value) and the byte-identity statement in `.github/tasks/task-smoke-001-happy-path/sanitization-manifest.json`.
- B3. Run the existing scanners (`harness_guard.py scan`) on each; for the JSON file also the structural privacy check (`harness_state.text_refusal`). No file may fail.
- B4. A second appended section in `docs/harness/historical-migration-2026-12-15.md` ("Later decision (2026-12-16): SMOKE-001 sanitized artifacts") records the publication. It follows the Part A section.
- B5. If a file cannot be sanitized without losing technical integrity, keep it local only and report why.

## 4. Allowed files (Developer)

- `tools/scripts/test_harness_runtime.py`
- `docs/harness/closure.md`, `docs/harness/historical-migration-2026-12-15.md`, `docs/harness/hardening.md`
- `.github/tasks/Roadmap.md`
- `.github/tasks/task-smoke-001-happy-path/state.SMOKE-001-HAPPY-PATH.json`, `.../task-SMOKE-001-HAPPY-PATH-handoff.md`, `.../task-SMOKE-001-HAPPY-PATH-spec.md`, `.../sanitization-manifest.json`
- `.github/tasks/task-harness-integration-001/task-HARNESS-INTEGRATION-001-dev-report.md` and `-questions.md`

## 5. Exclusions

Everything else, notably: `harness_guard.py`, `harness_state.py`, `harness_privacy.py`, `validate_agents.py`, `cli_map.py`, `test_harness_hardening.py`, `.orca/`, `AGENTS.md`, `CLAUDE.md`, skills, `state.json`, the snapshots, the two deleted HARDENING files (never restore), other Tasks, the StreamRecorder product (`apps/`, `worker/`, Docker), Wave 06 and any new Smoke Test. No network, no dependency installation, no live data.

## 6. Acceptance criteria

1. The reproduced failure is recorded; afterwards Runtime has no failure and no new skip. Count may change; the change is explained.
2. Hardening 28 run / 27 pass / 1 skipped; SMOKE-003 experimental suite 48/48.
3. `validate_agents.py --cli` passes; `--cli --ready` is BLOCKED with exit 2.
4. `git diff --check` and `git diff --cached --check` are clean; the diff touches only allowed files and no product path.
5. Every sanitized file passes scan (and structural check for JSON); the manifest hashes match the files; the original hashes match the private copies.
6. The deleted HARDENING files are not present in the working tree or index.
7. Documents keep historical statements unedited and add the dated later decision referencing `ed18108`.
8. No credential, personal path or raw transcript appears in any new artifact or report.

## 7. Integration boundary

Technical PASS is not integration. The user authorizes the two local commits (suggested messages in the plan) in the control worktree only; no push, merge, rebase, force operation, branch or worktree removal, Wave 06 or SMOKE-004.
