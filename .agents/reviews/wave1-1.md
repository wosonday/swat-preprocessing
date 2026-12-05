# Review Wave 1 (`rf-test-hygiene` + `rf-core-hygiene`) — round 1

- Đối tượng: HEAD `f6ec12b7db0b` (uncommitted working tree)
- Reviewer: agy Gemini 4 Hydrogen (High)
- Sparring pre-review: none
- Diff: `git diff -- tests/ swatprep/` (snapshot in `REVIEW-INPUT.md`)
- Inputs read: `REVIEW-INPUT.md` (Task Briefs, Task Logs, Audit Results, full scoped diff), `.agents/templates/review.md`, `.agents/memory/published/invariants.md`, `.agents/memory/published/decisions.md`, `.agents/memory/published/gotchas.md`, `docs/ESLINT-CI-GUARDRAILS.md`, and modified sections of `swatprep/core/landuse.py#L179-L189`, `swatprep/utils/raster.py#L181-L360`, `swatprep/core/soil.py#L48-L100`, `swatprep/converters/climate.py#L158-L230`, `swatprep/converters/station_weather.py#L232-L240`, `swatprep/converters/streamflow.py#L212-L256`, `tests/test_raster_utils.py#L105-L120`, and `tests/test_usersoil_format.py#L21-L25`

## Verdict: PASS

## Findings

| # | Severity | Location | Problem | Fix |
|---|---|---|---|---|
| — | None | — | No blocking or non-blocking defects found in the scoped diff. | — |

**Verification & correctness summary (from reviewed diff and `REVIEW-INPUT.md` Audit Results):**
- **Hydrology & scope boundaries:** `_window_of` in `swatprep/utils/raster.py#L181-L195` validates `np.isfinite(bounds).all()` before affine multiplication while keeping the post-transform finiteness guard, eliminating the `RuntimeWarning` without relaxing invalid-CRS rejection. `clip_raster` (`swatprep/utils/raster.py#L329-L331`) preserves `InputValidationError` via `Resampling.__members__.get(resampling)`. `format_usersoil` (`swatprep/core/soil.py#L74-L77`) and `tests/test_usersoil_format.py#L21-L25` preserve the 152-column SWAT+ schema while eliminating DataFrame fragmentation (`PerformanceWarning`). `_is_swat_format` (`swatprep/converters/station_weather.py#L233-L240`) fixes the unclosed file handle with an explicit UTF-8 context manager.
- **Verification observed in `REVIEW-INPUT.md`:** `uv run python -m pytest -q` passed (`625 passed`, both targeted warnings eliminated), `compileall` exited `0`, `scripts/lint_harness.py` passed (`55` docs, `0` errors), `swatprep validate examples/config_minimal.yaml` exited `0`, and AST/hygiene checks confirmed `0` NUL bytes and `0` `try` blocks across `tests/`.

## Code hygiene & scope check
- Minimal `try/except` (core boundaries only, none in pure logic/tests), no dead/redundant code, English verb-first naming, no `# noqa`/`# type: ignore` bypasses: **PASS** (`climate.py` and `streamflow.py` narrow `try/except` strictly to `pd.read_csv(...)` external CSV I/O boundaries; `landuse._build_class_id_mapping` and `raster.clip_raster` drop pure-logic `try/except`; duplicate stub `test_landuse_writer_creates_lookup_csv` removed; all `try/except/finally` and `# noqa: F401` removed from tests).
- Files changed outside `tasks/<ID>.md` scope or touching `published/`/`.ua/`: **none** (all 13 modified code/test files match `files_allowed` across `rf-test-hygiene` [6 files] and `rf-core-hygiene` [7 files]).
- Changes not mentioned in the log: **none**
- Memory conflict / inbox proposal: **none**
