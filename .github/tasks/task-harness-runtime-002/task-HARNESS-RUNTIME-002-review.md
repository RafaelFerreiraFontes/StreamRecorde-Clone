# HARNESS-RUNTIME-002 - Review

**Review outcome: RETURN.** The tooling has blocking gaps in write verification, admission checks and the task-artifact layout. The Developer’s passing tests do not establish those behaviors in the cases described below.

The Reviewer’s structured-chat read-only property remains **UNCERTIFIED**. This review was conducted as a read-only turn; the Coordinator must arrange the separate before/after detective comparison required by the handoff.

## Findings

### R1 — High: Detective snapshots can silently omit inaccessible directories

**Location:** `tools/scripts/harness_guard.py`, `snapshot_tree`, around line 423.

`os.walk` is called without an `onerror` handler. If a directory cannot be enumerated, Python can skip it without failing the snapshot. A before/after comparison can therefore report `PASS` without observing changes in that directory. During this review, ordinary `git status` itself reported permission denied on the immutable context directories, demonstrating that inaccessible directories are a relevant environment condition.

**Impact:** The mandatory detective check can give false assurance that a worktree is unchanged or within the role allowlist.

**Recommendation:** Fail closed on enumeration errors, identify the affected relative path without leaking personal paths, and test an unreadable-directory case. Also document that files outside the two inspected roots cannot be detected by this check; the operating guide acknowledges that limitation, while the Roadmap’s outside-root wording is broader.

### R2 — High: Admission accepts records that do not bind the authorized model and effort

**Location:** `tools/scripts/harness_guard.py`, `admit`, around lines 344–394.

The admission check validates task, role, tier, human flags and expiry, but it does not require or compare the model, effort, decision time or a nonempty record ID. It can return `PASS` with an empty record ID and no evidence that the admission covered the role’s exact model and effort.

**Impact:** A record for an incomplete or different admission can satisfy a pre-dispatch check that the Roadmap and plan require to be specific to the Task, role, model and effort.

**Recommendation:** Define and validate the required admission fields against the role TOML, reject missing identifiers and decision metadata, and add negative tests. This remains a process control and should not be described as authentication.

### R3 — High: New-layout handoff paths are rejected by the `paths` command

**Location:** `tools/scripts/harness_guard.py`, `handoff_inputs` around line 174 and the `paths` command around line 599.

`handoff_inputs` defaults to the legacy layout, and the `paths` CLI invokes it without a layout option. Consequently, the advertised path-validation command accepts legacy report names but rejects reports and evidence under the new Task directory.

**Impact:** Normal pre-dispatch validation cannot validate the new layout through this CLI, despite the requirement to validate receiving-worktree inputs before dispatch.

**Recommendation:** Give `paths` an explicit layout option defaulting to the new Task layout, retain explicit legacy read compatibility, and test the CLI with both layouts.

### R4 — Medium: Case-collision and archive layout rules are not enforced on normal state operations

**Locations:** `tools/scripts/harness_guard.py`, `reject_case_collisions` around line 130; `tools/scripts/harness_state.py`, `init_state` around lines 148–164.

The case-collision helper is invoked only by `task-path`, using a caller-supplied list of known tasks. State initialization and context publication do not consult an authoritative inventory, so two differently cased identifiers can still resolve to the same Task directory. Separately, state initialization archives a finished Task under the global `.github/tasks/state.<name>.json` path, while plan section 15 requires finished Task archives in the Task directory.

**Impact:** Task artifacts can alias each other, and newly created archives do not follow the approved layout.

**Recommendation:** Enforce case-insensitive uniqueness at Task creation/publication against authoritative existing tasks, and place new archives in the finished Task’s directory. Preserve historical archives unchanged.

### R5 — Medium: Capture and preservation tests overstate what they verify

**Locations:** `tools/scripts/test_harness_runtime.py`, `Capture` around lines 702–717 and layout/preservation tests around line 811; Developer report, step C.

The capture hash test copies a fixture directly and compares hashes; it does not exercise the actual session-record capture procedure. The leak test invokes the privacy function, rather than demonstrating that capture refuses to persist leaking text. The preservation checks inspect fixture behavior and selected paths, but do not establish that the actual SMOKE-001 artifacts and probe worktree were byte-identical before and after the Task.

**Impact:** The Developer report’s capture and preservation PASS claims are stronger than the evidence shown. Truncated-transcript rejection is correctly marked **NOT RUN** under `HR2-C-7T`.

**Recommendation:** Report these as component-level or unverified evidence, and obtain the Coordinator/Orchestrator’s actual before/after preservation comparison. Exercise the real capture path when one exists.

## Scope and evidence

The worktree is on `chore/harness-runtime-002`; the reviewed baseline is `9f05289f48baa8e0b387482fae95c78ed63c8c42`. The status inventory contains the authorized governance and tooling changes, the new guide, state tool, runtime tests, Developer report and questions file. The untracked immutable context revisions are Orchestrator publications, not Developer changes. The staged diff is empty.

The five legacy agent files show banner additions only. The personal path in the legacy Terra file is a base finding covered by the recorded `HR2-ORCH6-PRIVACY` exception and remains open. The hardening-test privacy fixtures are also covered by the recorded base exception. Incident `INC-3` remains relevant: Step B was produced while the Developer session was in auto mode, so its contents need the independent scrutiny and detective evidence described in the handoff.

The complete status inventory required elevated read access because the sandbox could not enumerate four immutable context directories. Large diff and test-file command output was truncated by the tool, so this report does **not** claim that every line of the full diff was independently inspected. No files were written by this review.

## Read-only commands and results

Commands ran from the Task worktree.

| Command or inspection | Result |
| --- | --- |
| Read immutable handoff, spec and plan | Completed with elevated read access after sandbox access denial. |
| Read Reviewer TOML, Roadmap, review-gate and code-quality skills | Completed. |
| `git status --porcelain --untracked-files=all` | Initial sandbox run omitted inaccessible context contents with warnings; elevated run returned the full inventory. |
| `git diff --stat 9f05289f48baa8e0b387482fae95c78ed63c8c42`, selected full diffs and untracked source/report reads | Completed, but some combined output was truncated; full line-by-line inspection remains unverified. |
| `git diff --cached`, `git diff --check`, `git diff --cached --check` | Empty staged diff; both whitespace checks passed. |
| `py -3 -B tools/scripts/validate_agents.py --ready` | Elevated read-only run exited **2**, reporting all six roles `SANDBOX_UNVERIFIED`. The first wrapper invocation obscured the native exit code; the repeated invocation propagated it. |
| Hardening and runtime suites | **NOT RUN by Reviewer.** They create temporary fixtures; the handoff instructed this turn to write nothing. Developer evidence reports 28 hardening tests with one skip and 80 runtime tests with two skips. |
| Actual provider sandbox, human prompt delivery, capture, and preservation comparisons | **NOT RUN by Reviewer.** Existing probe and Developer/Coordinator reports are evidence only of their stated observations. |

## Acceptance criteria

| Spec section 8 criterion | Assessment and evidence |
| --- | --- |
| 1. Governance and validators agree on Method A and tiers | **Partial.** TOMLs, Roadmap and guide describe terminal Method A, supervised admission and uncertified isolation. The admission and layout implementation gaps in R2–R4 prevent a full agreement claim. |
| 2. No default worker launch; per-Task human admission; `--ready` closed | **Partial.** Independent `--ready` check exited 2. The Developer reports fixture `launch-check` exit 2; it was not independently rerun. Admission lacks required bindings: R2. |
| 3. Detective write verification exists, is tested and labelled | **Fail.** Snapshot and verification code and Developer-reported tests exist and use the detective label, but R1 permits a false PASS. Outside-root changes are not covered. |
| 4. Deterministic return counter and fixing flow | **Partial.** Code and Developer-reported tests cover one return per verdict, zero for Gate replan, third-return `coordinator-review`, and Reviewer before QA after fixing. Full validation remains limited by the truncated inspection and tests not independently run. |
| 5. Historical SMOKE-001 artifacts byte-identical | **Unverified.** The Task worktree diff does not show historical tracked-file edits, but an actual before/after comparison of all specified artifacts and the probe worktree was not provided to this review: R5. |
| 6. Regression tests pass; skips reported | **Fail/partial.** Developer reports passing suites with skips, but the findings expose missing cases. The truncation-marker test and real symlink test remain **NOT RUN**. The Coordinator’s `HR2-C-7T` decision preserves visibility of the capture gap; it does not turn that sub-check into a PASS. |
| 7. No unauthorized integration or cleanup | **No violation observed in reviewed diff and reports.** This review did not independently audit external Git or deployment activity. A review verdict grants no such authorization. |

