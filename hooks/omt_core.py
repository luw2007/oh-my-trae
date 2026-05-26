"""oh-my-trae core utilities shared across all hooks."""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional


def find_repo_root(start: str) -> Optional[Path]:
    current = Path(start).resolve()
    while current != current.parent:
        if (current / ".git").exists() or (current / ".trae").exists():
            return current
        current = current.parent
    return None


def get_trae_dir(root: Path) -> Path:
    return root / ".trae"


def read_json(path: Path) -> Any:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def allow(reason: str = "") -> dict[str, Any]:
    return {
        "hookSpecificOutput": {
            "permissionDecision": "allow",
            "reason": reason,
        }
    }


def allow_with_context(context: str, reason: str = "") -> dict[str, Any]:
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "allow",
            "additionalContext": context,
            "reason": reason,
        }
    }


def block(reason: str) -> dict[str, Any]:
    return {
        "hookSpecificOutput": {
            "permissionDecision": "block",
            "reason": reason,
        }
    }


def output(result: dict[str, Any]) -> None:
    print(json.dumps(result, ensure_ascii=False))


def log(message: str) -> None:
    print(f"[omt] {message}", file=sys.stderr, flush=True)


def get_payload() -> dict[str, Any]:
    try:
        return json.load(sys.stdin)
    except json.JSONDecodeError:
        return {}


def get_cwd(payload: dict[str, Any]) -> str:
    return str(payload.get("cwd") or os.getcwd())
