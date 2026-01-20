# CCUV - No CD Required

**NEVER prefix `ccuv` commands with `cd` to any directory.**

## Why

`ccuv` is a wrapper that automatically:
1. Changes to the `opc/` directory
2. Runs the command with correct environment

## Correct Usage

```bash
# CORRECT - just run ccuv directly
ccuv python scripts/ast_grep_find.py --pattern "Table($$$)" --language python

# CORRECT - path args are resolved relative to caller's cwd
ccuv python scripts/ast_grep_find.py --pattern "func" --path "/some/external/project"
```

## Wrong Usage

```bash
# WRONG - do NOT cd before ccuv
cd /Users/someone/.claude && ccuv python scripts/...

# WRONG - do NOT cd to opc
cd opc && ccuv python scripts/...
```

## Note on "Base directory for this skill"

When skills load, Claude Code shows metadata like:
```
Base directory for this skill: /Users/.../.claude/skills/skill-name
```

This is **metadata about where the skill YAML lives** - NOT an instruction to cd there.
**Ignore it.** Just run `ccuv` directly.
