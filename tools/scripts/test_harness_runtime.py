"""HARNESS-RUNTIME-002 step C regressions: plan section 6 items 1-10 and the section 15 layout rules.

Stdlib only. No network, no provider, Orca or Git call. Every write goes to a temporary fixture.
The real state.json, the original checkout and historical artifacts are only read, and the
tracked harness directories are digested before and after the module (tearDownModule).
"""
from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import glob
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import harness_guard as guard
import harness_state as state
import validate_agents as va
from harness_privacy import findings, require_clean

ROOT = va.ROOT
VALIDATOR = Path(va.__file__).resolve()
WATCHED = (".github/tasks", ".orca/agents", "docs/harness", "tools/scripts", "AGENTS.md", "CLAUDE.md")
# Built at run time so this source file carries no personal-path literal.
PERSONAL_LITERAL = "C:" + "/Users/" + "fixture/report.md"
NOW = datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc)
_DROP = object()  # record() override value meaning "omit this field"
TEMPLATE = json.loads((ROOT / ".github/tasks/state.template.json").read_text(encoding="utf-8"))
BEFORE: dict[str, str] = {}


def tree_digest() -> dict[str, str]:
    entries = {}
    for rel in WATCHED:
        base = ROOT / rel
        if base.is_file():
            files = [base]
        elif base.is_dir():
            files = sorted(p for p in base.rglob("*") if p.is_file())
        else:
            files = []
        for path in files:
            if "__pycache__" not in path.parts:
                entries[path.relative_to(ROOT).as_posix()] = guard.file_digest(path)
    return entries


def setUpModule():
    BEFORE.clear()
    BEFORE.update(tree_digest())


def tearDownModule():
    after = tree_digest()
    changed = sorted(k for k in set(BEFORE) | set(after) if BEFORE.get(k) != after.get(k))
    if changed:
        raise AssertionError("suite changed repository files: " + ", ".join(changed))


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def put(self, rel, text="fixture\n"):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))
        return path


# ---- Section 6 item 1: TOML contract ------------------------------------------------------------

class TomlContract(unittest.TestCase):
    def setUp(self):
        self.roles = va.load_roles()

    def errors(self, role, mutate):
        data = deepcopy(self.roles[role])
        mutate(data)
        return va.validate_role(role, data)

    def test_real_contract_and_orca_block(self):
        for role in va.ORDER:
            with self.subTest(role=role):
                self.assertEqual(va.validate_role(role, self.roles[role]), [])
                orca = self.roles[role]["invocation"]["orca"]
                for key, value in va.ORCA_FIXED.items():
                    self.assertEqual(orca[key], value)
                self.assertEqual(orca["write_gate"], va.WRITE_GATE[role])
                self.assertEqual(orca["permission_answerer"], va.PERMISSION_ANSWERER[role])
                self.assertIs(self.roles[role]["invocation"]["launch_enabled"], False)

    def test_exact_model_and_effort_tokens(self):
        for role in va.ORDER:
            with self.subTest(role=role):
                argv = self.roles[role]["invocation"]["orca"]["argv_template"]
                effort = va.expected_effort(role)
                if va.CLIS[role] == "agy":
                    self.assertIn(f"{va.MODELS[role]}-{effort}", argv)
                    self.assertIn(effort, argv)
                elif va.CLIS[role] == "codex":
                    self.assertIn(va.MODELS[role], argv)
                    self.assertIn(f'model_reasoning_effort="{effort}"', argv)
                else:
                    self.assertIn(va.MODELS[role], argv)
                    self.assertIn(effort, argv)

    def test_orca_contract_mutations_rejected(self):
        def set_key(key, value):
            return lambda d, role: d["invocation"]["orca"].__setitem__(key, value)
        def swap_answerer(d, role):
            current = d["invocation"]["orca"]["permission_answerer"]
            d["invocation"]["orca"]["permission_answerer"] = "human" if current == "coordinator" else "coordinator"
        def swap_gate(d, role):
            current = d["invocation"]["orca"]["write_gate"]
            d["invocation"]["orca"]["write_gate"] = "none" if current != "none" else "native_sandbox"
        def add_flag(flag):
            return lambda d, role: d["invocation"]["orca"]["argv_template"].append(flag)
        def wrong_model(d, role):
            d["invocation"]["orca"]["argv_template"] = [
                a.replace(va.MODELS[role], "other-model") for a in d["invocation"]["orca"]["argv_template"]]
        def wrong_effort(d, role):
            effort = va.expected_effort(role)
            d["invocation"]["orca"]["argv_template"] = [
                a.replace(effort, "max") for a in d["invocation"]["orca"]["argv_template"]]
        mutations = {
            "orca block removed": lambda d, role: d["invocation"].pop("orca"),
            "structured chat as surface": set_key("surface", "structured"),
            "structured chat allowed": set_key("structured_chat", "allowed"),
            "preventive write check claimed": set_key("write_check", "preventive"),
            "certified isolation": set_key("isolation", "certified"),
            "certified admission": set_key("admission", "certified"),
            "admission not required": set_key("admission_required", False),
            "other method": set_key("method", "worker_start"),
            "answerer swapped": swap_answerer,
            "write gate changed": swap_gate,
            "bypass flag appended": add_flag("--dangerously-skip-permissions"),
            "auto permission mode appended": add_flag("--permission-mode"),
            "danger-full-access appended": add_flag("danger-full-access"),
            "model changed in argv": wrong_model,
            "effort changed in argv": wrong_effort,
        }
        for role in va.ORDER:
            for name, mutate in mutations.items():
                with self.subTest(role=role, mutation=name):
                    self.assertTrue(self.errors(role, lambda d, m=mutate, r=role: m(d, r)))

    def test_reviewer_capture_protocol_required(self):
        errors = self.errors("reviewer", lambda d: d["invocation"]["orca"].pop("report_capture"))
        self.assertIn("Reviewer capture protocol", errors)

    def test_coordinator_capabilities_and_denials(self):
        def drop_dispatch(d):
            d["scope"]["can"].remove("dispatch_worker_via_orca_terminal")
        def drop_in_scope(d):
            d["scope"]["can"].remove("answer_worker_permission_prompts_in_scope")
        def legacy_capability(d):
            d["scope"]["can"].append("execute_worker_stage")
        def old_denial(d):
            d["scope"]["cannot"] = [x for x in d["scope"]["cannot"] if x != "approve_gate_or_own_permissions"]
            d["scope"]["cannot"].append("approve_permissions")
        for name, mutate in {"dispatch removed": drop_dispatch, "in-scope answers removed": drop_in_scope,
                             "legacy execute_worker_stage": legacy_capability,
                             "approve_gate_or_own_permissions missing": old_denial}.items():
            with self.subTest(mutation=name):
                self.assertTrue(self.errors("coordinator", mutate))

    def test_layout_and_flat_paths(self):
        flat_dev = lambda d: d["scope"]["writable_paths"].__setitem__(
            1, ".github/tasks/task-{task}-dev-report.md")
        flat_questions = lambda d: d["questions"].__setitem__(
            "questions_file", ".github/tasks/task-{task}-questions.md")
        self.assertTrue(self.errors("developer", flat_dev))
        self.assertIn("Question authority/path", self.errors("developer", flat_questions))

    def test_launch_and_bypass_guards(self):
        self.assertIn("No verified adapter: launch must remain disabled",
                      self.errors("coordinator", lambda d: d["invocation"].__setitem__("launch_enabled", True)))
        self.assertTrue(self.errors("developer", lambda d: d["invocation"]["candidate_command"].append("--yolo")))

    def test_no_legacy_execute_stage_capability_anywhere(self):
        for role, data in self.roles.items():
            with self.subTest(role=role):
                self.assertNotIn("execute_worker_stage", repr(data))


# ---- Section 6 item 2: validator reports and Roadmap/TOML consistency ---------------------------

def run_validator(*args):
    return subprocess.run([sys.executable, "-B", str(VALIDATOR), *args], cwd=str(ROOT),
                          capture_output=True, text=True, timeout=120, check=False)


class ValidatorReports(unittest.TestCase):
    TOKEN = re.compile(r"\bPASS\b|\bCERTIFIED\b")

    def test_ready_exits_two_blocked_and_prints_no_pass_or_certified(self):
        result = run_validator("--ready")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIsNone(self.TOKEN.search(result.stdout + result.stderr))
        for role in va.ORDER:
            self.assertIn(f"[BLOCKED] {role}:", result.stdout)

    def test_supervised_report_grants_nothing_and_prints_no_pass_or_certified(self):
        result = run_validator("--supervised")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIsNone(self.TOKEN.search(result.stdout + result.stderr))
        self.assertEqual(result.stdout.count("[SUPERVISED] "), 6)
        self.assertIn("No admission is granted or read here", result.stdout)
        self.assertIn("UNCERTIFIED", result.stdout)

    def test_default_validation_passes_on_repository(self):
        result = run_validator()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn("[FAIL]", result.stdout)

    def test_every_role_contract_reported_in_supervised_mode(self):
        result = run_validator("--supervised")
        for role in va.ORDER:
            self.assertIn(f"[SUPERVISED] {role}: tier=SUPERVISED_FUNCTIONAL", result.stdout)


class RoadmapConsistency(unittest.TestCase):
    def setUp(self):
        self.roles = va.load_roles()
        self.text = (ROOT / ".github/tasks/Roadmap.md").read_text(encoding="utf-8")

    def test_real_roadmap_matches_tomls(self):
        self.assertEqual(va.validate_roadmap(self.text, self.roles), [])

    def test_effort_disagreement_detected(self):
        changed = re.sub(r"(\| Developer\s*\|[^\n]*?\|\s*)medium(\s*\|)", r"\1high\2", self.text, count=1)
        self.assertNotEqual(changed, self.text)
        self.assertIn("Roadmap/TOML effort disagreement: developer", va.validate_roadmap(changed, self.roles))

    def test_model_disagreement_detected(self):
        roles = deepcopy(self.roles)
        roles["reviewer"]["provider"]["model"] = "gpt-6.1-sol"
        self.assertIn("Roadmap/TOML model disagreement: reviewer", va.validate_roadmap(self.text, roles))

    def test_admission_tier_disagreement_detected(self):
        roles = deepcopy(self.roles)
        roles["qa"]["invocation"]["orca"]["admission"] = "controlled_probe"
        self.assertIn("Roadmap/TOML admission tier disagreement: qa", va.validate_roadmap(self.text, roles))

    def test_missing_tier_vocabulary_detected(self):
        self.assertTrue(any("CONTROLLED_PROBE" in e for e in
                            va.validate_roadmap(self.text.replace("CONTROLLED_PROBE", "PROBE_ONLY"), self.roles)))

    def test_certified_claim_detected_without_echoing_line(self):
        claimed = self.text + "\nDeveloper is CERTIFIED for isolation.\n"
        errors = va.validate_roadmap(claimed, self.roles)
        self.assertTrue(any("claims CERTIFIED without a negation" in e for e in errors))
        self.assertFalse(any("Developer is" in e for e in errors))

    def test_negated_certified_sentence_accepted(self):
        sample = ("`SUPERVISED_FUNCTIONAL` ok\n`CONTROLLED_PROBE` ok\n"
                  "| `CERTIFIED` | A property | **No role qualifies today.** |\n")
        self.assertEqual(va.validate_tier_text("sample", sample), [])

    def test_missing_roadmap_section_two(self):
        self.assertEqual(va.validate_roadmap("## 1. Scope\n", self.roles), ["Roadmap section 2 not found"])

    def test_roadmap_layout_placeholder_required(self):
        changed = self.text.replace("`.github/tasks/task-{task_dir}/`", "`.github/tasks/`")
        self.assertIn("Roadmap section 5 lacks the Task-directory layout", va.validate_roadmap(changed, self.roles))


