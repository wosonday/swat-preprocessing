"""Write SWAT+ daily weather, linking registries and Editor WGN CSV files.

Daily rows include year and day-of-year with two trailing spaces. Station
registries reference each written variable's stem, or "sim" when absent;
pet and atmo_dep remain "null". WGN output includes weather-wgn.cli, the
Editor's two-file/one-file CSV imports and the internal wgn.csv summary.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import pandas as pd

from ..core.weather import WeatherResult
from ._weather_plus_fmt import (
    _NODATA,
    _STA_VAR_KEYS as _STA_VAR_KEYS,
    _WGN_COLUMN_MAP as _WGN_COLUMN_MAP,
    _header_lines as _header_lines,
    _station_meta,
    _write_one_col,
    _write_two_col,
    _write_weather_sta,
    _write_weather_wgn,
    _write_wgn_editor_csv,
)


@dataclass(frozen=True)
class _Spec:
    key: str                 # primary daily-variable key in WeatherResult.daily
    ext: str                 # output file extension
    cli: str                 # .cli index filename
    descr: str               # data-file header description
    cli_desc: str            # .cli header description
    second: str | None = None  # secondary key for two-column files (tmin)


# Ordered so pcp/tmp lead, matching SWAT+ Editor conventions.
_SPECS: list[_Spec] = [
    _Spec("precip",   ".pcp", "pcp.cli", "Precipitation data",     "Precipitation file names"),
    _Spec("tmax",     ".tmp", "tmp.cli", "Temperature data",       "Temperature file names", second="tmin"),
    _Spec("humidity", ".hmd", "hmd.cli", "Relative humidity data", "Relative humidity file names"),
    _Spec("solar",    ".slr", "slr.cli", "Solar radiation data",   "Solar radiation file names"),
    _Spec("wind",     ".wnd", "wnd.cli", "Wind speed data",        "Wind speed file names"),
]


class SWATPlusWeatherWriter:
    """Write SWAT+ daily weather files (+ .cli indexes) from a WeatherResult."""

    def __init__(self, result: WeatherResult, output_dir: Path) -> None:
        self.result = result
        self.output_dir = output_dir

    def write(self) -> list[Path]:
        out = self.output_dir
        out.mkdir(parents=True, exist_ok=True)
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        written: list[Path] = []
        cli_registry: dict[str, list[str]] = {}
        station_files: dict[object, dict[str, str]] = {}
        global_nbyr = 0
        for spec in _SPECS:
            paths, filenames, nbyr = self._write_variable_files(spec, ts, station_files)
            written.extend(paths)
            cli_registry[spec.cli] = filenames
            global_nbyr = max(global_nbyr, nbyr)
        written.extend(self._write_cli_registries(cli_registry, station_files, global_nbyr, ts))
        sta_path = out / "stations.csv"
        self.result.stations.reset_index().to_csv(sta_path, index=False)
        written.append(sta_path)
        return written

    def _write_variable_files(self, spec, ts, station_files) -> tuple[list[Path], list[str], int]:
        daily = self.result.daily
        frame = daily.get(spec.key)
        if frame is None or frame.empty:
            return [], [], 0
        second_frame = daily.get(spec.second) if spec.second else None
        idx = frame.index
        year_arr = idx.year.to_numpy()
        doy_arr = idx.day_of_year.to_numpy()
        nbyr = int(idx.year.max() - idx.year.min() + 1)
        # Uniqueness is scoped per variable, not across file extensions.
        used_stems: set[str] = set()
        written: list[Path] = []
        filenames: list[str] = []
        for sid in frame.columns:
            name, lat, lon, elev = self._station_meta(self.result.stations, sid)
            stem = self._unique_stem(name, sid, used_stems)
            filename = f"{stem}{spec.ext}"
            fpath = self.output_dir / filename
            primary = frame[sid].fillna(_NODATA).to_numpy()
            if spec.second is not None:
                if second_frame is not None and sid in second_frame.columns:
                    secondary = second_frame[sid].fillna(_NODATA).to_numpy()
                else:
                    secondary = None
                _write_two_col(
                    fpath, filename, spec.descr, ts, nbyr, lat, lon, elev,
                    year_arr, doy_arr, primary, secondary,
                )
            else:
                _write_one_col(
                    fpath, filename, spec.descr, ts, nbyr, lat, lon, elev,
                    year_arr, doy_arr, primary,
                )
            written.append(fpath)
            filenames.append(filename)
            station_files.setdefault(sid, {})[spec.ext[1:]] = stem
        return written, filenames, nbyr

    def _write_cli_registries(self, cli_registry, station_files, global_nbyr, ts) -> list[Path]:
        out = self.output_dir
        written: list[Path] = []
        for spec in _SPECS:
            filenames = cli_registry[spec.cli]
            if not filenames:
                continue
            lines = [
                f"{spec.cli}: {spec.cli_desc} - file written by swatprep {ts}",
                "filename",
                *filenames,
            ]
            cli_path = out / spec.cli
            cli_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            written.append(cli_path)

        if not self.result.wgn_stats.empty:
            stations = self.result.stations
            sids = sorted(self.result.wgn_stats["station_id"].unique())
            wgn_names = self._assign_wgn_names(stations, sids)
            written.append(_write_weather_wgn(out, self.result.wgn_stats, stations, wgn_names, global_nbyr, ts))
            written.append(_write_weather_sta(out, station_files, wgn_names, ts))
            written.extend(_write_wgn_editor_csv(out, self.result.wgn_stats, stations, wgn_names, global_nbyr))
            wgn_path = out / "wgn.csv"
            self.result.wgn_stats.to_csv(wgn_path, index=False)
            written.append(wgn_path)
        return written

    _station_meta = staticmethod(_station_meta)

    @staticmethod
    def _unique_stem(name: str, sid, used: set[str]) -> str:
        """Derive a collision-free file stem (station names are not unique)."""
        stem = name
        if stem in used:
            stem = f"{name}_{sid}"
        used.add(stem)
        return stem

    @classmethod
    def _assign_wgn_names(cls, stations: pd.DataFrame, sids: list) -> dict:
        """Assign consistent WGN names for the station and WGN registries."""
        used: set[str] = set()
        names: dict = {}
        for sid in sids:
            name, *_ = cls._station_meta(stations, sid)
            names[sid] = cls._unique_stem(name, sid, used)
        return names