## Plan sections 18.2–18.4

| Requirement | Assessment |
| --- | --- |
| **18.2.1:** Six Method A TOML contracts, layout paths and Coordinator capabilities | **Partial.** The inspected diff and validator output show the declared contracts, disabled launch and capability changes. Admission enforcement remains deficient under R2. |
| **18.2.2–3:** Roadmap and AGENTS Method A, D7, return flow, capture and layout | **Partial.** The requested wording is present; detective outside-root wording needs the qualification in R1. |
| **18.2.4:** Legacy agent banners only | **Pass for inspected tracked diff.** Each of the five files has only the banner addition. The pre-existing Terra privacy exception remains open. |
| **18.2.5:** Operating guide and hardening pointer | **Pass for inspected content.** The guide states probe limitations and uncertified isolation; the hardening file has a pointer. |
| **18.2 validation:** CLI validator and existing tests | **Developer-reported.** Step C reports `--cli` exit 0 and hardening suite results; Reviewer did not rerun those checks. |
| **18.3:** State machine, v1/v2, atomic write, one worker and return rules | **Partial.** Code and reported tests cover the main flow; archive layout is wrong under R4. |
| **18.3:** Layout builders, legacy reads, admission and detective checks | **Fail.** R1–R4 affect these requirements. `launch-check` remains closed according to code and Developer fixture evidence; independent runtime verification was not performed. |
| **18.4:** Validator fields, D7, layout, Roadmap consistency and fail-closed readiness | **Partial.** Independent `--ready` exited 2. Validator success does not detect the behavioral gaps in R1–R4. |
| **18.4:** Regression and layout tests; existing hardening tests | **Partial.** Developer-reported results and skips are recorded above. R5 limits the capture and preservation claims; the tests were not rerun in this read-only turn. |

## Regressions and remaining limits

The new-layout `paths` failure is a functional regression for the documented pre-dispatch workflow. The snapshot omission and incomplete admission validation undermine the intended controls. No product-code regression was identified in the inspected changes, but the full diff was not completely inspected and no functional suite was independently executed.

The real symlink and junction paths remain unverified on the stated host. Full Reviewer-message delivery and truncated-transcript rejection remain unproven. The Coordinator should preserve the `HR2-C-7T` decision and carry the capture-tool question forward; on its own, the recorded skipped sub-check is not the reason for this return.

## Verdict

**RETURN.** Correct the blocking enforcement and layout findings, strengthen or accurately qualify the evidence, and return the revised diff through independent review. The remaining preservation comparison and skipped checks must retain their actual status; they are not passes.

---

## Round 2 report (verbatim capture)

# HARNESS-RUNTIME-002 - Review (round 2)

**Review outcome: RETURN.** The first-round fixes address several concrete defects, but the detective check still has blind spots, Task identity enforcement remains incomplete, and state archival can persist data before the privacy check. The Roadmap also overstates the detective check’s coverage.

Reviewer structured-chat read-only isolation remains **UNCERTIFIED**. This review was conducted as a read-only turn. The Coordinator must arrange and verify the separate before/after detective comparison.

## Findings

### R2-1 — High: Detective snapshots omit arbitrary directories named `__pycache__`

**Location:** `tools/scripts/harness_guard.py:509`, `snapshot_tree`.

The walker excludes every directory named `__pycache__`, at any depth. A worker can create or change files inside such a directory without those changes appearing in either snapshot. The resulting verification can report PASS for a Reviewer or another role whose allowlist does not permit those writes. The output’s coverage statement says files under the inspected root are covered, without mentioning this exception.

**Recommendation:** Include these directories in the detective inventory, or explicitly constrain and justify any exclusion and prevent it from concealing role writes. Add a regression test for an unauthorized change inside an excluded directory. Also make every snapshot result, including the `--out` summary, carry the detective label and accurate coverage.

### R2-2 — High: Archival bypasses the state privacy check

**Location:** `tools/scripts/harness_state.py:188`, `init_state`; `save` at line 120.

When replacing a completed state, `init_state` writes the existing state directly to a new archive before `save` calls `privacy_refusal`. A legacy completed state containing a personal path or secret can therefore be copied into a new repository artifact even if the subsequent state save is refused. A failure after archive creation can also leave a partial operation behind. In addition, the privacy matcher detects particular personal-path patterns; it does not establish the broader F7 claim that *all* absolute local paths are refused.

**Recommendation:** Validate the archive content before any write, enforce the required absolute-path policy explicitly, and make replacement failure-safe so a refused initialization does not leave a newly written archive. Test a completed legacy state containing a personal path and other absolute paths, and verify both the state and archive remain untouched on refusal.

### R2-3 — Medium: Task identity inventory ignores a directory without recognized artifacts

**Location:** `tools/scripts/harness_guard.py:143`, `known_task_ids`.

The inventory iterates `task-*` directories but adds identifiers only from recognized artifact names or state files inside them. An existing empty Task directory, or one containing only context or an unrecognized artifact, contributes no identity. Initialization or publication can therefore proceed for an identifier that maps to the same lowercased directory without establishing whether it is the same Task spelling. The new tests cover directories containing recognized artifacts, not this case.

**Recommendation:** Treat an existing Task directory as authoritative occupancy and retain enough authoritative identity metadata to distinguish the accepted spelling, or fail closed when the spelling cannot be established. Test empty and context-only directories and concurrent creation/publication as applicable.

### R2-4 — Medium: Roadmap claims detection outside the inspected roots

**Location:** `.github/tasks/Roadmap.md:175`.

The Roadmap says the detective check flags outside-root writes. The implementation can compare only the roots supplied to it. The Developer report correctly acknowledges the mismatch, and the fixing allowlist did not authorize editing the Roadmap, but the authoritative workflow still describes a capability that does not exist.

**Recommendation:** Return this inconsistency to the Coordinator for an authorized correction that states the actual coverage and the separate handling of writes outside the inspected roots.

## First-round and Coordinator findings

| Finding | Round 2 assessment |
| --- | --- |
| R1 — inaccessible directory enumeration | **Partially fixed.** `snapshot_tree` now supplies an `onerror` handler and reports a relative label. The Developer reports mock-based failure tests. R2-1 and R2-4 remain coverage and reporting defects; a real unreadable-directory fixture was not run. |
| R2 — admission record bindings | **Addressed in code.** Admission checks the Task, role, tier, human flags, nonempty record ID and approver, decision time, expiry, and role-TOML model and effort. It labels the result a process control, not authentication. Negative tests are Developer-reported. |
| R3 — `paths` layout | **Addressed in code.** The CLI defaults to `task` and accepts explicit `legacy`; the Developer reports CLI-entry-point tests for both. |
| R4 — collisions and archives | **Partially fixed.** Initialization and publication now consult an inventory, and new archives target the finished Task directory. R2-3 and R2-2 remain. |
| R5 — capture and preservation evidence | **Addressed as an evidence correction.** Fixing 1 qualifies the capture and preservation tests as component-level evidence and references the Coordinator’s preservation record. It does not establish a real capture procedure. |
| F6 — Orca handles | **Addressed in code.** `safe_dispatch_id` accepts the specified safe alphabet, including `_`, with a length bound and path-like values rejected. Tests are Developer-reported. |
| F7 — worktree identifiers and privacy | **Partially fixed.** New initialization stores an identifier and privacy refusals provide a category. Archive handling and the broader absolute-path claim remain defective under R2-2. |

