---
name: HARNESS-HOTFIX-001 — Git Branch Reference Validation
task: HARNESS-HOTFIX-001
type: harness-tooling-hotfix
status: planned
---

# HARNESS-HOTFIX-001 — Specification

Authorized by the user on 2026-12-14 (human reference `USER-2026-12-14-HOTFIX-1`). Strictly limited to the defect below. No other part of the Harness is refactored. Isolation stays `UNCERTIFIED`; nothing here certifies a sandbox.

## 1. Defect and root cause

`python tools/scripts/harness_state.py init --base-branch chore/orca-multiagent-workflow ...` is refused with `INIT_INPUT_INVALID`.

Root cause (verified read-only at preflight): `init_state` in `tools/scripts/harness_state.py` validates `base_branch` with `guard.SAFE_PART`, the path-segment expression `[A-Za-z0-9_.-]+`. A path-segment expression has no `/`, so it rejects every legitimate Git branch name that uses `/`, which is the normal branch strategy of this repository (`chore/...`, `feature/...`, `test/...`). The module already defines `BRANCH` (`[A-Za-z0-9][A-Za-z0-9._/-]{0,119}`), used for `worktree_branch`, but `BRANCH` alone also accepts invalid Git names (`a//b`, `a/`, `a.lock`, `a/.b`).

Second observation: no code verifies that `base_branch` resolves to `base_sha`. Only the SHA shape is checked. The correspondence has so far been a manual preflight step.

## 2. Allowed files

Only these files may be created or modified:

- `tools/scripts/harness_state.py`
- `tools/scripts/test_harness_runtime.py`
- `.github/tasks/task-harness-hotfix-001/task-HARNESS-HOTFIX-001-dev-report.md`
- `.github/tasks/task-harness-hotfix-001/task-HARNESS-HOTFIX-001-questions.md` (only if a question arises)

## 3. Exclusions

- Do **not** change `SAFE_PART`, `SAFE_ID` or any other expression or function in `tools/scripts/harness_guard.py`. `SAFE_PART` stays a path-segment validator.
- Do not change `validate_agents.py`, any TOML, `Roadmap.md`, `AGENTS.md`, `CLAUDE.md`, skills, docs, `state.template.json`, or any file outside section 2.
- Do not change the validation of `worktree_branch`, `worktree_id`, task ids, dispatch ids or the `base_sha` rule (`[0-9a-f]{40}`).
- Do not weaken, disable or bypass any existing guard. No new dependency (standard library only).
- Do not touch `state.json`, any state archive or any historical Task artifact. Tests use disposable temporary fixtures only.

## 4. Requirements

**R1. Branch-name validator.** Add a function (name chosen by the Developer, for example `valid_branch_name`) that accepts a legitimate Git local branch name and rejects everything else. It composes, in this order, and stops at the first refusal:

1. Type and length: a `str`, 1 to 120 characters.
2. Shape: reuse the existing module `BRANCH` expression with `fullmatch`. This rejects a leading `-`, `/`, `~`, `@`, drive letters, absolute paths and characters outside `[A-Za-z0-9._/-]`.
3. Structure, on the `/`-separated segments: no empty segment (so no `//`, no leading or trailing `/`), no segment equal to `.` or `..`, no segment that starts with `.`, ends with `.` or ends with `.lock`, no `..` anywhere, and no segment that matches `guard.RESERVED` (Windows device names).
4. Ambiguity: reject `HEAD`; reject a first segment equal to `refs`, `heads`, `remotes` or `tags`; reject a name that is exactly 40 lowercase hexadecimal characters.
5. Semantic check by Git: `git check-ref-format refs/heads/<name>` must exit 0. Use this form. Do **not** use `git check-ref-format --branch`, because `--branch` expands `@{-N}` to the previously checked-out branch name. The Git call runs only after steps 1 to 4 passed, with `shell=False`, `stdin` devnull, a timeout and no inherited input. If Git cannot run, the name is refused (fail closed).

**R2. `init_state`.** Replace the `guard.SAFE_PART.fullmatch(base_branch)` test by the R1 validator. Keep the `base_sha` test unchanged. Keep the refusal code `INIT_INPUT_INVALID` and the order: every refusal happens before anything is written.

**R3. Branch and SHA correspondence.** Add a function (for example `verify_base_ref(control, base_branch, base_sha)`) that resolves the local ref `refs/heads/<base_branch>` to a commit in the control worktree's repository (for example `git rev-parse --verify --quiet refs/heads/<name>^{commit}`, `shell=False`) and compares it with `base_sha`. A missing branch or a different commit is refused with the codes `INIT_BASE_MISSING` and `INIT_BASE_MISMATCH` respectively. The CLI `init` action calls it, after the R1 validator and before the lock is taken or anything is written. `init_state` itself keeps its signature and performs no branch-to-commit resolution (that is `verify_base_ref`, called by the CLI), so existing tests that pass synthetic SHAs keep working. The only Git call reachable from `init_state` is the semantic name check of R1 step 5 through the validator (clarification C1). Refusals never echo absolute paths.

