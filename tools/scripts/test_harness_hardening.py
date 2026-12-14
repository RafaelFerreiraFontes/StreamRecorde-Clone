"""Specific regressions for post-SMOKE-001; stdlib only, disposable fixtures."""
from __future__ import annotations

from copy import deepcopy
import json
import os
import subprocess
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import harness_guard as guard
from harness_privacy import findings, require_clean, sanitize
from validate_agents import ORDER, ROOT, validate_files, validate_role
import tomllib


class Paths(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.task = "TEST-1"

    def write(self, rel, text="PASS\n"):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(text.encode("utf-8"))
        return p

    def test_inc2_correct_prefix_and_receiver_root(self):
        rel = guard.artifact(self.task, "evidence", "qa-checks.log")
        self.write(rel)
        result = guard.handoff_inputs(self.root, self.task, [rel.replace("/", "\\")])
        self.assertEqual(result, [{"path": rel, "sha256": guard.digest(b"PASS\n")}])
        for wrong in ("evidence/task-TEST-1-qa-checks.log",
                      "../orca-smoke-001-happy-path/evidence/task-TEST-1-qa-checks.log"):
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                guard.handoff_inputs(self.root, self.task, [wrong])
        with tempfile.TemporaryDirectory() as other, self.assertRaises(guard.Blocked):
            guard.handoff_inputs(Path(other), self.task, [rel])

    def test_traversal_windows_aliases_and_missing(self):
        for rel in ("../x", ".github/../x", "/tmp/x", "C:\\Users\\fixture\\x", "//host/x",
                    "%2e%2e/x", "a//b", "a/./b", "a/b:stream", "a/b.", "a/NUL",
                    "a/com1.txt", "a/b ", "a\nb", ""):
            with self.subTest(rel=rel), self.assertRaises(ValueError):
                guard.resolve(self.root, rel, exists=False)
        with self.assertRaises(guard.Blocked):
            guard.handoff_inputs(self.root, self.task, [guard.artifact(self.task, "review")])

    def test_cross_task_and_stale_legacy_context_rejected(self):
        for rel in (guard.artifact("OTHER", "qa"), guard.artifact(self.task, "plan"),
                    ".github/tasks/evidence/task-TEST-10-checks.log"):
            self.write(rel)
            with self.assertRaises(ValueError):
                guard.handoff_inputs(self.root, self.task, [rel])

    def test_evidence_vocabulary_has_no_task_boundary_collisions(self):
        suffixes = [s.casefold() for s in guard.EVIDENCE_SUFFIXES]
        self.assertEqual(len(suffixes), len(set(suffixes)))
        for suffix in suffixes:
            for other in suffixes:
                self.assertFalse(suffix.endswith("-" + other), (suffix, other))

    def test_evidence_short_and_long_ids_are_disjoint(self):
        tasks = ("TEST-1", "TEST-1-SUB", "TEST-1-SUB-MORE", "TEST-10",
                 "TEST-1-qa", "TEST-1-cli", "TEST-1-SUB-qa-checks")
        for task in tasks:
            for suffix in ("qa-checks.log", "cli.json"):
                rel = f".github/tasks/evidence/task-{task}-{suffix}"
                self.write(rel)
                for receiver in tasks:
                    with self.subTest(owner=task, receiver=receiver, suffix=suffix):
                        if receiver == task:
                            self.assertEqual(guard.handoff_inputs(self.root, receiver, [rel]),
                                             [{"path": rel, "sha256": guard.digest(b"PASS\n")}])
                        else:
                            with self.assertRaises(ValueError):
                                guard.handoff_inputs(self.root, receiver, [rel])

    def test_smoke001_legacy_evidence_pattern_without_historical_writes(self):
        task = "SMOKE-001-HAPPY-PATH"
        rel = ".github/tasks/evidence/task-SMOKE-001-HAPPY-PATH-qa-checks.log"
        self.assertEqual(guard.artifact(task, "evidence", "qa-checks.log"), rel)
        self.write(rel)
        self.assertEqual(guard.handoff_inputs(self.root, task, [rel]),
                         [{"path": rel, "sha256": guard.digest(b"PASS\n")}])

    def test_forged_directories_and_manifests_cannot_claim_evidence(self):
        foreign = ".github/tasks/evidence/task-TEST-1-SUB-qa-checks.log"
        forged = [
            ".github/tasks/evidence/task-TEST-1/task-TEST-1-SUB-qa-checks.log",
            ".github/tasks/evidence/task-TEST-1/qa-checks.log",
            ".github/tasks/evidence/task-TEST-1/manifest.json",
            ".github/tasks/evidence/task-TEST-1-manifest.json",
        ]
        claim = json.dumps({"task": self.task, "files": [foreign]})
        self.write(foreign, claim)
        for rel in forged:
            self.write(rel, claim)
        for rel in [foreign, *forged]:
            with self.subTest(rel=rel), self.assertRaises(ValueError):
                guard.handoff_inputs(self.root, self.task, [rel])

    def test_unregistered_evidence_names_extensions_and_missing(self):
        with self.assertRaisesRegex(guard.Blocked, "MISSING_ARTIFACT"):
            guard.handoff_inputs(self.root, self.task,
                                 [guard.artifact(self.task, "evidence", "qa-checks.log")])
        for suffix in ("qa-checks.txt", "qa-checks.log.json", "qa-checks.LOG",
                       "QA-checks.log", "checks.log", "SUB-qa-checks.log", "manifest.json",
                       "qa-checks", "qa-checks.log.", "../qa-checks.log"):
            rel = f".github/tasks/evidence/task-{self.task}-{suffix}"
            with self.subTest(suffix=suffix):
                if ".." not in suffix:
                    self.write(rel)
                with self.assertRaises(ValueError):
                    guard.handoff_inputs(self.root, self.task, [rel])
                with self.assertRaises(ValueError):
                    guard.artifact(self.task, "evidence", suffix)

    def test_case_aliases_do_not_change_task_identity(self):
        rel = guard.artifact(self.task, "evidence", "qa-checks.log")
        self.write(rel)
        for variant in (rel.replace("TEST-1", "test-1"), rel.replace(".github", ".GITHUB"),
                        rel.replace("evidence", "EVIDENCE")):
            with self.subTest(variant=variant), self.assertRaises(ValueError):
                guard.handoff_inputs(self.root, self.task, [variant])
        with self.assertRaises(ValueError):
            guard.handoff_inputs(self.root, "test-1", [rel.replace("TEST-1", "test-1")])

    def test_symlink_alias_refused(self):
        dest = self.root / "real"
        dest.mkdir()
        link = self.root / "alias"
        try:
            link.symlink_to(dest, target_is_directory=True)
        except OSError:
            self.skipTest("Host does not permit symlink fixtures; junction test is separate")
        with self.assertRaises(ValueError):
            guard.resolve(self.root, "alias/file", exists=False)

    def test_wrong_repository_pair_rejected(self):
        with tempfile.TemporaryDirectory() as other:
            with patch.object(guard, "worktree_identity", side_effect=[
                {"_common": "repo-A"}, {"_common": "repo-B"}
            ]):
                with self.assertRaises(ValueError):
                    guard.verify_pair(self.root, Path(other))

    def test_junction_alias_refused(self):
        if os.name == "nt":
            dest = self.root / "real"
            dest.mkdir()
            link = self.root / "junction"
            made = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(dest)],
                                  capture_output=True, check=False)
            self.assertEqual(made.returncode, 0, "Disposable junction creation failed")
            self.assertTrue(link.is_junction())
            with self.assertRaises(ValueError):
                guard.resolve(self.root, "junction/file", exists=False)
        with patch.object(Path, "is_junction", return_value=True):
            with self.assertRaises(ValueError):
                guard.resolve(self.root, "alias/file", exists=False)


