"""Streaming raster statistics and stored GeoTIFF summaries."""

from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np

__all__ = [
    "CLASS_COUNTS_TAG", "OVERVIEW_MIN_SIZE", "iter_strips", "gdal_env", "_valid",
    "masked_stats", "class_counts", "unique_codes", "band_statistics",
    "store_stats", "overview_factors", "add_overviews",
]


def iter_strips(ds, max_pixels: int = 16_000_000, window=None):
    """Yield row strips covering the raster or window with bounded memory."""
    from rasterio.windows import Window

    w = window or Window(0, 0, ds.width, ds.height)
    width, height = int(w.width), int(w.height)
    rows = max(1, max_pixels // width)
    for row in range(0, height, rows):
        yield Window(int(w.col_off), int(w.row_off) + row, width, min(rows, height - row))


def gdal_env(**options):
    """Use every CPU for GDAL unless the user sets GDAL_NUM_THREADS."""
    import rasterio

    return rasterio.Env(GDAL_NUM_THREADS=os.environ.get("GDAL_NUM_THREADS") or "ALL_CPUS", **options)


def _valid(ds, data: np.ndarray, band: int = 1) -> np.ndarray:
    """Flatten valid values, removing NoData and NaN without a masked array."""
    data = data.ravel()
    keep = None
    nodata = ds.nodatavals[band - 1]
    if nodata is not None and not np.isnan(nodata):
        keep = data != nodata
    if data.dtype.kind == "f":
        finite = ~np.isnan(data)
        keep = finite if keep is None else keep & finite
    return data if keep is None else data[keep]


def masked_stats(ds, band: int = 1, max_pixels: int = 16_000_000, window=None):
    """Stream (min, max, mean, n_valid) of non-NoData, non-NaN pixels."""
    vmin, vmax, total, count = np.inf, -np.inf, 0.0, 0
    for win in iter_strips(ds, max_pixels, window):
        data = _valid(ds, ds.read(band, window=win), band)
        if data.size:
            vmin = min(vmin, float(data.min()))
            vmax = max(vmax, float(data.max()))
            total += float(data.sum(dtype="float64"))
            count += int(data.size)
    return (vmin, vmax, total / count, count) if count else (None, None, None, 0)


_BINCOUNT_SPAN = 1 << 20  # Count integer codes spanning at most ~1 million values.


def class_counts(ds, band: int = 1, max_pixels: int = 16_000_000, window=None) -> dict:
    """Stream exact class counts using bincount for compact integer codes."""
    counts: dict = {}
    for win in iter_strips(ds, max_pixels, window):
        data = _valid(ds, ds.read(band, window=win), band)
        if not data.size:
            continue
        lo, hi = (int(data.min()), int(data.max())) if data.dtype.kind in "iu" else (0, _BINCOUNT_SPAN)
        if hi - lo < _BINCOUNT_SPAN:
            # Promote before subtracting to avoid overflow in signed small integer types.
            found = np.bincount(data if lo == 0 and data.dtype.kind == "u" else data.astype(np.int64) - lo)
            codes = np.flatnonzero(found)
            pairs = zip((codes + lo).tolist(), found[codes].tolist(), strict=False)
        else:
            values, found = np.unique(data, return_counts=True)
            pairs = zip(values.tolist(), found.tolist(), strict=False)
        for code, n in pairs:
            counts[code] = counts.get(code, 0) + n
    return counts


def unique_codes(ds, band: int = 1, max_pixels: int = 16_000_000, window=None) -> set:
    """Stream unique valid (non-NoData) pixel values."""
    return set(class_counts(ds, band, max_pixels, window))


CLASS_COUNTS_TAG = "SWATPREP_CLASS_COUNTS"  # Band tag: JSON {code: pixel count}.


def _calculate_categorical_statistics(ds, band):
    counts = class_counts(ds, band)
    n = sum(counts.values())
    mean = sum(code * k for code, k in counts.items()) / n if n else 0.0
    var = sum(k * (code - mean) ** 2 for code, k in counts.items()) / n if n else 0.0
    vmin, vmax = (min(counts), max(counts)) if counts else (0, 0)
    tags = {CLASS_COUNTS_TAG: json.dumps({str(code): k for code, k in sorted(counts.items())})}
    return vmin, vmax, mean, var, n, tags


def _calculate_continuous_statistics(ds, band):
    vmin, vmax, n, s1, s2 = np.inf, -np.inf, 0, 0.0, 0.0
    for win in iter_strips(ds):
        data = _valid(ds, ds.read(band, window=win), band).astype("float64")
        if data.size:
            vmin, vmax = min(vmin, float(data.min())), max(vmax, float(data.max()))
            n, s1, s2 = n + data.size, s1 + float(data.sum()), s2 + float((data * data).sum())
    mean = s1 / n if n else 0.0
    var = max(s2 / n - mean * mean, 0.0) if n else 0.0
    vmin, vmax = (vmin, vmax) if n else (0, 0)
    return vmin, vmax, mean, var, n, {}


def band_statistics(ds, categorical: bool, band: int = 1) -> dict[str, str]:
    """Return GDAL band statistics and, for class rasters, class counts."""
    total = ds.width * ds.height
    calculate = _calculate_categorical_statistics if categorical else _calculate_continuous_statistics
    vmin, vmax, mean, var, n, tags = calculate(ds, band)
    return {**tags, "STATISTICS_MINIMUM": repr(float(vmin)), "STATISTICS_MAXIMUM": repr(float(vmax)),
            "STATISTICS_MEAN": repr(mean), "STATISTICS_STDDEV": repr(var ** 0.5),
            "STATISTICS_VALID_PERCENT": repr(100 * n / total if total else 0.0)}


def store_stats(path: Path, categorical: bool) -> None:
    """Store statistics in the GeoTIFF so viewers need not scan it."""
    import rasterio

    with gdal_env(), rasterio.open(path) as ds:
        tags = band_statistics(ds, categorical)
    with rasterio.open(path, "r+") as ds:
        ds.update_tags(1, **tags)


OVERVIEW_MIN_SIZE = 256  # Stop when an overview level would be smaller (pixels).


def overview_factors(width: int, height: int, min_size: int = OVERVIEW_MIN_SIZE) -> list[int]:
    """Return factors 2, 4, 8, ... while a level is at least min_size pixels wide."""
    factors, factor = [], 2
    while max(width, height) / factor >= min_size:
        factors.append(factor)
        factor *= 2
    return factors


def add_overviews(path: Path, categorical: bool) -> list[int]:
    """Add internal mode/average overviews, leaving existing overviews unchanged."""
    import rasterio
    from rasterio.enums import Resampling

    with gdal_env(), rasterio.open(path) as ds:
        existing = ds.overviews(1)
        factors = overview_factors(ds.width, ds.height)
    if existing or not factors:
        return existing
    with gdal_env(COMPRESS_OVERVIEW="DEFLATE"), rasterio.open(path, "r+") as ds:
        ds.build_overviews(factors, Resampling.mode if categorical else Resampling.average)
    return factors
