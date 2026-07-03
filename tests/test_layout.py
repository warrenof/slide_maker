from src.layout.format_rules import format_spec, format_directive
from src.layout.templates import LAYOUT_TEMPLATES, layout_ids, describe_layouts


def test_format_spec_density_scales():
    minimal = format_spec("Minimal Text")
    dense = format_spec("Self Explanatory")
    assert minimal["max_elements"] < dense["max_elements"]
    assert minimal["min_font_px"] > dense["min_font_px"]  # denser allows smaller text


def test_format_spec_unknown_falls_back_to_quick_read():
    assert format_spec("nonsense") == format_spec("Quick Read")


def test_format_directive_mentions_budget():
    d = format_directive("Minimal Text")
    assert "Minimal Text" in d
    assert "elements" in d


def test_layout_catalogue():
    ids = layout_ids()
    assert "assertion-evidence" in ids and "big-number" in ids
    assert set(ids) == set(LAYOUT_TEMPLATES)
    # Each template exposes named zones.
    assert LAYOUT_TEMPLATES["two-column"]["zones"] == ["assertion", "left", "right"]


def test_describe_layouts_is_prompt_text():
    text = describe_layouts()
    for lid in layout_ids():
        assert lid in text
