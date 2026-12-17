# Historical task artifact migration

Step N of the SMOKE-003 closure implements decision `USER-2026-12-15-SMOKE003-FINAL`.
Paths are relative to the repository root. SHA-256 values refer to original file bytes.

| Source | Destination or action | SHA-256 | Tracked before | Committed |
| --- | --- | --- | --- | --- |
| `.github/tasks/task-HARNESS-RUNTIME-001-investigation.md` | Moved to `.github/tasks/task-harness-runtime-001/task-HARNESS-RUNTIME-001-investigation.md` | `fe32970662d82518c35b536eb14c2d9baa6296634f91617224871575973b6423` | No | Yes |
| `.github/tasks/evidence/task-HARNESS-RUNTIME-001-cli.json` | Moved to `.github/tasks/task-harness-runtime-001/evidence/task-HARNESS-RUNTIME-001-cli.json` | `c38d50372dabb8df922ae6c5f9244a60632724affdcee39c10ce9f518813ca26` | No | Yes |
| `.github/tasks/task-SMOKE-001-HAPPY-PATH-handoff.md` | Moved to `.github/tasks/task-smoke-001-happy-path/task-SMOKE-001-HAPPY-PATH-handoff.md` | `f4e94da096aa8befb25e1fe6cd2041fb1e99a3b0dc7488709dbf5ca96e60a53a` | No | No |
| `.github/tasks/task-SMOKE-001-HAPPY-PATH-plan.md` | Moved to `.github/tasks/task-smoke-001-happy-path/task-SMOKE-001-HAPPY-PATH-plan.md` | `9179f67a7b6fa22a42d705d92ff4d186e1668bf288849e7c2b28474c181d083d` | No | Yes |
| `.github/tasks/task-SMOKE-001-HAPPY-PATH-spec.md` | Moved to `.github/tasks/task-smoke-001-happy-path/task-SMOKE-001-HAPPY-PATH-spec.md` | `72f608466e52c48ad4499b333af5809a6a61e9b97229a946134c120fac9cd0f7` | No | No |
| `.github/tasks/state.SMOKE-001-HAPPY-PATH.json` | Moved to `.github/tasks/task-smoke-001-happy-path/state.SMOKE-001-HAPPY-PATH.json` | `e515b32be20210368a7aa0aaff434b1c061b2ea290d9f3c72ab717b0ab6d96bc` | No | No |
| `.github/tasks/task-HARNESS-RUNTIME-002-handoff.md` | Removed root duplicate of `.github/tasks/task-harness-runtime-002/task-HARNESS-RUNTIME-002-handoff.md` | `69345b983bd4515e152474a18df70a96b80352d239bf97bde3819e6b2e1bc6e0` | No | No |
| `.github/tasks/task-HARNESS-RUNTIME-002-plan.md` | Removed root duplicate of `.github/tasks/task-harness-runtime-002/task-HARNESS-RUNTIME-002-plan.md` | `61b84708131a17247cfd30f9081687268f7440befeae2f4a828830ac86e39f95` | No | No |
| `.github/tasks/task-HARNESS-RUNTIME-002-review.md` | Removed root duplicate of `.github/tasks/task-harness-runtime-002/task-HARNESS-RUNTIME-002-review.md` | `84823550db254273a10d900dfdfa6d32a65d7c53f5072afa4ec2326edb229f17` | No | No |
| `.github/tasks/task-HARNESS-RUNTIME-002-spec.md` | Removed root duplicate of `.github/tasks/task-harness-runtime-002/task-HARNESS-RUNTIME-002-spec.md` | `85b9c80eb8b50936689bccc23ff57d5de0ee2ae1f058c3d0072150c30a5ab049` | No | No |
| `.github/tasks/task-harness-hotfix-001/state.HARNESS-HOTFIX-001-DONE.json` | Added at existing archive path | `ff7ddfd599cda6966aee8c21848c44bc0d200c35eca15f9bf7787a04be8867bf` | No | Yes |
| `.github/tasks/task-harness-runtime-002/state.HARNESS-RUNTIME-002-DONE.json` | Added at existing archive path | `8c97a1d99c6236912dee9ac0bd660566d7bde607b2b37081e650e3a56414b41e` | No | Yes |

