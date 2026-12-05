"""Station metadata and daily CSV loading for weather preprocessing."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from ..config import WeatherConfig
from ..errors import InputValidationError
from ..qa import QACheck

_REQUIRED_STATION_COLS = {"id", "name", "lat", "lon", "elev"}
# SWAT master headers are case-insensitive and accept LONG / ELEVATION.
_STATION_ALIASES = {"long": "lon", "longitude": "lon", "latitude": "lat", "elevation": "elev"}


def station_column(name: str) -> str:
    """Normalize a station header's case, surrounding spaces and aliases."""
    key = name.strip().lower()
    return _STATION_ALIASES.get(key, key)


def read_stations(path: Path, label: str = "") -> pd.DataFrame:
    """Read station metadata, retaining the id column for the caller."""
    tag = f" ({label})" if label else ""
    df = pd.read_csv(path, dtype=str, encoding="utf-8-sig", skipinitialspace=True)
    df.columns = [station_column(c) for c in df.columns]
    missing_cols = _REQUIRED_STATION_COLS - set(df.columns)
    if missing_cols:
        raise InputValidationError(
            f"stations.csv{tag} missing required columns: {', '.join(sorted(missing_cols))} "
            f"(found: {', '.join(df.columns)}). Headers may be in any case, e.g. id,name,lat,lon,elev "
            "or ID,NAME,LAT,LONG,ELEV."
        )
    for col in ("id", "name"):
        df[col] = df[col].str.strip()
    for col in ("lat", "lon", "elev"):
        values = pd.to_numeric(df[col].str.strip(), errors="coerce")
        bad = df.loc[values.isna() & df[col].notna(), "id"].tolist()
        if bad:
            raise InputValidationError(
                f"stations.csv{tag}: {col} is not a number for station(s) {', '.join(bad[:5])}")
        df[col] = values
    return df


def _no_files_message(data_dir, file_pattern: str, stations: pd.DataFrame, label: str) -> str:
    """Explain which station files were looked for."""
    first = stations.index[0]
    tried = file_pattern.format(id=first, name=stations.loc[first, "name"])
    by_name = file_pattern.replace("{id}", "{name}")
    hint = (f' If the files are named after the station name (e.g. "{stations.loc[first, "name"]}.csv"), '
            f'set weather.file_pattern: "{by_name}".') if "{id}" in file_pattern else ""
    return (f"No valid station data files found for {label}. For station id '{first}' swatprep looked for "
            f"'{tried}' in {data_dir} (file_pattern '{file_pattern}', {len(stations)} station(s) in the "
            f"stations table).{hint} Check weather.data_dir, the stations table and file_pattern.")


def _read_daily_csv(fpath, sid, variables, qa, label) -> pd.DataFrame | None:
    suffix = f"{label}:{sid}" if label else str(sid)
    if not fpath.exists():
        context = {"station": sid, "path": str(fpath)}
        if label is not None:
            context["group"] = label
        qa.append(QACheck(
            name=f"data_file:{suffix}",
            status="fail",
            message=f"Missing data file: {fpath.name}",
            context=context,
        ))
        return None
    df = pd.read_csv(fpath, parse_dates=["date"]).set_index("date").sort_index()
    missing_vars = set(variables) - set(df.columns)
    if missing_vars:
        qa.append(QACheck(
            name=f"variables:{suffix}",
            status="fail",
            message=f"{sid}.csv missing columns: {', '.join(sorted(missing_vars))}",
        ))
        return None
    return df


def _check_missing(df, sid, variables, missing_policy, qa) -> None:
    for var in variables:
        missing_pct = df[var].isna().mean() * 100
        if missing_pct > 0:
            status = "fail" if missing_policy == "fail" else "warn"
            qa.append(QACheck(
                name=f"missing:{sid}:{var}",
                status=status,
                message=f"{sid} {var}: {missing_pct:.1f}% missing in date range",
                context={"station": sid, "variable": var,
                         "missing_pct": round(missing_pct, 2)},
            ))


def _build_daily_frames(per_station, variables) -> dict[str, pd.DataFrame]:
    result = {}
    for var in variables:
        result[var] = pd.DataFrame(
            {sid: s[var] for sid, s in per_station.items() if var in s}
        )
    return result


def load_daily_group(
    cfg: WeatherConfig,
    stations: pd.DataFrame,
    data_dir: Path,
    variables: list[str],
    full_range: pd.DatetimeIndex,
    qa: list[QACheck],
    label: str | None = "",
    file_pattern: str = "{id}.csv",
) -> dict[str, pd.DataFrame]:
    """Load a variable group; None labels preserve unified-mode QA messages."""
    per_station: dict[str, dict[str, pd.Series]] = {}
    for sid in stations.index:
        fname = file_pattern.format(id=sid, name=stations.loc[sid, "name"])
        df = _read_daily_csv(data_dir / fname, sid, variables, qa, label)
        if df is None:
            continue
        df = df.reindex(full_range)
        _check_missing(df, sid, variables, cfg.missing_policy, qa)
        per_station[sid] = {var: df[var] for var in variables}

    if not per_station:
        raise InputValidationError(_no_files_message(
            data_dir, file_pattern, stations, label or "weather"))

    result = _build_daily_frames(per_station, variables)
    prefix = f"Daily data loaded ({label}): " if label is not None else "Daily data loaded: "
    qa.append(QACheck(
        name=f"daily_loaded{'_' + label if label else ''}",
        status="pass",
        message=(
            f"{prefix}{len(per_station)} station(s), "
            f"variables: {', '.join(variables)}, "
            f"{len(full_range)} days"
        ),
    ))
    return result


def load_daily_unified(
    cfg: WeatherConfig, stations: pd.DataFrame, qa: list[QACheck],
) -> dict[str, pd.DataFrame]:
    """Load all configured variables from the unified station CSV source."""
    return load_daily_group(
        cfg, stations, cfg.data_dir, cfg.variables,
        pd.date_range(cfg.start, cfg.end, freq="D"), qa,
        label=None, file_pattern=cfg.file_pattern,
    )
