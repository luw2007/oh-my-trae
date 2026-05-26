# Contributing to oh-my-trae

Thank you for your interest in contributing to oh-my-trae (OMT).

## Prerequisites

- Node.js 18+
- npm 9+
- Familiarity with Trae IDE's `.trae/` extension model

## Setup

```bash
git clone https://github.com/<your-username>/oh-my-trae.git
cd oh-my-trae
npm install
npm run build
```

## Development Workflow

1. Create a feature branch from `main`
2. Make changes
3. Run `npm run build` to verify TypeScript compiles
4. Run `npm run lint:brand` to verify no OMC brand leakage
5. Commit using conventional commits (`feat:`, `fix:`, `docs:`, `refactor:`, `chore:`)
6. Submit a PR

## Project Structure

```
src/            — TypeScript CLI source (inject, update, doctor, hooks-json)
hooks/          — Python hook scripts (installed to .trae/hooks/)
agents/         — Agent definition .md files (installed to .trae/agents/)
skills/         — Skill definitions (installed to .trae/skills/)
commands/       — Command proxy files (installed to .trae/commands/)
templates/      — Template assets (TRAE.md)
docs/           — Source documentation (NOT published as install artifact)
dist/           — Compiled output (git-ignored)
```

## Key Conventions

- **Brand consistency**: Always use `omt`/`OMT`/`oh-my-trae`. Run `npm run lint:brand` before committing.
- **docs/ is source-only**: Never add `docs` to the `ASSETS` array in `src/inject.ts` or `files` in `package.json`.
- **Conventional commits**: Required for all PRs.
- **Minimal diffs**: Only change what's necessary for the task.

## Adding a New Skill

1. Create `skills/<skill-name>/SKILL.md`
2. Add YAML frontmatter with `name`, `description`, `triggers`
3. Document the workflow in the SKILL.md body
4. Register keyword triggers in `hooks/keyword_detector.py` if applicable

## Adding a New Agent

1. Create `agents/<agent-name>.md`
2. Follow the XML template structure: Role → Success_Criteria → Constraints → Output_Format → Failure_Modes_To_Avoid
3. Specify model tier (`opus`/`sonnet`/`haiku`) and permission level (read-only vs full)

## Reporting Issues

Open an issue with:
- Steps to reproduce
- Expected vs actual behavior
- Trae IDE version
- OMT version (`omt --version`)
