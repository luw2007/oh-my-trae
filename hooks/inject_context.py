#!/usr/bin/env python3
"""PreToolUse[Agent] hook: inject subagent context from .trae/context/<agent>.md
and manage phase state for harness workflows."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
from omt_core import (
    find_repo_root,
    get_payload,
    get_cwd,
    read_json,
    write_json,
    utc_now,
    output,
    allow,
    allow_with_context,
    log,
)

WORKFLOW_DIR = ".harness"
CURRENT_TASK_FILE = ".current-task"
TASK_JSON = "task.json"
CONTEXT_DIR = "context"
SUPPORTED_AGENTS = {"implement", "check", "stability-check"}


def extract_subagent_type(tool_input: dict[str, Any]) -> Optional[str]:
    for key in ("subagent_type", "type", "name"):
        val = tool_input.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip().lower()
    prompt = str(tool_input.get("prompt") or "")
    if not prompt:
        return None
    lower = prompt.lower()
    for agent in SUPPORTED_AGENTS:
        if agent in lower:
            return agent
    return None


def get_current_task(root: Path) -> Optional[Path]:
    current_file = root / WORKFLOW_DIR / CURRENT_TASK_FILE
    if not current_file.is_file():
        return None
    slug = current_file.read_text(encoding="utf-8").strip()
    if not slug:
        return None
    task_dir = root / WORKFLOW_DIR / slug
    return task_dir if task_dir.is_dir() else None


def update_current_phase(task_json_path: Path, subagent_type: str) -> int:
    data = read_json(task_json_path)
    if not isinstance(data, dict):
        return 0
    phase = {"implement": 1, "check": 2, "stability-check": 3}.get(subagent_type, 0)
    data["current_phase"] = phase
    data["current_phase_active"] = True
    data["current_phase_started_at"] = utc_now().isoformat()
    write_json(task_json_path, data)
    return phase


def build_context(root: Path, task_dir: Path, subagent_type: str) -> str:
    context_path = task_dir / CONTEXT_DIR / f"{subagent_type}.md"
    if context_path.is_file():
        return context_path.read_text(encoding="utf-8", errors="replace")
    return ""


def main() -> None:
    payload = get_payload()
    tool_input = payload.get("tool_input") or payload.get("input") or {}
    if not isinstance(tool_input, dict):
        output(allow())
        return

    subagent_type = extract_subagent_type(tool_input)
    if subagent_type not in SUPPORTED_AGENTS:
        output(allow())
        return

    root = find_repo_root(get_cwd(payload))
    if root is None:
        output(allow())
        return

    task_dir = get_current_task(root)
    if task_dir is None:
        output(allow())
        return

    update_current_phase(task_dir / TASK_JSON, subagent_type)
    context = build_context(root, task_dir, subagent_type)

    if context:
        output(allow_with_context(context, f"injected {subagent_type} context"))
    else:
        output(allow(f"no context file for {subagent_type}"))


if __name__ == "__main__":
    main()
