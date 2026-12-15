# HARNESS-HOTFIX-001 — Developer report

- Task: HARNESS-HOTFIX-001, dispatch `hf1-dev1`, role Developer (`claude-haiku-5-5`, medium).
- Worktree: `task`, branch `fix/harness-hotfix-001-git-branch-validation`.
- Base: `chore/orca-multiagent-workflow` at `6eb368c6355e73d19f9e2ff01550d29b1e406f99` (verified equal to HEAD and to the branch ref before and after the change).
- Isolation: UNCERTIFIED. No commit, push, merge, deploy or state write was performed. `state.json` and the control worktree were not touched.

## 1. Summary

- R1 to R5 implemented in `tools/scripts/harness_state.py`, with tests in `tools/scripts/test_harness_runtime.py`.
- Runtime suite: 166 tests, OK, 2 skipped (baseline 150 OK, 2 skipped; +16 new tests). Hardening suite: 28 tests, OK, 1 skipped (baseline unchanged).
- `validate_agents.py --cli` exit 0; `--cli --ready` exit 2 (BLOCKED, unchanged). `git diff --check` clean. Secret and personal-path scan of the changed modules: PASS.
- Two pre-existing CLI tests received one added `patch` line each (section 6). Their assertions are unchanged. Reviewer should confirm this.
- Not done: the detective `verify-writes` check (AC5) was not run as a detective PASS, because no snapshot was taken before the edits. Git-based write-set evidence is in section 7.

## 2. AC1 — Root cause, changed lines, design

### Root cause

`init_state` in `tools/scripts/harness_state.py` checked `base_branch` with `guard.SAFE_PART.fullmatch(base_branch)` (before the change, line 278). `SAFE_PART` is `[A-Za-z0-9_.-]+` (`tools/scripts/harness_guard.py`, line 42), a path-segment expression with no `/`. Every branch name that contains `/` was therefore refused with `INIT_INPUT_INVALID`, for example `chore/orca-multiagent-workflow`.

The module's `BRANCH` expression (`[A-Za-z0-9][A-Za-z0-9._/-]{0,119}`) accepts `/`, but on its own it also accepts invalid Git names: `a//b`, `a/`, `a.lock`, `a/.b`. It is therefore only the shape step of the new validator, not the whole check.

Second gap (observed in the spec, not in the defect): no code verified that `base_branch` resolves to `base_sha`.

### Changed lines (`tools/scripts/harness_state.py`, post-change numbering)

| Lines | Change |
| --- | --- |
| 14–18 | Module docstring: base-branch rules (R5). |
| 31 | `import subprocess`. |
| 46–48 | Constants `BRANCH_FORBIDDEN_FIRST`, `FULL_SHA`, `GIT_TIMEOUT`. |
| 275–282 | `run_git`: argv list, `shell=False`, `stdin=DEVNULL`, 15 s timeout; returns `None` when Git cannot run. |
| 284–311 | `valid_branch_name` (R1), five ordered steps, stops at the first refusal. |
| 314–330 | `verify_base_ref` (R3): explicit `refs/heads/<name>^{commit}` lookup compared with `base_sha`. |
| 343–346 | `init_state` docstring addition (R5). |
| 349–350 | `init_state` R2 change: `SAFE_PART` test replaced by `valid_branch_name`; `base_sha` test unchanged. Refusal code kept as `INIT_INPUT_INVALID`, with a suffix. |
| 525–526 | CLI `init`: `verify_base_ref(...)` runs after the template is read and before `state_lock`. |

### Changed lines (`tools/scripts/test_harness_runtime.py`)

| Lines | Change |
| --- | --- |
| 1287–1288 | Added `patch.object(state, "verify_base_ref")` in `ArchiveAtomicity.test_cli_init_refusal_writes_nothing_and_reports_category_only`. |
| 1484–1485 | Added the same patch in `AbsolutePathPolicy.test_cli_init_refusal_reports_category_and_location_not_value`. |
| 1615–1790 | New section: `BranchNameRules` (1631), `BaseBranchFixture` (1669), `BaseRefCorrespondence` (1712), `BaseBranchCli` (1757). |

### Design

- Stdlib only. Git runs only with an argv list, `shell=False`, no stdin and a timeout.
- Order in `valid_branch_name`: type and length, then `BRANCH` shape with `..` refused, then per-segment structure (no empty segment, no `.`/`..`, no leading or trailing `.`, no `.lock` suffix, no Windows device name), then ambiguity (`HEAD`, first segment `refs`/`heads`/`remotes`/`tags`, 40 lowercase hex), then `git check-ref-format refs/heads/<name>`. The `--branch` form is never used (it expands `@{-N}`).
- Git is reached only after the shape, structure and ambiguity steps pass. If Git cannot run, the name is refused (fail closed).
- `verify_base_ref` uses an explicit full ref, so a tag with the same name never satisfies it. It refuses before any lookup if the name or the SHA is malformed.
- The CLI runs R1 and R3 before `state_lock`, so a refused `init` takes no lock and writes nothing. `init_state` keeps its signature and its archive ordering.
- Interpretation for Reviewer: spec R3 says `init_state` stays free of Git calls. `init_state` now calls `valid_branch_name`, and that runs `git check-ref-format` (R1 step 5, which the spec requires). The branch-to-SHA `rev-parse` is only in `verify_base_ref`, called by the CLI. I read the "free of Git calls" rule as applying to that correspondence call.

