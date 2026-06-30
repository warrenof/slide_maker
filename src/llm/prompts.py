from __future__ import annotations
from src.models import Slide
from src.diagrams.wireframe import STYLE_DIRECTIVE, ratio_directive


def _system_base(context: str, target: str, content_mode: str, format_mode: str) -> str:
    return (
        "You are an expert slide designer and visual communication specialist. "
        "Apply gestalt principles: proximity, similarity, figure-ground, continuity, closure. "
        "Minimise cognitive load: use signalling, segmenting, and pre-training techniques. "
        f"Deck context: {context}. "
        f"Target audience: {target}. "
        f"Content approach: {content_mode} (keep = preserve wording, amend = light editing, rewrite = full rewrite). "
        f"Slide format: {format_mode} (Minimal Text = diagram-led; Quick Read = balanced; Self Explanatory = more text). "
        "Always respond with valid JSON unless told otherwise."
    )


# ── Phase 1: TXT splitting ─────────────────────────────────────────────────

def split_messages(raw_text: str, context: str, target: str, content_mode: str, format_mode: str) -> list[dict]:
    system = _system_base(context, target, content_mode, format_mode)
    user = (
        "The following is the raw text of a presentation. "
        "Identify the individual slides and split the content accordingly. "
        'Return a JSON object with key "slides": an array of objects, each with keys "title" and "content". '
        "Every meaningful chunk of information should be its own slide. "
        "Do not invent content — only reorganise what is there.\n\n"
        f"---\n{raw_text}\n---"
    )
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


# ── Phase 1.5: Content rewrite (amend / rewrite modes) ────────────────────

def rewrite_messages(
    slides: list[Slide],
    context: str,
    target: str,
    content_mode: str,
    format_mode: str,
) -> list[dict]:
    """Rewrite each slide's title/content to match content_mode + format + audience.

    `content_mode` is expected to be 'amend' (light editing) or 'rewrite' (full
    rewrite). Callers should skip this entirely for 'keep'.
    """
    system = _system_base(context, target, content_mode, format_mode)
    deck_text = "\n\n".join(
        f"[Slide {s.index + 1}] {s.title}\n{s.content}" for s in slides
    )
    intensity = (
        "Lightly edit for clarity, concision, and audience fit. Preserve the author's wording and intent; "
        "fix awkward phrasing and trim redundancy only."
        if content_mode == "amend" else
        "Fully rewrite for maximum clarity and impact for this audience and format. "
        "You may restructure sentences and bullets, but do not invent facts not present in the original."
    )
    user = (
        f"Rewrite the {len(slides)} slides below. {intensity}\n\n"
        "Keep the same number of slides and the same order. Do not merge or split slides.\n\n"
        'Return a JSON object with key "slides": an array of objects, each with keys '
        '"index" (0-based, matching the input), "title", and "content".\n\n'
        f"Slides:\n---\n{deck_text}\n---"
    )
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


# ── Phase 2: Holistic flow review ─────────────────────────────────────────

def review_messages(
    slides: list[Slide],
    context: str,
    target: str,
    content_mode: str,
    format_mode: str,
) -> list[dict]:
    system = _system_base(context, target, content_mode, format_mode)
    deck_text = "\n\n".join(
        f"[Slide {s.index + 1}] {s.title}\n{s.content}" for s in slides
    )
    user = (
        f"Acting simultaneously as an expert slide creator AND as a representative {target} audience member, "
        f"review this {len(slides)}-slide deck.\n\n"
        "Evaluate: narrative arc, information density per slide, logical transitions, audience fit, "
        "and whether the opening and closing slides are effective.\n\n"
        'Return a JSON object with keys:\n'
        '  "overall_feedback": string (2-4 sentences),\n'
        '  "audience_fit_score": integer 1-10,\n'
        '  "per_slide": array of objects with keys "index" (0-based), "issue", "suggestion", '
        '"priority" ("high"|"medium"|"low"), and "split" (boolean — true only when the slide is '
        "overloaded and should be divided into two slides).\n\n"
        f"Deck:\n---\n{deck_text}\n---"
    )
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def split_slide_messages(
    slide: Slide,
    context: str,
    target: str,
    content_mode: str,
    format_mode: str,
) -> list[dict]:
    """Divide one overloaded slide into two coherent slides (no invented facts)."""
    system = _system_base(context, target, content_mode, format_mode)
    user = (
        f'Split the following slide into exactly TWO coherent, well-balanced slides for this '
        f"audience. Keep all the original information — redistribute it, do not invent new facts. "
        'Give each a clear title.\n\n'
        'Return a JSON object with key "slides": an array of exactly 2 objects, each with '
        '"title" and "content".\n\n'
        f"Slide title: {slide.title}\nSlide content:\n---\n{slide.content}\n---"
    )
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