class Privacy(unittest.TestCase):
    def test_paths_in_logs_json_encoded_and_foreign_homes(self):
        for path in ("C:\\Users\\fixture\\Documents\\report.md", "D:/Users/other/report.md",
                     "/Users/example/report.md", "/home/example/file",
                     "\\\\server\\users\\fixture\\report.md"):
            for value in (path, json.dumps({"workdir": path}), path.replace("\\", "%5C")):
                with self.subTest(value=value):
                    self.assertIn("personal-path", findings(value))
                    self.assertEqual(findings(sanitize(value)), [])

    def test_secret_families_and_assignments(self):
        secrets = ["sk-" + "x" * 24, "ghp_" + "a" * 30, "AKIA" + "A" * 16,
                   "Authorization: Bearer " + "b" * 25, "password=fixture-value",
                   '{"api_key": "fixture-value"}', "postgres://person:fixture@host/db",
                   "-----BEGIN PRIVATE KEY-----",
                   "eyJ" + "a" * 15 + "." + "b" * 20 + "." + "c" * 20]
        for secret in secrets:
            with self.subTest(secret_family=secret[:4]):
                self.assertIn("secret", findings(secret))
                self.assertEqual(findings(sanitize(secret)), [])
                with self.assertRaisesRegex(ValueError, "PRIVACY"):
                    require_clean(secret)

    def test_relative_ids_and_placeholders_preserve_technical_evidence(self):
        text = 'task TEST-1; workdir=<TASK_WORKTREE>; password=<REDACTED>; .github/tasks/evidence/task-TEST-1-checks.log; exit=2'
        self.assertEqual(findings(text), [])
        self.assertEqual(sanitize(text), text)

    def test_nonstandard_current_home_is_still_redacted(self):
        with patch.dict(os.environ, {"USERPROFILE": "E:/Profiles/fixture"}):
            self.assertIn("personal-path", findings("E:/Profiles/fixture/report.md"))
            self.assertEqual(findings(sanitize("E:/Profiles/fixture/report.md")), [])

    def test_long_task_names_are_not_api_tokens(self):
        text = ".github/tasks/task-HARNESS-HARDENING-dev-report.json"
        self.assertEqual(findings(text), [])
        self.assertEqual(sanitize(text), text)

    def test_cli_map_uses_shared_gate(self):
        from cli_map import sanitize as map_sanitize
        self.assertEqual(findings(map_sanitize("C:/Users/fixture/x password=fixture")), [])


