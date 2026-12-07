# rf-polish-ui — complete

Implemented all required edits within `files_allowed` using Ponytail full.

- Extracted `_collect_map_overlays`, `_describe`, `_overlay_panel`, `_extents`, and `_legend` into `app/ui/_map_panels.py`. Passed the existing toggle/remove/add callbacks explicitly, without circular imports. Preserved widget keys, labels, tooltips, markdown, callback functions and arguments. AST comparison confirmed identical helper bodies apart from callback parameter names.
- Kept map orchestration, cached loaders, controls, data loading, persistence callbacks, and `NO_RASTER` in `app/ui/map_view.py`.
- Passed `section_path` explicitly from `render_field` into `_render_path`; removed tuple-index coupling.
- Added the inaccessible-drive-root regression test, delegating other `Path.is_dir` calls to the original method. It passes without production changes.

## Verification

- `uv sync --extra geo --extra app --extra dev`: passed.
- `uv run ruff check swatprep app tests`: all checks passed, zero errors/warnings.
- `uv run python -m pytest -q tests/ui/`: 215 passed.
- `uv run python -m pytest -q`: 626 passed, 28 subtests passed.
- Explicit Ruff C901 check with complexity cap 10: passed for both map modules.
- Final sizes: `map_view.py` 5,550 bytes; `_map_panels.py` 5,323 bytes. Both below 7,500 bytes.
- AST parsing passed for all edited Python files; zero NUL bytes. AST scan found zero `try`/`try*` blocks throughout `tests/`.
- Compileall, harness lint (55 documents, zero errors), package build, and `git diff --check`: passed.

Skipped unrelated refactoring and browser-based visual checks. Tests emit one pyogrio missing-CRS fixture warning; no failures. No commit, push, or merge performed. The pre-existing untracked task brief was left unchanged.
