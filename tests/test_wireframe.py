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


def test_chart_size_matches_ratio():
    assert wf.chart_size("16:9", width=640) == (640, 360)
    assert wf.chart_size("4:3", width=640) == (640, 480)
    assert wf.chart_size("bogus") == wf.chart_size("16:9")  # unknown → default


def test_themed_vega_sizes_single_view():
    out = wf.themed_vega({"mark": "bar"}, "4:3")
    assert (out["width"], out["height"]) == (640, 480)


def test_themed_vega_skips_size_for_multiview():
    out = wf.themed_vega({"layer": [{"mark": "bar"}]}, "16:9")
    assert "width" not in out and "height" not in out


def test_wrap_html_frames_to_ratio():
    out = wf.wrap_html("<div>x</div>", "4:3")
    assert "aspect-ratio:4/3" in out


def test_ratio_directive_mentions_landscape():
    d = wf.ratio_directive("16:9")
    assert "16:9" in d and "LANDSCAPE" in d.upper()


def test_themed_plotly_enforces_greyscale_and_size():
    fig = {"data": [{"type": "bar", "x": ["a", "b"], "y": [1, 2]}],
           "layout": {"title": "My Chart", "barmode": "group"}}
    out = wf.themed_plotly(fig, "16:9")
    lay = out["layout"]
    assert lay["paper_bgcolor"] == wf.PAPER and lay["plot_bgcolor"] == wf.PAPER
    assert lay["colorway"] == wf.CATEGORY_GREYS
    assert (lay["width"], lay["height"]) == wf.chart_size("16:9")
    assert lay["barmode"] == "group"                    # semantic layout preserved
    assert lay["title"]["font"]["family"] == wf.HEADING_FONT
    assert out["data"][0]["y"] == [1, 2]                 # data untouched


def test_themed_plotly_string_title_normalised():
    out = wf.themed_plotly({"layout": {"title": "T"}})
    assert out["layout"]["title"]["text"] == "T"
