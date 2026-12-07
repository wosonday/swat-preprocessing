# Review rf-polish-ui (+ memory/AGENTS updates) — round 1

- Đối tượng: uncommitted working tree on `HEAD e3b5dd0a2cb2`
- Reviewer: `agy` Gemini 4 Hydrogen (High)
- Sparring pre-review: none
- Diff: uncommitted workspace diff provided in `REVIEW-INPUT.md` (no shell commands executed)
- Inputs read: `REVIEW-INPUT.md`, `.agents/templates/review.md`, `.agents/tasks/rf-polish-ui.md`, `.agents/log/rf-polish-ui.md`, `app/ui/map_view.py`, `app/ui/_map_panels.py`, `app/ui/fields.py`, `tests/ui/test_pages.py`, `app/pages/1_Project.py`, `tests/ui/test_maps.py`, `tests/ui/test_fields.py`, `tests/ui/test_explore_page.py`, `AGENTS.md`, `.agents/memory/published/decisions.md`, `.agents/memory/published/gotchas.md`, `.agents/memory/published/invariants.md`, and `.agents/memory/HANDOFF.md`

## Verdict: PASS

Both Wave 3 review Minors and the drive-root regression test are cleanly resolved in `rf-polish-ui`, and the BOT-CEO memory/`AGENTS.md`/`HANDOFF.md` updates match the verified repo state:

- `app/ui/map_view.py` extracts `_collect_map_overlays`, `_describe`, `_overlay_panel`, `_extents`, and `_legend` into `app/ui/_map_panels.py` with no circular imports, passing `toggle`, `remove`, and `add` callbacks explicitly while preserving all widget keys, labels, tooltips, and markdown verbatim and removing unused imports (`STATIONS_COLOR`, `extent_table`, `browse_dialog`). Audit sizes reported in `REVIEW-INPUT.md` are 5,550 B and 5,323 B (both `< 7,500` B).
- `app/ui/fields.py` passes `section_path` explicitly from `render_field` into `_render_path`, removing `common["args"][1]` tuple indexing.
- `tests/ui/test_pages.py` adds `test_project_page_ignores_inaccessible_drive_root` without any `try` blocks, correctly exercising `_is_accessible_dir` in `app/pages/1_Project.py` by raising `PermissionError` on `SWATPREP_DATA_ROOT` (`target`).
- `AGENTS.md`, `decisions.md`, `gotchas.md`, `invariants.md`, and `HANDOFF.md` consistently reflect the Ruff lint step, `< 10,500` B module split invariant, `swatprep/config.py` `__all__` invariant, Windows drive-root guard, and 626-test baseline.

## Findings

| # | Severity | Location | Problem | Fix |
|---|---|---|---|---|
| — | None | — | No blocking or minor defects found in the inspected files. | — |

## Code hygiene & scope check
- Minimal `try/except` (core boundaries only, none in pure logic/tests), no dead/redundant code, English verb-first naming, no `# noqa`/`# type: ignore` bypasses: **PASS** — `_save` in `app/ui/map_view.py` remains a UI `OSError` boundary; zero `try` blocks in `tests/ui/test_pages.py`; no `# noqa`/`# type: ignore` or dead imports in the diff.
- Files changed outside `tasks/<ID>.md` scope or touching `published/`/`.ua/`: **none** from `rf-polish-ui` (`rf-polish-ui` touched only its `files_allowed` list; `AGENTS.md`, `.agents/memory/published/*`, and `.agents/memory/HANDOFF.md` are the BOT-CEO updates explicitly included in this review's scope).
- Changes not mentioned in the log: **none** in the inspected `rf-polish-ui` diff.
- Memory conflict / inbox proposal: **none**.
