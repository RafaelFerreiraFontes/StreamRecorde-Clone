# SMOKE-003 — QA Report

- **Task:** SMOKE-003
- **Role:** QA (`sm3-qa1`, stage `qa`)
- **Overall verdict:** **PASS** (no QA defects found; no fixing return triggered)
- **Task worktree branch:** `test/orca-smoke-003-operational-acceptance`
- **Base commit verified:** `3fcad9470c8e71b668a425b3c067b1437124e82e`
- **Immutable context revision:** `116c328a2cfd59e8950d8b4a26f07af6d0f5b8ec33b06259751ad15022a72818`
- **Evidence log:** `.github/tasks/task-smoke-003/evidence/task-SMOKE-003-qa-checks.log`
- **Isolation notice:** Isolation is **UNCERTIFIED** and QA has no native write gate (detective write-check is performed by the Coordinator). This functional PASS is not a sandbox or isolation certification.

## 1. Requirements and Acceptance Criteria

| Item | Status | Evidence |
| --- | --- | --- |
| R1 | **PASS** | `normalize_records` accepts iterable collections of mappings with `id` and `platform`; verified by 48 unit tests and independent probe (`R1_R2_R3_R10_basic`). |
| R2 | **PASS** | Platform names are lowercased (`platform.strip().lower()`); verified by unit tests and independent probe (`TwItCh`, `YOUTUBE`, `kIcK`). |
| R3 | **PASS** | Allowlist is `frozenset({"twitch", "youtube", "kick"})`; unsupported platforms (`Mixer`, `you tube`, `rumble`, `Vimeo`) rejected with documented error. |
| R4 | **PASS** | Deduplication uses `(id, normalized platform)`; same `id` across different platforms is preserved, duplicates with varying case/whitespace are collapsed (`R4_R5_R11_R12_dedup_order_extras`). |
| R5 | **PASS** | First-occurrence order is preserved across deduplicated outputs (`R4_R5_R11_R12_dedup_order_extras`). |
| R6 | **PASS** | All 16 documented invalid-input cases in the independent probe raised `NormalizationError` (subclass of `ValueError`) with exact `index` and message format (`input: <reason>` / `record[<i>]: <reason>`), without echoing `id`. |
| R7 | **PASS** | Deep-copy snapshots before and after calls matched on copyable valid and invalid fixtures; mutating returned nested extra values did not alias or mutate inputs (`R7_immutability_basic`, `R7_immutability_dedup_and_no_alias`). |
| R8 | **PASS** | AST import inspection of `experiments/smoke-003/normalizer.py` confirmed standard library only: `['__future__', 'collections', 'copy', 'typing']` (`R8_stdlib_only`). |
| R9 | **PASS** | `experiments/smoke-003/test_normalizer.py` (`unittest`, 48 OK) and `experiments/smoke-003/README.md` are present and consistent with behavior. |
| R10 | **PASS** | Leading/trailing spaces, tabs, and newlines are stripped from `platform` before validation; whitespace-only platform is rejected as empty; `id` whitespace is preserved. |
| R11 | **PASS** | Extra fields are preserved in output after `id` and `platform` in input order (`R11_key_order`), with deep-copied values. |
| R12 | **PASS** | First complete record with all its fields is retained; later duplicates and their extra fields are discarded. F1 probe (`F1_uncopyable_later_duplicate`) confirmed a later duplicate with a `threading.Lock` extra value is discarded without error and returns the first record. |
| R13 | **PASS** | Dedicated unit tests (`PlatformWhitespaceTests`, `ExtraFieldsTests`, `DeduplicationFirstRecordTests`) and `README.md` sections cover R10–R12 and the F1/deepcopy behavior. |
| AC5 | **PASS** | Independent QA execution passed all 48 module unit tests and all 24/24 independent probe checks covering R1–R12, plus R13 inspection. |

## 2. Executed Checks and Results

All commands were executed from the Task worktree root with `PYTHONUTF8=1`, `PYTHONDONTWRITEBYTECODE=1`, and `py -3.12 -B` (note: `git` and `py` required bypassing the terminal sandbox because worktree `.git` resolution and `WindowsApps\py.exe` are blocked inside the sandbox).

