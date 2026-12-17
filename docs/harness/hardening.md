# Post-SMOKE-001 harness hardening

Status: **BLOCKED for real worker execution**. Static tests cannot certify a provider sandbox.
This document supersedes launch/readiness claims in the historical migration preflight.

Method A (Orca native orchestration) is now the execution method for real Task work: workers run as Orca terminal TUIs under per-Task supervised admission (`SUPERVISED_FUNCTIONAL`, isolation `UNCERTIFIED`). The operating guide, command table and probe findings are in [the Orca native guide](orca-native.md). The launch blocker and the requirements below still stand: the guard launches nothing and `--ready` exits 2.

## Launcher and permissions (INC-1)

The sole supported repository entry point is the preflight in
[the guard](../../tools/scripts/harness_guard.py). It currently launches **nothing** and
returns exit 2 / BLOCKED. There is no verified adapter. TOML candidate arrays are
disabled examples, not runnable support claims; the direct Orchestrator template is
unsupported because Codex exec has no live human permission channel. Reviewer uses
the same unsupported exec transport even though its candidate requests read-only.

Local discovery on 2026-12-08 found Orca **1.4.297**, Claude **2.1.337**, Codex
**0.174.0**, agy **1.5.25**. Orca 1.4.291 was the migration baseline, not the installed
build tested here. No installation or global policy was changed.

- Orca worker-start completed SMOKE-001 but follows the user's Chat/CLI settings.
  Its installed help exposes model/effort, workspace, lifecycle and session handles,
  not role write allowlists, sandbox selection or a human approval routing policy.
  The repository TOMLs are not consumed as native permission enforcement.
- Codex main help offers on-request approvals and read-only/workspace-write sandbox
  modes. The SMOKE-001 direct exec result explicitly rejected escalation without a
  human channel (orchestrator_helper_exit_nonzero). No retry with weaker policy.
- Claude print/manual/host prompts require a real host implementation; listing the
  flags proves neither human delivery nor the role's effective writable roots.
- agy describes --sandbox as terminal restrictions; --add-dir adds workspace scope.
  Neither flag proves QA/Gate cannot edit code or state. A mode named plan is not a
  substitute for demonstrated restrictions.
- A local attempt to inspect a platform sandbox alias was interpreted by Codex as a
  sandbox command and failed with CreateRestrictedToken 87. It supplies no working
  adapter or human-channel evidence. No provider inference was executed in hardening.

**Refresh 2026-12-14.** The installed and mapped versions are now Orca **1.4.310**, Claude Code **2.1.346**, Codex **0.177.4** and agy **1.5.30** (user-registered CLI maps; decision D17). The 2026-12-08 discovery text above stays as history and its versions are not rewritten. The three new flags in the maps, Claude `--allow-account-switch` and Codex `--cloud` and `--env`, are not used or approved by HARNESS-RUNTIME-002 and are not added to any TOML.

Before a future adapter can be enabled, implement and independently demonstrate,
in disposable fixtures, all of: exact provider/model/effort, resolved effective
policy and roots, Reviewer write denial through every exposed file/shell/MCP tool,
QA/Gate report/evidence-only writes, Orchestrator control-artifact-only writes,
outside-root and state denial, no inherited automatic permissions, one turn/slot,
and actual permission delivery to a person. A pending permission must stop with no
approval, no timeout acceptance, no execution until the person answers. Test denial
and cancellation; a prompt alone or a self-authored JSON attestation is insufficient.
Then test with the real provider session and capture session-bound effective policy.
No bypass/full-auto/automatic review flags or model substitutions are permitted.

The guard deliberately has no --approved switch, attestation file, worker subprocess,
or fallback. It blocks even with valid inputs. It cannot stop an operator manually
running another executable outside this entry point: repository checks are not an OS
sandbox. Do not describe the guard as proving isolation. QA remains Gemini 4 Neon low;
Gate remains Gemini 4 Hydrogen low.

## Handoffs and paths (INC-2)

Paths in artifacts are relative to an explicitly identified receiving worktree:
use worktree identifiers control/task, branch, base SHA, and root placeholders in
documents. Absolute local roots are command arguments only, not report contents.

Use artifact(task, kind[, suffix]) to construct names and the paths command to
validate existence, Task ownership and content before any future dispatch:

~~~powershell
py -3 tools/scripts/harness_guard.py paths --root <TASK_WORKTREE> --task TASK-ID --path .github/tasks/evidence/task-TASK-ID-qa-checks.log
~~~

The CLI verifies exact Git worktree roots and shared repository identity for context operations. The paths command emits the receiving branch/HEAD, normalized forward-slash paths and SHA-256 values. A missing
.github/tasks/ prefix, sibling-worktree path, traversal, drive/UNC path, percent
encoding, Windows device/stream/trailing-dot alias, symlink/junction or nonexistent
file is rejected. No existence check is skipped for evidence. Reports must be UTF-8.
The receiver must revalidate hashes immediately before use; no shell concatenation.
The historical SMOKE-001 path error is covered by an explicit regression test.

Evidence ownership uses a closed registry of exact filenames per Task, constructed
from the literal suffixes qa-checks.log and cli.json. No wildcard or filename prefix
establishes ownership. The suffix vocabulary must remain unique under case-folding,
and no suffix may end with a hyphen followed by another registered suffix: that would
reintroduce a Task boundary ambiguity. Regression tests enforce this invariant.
Unregistered legacy names fail closed with TASK_ARTIFACT_UNREGISTERED; adding a new
suffix requires an explicit reviewed code/contract change. Caller-supplied directories,
JSON ownership fields and local manifests cannot extend the registry.
The historical task-SMOKE-001-HAPPY-PATH-qa-checks.log spelling remains supported;
compatibility is tested in a disposable fixture without rewriting its evidence.
Every existing path component must match the on-disk spelling exactly, rejecting
case aliases even on Windows. Backslash input still normalizes to forward slashes.

