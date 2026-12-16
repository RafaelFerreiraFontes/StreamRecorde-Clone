# HARNESS-RUNTIME-001 investigation — 2026-12-08

Outcome: **BLOCKED** before worker dispatch. This is a direct user-authorized
desktop investigation, not an independent Reviewer or Gate verdict. The requested
dual runtime adapter is **not implemented or certified**. No runtime code, role
TOML, governance, live state, global settings or operational installation was changed.

## Phase gates

| Phase | Result | Evidence / gate consequence |
| --- | --- | --- |
| 0 — preflight | PASS with environment limitations | Exact branches, HEADs, origin, worktree inventory, clean initial indexes and tracked diffs verified; hashes captured. Node requirement satisfied. Missing lint tools do not block historical document archiving; they remain blocked checks. |
| 1 — existing artifacts | PASS | Existing hardening commit retained; safe historical SMOKE-001 archive committed locally. No originals rewritten. |
| 2 — HARNESS-RUNTIME-001 | BLOCKED | Native Codex isolation probe fails before the fixture command starts. Session-bound role restrictions and real human permission acceptance/denial/cancellation remain unproven in both methods. |
| 3 — SMOKE-002 | BLOCKED / NOT STARTED | Phase 2 gate failed. No new worktree, worker, faults, return increments, state transitions or simulated results. |

## Local environment and original checkout

- Node: `v25.9.0`, executable `C:\nvm4w\nodejs\node.exe`; `nvm current` also reports `v25.9.0`.
- pnpm: `11.25.0`; Python selected by `py -3`: `3.13.9`.
- Versions were checked in both the current restricted terminal and a newly started
  host-user shell. The restricted shell could not run the WindowsApps `py` alias;
  the existing native Python 3.13 executable worked. No installation was performed.
- Orca `1.4.297`; Claude `2.1.337`; Codex `0.174.0`; agy `1.5.25`.
- Origin in both worktrees: `https://github.com/RafaelFerreiraFontes/StreamRecorde-Clone.git`.
- Original checkout remains on `master`, HEAD `73b144b268965b76012e2258f5b888492aae5274`,
  with no reported changes. All 230 inventoried original-checkout file hashes match.
- Initial Git ownership refusal in the restricted shell was handled with per-command
  `safe.directory` for read-only queries. No global Git configuration was changed.
- Initial Orca metadata access denial in the restricted shell was resolved by a
  host-user read-only query. Orca was already running and reachable; it was not restarted.

## Phase 1 commits and archive scope

Control worktree: `chore/orca-multiagent-workflow`, existing commit
`9f05289f48baa8e0b387482fae95c78ed63c8c42`. Already committed; no additional
historical commit necessary. The hardening commit was not duplicated.

SMOKE-001 worktree: `test/orca-smoke-001-happy-path`, new local commit
`d959003288f6ac2325a144e685a30639db1837ee`, parent
`56862e398dbee8fa30708d4458a89bc209a1d862`.
Message: `test(harness): record Orca happy-path smoke evidence`.

The exact 17-path allowlist included:

- `experiments/orca-smoke/proof.txt` (original exact 14 bytes);
- `docs/harness/history/smoke-001/README.md` and `manifest.json`;
- eight inert archive copies under `docs/harness/history/smoke-001/sources/`:
  the seven Task documents and original QA evidence log;
- six inert CLI map copies under `docs/harness/history/smoke-001/cli-map/`.

Only the exact private worktree roots in archive copies of Gate, handoff and spec
were replaced by placeholders. Developer, Reviewer, QA, plan and QA log copies
are byte-identical. The Reviewer output was not silently edited. CLI map copies
normalize CRLF to LF and remove trailing blank lines; originals remain untouched.
Source/archive SHA-256 values and the complete 260-file SMOKE-001 source inventory
are in the committed manifest. This archive does not promote stale Task context,
historical approvals or indirect Gate claims to current runtime authority.

Initial staging of original maps failed `git diff --cached --check` on three
trailing-blank-line findings. Only this session's staged paths were unstaged.
New archive copies resolved the issue; original maps were neither edited nor deleted.
Final staged bytes were compared with the reviewed package. Privacy, UTF-8,
JSON parsing, exact allowlist, exact proof and cached diff checks passed before commit.

