---
description: ""
---

# OMT omt-doctor

This compatibility command keeps `/oh-my-trae:omt-doctor` available without loading the full `omt-doctor` skill description in every Trae session.

## Dispatch

1. Read the full bundled skill instructions from `.trae/skills/omt-doctor/SKILL.md`.
2. Follow that SKILL.md exactly, treating the user's arguments as:

```text
$ARGUMENTS
```

If the file is not directly readable from the current working directory, locate it under the project's `.trae/skills/` directory.