## Privacy and reports

Use [the privacy module](../../tools/scripts/harness_privacy.py) for new captures.
CLI map discovery now uses this gate; existing maps are never regenerated by validation.
Scan explicitly selected new reports and logs before versioning:

~~~powershell
py -3 tools/scripts/harness_guard.py scan --root <CONTROL_WORKTREE> --path <REPOSITORY-RELATIVE-REPORT-PATH>
~~~

The scanner reports categories without echoing secrets. It detects generic Windows,
POSIX and UNC home paths (including JSON/percent encoding), common provider tokens,
credential assignments, private key headers, JWTs and URL credentials. It permits
relative references and placeholders. This is a conservative heuristic, not a claim
to recognize every possible secret or sensitive business fact; inspect new artifacts.

Reviewer output must be checked before canonical verbatim capture. If it leaks,
block capture and ask Reviewer for a clean replacement: do not silently edit authored
review text and call it verbatim. Other captures may be explicitly sanitized; record
that transformation. Historical SMOKE-001 Gate/handoff/state include personal paths;
they are **not sanitized** and must not be included in a new commit. They remain
unchanged for inspection. No historical evidence is rewritten by this correction.

## Context authority, snapshots and ownership

Canonical spec/plan/handoff live only under .github/tasks/ in the **control** worktree.
Coordinator owns spec/plan; Orchestrator owns handoff and all replication. Only
Orchestrator may append state events or atomically replace the single control
state.json. This utility never writes state, creates another state file or changes
returns. Role strings validate protocol ownership; they do not authenticate a process.

1. With no worker active, the owner publishes canonical content with context-publish.
   Supply the current file SHA-256 (or absent for a new artifact). A mismatch blocks.
   Publication shares the exclusive context lock with synchronization, fsyncs a unique
   temporary sibling, then atomically replaces only the owner artifact. Do not edit
   canonical context concurrently through another editor that ignores the lock.
2. context-revision hashes all three canonical byte streams, owners, paths and Task
   ID. Any change, including plan-only changes, produces a different revision.
3. Orchestrator uses context-sync with that exact expected revision. It locks control
   and Task, checks active_worker, copies into a unique temporary directory, rechecks
   the source and publishes an immutable revision directory. Existing content is never
   overwritten. A partial copy is not a ready snapshot; manifest.json publishes last.
4. Task snapshots reside at .github/tasks/context/task-TASK-ID/REVISION/. They contain
   spec.md, plan.md, handoff.md and manifest.json, never state.json. The original
   task-TASK-ID-plan.md copies are legacy and must not be used by a new handoff.
5. context-check and launch-check compare manifest and every file hash to current
   control authority. Missing, modified or stale snapshots block before dispatch.
   A new control revision requires a fresh snapshot and handoff. Both roots must be
   the explicitly designated control/Task worktrees; never infer sibling roots.
6. Record revision, source/receiving worktree IDs, incident/decision and hashes in the
   Orchestrator's next atomic state.events update. CLI mutation results provide event
   payloads for faithful capture, not an independent mutable event/state store.
   A busy lock blocks: inspect owner/process before manual recovery; never auto-remove.

~~~powershell
py -3 tools/scripts/harness_guard.py context-publish --control <CONTROL_WORKTREE> --task TASK-ID --kind plan --role coordinator --input <CLEAN_PLAN_FILE> --expected-sha256 <CURRENT_PLAN_SHA256>
py -3 tools/scripts/harness_guard.py context-revision --control <CONTROL_WORKTREE> --task TASK-ID
py -3 tools/scripts/harness_guard.py context-sync --control <CONTROL_WORKTREE> --task-root <TASK_WORKTREE> --task TASK-ID --role orchestrator --revision <REVISION>
py -3 tools/scripts/harness_guard.py context-check --control <CONTROL_WORKTREE> --task-root <TASK_WORKTREE> --task TASK-ID --revision <REVISION>
py -3 tools/scripts/harness_guard.py launch-check --control <CONTROL_WORKTREE> --task-root <TASK_WORKTREE> --task TASK-ID --role reviewer --revision <REVISION> --path .github/tasks/task-TASK-ID-dev-report.md
~~~

These are future-Task procedures, **not instructions to synchronize SMOKE-001 now**.
That worktree and the four preexisting control artifacts remain frozen in hardening.
No SMOKE-002 is started. Before SMOKE-002, resolve the launcher blocker, obtain the
separate Task authorization, publish current context and prove the negative permission
cases. The historical happy-path PASS remains historical, not a sandbox certification.

## Validation

Python 3.12+; existing validator also requires PyYAML. No new dependencies.

~~~powershell
py -3 -m unittest discover -s tools/scripts -p test_harness_hardening.py -v
py -3 tools/scripts/validate_agents.py --cli
py -3 tools/scripts/validate_agents.py --cli --ready
git diff --check
~~~

Static/CLI checks can pass while --ready must exit 2 / BLOCKED until a verified
adapter exists. The executed checks and limits were recorded in the HARNESS-HARDENING report, which the user removed in commit `ed18108`; that report is not restored.
