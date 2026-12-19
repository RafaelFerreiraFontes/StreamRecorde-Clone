# HARNESS-INTEGRATION-001 QA Report

- Task: `HARNESS-INTEGRATION-001`
- Role: `qa` (Antigravity, `gemini-4-neon-low`, low effort, `--sandbox`)
- Dispatch: `int1-qa1`
- Control branch: `test/orca-smoke-003-operational-acceptance`
- Task branch: `fix/harness-integration-001-legacy-artifacts` (base SHA `ed18108abc71bd8ff1a949697c08acf5c8165406`)
- Evidence log: `.github/tasks/task-harness-integration-001/evidence/task-HARNESS-INTEGRATION-001-qa-checks.log`

## Checks Summary

| # | Check | Expected | Actual | Result |
| --- | --- | --- | --- | --- |
| 1 | Runtime suite (`test_harness_runtime.py`) | 166 run, 0 failures, 2 skipped, exit 0 | 166 run, 0 failures, 2 skipped (18.198s), exit 0 | PASS |
| 2 | Replacement test alone (`-k test_legacy_flat_fixture -v`) | 1 test, OK, exit 0 | 1 test (`test_legacy_flat_fixture_is_read_unchanged_and_task_layout_is_writable`), OK (0.199s), exit 0 | PASS |
| 3 | Hardening suite (`test_harness_hardening.py`) | 28 run, OK, 1 skipped, exit 0 | 28 run, OK, 1 skipped (0.600s), exit 0 | PASS |
| 4 | SMOKE-003 suite (`test_normalizer.py`) | 48 run, OK, exit 0 | 48 run, OK (0.002s), exit 0 | PASS |
| 5 | Agent validators (`--cli` and `--cli --ready`) | `--cli` exit 0; `--cli --ready` BLOCKED exit 2 | `--cli` `[OK]`, exit 0; `--cli --ready` `[BLOCKED]`, exit 2 | PASS |
| 6 | Sanitized artifacts (verifier hash, read, run, and 5 `harness_guard.py scan` calls) | Verifier SHA-256 `9aef61d28f9ad1172314e27f8a5495657107044dd5df94e95d30b0fdd0b7434a`; `VERIFICATION PASS` (exit 0); all 5 scans `PASS` with 0 findings (exit 0) | Hash matched; verifier printed all checks `true` / `PASS` and `VERIFICATION PASS` (exit 0); all 5 individual scans returned `{"status": "PASS", "findings": {}}` (exit 0) | PASS |
| 7 | Scope, regressions, whitespace, and deleted HARDENING files | Only the 5 allowed tracked files modified; untracked only under `.github/tasks/`; `git diff --check` and `--cached --check` clean; 3 HARDENING paths absent (`Test-Path` false) and untracked (`git ls-files` empty) | Exact 5 tracked files modified; untracked only under `.github/tasks/task-harness-integration-001/` and `.github/tasks/task-smoke-001-happy-path/`; both diff checks exit 0; all 3 HARDENING paths `Test-Path=False` and `git ls-files` empty (exit 0) | PASS |
| 8 | Hermeticity of replacement test (`rg -n "ROOT\|HARDENING"`) | Method `test_legacy_flat_fixture_is_read_unchanged_and_task_layout_is_writable` uses only temporary fixture root (`self.root`), no `ROOT` or real historical file | Method spans lines 882-902 of `tools/scripts/test_harness_runtime.py`; `rg` matches only lines 29, 36, 43, 52, 200, 236, 803, 978 (none inside lines 882-902) | PASS |
| 9 | Reservation ratings (Reviewer round 1 & round 2 limitation) | Rate all round 1 reservations and round 2 regex limitation | All round 1 reservations rated `not reproduced`; round 2 verifier regex limitation rated `confirmed` (covered by `harness_guard.py scan` and `harness_state.text_refusal`) | PASS |

## Commands Run (Counts and Exit Codes)

