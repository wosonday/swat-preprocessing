# swatprep Technical Gotchas (Published)

> **Owner:** Claude CEO only. Non-CEO branches must never edit this file; propose updates via `.agents/memory/inbox/<ID>-<agent>.md`.

- **Windows linter truncation (`AGENTS.md`):** A Windows-side linter may truncate `.py` files over ~10,950 bytes after edits; verify with `python -c "import ast; ast.parse(open(f).read())"` and keep modules modular (`_helpers.py`).
- **Verification commands:** Always run `uv run python -m pytest -q`, `uv run python -m compileall swatprep app tests scripts`, and `python -B scripts/lint_harness.py`; run `swatprep validate examples/config_minimal.yaml` for CLI/config changes.
- **Windows agent runtime (`docs/WINDOWS-AGENT-RUNTIME.md`):** Use `$null | opencode run --standalone ...` in PowerShell to avoid stdin hangs; `agy -p --mode plan --sandbox` rejects shell commands and requires precomputed `REVIEW-INPUT.md` snapshots.
