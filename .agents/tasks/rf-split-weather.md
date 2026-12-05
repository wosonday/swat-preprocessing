---
id: rf-split-weather
branch: feat/rf-split-weather
owner: codex-dev
tier: mạnh
phase: implementation
work_type: feature
ponytail: full
skills: verification-before-completion
skill_refs: AGENTS.md, docs/ESLINT-CI-GUARDRAILS.md
docs_impact: no
---

# rf-split-weather: Split weather, gap-fill, writer, and raw converter modules under 10,500B

## Goal
Modularize `swatprep/core/weather.py`, `swatprep/core/weather_fill.py`, `swatprep/core/fill_sources.py`, `swatprep/writers/weather_plus.py`, and `swatprep/converters/station_weather.py` so every modified and created `.py` file is `< 10,500` bytes, functions have complexity `<= 10`, and all existing imports, WGN/fill math, and SWAT+ file formatting (including trailing spaces) remain identical. Working directly on the current workspace without `git commit`.

## Files in scope (`files_allowed`)
- `swatprep/core/weather.py`
- `swatprep/core/_weather_io.py`
- `swatprep/core/weather_fill.py`
- `swatprep/core/_weather_fill_math.py`
- `swatprep/core/fill_sources.py`
- `swatprep/writers/weather_plus.py`
- `swatprep/writers/_weather_plus_fmt.py`
- `swatprep/converters/station_weather.py`
- `swatprep/converters/_swat_raw.py`
- `.agents/log/rf-split-weather.md`

Anything else is out of scope: propose it in `.agents/log/rf-split-weather.md` instead.

## Context refs
- `AGENTS.md`
- `.agents/memory/published/invariants.md`
- `.agents/memory/published/decisions.md`
- `docs/ESLINT-CI-GUARDRAILS.md`

## Constraints
- Follow `AGENTS.md` and `docs/ESLINT-CI-GUARDRAILS.md`: Ponytail `full`, minimal `try/except` only at core boundaries, clear English verb-first `snake_case` helpers, no dead code or new `# noqa`/`# type: ignore`.
- Windows file-size guard: every edited or created `.py` file MUST be `< 10,500` bytes and pass `ast.parse` with 0 NUL bytes.
- Preserve all hydrology/WGN math, SWAT+ 2-trailing-space formatting, `_match_lon` on `fill_sources`, and `station_column`/`read_stations`/`compute_wgn_stats` on `weather`.
- Do NOT run `git commit`, `git push`, or `git merge`.
- Do NOT modify `.agents/memory/published/`, `.ua/`, `BRANCHES.md`, or `.opencode/`.

## Required edits
1. Split `swatprep/core/weather.py` into:
   - `swatprep/core/_weather_io.py` (`< 10,500B`): `station_column`, `read_stations`, `_no_files_message`, plus decomposed daily CSV loaders (`load_daily_group`, `load_daily_unified` with small helpers so each function is `<= 65L` and complexity `<= 10`).
   - `swatprep/core/weather.py` (`< 10,500B`): `WeatherResult`, `compute_wgn_stats` (decompose so complexity `<= 10`), `WeatherPreprocessor` delegating I/O helpers, re-exporting `station_column`, `read_stations`, `WeatherResult`, `compute_wgn_stats`, `WeatherPreprocessor` in `__all__`.
2. Split `swatprep/core/weather_fill.py` into:
   - `swatprep/core/_weather_fill_math.py` (`< 10,500B`): `haversine_km`, `_correct_and_fill`, `_fill_ungauged` (exact math unchanged).
   - `swatprep/core/weather_fill.py` (`< 10,500B`): `WeatherFillResult`, `WeatherGapFiller` with `run()` decomposed into focused private methods (`_fill_variable`, `_fill_station_column`, `_fill_virtual`), re-exporting `haversine_km`, `_correct_and_fill`, `_fill_ungauged`.
3. Refactor `swatprep/core/fill_sources.py` (`< 10,500B`): decompose `NetCDFFillSource.load` into private helpers (`_resolve_axes`, `_select_time_window`, `_extract_station_values`) so each function is `<= 60L` and complexity `<= 10`; keep `_match_lon` and all existing module functions.
4. Split `swatprep/writers/weather_plus.py` into:
   - `swatprep/writers/_weather_plus_fmt.py` (`< 10,500B`): `_header_lines`, `_write_one_col`, `_write_two_col`, `_write_wgn_editor_csv`, `_write_weather_wgn`, `_write_weather_sta` (preserve exact SWAT+ formatting & 2 trailing spaces).
   - `swatprep/writers/weather_plus.py` (`< 10,500B`): `_Spec`, `SWATPlusWeatherWriter` with `write()` decomposed into `_write_variable_files` / `_write_cli_registries` (`<= 60L`, complexity `<= 10`).
5. Split `swatprep/converters/station_weather.py` into:
   - `swatprep/converters/_swat_raw.py` (`< 10,500B`): `is_swat_format`, `read_swat_pcp`, `read_swat_tmp` (keeping the UTF-8 `with raw_file.open(...)` context manager).
   - `swatprep/converters/station_weather.py` (`< 10,500B`): `StationWeatherConverter` delegating to `_swat_raw` (retaining `_is_swat_format`, `_read_swat_pcp`, `_read_swat_tmp` thin staticmethod delegations).

## Verify / Acceptance criteria
- [ ] `uv run python -m pytest -q tests/test_weather.py tests/test_weather_fill.py tests/test_weather_missing_semantics.py tests/test_weather_plus_writer.py tests/test_wgn_editor_csv.py tests/test_fill_sources.py tests/test_fill_in_build.py tests/test_station_weather_converter.py tests/test_master_stt.py tests/test_converters.py tests/ui/test_overlays.py`: all pass
- [ ] Every edited/created `.py` file is `< 10,500` bytes, passes `ast.parse`, 0 NUL bytes, and complexity `<= 10`
- [ ] Concise `<= 300`-word log written to `.agents/log/rf-split-weather.md`