## Scope and read-only checks

The worktree is at base `9f05289f48baa8e0b387482fae95c78ed63c8c42`. The first-review SHA-256 matches the handoff. The staged diff is empty. The full elevated status inventory identifies six immutable context revisions as Orchestrator publications, alongside the Task’s untracked reports, guide, state tool and runtime tests.

| Check | Result |
| --- | --- |
| Immutable handoff, specification and plan | Read with elevated access after sandbox access was denied. Some combined output was truncated; the handoff and the relevant fixing and execution sections were visible. |
| Reviewer TOML, first review, required review-gate and code-quality skills | Read. |
| Git status and diff inspections | Status inventory completed with elevated read access. Tracked and untracked source, report and selected diff portions were inspected, but combined output was truncated. **A complete line-by-line inspection of the entire diff is not established.** |
| `git diff --cached` | Empty. |
| `git diff --check` and `git diff --cached --check` | Passed. |
| `py -3 -B tools/scripts/validate_agents.py --ready` | Exit **2**, with all six roles blocked as `SANDBOX_UNVERIFIED`. The command was repeated with native exit-code propagation. |
| `launch-check` | **Not independently run.** Code ends in `SANDBOX_UNVERIFIED` after its preconditions. The Developer reports a hermetic check; its real-worktree attempt did not complete the preconditions. |
| Hardening and runtime suites | **Not run by Reviewer.** They create temporary fixtures, while the handoff requires this turn to write nothing. Plan section 22 and Fixing 1 report 28 hardening tests passing with one skip and 112 runtime tests passing with two skips. |
| Reviewer before/after comparison | **Not run by Reviewer.** It is assigned to the Coordinator outside this turn. |

## Acceptance criteria

| Specification section 8 | Assessment |
| --- | --- |
| 1. Governance, contracts and validators agree on Method A and tiers | **Partial.** The inspected TOMLs and validator declare terminal Method A, supervised admission and uncertified isolation. R2-4 leaves a material governance/implementation mismatch. No TOML bypass or auto-approval flag was observed in the inspected invocation templates. |
| 2. No default launch; human admission; `--ready` closed | **Partial.** Independent `--ready` exited 2; code inspection shows no launch branch in `launch-check`. Admission bindings were strengthened, but a real launch-check precondition sequence was not independently completed. |
| 3. Detective verification exists, is tested and labelled | **Fail.** It exists and includes fail-closed enumeration handling, but R2-1 permits undetected writes and R2-4 overstates coverage. Reported tests were not independently run. |
| 4. Deterministic return and fixing flow | **Partial.** The inspected state machine counts fixing verdicts once, routes the third return to `coordinator-review`, and gives Gate replan zero returns. Tests are Developer-reported; the full suite was not independently run. |
| 5. Historical SMOKE-001 artifacts byte-identical | **Coordinator-reported, not independently verified.** Plan section 21 records matching hashes for 14 original sources and the stated worktree checks. HEAD checks alone do not establish byte identity of all worktree contents. |
| 6. Regression tests pass and skips remain visible | **Partial.** Section 22 records the passing counts and skips. Real symlink/junction handling and truncated-transcript rejection remain **NOT RUN**. |
| 7. No unauthorized integration or cleanup | **No violation observed in the inspected worktree evidence.** External Git, deployment and cleanup activity was not independently audited. |

## Plan and fixing criteria

| Requirement | Assessment |
| --- | --- |
| 18.2.1: Six role contracts, native argv, layout and Coordinator capabilities | **Partial.** Inspected contracts declare the expected terminal method, D7 routing, disabled candidate launch and uncertified isolation. Full diff inspection is limited as stated above. |
| 18.2.2–3: Roadmap and AGENTS governance, D7, return flow, capture and layout | **Partial.** D7 and the requested flow are present; R2-4 leaves the detective coverage claim inaccurate. |
| 18.2.4: Legacy agent banners only | **Pass for inspected tracked diff.** The five files show banner additions. The pre-existing Terra personal-path exception remains open. |
| 18.2.5: Operating guide and hardening pointer | **Partial.** Both are present; the guide acknowledges outside-root limitations. The authoritative Roadmap still conflicts under R2-4. |
| 18.2 validation: CLI validator and existing tests | **Coordinator/Developer-reported**, not independently rerun. |
| 18.3: State machine, v1/v2, atomic state write, one worker and return rules | **Partial.** Main transition code and atomic `save` are present. Archive creation occurs before privacy validation and is not failure-safe: R2-2. |
| 18.3: Layout, legacy reads, admission and detective checks | **Fail.** R2-1, R2-3 and R2-4 remain. `paths` and admission fixes are present. |
| 18.4: Validator contracts, D7, layout and readiness | **Partial.** Independent `--ready` exited 2. A successful validator cannot establish the behavioral properties affected by the findings. |
| 18.4: Regression, layout and hardening tests | **Coordinator/Developer-reported.** The specified suite results and skips are recorded, but the tests do not cover the remaining cases identified above. |
| 21: Fix R1–R5, F6 and F7 within the fixing allowlist | **Partial.** R2, R3, R5 and F6 are addressed as described above; R1, R4 and F7 retain material gaps. The Roadmap correction requires Coordinator action because it was outside the fixing allowlist. |
| 22: Fixing verification and preservation evidence | **Partial.** The Coordinator records passing suites, validator results and a detective check; these are not independent Reviewer executions. Preservation evidence is recorded in section 21, with the limits stated above. |

## Regressions and remaining limits

The archive behavior can create a new artifact containing data that the state privacy gate would refuse. The detective exclusion can give a false PASS for changes inside a worktree. The Task-directory identity gap can allow ambiguous reuse of an existing directory.

Plan section 6 item 7, truncated-transcript-marker rejection, remains **NOT RUN** under `HR2-C-7T`. The Coordinator’s decision preserves that status; it does not prove rejection. I do not treat that explicitly recorded sub-check alone as the reason for this return. A capture tool and its test remain an open follow-up for the user. Actual provider-session capture, real symlink/junction behavior, and real unlistable-directory behavior were not independently verified.

The legacy Terra personal path and the hardening privacy-test fixtures are recorded base exceptions. Incident `INC-3` remains part of the evidence: Step B was produced after an unintended switch to auto mode and requires the independent scrutiny and detective evidence specified in the handoff.

## Verdict

**RETURN.** Correct the detective blind spot, archive privacy and failure handling, and Task identity gap; resolve the Roadmap coverage claim through the Coordinator’s authorized process. Re-run the affected tests and return the revised diff for independent review. The recorded skips and preservation evidence must retain their stated limits.

---

## Round 3 report (verbatim capture)

# HARNESS-RUNTIME-002 - Review (round 3)

**Review outcome: RETURN.** One blocking privacy defect remains in the Fixing 2 implementation. The state tool does not reject every absolute local path as required by plan section 21, F7.

Reviewer structured-chat read-only isolation remains **UNCERTIFIED**. This was a read-only review; the Coordinator must perform the separate before/after detective comparison.

## Finding

### R3-1 — High: Single-component POSIX absolute paths bypass state privacy enforcement

**Classification: Blocking**

**Location:** `tools/scripts/harness_state.py:109–127`, `ABSOLUTE_PATH` and `text_refusal`.

The POSIX branch of the absolute-path expression requires an additional slash after the first path component. Consequently, values such as `/tmp`, `/etc` and `/` do not match. The same check protects both newly saved state and archived legacy state.

A read-only expression check returned `False` for each of those three values and `True` for a multi-component example. The existing Fixing 2 tests cover a multi-component POSIX path and a drive-letter path, but do not cover these cases.

**Impact:** An absolute local path can be written to state or copied into a new archive despite F7’s explicit requirement that the tool never write absolute local paths. This also leaves R2-2 only partially fixed.

