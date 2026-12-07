# swatprep Shared Decisions (Published)

> **Owner:** Claude CEO only. Non-CEO branches must never edit this file; propose updates via `.agents/memory/inbox/<ID>-<agent>.md`.

Core architectural decisions live in `SYSTEM_DESIGN.md` and `AGENTS.md` ("Scope Rules"):
- Separate concerns: processors validate and return typed results with `qa: list[QACheck]`; writers (`swatprep/writers/`) serialize validated outputs only; `swatprep/converters/` stays independent of `swatprep/core/`.
- Keep `app/services/` free of Streamlit imports (tested without UI); `app/pages/` -> `app/ui/` -> `app/services/` -> `swatprep/`.
- Keep geospatial dependencies optional under `swatprep[geo]`.
- Modularize large modules into focused private siblings (`_config_{spatial,fill,weather}.py`, `_api_domains.py`, `_cli_{convert,ops}.py`, `_raster_stats.py`, `_usersoil.py`, `_weather_io.py`, `_weather_fill_math.py`, `_weather_plus_fmt.py`, `_swat_raw.py`, `_map_panels.py`) so every `.py` file under `swatprep/` and `app/` stays `< 10,500` bytes while preserving original module imports via `__all__`.
- Enforce static guardrails via `[tool.ruff.lint]` in `pyproject.toml` (`max-complexity = 10`, documented `per-file-ignores` for the 4 core `try/except` boundaries only; no repo-wide ignores or new `# noqa`/`# type: ignore`).
