"""SWAT+ weather and weather-generator file formatting."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

_NODATA = -99.0

# (WGN column in WeatherResult.wgn_stats, weather-wgn.cli column header)
_WGN_COLUMN_MAP: list[tuple[str, str]] = [
    ("TMPMX", "tmp_max_ave"),
    ("TMPMN", "tmp_min_ave"),
    ("TMPSTDMX", "tmp_max_sd"),
    ("TMPSTDMN", "tmp_min_sd"),
    ("PCPMM", "pcp_ave"),
    ("PCPSTD", "pcp_sd"),
    ("PCPSKW", "pcp_skew"),
    ("PR_W1", "wet_dry"),
    ("PR_W2", "wet_wet"),
    ("PCPD", "pcp_days"),
    ("RAINHHMX", "pcp_hhr"),
    ("SOLARAV", "slr_ave"),
    ("DEWPT", "dew_ave"),
    ("WNDAV", "wnd_ave"),
]

_STA_VAR_KEYS = ["pcp", "tmp", "slr", "hmd", "wnd"]


def _station_meta(stations: pd.DataFrame, sid) -> tuple[str, float, float, float]:
    if sid in stations.index:
        meta = stations.loc[sid]
        name = str(meta["name"]) if "name" in meta else str(sid)
        return name, float(meta["lat"]), float(meta["lon"]), float(meta["elev"])
    return str(sid), 0.0, 0.0, 0.0


def _header_lines(
    filename: str, descr: str, ts: str,
    nbyr: int, lat: float, lon: float, elev: float,
) -> list[str]:
    return [
        f"{filename}: {descr} - file written by swatprep {ts}",
        "nbyr     tstep       lat       lon      elev",
        f"{nbyr:4d}{0:10d}{lat:10.3f}{lon:10.3f}{elev:10.3f}",
    ]


def _write_one_col(
    path: Path, filename: str, descr: str, ts: str,
    nbyr: int, lat: float, lon: float, elev: float,
    year_arr, doy_arr, values,
) -> None:
    lines = _header_lines(filename, descr, ts, nbyr, lat, lon, elev)
    lines.extend(
        f"{y:4d}{d:5d}{v:11.5f}  "
        for y, d, v in zip(year_arr, doy_arr, values, strict=False)
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _write_two_col(
    path: Path, filename: str, descr: str, ts: str,
    nbyr: int, lat: float, lon: float, elev: float,
    year_arr, doy_arr, primary, secondary,
) -> None:
    lines = _header_lines(filename, descr, ts, nbyr, lat, lon, elev)
    if secondary is None:
        lines.extend(
            f"{y:4d}{d:5d}{tx:11.5f} {_NODATA:11.5f}  "
            for y, d, tx in zip(year_arr, doy_arr, primary, strict=False)
        )
    else:
        lines.extend(
            f"{y:4d}{d:5d}{tx:11.5f} {tn:11.5f}  "
            for y, d, tx, tn in zip(year_arr, doy_arr, primary, secondary, strict=False)
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _build_editor_rows(wgn_stats, stations, wgn_names, nbyr):
    stations_rows, monthly_rows, onefile_rows = [], [], []
    for i, (sid, name) in enumerate(wgn_names.items(), start=1):
        _, lat, lon, elev = _station_meta(stations, sid)
        stations_rows.append({"id": i, "name": name, "lat": lat, "lon": lon, "elev": elev,
                              "rain_yrs": nbyr})
        rows = wgn_stats[wgn_stats["station_id"] == sid].sort_values("month")
        one = {"name": name, "lat": lat, "lon": lon, "elev": elev, "rain_yrs": nbyr}
        for _, r in rows.iterrows():
            m = int(r["month"])
            vals = {h: float(r[src]) for src, h in _WGN_COLUMN_MAP}
            monthly_rows.append({"id": len(monthly_rows) + 1, "wgn_id": i, "month": m, **vals})
            one.update({f"{h}{m}": v for h, v in vals.items()})
        onefile_rows.append(one)
    return stations_rows, monthly_rows, onefile_rows


def _write_wgn_editor_csv(
    out: Path, wgn_stats: pd.DataFrame, stations: pd.DataFrame, wgn_names: dict, nbyr: int,
) -> list[Path]:
    """Write SWAT+ Editor's two-file and 173-column one-file WGN CSV formats."""
    var_names = [h for _, h in _WGN_COLUMN_MAP]
    stations_rows, monthly_rows, onefile_rows = _build_editor_rows(
        wgn_stats, stations, wgn_names, nbyr,
    )
    mon_cols = ["id", "wgn_id", "month", *var_names]
    one_cols = ["name", "lat", "lon", "elev", "rain_yrs",
                *[f"{h}{m}" for m in range(1, 13) for h in var_names]]
    paths = []
    for fname, rows, cols in (
        ("swatplus_wgn_stations.csv", stations_rows, ["id", "name", "lat", "lon", "elev", "rain_yrs"]),
        ("swatplus_wgn_monthly.csv", monthly_rows, mon_cols),
        ("swatplus_wgn_onefile.csv", onefile_rows, one_cols),
    ):
        path = out / fname
        pd.DataFrame(rows, columns=cols).to_csv(path, index=False)
        paths.append(path)
    return paths


def _write_weather_wgn(
    out: Path,
    wgn_stats: pd.DataFrame,
    stations: pd.DataFrame,
    wgn_names: dict,
    nbyr: int,
    ts: str,
) -> Path:
    lines = [f"weather-wgn.cli: written by swatprep {ts}"]
    col_header = "".join(f"{h:>14}" for _, h in _WGN_COLUMN_MAP)
    for sid, name in wgn_names.items():
        _, lat, lon, elev = _station_meta(stations, sid)
        lines.append(f"{name:<24}{lat:14.5f}{lon:14.5f}{elev:14.5f}{nbyr:10d}")
        lines.append(col_header)
        rows = wgn_stats[wgn_stats["station_id"] == sid].sort_values("month")
        for _, row in rows.iterrows():
            lines.append("".join(f"{float(row[src]):14.5f}" for src, _ in _WGN_COLUMN_MAP))
    path = out / "weather-wgn.cli"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def _write_weather_sta(
    out: Path,
    station_files: dict,
    wgn_names: dict,
    ts: str,
) -> Path:
    header = "".join(f"{h:<27}" for h in ["name", "wgn", *_STA_VAR_KEYS]) + "".join(
        f"{h:<10}" for h in ["pet", "atmo_dep"]
    )
    lines = [f"weather-sta.cli: written by swatprep {ts}", header]
    for sid, name in wgn_names.items():
        files = station_files.get(sid, {})
        row_vars = [files.get(key, "sim") for key in _STA_VAR_KEYS]
        row = "".join(f"{v:<27}" for v in [name, name, *row_vars]) + "".join(
            f"{v:<10}" for v in ["null", "null"]
        )
        lines.append(row)
    path = out / "weather-sta.cli"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path
