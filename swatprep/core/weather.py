"""WeatherPreprocessor: load, validate and compute WGN statistics.

Reference: Arnold, J.G. et al. (2012). SWAT: Model Use, Calibration, and Validation.
Transactions of the ASABE, 55(4), 1491-1508.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from ..config import WeatherConfig
from ..qa import QACheck
from ._weather_io import (
    _REQUIRED_STATION_COLS as _REQUIRED_STATION_COLS,
    _STATION_ALIASES as _STATION_ALIASES,
    _no_files_message as _no_files_message,
    load_daily_group,
    load_daily_unified,
    read_stations,
    station_column,
)
from ._wgn import (
    _MISSING as _MISSING,
    fill_climate_stats as _fill_climate_stats,
    fill_precip_stats as _fill_precip_stats,
    fill_temp_stats as _fill_temp_stats,
)

__all__ = [
    "station_column", "read_stations", "WeatherResult",
    "compute_wgn_stats", "WeatherPreprocessor",
]

@dataclass
class WeatherResult:
    """Output of WeatherPreprocessor.run()."""

    stations: pd.DataFrame          # id(index), name, lat, lon, elev (union of all)
    precip_stations: pd.DataFrame | None  # precip-specific station list
    temp_stations: pd.DataFrame | None    # temperature-specific station list
    daily: dict[str, pd.DataFrame]  # {variable: wide_df} — DatetimeIndex × station_id
    wgn_stats: pd.DataFrame         # station_id, month, TMPMX, TMPMN, …
    qa: list[QACheck] = field(default_factory=list)


def _get_station_series(daily, variable, sid) -> pd.Series | None:
    wide = daily.get(variable)
    return wide[sid] if wide is not None and sid in wide else None


def compute_wgn_stats(
    stations: pd.DataFrame,
    daily: dict[str, pd.DataFrame],
    qa: list[QACheck],
) -> pd.DataFrame:
    """Compute monthly statistics from daily columns, shared by raw converters.

    Follows Neitsch et al. (2011), SWAT Theoretical Documentation, Chapter 1.
    `stations` is accepted for pipeline interface symmetry but is not read.
    """
    station_ids = set()
    for variable in ("precip", "tmax"):
        wide = daily.get(variable)
        if wide is not None:
            station_ids.update(wide.columns)
    station_ids = sorted(station_ids)

    rows = []
    for sid in station_ids:
        p, tx, tn, solar, rhum, wind = (
            _get_station_series(daily, variable, sid)
            for variable in ("precip", "tmax", "tmin", "solar", "humidity", "wind")
        )
        for month in range(1, 13):
            row: dict = {"station_id": sid, "month": month}
            _fill_temp_stats(row, tx, tn, month)
            _fill_precip_stats(row, p, month)
            _fill_climate_stats(row, solar, rhum, wind, tx, tn, month)
            rows.append(row)

    qa.append(QACheck(
        name="wgn_computed",
        status="pass",
        message=f"WGN stats computed for {len(station_ids)} station(s) × 12 months",
    ))
    return pd.DataFrame(rows)


class WeatherPreprocessor:
    """Load station CSVs and compute WGN statistics from unified or split sources."""

    def __init__(self, cfg: WeatherConfig) -> None:
        self.cfg = cfg

    @property
    def _is_split(self) -> bool:
        return self.cfg.precip is not None or self.cfg.temp is not None

    def run(self) -> WeatherResult:
        qa: list[QACheck] = []
        if self._is_split:
            precip_stations, temp_stations, daily = self._load_split(qa)
            frames = [df for df in (precip_stations, temp_stations) if df is not None]
            all_stations = pd.concat(frames)
            all_stations = all_stations[~all_stations.index.duplicated(keep="first")]
        else:
            all_stations = self._load_stations(self.cfg.stations, qa)
            daily = self._load_daily_unified(all_stations, qa)
            precip_stations = all_stations
            temp_stations = all_stations

        wgn = compute_wgn_stats(all_stations, daily, qa)
        return WeatherResult(
            stations=all_stations,
            precip_stations=precip_stations,
            temp_stations=temp_stations,
            daily=daily,
            wgn_stats=wgn,
            qa=qa,
        )

    def _load_stations(
        self, path: Path, qa: list[QACheck], label: str = "",
    ) -> pd.DataFrame:
        tag = f" ({label})" if label else ""
        df = read_stations(path, label)
        qa.append(QACheck(
            name=f"stations_loaded{('_' + label) if label else ''}",
            status="pass",
            message=f"{len(df)} station(s) loaded from {path.name}{tag}",
        ))
        return df.set_index("id")

    def _load_split(
        self, qa: list[QACheck],
    ) -> tuple[pd.DataFrame | None, pd.DataFrame | None, dict[str, pd.DataFrame]]:
        cfg = self.cfg
        full_range = pd.date_range(cfg.start, cfg.end, freq="D")
        daily: dict[str, pd.DataFrame] = {}
        precip_stations: pd.DataFrame | None = None
        temp_stations: pd.DataFrame | None = None

        precip_vars = [v for v in cfg.variables if v == "precip"]
        temp_vars = [v for v in cfg.variables if v in ("tmax", "tmin")]
        if precip_vars:
            p_sta_path, p_data_dir = cfg.precip_source()
            p_pattern = cfg.precip.file_pattern if cfg.precip is not None else cfg.file_pattern
            precip_stations = self._load_stations(p_sta_path, qa, label="precip")
            daily.update(self._load_daily_group(
                precip_stations, p_data_dir, precip_vars, full_range, qa,
                label="precip", file_pattern=p_pattern,
            ))
        if temp_vars:
            t_sta_path, t_data_dir = cfg.temp_source()
            t_pattern = cfg.temp.file_pattern if cfg.temp is not None else cfg.file_pattern
            temp_stations = self._load_stations(t_sta_path, qa, label="temperature")
            daily.update(self._load_daily_group(
                temp_stations, t_data_dir, temp_vars, full_range, qa,
                label="temperature", file_pattern=t_pattern,
            ))
        return precip_stations, temp_stations, daily

    def _load_daily_group(
        self,
        stations: pd.DataFrame,
        data_dir: Path,
        variables: list[str],
        full_range: pd.DatetimeIndex,
        qa: list[QACheck],
        label: str = "",
        file_pattern: str = "{id}.csv",
    ) -> dict[str, pd.DataFrame]:
        return load_daily_group(
            self.cfg, stations, data_dir, variables, full_range, qa, label, file_pattern,
        )

    def _load_daily_unified(
        self, stations: pd.DataFrame, qa: list[QACheck],
    ) -> dict[str, pd.DataFrame]:
        return load_daily_unified(self.cfg, stations, qa)
