from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any

# ── Composed-slide domain model ─────────────────────────────────────────────
# A slide option is no longer a single visual — it is a LAYOUT populated with a
# list of typed ELEMENTS (an assertion, bullets, a chart, a diagram, an image…),
# arranged to fit a fixed slide canvas. This mirrors how real slides are built
# and lets us reason about information architecture and canvas fit.

ELEMENT_KINDS = [
    "assertion",  # the slide's single headline claim
    "paragraph",  # a prose block
    "bullets",    # a list of short points
    "metric",     # a big number + label (value/label)
    "quote",      # a pull-quote + attribution
    "chart",      # Plotly figure JSON (spec)
    "diagram",    # Mermaid source (spec)
    "image",      # generated greyscale image (image_prompt → image_data)
]

# Layout template ids (see src/layout/templates.py for zone definitions).
LAYOUTS = [
    "assertion-evidence", "two-column", "comparison",
    "single-visual", "big-number", "timeline", "grid",
]


@dataclass
class SlideElement:
    kind: str                                   # one of ELEMENT_KINDS
    text: str = ""                              # assertion / paragraph / quote body
    items: list[str] = field(default_factory=list)  # bullets
    value: str = ""                             # metric value ("42%", "3.1x")
    label: str = ""                             # metric label / element caption
    attribution: str = ""                       # quote attribution
    spec: str = ""                              # chart: Plotly JSON; diagram: Mermaid
    image_prompt: str = ""                      # image element prompt
    image_data: str = ""                        # image element rendered data URI


@dataclass
class Slide:
    index: int
    title: str
    content: str
    notes: str = ""
    source_format: str = ""  # pptx | html | md | txt
    assertion: str = ""                         # set by Phase 2 IA structuring
    key_points: list[str] = field(default_factory=list)


@dataclass
class SlideOption:
    layout: str                                 # one of LAYOUTS
    label: str = ""
    description: str = ""
    rationale: str = ""                          # why this layout/IA fits
    elements: list[SlideElement] = field(default_factory=list)


@dataclass
class SlideBrief:
    slide: Slide
    options: list[SlideOption] = field(default_factory=list)
    selected_index: int | None = None
    refined_description: str = ""
    options_model: str = ""  # per-slide override; "" = use the configured default
    image_model: str = ""    # per-slide override; "" = use the configured default

    @property
    def selected_option(self) -> SlideOption | None:
        if self.selected_index is not None and self.options:
            if 0 <= self.selected_index < len(self.options):
                return self.options[self.selected_index]
        return None


def format_option_label(option: SlideOption) -> str:
    """Canonical display label for an option — used in tabs and lookups."""
    return f"{option.layout} — {option.label}" if option.label else option.layout


def element_spec(el: SlideElement) -> str:
    """Primary editable spec/text for an element (for spec editors)."""
    if el.kind == "chart" or el.kind == "diagram":
        return el.spec
    if el.kind == "image":
        return el.image_prompt
    if el.kind == "bullets":
        return "\n".join(el.items)
    if el.kind == "metric":
        return el.value
    return el.text


# ── JSON serialization (save / load project) ───────────────────────────────

def element_to_dict(e: SlideElement) -> dict:
    return {
        "kind": e.kind, "text": e.text, "items": list(e.items),
        "value": e.value, "label": e.label, "attribution": e.attribution,
        "spec": e.spec, "image_prompt": e.image_prompt, "image_data": e.image_data,
    }


def element_from_dict(d: dict) -> SlideElement:
    return SlideElement(
        kind=d.get("kind", "paragraph"), text=d.get("text", ""),
        items=list(d.get("items", []) or []), value=d.get("value", ""),
        label=d.get("label", ""), attribution=d.get("attribution", ""),
        spec=d.get("spec", ""), image_prompt=d.get("image_prompt", ""),
        image_data=d.get("image_data", ""),
    )


def slide_to_dict(s: Slide) -> dict:
    return {"index": s.index, "title": s.title, "content": s.content,
            "notes": s.notes, "source_format": s.source_format,
            "assertion": s.assertion, "key_points": list(s.key_points)}


def slide_from_dict(d: dict) -> Slide:
    return Slide(index=d.get("index", 0), title=d.get("title", ""),
                 content=d.get("content", ""), notes=d.get("notes", ""),
                 source_format=d.get("source_format", ""),
                 assertion=d.get("assertion", ""),
                 key_points=list(d.get("key_points", []) or []))


def option_to_dict(o: SlideOption) -> dict:
    return {"layout": o.layout, "label": o.label, "description": o.description,
            "rationale": o.rationale, "elements": [element_to_dict(e) for e in o.elements]}


def option_from_dict(d: dict) -> SlideOption:
    if "elements" not in d and ("type" in d or "spec" in d):
        return _migrate_v1_option(d)  # legacy single-visual option
    return SlideOption(
        layout=d.get("layout", "single-visual"), label=d.get("label", ""),
        description=d.get("description", ""), rationale=d.get("rationale", ""),
        elements=[element_from_dict(e) for e in d.get("elements", [])],
    )


def brief_to_dict(b: SlideBrief) -> dict:
    return {"slide": slide_to_dict(b.slide),
            "options": [option_to_dict(o) for o in b.options],
            "selected_index": b.selected_index,
            "refined_description": b.refined_description,
            "options_model": b.options_model,
            "image_model": b.image_model}


def brief_from_dict(d: dict) -> SlideBrief:
    return SlideBrief(slide=slide_from_dict(d.get("slide", {})),
                      options=[option_from_dict(o) for o in d.get("options", [])],
                      selected_index=d.get("selected_index"),
                      refined_description=d.get("refined_description", ""),
                      options_model=d.get("options_model", ""),
                      image_model=d.get("image_model", ""))


# ── v1 → v2 migration ───────────────────────────────────────────────────────
# The old model was one visual per option (type + spec/image_prompt). Convert
# each into a single-element composed option so old saved projects still load.

_V1_KIND = {"graph": "diagram", "diagram": "diagram", "chart": "chart",
            "cartoon": "image", "layout": "diagram", "combo": "diagram"}


def _migrate_v1_option(d: dict) -> SlideOption:
    old_type = (d.get("type") or "graph").lower()
    kind = _V1_KIND.get(old_type, "diagram")
    el = SlideElement(
        kind=kind,
        spec="" if kind == "image" else d.get("spec", ""),
        image_prompt=d.get("image_prompt", "") if kind == "image" else "",
        image_data=d.get("image_data", "") if kind == "image" else "",
    )
    return SlideOption(
        layout="single-visual", label=d.get("label", old_type.title()),
        description=d.get("description", ""), elements=[el],
    )