**R4. Refusal safety.** A refused `init` (invalid name, missing branch, divergence) leaves the existing `state.json` byte-identical, creates no archive, and leaves no lock or temporary file behind.

**R5. Documentation.** Update only the module docstring or the function docstrings, stating the rules above. No other documentation file changes.

## 5. Tests (in `tools/scripts/test_harness_runtime.py`, hermetic, disposable temporary Git repositories, no network, no live state)

Accepted names: `master`, `chore/orca-multiagent-workflow`, `feature/wave-06-redis-bullmq`, `test/orca-smoke-003-operational-acceptance`.

Rejected names, each its own sub-test: empty string, non-string, `..`, `a/../b`, `./a`, `a//b`, `/a`, `a/`, a leading-slash absolute POSIX path (`/etc/passwd`), Windows paths (`C:/x`, `C:\x`, `\\host\share`), a name starting with a hyphen (`-x`, `--upload-pack=x`), `@`, `@{-1}`, `a@{0}`, names containing a space, `~`, `^`, `:`, `?`, `*`, `[`, a backslash or a control character, `a.lock`, `a/b.lock`, `.hidden`, `a/.b`, `a.`, a reserved device name segment (`nul`, `con/x`), `HEAD`, `refs/heads/master`, `heads/x`, `remotes/origin/x`, `tags/x`, a 40-hex name, and a name of 121 characters. Include a test that `@{-1}` is refused even when the fixture repository has a previously checked-out branch.

Correspondence tests, with a disposable repository that has a slash-containing branch: matching SHA passes; a valid but different 40-hex SHA is refused with `INIT_BASE_MISMATCH`; an existing tag with the branch's name does not satisfy the check (only `refs/heads` counts); a missing branch is refused with `INIT_BASE_MISSING`.

Preservation tests: with a `done` state and an archive name, a refused init (bad name, mismatch) keeps `state.json` byte-identical and creates no archive; a successful init with a slash-containing branch archives the previous state exactly as before and records the real branch name.

Regression: `SAFE_PART` is unchanged and still rejects `/` (explicit test that documents it stays a segment validator). Every pre-existing test still passes.

## 6. Acceptance criteria

- AC1. Root cause, changed lines and design are documented in the dev report.
- AC2. R1 to R5 are implemented as specified; the four named accepted branches pass.
- AC3. Every rejection case above is refused; no Git option or ref expansion is reachable.
- AC4. `SAFE_PART` and `harness_guard.py` are byte-identical to the base.
- AC5. Only the files of section 2 changed (detective write check PASS).
- AC6. `py -3.12 -m unittest discover -s tools/scripts -p test_harness_runtime.py` and `-p test_harness_hardening.py` pass in full. Count the number of tests and skips against the baseline (hardening 28 OK, 1 skipped; runtime 150 OK, 2 skipped); the new tests increase the runtime count, the skips stay the same.
- AC7. `py -3.12 tools/scripts/validate_agents.py --cli` exits 0 and `--cli --ready` exits 2 (BLOCKED, unchanged).
- AC8. `git diff --check` is clean; the dev report and changed files contain no personal absolute paths or secrets (`harness_guard.py scan`).
- AC9. Results are recorded as PASS, FAIL, BLOCKED or NOT RUN with the real commands. Skipped is not PASS.
- AC10. The dev report lists residual observations that were deliberately **not** fixed (for example `worktree_branch` accepting `a//b`), without fixing them.

## 7. Out of scope

Refactoring, the SMOKE-003 experiment, changes to admission, capture or the guard, certification of any isolation property, commit, push, merge, deploy and cleanup.

## 8. Clarifications

**C1 (2026-12-15, Coordinator, answer to Reviewer question `HARNESS-HOTFIX-001-R3-GIT-CALL`, option 1).** R1 step 5 requires the Git-backed semantic check `git check-ref-format refs/heads/<name>`, and R2 requires `init_state` to use the R1 validator. The earlier R3 sentence "stays free of Git calls" was meant to exclude the branch-to-commit correspondence lookup, which belongs to `verify_base_ref` and the CLI. It was never meant to forbid the R1 step 5 call, because that would contradict R1, R2 and the user's decision H3 (`git check-ref-format` as a complementary semantic validation). Consequence accepted: direct callers of `init_state` need Git installed, which the repository already requires. No requirement, acceptance criterion, allowed file or exclusion changed; the implementation under review is unchanged and the Developer is asked for no change. The Reviewer judges independently whether C1 resolves its finding and whether it relaxes anything else.
