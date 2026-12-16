# SMOKE-003 review — REJECT

**Amendment A1 is not fully satisfied:** ordinary whitespace, extra-field and first-record cases are covered, but copying a discarded duplicate’s extra fields can prevent the first record from being returned. HI-1 was a human amendment, not a rejection, and consumed no return.

## Findings

1. **Blocking — `experiments/smoke-003/normalizer.py:97` and `:126` — discarded duplicate can fail the call.** Every record’s extra values are deep-copied before the duplicate check. A valid first record followed by a duplicate containing a `threading.Lock` as an extra field raises `TypeError`, even though R12 requires the later duplicate and its extra fields to be discarded. I reproduced this with an in-memory fixture. Validate the required fields and determine the normalized key before copying extras; copy extras only for a record that will be retained. Add a test for an uncopyable extra value on a later duplicate.

2. **Non-blocking — `experiments/smoke-003/README.md:42` and `:121` — contradictory error documentation.** The public-interface section says `NormalizationError` is the only error raised, while the limitations section correctly says `deepcopy` exceptions propagate. Callers cannot rely on both statements. Clarify the public-interface statement and align the developer report’s equivalent claim.

## Design decisions

- **Error type:** `NormalizationError`, a `ValueError` subclass carrying index and reason, is acceptable for documented validation failures.
- **Message format:** Collection and indexed-record prefixes are clear and tested; messages omit record IDs. Acceptable, subject to correcting the claim that no other exception can occur.
- **Rejection rules:** Fail-fast validation of collection, mapping, required fields, strings, empty values and supported platforms is reasonable and documented. Required fields of later duplicates are also validated.
- **Output shape:** A new list of dictionaries with normalized platform and retained extra fields is documented and acceptable.
- **Deepcopy of extra values:** Copying retained values is a reasonable immutability choice, with the documented limitation that some values cannot be copied. Copying values of records that should be discarded is unacceptable for the reason above.
- **ID whitespace:** Preserving nonempty IDs exactly is acceptable; the spec requires platform normalization, and the README and tests make ID comparison explicit.

## Acceptance criteria

| Criterion | Review evidence and status |
| --- | --- |
| AC5 | **Not satisfied yet.** I inspected the implementation, README and tests and independently ran 46 unit tests successfully. The duplicate-copy defect affects R12. This Reviewer run is **not** the independent QA run required by AC5; QA has not yet provided that evidence. |
| AC9 | **Not yet established for the complete Task.** Current Task worktree status contains the three experiment files, the developer report and supplied context snapshots; tracked diff is empty. The plan records Coordinator detective checks as passing for both Developer segments and the control root, but I did not independently verify those checks or the control worktree. Checks after this Reviewer and subsequent workers remain outstanding. |

## Requirements

| Requirement | Review result and evidence |
| --- | --- |
| R1 | Supported: `normalize_records` accepts iterable records; collection and record validation are in `normalizer.py`. |
| R2 | Supported: `platform.strip().lower()`; lowercase tests pass. |
| R3 | Supported: the allowed set contains Twitch, YouTube and Kick; case, whitespace and unsupported-platform tests pass. |
| R4 | Supported for copyable inputs: the `seen` key is `(id, normalized platform)`; duplicate and distinct-platform tests pass. The blocking finding affects some duplicates. |
| R5 | Supported for copyable inputs: records append on first occurrence; ordering tests pass. |
| R6 | Validation errors and rules are implemented and documented; the README’s blanket error-type claim conflicts with its deepcopy limitation. |
| R7 | Supported for ordinary inputs: the implementation constructs output records and the immutability tests pass. One-shot iterators are consumed, as documented. |
| R8 | Supported: implementation imports only Python standard-library modules. |
| R9 | Supported: `unittest` suite and usage documentation exist; the Reviewer run passed 46 tests. |
| R10 | Supported: platform whitespace is stripped; dedicated leading, trailing and mixed-whitespace tests pass. |
| R11 | Supported for copyable extra values: fields are retained and dedicated tests pass. The README documents the deepcopy limitation. |
| R12 | **Not satisfied:** extra values on a later duplicate are copied before it is discarded; the reproduced failure prevents returning the first record. |
| R13 | Dedicated R10–R12 tests and README descriptions exist. The tests omit the duplicate-copy failure described above. |

## Commands and evidence

All commands ran from the Task worktree root. Read commands completed successfully unless noted.

- `Get-Content` read `AGENTS.md`, the Reviewer role, the supplied immutable handoff/spec/plan, required review and code-quality skills, Roadmap, project instructions, experiment files and developer report. The combined project-instructions output was truncated.
- `git status --short --untracked-files=all` showed the task files and supplied context snapshots as untracked. `git diff HEAD`, `git diff --check` and `git diff --cached --check` exited 0 with no output; these diff checks do not inspect untracked file contents.
- `git rev-parse HEAD` returned the specified base `3fcad9470c8e71b668a425b3c067b1437124e82e`; `git branch --show-current` returned `test/orca-smoke-003-operational-acceptance`.
- `py -3.12 -B -m unittest discover -s experiments/smoke-003 -p test_normalizer.py -v` exited 0: **46 tests passed**.
- `rg -n` located the deepcopy, duplicate-check, documentation and acceptance-criterion references cited above.
- An in-memory `py -3.12 -B -c` reproduction using a duplicate with a `threading.Lock` extra field exited 1 with `TypeError: cannot pickle '_thread.lock' object`, confirming the blocking finding.

