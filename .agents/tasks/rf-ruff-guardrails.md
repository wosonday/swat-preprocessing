---
id: rf-ruff-guardrails
branch: feat/rf-ruff-guardrails
owner: codex-high (openai/gpt-6.1-sol#high)
tier: mạnh
phase: implementation
work_type: feature
ponytail: full
skills: verification-before-completion
skill_refs: AGENTS.md, docs/ESLINT-CI-GUARDRAILS.md
docs_impact: no
---

# rf-ruff-guardrails: Enforce Ruff CI guardrails in pyproject.toml and clean all lint findings

## Goal
Add `ruff>=0.8` to `pyproject.toml` `[project.optional-dependencies] dev`, configure `[tool.ruff.lint]` and `per-file-ignores` aligned with `docs/ESLINT-CI-GUARDRAILS.md` §6.1, and resolve genuine Ruff findings across `swatprep/`, `app/`, and `tests/` so `uv run ruff check swatprep app tests` exits `0` with zero errors/warnings. Working directly on the current workspace without `git commit`.

## Files in scope (`files_allowed`)
- `pyproject.toml`
- `swatprep/**/*.py` (targeted Ruff cleanups only; preserve `< 10,500B` and `__all__`)
- `app/**/*.py` (targeted Ruff cleanups only; preserve `< 10,500B` and no `streamlit` in `app/services/`)
- `tests/**/*.py` (targeted Ruff cleanups only; preserve `0` `try` blocks in `tests/`)
- `.agents/log/rf-ruff-guardrails.md`

Anything else is out of scope: propose it in `.agents/log/rf-ruff-guardrails.md` instead.

## Context refs
- `AGENTS.md`
- `.agents/memory/published/decisions.md`
- `.agents/memory/published/invariants.md`
- `docs/ESLINT-CI-GUARDRAILS.md`

## Constraints
- Follow `AGENTS.md` and `docs/ESLINT-CI-GUARDRAILS.md` §6.1:
  - Never run `ruff check --fix` blindly across the repo.
  - Never scatter unapproved `# noqa` or `# type: ignore` in feature code.
  - Preserve every `swatprep/**/*.py` and `app/**/*.py` `< 10,500` bytes, `ast.parse` clean, 0 NUL bytes, 0 `try` blocks in `tests/`, and 0 `streamlit` imports in `app/services/`.
  - Preserve all public APIs, CLI commands, `__all__` exports, and test assertions.
- Do NOT run `git commit`, `git push`, or `git merge`.
- Do NOT modify `.agents/memory/published/`, `.ua/`, `BRANCHES.md`, or `.opencode/`.

## Required edits
1. In `pyproject.toml`:
   - Add `"ruff>=0.8"` to `[project.optional-dependencies] dev`.
   - Add `[tool.ruff]`, `[tool.ruff.lint]`, `[tool.ruff.lint.mccabe]`, and `[tool.ruff.lint.per-file-ignores]` aligned with `docs/ESLINT-CI-GUARDRAILS.md` §6.1:
     - `target-version = "py310"`, `line-length = 120`
     - `select = ["F", "E", "W", "I", "N", "UP", "B", "SIM", "RET", "PIE", "C4", "BLE", "PT", "PLC2401", "PLC2403", "C901"]`
     - `[tool.ruff.lint.mccabe] max-complexity = 10`
     - `[tool.ruff.lint.per-file-ignores]`: document ONLY the legitimate core `try/except` boundary files for `BLE001` (external I/O/parsing, per-domain/per-station fault isolation, OS/subprocess cleanup, Streamlit UI error boundaries) and any explicitly justified test/CLI exceptions (no blanket repo-wide ignores).
2. Sync dev dependencies if needed (`uv sync --extra geo --extra app --extra dev`) and run `uv run ruff check swatprep app tests`.
3. Fix genuine hygiene findings cleanly (including the 2 Wave 2 Review B Minors: remove unused `_WET_THRESHOLD` in `swatprep/core/weather.py` and reuse `_station_meta` in `swatprep/writers/_weather_plus_fmt.py`), without blind `--fix` or breaking public APIs.

## Verify / Acceptance criteria
- [ ] `uv run ruff check swatprep app tests`: exit 0 (0 errors, 0 warnings)
- [ ] `uv run python -m pytest -q`: all pass (625+)
- [ ] `uv run python -m compileall -q swatprep app tests scripts`: exit 0
- [ ] Every `swatprep/**/*.py` and `app/**/*.py` file is `< 10,500` bytes, 0 NUL bytes, 0 `try` blocks in `tests/`
- [ ] Concise `<= 300`-word log written to `.agents/log/rf-ruff-guardrails.md`
