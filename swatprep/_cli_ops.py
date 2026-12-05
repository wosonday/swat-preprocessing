"""`swatprep inspect`, `swatprep clip`, and `swatprep fill` CLI commands."""

from __future__ import annotations

import sys
from pathlib import Path

import click
from pydantic import ValidationError

from .errors import SWATPrepError


@click.command()
@click.argument("kind", type=click.Choice(["raster", "weather"]))
@click.argument("path", type=click.Path(exists=True, path_type=Path))
def inspect(kind: str, path: Path) -> None:
    """Inspect a raw input file and print a summary."""
    if kind == "raster":
        _inspect_raster(path)
    elif kind == "weather":
        _inspect_weather(path)


def _inspect_raster(path: Path) -> None:
    try:
        import rasterio
    except ImportError:
        click.echo("Install swatprep[geo] to inspect rasters.", err=True)
        sys.exit(1)

    with rasterio.open(path) as ds:
        click.echo(f"File   : {path}")
        click.echo(f"Driver : {ds.driver}")
        click.echo(f"CRS    : {ds.crs}")
        click.echo(f"Bounds : {ds.bounds}")
        click.echo(f"Shape  : {ds.height} rows x {ds.width} cols x {ds.count} band(s)")
        click.echo(f"Res    : {ds.res}")
        click.echo(f"NoData : {ds.nodata}")
        click.echo(f"Dtype  : {ds.dtypes[0]}")


def _inspect_weather(path: Path) -> None:
    import pandas as pd

    df = pd.read_csv(path, nrows=5)
    click.echo(f"File   : {path}")
    click.echo(f"Columns: {list(df.columns)}")
    click.echo(f"Preview:\n{df.to_string(index=False)}")


@click.command()
@click.argument("raster", type=click.Path(exists=True, dir_okay=False, path_type=Path))
@click.argument("boundary", type=click.Path(exists=True, path_type=Path))
@click.argument("out_path", type=click.Path(dir_okay=False, path_type=Path))
@click.option("--mask", is_flag=True,
              help="Also set pixels outside the boundary polygons to NoData (default: bbox crop only).")
@click.option("--crs", "dst_crs", default=None,
              help="Reproject the output to this CRS (e.g. EPSG:32648). Default: keep the raster CRS.")
@click.option("--resampling", type=click.Choice(["nearest", "bilinear", "cubic"]), default="nearest",
              show_default=True, help="Resampling when --crs/--resolution change the grid "
              "(nearest for class codes, bilinear/cubic for a DEM).")
@click.option("--resolution", type=click.FloatRange(min=0, min_open=True), default=None,
              help="Output pixel size in the output CRS units (default: GDAL's choice).")
@click.option("--overviews/--no-overviews", default=True, show_default=True,
              help="Add overviews (image pyramids) and statistics so map viewers open the output quickly.")
def clip(raster: Path, boundary: Path, out_path: Path, mask: bool, dst_crs, resampling, resolution,
         overviews: bool) -> None:
    """Crop RASTER to the extent of BOUNDARY and write the GeoTIFF OUT_PATH.

    Reads only the needed window strip by strip, so huge rasters are fine.
    With --crs the raster is also reprojected (only the cropped window is computed).
    """
    try:
        from .utils.raster import add_overviews, clip_raster, store_stats

        clip_raster(raster, out_path, boundary, mask=mask, dst_crs=dst_crs,
                    resampling=resampling, resolution=resolution)
        if overviews:
            import rasterio

            with rasterio.open(out_path) as ds:
                categorical = ds.dtypes[0].startswith(("int", "uint")) and resampling == "nearest"
            store_stats(out_path, categorical)
            add_overviews(out_path, categorical)
    except ImportError:
        click.echo("Install swatprep[geo] to clip rasters.", err=True)
        sys.exit(1)
    except SWATPrepError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)
    click.echo(f"Clipped raster written: {out_path}")


@click.group()
def fill() -> None:
    """Fill gaps in observed data using an external bias-corrected source."""


@fill.command("weather")
@click.option("--config", "config", type=click.Path(exists=True, path_type=Path), default=None,
              help="YAML config: reads the weather block and weather.fill (flags override it).")
@click.option("--stations", type=click.Path(exists=True, path_type=Path), default=None,
              help="Station metadata CSV for the real (observed) data (id,name,lat,lon,elev).")
