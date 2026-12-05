---
id: rf-test-hygiene
branch: feat/rf-test-hygiene
owner: worker-fast
tier: nhanh
phase: implementation
work_type: mechanical
ponytail: compact
skills: verification-before-completion
skill_refs: AGENTS.md#verification-commands, docs/ESLINT-CI-GUARDRAILS.md
docs_impact: no
---

# rf-test-hygiene: Remove try/except/finally and noqa from tests

## Goal
Replace all `try/except`, `try/finally`, and `# noqa: F401` patterns in the listed test files with `monkeypatch`, `request.addfinalizer`, `importlib.util.find_spec`, and `pytest.importorskip` while keeping all test behavior identical. Working directly on the current workspace without `git commit`.

## Files in scope (`files_allowed`)
- `tests/test_api.py`
- `tests/test_dem.py`
- `tests/test_landuse.py`
- `tests/test_soil.py`
- `tests/test_raster_utils.py`
- `tests/ui/test_crs_options.py`
- `.agents/log/rf-test-hygiene.md`

Anything else is out of scope: propose it in `.agents/log/rf-test-hygiene.md` instead.

## Context refs
- `AGENTS.md`
- `.agents/memory/published/invariants.md`
- `docs/ESLINT-CI-GUARDRAILS.md`

## Constraints
- Follow `AGENTS.md` and `docs/ESLINT-CI-GUARDRAILS.md`: forbidden `try/except` in tests, zero dead code, zero new `# noqa` / `# type: ignore`.
- Do NOT run `git commit`, `git push`, or `git merge`.
- Do NOT modify `.agents/memory/published/`, `.ua/`, `BRANCHES.md`, or `.opencode/`.

## Required edits
1. `tests/test_api.py` (`test_build_dem_without_rasterio_succeeds_with_warn`): add `monkeypatch` parameter; replace `original = dem_mod._HAS_RASTERIO; try/finally` with `monkeypatch.setattr(dem_mod, "_HAS_RASTERIO", False)`.
2. `tests/test_dem.py`:
   - `test_invalid_raster_produces_fail_qa(tmp_dir, monkeypatch)`: keep `pytest.importorskip("rasterio")`; replace `mod._HAS_RASTERIO = True` + `try/finally` + nested `try: import rasterio # noqa: F401 except ImportError` with `monkeypatch.setattr(mod, "_HAS_RASTERIO", True)`.
   - `test_no_rasterio_produces_warn_not_fail`, `test_no_rasterio_result_has_correct_path`, `test_spatial_writer_creates_dem_info`: add `monkeypatch` parameter and replace `original / try / finally` with `monkeypatch.setattr(mod, "_HAS_RASTERIO", False)`.
3. `tests/test_landuse.py`:
   - `test_no_rasterio_produces_warn_and_none_codes`, `test_no_rasterio_unmatched_is_empty_set`: add `monkeypatch` parameter and use `monkeypatch.setattr(mod, "_HAS_RASTERIO", False)`.
   - Delete duplicate dead stub `def test_landuse_writer_creates_lookup_csv(landuse_lookup_csv, tmp_dir):` (lines 133-136), and refactor the real function to accept `monkeypatch` and use `monkeypatch.setattr(mod, "_HAS_RASTERIO", False)`.
4. `tests/test_soil.py`:
   - `test_no_rasterio_produces_warn_and_none_codes`, `test_soil_writer_creates_usersoil`, `test_usersoil_csv_has_same_rows_as_input`: add `monkeypatch` parameter and replace `original / try / finally` with `monkeypatch.setattr(mod, "_HAS_RASTERIO", False)`.
5. `tests/test_raster_utils.py` (around line 107): replace `try: import geopandas as gpd; from shapely.geometry import Polygon, box except ImportError: gpd = None` with:
   ```python
   import importlib.util

   _HAS_GEOPANDAS = importlib.util.find_spec("geopandas") is not None
   if _HAS_GEOPANDAS:
       import geopandas as gpd
       from shapely.geometry import Polygon, box
   else:
       gpd = None
   ```
   and keep `needs_geopandas = pytest.mark.skipif(gpd is None, reason="geopandas not installed")`.
6. `tests/ui/test_crs_options.py` (`test_without_pyproj_only_common`): add `request` fixture parameter; replace `try: assert crs_options() == COMMON finally: crs_options.cache_clear()` with `request.addfinalizer(crs_options.cache_clear)` right after `crs_options.cache_clear()`, followed by `assert crs_options() == COMMON`.

## Verify / Acceptance criteria
- [ ] `uv run python -m pytest -q tests/test_api.py tests/test_dem.py tests/test_landuse.py tests/test_soil.py tests/test_raster_utils.py tests/ui/test_crs_options.py`: all pass
- [ ] Zero `try` blocks across all of `tests/` and zero `# noqa: F401` in `tests/test_dem.py`
- [ ] Concise `<= 300`-word log written to `.agents/log/rf-test-hygiene.md` (changes, files changed, checks run + counts, unverified items)
