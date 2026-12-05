---
id: rf-split-api-cli
branch: feat/rf-split-api-cli
owner: worker-mid (opencode/deepseek-v4.1-flash-free)
tier: vừa
phase: implementation
work_type: feature
ponytail: full
skills: verification-before-completion
skill_refs: AGENTS.md, docs/ESLINT-CI-GUARDRAILS.md
docs_impact: no
---

# rf-split-api-cli: Split api.py and cli.py under 10,500B and reduce complexity

## Goal
Split `swatprep/api.py` and `swatprep/cli.py` into focused helper modules so every modified and created `.py` file is `< 10,500` bytes, `build`/`validate` and CLI commands have complexity `<= 10`, and all public APIs, CLI commands, QA check names, and `python -m swatprep.cli` entrypoints remain unchanged. Working directly on the current workspace without `git commit`.

## Files in scope (`files_allowed`)
- `swatprep/api.py`
- `swatprep/_api_domains.py`
- `swatprep/cli.py`
- `swatprep/_cli_convert.py`
- `swatprep/_cli_ops.py`
- `.agents/log/rf-split-api-cli.md`

Anything else is out of scope: propose it in `.agents/log/rf-split-api-cli.md` instead.

## Context refs
- `AGENTS.md`
- `.agents/memory/published/decisions.md`
- `.agents/memory/published/invariants.md`
- `docs/ESLINT-CI-GUARDRAILS.md`

## Constraints
- Follow `AGENTS.md` and `docs/ESLINT-CI-GUARDRAILS.md`: Ponytail `full`, minimal `try/except` only at core boundaries, clear English verb-first `snake_case` helpers, no dead code or new `# noqa`/`# type: ignore`.
- Windows file-size guard: every edited or created `.py` file MUST be `< 10,500` bytes and pass `ast.parse` with 0 NUL bytes.
- Keep `PrepareResult`, `SWATPrepProject`, `_check_path`, and `main` click group in their original modules and preserve exact CLI command/option names and manifest/QA output behavior.
- Do NOT run `git commit`, `git push`, or `git merge`.
- Do NOT modify `.agents/memory/published/`, `.ua/`, `BRANCHES.md`, or `.opencode/`.

## Required edits
1. Split `swatprep/api.py` into:
   - `swatprep/_api_domains.py` (`< 10,500B`): focused per-domain runners (`run_clip_domain`, `run_dem_domain`, `run_landuse_domain`, `run_soil_domain`, `run_weather_domain`, `run_streamflow_domain`) and validation helpers (`collect_domain_path_checks`) — each function `<= 55L` and complexity `<= 10`, preserving exact QA check names, execution order, and manifest behavior.
   - `swatprep/api.py` (`< 10,500B`): `PrepareResult`, `SWATPrepProject` (`from_config`, `build` `<= 60L` / complexity `<= 10`, `validate` `<= 45L` / complexity `<= 10`), `_check_path`.
2. Split `swatprep/cli.py` into:
   - `swatprep/_cli_convert.py` (`< 10,500B`): `convert` click group + `convert_climate`, `convert_streamflow`, `convert_weather`.
   - `swatprep/_cli_ops.py` (`< 10,500B`): `inspect` (`_inspect_raster`, `_inspect_weather`), `clip`, and `fill` (`fill_weather`).
   - `swatprep/cli.py` (`< 10,500B`): `main` click group, `validate`, `build`, registering `convert`, `inspect`, `clip`, `fill` on `main` (keeping `if __name__ == "__main__": main()`).

## Verify / Acceptance criteria
- [ ] `uv run python -m pytest -q tests/test_api.py tests/test_manifest.py tests/test_converters.py tests/test_fill_in_build.py tests/ui/test_runner.py`: all pass
- [ ] `uv run swatprep validate examples/config_minimal.yaml` and `uv run python -m swatprep.cli validate examples/config_minimal.yaml`: exit 0
- [ ] Every edited/created `.py` file is `< 10,500` bytes, passes `ast.parse`, 0 NUL bytes, and complexity `<= 10`
- [ ] Concise `<= 300`-word log written to `.agents/log/rf-split-api-cli.md`
