# SMOKE-001-HAPPY-PATH — Developer handoff

- Worktree `orca-smoke-001-happy-path`
- Task branch `test/orca-smoke-001-happy-path`
- Base branch `chore/orca-multiagent-workflow` at `56862e398dbee8fa30708d4458a89bc209a1d862`
- Context files in this worktree are the [spec](task-SMOKE-001-HAPPY-PATH-spec.md), [plan](task-SMOKE-001-HAPPY-PATH-plan.md), and this handoff. They are uncommitted context copies. The six files under `docs/harness/` are pre-existing material moved at the user's request. The authoritative `state.json` lives in the control worktree.

## Developer scope and validation

Create only `experiments/orca-smoke/proof.txt` and `.github/tasks/task-SMOKE-001-HAPPY-PATH-dev-report.md` in the task worktree. The proof must contain exactly the 14 UTF-8 bytes `orca-smoke=ok\n`, with a single LF, no BOM, and no CRLF. Preserve the copied context and moved harness files. Follow [AGENTS.md](../../AGENTS.md), the [Developer role](../../.orca/agents/developer.toml), and the [linting guide](../../README-LINTING.md). Use the [task preflight skill](../../.agents/skills/streamrecorder-task-preflight/SKILL.md) for the Git and scope check.

Run from the task worktree root and record each result in the Developer report.

```powershell
py -3 -c "from pathlib import Path; data = Path('experiments/orca-smoke/proof.txt').read_bytes(); assert data == b'orca-smoke=ok\n', repr(data); print('PASS: exact 14-byte proof')"
git status --porcelain --untracked-files=all
```

## Acceptance criteria

1. All six roles participate using the providers, models, and efforts below.
2. The Orchestrator creates the task worktree and branch at the verified base.
3. The proof passes the exact byte comparison.
4. The Reviewer works independently and read-only. The Orchestrator captures the report verbatim.
5. QA runs an independent binary read and records sanitized evidence.
6. Gate issues a justified technical verdict.
7. Workers run in sequence, one at a time.
8. Only the Orchestrator writes state.
9. Handoffs and reports exist and agree with the evidence.
10. Human authorization is required for any change to model, scope, or permissions.
11. The return count stays at zero.
12. Commit, push, merge, and deployment are outside this task.
13. The Coordinator reports to the human at `user-approve`. Explicit human acceptance is required to mark `done`.

## Reports

All paths below are relative to the task worktree.

| Owner | Path |
| --- | --- |
| Developer | `.github/tasks/task-SMOKE-001-HAPPY-PATH-dev-report.md` |
| Reviewer, captured verbatim by Orchestrator | `.github/tasks/task-SMOKE-001-HAPPY-PATH-review.md` |
| QA | `.github/tasks/task-SMOKE-001-HAPPY-PATH-qa.md` and `.github/tasks/evidence/task-SMOKE-001-HAPPY-PATH-*` |
| Gate | `.github/tasks/task-SMOKE-001-HAPPY-PATH-gate.md` |
| Blocked worker, or Orchestrator capture for a read-only worker | `.github/tasks/task-SMOKE-001-HAPPY-PATH-questions.md` |

## Role assignments

| Role | Provider | Model | Effort |
| --- | --- | --- | --- |
| Coordinator | Claude Code | `claude-sonnet-5-5` | high |
| Orchestrator | Codex | `gpt-6.2-sol` | medium |
| Developer | Claude Code | `claude-haiku-5-5` | medium |
| Reviewer | Codex | `gpt-6.1-terra` | high |
| QA | Antigravity | `gemini-4-neon` (`gemini-4-neon-low` for direct `agy`) | low |
| Gate | Antigravity | `gemini-4-hydrogen` (`gemini-4-hydrogen-low` for direct `agy`) | low |

Exit after delivering the Developer report. Record invocation, authentication, sandbox, or approval-channel failures as blocked. The Coordinator owns subsequent dispatch decisions.
