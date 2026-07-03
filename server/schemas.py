from __future__ import annotations
from typing import Any, Optional

from pydantic import BaseModel, Field

from src.models import Slide, SlideOption, SlideBrief, slide_from_dict, brief_from_dict

# Pydantic mirrors of the src dataclasses. Kept thin — the pure library
# (src/models.py) stays the source of truth, and these convert via the existing
# *_from_dict helpers so serialization rules live in one place.


class SlideModel(BaseModel):
    index: int = 0
    title: str = ""
    content: str = ""
    notes: str = ""
    source_format: str = ""
    assertion: str = ""
    key_points: list[str] = Field(default_factory=list)

    def to_slide(self) -> Slide:
        return slide_from_dict(self.model_dump())


class SlideElementModel(BaseModel):
    kind: str = "paragraph"
    text: str = ""
    items: list[str] = Field(default_factory=list)
    value: str = ""
    label: str = ""
    attribution: str = ""
    spec: str = ""
    image_prompt: str = ""
    image_data: str = ""


class SlideOptionModel(BaseModel):
    layout: str = "single-visual"
    label: str = ""
    description: str = ""
    rationale: str = ""
    elements: list[SlideElementModel] = Field(default_factory=list)

    def to_option(self) -> SlideOption:
        from src.models import option_from_dict
        return option_from_dict(self.model_dump())


class SlideBriefModel(BaseModel):
    slide: SlideModel
    options: list[SlideOptionModel] = Field(default_factory=list)
    selected_index: Optional[int] = None
    refined_description: str = ""
    options_model: str = ""
    image_model: str = ""

    def to_brief(self) -> SlideBrief:
        return brief_from_dict(self.model_dump())


class Settings(BaseModel):
    project_name: str = ""
    context: str = "General presentation"
    target: str = "generalists"
    content_mode: str = "keep"
    format_mode: str = "Quick Read"
    aspect_ratio: str = "16:9"
    review_model: str = ""
    options_model: str = ""
    image_model: str = ""


# ── Request bodies ──────────────────────────────────────────────────────────

class RewriteRequest(BaseModel):
    slides: list[SlideModel]
    settings: Settings
    model: str


class StructureRequest(BaseModel):
    slides: list[SlideModel]
    settings: Settings
    framework: str
    model: str


class OptionRequest(BaseModel):
    slide: SlideModel
    settings: Settings
    model: str
    framework: str = ""
    ratio: str = "16:9"


class RefineRequest(BaseModel):
    slide: SlideModel
    settings: Settings
    model: str
    existing_labels: list[str] = Field(default_factory=list)
    steer: str = ""
    framework: str = ""
    ratio: str = "16:9"


class ReformatRequest(BaseModel):
    slide: SlideModel
    option: SlideOptionModel
    settings: Settings
    model: str
    ratio: str = "16:9"


class ImageRequest(BaseModel):
    prompt: str
    model: str


class RenderRequest(BaseModel):
    kind: str
    spec: str = ""
    image_data: str = ""
    ratio: str = "16:9"


class CompileRequest(BaseModel):
    briefs: list[SlideBriefModel]
    settings: Settings


class ExportRequest(BaseModel):
    briefs: list[SlideBriefModel]
    settings: Settings
    images: dict[str, str] = Field(default_factory=dict)


class AutosaveRequest(BaseModel):
    snapshot: dict[str, Any]
    project_name: str = ""
