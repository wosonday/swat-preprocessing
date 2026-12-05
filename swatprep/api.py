"""High-level API for swatprep.

    from swatprep import SWATPrepProject

    project = SWATPrepProject.from_config("config.yaml")
    result  = project.build()

    print(result.output_dir)
    print(result.warning_count)
    print(result.manifest_path)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from ._api_domains import (
    collect_domain_path_checks,
    run_clip_domain,
    run_dem_domain,
    run_landuse_domain,
    run_soil_domain,
    run_streamflow_domain,
    run_weather_domain,
)
from .config import SWATPrepConfig
from .errors import ConfigError
from .qa import QACheck, failures, warnings


@dataclass
class PrepareResult:
    output_dir: Path
    manifest_path: Path | None
    qa_checks: list[QACheck] = field(default_factory=list)

    @property
    def warning_count(self) -> int:
        return len(warnings(self.qa_checks))

    @property
    def error_count(self) -> int:
        return len(failures(self.qa_checks))

    @property
    def success(self) -> bool:
        return self.error_count == 0


_VALID_DOMAINS = ("clip", "dem", "landuse", "soil", "weather", "streamflow")

_DOMAIN_RUNNERS = (
    ("clip", run_clip_domain),
    ("dem", run_dem_domain),
    ("landuse", run_landuse_domain),
    ("soil", run_soil_domain),
    ("weather", run_weather_domain),
    ("streamflow", run_streamflow_domain),
)


class SWATPrepProject:
    """Orchestrates config loading, preprocessing, and writing."""

    def __init__(self, config: SWATPrepConfig) -> None:
        self.config = config

    @classmethod
    def from_config(cls, path: str | Path) -> SWATPrepProject:
        return cls(SWATPrepConfig.from_yaml(path))

    def build(self, only: str | None = None) -> PrepareResult:
        """Run the full preprocessing pipeline.

        Args:
            only: If set, run only this domain. Manifest is still written.

        Returns:
            PrepareResult with QA checks, output_dir, and manifest_path.
        """
        if only is not None and only not in _VALID_DOMAINS:
            raise ConfigError(
                f"Unknown domain '{only}'. Valid: {', '.join(_VALID_DOMAINS)}"
            )

        cfg = self.config
        output_dir = cfg.project.output_dir
        all_qa: list[QACheck] = []
        domains_run: list[str] = []
        domains_to_run = [only] if only else cfg.configured_domains()

        for name, runner in _DOMAIN_RUNNERS:
            if name in domains_to_run and runner(cfg, output_dir, all_qa):
                domains_run.append(name)

        manifest_path: Path | None = None
        if domains_run:
            from .writers.manifest import write_manifest

            manifest_path, _ = write_manifest(
                output_dir=output_dir,
                project_name=cfg.project.name,
                domains=domains_run,
                all_qa=all_qa,
            )
            all_qa.append(QACheck(
                name="manifest_written",
                status="pass",
                message=f"Manifest written to {manifest_path.name}",
            ))

        return PrepareResult(
            output_dir=output_dir,
            manifest_path=manifest_path,
            qa_checks=all_qa,
        )

    def validate(self) -> list[QACheck]:
        """Check config completeness and input file existence."""
        checks: list[QACheck] = []
        collect_domain_path_checks(self.config, checks, _check_path)
        return checks


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _check_path(path: Path, label: str, checks: list[QACheck]) -> None:
    if path.exists():
        checks.append(QACheck(name=f"file_exists:{label}", status="pass", message=str(path)))
    else:
        checks.append(QACheck(
            name=f"file_exists:{label}",
            status="fail",
            message=f"File not found: {path}",
            context={"path": str(path)},
        ))
