# swatprep Shared Decisions (Published)

> **Owner:** Claude CEO only. Non-CEO branches must never edit this file; propose updates via `.agents/memory/inbox/<ID>-<agent>.md`.

Core architectural decisions live in `SYSTEM_DESIGN.md` and `AGENTS.md` ("Scope Rules"):
- Separate concerns: processors validate and return typed results with `qa: list[QACheck]`; writers (`swatprep/writers/`) serialize validated outputs only; `swatprep/converters/` stays independent of `swatprep/core/`.
- Keep `app/services/` free of Streamlit imports (tested without UI); `app/pages/` -> `app/ui/` -> `app/services/` -> `swatprep/`.
- Keep geospatial dependencies optional under `swatprep[geo]`.
