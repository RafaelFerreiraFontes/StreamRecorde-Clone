#!/usr/bin/env python3
"""Deterministic Task state transitions for the Orca supervised flow (stdlib only).

Only the Orchestrator applies transitions (`--role orchestrator`). The only file written is
<control>/.github/tasks/state.json, via a temporary sibling, json.load validation and an
atomic replace, under an exclusive lock file. Coordinator instructions are applied here;
this module never dispatches a worker and never records a permission decision.

Schema: v1 (existing fields) is readable. Writes produce v2, which only adds fields.
Returns: fixing verdicts (reviewer reject, QA fail, Gate fixing) each consume one return,
counted once per verdict id. Gate replan and infrastructure failures consume none.
The third return forces `coordinator-review`; dispatch stays blocked until a human
continuation is recorded.
Base branch (HARNESS-HOTFIX-001): `init --base-branch` accepts a legitimate local Git branch
name (valid_branch_name: shape, path structure, ambiguity, then `git check-ref-format
refs/heads/<name>`). verify_base_ref requires refs/heads/<name> in the control repository to
resolve to --base-sha before the state lock is taken. Refusals: INIT_INPUT_INVALID,
INIT_BASE_MISSING, INIT_BASE_MISMATCH; nothing is written.
"""
from __future__ import annotations

import argparse
from collections.abc import Callable
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import string
import subprocess
import sys
import tempfile

from harness_privacy import decoded, findings, sanitize
import harness_guard as guard

STATE_REL = ".github/tasks/state.json"
TEMPLATE_REL = ".github/tasks/state.template.json"
LOCK_REL = ".github/tasks/.harness-state.lock"
# Orca terminal/dispatch handles use letters, digits, "_", "." and "-" (for example term_... or term-...).
# Path-like, empty, over-long, ".." or leading-punctuation ids are refused.
DISPATCH_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}")
WORKTREE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,39}")
BRANCH = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,119}")
BRANCH_FORBIDDEN_FIRST = frozenset({"refs", "heads", "remotes", "tags"})
FULL_SHA = re.compile(r"[0-9a-f]{40}")
GIT_TIMEOUT = 15
STATES =("planned", "implement", "fixing", "review", "qa", "gate",
          "user-approve", "coordinator-review", "done")
STAGE_ROLE = {"implement": "developer", "fixing": "developer", "review": "reviewer",
              "qa": "qa", "gate": "gate"}
STAGE_OWNER = {**STAGE_ROLE, "planned": "coordinator", "coordinator-review": "coordinator",
               "user-approve": "human", "done": "none"}
RETURN_LIMIT = 3
OUTCOMES = ("done", "failed", "lost", "exited")
HUMAN_EVENTS = ("human-continue", "human-approve", "human-replan")
# event -> (allowed source states, target state, consumes a return)
EVENTS = {
    "start-implement": (("planned",), "implement", False),
    "developer-done": (("implement", "fixing"), "review", False),
    "reviewer-pass": (("review",), "qa", False),
    "reviewer-reject": (("review",), "fixing", True),
    "qa-pass": (("qa",), "gate", False),
    "qa-fail": (("qa",), "fixing", True),
    "gate-pass": (("gate",), "user-approve", False),
    "gate-fixing": (("gate",), "fixing", True),
    "gate-replan": (("gate",), "planned", False),
    "human-approve": (("user-approve",), "done", False),
    "human-continue": (("coordinator-review",), "fixing", False),
    "human-replan": (("coordinator-review",), "planned", False),
}
V2_DEFAULTS = {
    "launch": {"method": None, "admissions": []},
    "dispatches": [],
    "returns_log": [],
    "continuations": [],
}


class Refused(ValueError):
    """A transition or dispatch is not allowed in the current state. Nothing is written."""


def load(control: Path) -> dict | None:
    path = guard.resolve(control, STATE_REL, exists=False)
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    validate(data)
    return data


def upgrade(data: dict) -> dict:
    """Additive v2: keep every v1 field, add missing v2 fields with defaults."""
    upgraded = dict(data)
    for key, default in V2_DEFAULTS.items():
        if key not in upgraded:
            upgraded[key] = json.loads(json.dumps(default))
    upgraded["schema_version"] = 2
    upgraded.setdefault("launch", {}).setdefault("admissions", [])
    upgraded["launch"].setdefault("method", None)
    return upgraded