**Recommendation:** Make the policy recognize POSIX root and single-component absolute paths as well as multi-component paths, while preserving the intended treatment of legitimate non-path text. Add state-save and legacy-archive refusal tests for those cases, including verification that a refused initialization leaves the old state and archive unchanged.

## Round 2 findings

| Finding | Round 3 assessment |
| --- | --- |
| R2-1 — `__pycache__` omission | **Addressed in inspected code.** `snapshot_tree` excludes `.git`, rather than `__pycache__`, and detective output includes enforcement and coverage labels. The runtime test file contains an unauthorized-bytecode-change regression. Tests were not independently rerun. |
| R2-2 — archive privacy and failure handling | **Partially addressed.** Archive content and new state are checked before archive creation; the code removes the new archive if the subsequent state write fails. Regression tests cover personal, multi-component POSIX and drive-letter paths. R3-1 leaves the required absolute-path policy incomplete. |
| R2-3 — unestablished Task-directory identity | **Addressed in inspected code.** Existing empty or context-only Task directories occupy their lowercased identity; absent authoritative spelling produces `TASK_IDENTITY_UNESTABLISHED`. Tests cover both directory cases, initialization and publication. |
| R2-4 — outside-root coverage claim | **Addressed in inspected Roadmap wording.** `.github/tasks/Roadmap.md:175` limits the check to inspected roots and identifies supervision and native sandboxing as separate controls. |

For the earlier findings, the inspected code retains the enumeration error handler, admission bindings, explicit layout selection, Task identity inventory, archive placement and safe dispatch-handle alphabet. R5’s capture and preservation evidence remains qualified in the reports. F7 remains incomplete under R3-1. This review did not establish a complete regression audit of every earlier finding.

## Acceptance criteria

| Specification section 8 criterion | Assessment |
| --- | --- |
| 1. Governance, contracts and validators agree on Method A and the three tiers | **Partially verified.** The inspected role contract, Roadmap and operating guide state terminal Method A, supervised admission and uncertified isolation. A complete independent comparison of every contract and validator was not established. |
| 2. No default launcher; per-Task human admission; `--ready` remains closed | **Partially verified.** The inspected guard has no launch branch and ends `launch-check` with `SANDBOX_UNVERIFIED` after preconditions. Admission checks bind the record to the Task, role, model and effort. The Coordinator reports `--ready` exit 2 in plan section 24; I could not independently run it. |
| 3. Detective verification exists, is tested and labelled | **Partially verified.** The inspected snapshot and comparison code is labelled detective and now inventories `__pycache__`; outside-root writes are explicitly excluded. The Coordinator reports passing tests, which I did not rerun. |
| 4. Deterministic return counter and fixing flow | **Inspected, tests not independently rerun.** `harness_state.py` counts fixing verdicts, assigns Gate replan zero returns and routes the third return to `coordinator-review`. |
| 5. Historical SMOKE-001 artifacts byte-identical | **Coordinator-reported, not independently verified.** Plan section 21 records matching hashes for 14 original sources and the stated worktree checks. |
| 6. Regression tests pass and skips remain visible | **Coordinator-reported, with limits.** Plan section 24 reports 28 hardening tests OK with one skip and 130 runtime tests OK with two skips. Skipped checks remain **NOT RUN**. |
| 7. No unauthorized integration or cleanup | **No violation observed in the reviewed worktree evidence.** External integration and cleanup activity was not independently audited. |

## Plan and fixing criteria

| Requirement | Assessment |
| --- | --- |
| 18.2.1: Six role contracts, native argv, layout and Coordinator capabilities | **Partially verified.** The inspected Reviewer contract and governance describe the expected terminal method and admission limits. Complete independent inspection of all six contracts was not established. |
| 18.2.2–3: Roadmap and AGENTS governance, D7, returns, capture and layout | **Partially verified.** The inspected Roadmap states D7, return handling, capture and layout; R2-4’s coverage wording is corrected. |
| 18.2.4: Legacy agent banners only | **Pass for the tracked diff.** The five legacy agent files show banner additions only. The accepted pre-existing Terra privacy exception remains open. |
| 18.2.5: Operating guide and hardening pointer | **Present in inspected content.** The guide states probe and isolation limitations; the hardening document adds a pointer. |
| 18.2 validation | **Coordinator/Developer-reported**, not independently rerun. |
| 18.3: State transitions, additive schema, atomic state write, one worker and return rules | **Partially verified.** The inspected state code implements the main transition and single-worker checks. Full behavioral validation was not independently rerun. |
| 18.3: Layout, legacy reads, admission and detective checks | **Partially verified.** The inspected fixes address the identified layout, admission and detective cases; R3-1 affects state and archive privacy. |
| 18.4: Validator contracts, D7, layout and readiness | **Partially verified.** The Coordinator reports validator success and readiness exit 2; independent readiness execution was blocked by the available Python environment. |
| 18.4: Regression and hardening tests | **Coordinator/Developer-reported.** Plan section 24 records results and skips; I did not rerun suites that create fixtures. |
| 21: First return fixes, F6 and F7 | **Partial.** The inspected code retains the targeted changes, but F7’s absolute-path requirement remains incomplete under R3-1. |
| 22: Fixing 1 verification and preservation | **Coordinator-reported**, including suite results, detective check and preservation evidence; not independently reproduced here. |
| 23: Fixing 2 criteria | **Partial.** R2-1, R2-3 and R2-4 are addressed in inspected code and wording. R2-2 remains incomplete under R3-1. |
| 24: Fixing 2 evidence | **Coordinator-reported.** The stated suite counts, privacy scan and detective comparison were not independently reproduced. |

## Commands and review limits

All commands were run from the Task worktree and were read-only.

| Command or inspection | Result |
| --- | --- |
| `Get-Content` on the supplied instructions, handoff, specification, plan, role definition, review reports, relevant skills and selected source files | The immutable context initially returned access denied; an approved read request made it available. Some combined output was truncated. |
| `git status --porcelain --untracked-files=all` | Returned the visible tracked and untracked inventory, but permission-denied warnings prevented a complete inventory of immutable context directories. |
| `git rev-parse HEAD` | Base is `9f05289f48baa8e0b387482fae95c78ed63c8c42`. |
| `git diff --stat`, selected `git diff` inspections and `git diff --cached` | Tracked changes and selected source diffs inspected; staged diff empty. Combined output truncation means a complete line-by-line review of the entire diff is **not established**. |
| `git diff --check` and `git diff --cached --check` | Passed. |
| `rg` and selected `Get-Content` inspections of guard, state, tests, Roadmap and Developer report | Produced the evidence cited above; not a substitute for a complete diff review. |
| `py -3 -B tools/scripts/validate_agents.py --ready` | **Not run:** the `py` launcher could not start. |
| `python -B tools/scripts/validate_agents.py --ready` | **Failed to start the validator:** the available Python 3.10 lacks `tomllib`; this does not establish the readiness result. |
| Read-only `python -B` regular-expression check | Demonstrated the R3-1 path-matching gap. |
| Hardening and runtime suites | **NOT RUN by Reviewer:** they create temporary fixtures, while the dispatch requires this turn to write nothing. |
| Reviewer before/after detective comparison | **NOT RUN by Reviewer:** assigned to the Coordinator outside this turn. |

The truncated-transcript-marker rejection remains **NOT RUN** under decision `HR2-C-7T`; the recorded component tests do not prove that behavior. Real symlink and junction handling, a real unreadable-directory fixture, and real provider-session capture were not independently verified. Incident `INC-3` and the accepted baseline privacy exceptions remain part of the review context.

**Verdict: RETURN.** R3-1 violates the explicit absolute-path requirement and needs correction and focused regression tests. After correction, the next review must also complete the full diff and untracked-file inspection that this turn could not establish. This is the third returned verdict; the Coordinator must follow the recorded escalation process before another worker starts.

---

## Round 4 report (verbatim capture)

