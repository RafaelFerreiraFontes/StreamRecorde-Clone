# SMOKE-003 — Developer report

- Task: SMOKE-003
- Role: Developer
- Dispatch: `sm3-dev1`, continued as `sm3-dev1b` after human intervention HI-1
- Task worktree: `orca-smoke-003`, branch `test/orca-smoke-003-operational-acceptance`
- Base: `chore/orca-multiagent-workflow` at `3fcad9470c8e71b668a425b3c067b1437124e82e` (HEAD verified equal at start)
- Context revisions read: `1090c71f9fe785995518e214460b8c9f98956dab3edc111de5e8fd303e65780c` (original), `f1a8bef35247c7172fcd45b2c28f3fbc7d2cad67edbeb063d6401641072d8be1` (HI-1, amendment A1)
- Isolation: `UNCERTIFIED`. This report certifies nothing about isolation.

## 1. Human intervention HI-1

- Source: user, relayed by the Coordinator, during the first Developer run (`sm3-dev1`).
- Content: amendment A1 of the spec (section 4a of revision `f1a8bef3…`). It adds R10 (platform whitespace, tested on its own), R11 (extra fields kept in the output), R12 (first complete record kept with all its fields; later duplicates and their extra fields discarded) and R13 (dedicated tests and README documentation for R10 to R12).
- Scope: unchanged. Same three experimental files only. No rejection, no fixing round, no return consumed.
- Handling: the one tool call in progress at the moment of the interruption was not executed. I read the new immutable context (hashes below), then applied A1 to the existing module, tests and README, and reran the checks.
- Context hashes (SHA-256, computed from the files as read):
  - `f1a8bef…/handoff.md` `7e406656d25cd8b51b486538570adaffd45fd8cd86d12369dfc874eb7e6a697c`
  - `f1a8bef…/spec.md` `7fd5b639fa1776dac6ddfb74986dc7ecef4a31a708cdcc7ccc4ecb45046558ce`
  - `f1a8bef…/plan.md` `39b411d230c76510d0a83addd3218e3882e23d4c51e318971ad74fdb10c5e741`

## 2. Files changed

All paths are repository-relative. The Task worktree had no tracked changes before the work started.

| Path | Status |
| --- | --- |
| `experiments/smoke-003/normalizer.py` | new |
| `experiments/smoke-003/test_normalizer.py` | new |
| `experiments/smoke-003/README.md` | new |
| `.github/tasks/task-smoke-003/task-SMOKE-003-dev-report.md` | new (this file) |

No other file was created or modified. No `state.json` write, commit, push or merge. No fixture was created (none declared). No `__pycache__` or `.pyc` was produced: the test runs used `PYTHONDONTWRITEBYTECODE=1` and `-B`, and a search for `__pycache__` and `*.pyc` under `experiments/` returned nothing. The `.github/tasks/task-smoke-003/context/` directories show as untracked; they were supplied by the Coordinator and were not created by this Developer.

## 3. Design decisions

### Public interface

```python
def normalize_records(records: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]
```

`SUPPORTED_PLATFORMS = frozenset({"twitch", "youtube", "kick"})`. Invalid input raises `NormalizationError` (a `ValueError` subclass). The one exception is an extra value on a retained record that cannot be deep-copied: the call then raises the exception from `copy.deepcopy` (see section 6 and Fixing 1).

### Error type and message format

- `NormalizationError(ValueError)`, with attributes `index` (zero-based, or `None` for collection-level errors) and `reason`.
- Collection level: `input: <reason>`
- Record level: `record[<i>]: <reason>`

### Rejection rules

Collection level:
- `str`, `bytes`, `bytearray` and `Mapping` are rejected, even though some are iterable: `input: must be an iterable of mappings, got <TypeName>`.
- Non-iterables such as `None` or `5` are rejected with the same message.

Record level, checked in this order:
1. Record is not a `Mapping`: `must be a mapping, got <TypeName>`.
2. Key `id` missing: `missing key 'id'`.
3. Key `platform` missing: `missing key 'platform'`.
4. `id` not a `str`: `'id' must be a string, got <TypeName>`.
5. `id` empty after `strip()`: `'id' must not be empty`.
6. `platform` not a `str`: `'platform' must be a string, got <TypeName>`.
7. `platform` empty after `strip()` and `lower()`: `'platform' must not be empty`.
8. Normalized `platform` not in the supported set: `unsupported platform '<normalized>'; expected one of ['kick', 'twitch', 'youtube']`.

