"""Per-domain runners and validation helpers for :mod:`swatprep.api`."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from pathlib import Path

from .config import SWATPrepConfig
from .qa import QACheck, failures


def run_clip_domain(cfg: SWATPrepConfig, output_dir: Path, all_qa: list[QACheck]) -> bool:
    if cfg.clip is None:
        return False
    from .core.clip import ClipProcessor

    result = ClipProcessor(cfg.clip, cfg.project.boundary, cfg.project.crs,
                           cfg.project.overviews).run()
    all_qa.extend(result.qa)
    return True


def run_dem_domain(cfg: SWATPrepConfig, output_dir: Path, all_qa: list[QACheck]) -> bool:
    if cfg.dem is None:
        return False
    from .core.clip import clip_into_output
    from .core.dem import DEMPreprocessor
    from .writers.spatial import SpatialWriter

    boundary = clip_into_output(cfg.dem.path, cfg.dem.output_name, output_dir / "spatial",
                                cfg.project.boundary, cfg.dem.clip, all_qa,
                                cfg.project.crs, cfg.dem.resampling, cfg.dem.resolution,
                                cfg.project.overviews)
    result = DEMPreprocessor(cfg.dem, project_crs=cfg.project.crs, boundary=boundary).run()
    all_qa.extend(result.qa)

    if not failures(result.qa):
        spatial_out = output_dir / "spatial"
        written = SpatialWriter(result, spatial_out).write()
        all_qa.append(QACheck(
            name="dem_written",
            status="pass",
            message=f"{len(written)} spatial file(s) written to {spatial_out}",
        ))
    return True


def run_landuse_domain(cfg: SWATPrepConfig, output_dir: Path, all_qa: list[QACheck]) -> bool:
    if cfg.landuse is None:
        return False
    from .core.clip import clip_into_output
    from .core.landuse import LandUsePreprocessor
    from .writers.landuse import LandUseWriter

    lu = cfg.landuse
    boundary = clip_into_output(lu.raster, lu.output_name, output_dir / "landuse",
                                cfg.project.boundary, lu.clip, all_qa,
                                cfg.project.crs, "nearest", lu.resolution, cfg.project.overviews)
    result = LandUsePreprocessor(lu, boundary=boundary).run()
    all_qa.extend(result.qa)

    if not failures(result.qa):
        written = LandUseWriter(result, output_dir).write()
        all_qa.append(QACheck(
            name="landuse_written",
            status="pass",
            message=f"{len(written)} land-use file(s) written to {output_dir / 'landuse'}",
        ))
    return True


def run_soil_domain(cfg: SWATPrepConfig, output_dir: Path, all_qa: list[QACheck]) -> bool:
    if cfg.soil is None:
        return False
    from .core.clip import clip_into_output
    from .core.soil import SoilPreprocessor
    from .writers.soil import SoilWriter

    so = cfg.soil
    boundary = clip_into_output(so.raster, so.output_name, output_dir / "soil",
                                cfg.project.boundary, so.clip, all_qa,
                                cfg.project.crs, "nearest", so.resolution, cfg.project.overviews)
    result = SoilPreprocessor(so, boundary=boundary).run()
    all_qa.extend(result.qa)

    if not failures(result.qa):
        soil_out = output_dir / "soil"
        written = SoilWriter(result, soil_out, targets=cfg.project.targets).write()
        all_qa.append(QACheck(
            name="soil_written",
            status="pass",
            message=f"{len(written)} soil file(s) written to {soil_out}",
        ))
    return True


def run_weather_domain(cfg: SWATPrepConfig, output_dir: Path, all_qa: list[QACheck]) -> bool:
    if cfg.weather is None:
        return False
    from .core.weather import WeatherPreprocessor

    weather_cfg = cfg.weather
    if weather_cfg.fill is not None and weather_cfg.fill.run_in_build:
        from .fill_setup import fill_for_build

        weather_cfg = fill_for_build(weather_cfg, all_qa)
    result = WeatherPreprocessor(weather_cfg).run()
    all_qa.extend(result.qa)

    if failures(result.qa):
        all_qa.append(QACheck(
            name="weather_skipped",
            status="fail",
            message="Weather writing skipped due to processor errors.",
        ))
        return True

    weather_out = output_dir / "weather"
    targets = list(cfg.project.targets) or ["swatplus"]
    # When both models are requested, keep each format in its own
    # sub-directory so identically-named files don't collide.
    multi = len({"swatplus", "swat"} & set(targets)) > 1

    written: list[Path] = []
    for target in targets:
        dest = weather_out / target if multi else weather_out
        if target == "swatplus":
            from .writers.weather_plus import SWATPlusWeatherWriter
            written += SWATPlusWeatherWriter(result, dest).write()
        elif target == "swat":
            from .writers.weather import WeatherWriter
            written += WeatherWriter(result, dest).write()

    all_qa.append(QACheck(
        name="weather_written",
        status="pass",
        message=(
            f"{len(written)} weather file(s) written to {weather_out} "
            f"(targets: {', '.join(targets)})"
        ),
    ))
    return True


def run_streamflow_domain(cfg: SWATPrepConfig, output_dir: Path, all_qa: list[QACheck]) -> bool:
    if cfg.streamflow is None:
        return False
    from .core.streamflow import StreamflowPreprocessor
    from .writers.observations import ObservationWriter

    result = StreamflowPreprocessor(cfg.streamflow).run()
    all_qa.extend(result.qa)

    if not failures(result.qa):
        obs_out = output_dir / "observed"
        written = ObservationWriter(result, obs_out).write()
        all_qa.append(QACheck(
            name="streamflow_written",
            status="pass",
            message=f"{len(written)} observation file(s) written to {obs_out}",
        ))
    return True


def collect_domain_path_checks(
    cfg: SWATPrepConfig,
    checks: list[QACheck],
    check_path: Callable[[Path, str, list[QACheck]], None],
) -> None:
    """Run input path checks for every configured domain."""
    for path, label in _iter_project_paths(cfg):
        check_path(path, label, checks)
    for path, label in _iter_spatial_paths(cfg):
        check_path(path, label, checks)
    for path, label in _iter_weather_paths(cfg):
        check_path(path, label, checks)
    if cfg.streamflow:
        check_path(cfg.streamflow.path, "streamflow.path", checks)
    _mark_clip_created_paths(cfg, checks)


def _iter_project_paths(cfg: SWATPrepConfig) -> Iterator[tuple[Path, str]]:
    if cfg.project.boundary is not None:
        yield cfg.project.boundary, "project.boundary"
    for i, item in enumerate(cfg.clip or []):
        yield item.src, f"clip[{i}].src"


def _iter_spatial_paths(cfg: SWATPrepConfig) -> Iterator[tuple[Path, str]]:
    if cfg.dem:
        yield cfg.dem.path, "dem.path"
    if cfg.landuse:
        yield cfg.landuse.raster, "landuse.raster"
        yield cfg.landuse.lookup, "landuse.lookup"
    if cfg.soil:
        yield cfg.soil.raster, "soil.raster"
        yield cfg.soil.table, "soil.table"


def _iter_weather_paths(cfg: SWATPrepConfig) -> Iterator[tuple[Path, str]]:
    weather = cfg.weather
    if weather is None:
        return
    if weather.stations is not None:
        yield weather.stations, "weather.stations"
    if weather.data_dir is not None:
        yield weather.data_dir, "weather.data_dir"
    if weather.precip is not None:
        yield weather.precip.stations, "weather.precip.stations"
        yield weather.precip.data_dir, "weather.precip.data_dir"
    if weather.temp is not None:
        yield weather.temp.stations, "weather.temp.stations"
        yield weather.temp.data_dir, "weather.temp.data_dir"
    fill = weather.fill
    if fill is not None and fill.run_in_build and fill.netcdf is not None and fill.type == "netcdf":
        yield fill.netcdf.path, "weather.fill.netcdf.path"


def _mark_clip_created_paths(cfg: SWATPrepConfig, checks: list[QACheck]) -> None:
    made = {item.dst for item in cfg.clip or []}
    for check in checks:
        if check.status == "fail" and Path(check.context.get("path", "")) in made:
            check.status = "pass"
            check.message = f"{check.context['path']} (will be created by clip)"