# HARNESS-RUNTIME-002 - Review (round 4)

**Review outcome: RETURN.** D8 closes the specific `/`, `/tmp`, and `/etc` gap reported as R3-1, but the revised validator still accepts other valid POSIX absolute paths without a reasoned object. This is a blocking failure of the same state and archive policy.

Reviewer isolation remains **UNCERTIFIED**. The Coordinator must perform the separate before-and-after detective comparison for this turn.

## Finding

### R4-1 — High: Some POSIX absolute paths bypass D8

**Classification: Blocking**

**Location:** `tools/scripts/harness_state.py:112`, `ABSOLUTE_PATH`; `tools/scripts/harness_state.py:160`, `check_string`.

The POSIX expression only recognizes a slash followed by an ASCII letter, digit, dot, underscore, or hyphen. A valid absolute path whose first component starts with a space or a non-ASCII character is accepted without a reasoned object. An in-memory call to `text_refusal` accepted both `/ folder` and a path whose first component begins with a non-ASCII character.

Both `save` and `init_state` rely on `text_refusal`; the latter applies it to legacy archive content before writing. Consequently, these paths can pass the shared check for both new state and archived state. The check also accepted the standalone root embedded in the text `path: /`.

**Impact:** State or a newly created archive can contain an unreasoned absolute path, contrary to plan section 26. The reported tests cover the listed ASCII examples but do not establish the policy for other valid POSIX path components.

**Recommendation:** Recognize valid POSIX absolute path values independently of the ASCII character used to begin the first component, while retaining the intended treatment of relative paths and ordinary text. Add focused tests for state saves and legacy archive refusal, including unchanged old state and no new archive on refusal. Clarify and test how a standalone root embedded in prose is treated.

## Scope and prior findings

The worktree HEAD is the specified base, `9f05289f48baa8e0b387482fae95c78ed63c8c42`. The staged diff is empty. The status inventory includes authorized tracked changes, untracked implementation and report files, and immutable context snapshots. The handoff attributes the snapshots and verbatim review captures to the Orchestrator.

The Terra diff contains the earlier legacy banner and the authorized substitution of the two paths with `<LOCAL_ROOT>` and `<OPERATIONAL_ROOT>`. The Developer and Coordinator report a clean privacy scan for that file; I did not independently rerun that scan. The inspected Roadmap and operating-guide wording describes D8 and the Task evidence directory. Plan section 27 reports that the six Fixing 3 files were allowlisted and that the detective comparison passed; I did not independently reconstruct the pre-Fixing 3 inventory.

The inspected code retains the enumeration error handler, admission checks, layout option, Task identity refusal, archive prevalidation, dispatch-handle support, and detective inclusion of `__pycache__`. Roadmap wording limits detective coverage to the inspected roots. R3-1’s named examples are covered by the Developer’s reported tests, but R4-1 prevents a finding that D8 is fully implemented. R5’s capture and preservation evidence remains qualified in plan sections 21 and 22.

The full diff and all untracked artifact contents were **not completely inspected line by line**: combined command output was truncated. This is a review limit, not evidence that uninspected changes pass.

## Acceptance criteria

| Spec section 8 criterion | Assessment |
| --- | --- |
| 1. Governance, six contracts and validators agree on Method A and admission tiers | **Partially verified.** The inspected Roadmap and guide state terminal Method A, supervised admission and uncertified isolation. `--cli` passed; a complete independent comparison of every changed contract and line was not established. |
| 2. No default launch; per-Task human admission; readiness closed | **Partially verified.** `--ready` independently exited 2. The inspected `launch_check` has no launch branch and ends in a refusal after preconditions. Admission bindings are present in inspected code. A real successful-precondition launch check was not independently run. |
| 3. Detective verification exists, is tested and labelled | **Partially verified.** The inspected walker includes `__pycache__`, handles enumeration errors, and Roadmap wording limits coverage to the roots provided. Test results and the worker comparison are Coordinator-reported. |
| 4. Deterministic return counter and fixing flow | **Inspected, tests not independently run.** The event table counts fixing verdicts, gives Gate replan zero returns, and routes the third return to `coordinator-review`. |
| 5. Historical SMOKE-001 artifacts byte-identical | **Coordinator-reported, not independently reproduced.** Plan section 21 records matching hashes for 14 original sources and the stated worktree checks. |
| 6. Regression tests pass and skips are reported | **Coordinator-reported with limits.** Plan section 27 reports 139 runtime tests with two skips and 28 hardening tests with one skip. Skips are **NOT RUN**. R4-1 identifies a case absent from the reported D8 coverage. |
| 7. No unauthorized commit, push, merge, deploy or cleanup | **No violation observed in reviewed worktree evidence.** External activity was not independently audited. |

## Plan and fixing criteria

| Requirement | Assessment |
| --- | --- |
| 18.2.1: Six role contracts, native invocation, layout and Coordinator capabilities | **Partially verified.** The CLI validator passed and the Reviewer contract was inspected. A complete line-by-line review of all six contracts was not established. |
| 18.2.2: Roadmap Method A, D7, returns, capture, layout and detective check | **Partially verified.** The inspected wording covers D7, third-return escalation, zero-return Gate replan, capture and root-limited detective coverage. |
| 18.2.3: AGENTS common rules and role table | **Partially verified.** The supplied instructions state the required boundaries; the complete final diff was not independently established. |
| 18.2.4: Legacy agent banners | **Partially verified.** Terra has the banner plus the separately authorized D12 line edit. The complete set was not independently rechecked line by line. |
| 18.2.5: Operating guide and hardening pointer | **Partially verified.** The inspected guide describes tiers, native commands, probe limits, D8 and evidence location. |
| 18.2 validation | **`--cli` independently passed.** Existing suite results are Developer/Coordinator-reported. |
| 18.3: State machine, v1/v2, atomic write, one worker and returns | **Partially verified.** Main transition and privacy paths were inspected; suites were not independently run. R4-1 affects state and archive writes. |
| 18.3: Layout, legacy reads, admission and detective checks | **Partially verified.** Relevant fixes are present in inspected code; full behavioral validation relies on reported tests. |
| 18.3: No launcher; `launch-check` closed | **Code inspected.** The function has no provider-launch branch and ends with `SANDBOX_UNVERIFIED`; the real preconditions were not independently exercised. |
| 18.4: Validator fields, tier vocabulary, D7, layout and readiness | **Partially verified.** `--cli` exited 0 and `--ready` independently exited 2. |
| 18.4: Regression and hardening tests | **Coordinator-reported.** Skips remain **NOT RUN**. |
| 21: R1–R5, F6 and F7 | **Partially verified.** The targeted code and qualified preservation evidence are present. D8 supersedes F7’s earlier blanket absolute-path rule; R4-1 remains. |
| 23: R2-1 through R2-4 | **Partially verified.** The inspected code and wording address the earlier detective, identity and coverage findings. Archive prevalidation exists, but its D8 path detection remains incomplete under R4-1. |
| 26: D8 path policy and save/archive behavior | **Fail.** R3-1’s listed examples are covered by reported tests, but R4-1 demonstrates unreasoned POSIX paths that pass the validator. |
| 26: D12 Terra edit | **Inspected against base.** The requested placeholders are present; the reported privacy scan was not independently rerun. |
| 26: Roadmap and guide wording; evidence location | **Inspected.** Both describe D8 and the Task evidence directory. The full Fixing 3 scope comparison is based on the Coordinator’s section 27 record. |
| 26: Required validation and markers | **Coordinator-reported.** Section 27 records suite, validator, privacy and detective results; this Reviewer did not independently verify dispatch markers. |

## Commands and verification limits

All commands were read-only and run from the Task worktree. Access to the immutable context and several repository reads initially required an approved read request after sandbox access denial.

