import json

from src.diagrams import web


def test_graph_returns_themed_mermaid():
    out = web.render_payload("graph", spec="graph LR; A-->B")
    assert out["kind"] == "mermaid"
    assert "%%{init" in out["payload"]  # greyscale init prepended
    assert "A-->B" in out["payload"]


def test_diagram_alias_is_mermaid():
    assert web.render_payload("diagram", spec="flowchart TD; X-->Y")["kind"] == "mermaid"


def test_chart_returns_vega_dict_with_config():
    spec = json.dumps({
        "data": {"values": [{"a": "x", "b": 1}]},
        "mark": "bar",
        "encoding": {"x": {"field": "a"}, "y": {"field": "b"}},
    })
    out = web.render_payload("chart", spec=spec, ratio="16:9")
    assert out["kind"] == "vega"
    assert isinstance(out["payload"], dict)
    assert "config" in out["payload"]  # greyscale config merged in
    assert out["payload"]["width"] > 0  # sized to slide ratio


def test_chart_invalid_json_is_error():
    out = web.render_payload("chart", spec="{not json")
    assert out["kind"] == "error"


def test_layout_wraps_and_sanitises_html():
    out = web.render_payload("layout", spec="<div>hi</div><script>alert(1)</script>")
    assert out["kind"] == "html"
    assert "wf-wrap" in out["payload"]        # wireframe frame applied
    assert "<script" not in out["payload"].lower()  # script stripped


def test_cartoon_with_image_data():
    out = web.render_payload("cartoon", image_data="data:image/png;base64,AAAA")
    assert out["kind"] == "image"
    assert out["payload"].startswith("data:image")


def test_cartoon_without_image_is_empty():
    assert web.render_payload("cartoon")["kind"] == "empty"


def test_empty_spec_is_empty_kind():
    assert web.render_payload("graph")["kind"] == "empty"
    assert web.render_payload("chart")["kind"] == "empty"
    assert web.render_payload("layout")["kind"] == "empty"


def test_unknown_type_is_error():
    assert web.render_payload("nonsense", spec="x")["kind"] == "error"