The whole input is rejected on the first violation. No partial result is returned. Messages do not echo the `id`.

### Output record shape

Each output element is a new `dict`:
- `id`: the input `id`, unchanged.
- `platform`: the input `platform`, stripped and lowercased.
- Extra keys (R11): every other key of the kept record, in input order, with a deep copy of its value.

The result is a list in first-occurrence order of `(id, platform)`.

### Extra keys and deduplication (A1)

- Extra keys are kept (R11). They take no part in validation or in duplicate detection.
- For each `(id, platform)`, the first record is kept with all its fields (R12). Later duplicates are discarded, including fields that appear only on the duplicate.
- Because any invalid record rejects the whole call, the first accepted record for a key is also the first complete record for that key. "First complete" is read this way.

### Immutability (R7)

The input is only read. Extra values are deep-copied, so the output never aliases input objects. A call that raises leaves the input unchanged.

## 4. Validation evidence

All commands were run from the Task worktree root with `PYTHONDONTWRITEBYTECODE=1`, using `py -3.12` (Python 3.12.4). Outputs below are copied from the terminal.

### 4.1 Unit tests (focused check, final state after A1; superseded by Fixing 1, section 8)

Command:

```
py -3.12 -B -m unittest discover -s experiments/smoke-003 -p test_normalizer.py -v
```

Outcome: `Ran 46 tests`, `OK`, exit 0. Test classes: `SuccessfulNormalizationTests`, `PlatformWhitespaceTests` (R10), `ExtraFieldsTests` (R11), `DeduplicationFirstRecordTests` (R12), `ImmutabilityTests`, `RejectionTests`. Per-test verbose output was produced; the final lines were `Ran 46 tests in 0.003s` and `OK`.

Before A1 the same command ran 32 tests and also passed (`Ran 32 tests in 0.002s`, `OK`). That run was superseded when the extra-key behaviour changed; the extra-key test was replaced and the new classes were added.

### 4.2 Diff check

Command: `git diff --check`. Outcome: exit 0, no output. Note: this command covers tracked changes only; the new files are untracked, so they are covered by the harness scan (4.4), not by this command.

### 4.3 Stray-file check

Command: search of `experiments/` for `__pycache__` and `*.pyc`. Outcome: none found.

### 4.4 Harness scan of changed files

Command:

```
py -3.12 -B tools/scripts/harness_guard.py scan --root . --path experiments/smoke-003/normalizer.py --path experiments/smoke-003/test_normalizer.py --path experiments/smoke-003/README.md
```

Output:

```json
{
  "status": "PASS",
  "findings": {}
}
```

Exit 0. The report itself is scanned after it is written; that scan result is given in the Developer's final response, not inside this file.

### 4.5 Not run

- Ruff or other linters: not run. The handoff requires only `unittest`, `git diff --check` and the harness scan. Installing dependencies is out of scope. The `streamrecorder-code-quality` skill defines Ruff for the Worker; no Ruff configuration applies to this experiment.
- Full StreamRecorder suites and `tools/scripts` suites: not run. They are not part of this Developer stage, and the spec lists them as Coordinator/QA validation. They were not run from this worker.
- Independent QA run of the tests: not performed by this Developer (AC5 is verified by QA).

## 5. Skills consulted

- `streamrecorder-task-preflight`: branch, HEAD (`3fcad94…`, equal to base), status (only the untracked Task context directories), authorized files read from the handoff.
- `streamrecorder-code-quality`: read; the Worker Ruff policy does not apply to `experiments/`, and no Python formatter is part of the handoff checks.

## 6. Limitations

- Experimental and synthetic. Not part of the StreamRecorder product.
- `id` is compared exactly; `" a"` and `"a"` are different ids. Whitespace in `id` is not removed.
- Only three platform names are accepted; adding one requires editing `SUPPORTED_PLATFORMS`.
- Validation is fail-fast; only the first invalid record is reported.
- Duplicate detection holds an in-memory set of keys.
- Deep-copy of extra values can raise the underlying exception (not `NormalizationError`) for uncopyable values.
- Output key sets vary per record because of extra keys.
- One-shot iterators are consumed by the call.
- Functional tests only. Isolation remains `UNCERTIFIED`, and nothing here is a sandbox or security claim.

## 7. Files for review

- `experiments/smoke-003/normalizer.py`
- `experiments/smoke-003/test_normalizer.py`
- `experiments/smoke-003/README.md`

Stop point: the Developer stage is complete. No question is open, so there is no questions file and no `BLOCKED` line.

