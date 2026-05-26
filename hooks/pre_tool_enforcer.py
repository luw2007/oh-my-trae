#!/usr/bin/env python3
"""PreToolUse hook: safety enforcement and model routing checks."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from omt_core import get_payload, output, allow, block


def main() -> None:
    payload = get_payload()
    tool_name = str(payload.get("tool_name") or payload.get("name") or "")
    tool_input = payload.get("tool_input") or payload.get("input") or {}

    if not isinstance(tool_input, dict):
        output(allow())
        return

    if tool_name == "Agent":
        model = tool_input.get("model", "")
        if isinstance(model, str) and "[1m]" in model.lower():
            output(block("Sub-agents cannot use [1M] context window suffix. Use tier alias: sonnet, opus, or haiku."))
            return

    output(allow())


if __name__ == "__main__":
    main()
