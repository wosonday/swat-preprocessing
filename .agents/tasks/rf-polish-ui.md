---
id: rf-polish-ui
branch: feat/rf-polish-ui
owner: codex-dev (openai/gpt-6.1-sol)
tier: nhanh
phase: implementation
work_type: feature
ponytail: full
skills: developing-with-streamlit, verification-before-completion
skill_refs: AGENTS.md, docs/ESLINT-CI-GUARDRAILS.md, docs/SKILL-ROUTING.md
docs_impact: no
---

# rf-polish-ui: Extract map_view panels, parameterize _render_path, and add drive-root regression test

## Goal
Resolve the two non-blocking Wave 3 review Minors (`app/ui/map_view.py` 10,498B headroom and `app/ui/fields.py` explicit `section_path` parameter) and add a permanent `PermissionError` drive-root regression test in `tests/ui/test_pages.py`. Working directly on the current workspace without `git commit`.

## Files in scope (`files_allowed`)
- `app/ui/map_view.py`
- `app/ui/_map_panels.py`
- `app/ui/fields.py`
- `tests/ui/test_pages.py`
- `.agents/log/rf-polish-ui.md`

Anything else is out of scope: propose it in `.agents/log/rf-polish-ui.md` instead.

## Context refs
- `AGENTS.md`
- `.agents/memory/published/decisions.md`
- `.agents/memory/published/invariants.md`
- `.agents/reviews/wave3-1.md`
- `docs/ESLINT-CI-GUARDRAILS.md`

## Constraints
- Follow `AGENTS.md` and `docs/ESLINT-CI-GUARDRAILS.md`: Ponytail `full`, minimal `try/except` only at core boundaries, zero `try` blocks in `tests/`, clear English verb-first `snake_case`, no dead code or new `# noqa` / `# type: ignore`.
- Both `app/ui/map_view.py` and `app/ui/_map_panels.py` MUST be `< 7,500` bytes with McCabe complexity `<= 10`.
- Preserve all Streamlit widget keys, labels, callbacks, tooltips, and markdown identically.
- Do NOT run `git commit`, `git push`, or `git merge`.
- Do NOT modify `.agents/memory/published/`, `.ua/`, `BRANCHES.md`, or `.opencode/`.

## Required edits
1. `app/ui/map_view.py` → extract `app/ui/_map_panels.py`:
   - Move `_collect_map_overlays`, `_describe`, `_overlay_panel`, `_extents`, and `_legend` into `app/ui/_map_panels.py` (passing `_toggle`, `_remove`, `_add` callbacks cleanly with zero circular imports; preserve all Streamlit widget keys, labels, tooltips, and markdown verbatim).
   - Keep `render_map`, caching decorators (`_layer`, `_overlay`, `_station_view`), `_mtime`, `_stations`, `_save`, `_toggle`, `_remove`, `_add`, `_render_map_controls`, `_load_map_data`, and `NO_RASTER` in `app/ui/map_view.py`, calling the extracted panel helpers from `_map_panels.py`.
2. `app/ui/fields.py`:
   - Update `_render_path(ctx: FormContext, model: type[BaseModel], spec: FieldSpec, section_path: str, common: dict) -> None` to accept `section_path` explicitly instead of indexing `common["args"][1]`, and update its call in `render_field` (`_render_path(ctx, model, spec, section_path, common)`).
3. `tests/ui/test_pages.py`:
   - Add `test_project_page_ignores_inaccessible_drive_root(monkeypatch, tmp_path)` with ZERO `try` blocks: set `target = tmp_path / "blocked"` via `monkeypatch.setenv("SWATPREP_DATA_ROOT", str(target))` and `monkeypatch.setenv("SWATPREP_WORKSPACE", str(tmp_path))`; monkeypatch `Path.is_dir` so calling `is_dir` on `target` raises `PermissionError("Access is denied")` while delegating to the original `Path.is_dir` for all other paths; run `AppTest.from_file(str(APP / "pages" / "1_Project.py"), default_timeout=30).run()` and assert `not at.exception` and `at.title[0].value == "Projects"`.

## Verify / Acceptance criteria
- [ ] `uv run ruff check swatprep app tests`: All checks passed! (0 errors, 0 warnings)
- [ ] `uv run python -m pytest -q tests/ui/test_pages.py tests/ui/test_explore_page.py tests/ui/test_fields.py tests/ui/test_maps.py`: all pass
- [ ] `app/ui/map_view.py` and `app/ui/_map_panels.py` are `< 7,500` bytes, 0 NUL bytes, 0 `try` in `tests/`
- [ ] Concise `<= 300`-word log written to `.agents/log/rf-polish-ui.md`
