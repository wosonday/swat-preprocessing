---
id: rf-ui-complexity
branch: feat/rf-ui-complexity
owner: codex-dev (openai/gpt-6.1-sol)
tier: vừa
phase: implementation
work_type: feature
ponytail: full
skills: developing-with-streamlit, verification-before-completion
skill_refs: AGENTS.md, docs/ESLINT-CI-GUARDRAILS.md, docs/SKILL-ROUTING.md
docs_impact: no
---

# rf-ui-complexity: Reduce UI/service cyclomatic complexity and guard Windows drive roots

## Goal
Decompose high-complexity functions in `app/ui/` and `app/services/` so every edited module stays `< 10,500` bytes with McCabe complexity `<= 10` and functions `<= 65` lines, keep `app/services/` free of `streamlit` imports, and guard Windows drive-root checks in `app/pages/1_Project.py` against `OSError`. Working directly on the current workspace without `git commit`.

## Files in scope (`files_allowed`)
- `app/ui/explore.py`
- `app/ui/map_view.py`
- `app/ui/fields.py`
- `app/services/form_state.py`
- `app/services/raster_view.py`
- `app/pages/1_Project.py`
- `.agents/log/rf-ui-complexity.md`

Anything else is out of scope: propose it in `.agents/log/rf-ui-complexity.md` instead.

## Context refs
- `AGENTS.md`
- `.agents/memory/published/decisions.md`
- `.agents/memory/published/invariants.md`
- `docs/ESLINT-CI-GUARDRAILS.md`

## Constraints
- Follow `AGENTS.md` and `docs/ESLINT-CI-GUARDRAILS.md`: Ponytail `full`, minimal `try/except` only at core boundaries, clear English verb-first `snake_case` helpers, no dead code or new `# noqa`/`# type: ignore`.
- Windows file-size guard: every edited `.py` file MUST stay `< 10,500` bytes and pass `ast.parse` with 0 NUL bytes.
- `app/services/` MUST NOT import `streamlit`.
- Preserve all Streamlit widget keys (`key=...`), labels, callbacks, tooltips, and UI test behavior verbatim.
- Do NOT run `git commit`, `git push`, or `git merge`.
- Do NOT modify `.agents/memory/published/`, `.ua/`, `BRANCHES.md`, or `.opencode/`.

## Required edits
1. `app/ui/explore.py`: decompose `_weather` (C=24) and `_streamflow` (C=14) into clean verb-first private render helpers (`_render_weather_controls`, `_render_weather_charts`, `_render_streamflow_metrics`, etc.) so every function has McCabe complexity `<= 10` and `<= 65` lines. Preserve all Streamlit widget keys, labels, and tabs verbatim.
2. `app/ui/map_view.py`: decompose `render_map` (C=23) and `_extents` (C=14) into small verb-first helpers (`_collect_map_overlays`, `_build_map_layers`, `_format_extent_rows`, etc.) so every function has complexity `<= 10` and `<= 65` lines. Preserve all widget keys, caching, and behavior verbatim.
3. `app/ui/fields.py`: decompose `render_field` (C=19) by `spec.kind` into small private render helpers so every function has complexity `<= 10` and `<= 65` lines. Preserve all widget keys, `on_change` callbacks, help tooltips, and labels verbatim.
4. `app/services/form_state.py`: decompose `to_widget` (C=22) and `from_widget` (C=13) into small verb-first helpers / kind dispatch so every function has complexity `<= 10`. MUST NOT import `streamlit`.
5. `app/services/raster_view.py`: decompose `render_layer` (C=18) into small verb-first helpers (`_read_layer_preview`, `_colorize_layer_preview`, etc.) so every function has complexity `<= 10` and `<= 65` lines. MUST NOT import `streamlit`.
6. `app/pages/1_Project.py`: add an OS-boundary helper `_is_accessible_dir(path: Path | None) -> bool` catching `OSError` and returning `False`, and use it inside `_roots()` so inaccessible Windows drives (e.g. `PermissionError: Access is denied: 'G:\\'`) do not crash the Projects screen.

## Verify / Acceptance criteria
- [ ] `uv run python -m pytest -q tests/ui/`: all pass
- [ ] Every edited `.py` file is `< 10,500` bytes, passes `ast.parse`, 0 NUL bytes, complexity `<= 10`, and 0 `streamlit` imports in `app/services/`
- [ ] Concise `<= 300`-word log written to `.agents/log/rf-ui-complexity.md`
