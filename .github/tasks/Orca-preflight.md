# Orca migration preflight

Historical migration record. The [post-SMOKE-001 hardening](../../docs/harness/hardening.md) supersedes runtime launch/readiness claims below: current readiness is BLOCKED, not certified by catalog/help checks. No historical SMOKE-001 evidence was sanitized or rewritten.

Date: 2026-12-05. Base: local master and origin/master at 73b144b268965b76012e2258f5b888492aae5274. Original checkout was clean; migration uses a separate Git worktree and branch chore/orca-multiagent-workflow.

## Reference and local verification

The private [reference repository](https://github.com/RafaelFerreiraFontes/Treasure-Hunters-PixelFrog/tree/master) was opened via GitHub: AGENTS.md, CLAUDE.md, orca.yaml, all six .orca/agents TOMLs, docs/tasks/Roadmap.md, and tools/scripts/validate_agents.py and cli_map.py. The role/sequence/invocation/question/state structure and help inventory were adapted for StreamRecorder.

| CLI         | Version             | Evidence                                                                                                         |
| ----------- | ------------------- | ---------------------------------------------------------------------------------------------------------------- |
| Orca        | 1.4.291             | version, installed skill guides, agent help, worker-start help, installed agent list and provider model catalogs |
| Claude Code | 2.1.332             | version/help, manual permission mode, host print prompts, model/effort flags                                     |
| Codex       | 0.174.0             | version/main + exec help, model/config/cwd/sandbox/approval/structured-output flags                              |
| Antigravity | 1.5.24, then 1.5.25 | version/help, models, print/sandbox/model/effort flags                                                           |
| Python      | 3.12.4              | tomllib and PyYAML 6.0.3 available                                                                               |

The installed Orca implementation references `orca.yaml` for repository setup and no `orca.yml` alias was found. Both names are uncommitted migration files (identical files). Custom agent TOMLs are repository governance, not a claim of native auto-loading or sandbox enforcement.

| Role         | Orca catalog ID   | Direct provider CLI ID | Result                                             |
| ------------ | ----------------- | ---------------------- | -------------------------------------------------- |
| Coordinator  | claude-sonnet-5-5 | claude-sonnet-5-5      | Listed                                             |
| Orchestrator | gpt-6.2-sol       | gpt-6.2-sol            | Listed                                             |
| Developer    | claude-haiku-5-5  | claude-haiku-5-5       | Listed                                             |
| Reviewer     | gpt-6.1-terra     | gpt-6.1-terra          | Listed                                             |
| QA           | gemini-4-neon     | gemini-4-neon-low      | Listed; exact low variant from agy models          |
| Gate         | gemini-4-hydrogen | gemini-4-hydrogen-low  | Listed; exact low variant from agy models; enabled |

The installed agy version changed from 1.5.24 to 1.5.25 during discovery; the model catalog was rechecked on 1.5.25 with the same outcome. Gemini 3.8 Flash was initially unavailable, so Gate was disabled. On 2026-12-05 the user explicitly authorized Gemini 4 Neon (low effort) for the more critical QA work and Gemini 4 Hydrogen (low effort) for Gate's simpler technical verdict. Both IDs and low-effort variants were rechecked using Orca and agy; Gate is now enabled. Model listing establishes catalog availability, not a successful generation or permission flow. A full workflow launch still requires verification of the human approval channel and single-turn execution. No worker launches, application runtime tests, live recordings, containers, integration or deployment are necessary for the configuration-only migration.

Run the static validator and installed CLI checks from the isolated worktree. `--ready` originally checked only catalog enablement. After SMOKE-001 it also requires a verified runtime adapter and currently exits 2 / BLOCKED for all six roles. Static validation without `--ready` may pass.
