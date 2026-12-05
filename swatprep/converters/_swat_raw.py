"""Read raw SWAT Classic per-station weather files."""

from __future__ import annotations

from pathlib import Path

import pandas as pd


def is_swat_format(raw_file: Path) -> bool:
    """True if the file starts with an 8-digit YYYYMMDD date."""
    try:
        with raw_file.open(encoding="utf-8", errors="replace") as fh:
            first_line = fh.readline().strip()
        return len(first_line) == 8 and first_line.isdigit()
    except OSError:
        return False


def read_swat_pcp(raw_file: Path) -> pd.DataFrame:
    """SWAT Classic precip input: line 1 = YYYYMMDD, rest = one float per line."""
    lines = raw_file.read_text(encoding="utf-8", errors="replace").strip().splitlines()
    start_date = pd.to_datetime(lines[0].strip(), format="%Y%m%d")
    values = []
    for ln in lines[1:]:
        ln = ln.strip()
        if ln:
            try:
                values.append(float(ln))
            except ValueError:
                values.append(float("nan"))
    dates = pd.date_range(start=start_date, periods=len(values), freq="D")
    return pd.DataFrame({"date": dates, "precip": values})


def read_swat_tmp(raw_file: Path) -> pd.DataFrame:
    """SWAT Classic temp input: line 1 = YYYYMMDD, rest = "tmin,tmax" per line."""
    lines = raw_file.read_text(encoding="utf-8", errors="replace").strip().splitlines()
    start_date = pd.to_datetime(lines[0].strip(), format="%Y%m%d")
    tmax_vals: list[float] = []
    tmin_vals: list[float] = []
    for ln in lines[1:]:
        ln = ln.strip()
        if not ln:
            continue
        parts = ln.split(",")
        if len(parts) >= 2:
            try:
                tn, tx = float(parts[0].strip()), float(parts[1].strip())
            except ValueError:
                tn = tx = float("nan")
            tmin_vals.append(tn)
            tmax_vals.append(tx)
        else:
            tmax_vals.append(float("nan"))
            tmin_vals.append(float("nan"))
    n = min(len(tmax_vals), len(tmin_vals))
    dates = pd.date_range(start=start_date, periods=n, freq="D")
    return pd.DataFrame({"date": dates, "tmax": tmax_vals[:n], "tmin": tmin_vals[:n]})
