from __future__ import annotations
from src.models import Slide
from src.diagrams.wireframe import STYLE_DIRECTIVE, ratio_directive
from src.layout.format_rules import format_directive
from src.layout.templates import describe_layouts, layout_ids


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
    """Rewrite each slide's title/content to match content_mode + format + audience."""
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


# ── Phase 2: Information-architecture restructuring ───────────────────────

_FRAMEWORKS = {
    "Minto Pyramid": (
        "Minto Pyramid Principle: lead with the single governing thought (the answer), then group the "
        "supporting arguments (the key line) beneath it, each backed by evidence. Slide 1 should state "
        "the governing thought; subsequent slides each carry one key argument with its support."
    ),
    "Assertion-Evidence": (
        "Assertion-Evidence: every slide is a single full-sentence assertion (a claim, not a topic "
        "label) supported by visual evidence and minimal text. Each slide's assertion must be a "
        "complete sentence that states the takeaway."
    ),
    "Progressive Disclosure": (
        "Progressive Disclosure: reveal complexity gradually. Early slides establish a simple frame; "
        "later slides add detail that builds on what came before. Order slides from simplest to most "
        "detailed and make each assertion depend on the prior one."
    ),
}


def framework_ids() -> list[str]:
    return list(_FRAMEWORKS.keys())


def structure_messages(
    slides: list[Slide],
    framework: str,
    context: str,
    target: str,
    content_mode: str,
    format_mode: str,
) -> list[dict]:
    """Restructure the deck's content into the chosen IA framework.

    Returns slides each carrying a single-sentence `assertion` and `key_points`,
    possibly merged/split/reordered. Re-indexing is done by the caller.
    """
    system = _system_base(context, target, content_mode, format_mode)
    fw = _FRAMEWORKS.get(framework, _FRAMEWORKS["Assertion-Evidence"])
    deck_text = "\n\n".join(
        f"[Slide {s.index + 1}] {s.title}\n{s.content}" for s in slides
    )
    user = (
        f"Restructure this {len(slides)}-slide deck using the {framework} framework.\n\n"
        f"{fw}\n\n"
        "You may merge, split, or reorder slides so the deck follows the framework, but do not invent "
        "facts not present in the source. For each resulting slide provide:\n"
        '  "title": a short slide title,\n'
        '  "assertion": ONE full-sentence takeaway for the slide,\n'
        '  "key_points": an array of 2-5 short supporting points,\n'
        '  "content": the slide body text (may be condensed from the source).\n\n'
        'Return a JSON object with key "slides": an array of these objects in presentation order.\n\n'
        f"Source deck:\n---\n{deck_text}\n---"
    )
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


# ── Phase 3: Composed slide options ───────────────────────────────────────

def _element_schema() -> str:
    return (
        'Each element\'s "kind" must be EXACTLY one of these eight (never a layout name, and never '
        "nest elements inside another element — to show several metrics, emit several metric "
        "elements):\n"
        '  - {"kind":"assertion","text": one full-sentence takeaway}\n'
        '  - {"kind":"paragraph","text": a short prose block}\n'
        '  - {"kind":"bullets","items": [short strings]}\n'
        '  - {"kind":"metric","value": "42%", "label": "what it measures"}\n'
        '  - {"kind":"quote","text": "...", "attribution": "who"}\n'
        '  - {"kind":"chart","spec": a Plotly figure as a nested JSON object with "data" and "layout"}\n'
        '  - {"kind":"diagram","spec": raw Mermaid code as a plain string (graph LR / flowchart LR)}\n'
        '  - {"kind":"image","image_prompt": a greyscale wireframe image description}\n'
    )


def _option_instructions(slide: Slide, format_mode: str, ratio: str, framework: str) -> str:
    assertion = slide.assertion or slide.title
    points = "\n".join(f"- {p}" for p in slide.key_points) if slide.key_points else slide.content
    framework_line = (
        f"This deck follows the {framework} framework — honour it in the composition "
        "(e.g. Assertion-Evidence = a claim headline + one strong visual with minimal text; "
        "Minto = lead with the governing point; Progressive Disclosure = build on prior slides).\n\n"
        if framework else ""
    )
    return (
        f'Compose ONE slide for the assertion: "{assertion}".\n\n'
        f"{framework_line}"
        "Actively CONSIDER THE FULL PALETTE below and match THIS slide's content to the best-fitting "
        "combination — do not default to bullets on every slide. Choose the LAYOUT from:\n"
        f"{describe_layouts()}\n\n"
        "Then choose the element kinds that best carry the evidence: a chart for quantitative data or "
        "trends, a diagram for a process/flow/relationship, a metric (big number) for one striking "
        "figure, a comparison for A-vs-B, a quote for a testimonial, an image for a conceptual visual, "
        "and bullets/paragraph only where prose genuinely fits. Combine 2+ element kinds when it helps "
        "(e.g. assertion + chart + short caption). Group related elements (gestalt proximity/"
        "similarity) and lead with the assertion.\n\n"
        f"{STYLE_DIRECTIVE}{ratio_directive(ratio)}{format_directive(format_mode)}\n\n"
        "Return a JSON object with keys:\n"
        f'  "layout": one of {layout_ids()},\n'
        '  "label": a short name for this option (3-5 words),\n'
        '  "description": one sentence on what the slide shows,\n'
        '  "rationale": one sentence on why this layout/architecture fits,\n'
        '  "elements": an ordered array of elements.\n\n'
        f"{_element_schema()}\n"
        f"Supporting points:\n{points}"
    )


def slide_option_messages(
    slide: Slide,
    context: str,
    target: str,
    content_mode: str,
    format_mode: str,
    framework: str = "",
    ratio: str = "16:9",
) -> list[dict]:
    """Produce ONE composed SlideOption (layout + elements) for a slide."""
    system = _system_base(context, target, content_mode, format_mode)
    user = _option_instructions(slide, format_mode, ratio, framework)
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def refine_option_messages(
    slide: Slide,
    existing_labels: list[str],
    context: str,
    target: str,
    content_mode: str,
    format_mode: str,
    steer: str = "",
    framework: str = "",
    ratio: str = "16:9",
) -> list[dict]:
    """Produce a NEW alternate composed option, distinct from existing ones."""
    system = _system_base(context, target, content_mode, format_mode)
    avoid = (
        f"\n\nThis slide already has these options: {existing_labels}. Produce a genuinely DIFFERENT "
        "approach — a different layout and/or different element mix."
        if existing_labels else ""
    )
    steer_line = (
        f"\n\nAdditional direction from the user (follow it): {steer.strip()}"
        if steer and steer.strip() else ""
    )
    user = _option_instructions(slide, format_mode, ratio, framework) + avoid + steer_line
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def reformat_option_messages(
    slide: Slide,
    option_json: str,
    context: str,
    target: str,
    content_mode: str,
    format_mode: str,
    ratio: str = "16:9",
) -> list[dict]:
    """Condense/redistribute an overflowing option so it fits the canvas."""
    system = _system_base(context, target, content_mode, format_mode)
    user = (
        "The composed slide below overflows its canvas — it has too much content to fit legibly on a "
        f"single {ratio} slide.\n\n"
        "Reformat it to FIT: shorten text, trim bullets, drop or merge lower-priority elements, or "
        "switch to a simpler layout. Preserve the core assertion and the most important evidence. "
        f"{format_directive(format_mode)}\n\n"
        "Return a JSON object in the SAME shape as the input (keys layout, label, description, "
        "rationale, elements).\n\n"
        f"{_element_schema()}\n"
        f"Current slide (JSON):\n{option_json}"
    )
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]