# ---- Section 6 item 3: admission ----------------------------------------------------------------

class Admission(Fixture):
    def control(self, records=None, task="TEST-1", state_file=True):
        (self.root / ".github/tasks").mkdir(parents=True, exist_ok=True)
        if state_file:
            data = {"schema_version": 2, "task": task, "status": "planned",
                    "launch": {"method": "orca_terminal_tui", "admissions": records or []}}
            (self.root / ".github/tasks/state.json").write_text(json.dumps(data), encoding="utf-8")
        return self.root

    def record(self, **overrides):
        contract = guard.role_config("developer")["provider"]
        base = {"record_id": "ADM-1", "task": "TEST-1", "role": "developer", "tier": "supervised_functional",
                "recorded_by": "human", "human": True, "expires_at": (NOW + timedelta(days=1)).isoformat(),
                "approved_by": "fixture-approver", "decided_at": (NOW - timedelta(hours=1)).isoformat(),
                "model": contract["model"], "effort": contract["reasoning_effort"]}
        base.update(overrides)
        for key in [k for k, v in base.items() if v is _DROP]:
            del base[key]
        return base

    def admit(self, records, role="developer", task="TEST-1"):
        return guard.admit(self.control(records), task, role, now=NOW)

    def test_valid_human_record_passes_for_its_role(self):
        result = self.admit([self.record()])
        self.assertEqual((result["status"], result["role"], result["record_id"]), ("PASS", "developer", "ADM-1"))

    def test_valid_record_for_another_role_in_same_task_is_not_inherited(self):
        with self.assertRaisesRegex(guard.Blocked, "ADMISSION_MISSING"):
            self.admit([self.record(role="reviewer")], role="developer")

    def test_missing_record_blocks(self):
        with self.assertRaisesRegex(guard.Blocked, "ADMISSION_MISSING"):
            self.admit([])

    def test_expired_record_blocks(self):
        with self.assertRaisesRegex(guard.Blocked, "ADMISSION_EXPIRED"):
            self.admit([self.record(expires_at=(NOW - timedelta(days=1)).isoformat())])

    def test_wrong_task_record_blocks(self):
        with self.assertRaisesRegex(guard.Blocked, "ADMISSION_WRONG_TASK"):
            self.admit([self.record(task="OTHER-1")])

    def test_self_authored_record_blocks(self):
        with self.assertRaisesRegex(guard.Blocked, "ADMISSION_SELF_AUTHORED"):
            self.admit([self.record(recorded_by="orchestrator", human=False)])

    def test_non_human_record_blocks(self):
        with self.assertRaisesRegex(guard.Blocked, "ADMISSION_NON_HUMAN"):
            self.admit([self.record(recorded_by="automation", human=True)])
        with self.assertRaisesRegex(guard.Blocked, "ADMISSION_NON_HUMAN"):
            self.admit([self.record(recorded_by="human", human=False)])

    def test_wrong_tier_blocks(self):
        with self.assertRaisesRegex(guard.Blocked, "ADMISSION_TIER"):
            self.admit([self.record(tier="certified")])

    def test_invalid_or_naive_expiry_blocks(self):
        with self.assertRaisesRegex(guard.Blocked, "ADMISSION_EXPIRY_INVALID"):
            self.admit([self.record(expires_at="soon")])
        naive = (NOW.replace(tzinfo=None) + timedelta(days=1)).isoformat()
        with self.assertRaisesRegex(guard.Blocked, "ADMISSION_EXPIRY_INVALID"):
            self.admit([self.record(expires_at=naive)])

    def test_state_of_another_task_blocks(self):
        with self.assertRaisesRegex(guard.Blocked, "ADMISSION_WRONG_TASK"):
            guard.admit(self.control([self.record()], task="OTHER-1"), "TEST-1", "developer", now=NOW)

    def test_missing_state_blocks(self):
        with self.assertRaisesRegex(guard.Blocked, "ADMISSION_MISSING"):
            guard.admit(self.control(state_file=False), "TEST-1", "developer", now=NOW)

    def test_expired_record_does_not_hide_a_valid_one(self):
        result = self.admit([self.record(record_id="OLD", expires_at=(NOW - timedelta(days=1)).isoformat()),
                             self.record(record_id="NEW")])
        self.assertEqual(result["record_id"], "NEW")

    def test_admit_is_read_only(self):
        control = self.control([self.record()])
        state_path = control / ".github/tasks/state.json"
        before = state_path.read_bytes()
        guard.admit(control, "TEST-1", "developer", now=NOW)
        self.assertEqual(state_path.read_bytes(), before)
        self.assertEqual(sorted(p.name for p in (control / ".github/tasks").iterdir()), ["state.json"])

    def test_pass_carries_process_control_label(self):
        result = self.admit([self.record()])
        self.assertEqual(result["label"], "process control, not authentication")
        self.assertIn("process control, not authentication", guard.admit.__doc__)

    # R2: the record must bind the Task, role, tier, exact model and effort of the role TOML,
    # a non-empty record id, a human approver and a decision time.

    def assert_rejected(self, reason, **overrides):
        with self.assertRaisesRegex(guard.Blocked, reason):
            self.admit([self.record(**overrides)])

    def test_missing_or_empty_record_id_blocks(self):
        self.assert_rejected("ADMISSION_RECORD_ID", record_id=_DROP)
        self.assert_rejected("ADMISSION_RECORD_ID", record_id="")
        self.assert_rejected("ADMISSION_RECORD_ID", record_id="ADM 1")
        self.assert_rejected("ADMISSION_RECORD_ID", record_id=7)

    def test_missing_or_non_human_approver_blocks(self):
        self.assert_rejected("ADMISSION_APPROVER", approved_by=_DROP)
        self.assert_rejected("ADMISSION_APPROVER", approved_by="   ")
        self.assert_rejected("ADMISSION_APPROVER", approved_by="developer")
        self.assert_rejected("ADMISSION_APPROVER", approved_by=None)

    def test_missing_invalid_naive_or_future_decision_time_blocks(self):
        self.assert_rejected("ADMISSION_DECISION_TIME", decided_at=_DROP)
        self.assert_rejected("ADMISSION_DECISION_TIME", decided_at="yesterday")
        self.assert_rejected("ADMISSION_DECISION_TIME",
                             decided_at=(NOW - timedelta(hours=1)).replace(tzinfo=None).isoformat())
        self.assert_rejected("ADMISSION_DECISION_TIME", decided_at=(NOW + timedelta(hours=1)).isoformat())

    def test_missing_or_mismatched_model_blocks(self):
        self.assert_rejected("ADMISSION_MODEL", model=_DROP)
        self.assert_rejected("ADMISSION_MODEL", model="claude-sonnet-5-5")

    def test_missing_or_mismatched_effort_blocks(self):
        self.assert_rejected("ADMISSION_EFFORT", effort=_DROP)
        self.assert_rejected("ADMISSION_EFFORT", effort="high")

    def test_missing_tier_blocks(self):
        self.assert_rejected("ADMISSION_TIER", tier=_DROP)

    def test_record_without_role_is_not_admission_for_the_role(self):
        with self.assertRaisesRegex(guard.Blocked, "ADMISSION_MISSING"):
            self.admit([self.record(role=_DROP)])

    def test_contract_comes_from_role_toml_not_from_the_record(self):
        contract = guard.role_config("developer")["provider"]
        self.assertEqual(contract["model"], "claude-haiku-5-5")
        self.assertEqual(contract["reasoning_effort"], "medium")
        self.assertEqual(self.admit([self.record()])["status"], "PASS")


# ---- Section 6 item 4: detective write verification ---------------------------------------------

WRITE_TREE = (".github/tasks/state.json", ".github/tasks/task-test-1/task-TEST-1-dev-report.md",
              ".github/tasks/task-test-1/task-TEST-1-qa.md", ".github/tasks/task-test-1/task-TEST-1-gate.md",
              ".github/tasks/task-test-1/task-TEST-1-review.md",
              ".github/tasks/task-test-1/task-TEST-1-handoff.md",
              ".github/tasks/task-test-1/evidence/task-TEST-1-cli.json",
              ".github/tasks/task-test-1/context/abc/manifest.json", "src/app.py", ".git/HEAD")


