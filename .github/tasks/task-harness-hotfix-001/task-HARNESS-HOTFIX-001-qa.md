# QA Report — HARNESS-HOTFIX-001

- **Task:** HARNESS-HOTFIX-001
- **Role / Dispatch:** QA (`hf1-qa1`), Antigravity, Gemini 4 Neon (`gemini-4-neon-low`), effort `low`
- **Worktree / Branch:** `task` (`fix/harness-hotfix-001-git-branch-validation`)
- **Base:** `chore/orca-multiagent-workflow` @ `6eb368c6355e73d19f9e2ff01550d29b1e406f99`
- **Verdict:** **PASS** (does not authorize commit, push, merge, deploy, or integration)
- **Isolation statement:** Isolation is **UNCERTIFIED**. QA has no write gate; the Coordinator runs the detective write check. QA wrote only this report and `.github/tasks/task-harness-hotfix-001/evidence/task-HARNESS-HOTFIX-001-qa-checks.log`, left application code and `state.json` untouched, and removed its disposable `<TEMP>` fixture directory after completion.

---

## 1. Required Verification Summary

All Python commands ran from the Task worktree root with `PYTHONDONTWRITEBYTECODE=1` and `py -3.12 -B`. Detailed logs are recorded in `.github/tasks/task-harness-hotfix-001/evidence/task-HARNESS-HOTFIX-001-qa-checks.log`.

| Check | Command | Exit | Result |
| --- | --- | --- | --- |
| Runtime suite | `py -3.12 -B -m unittest discover -s tools/scripts -p test_harness_runtime.py -v` | 0 | **PASS** — `Ran 166 tests in 20.899s`, `OK (skipped=2)`. Matches Developer-reported 166/2 vs baseline 150/2 (+16 tests, skips unchanged). |
| Hardening suite | `py -3.12 -B -m unittest discover -s tools/scripts -p test_harness_hardening.py -v` | 0 | **PASS** — `Ran 28 tests in 1.620s`, `OK (skipped=1)`. Matches baseline 28/1 (unchanged). |
| Agent validator (`--cli`) | `py -3.12 -B tools/scripts/validate_agents.py --cli` | 0 | **PASS** — all 6 role TOMLs and CLI help checks OK. |
| Agent validator (`--cli --ready`) | `py -3.12 -B tools/scripts/validate_agents.py --cli --ready` | 2 | **PASS** (expected `BLOCKED`) — `[BLOCKED] --ready: fail-closed until a verified runtime adapter exists (exit 2)`. |
| Diff whitespace | `git diff --check` and `git diff --cached --check` | 0 | **PASS** — clean, no output. |
| Guard scan (changed + dev report) | `py -3.12 -B tools/scripts/harness_guard.py scan --root . --path tools/scripts/harness_state.py --path tools/scripts/test_harness_runtime.py --path .github/tasks/task-harness-hotfix-001/task-HARNESS-HOTFIX-001-dev-report.md` | 0 | **PASS** — `{"status": "PASS", "findings": {}}`. |
| `harness_guard.py` vs HEAD | Byte-for-byte comparison with `git show HEAD:tools/scripts/harness_guard.py` | 0 | **PASS** — `equal: True`, length 36460, SHA-256 `af737ea5e5598046db2c21a360c0a10d5c1a3b37d2a4e3058c5afaa0139d0d2a` for both. |

### Skipped Tests (recorded as skips, not PASS)

- **Runtime suite (2 skips, unchanged from baseline):**
  1. `test_truncated_transcript_marker_rejected` — `NOT RUN: no capture tool implements a truncation-marker check`
  2. `test_real_symlink_refused_when_host_permits` — `NOT RUN: host does not permit symlink fixtures; synthetic LINK_REFUSED test covers the rule`
- **Hardening suite (1 skip, unchanged from baseline):**
  1. `test_symlink_alias_refused` — `Host does not permit symlink fixtures; junction test is separate`

---

## 2. End-to-End Disposable Git Fixture

Executed in an isolated temporary directory `<TEMP>/hf1-qa-e2e-*` outside both worktrees, never touching the control `state.json`. The BASE `harness_state.py` was extracted with `git show HEAD:tools/scripts/harness_state.py` (SHA-256 `238e9c879d721646ec26b547413708d77470d715e29ff6a602eb9aca0bc374be`, 23811 bytes).