| Command or inspection | Result |
| --- | --- |
| `Get-Content` on the handoff, spec, plan, Reviewer contract, skills, prior review, Developer report and selected source | Completed, with some combined output truncated. |
| `git status --porcelain --untracked-files=all` | Completed with approved read access; returned tracked and untracked inventory. |
| `git rev-parse HEAD` | Returned the specified base. |
| `git diff <base> --stat`, selected diffs, and `git diff --cached` | Selected changes inspected; staged diff empty. Complete line-by-line diff inspection remains unverified. |
| `git diff --check` and `git diff --cached --check` | Passed. |
| `py -3 -B tools/scripts/validate_agents.py --cli` | Exit 0. |
| `py -3 -B tools/scripts/validate_agents.py --ready` | Exit 2; all roles reported `SANDBOX_UNVERIFIED`. |
| `py -3 -B -c` in-memory `text_refusal` checks | Confirmed R4-1. An initial output attempt failed on console encoding; a console-safe repeat completed successfully. |
| Runtime and hardening suites | **NOT RUN by Reviewer:** they create fixtures, and this dispatch requires writing nothing. |
| Actual capture, preservation comparison, and this turn’s detective comparison | **NOT RUN by Reviewer.** The latter is assigned to the Coordinator. |

Truncated-transcript-marker rejection remains **NOT RUN** under `HR2-C-7T` and D11; CLI maps are help inventories and do not prove capture rejection. Real symlink and junction handling and a real unreadable-directory fixture were not independently verified. D9 closes INC-3. The hardening privacy-test fixtures retain the recorded baseline exception.

**Verdict: RETURN.** R4-1 is blocking because D8 requires absolute paths to be reasoned in both state and archives. Correct the detection and add focused save and archive regressions, then complete the full diff and untracked-file review. This verdict does not authorize integration.

---

## Round 5 report (verbatim capture)

# HARNESS-RUNTIME-002 - Review (round 5)

**Review outcome: RETURN.** The structural check resolves the named R4-1 cases, but it also rejects some values that section 29’s rule permits. That affects both state saves and legacy archives.

The Reviewer’s structured-chat read-only property remains **UNCERTIFIED**. This was a read-only review; the Coordinator must perform the separate before-and-after detective comparison.

## Finding

### R5-1 — Medium, blocking: The structural rule rejects values outside its specified path forms

**Location:** `tools/scripts/harness_state.py`, `check_node` and `check_string`, approximately lines 164–185; `tools/scripts/test_harness_runtime.py`, approximately lines 1495–1500.

The approved rule identifies an absolute path from the beginning of a JSON string value and allows it as the `absolute_path` value of an object that also contains a non-empty string `reason`. The implementation adds two restrictions:

- It requires the containing object to have **exactly** those two keys. An otherwise valid reasoned object with an additional metadata field is refused.
- It applies the path test to the percent-decoded value as well as the JSON string value. A value beginning with an encoded slash therefore receives an absolute-path refusal even though its JSON string does not begin with any of the specified forms. The Fixing 4 report explicitly records this as an addition beyond section 29.

**Impact:** Valid state data and completed legacy state can be refused during save or initialization, contrary to the authorized structural rule and its stated treatment of relative values and identifiers. The privacy scan remains a separate check.

**Recommendation:** Apply the section 29 test to the JSON string value as specified, and permit a valid reasoned object to contain additional fields while continuing to check those other values. Add focused save and archive tests for both cases, preserving the existing personal-path and secret refusals.

## R4-1 and regression assessment

The inspected `is_absolute_path` implementation checks the start of each value, so it covers the former space and non-ASCII first-component gaps. The tests include those cases for saves and legacy archives, reasoned acceptance, refusal diagnostics, and preservation after refusal. The section 29 change intentionally permits prose that merely contains a slash.

The Roadmap and operating guide describe the structural check, and the Developer reports one added sentence in each. The Coordinator’s section 31 record reports five Fixing 4 files, all within the allowlist. I did not independently establish the complete earlier-to-later text comparison.

The inspected transition table counts Reviewer, QA and Gate fixing returns, sends the third return to `coordinator-review`, and assigns zero returns to Gate replan. The inspected snapshot code includes `__pycache__`, fails closed on enumeration errors, and labels its coverage as limited to the inspected root. No regression was identified in those inspected portions.

## Acceptance criteria

| Criterion | Assessment and evidence |
| --- | --- |
| Spec 8.1: Method A and admission tiers | **Partially verified.** The inspected role contracts and guide describe terminal Method A, per-Task supervised admission and `UNCERTIFIED` isolation. Full independent comparison of every changed line was not completed. |
| Spec 8.2: No default launch; readiness closed | **Partially verified.** `harness_guard.py` has no launch branch and ends `launch_check` with `SANDBOX_UNVERIFIED`. The Developer and Coordinator report `--cli` exit 0 and `--ready` exit 2; I did not rerun them. The reported real launch check stopped earlier at `CONTEXT_BUSY`. |
| Spec 8.3: Detective verification | **Partially verified.** The inspected implementation labels the check detective, includes bytecode directories and fails on enumeration errors. Coordinator-reported tests and worker comparisons were not independently reproduced. |
| Spec 8.4: Return counter and fixing flow | **Inspected; behavioral tests not independently run.** The event table contains the required count, escalation and Gate replan behavior. |
| Spec 8.5: SMOKE-001 preservation | **Coordinator-reported.** Plan sections 21 and 22 record that 14 original sources matched the archive manifest, the historical worktree and original checkout retained their recorded heads, and probe worktrees were untouched apart from fixtures. I did not reproduce the comparison. |
| Spec 8.6: Regression tests and skips | **Coordinator- and Developer-reported.** The runtime suite reported 150 tests, OK with two skips; the hardening suite reported 28 tests, OK with one skip. Skipped checks are **NOT RUN**. |
| Spec 8.7: Human authorization for integration actions | **No violation observed in the inspected worktree evidence.** External actions were not independently audited. |
| Plan 18.2: Contracts, governance, legacy banners and operating guide | **Partially verified.** The six invocation diffs, D7 routing, legacy banners and authorized Terra placeholder edit were inspected. The TOML invocation templates contain no bypass or auto-approval flags. |
| Plan 18.3: State, layout, admission and detective tooling | **Partially verified; R5-1 blocks the path-policy portion.** The state and guard code were inspected selectively; the complete behavioral suite was not rerun. |
| Plan 18.4: Validators and tests | **Reported, not independently rerun.** The Developer reports the required validator exit codes and test results. |
| Plan 21 and 22: First-return fixes and preservation evidence | **Partially verified.** Enumeration failure handling, admission code and Coordinator preservation evidence are present. Capture and preservation claims remain qualified as recorded. |
| Plan 23: Second-return fixes | **Partially verified.** The inspected walker includes bytecode directories, and the documentation limits detective coverage to supplied roots. Archive prevalidation is present; R5-1 affects its policy. |
| Plan 26: D8, D9–D14 | **Partially verified.** D9 records INC-3 as closed; D10 leaves Gate replan at zero returns; the Terra placeholder edit and evidence-location wording are present. R5-1 affects D8. |
| Plan 29 and 31: Structural rule and Fixing 4 evidence | **Not satisfied: R5-1.** R4-1’s named path cases are addressed, but the implementation adds restrictions beyond the specified rule. Section 31 reports the allowed-file detective check and validation outcomes. |

## Commands and verification limits

All repository commands were read-only and run from the Task worktree.

| Command or inspection | Result |
| --- | --- |
| `Get-Content` on immutable handoff, spec and plan | Initially denied by the sandbox; completed after approved read access. Some combined output was truncated, and the relevant plan sections were subsequently read separately. |
| Reviewer contract, required review-gate and code-quality skills, prior review, Developer report, questions file, selected source and tests | Read or inspected. |
| `git status --porcelain --untracked-files=all` | Returned the changed and untracked inventory, with permission warnings for immutable context directories. |
| `git rev-parse HEAD` | Matched the handoff’s base commit. |
| `git diff` against the base, staged diff and selected file inspections | Inventory and selected changes inspected; staged diff was empty. A complete line-by-line review of all tracked and untracked content was **not established**, partly because combined output was truncated. Immutable context snapshots and verbatim review captures are attributed to the Orchestrator. |
| `git diff --check` and `git diff --cached --check` | Both exited 0. |
| In-memory Python path check | **Not completed:** the initial process launch was denied; the approved retry failed with a quoting syntax error. R5-1 is based on the inspected code and Developer report. |
| Runtime and hardening suites | **NOT RUN by Reviewer:** they create temporary fixtures, while this handoff requires writing nothing. |
| Validator flags, actual capture, preservation comparison and this turn’s detective comparison | **NOT RUN by Reviewer.** Results above are attributed to the Developer or Coordinator. |

