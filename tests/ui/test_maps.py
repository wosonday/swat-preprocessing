import json

from app.services.raster_view import LayerView
from app.ui.maps import layer_deck

VIEW = LayerView(png=b"\x89PNG fake", bounds=(105.0, 14.4, 105.1, 14.5))
BOUNDARY = {"type": "FeatureCollection", "features": []}


def spec(deck) -> dict:
    return json.loads(deck.to_json())


def test_raster_and_boundary_layers():
    layers = spec(layer_deck(VIEW, BOUNDARY, 0.6, "Light"))["layers"]
    assert [layer["@@type"] for layer in layers] == ["BitmapLayer", "GeoJsonLayer"]
    assert layers[0]["bounds"] == [105.0, 14.4, 105.1, 14.5]
    assert layers[0]["opacity"] == 0.6
    assert layers[0]["image"].startswith("data:image/png;base64,")


def test_no_boundary_layer_without_boundary():
    assert len(spec(layer_deck(VIEW, None, 1.0, "Light"))["layers"]) == 1


def test_view_is_centred_on_the_layer():
    state = spec(layer_deck(VIEW, None, 1.0, "Light"))["initialViewState"]
    assert abs(state["longitude"] - 105.05) < 0.01
    assert abs(state["latitude"] - 14.45) < 0.01


def test_basemap_none_sends_no_tile_requests():
    deck = spec(layer_deck(VIEW, None, 1.0, "None"))
    assert deck.get("mapProvider") is None
    assert deck.get("mapStyle") is None
    assert spec(layer_deck(VIEW, None, 1.0, "Dark"))["mapProvider"] == "carto"


def test_overlays_add_points_and_outlines():
    from app.services.overlays import OverlayView

    stations = OverlayView("Rain stations", kind="point", count=1,
                           points=[{"position": [105.2, 19.9], "label": "Xa La"}], bounds=(105.2, 19.9, 105.2, 19.9))
    shapes = OverlayView("sub.shp", kind="polygon", count=1, geojson=BOUNDARY, bounds=(104.9, 19.5, 105.5, 20.3))
    built = layer_deck(VIEW, BOUNDARY, 1.0, "Light", overlays=[(stations, "#00aa54"), (shapes, "#ff7528")])
    deck = spec(built)
    types = [layer["@@type"] for layer in deck["layers"]]
    assert types == ["BitmapLayer", "GeoJsonLayer", "GeoJsonLayer", "ScatterplotLayer"]   # points on top
    assert deck["layers"][3]["getFillColor"] == [0, 170, 84]
    assert deck["layers"][3]["radiusUnits"] == "pixels"     # a plain string would become the expression @@=pixels
    assert deck["layers"][2]["getLineColor"] == [255, 117, 40]
    assert built._tooltip == {"text": "{label}"}           # pydeck keeps the tooltip outside the JSON


def test_map_without_a_raster_fits_the_overlays():
    from app.services.overlays import OverlayView

    shapes = OverlayView("sub.shp", kind="polygon", count=1, geojson=BOUNDARY, bounds=(104.0, 19.0, 106.0, 21.0))
    deck = spec(layer_deck(None, None, 1.0, "None", overlays=[(shapes, "#ff7528")]))
    assert [layer["@@type"] for layer in deck["layers"]] == ["GeoJsonLayer"]
    assert abs(deck["initialViewState"]["longitude"] - 105.0) < 0.01
