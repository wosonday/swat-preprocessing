"""Fill observed weather gaps from an external source using bias correction."""

from __future__ import annotations

from dataclasses import dataclass, field, replace

import pandas as pd

from ..config import WeatherConfig
from ..qa import QACheck
from ._weather_fill_math import (
    _RATIO_VARS as _RATIO_VARS,
    _correct_and_fill,
    _fill_ungauged,
    haversine_km,
)
from .fill_sources import CsvFillSource, FillSource
from .weather import WeatherPreprocessor

__all__ = [
    "WeatherFillResult", "WeatherGapFiller",
    "haversine_km", "_correct_and_fill", "_fill_ungauged",
]


@dataclass
class WeatherFillResult:
    """Output of WeatherGapFiller.run()."""

    stations: pd.DataFrame          # id(index), name, lat, lon, elev -- from the real source
    daily: dict[str, pd.DataFrame]  # {variable: filled wide_df} -- same shape as WeatherResult.daily
    report: pd.DataFrame            # station_id, variable, missing/fill counts, correction, status,
                                    # correction_from, distance_km (virtual stations only)
    qa: list[QACheck] = field(default_factory=list)


def _report_missing_source(obs, sid, var, qa) -> dict:
    n_missing = int(obs.isna().sum())
    if n_missing:
        qa.append(QACheck(
            name=f"weather_fill:{var}:{sid}:no_fill_source",
            status="warn",
            message=(
                f"{sid}: no fill source available for '{var}', "
                f"{n_missing} day(s) remain missing"
            ),
        ))
    return {
        "n_missing": n_missing, "n_filled": 0,
        "n_still_missing": n_missing, "n_overlap": 0,
        "correction_type": None, "correction_value": None,
        "status": "warn" if n_missing else "pass",
    }


def _get_confidence_message(sid, var, report) -> str:
    if report["n_overlap"] == 0:
        return f"{sid}: no overlap for '{var}', cannot compute correction"
    if report["correction_type"] is None:
        return (
            f"{sid}: cannot compute precip ratio for '{var}' "
            f"(fill-source mean is zero over overlap)"
        )
    if report["correction_type"] == "ratio" and report["correction_value"] == 0:
        return (
            f"{sid}: '{var}' fill applied with a zero correction factor -- "
            f"real station recorded no precipitation over the overlap period, "
            f"all filled days will be 0.0"
        )
    return (
        f"{sid}: low confidence for '{var}' -- "
        f"only {report['n_overlap']} overlap day(s)"
    )


