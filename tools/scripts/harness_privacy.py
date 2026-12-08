"""Conservative privacy gate for NEW harness artifacts; never rewrite history."""
from __future__ import annotations

import os
from pathlib import Path
import re
from urllib.parse import unquote

ANSI = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]")
# Match JSON-escaped, slash-normalized and percent-encoded paths as well.
PERSONAL = re.compile(
    r"(?i)(?:[a-z]:[\\/]+(?:users|documents and settings)[\\/]+[^\\/\s\"'<>]+"
    r"|/(?:home|users)/[^/\s\"'<>]+|\\+[^\\\s]+\\+(?:users|home)\\+[^\\\s]+)"
)
SECRETS = re.compile(
    r"(?i)(?<![\w-])(?:sk-[\w-]{16,}|gh[pousr]_[\w]{20,}|github_pat_[\w]{20,}"
    r"|AIza[\w-]{20,}|AKIA[A-Z0-9]{16}|bearer\s+[\w.+/=-]{12,}"
    r"|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"
    r"|eyJ[\w-]{10,}\.[\w-]{10,}\.[\w-]{10,}"
    r"|(?:https?|postgres(?:ql)?|redis)://[^/\s:@]+:[^/\s@]+@)"
)
ASSIGNMENT = re.compile(
    r"""(?im)(["']?(?:password|passwd|secret|api[_-]?key|access[_-]?token|refresh[_-]?token|internal_api_token)["']?\s*[:=]\s*)(["']?)([^\s"',;}]+)"""
)
PLACEHOLDER = re.compile(r"^(?:<[^<>]+>|\[[^\[\]]+\]|\$\{[^}]+\}|redacted|example|placeholder)$", re.I)


def decoded(text: str) -> str:
    text = ANSI.sub("", text)
    for _ in range(3):
        text = unquote(text).replace("\\\\", "\\")
    return text


def known_homes() -> set[str]:
    return {decoded(home) for home in (str(Path.home()), os.environ.get("USERPROFILE", ""))
            if len(home) > 3}


def findings(text: str) -> list[str]:
    """Return categories only: diagnostics must not echo secret values."""
    text = decoded(text)
    result = []
    if PERSONAL.search(text) or any(home.casefold() in text.casefold() for home in known_homes()):
        result.append("personal-path")
    if SECRETS.search(text) or any(
        not PLACEHOLDER.fullmatch(match[3]) for match in ASSIGNMENT.finditer(text)
    ):
        result.append("secret")
    return result


def require_clean(text: str) -> None:
    categories = findings(text)
    if categories:
        raise ValueError("PRIVACY: " + ", ".join(categories))


def sanitize(text: str) -> str:
    # Decoding first also catches secrets/paths escaped in serialized logs.
    text = decoded(text)
    for home in known_homes():
        text = re.sub(re.escape(home), "<HOME>", text, flags=re.I)
        text = re.sub(re.escape(home.replace("\\", "/")), "<HOME>", text, flags=re.I)
    text = PERSONAL.sub("<HOME>", text)
    text = SECRETS.sub("[REDACTED]", text)
    text = ASSIGNMENT.sub(
        lambda m: m[0] if PLACEHOLDER.fullmatch(m[3]) else m[1] + "[REDACTED]", text
    )
    require_clean(text)
    return text
