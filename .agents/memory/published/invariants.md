# swatprep Shared Invariants (Published)

> **Owner:** Claude CEO only. Non-CEO branches must never edit this file; propose updates via `.agents/memory/inbox/<ID>-<agent>.md`.

Binding invariants from `AGENTS.md` and `SYSTEM_DESIGN.md`:
- Explicit CRS (projected target CRS) and explicit units; fail by default on unsafe ambiguity (missing files, missing columns, unmapped classes, invalid dates, weather gaps unless `missing_policy: warn`).
- Config paths loaded from YAML must resolve relative to the config file's directory, never the process working directory.
- Every field added to `swatprep/config.py` must declare `Field(..., description="...")` (1–3 English sentences) and appear in `LAYOUT` inside `app/services/form_layout.py` (`tests/ui/test_form_model.py` enforces this).
- Never claim SWAT/SWAT+ file compatibility beyond what tests cover; never commit secrets, `.env`, or local `/data/` inputs.
- Keep every `.py` file under `swatprep/` and `app/` `< 10,500` bytes (below the ~10,950-byte Windows linter truncation limit), pass `uv run ruff check swatprep app tests` with 0 errors, keep `tests/` free of `try` blocks, and keep `app/services/` free of `streamlit` imports.
- `swatprep/config.py` must continue re-exporting all 13 `*Config` classes via `__all__` from `_config_{spatial,fill,weather}.py`.
