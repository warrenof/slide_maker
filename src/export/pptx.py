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

        # Title band.
        title_box = slide.shapes.add_textbox(Inches(0.5), Inches(0.3), sw - Inches(1.0), Inches(0.9))
        tf = title_box.text_frame
        tf.word_wrap = True
        tf.text = s.title or f"Slide {s.index + 1}"
        tf.paragraphs[0].runs[0].font.size = Pt(28)
        tf.paragraphs[0].runs[0].font.bold = True

        # Left column: content / refined description.
        body_top = Inches(1.4)
        body_h = sh - body_top - Inches(0.5)
        content_box = slide.shapes.add_textbox(Inches(0.5), body_top, sw * 0.42 - Inches(0.5), body_h)
        cf = content_box.text_frame
        cf.word_wrap = True
        cf.text = s.content or ""
        for p in cf.paragraphs:
            for r in p.runs:
                r.font.size = Pt(14)

        # Right column: the chosen visual (rendered PNG), or a caption fallback.
        img_uri = images.get(s.index) or (brief.image_data if opt and opt.type.lower() == "cartoon" else "")
        data = _decode_data_uri(img_uri)
        if data:
            try:
                left = sw * 0.46
                slide.shapes.add_picture(io.BytesIO(data), left, body_top,
                                         width=sw * 0.5)
            except Exception:  # noqa: BLE001 — a bad image never aborts the deck
                pass
        elif opt:
            cap = slide.shapes.add_textbox(sw * 0.46, body_top, sw * 0.5, Inches(1.0))
            cap.text_frame.word_wrap = True
            cap.text_frame.text = f"[{opt.type}] {opt.label}: {brief.refined_description or opt.description}"

        # Speaker notes.
        note_bits = [b for b in [s.notes, (opt.image_prompt if opt and opt.type.lower() == "cartoon" else "")] if b]
        if note_bits:
            slide.notes_slide.notes_text_frame.text = "\n\n".join(note_bits)

    buf = io.BytesIO()
    prs.save(buf)
    return buf.getvalue()
