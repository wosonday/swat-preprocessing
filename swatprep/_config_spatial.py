"""Spatial, land-use, soil and streamflow config models."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field


class ProjectConfig(BaseModel):
    name: str = Field(
        description="Project name, written to manifest.json and the QA report. Example: `MaDa_Basin_2026`.",
    )
    crs: str = Field(
        description=(
            "Target projected CRS for all spatial outputs (metres). Clipped rasters are reprojected to it. "
            "Example: `EPSG:32648` (WGS 84 / UTM 48N) or `EPSG:3405` (VN-2000 / UTM 48N)."
        ),
    )
    boundary: Path | None = Field(
        default=None,
        description=(
            "Basin outline (.shp, .gpkg, .geojson) with a CRS. When set, DEM, land use and soil are clipped "
            "to it; it may be in another CRS than the rasters."
        ),
    )
    output_dir: Path = Field(
        default=Path("./output"),
        description=(
            "Folder that receives every output (spatial/, landuse/, soil/, weather/, observed/, "
            "manifest.json). Relative paths are relative to the config file. Default `./output`."
        ),
    )
    targets: list[Literal["swatplus", "swat"]] = Field(
        default=["swatplus"],
        description=(
            "Model formats to write weather for: `swatplus` (SWAT+ .pcp/.tmp with .cli indexes) and/or `swat` "
            "(SWAT 2012 text files). With both, each gets its own sub-folder."
        ),
    )
    overviews: bool = Field(
        default=True,
        description=(
            "Add overviews (image pyramids) to the clipped rasters so the web app's map opens them quickly. "
            "Pixel values are unchanged; files grow by about a third (less for land use and soil)."
        ),
    )


class DEMConfig(BaseModel):
    path: Path = Field(
        description="Source DEM raster (GeoTIFF or ESRI grid). It may cover a much larger area than the basin.",
    )
    output_name: str = Field(
        default="dem_projected.tif",
        description=(
            "File name of the clipped DEM, written to `output/spatial/`. Default `dem_projected.tif`. "
            "Example: `dem_clip.tif`."
        ),
    )
    clip: bool = Field(
        default=True,
        description=(
            "Crop the DEM to project.boundary (needs a boundary). Off: keep the whole raster, only reproject "
            "it."
        ),
    )
    resampling: Literal["nearest", "bilinear", "cubic"] = Field(
        default="bilinear",
        description=(
            "How cell values are recomputed when the DEM is reprojected or resampled: `bilinear` (default, "
            "smooth) or `cubic`; `nearest` keeps the original values."
        ),
    )
    resolution: float | None = Field(
        default=None,
        gt=0,
        description=(
            "Output pixel size in project.crs units (metres). Empty = keep the source resolution. Example: "
            "`30`."
        ),
    )


class ClipItemConfig(BaseModel):
    """One raster to crop to project.boundary: read `src`, write `dst`."""
    src: Path = Field(
        description="Raster to crop to project.boundary (any raster not covered by DEM, land use or soil).",
    )
    dst: Path = Field(
        description=(
            "Where the cropped raster is written. Relative paths are relative to the config file. Example: "
            "`./output/extra/ndvi_clip.tif`."
        ),
    )
    mask: bool = Field(
        default=False,
        description=(
            "Also set the pixels outside the boundary polygons to NoData. Off: crop to the boundary's "
            "bounding box only."
        ),
    )
    resampling: Literal["nearest", "bilinear", "cubic"] = Field(
        default="nearest",
        description=(
            "How cell values are recomputed when reprojected: `nearest` (default, keeps classes), `bilinear` "
            "or `cubic` for continuous values."
        ),
    )
    resolution: float | None = Field(
        default=None,
        gt=0,
        description="Output pixel size in project.crs units. Empty = keep the source resolution.",
    )


class LandUseConfig(BaseModel):
    raster: Path = Field(
        description="Land-use raster with integer class codes (for example ESA WorldCover).",
    )
    lookup: Path = Field(
        description="CSV that maps each raster code to a SWAT land-use code; its column names are set below.",
    )
    source_code_col: str = Field(
        default="code",
        description="Column of the lookup CSV with the raster codes. Default `code`. Example: `LANDUSE_ID`.",
    )
    swat_code_col: str = Field(
        default="swat_code",
        description="Column of the lookup CSV with the 4-letter SWAT codes (AGRL, FRST, …). Default `swat_code`.",
    )
    swat_name_col: str = Field(
        default="swat_name",
        description=(
            "Column of the lookup CSV with the class names shown in reports and on the map. Default "
            "`swat_name`; the code column may be reused."
        ),
    )
    output_name: str = Field(
        default="landuse_clip.tif",
        description=(
            "File name of the clipped land-use raster, written to `output/landuse/`. Default "
            "`landuse_clip.tif`."
        ),
    )
    clip: bool = Field(
        default=True,
        description="Crop to project.boundary and keep only the classes found in the basin.",
    )
    output_lookup: bool = Field(
        default=True,
        description="Write `landuse/landuse_vlookup.csv` (LANDUSE_ID, SWAT_CODE) for QSWAT / QSWAT+.",
    )
    resolution: float | None = Field(
        default=None,
        gt=0,
        description="Output pixel size in project.crs units. Empty = keep the source resolution.",
    )


class SoilConfig(BaseModel):
    raster: Path = Field(
        description="Soil raster with integer soil ids (for example HWSD `hdr.adf`).",
    )
    table: Path = Field(
        description="CSV or SQLite with the physical parameters of each soil.",
    )
    soil_key_col: str = Field(
        default="soil_id",
        description="Column of the soil table that matches the raster values. Default `soil_id`. Example: `SOIL_ID`.",
    )
    output_usersoil: bool = Field(
        default=True,
        description="Write `soil/usersoil.csv` for the soils present in the basin.",
    )
    # "swat": usersoil.csv in the 152-column SWAT+ layout (SWAT+ Editor example); "raw": input table as is
    usersoil_format: Literal["swat", "raw"] = Field(
        default="swat",
        description="`swat`: the 152-column SWAT+ usersoil layout; `raw`: the input table as is.",
    )
    output_name: str = Field(
        default="soil_clip.tif",
        description="File name of the clipped soil raster, written to `output/soil/`. Default `soil_clip.tif`.",
    )
    clip: bool = Field(
        default=True,
        description="Crop to project.boundary and keep only the soils found in the basin.",
    )
    output_lookup: bool = Field(
        default=True,
        description=(
            "Write `soil/soil_vlookup.csv` (key column SOIL_ID for SWAT+, SEQN for SWAT 2012, and SNAM) for "
            "QSWAT / QSWAT+."
        ),
    )
    resolution: float | None = Field(
        default=None,
        gt=0,
        description="Output pixel size in project.crs units. Empty = keep the source resolution.",
    )


class StreamflowConfig(BaseModel):
    path: Path = Field(
        description=(
            "Observed discharge: one long CSV (format long), or one station file / a folder of station files "
            "(format per_station)."
        ),
    )
    # long: one file, a row per day and station. per_station: each file is one station
    # (columns date + one flow column); the station id is the file name without extension.
    format: Literal["long", "per_station"] = Field(
        default="long",
        description=(
            "`long`: one file with a row per day and station; `per_station`: each file is one station (date + "
            "discharge), its id is the file name."
        ),
    )
    glob: str = Field(
        default="Q_*.csv",
        description="per_station with a folder: which files to read. Default `Q_*.csv`.",
    )
    stations: list[str] | None = Field(
        default=None,
        description="Keep only these station ids (comma-separated). Empty = all stations found.",
    )
    date_col: str = Field(
        default="date",
        description="Date column. Default `date`.",
    )
    station_id_col: str = Field(
        default="station_id",
        description="Station id column (format long). Default `station_id`.",
    )
    value_col: str = Field(
        default="flow",
        description=(
            "Discharge column. Default `flow`; per_station files with a single value column are read "
            "automatically."
        ),
    )
    units: Literal["m3s", "mm"] = Field(
        default="m3s",
        description="Unit of the discharge values: `m3s` (m³/s) or `mm` (runoff depth).",
    )
