#!/usr/bin/env python3
"""SessionStart hook: inject OMT system context from .trae/TRAE.md."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from omt_core import find_repo_root, get_trae_dir, get_payload, output, allow_with_context, allow


def main() -> None:
    payload = get_payload()
    cwd = str(payload.get("cwd") or Path.cwd())
    root = find_repo_root(cwd)
    if root is None:
        output(allow("no repo root"))
        return

    trae_dir = get_trae_dir(root)
    trae_md = trae_dir / "TRAE.md"
    if not trae_md.is_file():
        output(allow("no TRAE.md"))
        return

    context = trae_md.read_text(encoding="utf-8", errors="replace").strip()
    if not context:
        output(allow("TRAE.md is empty"))
        return

    output(allow_with_context(context, "injected TRAE.md"))


if __name__ == "__main__":
    main()
