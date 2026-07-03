import json

from src.diagrams import web


def test_chart_returns_themed_plotly():
    spec = json.dumps({"data": [{"type": "bar", "x": ["a"], "y": [1]}], "layout": {}})
    out = web.render_payload("chart", spec=spec, ratio="16:9")
    assert out["kind"] == "plotly"
    layout = out["payload"]["layout"]
    assert layout["paper_bgcolor"] == "#ffffff"       # greyscale enforced
    assert layout["colorway"][0] == "#1a1a1a"
    assert layout["width"] > 0 and layout["height"] > 0  # sized to ratio


def test_chart_invalid_json_is_error():
    assert web.render_payload("chart", spec="{not json")["kind"] == "error"


def test_diagram_returns_themed_mermaid():
    out = web.render_payload("diagram", spec="graph LR;A-->B")
    assert out["kind"] == "mermaid"
    assert "%%{init" in out["payload"] and "A-->B" in out["payload"]


def test_graph_is_mermaid_alias():
    assert web.render_payload("graph", spec="flowchart TD;X-->Y")["kind"] == "mermaid"


def test_image_kind():
    out = web.render_payload("image", image_data="data:image/png;base64,AAAA")
    assert out["kind"] == "image" and out["payload"].startswith("data:image")


def test_empty_specs():
    assert web.render_payload("chart")["kind"] == "empty"
    assert web.render_payload("diagram")["kind"] == "empty"
    assert web.render_payload("image")["kind"] == "empty"


def test_non_visual_kind_is_error():
    assert web.render_payload("assertion", spec="x")["kind"] == "error"
