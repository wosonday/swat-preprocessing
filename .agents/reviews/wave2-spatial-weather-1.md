# Review rf-split-spatial + rf-split-weather — round 1

- Đối tượng: HEAD `f6ec12b7db0b` (uncommitted working tree)
- Reviewer: Gemini 4 Hydrogen (High)
- Sparring pre-review: none
- Diff: `git diff --stat -- swatprep/` (working tree snapshot in `REVIEW-INPUT.md`)
- Inputs read: `REVIEW-INPUT.md` (Task Briefs & Task Logs), `.agents/templates/review.md`, `docs/ESLINT-CI-GUARDRAILS.md`, `.agents/memory/published/invariants.md`, `.agents/memory/published/gotchas.md`, `.agents/memory/published/decisions.md`, and all 14 spatial/weather modules under `swatprep/`.

## Verdict: PASS

All required re-exports (`__all__`, `_HAS_RASTERIO`, `CLASS_COUNTS_TAG`, `station_column`, `read_stations`, `_match_lon`, `haversine_km`, `_correct_and_fill`, `_fill_ungauged`, and `StationWeatherConverter._is_swat_format`/`_read_swat_pcp`/`_read_swat_tmp`), module acyclicity, Windows `< 10,500B` limits, `try/except` core-boundary discipline, WGN/bias-correction math, and SWAT+ 2-trailing-space formatting are preserved. Precomputed checks in `REVIEW-INPUT.md` report 625 passed tests, `compileall` exit 0, `lint_harness.py` 0 errors, and 0 files `>= 10,500B` (not re-run directly here per read-only constraint).

## Findings

| # | Severity | Location | Problem | Fix |
|---|---|---|---|---|
| 1 | Minor | `swatprep/core/weather.py#L37` | Unused module constant `_WET_THRESHOLD = 0.1` left in `weather.py` while `swatprep/core/_wgn.py#L14` defines and uses its own `_WET_THRESHOLD`. | Remove `_WET_THRESHOLD` from `weather.py` (or re-export `_WET_THRESHOLD as _WET_THRESHOLD` from `._wgn` if external callers import it). |
| 2 | Minor | `swatprep/writers/_weather_plus_fmt.py#L134-L138` | `_write_weather_wgn` duplicates the `stations.index` metadata lookup and `0.0` fallback already provided by `_station_meta` (`swatprep/writers/_weather_plus_fmt.py#L32-L37`). | Replace lines 134–138 with `_, lat, lon, elev = _station_meta(stations, sid)`. |
| 3 | Minor | `swatprep/converters/station_weather.py` | At `10,165` bytes, `station_weather.py` passes the `< 10,500B` limit with only ~335B of headroom before the Windows linter truncation risk. | Informational only; extract `_read_master` or `_read_raw_file` if future changes grow this file. |

## Verification Highlights

- **Re-exports & compatibility**:
  - `swatprep/utils/raster.py#L11-L32` re-exports all 12 symbols from `swatprep/utils/_raster_stats.py#L11-L15` (including `CLASS_COUNTS_TAG`) in `__all__`.
  - `swatprep/core/soil.py#L23-L32` and `swatprep/core/dem.py#L23-L27` retain monkeypatchable `_HAS_RASTERIO`; `soil.__all__` exports `USERSOIL_COLUMNS` and `format_usersoil` from `swatprep/core/_usersoil.py`.
  - `swatprep/core/weather.py#L32-L35` exports `station_column`, `read_stations`, `WeatherResult`, `compute_wgn_stats`, `WeatherPreprocessor` in `__all__` from `swatprep/core/_weather_io.py`.
  - `swatprep/core/weather_fill.py#L20-L23` re-exports `haversine_km`, `_correct_and_fill`, `_fill_ungauged` from `swatprep/core/_weather_fill_math.py`.
  - `swatprep/core/fill_sources.py#L186-L191` retains `_match_lon` and full-history cell selection in `_select_time_window`.
  - `swatprep/converters/station_weather.py#L221-L250` preserves `_is_swat_format`, `_read_swat_pcp`, `_read_swat_tmp` delegating to `swatprep/converters/_swat_raw.py`, with UTF-8 `with raw_file.open(...)` context management.
- **Hydrology & SWAT+ formatting**:
  - `swatprep/writers/_weather_plus_fmt.py#L51-L80` preserves exact SWAT+ header layout, `tmax` before `tmin`, `-99.00000` missing sentinel, and 2 trailing spaces on every daily row.
  - `swatprep/core/_weather_fill_math.py#L12-L95` preserves ratio/offset bias correction, `6371.0088` km haversine radius, and non-negative precip clipping.

## Code hygiene & scope check
- Minimal `try/except` (core boundaries only, none in pure logic/tests), no dead/redundant code, English verb-first naming, no `# noqa`/`# type: ignore` bypasses: PASS (only pre-existing `# type: ignore` on optional `import rasterio` in `swatprep/core/soil.py#L29` and `swatprep/core/dem.py#L24`; `try/except` strictly at file/raster/NetCDF I/O, parsing, and per-station fault-isolation boundaries; 1 minor unused constant `_WET_THRESHOLD` noted above).
- Files changed outside `tasks/<ID>.md` scope or touching `published/`/`.ua/`: none within `rf-split-spatial` (5 modules + log) and `rf-split-weather` (9 modules + log); unrelated dirty files in `git diff --stat` belong to other wave tasks.
- Changes not mentioned in the log: none.
- Memory conflict / inbox proposal: none.
