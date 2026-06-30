from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any


@dataclass
class Slide:
    index: int
    title: str
    content: str
    notes: str = ""
    source_format: str = ""  # pptx | html | md | txt


@dataclass
class DiagramOption:
    type: str        # graph | chart | diagram | cartoon | layout | combo
    label: str
    description: str
    spec: str = ""         # Mermaid / vega-lite JSON / HTML snippet
    image_prompt: str = "" # cartoon: prompt sent to image model
    rendered: Any = None   # cached mo.Html / altair chart object


@dataclass
class SlideBrief:
    slide: Slide
    options: list[DiagramOption] = field(default_factory=list)
    selected_index: int | None = None
    refined_description: str = ""
    image_data: str = ""   # base64 PNG or URL for cartoon renders
    options_model: str = ""  # per-slide override; "" = use the configured default
    image_model: str = ""    # per-slide override; "" = use the configured default

    @property
    def selected_option(self) -> DiagramOption | None:
        if self.selected_index is not None and self.options:
            return self.options[self.selected_index]
        return None


def format_option_label(option: DiagramOption) -> str:
    """Canonical display label for a DiagramOption — used in radios and lookups."""
    return f"{option.type.title()} — {option.label}"


# ── JSON serialization (save / load project) ───────────────────────────────
# Explicit (not dataclasses.asdict) so we can omit the non-serializable
# `rendered` cache and stay tolerant of missing keys on load.

def slide_to_dict(s: Slide) -> dict:
    return {"index": s.index, "title": s.title, "content": s.content,
            "notes": s.notes, "source_format": s.source_format}


def slide_from_dict(d: dict) -> Slide:
    return Slide(index=d.get("index", 0), title=d.get("title", ""),
                 content=d.get("content", ""), notes=d.get("notes", ""),
                 source_format=d.get("source_format", ""))


def option_to_dict(o: DiagramOption) -> dict:
    return {"type": o.type, "label": o.label, "description": o.description,
            "spec": o.spec, "image_prompt": o.image_prompt}


def option_from_dict(d: dict) -> DiagramOption:
    return DiagramOption(type=d.get("type", "graph"), label=d.get("label", ""),
                         description=d.get("description", ""), spec=d.get("spec", ""),
                         image_prompt=d.get("image_prompt", ""))


def brief_to_dict(b: SlideBrief) -> dict:
    return {"slide": slide_to_dict(b.slide),
            "options": [option_to_dict(o) for o in b.options],
            "selected_index": b.selected_index,
            "refined_description": b.refined_description,
            "image_data": b.image_data,
            "options_model": b.options_model,
            "image_model": b.image_model}


def brief_from_dict(d: dict) -> SlideBrief:
    return SlideBrief(slide=slide_from_dict(d.get("slide", {})),
                      options=[option_from_dict(o) for o in d.get("options", [])],
                      selected_index=d.get("selected_index"),
                      refined_description=d.get("refined_description", ""),
                      image_data=d.get("image_data", ""),
                      options_model=d.get("options_model", ""),
                      image_model=d.get("image_model", ""))


def get_option_spec(option: DiagramOption) -> str:
    """Return the primary spec/prompt string for an option (Mermaid, JSON, HTML, or image prompt)."""
    if option.type.lower() == "cartoon":
        return option.image_prompt
    return option.spec
