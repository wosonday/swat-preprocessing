"""Click-based CLI for swatprep.

Entry point: swatprep (registered in pyproject.toml)

Commands:
    swatprep validate config.yaml
    swatprep build config.yaml [--only DOMAIN]
    swatprep inspect raster PATH
    swatprep inspect weather PATH
    swatprep convert climate DATA_DIR OUT_DIR
    swatprep convert streamflow SOURCE OUT_PATH
    swatprep convert weather [--pcp-master ... --pcp-dir ...] [--tmp-master ... --tmp-dir ...] OUT_DIR
    swatprep clip RASTER BOUNDARY OUT_PATH [--mask]
    swatprep fill weather --stations ... --data-dir ... --fill-stations ... --fill-data-dir ... OUT_DIR
"""

from __future__ import annotations

import sys
from pathlib import Path

import click
from pydantic import ValidationError

from ._cli_convert import convert
from ._cli_ops import clip, fill, inspect
from .errors import SWATPrepError


@click.group()
@click.version_option(package_name="swatprep")
def main() -> None:
    """swatprep -- Preprocess raw data for SWAT/SWAT+ workflows."""


main.add_command(convert)
main.add_command(inspect)
main.add_command(clip)
main.add_command(fill)


# ---------------------------------------------------------------------------
# validate
# ---------------------------------------------------------------------------


@main.command()
@click.argument("config", type=click.Path(exists=True, path_type=Path))
def validate(config: Path) -> None:
    """Validate config and input file existence without writing outputs."""
    try:
        from .api import SWATPrepProject
        from .config import SWATPrepConfig
        from .qa import failures, warnings

        cfg = SWATPrepConfig.from_yaml(config)
        project = SWATPrepProject(cfg)
        checks = project.validate()

        warn_list = warnings(checks)
        fail_list = failures(checks)

        for c in checks:
            symbol = {"pass": "v", "warn": "!", "fail": "x"}[c.status]
            click.echo(f"  {symbol} {c.name}: {c.message}")

        if warn_list:
            click.echo(f"\nWarnings: {len(warn_list)}")
        if fail_list:
            click.echo(f"\nFailed: {len(fail_list)} check(s).", err=True)
            sys.exit(1)

        domains = cfg.configured_domains()
        click.echo(
            f"\nConfig OK -- project '{cfg.project.name}', "
            f"domains: {', '.join(domains) or 'none configured'}"
        )

    except ValidationError as e:
        click.echo(f"Config schema error:\n{e}", err=True)
        sys.exit(1)
    except SWATPrepError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


# ---------------------------------------------------------------------------
# build
# ---------------------------------------------------------------------------

_DOMAINS = ("clip", "dem", "landuse", "soil", "weather", "streamflow")


@main.command()
@click.argument("config", type=click.Path(exists=True, path_type=Path))
@click.option(
    "--only",
    default=None,
    type=click.Choice(_DOMAINS),
    help="Run only one domain (useful for debugging).",
)
def build(config: Path, only: str | None) -> None:
    """Prepare input data and write SWAT-ready output package."""
    try:
        from .api import SWATPrepProject

        project = SWATPrepProject.from_config(config)
        result = project.build(only=only)

        if result.manifest_path:
            click.echo(f"Done  -> {result.output_dir}")
            click.echo(f"Manifest -> {result.manifest_path}")
        else:
            click.echo("No domains configured -- nothing to build.")

        if result.warning_count:
            click.echo(f"Warnings: {result.warning_count}")
        if not result.success:
            click.echo(f"Failed: {result.error_count} error(s).", err=True)
            sys.exit(1)

    except SWATPrepError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)
    except ValidationError as e:
        click.echo(f"Config schema error:\n{e}", err=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