| Case | Expected | Actual | State / Artifacts |
| --- | --- | --- | --- |
| BASE module + `chore/orca-multiagent-workflow` | Refused `INIT_INPUT_INVALID` | Exit 2, `INIT_INPUT_INVALID` | `state.json` byte-identical; no archive, lock, or temp file |
| Fixed module + `chore/orca-multiagent-workflow` + real SHA | Exit 0, archive byte-identical, real branch & SHA recorded | Exit 0 (`planned`, `SMOKE-E2E-001`) | Archive `.github/tasks/task-prev-task-001/state.PREV-TASK-001-DONE.json` SHA-256 `e709ab4037aa99f8b63c942a577de7bcd157842f7f8fbc62acafeaa9c374c82e` equals original `state.json`; recorded `base_branch` and `base_sha` match; no lock left |
| Different valid 40-hex SHA | Refused `INIT_BASE_MISMATCH` | Exit 2, `INIT_BASE_MISMATCH: local branch does not point at base_sha` | `state.json` byte-identical; no archive, lock, or temp file |
| Missing branch (`chore/does-not-exist`) | Refused `INIT_BASE_MISSING` | Exit 2, `INIT_BASE_MISSING: local branch not found or not verifiable` | `state.json` byte-identical; no archive, lock, or temp file |
| `a//b` | Refused `INIT_INPUT_INVALID` | Exit 2, `INIT_INPUT_INVALID: base branch or base commit` | `state.json` byte-identical; no archive, lock, or temp file |
| `@{-1}` | Refused `INIT_INPUT_INVALID` | Exit 2, `INIT_INPUT_INVALID: base branch or base commit` | `state.json` byte-identical; no archive, lock, or temp file |
| `--upload-pack=x` | Refused `INIT_INPUT_INVALID` | Exit 2, `INIT_INPUT_INVALID: base branch or base commit` | `state.json` byte-identical; no archive, lock, or temp file |
| Tag `chore/orca-multiagent-workflow` (no local branch) | Refused `INIT_BASE_MISSING` | Exit 2, `INIT_BASE_MISSING: local branch not found or not verifiable` | `state.json` byte-identical; no archive, lock, or temp file |

Temporary fixture directory cleanup: verified removed (`CLEANUP_REMOVED=True`).

---

## 3. Reviewer Reservations Assessment

| Reservation / Item from Combined Review | Rating | QA Assessment |
| --- | --- | --- |
| **Independent execution of AC6 (runtime & hardening suites)** | **Not reproduced** (no defect found; Developer results confirmed) | QA independently ran both full suites with `PYTHONDONTWRITEBYTECODE=1` and `py -3.12 -B`: runtime 166 OK / 2 skipped (baseline 150/2), hardening 28 OK / 1 skipped (baseline 28/1). |
| **Independent execution of AC7 (`validate_agents.py --cli` and `--cli --ready`)** | **Not reproduced** (no defect found; Developer results confirmed) | QA independently ran both commands: `--cli` exited 0; `--cli --ready` exited 2 (`BLOCKED`, fail-closed). |
| **Clarified C1 contract (`init_state` -> `valid_branch_name` -> `git check-ref-format`, while `verify_base_ref` runs in CLI)** | **Confirmed** (matches clarified spec C1) | Direct `init_state` calls validate branch names via R1 step 5 (`git check-ref-format refs/heads/<name>`) while branch-to-commit resolution stays in `verify_base_ref` called by the CLI before locking. Both unit tests and E2E fixture confirm this behavior without relaxing any other requirement. |
| **Two patched existing CLI tests (`ArchiveAtomicity.test_cli_init_refusal_writes_nothing_and_reports_category_only`, `AbsolutePathPolicy.test_cli_init_refusal_reports_category_and_location_not_value`)** | **Confirmed** (acceptable; no assertion weakened) | Both tests pass in the independent runtime suite run; their original privacy/atomicity assertions remain intact while `BaseBranchCli` and QA's E2E fixture exercise the real unpatched CLI `verify_base_ref` path. |

---

## 4. Acceptance Criteria (AC1–AC10)

| AC | Status | Evidence |
| --- | --- | --- |
| AC1 | **PASS** | Developer report documents root cause, changed lines, and design. |
| AC2 | **PASS** | R1–R5 verified via runtime suite (166 OK / 2 skipped) and E2E fixture (BASE refuses `chore/orca-multiagent-workflow`, fixed accepts and archives byte-identically). Clarified C1 contract satisfied. |
| AC3 | **PASS** | All rejection cases pass in `test_harness_runtime.py` (`BranchNameRules`, `BaseRefCorrespondence`, `BaseBranchCli`) and E2E fixture (`a//b`, `@{-1}`, `--upload-pack=x`, mismatch, missing, tag-only). |
| AC4 | **PASS** | `tools/scripts/harness_guard.py` is byte-identical to `HEAD` (SHA-256 `af737ea5e5598046db2c21a360c0a10d5c1a3b37d2a4e3058c5afaa0139d0d2a`, 36460 bytes); `SAFE_PART` regression test passes. |
| AC5 | **PASS** | Coordinator-verified detective check for Developer is PASS (only `harness_state.py`, `test_harness_runtime.py`, and dev report); QA wrote only its report and evidence log (Coordinator runs QA detective check). |
| AC6 | **PASS** | Independently executed: runtime 166 OK / 2 skipped (vs baseline 150/2); hardening 28 OK / 1 skipped (vs baseline 28/1). Skips listed explicitly as skips. |
| AC7 | **PASS** | Independently executed: `validate_agents.py --cli` exit 0; `--cli --ready` exit 2 (`BLOCKED`). |
| AC8 | **PASS** | `git diff --check` and `git diff --cached --check` exit 0; `harness_guard.py scan` on changed files, Developer report, and this QA report returns `PASS` with `{}` findings. |
| AC9 | **PASS** | All checks recorded with real commands, exit codes, and outcomes; skips explicitly distinguished from PASS. |
| AC10 | **PASS** | Developer report section 8 lists deferred observations (including unchanged `worktree_branch` validation) without fixing them. |
