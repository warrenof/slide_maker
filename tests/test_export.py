from src.models import Slide, DiagramOption, SlideBrief
from src.export.markdown import compile_brief


def _brief(opt_type="graph", selected=True, image=""):
    slide = Slide(index=0, title="The Title", content="Some content", notes="a note")
    opt = DiagramOption(
        type=opt_type, label="My Option", description="why it works",
        spec="graph TD; A-->B", image_prompt="a cartoon cat",
    )
    return SlideBrief(
        slide=slide, options=[opt],
        selected_index=0 if selected else None,
        refined_description="refined text",
        image_data=image,
    )


def test_compile_brief_includes_core_fields():
    md = compile_brief([_brief()], "ctx", "experts", "keep", "Quick Read")
    assert "# Slide Deck Brief" in md
    assert "ctx" in md and "experts" in md
    assert "## Slide 1: The Title" in md
    assert "Some content" in md
    assert "Graph — My Option" in md
    assert "refined text" in md          # refined_description preferred over option desc
    assert "graph TD; A-->B" in md
    assert "a note" in md                 # speaker notes


def test_compile_brief_no_selection():
    md = compile_brief([_brief(selected=False)], "c", "t", "keep", "f")
    assert "No approach selected yet" in md


def test_compile_brief_embeds_cartoon_image():
    data_uri = "data:image/png;base64,AAAA"
    md = compile_brief([_brief(opt_type="cartoon", image=data_uri)], "c", "t", "keep", "f")
    assert "Generated image" in md
    assert data_uri in md
    # cartoon uses the image prompt as its spec content
    assert "a cartoon cat" in md
