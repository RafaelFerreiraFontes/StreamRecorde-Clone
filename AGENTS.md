# AGENTS.md — StreamRecorder Clone

Shared instructions for Claude Code (via CLAUDE.md), Codex and Antigravity. Identify your assigned role before acting. Read the [workflow Roadmap](.github/tasks/Roadmap.md), the current Task and handoff, the relevant project instructions and skills. Do not self-assign another role.

## Sources of authority

| Subject                                                     | Source                                                                        |
| ----------------------------------------------------------- | ----------------------------------------------------------------------------- |
| Agent workflow, permissions, status transitions, escalation | [Roadmap](.github/tasks/Roadmap.md)                                           |
| Provider/model, invocation and role scope                   | [Agent TOML files](.orca/agents/)                                             |
| Durable architecture and engineering/security               | [Project instructions](.github/instructions/project.instructions.md)          |
| Product boundaries and priorities                           | [MVP instructions](.github/instructions/mvp.instructions.md)                  |
| Actual baseline and existing contracts                      | Current code, tests, [Project status](PROJECT-STATUS.md), [README](README.md) |
| Task scope and acceptance criteria                          | Approved Task specification and plan; handoff narrows them                    |

The Roadmap supersedes legacy Coordinator/Sol/Terra/Luna routing, model assignments, agent-result conventions and formal review counters only. Preserve the technical rules, environment separation and human execution gates in the existing instructions. Historical Wave tasks and approvals remain historical evidence; do not rewrite or infer their status. A handoff cannot expand an approved Task or override permissions. Ask on unresolved conflicts.

## Project and common rules

- Local-first NestJS API, Next.js frontend, Python/Streamlink Worker and optional PostgreSQL/Drizzle persistence, Docker Compose. Maintain Creator, WatchTarget, Stream and Recording separation; verify the active behavior in code. Wave 05.5 is integrated at the migration base; Wave 06 Redis/BullMQ and Recording Jobs are future work until separately authorized.
- Use only the designated desktop worktree. Never use live operational data, recordings, database, notebook installation or operational Docker volumes for development or testing. Use isolated fixtures and disposable containers.
- Read Git state before changing anything. Preserve existing user changes; no automatic stash, reset, force checkout, force push or removal of dirty worktrees.
- One execution slot per project, one worktree per subtask; Coordinator stays available. Only Orchestrator writes state.json. No self-review.
- Execution method is Method A (Orca native): real Task workers run as Orca terminal TUIs with the exact argv of their `[invocation.orca]` block and explicit native flags. Structured Chat is limited to probes. Direct provider CLI execution is never a fallback. Admission is per Task and human-recorded (Roadmap section 3).
- No bypass/yolo/auto-approval flags, no approval on behalf of the user, no provider/model substitution. Explicit human approval is mandatory for Gate and Coordinator permission prompts, scope/cost changes, every commit, push, merge and deploy. The Coordinator answers Orchestrator, Developer, Reviewer and QA permission prompts only for actions inside the approved Task scope and the role's writable paths (D7), and records each answer. Technical PASS does not authorize integration.
- Workers do one Task stage each. Questions use the Task questions file and final line `BLOCKED: <id>`. If read-only, return the exact question payload for Orchestrator to materialize. Never grant permissions or invent evidence.
- Task artifacts live in `.github/tasks/task-{task_dir}/` (lowercased Task id); Wave subtasks in `.github/tasks/wave-NN/NN-slug/`. Historical flat files are read-only history and are never moved or rewritten by a new Task.
- Follow [linting guide](README-LINTING.md). Use focused checks first and run relevant affected suites and mandatory quality gates as specified by the Task. Record actual outcomes and evidence; skipped/blocked is not PASS.
- Technical repository artifacts are in English, conversation follows the user's language. Never log credentials, secrets, absolute personal paths, private recordings or sensitive runtime contents.
- Changes to this file, CLAUDE.md, Orca settings, roles, skills or governance require explicit user scope.

## Role entry points

| Role                                           | Read before acting                                                       | Write/decision boundary                                                                                      |
| ---------------------------------------------- | ------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------ |
| [Coordinator](.orca/agents/coordinator.toml)   | Roadmap, Task, state (if present), preflight                             | Task specification, plan, human decisions; dispatches workers via Orca terminal; answers in-scope worker permission prompts; no code, state, or Gate/own approvals |
| [Orchestrator](.orca/agents/orchestrator.toml) | Plan, Git preflight, [state template](.github/tasks/state.template.json) | Worktree lifecycle, handoff, state, faithful read-only report capture, permitted active Wave status metadata |
| [Developer](.orca/agents/developer.toml)       | Handoff, plan, project/MVP and selected skills                           | Authorized implementation and tests; dev report; no integration                                              |
| [Reviewer](.orca/agents/reviewer.toml)         | Final diff, acceptance criteria, developer evidence                      | Read-only review, output report and questions for faithful capture                                           |
| [QA](.orca/agents/qa.toml)                     | Task, diff, dev/review reports, test scope                               | Test isolated runtime, QA report/evidence; no code corrections                                               |
| [Gate](.orca/agents/gate.toml)                 | Final diff, reports, criteria, approval records                          | Technical verdict; same-Task merge only with explicit human approval and in isolated integration worktree    |

## Contextual skills

Discover relevant skills in [.agents/skills](.agents/skills/). Read their body before using them, not all skills by default. Legacy workflow terms in skills follow the Roadmap's role mapping.

- [Task preflight](.agents/skills/streamrecorder-task-preflight/SKILL.md) — scope, branch and evidence plan.
- [Code quality](.agents/skills/streamrecorder-code-quality/SKILL.md) — lint, format, static checks.
- [Review gate](.agents/skills/streamrecorder-review-gate/SKILL.md) — independent diff and evidence.
- [Domain contracts](.agents/skills/streamrecorder-domain-contracts/SKILL.md), [PostgreSQL](.agents/skills/streamrecorder-postgres-persistence/SKILL.md), [Worker lifecycle](.agents/skills/streamrecorder-worker-lifecycle/SKILL.md), [API/frontend](.agents/skills/streamrecorder-api-frontend/SKILL.md), [Docker](.agents/skills/streamrecorder-docker-validation/SKILL.md), [Security/compliance](.agents/skills/streamrecorder-security-compliance/SKILL.md) — only when relevant.

See the Roadmap for execution, files, review returns, preflight and integration.
