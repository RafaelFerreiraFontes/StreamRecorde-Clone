# HARNESS-RUNTIME-002 — QA Report

- **Task:** HARNESS-RUNTIME-002
- **Dispatch:** `rt2-qa1`
- **Role / Model:** QA (`agy` 1.5.30, `gemini-4-neon-low`, effort `low`)
- **Worktree / Branch / Base:** Task worktree `harness-runtime-002`, branch `chore/harness-runtime-002`, base `9f05289f48baa8e0b387482fae95c78ed63c8c42`
- **Toolchain:** Claude Code 2.1.346, Codex 0.177.4, agy 1.5.30, Orca 1.4.310 (unused flags `--allow-account-switch`, `--cloud`, `--env` remain unused)
- **Isolation / Write Check:** `SUPERVISED_FUNCTIONAL` / `UNCERTIFIED`. `agy` has no write gate; the Coordinator performs the detective `snapshot` and `verify-writes` check for this turn. No repository files other than this report and its evidence file were written.
- **Evidence file:** `.github/tasks/task-harness-runtime-002/evidence/task-HARNESS-RUNTIME-002-qa-checks.txt`

## 1. Commands and Actual Results

All commands were executed from `tools/scripts` (or against disposable system temporary fixtures) using `py -3 -B` so no bytecode was written into the repository. Initial sandboxed `py.exe` invocations failed with WindowsApps access denial; approved retries outside the sandbox completed cleanly.

| Command | Exit Code | Actual Result |
| --- | --- | --- |
| `py -3 -B -m unittest test_harness_runtime -v` (from `tools/scripts`) | `0` | **150 tests, OK (skipped=2)** in 2.903s |
| `py -3 -B -m unittest test_harness_hardening -v` (from `tools/scripts`) | `0` | **28 tests, OK (skipped=1)** in 2.675s |
| `py -3 -B validate_agents.py --cli` (from `tools/scripts`) | `0` | `[OK]` for Claude 2.1.346, Codex 0.177.4, agy 1.5.30, all 6 role TOMLs, sequence, scope, Orca invocation, Roadmap consistency, and local links |
| `py -3 -B validate_agents.py --ready` (from `tools/scripts`) | `2` | Native exit code `2`; all 6 roles `[BLOCKED] ... SANDBOX_UNVERIFIED`; fail-closed |
| Disposable-fixture behavioral checks (`harness_state.py` & `harness_guard.py`) | `0` | **17/17 PASS** in `tempfile.TemporaryDirectory()` (live Control `state.json` untouched) |

### Skipped Checks (Preserved as NOT RUN)

None of the following three skipped checks is reported as PASS:

1. `test_truncated_transcript_marker_rejected` (`test_harness_runtime.py`): **NOT RUN** — `HR2-C-7T`, accepted as NOT RUN under decision D17 (spec section 13, plan section 36).
2. `test_real_symlink_refused_when_host_permits` (`test_harness_runtime.py`): **NOT RUN** on this host (host does not permit symlink fixtures; synthetic `LINK_REFUSED` test covers the rule).
3. `test_symlink_alias_refused` (`test_harness_hardening.py`): **NOT RUN** on this host (host does not permit symlink fixtures; junction test is separate).

## 2. Behavioral Verification on Disposable Fixtures

Exercised `tools/scripts/harness_state.py` and `tools/scripts/harness_guard.py` exclusively against a fresh `tempfile.TemporaryDirectory()` (full log in `.github/tasks/task-harness-runtime-002/evidence/task-HARNESS-RUNTIME-002-qa-checks.txt`):

- **State transitions (`harness_state.py`):**
  - Return counting: `reviewer-reject` increments `returns` from `0 -> 1 -> 2` and transitions to `fixing`.
  - Third-return escalation: 3rd `reviewer-reject` increments `returns` to `3` and forces `coordinator-review`.
  - Dispatch blocking: `begin()` in `coordinator-review` is refused with `DISPATCH_NOT_ALLOWED_IN_STATE`.
  - `human-continue`: transitions `coordinator-review -> fixing` with human reference, keeping `returns=3`.
  - `reviewer-pass`: advances `review -> qa` (`stage=qa`), keeping `returns=3`.
  - `gate-replan`: transitions `gate -> planned` and consumes **0** returns (`returns` stays `3`).
- **D16 path policy (`harness_state.py`):**
  - Exact two-key reasoned object (`{"absolute_path": "/opt/tool", "reason": "..."}`) is accepted.
  - Extra-key reasoned object (`{"absolute_path": ..., "reason": ..., "extra": ...}`) is refused with `ABSOLUTE_PATH_REFUSED`.
  - Bare percent-decoded absolute path (`%2Fetc%2Fhosts`) is refused with `ABSOLUTE_PATH_REFUSED`.
  - Percent-decoded absolute path inside the exact two-key reasoned object is accepted.
