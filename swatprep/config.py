"""Pydantic v2 config schema for swatprep.

Load from YAML:
    cfg = SWATPrepConfig.from_yaml("config.yaml")

Paths in YAML are resolved relative to the config file's directory,
so the same config works regardless of the working directory at run time.
Existence checks happen in preprocessing, not here, so validate can
report all missing files at once.
"""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import BaseModel, Field, model_validator

from ._config_fill import FillCSVConfig, FillNetCDFConfig, WeatherFillConfig
from ._config_spatial import (
    ClipItemConfig,
    DEMConfig,
    LandUseConfig,
    ProjectConfig,
    SoilConfig,
    StreamflowConfig,
)
from ._config_weather import WeatherConfig, WeatherSourceConfig, WeatherUnitsConfig

__all__ = [
    "ProjectConfig",
    "DEMConfig",
    "ClipItemConfig",
    "LandUseConfig",
    "SoilConfig",
    "WeatherUnitsConfig",
    "WeatherSourceConfig",
    "FillCSVConfig",
    "FillNetCDFConfig",
    "WeatherFillConfig",
    "WeatherConfig",
    "StreamflowConfig",
    "SWATPrepConfig",
]


def _resolve_object_paths(
    obj: BaseModel | None, field_names: tuple[str, ...], base_dir: Path
) -> None:
    """Resolve each named path field on obj against base_dir when relative."""
    if obj is None:
        return
    for field_name in field_names:
        value = getattr(obj, field_name)
        if value is not None and not value.is_absolute():
            setattr(obj, field_name, base_dir / value)


class SWATPrepConfig(BaseModel):
    project: ProjectConfig = Field(
        description="Project settings: name, CRS, boundary and output folder.",
    )
    clip: list[ClipItemConfig] | None = Field(
        default=None,
        min_length=1,
        description="Extra rasters to crop to the boundary.",
    )
    dem: DEMConfig | None = Field(
        default=None,
        description="Digital elevation model.",
    )
    landuse: LandUseConfig | None = Field(
        default=None,
        description="Land-use raster and its lookup to SWAT codes.",
    )
    soil: SoilConfig | None = Field(
        default=None,
        description="Soil raster and soil parameter table.",
    )
    weather: WeatherConfig | None = Field(
        default=None,
        description="Daily weather station data and gap filling.",
    )
    streamflow: StreamflowConfig | None = Field(
        default=None,
        description="Observed discharge for calibration.",
    )

    @model_validator(mode="after")
    def clip_needs_boundary(self) -> SWATPrepConfig:
        if self.clip and self.project.boundary is None:
            raise ValueError("'clip' needs project.boundary to be set")
        return self

    @classmethod
    def from_yaml(cls, path: str | Path) -> SWATPrepConfig:
        """Load and validate config from a YAML file.

        All relative paths are resolved against the config file's directory.
        """
        config_path = Path(path).resolve()
        with open(config_path, encoding="utf-8") as f:
            data = yaml.safe_load(f)
        cfg = cls.model_validate(data)
        cfg._resolve_relative_paths(config_path.parent)
        return cfg

    def configured_domains(self) -> list[str]:
        """Return the list of optional domains that are configured."""
        return [
            name
            for name in ("clip", "dem", "landuse", "soil", "weather", "streamflow")
            if getattr(self, name) is not None
        ]

    def _resolve_relative_paths(self, base_dir: Path) -> None:
        """Resolve relative path fields to be absolute, anchored at base_dir."""
        sections = [
            (self.project, ("boundary", "output_dir")),
            (self.dem, ("path",)),
            (self.landuse, ("raster", "lookup")),
            (self.soil, ("raster", "table")),
            (self.weather, ("stations", "data_dir")),
            (self.streamflow, ("path",)),
        ]
        for section, field_names in sections:
            _resolve_object_paths(section, field_names, base_dir)

        for item in self.clip or []:
            _resolve_object_paths(item, ("src", "dst"), base_dir)

        if self.weather is None:
            return
        for sub_source in (self.weather.precip, self.weather.temp):
            _resolve_object_paths(sub_source, ("stations", "data_dir"), base_dir)

        fill = self.weather.fill
        if fill is not None:
            _resolve_object_paths(fill, ("output_dir",), base_dir)
            _resolve_object_paths(fill.csv, ("stations", "data_dir"), base_dir)
            _resolve_object_paths(fill.netcdf, ("path",), base_dir)
