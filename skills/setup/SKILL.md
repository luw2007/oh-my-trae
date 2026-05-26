---
name: setup
description: Use first for install/update routing — sends setup, doctor, or MCP requests to the correct OMT setup flow
level: 2
---

# Setup

Use `/oh-my-trae:setup` as the unified setup/configuration entrypoint.

## Usage

```bash
/oh-my-trae:setup                # full setup wizard
/oh-my-trae:setup doctor         # installation diagnostics
/oh-my-trae:setup mcp            # MCP server configuration
/oh-my-trae:setup wizard --local # explicit wizard path
```

## Routing

Process the request by the **first argument only** so install/setup questions land on the right flow immediately:

- No argument, `wizard`, `local`, `global`, or `--force` -> route to `/oh-my-trae:omt-setup` with the same remaining args
- `doctor` -> route to `/oh-my-trae:omt-doctor` with everything after the `doctor` token
- `mcp` -> route to `/oh-my-trae:mcp-setup` with everything after the `mcp` token

Examples:

```bash
/oh-my-trae:setup --local          # => /oh-my-trae:omt-setup --local
/oh-my-trae:setup doctor --json    # => /oh-my-trae:omt-doctor --json
/oh-my-trae:setup mcp github       # => /oh-my-trae:mcp-setup github
```

## Notes

- `/oh-my-trae:omt-setup`, `/oh-my-trae:omt-doctor`, and `/oh-my-trae:mcp-setup` remain valid compatibility entrypoints.
- Prefer `/oh-my-trae:setup` in new documentation and user guidance.

Task: {{ARGUMENTS}}