- **Detective snapshot & verify-writes (`harness_guard.py`):**
  - Allowlisted QA write (`.github/tasks/task-qa-fixture-001/task-QA-FIXTURE-001-qa.md`) returns `status=PASS`, `check=detective`, `enforcement=none`, `violations=[]`.
  - Unauthorized QA write (`src/app.txt`) returns `status=FAIL` with `OUTSIDE_ALLOWLIST`.
  - Fail-closed directory enumeration (injected `os.scandir` `PermissionError` on `src`) raises `Blocked` with `SNAPSHOT_INCOMPLETE: directory could not be enumerated: src; no detective PASS`.
- **Artifact layout path validation (`harness_guard.py`):**
  - `artifact("QA-FIXTURE-001", "qa", layout="task")` returns `.github/tasks/task-qa-fixture-001/task-QA-FIXTURE-001-qa.md`.
  - `assert_task_write()` on legacy flat path `.github/tasks/task-QA-FIXTURE-001-qa.md` raises `Blocked` with `LEGACY_READ_ONLY`.

## 3. Confirmation of Reviewer Round 7 Reservations

All reservations in the Round 7 review (`.github/tasks/task-HARNESS-RUNTIME-002-review.md`) are confirmed:

- `HR2-C-7T` (truncation-marker rejection) remains **NOT RUN** under D17; it is visibly skipped and not reported as PASS.
- Both host-dependent real symlink fixture tests (`test_real_symlink_refused_when_host_permits` and `test_symlink_alias_refused`) remain **NOT RUN** on this host.
- Reviewer and QA isolation remain **UNCERTIFIED**; write verification is detective only and covers only the inspected root.
- Historical SMOKE-001 preservation evidence is Coordinator-reported (plan sections 21–22) and was not independently re-hashed in this QA turn.

## 4. Acceptance Criteria Assessment (Spec Sections 8, 12, 13)

| Acceptance Item | Verdict | Evidence |
| --- | --- | --- |
| **Spec 8.1** — Governance, six TOMLs, `.github/agents/*`, `AGENTS.md`, and validators agree on Method A and three admission tiers | **PASS** | `validate_agents.py --cli` exited `0`; all 6 TOMLs, Orca invocation contracts, and Roadmap consistency passed. |
| **Spec 8.2** — No default worker launch; per-Task human admission; `--ready` exits 2 until `CERTIFIED` | **PASS** | `validate_agents.py --ready` exited `2` (all 6 roles `SANDBOX_UNVERIFIED`); admission and fail-closed tests pass in `test_harness_runtime` and `test_harness_hardening`. |
| **Spec 8.3** — Detective write-verification exists, is tested, and is labelled detective | **PASS** | Disposable-fixture `snapshot_tree`/`verify_writes` checks passed (allowlisted PASS, unauthorized FAIL, fail-closed `SNAPSHOT_INCOMPLETE`, `check=detective`, `enforcement=none`); runtime suite passed. |
| **Spec 8.4** — Return counter and fixing flow enforced by deterministic state-transition check | **PASS** | Disposable-fixture state transitions passed (return counting, 3rd-return `coordinator-review`, dispatch block, `human-continue`, `reviewer-pass -> qa`, `gate-replan` 0 returns); runtime suite passed. |
| **Spec 8.5** — Historical SMOKE-001 artifacts byte-identical afterwards | **PASS** | No historical SMOKE-001 artifacts were modified by this Task; Coordinator hash/worktree preservation evidence recorded in plan sections 21–22 and confirmed intact by Round 7 review. |
| **Spec 8.6** — Regression tests pass; skipped/blocked checks reported as such | **PASS** | `test_harness_runtime` (150 tests, OK, skipped=2) and `test_harness_hardening` (28 tests, OK, skipped=1) passed; all 3 skips preserved as **NOT RUN** (never reported as PASS). |
| **Spec 8.7** — No commit, push, merge, deploy, or cleanup without separate authorization | **PASS** | No integration, commit, push, merge, deploy, or cleanup performed. |
| **Spec 12 (D16)** — Exact two-key reasoned `absolute_path` object and percent-decoded absolute-path refusal | **PASS** | Disposable-fixture checks confirmed exact two-key acceptance, extra-key refusal, bare `%2F` refusal, and reasoned `%2F` acceptance; runtime suite passed. |
| **Spec 13 (D17)** — `HR2-C-7T` accepted as NOT RUN; toolchain refresh recorded; unused flags remain unused | **PASS** | `HR2-C-7T` visibly skipped as **NOT RUN**; `validate_agents.py --cli` verified Claude 2.1.346, Codex 0.177.4, agy 1.5.30; `--ready` exited `2`; unused flags remain unused. |

## 5. Findings

None. No defects were found during QA. No code, test, documentation, or state files were modified.

## 6. Verdict

**PASS** — All required test suites (`test_harness_runtime`: 150 OK, skipped=2; `test_harness_hardening`: 28 OK, skipped=1), validators (`--cli`: exit 0; `--ready`: exit 2), and disposable-fixture behavioral checks (17/17 PASS) succeeded, and all Reviewer Round 7 reservations (`HR2-C-7T` NOT RUN under D17, both host-dependent symlink fixtures NOT RUN on this host, and uncertified isolation) are preserved without overstatement. This verdict does not authorize a commit, push, merge, deployment, or cleanup.
