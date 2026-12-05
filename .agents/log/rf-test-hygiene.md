# rf-test-hygiene

## Changes
Replaced `try/except/finally` + `# noqa: F401` with `monkeypatch` / `request.addfinalizer` / `importlib.util.find_spec` across six test files, behavior unchanged.

Files edited:
- `tests/test_api.py` — `test_build_dem_without_rasterio_succeeds_with_warn`: added `monkeypatch`, replaced original/try/finally with `monkeypatch.setattr(dem_mod, "_HAS_RASTERIO", False)`.
- `tests/test_dem.py` — `test_invalid_raster_produces_fail_qa`: added `monkeypatch`, replaced `mod._HAS_RASTERIO = True` + try/finally + nested import with `monkeypatch.setattr`. Three no-rasterio tests now take `monkeypatch` and use `setattr(..., False)`.
- `tests/test_landuse.py` — two no-rasterio tests now take `monkeypatch`; deleted the duplicate dead stub `test_landuse_writer_creates_lookup_csv` (old lines 133-136) and refactored the real one to use `monkeypatch`.
- `tests/test_soil.py` — three tests now take `monkeypatch` and use `setattr(..., False)`.
- `tests/test_raster_utils.py` — replaced try/import/except with `importlib.util.find_spec("geopandas")` + `_HAS_GEOPANDAS` branch; `needs_geopandas` unchanged.
- `tests/ui/test_crs_options.py` — `test_without_pyproj_only_common(monkeypatch, request)` uses `request.addfinalizer(crs_options.cache_clear)`.

## Checks
- `uv run python -m pytest -q` on the six files: **44 passed** in 2.92s.
- `compileall` on the six files: clean.
- `grep` for `try|except|noqa: F401` across `tests/`: **0 matches**.

## Unverified
- Full-repo suite not run (task scoped to modified files).
- No `git commit`/`push` performed as instructed.

## Audit (BOT-CEO / CI gate)
- `uv run python -m pytest -q`: **625 passed, 1 warning, 28 subtests passed** (only `tests/ui/test_overlays.py::test_errors_never_raise` missing CRS warning).
- `uv run python -m compileall -q swatprep app tests scripts`: exit 0.
- `python -B scripts/lint_harness.py`: 55 documents, 0 errors.
- `uv run swatprep validate examples/config_minimal.yaml`: Config OK, exit 0.
- AST check: 0 `try` nodes across `tests/`, 0 `# noqa: F401` in `tests/test_dem.py`, 0 NUL bytes.
