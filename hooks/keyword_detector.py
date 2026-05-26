#!/usr/bin/env python3
"""UserPromptSubmit hook: detect skill trigger keywords in user input."""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from omt_core import find_repo_root, get_trae_dir, get_payload, output, allow_with_context, allow

TRIGGERS: dict[str, str] = {
    "autopilot": "autopilot",
    "auto pilot": "autopilot",
    "full auto": "autopilot",
    "ultrawork": "ultrawork",
    "ulw": "ultrawork",
    "ralph": "ralph",
    "ralplan": "ralplan",
    "ultraqa": "ultraqa",
    "deep interview": "deep-interview",
    "deepsearch": "deepsearch",
    "ultrathink": "ultrathink",
    "deslop": "ai-slop-cleaner",
    "anti-slop": "ai-slop-cleaner",
    "deep-analyze": "sciomc",
    "tdd": "ultraqa",
    "ccg": "ccg",
    "cancelomt": "cancel",
    "stopomt": "cancel",
}


def detect_keyword(text: str) -> str | None:
    lower = text.lower().strip()
    for trigger, skill in TRIGGERS.items():
        if re.search(rf"\b{re.escape(trigger)}\b", lower):
            return skill
    return None


def main() -> None:
    payload = get_payload()
    user_input = str(payload.get("user_input") or payload.get("input") or "")
    if not user_input:
        output(allow())
        return

    skill = detect_keyword(user_input)
    if skill is None:
        output(allow())
        return

    cwd = str(payload.get("cwd") or Path.cwd())
    root = find_repo_root(cwd)
    if root is None:
        output(allow_with_context(f"[KEYWORD DETECTED: {skill}] — no .trae/skills found", f"keyword: {skill}"))
        return

    trae_dir = get_trae_dir(root)
    skill_path = trae_dir / "skills" / skill / "SKILL.md"
    if skill_path.is_file():
        content = skill_path.read_text(encoding="utf-8", errors="replace").strip()
        output(allow_with_context(f"[SKILL ACTIVATED: {skill}]\n\n{content}", f"skill: {skill}"))
    else:
        output(allow_with_context(f"[KEYWORD DETECTED: {skill}] — skill file not found at {skill_path.relative_to(root)}", f"keyword: {skill}"))


if __name__ == "__main__":
    main()