1. `py -3.12 -B -m unittest discover -s tools/scripts -p test_harness_runtime.py` — 166 run, 0 failures, 2 skipped, exit 0.
2. `py -3.12 -B -m unittest discover -s tools/scripts -p test_harness_runtime.py -k test_legacy_flat_fixture -v` — 1 run, OK, exit 0.
3. `py -3.12 -B -m unittest discover -s tools/scripts -p test_harness_hardening.py` — 28 run, 0 failures, 1 skipped, exit 0.
4. `py -3.12 -B -m unittest discover -s experiments/smoke-003 -p test_normalizer.py` — 48 run, 0 failures, exit 0.
5. `py -3.12 -B tools/scripts/validate_agents.py --cli` — `[OK]`, exit 0.
6. `py -3.12 -B tools/scripts/validate_agents.py --cli --ready` — `[BLOCKED]`, exit 2.
7. `Get-FileHash -Algorithm SHA256` on `<temp>/HARNESS-INTEGRATION-001-verify-sanitization.py` — `9aef61d28f9ad1172314e27f8a5495657107044dd5df94e95d30b0fdd0b7434a`, exit 0.
8. `py -3.12 -I -B <temp>/HARNESS-INTEGRATION-001-verify-sanitization.py` — 3 files verified, `VERIFICATION PASS`, exit 0.
9. `py -3.12 -B tools/scripts/harness_guard.py scan --root . --path <file>` (5 separate calls: `state.SMOKE-001-HAPPY-PATH.json`, `task-SMOKE-001-HAPPY-PATH-handoff.md`, `task-SMOKE-001-HAPPY-PATH-spec.md`, `sanitization-manifest.json`, `task-HARNESS-INTEGRATION-001-dev-report.md`) — 5/5 `PASS` (`findings: {}`), exit 0 each.
10. `git status --short --untracked-files=all` — 5 modified tracked files, 21 untracked files (all under `.github/tasks/`), exit 0.
11. `git diff --name-only HEAD` — 5 modified tracked files (exact allowlist match), exit 0.
12. `git diff --check` and `git diff --cached --check` — clean, exit 0 each.
13. `Test-Path` and `git ls-files` for `.github/tasks/task-HARNESS-HARDENING-dev-report.json`, `.github/tasks/evidence/task-HARNESS-HARDENING-cli.json`, `.github/tasks/task-harness-hardening` — 3/3 `False`, 0 tracked entries, exit 0.
14. `rg -n "ROOT|HARDENING" tools/scripts/test_harness_runtime.py` — 8 matches (lines 29, 36, 43, 52, 200, 236, 803, 978; 0 matches in replacement method lines 882-902), exit 0.

## Reservation Ratings

### Reviewer Round 1 Reservations
- **Criterion 3 (`validate_agents.py --cli` and `--cli --ready`)**: `not reproduced` — both commands were executed directly in QA; `--cli` exited 0 and `--cli --ready` exited 2 (`BLOCKED`).
- **Criterion 5 (sanitized artifacts scan, structural check, manifest hashes, original hashes)**: `not reproduced` — verifier confirmed all hashes, sizes, and JSON structural privacy, and all five `harness_guard.py scan` calls passed with 0 findings.
- **Requirement B1 (single path substitution, size and hash checks, byte-level substitution proof)**: `not reproduced` — verifier proved `exactly_one_absolute_path_in_original: true`, `sanitized_equals_original_with_single_substitution: true`, `sanitized_size_matches_manifest: true`, `original_sha256_matches_manifest: true`, `sanitized_sha256_matches_manifest: true`, `byte_identical_flag_false: true`, and `differs_from_original: true` for all three files.
- **Requirement B3 (`harness_guard.py scan` and `harness_state.text_refusal`)**: `not reproduced` — all five individual `harness_guard.py scan` calls returned `PASS` with empty findings, and `harness_state.text_refusal` returned `PASS` for `state.SMOKE-001-HAPPY-PATH.json`.
- **Major finding (incomplete independent verification in round 1)**: `not reproduced` — the round 1 finding reflected a scope gap in the round 1 handoff rather than a defect in the change set; all previously unauthorized checks were executed in QA and passed.

### Reviewer Round 2 Limitation
- **Verifier residual-token expression narrower than its label (`no_residual_path_or_user_token`)**: `confirmed` — inspection of `HARNESS-INTEGRATION-001-verify-sanitization.py` shows `LEFTOVER = re.compile(rb"[A-Za-z]:(?:\\\\|\\|/)|Users")`, which matches only Windows drive-letter path prefixes (`X:\`, `X:\\`, `X:/`) and the exact case-sensitive ASCII token `Users`. It does not match POSIX paths, UNC paths, lowercase `users`, or broader PII/secret patterns. The five `harness_guard.py scan` runs (all `PASS`, 0 findings) and `harness_state.text_refusal` (`PASS` on the JSON artifact) provide the additional privacy coverage.

## Findings

None. (No blocking, major, minor, or nit defects were found.)

## Regressions

None observed. No path under `apps/`, `worker/`, `scripts/`, Docker files, `.orca/`, `AGENTS.md`, `CLAUDE.md`, or the guard scripts was modified.

## Limitations and Isolation Notice

- Isolation is `UNCERTIFIED` and `agy` has no write gate (probe O4); write enforcement is detective.
- Initial sandboxed attempts for `py.exe` and `git` (worktree `.git` pointer) failed due to Windows sandbox access boundaries and were re-executed with Coordinator approval.
- One batched `harness_guard.py scan` invocation with repeated `--path` flags was declined by the Coordinator because `harness_guard.py scan` accepts one `--path` per call; all five files were subsequently scanned individually.

QA: PASS
