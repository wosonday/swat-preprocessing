# rf-split-api-cli — log

Split `swatprep/api.py` and `swatprep/cli.py` under the 10,500-byte Windows guard
without changing public APIs, CLI commands/options, QA check names, execution
order, or manifest behavior.

## What changed
- Added `swatprep/_api_domains.py`: `run_clip_domain`, `run_dem_domain`,
  `run_landuse_domain`, `run_soil_domain`, `run_weather_domain`,
  `run_streamflow_domain`, plus `collect_domain_path_checks` and small private
  path-iterator/marker helpers. `_check_path` stayed in `api.py` and is passed
  into the validator as a callable, avoiding a circular import.
- `swatprep/api.py` keeps `PrepareResult`, `SWATPrepProject` (`from_config`,
  `build`, `validate`), `_VALID_DOMAINS`, `_DOMAIN_RUNNERS`, `_check_path`.
  `build` now loops over ordered runners; manifest/QA output unchanged.
- Added `swatprep/_cli_convert.py` (`convert` group + `convert_climate`,
  `convert_streamflow`, `convert_weather`).
- Added `swatprep/_cli_ops.py` (`inspect` with `_inspect_raster`/
  `_inspect_weather`, `clip`, `fill` group + `fill_weather`).
- `swatprep/cli.py` keeps `main`, `validate`, `build`, registers the four
  commands/groups via `main.add_command(...)`, keeps `if __name__ == "__main__"`.
  Removed the moved `import rasterio  # type: ignore` suppression.

## Verification
- Byte sizes: api 4055, _api_domains 8356, cli 3998, _cli_convert 7485,
  _cli_ops 8640; all < 10500, 0 NUL, `ast.parse` + `py_compile` OK.
- Complexity (McCabe-style): `build` 8/45L, `validate` 1/5L, domain runners <=10,
  remaining helpers <=10, CLI commands <=10.
- `uv run python -m pytest -q` -> 625 passed, 1 warning, 28 subtests.
- Targeted suite -> 51 passed.
- `uv run swatprep validate examples/config_minimal.yaml` -> exit 0.
- `python -m swatprep.cli validate examples/config_minimal.yaml` -> exit 0
  (the `uv run python -m ...` form was blocked by the shell permission policy).
- Not committed, per instruction.

No out-of-scope proposals.

## Audit (BOT-CEO / CI gate)
- `uv run python -m pytest -q`: **625 passed, 1 warning, 28 subtests passed**.
- `uv run python -m compileall -q swatprep app tests scripts`: exit 0.
- `uv run swatprep validate` & `uv run python -m swatprep.cli validate`: exit 0.
- AST & size audit: all 5 files < 10,500 B, 0 NUL bytes, complexity <= 10.
