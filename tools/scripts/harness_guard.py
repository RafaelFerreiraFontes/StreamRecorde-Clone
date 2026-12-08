#!/usr/bin/env python3
"""Fail-closed launch preflight, scoped paths and immutable context snapshots.

Python 3.12+. No model, worker, shell or state writer is implemented here. Role arguments
check protocol ownership; they are NOT authentication or an OS sandbox.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import tomllib

from harness_privacy import findings, require_clean, sanitize

ROOT = Path(__file__).resolve().parents[2]
ROLES = ("coordinator", "orchestrator", "developer", "reviewer", "qa", "gate")
KINDS = ("spec", "plan", "handoff")
OWNERS = {"spec": "coordinator", "plan": "coordinator", "handoff": "orchestrator"}
REPORTS = ("dev-report", "review", "qa", "gate", "questions")
# Closed filename vocabulary, not a prefix or a caller-supplied manifest.
# No suffix may itself end in "-" + another suffix (including case aliases).
EVIDENCE_SUFFIXES = ("qa-checks.log", "cli.json")
SAFE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9.-]{0,79}")
SAFE_PART = re.compile(r"[A-Za-z0-9_.-]+")
HASH = re.compile(r"[a-f0-9]{64}")
BYPASS = re.compile(
    r"dangerous|yolo|bypass|full.auto|approve.for.me|skip.permissions|no.sandbox"
    r"|danger.full.access|ignore.rules|ignore.user.config|fallback.model", re.I
)
UNSAFE_VALUES = {"auto", "never", "acceptedits", "accept-edits", "dontask"}
RESERVED = re.compile(r"(?i)(?:con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?")


class Blocked(ValueError):
    """A prerequisite is missing. Exit 2, never count as technical PASS."""



def worktree_identity(root: Path) -> dict:
    """Read-only Git verification; never trust cwd or infer a sibling root."""
    root = root.resolve(strict=True)
    def git(*args):
        process = subprocess.run(
            ["git", "-C", str(root), *args], stdin=subprocess.DEVNULL,
            capture_output=True, shell=False, timeout=15, check=False,
        )
        if process.returncode:
            raise Blocked("WORKTREE_UNVERIFIED: Git identity unavailable")
        return process.stdout.decode("utf-8").strip()
    top = Path(git("rev-parse", "--show-toplevel")).resolve(strict=True)
    if top != root:
        raise ValueError("Root must be the exact Git worktree top level")
    common = Path(git("rev-parse", "--git-common-dir"))
    common = (root / common).resolve(strict=True)
    branch = git("symbolic-ref", "--quiet", "--short", "HEAD")
    head = git("rev-parse", "HEAD")
    require_clean(branch)
    return {"branch": branch, "head": head, "_common": common}


def verify_pair(control: Path, task_root: Path) -> None:
    if control.resolve() == task_root.resolve():
        raise ValueError("Control and Task worktrees must differ")
    source, receiver = worktree_identity(control), worktree_identity(task_root)
    if source["_common"] != receiver["_common"]:
        raise ValueError("Control and Task must belong to the same Git repository")


def task_id(value: str) -> str:
    if not SAFE_ID.fullmatch(value) or ".." in value or value.endswith("."):
        raise ValueError("Invalid Task identifier")
    return value


def relative(value: str) -> str:
    value = value.replace("\\", "/")
    parts = value.split("/")
    if any(
        not SAFE_PART.fullmatch(p) or p in {".", ".."} or p.endswith(".")
        or RESERVED.fullmatch(p) for p in parts
    ):
        raise ValueError("Invalid worktree-relative path")
    return "/".join(parts)


def resolve(root: Path, value: str, *, exists: bool = True) -> Path:
    """Reject traversal, drive/UNC/encoded paths and symlink/junction aliases."""
    root = root.resolve(strict=True)
    rel = relative(value)
    current = root
    for part in rel.split("/"):
        if current.is_dir():
            spellings = [p.name for p in current.iterdir() if p.name.casefold() == part.casefold()]
            if spellings and spellings != [part]:
                raise Blocked("PATH_CASE_ALIAS: use the exact on-disk spelling")
        current = current / part
        if current.is_symlink() or current.is_junction():
            raise ValueError("Path alias refused")
    resolved = current.resolve()
    if not resolved.is_relative_to(root):
        raise ValueError("Path escapes worktree")
    if exists and not resolved.is_file():
        raise Blocked("MISSING_ARTIFACT: " + rel)
    return resolved


def artifact(task: str, kind: str, suffix: str = "") -> str:
    task = task_id(task)
    if kind == "evidence":
        if suffix not in EVIDENCE_SUFFIXES:
            raise Blocked("EVIDENCE_UNREGISTERED: supported suffixes: "
                          + ", ".join(EVIDENCE_SUFFIXES))
        return f".github/tasks/evidence/task-{task}-{suffix}"
    if kind not in (*KINDS, *REPORTS):
        raise ValueError("Unknown artifact kind")
    return f".github/tasks/task-{task}-{kind}.md"


def handoff_inputs(root: Path, task: str, paths: list[str]) -> list[dict]:
    """Transport normalized paths with hashes bound to the receiving worktree."""
    task_id(task)
    allowed = {artifact(task, kind) for kind in REPORTS}
    allowed.update(artifact(task, "evidence", suffix) for suffix in EVIDENCE_SUFFIXES)
    result = []
    for raw in paths:
        rel = relative(raw)
        if rel not in allowed:
            raise Blocked("TASK_ARTIFACT_UNREGISTERED: require an exact Task report or "
                          "evidence name; supported evidence suffixes: "
                          + ", ".join(EVIDENCE_SUFFIXES)
                          + "; prefix and local manifest claims are not ownership")
        data = resolve(root, rel).read_bytes()
        require_clean(data.decode("utf-8"))
        result.append({"path": rel, "sha256": digest(data)})
    return result


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def encoded(value: dict) -> bytes:
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()


def authority(root: Path, task: str) -> tuple[dict, dict[str, bytes]]:
    files, contents = {}, {}
    for kind in KINDS:
        rel = artifact(task, kind)
        data = resolve(root, rel).read_bytes()
        require_clean(data.decode("utf-8"))
        contents[kind] = data
        files[kind] = {"path": rel, "sha256": digest(data), "owner": OWNERS[kind]}
    body = {"schema_version": 1, "task": task_id(task), "authority": "control", "files": files}
    body["revision"] = digest(encoded(body))
    return body, contents


def snapshot_rel(task: str, revision: str) -> str:
    if not HASH.fullmatch(revision):
        raise ValueError("Invalid context revision")
    return f".github/tasks/context/task-{task_id(task)}/{revision}"


def check_context(control: Path, task_root: Path, task: str, revision: str) -> dict:
    if control.resolve() == task_root.resolve():
        raise ValueError("Control and Task worktrees must differ")
    current, _ = authority(control, task)
    if current["revision"] != revision:
        raise Blocked("STALE_CONTEXT: control revision changed")
    directory = snapshot_rel(task, revision)
    manifest_path = resolve(task_root, directory + "/manifest.json")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest != current:
        raise Blocked("STALE_CONTEXT: manifest does not match authority")
    for kind, entry in current["files"].items():
        p = resolve(task_root, directory + "/" + kind + ".md")
        if digest(p.read_bytes()) != entry["sha256"]:
            raise Blocked("STALE_CONTEXT: snapshot content changed")
    return current


@contextmanager
def context_lock(root: Path):
    path = resolve(root, ".github/tasks/.harness-context-lock", exists=False)
    try:
        path.mkdir()
    except FileExistsError:
        raise Blocked("CONTEXT_BUSY: another publisher/synchronizer holds the lock") from None
    try:
        yield
    finally:
        path.rmdir()


def idle_control(control: Path, task: str) -> None:
    state = resolve(control, ".github/tasks/state.json", exists=False)
    if state.exists():
        data = json.loads(state.read_text(encoding="utf-8"))
        if data.get("active_worker") is not None or data.get("task") not in {None, task}:
            raise Blocked("CONTEXT_BUSY: active worker or another Task")


def publish_context(control: Path, task: str, kind: str, content: bytes,
                    role: str, expected: str) -> str:
    """Owner-only CAS publication; state is never written, even by Orchestrator."""
    if kind not in OWNERS or role != OWNERS[kind]:
        raise ValueError("Artifact owner required")
    require_clean(content.decode("utf-8"))
    with context_lock(control):
        idle_control(control, task)
        target = resolve(control, artifact(task, kind), exists=False)
        actual = digest(target.read_bytes()) if target.exists() else "absent"
        if actual != expected:
            raise Blocked("CONTEXT_CONFLICT: expected hash differs; nothing overwritten")
        fd, name = tempfile.mkstemp(prefix=".context-", dir=target.parent)
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(content)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(name, target)
        finally:
            if os.path.exists(name):
                os.unlink(name)
    return digest(content)


def sync_context(control: Path, task_root: Path, task: str, role: str,
                 expected_revision: str) -> dict:
    if role != "orchestrator":
        raise ValueError("Only Orchestrator may replicate context")
    if control.resolve() == task_root.resolve():
        raise ValueError("Control and Task worktrees must differ")
    with context_lock(control), context_lock(task_root):
        idle_control(control, task)
        manifest, contents = authority(control, task)
        if manifest["revision"] != expected_revision:
            raise Blocked("STALE_CONTEXT: source changed since approval")
        directory = snapshot_rel(task, expected_revision)
        target = resolve(task_root, directory, exists=False)
        if target.exists():
            return check_context(control, task_root, task, expected_revision)
        target.parent.mkdir(parents=True, exist_ok=True)
        # A unique staging directory is not a state file or a ready snapshot.
        with tempfile.TemporaryDirectory(prefix=".context-", dir=target.parent) as temp:
            stage = Path(temp)
            for kind, content in contents.items():
                (stage / (kind + ".md")).write_bytes(content)
            if authority(control, task)[0] != manifest:
                raise Blocked("STALE_CONTEXT: source changed during copy")
            (stage / "manifest.json").write_bytes(encoded(manifest))
            stage.rename(target)  # no replacement of an existing revision
        return check_context(control, task_root, task, expected_revision)


def launch_check(control: Path, task_root: Path, task: str, role: str,
                 revision: str, paths: list[str], argv: list[str] | None = None) -> None:
    if role not in ROLES:
        raise ValueError("Unknown role")
    # Strict equality additionally rejects short aliases/config overrides.
    config = tomllib.loads((ROOT / ".orca/agents" / (role + ".toml")).read_text(encoding="utf-8"))
    inv = config["invocation"]
    candidate = inv.get("candidate_command", inv.get("candidate_launch"))
    if argv is not None and (
        not isinstance(argv, list) or not all(isinstance(a, str) for a in argv)
        or any(BYPASS.search(a) or a.lower() in UNSAFE_VALUES for a in argv)
        or argv != candidate
    ):
        raise Blocked("PERMISSION_BYPASS: unapproved argv")
    idle_control(control, task)
    check_context(control, task_root, task, revision)
    handoff_inputs(task_root, task, paths)
    # There is deliberately no self-attestation JSON, --approved option, token,
    # timeout approval or subprocess branch capable of launching a provider.
    raise Blocked("SANDBOX_UNVERIFIED: no verified role sandbox and live human approval adapter")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    paths = sub.add_parser("paths", help="Resolve and hash receiving-Task artifacts")
    paths.add_argument("--root", type=Path, required=True)
    paths.add_argument("--task", required=True)
    paths.add_argument("--path", action="append", required=True)
    scan = sub.add_parser("scan", help="Inspect explicit NEW report/log paths; never edit")
    scan.add_argument("--root", type=Path, required=True)
    scan.add_argument("--path", action="append", required=True)
    for name in ("context-check", "context-sync", "launch-check"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--control", type=Path, required=True)
        cmd.add_argument("--task-root", type=Path, required=True)
        cmd.add_argument("--task", required=True)
        cmd.add_argument("--revision", required=True)
        if name != "context-check":
            cmd.add_argument("--role", choices=ROLES, required=True)
        if name == "launch-check":
            cmd.add_argument("--path", action="append", default=[])
            cmd.add_argument("--argv-json", type=json.loads)
    revision = sub.add_parser("context-revision", help="Hash canonical control context")
    revision.add_argument("--control", type=Path, required=True)
    revision.add_argument("--task", required=True)
    pub = sub.add_parser("context-publish", help="Owner-only compare-and-swap publication")
    pub.add_argument("--control", type=Path, required=True)
    pub.add_argument("--task", required=True)
    pub.add_argument("--kind", choices=KINDS, required=True)
    pub.add_argument("--role", choices=ROLES, required=True)
    pub.add_argument("--input", type=Path, required=True)
    pub.add_argument("--expected-sha256", required=True)
    args = parser.parse_args()
    try:
        if hasattr(args, "task_root"):
            verify_pair(args.control, args.task_root)
        elif hasattr(args, "control"):
            worktree_identity(args.control)
        else:
            worktree_identity(args.root)
        if args.action == "paths":
            identity = worktree_identity(args.root)
            identity.pop("_common")
            result = {"worktree": identity, "inputs": handoff_inputs(args.root, args.task, args.path)}
        elif args.action == "scan":
            result = {}
            for raw in args.path:
                rel = relative(raw)
                found = findings(rel + "\n" + resolve(args.root, rel).read_text(encoding="utf-8"))
                if found:
                    result[rel] = found
            print(json.dumps({"status": "FAIL" if result else "PASS", "findings": result}, indent=2))
            return int(bool(result))
        elif args.action == "context-revision":
            result = authority(args.control, args.task)[0]
        elif args.action == "context-publish":
            result = {"sha256": publish_context(args.control, args.task, args.kind,
                      args.input.read_bytes(), args.role, args.expected_sha256),
                      "event": {"event": "context_published", "task": args.task,
                                "kind": args.kind, "owner": args.role}}
        elif args.action == "context-sync":
            result = {"context": sync_context(args.control, args.task_root, args.task, args.role, args.revision),
                      "event": {"event": "context_synchronized", "task": args.task,
                                "revision": args.revision, "owner": "orchestrator"}}
        elif args.action == "context-check":
            result = check_context(args.control, args.task_root, args.task, args.revision)
        else:
            launch_check(args.control, args.task_root, args.task, args.role, args.revision,
                         args.path, args.argv_json)
            raise AssertionError("Unreachable: no verified runtime adapter")
        print(json.dumps(result, indent=2))
        return 0
    except Blocked as exc:
        print(json.dumps({"status": "BLOCKED", "reason": sanitize(str(exc)),
                          "event": {"event": "harness_incident", "action": args.action}}))
        return 2
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        # OS exception messages can contain absolute paths; return a category.
        print(json.dumps({"status": "FAIL", "reason": type(exc).__name__}))
        return 1


if __name__ == "__main__":
    sys.exit(main())
