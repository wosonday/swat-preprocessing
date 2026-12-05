# rf-split-weather

Completed all required splits within `files_allowed` using Ponytail full. Existing workspace edits were preserved. No commit, push, or merge was run.

## Changes

- Extracted station metadata and decomposed daily CSV loaders into `_weather_io.py`; retained weather APIs and required `__all__`.
- Extracted unchanged correction/distance math into `_weather_fill_math.py`; decomposed gap filling into variable, station-column, and virtual-station methods, preserving re-exports.
- Decomposed NetCDF loading into axis resolution, source-time/bounding-box reading, candidate selection, and station extraction. Retained full-history cell selection, `_match_lon`, and existing module functions.
- Extracted SWAT+ formatting into `_weather_plus_fmt.py`; decomposed variable-file and registry writing.
- Extracted raw SWAT readers into `_swat_raw.py`, retaining staticmethod delegations and UTF-8 context-managed format detection.

## Verification

| Python file | Bytes | Maximum complexity |
|---|---:|---:|
| core/weather.py | 6740 | 9 |
| core/_weather_io.py | 6111 | 8 |
| core/weather_fill.py | 8231 | 9 |
| core/_weather_fill_math.py | 3252 | 9 |
| core/fill_sources.py | 9055 | 7 |
| writers/weather_plus.py | 6769 | 8 |
| writers/_weather_plus_fmt.py | 6096 | 7 |
| converters/station_weather.py | 10165 | 9 |
| converters/_swat_raw.py | 2140 | 5 |

All nine files pass `ast.parse`, contain zero NUL bytes, and satisfy function-line limits. Radon checked 69 functions; Ruff F/C901 and scoped diff whitespace checks pass.

- Required targeted pytest: **151 passed**, before and after.
- Full pytest: **625 passed**, 28 subtests passed.
- Locked dependency sync, compileall, harness lint, and `uv build`: passed.
- Assert-based checks confirmed 20 unchanged function bodies, identical WGN values/QA, required exports, and 20 byte-identical SWAT+ outputs, including trailing spaces.

Not checked: external SWAT applications. One existing missing-CRS fixture warning remains. No out-of-scope changes proposed.

## Audit (BOT-CEO / CI gate)
- `uv run python -m pytest -q`: **625 passed, 1 warning, 28 subtests passed**.
- `uv run python -m compileall -q swatprep app tests scripts`: exit 0.
- `python -B scripts/lint_harness.py`: 55 documents, 0 errors.
- AST & size audit across all 44 `swatprep/**/*.py` files: 0 files >= 10,500 B, 0 NUL bytes, complexity <= 9 across all 9 weather files.
