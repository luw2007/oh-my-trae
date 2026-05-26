#!/usr/bin/env python3
"""Stop hook: phase gate for harness workflow (implement → check → stability-check)."""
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
    output,
    log,
)

WORKFLOW_DIR = ".harness"
CURRENT_TASK_FILE = ".current-task"
TASK_JSON = "task.json"
DEFAULT_LOOP_LIMIT = 3


def _allow(reason: str) -> dict[str, str]:
    return {"decision": "allow", "reason": reason}


def _block(reason: str) -> dict[str, str]:
    return {"decision": "block", "reason": reason}


def get_current_task(root: Path) -> Optional[Path]:
    current_file = root / WORKFLOW_DIR / CURRENT_TASK_FILE
    if not current_file.is_file():
        return None
    slug = current_file.read_text(encoding="utf-8").strip()
    if not slug:
        return None
    task_dir = root / WORKFLOW_DIR / slug
    return task_dir if task_dir.is_dir() else None


def resolve_phase_name(data: dict[str, Any]) -> str:
    current_phase = int(data.get("current_phase", 0) or 0)
    return {1: "implement", 2: "check", 3: "stability-check"}.get(current_phase, "")


def set_phase_active(task_dir: Path, active: bool) -> None:
    data = read_json(task_dir / TASK_JSON)
    if data is None:
        return
    data["current_phase_active"] = active
    write_json(task_dir / TASK_JSON, data)


def check_implement(task_dir: Path) -> tuple[bool, str]:
    report = task_dir / "report" / "implement-report.md"
    if not report.is_file():
        return False, "implement-report.md is missing"
    content = report.read_text(encoding="utf-8", errors="replace").strip()
    if not content or content == "# implement 执行报告":
        return False, "implement-report.md is empty"
    return True, "implement completed"


def check_testcases(task_dir: Path) -> tuple[bool, str]:
    tc_data = read_json(task_dir / "testcases.json")
    if not isinstance(tc_data, list):
        return False, "testcases.json is missing or invalid"
    if not tc_data:
        return True, "no testcases defined"
    failed = []
    for i, item in enumerate(tc_data):
        if not isinstance(item, dict):
            continue
        if str(item.get("status", "failed")).strip().lower() != "passed":
            failed.append(i)
    if failed:
        return False, f"testcases not passed: {', '.join(str(i) for i in failed)}"
    return True, "all testcases passed"


def check_stability(task_dir: Path) -> tuple[bool, str]:
    report = task_dir / "report" / "stability-report.md"
    if not report.is_file():
        return False, "stability-report.md is missing"
    if not report.read_text(encoding="utf-8", errors="replace").strip():
        return False, "stability-report.md is empty"
    gate = read_json(task_dir / "report" / "stability-gate.json")
    if not isinstance(gate, dict):
        return False, "stability-gate.json is missing or invalid"
    blocking = gate.get("blocking")
    if isinstance(blocking, dict):
        total = int(blocking.get("total", 0) or 0)
        if total > 0:
            return False, f"stability blocking items remain: {total}"
    return True, "stability gate passed"


def route_stop_event(payload: dict[str, Any], root: Path) -> dict[str, str]:
    task_dir = get_current_task(root)
    if task_dir is None:
        return _allow("no active harness task")

    data = read_json(task_dir / TASK_JSON)
    if data is None:
        return _allow("task.json is missing")
    if data.get("current_phase_active") is not True:
        return _allow("no active harness subagent")

    phase_name = resolve_phase_name(data)
    iteration = int(payload.get("loop_count", 0) or 0) + 1
    loop_limit = int(payload.get("loop_limit", DEFAULT_LOOP_LIMIT) or DEFAULT_LOOP_LIMIT)

    if phase_name == "implement":
        ok, reason = check_implement(task_dir)
        if not ok:
            if iteration >= loop_limit:
                set_phase_active(task_dir, False)
                return _allow(f"{reason}\n已达到 loop_limit={loop_limit}，返回主会话。")
            return _block(f"{reason}\n请补充 implement 执行报告后再次尝试。")
        set_phase_active(task_dir, False)
        return _allow(reason)

    if phase_name == "check":
        ok, reason = check_testcases(task_dir)
    elif phase_name == "stability-check":
        ok, reason = check_stability(task_dir)
    else:
        set_phase_active(task_dir, False)
        return _allow("unknown phase")

    if ok:
        set_phase_active(task_dir, False)
        return _allow(reason)

    if iteration >= loop_limit:
        set_phase_active(task_dir, False)
        return _allow(f"{reason}\n已达到 loop_limit={loop_limit}，返回主会话报告失败。")

    return _block(f"{reason}\n请继续修复后再次尝试结束。")


def main() -> int:
    payload = get_payload()
    cwd = get_cwd(payload)
    root = find_repo_root(cwd)
    if root is None:
        print('{"decision":"allow","reason":"repo root not found"}')
        return 0
    result = route_stop_event(payload, root)
    import json
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