@click.option("--data-dir", type=click.Path(exists=True, path_type=Path), default=None,
              help="Directory of real per-station daily CSVs.")
@click.option("--file-pattern", default=None, help="Real station filename pattern [{id}.csv].")
@click.option("--fill-source-type", type=click.Choice(["csv", "netcdf"]), default=None,
              help="Fill source kind [csv].")
@click.option("--fill-stations", type=click.Path(exists=True, path_type=Path), default=None,
              help="(csv) Station metadata CSV of the fill source (same station ids).")
@click.option("--fill-data-dir", type=click.Path(exists=True, path_type=Path), default=None,
              help="(csv) Directory of fill-source per-station daily CSVs.")
@click.option("--fill-file-pattern", default=None, help="(csv) Fill filename pattern [{id}.csv].")
@click.option("--fill-netcdf", type=click.Path(exists=True, path_type=Path), default=None,
              help="(netcdf) Daily gridded NetCDF in mm / degC; value of the nearest cell is used.")
@click.option("--fill-var-map", default=None,
              help="(netcdf) swatprep=ncvar pairs, e.g. precip=pr,tmax=tasmax,tmin=tasmin.")
@click.option("--fill-lat-name", default=None, help="(netcdf) Latitude axis name [auto].")
@click.option("--fill-lon-name", default=None, help="(netcdf) Longitude axis name [auto].")
@click.option("--fill-time-name", default=None, help="(netcdf) Time axis name [auto].")
@click.option("--fill-search-radius", type=click.IntRange(0, 5), default=None,
              help="(netcdf) If the nearest cell has no data, search this many cells around [1].")
@click.option("--variables", default=None,
              help="Comma-separated list from: precip,tmax,tmin,wind,solar,humidity "
                   "[precip,tmax,tmin].")
@click.option("--start", default=None, help="ISO start date (YYYY-MM-DD).")
@click.option("--end", default=None, help="ISO end date (YYYY-MM-DD).")
@click.option("--min-overlap-days", default=None, type=int,
              help="Minimum overlapping days needed to trust a bias correction [10].")
@click.option("--fill-ungauged/--no-fill-ungauged", "fill_ungauged", default=None,
              help="Also fill stations with no observed day (virtual stations) entirely from the source [off].")
@click.option("--correct-ungauged/--no-correct-ungauged", "correct_ungauged", default=None,
              help="Correct those stations with the nearest gauged station's correction [on].")
@click.option("--max-borrow-km", type=click.FloatRange(min=0, min_open=True), default=None,
              help="Largest distance (km) to the gauged station whose correction is borrowed [50].")
@click.argument("out_dir", type=click.Path(path_type=Path), required=False)
def fill_weather(out_dir: Path | None, **options) -> None:
    """Fill missing days in observed weather station data from an external
    bias-corrected source (CSV or NetCDF), writing swatprep-ready CSVs.

    OUT_DIR   Where filled CSVs + fill_report.csv are written (or set
              weather.fill.output_dir in the YAML given by --config).
    """
    try:
        from .core.weather_fill import WeatherGapFiller
        from .fill_setup import resolve_fill_inputs
        from .qa import failures, warnings
        from .writers.weather_fill import WeatherFillWriter

        inputs = resolve_fill_inputs({**options, "out_dir": out_dir})
        result = WeatherGapFiller(inputs.real_cfg, inputs.fill_source, **inputs.filler_options()).run()

        for c in result.qa:
            symbol = {"pass": "v", "warn": "!", "fail": "x"}[c.status]
            click.echo(f"  {symbol} {c.name}: {c.message}")

        fail_list = failures(result.qa)
        if fail_list:
            click.echo(f"Failed: {len(fail_list)} check(s).", err=True)
            sys.exit(1)

        written = WeatherFillWriter(result, inputs.out_dir).write()

        click.echo(f"\nFiles written : {len(written)}")
        click.echo(f"Output dir    : {inputs.out_dir}")

        warn_list = warnings(result.qa)
        if warn_list:
            click.echo(f"Warnings: {len(warn_list)}")

    except ValidationError as e:
        click.echo(f"Config schema error:\n{e}", err=True)
        sys.exit(1)
    except SWATPrepError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)