def validate(data: dict) -> None:
    if data.get("schema_version") not in (1, 2):
        raise Refused("STATE_SCHEMA_UNKNOWN")
    if data.get("status") not in STATES:
        raise Refused("STATE_STATUS_UNKNOWN")
    if not isinstance(data.get("returns"), int) or data["returns"] < 0:
        raise Refused("STATE_RETURNS_INVALID")
    if data.get("active_worker") is not None and not isinstance(data["active_worker"], dict):
        raise Refused("STATE_ACTIVE_WORKER_INVALID")


# Absolute-path policy (D8, plan sections 26 and 29; D15 structural rule). Relative paths and
# identifiers are always allowed. An absolute local path is accepted only as the value of the key
# "absolute_path" inside an object {"absolute_path": ..., "reason": "<non-empty string>"}. Personal
# paths and secrets are refused with or without a reason (privacy_refusal, on the whole text).
#
# The rule is STRUCTURAL, not a text search: the parsed JSON is walked and only string VALUES are
# inspected; dictionary keys and free text are not matched. A string value is an absolute path when
# it starts with "/", with a drive letter followed by ":" and "/" or a backslash, with two backslashes
# (UNC), with "~/" or "~\" (home-relative) or with "file://". Its first character or component may be
# any Unicode character. Percent-encoded values are also inspected after decoding. Strings that only
# contain a slash (prose such as "path: /", URLs, "a/b", "./x", "../x") are not absolute paths.
# Refusals name the category and the JSON location only; the matched value is never echoed.
ABSOLUTE_FIELDS = frozenset({"absolute_path", "reason"})
ASCII_LETTERS = frozenset(string.ascii_letters)
SAFE_KEY = re.compile(r"[A-Za-z_][A-Za-z0-9_-]{0,39}")


def privacy_refusal(text: str) -> None:
    """Explicit refusal with a category only (never the matched text); nothing is written."""
    categories = findings(text)
    if categories:
        raise Refused("PRIVACY_REFUSED: category " + ", ".join(categories) + "; nothing written")


def text_refusal(text: str) -> None:
    """Privacy and structural absolute-path policy for any state or archive text, before a write.

    The privacy gate runs on the whole text, so a personal path is refused even inside a reasoned
    absolute-path object. The absolute-path rule is structural: the parsed JSON is walked and each
    string VALUE is tested (dictionary keys and free text are not matched). Non-JSON text is tested
    as one string value.
    """
    privacy_refusal(text)
    try:
        root = json.loads(text)
    except ValueError:
        root = text
    check_node(root, ())


def is_absolute_path(value: str) -> bool:
    """Structural test of one string value: see the policy comment above. No pattern search."""
    if value.startswith(("/", "\\\\", "~/", "~\\")) or value[:7].lower() == "file://":
        return True
    return len(value) >= 3 and value[0] in ASCII_LETTERS and value[1] == ":" and value[2] in "/\\"


def check_node(node, where: tuple) -> None:
    if isinstance(node, dict):
        if set(node) == ABSOLUTE_FIELDS and isinstance(node["absolute_path"], str) \
                and isinstance(node["reason"], str) and node["reason"].strip():
            check_string(node["reason"], where + ("reason",))  # the explicitly reasoned path is allowed
            return
        for key, value in node.items():
            check_node(value, where + (key,))  # dictionary keys are not values and are not tested
    elif isinstance(node, list):
        for index, value in enumerate(node):
            check_node(value, where + (index,))
    elif isinstance(node, str):
        check_string(node, where)


def check_string(value: str, where: tuple) -> None:
    # The raw value and its percent-decoded form are both tested (an encoded "/" is still a path).
    if is_absolute_path(value) or is_absolute_path(decoded(value)):
        raise Refused("ABSOLUTE_PATH_REFUSED: category absolute-path at " + json_location(where)
                      + "; absolute paths need an object with absolute_path and a non-empty reason;"
                      + " nothing written")


def json_location(parts: tuple) -> str:
    """Location of a JSON value. Keys that are not plain identifiers are not echoed."""
    if not parts:
        return "(root)"
    location = ""
    for part in parts:
        if isinstance(part, int):
            location += f"[{part}]"
        elif SAFE_KEY.fullmatch(part):
            location += "." + part
        else:
            location += "[<key>]"
    return location.lstrip(".")


