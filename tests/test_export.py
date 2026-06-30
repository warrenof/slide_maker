from src.models import Slide, DiagramOption, SlideBrief
from src.export.markdown import compile_brief


def _brief(opt_type="graph", selected=True, image="", spec="graph TD; A-->B"):
    slide = Slide(index=0, title="The Title", content="Some content", notes="a note")
    opt = DiagramOption(
        type=opt_type, label="My Option", description="why it works",
        spec=spec, image_prompt="a cartoon cat",
    )
    return SlideBrief(
        slide=slide, options=[opt],
        selected_index=0 if selected else None,
        refined_description="refined text",
        image_data=image,
    )


def test_compile_brief_includes_core_fields():
    md = compile_brief([_brief()], "ctx", "experts", "keep", "Quick Read")
    assert "# Slide Deck Build Spec" in md
    assert "ctx" in md and "experts" in md
    assert "## Slide 1: The Title" in md
    assert "Some content" in md
    assert "Graph: My Option" in md
    assert "refined text" in md          # refined_description preferred over option desc
    assert "graph TD; A-->B" in md
    assert "a note" in md                 # speaker notes


def test_compile_brief_omits_rejected_options():
    # A brief with 3 options but only one selected should only mention the chosen one.
    slide = Slide(0, "T", "C")
    opts = [
        DiagramOption("graph", "Chosen", "d", spec="graph TD; X-->Y"),
        DiagramOption("chart", "Rejected A", "d", spec='{"mark":"bar"}'),
        DiagramOption("cartoon", "Rejected B", "d", image_prompt="REJECTED PROMPT"),
    ]
    brief = SlideBrief(slide=slide, options=opts, selected_index=0)
    md = compile_brief([brief], "c", "t", "keep", "f")
    assert "Chosen" in md
    assert "Rejected A" not in md and "Rejected B" not in md
    assert "REJECTED PROMPT" not in md


def test_compile_brief_no_selection():
    md = compile_brief([_brief(selected=False)], "c", "t", "keep", "f")
    assert "No visual selected" in md


def test_compile_brief_embeds_cartoon_image():
    data_uri = "data:image/png;base64,AAAA"
    md = compile_brief([_brief(opt_type="cartoon", image=data_uri)], "c", "t", "keep", "f")
    assert "Generated image" in md
    assert data_uri in md
    assert "a cartoon cat" in md   # image prompt retained as an asset


def test_compile_brief_renders_chart_data_table():
    spec = '{"mark":"bar","data":{"values":[{"x":"A","y":1},{"x":"B","y":2}]}}'
    md = compile_brief([_brief(opt_type="chart", spec=spec)], "c", "t", "keep", "f")
    assert "**Data:**" in md
    assert "| x | y |" in md
    assert "| A | 1 |" in md and "| B | 2 |" in md
