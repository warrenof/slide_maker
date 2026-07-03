from src.models import Slide, SlideElement, SlideOption, SlideBrief
from src.export.markdown import compile_brief


def _brief(selected=True, elements=None):
    slide = Slide(index=0, title="The Title", content="Some content", notes="a note",
                  assertion="The core claim.")
    opt = SlideOption(
        layout="assertion-evidence", label="My Option", description="why it works", rationale="fits",
        elements=elements or [
            SlideElement(kind="assertion", text="The core claim."),
            SlideElement(kind="bullets", items=["one", "two"]),
            SlideElement(kind="diagram", spec="graph TD; A-->B"),
        ],
    )
    return SlideBrief(slide=slide, options=[opt],
                      selected_index=0 if selected else None,
                      refined_description="refined text")


def test_compile_brief_includes_core_fields():
    md = compile_brief([_brief()], "ctx", "experts", "keep", "Quick Read")
    assert "# Slide Deck Build Spec" in md
    assert "ctx" in md and "experts" in md
    assert "## Slide 1: The Title" in md
    assert "The core claim." in md            # assertion element
    assert "- one" in md and "- two" in md    # bullets
    assert "assertion-evidence: My Option" in md
    assert "graph TD; A-->B" in md            # diagram element spec
    assert "a note" in md                     # speaker notes


def test_compile_brief_omits_rejected_options():
    slide = Slide(0, "T", "C")
    opts = [
        SlideOption("single-visual", "Chosen", "d",
                    elements=[SlideElement(kind="diagram", spec="graph TD; X-->Y")]),
        SlideOption("grid", "Rejected A", "d",
                    elements=[SlideElement(kind="paragraph", text="REJECTED TEXT")]),
    ]
    md = compile_brief([SlideBrief(slide=slide, options=opts, selected_index=0)], "c", "t", "keep", "f")
    assert "Chosen" in md
    assert "Rejected A" not in md and "REJECTED TEXT" not in md


def test_compile_brief_no_selection():
    assert "_No option selected._" in compile_brief([_brief(selected=False)], "c", "t", "keep", "f")


def test_compile_brief_embeds_image_element():
    data_uri = "data:image/png;base64,AAAA"
    el = SlideElement(kind="image", image_prompt="a wireframe", image_data=data_uri)
    md = compile_brief([_brief(elements=[el])], "c", "t", "keep", "f")
    assert "Generated image" in md and data_uri in md
    assert "a wireframe" in md


def test_compile_brief_metric_and_quote_elements():
    els = [SlideElement(kind="metric", value="42%", label="growth"),
           SlideElement(kind="quote", text="Great tool", attribution="A user")]
    md = compile_brief([_brief(elements=els)], "c", "t", "keep", "f")
    assert "**42%** — growth" in md
    assert "> Great tool — A user" in md
