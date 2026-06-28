from __future__ import annotations
from pptx import Presentation
from src.models import Slide


def parse(data: bytes) -> list[Slide]:
    from io import BytesIO
    prs = Presentation(BytesIO(data))
    slides: list[Slide] = []
    for i, slide in enumerate(prs.slides):
        title = ""
        body_parts: list[str] = []
        notes = ""

        if slide.shapes.title:
            title = slide.shapes.title.text.strip()

        for shape in slide.shapes:
            if shape.has_text_frame:
                text = shape.text_frame.text.strip()
                if text and text != title:
                    body_parts.append(text)

        if slide.has_notes_slide:
            notes_tf = slide.notes_slide.notes_text_frame
            if notes_tf:
                notes = notes_tf.text.strip()

        slides.append(Slide(
            index=i,
            title=title or f"Slide {i + 1}",
            content="\n\n".join(body_parts),
            notes=notes,
            source_format="pptx",
        ))
    return slides
