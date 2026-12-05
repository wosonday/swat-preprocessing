# rf-core-hygiene

## Changes
- `swatprep/core/landuse.py`: coerce source codes to numeric, discard missing/non-finite values, and preserve first-seen sequential IDs without catching pure-logic exceptions.
- `swatprep/utils/raster.py`: reject non-finite boundary bounds before affine multiplication, retain the post-transform guard, and validate resampling through enum lookup.
- `swatprep/core/soil.py`: cast integer columns in the column dictionary before constructing the usersoil DataFrame.
- `tests/test_usersoil_format.py`: use `pd.concat` instead of fragmented column insertion.
- `swatprep/converters/climate.py` and `swatprep/converters/streamflow.py`: restrict exception handling to CSV reading/parsing; preserve QA/fallback behavior outside the handlers; remove the per-station no-op date rename.
- `swatprep/converters/station_weather.py`: close the format-detection file handle using a context manager with explicit UTF-8 decoding.

Only these seven Python files and this log were edited. Existing unrelated workspace changes were preserved. No commit, push, or merge was run.

## Verification
- Before edits: task-listed targeted pytest command: **121 passed, 2 warnings**, reproducing both reported warnings.
- After edits: same 11 test modules with `-W error::RuntimeWarning -W error::pandas.errors.PerformanceWarning`: **121 passed, zero warnings**.
- Four additional assert-based cases passed: mixed/invalid class mapping, entirely invalid mapping, and file closure for both SWAT and CSV format detection.
- `ast.parse` succeeded on all **7** modified Python files after their final edits; no truncation found.
- `git diff --check` passed; Git reported only line-ending conversion notices. Reviewed the scoped diff.

## Unverified / risks
Full-suite tests, dependency sync, compileall, harness lint, and package build were not run; verification was limited to the requested targeted checks. Converter transformation bugs now propagate rather than being mislabeled as CSV read failures, intentionally.

## Audit (BOT-CEO / CI gate)
- `uv run python -m pytest -q`: **625 passed, 1 warning, 28 subtests passed** (eliminated `raster.py:187` RuntimeWarning and `test_usersoil_format.py:23` PerformanceWarning).
- `uv run python -m compileall -q swatprep app tests scripts`: exit 0.
- `python -B scripts/lint_harness.py`: 55 documents, 0 errors.
- `uv run swatprep validate examples/config_minimal.yaml`: Config OK, exit 0.
- AST check: 7 modified Python files parsed cleanly, 0 NUL bytes, 0 `try` nodes in `landuse._build_class_id_mapping` and `raster.clip_raster`.
