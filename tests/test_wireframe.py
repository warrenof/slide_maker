import base64
import io

from src.diagrams import wireframe as wf


def test_wrap_html_is_greyscale_and_basic_fonts():
    out = wf.wrap_html('<div style="color:red">hi</div>')
    assert "grayscale(100%)" in out
    assert "Arial" in out and "Georgia" in out
    assert "hi" in out  # original content preserved


def test_themed_mermaid_prepends_greyscale_init():
    out = wf.themed_mermaid("graph TD; A-->B")
    assert out.startswith("%%{init")
    assert "neutral" in out
    assert out.endswith("graph TD; A-->B")


def test_themed_mermaid_respects_existing_init():
    code = "%%{init: {'theme':'dark'}}%%\ngraph TD; A-->B"
    # Don't double up an init directive the author already set.
    assert wf.themed_mermaid(code) == code


def test_themed_vega_enforces_greyscale_and_fonts():
    spec = {"mark": "bar", "encoding": {}}
    out = wf.themed_vega(spec)
    assert out["config"]["range"]["category"] == wf.CATEGORY_GREYS
    assert out["config"]["axis"]["titleFont"] == wf.HEADING_FONT
    assert out["config"]["legend"]["labelFont"] == wf.BODY_FONT


def test_themed_vega_does_not_mutate_input():
    spec = {"mark": "bar"}
    wf.themed_vega(spec)
    assert "config" not in spec
