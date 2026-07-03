from __future__ import annotations

from src.models import SlideBrief, element_to_dict


def compile_json(
    briefs: list[SlideBrief],
    context: str,
    target: str,
    content_mode: str,
    format_mode: str,
) -> dict:
    """Structured 'final selections only' JSON — the composed slide per slide."""
    slides = []
    for brief in briefs:
        s = brief.slide
        opt = brief.selected_option
        visual = None
        if opt:
            visual = {
                "layout": opt.layout,
                "label": opt.label,
                "description": brief.refined_description or opt.description,
                "rationale": opt.rationale,
                "elements": [element_to_dict(e) for e in opt.elements],
            }
        slides.append({
            "index": s.index,
            "title": s.title,
            "assertion": s.assertion,
            "key_points": list(s.key_points),
            "content": s.content,
            "notes": s.notes,
            "option": visual,
        })
    return {
        "context": context,
        "target": target,
        "format": format_mode,
        "content_mode": content_mode,
        "slides": slides,
    }
