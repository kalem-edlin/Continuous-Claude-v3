#!/usr/bin/env python3
"""AST-Grep Find via CLI - AST-based code search and refactoring.

Use Cases:
- Find code patterns that understand syntax (not just text)
- Refactor code across files with structural awareness
- Search for function calls, class definitions, imports, etc.

Usage:
  # Search for a pattern
  ccuv python scripts/ast_grep_find.py \
    --pattern "console.log($$$)" --language javascript

  # Search in specific directory
  ccuv python scripts/ast_grep_find.py \
    --pattern "async def $FUNC($$$)" --language python --path "./src"

  # Refactor/replace pattern
  ccuv python scripts/ast_grep_find.py \
    --pattern "console.log($MSG)" --replace "logger.info($MSG)" \
    --language javascript

  # Dry run refactoring (preview changes)
  ccuv python scripts/ast_grep_find.py \
    --pattern "print($X)" --replace "logger.info($X)" \
    --language python --dry-run

Pattern syntax:
  $NAME  - Match single node (variable, expression)
  $$$    - Match multiple nodes (arguments, statements)
  $_     - Match any single node (wildcard)

Supported languages: javascript, typescript, python, go, rust, java, c, cpp, etc.

Requires: ast-grep CLI (brew install ast-grep)
"""

import argparse
import json
import os
import subprocess
import sys


def resolve_caller_path(path: str) -> str:
    """Resolve path relative to caller's CWD when invoked via ccuv."""
    if os.path.isabs(path):
        return path
    caller_cwd = os.environ.get("CCUV_CALLER_CWD")
    if caller_cwd:
        return os.path.join(caller_cwd, path)
    return path


def parse_args():
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(description="AST code search via ast-grep CLI")
    parser.add_argument("--pattern", required=True, help="AST pattern to search")
    parser.add_argument(
        "--language", default="python", help="Language (javascript, typescript, python, go, etc.)"
    )
    parser.add_argument("--path", default=".", help="Directory to search")
    parser.add_argument("--glob", help="File glob pattern (e.g., '**/*.py')")
    parser.add_argument("--replace", help="Replacement pattern for refactoring")
    parser.add_argument("--dry-run", action="store_true", help="Preview changes without applying")
    parser.add_argument("--context", type=int, default=2, help="Lines of context (default: 2)")
    parser.add_argument("--limit", type=int, default=50, help="Max results (default: 50)")
    parser.add_argument("--json", action="store_true", help="Output as JSON")

    args_to_parse = [arg for arg in sys.argv[1:] if not arg.endswith(".py")]
    return parser.parse_args(args_to_parse)


def main():
    args = parse_args()
    search_path = resolve_caller_path(args.path)

    # Build ast-grep command
    cmd = ["ast-grep", "run", "--pattern", args.pattern, "--lang", args.language]

    if args.replace:
        if args.dry_run:
            # Preview mode - don't actually write
            cmd.extend(["--rewrite", args.replace])
            print(f"Refactoring (dry-run): {args.pattern} -> {args.replace}")
        else:
            cmd.extend(["--rewrite", args.replace, "--update-all"])
            print(f"Refactoring: {args.pattern} -> {args.replace}")
    else:
        print(f"Searching: {args.pattern} (language: {args.language})")

    if args.json:
        cmd.append("--json")

    cmd.append(search_path)

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        output = result.stdout.strip()

        print("\n✓ Complete\n")

        if not output:
            print("No matches found")
            return

        if args.json:
            try:
                data = json.loads(output)
                for i, match in enumerate(data[:args.limit], 1):
                    file_path = match.get("file", match.get("path", "unknown"))
                    line_num = match.get("range", {}).get("start", {}).get("line", "?")
                    text = match.get("text", match.get("matched", ""))
                    print(f"{i}. {file_path}:{line_num}")
                    if text:
                        print(f"   {text[:200]}")
            except json.JSONDecodeError:
                print(output)
        else:
            lines = output.split("\n")
            for i, line in enumerate(lines[:args.limit * 5], 1):  # More lines for context
                print(line)

        if result.stderr:
            print(f"\nWarnings: {result.stderr[:500]}", file=sys.stderr)

    except subprocess.TimeoutExpired:
        print("Error: Search timed out after 60 seconds", file=sys.stderr)
        sys.exit(1)
    except FileNotFoundError:
        print("Error: ast-grep not found. Install with: brew install ast-grep", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
