#!/usr/bin/env python3
"""Validate StreamRecorder's six-role Orca workflow (Python 3.11+, PyYAML).

Adapted from Treasure-Hunters-PixelFrog tools/scripts/validate_agents.py.
Default validates files and permissions; --cli also checks installed help.
--ready also blocks unverified runtime launchers (exit 2). Catalog availability must be checked separately
before a real launch. No model invocation, Git mutation or state write.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tomllib
from pathlib import Path

import yaml

from cli_map import HELP_COMMANDS, RISK, ROOT, help_inventory

ORDER = ("coordinator", "orchestrator", "developer", "reviewer", "qa", "gate")
MODELS = dict(zip(ORDER, (
    "claude-sonnet-5-5", "gpt-6.2-sol", "claude-haiku-5-5",
    "gpt-6.1-terra", "gemini-4-neon", "gemini-4-hydrogen",
)))
CLIS = dict(zip(ORDER, ("claude", "codex", "claude", "codex", "agy", "agy")))
READ_ONLY = dict(zip(ORDER, (True, False, False, True, True, True)))
EXPECTED_WRITES = {
    "coordinator": {".github/tasks/task-{task}-spec.md", ".github/tasks/task-{task}-plan.md", ".github/tasks/task-{task}-questions.md"},
    "orchestrator": {".github/tasks/state.json", ".github/tasks/task-{task}-handoff.md",
                     ".github/tasks/task-{task}-questions.md", ".github/tasks/task-{task}-review.md",
                     ".github/tasks/context/task-{task}/<revision>/*",
                     "<active-task-status-frontmatter>", "<active-wave-readme-status>"},
    "developer": {"<handoff-allowed-files>", ".github/tasks/task-{task}-dev-report.md",
                  ".github/tasks/task-{task}-questions.md", "<task-authorized-evidence>"},
    "reviewer": set(),
    "qa": {".github/tasks/task-{task}-qa.md", ".github/tasks/task-{task}-questions.md",
           ".github/tasks/evidence/task-{task}-*"},
    "gate": {".github/tasks/task-{task}-gate.md", ".github/tasks/task-{task}-questions.md"},
}
SECTIONS = {"agent", "provider", "execution", "lifecycle", "sequence",
            "invocation", "questions", "scope", "tools", "routing_policy", "skills"}
DANGEROUS_VALUE = {"never", "auto", "acceptEdits", "accept-edits", "dontAsk", "bypassPermissions", "danger-full-access"}
COMMON_DENIES = {"approve_permissions", "change_provider_without_user", "deploy",
                 "touch_operational_installation", "edit_original_checkout", "bypass_or_yolo"}


def validate_role(role: str, data: dict) -> list[str]:
    errors = []
    def require(condition: bool, message: str) -> None:
        if not condition:
            errors.append(message)
    missing = SECTIONS - data.keys()
    if missing:
        return [f"Missing sections: {sorted(missing)}"]
    index = ORDER.index(role)
    coordinator = role == "coordinator"
    orchestrator = role == "orchestrator"
    agent, provider, execution = (data[key] for key in ("agent", "provider", "execution"))
    require(agent.get("id") == agent.get("role") == role, "Role/file identity")
    require(isinstance(agent.get("enabled"), bool), "agent.enabled must be boolean")
    require(provider.get("model") == MODELS[role], "Requested model mismatch (requires user decision)")
    require(provider.get("cli") == CLIS[role], "Provider CLI mismatch")
    require(provider.get("orca_agent") == ("antigravity" if CLIS[role] == "agy" else CLIS[role]), "Orca provider ID")
    expected_effort = "low" if role in {"qa", "gate"} else "high" if role in {"coordinator", "reviewer"} else "medium"
    require(provider.get("reasoning_effort") == expected_effort, "Reasoning effort")
    expected_cli_model = f"{MODELS[role]}-{expected_effort}" if CLIS[role] == "agy" else MODELS[role]
    require(provider.get("cli_model") == expected_cli_model, "Direct CLI model")
    require(agent.get("enabled") == (provider.get("availability") == "catalog_confirmed"), "Model readiness")
    require(bool(agent.get("disabled_reason")) if not agent.get("enabled") else True, "Disabled reason missing")
    require(execution.get("max_parallel") == 1, "One execution slot")
    require(execution.get("read_only_default") is READ_ONLY[role], "Role read-only default")
    require(execution.get("mode") == ("control" if role in {"coordinator", "orchestrator", "gate"} else "worktree"), "Execution mode")
    require(execution.get("permission_approval") == execution.get("integration_approval") == "human_only", "Human approval required")
    life = data["lifecycle"]
    require(life.get("mode") == ("continuous" if coordinator else "on_demand" if orchestrator else "per_step"), "Lifecycle")
    require(life.get("holds_execution_slot") is not coordinator and life.get("accepts_user_input_while_running") is coordinator, "Slot/interactive lifecycle")
    seq = data["sequence"]
    require(seq.get("position") == index + 1 and seq.get("next") == (ORDER[index + 1] if index < 5 else "orchestrator"), "Sequential route")
    require(seq.get("fixing_target") == ("none" if index < 2 else "developer") and seq.get("replan_target") == ("none" if index < 2 else "coordinator"), "Return routes")
    inv = data["invocation"]
    require(inv.get("executable") == CLIS[role] and inv.get("cwd") == "{worktree}", "Executable/cwd")
    require(inv.get("mode") == ("interactive" if coordinator else "non_interactive"), "Invocation mode")
    require(inv.get("human_permission_channel_required") is True, "Human permission channel")
    require(inv.get("launch_enabled") is False, "No verified adapter: launch must remain disabled")
    require(inv.get("launch_guard") == "tools/scripts/harness_guard.py", "Mandatory fail-closed guard")
    expected_status = "unsupported_no_human_channel" if CLIS[role] == "codex" else "unverified_effective_policy"
    require(inv.get("candidate_status") == expected_status and bool(inv.get("blocked_reason")), "Runtime blocker")
    require("command" not in inv and "launch" not in inv, "Runnable direct template is prohibited")
    args = inv.get("candidate_launch" if coordinator else "candidate_command", [])
    if not isinstance(args, list) or not args or not all(isinstance(arg, str) for arg in args):
        return errors + ["Invocation argv must be a nonempty string array"]
    # Reject additional flags/config overrides, including values that are not
    # obviously named bypass flags. Changing a template requires governance review.
    if CLIS[role] == "codex":
        expected_args = [
            "codex", "--ask-for-approval", "on-request", "exec", "--model", "{model}",
            "--config", 'model_reasoning_effort="{effort}"', "--cd", "{worktree}",
            "--sandbox", "read-only" if role == "reviewer" else "workspace-write",
            "--json", "--output-last-message", "{last_message}", "{prompt}",
        ]
    elif coordinator:
        expected_args = ["claude", "--model", "{model}", "--effort", "{effort}",
                         "--permission-mode", "manual"]
    elif CLIS[role] == "claude":
        expected_args = [
            "claude", "--print", "--output-format", "json", "--model", "{model}",
            "--effort", "{effort}", "--permission-mode", "manual", "--permission-prompts",
            "host", "--add-dir", "{worktree}", "{prompt}",
        ]
    else:
        expected_args = [
            "agy", "--print", "--output-format", "json", "--disable-slash-commands",
            "--print-timeout", "0", "--model", "{cli_model}", "--effort", "{effort}",
            "--sandbox", "--add-dir", "{worktree}", "{prompt}",
        ]
    require(args == expected_args, "Invocation differs from approved argv template")
    require(args[0] == CLIS[role] and "--model" in args, "CLI/model argument")
    require(not any(RISK.search(arg) or arg in DANGEROUS_VALUE for arg in args), "Forbidden approval/sandbox bypass or fallback")
    require(inv.get("blocks_on_enter") is coordinator, "Noninteractive workers must exit")
    require(coordinator or "{prompt}" in args and "{worktree}" in args, "Worker placeholders")
    def pair(flag: str, value: str) -> bool:
        return any(a == flag and b == value for a, b in zip(args, args[1:]))
    require(pair("--model", "{cli_model}" if CLIS[role] == "agy" else "{model}"), "Exact model placeholder")
    if CLIS[role] == "codex":
        require("exec" in args and pair("--ask-for-approval", "on-request"), "Codex noninteractive on-request approval")
        require(pair("--sandbox", "read-only" if role == "reviewer" else "workspace-write"), "Codex sandbox")
        require(pair("--config", 'model_reasoning_effort="{effort}"'), "Codex effort")
    elif CLIS[role] == "claude":
        require(pair("--permission-mode", "manual"), "Claude manual permission mode")
        require(pair("--effort", "{effort}"), "Claude effort")
        require(coordinator or "--print" in args and pair("--permission-prompts", "host"), "Claude print host prompts")
    else:
        require("--print" in args and "--sandbox" in args and pair("--effort", "{effort}"), "agy single turn, sandbox and effort")
    q = data["questions"]
    require(q.get("answers_worker_questions") is coordinator and q.get("questions_file") == ".github/tasks/task-{task}-questions.md", "Question authority/path")
    if coordinator:
        require({"permission", "provider_or_model", "commit", "push", "merge", "deploy", "third_return"} <= set(q.get("escalates_to_user", [])), "Human escalation categories")
    else:
        require(q.get("blocked_marker") == "BLOCKED: <id>" and q.get("on_question") == ("output_and_exit" if role == "reviewer" else "write_or_output_and_exit"), "BLOCKED exit protocol")
    if role == "reviewer":
        require(inv.get("report_delivery") == "stdout_capture_by_orchestrator", "Read-only report delivery")
    require(("state" in data) is orchestrator, "Single state owner")
    if orchestrator:
        state = data.get("state", {})
        require(state.get("file") == ".github/tasks/state.json" and state.get("template") == ".github/tasks/state.template.json", "State paths")
        require(state.get("format") == "json" and state.get("write_method") == "json_dump" and state.get("validate_after_write") == "json.load" and state.get("atomic_replace") is True, "Atomic validated state writes")
    scope = data["scope"]
    require(set(scope.get("writable_paths", [])) == EXPECTED_WRITES[role], "Write permission matrix")
    require(COMMON_DENIES <= set(scope.get("cannot", [])), "Common prohibitions")
    if not orchestrator:
        require({"write_state", "sync_active_wave_status", "commit", "push", "merge_other_task"} <= set(scope.get("cannot", [])), "Integration/state prohibitions")
    if role != "gate":
        require("merge_own_task" in scope.get("cannot", []), "Same-Task merge authority")
    if role != "developer":
        require("edit_application_code" in scope.get("cannot", []), "Application code boundary")
    require(bool(scope.get("can")) and bool(data["tools"].get("allowed")), "Empty role/tool scope")
    route = data["routing_policy"]
    require(route.get("provider_change") == "ask_user" and route.get("max_returns_per_task") == 3, "Provider and return policy")
    if orchestrator:
        require(route.get("merge_other_task") == "ask_user", "Cross-Task merge approval")
    if role == "gate":
        require(route.get("merge_own_task") == "ask_user" and route.get("merge_other_task") == "forbidden", "Gate merge approval")
    for skill in data["skills"].get("required", []):
        require((ROOT / ".agents" / "skills" / skill / "SKILL.md").is_file(), f"Missing skill: {skill}")
    return errors


def validate_files() -> list[str]:
    errors = []
    path = ROOT / "orca.yml"
    if path.read_bytes() != (ROOT / "orca.yaml").read_bytes():
        errors.append("orca.yml and native orca.yaml differ")
    config = yaml.safe_load(path.read_text(encoding="utf-8"))
    expected = {"config_dir": ".orca/agents", "roadmap": ".github/tasks/Roadmap.md",
                "state_file": ".github/tasks/state.json", "max_parallel": 1,
                "max_returns_per_task": 3, "model_change": "ask_user",
                "permission_approval": "human_only", "integration_approval": "human_only"}
    if config.get("agents") != expected or config.get("worktree", {}).get("sharedDirectories") != [] or config.get("scripts", {}).get("setup") != "":
        errors.append("YAML workflow, isolation or approval settings")
    if config.get("project", {}).get("base_branch") != "master":
        errors.append("Unexpected base branch")
    template = json.loads((ROOT / ".github/tasks/state.template.json").read_text(encoding="utf-8"))
    if template.get("returns") != 0 or template.get("active_worker") is not None or template.get("task") is not None:
        errors.append("State template must start inactive")
    if "@AGENTS.md" not in (ROOT / "CLAUDE.md").read_text(encoding="utf-8"):
        errors.append("CLAUDE.md must import AGENTS.md")
    for rel in ("AGENTS.md", ".github/tasks/Roadmap.md"):
        document = ROOT / rel
        for link in re.findall(r"\]\(([^)]+)\)", document.read_text(encoding="utf-8")):
            if "://" not in link and not link.startswith("#"):
                target = (document.parent / link.split("#", 1)[0]).resolve()
                if not target.is_relative_to(ROOT) or not target.exists():
                    errors.append(f"{rel}: missing or out-of-root link {link}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", action="store_true", help="Check installed help declarations")
    parser.add_argument("--ready", action="store_true", help="Require catalog and verified runtime; unverified exits 2")
    opts = parser.parse_args()
    errors = []
    directory = ROOT / ".orca/agents"
    if {p.stem for p in directory.glob("*.toml")} != set(ORDER):
        errors.append("Expected exactly six agent TOMLs")
    blocked = []
    inventories = {}
    if opts.cli:
        for cli in HELP_COMMANDS:
            inventories[cli] = help_inventory(cli)
            print(f"[OK] {cli} {inventories[cli]['version']} help")
    for role in ORDER:
        path = directory / f"{role}.toml"
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        findings = validate_role(role, data)
        if opts.cli:
            argv = data["invocation"].get("candidate_command", data["invocation"].get("candidate_launch", []))
            available = {flag for entry in inventories[CLIS[role]]["commands"].values() for flag in entry["flags"]}
            findings.extend(f"Flag absent in installed help: {arg}" for arg in argv if arg.startswith("--") and arg not in available)
        errors.extend(f"{role}: {finding}" for finding in findings)
        print(f"[{'FAIL' if findings else 'OK'}] {role}.toml")
        if opts.ready and data["invocation"].get("launch_enabled") is not True:
            blocked.append(role)
            print(f"[BLOCKED] {role}: {data['invocation'].get('blocked_reason', 'unverified policy')}")
        if not data["agent"]["enabled"]:
            print(f"[BLOCKED] {role}: {data['agent']['disabled_reason']}")
            if opts.ready:
                errors.append(f"{role}: launch disabled")
    errors.extend(validate_files())
    for error in errors:
        print(f"[FAIL] {error}")
    if not errors:
        print("[OK] TOML/YAML, sequence, declared scope, state template and local links (not sandbox certification)")
    return 1 if errors else 2 if blocked else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, yaml.YAMLError) as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        sys.exit(1)