Excluded and preserved in control (all remain untracked):

- `.github/tasks/state.json`;
- `.github/tasks/task-SMOKE-001-HAPPY-PATH-handoff.md`;
- `.github/tasks/task-SMOKE-001-HAPPY-PATH-plan.md`;
- `.github/tasks/task-SMOKE-001-HAPPY-PATH-spec.md`.

Excluded and preserved in SMOKE-001 (13 untracked files):

- `.github/tasks/task-SMOKE-001-HAPPY-PATH-dev-report.md`;
- `.github/tasks/task-SMOKE-001-HAPPY-PATH-gate.md`;
- `.github/tasks/task-SMOKE-001-HAPPY-PATH-handoff.md`;
- `.github/tasks/task-SMOKE-001-HAPPY-PATH-plan.md`;
- `.github/tasks/task-SMOKE-001-HAPPY-PATH-qa.md`;
- `.github/tasks/task-SMOKE-001-HAPPY-PATH-review.md`;
- `.github/tasks/task-SMOKE-001-HAPPY-PATH-spec.md`;
- `docs/harness/cli-map/agy.md`;
- `docs/harness/cli-map/agy/1.5.25.json`;
- `docs/harness/cli-map/claude.md`;
- `docs/harness/cli-map/claude/2.1.337.json`;
- `docs/harness/cli-map/codex.md`;
- `docs/harness/cli-map/codex/0.174.0.json`.

The original `.github/tasks/evidence/task-SMOKE-001-HAPPY-PATH-qa-checks.log`
is ignored by Git, not absent or committed. It remains unchanged; the archive copy
records its bytes and hash. No force-add was used.

## Native runtime discovery and decisive probe

Installed help and machine-readable Orca command schema were inspected, including
`orchestration worker-start`, `agent launch`, `orchestration approve` and
`orchestration worker-show`. The `settings` command is unsupported in this build;
no undocumented settings command was guessed or executed.

All six requested provider/model IDs and efforts were present in the local Orca
catalog. The worker census showed 10 historical workers: 9 succeeded, 1 failed,
all with `liveness: exited`. No new worker was launched. Catalog availability is
not real execution or isolation proof.

The installed Codex binary generated its app-server JSON schemas locally. A short
stdio client sent only `initialize`, `initialized`, `permissionProfile/list` and
`windowsSandbox/readiness`. It created no thread and sent no inference request.
The child inspection server exited after the query. Returned profile IDs included
`:read-only` and `:workspace`; readiness returned **`updateRequired`**.
Existing user configuration reports Windows sandbox mode `elevated`; it was read
but not changed, and no setup or administrator request was made.

First fixture command using top-level `--sandbox read-only` was rejected during
argument parsing because the sandbox subcommand requires an explicit permission
profile. It did not run a child command. After discovering the actual profile ID,
the following host-user command was run from the audit workspace:

```text
codex sandbox --permission-profile :read-only --cd <DISPOSABLE_REVIEWER_FIXTURE> cmd.exe /d /c "echo sandbox-probe"
```

Exit code: **1**. Output:

```text
windows sandbox failed: app runtime provisioning service is unavailable; refusing helper fallback
```

The fixture command did not produce its marker. This is an infrastructure failure,
not successful Reviewer write denial. The earlier historical `CreateRestrictedToken 87`
was not reproduced in this run. The newly observed provisioning-service error must
not be relabeled as that historical failure. No helper fallback, sandbox disable,
administrator bypass, automatic approval or substitute model was attempted.

## Requested launcher policies and current limits

