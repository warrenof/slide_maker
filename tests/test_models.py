from src.models import (
    Slide, DiagramOption, SlideBrief,
    slide_to_dict, slide_from_dict,
    option_to_dict, option_from_dict,
    brief_to_dict, brief_from_dict,
    format_option_label,
)


def test_slide_roundtrip():
    s = Slide(index=2, title="T", content="C", notes="N", source_format="md")
    assert slide_from_dict(slide_to_dict(s)) == s


def test_option_roundtrip_drops_rendered_cache():
    o = DiagramOption(type="chart", label="L", description="d", spec="{}", image_prompt="p", rendered=object())
    back = option_from_dict(option_to_dict(o))
    # rendered is intentionally not serialized → resets to default None
    assert back == DiagramOption(type="chart", label="L", description="d", spec="{}", image_prompt="p")


def test_brief_roundtrip_preserves_selection_and_image():
    brief = SlideBrief(
        slide=Slide(0, "Title", "Body"),
        options=[DiagramOption("graph", "G", "desc", spec="graph TD; A-->B")],
        selected_index=0,
        refined_description="refined",
        image_data="data:image/png;base64,XYZ",
    )
    back = brief_from_dict(brief_to_dict(brief))
    assert back.slide == brief.slide
    assert back.options == brief.options
    assert back.selected_index == 0
    assert back.refined_description == "refined"
    assert back.image_data == "data:image/png;base64,XYZ"
    assert back.selected_option == brief.options[0]


def test_brief_roundtrip_preserves_per_slide_models():
    brief = SlideBrief(
        slide=Slide(0, "T", "B"),
        options=[],
        options_model="anthropic/claude-opus-4-8",
        image_model="google/gemini-2.5-flash-image",
    )
    back = brief_from_dict(brief_to_dict(brief))
    assert back.options_model == "anthropic/claude-opus-4-8"
    assert back.image_model == "google/gemini-2.5-flash-image"


def test_brief_from_dict_tolerates_missing_keys():
    back = brief_from_dict({"slide": {"title": "only title"}})
    assert back.slide.title == "only title"
    assert back.options == []
    assert back.selected_index is None
    assert back.options_model == "" and back.image_model == ""


def test_format_option_label_roundtrip_match():
    # The label used in radios must be recoverable for selection lookup.
    o = DiagramOption(type="cartoon", label="Happy Robot", description="d")
    assert format_option_label(o) == "Cartoon — Happy Robot"
