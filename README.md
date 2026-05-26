# oh-my-trae

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](https://opensource.org/licenses/MIT)

**Multi-agent orchestration for Trae IDE. Zero learning curve.**

oh-my-trae (OMT) is a full-capability port of [oh-my-claudecode](https://github.com/Yeachan-Heo/oh-my-claudecode) to Trae IDE. It provides 40 skills, 20 agents, and 27 commands — adapted for Trae's project-level `.trae/` extension model.

## Quick Start

```bash
npm i -g oh-my-trae@latest
omt setup .
```

This injects the orchestration layer into your project's `.trae/` directory:
- `hooks/` — Python event handlers (keyword routing, security, context injection)
- `agents/` — Specialized agent definitions (analyst, architect, executor, etc.)
- `skills/` — Workflow automation (autopilot, ralph, ultrawork, etc.)
- `commands/` — Slash command proxies
- `TRAE.md` — Runtime configuration template

## What's Included

| Category | Count | Examples |
|----------|-------|---------|
| Skills | 40 | autopilot, ralph, ultrawork, team, ccg, deep-interview |
| Agents | 20 | analyst, architect, executor, designer, code-reviewer, tracer |
| Commands | 27 | cancel, plan, verify, wiki, setup, doctor |
| Hooks | 6 | keyword_detector, pre_tool_enforcer, session_start, agent_gate |

## Architecture

```
.trae/              — Injected runtime (read-only, managed by omt)
.omt/               — Persistent project state (plans, memory, wiki)
docs/               — Source documentation (NOT an install artifact)
```

Agent loading paths (priority: project > user):
- User-level: `~/.trae-cn/agents/xxx.md`
- Project-level: `$PROJECT_FOLDER/.trae/agents/xxx.md`

Hooks are project-level only: `$PROJECT_FOLDER/.trae/hooks.json`

## CLI Commands

```bash
omt setup <dir>     # Install orchestration into a project
omt update <dir>    # Update hooks and agents (preserves custom config)
omt doctor <dir>    # Verify installation health
```

## Key Differences from OMC

| | OMC (Claude Code) | OMT (Trae) |
|---|---|---|
| Config location | `~/.claude/` | `.trae/` (project-level) |
| Runtime prefix | `oh-my-claudecode:` | `oh-my-trae:` |
| State directory | `.omc/state/` | `.omt/state/` |
| Plugin model | Marketplace + npm | npm only |
| Hook scope | User + project | Project only (global planned) |

## Development

```bash
git clone https://github.com/anthropics/oh-my-trae.git
cd oh-my-trae
npm install
npm run build
```

### Scripts

- `npm run build` — Compile TypeScript
- `npm run dev` — Watch mode
- `npm run lint:brand` — Detect stale OMC brand references

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## License

[MIT](LICENSE)

## Credits

Based on [oh-my-claudecode](https://github.com/Yeachan-Heo/oh-my-claudecode) by Yeachan Heo.
