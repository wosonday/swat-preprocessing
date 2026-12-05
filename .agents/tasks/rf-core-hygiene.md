---
id: rf-core-hygiene
branch: feat/rf-core-hygiene
owner: codex-dev
tier: vừa
phase: implementation
work_type: bugfix
ponytail: full
skills: verification-before-completion
skill_refs: AGENTS.md, docs/ESLINT-CI-GUARDRAILS.md
docs_impact: no
---

# rf-core-hygiene: Tighten try/except boundaries and eliminate runtime/perf warnings

## Goal
Confine `try/except` strictly to external I/O & parse boundaries in `swatprep/core/` and `swatprep/converters/`, fix unclosed file handle in `station_weather.py`, and eliminate the two pytest warnings (`RuntimeWarning` in `raster.py` and `PerformanceWarning` in `soil.py` / `test_usersoil_format.py`). Working directly on the current workspace without `git commit`.

## Files in scope (`files_allowed`)
- `swatprep/core/landuse.py`
- `swatprep/utils/raster.py`
- `swatprep/core/soil.py`
- `swatprep/converters/climate.py`
- `swatprep/converters/station_weather.py`
- `swatprep/converters/streamflow.py`
- `tests/test_usersoil_format.py`
- `.agents/log/rf-core-hygiene.md`

Anything else is out of scope: propose it in `.agents/log/rf-core-hygiene.md` instead.

## Context refs
- `AGENTS.md`
- `.agents/memory/published/invariants.md`
- `.agents/memory/published/gotchas.md`
- `docs/ESLINT-CI-GUARDRAILS.md`

## Constraints
- Follow `AGENTS.md` and `docs/ESLINT-CI-GUARDRAILS.md` (Ponytail `full`, minimal `try/except` only at 4 core boundaries, clear naming, no dead code or unapproved `# noqa` / `# type: ignore`).
- Windows file-size guard: `raster.py`, `soil.py`, and `station_weather.py` exceed ~10,950 bytes — verify `ast.parse` on every modified `.py` file after editing.
- Do NOT run `git commit`, `git push`, or `git merge`.
- Do NOT modify `.agents/memory/published/`, `.ua/`, `BRANCHES.md`, or `.opencode/`.

## Required edits
1. `swatprep/core/landuse.py` (`_build_class_id_mapping`): remove `try/except (ValueError, TypeError): continue` in pure logic. Convert using `numeric = pd.to_numeric(lookup[source_code_col], errors="coerce").dropna()`, drop non-finite values (`numeric = numeric[numeric.map(math.isfinite)]` or `np.isfinite`), then iterate `numeric.astype(int)` preserving first-seen 1-based sequential class ID mapping.
2. `swatprep/utils/raster.py`:
   - `_window_of`: check `if not np.isfinite(bounds).all(): raise InputValidationError("Boundary cannot be converted to the raster CRS (wrong or missing CRS?)")` BEFORE computing `(inv.a * x + inv.b * y + inv.c, ...)` so `RuntimeWarning: invalid value encountered in scalar multiply` is eliminated. Keep the post-transform `np.isfinite([*cols, *rows]).all()` guard.
   - `clip_raster`: replace `try: method = Resampling[resampling] except KeyError:` with `method = Resampling.__members__.get(resampling)` + `if method is None: raise InputValidationError(f"Unknown resampling '{resampling}'")`.
3. `swatprep/core/soil.py` (`format_usersoil`) & `tests/test_usersoil_format.py`:
   - In `format_usersoil`: cast `_INT_COLS` to `int` inside the `cols` dict BEFORE constructing `out = pd.DataFrame(...)` (no post-construction loop `for col in _INT_COLS: out[col] = ...` on the 152-column DataFrame).
   - In `tests/test_usersoil_format.py`: replace `ex.assign(soil_id=ex["SEQN"])` with `pd.concat([ex, ex["SEQN"].rename("soil_id")], axis=1)` so pytest emits zero `PerformanceWarning: DataFrame is highly fragmented`.
4. `swatprep/converters/climate.py` (`_merge_station`): narrow the `try:` block so it wraps ONLY `pd.read_csv(fpath, parse_dates=[self.date_col])` (with `# External CSV I/O & parse boundary` comment and `continue` in `except Exception as exc:`), moving the pure DataFrame column-checking, fallback QA, renaming, and indexing OUTSIDE `try:`.
5. `swatprep/converters/streamflow.py` (`_read_per_station`): narrow the `try:` block so it wraps ONLY `pd.read_csv(fpath, parse_dates=[self.date_col])` (with `continue` on error), move the DataFrame checks/renaming outside `try:`, and remove the redundant no-op `self.date_col: self.date_col` entry from `sub.rename(columns={self.src_value_col: self.value_col})`.
6. `swatprep/converters/station_weather.py` (`_is_swat_format`): fix unclosed file handle by using `with raw_file.open(encoding="utf-8", errors="replace") as fh: first_line = fh.readline().strip()`.

## Verify / Acceptance criteria
- [ ] `uv run python -m pytest -q tests/test_landuse.py tests/test_raster_utils.py tests/test_boundary_window.py tests/test_clip_domain.py tests/test_clip_outputs.py tests/test_clip_reproject.py tests/test_soil.py tests/test_usersoil_format.py tests/test_converters.py tests/test_station_weather_converter.py tests/test_streamflow.py`: all pass with zero `RuntimeWarning` from `raster.py` and zero `PerformanceWarning` from `test_usersoil_format.py`
- [ ] `ast.parse` succeeds on all modified `.py` files with no truncation
- [ ] Concise `<= 300`-word log written to `.agents/log/rf-core-hygiene.md` (changes, files changed, checks run + counts, unverified items)