## 3. Commands and results (AC6, AC7, AC8, AC9)

Working directory: Task worktree root. Every Python command ran with `PYTHONDONTWRITEBYTECODE=1` and `py -3.12`. Results are from the final run after all edits.

| Check | Command | Result |
| --- | --- | --- |
| Runtime suite | `py -3.12 -m unittest discover -s tools/scripts -p test_harness_runtime.py` | PASS. `Ran 166 tests ... OK (skipped=2)`, exit 0. Baseline before edits: 150 OK, skipped=2. |
| Hardening suite | `py -3.12 -m unittest discover -s tools/scripts -p test_harness_hardening.py` | PASS. `Ran 28 tests ... OK (skipped=1)`, exit 0. Baseline: 28 OK, skipped=1. |
| Skip names, runtime | `-v` run, grep `skipped` | Two skips, same as baseline: `test_truncated_transcript_marker_rejected` (`NOT RUN: no capture tool implements a truncation-marker check`) and `test_real_symlink_refused_when_host_permits` (host does not permit symlink fixtures). Skipped is not PASS. |
| Skip names, hardening | `-v` run, grep `skipped` | One skip, same as baseline: `test_symlink_alias_refused` (host does not permit symlink fixtures). |
| Validator | `py -3.12 tools/scripts/validate_agents.py --cli` | PASS, exit 0. |
| Validator, ready | `py -3.12 tools/scripts/validate_agents.py --cli --ready` | Expected BLOCKED, exit 2. Last line: `[BLOCKED] --ready: fail-closed until a verified runtime adapter exists (exit 2)`. |
| Whitespace | `git diff --check` | PASS, exit 0, no output. |
| Secret and path scan | `py -3.12 tools/scripts/harness_guard.py scan --root . --path tools/scripts/harness_state.py --path tools/scripts/test_harness_runtime.py` | PASS, `"findings": {}`, exit 0. |
| Guard unchanged | `git diff --quiet HEAD -- tools/scripts/harness_guard.py`; `git hash-object` of HEAD blob and of the file | PASS, exit 0. Both blob hashes `3508f16850684a402b1dd773345119dc7150562b`. |
| `SAFE_PART` unchanged | `git show HEAD:tools/scripts/harness_guard.py`, line 42 | `SAFE_PART = re.compile(r"[A-Za-z0-9_.-]+")`, identical to the file. |
| Real branch, relative root (read-only) | Python: `verify_base_ref(Path('.'), 'chore/orca-multiagent-workflow', '6eb368c6...')` | PASS, no exception. Same call with `'b'*40` raised `INIT_BASE_MISMATCH`. Equivalent to `--control .`. |
| Lint | Repository lint runner and Ruff | NOT APPLICABLE. `README-LINTING.md` and `scripts/lint-repository.mjs` have no `tools/scripts` inventory (checked by grep). The Ruff configuration covers `worker/` only. |

Spec AC6 counts: runtime 166 OK / 2 skipped (count increased, skips unchanged). Hardening 28 OK / 1 skipped (unchanged).

## 4. New tests (hermetic)

Fixtures use disposable repositories in a temporary directory. Git runs with `GIT_CONFIG_GLOBAL` set to the null device and `GIT_CONFIG_NOSYSTEM=1`, with a fixture identity. No network, no live state.

- `BranchNameRules`:
  - the four accepted names;
  - 39 rejected names, each its own sub-test (includes `""`, `..`, `a/../b`, `./a`, `a//b`, `/a`, `a/`, `/etc/passwd`, `C:/x`, `C:\x`, `\\host\share`, `-x`, `--upload-pack=x`, `@`, `@{-1}`, `a@{0}`, spaces, `~`, `^`, `:`, `?`, `*`, `[`, backslash, control character, `a.lock`, `a/b.lock`, `.hidden`, `a/.b`, `a.`, `nul`, `con/x`, `HEAD`, `refs/heads/master`, `heads/x`, `remotes/origin/x`, `tags/x`, a 40-hex name, a 121-character name);
  - non-string values;
  - length boundary (120 accepted, 121 refused);
  - option and expansion forms refused with `subprocess.run` patched and asserted not called;
  - Git that cannot run (`OSError`, `TimeoutExpired`) refuses the name;
  - `SAFE_PART` unchanged and still rejects `/`.
- `BaseRefCorrespondence`:
  - matching SHA passes;
  - a valid but different 40-hex SHA gives `INIT_BASE_MISMATCH`;
  - a tag with the branch name does not satisfy the check (`INIT_BASE_MISSING`);
  - a missing branch gives `INIT_BASE_MISSING`;
  - Git unable to answer the lookup fails closed (`INIT_BASE_MISSING`; the name check still runs);
  - `@{-1}` is refused although the fixture asserts that `@{-1}` expands to a previously checked-out branch;
  - an uppercase SHA is refused before any branch lookup.
