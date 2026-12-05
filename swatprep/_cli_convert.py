"""`swatprep convert` CLI commands."""

from __future__ import annotations

import sys
from pathlib import Path

import click


@click.group()
def convert() -> None:
    """Convert raw data formats to swatprep-compatible CSV files."""


@convert.command("climate")
@click.argument("data_dir", type=click.Path(exists=True, path_type=Path))
@click.argument("out_dir", type=click.Path(path_type=Path))
@click.option("--suffix", default=".day", show_default=True, help="File suffix.")
@click.option(
    "--date-col", default="date", show_default=True,
    help="Name of the date column in source files.",
)
def convert_climate(data_dir: Path, out_dir: Path, suffix: str, date_col: str) -> None:
    """Merge per-variable .day files into per-station CSV files.

    Uses default default prefix mapping:
    R_STATION.day -> precip, Tx_STATION.day -> tmax, Tm_STATION.day -> tmin.

    DATA_DIR  Directory containing files like R_STATION.day, Tx_STATION.day ...
    OUT_DIR   Directory where per-station merged CSVs will be written.
    """
    from .converters import DayFilesConverter
    from .qa import failures, warnings

    converter = DayFilesConverter(
        data_dir=data_dir,
        out_dir=out_dir,
        prefixes=None,
        suffix=suffix,
        date_col=date_col,
    )
    result = converter.convert()

    warn_list = warnings(result.qa)
    fail_list = failures(result.qa)

    for c in result.qa:
        symbol = {"pass": "v", "warn": "!", "fail": "x"}[c.status]
        click.echo(f"  {symbol} {c.name}: {c.message}")

    click.echo(f"\nStations processed : {len(result.stations_found)}")
    click.echo(f"Files written      : {len(result.files_written)}")
    click.echo(f"Output dir         : {out_dir}")

    if warn_list:
        click.echo(f"Warnings: {len(warn_list)}")
    if fail_list:
        click.echo(f"Failed: {len(fail_list)} check(s).", err=True)
        sys.exit(1)


@convert.command("streamflow")
@click.argument("source", type=click.Path(exists=True, path_type=Path))
@click.argument("out_path", type=click.Path(path_type=Path))
@click.option(
    "--format", "input_format",
    type=click.Choice(["wide_yyyymmdd", "per_station"]),
    default="wide_yyyymmdd", show_default=True,
    help=(
        "Input format: wide_yyyymmdd for wide CSV with YYYYMMDD date column, "
        "per_station for directory of individual station CSVs."
    ),
)
@click.option(
    "--glob", "glob_pattern", default="Q_*.csv", show_default=True,
    help="Glob pattern for per_station mode.",
)
@click.option("--date-col", default="date", show_default=True)
@click.option("--value-col", default="flow", show_default=True,
              help="Name of flow column in output.")
@click.option("--src-value-col", default="discharge", show_default=True,
              help="Name of flow column in per-station source files.")
def convert_streamflow(
    source: Path,
    out_path: Path,
    input_format: str,
    glob_pattern: str,
    date_col: str,
    value_col: str,
    src_value_col: str,
) -> None:
    """Convert streamflow data to long-format CSV for swatprep.

    SOURCE    Wide-format CSV file OR directory of per-station CSVs.
    OUT_PATH  Path for the long-format output CSV.
    """
    from .converters import StreamflowConverter
    from .qa import failures, warnings

    converter = StreamflowConverter(
        source=source,
        input_format=input_format,
        glob_pattern=glob_pattern,
        date_col=date_col,
        value_col=value_col,
        src_value_col=src_value_col,
    )
    result = converter.convert(out_path=out_path)

    warn_list = warnings(result.qa)
    fail_list = failures(result.qa)

    for c in result.qa:
        symbol = {"pass": "v", "warn": "!", "fail": "x"}[c.status]
        click.echo(f"  {symbol} {c.name}: {c.message}")

    click.echo(f"\nStations : {result.n_stations}")
    click.echo(f"Days     : {result.n_days}")
    click.echo(f"Output   : {out_path}")

    if warn_list:
        click.echo(f"Warnings: {len(warn_list)}")
    if fail_list:
        click.echo(f"Failed: {len(fail_list)} check(s).", err=True)
        sys.exit(1)


@convert.command("weather")
@click.option("--pcp-master", type=click.Path(exists=True, path_type=Path), default=None,
              help="Master CSV for precipitation stations (ID,NAME,LAT,LONG,ELEV; any case).")
@click.option("--pcp-dir", type=click.Path(exists=True, path_type=Path), default=None,
              help="Directory containing raw precipitation station files.")
@click.option("--tmp-master", type=click.Path(exists=True, path_type=Path), default=None,
              help="Master CSV for temperature stations (ID,NAME,LAT,LONG,ELEV; any case).")
@click.option("--tmp-dir", type=click.Path(exists=True, path_type=Path), default=None,
              help="Directory containing raw temperature station files.")
@click.option("--target", "targets", multiple=True,
              type=click.Choice(["swat2012", "swat", "swatplus"]), default=("swat2012",),
              show_default=True,
              help="Output format to write: 'swat2012' (alias 'swat') or 'swatplus'. "
                   "Repeatable, e.g. --target swat2012 --target swatplus.")
@click.argument("out_dir", type=click.Path(path_type=Path))
def convert_weather(
    pcp_master: Path | None,
    pcp_dir: Path | None,
    tmp_master: Path | None,
    tmp_dir: Path | None,
    targets: tuple[str, ...],
    out_dir: Path,
) -> None:
    """Convert raw station weather files to SWAT2012 and/or SWAT+ format.

    Reads a precipitation group (--pcp-master + --pcp-dir) and/or a
    temperature group (--tmp-master + --tmp-dir) of raw per-station files,
    auto-detecting SWAT Classic style (YYYYMMDD header + one value per line)
    or CSV. At least one group must be given.

    Writes to OUT_DIR for each --target given. When more than one target is
    given, each is written to its own OUT_DIR/<target>/ subdirectory so the
    two formats' filenames don't collide.

    OUT_DIR   Directory where the converted weather files will be written.
    """
    from .converters.station_weather import StationWeatherConverter
    from .qa import failures, warnings

    # "swat" is an alias for "swat2012" -- same writer, same output.
    targets = tuple("swat2012" if t == "swat" else t for t in targets)

    converter = StationWeatherConverter(
        pcp_master=pcp_master, pcp_dir=pcp_dir,
        tmp_master=tmp_master, tmp_dir=tmp_dir,
    )
    result = converter.convert()

    for c in result.qa:
        symbol = {"pass": "v", "warn": "!", "fail": "x"}[c.status]
        click.echo(f"  {symbol} {c.name}: {c.message}")

    fail_list = failures(result.qa)
    if fail_list:
        click.echo(f"Failed: {len(fail_list)} check(s).", err=True)
        sys.exit(1)

    multi = len(targets) > 1
    written: list[Path] = []
    for target in targets:
        dest = out_dir / target if multi else out_dir
        if target == "swat2012":
            from .writers.weather import WeatherWriter
            written += WeatherWriter(result, dest).write()
        elif target == "swatplus":
            from .writers.weather_plus import SWATPlusWeatherWriter
            written += SWATPlusWeatherWriter(result, dest).write()

    click.echo(f"\nFiles written : {len(written)}")
    click.echo(f"Output dir    : {out_dir}")
    click.echo(f"Targets       : {', '.join(targets)}")

    warn_list = warnings(result.qa)
    if warn_list:
        click.echo(f"Warnings: {len(warn_list)}")
