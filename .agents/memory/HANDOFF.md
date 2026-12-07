# HANDOFF — swatprep (Harness v4.0)

- **Branch:** `main` (pushed commits `837ca27` Harness v4.0, `e3b5dd0` Waves 1–3; post-push polish + memory update pending commit in working tree).
- **Verified checks:**
  - `uv run ruff check swatprep app tests`: 0 errors / 0 warnings.
  - `uv run python -m pytest -q`: 626 passed, 1 warning (`tests/ui/test_overlays.py` missing-CRS fixture), 28 subtests passed.
  - `uv run python -m compileall -q swatprep app tests scripts`: exit 0.
  - `python -B scripts/lint_harness.py`: 55 documents, 0 errors.
  - `uv run swatprep validate examples/config_minimal.yaml` & `python -m swatprep.cli validate`: exit 0.
- **Completed Waves:**
  - Wave 1 (`rf-test-hygiene`, `rf-core-hygiene`): 0 `try` blocks in `tests/`, narrowed `try/except` to core boundaries, removed 2 pytest warnings.
  - Wave 2 (`rf-split-{spatial,api-cli,config,weather}`): all `swatprep/**/*.py` `< 10,500` B, complexity `<= 10`, `__all__` preserved.
  - Wave 3 + polish (`rf-ui-complexity`, `rf-ruff-guardrails`, `rf-polish-ui`): all `app/**/*.py` `< 10,500` B (`map_view.py` 5,550 B, `_map_panels.py` 5,323 B), `[tool.ruff.lint]` in `pyproject.toml`, Windows drive-root `OSError` guard + test.
- **Active invariants:** No `try` in `tests/`; no `streamlit` in `app/services/`; keep modules `< 10,500` B; never commit secrets or `/data/`.
- **Open items / next:** Review & commit working-tree polish + memory updates when ready; initialize `.ua/` (`/understand`) on `main` if code-graph queries are needed.
