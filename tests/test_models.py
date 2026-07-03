from src.models import (
    Slide, SlideElement, SlideOption, SlideBrief,
    format_option_label, element_spec,
    slide_to_dict, slide_from_dict,
    option_to_dict, option_from_dict,
    brief_to_dict, brief_from_dict,
)


def test_slide_roundtrip_with_assertion():
    s = Slide(0, "Title", "Body", notes="n", source_format="md",
              assertion="This is the takeaway.", key_points=["a", "b"])
    s2 = slide_from_dict(slide_to_dict(s))
    assert s2 == s


def test_option_with_elements_roundtrip():
    opt = SlideOption(
        layout="assertion-evidence", label="Trend up", description="d", rationale="r",
        elements=[
            SlideElement(kind="assertion", text="Sales grew."),
            SlideElement(kind="bullets", items=["Q1", "Q2"]),
            SlideElement(kind="chart", spec='{"data":[],"layout":{}}'),
        ],
    )
    opt2 = option_from_dict(option_to_dict(opt))
    assert opt2.layout == "assertion-evidence"
    assert [e.kind for e in opt2.elements] == ["assertion", "bullets", "chart"]
    assert opt2.elements[1].items == ["Q1", "Q2"]


def test_format_option_label():
    assert format_option_label(SlideOption(layout="two-column", label="Compare")) == "two-column — Compare"
    assert format_option_label(SlideOption(layout="grid", label="")) == "grid"


def test_element_spec_by_kind():
    assert element_spec(SlideElement(kind="diagram", spec="graph LR;A-->B")) == "graph LR;A-->B"
    assert element_spec(SlideElement(kind="image", image_prompt="a box")) == "a box"
    assert element_spec(SlideElement(kind="bullets", items=["x", "y"])) == "x\ny"
    assert element_spec(SlideElement(kind="metric", value="42%")) == "42%"
    assert element_spec(SlideElement(kind="assertion", text="claim")) == "claim"


def test_brief_selected_option_bounds():
    opt = SlideOption(layout="grid", label="L")
    b = SlideBrief(slide=Slide(0, "t", "c"), options=[opt], selected_index=0)
    assert b.selected_option is opt
    b.selected_index = 5  # out of range → None, not a crash
    assert b.selected_option is None
    b.selected_index = None
    assert b.selected_option is None


def test_brief_roundtrip():
    b = SlideBrief(
        slide=Slide(1, "T", "C", assertion="A"),
        options=[SlideOption(layout="single-visual", label="V",
                             elements=[SlideElement(kind="diagram", spec="flowchart TD;X-->Y")])],
        selected_index=0, options_model="m", image_model="im",
    )
    b2 = brief_from_dict(brief_to_dict(b))
    assert b2.slide.assertion == "A"
    assert b2.options[0].elements[0].spec == "flowchart TD;X-->Y"
    assert b2.options_model == "m"


def test_brief_from_dict_tolerates_missing_keys():
    back = brief_from_dict({"slide": {"title": "only title"}})
    assert back.slide.title == "only title"
    assert back.options == [] and back.selected_index is None


def test_v1_option_migration_to_composed():
    legacy = {"type": "chart", "label": "Bar", "description": "d",
              "spec": '{"mark":"bar"}', "image_prompt": ""}
    opt = option_from_dict(legacy)
    assert opt.layout == "single-visual"
    assert len(opt.elements) == 1 and opt.elements[0].kind == "chart"
    assert opt.elements[0].spec == '{"mark":"bar"}'


def test_v1_cartoon_migration_to_image():
    legacy = {"type": "cartoon", "label": "Pic", "image_prompt": "a wireframe",
              "image_data": "data:image/png;base64,AAA"}
    opt = option_from_dict(legacy)
    assert opt.elements[0].kind == "image"
    assert opt.elements[0].image_prompt == "a wireframe"
    assert opt.elements[0].image_data.startswith("data:image")
