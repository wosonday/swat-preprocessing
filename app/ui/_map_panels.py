"""Overlay controls, extents and legends for the project map."""
from __future__ import annotations

from pathlib import Path

import streamlit as st

from app.services.overlays import (
    CSV_SUFFIXES,
    STATIONS_COLOR,
    VECTOR_SUFFIXES,
    OverlayView,
    extent_table,
)
from app.services.raster_view import LayerView
from app.ui.browse import browse_dialog


def _collect_map_overlays(stations, extras):
    rows = []
    if stations is not None and not stations.error and st.session_state.get("overlay_stations", True):
        rows.append(("Rain stations (config)", stations, STATIONS_COLOR))
    rows += [(Path(item.path).name, v, item.color) for item, v in extras if item.visible and not v.error]
    return rows


def _describe(view: OverlayView) -> str:
    if view.error:
        return f":red[{view.error}]"
    noun = view.kind if view.kind in ("point", "line", "polygon") else "feature"
    return f":gray[{view.count} {noun}{'' if view.count == 1 else 's'}]"


def _overlay_panel(project: Path, project_crs: str, roots, stations, extras, *, toggle, remove, add) -> None:
    state = st.session_state
    st.markdown("**Overlays**")
    if stations is not None:
        on_col, text_col = st.columns([3, 2], vertical_alignment="center")
        on_col.checkbox("Rain stations (config)", value=True, key="overlay_stations")
        text_col.markdown(f"<span style='color:{STATIONS_COLOR}'>●</span> " + _describe(stations),
                          unsafe_allow_html=True)
    for i, (item, view) in enumerate(extras):
        on_col, text_col, del_col = st.columns([3, 2, 1], vertical_alignment="center")
        state[f"overlay_on::{i}"] = item.visible
        on_col.checkbox(Path(item.path).name, key=f"overlay_on::{i}",
                        on_change=toggle, args=(project, i), disabled=bool(view.error))
        text_col.markdown(f"<span style='color:{item.color}'>■</span> " + _describe(view), unsafe_allow_html=True)
        del_col.button("Remove", key=f"overlay_remove::{i}", on_click=remove, args=(project, i), width="stretch")

    with st.expander("Add layer", icon=":material/add:"):
        path_col, browse_col = st.columns([4, 1], vertical_alignment="bottom")
        path_col.text_input("File", key="overlay_path", placeholder="A .shp, .gpkg, .geojson, or a .csv of points")
        if browse_col.button("Browse", icon=":material/folder_open:", key="overlay_browse", width="stretch"):
            browse_dialog("overlay_path", roots, suffixes=CSV_SUFFIXES + VECTOR_SUFFIXES)
        if state.get("overlay_path", "").strip().lower().endswith(CSV_SUFFIXES):
            state.setdefault("overlay_crs", "EPSG:4326")
            st.text_input("CSV coordinates CRS", key="overlay_crs",
                          help="EPSG:4326 when lat/lon are degrees; a projected CRS such as EPSG:32648 when they "
                               "are metres (lat = northing, lon = easting).")
        st.button("Add", type="primary", icon=":material/add:", key="overlay_add", on_click=add,
                  args=(project, project_crs))
        if state.get("overlay_error"):
            st.error(state["overlay_error"], icon=":material/error:")
    st.caption(f"The list is kept for this project in `{project / '.swatprep' / 'map_layers.json'}`.")


def _extents(boundary, layer, view, stations, extras) -> None:
    rows = []
    if boundary is not None and not boundary.error:
        rows.append(("Boundary", boundary))
    if view is not None:
        rows.append((layer.name, OverlayView(layer.name, bounds=view.bounds)))
    rows += [(name, v) for name, v, _ in _collect_map_overlays(stations, extras)]
    if not rows:
        return
    st.markdown("**Extents**")
    table = extent_table(rows, boundary.bounds if boundary is not None and not boundary.error else None)
    st.dataframe(table, hide_index=True, column_config={
        "layer": "Layer", "covers_boundary": "Covers boundary",
        **{c: st.column_config.NumberColumn(c.capitalize(), format="%.4f") for c in ("west", "south", "east", "north")},
        "area_km2": st.column_config.NumberColumn("Area (km²)", format="%.1f"),
    })
    st.caption("Extents in degrees (WGS 84). *Covers boundary*: the layer's extent contains the boundary's extent.")


def _legend(layer, view: LayerView) -> None:
    legend_col, stats_col = st.columns([3, 2])
    with legend_col:
        st.markdown("**Legend**")
        config = {"color": st.column_config.TextColumn("", width="small")}
        if layer.kind == "categorical":
            table = view.legend[["color", "code", "label", "pct_area"]]
            config.update(code="Code", label="Name",
                          pct_area=st.column_config.NumberColumn("Area (%)", format="%.1f"))
        else:
            table = view.legend[["color", "label"]]
            config["label"] = "Value"
        swatch = table.style.map(lambda c: f"background-color: {c}; color: {c}", subset=["color"])
        st.dataframe(swatch, hide_index=True, column_config=config)
    with stats_col:
        st.markdown("**Layer**")
        st.dataframe([{"Property": k, "Value": v} for k, v in view.stats.items()], hide_index=True)
        if any(str(v).startswith("≈") for v in view.stats.values()):
            st.caption("≈ estimated from the map preview (a reduced copy of the raster).")
