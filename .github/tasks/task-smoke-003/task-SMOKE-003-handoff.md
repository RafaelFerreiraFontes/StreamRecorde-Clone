# SMOKE-003 Gate handoff

Role Gate. Dispatch sm3-gate1. Stage gate. One fixing return has been used.

The registered worktrees are control and task. Run Gate from the Task worktree on branch test/orca-smoke-003-operational-acceptance, based on chore/orca-multiagent-workflow at 3fcad9470c8e71b668a425b3c067b1437124e82e. Read the published immutable context revision in the Task worktree.

Use the Antigravity invocation from .orca/agents/gate.toml. The Orca terminal argv is agy --sandbox --model gemini-4-hydrogen-low --effort low -i "{prompt}". Isolation is UNCERTIFIED. Use the streamrecorder-review-gate skill.

Gate permission prompts are decided by the human or under the human's bounded authorization recorded in the plan. The agy sandbox cannot run Git inside a worktree. Request permission to run the required read-only Git commands outside that sandbox, as in earlier Gate dispatches.

## Evidence and review

Read the specification including human amendment A1, and the plan including the Coordinator log. Use the log as the source for the Coordinator's detective write checks, independent reruns, and incidents. Read the following Task worktree artifacts and inspect the final diff with read-only commands.

- .github/tasks/task-smoke-003/task-SMOKE-003-dev-report.md
- .github/tasks/task-smoke-003/task-SMOKE-003-review.md, including both rounds
- .github/tasks/task-smoke-003/task-SMOKE-003-qa.md
- .github/tasks/task-smoke-003/evidence/task-SMOKE-003-qa-checks.log

Approve only if every required acceptance criterion has evidence, no blocking finding remains, and the metadata and final diff agree. A PASS means technically ready for the human's decision. Gate never authorizes commit, push, merge, deploy, or cleanup.

## Report and write scope

Write only .github/tasks/task-smoke-003/task-SMOKE-003-gate.md and, if a question arises, .github/tasks/task-smoke-003/task-SMOKE-003-questions.md. For a question requiring a decision, use the questions file and end the response with BLOCKED: <id>.

Assess AC1 through AC10 from the specification. For each criterion identify the kind of evidence used, such as QA execution, Reviewer inspection, Coordinator verification, or a direct Gate check. Keep NOT RUN items explicit.

- D17 truncated-transcript rejection.
- The two host-dependent symlink tests in the harness suites.
- The Reviewer's suites.
- Gate replan, which was not exercised in this run.

Report human intervention HI-1 as consuming no return. Record the one real fixing return from Reviewer finding F1, the Coordinator's approver slips and corrections, and the agy folder trust grants. Include any deferred observations and state that isolation is UNCERTIFIED. Give one verdict, PASS, FIXING, or REPLAN.
