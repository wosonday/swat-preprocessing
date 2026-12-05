# rf-ruff-guardrails

Implemented the task brief within the allowed source files; preserved existing workspace work. No commit, push, or merge.

## Changes
- Added `ruff>=0.8` to dev extras, Python 3.10/120-column settings, the task's exact rule selection, and complexity limit 10.
- Documented exact-file exceptions for legitimate external-I/O/domain/UI exception boundaries, stdlib-unittest assertion methods, optional-dependency import ordering, and the Streamlit entry-point name. No repository-wide ignores or new suppression directives.
- Cleaned imports, annotations, formatting, redundant control flow, explicit non-strict zip semantics, and test assertions without removing their checks. Declared converter exports explicitly.
- Removed the unused weather `_WET_THRESHOLD`; reused `_station_meta` in SWAT+ WGN formatting.
- Reduced form-type classification complexity without changing supported field types.

## Verification
- Ruff 0.17.6: `uv run ruff check swatprep app tests` — exit 0, zero errors/warnings.
- `uv run python -m pytest -q` — 625 passed, 28 subtests passed. One unchanged missing-CRS warning from the intentional invalid-overlay fixture.
- Compileall, harness lint (55 documents, zero errors), both example CLI validation commands, and `uv build` passed.
- AST-checked all 137 Python files: zero NUL bytes, zero test `try` blocks, zero Streamlit imports in services. Every library/app Python file is below 10,500 bytes; `app/ui/map_view.py` is 10,498 bytes.

## Scope / deferred
`uv.lock` is outside `files_allowed` and unchanged. Used frozen geo/app/dev sync plus `uv pip install "ruff>=0.8"`; verification used `UV_NO_SYNC=1`. Authorize a separate lockfile refresh for reproducible frozen installs of Ruff. Dependency/build commands refreshed ignored generated artifacts only. No interactive browser check; existing UI tests passed.

## Audit (BOT-CEO / CI gate)
- `uv run ruff check swatprep app tests`: All checks passed! (0 errors, 0 warnings).
- `uv run python -m pytest -q`: **625 passed, 1 warning, 28 subtests passed**.
- `uv run python -m compileall -q swatprep app tests scripts`: exit 0.
- `python -B scripts/lint_harness.py`: 55 documents, 0 errors.
- `uv run swatprep validate` & `uv run python -m swatprep.cli validate`: exit 0.
