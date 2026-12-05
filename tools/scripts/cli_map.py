#!/usr/bin/env python3
"""Provider CLI help inventory, adapted from Treasure-Hunters-PixelFrog.

Only --version and --help are executed, with closed stdin, no shell and a
timeout. Capture/guide write generated documentation; check/best are read-only.
Model availability is checked separately through Orca and agy catalogs.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CLIS = ("claude", "codex", "agy")
HELP_COMMANDS = {"claude": ((),), "codex": ((), ("exec",)), "agy": ((),)}
RISK = re.compile(
    r"dangerously|yolo|bypass|skip-permissions|no-sandbox|full-auto|"
    r"danger-full-access|disable-approval|approve-for-me|fallback-model|"
    r"ignore-rules|ignore-user-config|skip-git-repo-check|--trust",
    re.I,
)
FLAG = re.compile(r"(?<![\w-])--[a-zA-Z][a-zA-Z0-9-]*\b")
VERSION = re.compile(r"\d+\.\d+\.\d+(?:[-+][\w.-]+)?")
CATEGORIES = {
    "execucao_nao_interativa": {"--print"},
    "modelo": {"--model"},
    "esforco_raciocinio": {"--effort", "--config"},
    "diretorio_de_trabalho": {"--cd", "--add-dir"},
    "saida_estruturada": {"--output-format", "--json", "--output-last-message"},
    "sessao": {"--resume", "--continue", "--session-id"},
    "permissoes": {"--permission-mode", "--permission-prompts", "--sandbox", "--ask-for-approval"},
    "configuracao": {"--config", "--settings", "--profile"},
    "riscos": set(),
}


def executable(cli: str) -> str:
    if cli not in CLIS:
        raise ValueError(f"Unknown CLI: {cli}")
    path = shutil.which(cli + ".exe") or shutil.which(cli)
    if not path or Path(path).suffix.lower() in {".cmd", ".bat", ".ps1"}:
        raise RuntimeError(f"{cli}: native executable not found on PATH")
    if Path(path).stem.lower() != cli or not Path(path).is_absolute():
        raise RuntimeError(f"{cli}: unexpected executable")
    return path


def sanitize(output: str) -> str:
    output = re.sub(r"\x1b\[[0-9;?]*[ -/]*[@-~]", "", output)
    for home in {str(Path.home()), os.environ.get("USERPROFILE", "")}:
        if home and len(home) > 3:
            for variant in {home, home.replace("\\", "/")}:
                output = re.sub(re.escape(variant), "<HOME>", output, flags=re.I)
    output = re.sub(r"(?i)(?:sk-[\w-]{16,}|gh[pousr]_[\w]{20,}|AIza[\w-]{20,}|bearer\s+[\w.-]{20,})", "[REDACTED]", output)
    return output


def run_help(cli: str, *args: str) -> str:
    # Fixed allowlist: no model execution, discovery of arbitrary subcommands or login.
    if tuple(args) not in {("--version",), *(sub + ("--help",) for sub in HELP_COMMANDS[cli])}:
        raise ValueError("Only version/help discovery is permitted")
    keys = ("PATH", "PATHEXT", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR",
            "COMSPEC", "TEMP", "TMP", "USERPROFILE", "HOME", "LOCALAPPDATA",
            "APPDATA", "PROGRAMDATA", "PROGRAMFILES", "LANG", "LC_ALL")
    env = {key: os.environ[key] for key in keys if key in os.environ}
    env.update(NO_COLOR="1", CI="1", TERM="dumb")
    result = subprocess.run([executable(cli), *args], stdin=subprocess.DEVNULL,
                            capture_output=True, shell=False, timeout=30, env=env)
    if result.returncode:
        raise RuntimeError(f"{cli} {' '.join(args)} exited {result.returncode}")
    output = result.stdout or result.stderr
    return sanitize(output.decode("utf-8", errors="replace"))


def installed_version(cli: str) -> str:
    match = VERSION.search(run_help(cli, "--version"))
    if not match:
        raise RuntimeError(f"{cli}: unrecognized version")
    return match.group()


def help_inventory(cli: str) -> dict:
    version = installed_version(cli)
    commands = {}
    for sub in HELP_COMMANDS[cli]:
        raw = run_help(cli, *sub, "--help")
        # Only flag declarations, not examples or prose mentioning a flag.
        flags = sorted({flag for line in raw.splitlines()
                        if line.lstrip().startswith("-")
                        for flag in FLAG.findall(re.split(r"\s{2,}", line.strip(), maxsplit=1)[0])})
        commands[" ".join(sub) or "main"] = {"flags": flags, "help": raw}
    return {"cli": cli, "version": version, "commands": commands}


def location(cli: str, version: str) -> Path:
    return ROOT / "docs" / "harness" / "cli-map" / cli / f"{version}.json"


def read_map(cli: str, version: str | None = None) -> dict:
    folder = ROOT / "docs" / "harness" / "cli-map" / cli
    if version:
        if not VERSION.fullmatch(version):
            raise ValueError("Invalid version")
        path = location(cli, version)
    else:
        candidates = list(folder.glob("*.json"))
        if not candidates:
            raise RuntimeError(f"No recorded map for {cli}; run capture")
        path = max(candidates, key=lambda item: item.stat().st_mtime)
    return json.loads(path.read_text(encoding="utf-8"))


def guide(data: dict) -> str:
    lines = [f"# CLI map: {data['cli']} {data['version']}", "",
             "Consult the current help and approved TOML before every launch.",
             "Risk flags are prohibited. Other listed flags are not automatically approved.", ""]
    for command, entry in data["commands"].items():
        lines.extend([f"## {command}", ""])
        lines.extend(f"- `{flag}`" + (" — PROHIBITED" if RISK.search(flag) else "")
                     for flag in entry["flags"])
        lines.append("")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for action in ("capture", "check", "guide", "best"):
        cmd = sub.add_parser(action)
        cmd.add_argument("cli", choices=CLIS)
        if action == "best":
            cmd.add_argument("category", choices=CATEGORIES)
        if action in {"guide", "best"}:
            cmd.add_argument("--version")
    args = parser.parse_args()
    try:
        if args.command == "capture":
            data = help_inventory(args.cli)
            target = location(args.cli, data["version"])
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
            print(f"Recorded {args.cli} {data['version']}: {target.relative_to(ROOT)}")
        elif args.command == "check":
            version = installed_version(args.cli)
            registered = location(args.cli, version).is_file()
            print(f"{args.cli} {version}: {'registered' if registered else 'unregistered'}")
            return 0 if registered else 1
        else:
            data = read_map(args.cli, args.version)
            if args.command == "guide":
                target = location(args.cli, data["version"]).parent.parent / f"{args.cli}.md"
                target.write_text(guide(data), encoding="utf-8")
                print(target.relative_to(ROOT))
            else:
                flags = {flag for entry in data["commands"].values() for flag in entry["flags"]}
                selected = sorted(flag for flag in flags
                                  if (RISK.search(flag) if args.category == "riscos"
                                      else flag in CATEGORIES[args.category] and not RISK.search(flag)))
                print(json.dumps({"flags": selected, "recommended": False,
                                  "note": "Consult the approved TOML; risk flags are prohibited."}))
        return 0
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"BLOCKED: {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
