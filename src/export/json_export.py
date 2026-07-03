from __future__ import annotations

from src.models import SlideBrief

# Structured "final selections only" JSON — distinct from the save/load snapshot
# (which carries all options + UI state). This is the machine-readable sibling of
# compile_brief(): one chosen visual per slide, ready for programmatic downstream
# consumption.


def compile_json(
    briefs: list[SlideBrief],
    context: str,
    target: str,
    content_mode: str,
    format_mode: str,
) -> dict:
    slides = []
    for brief in briefs:
        s = brief.slide
        opt = brief.selected_option
        visual = None
        if opt:
            visual = {
                "type": opt.type,
                "label": opt.label,
                "description": brief.refined_description or opt.description,
                "spec": opt.spec,
                "image_prompt": opt.image_prompt,
                "image_data": brief.image_data if opt.type.lower() == "cartoon" else "",
            }
        slides.append({
            "index": s.index,
            "title": s.title,
            "content": s.content,
            "notes": s.notes,
            "visual": visual,
        })
    return {
        "context": context,
        "target": target,
        "format": format_mode,
        "content_mode": content_mode,
        "slides": slides,
    }
