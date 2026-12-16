# SMOKE-001-HAPPY-PATH — Plan

Spec: [task-SMOKE-001-HAPPY-PATH-spec.md](task-SMOKE-001-HAPPY-PATH-spec.md). Governance: [Roadmap](Roadmap.md).

## Preflight results (Coordinator, 2026-12-08)

- Control worktree on `chore/orca-multiagent-workflow`, HEAD `56862e398dbee8fa30708d4458a89bc209a1d862`, remote `origin`, only untracked `docs/harness/`.
- Worktrees: original checkout (master `73b144b`) and control worktree. No `state.json`, no active Task.
- `py -3 tools/scripts/validate_agents.py --cli --ready`: all OK (claude 2.1.337, codex 0.174.0, agy 1.5.25, six TOMLs).
- Orca 1.4.297. `orca agent models`: `claude-sonnet-5-5`, `claude-haiku-5-5`, `gpt-6.2-sol`, `gpt-6.1-terra`, `gemini-4-neon`, `gemini-4-hydrogen` present with required efforts. `agy models` lists `gemini-4-neon-low` and `gemini-4-hydrogen-low`.
- Launch-policy finding: TOML invocation arrays use manual permission mode / `on-request` approvals, which need a live human channel. A bare subprocess has none. Launch mechanism must be confirmed per worker (see risks).

## Sequence

| # | Role | Model / effort | Action | Output |
| - | ---- | -------------- | ------ | ------ |
| 1 | Coordinator | claude-sonnet-5-5 / high | Spec, plan, preflight | spec, plan |
| 2 | Orchestrator | gpt-6.2-sol / medium | Verify branch/path, `git worktree add`, move `docs/harness/`, handoff, state | worktree, handoff, `state.json` |
| 3 | Developer | claude-haiku-5-5 / medium | Create proof file, validate, dev report | proof.txt, dev-report |
| 4 | Reviewer | gpt-6.1-terra / high, read-only | Independent review | review text, captured by Orchestrator |
| 5 | QA | gemini-4-neon-low | Binary check, git status, evidence | qa report, evidence |
| 6 | Gate | gemini-4-hydrogen-low | Verdict | gate report |
| 7 | Coordinator | - | Consolidated report, `user-approve` | final report |

Orchestrator is re-engaged between steps to persist state/capture output, then releases the slot. No parallel workers.

## Context passing

Spec, plan and handoff are untracked and uncommitted. Orchestrator copies them (one-time, for context only, not state) into the Task worktree `.github/tasks/` and the handoff lists them; no intermediate commits. `state.json` stays only in the control worktree.

## Evidence plan

Dev: validation command + result. Reviewer: byte/diff/untracked inspection. QA: `py -3 -c` byte assertion, `git status --porcelain --untracked-files=all`, sanitized logs in `evidence/`. Gate: cross-check all reports, return counter 0.

## Returns and risks

- `returns` = 0 and stays 0 (happy path only).
- Risk: no human approval channel for subprocess workers, or sandbox blocking `git worktree add` outside workspace. If real, mark BLOCKED and ask the user; do not weaken permissions.
- Risk: agy sandbox may block writing reports; report as real blocker.

## Human approvals

None yet beyond Task authorization. Commit, push, merge, cleanup: not authorized.

## Incident log

### INC-1 — Orchestrator launch BLOCKED (2026-12-08)

- Command: TOML template for `orchestrator` (`codex --ask-for-approval on-request exec --model gpt-6.2-sol --config model_reasoning_effort="medium" --cd <control worktree> --sandbox workspace-write --json --output-last-message <file> <prompt>`), run from the Coordinator shell. No bypass flags.
- Result: every command in the turn failed before starting: `Failed to create unified exec process: orchestrator_helper_exit_nonzero: setup helper exited with status Some(1)`. Codex also warned that `codex exec` rejects approval requests immediately (no human channel in non-interactive mode).
- Effect: no worktree, move, handoff or state was created. Git status unchanged. Worker ended with `BLOCKED: SMOKE-001-HAPPY-PATH`.
- Status: awaiting human decision on launch mechanism. No return consumed (infrastructure failure).

### Human decision on INC-1 (2026-12-08)

User chose to launch the Orchestrator through `orca orchestration worker-start` (supervised Orca worker, gpt-6.2-sol, medium) instead of the direct Codex template. Dispatch `ctx_73768f09befc`, run `run_5b6803db3816`, worktree = control worktree. No bypass flags.

### INC-2 — Orchestrator step blocked by Coordinator handoff error (2026-12-08)

The qa->gate state update (dispatch ctx_e8ac8097c66e) stopped because the Coordinator gave an evidence path missing the `.github/tasks/` prefix. The worker ended `failed` before reading the corrected reply; state was unchanged. Step re-dispatched with the correct path. No return consumed (not a Developer/Reviewer/QA/Gate defect).