# ── Phase 3: Per-slide diagram options ────────────────────────────────────

def options_messages(
    slide: Slide,
    context: str,
    target: str,
    content_mode: str,
    format_mode: str,
    steer: str = "",
    ratio: str = "16:9",
) -> list[dict]:
    system = _system_base(context, target, content_mode, format_mode)
    steer_line = (
        f"\n\nAdditional direction from the user (follow it): {steer.strip()}\n"
        if steer and steer.strip() else ""
    )
    user = (
        f'For the slide titled "{slide.title}", propose exactly 3 distinct visualisation approaches.\n\n'
        "Each must have a different type from: graph, chart, diagram, cartoon, layout, combo.\n\n"
        f"{STYLE_DIRECTIVE}{ratio_directive(ratio)}\n\n"
        "For each option return an object with these keys:\n"
        '  "type": one of graph|chart|diagram|cartoon|layout|combo,\n'
        '  "label": short name (3-5 words),\n'
        '  "description": 2-3 sentence explanation of the approach and why it works for this slide,\n'
        '  "spec": contains the visualisation code — format depends on type:\n'
        '    - graph or diagram: the raw Mermaid code as a plain string (no markdown fences, no backticks),\n'
        '    - chart: a valid Vega-lite specification as a nested JSON object (not stringified),\n'
        '    - layout or combo: a self-contained HTML+CSS snippet using only greyscale, Arial '
        "(headings/labels) and Georgia (body) — no colour or decorative styling,\n"
        '    - cartoon: use an empty string "" here,\n'
        '  "image_prompt": for cartoon type only — a detailed image prompt for a greyscale, '
        'unstyled layout/wireframe mockup (leave as "" for all other types).\n\n'
        'Return a JSON object with key "options": array of exactly 3 objects.'
        f"{steer_line}\n"
        f"Slide content:\n---\n{slide.content}\n---"
    )
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def option_messages_single(
    slide: Slide,
    context: str,
    target: str,
    content_mode: str,
    format_mode: str,
    option_type: str,
    steer: str = "",
    ratio: str = "16:9",
) -> list[dict]:
    """Generate ONE visualisation option of a specific type (for per-option regen)."""
    system = _system_base(context, target, content_mode, format_mode)
    steer_line = (
        f"\n\nAdditional direction from the user (follow it): {steer.strip()}\n"
        if steer and steer.strip() else ""
    )
    user = (
        f'For the slide titled "{slide.title}", propose exactly ONE visualisation of '
        f'type "{option_type}".\n\n'
        f"{STYLE_DIRECTIVE}{ratio_directive(ratio)}\n\n"
        "Return an object with keys:\n"
        f'  "type": "{option_type}",\n'
        '  "label": short name (3-5 words),\n'
        '  "description": 2-3 sentence explanation of the approach,\n'
        '  "spec": the visualisation code — Mermaid string for graph/diagram, a nested '
        "Vega-lite JSON object for chart, a self-contained greyscale HTML+CSS snippet for "
        'layout/combo, or "" for cartoon,\n'
        '  "image_prompt": for cartoon only — a detailed greyscale wireframe image prompt '
        '(else "").\n\n'
        'Return a JSON object with key "options": an array containing exactly that one object.'
        f"{steer_line}\n"
        f"Slide content:\n---\n{slide.content}\n---"
    )
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]
