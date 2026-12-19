# HARNESS-INTEGRATION-001 Developer report

- Dispatch: `int1-dev1`, role `developer`
- Task worktree branch: `fix/harness-integration-001-legacy-artifacts`
- Base SHA: `ed18108abc71bd8ff1a949697c08acf5c8165406` (HEAD unchanged; nothing committed, pushed or merged)
- Inputs read: `context/11c0b6c24d0d39aa45a3ec3ff7e8a93c736a8d6ecd7fe7900495c1b477db64aa/` (handoff, spec, plan), `AGENTS.md`, skills `streamrecorder-task-preflight` and `streamrecorder-code-quality`

## Part A: decoupled legacy-artifact test

### Reproduction (before any edit)

Command, from the Task worktree: `py -3.12 -B -m unittest discover -s tools/scripts -p test_harness_runtime.py`

Result: `Ran 166 tests`, `FAILED (failures=1, skipped=2)`.
Failing test: `Layout.test_historical_flat_files_stay_in_place`, assertion at `tools/scripts/test_harness_runtime.py:883` (`assertTrue` on the deleted `.github/tasks/task-HARNESS-HARDENING-dev-report.json`).

### Change

`tools/scripts/test_harness_runtime.py`, class `Layout(Fixture)`: the single method `test_historical_flat_files_stay_in_place` was replaced by `test_legacy_flat_fixture_is_read_unchanged_and_task_layout_is_writable`. It no longer touches any live file.

Hermetic fixture design (all writes go to `self.root`, the per-test temporary directory from `Fixture.setUp`):

- Legacy artifact: `self.put(".github/tasks/task-TEST-1-dev-report.md", ...)` with the payload `b"legacy fixture report\n"`. The `.md` form is deliberate: `harness_guard.LEGACY_FLAT` matches only `.md` flat names.
- A1: `guard.handoff_inputs(root, "TEST-1", [legacy], layout="legacy")` returns exactly `[{"path": legacy, "sha256": guard.digest(payload)}]`. The fixture bytes are unchanged.
- A2: `guard.assert_task_write(legacy)` raises `guard.Blocked` matching `LEGACY_READ_ONLY`.
- A4: `(root / guard.task_dir("TEST-1")).exists()` is false for the legacy-only Task, checked before any Task-layout write.
- A3: `guard.artifact("TEST-1", "dev-report", layout="task")` equals `.github/tasks/task-test-1/task-TEST-1-dev-report.md`; `guard.assert_task_write` accepts it; the fixture writes that file and `guard.handoff_inputs(..., layout="task")` returns its path.

Existing helpers reused: `Fixture` (temporary root and `put`), the `guard` functions above. Not duplicated: `test_legacy_flat_names_read_but_never_written`, `test_task_layout_publication_is_owner_checked`, `TaskIdentity`. The A2 assertion is one `assertRaisesRegex` line that overlaps the existing legacy test on purpose, because the handoff requires the refusal to be verified in the replacement. No skip, disable or guard change was made.

### Result after the change

- Runtime: `Ran 166 tests`, `OK (skipped=2)`. The failure is gone and no skip was added.
- Count change: none. One test method was replaced by one test method, so the count is 166 before and after. The two skips are the existing symlink-environment skips (`NOT RUN` paths), not new ones.
- Focused run of the new method: `Ran 1 test ... OK`.

### Documentation

- `docs/harness/closure.md`: the "Historical hardening files still flat" bullet is kept unedited. A "Later decision (2026-12-16)" continuation references `ed18108`.
- `docs/harness/historical-migration-2026-12-15.md`: all historical sections kept unedited, including "Deferred HARNESS-HARDENING files". The section "Later decision (2026-12-16)" was appended as the final section for Part A, and a second section for Part B follows it.
- `docs/harness/hardening.md`: the example scan path is now the placeholder `<REPOSITORY-RELATIVE-REPORT-PATH>`. The dangling report link is replaced by neutral wording that refers to `ed18108`.
- `.github/tasks/Roadmap.md`: one sentence added to item 5 of the layout rule.

## Part B: sanitized SMOKE-001 artifacts

- Original SHA-256 verified in the Task worktree before any edit. All three matched the handoff values.
- Each file had exactly one absolute personal path, which is a worktree path containing spaces. The sanitizer matched the whole path up to the leaf directory and replaced it with the literal `orca-smoke-001-happy-path`. No other byte changed. The substitution value is not recorded in any artifact.
- Post-edit checks in the sanitizer: no `Users`, drive-letter path or user-name token remains. The JSON file parses with `json.loads`.
- Manifest: `.github/tasks/task-smoke-001-happy-path/sanitization-manifest.json`, `schema_version` 1. It records per file the relative path, original SHA-256, sanitized SHA-256, sanitized size, category `personal-path`, count 1 and `byte_identical: false`, and states that the originals are preserved privately outside the repository.
- The control worktree copies of the three originals were not touched.