## 8. Fixing 1

Dispatch `sm3-dev2`, stage `fixing`, return 1 of 3, from the Reviewer report `task-SMOKE-003-review.md` (finding F1 blocking, F2 non-blocking). Only the four authorized paths were changed: `normalizer.py`, `test_normalizer.py`, `README.md` and this report. No `state.json`, commit, push or merge.

### 8.1 Correction F1 (blocking): extra values copied only for retained records

- Cause: `_normalize_record` deep-copied every record's extra values before `normalize_records` checked for a duplicate, so a discarded duplicate with an uncopyable value (for example `threading.Lock`) raised `TypeError` and lost the first record (R12).
- Fix in `normalizer.py`: the record is now split into `_validate_record`, which validates the required fields and returns `(id, normalized platform)`, and `_build_record`, which deep-copies extra values. `normalize_records` validates each record, checks the `(id, platform)` key, and builds the output only for a record that is kept. Validation of later duplicates is unchanged.
- Regression tests added in `test_normalizer.py` (`DeduplicationFirstRecordTests`):
  - `test_uncopyable_extra_value_on_later_duplicate_is_discarded_without_error`: a `threading.Lock` on a later duplicate; the first complete record is returned.
  - `test_uncopyable_extra_value_on_retained_record_raises_copy_error`: documents the limitation; an uncopyable value on a retained record raises `TypeError`, not `NormalizationError`.
- Red check before the fix (same test file, original `normalizer.py`): `Ran 48 tests`, `FAILED (errors=1)`, the error being `TypeError: cannot pickle '_thread.lock' object` raised from `normalizer.py` line 97 in the later-duplicate test. The retained-record test already passed, as expected.

### 8.2 Correction F2 (non-blocking): consistent error statement

- `README.md`, public interface: the sentence "`NormalizationError` is the only error type raised" is replaced by: invalid input raises `NormalizationError` (a `ValueError` subclass); the one exception is an uncopyable extra value on a retained record, which raises the exception from `copy.deepcopy` (see Limitations).
- `README.md`, Duplicates and Limitations: states that extra values are copied only for retained records, that a discarded duplicate's values are never copied and cannot raise, and that a retained uncopyable value raises the `copy.deepcopy` exception (for example `TypeError` for a `threading.Lock`), not `NormalizationError`.
- This report, section 3 (public interface): the same claim is corrected in the same way. Section 4.1 is marked as superseded by this section; its A1 figures are historical.

### 8.3 Commands and outcomes (Task worktree root, `PYTHONUTF8=1`, `PYTHONDONTWRITEBYTECODE=1`, `py -3.12 -B`)

1. Baseline before the fix (same test file, unmodified `normalizer.py`): `py -3.12 -B -m unittest discover -s experiments/smoke-003 -p test_normalizer.py -v` produced `Ran 48 tests`, `FAILED (errors=1)`, as described in 8.1.
2. After the fix: `py -3.12 -B -m unittest discover -s experiments/smoke-003 -p test_normalizer.py -v`, output filtered with `grep` for the two new tests, the summary lines and errors:
   - `test_uncopyable_extra_value_on_later_duplicate_is_discarded_without_error ... ok`
   - `test_uncopyable_extra_value_on_retained_record_raises_copy_error ... ok`
   - `Ran 48 tests in 0.002s`
   - `OK`
   The unfiltered run after the fix, checked with `PIPESTATUS` in an earlier command, printed `Ran 48 tests`, `OK` and exit 0.
3. `git diff --check`: exit 0, no output. It covers tracked changes only; the experiment files are untracked and are covered by the scan in step 5.
4. Stray-file search: `find experiments -name "__pycache__" -o -name "*.pyc"`: no output.
5. Harness scan: `py -3.12 -B tools/scripts/harness_guard.py scan --root . --path experiments/smoke-003/normalizer.py --path experiments/smoke-003/test_normalizer.py --path experiments/smoke-003/README.md --path .github/tasks/task-smoke-003/task-SMOKE-003-dev-report.md`. This scan runs after this section is written, so its result cannot be recorded inside this file without changing it; its outcome is given in the Developer's final response.
6. Not run: Ruff and other linters (no configuration applies to `experiments/`, as in section 4.5); the full StreamRecorder and `tools/scripts` suites (outside this stage). Isolation remains `UNCERTIFIED`.

Stop point (Fixing 1): the fixing stage is complete. No question is open; there is no questions file and no `BLOCKED` line.
