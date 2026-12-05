"""Bias correction and distance calculations for weather gap filling."""

from __future__ import annotations

import math

import pandas as pd

_RATIO_VARS = {"precip"}


def _correct_and_fill(
    obs: pd.Series, fill: pd.Series, var: str, min_overlap_days: int,
) -> tuple[pd.Series, dict]:
    """Bias-correct the fill source using overlap, preserving observed days."""
    n_missing = int(obs.isna().sum())
    report = {
        "n_missing": n_missing,
        "n_filled": 0,
        "n_still_missing": n_missing,
        "n_overlap": 0,
        "correction_type": None,
        "correction_value": None,
        "status": "pass",
    }

    if n_missing == 0:
        return obs.copy(), report

    overlap_mask = obs.notna() & fill.notna()
    n_overlap = int(overlap_mask.sum())
    report["n_overlap"] = n_overlap

    if n_overlap == 0:
        report["status"] = "warn"
        return obs.copy(), report

    if var in _RATIO_VARS:
        mean_fill = fill[overlap_mask].mean()
        if mean_fill <= 0:
            report["status"] = "warn"
            return obs.copy(), report
        correction_value = obs[overlap_mask].mean() / mean_fill
        correction_type = "ratio"
    else:
        correction_value = obs[overlap_mask].mean() - fill[overlap_mask].mean()
        correction_type = "offset"

    missing_mask = obs.isna() & fill.notna()
    if correction_type == "ratio":
        fill_values = (fill[missing_mask] * correction_value).clip(lower=0)
    else:
        fill_values = fill[missing_mask] + correction_value

    filled = obs.copy()
    filled.loc[fill_values.index] = fill_values

    n_filled = int(len(fill_values))
    report["n_filled"] = n_filled
    report["n_still_missing"] = n_missing - n_filled
    report["correction_type"] = correction_type
    report["correction_value"] = correction_value
    if n_overlap < min_overlap_days:
        report["status"] = "warn"
    if correction_type == "ratio" and correction_value == 0:
        report["status"] = "warn"

    return filled, report


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in km on a sphere of radius 6371.0088 km."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371.0088 * math.asin(math.sqrt(a))


def _fill_ungauged(obs: pd.Series, fill: pd.Series, correction: tuple[str, float] | None) -> tuple[pd.Series, dict]:
    """Fill an unobserved station with a borrowed correction or raw values."""
    n_missing = int(obs.isna().sum())
    kind, value = correction if correction else ("none", None)
    values = fill[fill.notna()]
    if kind == "ratio":
        values = values * value
    elif kind == "offset":
        values = values + value
    if kind in ("ratio", "none") and fill.name in _RATIO_VARS:
        values = values.clip(lower=0)
    filled = obs.copy()
    filled.loc[values.index] = values
    return filled, {
        "n_missing": n_missing, "n_filled": len(values), "n_still_missing": n_missing - len(values),
        "n_overlap": 0, "correction_type": kind, "correction_value": value, "status": "warn",
    }
