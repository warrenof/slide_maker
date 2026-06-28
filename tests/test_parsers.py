from io import BytesIO

from src.parsers import markdown as md
from src.parsers import html as html_p
from src.parsers import text as txt
from src.parsers import pptx as pptx_p


# ── markdown ──────────────────────────────────────────────────────────────

def test_markdown_splits_on_headings():
    data = b"# Intro\nHello world\n\n## Details\nMore text here"
    slides = md.parse(data)
    assert [s.title for s in slides] == ["Intro", "Details"]
    assert "Hello world" in slides[0].content
    assert "More text" in slides[1].content
    assert [s.index for s in slides] == [0, 1]


def test_markdown_no_headings_is_single_slide():
    slides = md.parse(b"just a blob of text with no headings")
    assert len(slides) == 1
    assert slides[0].title == "Slide 1"


# ── html ──────────────────────────────────────────────────────────────────

def test_html_structural_sections():
    data = b"<html><body><section><h2>One</h2><p>alpha</p></section>" \
           b"<section><h2>Two</h2><p>beta</p></section></body></html>"
    slides = html_p.parse(data)
    assert [s.title for s in slides] == ["One", "Two"]
    assert "alpha" in slides[0].content
    # heading is removed from the body content
    assert "One" not in slides[0].content


def test_html_heading_split_fallback():
    data = b"<html><body><h1>A</h1><p>a body</p><h1>B</h1><p>b body</p></body></html>"
    slides = html_p.parse(data)
    assert [s.title for s in slides] == ["A", "B"]
    assert "a body" in slides[0].content


def test_html_malformed_still_parses():
    # Unclosed tags — must not raise (lxml/html.parser fallback).
    data = b"<section><h2>Broken<p>still here"
    slides = html_p.parse(data)
    assert slides
    assert slides[0].source_format == "html"


# ── text ──────────────────────────────────────────────────────────────────

def test_text_parse_local_blank_line_blocks():
    data = b"Title One\nbody line\n\nTitle Two\nanother body"
    slides = txt.parse_local(data)
    assert [s.title for s in slides] == ["Title One", "Title Two"]
    assert "body line" in slides[0].content


def test_text_parse_uses_llm_split_fn():
    captured = {}

    def fake_split(text):
        captured["text"] = text
        return [{"title": "T1", "content": "c1"}, {"title": "T2", "content": "c2"}]

    slides = txt.parse(b"raw deck text", fake_split)
    assert [s.title for s in slides] == ["T1", "T2"]
    assert captured["text"] == "raw deck text"


def test_text_parse_empty_llm_result_falls_back():
    slides = txt.parse(b"some content", lambda _t: [])
    assert len(slides) == 1
    assert slides[0].content == "some content"


# ── pptx ──────────────────────────────────────────────────────────────────

def test_pptx_roundtrip():
    from pptx import Presentation
    from pptx.util import Inches

    prs = Presentation()
    layout = prs.slide_layouts[1]  # title + content
    slide = prs.slides.add_slide(layout)
    slide.shapes.title.text = "My Title"
    body = slide.placeholders[1]
    body.text = "Body bullet"
    buf = BytesIO()
    prs.save(buf)

    slides = pptx_p.parse(buf.getvalue())
    assert len(slides) == 1
    assert slides[0].title == "My Title"
    assert "Body bullet" in slides[0].content
    assert slides[0].source_format == "pptx"