class Context(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.control, self.task_root = root / "control", root / "task"
        for p in (self.control, self.task_root):
            (p / ".github/tasks").mkdir(parents=True)
        self.task = "TEST-1"
        for kind in guard.KINDS:
            (self.control / guard.artifact(self.task, kind)).write_bytes((kind + " v1\n").encode("utf-8"))

    def revision(self):
        return guard.authority(self.control, self.task)[0]["revision"]

    def sync(self):
        return guard.sync_context(self.control, self.task_root, self.task, "orchestrator", self.revision())

    def test_immutable_sync_idempotence_and_no_task_state(self):
        initial = self.sync()
        self.assertEqual(self.sync(), initial)
        self.assertEqual(guard.check_context(self.control, self.task_root, self.task, self.revision()), initial)
        self.assertFalse((self.task_root / ".github/tasks/state.json").exists())

    def test_stale_plan_detected_and_old_snapshot_retained(self):
        first = self.sync()
        old = first["revision"]
        p = self.control / guard.artifact(self.task, "plan")
        guard.publish_context(self.control, self.task, "plan", b"plan v2\n",
                              "coordinator", guard.digest(p.read_bytes()))
        with self.assertRaisesRegex(guard.Blocked, "STALE_CONTEXT"):
            guard.check_context(self.control, self.task_root, self.task, old)
        with self.assertRaisesRegex(guard.Blocked, "STALE_CONTEXT"):
            guard.sync_context(self.control, self.task_root, self.task, "orchestrator", old)
        new = self.sync()
        self.assertNotEqual(old, new["revision"])
        self.assertEqual((self.task_root / guard.snapshot_rel(self.task, old) / "plan.md").read_bytes(), b"plan v1\n")

    def test_tampered_snapshot_fails_without_overwrite(self):
        original = self.sync()
        p = self.task_root / guard.snapshot_rel(self.task, original["revision"]) / "plan.md"
        p.write_bytes(b"changed\n")
        with self.assertRaises(guard.Blocked):
            self.sync()
        self.assertEqual(p.read_bytes(), b"changed\n")

    def test_owner_cas_and_atomic_failure_preserve_original(self):
        p = self.control / guard.artifact(self.task, "plan")
        before = p.read_bytes()
        for role in ("orchestrator", "reviewer", "developer"):
            with self.assertRaises(ValueError):
                guard.publish_context(self.control, self.task, "plan", b"v2\n", role, guard.digest(before))
        with self.assertRaises(guard.Blocked):
            guard.publish_context(self.control, self.task, "plan", b"v2\n", "coordinator", "stale")
        with patch.object(guard.os, "replace", side_effect=OSError("fixture")):
            with self.assertRaises(OSError):
                guard.publish_context(self.control, self.task, "plan", b"v2\n", "coordinator", guard.digest(before))
        self.assertEqual(p.read_bytes(), before)

    def test_source_changes_during_copy_never_publish_ready_manifest(self):
        original = guard.authority
        calls = 0
        def racing(*args):
            nonlocal calls
            calls += 1
            if calls == 2:
                (self.control / guard.artifact(self.task, "plan")).write_bytes(b"concurrent\n")
            return original(*args)
        revision = self.revision()
        with patch.object(guard, "authority", side_effect=racing):
            with self.assertRaises(guard.Blocked):
                guard.sync_context(self.control, self.task_root, self.task, "orchestrator", revision)
        target = self.task_root / guard.snapshot_rel(self.task, revision)
        self.assertFalse(target.exists())

    def test_lock_and_active_worker_block_context_mutations(self):
        with guard.context_lock(self.control):
            with self.assertRaises(guard.Blocked):
                self.sync()
        state = self.control / ".github/tasks/state.json"
        state.write_text(json.dumps({"task": self.task, "active_worker": "fixture"}))
        before = state.read_bytes()
        with self.assertRaises(guard.Blocked):
            self.sync()
        self.assertEqual(state.read_bytes(), before)
        for role in ("coordinator", "reviewer", "developer", "qa", "gate"):
            with self.assertRaises(ValueError):
                guard.sync_context(self.control, self.task_root, self.task, role, self.revision())

    def test_missing_handoff_and_personal_path_block_publication(self):
        with self.assertRaises(ValueError):
            guard.publish_context(self.control, self.task, "handoff",
                                  b"C:/Users/fixture/file", "orchestrator", "absent")
        (self.control / guard.artifact(self.task, "handoff")).unlink()
        with self.assertRaises(guard.Blocked):
            self.revision()

    def test_launch_is_closed_even_for_valid_context_and_forged_flags(self):
        self.sync()
        # No provider process may be called by this module.
        for role in guard.ROLES:
            with self.subTest(role=role), self.assertRaisesRegex(guard.Blocked, "SANDBOX_UNVERIFIED"):
                guard.launch_check(self.control, self.task_root, self.task, role, self.revision(), [])
        for argv in (["codex", "--yolo"], ["codex", "--approve-for-me"],
                     ["claude", "--permission-mode", "auto"], ["agy", "--mode=accept-edits"],
                     ["codex", "-c", "approval_policy='never'"], ["orca", "orchestration", "worker-start"]):
            with self.subTest(argv=argv), self.assertRaisesRegex(guard.Blocked, "PERMISSION_BYPASS"):
                guard.launch_check(self.control, self.task_root, self.task, "reviewer", self.revision(), [], argv)


class Configuration(unittest.TestCase):
    def test_static_roles_and_docs_links(self):
        for role in ORDER:
            data = tomllib.loads((ROOT / ".orca/agents" / (role + ".toml")).read_text(encoding="utf-8"))
            self.assertEqual(validate_role(role, data), [])
            # Method A contract: every role declares the Orca terminal TUI invocation and stays UNCERTIFIED.
            orca = data["invocation"]["orca"]
            self.assertEqual(orca["method"], "orca_terminal_tui")
            self.assertEqual(orca["admission"], "supervised_functional")
            self.assertEqual(orca["isolation"], "uncertified")
            self.assertIs(orca["admission_required"], True)
            self.assertIs(data["invocation"]["launch_enabled"], False)
            self.assertNotIn("execute_worker_stage", repr(data))
        self.assertEqual(validate_files(), [])

    def test_bypass_and_false_readiness_are_rejected(self):
        for role in ORDER:
            data = tomllib.loads((ROOT / ".orca/agents" / (role + ".toml")).read_text(encoding="utf-8"))
            for change in ("bypass", "ready"):
                mutated = deepcopy(data)
                if change == "ready":
                    mutated["invocation"]["launch_enabled"] = True
                else:
                    key = "candidate_launch" if role == "coordinator" else "candidate_command"
                    mutated["invocation"][key].append("--dangerously-skip-permissions")
                self.assertTrue(validate_role(role, mutated), (role, change))


if __name__ == "__main__":
    unittest.main()
