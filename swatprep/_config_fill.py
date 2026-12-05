"""Weather gap-filling config models (CSV and NetCDF sources)."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class FillCSVConfig(BaseModel):
    stations: Path = Field(
        description="Station table of the fill source (same columns as the observed stations).",
    )
    data_dir: Path = Field(
        description="Folder with one CSV per station of the fill source.",
    )
    file_pattern: str = Field(
        default="{id}.csv",
        description="Name of each fill-source file: `{id}.csv` (default) or `{name}.csv`.",
    )


class FillNetCDFConfig(BaseModel):
    path: Path = Field(
        description="Daily gridded NetCDF file. Example: `OBS.Vietnam.1980-2014.nc`.",
    )
    var_map: dict[str, str] = Field(
        description=(
            "Which variable of the NetCDF holds each swatprep variable. Example: precip → `pr`, tmax → "
            "`tasmax`, tmin → `tasmin`. List the names with `xarray.open_dataset(path)`."
        ),
    )
    lat_name: str = Field(
        default="auto",
        description="Name of the latitude axis in the NetCDF; `auto` finds lat / latitude / y.",
    )
    lon_name: str = Field(
        default="auto",
        description="Name of the longitude axis in the NetCDF; `auto` finds lon / longitude / x.",
    )
    time_name: str = Field(
        default="auto",
        description="Name of the time axis in the NetCDF; `auto` finds it.",
    )
    search_radius: int = Field(
        default=1,
        ge=0,
        le=5,
        description="If the nearest cell has no data, look this many cells around it (0–5). Default `1`.",
    )

    @model_validator(mode="after")
    def validate_var_map(self) -> FillNetCDFConfig:
        valid = {"precip", "tmax", "tmin", "wind", "solar", "humidity"}
        bad = set(self.var_map) - valid
        if not self.var_map or bad:
            raise ValueError(
                "weather.fill.netcdf.var_map must be non-empty with keys from "
                f"{sorted(valid)}; invalid: {sorted(bad)}"
                )
        return self


class WeatherFillConfig(BaseModel):
    type: Literal["csv", "netcdf"] = Field(
        default="csv",
        description=(
            "Source used to fill the gaps: `csv` (other stations' files) or `netcdf` (a daily grid; the "
            "nearest cell with data is used)."
        ),
    )
    output_dir: Path | None = Field(
        default=None,
        description=(
            "Folder for the filled station files, stations.csv and fill_report.csv. Must differ from Data "
            "folder. Example: `./filled`."
        ),
    )
    min_overlap_days: int = Field(
        default=10,
        ge=0,
        description=(
            "Days on which both the station and the fill source have values. Fewer than this: the gap is "
            "still filled but flagged low confidence. Default `10`."
        ),
    )
    run_in_build: bool = Field(
        default=False,
        description=(
            "Build fills the gaps first (into Output folder of Fill) and then builds the weather files from "
            "the filled data."
        ),
    )
    fill_ungauged: bool = Field(
        default=False,
        description=(
            "Also fill stations with no observed day at all (or no data file): every day comes from the fill "
            "source. Use it for virtual stations placed where there is no gauge."
        ),
    )
    correct_ungauged: bool = Field(
        default=True,
        description=(
            "For those stations, apply the bias correction of the nearest gauged station (same variable) "
            "within Max borrow distance; off, or no such station: raw fill-source values."
        ),
    )
    max_borrow_km: float = Field(
        default=50,
        gt=0,
        description=(
            "Largest distance (km) to the gauged station whose correction is borrowed. Default `50`."
        ),
    )
    csv: FillCSVConfig | None = Field(
        default=None,
        description="Station files used as the fill source.",
    )
    netcdf: FillNetCDFConfig | None = Field(
        default=None,
        description="Daily gridded NetCDF used as the fill source (precipitation in mm, temperature in degC).",
    )

    @model_validator(mode="after")
    def validate_block_matches_type(self) -> WeatherFillConfig:
        if getattr(self, self.type) is None:
            raise ValueError(
                f"weather.fill.type is '{self.type}' but the "
                f"weather.fill.{self.type} block is missing"
            )
        return self