| File (repository-relative) | Original SHA-256 | Sanitized SHA-256 | Sanitized bytes |
| --- | --- | --- | --- |
| `.github/tasks/task-smoke-001-happy-path/state.SMOKE-001-HAPPY-PATH.json` | `e515b32be20210368a7aa0aaff434b1c061b2ea290d9f3c72ab717b0ab6d96bc` | `26a2c49e6ec16ae55287c0c15a1c508a82799679d6eeea24293c2f1ab3fc3edd` | 4262 |
| `.github/tasks/task-smoke-001-happy-path/task-SMOKE-001-HAPPY-PATH-handoff.md` | `f4e94da096aa8befb25e1fe6cd2041fb1e99a3b0dc7488709dbf5ca96e60a53a` | `7b319e91d63af4ceae72b1d15de104305b2935eeca24eb9df5be17ce027e3c8a` | 3584 |
| `.github/tasks/task-smoke-001-happy-path/task-SMOKE-001-HAPPY-PATH-spec.md` | `72f608466e52c48ad4499b333af5809a6a61e9b97229a946134c120fac9cd0f7` | `f841c77d03b01a399230cc67498b97d199ad97cb86e07bef3423c47783ab9cba` | 3156 |

Manifest verification (sanitized hashes and sizes against the files on disk, `byte_identical` false, substitution count 1): PASS. Manifest SHA-256: `5079b70da26a4017be556b9cc4adb44d2edbb84f8ba6213594e4b6ce9f0961fb`.

## Validation outcomes

| Command (Task worktree) | Outcome |
| --- | --- |
| `py -3.12 -B -m unittest discover -s tools/scripts -p test_harness_runtime.py` | 166 run, OK, skipped=2 (before: 1 failure) |
| `py -3.12 -B -m unittest discover -s tools/scripts -p test_harness_hardening.py` | 28 run, OK, skipped=1 (27 pass, 1 skip) |
| `py -3.12 -B -m unittest discover -s experiments/smoke-003 -p test_normalizer.py` | 48 run, OK |
| `py -3.12 -B tools/scripts/validate_agents.py --cli` | exit 0, all roles OK |
| `py -3.12 -B tools/scripts/validate_agents.py --cli --ready` | BLOCKED (`SANDBOX_UNVERIFIED`), exit 2, as expected |
| `git diff --check` | exit 0, clean |
| `git diff --cached --check` | exit 0, clean (nothing staged) |
| `harness_guard.py scan --root . --path <file>` for the 5 modified tracked files, the 3 sanitized files and the manifest | status PASS, `findings: {}` for each |
| `harness_state.text_refusal` on the sanitized state JSON | no refusal (structural privacy check PASS) |

The scan of this report is run after it is written, and its result is reported in the Developer's final message.

## Changed and created files

Modified tracked files (all in the allowlist):

- `tools/scripts/test_harness_runtime.py` (`sha256` `94041cc9f2601e0924c533c0e012c19711bd4ea06733d99f2e68320f08ba8e65`)
- `docs/harness/closure.md` (`9d08dcf825bd51a6ddf98ead7422b04abbe06f9c045871cc5a2a6ac5522db5af`)
- `docs/harness/hardening.md` (`6ae9ba5d2c47caa4d070584c1348d6b0020d65dc7e2c1ca680236cbcd73bd6e9`)
- `docs/harness/historical-migration-2026-12-15.md` (`ecd0b18a9305c923711d9040ee2433af085cf6732f295dec8c95a0f8dd9aa9e0`)
- `.github/tasks/Roadmap.md` (`e5cd0ab0ecbcad01d210f03a6d0f766ebb99335c658639a0f58cf84537eec2bb`)

Sanitized or created files:

- The three sanitized SMOKE-001 files and `sanitization-manifest.json`, with hashes in the table above.
- This report and the dev report path listed in the handoff.

`git diff --stat`: 5 files changed, 45 insertions, 6 deletions. No product path, `harness_guard.py`, `harness_state.py`, `harness_privacy.py`, `validate_agents.py`, `cli_map.py`, `test_harness_hardening.py`, `.orca/`, `AGENTS.md`, `CLAUDE.md` or skill was modified. `state.json` is not present in the Task worktree and was not created. The snapshot directory was not touched.

Deleted files confirmed absent from the working tree: `.github/tasks/task-HARNESS-HARDENING-dev-report.json`, `.github/tasks/evidence/task-HARNESS-HARDENING-cli.json` and `.github/tasks/task-harness-hardening/`. None was restored.

## Limitations

- The hermetic legacy fixture is a `.md` flat artifact, because the guard's legacy pattern matches only `.md`. The deleted HARDENING report was `.json`; the `.json` legacy form is therefore not exercised by this test.
- Repository-level tests that depend on the two removed files are now absent by design. The Runtime count did not change.
- Sanitized files are not byte-identical to the originals, by design. Original SHA-256 values are recorded, and the originals are kept only in the private control copies.
- Questions: none. No questions file was created.
- No commit, push, merge, stash or reset was performed.