The truncated-transcript-marker rejection remains **NOT RUN** under `HR2-C-7T`; the CLI maps are help inventories and do not demonstrate capture rejection. The symlink and junction fixture checks remain **NOT RUN** on the reported host. The privacy-test fixtures in `tools/scripts/test_harness_hardening.py` retain the recorded base exception.

**Verdict: RETURN.** R5-1 is blocking because the implementation adds refusal conditions to the user-authorized structural rule. The Coordinator should address the finding and the incomplete independent diff inspection under the recorded return and human-continuation process. This verdict does not authorize integration.

---

## Round 6 report (verbatim capture)

# HARNESS-RUNTIME-002 - Review (round 6)

**Review outcome: RETURN.** Decision D16 closes R5-1 by explicitly accepting the implementation’s two stricter path-policy rules. One required capture test remains unimplemented and NOT RUN. The full Task diff and all untracked files were not independently inspected line by line, so this review also cannot establish that the entire change is ready.

The Reviewer’s structured-chat read-only property remains **UNCERTIFIED**. The Coordinator must perform the separate detective comparison for this turn.

## Finding

### R6-1 — Medium, blocking: Required truncation-marker rejection is unimplemented

**Location:** `tools/scripts/test_harness_runtime.py`; `.github/tasks/task-HARNESS-RUNTIME-002-questions.md`, HR2-C-7T; plan section 6, item 7.

The required capture test for rejecting a truncated transcript is skipped, and the questions file states that no capture tool implements the check. Plan decision D11 records that the CLI maps are help inventories and that the check remains NOT RUN; it does not establish that the acceptance criterion was waived.

**Impact:** The regression criterion requiring the capture checks to pass is not satisfied. The documented session-record hash procedure is an important control, but the requested truncation-marker rejection has not been demonstrated.

**Recommendation:** The Coordinator should resolve HR2-C-7T with the human: obtain authorization for the necessary implementation and test, or an explicit amendment to the acceptance criterion and a documented follow-up. Do not report the skipped test as passing.

## R5-1 and step H

R5-1 is **closed by D16**, not by a code change. Spec section 12 and plan section 33 now require the exact two-key reasoned object and checking both raw and percent-decoded values. The inspected state implementation applies those rules. The existing runtime tests cover extra-key refusal and encoded-path refusal and acceptance in the reasoned context.

The current Roadmap and operating-guide wording describes both rules and the public-repository rationale. The appended Fixing 5 report identifies the same changes. Plan section 34 records the Coordinator’s detective comparison: three changed files, all within step H’s allowlist, with `harness_state.py` unchanged. I did not independently reconstruct the pre-step-H snapshot, so that unchanged-file conclusion relies on the Coordinator’s evidence.

No additional regression was identified in the selectively inspected transition table, guard, role contracts, path-policy code or documentation. That is not a complete line-by-line review of the full diff.

## Acceptance criteria and evidence

| Criterion | Assessment |
| --- | --- |
| Spec 8.1 — Method A, contracts and admission tiers | **Partially verified.** The inspected contracts and guide state terminal Method A, per-Task supervised admission and `UNCERTIFIED` isolation. The CLI validator passed. The entire diff was not independently compared line by line. |
| Spec 8.2 — No default launch; readiness closed | **Partially verified.** The inspected `launch_check` ends in `SANDBOX_UNVERIFIED` and has no provider-launch branch. The readiness validator reported all roles blocked. A successful-precondition launch check was not independently run. |
| Spec 8.3 — Detective verification | **Partially verified.** The inspected implementation labels the check detective, includes bytecode directories and fails on enumeration errors. Coverage is limited to inspected roots. Worker comparisons and test results are Coordinator-reported. |
| Spec 8.4 — Returns and fixing flow | **Code inspected.** The transition table counts fixing returns, directs the third return to `coordinator-review`, and gives Gate replan zero returns. Behavioral tests were not independently run. |
| Spec 8.5 — Historical SMOKE-001 preservation | **Coordinator-reported.** Plan sections 21 and 22 record matching hashes for 14 original sources and qualified worktree preservation evidence. I did not reproduce those comparisons. |
| Spec 8.6 — Regression tests and skips | **Not fully satisfied.** Plan section 34 reports 150 runtime tests, with 149 passing and one skipped, and 28 hardening tests passing without skips. The Coordinator reports both symlink fixtures now run and pass. HR2-C-7T remains NOT RUN; see R6-1. |
| Spec 8.7 — Separate authorization for integration | **No violation observed in inspected worktree evidence.** External actions were not independently audited. |
| Spec 12 and plan 33 — D16 path policy | **Inspected.** Implementation, existing tests and current documentation match the two accepted strictness rules. |
| Plan 18.2 — Contracts, governance, legacy guidance and operating guide | **Partially verified.** Selected diffs and documentation were inspected; the full diff was not independently established. The inspected invocation templates contain no bypass or auto-approval flags. |
| Plan 18.3 — State, layout, admission and detective tooling | **Partially verified.** Selected state and guard paths were inspected; behavioral results rely on Developer and Coordinator evidence. |
| Plan 18.4 — Validator and tests | **Partially verified.** `--cli` passed independently; readiness reported blocked. Suites were not rerun by this Reviewer. HR2-C-7T remains NOT RUN. |
| Plan 21 and 22 — Earlier fixes and preservation | **Partially verified.** Selected guard changes and the Coordinator’s qualified preservation record were inspected; the preservation comparison was not reproduced. |
| Plan 23 — Second-return fixes | **Partially verified.** The walker includes bytecode and the documentation limits detective coverage to inspected roots. Full behavioral validation was not reproduced. |
| Plan 26 — D8 and D9–D14 | **Partially verified.** D16 amends the path policy; INC-3 is recorded as closed; the Terra placeholder edit and evidence location were inspected. |
| Plan 29 — Structural path rule | **Inspected as amended by D16.** The implementation checks string values structurally and the privacy check remains separate. |
| Plan 33–34 — Fixing 5 scope and evidence | **Coordinator-reported and selectively inspected.** Current wording and report match D16. The pre-step-H inventory and hashes were not independently reconstructed. |

## Commands and verification limits

All commands were read-only and run from the Task worktree.

| Command or inspection | Result |
| --- | --- |
| `Get-Content` on immutable handoff, spec and plan | Initially denied; completed with approved read access. Combined output was truncated, and selected sections were inspected separately. |
| Reviewer contract, required skills, Roadmap, prior review, Developer report, questions file and selected source/tests | Inspected. Some combined output was truncated. |
| `git status --porcelain --untracked-files=all` | Completed with approved read access. Immutable context snapshots and verbatim review captures are attributed to the Orchestrator. |
| `git rev-parse HEAD` | Matched the handoff’s base commit. |
| `git diff` against the base and selected file diffs; `git diff --cached --stat` | Selected changes inspected; staged stat empty. Complete line-by-line review of the tracked diff and untracked contents was **not established**. |
| `git diff --check` and `git diff --cached --check` | Both passed. |
| `py -3 -B tools/scripts/validate_agents.py --cli` | Passed with approved read access. |
| `py -3 -B tools/scripts/validate_agents.py --ready` | Reported all roles `SANDBOX_UNVERIFIED` and described readiness as fail-closed. The shell wrapper returned 1, so I do not independently assert native exit code 2; the Coordinator reports exit 2. |
| Runtime and hardening suites | **NOT RUN by Reviewer:** they create fixtures, and this dispatch requires writing nothing. |
| Actual capture, preservation comparison and this turn’s detective comparison | **NOT RUN by Reviewer.** The last comparison belongs to the Coordinator. |