- `BaseBranchCli` (real `worktree_identity`, real CLI `main`, no patch):
  - refused `init` (mismatch, missing branch, `--base-branch=--upload-pack=x`, `a//b`): exit 2, `REFUSED`, `state.json` byte-identical, no `task-test-1` directory, no lock file, no dot-prefixed temporary file;
  - successful `init` on `chore/orca-multiagent-workflow` archives the previous state byte-identically and records the real branch and SHA.

## 5. Acceptance criteria

| AC | Status | Evidence |
| --- | --- | --- |
| AC1 | PASS | Section 2. |
| AC2 | PASS | R1 to R5 implemented; the four named branches pass (`BranchNameRules.test_accepted_names`). |
| AC3 | PASS | Every listed rejection refused (`test_rejected_names`); Git not reached for option and expansion forms (`test_git_is_not_started_for_option_or_expansion_forms`). |
| AC4 | PASS | Section 3, guard blob hash and `SAFE_PART` line. |
| AC5 | NOT RUN (detective) / Git evidence PASS | Section 7. No pre-edit snapshot exists. |
| AC6 | PASS | Section 3. Runtime 166 OK / 2 skipped; hardening 28 OK / 1 skipped. |
| AC7 | PASS | `--cli` exit 0; `--cli --ready` exit 2 BLOCKED. |
| AC8 | PASS | `git diff --check` exit 0; scan of changed modules `findings: {}`; scan of this report: see section 9. |
| AC9 | PASS | Every result above records its real command and outcome. |
| AC10 | PASS | Section 8. |

## 6. Deviations (for Reviewer)

1. Two pre-existing tests were changed: `ArchiveAtomicity.test_cli_init_refusal_writes_nothing_and_reports_category_only` and `AbsolutePathPolicy.test_cli_init_refusal_reports_category_and_location_not_value`. Both run CLI `init` on a non-Git temporary root with the synthetic SHA `"a" * 40`. After R3, the refusal `INIT_BASE_MISSING` came first, before their privacy assertions. The first run after the change showed both failing with `INIT_BASE_MISSING: local branch not found or not verifiable`. Each now has one `patch.object(state, "verify_base_ref")` line. Their assertions are unchanged. The alternative was real Git fixtures, which would need a real commit SHA in these tests.
2. The `init_state` refusal text changed from `INIT_INPUT_INVALID` to `INIT_INPUT_INVALID: base branch or base commit`. The code is kept, and the existing `assertRaisesRegex("INIT_INPUT_INVALID")` checks still match.
3. `init_state` calls `git check-ref-format` through `valid_branch_name` (section 2, interpretation).

## 7. Write set and detective check (AC5)

- `git status --short --untracked-files=all`:
  - ` M tools/scripts/harness_state.py`
  - ` M tools/scripts/test_harness_runtime.py`
  - four untracked Coordinator context files under `.github/tasks/task-harness-hotfix-001/context/...`, present at the start of this session and not written by the Developer;
  - this report (new).
- `git diff --stat HEAD`: 2 files changed, 251 insertions, 5 deletions.
- The detective `verify-writes` check was not run as a PASS. It needs a `snapshot` taken before the first edit, and the Developer did not take one. If the Coordinator holds a pre-dispatch snapshot of this worktree, the check is:
  `py -3.12 tools/scripts/harness_guard.py verify-writes --root <task-root> --before <snapshot.json> --role developer --task HARNESS-HOTFIX-001 --allow tools/scripts/harness_state.py --allow tools/scripts/test_harness_runtime.py`
  The detective check would also need to exclude the pre-existing context files, which the Developer role does not own.

## 8. AC10 — Deferred observations (deliberately not fixed)

1. `worktree_branch` (`init --worktree-branch`, and `init_state`'s `BRANCH` plus `..` check) still accepts `a//b`, `a/`, `a.lock` and `a/.b`. Verified: `BRANCH.fullmatch('a//b')` and `BRANCH.fullmatch('a.lock')` both match. The spec excludes this from the hotfix (section 3). Recommend a follow-up Task that applies `valid_branch_name` to `worktree_branch`.
2. Branch-to-SHA correspondence is verified only at `init`. It is not re-checked later, so the branch can move after the Task state is created. This is outside the spec.
3. `INIT_BASE_MISSING` covers two cases: branch absent, and Git unable to answer (fail closed). The reason text does not separate them. This follows the spec's two-code scheme.
4. Production calls use the caller's Git configuration. Only `check-ref-format` and `rev-parse` run, so this is not expected to matter. The tests disable the global configuration to stay hermetic.

## 9. Questions

None. No questions file was written, and the stage is not blocked.

Scan of this report: run after this file was written, with `harness_guard.py scan --root . --path .github/tasks/task-harness-hotfix-001/task-HARNESS-HOTFIX-001-dev-report.md`. The result is recorded in the Developer's final response.