## Removed RUNTIME-002 duplicates

- `.github/tasks/task-HARNESS-RUNTIME-002-handoff.md` matched the tracked `.github/tasks/task-harness-runtime-002/task-HARNESS-RUNTIME-002-handoff.md` at SHA-256 `69345b983bd4515e152474a18df70a96b80352d239bf97bde3819e6b2e1bc6e0`.
- `.github/tasks/task-HARNESS-RUNTIME-002-plan.md` matched the tracked `.github/tasks/task-harness-runtime-002/task-HARNESS-RUNTIME-002-plan.md` at SHA-256 `61b84708131a17247cfd30f9081687268f7440befeae2f4a828830ac86e39f95`.
- `.github/tasks/task-HARNESS-RUNTIME-002-review.md` matched the tracked `.github/tasks/task-harness-runtime-002/task-HARNESS-RUNTIME-002-review.md` at SHA-256 `84823550db254273a10d900dfdfa6d32a65d7c53f5072afa4ec2326edb229f17`.
- `.github/tasks/task-HARNESS-RUNTIME-002-spec.md` matched the tracked `.github/tasks/task-harness-runtime-002/task-HARNESS-RUNTIME-002-spec.md` at SHA-256 `85b9c80eb8b50936689bccc23ff57d5de0ee2ae1f058c3d0072150c30a5ab049`.

## Files kept local

- `.github/tasks/task-smoke-001-happy-path/task-SMOKE-001-HAPPY-PATH-handoff.md` was excluded from Git due to `personal-path`.
- `.github/tasks/task-smoke-001-happy-path/task-SMOKE-001-HAPPY-PATH-spec.md` was excluded from Git due to `personal-path`.
- `.github/tasks/task-smoke-001-happy-path/state.SMOKE-001-HAPPY-PATH.json` was excluded from Git due to `personal-path`.

## Deferred HARNESS-HARDENING files

- `.github/tasks/task-HARNESS-HARDENING-dev-report.json`
- `.github/tasks/evidence/task-HARNESS-HARDENING-cli.json`

`test_historical_flat_files_stay_in_place` in `tools/scripts/test_harness_runtime.py` requires
the flat report and the absence of `.github/tasks/task-harness-hardening`. A separate Developer
task can retarget those two assertions to the new location.

## Files outside the migration

- `.github/tasks/Roadmap.md`, `.github/tasks/Orca-preflight.md`,
  `.github/tasks/state.template.json`, and `.github/tasks/state.json`.
- `.github/tasks/task-harness-hotfix-001.zip`, `.github/tasks/task-harness-runtime-002.zip`,
  and `.github/tasks/task-smoke-003.zip`.
- Every Wave folder.

## Later decision (2026-12-16)

The historical statements above are preserved unedited. Since this decision, the user has deleted the two
HARNESS-HARDENING files listed under "Deferred HARNESS-HARDENING files" in commit `ed18108`. They are not restored.
`test_historical_flat_files_stay_in_place` no longer requires either file. The test was replaced under
HARNESS-INTEGRATION-001 by a hermetic fixture test: it reads a fixture legacy artifact with unchanged bytes and
SHA-256, refuses writes to legacy flat destinations (`LEGACY_READ_ONLY`), resolves new artifacts of the same Task to
the Task-directory layout, and creates no `task-<id>` directory for a legacy-only Task.

## Later decision (2026-12-16): SMOKE-001 sanitized artifacts

The three SMOKE-001 artifacts listed above (state, handoff and spec) are published in sanitized form at their
repository paths under `.github/tasks/task-smoke-001-happy-path/`. Each held one absolute personal path, which was
replaced by the relative directory name `orca-smoke-001-happy-path`. No other byte was changed. The sanitized files
are not byte-identical to the originals. Their original and sanitized SHA-256 values, the substitution category and
count, and the byte-identity statement are recorded in `.github/tasks/task-smoke-001-happy-path/sanitization-manifest.json`.
The originals are preserved privately outside the repository. Substitution values are not recorded in any artifact.
