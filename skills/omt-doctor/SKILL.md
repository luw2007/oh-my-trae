---
name: omt-doctor
description: Diagnose and fix oh-my-trae installation issues
level: 3
---

# Doctor Skill

## Task: Run Installation Diagnostics

You are the OMT Doctor - diagnose and fix oh-my-trae installation issues in a Trae IDE environment.

All checks target the project-level `.trae/` directory structure and associated OMT runtime paths.

### Step 1: Check TRAE.md

```bash
# Check if TRAE.md exists at project root
ls -la .trae/TRAE.md 2>/dev/null

# Check for OMT markers
grep -q "oh-my-trae" .trae/TRAE.md 2>/dev/null && echo "Has OMT config" || echo "Missing OMT config in TRAE.md"

# Check for OMT version marker
grep -oE '<!--\s*OMT:VERSION:[^\s]+\s*-->' .trae/TRAE.md 2>/dev/null || echo "No OMT:VERSION marker"
```

**Diagnosis**:
- If `.trae/TRAE.md` missing: CRITICAL - TRAE.md not configured (run `omt setup`)
- If `oh-my-trae` text found: OK
- If no OMT content: WARN - outdated TRAE.md

### Step 2: Check hooks.json

```bash
# Check if hooks.json exists
ls -la .trae/hooks.json 2>/dev/null
```

**Diagnosis**:
- If `.trae/hooks.json` missing: CRITICAL - hooks configuration not installed

### Step 3: Check Hook Scripts

```bash
# List hook scripts
ls -la .trae/hooks/*.py 2>/dev/null
```

**Required hooks**:
- `omt_core.py` — core orchestration hook (CRITICAL if missing)
- `keyword_detector.py` — skill keyword routing
- `session_start.py` — session context injection
- `inject_context.py` — context injection
- `agent_gate.py` — agent dispatch gate
- `pre_tool_enforcer.py` — tool enforcement

**Diagnosis**:
- If `omt_core.py` missing: CRITICAL - core hook not installed (run `omt setup`)
- If other hooks missing: WARN - partial installation

### Step 4: Check Agents

```bash
# Count agent definitions
ls .trae/agents/*.md 2>/dev/null | wc -l
```

**Expected agents** (18 core agents):
`analyst.md`, `architect.md`, `code-reviewer.md`, `code-simplifier.md`, `critic.md`, `debugger.md`, `designer.md`, `document-specialist.md`, `executor.md`, `explore.md`, `git-master.md`, `planner.md`, `qa-tester.md`, `scientist.md`, `security-reviewer.md`, `test-engineer.md`, `tracer.md`, `verifier.md`, `writer.md`

**Diagnosis**:
- If `.trae/agents/` missing: CRITICAL - no agents installed
- If < 10 agents: WARN - incomplete agent set
- If >= 18 agents: OK

### Step 5: Check Skills

```bash
# Count skill directories
ls -d .trae/skills/*/SKILL.md 2>/dev/null | wc -l
```

**Diagnosis**:
- If `.trae/skills/` missing: CRITICAL - no skills installed
- If < 20 skills: WARN - incomplete skill set
- If >= 30 skills: OK

### Step 6: Check Python Dependency

Hooks are Python-based. Python3 must be available.

```bash
if command -v python3 >/dev/null 2>&1; then
  echo "Python3: $(python3 --version 2>/dev/null | head -1)"
else
  echo "Python3: MISSING"
  echo "Install Python 3.8+ before using OMT hooks."
  echo "macOS: brew install python3"
fi
```

**Diagnosis**:
- If Python3 found: OK
- If Python3 missing: CRITICAL - hooks will not execute

### Step 7: Check Ruby Dependency (Ralph)

Ralph workflows require Ruby.

```bash
if command -v ruby >/dev/null 2>&1; then
  echo "Ruby for Ralph: $(ruby --version 2>/dev/null | head -1)"
else
  echo "Ruby for Ralph: MISSING"
  echo "macOS: brew install ruby"
fi
```

**Diagnosis**:
- If Ruby found: OK - Ralph dependency present
- If Ruby missing: WARN - Ralph workflows may fail

### Step 8: Check OMT State Directory

```bash
# Check if .omt/ state directory exists
ls -la .omt/ 2>/dev/null
ls -la .omt/state/ 2>/dev/null
```

**Diagnosis**:
- If `.omt/` missing: INFO - will be created on first use
- If `.omt/state/` has stale state files: WARN - consider cleanup

### Step 9: Check for Legacy Claude Code Remnants

Check if there are leftover Claude Code artifacts that indicate an incomplete migration.

```bash
# Check for Claude-specific config in project
ls -la .claude/ 2>/dev/null
ls -la CLAUDE.md 2>/dev/null
```

**Diagnosis**:
- If `.claude/` or `CLAUDE.md` exist alongside `.trae/`: INFO - dual config detected (may be intentional for cross-platform support)

---

## Report Format

After running all checks, output a report:

```
## OMT Doctor Report

### Summary
[HEALTHY / ISSUES FOUND]

### Checks

| Check | Status | Details |
|-------|--------|---------|
| TRAE.md | OK/WARN/CRITICAL | ... |
| hooks.json | OK/CRITICAL | ... |
| Hook Scripts (.trae/hooks/) | OK/WARN/CRITICAL | ... |
| Agents (.trae/agents/) | OK/WARN/CRITICAL | ... |
| Skills (.trae/skills/) | OK/WARN/CRITICAL | ... |
| Python3 | OK/CRITICAL | ... |
| Ruby (Ralph) | OK/WARN | ... |
| OMT State (.omt/) | OK/INFO | ... |
| Legacy Claude Remnants | OK/INFO | ... |

### Issues Found
1. [Issue description]
2. [Issue description]

### Recommended Fixes
[List fixes based on issues]
```

---

## Auto-Fix (if user confirms)

If issues found, ask user: "Would you like me to fix these issues automatically?"

If yes, apply fixes:

### Fix: Missing TRAE.md

Run `omt setup` to generate `.trae/TRAE.md` from the current template.

### Fix: Missing hooks.json

Run `omt setup` to generate `.trae/hooks.json` with proper hook registrations.

### Fix: Missing Hook Scripts

Run `omt setup` to copy hook scripts to `.trae/hooks/`.

### Fix: Missing Agents

Run `omt setup` to copy agent definitions to `.trae/agents/`.

### Fix: Missing Python3

```bash
# macOS
brew install python3

# Ubuntu/Debian
sudo apt update && sudo apt install python3
```

### Fix: Missing Ruby

```bash
# macOS
brew install ruby

# Ubuntu/Debian
sudo apt update && sudo apt install ruby-full
```

---

## Post-Fix

After applying fixes, inform user:
> Fixes applied. **Restart Trae IDE** for changes to take effect.