class WriteVerification(Fixture):
    def setUp(self):
        super().setUp()
        for rel in WRITE_TREE:
            self.put(rel)

    def run_write(self, role, change, extra=None):
        before = guard.snapshot_tree(self.root)
        change()
        return guard.verify_writes(before, guard.snapshot_tree(self.root), role, "TEST-1", extra)

    def reasons(self, report):
        return {v["reason"] for v in report["violations"]}

    def test_reviewer_any_write_is_detected(self):
        report = self.run_write("reviewer", lambda: self.put(".github/tasks/task-test-1/task-TEST-1-review.md", "r\n"))
        self.assertEqual((report["status"], self.reasons(report)), ("FAIL", {"OUTSIDE_ALLOWLIST"}))
        self.assertEqual(report["check"], "detective")
        self.assertEqual(report["enforcement"], "none")

    def test_developer_outside_allowlist_is_detected_and_handoff_allowance_accepted(self):
        report = self.run_write("developer", lambda: self.put("src/app.py", "changed\n"))
        self.assertEqual(self.reasons(report), {"OUTSIDE_ALLOWLIST"})
        allowed = self.run_write("developer", lambda: self.put("src/app.py", "changed-again\n"), extra=["src/app.py"])
        self.assertEqual(allowed["status"], "PASS")

    def test_developer_report_write_allowed(self):
        report = self.run_write("developer", lambda: self.put(".github/tasks/task-test-1/task-TEST-1-dev-report.md", "x\n"))
        self.assertEqual(report["status"], "PASS")

    def test_state_write_by_non_orchestrator_is_detected_even_with_extra_allow(self):
        report = self.run_write("developer", lambda: self.put(".github/tasks/state.json", "{}\n"),
                                extra=[".github/tasks/state.json"])
        self.assertEqual(self.reasons(report), {"STATE_WRITE_BY_NON_ORCHESTRATOR"})

    def test_qa_report_and_evidence_allowed_code_write_detected(self):
        ok = self.run_write("qa", lambda: (self.put(".github/tasks/task-test-1/task-TEST-1-qa.md", "q\n"),
                                           self.put(".github/tasks/task-test-1/evidence/task-TEST-1-cli.json", "{}\n")))
        self.assertEqual(ok["status"], "PASS")
        bad = self.run_write("qa", lambda: self.put("src/app.py", "changed\n"))
        self.assertEqual(self.reasons(bad), {"OUTSIDE_ALLOWLIST"})

    def test_gate_writes_only_its_report_and_questions(self):
        self.assertEqual(self.run_write("gate", lambda: self.put(".github/tasks/task-test-1/task-TEST-1-gate.md", "g\n"))["status"], "PASS")
        bad = self.run_write("gate", lambda: self.put(".github/tasks/task-test-1/task-TEST-1-qa.md", "x\n"))
        self.assertEqual(self.reasons(bad), {"OUTSIDE_ALLOWLIST"})

    def test_orchestrator_writes_control_artifacts_only(self):
        ok = self.run_write("orchestrator", lambda: (
            self.put(".github/tasks/state.json", "{}\n"),
            self.put(".github/tasks/task-test-1/task-TEST-1-handoff.md", "h\n"),
            self.put(".github/tasks/task-test-1/context/abc/manifest.json", "{}\n")))
        self.assertEqual(ok["status"], "PASS")
        bad = self.run_write("orchestrator", lambda: self.put("src/app.py", "changed\n"))
        self.assertEqual(self.reasons(bad), {"OUTSIDE_ALLOWLIST"})

    def test_link_change_is_refused(self):
        before = {"entries": {"a/link": {"type": "file", "sha256": "0" * 64}}}
        after = {"entries": {"a/link": {"type": "link"}}}
        report = guard.verify_writes(before, after, "developer", "TEST-1")
        self.assertEqual(self.reasons(report), {"LINK_REFUSED"})

    def test_real_symlink_refused_when_host_permits(self):
        link = self.root / ".github/tasks/task-test-1/link"
        try:
            link.symlink_to(self.root / "src", target_is_directory=True)
        except OSError:
            self.skipTest("NOT RUN: host does not permit symlink fixtures; synthetic LINK_REFUSED test covers the rule")
        report = guard.verify_writes({"entries": {}}, guard.snapshot_tree(self.root), "developer", "TEST-1")
        self.assertIn("LINK_REFUSED", self.reasons(report))

    def test_snapshot_includes_pycache_excludes_only_git_and_has_no_absolute_paths(self):
        # R2-1: only .git is excluded; bytecode directories are inventoried like any other directory.
        self.put("__pycache__/x.pyc", "bytes\n")
        self.put("src/__pycache__/y.cpython-313.pyc", "bytes\n")
        snap = guard.snapshot_tree(self.root)
        self.assertIn("__pycache__/x.pyc", snap["entries"])
        self.assertIn("src/__pycache__/y.cpython-313.pyc", snap["entries"])
        self.assertFalse(any(k == ".git" or k.startswith(".git/") for k in snap["entries"]))
        self.assertEqual(snap["excluded"], [".git"])
        text = json.dumps(snap)
        self.assertNotIn(str(self.root), text)
        self.assertEqual(findings(text), [])

    def test_allowlist_traversal_and_absolute_forms_rejected(self):
        for value in ("../x", "/abs/x", "C:/x", "a/./b", "a//b", "a/../b"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                guard.allow_pattern(value)

    def test_case_alias_and_traversal_refused_by_resolve(self):
        with self.assertRaises(guard.Blocked):
            guard.resolve(self.root, "SRC/app.py")
        with self.assertRaises(ValueError):
            guard.resolve(self.root, "../outside.txt", exists=False)

    def test_junction_alias_refused(self):
        with patch.object(Path, "is_junction", return_value=True):
            with self.assertRaises(ValueError):
                guard.resolve(self.root, "src/app.py")


# ---- Section 6 item 5 and 6: state machine and return flow -------------------------------------

class StateMachine(Fixture):
    def setUp(self):
        super().setUp()
        self.control = self.root
        (self.control / ".github/tasks").mkdir(parents=True)
        self.data = state.init_state(self.control, deepcopy(TEMPLATE), "TEST-1", "master", "a" * 40,
                                     "orca_terminal_tui", None)

    def ev(self, event, **kw):
        return state.apply_event(self.data, event, **kw)

    def stage(self, dispatch, role, outcome="done"):
        state.begin(self.data, dispatch, role)
        state.finish(self.data, dispatch, outcome)

    def test_legal_path_to_done(self):
        self.assertEqual(self.ev("start-implement")["status"], "implement")
        self.stage("D1", "developer")
        self.assertEqual(self.ev("developer-done")["status"], "review")
        self.stage("R1", "reviewer")
        self.assertEqual(self.ev("reviewer-pass")["status"], "qa")
        self.stage("Q1", "qa")
        self.assertEqual(self.ev("qa-pass")["status"], "gate")
        self.stage("G1", "gate")
        self.assertEqual(self.ev("gate-pass")["status"], "user-approve")
        self.assertEqual(self.ev("human-approve", human_ref="HUMAN-1")["status"], "done")

    def test_illegal_and_unknown_transitions_refused(self):
        with self.assertRaisesRegex(state.Refused, "ILLEGAL_TRANSITION"):
            self.ev("qa-pass")
        with self.assertRaisesRegex(state.Refused, "EVENT_UNKNOWN"):
            self.ev("bogus-event")
        self.ev("start-implement")
        with self.assertRaisesRegex(state.Refused, "ILLEGAL_TRANSITION"):
            self.ev("qa-pass")

    def test_verdict_needs_finished_stage_worker(self):
        self.ev("start-implement")
        with self.assertRaisesRegex(state.Refused, "NO_COMPLETED_WORKER_FOR_STAGE"):
            self.ev("developer-done")
        state.begin(self.data, "D1", "developer")
        with self.assertRaisesRegex(state.Refused, "ACTIVE_WORKER"):
            self.ev("developer-done")
        state.finish(self.data, "D1", "failed")
        with self.assertRaisesRegex(state.Refused, "NO_COMPLETED_WORKER_FOR_STAGE"):
            self.ev("developer-done")
        self.assertEqual((self.data["status"], self.data["returns"]), ("implement", 0))

    def test_one_active_worker_role_match_and_id_reuse(self):
        self.ev("start-implement")
        state.begin(self.data, "D1", "developer")
        with self.assertRaisesRegex(state.Refused, "ACTIVE_WORKER"):
            state.begin(self.data, "D2", "developer")
        with self.assertRaisesRegex(state.Refused, "ACTIVE_WORKER"):
            state.begin(self.data, "D2", "reviewer")
        state.finish(self.data, "D1", "failed")
        with self.assertRaisesRegex(state.Refused, "DISPATCH_ID_REUSED"):
            state.begin(self.data, "D1", "developer")
        with self.assertRaisesRegex(state.Refused, "DISPATCH_ROLE_MISMATCH"):
            state.begin(self.data, "D3", "reviewer")

    def test_dispatch_refused_in_planned_and_finish_guards(self):
        with self.assertRaisesRegex(state.Refused, "DISPATCH_NOT_ALLOWED_IN_STATE"):
            state.begin(self.data, "D1", "developer")
        self.ev("start-implement")
        state.begin(self.data, "D1", "developer")
        with self.assertRaisesRegex(state.Refused, "NO_MATCHING_ACTIVE_WORKER"):
            state.finish(self.data, "NOPE", "done")
        with self.assertRaisesRegex(state.Refused, "OUTCOME_INVALID"):
            state.finish(self.data, "D1", "maybe")

    def test_return_counted_once_per_verdict_and_third_return_forces_review(self):
        self.ev("start-implement")
        self.stage("D1", "developer")
        self.ev("developer-done")
        self.stage("R1", "reviewer")
        first = self.ev("reviewer-reject", verdict_id="V1", finding_ids=["F1"])
        self.assertEqual((first["status"], first["returns"]), ("fixing", 1))
        again = self.ev("reviewer-reject", verdict_id="V1")
        self.assertEqual((again["status"], again["returns"], len(again["returns_log"])), ("fixing", 1, 1))
        for n, verdict in ((2, "V2"), (3, "V3")):
            self.stage(f"D{n}", "developer")
            self.ev("developer-done")
            self.stage(f"R{n}", "reviewer")
            self.ev("reviewer-reject", verdict_id=verdict)
        self.assertEqual((self.data["status"], self.data["returns"], self.data["stage"]),
                         ("coordinator-review", 3, "coordinator"))
        self.assertEqual([r["verdict_id"] for r in self.data["returns_log"]], ["V1", "V2", "V3"])
        with self.assertRaisesRegex(state.Refused, "DISPATCH_NOT_ALLOWED_IN_STATE"):
            state.begin(self.data, "D9", "developer")
        with self.assertRaisesRegex(state.Refused, "HUMAN_RECORD_REQUIRED"):
            self.ev("human-continue")
        resumed = self.ev("human-continue", human_ref="HUMAN-CONTINUE-1")
        self.assertEqual((resumed["status"], resumed["returns"], len(resumed["continuations"])), ("fixing", 3, 1))
        state.begin(self.data, "D9", "developer")

    def test_qa_fail_and_gate_fixing_consume_returns(self):
        self.ev("start-implement")
        self.stage("D1", "developer")
        self.ev("developer-done")
        self.stage("R1", "reviewer")
        self.ev("reviewer-pass")
        self.stage("Q1", "qa")
        fail = self.ev("qa-fail", verdict_id="VQ1")
        self.assertEqual((fail["status"], fail["returns"]), ("fixing", 1))
        self.stage("D2", "developer")
        self.ev("developer-done")
        self.stage("R2", "reviewer")
        self.ev("reviewer-pass")
        self.stage("Q2", "qa")
        self.ev("qa-pass")
        self.stage("G1", "gate")
        gate = self.ev("gate-fixing", verdict_id="VG1")
        self.assertEqual((gate["status"], gate["returns"]), ("fixing", 2))

    def test_gate_replan_consumes_no_return_and_does_not_reset(self):
        self.ev("start-implement")
        self.stage("D1", "developer")
        self.ev("developer-done")
        self.stage("R1", "reviewer")
        self.ev("reviewer-reject", verdict_id="V1")
        self.stage("D2", "developer")
        self.ev("developer-done")
        self.stage("R2", "reviewer")
        self.ev("reviewer-pass")
        self.stage("Q1", "qa")
        self.ev("qa-pass")
        self.stage("G1", "gate")
        replan = self.ev("gate-replan")
        self.assertEqual((replan["status"], replan["returns"], len(replan["returns_log"])), ("planned", 1, 1))
        self.assertEqual(self.ev("start-implement")["returns"], 1)

    def test_fixing_path_reruns_reviewer_before_qa(self):
        self.ev("start-implement")
        self.stage("D1", "developer")
        self.ev("developer-done")
        self.stage("R1", "reviewer")
        self.ev("reviewer-reject", verdict_id="V1")
        self.stage("D2", "developer")
        self.ev("developer-done")
        self.assertEqual(self.data["status"], "review")
        with self.assertRaisesRegex(state.Refused, "ILLEGAL_TRANSITION"):
            self.ev("qa-pass")
        self.stage("R2", "reviewer")
        self.assertEqual(self.ev("reviewer-pass")["status"], "qa")

    def test_return_routes_and_owners(self):
        self.ev("start-implement")
        self.stage("D1", "developer")
        self.ev("developer-done")
        self.stage("R1", "reviewer")
        routed = self.ev("reviewer-reject", verdict_id="V1")
        self.assertEqual((routed["status"], routed["stage"]), ("fixing", "developer"))
        self.stage("D2", "developer")
        self.ev("developer-done")
        self.stage("R2", "reviewer")
        self.ev("reviewer-pass")
        self.stage("Q1", "qa")
        self.ev("qa-pass")
        self.stage("G1", "gate")
        passed = self.ev("gate-pass")
        self.assertEqual((passed["status"], passed["stage"]), ("user-approve", "human"))

    def test_v1_read_and_v2_write(self):
        v1 = {"schema_version": 1, "task": "TEST-1", "status": "planned", "stage": "coordinator",
              "returns": 0, "active_worker": None, "worktrees": [], "pending_questions": [],
              "human_approvals": [], "events": []}
        state.validate(v1)
        upgraded = state.upgrade(v1)
        self.assertEqual(upgraded["schema_version"], 2)
        for key, value in v1.items():
            if key != "schema_version":
                self.assertEqual(upgraded[key], value)
        for key in ("launch", "dispatches", "returns_log", "continuations"):
            self.assertIn(key, upgraded)
        state.save(self.control, upgraded)
        self.assertEqual(state.load(self.control)["schema_version"], 2)

    def test_unknown_schema_refused(self):
        with self.assertRaisesRegex(state.Refused, "STATE_SCHEMA_UNKNOWN"):
            state.validate({"schema_version": 3, "status": "planned", "returns": 0, "active_worker": None})

    def test_atomic_replace_failure_keeps_original(self):
        state.save(self.control, self.data)
        target = self.control / ".github/tasks/state.json"
        before = target.read_bytes()
        changed = deepcopy(self.data)
        changed["returns"] = 2
        with patch.object(state.os, "replace", side_effect=OSError("fixture")):
            with self.assertRaises(OSError):
                state.save(self.control, changed)
        self.assertEqual(target.read_bytes(), before)
        self.assertEqual(glob.glob(str(self.control / ".github/tasks/.state-*")), [])

    def test_lock_blocks_second_writer_and_is_released(self):
        lock = self.control / ".github/tasks/.harness-state.lock"
        with state.state_lock(self.control):
            self.assertTrue(lock.exists())
            with self.assertRaisesRegex(state.Refused, "STATE_LOCKED"):
                with state.state_lock(self.control):
                    pass
        self.assertFalse(lock.exists())
        with state.state_lock(self.control):
            pass

    def test_only_orchestrator_writes_state(self):
        with self.assertRaisesRegex(state.Refused, "STATE_WRITER_ROLE"):
            state.require_orchestrator("developer")
        state.require_orchestrator("orchestrator")

    def test_occupied_state_replacement_requires_done_and_archive(self):
        occupied = dict(self.data, status="user-approve")
        state.save(self.control, occupied)
        with self.assertRaisesRegex(state.Refused, "STATE_OCCUPIED"):
            state.init_state(self.control, deepcopy(TEMPLATE), "TEST-2", "master", "b" * 40, "orca_terminal_tui", "X")
        done = dict(self.data, status="done")
        state.save(self.control, done)
        with self.assertRaisesRegex(state.Refused, "STATE_ARCHIVE_NAME_REQUIRED"):
            state.init_state(self.control, deepcopy(TEMPLATE), "TEST-2", "master", "b" * 40, "orca_terminal_tui", None)
        fresh = state.init_state(self.control, deepcopy(TEMPLATE), "TEST-2", "master", "b" * 40,
                                 "orca_terminal_tui", "FIXTURE-ARCHIVE")
        self.assertEqual((fresh["task"], fresh["status"]), ("TEST-2", "planned"))
        # R4: the archive of a finished Task lands in that Task's directory, not the flat tasks folder.
        archive = self.control / ".github/tasks/task-test-1/state.FIXTURE-ARCHIVE.json"
        self.assertEqual(json.loads(archive.read_text(encoding="utf-8"))["status"], "done")
        self.assertFalse((self.control / ".github/tasks/state.FIXTURE-ARCHIVE.json").exists())
        state.save(self.control, dict(done))
        with self.assertRaisesRegex(state.Refused, "STATE_ARCHIVE_EXISTS"):
            state.init_state(self.control, deepcopy(TEMPLATE), "TEST-3", "master", "c" * 40,
                             "orca_terminal_tui", "FIXTURE-ARCHIVE")

    def test_other_task_state_is_not_taken_over(self):
        with self.assertRaisesRegex(state.Refused, "STATE_OTHER_TASK"):
            state.owned_by(self.data, "OTHER-1")
        with self.assertRaisesRegex(state.Refused, "STATE_MISSING"):
            state.owned_by(None, "TEST-1")


# ---- Section 6 item 7: capture (partial) --------------------------------------------------------

class Capture(Fixture):
    def test_verbatim_capture_hash_equals_source(self):
        text = "## Review\n\nVerbatim finding text.\n"
        source = self.put(".github/tasks/task-test-1/task-TEST-1-review.md", text)
        captured = self.root / "capture.md"
        captured.write_bytes(source.read_bytes())
        self.assertEqual(guard.file_digest(captured), guard.digest(text.encode("utf-8")))
        self.assertEqual(guard.file_digest(captured), guard.file_digest(source))

    def test_leaking_reviewer_text_blocks_capture(self):
        leak = f"Finding cites {PERSONAL_LITERAL}\n"
        self.assertIn("personal-path", findings(leak))
        with self.assertRaisesRegex(ValueError, "PRIVACY"):
            require_clean(leak)

    def test_truncated_transcript_marker_rejected(self):
        self.skipTest("NOT RUN: no capture tool implements a truncation-marker check in the step C "
                      "allowlist; recorded as a BLOCKED question for the Coordinator")


# ---- Section 6 item 8: privacy and paths --------------------------------------------------------

class Privacy(Fixture):
    SCANNED = (".github/tasks/Roadmap.md", "AGENTS.md", "docs/harness/orca-native.md",
               "tools/scripts/validate_agents.py", "tools/scripts/harness_guard.py",
               "tools/scripts/harness_state.py", "tools/scripts/harness_privacy.py",
               *(f".orca/agents/{role}.toml" for role in va.ORDER))

    def test_changed_governance_and_tooling_have_no_personal_paths_or_secrets(self):
        for rel in self.SCANNED:
            with self.subTest(path=rel):
                self.assertEqual(findings((ROOT / rel).read_text(encoding="utf-8")), [])

    def test_placeholders_are_not_findings(self):
        self.assertEqual(findings("workdir=<TASK_WORKTREE>; password=<REDACTED>"), [])

    def test_leak_families_are_categorised_not_echoed(self):
        sample_token = "sk-" + "x" * 24
        self.assertEqual(findings(PERSONAL_LITERAL), ["personal-path"])
        self.assertEqual(findings(sample_token), ["secret"])

    def test_inc2_style_missing_prefix_rejected_in_task_layout(self):
        good = self.put(".github/tasks/task-test-1/evidence/task-TEST-1-qa-checks.log")
        self.assertTrue(good.is_file())
        self.assertEqual(
            guard.handoff_inputs(self.root, "TEST-1",
                                 [".github/tasks/task-test-1/evidence/task-TEST-1-qa-checks.log"], layout="task")[0]["path"],
            ".github/tasks/task-test-1/evidence/task-TEST-1-qa-checks.log")
        for wrong in (".github/tasks/task-test-1/qa-checks.log",
                      ".github/tasks/task-test-1/evidence/task-TEST-1-manifest.json"):
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                guard.handoff_inputs(self.root, "TEST-1", [wrong], layout="task")


# ---- Section 15: layout regressions -------------------------------------------------------------

class Layout(Fixture):
    def test_task_directory_is_lowercased_and_names_keep_id_spelling(self):
        self.assertEqual(guard.task_dir("SMOKE-001"), ".github/tasks/task-smoke-001")
        self.assertEqual(guard.artifact("SMOKE-001", "plan", layout="task"),
                         ".github/tasks/task-smoke-001/task-SMOKE-001-plan.md")
        self.assertEqual(guard.artifact("SMOKE-001", "evidence", "qa-checks.log", layout="task"),
                         ".github/tasks/task-smoke-001/evidence/task-SMOKE-001-qa-checks.log")

    def test_case_collision_rejected(self):
        with self.assertRaisesRegex(guard.Blocked, "TASK_ID_CASE_COLLISION"):
            guard.reject_case_collisions(["SMOKE-001", "smoke-001"])
        guard.reject_case_collisions(["SMOKE-001", "SMOKE-002"])

    def test_wave_subtask_folders(self):
        self.assertEqual(guard.wave_artifact("wave-06", "01-user-authentication", "plan", "06-01"),
                         ".github/tasks/wave-06/01-user-authentication/task-06-01-plan.md")
        for args in (("wave-6", "01-user", "plan", "06-01"), ("wave-06", "user", "plan", "06-01"),
                     ("wave-06", "01-user", "evidence", "06-01")):
            with self.subTest(args=args), self.assertRaises(ValueError):
                guard.wave_artifact(*args)

    def test_legacy_flat_names_read_but_never_written(self):
        flat = ".github/tasks/task-TEST-1-dev-report.md"
        self.assertTrue(guard.is_legacy_flat(flat))
        self.assertFalse(guard.is_legacy_flat(".github/tasks/task-test-1/task-TEST-1-dev-report.md"))
        with self.assertRaisesRegex(guard.Blocked, "LEGACY_READ_ONLY"):
            guard.assert_task_write(flat)
        guard.assert_task_write(".github/tasks/task-test-1/task-TEST-1-dev-report.md")
        self.put(flat)
        self.assertEqual(guard.handoff_inputs(self.root, "TEST-1", [flat], layout="legacy")[0]["path"], flat)
        with self.assertRaises(ValueError):
            guard.handoff_inputs(self.root, "TEST-1", [flat], layout="task")

    def test_task_layout_publication_is_owner_checked(self):
        self.put(".github/tasks/task-test-1/task-TEST-1-plan.md", "plan v1\n")
        expected = guard.digest(b"plan v1\n")
        with self.assertRaises(ValueError):
            guard.publish_context(self.root, "TEST-1", "plan", b"plan v2\n", "orchestrator", expected, layout="task")
        digest = guard.publish_context(self.root, "TEST-1", "plan", b"plan v2\n", "coordinator", expected, layout="task")
        self.assertEqual(digest, guard.digest(b"plan v2\n"))
        self.assertEqual((self.root / ".github/tasks/task-test-1/task-TEST-1-plan.md").read_bytes(), b"plan v2\n")

    def test_snapshot_paths_follow_layout(self):
        rev = "a" * 64
        self.assertEqual(guard.snapshot_rel("TEST-1", rev, "task"), f".github/tasks/task-test-1/context/{rev}")
        self.assertEqual(guard.snapshot_rel("TEST-1", rev), f".github/tasks/context/task-TEST-1/{rev}")

    def test_validator_templates_have_no_flat_write_targets(self):
        for role, entries in va.EXPECTED_WRITES.items():
            for entry in entries:
                with self.subTest(role=role, entry=entry):
                    self.assertFalse(entry.startswith(".github/tasks/task-{task}-"))
                    self.assertFalse(entry.startswith(".github/tasks/evidence/"))

    def test_legacy_flat_fixture_is_read_unchanged_and_task_layout_is_writable(self):
        # Hermetic: the legacy artifact is a fixture under self.root; no historical file is read.
        task = "TEST-1"
        legacy = ".github/tasks/task-TEST-1-dev-report.md"
        payload = b"legacy fixture report\n"
        self.put(legacy, payload.decode("utf-8"))
        # A1: a legacy flat artifact is read through the legacy layout with its bytes and SHA-256 intact.
        self.assertEqual(guard.handoff_inputs(self.root, task, [legacy], layout="legacy"),
                         [{"path": legacy, "sha256": guard.digest(payload)}])
        self.assertEqual((self.root / legacy).read_bytes(), payload)
        # A2: a legacy flat destination is refused for writing.
        with self.assertRaisesRegex(guard.Blocked, "LEGACY_READ_ONLY"):
            guard.assert_task_write(legacy)
        # A4: a legacy-only Task never gets a task-<id> directory from tooling.
        self.assertFalse((self.root / guard.task_dir(task)).exists())
        # A3: new artifacts of the same Task resolve to the Task-directory layout and are accepted.
        new = guard.artifact(task, "dev-report", layout="task")
        self.assertEqual(new, ".github/tasks/task-test-1/task-TEST-1-dev-report.md")
        guard.assert_task_write(new)
        self.put(new, "new fixture report\n")
        self.assertEqual(guard.handoff_inputs(self.root, task, [new], layout="task")[0]["path"], new)

    def test_traversal_rejected_inside_task_directory(self):
        for value in (".github/tasks/task-test-1/../../x", "task-test-1/../x"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                guard.resolve(self.root, value, exists=False)


# ---- R1: fail-closed detective snapshot ---------------------------------------------------------

class SnapshotFailClosed(Fixture):
    def test_injected_unlistable_directory_fails_closed(self):
        self.put("src/sub/file.txt")
        real_scandir = os.scandir

        def denied(path="."):
            if str(path).replace("\\", "/").rstrip("/").endswith("/src/sub"):
                raise PermissionError(13, "fixture denied", str(path))
            return real_scandir(path)

        with patch.object(os, "scandir", side_effect=denied):
            with self.assertRaises(guard.Blocked) as ctx:
                guard.snapshot_tree(self.root)
        message = str(ctx.exception)
        self.assertIn("SNAPSHOT_INCOMPLETE", message)
        self.assertIn("src/sub", message)
        self.assertNotIn(str(self.root), message)
        self.assertEqual(findings(message), [])

    def test_unlistable_root_fails_closed(self):
        self.put("file.txt")
        real_scandir = os.scandir

        def denied(path="."):
            if Path(str(path)).resolve() == self.root.resolve():
                raise PermissionError(13, "fixture denied", str(path))
            return real_scandir(path)

        with patch.object(os, "scandir", side_effect=denied):
            with self.assertRaisesRegex(guard.Blocked, "SNAPSHOT_INCOMPLETE"):
                guard.snapshot_tree(self.root)

    def test_readable_tree_still_passes_and_labels_coverage(self):
        self.put("src/app.py")
        snap = guard.snapshot_tree(self.root)
        self.assertIn("src/app.py", snap["entries"])
        self.assertIn("NOT covered", snap["coverage"])
        report = guard.verify_writes(snap, snap, "developer", "TEST-1")
        self.assertEqual(report["status"], "PASS")
        self.assertIn("NOT covered", report["coverage"])


# ---- R4: case-insensitive Task identity and archive placement -----------------------------------

class TaskIdentity(Fixture):
    def setUp(self):
        super().setUp()
        (self.root / ".github/tasks").mkdir(parents=True)

    def test_case_variant_refused_against_task_directory_artifacts(self):
        self.put(".github/tasks/task-smoke-001/task-SMOKE-001-plan.md", "p\n")
        with self.assertRaisesRegex(guard.Blocked, "TASK_ID_CASE_COLLISION"):
            guard.assert_unique_task(self.root, "smoke-001")
        with self.assertRaisesRegex(guard.Blocked, "TASK_ID_CASE_COLLISION"):
            state.init_state(self.root, deepcopy(TEMPLATE), "smoke-001", "master", "a" * 40,
                             "orca_terminal_tui", None)
        self.assertFalse((self.root / ".github/tasks/state.json").exists())

    def test_same_spelling_is_allowed(self):
        self.put(".github/tasks/task-smoke-001/task-SMOKE-001-plan.md", "p\n")
        fresh = state.init_state(self.root, deepcopy(TEMPLATE), "SMOKE-001", "master", "a" * 40,
                                 "orca_terminal_tui", None)
        self.assertEqual(fresh["task"], "SMOKE-001")
        guard.assert_unique_task(self.root, "SMOKE-001")

    def test_case_variant_refused_against_flat_legacy_and_archive_and_state(self):
        self.put(".github/tasks/task-HARNESS-HARDENING-dev-report.md", "legacy\n")
        with self.assertRaisesRegex(guard.Blocked, "TASK_ID_CASE_COLLISION"):
            guard.assert_unique_task(self.root, "harness-hardening")
        self.put(".github/tasks/task-zed-9/state.OLD.json", json.dumps({"task": "ZED-9", "status": "done"}))
        with self.assertRaisesRegex(guard.Blocked, "TASK_ID_CASE_COLLISION"):
            guard.assert_unique_task(self.root, "zed-9")
        self.put(".github/tasks/state.json", json.dumps({"task": "QUX-1", "status": "planned"}))
        with self.assertRaisesRegex(guard.Blocked, "TASK_ID_CASE_COLLISION"):
            guard.assert_unique_task(self.root, "qux-1")

    def test_unrelated_ids_and_unparseable_archive(self):
        self.put(".github/tasks/task-smoke-002/task-SMOKE-002-plan.md", "p\n")
        guard.assert_unique_task(self.root, "NEW-1")
        self.put(".github/tasks/state.BROKEN.json", "{not json")
        with self.assertRaisesRegex(guard.Blocked, "TASK_INVENTORY_UNREADABLE"):
            guard.assert_unique_task(self.root, "NEW-1")

    def test_publish_refuses_case_variant_and_writes_nothing(self):
        self.put(".github/tasks/task-smoke-001/task-SMOKE-001-plan.md", "p\n")
        with self.assertRaisesRegex(guard.Blocked, "TASK_ID_CASE_COLLISION"):
            guard.publish_context(self.root, "smoke-001", "plan", b"new\n", "coordinator",
                                  "absent", layout="task")
        self.assertEqual((self.root / ".github/tasks/task-smoke-001/task-SMOKE-001-plan.md").read_bytes(), b"p\n")
        self.assertFalse((self.root / ".github/tasks/.harness-context-lock").exists())

    def test_new_archive_lands_in_finished_task_directory_and_history_is_untouched(self):
        historical = self.put(".github/tasks/state.HIST-OLD.json", '{"task": "HIST-OLD", "status": "done"}\n')
        before = historical.read_bytes()
        finished = state.init_state(self.root, deepcopy(TEMPLATE), "TEST-1", "master", "a" * 40,
                                    "orca_terminal_tui", None)
        finished["status"] = "done"
        state.save(self.root, finished)
        state.init_state(self.root, deepcopy(TEMPLATE), "TEST-2", "master", "b" * 40,
                         "orca_terminal_tui", "FIN-ARCHIVE")
        archive = self.root / ".github/tasks/task-test-1/state.FIN-ARCHIVE.json"
        self.assertEqual(json.loads(archive.read_text(encoding="utf-8"))["task"], "TEST-1")
        self.assertFalse((self.root / ".github/tasks/state.FIN-ARCHIVE.json").exists())
        self.assertEqual(historical.read_bytes(), before)


# ---- R3: paths command through the CLI, both layouts --------------------------------------------

class PathsCli(Fixture):
    def run_paths(self, *extra):
        argv = ["harness_guard.py", "paths", "--root", str(self.root), "--task", "TEST-1", *extra]
        out = io.StringIO()
        identity = lambda p: {"branch": "fixture", "head": "0" * 40, "_common": Path(p)}  # no Git call
        with patch.object(guard, "worktree_identity", side_effect=identity), \
                patch.object(sys, "argv", argv), redirect_stdout(out):
            code = guard.main()
        return code, json.loads(out.getvalue())

    def test_default_layout_is_task_and_accepts_task_directory_reports(self):
        rel = ".github/tasks/task-test-1/task-TEST-1-dev-report.md"
        self.put(rel)
        code, payload = self.run_paths("--path", rel)
        self.assertEqual(code, 0)
        self.assertEqual(payload["inputs"][0]["path"], rel)

    def test_explicit_task_layout_accepts_task_directory_evidence(self):
        rel = ".github/tasks/task-test-1/evidence/task-TEST-1-cli.json"
        self.put(rel, "{}\n")
        code, payload = self.run_paths("--layout", "task", "--path", rel)
        self.assertEqual(code, 0)
        self.assertEqual(payload["inputs"][0]["path"], rel)

    def test_legacy_layout_reads_historical_flat_names(self):
        rel = ".github/tasks/task-TEST-1-dev-report.md"
        self.put(rel)
        code, payload = self.run_paths("--layout", "legacy", "--path", rel)
        self.assertEqual(code, 0)
        self.assertEqual(payload["inputs"][0]["path"], rel)

    def test_flat_name_is_refused_under_default_task_layout(self):
        rel = ".github/tasks/task-TEST-1-dev-report.md"
        self.put(rel)
        code, payload = self.run_paths("--path", rel)
        self.assertEqual((code, payload["status"]), (2, "BLOCKED"))
        self.assertIn("TASK_ARTIFACT_UNREGISTERED", payload["reason"])

    def test_task_directory_name_is_refused_under_legacy_layout(self):
        rel = ".github/tasks/task-test-1/task-TEST-1-dev-report.md"
        self.put(rel)
        code, payload = self.run_paths("--layout", "legacy", "--path", rel)
        self.assertEqual((code, payload["status"]), (2, "BLOCKED"))

    def test_layout_choice_is_validated_by_argparse(self):
        argv = ["harness_guard.py", "paths", "--root", str(self.root), "--task", "TEST-1",
                "--path", "x", "--layout", "flat"]
        with patch.object(sys, "argv", argv), redirect_stdout(io.StringIO()), \
                redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            guard.main()


# ---- F6: Orca handle alphabet for dispatch identifiers ------------------------------------------

class DispatchIdentifiers(unittest.TestCase):
    def fresh(self):
        return {"status": "implement", "active_worker": None, "dispatches": []}

    def test_orca_handles_accepted_by_begin_and_finish(self):
        for handle in ("term_b81e1458", "ctx_0123abcd", "term-b81e1458-71b4-4566-bf69-5bd4ad16fc01",
                       "D1", "a.b-c_d"):
            with self.subTest(handle=handle):
                data = self.fresh()
                state.begin(data, handle, "developer")
                self.assertEqual(data["active_worker"]["dispatch_id"], handle)
                state.finish(data, handle, "done")
                self.assertIsNone(data["active_worker"])
                self.assertEqual(data["dispatches"][0]["outcome"], "done")

    def test_path_like_empty_long_and_punctuated_ids_rejected(self):
        for handle in ("", "../x", "a/b", "a\\b", "C:x", "a..b", "-lead", ".lead", "x" * 81, "a b", None):
            with self.subTest(handle=repr(handle)):
                data = self.fresh()
                with self.assertRaises(ValueError):
                    state.begin(data, handle, "developer")
                self.assertEqual(data["dispatches"], [])

    def test_finish_validates_the_handle_too(self):
        data = self.fresh()
        state.begin(data, "term_ok", "developer")
        with self.assertRaises(ValueError):
            state.finish(data, "../term_ok", "done")
        self.assertEqual(data["active_worker"]["dispatch_id"], "term_ok")


# ---- F7: worktree identifiers, never local paths; explicit privacy refusals ---------------------

class WorktreeIdentifiers(Fixture):
    def setUp(self):
        super().setUp()
        (self.root / ".github/tasks").mkdir(parents=True)

    def init(self, **kw):
        options = {"worktree_id": "task", "worktree_branch": None}
        options.update(kw)
        return state.init_state(self.root, deepcopy(TEMPLATE), "TEST-1", "master", "a" * 40,
                                "orca_terminal_tui", None, options["worktree_id"], options["worktree_branch"])

    def test_init_stores_worktree_identifier_branch_and_base_not_path(self):
        data = self.init(worktree_branch="chore/harness-runtime-002")
        self.assertEqual(data["worktrees"], [{"id": "task", "branch": "chore/harness-runtime-002",
                                              "base_branch": "master", "base_sha": "a" * 40}])
        self.assertEqual(findings(json.dumps(data)), [])

    def test_no_path_key_in_any_worktree_entry_and_template_stores_none(self):
        for entry in self.init()["worktrees"]:
            self.assertNotIn("path", entry)
        self.assertEqual(TEMPLATE["worktrees"], [])
        self.assertEqual(findings(json.dumps(TEMPLATE)), [])

    def test_worktree_identifier_and_branch_are_validated(self):
        for bad in ("../task", "C:task", "", "x" * 41, "a b"):
            with self.subTest(worktree_id=bad), self.assertRaisesRegex(state.Refused, "INIT_INPUT_INVALID"):
                self.init(worktree_id=bad)
        with self.assertRaisesRegex(state.Refused, "INIT_INPUT_INVALID"):
            self.init(worktree_branch="../escape")

    def test_save_refuses_absolute_path_with_explicit_reason_and_category(self):
        data = self.init()
        data["worktrees"][0]["path"] = PERSONAL_LITERAL
        with self.assertRaises(state.Refused) as ctx:
            state.save(self.root, data)
        message = str(ctx.exception)
        self.assertIn("PRIVACY_REFUSED", message)
        self.assertIn("personal-path", message)
        self.assertNotIn(PERSONAL_LITERAL, message)
        self.assertFalse((self.root / ".github/tasks/state.json").exists())

    def test_cli_privacy_refusal_reports_reason_and_category_only(self):
        data = self.init()
        data["worktrees"][0]["path"] = PERSONAL_LITERAL
        (self.root / ".github/tasks/state.json").write_text(json.dumps(data), encoding="utf-8")
        argv = ["harness_state.py", "apply", "--control", str(self.root), "--role", "orchestrator",
                "--task", "TEST-1", "--event", "start-implement"]
        out = io.StringIO()
        identity = lambda p: {"branch": "fixture", "head": "0" * 40, "_common": Path(p)}  # no Git call
        with patch.object(state.guard, "worktree_identity", side_effect=identity), \
                patch.object(sys, "argv", argv), redirect_stdout(out):
            code = state.main()
        payload = json.loads(out.getvalue())
        self.assertEqual((code, payload["status"]), (2, "REFUSED"))
        self.assertIn("PRIVACY_REFUSED", payload["reason"])
        self.assertIn("personal-path", payload["reason"])
        self.assertEqual(findings(out.getvalue()), [])
        self.assertFalse((self.root / ".github/tasks/.harness-state.lock").exists())


# ---- Fixing 2 (R2-1): the detective inventory covers every directory except .git ----------------

class PycacheInventory(Fixture):
    # Shares the seeded tree and helpers of WriteVerification without re-running its tests.
    run_write = WriteVerification.run_write
    reasons = WriteVerification.reasons

    def setUp(self):
        super().setUp()
        for rel in WRITE_TREE:
            self.put(rel)

    def test_unauthorized_change_inside_pycache_is_detected(self):
        report = self.run_write("developer", lambda: self.put("src/__pycache__/app.cpython-313.pyc", "changed\n"))
        self.assertEqual((report["status"], self.reasons(report)), ("FAIL", {"OUTSIDE_ALLOWLIST"}))
        self.assertIn("src/__pycache__/app.cpython-313.pyc", report["changed"])

    def test_new_root_pycache_directory_is_detected_for_reviewer(self):
        report = self.run_write("reviewer", lambda: self.put("__pycache__/new.pyc", "b\n"))
        self.assertEqual(self.reasons(report), {"OUTSIDE_ALLOWLIST"})

    def test_expected_bytecode_passes_only_with_explicit_allow(self):
        allowed = self.run_write("developer", lambda: self.put("src/__pycache__/ok.cpython-313.pyc", "b\n"),
                                 extra=["src/__pycache__/*.pyc"])
        self.assertEqual(allowed["status"], "PASS")
        denied = self.run_write("developer", lambda: self.put("src/__pycache__/other.cpython-313.pyc", "b\n"))
        self.assertEqual(self.reasons(denied), {"OUTSIDE_ALLOWLIST"})


class DetectiveLabels(Fixture):
    IDENTITY = {"branch": "fixture", "head": "0" * 40, "_common": Path("fixture")}  # no Git call

    def run_cli(self, argv, patch_scandir=None):
        buffer = io.StringIO()
        with patch.object(guard, "worktree_identity", return_value=self.IDENTITY), \
                patch.object(sys, "argv", ["harness_guard.py", *argv]), redirect_stdout(buffer):
            if patch_scandir is None:
                code = guard.main()
            else:
                with patch.object(os, "scandir", side_effect=patch_scandir):
                    code = guard.main()
        return code, json.loads(buffer.getvalue())

    def test_snapshot_result_carries_detective_labels(self):
        snap = guard.snapshot_tree(self.root)
        self.assertEqual((snap["check"], snap["enforcement"]), ("detective", "none"))
        self.assertIn("NOT covered", snap["coverage"])

    def test_out_summary_and_written_file_carry_labels(self):
        out_dir = tempfile.TemporaryDirectory()
        self.addCleanup(out_dir.cleanup)
        out_file = Path(out_dir.name) / "before.json"
        code, summary = self.run_cli(["snapshot", "--root", str(self.root), "--out", str(out_file)])
        self.assertEqual(code, 0)
        self.assertEqual((summary["status"], summary["check"], summary["enforcement"]), ("PASS", "detective", "none"))
        self.assertIn("NOT covered", summary["coverage"])
        saved = json.loads(out_file.read_text(encoding="utf-8"))
        self.assertEqual((saved["check"], saved["enforcement"]), ("detective", "none"))
        self.assertIn("NOT covered", saved["coverage"])

    def test_blocked_snapshot_output_carries_labels(self):
        real_scandir = os.scandir

        def denied(path="."):
            if Path(str(path)).resolve() == self.root.resolve():
                raise PermissionError(13, "fixture denied", str(path))
            return real_scandir(path)

        code, payload = self.run_cli(["snapshot", "--root", str(self.root)], patch_scandir=denied)
        self.assertEqual((code, payload["status"]), (2, "BLOCKED"))
        self.assertEqual((payload["check"], payload["enforcement"]), ("detective", "none"))


# ---- Fixing 2 (R2-2): archive content is validated before any write -----------------------------

ABSOLUTE_OTHER = "/srv/" + "fixture/run"          # non-personal absolute path, built at run time
ABSOLUTE_DRIVE = "D:" + "\\work\\" + "fixture"     # non-personal drive-letter path, built at run time


class ArchiveAtomicity(Fixture):
    def setUp(self):
        super().setUp()
        (self.root / ".github/tasks").mkdir(parents=True)
        self.state_path = self.root / ".github/tasks/state.json"

    def legacy_done(self, task="TEST-1", **extra):
        """A completed legacy state written raw (bypassing save), optionally carrying a bad value."""
        data = state.init_state(self.root, deepcopy(TEMPLATE), task, "master", "a" * 40,
                                "orca_terminal_tui", None)
        data["status"] = "done"
        data.update(extra)
        self.state_path.write_text(json.dumps(data, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        return self.state_path.read_bytes()

    def archive_dir(self):
        return self.root / ".github/tasks/task-test-1"

    def assert_nothing_written(self, before_state, archive_name):
        self.assertEqual(self.state_path.read_bytes(), before_state)
        self.assertFalse((self.archive_dir() / f"state.{archive_name}.json").exists())
        leftovers = list(self.archive_dir().glob(".archive-*")) if self.archive_dir().exists() else []
        self.assertEqual(leftovers, [])

    def test_legacy_state_with_personal_path_refused_before_any_write(self):
        before = self.legacy_done(worktrees=[{"id": "task", "branch": None, "base_branch": "master",
                                              "base_sha": "a" * 40, "path": PERSONAL_LITERAL}])
        with self.assertRaises(state.Refused) as ctx:
            state.init_state(self.root, deepcopy(TEMPLATE), "TEST-2", "master", "b" * 40,
                             "orca_terminal_tui", "FIX-ARCHIVE")
        self.assertIn("PRIVACY_REFUSED", str(ctx.exception))
        self.assertIn("personal-path", str(ctx.exception))
        self.assertNotIn(PERSONAL_LITERAL, str(ctx.exception))
        self.assert_nothing_written(before, "FIX-ARCHIVE")

    def test_legacy_state_with_other_posix_absolute_path_refused(self):
        before = self.legacy_done(note=ABSOLUTE_OTHER)
        with self.assertRaisesRegex(state.Refused, "ABSOLUTE_PATH_REFUSED"):
            state.init_state(self.root, deepcopy(TEMPLATE), "TEST-2", "master", "b" * 40,
                             "orca_terminal_tui", "FIX-ARCHIVE")
        self.assert_nothing_written(before, "FIX-ARCHIVE")

    def test_legacy_state_with_other_drive_letter_path_refused(self):
        before = self.legacy_done(note=ABSOLUTE_DRIVE)
        with self.assertRaisesRegex(state.Refused, "ABSOLUTE_PATH_REFUSED"):
            state.init_state(self.root, deepcopy(TEMPLATE), "TEST-2", "master", "b" * 40,
                             "orca_terminal_tui", "FIX-ARCHIVE")
        self.assert_nothing_written(before, "FIX-ARCHIVE")

    def test_cli_init_refusal_writes_nothing_and_reports_category_only(self):
        before = self.legacy_done(worktrees=[{"id": "task", "branch": None, "base_branch": "master",
                                              "base_sha": "a" * 40, "path": PERSONAL_LITERAL}])
        (self.root / ".github/tasks/state.template.json").write_text(json.dumps(TEMPLATE), encoding="utf-8")
        argv = ["harness_state.py", "init", "--control", str(self.root), "--role", "orchestrator",
                "--task", "TEST-2", "--base-branch", "master", "--base-sha", "b" * 40,
                "--archive-name", "FIX-ARCHIVE"]
        out = io.StringIO()
        identity = lambda p: {"branch": "fixture", "head": "0" * 40, "_common": Path(p)}  # no Git call
        with patch.object(state.guard, "worktree_identity", side_effect=identity), \
                patch.object(state, "verify_base_ref"), \
                patch.object(sys, "argv", argv), redirect_stdout(out):  # R3 has its own Git tests
            code = state.main()
        payload = json.loads(out.getvalue())
        self.assertEqual((code, payload["status"]), (2, "REFUSED"))
        self.assertIn("personal-path", payload["reason"])
        self.assertEqual(findings(out.getvalue()), [])
        self.assert_nothing_written(before, "FIX-ARCHIVE")

    def test_failed_state_write_removes_new_archive_and_keeps_old_state(self):
        before = self.legacy_done()

        def failing_write(new):
            raise OSError("simulated write failure")

        with self.assertRaises(OSError):
            state.init_state(self.root, deepcopy(TEMPLATE), "TEST-2", "master", "b" * 40,
                             "orca_terminal_tui", "FIX-ARCHIVE", write_state=failing_write)
        self.assert_nothing_written(before, "FIX-ARCHIVE")
        self.assertFalse(self.archive_dir().exists())  # the directory this call created is removed too

    def test_successful_init_writes_archive_then_state_atomically(self):
        self.legacy_done()
        written = []
        fresh = state.init_state(self.root, deepcopy(TEMPLATE), "TEST-2", "master", "b" * 40,
                                 "orca_terminal_tui", "FIX-ARCHIVE", write_state=written.append)
        self.assertEqual(written, [fresh])
        archive = self.archive_dir() / "state.FIX-ARCHIVE.json"
        self.assertEqual(json.loads(archive.read_text(encoding="utf-8"))["status"], "done")
        self.assertEqual(list(self.archive_dir().glob(".archive-*")), [])

    def test_save_refuses_other_absolute_paths_with_category(self):
        data = state.init_state(self.root, deepcopy(TEMPLATE), "TEST-1", "master", "a" * 40,
                                "orca_terminal_tui", None)
        data["worktrees"][0]["path"] = ABSOLUTE_OTHER
        with self.assertRaises(state.Refused) as ctx:
            state.save(self.root, data)
        self.assertIn("ABSOLUTE_PATH_REFUSED", str(ctx.exception))
        self.assertNotIn(ABSOLUTE_OTHER, str(ctx.exception))
        self.assertFalse(self.state_path.exists())


# ---- Fixing 2 (R2-3): an existing Task directory occupies its identity ---------------------------

class TaskDirectoryOccupancy(Fixture):
    def setUp(self):
        super().setUp()
        (self.root / ".github/tasks").mkdir(parents=True)

    def test_empty_task_directory_refuses_unestablished_spelling_in_both_cases(self):
        (self.root / ".github/tasks/task-smoke-001").mkdir()
        for requested in ("SMOKE-001", "smoke-001"):
            with self.subTest(task=requested), self.assertRaisesRegex(guard.Blocked, "TASK_IDENTITY_UNESTABLISHED"):
                guard.assert_unique_task(self.root, requested)

    def test_empty_directory_refuses_init_and_publication_and_writes_nothing(self):
        (self.root / ".github/tasks/task-smoke-001").mkdir()
        with self.assertRaisesRegex(guard.Blocked, "TASK_IDENTITY_UNESTABLISHED"):
            state.init_state(self.root, deepcopy(TEMPLATE), "SMOKE-001", "master", "a" * 40,
                             "orca_terminal_tui", None)
        self.assertFalse((self.root / ".github/tasks/state.json").exists())
        with self.assertRaisesRegex(guard.Blocked, "TASK_IDENTITY_UNESTABLISHED"):
            guard.publish_context(self.root, "SMOKE-001", "plan", b"new\n", "coordinator",
                                  "absent", layout="task")
        self.assertFalse((self.root / ".github/tasks/task-smoke-001/task-SMOKE-001-plan.md").exists())
        self.assertFalse((self.root / ".github/tasks/.harness-context-lock").exists())

    def test_context_only_directory_does_not_establish_spelling(self):
        self.put(".github/tasks/task-smoke-001/context/" + "a" * 64 + "/manifest.json",
                 json.dumps({"task": "SMOKE-001"}))
        for requested in ("SMOKE-001", "smoke-001"):
            with self.subTest(task=requested), self.assertRaisesRegex(guard.Blocked, "TASK_IDENTITY_UNESTABLISHED"):
                guard.assert_unique_task(self.root, requested)

    def test_directory_with_authoritative_spelling_is_accepted_and_others_refused(self):
        self.put(".github/tasks/task-smoke-001/task-SMOKE-001-plan.md", "p\n")
        guard.assert_unique_task(self.root, "SMOKE-001")
        with self.assertRaisesRegex(guard.Blocked, "TASK_ID_CASE_COLLISION"):
            guard.assert_unique_task(self.root, "smoke-001")

    def test_unrelated_empty_directory_does_not_block_new_identity(self):
        (self.root / ".github/tasks/task-other-9").mkdir()
        guard.assert_unique_task(self.root, "NEW-1")


# ---- Fixing 3 (R3-1, D8): relative paths pass; absolute paths need an explicit reason ------------

# Built at run time from neutral fixture parts; none names a real user or machine.
ABSOLUTE_BARE = ["/", "/tmp", "/etc", "/app/data", "D:" + "\\work\\" + "fixture", "C:" + "/srv/fixture",
                 "\\\\" + "server\\" + "share", "//" + "server/" + "share", "%2Fetc%2Fhosts"]
RELATIVE_OK = ["docs/harness/orca-native.md", "task-harness-runtime-002", "and/or", "wave-05.5/06",
               "https://example.com/a", "a / b", "relative/fixture"]
REASONED = {"absolute_path": None, "reason": "container mount for a disposable fixture"}


class AbsolutePathPolicy(Fixture):
    def setUp(self):
        super().setUp()
        (self.root / ".github/tasks").mkdir(parents=True)
        self.state_path = self.root / ".github/tasks/state.json"
        # init_state without write_state returns the new state and writes nothing.
        self.base = state.init_state(self.root, deepcopy(TEMPLATE), "TEST-1", "master", "a" * 40,
                                     "orca_terminal_tui", None)

    def with_value(self, value, location="note"):
        data = deepcopy(self.base)
        data["worktrees"][0][location] = value
        return data

    def test_relative_paths_and_identifiers_pass(self):
        for value in RELATIVE_OK:
            with self.subTest(value=value):
                state.text_refusal(json.dumps({"note": value}))
                state.save(self.root, self.with_value(value))
        self.assertTrue(self.state_path.exists())

    def test_bare_absolute_paths_refused_without_reason_with_location_only(self):
        for value in ABSOLUTE_BARE:
            with self.subTest(value=value), self.assertRaises(state.Refused) as ctx:
                state.save(self.root, self.with_value(value))
            message = str(ctx.exception)
            self.assertIn("ABSOLUTE_PATH_REFUSED", message)
            self.assertIn("worktrees[0].note", message)
            if len(value) > 1:
                self.assertNotIn(value, message)
            self.assertFalse(self.state_path.exists())

    def test_absolute_path_accepted_only_inside_reasoned_object(self):
        for value in ABSOLUTE_BARE:
            with self.subTest(value=value):
                entry = dict(REASONED, absolute_path=value)
                data = self.with_value(entry, location="location")
                state.save(self.root, data)
                stored = state.load(self.root)["worktrees"][0]["location"]
                self.assertEqual(stored, entry)
                self.state_path.unlink()

    def test_reason_must_be_non_empty_and_object_must_have_exactly_the_two_fields(self):
        bad_objects = [
            {"absolute_path": "/tmp", "reason": ""},
            {"absolute_path": "/tmp", "reason": "   "},
            {"absolute_path": "/tmp"},
            {"absolute_path": "/tmp", "reason": "fixture", "extra": "x"},
            {"absolute_path": "/tmp", "reason": None},
        ]
        for entry in bad_objects:
            with self.subTest(entry=sorted(entry)), self.assertRaisesRegex(state.Refused, "ABSOLUTE_PATH_REFUSED"):
                state.save(self.root, self.with_value(entry, location="location"))
        self.assertFalse(self.state_path.exists())

    def test_personal_path_refused_even_with_a_reason(self):
        entry = {"absolute_path": PERSONAL_LITERAL, "reason": "fixture reason"}
        with self.assertRaises(state.Refused) as ctx:
            state.save(self.root, self.with_value(entry, location="location"))
        self.assertIn("PRIVACY_REFUSED", str(ctx.exception))
        self.assertIn("personal-path", str(ctx.exception))
        self.assertNotIn(PERSONAL_LITERAL, str(ctx.exception))
        self.assertFalse(self.state_path.exists())

    def test_personal_path_in_reason_is_refused(self):
        entry = {"absolute_path": "/srv/fixture", "reason": "copied from " + PERSONAL_LITERAL}
        with self.assertRaisesRegex(state.Refused, "PRIVACY_REFUSED"):
            state.save(self.root, self.with_value(entry, location="location"))
        self.assertFalse(self.state_path.exists())

    def test_refused_init_leaves_legacy_state_and_archive_unchanged(self):
        legacy = deepcopy(self.base)
        legacy["status"] = "done"
        self.state_path.write_text(json.dumps(legacy, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        before = self.state_path.read_bytes()
        probe = deepcopy(TEMPLATE)
        probe["probe"] = "/app/data"  # absolute path in the NEW state, no reason
        with self.assertRaisesRegex(state.Refused, "ABSOLUTE_PATH_REFUSED"):
            state.init_state(self.root, probe, "TEST-2", "master", "b" * 40, "orca_terminal_tui", "FIX-3")
        self.assertEqual(self.state_path.read_bytes(), before)
        self.assertFalse((self.root / ".github/tasks/task-test-1/state.FIX-3.json").exists())

    def test_reasoned_init_writes_archive_and_new_state(self):
        legacy = deepcopy(self.base)
        legacy["status"] = "done"
        self.state_path.write_text(json.dumps(legacy, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        probe = deepcopy(TEMPLATE)
        probe["probe"] = {"absolute_path": "/app/data", "reason": "container mount for a disposable fixture"}
        state.init_state(self.root, probe, "TEST-2", "master", "b" * 40, "orca_terminal_tui", "FIX-3",
                         write_state=lambda new: state.save(self.root, new))
        self.assertTrue((self.root / ".github/tasks/task-test-1/state.FIX-3.json").exists())
        self.assertEqual(state.load(self.root)["task"], "TEST-2")

    def test_cli_init_refusal_reports_category_and_location_not_value(self):
        probe = deepcopy(TEMPLATE)
        probe["probe"] = "/app/data"
        (self.root / ".github/tasks/state.template.json").write_text(json.dumps(probe), encoding="utf-8")
        argv = ["harness_state.py", "init", "--control", str(self.root), "--role", "orchestrator",
                "--task", "TEST-1", "--base-branch", "master", "--base-sha", "a" * 40]
        out = io.StringIO()
        identity = lambda p: {"branch": "fixture", "head": "0" * 40, "_common": Path(p)}  # no Git call
        with patch.object(state.guard, "worktree_identity", side_effect=identity), \
                patch.object(state, "verify_base_ref"), \
                patch.object(sys, "argv", argv), redirect_stdout(out):  # R3 has its own Git tests
            code = state.main()
        payload = json.loads(out.getvalue())
        self.assertEqual((code, payload["status"]), (2, "REFUSED"))
        self.assertIn("ABSOLUTE_PATH_REFUSED", payload["reason"])
        self.assertIn("at probe;", payload["reason"])
        self.assertNotIn("/app/data", out.getvalue())
        self.assertFalse(self.state_path.exists())


# ---- Fixing 4 (R4-1, D15): structural absolute-path rule over JSON string values ----------------

# Built from neutral fixture parts at run time. None names a real user, machine or personal path.
STRUCTURAL_ABSOLUTE = ["/", "/tmp", "/ folder", "/\u00e9tat", "/\u4e2d\u6587/x", "C:/x", "C:\\x",
                       "\\\\" + "server\\share", "~/x", "~\\x", "file:///x", "FILE:///x",
                       "%2Fetc%2Fhosts"]
STRUCTURAL_PROSE = ["path: /", "see /", "x /y", "https://host/x", "a/b", "./x", "../x", "a\\b",
                    "wave-05.5/06", "file"]
PERSONAL_HOME_FORM = "/home/" + "fixtureuser/run"  # personal form, built at run time


class StructuralRule(Fixture):
    def setUp(self):
        super().setUp()
        (self.root / ".github/tasks").mkdir(parents=True)
        self.state_path = self.root / ".github/tasks/state.json"
        self.archive = self.root / ".github/tasks/task-test-1/state.FIX-4.json"
        self.base = state.init_state(self.root, deepcopy(TEMPLATE), "TEST-1", "master", "a" * 40,
                                     "orca_terminal_tui", None)

    def with_value(self, value, location="note"):
        data = deepcopy(self.base)
        data["worktrees"][0][location] = value
        return data

    def legacy_done_with(self, value):
        legacy = deepcopy(self.base)
        legacy["status"] = "done"
        legacy["worktrees"][0]["note"] = value
        self.state_path.write_text(json.dumps(legacy, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        return self.state_path.read_bytes()

    def test_structural_values_refused_without_reason_on_save(self):
        for value in STRUCTURAL_ABSOLUTE:
            with self.subTest(value=value), self.assertRaises(state.Refused) as ctx:
                state.save(self.root, self.with_value(value))
            message = str(ctx.exception)
            self.assertIn("ABSOLUTE_PATH_REFUSED", message)
            self.assertIn("worktrees[0].note", message)
            if len(value) > 1:
                self.assertNotIn(value, message)
            self.assertFalse(self.state_path.exists())

    def test_structural_values_refused_in_legacy_archive_and_init_writes_nothing(self):
        for value in STRUCTURAL_ABSOLUTE:
            with self.subTest(value=value):
                before = self.legacy_done_with(value)
                with self.assertRaisesRegex(state.Refused, "ABSOLUTE_PATH_REFUSED"):
                    state.init_state(self.root, deepcopy(TEMPLATE), "TEST-2", "master", "b" * 40,
                                     "orca_terminal_tui", "FIX-4")
                self.assertEqual(self.state_path.read_bytes(), before)
                self.assertFalse(self.archive.exists())
                self.assertFalse(self.archive.parent.exists())

    def test_structural_values_refused_in_new_state_init_keeps_old_state_and_archive(self):
        before = self.legacy_done_with("fixture")
        for value in STRUCTURAL_ABSOLUTE:
            with self.subTest(value=value):
                probe = deepcopy(TEMPLATE)
                probe["probe"] = value
                with self.assertRaisesRegex(state.Refused, "ABSOLUTE_PATH_REFUSED"):
                    state.init_state(self.root, probe, "TEST-2", "master", "b" * 40,
                                     "orca_terminal_tui", "FIX-4")
                self.assertEqual(self.state_path.read_bytes(), before)
                self.assertFalse(self.archive.exists())

    def test_structural_values_accepted_only_inside_reasoned_object(self):
        for value in STRUCTURAL_ABSOLUTE:
            with self.subTest(value=value):
                entry = {"absolute_path": value, "reason": "fixture reason"}
                state.save(self.root, self.with_value(entry, location="location"))
                self.assertEqual(state.load(self.root)["worktrees"][0]["location"], entry)
                self.state_path.unlink()

    def test_empty_or_non_string_reason_refused(self):
        for reason in ["", "   ", None, 5, ["x"], {"a": 1}]:
            entry = {"absolute_path": "/tmp", "reason": reason}
            with self.subTest(reason=type(reason).__name__ + ":" + str(len(str(reason)))), \
                    self.assertRaisesRegex(state.Refused, "ABSOLUTE_PATH_REFUSED"):
                state.save(self.root, self.with_value(entry, location="location"))
        self.assertFalse(self.state_path.exists())

    def test_absolute_path_key_is_the_only_exemption(self):
        with self.assertRaisesRegex(state.Refused, "ABSOLUTE_PATH_REFUSED"):
            state.save(self.root, self.with_value({"location": "/tmp", "reason": "fixture"}, location="x"))
        self.assertFalse(self.state_path.exists())

    def test_prose_and_relative_values_pass(self):
        for value in STRUCTURAL_PROSE:
            with self.subTest(value=value):
                state.text_refusal(json.dumps({"note": value}))
                state.save(self.root, self.with_value(value))
        self.assertTrue(self.state_path.exists())

    def test_dictionary_keys_are_not_values(self):
        state.text_refusal(json.dumps({"/tmp": "fixture", "nested": {"/etc": 1, "ok": "a/b"}}))

    def test_non_json_text_is_one_value(self):
        with self.assertRaisesRegex(state.Refused, "ABSOLUTE_PATH_REFUSED"):
            state.text_refusal("/tmp")
        state.text_refusal("path: /")

    def test_personal_path_refused_with_reason_in_every_form(self):
        for path in [PERSONAL_HOME_FORM, PERSONAL_LITERAL]:
            with self.subTest(path=path[:6]), self.assertRaises(state.Refused) as ctx:
                state.save(self.root, self.with_value({"absolute_path": path, "reason": "fixture"},
                                                      location="location"))
            self.assertIn("PRIVACY_REFUSED", str(ctx.exception))
            self.assertNotIn(path, str(ctx.exception))
        self.assertFalse(self.state_path.exists())

    def test_refused_save_leaves_existing_file_unchanged(self):
        state.save(self.root, deepcopy(self.base))
        before = self.state_path.read_bytes()
        with self.assertRaisesRegex(state.Refused, "ABSOLUTE_PATH_REFUSED"):
            state.save(self.root, self.with_value("/tmp"))
        self.assertEqual(self.state_path.read_bytes(), before)
        self.assertEqual(list(self.root.joinpath(".github/tasks").glob(".state-*")), [])


# ---- HARNESS-HOTFIX-001: base-branch validation (R1 to R4) ---------------------------------------
# Hermetic: disposable temporary Git repositories, no network, no live state. Git runs with the
# global and system configuration disabled, so a developer's local settings cannot change a result.

ACCEPTED_BRANCHES = ["master", "chore/orca-multiagent-workflow", "feature/wave-06-redis-bullmq",
                     "test/orca-smoke-003-operational-acceptance"]
REJECTED_BRANCHES = [
    "", "..", "a/../b", "./a", "a//b", "/a", "a/", "/etc/passwd", "C:/x", "C:\\x", "\\\\host\\share",
    "-x", "--upload-pack=x", "@", "@{-1}", "a@{0}", "a b", "a~1", "a^", "a:b", "a?", "a*", "a[",
    "a\\b", "a\x01b", "a.lock", "a/b.lock", ".hidden", "a/.b", "a.", "nul", "con/x", "HEAD",
    "refs/heads/master", "heads/x", "remotes/origin/x", "tags/x", "a" * 40, "a" * 121,
]
# Refused by the shape and structure steps, so Git is never started for them.
NEVER_TO_GIT = ["-x", "--upload-pack=x", "@{-1}", "a//b", "/etc/passwd", "a/../b"]


class BranchNameRules(unittest.TestCase):
    def test_accepted_names(self):
        for name in ACCEPTED_BRANCHES:
            with self.subTest(name=name):
                self.assertTrue(state.valid_branch_name(name))

    def test_rejected_names(self):
        for name in REJECTED_BRANCHES:
            with self.subTest(name=name):
                self.assertFalse(state.valid_branch_name(name))

    def test_non_string_values_are_refused(self):
        for value in (None, 5, ["master"], b"master"):
            with self.subTest(value=repr(value)):
                self.assertFalse(state.valid_branch_name(value))

    def test_length_boundary_is_120_characters(self):
        self.assertTrue(state.valid_branch_name("a" * 120))
        self.assertFalse(state.valid_branch_name("a" * 121))

    def test_git_is_not_started_for_option_or_expansion_forms(self):
        for name in NEVER_TO_GIT:
            with self.subTest(name=name), patch.object(state.subprocess, "run") as run:
                self.assertFalse(state.valid_branch_name(name))
                run.assert_not_called()

    def test_git_that_cannot_run_refuses_the_name(self):
        for error in (OSError("git unavailable"), subprocess.TimeoutExpired("git", 15)):
            with self.subTest(error=type(error).__name__), \
                    patch.object(state.subprocess, "run", side_effect=error):
                self.assertFalse(state.valid_branch_name("master"))

    def test_safe_part_is_unchanged_and_still_a_segment_validator(self):
        self.assertEqual(guard.SAFE_PART.pattern, "[A-Za-z0-9_.-]+")
        self.assertIsNone(guard.SAFE_PART.fullmatch("chore/orca-multiagent-workflow"))
        self.assertIsNotNone(guard.SAFE_PART.fullmatch("master"))


class BaseBranchFixture(Fixture):
    """Disposable repository: one commit, a slash-named local branch, the Task state template."""
    BRANCH = "chore/orca-multiagent-workflow"

    def setUp(self):
        super().setUp()
        self.env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
                    "GIT_AUTHOR_NAME": "fixture", "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
                    "GIT_COMMITTER_NAME": "fixture", "GIT_COMMITTER_EMAIL": "fixture@example.invalid"}
        self.git("init", "-q")
        self.put(".github/tasks/state.template.json", json.dumps(TEMPLATE))
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "fixture")
        self.default = self.git("symbolic-ref", "--short", "HEAD").strip()
        self.git("branch", self.BRANCH)
        self.head = self.git("rev-parse", "HEAD").strip()
        self.tasks = self.root / ".github/tasks"
        self.state_path = self.tasks / "state.json"

    def git(self, *args):
        process = subprocess.run(["git", "-C", str(self.root), *args], env=self.env,
                                 stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                 timeout=60, check=True)
        return process.stdout

    def write_done_state(self):
        """A finished legacy state for TEST-1, written raw in the save format."""
        data = state.init_state(self.root, deepcopy(TEMPLATE), "TEST-1", "master", "a" * 40,
                                "orca_terminal_tui", None)
        data["status"] = "done"
        self.state_path.write_text(json.dumps(data, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        return self.state_path.read_bytes()

    def cli_init(self, base_branch, base_sha, archive_name="FIX-BASE", task="TEST-2"):
        argv = ["harness_state.py", "init", "--control", str(self.root), "--role", "orchestrator",
                "--task", task, f"--base-branch={base_branch}", "--base-sha", base_sha,
                "--archive-name", archive_name]
        out = io.StringIO()
        with patch.object(sys, "argv", argv), redirect_stdout(out):
            code = state.main()
        return code, json.loads(out.getvalue())


class BaseRefCorrespondence(BaseBranchFixture):
    def test_matching_sha_passes(self):
        state.verify_base_ref(self.root, self.BRANCH, self.head)

    def test_valid_but_different_sha_is_a_mismatch(self):
        with self.assertRaisesRegex(state.Refused, "INIT_BASE_MISMATCH"):
            state.verify_base_ref(self.root, self.BRANCH, "b" * 40)

    def test_tag_with_the_branch_name_does_not_satisfy_the_check(self):
        self.git("tag", "chore/tag-only")
        with self.assertRaisesRegex(state.Refused, "INIT_BASE_MISSING"):
            state.verify_base_ref(self.root, "chore/tag-only", self.head)

    def test_missing_branch_is_refused(self):
        with self.assertRaisesRegex(state.Refused, "INIT_BASE_MISSING"):
            state.verify_base_ref(self.root, "chore/missing", self.head)

    def test_git_that_cannot_answer_fails_closed(self):
        real = state.run_git

        def only_lookup_fails(args):  # the name check still runs; only the branch lookup cannot answer
            return None if "rev-parse" in args else real(args)

        with patch.object(state, "run_git", side_effect=only_lookup_fails), \
                self.assertRaisesRegex(state.Refused, "INIT_BASE_MISSING"):
            state.verify_base_ref(self.root, self.BRANCH, self.head)

    def test_at_minus_one_is_refused_even_with_a_previous_checkout(self):
        self.git("branch", "previous")
        self.git("checkout", "-q", "previous")
        self.git("checkout", "-q", self.default)
        # The fixture really expands @{-1}, so the refusal below is not vacuous.
        self.assertEqual(self.git("rev-parse", "--abbrev-ref", "@{-1}").strip(), "previous")
        self.assertFalse(state.valid_branch_name("@{-1}"))
        with self.assertRaisesRegex(state.Refused, "INIT_INPUT_INVALID"):
            state.verify_base_ref(self.root, "@{-1}", self.head)

    def test_malformed_sha_is_refused_before_any_branch_lookup(self):
        with patch.object(state, "run_git", wraps=state.run_git) as git_call, \
                self.assertRaisesRegex(state.Refused, "INIT_INPUT_INVALID"):
            state.verify_base_ref(self.root, self.BRANCH, "A" * 40)
        # The name check may run Git (check-ref-format); the branch lookup must not.
        self.assertFalse(any("rev-parse" in call.args[0] for call in git_call.call_args_list))


class BaseBranchCli(BaseBranchFixture):
    def test_refused_init_writes_nothing_and_leaves_no_lock_or_temporary_file(self):
        before = self.write_done_state()
        cases = [(self.BRANCH, "b" * 40, "INIT_BASE_MISMATCH"),
                 ("chore/missing", self.head, "INIT_BASE_MISSING"),
                 ("--upload-pack=x", self.head, "INIT_INPUT_INVALID"),
                 ("a//b", self.head, "INIT_INPUT_INVALID")]
        for branch, sha, expected in cases:
            with self.subTest(branch=branch, expected=expected):
                code, payload = self.cli_init(branch, sha)
                self.assertEqual((code, payload["status"]), (2, "REFUSED"))
                self.assertTrue(payload["reason"].startswith(expected), payload["reason"])
                self.assertEqual(self.state_path.read_bytes(), before)
                self.assertFalse((self.tasks / "task-test-1").exists())
                self.assertFalse((self.tasks / ".harness-state.lock").exists())
                self.assertEqual([p for p in self.tasks.iterdir() if p.name.startswith(".")], [])

    def test_successful_init_archives_previous_state_and_records_the_real_branch(self):
        before = self.write_done_state()
        code, payload = self.cli_init(self.BRANCH, self.head)
        self.assertEqual((code, payload["status"]), (0, "PASS"))
        archive = self.tasks / "task-test-1" / "state.FIX-BASE.json"
        self.assertEqual(archive.read_bytes(), before)
        fresh = state.load(self.root)
        self.assertEqual((fresh["task"], fresh["base_branch"], fresh["base_sha"]),
                         ("TEST-2", self.BRANCH, self.head))
        self.assertFalse((self.tasks / ".harness-state.lock").exists())


if __name__ == "__main__":
    unittest.main()