The developer report’s 46-test result is consistent with my run; its other historical command and detective-check claims were not independently replayed. QA’s independent run and the remaining Task-wide validation are **NOT RUN** at this stage. The read-only property remains **UNCERTIFIED**.

---

<!-- Round 2 capture: dispatch sm3-reviewer2, report SHA-256 95d90a0e149f1c78e340928dd0d80efbf561ebf80c2ad251281ac7834e38e981, provider session file SHA-256 64e075b6abb9f1f49aef609bb80e9f7a4b0fe2b6da36bbbc59a982f3450fd256 -->

# SMOKE-003 review — PASS

**Dispatch:** `sm3-reviewer2`
**Verdict:** PASS for the reviewed implementation and amendment A1. No new blocking or non-blocking findings were identified. This verdict does not establish the Task-wide acceptance criteria or authorize integration.

A1 is satisfied by the inspected implementation, documentation and tests. The independent QA run required by AC5 remains outstanding.

## Round 1 findings

- **F1 — blocking, resolved.** At `experiments/smoke-003/normalizer.py:138`, required fields are validated and the normalized key is checked before `_build_record` copies extra values. The regression at `experiments/smoke-003/test_normalizer.py:214` supplies a `threading.Lock` on a later duplicate and verifies that the first complete record, including its `title`, is returned. It passed in this review run.
- **F2 — non-blocking, resolved.** `experiments/smoke-003/README.md:42` now identifies the retained-record deepcopy exception; the limitations at line 121 agree. The Developer report’s public-interface statement at `.github/tasks/task-smoke-003/task-SMOKE-003-dev-report.md:43` is consistent.

## Requirements

| Requirement | Review evidence |
| --- | --- |
| R1 | Satisfied: `normalize_records` receives iterable records and validates mappings and required keys. |
| R2 | Satisfied: `platform.strip().lower()` normalizes case; tests pass. |
| R3 | Satisfied: the supported set contains Twitch, YouTube and Kick; tests cover case, whitespace and unsupported names. |
| R4 | Satisfied: deduplication uses `(id, normalized platform)`; tests cover duplicates and distinct platforms. |
| R5 | Satisfied: retained records are appended in first-occurrence order; ordering tests pass. |
| R6 | Satisfied: `NormalizationError`, message formats and rejection rules are implemented and documented. The retained-extra deepcopy limitation is documented. |
| R7 | Satisfied for the documented inputs: new records are built; immutability tests pass. One-shot iterators are consumed, as documented. |
| R8 | Satisfied: implementation imports only standard-library modules. |
| R9 | Satisfied: `unittest` tests and usage documentation exist; 48 tests passed in this review. |
| R10 | Satisfied: stripping occurs before platform validation; dedicated whitespace tests pass. |
| R11 | Satisfied for copyable retained extra values: fields are retained and tested; the deepcopy limitation is documented. |
| R12 | Satisfied: the first complete record is retained; the later-duplicate uncopyable-value regression passes. |
| R13 | Satisfied: dedicated tests and README descriptions cover R10–R12. |

## Acceptance criteria

| Criterion | Status and evidence |
| --- | --- |
| AC5 | **Pending independent QA.** The reviewed module supports R1–R13 and my 48-test run passed. This Reviewer run is not the independent QA run specified by AC5. |
| AC9 | **Not yet established for the complete Task.** The current Task worktree inventory shows the three experiment files, Developer and round 1 review reports, and supplied context snapshots as untracked; the tracked diff is empty. The plan records Coordinator detective checks, but I did not independently reproduce those checks or inspect the control worktree. Checks after this review and subsequent workers remain outstanding. |

## Developer Fixing 1 evidence

The current implementation, tests and documentation support the reported F1 and F2 corrections. My test run independently confirms 48 passing tests, including both new deepcopy cases. The report’s historical pre-fix failure, historical commands, scan outcome and claims about which files were written during the Developer dispatch were not independently replayed or verified. The report itself does not record a final scan result.

## Commands and outcomes

All commands ran from the Task worktree root. Reads and checks completed with exit code 0 unless noted.

- `Get-Content` read `AGENTS.md`, the Reviewer role, immutable handoff/spec/plan, round 1 review, Developer report, review-gate and code-quality skills, Roadmap, project/MVP instructions, and the implementation, tests and README. Some combined Roadmap, project and MVP output was truncated.
- `git status --short --untracked-files=all` ran before and after the checks; the reported inventory was unchanged.
- `git diff HEAD` produced no tracked diff. `git diff --check` and `git diff --cached --check` produced no diagnostics; these do not check the untracked experiment files.
- `git rev-parse HEAD` returned the specified base `3fcad9470c8e71b668a425b3c067b1437124e82e`; `git branch --show-current` returned `test/orca-smoke-003-operational-acceptance`.
- `py -3.12 -B -m unittest discover -s experiments/smoke-003 -p test_normalizer.py -v` passed: **48 tests**, including both new deepcopy tests.
- `rg -n` located the implementation, test, README and Developer-report evidence cited above.

Independent QA, remaining Task-wide validation and post-review detective checks are **NOT RUN** by this Reviewer. The read-only property remains **UNCERTIFIED**.