def safe_dispatch_id(value: str) -> str:
    """Safe Orca handle alphabet with a length limit; path-like and empty ids are refused."""
    if not isinstance(value, str) or not DISPATCH_ID.fullmatch(value) or ".." in value:
        raise ValueError("Invalid dispatch identifier")
    return value


def save(control: Path, data: dict) -> None:
    """Temporary sibling, json.load validation, then atomic replace. Personal paths and secrets are
    refused; absolute local paths are refused unless carried by a reasoned object (D8)."""
    validate(data)
    text = json.dumps(data, sort_keys=True, indent=2) + "\n"
    text_refusal(text)
    target = guard.resolve(control, STATE_REL, exists=False)
    fd, name = tempfile.mkstemp(prefix=".state-", suffix=".tmp", dir=target.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        with open(name, encoding="utf-8") as handle:
            json.load(handle)
        os.replace(name, target)
    finally:
        if os.path.exists(name):
            os.unlink(name)


@contextmanager
def state_lock(control: Path):
    path = guard.resolve(control, LOCK_REL, exists=False)
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        raise Refused("STATE_LOCKED: another state writer holds the lock") from None
    os.close(fd)
    try:
        yield
    finally:
        os.unlink(path)


def require_orchestrator(role: str) -> None:
    if role != "orchestrator":
        raise Refused("STATE_WRITER_ROLE: only the Orchestrator writes state.json")


def owned_by(data: dict | None, task: str) -> dict:
    if data is None:
        raise Refused("STATE_MISSING: initialize the Task state first")
    if data.get("task") != task:
        raise Refused("STATE_OTHER_TASK: state belongs to another Task")
    return data


def write_archive(path: Path, text: str) -> None:
    """Atomic, no-overwrite archive write: validated temporary sibling, then replace (R2-2)."""
    if path.exists():
        raise Refused("STATE_ARCHIVE_EXISTS")
    fd, name = tempfile.mkstemp(prefix=".archive-", suffix=".tmp", dir=path.parent)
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


def run_git(args: list[str]) -> subprocess.CompletedProcess | None:
    """Run Git without a shell, with no input and a timeout. None when Git cannot run (fail closed)."""
    try:
        return subprocess.run(["git", *args], stdin=subprocess.DEVNULL, capture_output=True,
                              shell=False, timeout=GIT_TIMEOUT, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None


def valid_branch_name(name: object) -> bool:
    """R1 (HARNESS-HOTFIX-001): True only for a legitimate Git local branch name.

    Stops at the first refusal, in this order:
    1. A str of 1 to 120 characters.
    2. Shape: the BRANCH expression, fullmatched. No leading "-", "/", "~", "@", drive letter or
       absolute path; only [A-Za-z0-9._/-] characters.
    3. Structure on the "/" segments: no empty segment (no "//", no leading or trailing "/"), no
       "." or ".." segment, no segment starting or ending with ".", no ".lock" suffix, no ".." anywhere,
       no Windows device name segment (guard.RESERVED).
    4. Ambiguity: not "HEAD", first segment not refs, heads, remotes or tags, not 40 lowercase hex.
    5. `git check-ref-format refs/heads/<name>` exits 0. The "--branch" form is never used because
       it expands "@{-N}". Git runs only after steps 1 to 4 passed; if Git cannot run, the name
       is refused.
    """
    if not isinstance(name, str) or not 1 <= len(name) <= 120:
        return False
    if not BRANCH.fullmatch(name) or ".." in name:
        return False
    segments = name.split("/")
    for segment in segments:
        if (not segment or segment in {".", ".."} or segment.startswith(".")
                or segment.endswith((".", ".lock")) or guard.RESERVED.fullmatch(segment)):
            return False
    if name == "HEAD" or segments[0] in BRANCH_FORBIDDEN_FIRST or FULL_SHA.fullmatch(name):
        return False
    result = run_git(["check-ref-format", "refs/heads/" + name])
    return result is not None and result.returncode == 0


def verify_base_ref(control: Path, base_branch: str, base_sha: str) -> None:
    """R3 (HARNESS-HOTFIX-001): refs/heads/<base_branch> in the control repository must resolve to base_sha.

    Only the local branch counts: the full ref is named explicitly, so a tag or another ref with the
    same name never satisfies the check. Refusals: INIT_INPUT_INVALID (name or SHA shape),
    INIT_BASE_MISSING (no such branch, or Git cannot answer: fail closed), INIT_BASE_MISMATCH (a
    different commit). Messages never echo a path. The CLI calls this before the state lock is taken,
    so a refusal writes nothing and leaves no lock behind.
    """
    if not valid_branch_name(base_branch) or not FULL_SHA.fullmatch(base_sha):
        raise Refused("INIT_INPUT_INVALID: base branch or base commit")
    result = run_git(["-C", str(control), "rev-parse", "--verify", "--quiet",
                      "refs/heads/" + base_branch + "^{commit}"])
    if result is None or result.returncode != 0:
        raise Refused("INIT_BASE_MISSING: local branch not found or not verifiable")
    if result.stdout.decode("utf-8", "replace").strip() != base_sha:
        raise Refused("INIT_BASE_MISMATCH: local branch does not point at base_sha")


def init_state(control: Path, template: dict, task: str, base_branch: str, base_sha: str,
               launch_method: str, archive_name: str | None, worktree_id: str = "task",
               worktree_branch: str | None = None,
               write_state: Callable[[dict], None] | None = None) -> dict:
    """Create the Task state. Worktrees are stored by identifier only, never by local path (F7).

    Ordering (R2-2): every refusal, including the privacy and absolute-path policy for the archived
    legacy state and for the new state, is decided BEFORE anything is written. The archive is then
    written atomically. When `write_state` is given it persists the new state; if that write fails,
    the new archive is removed again, and the old state is never replaced by a failed call.

    `base_branch` is checked by valid_branch_name (R1). The branch-to-SHA correspondence is not
    checked here: the CLI runs verify_base_ref (R3) before taking the lock, so this function stays
    free of that Git call and keeps working with synthetic SHAs in tests.
    """
    guard.task_id(task)
    if not re.fullmatch(r"[0-9a-f]{40}", base_sha) or not valid_branch_name(base_branch):
        raise Refused("INIT_INPUT_INVALID: base branch or base commit")
    if not WORKTREE_ID.fullmatch(worktree_id):
        raise Refused("INIT_INPUT_INVALID: worktree identifier")
    if worktree_branch is not None and (not BRANCH.fullmatch(worktree_branch) or ".." in worktree_branch):
        raise Refused("INIT_INPUT_INVALID: worktree branch")
    # Case-insensitive identity against existing Task directories, artifacts and archives (R4, R2-3).
    guard.assert_unique_task(control, task)
    existing = load(control)
    archive, archive_text = None, None
    if existing is not None:
        # A finished state may be archived under the finished Task's directory, then replaced (plan D2, 15).
        if existing.get("status") != "done" or existing.get("active_worker") is not None:
            raise Refused("STATE_OCCUPIED: only a finished state can be replaced")
        if not archive_name or not guard.SAFE_ID.fullmatch(archive_name):
            raise Refused("STATE_ARCHIVE_NAME_REQUIRED")
        finished = existing.get("task")
        if not isinstance(finished, str):
            raise Refused("STATE_OCCUPIED: finished state names no Task")
        guard.task_id(finished)
        archive_rel = f"{guard.task_dir(finished)}/state.{archive_name}.json"
        archive = guard.resolve(control, archive_rel, exists=False)
        if archive.exists():
            raise Refused("STATE_ARCHIVE_EXISTS")
        archive_text = json.dumps(existing, sort_keys=True, indent=2) + "\n"
        text_refusal(archive_text)  # the legacy content is checked before any archive write
    data = upgrade(template)
    worktree = {"id": worktree_id, "branch": worktree_branch,
                "base_branch": base_branch, "base_sha": base_sha}
    data.update({"task": task, "task_dir": guard.task_dir(task),
                 "base_branch": base_branch, "base_sha": base_sha,
                 "status": "planned", "stage": "coordinator", "returns": 0,
                 "active_worker": None, "worktrees": [worktree], "pending_questions": [],
                 "human_approvals": [], "events": []})
    data["launch"]["method"] = launch_method
    text_refusal(json.dumps(data, sort_keys=True, indent=2) + "\n")  # the new state too, still before any write
    if archive is None:
        if write_state is not None:
            write_state(data)
        return data
    created_dir = not archive.parent.exists()
    archive.parent.mkdir(parents=True, exist_ok=True)
    write_archive(archive, archive_text)
    if write_state is not None:
        try:
            write_state(data)
        except BaseException:
            # The later state write failed: remove the archive this call created, keep the old state.
            archive.unlink(missing_ok=True)
            if created_dir:
                try:
                    archive.parent.rmdir()
                except OSError:
                    pass
            raise
    return data


def begin(data: dict, dispatch_id: str, role: str) -> dict:
    """Start the single active worker. Refused in coordinator-review (no dispatch until continuation)."""
    dispatch_id = safe_dispatch_id(dispatch_id)
    if data["active_worker"] is not None:
        raise Refused("ACTIVE_WORKER: one worker at a time")
    if data["status"] not in STAGE_ROLE:
        raise Refused("DISPATCH_NOT_ALLOWED_IN_STATE")
    if STAGE_ROLE[data["status"]] != role:
        raise Refused("DISPATCH_ROLE_MISMATCH: stage expects " + STAGE_ROLE[data["status"]])
    if any(d.get("dispatch_id") == dispatch_id for d in data["dispatches"]):
        raise Refused("DISPATCH_ID_REUSED")
    data["active_worker"] = {"dispatch_id": dispatch_id, "role": role}
    data["dispatches"].append({"dispatch_id": dispatch_id, "role": role,
                               "stage": data["status"], "outcome": None})
    return data


def finish(data: dict, dispatch_id: str, outcome: str) -> dict:
    """Release the slot. Failed, lost or exited workers consume no return and keep the stage."""
    if outcome not in OUTCOMES:
        raise Refused("OUTCOME_INVALID")
    dispatch_id = safe_dispatch_id(dispatch_id)
    active = data["active_worker"]
    if active is None or active.get("dispatch_id") != dispatch_id:
        raise Refused("NO_MATCHING_ACTIVE_WORKER")
    for entry in data["dispatches"]:
        if entry.get("dispatch_id") == dispatch_id:
            entry["outcome"] = outcome
    data["active_worker"] = None
    return data


def apply_event(data: dict, event: str, *, verdict_id: str | None = None,
                human_ref: str | None = None, finding_ids: list[str] | None = None) -> dict:
    """Apply one Coordinator-instructed transition. Returns the (possibly unchanged) state."""
    if event not in EVENTS:
        raise Refused("EVENT_UNKNOWN")
    sources, target, consumes = EVENTS[event]
    if data["active_worker"] is not None:
        raise Refused("ACTIVE_WORKER: finish the running worker first")
    if consumes:
        if not verdict_id:
            raise Refused("VERDICT_ID_REQUIRED")
        guard.task_id(verdict_id)
        if any(r["verdict_id"] == verdict_id for r in data["returns_log"]):
            # Retry of an already counted verdict: no second increment, no state change.
            return data
    if data["status"] not in sources:
        raise Refused("ILLEGAL_TRANSITION: " + data["status"] + " -> " + event)
    stage_role = STAGE_ROLE.get(data["status"])
    if stage_role is not None:
        # A verdict must follow a finished worker of the current stage (same role, outcome done).
        last = data["dispatches"][-1] if data["dispatches"] else None
        if (last is None or last.get("role") != stage_role or last.get("stage") != data["status"]
                or last.get("outcome") != "done"):
            raise Refused("NO_COMPLETED_WORKER_FOR_STAGE: dispatch and finish the stage worker first")
    if event in HUMAN_EVENTS and not human_ref:
        raise Refused("HUMAN_RECORD_REQUIRED: a human decision reference is needed")
    previous = data["status"]
    if consumes:
        data["returns"] += 1
        data["returns_log"].append({
            "verdict_id": verdict_id, "event": event, "from": previous,
            "finding_ids": sorted(finding_ids or []), "counter_after": data["returns"],
        })
        if data["returns"] >= RETURN_LIMIT:
            target = "coordinator-review"
    if event in HUMAN_EVENTS:
        data["continuations"].append({"event": event, "ref": human_ref,
                                      "returns_at": data["returns"]})
        data["human_approvals"].append({"event": event, "ref": human_ref})
    data["status"] = target
    data["stage"] = STAGE_OWNER.get(target, "coordinator")
    data["events"].append({"event": event, "from": previous, "to": target,
                           "returns": data["returns"], "verdict_id": verdict_id})
    return data


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    show = sub.add_parser("show", help="Print the state (read-only)")
    show.add_argument("--control", type=Path, required=True)
    init = sub.add_parser("init", help="Create the Task state from the template (Orchestrator)")
    init.add_argument("--control", type=Path, required=True)
    init.add_argument("--role", choices=guard.ROLES, required=True)
    init.add_argument("--task", required=True)
    init.add_argument("--base-branch", required=True)
    init.add_argument("--base-sha", required=True)
    init.add_argument("--launch-method", default="orca_terminal_tui")
    init.add_argument("--archive-name", help="Required when replacing a finished state")
    init.add_argument("--worktree-id", default="task", help="Worktree identifier (never a path)")
    init.add_argument("--worktree-branch", default=None)
    for name in ("apply", "begin", "finish"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--control", type=Path, required=True)
        cmd.add_argument("--role", choices=guard.ROLES, required=True)
        cmd.add_argument("--task", required=True)
        if name == "apply":
            cmd.add_argument("--event", choices=tuple(EVENTS), required=True)
            cmd.add_argument("--verdict-id")
            cmd.add_argument("--human-ref")
            cmd.add_argument("--finding-id", action="append", default=[])
        if name == "begin":
            cmd.add_argument("--dispatch-id", required=True)
            cmd.add_argument("--worker-role", choices=tuple(STAGE_ROLE.values()), required=True)
        if name == "finish":
            cmd.add_argument("--dispatch-id", required=True)
            cmd.add_argument("--outcome", choices=OUTCOMES, required=True)
    args = parser.parse_args()
    try:
        if args.action == "show":
            print(json.dumps(load(args.control), indent=2, sort_keys=True))
            return 0
        guard.worktree_identity(args.control)
        if args.action == "init":
            require_orchestrator(args.role)
            template = json.loads(guard.resolve(args.control, TEMPLATE_REL).read_text(encoding="utf-8"))
            # R1 and R3 run before the lock: a refused init takes no lock and writes nothing.
            verify_base_ref(args.control, args.base_branch, args.base_sha)
            with state_lock(args.control):
                # The state write runs inside init_state so a failed write also removes its archive.
                init_state(args.control, template, args.task, args.base_branch,
                           args.base_sha, args.launch_method, args.archive_name,
                           args.worktree_id, args.worktree_branch,
                           write_state=lambda new: save(args.control, new))
            result = {"status": "PASS", "task": args.task, "state": "planned"}
        else:
            require_orchestrator(args.role)
            with state_lock(args.control):
                data = upgrade(owned_by(load(args.control), args.task))
                if args.action == "apply":
                    logged_before = len(data["returns_log"])
                    apply_event(data, args.event, verdict_id=args.verdict_id,
                                human_ref=args.human_ref, finding_ids=args.finding_id)
                    result = {"status": "PASS", "event": args.event, "state": data["status"],
                              "returns": data["returns"],
                              "counted_now": len(data["returns_log"]) > logged_before}
                elif args.action == "begin":
                    begin(data, args.dispatch_id, args.worker_role)
                    result = {"status": "PASS", "dispatch_id": args.dispatch_id,
                              "state": data["status"]}
                else:
                    finish(data, args.dispatch_id, args.outcome)
                    result = {"status": "PASS", "dispatch_id": args.dispatch_id,
                              "outcome": args.outcome, "state": data["status"]}
                save(args.control, data)
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0
    except guard.Blocked as exc:
        print(json.dumps({"status": "BLOCKED", "reason": sanitize(str(exc))}))
        return 2
    except Refused as exc:
        print(json.dumps({"status": "REFUSED", "reason": sanitize(str(exc))}))
        return 2
    except ValueError as exc:
        text = str(exc)
        if text.startswith("PRIVACY:"):
            # Guard-side privacy refusals carry only categories; report them explicitly.
            print(json.dumps({"status": "REFUSED", "reason": "PRIVACY_REFUSED: category "
                              + text[len("PRIVACY:"):].strip() + "; nothing written"}))
            return 2
        print(json.dumps({"status": "FAIL", "reason": type(exc).__name__}))
        return 1
    except OSError as exc:
        print(json.dumps({"status": "FAIL", "reason": type(exc).__name__}))
        return 1


if __name__ == "__main__":
    sys.exit(main())
