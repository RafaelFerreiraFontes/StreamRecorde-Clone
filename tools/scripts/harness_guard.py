#!/usr/bin/env python3
"""Fail-closed launch preflight, scoped paths and immutable context snapshots.

Python 3.12+. No model, worker, shell or state writer is implemented here. Role arguments
check protocol ownership; they are NOT authentication or an OS sandbox.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import fnmatch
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
# "legacy" = historical flat names (read compatibility only, never a write target);
# "task" = .github/tasks/task-<lowercased id>/ (the layout for new Task artifacts).
LAYOUTS = ("legacy", "task")
LEGACY_FLAT = re.compile(r"\.github/tasks/(?:task-[^/]+\.md|evidence/task-[^/]+)")
WAVE_DIR = re.compile(r"wave-\d{2}")
SUBTASK_DIR = re.compile(r"\d{2}-[a-z0-9][a-z0-9-]{0,60}")
STATE_PATH = ".github/tasks/state.json"
ADMISSION_TIER = "supervised_functional"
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


def task_dir(task: str) -> str:
    """Task directory: .github/tasks/task-<id lowercased>/ (case-insensitive identity)."""
    return ".github/tasks/task-" + task_id(task).lower()


def reject_case_collisions(task_ids: list[str]) -> None:
    """Two Task ids that differ only by case must never share a directory."""
    seen: dict[str, str] = {}
    for raw in task_ids:
        value = task_id(raw)
        if seen.setdefault(value.lower(), value) != value:
            raise Blocked("TASK_ID_CASE_COLLISION: ids differ only by case")


TASK_ARTIFACT_NAME = re.compile(r"task-(.+)-(?:spec|plan|handoff|dev-report|review|qa|gate|questions)\.md")
TASK_EVIDENCE_NAME = re.compile(r"task-(.+)-(?:cli\.json|qa-checks\.log)")


def known_task_ids(control: Path) -> set[str]:
    """Id spellings recorded by existing Task artifacts, Task directories and state files.

    Sources: flat legacy artifacts, Task-directory artifacts and evidence, state.json and
    state archives (top level or inside a Task directory). An unreadable archive fails closed.
    """
    tasks = resolve(control, ".github/tasks", exists=False)
    ids: set[str] = set()
    if not tasks.is_dir():
        return ids

    def from_json(path: Path) -> None:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raise Blocked("TASK_INVENTORY_UNREADABLE: a state file could not be parsed") from None
        value = data.get("task") if isinstance(data, dict) else None
        if isinstance(value, str) and SAFE_ID.fullmatch(value):
            ids.add(value)

    def from_names(directory: Path, pattern: re.Pattern) -> None:
        for entry in directory.iterdir():
            match = pattern.fullmatch(entry.name)
            if entry.is_file() and match:
                ids.add(match.group(1))

    from_names(tasks, TASK_ARTIFACT_NAME)
    for entry in tasks.iterdir():
        if entry.is_file():
            if entry.name == "state.json" or (entry.name.startswith("state.") and entry.name.endswith(".json")):
                from_json(entry)
        elif entry.is_dir() and entry.name.startswith("task-"):
            from_names(entry, TASK_ARTIFACT_NAME)
            evidence = entry / "evidence"
            if evidence.is_dir():
                from_names(evidence, TASK_EVIDENCE_NAME)
            for child in entry.iterdir():
                if child.is_file() and child.name.startswith("state.") and child.name.endswith(".json"):
                    from_json(child)
    ids.discard("")
    return ids


def task_directory_identities(control: Path) -> set[str]:
    """Lowercased identity of every existing .github/tasks/task-* directory, even an empty one (R2-3)."""
    tasks = resolve(control, ".github/tasks", exists=False)
    if not tasks.is_dir():
        return set()
    return {entry.name[len("task-"):].casefold() for entry in tasks.iterdir()
            if entry.is_dir() and entry.name.startswith("task-") and len(entry.name) > len("task-")}


def assert_unique_task(control: Path, task: str) -> None:
    """Case-insensitive identity. An existing Task directory occupies its lowercased identity even
    when it holds no recognized artifact. Its accepted spelling must come from authoritative metadata
    (state or artifact names); when that cannot be established the request is refused, never guessed.
    Context manifests are not a spelling source."""
    task_id(task)
    spellings = known_task_ids(control)
    key = task.casefold()
    for known in spellings:
        if known != task and known.casefold() == key:
            raise Blocked("TASK_ID_CASE_COLLISION: id differs only by case from an existing Task")
    if key in task_directory_identities(control) and task not in spellings:
        raise Blocked("TASK_IDENTITY_UNESTABLISHED: an existing Task directory names no "
                      "authoritative spelling; refusing to guess")


def wave_artifact(wave: str, subtask_dir: str, kind: str, subtask: str) -> str:
    """Wave subtask folder: .github/tasks/wave-NN/NN-slug/task-<subtask id>-<kind>.md."""
    if not WAVE_DIR.fullmatch(wave) or not SUBTASK_DIR.fullmatch(subtask_dir):
        raise ValueError("Invalid Wave layout")
    if kind not in (*KINDS, *REPORTS):
        raise ValueError("Unknown artifact kind")
    return f".github/tasks/{wave}/{subtask_dir}/task-{task_id(subtask)}-{kind}.md"


def is_legacy_flat(value: str) -> bool:
    return bool(LEGACY_FLAT.fullmatch(relative(value)))


def assert_task_write(value: str) -> None:
    """Historical flat names stay readable but are never write targets."""
    if is_legacy_flat(value):
        raise Blocked("LEGACY_READ_ONLY: historical flat artifacts are read-only; "
                      "write under the Task directory layout")


def artifact(task: str, kind: str, suffix: str = "", layout: str = "legacy") -> str:
    task = task_id(task)
    if layout not in LAYOUTS:
        raise ValueError("Unknown artifact layout")
    base = task_dir(task) if layout == "task" else ".github/tasks"
    if kind == "evidence":
        if suffix not in EVIDENCE_SUFFIXES:
            raise Blocked("EVIDENCE_UNREGISTERED: supported suffixes: "
                          + ", ".join(EVIDENCE_SUFFIXES))
        return f"{base}/evidence/task-{task}-{suffix}"
    if kind not in (*KINDS, *REPORTS):
        raise ValueError("Unknown artifact kind")
    return f"{base}/task-{task}-{kind}.md"


def handoff_inputs(root: Path, task: str, paths: list[str], layout: str = "legacy") -> list[dict]:
    """Transport normalized paths with hashes bound to the receiving worktree."""
    task_id(task)
    allowed = {artifact(task, kind, layout=layout) for kind in REPORTS}
    allowed.update(artifact(task, "evidence", suffix, layout=layout) for suffix in EVIDENCE_SUFFIXES)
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


def authority(root: Path, task: str, layout: str = "legacy") -> tuple[dict, dict[str, bytes]]:
    files, contents = {}, {}
    for kind in KINDS:
        rel = artifact(task, kind, layout=layout)
        data = resolve(root, rel).read_bytes()
        require_clean(data.decode("utf-8"))
        contents[kind] = data
        files[kind] = {"path": rel, "sha256": digest(data), "owner": OWNERS[kind]}
    body = {"schema_version": 1, "task": task_id(task), "authority": "control", "files": files}
    body["revision"] = digest(encoded(body))
    return body, contents


def snapshot_rel(task: str, revision: str, layout: str = "legacy") -> str:
    if not HASH.fullmatch(revision):
        raise ValueError("Invalid context revision")
    if layout == "task":
        return f"{task_dir(task)}/context/{revision}"
    return f".github/tasks/context/task-{task_id(task)}/{revision}"


def check_context(control: Path, task_root: Path, task: str, revision: str,
                  layout: str = "legacy") -> dict:
    if control.resolve() == task_root.resolve():
        raise ValueError("Control and Task worktrees must differ")
    current, _ = authority(control, task, layout)
    if current["revision"] != revision:
        raise Blocked("STALE_CONTEXT: control revision changed")
    directory = snapshot_rel(task, revision, layout)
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
                    role: str, expected: str, layout: str = "legacy") -> str:
    """Owner-only CAS publication; state is never written, even by Orchestrator."""
    if kind not in OWNERS or role != OWNERS[kind]:
        raise ValueError("Artifact owner required")
    require_clean(content.decode("utf-8"))
    with context_lock(control):
        idle_control(control, task)
        assert_unique_task(control, task)
        target = resolve(control, artifact(task, kind, layout=layout), exists=False)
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
                 expected_revision: str, layout: str = "legacy") -> dict:
    if role != "orchestrator":
        raise ValueError("Only Orchestrator may replicate context")
    if control.resolve() == task_root.resolve():
        raise ValueError("Control and Task worktrees must differ")
    with context_lock(control), context_lock(task_root):
        idle_control(control, task)
        manifest, contents = authority(control, task, layout)
        if manifest["revision"] != expected_revision:
            raise Blocked("STALE_CONTEXT: source changed since approval")
        directory = snapshot_rel(task, expected_revision, layout)
        target = resolve(task_root, directory, exists=False)
        if target.exists():
            return check_context(control, task_root, task, expected_revision, layout)
        target.parent.mkdir(parents=True, exist_ok=True)
        # A unique staging directory is not a state file or a ready snapshot.
        with tempfile.TemporaryDirectory(prefix=".context-", dir=target.parent) as temp:
            stage = Path(temp)
            for kind, content in contents.items():
                (stage / (kind + ".md")).write_bytes(content)
            if authority(control, task, layout)[0] != manifest:
                raise Blocked("STALE_CONTEXT: source changed during copy")
            (stage / "manifest.json").write_bytes(encoded(manifest))
            stage.rename(target)  # no replacement of an existing revision
        return check_context(control, task_root, task, expected_revision, layout)


def launch_check(control: Path, task_root: Path, task: str, role: str,
                 revision: str, paths: list[str], argv: list[str] | None = None,
                 layout: str = "legacy") -> None:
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
    check_context(control, task_root, task, revision, layout)
    handoff_inputs(task_root, task, paths, layout)
    # There is deliberately no self-attestation JSON, --approved option, token,
    # timeout approval or subprocess branch capable of launching a provider.
    raise Blocked("SANDBOX_UNVERIFIED: no verified role sandbox and live human approval adapter")


def role_config(role: str) -> dict:
    if role not in ROLES:
        raise ValueError("Unknown role")
    return tomllib.loads((ROOT / ".orca/agents" / (role + ".toml")).read_text(encoding="utf-8"))


ADMISSION_LABEL = "process control, not authentication"


def aware_time(value: object) -> datetime | None:
    """ISO-8601 timestamp with an explicit UTC offset, or None."""
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else None


def admission_problem(record: dict, task: str, role: str, contract: dict,
                      now: datetime) -> str | None:
    """Return the first reason a record fails the role contract, or None when it binds."""
    if record.get("task") != task:
        return "ADMISSION_WRONG_TASK"
    if record.get("tier") != ADMISSION_TIER:
        return "ADMISSION_TIER"
    author = record.get("recorded_by")
    if author in ROLES:
        return "ADMISSION_SELF_AUTHORED"
    if author != "human" or record.get("human") is not True:
        return "ADMISSION_NON_HUMAN"
    expires = aware_time(record.get("expires_at"))
    if expires is None:
        return "ADMISSION_EXPIRY_INVALID"
    if expires <= now:
        return "ADMISSION_EXPIRED"
    record_id = record.get("record_id")
    if not isinstance(record_id, str) or not SAFE_PART.fullmatch(record_id):
        return "ADMISSION_RECORD_ID"
    approver = record.get("approved_by")
    if not isinstance(approver, str) or not approver.strip() or approver in ROLES:
        return "ADMISSION_APPROVER"
    decided = aware_time(record.get("decided_at"))
    if decided is None or decided > now:
        return "ADMISSION_DECISION_TIME"
    if record.get("model") != contract["model"]:
        return "ADMISSION_MODEL"
    if record.get("effort") != contract["effort"]:
        return "ADMISSION_EFFORT"
    return None


def admit(control: Path, task: str, role: str, now: datetime | None = None) -> dict:
    """Read-only check of the per-Task human admission record. Never authors one.

    Binds the record to the Task, role, supervised tier, the role TOML's exact model and
    effort, a human approver and a decision time. Label: a process control, not authentication.
    The record is only as trustworthy as the Orchestrator's persistence of the human decision,
    which this check cannot prove.
    """
    task_id(task)
    config = role_config(role)
    orca = config["invocation"].get("orca", {})
    if orca.get("admission_required") is not True or orca.get("admission") != ADMISSION_TIER:
        raise Blocked("ADMISSION_POLICY: role TOML does not declare the supervised tier")
    provider = config.get("provider") or {}
    contract = {"model": provider.get("model"), "effort": provider.get("reasoning_effort")}
    if not isinstance(contract["model"], str) or not isinstance(contract["effort"], str):
        raise Blocked("ADMISSION_POLICY: role TOML lacks the exact model or effort")
    state = resolve(control, STATE_PATH, exists=False)
    if not state.exists():
        raise Blocked("ADMISSION_MISSING: no Task state")
    data = json.loads(state.read_text(encoding="utf-8"))
    if data.get("task") != task:
        raise Blocked("ADMISSION_WRONG_TASK: state belongs to another Task or none")
    now = now or datetime.now(timezone.utc)
    reasons = []
    for record in (data.get("launch") or {}).get("admissions") or []:
        if not isinstance(record, dict) or record.get("role") != role:
            continue
        problem = admission_problem(record, task, role, contract, now)
        if problem is None:
            return {"status": "PASS", "role": role, "tier": ADMISSION_TIER,
                    "record_id": record["record_id"], "label": ADMISSION_LABEL}
        reasons.append(problem)
    if not reasons:
        raise Blocked("ADMISSION_MISSING: no human admission record for this role")
    raise Blocked(reasons[0] + ": no valid human admission record for this role")


def role_allowlist(role: str, task: str) -> tuple[list[str], list[str]]:
    """Role writable paths from the TOML. Placeholders that need the handoff are unresolved."""
    task_id(task)
    values = role_config(role)["scope"].get("writable_paths", [])
    patterns, unresolved = [], []
    for entry in values:
        value = (entry.replace("{task_dir}", task_id(task).lower())
                 .replace("{task}", task)
                 .replace("<revision>", "*"))
        if "<" in value or "{" in value:
            unresolved.append(entry)
        else:
            patterns.append(value)
    return patterns, unresolved


def file_digest(path: Path) -> str:
    sha = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            sha.update(chunk)
    return sha.hexdigest()


# Only Git metadata is excluded. Every other directory, including __pycache__, is inventoried (R2-1):
# expected bytecode is authorized explicitly with --allow patterns, never by a silent exclusion.
SNAPSHOT_EXCLUDED = (".git",)
# Shown in every detective output so no reader mistakes the coverage for a whole-repository guarantee.
DETECTIVE_COVERAGE = "files under the inspected root only; files outside it are NOT covered"
DETECTIVE_LABELS = {"check": "detective", "enforcement": "none", "coverage": DETECTIVE_COVERAGE}


def relative_label(root: Path, filename: object) -> str:
    """Worktree-relative label for diagnostics; never echoes an absolute path."""
    try:
        return Path(os.path.abspath(str(filename))).relative_to(root).as_posix() or "."
    except (TypeError, ValueError):
        return "<outside inspected root>"


def snapshot_tree(root: Path) -> dict:
    """DETECTIVE: hash every file under `root`. Never prevents a write.

    Fail closed: a directory that cannot be enumerated raises Blocked (SNAPSHOT_INCOMPLETE),
    so an incomplete before/after comparison can never report PASS. Files outside the inspected
    root are not covered by this check.
    """
    root = root.resolve(strict=True)
    entries: dict[str, dict] = {}

    def unlistable(error: OSError) -> None:
        raise Blocked("SNAPSHOT_INCOMPLETE: directory could not be enumerated: "
                      + relative_label(root, error.filename) + "; no detective PASS")

    for current, dirs, files in os.walk(root, onerror=unlistable):
        here = Path(current)
        kept = []
        for name in dirs:
            path = here / name
            if name in SNAPSHOT_EXCLUDED:
                continue
            if path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction()):
                entries[path.relative_to(root).as_posix()] = {"type": "link"}
            else:
                kept.append(name)
        dirs[:] = kept
        for name in files:
            if name in SNAPSHOT_EXCLUDED:
                continue
            path = here / name
            rel = path.relative_to(root).as_posix()
            if path.is_symlink():
                entries[rel] = {"type": "link"}
            else:
                entries[rel] = {"type": "file", "sha256": file_digest(path)}
    return {**DETECTIVE_LABELS, "schema": 1, "entries": dict(sorted(entries.items())),
            "excluded": list(SNAPSHOT_EXCLUDED)}


def allow_pattern(value: str) -> str:
    """Worktree-relative glob from the handoff: no absolute, drive, or traversal forms."""
    value = value.replace("\\", "/")
    parts = value.split("/")
    if value.startswith("/") or ":" in value or any(p in {"", ".", ".."} for p in parts):
        raise ValueError("Invalid allowlist pattern")
    return value


def verify_writes(before: dict, after: dict, role: str, task: str,
                  extra_allow: list[str] | None = None) -> dict:
    """DETECTIVE: compare changes with the role allowlist. Labelled detective everywhere."""
    if role not in ROLES:
        raise ValueError("Unknown role")
    patterns, unresolved = role_allowlist(role, task)
    patterns += [allow_pattern(p) for p in (extra_allow or [])]
    keys = set(before["entries"]) | set(after["entries"])
    changed = sorted(k for k in keys if before["entries"].get(k) != after["entries"].get(k))
    violations = []
    for rel in changed:
        kinds = {before["entries"].get(rel, {}).get("type"), after["entries"].get(rel, {}).get("type")}
        if "link" in kinds:
            reason = "LINK_REFUSED"
        elif rel == STATE_PATH and role != "orchestrator":
            reason = "STATE_WRITE_BY_NON_ORCHESTRATOR"
        elif not any(fnmatch.fnmatchcase(rel, pattern) for pattern in patterns):
            reason = "OUTSIDE_ALLOWLIST"
        else:
            continue
        violations.append({"path": rel, "reason": reason})
    return {**DETECTIVE_LABELS, "role": role, "task": task,
            "changed_count": len(changed), "changed": changed, "violations": violations,
            "unresolved_allowlist_entries": unresolved,
            "status": "FAIL" if violations else "PASS"}


def write_json_atomic(path: Path, data: dict) -> None:
    """Temporary sibling, json.load validation, then replace. Never touches the target on error."""
    text = json.dumps(data, sort_keys=True, indent=2) + "\n"
    require_clean(text)
    fd, name = tempfile.mkstemp(prefix=".snapshot-", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        with open(name, encoding="utf-8") as handle:
            json.load(handle)
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    paths = sub.add_parser("paths", help="Resolve and hash receiving-Task artifacts")
    paths.add_argument("--root", type=Path, required=True)
    paths.add_argument("--task", required=True)
    paths.add_argument("--path", action="append", required=True)
    paths.add_argument("--layout", choices=LAYOUTS, default="task",
                       help="task (default): .github/tasks/task-<id>/; legacy: historical flat names (read only)")
    scan = sub.add_parser("scan", help="Inspect explicit NEW report/log paths; never edit")
    scan.add_argument("--root", type=Path, required=True)
    scan.add_argument("--path", action="append", required=True)
    for name in ("context-check", "context-sync", "launch-check"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--control", type=Path, required=True)
        cmd.add_argument("--task-root", type=Path, required=True)
        cmd.add_argument("--task", required=True)
        cmd.add_argument("--revision", required=True)
        cmd.add_argument("--layout", choices=LAYOUTS, default="task")
        if name != "context-check":
            cmd.add_argument("--role", choices=ROLES, required=True)
        if name == "launch-check":
            cmd.add_argument("--path", action="append", default=[])
            cmd.add_argument("--argv-json", type=json.loads)
    revision = sub.add_parser("context-revision", help="Hash canonical control context")
    revision.add_argument("--control", type=Path, required=True)
    revision.add_argument("--task", required=True)
    revision.add_argument("--layout", choices=LAYOUTS, default="task")
    pub = sub.add_parser("context-publish", help="Owner-only compare-and-swap publication")
    pub.add_argument("--control", type=Path, required=True)
    pub.add_argument("--task", required=True)
    pub.add_argument("--kind", choices=KINDS, required=True)
    pub.add_argument("--role", choices=ROLES, required=True)
    pub.add_argument("--input", type=Path, required=True)
    pub.add_argument("--expected-sha256", required=True)
    pub.add_argument("--layout", choices=LAYOUTS, default="task")
    task_path = sub.add_parser("task-path", help="Print a Task-layout artifact path; never writes")
    task_path.add_argument("--task", required=True)
    task_path.add_argument("--kind", choices=(*KINDS, *REPORTS, "evidence"), required=True)
    task_path.add_argument("--suffix", default="")
    task_path.add_argument("--known-task", action="append", default=[])
    wave_path = sub.add_parser("wave-path", help="Print a Wave subtask artifact path; never writes")
    wave_path.add_argument("--wave", required=True)
    wave_path.add_argument("--subtask-dir", required=True)
    wave_path.add_argument("--kind", choices=(*KINDS, *REPORTS), required=True)
    wave_path.add_argument("--subtask", required=True)
    adm = sub.add_parser("admit", help="Read-only check of the per-Task human admission record")
    adm.add_argument("--control", type=Path, required=True)
    adm.add_argument("--task", required=True)
    adm.add_argument("--role", choices=ROLES, required=True)
    snap = sub.add_parser("snapshot", help="DETECTIVE: hash a worktree tree (not a sandbox)")
    snap.add_argument("--root", type=Path, required=True)
    snap.add_argument("--out", type=Path, help="Optional file outside the worktree")
    verify = sub.add_parser("verify-writes", help="DETECTIVE: compare changes with the role allowlist")
    verify.add_argument("--root", type=Path, required=True)
    verify.add_argument("--before", type=Path, required=True)
    verify.add_argument("--role", choices=ROLES, required=True)
    verify.add_argument("--task", required=True)
    verify.add_argument("--allow", action="append", default=[],
                        help="Extra handoff-authorized pattern, worktree-relative")
    args = parser.parse_args()
    # Every detective output, including failures, carries the detective / enforcement none / coverage labels.
    labels = DETECTIVE_LABELS if args.action in ("snapshot", "verify-writes") else {}
    try:
        if hasattr(args, "task_root"):
            verify_pair(args.control, args.task_root)
        elif hasattr(args, "control"):
            worktree_identity(args.control)
        elif hasattr(args, "root"):
            worktree_identity(args.root)
        if args.action == "task-path":
            reject_case_collisions([*args.known_task, args.task])
            if args.kind == "evidence":
                result = {"path": artifact(args.task, "evidence", args.suffix, layout="task")}
            else:
                result = {"path": artifact(args.task, args.kind, layout="task")}
        elif args.action == "wave-path":
            result = {"path": wave_artifact(args.wave, args.subtask_dir, args.kind, args.subtask)}
        elif args.action == "admit":
            result = admit(args.control, args.task, args.role)
        elif args.action == "snapshot":
            result = snapshot_tree(args.root)
            if args.out is not None:
                if args.out.resolve().is_relative_to(args.root.resolve()):
                    raise ValueError("Snapshot output must live outside the worktree")
                write_json_atomic(args.out, result)
                result = {**DETECTIVE_LABELS, "status": "PASS", "entries": len(result["entries"]),
                          "written": True}
        elif args.action == "verify-writes":
            before = json.loads(args.before.read_text(encoding="utf-8"))
            if before.get("check") != "detective" or "entries" not in before:
                raise ValueError("Not a snapshot file")
            report = verify_writes(before, snapshot_tree(args.root), args.role, args.task, args.allow)
            print(json.dumps(report, indent=2, sort_keys=True))
            return 0 if report["status"] == "PASS" else 1
        elif args.action == "paths":
            identity = worktree_identity(args.root)
            identity.pop("_common")
            result = {"worktree": identity,
                      "inputs": handoff_inputs(args.root, args.task, args.path, args.layout)}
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
            result = authority(args.control, args.task, args.layout)[0]
        elif args.action == "context-publish":
            assert_task_write(artifact(args.task, args.kind, layout=args.layout))
            result = {"sha256": publish_context(args.control, args.task, args.kind,
                      args.input.read_bytes(), args.role, args.expected_sha256, args.layout),
                      "event": {"event": "context_published", "task": args.task,
                                "kind": args.kind, "owner": args.role}}
        elif args.action == "context-sync":
            result = {"context": sync_context(args.control, args.task_root, args.task, args.role,
                                              args.revision, args.layout),
                      "event": {"event": "context_synchronized", "task": args.task,
                                "revision": args.revision, "owner": "orchestrator"}}
        elif args.action == "context-check":
            result = check_context(args.control, args.task_root, args.task, args.revision, args.layout)
        else:
            launch_check(args.control, args.task_root, args.task, args.role, args.revision,
                         args.path, args.argv_json, args.layout)
            raise AssertionError("Unreachable: no verified runtime adapter")
        print(json.dumps(result, indent=2))
        return 0
    except Blocked as exc:
        print(json.dumps({**labels, "status": "BLOCKED", "reason": sanitize(str(exc)),
                          "event": {"event": "harness_incident", "action": args.action}}))
        return 2
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        # OS exception messages can contain absolute paths; return a category.
        print(json.dumps({**labels, "status": "FAIL", "reason": type(exc).__name__}))
        return 1


if __name__ == "__main__":
    sys.exit(main())
