---
id: rf-split-spatial
branch: feat/rf-split-spatial
owner: codex-dev
tier: vừa
phase: implementation
work_type: feature
ponytail: full
skills: verification-before-completion
skill_refs: AGENTS.md, docs/ESLINT-CI-GUARDRAILS.md
docs_impact: no
---

# rf-split-spatial: Split spatial/raster/soil modules under 10,500B and reduce complexity

## Goal
Modularize `swatprep/utils/raster.py`, `swatprep/core/soil.py`, and `swatprep/core/dem.py` so every modified and new `.py` file stays under 10,500 bytes, functions stay <= 65 lines with McCabe complexity <= 10, and all existing public and test-imported symbols remain importable from their original module paths. Working directly on the current workspace without `git commit`.

## Files in scope (`files_allowed`)
- `swatprep/utils/raster.py`
- `swatprep/utils/_raster_stats.py`
- `swatprep/core/soil.py`
- `swatprep/core/_usersoil.py`
- `swatprep/core/dem.py`
- `.agents/log/rf-split-spatial.md`

Anything else is out of scope: propose it in `.agents/log/rf-split-spatial.md` instead.

## Context refs
- `AGENTS.md`
- `.agents/memory/published/invariants.md`
- `.agents/memory/published/gotchas.md`
- `docs/ESLINT-CI-GUARDRAILS.md`

## Constraints
- Follow `AGENTS.md` and `docs/ESLINT-CI-GUARDRAILS.md`: Ponytail `full`, minimal `try/except` only at 4 core boundaries, clear English verb-first `snake_case` helpers, no dead code or new `# noqa`/`# type: ignore`.
- Windows file-size guard: every edited or created `.py` file MUST be `< 10,500` bytes and pass `ast.parse` with 0 NUL bytes.
- Preserve `_HAS_RASTERIO` on `swatprep.core.soil` and `swatprep.core.dem` (monkeypatched by tests!).
- Preserve all QA check names, messages, and exact symbol re-exports (`__all__`).
- Do NOT run `git commit`, `git push`, or `git merge`.
- Do NOT modify `.agents/memory/published/`, `.ua/`, `BRANCHES.md`, or `.opencode/`.

## Required edits
1. Split `swatprep/utils/raster.py` into:
   - `swatprep/utils/_raster_stats.py` (`< 10,500B`): `CLASS_COUNTS_TAG`, `iter_strips`, `gdal_env`, `_valid`, `masked_stats`, `class_counts`, `unique_codes`, `band_statistics` (decomposed so complexity `<= 10`), `store_stats`, `overview_factors`, `add_overviews`.
   - `swatprep/utils/raster.py` (`< 10,500B`): `_read_boundary`, `_window_of`, `boundary_window`, `resolve_window`, `read_unique_codes`, `reclassify_raster`, `copy_raster`, `clip_raster` (extract small helpers e.g. `_open_clip_source`, `_write_clipped_strips` so `clip_raster` is `<= 65L` and complexity `<= 10`), and explicitly re-export every symbol from `._raster_stats` via `__all__`.
2. Split `swatprep/core/soil.py` into:
   - `swatprep/core/_usersoil.py` (`< 10,500B`): `USERSOIL_COLUMNS`, `_LAYER_FIELDS`, `_TEXT_COLS`, `_INT_COLS`, `_DEFAULTS`, and `format_usersoil` decomposed into verb-first helpers (`_build_usersoil_frame`, `_deduplicate_usersoil_rows`, `_append_usersoil_qa`) so `format_usersoil` is `<= 55L` and complexity `<= 10` (preserving zero `PerformanceWarning`).
   - `swatprep/core/soil.py` (`< 10,500B`): keep `_HAS_RASTERIO`, `SoilResult`, `SoilPreprocessor`, and re-export `USERSOIL_COLUMNS` and `format_usersoil` from `._usersoil`.
3. Refactor `swatprep/core/dem.py` (`< 10,500B`): keep `_HAS_RASTERIO`, decompose `DEMPreprocessor._inspect_with_rasterio` into clean private helpers (`_validate_dem_crs`, `_extract_dem_elevation`, `_append_dem_qa`) so each method is `<= 60L` and complexity `<= 10`.

## Verify / Acceptance criteria
- [ ] `uv run python -m pytest -q tests/test_dem.py tests/test_soil.py tests/test_usersoil_format.py tests/test_raster_utils.py tests/test_raster_speed.py tests/test_boundary_window.py tests/test_clip_domain.py tests/test_clip_outputs.py tests/test_clip_reproject.py tests/ui/test_raster_view.py`: all pass
- [ ] Every edited/created `.py` file is `< 10,500` bytes, passes `ast.parse`, 0 NUL bytes, and methods/functions have complexity `<= 10`
- [ ] Concise `<= 300`-word log written to `.agents/log/rf-split-spatial.md`