class WeatherGapFiller:
    """Fill real weather data from a source corrected over observed overlap."""

    def __init__(
        self,
        real_cfg: WeatherConfig,
        fill_source: FillSource | WeatherConfig,
        min_overlap_days: int = 10,
        fill_ungauged: bool = False,
        correct_ungauged: bool = True,
        max_borrow_km: float = 50.0,
    ) -> None:
        if isinstance(fill_source, WeatherConfig):
            fill_source = CsvFillSource(fill_source)
        self.real_cfg = real_cfg
        self.fill_source = fill_source
        self.min_overlap_days = min_overlap_days
        self.fill_ungauged = fill_ungauged
        self.correct_ungauged = correct_ungauged
        self.max_borrow_km = max_borrow_km

    def run(self) -> WeatherFillResult:
        qa: list[QACheck] = []
        real_result = WeatherPreprocessor(self.real_cfg).run()
        fill_daily, fill_qa = self.fill_source.load(
            real_result.stations,
            next(iter(real_result.daily.values())).index,
            list(real_result.daily),
        )
        # A bad upstream station must not block filling the remaining stations.
        for check in [*real_result.qa, *fill_qa]:
            qa.append(replace(check, status="warn") if check.status == "fail" else check)

        filled_daily: dict[str, pd.DataFrame] = {}
        report_rows: list[dict] = []
        for var, obs_wide in real_result.daily.items():
            filled_daily[var], rows = self._fill_variable(
                var, obs_wide, fill_daily.get(var), real_result.stations, qa,
            )
            report_rows.extend(rows)

        qa.append(QACheck(
            name="weather_fill_done",
            status="pass",
            message=f"Gap-fill complete: {len(report_rows)} station x variable combination(s) processed",
        ))
        report = pd.DataFrame(report_rows)
        for col in ("correction_from", "distance_km"):
            if col not in report.columns:
                report[col] = None
        return WeatherFillResult(
            stations=real_result.stations, daily=filled_daily, report=report, qa=qa,
        )

    def _fill_variable(self, var, obs_wide, fill_wide, stations, qa):
        if self.fill_ungauged:
            absent = [sid for sid in stations.index if sid not in obs_wide.columns]
            obs_wide = obs_wide.reindex(columns=[*obs_wide.columns, *absent])
        filled_wide = obs_wide.copy()
        donors: dict[str, tuple[str, float]] = {}
        ungauged: list[str] = []
        rows: list[dict] = []
        for sid in obs_wide.columns:
            if self._is_virtual(obs_wide[sid], sid, fill_wide):
                ungauged.append(sid)
                continue
            report = self._fill_station_column(
                sid, var, obs_wide[sid], fill_wide, filled_wide, donors, qa,
            )
            rows.append({"station_id": sid, "variable": var, **report})

        # Borrow only after every gauged correction for this variable is known.
        for sid in ungauged:
            report = self._fill_virtual(
                sid, var, obs_wide, fill_wide, filled_wide, donors, stations, qa,
            )
            rows.append({"station_id": sid, "variable": var, **report})
        return filled_wide, rows

    def _is_virtual(self, obs, sid, fill_wide) -> bool:
        return (self.fill_ungauged and obs.notna().sum() == 0
                and fill_wide is not None and sid in fill_wide.columns)

    def _fill_station_column(self, sid, var, obs, fill_wide, filled_wide, donors, qa) -> dict:
        if fill_wide is None or sid not in fill_wide.columns:
            return _report_missing_source(obs, sid, var, qa)
        filled_series, report = _correct_and_fill(
            obs, fill_wide[sid], var, self.min_overlap_days,
        )
        filled_wide[sid] = filled_series
        if report["status"] == "pass" and report["correction_type"] is not None:
            donors[sid] = (report["correction_type"], report["correction_value"])
        if report["status"] == "warn":
            qa.append(QACheck(
                name=f"weather_fill:{var}:{sid}:low_confidence",
                status="warn",
                message=_get_confidence_message(sid, var, report),
            ))
        return report

    def _fill_virtual(self, sid, var, obs_wide, fill_wide, filled_wide, donors, stations, qa) -> dict:
        """Fill a station with no observed day; borrow the nearest donor's correction within range."""
        donor, distance = None, None
        if self.correct_ungauged and donors:
            here = stations.loc[sid]
            distance, donor = min(
                (haversine_km(here["lat"], here["lon"], stations.loc[d, "lat"], stations.loc[d, "lon"]), d)
                for d in donors
            )
            if distance > self.max_borrow_km:
                donor, distance = None, None
        series = fill_wide[sid].rename(var)
        filled, report = _fill_ungauged(obs_wide[sid], series, donors[donor] if donor else None)
        filled_wide[sid] = filled
        if donor:
            how = f"with the correction of station {donor} ({distance:.1f} km)"
        elif not self.correct_ungauged:
            how = "with raw source values (correction off)"
        else:
            how = f"with raw source values (no gauged station within {self.max_borrow_km:g} km)"
        qa.append(QACheck(
            name=f"weather_fill:{var}:{sid}:virtual_station", status="warn",
            message=f"{sid}: no observations for '{var}'; {report['n_filled']} day(s) filled from the source {how}",
        ))
        return {**report, "correction_from": donor, "distance_km": round(distance, 2) if donor else None}
