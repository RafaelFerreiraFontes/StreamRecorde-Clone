#!/usr/bin/env python3
"""Validate StreamRecorder's six-role Orca workflow (Python 3.11+, PyYAML).

Adapted from Treasure-Hunters-PixelFrog tools/scripts/validate_agents.py.
Default validates files and permissions; --cli also checks installed help.
--ready is fail-closed: it exits 2 (BLOCKED) while no role has a verified runtime adapter.
--supervised prints the SUPERVISED_FUNCTIONAL contract per role. It is a report only: it grants
no admission, reads no admission record and never certifies anything.
No model invocation, Git mutation or state write.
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
ROADMAP_ROLE = {"Coordinator": "coordinator", "Orchestrator": "orchestrator", "Developer": "developer",
                "Reviewer": "reviewer", "QA": "qa", "Gate": "gate"}
# Task-layout write targets (Roadmap section 5, plan section 15). Flat legacy names are never listed.
QUESTIONS_FILE = ".github/tasks/task-{task_dir}/task-{task}-questions.md"
EXPECTED_WRITES = {
    "coordinator": {".github/tasks/task-{task_dir}/task-{task}-spec.md",
                    ".github/tasks/task-{task_dir}/task-{task}-plan.md",
                    QUESTIONS_FILE},
    "orchestrator": {".github/tasks/state.json",
                     ".github/tasks/task-{task_dir}/task-{task}-handoff.md",
                     QUESTIONS_FILE,
                     ".github/tasks/task-{task_dir}/task-{task}-review.md",
                     ".github/tasks/task-{task_dir}/context/<revision>/*",
                     "<active-task-status-frontmatter>", "<active-wave-readme-status>"},
    "developer": {"<handoff-allowed-files>", ".github/tasks/task-{task_dir}/task-{task}-dev-report.md",
                  QUESTIONS_FILE, "<task-authorized-evidence>"},
    "reviewer": set(),
    "qa": {".github/tasks/task-{task_dir}/task-{task}-qa.md", QUESTIONS_FILE,
           ".github/tasks/task-{task_dir}/evidence/task-{task}-*"},
    "gate": {".github/tasks/task-{task_dir}/task-{task}-gate.md", QUESTIONS_FILE},
}
# Method A write gate per role (Roadmap section 4, plan 18.1). Verified only as the declared gate.
WRITE_GATE = {"coordinator": "native_prompts", "orchestrator": "native_sandbox",
              "developer": "native_prompts", "reviewer": "native_sandbox", "qa": "none", "gate": "none"}
# D7: Gate and Coordinator prompts go to the human; the other four roles' prompts to the Coordinator.
PERMISSION_ANSWERER = {"coordinator": "human", "orchestrator": "coordinator", "developer": "coordinator",
                       "reviewer": "coordinator", "qa": "coordinator", "gate": "human"}
ORCA_FIXED = {
    "method": "orca_terminal_tui",
    "launcher": "orca terminal create --worktree path:{root} --command",
    "surface": "terminal",
    "structured_chat": "probe_only",
    "write_check": "detective",
    "admission": "supervised_functional",
    "admission_required": True,
    "isolation": "uncertified",
}
TIERS = ("SUPERVISED_FUNCTIONAL", "CONTROLLED_PROBE", "CERTIFIED")
TIER_DOCS = (".github/tasks/Roadmap.md", "docs/harness/orca-native.md")
SECTIONS = {"agent", "provider", "execution", "lifecycle", "sequence",
            "invocation", "questions", "scope", "tools", "routing_policy", "skills"}
DANGEROUS_VALUE = {"never", "auto", "acceptEdits", "accept-edits", "dontAsk", "bypassPermissions", "danger-full-access"}
COORDINATOR_CAN = {"dispatch_worker_via_orca_terminal", "answer_worker_permission_prompts_in_scope"}
COMMON_DENIES = {"change_provider_without_user", "deploy",
                 "touch_operational_installation", "edit_original_checkout", "bypass_or_yolo"}
NEGATION = re.compile(r"(?i)\b(?:no|not|never|nothing|none|cannot)\b|no one")


def expected_effort(role: str) -> str:
    return "low" if role in {"qa", "gate"} else "high" if role in {"coordinator", "reviewer"} else "medium"


def expected_orca_argv(role: str) -> list[str]:
    """Method A argv template (plan 18.1). Exact model and effort come from the role table."""
    model, effort = MODELS[role], expected_effort(role)
    if CLIS[role] == "codex":
        sandbox = "read-only" if role == "reviewer" else "workspace-write"
        return ["codex", "--ask-for-approval", "on-request", "--sandbox", sandbox, "--model", model,
                "-c", f'model_reasoning_effort="{effort}"', "{prompt}"]
    if CLIS[role] == "claude":
        return ["claude", "--model", model, "--effort", effort, "--permission-mode", "manual", "{prompt}"]
    return ["agy", "--sandbox", "--model", f"{model}-{effort}", "--effort", effort, "-i", "{prompt}"]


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
    effort = expected_effort(role)
    require(provider.get("reasoning_effort") == effort, "Reasoning effort")
    expected_cli_model = f"{MODELS[role]}-{effort}" if CLIS[role] == "agy" else MODELS[role]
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
    # [invocation.orca]: Method A terminal TUI contract (plan 18.1, spec section 4).
    orca = inv.get("orca")
    if not isinstance(orca, dict):
        errors.append("[invocation.orca] block missing")
    else:
        for key, value in ORCA_FIXED.items():
            require(orca.get(key) == value, f"Orca {key} must be {value!r}")
        require(orca.get("write_gate") == WRITE_GATE[role], "Orca write gate for role")
        require(orca.get("permission_answerer") == PERMISSION_ANSWERER[role], "Permission answerer (D7)")
        argv = orca.get("argv_template")
        require(isinstance(argv, list) and all(isinstance(a, str) for a in argv), "Orca argv_template must be a string array")
        if isinstance(argv, list):
            require(argv == expected_orca_argv(role), "Orca argv differs from approved model/effort/native-flag template")
            require(not any(RISK.search(a) or a in DANGEROUS_VALUE for a in argv), "Forbidden bypass in Orca argv")
            require(argv and argv[0] == CLIS[role] and argv[-1] == "{prompt}", "Orca argv shape")
        if role == "reviewer":
            require(orca.get("report_capture") == "provider_session_record_hash_checked", "Reviewer capture protocol")
    require("execute_worker_stage" not in repr(data), "Legacy execute_worker_stage capability must be absent")
    q = data["questions"]
    require(q.get("answers_worker_questions") is coordinator and q.get("questions_file") == QUESTIONS_FILE, "Question authority/path")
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
    cannot = set(scope.get("cannot", []))
    approval_denial = "approve_gate_or_own_permissions" if coordinator else "approve_permissions"
    require((COMMON_DENIES | {approval_denial}) <= cannot, "Common prohibitions")
    if coordinator:
        require(COORDINATOR_CAN <= set(scope.get("can", [])), "Coordinator dispatch and in-scope D7 capabilities")
    if not orchestrator:
        require({"write_state", "sync_active_wave_status", "commit", "push", "merge_other_task"} <= cannot, "Integration/state prohibitions")
    if role != "gate":
        require("merge_own_task" in cannot, "Same-Task merge authority")
    if role != "developer":
        require("edit_application_code" in cannot, "Application code boundary")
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


def load_roles() -> dict[str, dict]:
    return {role: tomllib.loads((ROOT / ".orca/agents" / (role + ".toml")).read_text(encoding="utf-8"))
            for role in ORDER}


def validate_tier_text(name: str, text: str) -> list[str]:
    """Tier vocabulary is exact; CERTIFIED may appear only in a negated (unreachable-tier) sentence."""
    errors = []
    for tier in TIERS:
        if not re.search(rf"\b{tier}\b", text):
            errors.append(f"{name}: admission tier {tier} missing")
    for number, line in enumerate(text.splitlines(), 1):
        # Line numbers only: a matched line can contain tier names and must not be echoed.
        if re.search(r"\bCERTIFIED\b", line) and not NEGATION.search(line):
            errors.append(f"{name}: line {number} claims CERTIFIED without a negation")
    return errors


def validate_roadmap(text: str, roles: dict[str, dict]) -> list[str]:
    """Roadmap section 2 must match the TOML models and efforts; section 3 and 5 vocabulary must hold."""
    errors = []
    lines = text.splitlines()
    starts = [i for i, line in enumerate(lines) if line.startswith("## 2.")]
    ends = [i for i, line in enumerate(lines) if line.startswith("## 3.")]
    if not starts or not ends or ends[0] <= starts[0]:
        return ["Roadmap section 2 not found"]
    rows = {}
    for line in lines[starts[0]:ends[0]]:
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) >= 3 and cells[0] in ROADMAP_ROLE:
            rows[ROADMAP_ROLE[cells[0]]] = cells
    for role in ORDER:
        cells = rows.get(role)
        if cells is None:
            errors.append(f"Roadmap section 2 has no row for {role}")
            continue
        model, effort = cells[1].split("/")[-1].strip(), cells[2]
        provider = roles[role]["provider"]
        if model != MODELS[role] or provider.get("model") != model:
            errors.append(f"Roadmap/TOML model disagreement: {role}")
        if effort != expected_effort(role) or provider.get("reasoning_effort") != effort:
            errors.append(f"Roadmap/TOML effort disagreement: {role}")
        orca = roles[role]["invocation"].get("orca", {})
        if orca.get("admission") != "supervised_functional" or orca.get("isolation") != "uncertified":
            errors.append(f"Roadmap/TOML admission tier disagreement: {role}")
    if "`.github/tasks/task-{task_dir}/`" not in text:
        errors.append("Roadmap section 5 lacks the Task-directory layout")
    if "Method A" not in text:
        errors.append("Roadmap lacks Method A")
    errors.extend(validate_tier_text("Roadmap", text))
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
    roles = load_roles()
    errors.extend(validate_roadmap((ROOT / ".github/tasks/Roadmap.md").read_text(encoding="utf-8"), roles))
    for rel in TIER_DOCS[1:]:
        errors.extend(validate_tier_text(rel, (ROOT / rel).read_text(encoding="utf-8")))
    return errors


def supervised_line(role: str, data: dict) -> str:
    orca = data["invocation"]["orca"]
    return (f"[SUPERVISED] {role}: tier={orca['admission'].upper()} model={MODELS[role]} "
            f"effort={expected_effort(role)} write_gate={orca['write_gate']} "
            f"permission_answerer={orca['permission_answerer']} isolation={orca['isolation']} "
            f"write_check={orca['write_check']} admission=per-Task (not read or granted here)")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", action="store_true", help="Check installed help declarations")
    parser.add_argument("--ready", action="store_true", help="Require catalog and verified runtime; unverified exits 2")
    parser.add_argument("--supervised", action="store_true",
                        help="Report the SUPERVISED_FUNCTIONAL contract per role (report only; grants nothing)")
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
            argv = [*data["invocation"].get("candidate_command", data["invocation"].get("candidate_launch", [])),
                    *data["invocation"].get("orca", {}).get("argv_template", [])]
            available = {flag for entry in inventories[CLIS[role]]["commands"].values() for flag in entry["flags"]}
            findings.extend(f"Flag absent in installed help: {arg}" for arg in argv if arg.startswith("--") and arg not in available)
        errors.extend(f"{role}: {finding}" for finding in findings)
        if opts.supervised:
            if not findings:
                print(supervised_line(role, data))
        else:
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
    if opts.supervised:
        status = "inconsistent" if errors else "consistent"
        print(f"[REPORT] SUPERVISED_FUNCTIONAL contract {status}. No admission is granted or read here. "
              "Isolation is UNCERTIFIED for every role.")
        return 1 if errors else 0
    if not errors:
        print("[OK] TOML/YAML, sequence, declared scope, Orca invocation, Roadmap consistency and local links (not sandbox certification)")
    if opts.ready and blocked and not errors:
        print("[BLOCKED] --ready: fail-closed until a verified runtime adapter exists (exit 2)")
    return 1 if errors else 2 if blocked else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, yaml.YAMLError) as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        sys.exit(1)
