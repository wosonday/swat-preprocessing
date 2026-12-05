---
id: rf-split-config
branch: feat/rf-split-config
owner: worker-mid (opencode/deepseek-v4.1-flash-free)
tier: vừa
phase: review-fix
work_type: review-fix
ponytail: full
skills: verification-before-completion
skill_refs: AGENTS.md, docs/ESLINT-CI-GUARDRAILS.md
docs_impact: no
---

# rf-split-config: Split config.py under 10,500B while preserving all schemas and descriptions

## Goal
Split `swatprep/config.py` into focused sub-modules (`_config_spatial.py`, `_config_fill.py`, `_config_weather.py`) and decompose `SWATPrepConfig._resolve_relative_paths`, keeping every file `< 10,500` bytes, complexity `<= 10`, and all 13 `*Config` classes, `Field(..., description=...)`, validators, and relative-path resolution identical. Working directly on the current workspace without `git commit`.

## Files in scope (`files_allowed`)
- `swatprep/config.py`
- `swatprep/_config_spatial.py`
- `swatprep/_config_fill.py`
- `swatprep/_config_weather.py`
- `.agents/log/rf-split-config.md`

Anything else is out of scope: propose it in `.agents/log/rf-split-config.md` instead.

## Context refs
- `AGENTS.md`
- `.agents/memory/published/invariants.md`
- `docs/ESLINT-CI-GUARDRAILS.md`

## Constraints
- Follow `AGENTS.md` and `docs/ESLINT-CI-GUARDRAILS.md`: Ponytail `full`, minimal `try/except` only at core boundaries, clear English verb-first `snake_case` helpers, no dead code or new `# noqa`/`# type: ignore`.
- Windows file-size guard: every edited or created `.py` file MUST be `< 10,500` bytes and pass `ast.parse` with 0 NUL bytes.
- Preserve every `Field(..., description="...")`, validator, default, and relative-path resolution behavior 100% identically (`tests/ui/test_form_model.py` enforces `LAYOUT` + descriptions). Do NOT add or remove any config field.
- Re-export all 13 config classes from `swatprep.config` via `__all__`.
- Do NOT run `git commit`, `git push`, or `git merge`.
- Do NOT modify `.agents/memory/published/`, `.ua/`, `BRANCHES.md`, or `.opencode/`.

## Required edits
1. Split `swatprep/config.py` into:
   - `swatprep/_config_spatial.py` (`< 10,500B`): `ProjectConfig`, `DEMConfig`, `ClipItemConfig`, `LandUseConfig`, `SoilConfig`, `StreamflowConfig`.
   - `swatprep/_config_fill.py` (`< 10,500B`): `FillCSVConfig`, `FillNetCDFConfig`, `WeatherFillConfig`.
   - `swatprep/_config_weather.py` (`< 10,500B`): `WeatherUnitsConfig`, `WeatherSourceConfig`, `WeatherConfig`.
   - `swatprep/config.py` (`< 10,500B`): `SWATPrepConfig` with `_resolve_relative_paths` decomposed via a small helper `_resolve_object_paths(obj, field_names, base_dir)` (complexity `<= 8`), and explicit `__all__` re-exporting all 13 config classes (`ProjectConfig`, `DEMConfig`, `ClipItemConfig`, `LandUseConfig`, `SoilConfig`, `WeatherUnitsConfig`, `WeatherSourceConfig`, `FillCSVConfig`, `FillNetCDFConfig`, `WeatherFillConfig`, `WeatherConfig`, `StreamflowConfig`, `SWATPrepConfig`).

## Verify / Acceptance criteria
- [ ] `uv run python -m pytest -q tests/test_config.py tests/test_docs_yaml.py tests/ui/test_form_model.py tests/ui/test_form_state.py tests/ui/test_project_form.py`: all pass
- [ ] Every edited/created `.py` file is `< 10,500` bytes, passes `ast.parse`, 0 NUL bytes, and complexity `<= 10`
- [ ] Concise `<= 300`-word log written to `.agents/log/rf-split-config.md`

## Previous blockers (review round 1)
- `swatprep/_config_weather.py:131`, `:137`: replace the two `# type: ignore[return-value]` directives in `precip_source` and `temp_source` with `typing.cast(tuple[Path, Path], (self.stations, self.data_dir))` (importing `cast` from `typing`) without adding runtime assertions or changing behavior.