| Check | Command | Result | Details |
| --- | --- | --- | --- |
| Git status / branch / HEAD / diff | `git status --short --untracked-files=all; git branch --show-current; git rev-parse HEAD; git diff --check` | **PASS** | Branch `test/orca-smoke-003-operational-acceptance`, HEAD `3fcad9470c8e71b668a425b3c067b1437124e82e`, tracked diff clean (`git diff --check` exit 0, no output); untracked files match authorized experiment files, reports, and context snapshots. |
| Module unit tests | `py -3.12 -B -m unittest discover -s experiments/smoke-003 -p test_normalizer.py -v` | **PASS** | Exit 0; `Ran 48 tests in 0.002s`, `OK` (0 skipped). |
| Harness runtime suite | `py -3.12 -B -m unittest discover -s tools/scripts -p test_harness_runtime.py` | **PASS** | Exit 0; `Ran 166 tests in 15.101s`, `OK (skipped=2)`. |
| Harness hardening suite | `py -3.12 -B -m unittest discover -s tools/scripts -p test_harness_hardening.py` | **PASS** | Exit 0; `Ran 28 tests in 0.917s`, `OK (skipped=1)`. |
| Agent CLI validation | `py -3.12 -B tools/scripts/validate_agents.py --cli` | **PASS** | Exit 0; all 6 role TOMLs and CLIs (`claude 2.1.348`, `codex 0.177.4`, `agy 1.5.31`) OK. |
| Agent readiness gate | `py -3.12 -B tools/scripts/validate_agents.py --cli --ready` | **BLOCKED (expected)** | Fail-closed as expected (`[BLOCKED] --ready: fail-closed until a verified runtime adapter exists (exit 2)`); unchanged. |
| Harness guard scan (changed files) | `py -3.12 -B tools/scripts/harness_guard.py scan --root . --path experiments/smoke-003/normalizer.py --path experiments/smoke-003/test_normalizer.py --path experiments/smoke-003/README.md --path .github/tasks/task-smoke-003/task-SMOKE-003-dev-report.md --path .github/tasks/task-smoke-003/task-SMOKE-003-review.md` | **PASS** | Exit 0; `{"status": "PASS", "findings": {}}`. |
| Independent QA probe | `py -3.12 -B <TEMP>/sm3_qa1_probe.py` | **PASS** | Exit 0; `PROBE_OK: 24/24 checks passed`; script removed after execution (`PROBE_CLEANUP_OK`). |
| Harness guard scan (QA report) | `py -3.12 -B tools/scripts/harness_guard.py scan --root . --path .github/tasks/task-smoke-003/task-SMOKE-003-qa.md` | **Run after write** | Executed immediately after writing this report; outcome reported in QA final response. |

## 3. Reviewer Reservations Assessment

| Reservation | Rating | Evidence |
| --- | --- | --- |
| **AC5 independent QA run** (Reviewer noted its run was not the independent QA run) | **confirmed** | Confirmed that Reviewer's run was not QA; this QA dispatch (`sm3-qa1`) has now independently executed the 48 unit tests and a 24-check throw-away probe in `<TEMP>`, satisfying AC5. |
| **AC9 detective evidence is Coordinator-run** (Reviewer noted it did not verify cross-worker or control-worktree detective checks) | **confirmed** | QA verified the Task worktree `git status` and empty tracked diff, and confirmed no product code was modified in this worktree. Control-worktree checks and post-QA detective checks remain Coordinator-run and outside QA's write/inspection boundary. |
| **Deepcopy limitation on retained records** (Uncopyable extra value on a retained record raises `copy.deepcopy` error rather than `NormalizationError`) | **confirmed** | Reproduced in the independent probe (`Limitation_retained_uncopyable`): a retained record containing a `threading.Lock` raises `TypeError` (not `NormalizationError`), matching `README.md` and `task-SMOKE-003-dev-report.md`. Conversely, a later duplicate with a `threading.Lock` is discarded without error and returns the first record (`F1_uncopyable_later_duplicate`). |

## 4. Not Run / Scope Notes

- Ruff / ESLint / Prettier / StreamRecorder product suites: **NOT RUN** (out of scope for the synthetic `experiments/smoke-003/` module and not part of the QA handoff checks).
- No code files, `state.json`, or governance files were modified by QA. No questions arose, so no questions file was created.
