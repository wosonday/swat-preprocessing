"""Weather config models: units, per-variable sources and the main block."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Literal, cast

from pydantic import BaseModel, Field, model_validator

from ._config_fill import WeatherFillConfig


class WeatherUnitsConfig(BaseModel):
    precip: str = Field(
        default="mm",
        description="Unit of the precipitation values in the station files. Default `mm`.",
    )
    temperature: str = Field(
        default="degC",
        description="Unit of the temperature values in the station files. Default `degC`.",
    )


class WeatherSourceConfig(BaseModel):
    """Per-variable-group station source (optional override)."""
    stations: Path = Field(
        description=(
            "Station table of this source: columns id, name, lat, lon, elev in any case "
            "(ID,NAME,LAT,LONG,ELEV also works)."
        ),
    )
    data_dir: Path = Field(
        description="Folder with one CSV per station (columns date and the variables).",
    )
    file_pattern: str = Field(
        default="{id}.csv",
        description="Name of each station file: `{id}.csv` (default) or `{name}.csv` to match by station name.",
    )


class WeatherConfig(BaseModel):
    stations: Path | None = Field(
        default=None,
        description=(
            "Station table: columns id, name, lat, lon, elev in any case (ID,NAME,LAT,LONG,ELEV also works); "
            "a .txt is fine if it is CSV. Used for all variables unless a separate source is set."
        ),
    )
    data_dir: Path | None = Field(
        default=None,
        description=(
            "Folder with one CSV per station: a `date` column and one column per variable (precip, tmax, "
            "tmin, …)."
        ),
    )
    precip: WeatherSourceConfig | None = Field(
        default=None,
        description="A separate station network for precipitation (its own stations file and folder).",
    )
    temp: WeatherSourceConfig | None = Field(
        default=None,
        description="A separate station network for tmax / tmin.",
    )
    file_pattern: str = Field(
        default="{id}.csv",
        description="Name of each station file: `{id}.csv` (default) or `{name}.csv` to match by station name.",
    )
    format: Literal["csv"] = Field(
        default="csv",
        description="Format of the station files. Only `csv` for now.",
    )
    variables: list[ Literal["precip", "tmax", "tmin", "wind", "solar", "humidity"] ] = Field(
        default=["precip", "tmax", "tmin"],
        description="Variables to read and write. Default precip, tmax, tmin; wind, solar and humidity are optional.",
    )
    start: date = Field(
        description="First day of the period (YYYY-MM-DD). Days without data in the period count as missing.",
    )
    end: date = Field(
        description="Last day of the period (YYYY-MM-DD); on or after Start.",
    )
    units: WeatherUnitsConfig = Field(
        default_factory=WeatherUnitsConfig,
        description="Units of the values in the station files.",
    )
    missing_policy: Literal["fail", "warn"] = Field(
        default="fail",
        description=(
            "What Build does when a station has missing days: `fail` stops with an error, `warn` writes the "
            "files with -99 for the missing days. Fill the gaps first with Fill missing values."
        ),
    )
    fill: WeatherFillConfig | None = Field(
        default=None,
        description=(
            "Fill missing days from another source (station CSVs or a gridded NetCDF), bias-corrected per "
            "station."
        ),
    )

    @model_validator(mode="after")
    def validate_date_range(self) -> WeatherConfig:
        if self.end < self.start:
            raise ValueError("weather.end must be on or after weather.start")
        return self

    @model_validator(mode="after")
    def validate_sources(self) -> WeatherConfig:
        """Ensure at least one source is configured for each variable group."""
        has_default = self.stations is not None and self.data_dir is not None
        precip_vars = {"precip"} & set(self.variables)
        temp_vars = {"tmax", "tmin"} & set(self.variables)

        if precip_vars and not has_default and self.precip is None:
            raise ValueError(
                "Precip variables configured but no source: "
                "set weather.stations/data_dir or weather.precip.stations/data_dir"
            )
        if temp_vars and not has_default and self.temp is None:
            raise ValueError(
                "Temperature variables configured but no source: "
                "set weather.stations/data_dir or weather.temp.stations/data_dir"
            )
        return self

    def precip_source(self) -> tuple[Path, Path]:
        """Return (stations_path, data_dir) for precipitation."""
        if self.precip is not None:
            return self.precip.stations, self.precip.data_dir
        return cast(tuple[Path, Path], (self.stations, self.data_dir))

    def temp_source(self) -> tuple[Path, Path]:
        """Return (stations_path, data_dir) for temperature."""
        if self.temp is not None:
            return self.temp.stations, self.temp.data_dir
        return cast(tuple[Path, Path], (self.stations, self.data_dir))
