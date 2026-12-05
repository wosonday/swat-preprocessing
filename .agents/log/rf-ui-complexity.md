# rf-ui-complexity

Implemented strictly within the six allowed Python files and this log. No commits, pushes, merges, or unrelated workspace edits.

## Changes
- Split weather/streamflow rendering into controls, metrics, charts, completeness, fill-report, and climatology helpers.
- Split map controls/data loading and share visible-overlay collection between map drawing and extents. Preserve cache decorators and reload arguments.
- Split field rendering into path, numeric, and other-kind helpers; retain keys, labels, tooltips, callbacks, and Browse synchronization.
- Split pure widget conversions and raster preview reading, statistics, and colorization. Services remain free of Streamlit imports.
- Add `_is_accessible_dir()` catching `OSError`; `_roots()` skips inaccessible drives.

## Verification
- Baseline and final `uv run python -m pytest -q tests/ui/`: **214 passed**, one existing missing-CRS fixture warning.
- Ruff `C901,F`: passed with complexity limit 10. Radon: every function in all six modules has complexity <=10.
- AST parsing, zero NUL bytes, function lengths <=65 lines, and recursive service-import checks: passed. Longest function: 31 lines.
- File sizes (bytes): explore 9,730; map_view 10,498; fields 9,956; form_state 4,096; raster_view 9,806; Project 8,454.
- `git diff --check`: passed.
- In-memory regression self-check reproduced `PermissionError` with HEAD's `_roots()`, then verified current filtering and None/accessible/missing/OSError/PermissionError cases. No out-of-scope test file was added.

## Limits
Did not run repository-wide tests/build or manual browser checks. Map module is only two bytes below the size cap; newline normalization or future edits require rechecking its byte size. Permanent drive-root regression tests are proposed for `tests/ui/` in a separately authorized task.

## Audit (BOT-CEO / CI gate)
- `uv run ruff check swatprep app tests`: All checks passed! (0 errors, 0 warnings).
- `uv run python -m pytest -q`: **625 passed, 1 warning, 28 subtests passed**.
- `uv run python -m compileall -q swatprep app tests scripts`: exit 0.
- AST & size audit: 0 files >= 10,500 B, 0 NUL bytes, 0 `streamlit` imports in `app/services/`, complexity <= 10.
