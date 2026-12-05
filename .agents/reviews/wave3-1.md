# Review rf-ui-complexity & rf-ruff-guardrails — round 1

- Đối tượng: uncommitted working tree on `HEAD f6ec12b` (`f6ec12b7db0b`)
- Reviewer: `agy` Gemini 4 Hydrogen (High)
- Sparring pre-review: none
- Diff: uncommitted workspace diff provided in `REVIEW-INPUT.md` (no shell commands executed)
- Inputs read: `REVIEW-INPUT.md`, `.agents/templates/review.md`, `docs/ESLINT-CI-GUARDRAILS.md`, `pyproject.toml`, `app/pages/1_Project.py`, `app/ui/explore.py`, `app/ui/map_view.py`, `app/ui/fields.py`, `app/ui/browse.py`, `app/ui/sections.py`, `app/services/form_state.py`, `app/services/form_model.py`, `app/services/raster_view.py`, `app/services/environment.py`, `app/services/overlays.py`, `app/services/explore_data.py`, `app/services/runner.py`, `swatprep/converters/__init__.py`, `swatprep/core/weather.py`, `swatprep/writers/_weather_plus_fmt.py`, `tests/test_guardrail_examples.py`, and `tests/test_boundary_window.py`

## Verdict: PASS

Both tasks meet their Task Briefs, `pyproject.toml` Ruff rules match `rf-ruff-guardrails` with only scoped per-file ignores, `app/services/` remains free of `streamlit` imports, all Streamlit keys/labels/callbacks in the inspected `app/` modules are preserved, `_is_accessible_dir` guards Windows drive-root probing against `OSError`, and Wave 2 Minors (`_WET_THRESHOLD` removal in `swatprep/core/weather.py` and `_station_meta` reuse in `swatprep/writers/_weather_plus_fmt.py`) are resolved. (Full-tree `ruff`/`pytest`/`compileall`/AST checks were not re-executed here due to read-only review constraints and are cited from `REVIEW-INPUT.md`.)

## Findings

| # | Severity | Location | Problem | Fix |
|---|---|---|---|---|
| 1 | Minor | `app/ui/map_view.py#L1` | Module sits at 10,498 bytes (per `REVIEW-INPUT.md`), leaving only 2 bytes of headroom under the `< 10,500` B Windows linter cap, and trimmed docstrings to fit. | Non-blocking now; extract `_overlay_panel` / `_extents` / `_legend` into a sibling helper module in a follow-up if `map_view.py` is edited again. |
| 2 | Minor | `app/ui/fields.py#L150-L152` | `_render_path` extracts `section_path = common["args"][1]` by tuple index instead of taking it as an explicit parameter. | Non-blocking; pass `section_path: str` explicitly if touching `fields.py` later. |

## Code hygiene & scope check
- Minimal `try/except` (core boundaries only, none in pure logic/tests), no dead/redundant code, English verb-first naming, no `# noqa`/`# type: ignore` bypasses: **PASS** — `_is_accessible_dir` in `app/pages/1_Project.py#L31-L36` catches `OSError` at the OS probe boundary; `per-file-ignores` in `pyproject.toml#L73-L107` covers only `app/Home.py` (`N999`), documented `BLE001` I/O/fault-isolation/UI boundaries, `unittest.TestCase` harness suites (`PT009`), and `pytest.importorskip` test files (`E402`), with no repo-wide ignores or `# noqa`/`# type: ignore` additions in the inspected diff (`select` matches the `rf-ruff-guardrails` brief, omitting `TRY`/`PLR091x` from §6.1 as specified).
- Files changed outside `tasks/<ID>.md` scope or touching `published/`/`.ua/`: **none** from Wave 3 (`uv.lock`, docs, and `.gitignore` in `git diff --stat` reflect prior/sync changes; `rf-ruff-guardrails` noted `uv.lock` was left untouched during task execution).
- Changes not mentioned in the log: **none** in the inspected `pyproject.toml` and `app/` diffs.
- Memory conflict / inbox proposal: **none**.
