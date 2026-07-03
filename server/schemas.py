from __future__ import annotations
from typing import Any, Optional

from pydantic import BaseModel, Field

from src.models import (
    Slide, DiagramOption, SlideBrief,
    slide_from_dict, brief_from_dict,
)

# Pydantic mirrors of the src dataclasses. Kept deliberately thin — the pure
# library (src/models.py) stays the source of truth, and these convert to/from
# it via the existing *_from_dict helpers so serialization rules live in one
# place.


class SlideModel(BaseModel):
    index: int = 0
    title: str = ""
    content: str = ""
    notes: str = ""
    source_format: str = ""

    def to_slide(self) -> Slide:
        return slide_from_dict(self.model_dump())


class DiagramOptionModel(BaseModel):
    type: str = "graph"
    label: str = ""
    description: str = ""
    spec: str = ""
    image_prompt: str = ""


class SlideBriefModel(BaseModel):
    slide: SlideModel
    options: list[DiagramOptionModel] = Field(default_factory=list)
    selected_index: Optional[int] = None
    refined_description: str = ""
    image_data: str = ""
    options_model: str = ""
    image_model: str = ""

    def to_brief(self) -> SlideBrief:
        return brief_from_dict(self.model_dump())


class Settings(BaseModel):
    """The applied Phase-0 settings the pipeline consumes."""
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
    model: str  # review_model


class ReviewRequest(BaseModel):
    slides: list[SlideModel]
    settings: Settings
    model: str


class SplitSlideRequest(BaseModel):
    slide: SlideModel
    settings: Settings
    model: str


class OptionsRequest(BaseModel):
    slide: SlideModel
    settings: Settings
    model: str
    steer: str = ""
    ratio: str = "16:9"


class OptionSingleRequest(BaseModel):
    slide: SlideModel
    settings: Settings
    model: str
    option_type: str
    steer: str = ""
    ratio: str = "16:9"


class ImageRequest(BaseModel):
    prompt: str
    model: str


class RenderRequest(BaseModel):
    type: str
    spec: str = ""
    image_prompt: str = ""
    image_data: str = ""
    ratio: str = "16:9"


class CompileRequest(BaseModel):
    briefs: list[SlideBriefModel]
    settings: Settings


class ExportRequest(BaseModel):
    briefs: list[SlideBriefModel]
    settings: Settings
    # slide index (as string over JSON) → rendered PNG data URI (browser-rasterised)
    images: dict[str, str] = Field(default_factory=dict)


class AutosaveRequest(BaseModel):
    snapshot: dict[str, Any]
    project_name: str = ""
