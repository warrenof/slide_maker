from __future__ import annotations
import base64
import binascii
import io

from src.models import SlideBrief

# Build a real .pptx from the finalised briefs. Visuals are rasterised in the
# browser (mermaid/vega/layout → PNG) and passed in as `images` (slide index →
# PNG data URI); cartoons already carry a data URI. One slide per brief.


def _decode_data_uri(uri: str) -> bytes | None:
    if not uri or not uri.startswith("data:"):
        return None
    _, _, b64 = uri.partition(",")
    try:
        return base64.b64decode(b64)
    except (ValueError, binascii.Error):
        return None


def compile_pptx(
    briefs: list[SlideBrief],
    context: str,
    target: str,
    content_mode: str,
    format_mode: str,
    images: dict[int, str] | None = None,
    ratio: str = "16:9",
) -> bytes:
    from pptx import Presentation
    from pptx.util import Inches, Pt

    images = images or {}
    prs = Presentation()
    # Slide size to the deck ratio (default python-pptx is 4:3 / 10×7.5in).
    if ratio == "4:3":
        prs.slide_width, prs.slide_height = Inches(10), Inches(7.5)
    else:
        prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    sw, sh = prs.slide_width, prs.slide_height
    blank = prs.slide_layouts[6]

    for brief in briefs:
        s = brief.slide
        opt = brief.selected_option
        slide = prs.slides.add_slide(blank)

        # The rasterised composed slide (whole SlideCanvas) fills the slide.
        data = _decode_data_uri(images.get(s.index, ""))
        if data:
            try:
                slide.shapes.add_picture(io.BytesIO(data), 0, 0, width=sw, height=sh)
            except Exception:  # noqa: BLE001 — a bad image never aborts the deck
                data = None

        if not data:
            # Text fallback when no rendered image was provided.
            title_box = slide.shapes.add_textbox(Inches(0.5), Inches(0.3), sw - Inches(1.0), Inches(0.9))
            tf = title_box.text_frame
            tf.word_wrap = True
            tf.text = s.title or f"Slide {s.index + 1}"
            tf.paragraphs[0].runs[0].font.size = Pt(28)
            tf.paragraphs[0].runs[0].font.bold = True

            body_box = slide.shapes.add_textbox(Inches(0.5), Inches(1.4), sw - Inches(1.0), sh - Inches(2.0))
            bf = body_box.text_frame
            bf.word_wrap = True
            bf.text = s.assertion or s.content or ""
            for kp in s.key_points:
                p = bf.add_paragraph()
                p.text = f"• {kp}"

        # Speaker notes: original notes + the deck's own text so nothing is lost.
        note_bits = [b for b in [s.notes, s.assertion, s.content] if b]
        if note_bits:
            slide.notes_slide.notes_text_frame.text = "\n\n".join(note_bits)

    buf = io.BytesIO()
    prs.save(buf)
    return buf.getvalue()