The privacy-test fixtures in `tools/scripts/test_harness_hardening.py` retain the recorded baseline exception. The step H privacy and write checks are Coordinator-reported; I did not independently rerun them. No integration action is authorized by this review.

**Verdict: RETURN.** R6-1 is blocking because a required capture rejection check remains unimplemented and unverified without an explicit acceptance-criteria amendment. The Coordinator should also ensure the complete diff and untracked-file review is finished before relying on a subsequent PASS.

## Round 7 report (verbatim capture)

# HARNESS-RUNTIME-002 - Review (round 7)

**No new blocking or non-blocking findings were identified in the material reviewed.** R5-1 is closed by D16, and R6-1 is closed by the D17 acceptance-criteria amendment. HR2-C-7T remains **NOT RUN**; it is not a passing test.

The Reviewer’s structured-chat read-only property remains **UNCERTIFIED**. The write check is detective and covers only the inspected roots. The Coordinator must perform the separate detective comparison for this review turn.

## Scope and coverage

The Task worktree is on `chore/harness-runtime-002` at base `9f05289f48baa8e0b387482fae95c78ed63c8c42`. I inspected the tracked diff against that base in bounded sections: the guard, validator, Roadmap, six role TOMLs, state template, hardening test, AGENTS.md, hardening document and five legacy agent files. The staged diff was empty; because HEAD equals the base, the reviewed base diff corresponds to the unstaged tracked changes.

I read the untracked `tools/scripts/harness_state.py`, `tools/scripts/test_harness_runtime.py`, `docs/harness/orca-native.md` and questions file. I read the Developer report and review-file headings, Fixing 5 and Fixing 6, and the round 6 review. Earlier report sections were reviewed in earlier rounds; I did **not** reread them in full this round.

I read the current immutable handoff and specification, the current manifest, plan sections 33–37 and selected earlier implementation, fixing and preservation criteria. For each of the 15 older context revisions, I compared the three snapshot files with the hashes in its manifest; all matched. **I did not read those older snapshots line by line.** This is a coverage gap against the original full-re-review handoff, disclosed under the Coordinator’s continuation instruction. Matching a manifest establishes consistency with that manifest, not independent authenticity of its contents. Immutable context snapshots and verbatim review captures are attributed to the Orchestrator.

## Review observations

- **R5-1:** D16 explicitly adopts the exact two-key reasoned object and the raw and percent-decoded path checks. `harness_state.py` implements those rules, and the runtime tests cover extra-key refusal and encoded-path refusal and acceptance in the reasoned object.
- **R6-1:** Spec section 13 and plan section 36 accept HR2-C-7T as NOT RUN for this Task. The documented capture procedure requires a session-record hash comparison and privacy leak block. The truncation-marker rejection test remains visibly skipped; a follow-up Task is to build the capture tool and its test. The fixture tests exercise hash and privacy components, not a complete production capture tool.
- **Step I:** The final documents contain the D17 Roadmap sentence, the guide’s O5 and capture references, the questions resolution and the Fixing 6 report. The Refresh paragraph in `docs/harness/hardening.md` follows the intact discovery list. Plan section 37 records a passing detective comparison for the five-file allowlist and the placement correction; the conclusion that the state tool, guard, validators and tests were unchanged during step I relies on that Coordinator evidence.
- **Prior regressions:** The inspected implementation and tests address fail-closed snapshot enumeration, admission bindings, Task-layout path validation, case-collision handling, archive prevalidation, bytecode inventory, and the amended structural path policy. No additional regression was identified in the reviewed material.
- **Preservation:** Plan sections 21–22 record the Coordinator’s comparison of 14 SMOKE-001 sources with archive hashes and qualified worktree preservation evidence. I did not reproduce that comparison. D9 records INC-3 as closed.
- The personal-path and secret test fixtures in `tools/scripts/test_harness_hardening.py` remain the recorded base fixtures.

## Commands and results

All repository inspection was read-only. Python suites used `-B` and disposable temporary fixtures. Initial sandbox attempts could not start Python; approved retries completed.

| Command or check | Result |
| --- | --- |
| `git status --porcelain --untracked-files=all` | Approved read-only retry returned the full inventory after the initial run reported inaccessible context directories. |
| `git rev-parse HEAD`, `git branch --show-current` | Matched the handoff’s base and Task branch. |
| `git diff` against the base, in bounded file sections; `git diff --cached` | Tracked diff inspected; staged diff empty. |
| `git diff --check`; `git diff --cached --check` | Both exited 0. |
| Manifest `Get-FileHash` comparisons | All three listed snapshot files matched each of the 16 manifests. |
| `py -3 -B -m unittest test_harness_runtime` from `tools/scripts` | Exit 0; 150 tests, **2 skipped**. |
| `py -3 -B -m unittest test_harness_hardening` from `tools/scripts` | Exit 0; 28 tests, **1 skipped**. |
| `py -3 -B validate_agents.py --cli` | Exit 0; reported Claude Code 2.1.346, Codex 0.177.4 and agy 1.5.30 help and valid role contracts. |
| `py -3 -B validate_agents.py --ready` | Native exit 2; all six roles reported blocked as unverified. |
| `launch-check` | Not independently executed. The inspected guard has no provider-launch branch and ends in `SANDBOX_UNVERIFIED`. |

The runtime skips are HR2-C-7T and the host-dependent real symlink fixture. The hardening skip is its host-dependent symlink fixture. These three checks are **NOT RUN**. The Coordinator’s plan section 37 corrects the earlier section 34 skip account.

## Acceptance criteria

| Criterion | Assessment |
| --- | --- |
| Spec 8.1; plan 18.2 and 18.4 — contracts, governance, tiers and validator | Inspected contracts, documentation and passing CLI validation agree on Method A, per-Task supervised admission and uncertified isolation. The inspected invocation templates contain no bypass or auto-approval flags. D7 routing is documented. |
| Spec 8.2 — no default launch and fail-closed readiness | `--ready` independently exited 2. Guard code retains a closed launch path; `launch-check` was not independently executed. |
| Spec 8.3; plan 18.3, 21 and 23 — detective verification | Implementation and tests cover enumeration errors, bytecode inventory and labelled output. The check does not prevent writes or cover files outside its inspected roots. Step I’s comparison is Coordinator-reported. |
| Spec 8.4; plan 18.3 and 26 — return and fixing flow | State code and passing runtime tests cover one count per verdict, the third-return escalation, human continuation, zero returns for Gate replan and Reviewer before QA after fixing. |
| Spec 8.5; plan 21–22 — historical preservation | Coordinator-reported hash and worktree evidence; not independently reproduced in this review. |
| Spec 8.6; plan 18.4 — regression tests and skips | Both suites completed successfully with the three skips identified above. HR2-C-7T is accepted as NOT RUN by D17; neither symlink skip is reported as passing. |
| Spec 8.7 — separate integration authorization | No violation observed in reviewed repository material. External integration or deployment activity was not independently audited. |
| Spec 12; plan 26, 29 and 33 — D8/D15 path policy as amended by D16 | Code, documentation and tests inspected; R5-1 closed by the recorded amendment. |
| Spec 13; plan 36–37 — D17 and documentation step | R6-1 closed by the recorded amendment. Final content matches the stated documentation changes; step-specific file scope and unchanged-code evidence rely on the Coordinator’s detective comparison. |

The old snapshot content and earlier report sections remain the stated review-coverage limits. Actual provider isolation, complete report delivery, and a production capture tool were not certified by these checks.

**Verdict: PASS**, for the reviewed implementation and the amended criteria, with the coverage and NOT RUN limits above. This technical verdict does not authorize a commit, push, merge, deployment or cleanup.