| Requirement | Orca CLI (requested default) | Direct provider CLI (requested Plan B) |
| --- | --- | --- |
| Exact models / efforts | Catalog confirmed; no new worker inference | Help flags confirmed; no new worker inference |
| Explicit launcher selection / no silent fallback | Design requirement recorded, adapter not enabled | Separate method requirement recorded; not a model fallback |
| Session-bound effective filesystem roots | Not demonstrated; worker-start help exposes no per-role roots or policy readback | Codex native sandbox probe fails; cross-provider file/shell/MCP restrictions not demonstrated |
| Real human permission channel | Orca documents human Allow/Deny and human-only prompts; acceptance/denial/cancellation not exercised | Codex exec's historical lack of a live channel remains a blocker; app-server and agy ACP exist as candidate host transports, not implemented human bridges |
| No automatic permissions inherited | Not verified for a newly launched session | Not verified for a newly launched session |
| stdout / final result / lifecycle | Orca documents worker-read and worker-show | CLI structured outputs exist; supervisor/result ABI not implemented |
| Reviewer denial, QA/Gate narrow scope, Orchestrator state-only, Developer worktree-only | All unproven E2E | All unproven E2E |
| Ready / enabled | BLOCKED | BLOCKED |

Orca's approve verb is documented as conditional on a user setting and uses an
allow-once option. Its existence is not permission to invoke it. No approve/deny
decision was submitted, no setting was changed, and no prompt was answered for the
user. Session-bound human-channel and denial/cancellation tests remain NOT RUN.

Codex app-server supports a declared human-approval client capability and native
protocol requests; agy exposes ACP stdio. These are candidates for later engineering,
not evidence that direct mode is technically impossible in all environments.
The current installed environment cannot yet meet this Task's acceptance gate.

No placeholder adapter or self-authored policy attestation was introduced. Existing
guard/TOML launch-disabled behavior remains in force. No `--ready` check was rerun:
the user requires proof first, and that prerequisite failed. No runtime changes were
staged or committed; only this investigation report and a sanitized diagnostic
evidence JSON are new in control. Both are untracked and remain outside the index.
The older SMOKE-001 QA `.log` is ignored, whereas this new `.json` is not.

## Checks

| Check | Result |
| --- | --- |
| `py -3 -B -m unittest discover -s tools/scripts -p test_harness_hardening.py -v`, control | 27 PASS, 1 SKIP; 28 discovered; exit 0. Real junction test PASS; symlink fixture unsupported. |
| `py -3 -B tools/scripts/validate_agents.py --cli`, control | PASS, exit 0. Six role TOMLs, static declarations, links, actual CLI flags. |
| Six historical map hashes / three JSON maps / installed version and flag equality | PASS, no regeneration or historical mutation. |
| Proof byte assertion | PASS: hex `6f7263612d736d6f6b653d6f6b0a`; SHA-256 `46ccdfa66659417c87851470c1034292ae0f8acb3fe608a0a9c8ef8fc9a1ca19`. |
| Archive staged allowlist / staged bytes / privacy / JSON / cached diff check | PASS before local commit. |
| Original file preservation | Control 255/255, SMOKE-001 260/260, original checkout 230/230 unchanged after the archive commit. |
| `node scripts/lint-repository.mjs lint`, control | BLOCKED / environment failure, exit 1: ESLint missing in root/API/frontend; required Ruff 0.15.6 unavailable to runner. Node is 25.9.0. |
| `node scripts/lint-repository.mjs format:check`, control | BLOCKED / environment failure, exit 1: Prettier missing; required Ruff unavailable. No dependencies installed. |
| Real provider role/injection/path/permission/status/concurrency/cancellation E2E | NOT RUN: native isolation prerequisite failed. Existing static negative regressions are not substituted for these cases. |
| `validate_agents.py --cli --ready` | NOT RUN in this session; no verified runtime adapter exists. |

## Next human decision and resumption gate

Repair/update the native Codex sandbox provisioning in a separate, explicit
host-maintenance decision. This may affect the desktop installation; it is not
implicitly authorized by fixture tests or the historical commit approval. The
installed protocol lists setup modes, but no setup was called and the repair path
has not been certified. Do not weaken sandbox or permission policy to make the
probe pass.

After native readiness is `ready` and fixture execution works, resume Phase 2:
implement session-bound per-role policy enforcement and a real human UI transport
for both modes, then run actual acceptance/denial/cancellation and negative tests
sequentially with the requested providers. Only complete evidence can enable ready.
If only Orca becomes safe, explicit human permission is still needed to advance
with direct mode BLOCKED. A future runtime commit requires separate authorization
before it can serve as a clean committed SMOKE-002 base.

No push, merge, deploy, branch switch/rename, cleanup, operational data access,
live-state mutation, permission autoapproval or historical deletion occurred.
