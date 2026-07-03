import io

from src.models import Slide, SlideElement, SlideOption, SlideBrief
from src.export.json_export import compile_json
from src.export.html_deck import compile_html
from src.export.pptx import compile_pptx

_PNG = ("data:image/png;base64,"
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")


def _brief(i=0, selected=True, image_el=False):
    els = [SlideElement(kind="assertion", text="Claim."),
           SlideElement(kind="diagram", spec="graph LR;A-->B")]
    if image_el:
        els.append(SlideElement(kind="image", image_prompt="p", image_data=_PNG))
    opt = SlideOption(layout="assertion-evidence", label="Opt", description="d", elements=els)
    return SlideBrief(slide=Slide(i, f"Title {i}", "Body", notes="note", assertion="Claim.",
                                  key_points=["k1", "k2"]),
                      options=[opt], selected_index=0 if selected else None,
                      refined_description="refined")


def test_compile_json_composed_option():
    out = compile_json([_brief()], "ctx", "generalists", "keep", "Quick Read")
    slide = out["slides"][0]
    assert slide["assertion"] == "Claim."
    assert slide["option"]["layout"] == "assertion-evidence"
    kinds = [e["kind"] for e in slide["option"]["elements"]]
    assert kinds == ["assertion", "diagram"]


def test_compile_json_no_selection():
    assert compile_json([_brief(selected=False)], "c", "t", "keep", "f")["slides"][0]["option"] is None


def test_compile_html_embeds_slide_image_and_escapes():
    html = compile_html([_brief(0)], "My <ctx>", "generalists", "keep", "Quick Read", {0: _PNG})
    assert "<!doctype html>" in html
    assert _PNG in html                 # whole-slide capture embedded
    assert "My &lt;ctx&gt;" in html     # context escaped


def test_compile_html_text_fallback_without_image():
    html = compile_html([_brief(0)], "c", "t", "keep", "f", {})
    assert "Claim." in html             # falls back to assertion/content


def test_compile_pptx_valid_zip_with_image():
    data = compile_pptx([_brief(0), _brief(1)], "c", "generalists", "keep", "Quick Read", {0: _PNG})
    assert data[:2] == b"PK"
    from pptx import Presentation
    assert len(Presentation(io.BytesIO(data)).slides) == 2


def test_compile_pptx_ratio_4_3():
    from pptx import Presentation
    from pptx.util import Inches
    data = compile_pptx([_brief(0)], "c", "t", "keep", "f", {}, ratio="4:3")
    assert Presentation(io.BytesIO(data)).slide_width == Inches(10)


def test_pptx_bad_image_falls_back_to_text():
    data = compile_pptx([_brief(0)], "c", "t", "keep", "f", {0: "data:image/png;base64,@@bad@@"})
    assert data[:2] == b"PK"
