import base64
import io
import json

from src.models import Slide, DiagramOption, SlideBrief
from src.export.json_export import compile_json
from src.export.html_deck import compile_html
from src.export.pptx import compile_pptx

# 1x1 transparent PNG data URI for image-bearing exports.
_PNG = ("data:image/png;base64,"
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")


def _brief(i=0, opt_type="graph", spec="graph LR;A-->B", selected=True, image=""):
    opt = DiagramOption(type=opt_type, label="L", description="desc", spec=spec, image_prompt="p")
    return SlideBrief(slide=Slide(i, f"Title {i}", "Body content", notes="note"),
                      options=[opt], selected_index=0 if selected else None,
                      refined_description="refined", image_data=image)


def test_compile_json_final_selection_only():
    out = compile_json([_brief()], "ctx", "generalists", "keep", "Quick Read")
    assert out["slides"][0]["visual"]["type"] == "graph"
    assert out["slides"][0]["visual"]["spec"] == "graph LR;A-->B"
    assert out["slides"][0]["title"] == "Title 0"


def test_compile_json_no_selection():
    out = compile_json([_brief(selected=False)], "c", "t", "keep", "f")
    assert out["slides"][0]["visual"] is None


def test_compile_html_embeds_image_and_escapes():
    briefs = [_brief(0)]
    html = compile_html(briefs, "My <ctx>", "generalists", "keep", "Quick Read", {0: _PNG})
    assert "<!doctype html>" in html
    assert _PNG in html                     # rendered image embedded
    assert "My &lt;ctx&gt;" in html         # context escaped
    assert "Title 0" in html


def test_compile_html_placeholder_without_image():
    html = compile_html([_brief(0)], "c", "t", "keep", "f", {})
    assert "No visual selected" in html


def test_compile_pptx_returns_valid_zip_bytes():
    data = compile_pptx([_brief(0), _brief(1)], "c", "generalists", "keep", "Quick Read", {0: _PNG})
    assert isinstance(data, bytes) and len(data) > 0
    # A .pptx is a zip — check the magic bytes and that python-pptx can reopen it.
    assert data[:2] == b"PK"
    from pptx import Presentation
    prs = Presentation(io.BytesIO(data))
    assert len(prs.slides) == 2


def test_compile_pptx_ratio_4_3():
    from pptx.util import Inches
    data = compile_pptx([_brief(0)], "c", "t", "keep", "f", {}, ratio="4:3")
    from pptx import Presentation
    prs = Presentation(io.BytesIO(data))
    assert prs.slide_width == Inches(10)


def test_pptx_decode_bad_image_is_skipped():
    # A malformed data URI must not abort the deck.
    data = compile_pptx([_brief(0)], "c", "t", "keep", "f", {0: "data:image/png;base64,@@bad@@"})
    assert data[:2] == b"PK"
