from src.models import DiagramOption
from src.diagrams.renderer import preview, _sanitise_html


def _opt(t, spec="", image_prompt=""):
    return DiagramOption(type=t, label="L", description="d", spec=spec, image_prompt=image_prompt)


def test_sanitise_strips_scripts():
    dirty = "<div>ok</div><script>alert(1)</script><p>fine</p>"
    clean = _sanitise_html(dirty)
    assert "<script" not in clean
    assert "alert" not in clean
    assert "ok" in clean and "fine" in clean


def test_sanitise_strips_multiline_script():
    dirty = "<div>x</div><script>\nlots\nof\ncode\n</script>"
    assert "<script" not in _sanitise_html(dirty)


def test_preview_returns_renderable_per_type():
    # Each dispatch path should return a non-None Marimo-renderable object.
    for t, spec in [
        ("graph", "graph TD; A-->B"),
        ("diagram", "graph TD; A-->B"),
        ("layout", "<div>layout</div>"),
        ("combo", "<div>combo</div>"),
        ("chart", "{not valid vega}"),   # invalid → error Html fallback, still renderable
        ("cartoon", ""),
        ("mystery", ""),                  # unknown type → fallback Html
    ]:
        out = preview(_opt(t, spec=spec))
        assert out is not None
        assert hasattr(out, "text") or hasattr(out, "_repr_html_") or hasattr(out, "batch")


def test_preview_cartoon_with_image():
    out = preview(_opt("cartoon"), image_data="data:image/png;base64,AAAA")
    assert out is not None


def test_layout_preview_applies_wireframe_theme():
    out = preview(_opt("layout", spec='<div style="color:red">hi</div>'))
    html = out.text
    assert "grayscale(100%)" in html  # colour neutralised
    assert "Arial" in html and "Georgia" in html
    assert "hi" in html               # original content kept
