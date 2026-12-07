"""Map."""
from __future__ import annotations

from pathlib import Path

import streamlit as st

from app.services.overlays import (
    CSV_SUFFIXES,
    VECTOR_SUFFIXES,
    Overlay,
    OverlayView,
    load_overlays,
    next_color,
    read_overlay,
    read_station_points,
    save_overlays,
    stations_path,
)
from app.services.raster_view import Layer, LayerView, output_layers, render_layer
from app.ui._map_panels import _collect_map_overlays, _extents, _legend, _overlay_panel
from app.ui.maps import BASEMAPS, layer_deck

NO_RASTER = "No output raster yet"


def _mtime(path: Path | None) -> float:
    return path.stat().st_mtime if path and path.exists() else 0.0


@st.cache_data(show_spinner="Rendering the layer…", max_entries=16)
def _layer(name: str, path: str, kind: str, lookup: str | None, mtime: float, token: int) -> LayerView:
    return render_layer(Layer(name, Path(path), kind, Path(lookup) if lookup else None))


@st.cache_data(show_spinner=False, max_entries=32)
def _overlay(path: str, csv_crs: str, project_crs: str | None, mtime: float, token: int) -> OverlayView:
    return read_overlay(Path(path), csv_crs, project_crs)


@st.cache_data(show_spinner=False, max_entries=8)
def _station_view(path: str, mtime: float, token: int) -> OverlayView:
    return read_station_points(Path(path))


def _stations(cfg, token: int) -> OverlayView | None:
    path = stations_path(cfg)
    return _station_view(str(path), _mtime(path), token) if path else None


def _save(project: Path, items: list[Overlay]) -> None:
    try:
        save_overlays(project, items)
    except OSError as exc:
        st.session_state["overlay_error"] = f"Cannot save the layer list: {exc}"


def _toggle(project: Path, index: int) -> None:
    items = load_overlays(project)
    items[index].visible = st.session_state[f"overlay_on::{index}"]
    _save(project, items)


def _remove(project: Path, index: int) -> None:
    items = load_overlays(project)
    items.pop(index)
    _save(project, items)


def _add(project: Path, project_crs: str) -> None:
    state = st.session_state
    raw = state.get("overlay_path", "").strip()
    path = Path(raw).expanduser() if raw else None
    if path and not path.is_absolute():
        path = project / path
    if path is None or path.suffix.lower() not in CSV_SUFFIXES + VECTOR_SUFFIXES:
        state["overlay_error"] = "Choose a .shp, .gpkg, .geojson, .csv or .txt file."
        return
    csv_crs = state.get("overlay_crs", "").strip() or "EPSG:4326"
    view = read_overlay(path, csv_crs, project_crs)
    if view.error:
        state["overlay_error"] = view.error
        return
    items = load_overlays(project)
    if any(Path(i.path) == path.resolve() for i in items):
        state["overlay_error"] = f"{path.name} is already on the map."
        return
    items.append(Overlay(str(path.resolve()), next_color(items), crs=csv_crs))
    _save(project, items)
    state["overlay_error"] = None
    state["overlay_path"] = ""


def render_map(cfg, project: Path, roots: dict[str, Path], token: int) -> None:
    rasters = output_layers(cfg)
    name, opacity, basemap = _render_map_controls(rasters)
    layer, view, boundary, stations, extras = _load_map_data(cfg, project, rasters, name, token)
    drawn = [(v, color) for _, v, color in _collect_map_overlays(stations, extras)]
    st.pydeck_chart(layer_deck(view, boundary.geojson if boundary and not boundary.error else None, opacity,
                               basemap, overlays=drawn), height=520)
    if boundary is not None and boundary.error:
        st.caption(f"Boundary not shown: {boundary.error}")
    if not rasters:
        st.caption("Run Build to add the DEM, land use and soil rasters to the map.")
    if basemap != "None":
        st.caption("Basemap tiles come from CARTO / OpenStreetMap; choose None to work offline.")

    _overlay_panel(project, cfg.project.crs, roots, stations, extras, toggle=_toggle, remove=_remove, add=_add)
    _extents(boundary, layer, view, stations, extras)
    if view is not None:
        _legend(layer, view)


def _render_map_controls(rasters):
    layer_col, opacity_col, basemap_col = st.columns([2, 2, 2], vertical_alignment="bottom")
    names = [layer.name for layer in rasters] or [NO_RASTER]
    name = layer_col.selectbox("Layer", names, key="map_layer", disabled=not rasters)
    opacity = opacity_col.slider("Opacity", 0.0, 1.0, 0.8, 0.05, key="map_opacity", disabled=not rasters)
    basemap = basemap_col.segmented_control("Basemap", BASEMAPS, default=BASEMAPS[0], required=True, key="map_basemap")
    return name, opacity, basemap


def _load_map_data(cfg, project, rasters, name, token):
    layer, view = None, None
    if rasters:
        layer = next(r for r in rasters if r.name == name)
        view = _layer(layer.name, str(layer.path), layer.kind,
                      str(layer.lookup) if layer.lookup else None, _mtime(layer.path), token)
        if view.error:
            st.error(view.error, icon=":material/error:")
            view = None
    project_crs = cfg.project.crs
    boundary_path = cfg.project.boundary
    boundary = _overlay(str(boundary_path), "EPSG:4326", project_crs, _mtime(boundary_path), token) \
        if boundary_path else None
    stations = _stations(cfg, token)
    extras = [(i, _overlay(i.path, i.crs, project_crs, _mtime(Path(i.path)), token)) for i in load_overlays(project)]
    return layer, view, boundary, stations, extras
